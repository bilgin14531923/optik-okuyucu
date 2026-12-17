"""Optik form okuyucu: fotoğraftan işaretli şıkları çıkarır.

Akış (her adım ayrı bir metottur, ara görüntüler saklanır):
    1. on_isle               -> gri tonlama + Gauss bulanıklığı         (Filtreleme)
    2. kose_isaretlerini_bul -> eşik + kontur + şekil süzgeci          (Segmentasyon, Nesne tespiti)
    3. perspektif_duzelt     -> getPerspectiveTransform + warpPerspective (Geometrik dönüşüm)
    4. esikle                -> uyarlamalı eşik + morfolojik açma       (Segmentasyon, Morfoloji)
    5. baloncuklari_bul      -> kontur + alan/en-boy/dairesellik süzgeci (Nesne tespiti, Özellik çıkarma)
    6. doluluk_oranlari      -> baloncuk maskesindeki beyaz piksel oranı (Özellik çıkarma)
    7. isaretleri_coz        -> eşik kararı, BOŞ / ÇİFT tespiti
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from .form import FormTasarimi

BOS = ""      # işaretlenmemiş soru
CIFT = "*"    # birden çok şık işaretlenmiş soru


@dataclass
class OkumaSonucu:
    """Bir kâğıdın okunma sonucu."""
    basarili: bool
    cevaplar: list[str] = field(default_factory=list)       # "A".."E", "" (boş), "*" (çift)
    oranlar: np.ndarray | None = None                       # (soru, şık) doluluk oranları
    uyarilar: list[str] = field(default_factory=list)
    hata: str = ""
    yontem: str = ""                                        # "kose_isareti" / "kagit_konturu"
    izgara_yontemi: str = ""                                # "kontur_siralama" / "sablon_eslestirme"
    bulunan_baloncuk: int = 0
    sure_ms: float = 0.0
    ara_goruntuler: dict = field(default_factory=dict)
    merkezler: np.ndarray | None = None                     # (soru, şık, 2) baloncuk merkezleri

    @property
    def bos_sorular(self) -> list[int]:
        return [i + 1 for i, c in enumerate(self.cevaplar) if c == BOS]

    @property
    def cift_sorular(self) -> list[int]:
        return [i + 1 for i, c in enumerate(self.cevaplar) if c == CIFT]


class OptikOkuyucu:
    """Köşe işaretli optik formu okuyan sınıf."""

    def __init__(self, tasarim: FormTasarimi | None = None, olcek: float = 0.5,
                 doluluk_esigi: float = 0.45):
        self.tasarim = tasarim or FormTasarimi()
        self.olcek = olcek                      # düzeltilmiş görüntü = form boyutu x olcek
        self.doluluk_esigi = doluluk_esigi      # notebook'taki histogramla seçildi
        self.cikis_boyutu = (int(self.tasarim.genislik * olcek), int(self.tasarim.yukseklik * olcek))
        self.yaricap = self.tasarim.baloncuk_yaricap * olcek

    # ------------------------------------------------------------------ 1
    def on_isle(self, goruntu: np.ndarray) -> np.ndarray:
        """Renkliyi griye çevirir ve 5x5 Gauss filtresiyle gürültüyü azaltır."""
        gri = cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY) if goruntu.ndim == 3 else goruntu.copy()
        return cv2.GaussianBlur(gri, (5, 5), 0)

    # ------------------------------------------------------------------ 2
    @staticmethod
    def kose_sirala(noktalar: np.ndarray) -> np.ndarray:
        """Dört noktayı sol-üst, sağ-üst, sağ-alt, sol-alt sırasına koyar."""
        n = np.asarray(noktalar, dtype=np.float32).reshape(-1, 2)
        toplam, fark = n.sum(axis=1), np.diff(n, axis=1).ravel()
        return np.array([n[np.argmin(toplam)], n[np.argmin(fark)],
                         n[np.argmax(toplam)], n[np.argmax(fark)]], dtype=np.float32)

    def _isaret_adaylari(self, ikili: np.ndarray, gri: np.ndarray) -> list[tuple[np.ndarray, float]]:
        """İkili görüntüde köşe işaretine benzeyen (dolu kare) konturları döndürür.

        Süzgeçler: alan aralığı, 4 köşeli dışbükey çokgen, kareye yakın en-boy oranı,
        dolgunluk (kontur alanı / dönmüş kutu alanı) ve çevresinin açık renk (kâğıt) olması.
        """
        h, w = ikili.shape
        alan_alt, alan_ust = 0.00015 * h * w, 0.02 * h * w
        # RETR_LIST: kâğıdın çevresindeki koyu masa bandı her şeyi "içine" alabildiği için
        # yalnız dış konturlara bakmak yetmez; tüm konturlar incelenir.
        konturlar, _ = cv2.findContours(ikili, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        adaylar = []
        for k in konturlar:
            alan = cv2.contourArea(k)
            if not (alan_alt < alan < alan_ust):
                continue
            cevre = cv2.arcLength(k, True)
            yaklasik = cv2.approxPolyDP(k, 0.04 * cevre, True)
            if len(yaklasik) != 4 or not cv2.isContourConvex(yaklasik):
                continue
            (_, _), (rw, rh), _ = cv2.minAreaRect(k)
            if min(rw, rh) == 0 or max(rw, rh) / min(rw, rh) > 1.4:   # kareye yakın mı?
                continue
            # Dörtgene benzerlik: kontur alanı / yaklaşık dörtgenin alanı. Gerçek (perspektifle
            # bozulmuş da olsa) dörtgende ~1; dörtgene zorlanmış dairede ~1.3-1.6 olur.
            dortgenlik = alan / max(cv2.contourArea(yaklasik), 1)
            if not (0.85 < dortgenlik < 1.15) or alan / (rw * rh) < 0.7:
                continue
            # Çevre denetimi: işaret koyu, hemen etrafı açık renk kâğıt olmalı (masa dokusunu eler)
            x, y, bw, bh = cv2.boundingRect(k)
            p = max(bw, bh) // 3
            x0, y0, x1, y1 = max(x - p, 0), max(y - p, 0), min(x + bw + p, w), min(y + bh + p, h)
            maske = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.drawContours(maske, [k - [x0, y0]], -1, 255, -1)
            ic = cv2.mean(gri[y0:y1, x0:x1], maske)[0]
            dis = cv2.mean(gri[y0:y1, x0:x1], cv2.bitwise_not(cv2.dilate(maske, np.ones((7, 7), np.uint8))))[0]
            if dis - ic < 40:
                continue
            m = cv2.moments(k)
            adaylar.append((np.array([m["m10"] / m["m00"], m["m01"] / m["m00"]]), alan))
        return adaylar

    def kose_isaretlerini_bul(self, gri: np.ndarray):
        """Köşe işaretlerini bulur. Dönüş: (4x2 noktalar veya None, yöntem, çizim)."""
        h, w = gri.shape
        cizim = cv2.cvtColor(gri, cv2.COLOR_GRAY2BGR)
        blok = (min(h, w) // 8) | 1
        denemeler = [
            cv2.adaptiveThreshold(gri, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, blok, 15),
            cv2.threshold(gri, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1],
        ]
        for ikili in denemeler:
            adaylar = self._isaret_adaylari(ikili, gri)
            if len(adaylar) < 4:
                continue
            # Her köşeye en yakın aday: görüntü köşelerine göre seç
            merkezler = np.array([a[0] for a in adaylar])
            secilen = self.kose_sirala(merkezler)
            # Dört işaretin alanları birbirine yakın olmalı ve dörtgen yeterince büyük olmalı
            alanlar = [adaylar[int(np.argmin(np.linalg.norm(merkezler - s, axis=1)))][1] for s in secilen]
            dortgen_alani = cv2.contourArea(secilen.reshape(-1, 1, 2))
            if max(alanlar) / min(alanlar) < 3.0 and dortgen_alani > 0.15 * h * w:
                for m in merkezler:
                    cv2.circle(cizim, tuple(int(v) for v in m), 12, (0, 165, 255), 3)
                for i, s in enumerate(secilen):
                    cv2.circle(cizim, tuple(int(v) for v in s), 25, (0, 200, 0), 6)
                    cv2.putText(cizim, str(i + 1), (int(s[0]) + 30, int(s[1])), cv2.FONT_HERSHEY_SIMPLEX,
                                2, (0, 200, 0), 5)
                cv2.polylines(cizim, [secilen.astype(np.int32)], True, (0, 200, 0), 3)
                return secilen, "kose_isareti", cizim

        # Yedek yol: kâğıdın kendisini en büyük dörtgen kontur olarak bul
        kenarlar = cv2.Canny(gri, 50, 150)
        kenarlar = cv2.dilate(kenarlar, np.ones((5, 5), np.uint8))
        konturlar, _ = cv2.findContours(kenarlar, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for k in sorted(konturlar, key=cv2.contourArea, reverse=True)[:5]:
            yaklasik = cv2.approxPolyDP(k, 0.02 * cv2.arcLength(k, True), True)
            if len(yaklasik) == 4 and cv2.contourArea(yaklasik) > 0.2 * h * w:
                secilen = self.kose_sirala(yaklasik)
                cv2.polylines(cizim, [secilen.astype(np.int32)], True, (255, 0, 255), 4)
                return secilen, "kagit_konturu", cizim
        return None, "", cizim

    # ------------------------------------------------------------------ 3
    def perspektif_duzelt(self, goruntu: np.ndarray, noktalar: np.ndarray, yontem: str) -> np.ndarray:
        """Dört noktayı formdaki bilinen yerlerine taşıyarak kuşbakışı görüntü üretir."""
        t = self.tasarim
        if yontem == "kose_isareti":
            hedef = t.isaret_merkezleri() * self.olcek
        else:  # kâğıt kenarı -> sayfanın köşeleri
            g, y = self.cikis_boyutu
            hedef = np.array([[0, 0], [g - 1, 0], [g - 1, y - 1], [0, y - 1]], dtype=np.float32)
        matris = cv2.getPerspectiveTransform(noktalar.astype(np.float32), hedef.astype(np.float32))
        return cv2.warpPerspective(goruntu, matris, self.cikis_boyutu, flags=cv2.INTER_LINEAR,
                                   borderValue=(255, 255, 255))

    # ------------------------------------------------------------------ 4
    def esikle(self, duz_gri: np.ndarray, yontem: str = "uyarlamali") -> np.ndarray:
        """Ters ikili görüntü: mürekkep/kalem = beyaz (255), kâğıt = siyah (0)."""
        if yontem == "otsu":
            ikili = cv2.threshold(duz_gri, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
        else:
            # blok boyu baloncuk çapından büyük (51 > 32 px): dolu baloncuğun içi de koyu sayılır
            ikili = cv2.adaptiveThreshold(duz_gri, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                          cv2.THRESH_BINARY_INV, 51, 12)
        # 2x2 açma: tek piksellik gürültü noktalarını siler
        return cv2.morphologyEx(ikili, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

    # ------------------------------------------------------------------ 5
    def baloncuklari_bul(self, ikili: np.ndarray):
        """Konturla baloncukları bulur ve (soru, şık) ızgarasına yerleştirir.

        Dönüş: (merkezler dizisi (soru, şık, 2), bulunan kontur listesi, ızgara yöntemi)
        """
        t = self.tasarim
        r = self.yaricap
        beklenen_alan = np.pi * r * r
        # RETR_TREE: hiyerarşi ile boş halkanın iç deliği ayrıca sayılmaz (ebeveyni baloncuksa atlanır)
        konturlar, hiyerarsi = cv2.findContours(ikili, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        uygun = [False] * len(konturlar)
        for i, k in enumerate(konturlar):
            alan = cv2.contourArea(k)
            if not (0.5 * beklenen_alan < alan < 1.8 * beklenen_alan):
                continue
            x, y, w, h = cv2.boundingRect(k)
            if not (0.75 < w / h < 1.33):                       # en-boy oranı ~1
                continue
            cevre = cv2.arcLength(k, True)
            dairesellik = 4 * np.pi * alan / (cevre * cevre)    # tam daire = 1
            if dairesellik < 0.65:
                continue
            uygun[i] = True
        baloncuklar = []
        for i, k in enumerate(konturlar):
            ebeveyn = hiyerarsi[0][i][3]
            if uygun[i] and not (ebeveyn >= 0 and uygun[ebeveyn]):
                x, y, w, h = cv2.boundingRect(k)
                baloncuklar.append((x + w / 2, y + h / 2, k))

        sablon = t.tum_merkezler(self.olcek)                    # beklenen merkezler
        merkezler = sablon.copy()
        n_sutun_x = t.sutun_sayisi * t.sik_sayisi
        # Rakam/harf gibi baloncuğa benzeyen tek tük konturlar küçük kümeler oluşturur; en az 3 üyeli
        # kümeler tutulur, bu kümelere düşmeyen konturlar baloncuk sayılmaz.
        xs = self._kumele([b[0] for b in baloncuklar], r)
        ys = self._kumele([b[1] for b in baloncuklar], r)
        baloncuklar = [b for b in baloncuklar
                       if min(abs(b[0] - v) for v in xs or [1e9]) < r and min(abs(b[1] - v) for v in ys or [1e9]) < r]
        izgara = "sablon_eslestirme"
        if len(xs) == n_sutun_x and len(ys) == t.soru_per_sutun:
            # Kontur sıralaması: x kümesi -> şık ve sütun, y kümesi -> satır
            izgara = "kontur_siralama"
            for bx, by, _ in baloncuklar:
                xi = int(np.argmin([abs(bx - v) for v in xs]))
                yi = int(np.argmin([abs(by - v) for v in ys]))
                soru = (xi // t.sik_sayisi) * t.soru_per_sutun + yi
                if soru < t.soru_sayisi:
                    merkezler[soru, xi % t.sik_sayisi] = (bx, by)
        else:
            # Yedek: her bulunan baloncuğu en yakın şablon yerine eşleştir
            for bx, by, _ in baloncuklar:
                uzaklik = np.linalg.norm(sablon - np.array([bx, by]), axis=2)
                s, k = np.unravel_index(np.argmin(uzaklik), uzaklik.shape)
                if uzaklik[s, k] < r:
                    merkezler[s, k] = (bx, by)
        return merkezler, [b[2] for b in baloncuklar], izgara

    @staticmethod
    def _kumele(degerler: list[float], aralik: float, en_az: int = 3) -> list[float]:
        """Sıralı değerleri, aralarındaki boşluk 'aralik'tan büyükse ayrı kümeye böler.
        En az 'en_az' üyesi olan kümelerin ortalamalarını döndürür."""
        if not degerler:
            return []
        d = sorted(degerler)
        kumeler, simdiki = [], [d[0]]
        for v in d[1:]:
            if v - simdiki[-1] > aralik:
                kumeler.append(simdiki)
                simdiki = [v]
            else:
                simdiki.append(v)
        kumeler.append(simdiki)
        return [float(np.mean(k)) for k in kumeler if len(k) >= en_az]

    # ------------------------------------------------------------------ 6
    def doluluk_oranlari(self, ikili: np.ndarray, merkezler: np.ndarray) -> np.ndarray:
        """Her baloncuğun iç dairesinde (halka hariç) beyaz piksel oranı (0..1)."""
        ic_r = int(round(self.yaricap * 0.65))     # halkanın çizgisi sayılmasın
        oranlar = np.zeros(merkezler.shape[:2], dtype=np.float32)
        for s in range(merkezler.shape[0]):
            for k in range(merkezler.shape[1]):
                x, y = merkezler[s, k]
                x0, y0 = int(round(x)) - ic_r, int(round(y)) - ic_r
                parca = ikili[max(y0, 0):y0 + 2 * ic_r + 1, max(x0, 0):x0 + 2 * ic_r + 1]
                maske = np.zeros_like(parca)
                cv2.circle(maske, (int(round(x)) - max(x0, 0), int(round(y)) - max(y0, 0)), ic_r, 255, -1)
                toplam = cv2.countNonZero(maske)
                oranlar[s, k] = cv2.countNonZero(cv2.bitwise_and(parca, maske)) / max(toplam, 1)
        return oranlar

    # ------------------------------------------------------------------ 7
    def isaretleri_coz(self, oranlar: np.ndarray):
        """Oranlardan cevapları çıkarır. Dönüş: (cevaplar, uyarılar)."""
        cevaplar, uyarilar = [], []
        harfler = self.tasarim.harfler
        for s, satir in enumerate(oranlar):
            sira = np.argsort(satir)[::-1]
            enb, ikinci = satir[sira[0]], satir[sira[1]]
            if enb < self.doluluk_esigi:
                cevaplar.append(BOS)
                uyarilar.append(f"Soru {s + 1}: BOŞ bırakılmış (en yüksek doluluk %{enb * 100:.0f})")
            elif ikinci >= self.doluluk_esigi:
                cevaplar.append(CIFT)
                isaretli = "".join(harfler[i] for i in range(len(satir)) if satir[i] >= self.doluluk_esigi)
                uyarilar.append(f"Soru {s + 1}: ÇİFT işaret ({isaretli})")
            else:
                cevaplar.append(harfler[sira[0]])
        return cevaplar, uyarilar

    # ------------------------------------------------------------------ yön
    def yon_puani(self, ikili: np.ndarray) -> int:
        """Bulunan baloncuk konturlarından kaçının şablondaki bir baloncuk yerine oturduğunu sayar."""
        sablon = self.tasarim.tum_merkezler(self.olcek).reshape(-1, 2)
        _, konturlar, _ = self.baloncuklari_bul(ikili)
        puan = 0
        for k in konturlar:
            x, y, w, h = cv2.boundingRect(k)
            if np.min(np.linalg.norm(sablon - np.array([x + w / 2, y + h / 2]), axis=1)) < 0.5 * self.yaricap:
                puan += 1
        return puan

    def yonu_bul(self, goruntu: np.ndarray, noktalar: np.ndarray, yontem: str) -> np.ndarray:
        """Köşe sırasını 0/90/180/270 derece kaydırarak en iyi oturan yönü seçer."""
        en_iyi, en_iyi_puan = noktalar, -1
        for kaydir in range(4):
            aday = np.roll(noktalar, -kaydir, axis=0)
            duz_gri = self.on_isle(self.perspektif_duzelt(goruntu, aday, yontem))
            puan = self.yon_puani(self.esikle(duz_gri))
            if puan > en_iyi_puan:
                en_iyi, en_iyi_puan = aday, puan
        return en_iyi

    # ------------------------------------------------------------------ hepsi
    def oku(self, goruntu: np.ndarray, ara_goruntu_sakla: bool = True) -> OkumaSonucu:
        """Fotoğraftan cevapları okur (tüm adımları sırayla çalıştırır)."""
        bas = time.perf_counter()
        ara = {}
        if goruntu is None or goruntu.size == 0:
            return OkumaSonucu(False, hata="Görüntü okunamadı.")
        if goruntu.ndim == 2:
            goruntu = cv2.cvtColor(goruntu, cv2.COLOR_GRAY2BGR)
        ara["1_orijinal"] = goruntu
        gri = self.on_isle(goruntu)
        ara["2_on_isleme"] = gri
        noktalar, yontem, cizim = self.kose_isaretlerini_bul(gri)
        ara["3_koseler"] = cizim
        if noktalar is None:
            return OkumaSonucu(False, hata="Köşe işaretleri ve kâğıt kenarı bulunamadı.",
                               ara_goruntuler=ara if ara_goruntu_sakla else {},
                               sure_ms=(time.perf_counter() - bas) * 1000)
        # Yön bulma: kâğıt yan ya da ters çekilmiş olabilir. Dört köşe işareti birbirinin aynısı
        # olduğundan dört olası dönüşü (köşe sırasını kaydırarak) deneriz; baloncukların şablondaki
        # yerlerine en çok oturduğu yön doğru yöndür.
        noktalar = self.yonu_bul(goruntu, noktalar, yontem)
        duz = self.perspektif_duzelt(goruntu, noktalar, yontem)
        ara["4_duzeltilmis"] = duz
        duz_gri = self.on_isle(duz)
        ikili = self.esikle(duz_gri)
        ara["5_esik"] = ikili
        merkezler, konturlar, izgara = self.baloncuklari_bul(ikili)
        kont_cizim = duz.copy()
        cv2.drawContours(kont_cizim, konturlar, -1, (0, 200, 0), 2)
        ara["6_baloncuklar"] = kont_cizim
        oranlar = self.doluluk_oranlari(ikili, merkezler)
        cevaplar, uyarilar = self.isaretleri_coz(oranlar)
        if yontem == "kagit_konturu":
            uyarilar.insert(0, "Köşe işaretleri bulunamadı; kâğıt kenarı kullanıldı (doğruluk düşebilir).")
        beklenen = self.tasarim.soru_sayisi * self.tasarim.sik_sayisi
        if len(konturlar) < 0.8 * beklenen:
            uyarilar.insert(0, f"Yalnız {len(konturlar)}/{beklenen} baloncuk konturu bulundu; "
                               "eksikler şablon konumundan okundu.")
        return OkumaSonucu(True, cevaplar, oranlar, uyarilar, "", yontem, izgara, len(konturlar),
                           (time.perf_counter() - bas) * 1000, ara, merkezler)

    def sonucu_ciz(self, sonuc: OkumaSonucu, anahtar: list[str] | None = None) -> np.ndarray:
        """Düzeltilmiş görüntü üzerine sonucu çizer.

        Doğru = yeşil, yanlış = kırmızı (doğru şık yeşil halka), boş/çift = turuncu çerçeve.
        """
        resim = sonuc.ara_goruntuler.get("4_duzeltilmis").copy()
        r = int(self.yaricap) + 4
        harfler = self.tasarim.harfler
        yesil, kirmizi, turuncu, mavi = (0, 170, 0), (0, 0, 230), (0, 140, 255), (200, 90, 0)
        for s, cevap in enumerate(sonuc.cevaplar):
            m = sonuc.merkezler[s]
            dogru = anahtar[s] if anahtar and s < len(anahtar) else None
            if cevap in (BOS, CIFT):
                sol_ust = (int(m[0][0] - r - 6), int(m[0][1] - r - 6))
                sag_alt = (int(m[-1][0] + r + 6), int(m[-1][1] + r + 6))
                cv2.rectangle(resim, sol_ust, sag_alt, turuncu, 3)
                if dogru in harfler:
                    c = m[harfler.index(dogru)]
                    cv2.circle(resim, (int(c[0]), int(c[1])), r, yesil, 2)
                continue
            c = m[harfler.index(cevap)]
            if dogru is None:
                renk = mavi
            elif cevap == dogru:
                renk = yesil
            else:
                renk = kirmizi
                if dogru in harfler:
                    d = m[harfler.index(dogru)]
                    cv2.circle(resim, (int(d[0]), int(d[1])), r, yesil, 2)
            cv2.circle(resim, (int(c[0]), int(c[1])), r, renk, 4)
        return resim
