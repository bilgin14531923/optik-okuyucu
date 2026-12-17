"""Yontem_Adim_Adim.ipynb defterini oluşturur ve çalıştırır (çıktılar içine kaydedilir).

Çalıştırma (proje kökünden):  python notebook/olustur.py
"""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

KLASOR = Path(__file__).parent
hucreler = []


def md(metin):
    hucreler.append(nbformat.v4.new_markdown_cell(metin.strip()))


def kod(metin):
    hucreler.append(nbformat.v4.new_code_cell(metin.strip()))


md("""
# Optik Cevap Kâğıdı Okuyucu — Yöntem Adım Adım

Bu defter, `optik/` paketindeki okuyucunun her adımını ara görüntüleriyle gösterir.
Yalnız klasik görüntü işleme (OpenCV + NumPy) kullanılır; derin öğrenme / hazır model **yoktur**.

| Adım | İşlem | Müfredat haftası |
|---|---|---|
| 1 | Gri tonlama + Gauss bulanıklığı | Filtreleme |
| 2 | Uyarlamalı eşik + kontur ile köşe işareti bulma | Segmentasyon, Nesne tespiti |
| 3 | Perspektif düzeltme (homografi) | Geometrik dönüşüm |
| 4 | Ters ikili eşik + morfolojik açma | Segmentasyon, Morfoloji |
| 5 | Baloncuk konturları + şekil süzgeci | Nesne tespiti, Özellik çıkarma |
| 6 | Doluluk oranı + karar eşiği | Özellik çıkarma |
""")
kod("""
import sys, time
sys.path.insert(0, "..")
import cv2
import numpy as np
import matplotlib.pyplot as plt
from optik import FormTasarimi, formu_ciz, OptikOkuyucu, CevapAnahtari, Puanlayici, sonuclari_csv_yaz
from optik.ornek_uret import ornek_kagit, PROFILLER

def goster(resimler, basliklar, boyut=(16, 7), cmap=None):
    fig, axs = plt.subplots(1, len(resimler), figsize=boyut)
    axs = np.atleast_1d(axs)
    for ax, r, b in zip(axs, resimler, basliklar):
        if r.ndim == 3:
            ax.imshow(cv2.cvtColor(r, cv2.COLOR_BGR2RGB))
        else:
            ax.imshow(r, cmap=cmap or "gray")
        ax.set_title(b); ax.axis("off")
    plt.tight_layout(); plt.show()

okuyucu = OptikOkuyucu()
print("OpenCV sürümü:", cv2.__version__)
""")
md("""
## 0. Optik form tasarımı
A4, 300 dpi (2480 x 3508 piksel). 20 soru, 5 şık (A–E), 2 sütun. Dört köşede **dolu siyah kare** işaret vardır;
bunlar fotoğraftaki perspektif bozulmasını düzeltmek için referans noktalarıdır. Baloncuklar içi boş halkadır.
""")
kod("""
tasarim = FormTasarimi()
bos_form = np.array(formu_ciz(tasarim))
print("Form boyutu:", bos_form.shape, "| Köşe işareti merkezleri:\\n", tasarim.isaret_merkezleri())
goster([bos_form], ["Boş optik form"], boyut=(6, 8))
""")
md("""
## 1. Örnek fotoğraf
Sentetik üretici (`optik/ornek_uret.py`) formu kalemle doldurur, sonra telefon fotoğrafı benzetimi yapar:
perspektif eğme, döndürme, ışık gradyanı, gölge, gürültü, bulanıklık, JPEG ve ahşap masa arka planı.
""")
kod("""
foto = cv2.imread("../ornekler/kagitlar/ogrenci_04_egik.jpg")
anahtar = CevapAnahtari.csv_den_yukle("../ornekler/cevap_anahtari.csv")
print("Fotoğraf boyutu:", foto.shape)
goster([foto], ["Eğik çekilmiş örnek kâğıt"], boyut=(6, 8))
""")
md("""
## 2. Ön işleme (Filtreleme haftası)
Renk bilgisi işe yaramadığı için **gri tonlamaya** çevrilir. Ardından 5x5 **Gauss bulanıklığı** ile JPEG ve sensör
gürültüsü bastırılır; böylece eşiklemede tek piksellik lekeler oluşmaz. 5x5 seçildi: daha büyük çekirdek ince
halka çizgilerini (≈3 px) silikleştirir.
""")
kod("""
gri = okuyucu.on_isle(foto)
goster([cv2.cvtColor(foto, cv2.COLOR_BGR2GRAY)[300:700, 300:700], gri[300:700, 300:700]],
       ["Gri (yakın plan)", "Gauss 5x5 sonrası"], boyut=(10, 5))
""")
md("""
## 3. Köşe işaretlerini bulma (Segmentasyon + Nesne tespiti)
1. **Uyarlamalı ortalama eşik** (`cv2.adaptiveThreshold`, blok = kısa kenar/8, C = 15): ışık farkına dayanıklı.
2. `cv2.findContours(..., RETR_LIST)` ile tüm konturlar.
3. Süzgeçler: alan aralığı, `approxPolyDP` ile **4 köşe**, dışbükeylik, en-boy oranı < 1,4,
   **dörtgenlik** (kontur alanı / dörtgen alanı ≈ 1; daire ≈ 1,3–1,6) ve **çevre kontrastı**
   (işaret koyu, çevresi açık kâğıt olmalı → masa dokusu elenir).
4. Adaylar içinden `x+y` ve `y−x` uç değerleriyle sol-üst, sağ-üst, sağ-alt, sol-alt seçilir.

Bulunamazsa **yedek yol**: Canny kenar + en büyük dörtgen kontur = kâğıdın kendisi.
""")
kod("""
blok = (min(gri.shape) // 8) | 1
ikili_kose = cv2.adaptiveThreshold(gri, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, blok, 15)
noktalar, yontem, cizim = okuyucu.kose_isaretlerini_bul(gri)
print("Yöntem:", yontem)
print("Bulunan köşeler (sol-üst, sağ-üst, sağ-alt, sol-alt):\\n", noktalar.round(1))
goster([ikili_kose, cizim], ["Uyarlamalı eşik (ters)", "Köşe adayları (turuncu) ve seçilen 4 köşe (yeşil)"])
""")
md("""
## 4. Perspektif düzeltme (Geometrik dönüşüm haftası)
Dört nokta, formdaki bilinen yerlerine taşınır: `cv2.getPerspectiveTransform` 3x3 **homografi** matrisini hesaplar,
`cv2.warpPerspective` uygular. Çıkış her zaman 1240 x 1754 pikseldir (formun yarı ölçeği); böylece baloncukların
beklenen yerleri sabittir.
""")
kod("""
duz = okuyucu.perspektif_duzelt(foto, noktalar, yontem)
H = cv2.getPerspectiveTransform(noktalar, tasarim.isaret_merkezleri() * okuyucu.olcek)
print("Homografi matrisi:\\n", H.round(4))
goster([foto, duz], ["Önce", "Perspektif düzeltilmiş (1240x1754)"], boyut=(12, 8))
""")
md("""
## 5. Eşikleme: Otsu mu uyarlamalı mı? (Segmentasyon + Morfoloji)
**Otsu** tek bir genel eşik seçer; gölgeli kâğıtta karanlık bölge tümüyle "mürekkep" sanılabilir.
**Uyarlamalı Gauss eşiği** her pikseli kendi komşuluğuyla karşılaştırır. Blok boyu **51 px** seçildi: baloncuk çapından
(32 px) büyük olmalı ki dolu baloncuğun içi de koyu sayılsın. C = 12, kâğıt dokusunu bastırır.
Ardından 2x2 **morfolojik açma** tek piksellik gürültüyü siler.
""")
kod("""
golgeli = okuyucu.oku(cv2.imread("../ornekler/kagitlar/ogrenci_09_golgeli.jpg"))
g_gri = okuyucu.on_isle(golgeli.ara_goruntuler["4_duzeltilmis"])
goster([g_gri, okuyucu.esikle(g_gri, "otsu"), okuyucu.esikle(g_gri, "uyarlamali")],
       ["Gölgeli kâğıt (düzeltilmiş)", "Otsu", "Uyarlamalı (seçilen)"], boyut=(16, 8))
duz_gri = okuyucu.on_isle(duz)
ikili = okuyucu.esikle(duz_gri)
""")
md("""
## 6. Baloncukları konturla bulma (Nesne tespiti + Özellik çıkarma)
`cv2.findContours(RETR_TREE)` ile konturlar; her kontur için özellikler:
- **alan**: beklenen π·r² değerinin 0,5–1,8 katı,
- **en-boy oranı**: 0,75–1,33 (yuvarlak),
- **dairesellik** = 4π·alan / çevre² ≥ 0,65 (tam daire = 1, harf ve rakamlar düşük çıkar).

Boş halkanın iç deliği ayrıca sayılmasın diye hiyerarşiye bakılır (ebeveyni baloncuksa atlanır).
Bulunan merkezler x'e göre 10 sütuna (2 blok x 5 şık), y'ye göre 10 satıra **kümelenir** ve soru–şık ızgarasına
yerleştirilir. Küme sayısı tutmazsa her baloncuk en yakın şablon konumuna eşlenir.
""")
kod("""
merkezler, konturlar, izgara = okuyucu.baloncuklari_bul(ikili)
print(f"Bulunan baloncuk konturu: {len(konturlar)} (beklenen 100) | ızgara yöntemi: {izgara}")
k_cizim = duz.copy()
cv2.drawContours(k_cizim, konturlar, -1, (0, 200, 0), 2)
for s in range(20):
    x, y = merkezler[s, 0]
    cv2.putText(k_cizim, str(s + 1), (int(x) - 55, int(y) + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
goster([ikili, k_cizim], ["Uyarlamalı eşik + açma", "Baloncuk konturları ve soru sırası"], boyut=(14, 9))
""")
md("""
## 7. Doluluk oranları
Her baloncuğun **iç dairesinde** (yarıçapın %65'i; halka çizgisi sayılmasın) beyaz (=koyu mürekkep) piksel oranı
`cv2.countNonZero` ile ölçülür. 20 x 5'lik bir özellik matrisi elde edilir.
""")
kod("""
oranlar = okuyucu.doluluk_oranlari(ikili, merkezler)
fig, axs = plt.subplots(1, 2, figsize=(15, 6))
im = axs[0].imshow(oranlar, cmap="viridis", vmin=0, vmax=1, aspect="auto")
axs[0].set_xticks(range(5), tasarim.harfler); axs[0].set_yticks(range(20), range(1, 21))
axs[0].set_xlabel("Şık"); axs[0].set_ylabel("Soru"); axs[0].set_title("Doluluk oranı ısı haritası")
plt.colorbar(im, ax=axs[0])
genis = np.arange(20)
for k, h in enumerate(tasarim.harfler):
    axs[1].bar(genis + k * 0.16 - 0.32, oranlar[:, k], width=0.16, label=h)
axs[1].axhline(okuyucu.doluluk_esigi, color="red", ls="--", label="eşik 0,45")
axs[1].set_xticks(genis, range(1, 21)); axs[1].set_xlabel("Soru"); axs[1].set_ylabel("Oran")
axs[1].set_title("Soru başına şıkların doluluk oranı"); axs[1].legend(ncol=6, fontsize=8)
plt.tight_layout(); plt.show()
""")
md("""
## 8. Karar eşiğinin seçimi
Eşiği gerekçelendirmek için normal profillerden 50 sentetik kâğıt okunur ve **gerçekten dolu** ile **boş**
baloncukların oran dağılımları karşılaştırılır. Eşik, iki dağılımın arasındaki boşlukta kalmalıdır.
""")
kod("""
dolu, bos = [], []
rng = np.random.default_rng(0)
for i in range(50):
    profil = list(PROFILLER.values())[i % 5]
    f, gercek = ornek_kagit(rng, profil, bos=0.05, cift=0.05)
    s = okuyucu.oku(f)
    for q, g in enumerate(gercek):
        for k, h in enumerate(tasarim.harfler):
            (dolu if h in g else bos).append(s.oranlar[q, k])
dolu, bos = np.array(dolu), np.array(bos)
print(f"Boş baloncuk: {len(bos)} adet, en yüksek oran = {bos.max():.3f}")
print(f"Dolu baloncuk: {len(dolu)} adet, en düşük oran = {dolu.min():.3f}")
print(f"Boşluğun ortası = {(bos.max() + dolu.min()) / 2:.3f}  -> seçilen eşik {okuyucu.doluluk_esigi}")
plt.figure(figsize=(10, 4))
plt.hist(bos, bins=50, range=(0, 1), alpha=0.7, label="boş baloncuk", log=True)
plt.hist(dolu, bins=50, range=(0, 1), alpha=0.7, label="dolu baloncuk", log=True)
plt.axvline(okuyucu.doluluk_esigi, color="red", ls="--", label="eşik 0,45")
plt.xlabel("Doluluk oranı"); plt.ylabel("Adet (log)"); plt.legend(); plt.title("Oran dağılımı")
plt.show()
""")
md("""
Boş baloncuklar neredeyse hep ~0, dolu olanlar 0,5'in üstünde; aradaki boşluğun her değeri bu veride hatasız ayırır.
Eşik **0,45** seçildi: (1) yarım karalanmış / silinmiş izlerin (oran 0,2–0,4) işaret sayılmaması için boşluğun
ortasından (~0,27) yüksek; (2) karanlık/gölgeli fotoğraflarda dolu oranlar 0,54'e kadar indiği için 0,5'ten biraz
düşük tutuldu. Karar kuralı:

- en yüksek oran < 0,45 → **BOŞ**
- ikinci en yüksek oran ≥ 0,45 → **ÇİFT** işaret
- aksi hâlde en yüksek oranlı şık işaretli kabul edilir.
""")
kod("""
cevaplar, uyarilar = okuyucu.isaretleri_coz(oranlar)
print("Okunan cevaplar:", ["BOŞ" if c == "" else "ÇİFT" if c == "*" else c for c in cevaplar])
print("Uyarılar:", *uyarilar, sep="\\n  ")
""")
md("""
## 9. Puanlama ve sonuç görüntüsü
Cevap anahtarıyla karşılaştırılır; puan 100 üzerinden (doğru / soru sayısı). Görselde
yeşil = doğru, kırmızı = yanlış (doğru şık yeşil halka), turuncu çerçeve = boş/çift.
""")
kod("""
sonuc = okuyucu.oku(foto)
puan = Puanlayici(anahtar).puanla(sonuc)
print(f"Doğru {puan.dogru}, yanlış {puan.yanlis}, boş {puan.bos}, çift {puan.cift} -> puan {puan.puan}")
print(f"Okuma süresi: {sonuc.sure_ms:.0f} ms (CPU)")
goster([okuyucu.sonucu_ciz(sonuc, anahtar.cevaplar)], ["Sonuç"], boyut=(8, 11))
""")
md("""
## 10. Toplu okuma ve CSV
`ornekler/kagitlar` klasöründeki 12 kâğıt okunur, gerçek cevaplarla karşılaştırılır ve CSV'ye yazılır.
""")
kod("""
import csv
from pathlib import Path
gercek = {r[0]: r[1:] for r in csv.reader(open("../ornekler/gercek_cevaplar.csv", encoding="utf-8-sig"),
                                          delimiter=";")}
satirlar, dogru_soru, toplam = [], 0, 0
for dosya in sorted(Path("../ornekler/kagitlar").glob("*.jpg")):
    s = okuyucu.oku(cv2.imread(str(dosya)))
    p = Puanlayici(anahtar).puanla(s)
    satirlar.append((dosya.name, s, p))
    okunan = ["BOS" if c == "" else "CIFT" if c == "*" else c for c in s.cevaplar]
    dogru_soru += sum(a == b for a, b in zip(okunan, gercek[dosya.name])); toplam += 20
    print(f"{dosya.name:28s} puan {p.puan:5.1f}  boş {p.bos}  çift {p.cift}  gerçekle eşleşme "
          f"{sum(a == b for a, b in zip(okunan, gercek[dosya.name]))}/20")
print(f"\\nOkuma doğruluğu: {dogru_soru}/{toplam} = %{100 * dogru_soru / toplam:.1f}")
yol = sonuclari_csv_yaz(satirlar, "../ornekler/sonuclar.csv")
print("CSV:", yol)
print(open(yol, encoding="utf-8-sig").read()[:400])
""")
md("""
## 11. Zor (başarısız) örnekler
Bilerek zorlaştırılmış kâğıtlar: aşırı eğim, kapatılmış köşe işareti, çok hafif kalem, aşırı karanlık, çok bulanık.
Ayrıntılı tartışma `docs/rapor.md` dosyasındadır.
""")
kod("""
for dosya in sorted(Path("../ornekler/zor").glob("*.jpg")):
    s = okuyucu.oku(cv2.imread(str(dosya)))
    okunan = ["BOS" if c == "" else "CIFT" if c == "*" else c for c in s.cevaplar]
    eslesme = sum(a == b for a, b in zip(okunan, gercek[dosya.name])) if s.basarili else 0
    print(f"{dosya.name:28s} {'okundu' if s.basarili else 'OKUNAMADI':9s} yöntem={s.yontem or '-':13s} "
          f"gerçekle eşleşme {eslesme}/20")
""")

nb = nbformat.v4.new_notebook(cells=hucreler)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(KLASOR)}}).execute()
nbformat.write(nb, KLASOR / "Yontem_Adim_Adim.ipynb")
print("Defter oluşturuldu ve çalıştırıldı: notebook/Yontem_Adim_Adim.ipynb")
