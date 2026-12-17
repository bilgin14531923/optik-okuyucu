"""UML diyagramlarını matplotlib ile çizer (Graphviz/PlantUML gerekmez).

Çalıştırma (proje kökünden):  python docs/uml/uml_ciz.py
Çıktılar: docs/uml/sinif_diyagrami.png, etkinlik_diyagrami.png,
          kullanim_durumu_diyagrami.png, siralama_diyagrami.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

KLASOR = Path(__file__).parent
SATIR = 2.6          # bir metin satırının yüksekliği (veri birimi)
YAZI = dict(family="DejaVu Sans Mono", fontsize=9.5)


def tuval(gen, yuk, olcek=0.1):
    fig, ax = plt.subplots(figsize=(gen * olcek, yuk * olcek))
    ax.set_xlim(0, gen)
    ax.set_ylim(0, yuk)
    ax.axis("off")
    return fig, ax


# ======================================================================= SINIF
def sinif(ax, x, ust, gen, ad, alanlar, metotlar, kalip=None, renk="#FFF8DC"):
    """Üç bölmeli UML sınıf kutusu. Dönüş: (x, alt, gen, yuk) kutu sınırları."""
    bas_satir = 2 if kalip else 1
    yuk = (bas_satir + max(len(alanlar), 1) + max(len(metotlar), 1)) * SATIR + 2.4
    alt = ust - yuk
    ax.add_patch(Rectangle((x, alt), gen, yuk, fc=renk, ec="black", lw=1.4))
    y = ust - 0.4
    if kalip:
        ax.text(x + gen / 2, y - SATIR / 2, f"«{kalip}»", ha="center", va="center", fontsize=9, style="italic")
        y -= SATIR
    ax.text(x + gen / 2, y - SATIR / 2, ad, ha="center", va="center", fontsize=11.5, weight="bold")
    y -= SATIR + 0.4
    ax.plot([x, x + gen], [y, y], color="black", lw=1.2)
    for a in alanlar or [""]:
        ax.text(x + 1, y - SATIR / 2 - 0.3, a, va="center", **YAZI)
        y -= SATIR
    y -= 0.8
    ax.plot([x, x + gen], [y, y], color="black", lw=1.2)
    for m in metotlar or [""]:
        ax.text(x + 1, y - SATIR / 2 - 0.3, m, va="center", **YAZI)
        y -= SATIR
    return dict(x=x, alt=alt, gen=gen, ust=ust)


def nokta(k, yer, kayma=0.0):
    """Kutunun kenarındaki bağlantı noktası."""
    if yer == "sol":
        return k["x"], (k["alt"] + k["ust"]) / 2 + kayma
    if yer == "sag":
        return k["x"] + k["gen"], (k["alt"] + k["ust"]) / 2 + kayma
    if yer == "ust":
        return k["x"] + k["gen"] / 2 + kayma, k["ust"]
    return k["x"] + k["gen"] / 2 + kayma, k["alt"]


def ok(ax, p1, p2, tur="iliski", etiket="", etiket_kayma=(0, 1.2), cokluluk=None):
    """tur: iliski (düz, açık uç), bagimlilik (kesikli), birlesim (içi dolu elmas p1'de),
    toplama (boş elmas p1'de)."""
    stil = "--" if tur == "bagimlilik" else "-"
    ax.annotate("", xy=p2, xytext=p1,
                arrowprops=dict(arrowstyle="-|>" if tur in ("iliski", "bagimlilik") else "-",
                                linestyle=stil, lw=1.3, color="black", mutation_scale=16,
                                fc="white" if tur == "bagimlilik" else "black"))
    if tur in ("birlesim", "toplama"):
        import numpy as np
        d = np.array(p2) - np.array(p1)
        d = d / np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        b = np.array(p1)
        elmas = [b, b + d * 2 + n * 1, b + d * 4, b + d * 2 - n * 1]
        ax.add_patch(Polygon(elmas, closed=True, fc="black" if tur == "birlesim" else "white", ec="black", lw=1.2))
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="-|>", lw=1.3, color="black",
                                                          mutation_scale=16))
    if etiket:
        mx, my = (p1[0] + p2[0]) / 2 + etiket_kayma[0], (p1[1] + p2[1]) / 2 + etiket_kayma[1]
        ax.text(mx, my, etiket, ha="center", va="center", fontsize=9, style="italic",
                bbox=dict(fc="white", ec="none", pad=0.5))
    if cokluluk:
        ax.text(p2[0] + 0.8, p2[1] + 1.2, cokluluk, fontsize=9)


def sinif_diyagrami():
    fig, ax = tuval(178, 135)
    ax.text(85, 132, "Optik Okuyucu — Sınıf Diyagramı", ha="center", fontsize=15, weight="bold")
    arayuz = sinif(ax, 2, 126, 52, "arayuz.py (Streamlit)", [
        "- TASARIM: FormTasarimi", "- sekmeler: Boş form, Anahtar,", "  Tek kâğıt, Toplu okuma"],
        ["+ okuyucu_al(): OptikOkuyucu", "+ anahtar_al(): CevapAnahtari", "+ bos_form_dosyalari(): (png, pdf)"],
        kalip="arayüz", renk="#E8F0FE")
    toplu = sinif(ax, 120, 126, 48, "toplu_oku.py", ["- UZANTILAR: set"],
                  ["+ klasoru_oku(klasor, anahtar, cikti)"], kalip="betik", renk="#E8F0FE")
    okuyucu = sinif(ax, 2, 92, 50, "OptikOkuyucu", [
        "- tasarim: FormTasarimi", "- olcek: float = 0.5", "- doluluk_esigi: float = 0.45",
        "- cikis_boyutu: (int, int)"], [
        "+ on_isle(goruntu): ndarray", "+ kose_isaretlerini_bul(gri)", "+ perspektif_duzelt(g, noktalar)",
        "+ esikle(duz_gri): ndarray", "+ baloncuklari_bul(ikili)", "+ doluluk_oranlari(ikili, merk.)",
        "+ isaretleri_coz(oranlar)", "+ oku(goruntu): OkumaSonucu", "+ sonucu_ciz(sonuc, anahtar)"])
    sonuc = sinif(ax, 66, 92, 42, "OkumaSonucu", [
        "+ basarili: bool", "+ cevaplar: list[str]", "+ oranlar: ndarray (20x5)", "+ uyarilar: list[str]",
        "+ hata: str", "+ yontem: str", "+ izgara_yontemi: str", "+ sure_ms: float",
        "+ ara_goruntuler: dict", "+ merkezler: ndarray"],
        ["+ bos_sorular: list[int]", "+ cift_sorular: list[int]"], kalip="dataclass")
    form = sinif(ax, 2, 42, 50, "FormTasarimi", [
        "+ soru_sayisi: int = 20", "+ sik_sayisi: int = 5", "+ sutun_sayisi: int = 2",
        "+ genislik, yukseklik: 2480 x 3508", "+ isaret_boyu: int = 110", "+ baloncuk_yaricap: int = 32"],
        ["+ isaret_merkezleri(): ndarray", "+ baloncuk_merkezi(soru, sik)", "+ tum_merkezler(olcek)",
         "formu_ciz(tasarim, png, pdf) [modül]"], kalip="dataclass")
    puanlayici = sinif(ax, 120, 92, 48, "Puanlayici", ["- anahtar: CevapAnahtari"],
                       ["+ puanla(sonuc): PuanSonucu"])
    anahtar = sinif(ax, 120, 70, 48, "CevapAnahtari", ["+ cevaplar: list[str]"], [
        "+ csv_den_yukle(yol) «sınıf metodu»", "+ metinden(metin) «sınıf metodu»",
        "+ json_dan_yukle(yol) «sınıf metodu»", "+ csv_ye_yaz(yol)"], kalip="dataclass")
    puan = sinif(ax, 120, 36, 48, "PuanSonucu", [
        "+ dogru, yanlis: int", "+ bos, cift: int", "+ puan: float (100 üzerinden)",
        "+ soru_durumlari: list[str]"], [], kalip="dataclass")
    csvf = sinif(ax, 66, 42, 42, "puanlama modülü", [], ["+ sonuclari_csv_yaz(satirlar, yol)",
                                                       "+ csv_satiri(ad, sonuc, puan)"], kalip="fonksiyonlar")

    ok(ax, nokta(okuyucu, "alt"), nokta(form, "ust"), "birlesim", "kullanır", (6, 0), "1")
    ok(ax, nokta(okuyucu, "sag", 8), nokta(sonuc, "sol", 8), "bagimlilik", "«üretir»", (0, 2.0))
    ok(ax, nokta(puanlayici, "alt"), nokta(anahtar, "ust"), "toplama", "", (0, 0), "1")
    ok(ax, nokta(puanlayici, "sol"), nokta(sonuc, "sag", 9), "bagimlilik", "«okur»", (0, 2.0))
    # Puanlayici -> PuanSonucu: CevapAnahtari'nin sağından dolaşan kesikli ok
    y1 = (puanlayici["alt"] + puanlayici["ust"]) / 2
    y2 = (puan["alt"] + puan["ust"]) / 2
    ax.plot([168, 173, 173], [y1, y1, y2], ls="--", color="black", lw=1.3)
    ok(ax, (173, y2), (168, y2), "bagimlilik")
    ax.text(174, (y1 + y2) / 2, "«üretir»", rotation=90, va="center", fontsize=9, style="italic")
    ok(ax, nokta(arayuz, "alt"), nokta(okuyucu, "ust"), "iliski", "kullanır", (6, 0))
    ok(ax, (arayuz["x"] + arayuz["gen"], arayuz["alt"] + 3), (puanlayici["x"], puanlayici["ust"] - 3),
       "iliski", "kullanır", (0, 2))
    ok(ax, nokta(toplu, "alt"), nokta(puanlayici, "ust"), "iliski", "kullanır", (6, 0))
    ok(ax, nokta(toplu, "sol"), (okuyucu["x"] + okuyucu["gen"] - 4, okuyucu["ust"]), "iliski", "kullanır", (0, 2))
    ok(ax, nokta(sonuc, "alt"), nokta(csvf, "ust"), "bagimlilik", "«yazılır»", (7, 0))
    # açıklama
    ax.text(2, 1, "◆ birleşim   ◇ toplama   ──▶ ilişki/kullanır   - - ▷ bağımlılık", fontsize=9.5)
    _kaydet(fig, "sinif_diyagrami.png")


def _kaydet(fig, ad):
    fig.savefig(KLASOR / ad, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ===================================================================== ETKİNLİK
def etkinlik_diyagrami():
    fig, ax = tuval(120, 190)
    ax.text(60, 187, "Etkinlik Diyagramı — Fotoğraftan Puana", ha="center", fontsize=15, weight="bold")

    def eylem(x, y, metin, gen=46, renk="#E8F0FE"):
        ax.add_patch(FancyBboxPatch((x - gen / 2, y - 3.2), gen, 6.4, boxstyle="round,pad=0.3,rounding_size=2.5",
                                    fc=renk, ec="black", lw=1.2))
        ax.text(x, y, metin, ha="center", va="center", fontsize=9.5)

    def karar(x, y, metin, g=34, h=10):
        ax.add_patch(Polygon([(x, y + h / 2), (x + g / 2, y), (x, y - h / 2), (x - g / 2, y)], fc="#FFF8DC",
                             ec="black", lw=1.2))
        ax.text(x, y, metin, ha="center", va="center", fontsize=9)

    def cizgi(noktalar, etiket="", ey=None):
        xs, ys = zip(*noktalar)
        ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color="black", lw=1.2) if len(noktalar) > 2 else None
        ax.annotate("", xy=noktalar[-1], xytext=noktalar[-2],
                    arrowprops=dict(arrowstyle="-|>", lw=1.2, color="black", mutation_scale=14))
        if len(noktalar) > 2:
            pass
        if etiket:
            x, y = ey or noktalar[0]
            ax.text(x, y, etiket, fontsize=9, style="italic", color="#1A5E20" if etiket.startswith("[evet") else "#9A1B1B")

    X = 45
    ax.add_patch(plt.Circle((X, 180), 2, color="black"))
    akis = [(172, "Fotoğraf yükle / kamera ile çek"), (162, "Ön işleme: gri tonlama + Gauss (5x5)"),
            (152, "Uyarlamalı eşik + konturlar (köşe adayları)")]
    cizgi([(X, 178), (X, 175.5)])
    for i, (y, m) in enumerate(akis):
        eylem(X, y, m)
        if i < len(akis) - 1:
            cizgi([(X, y - 3.5), (X, akis[i + 1][0] + 3.5)])
    karar(X, 139, "4 köşe işareti\nbulundu mu?")
    cizgi([(X, 148.5), (X, 144)])
    # hayır dalı -> kâğıt konturu
    karar(88, 139, "Kâğıt konturu\n(dörtgen) var mı?", g=30)
    cizgi([(X + 17, 139), (73, 139)], "[hayır]", (X + 18, 140.5))
    # hayır -> hata ve bitiş
    ax.plot([103, 109], [139, 139], color="black", lw=1.2)
    eylem(109, 124, "Hata: okunamadı", gen=20, renk="#FDE2E1")
    cizgi([(109, 139), (109, 127.5)], "[hayır]", (110, 134))
    ax.add_patch(plt.Circle((109, 114), 2.2, fc="white", ec="black", lw=1.5))
    ax.add_patch(plt.Circle((109, 114), 1.3, color="black"))
    cizgi([(109, 120.5), (109, 116.4)])
    # evet dalları -> perspektif
    eylem(X, 124, "Perspektif düzelt (getPerspectiveTransform)")
    cizgi([(X, 134), (X, 127.5)], "[evet]", (X + 1, 130.5))
    ax.plot([88, 88, X + 16], [134, 131, 131], color="black", lw=1.2)
    ax.annotate("", xy=(X + 16, 127.6), xytext=(X + 16, 131),
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color="black", mutation_scale=14))
    ax.text(77, 132, "[evet] + uyarı", fontsize=9, style="italic", color="#1A5E20")
    akis2 = [(114, "Uyarlamalı eşik (ters) + morfolojik açma"),
             (104, "Baloncuk konturları: alan, en-boy, dairesellik")]
    cizgi([(X, 120.5), (X, 117.5)])
    eylem(X, 114, akis2[0][1])
    cizgi([(X, 110.5), (X, 107.5)])
    eylem(X, 104, akis2[1][1])
    karar(X, 91, "10 sütun x 10 satır\nkümesi tam mı?")
    cizgi([(X, 100.5), (X, 96)])
    eylem(18, 79, "Kontur sıralama", gen=28)
    eylem(76, 79, "Şablonla eşleştirme", gen=30)
    ax.plot([X - 17, 18], [91, 91], color="black", lw=1.2)
    cizgi([(18, 91), (18, 82.5)], "[evet]", (20, 87))
    ax.plot([X + 17, 76], [91, 91], color="black", lw=1.2)
    cizgi([(76, 91), (76, 82.5)], "[hayır]", (78, 87))
    eylem(X, 67, "Her baloncukta doluluk oranı (beyaz piksel / alan)")
    ax.plot([18, 18, X], [75.5, 72, 72], color="black", lw=1.2)
    ax.plot([76, 76, X], [75.5, 72, 72], color="black", lw=1.2)
    cizgi([(X, 72), (X, 70.5)])
    # Soru döngüsü
    karar(X, 55, "en yüksek oran\n< eşik (0,45)?")
    cizgi([(X, 63.5), (X, 60)])
    eylem(98, 55, "BOŞ + uyarı", gen=22, renk="#FFE9CC")
    cizgi([(X + 17, 55), (87, 55)], "[evet]", (X + 18, 56.5))
    karar(X, 41, "ikinci en yüksek\n≥ eşik?")
    cizgi([(X, 50), (X, 46)], "[hayır]", (X + 1, 47.6))
    eylem(98, 41, "ÇİFT + uyarı", gen=22, renk="#FFE9CC")
    cizgi([(X + 17, 41), (87, 41)], "[evet]", (X + 18, 42.5))
    eylem(X, 29, "İşaretli şık = en yüksek oranlı şık")
    cizgi([(X, 36), (X, 32.5)], "[hayır]", (X + 1, 34))
    ax.text(5, 48, "her soru\niçin\n(20 kez)", fontsize=9, style="italic", ha="center")
    ax.add_patch(Rectangle((11, 24.5), 100, 38, fill=False, ls=":", lw=1.2))
    eylem(X, 17, "Anahtarla karşılaştır → doğru/yanlış/boş/çift, puan")
    ax.plot([109, 112, 112, X], [55, 55, 22, 22], color="black", lw=1.0)
    ax.plot([109, 112], [41, 41], color="black", lw=1.0)
    cizgi([(X, 25.5), (X, 20.5)])
    eylem(X, 7, "Sonucu göster + CSV'ye yaz")
    cizgi([(X, 13.5), (X, 10.5)])
    ax.add_patch(plt.Circle((X + 30, 7), 2.2, fc="white", ec="black", lw=1.5))
    ax.add_patch(plt.Circle((X + 30, 7), 1.3, color="black"))
    cizgi([(X + 23.3, 7), (X + 27.6, 7)])
    _kaydet(fig, "etkinlik_diyagrami.png")


# ============================================================== KULLANIM DURUMU
def kullanim_durumu():
    fig, ax = tuval(140, 100)
    ax.text(70, 97, "Kullanım Durumu Diyagramı", ha="center", fontsize=15, weight="bold")

    def aktor(x, y, ad):
        ax.add_patch(plt.Circle((x, y + 9), 2.2, fill=False, lw=1.5))
        ax.plot([x, x], [y + 6.8, y], color="black", lw=1.5)
        ax.plot([x - 4, x + 4], [y + 4.5, y + 4.5], color="black", lw=1.5)
        ax.plot([x, x - 3.5], [y, y - 5], color="black", lw=1.5)
        ax.plot([x, x + 3.5], [y, y - 5], color="black", lw=1.5)
        ax.text(x, y - 8, ad, ha="center", fontsize=11, weight="bold")
        return x + 4, y + 3

    ax.add_patch(Rectangle((30, 4), 106, 88, fill=False, lw=1.6))
    ax.text(83, 88.5, "Optik Okuyucu Sistemi", ha="center", fontsize=12, weight="bold")
    durumlar = {
        "form": (58, 78, "Boş form oluştur / indir"),
        "anahtar": (58, 63, "Cevap anahtarı gir"),
        "tek": (58, 45, "Tek kâğıt oku"),
        "toplu": (58, 27, "Klasör / çoklu toplu oku"),
        "csv": (58, 12, "Sonuçları CSV indir"),
        "csvyukle": (112, 72, "Anahtarı CSV'den yükle"),
        "kamera": (112, 56, "Kamera ile çek"),
        "puanla": (112, 38, "Kâğıdı puanla"),
        "uyari": (112, 20, "Boş/çift uyarısı göster"),
    }
    for _, (x, y, m) in durumlar.items():
        ax.add_patch(Ellipse((x, y), 40, 9, fc="#E8F0FE", ec="black", lw=1.2))
        ax.text(x, y, m, ha="center", va="center", fontsize=9.5)
    el, gov = aktor(12, 45, "Öğretmen")
    for k in ("form", "anahtar", "tek", "toplu", "csv"):
        x, y, _ = durumlar[k]
        ax.plot([el, x - 20], [gov, y], color="black", lw=1.1)

    def bag(a, b, kalip):
        (x1, y1, _), (x2, y2, _) = durumlar[a], durumlar[b]
        p1 = (x1 + 20, y1) if x2 > x1 else (x1 - 20, y1)
        p2 = (x2 - 20, y2) if x2 > x1 else (x2 + 20, y2)
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="-|>", ls="--", lw=1.1, color="black",
                                                          mutation_scale=13, fc="white"))
        ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 1.5, kalip, ha="center", fontsize=8.5, style="italic",
                bbox=dict(fc="white", ec="none", pad=0.3))

    # extend: ok, genişleten durumdan temel duruma
    ax.annotate("", xy=(78, 63), xytext=(92, 71), arrowprops=dict(arrowstyle="-|>", ls="--", lw=1.1,
                                                                  mutation_scale=13, fc="white"))
    ax.text(85, 68.8, "«extend»", fontsize=8.5, style="italic", ha="center", bbox=dict(fc="white", ec="none", pad=0.3))
    ax.annotate("", xy=(78, 46), xytext=(92, 55), arrowprops=dict(arrowstyle="-|>", ls="--", lw=1.1,
                                                                  mutation_scale=13, fc="white"))
    ax.text(85, 52.3, "«extend»", fontsize=8.5, style="italic", ha="center", bbox=dict(fc="white", ec="none", pad=0.3))
    bag("tek", "puanla", "«include»")
    bag("toplu", "puanla", "«include»")
    bag("tek", "uyari", "«include»")
    _kaydet(fig, "kullanim_durumu_diyagrami.png")


# ==================================================================== SIRALAMA
def siralama_diyagrami():
    fig, ax = tuval(150, 120)
    ax.text(75, 117, "Sıralama Diyagramı — Tek kâğıt okuma", ha="center", fontsize=15, weight="bold")
    katilimcilar = ["Öğretmen", "arayuz.py", "OptikOkuyucu", "Puanlayici", "puanlama\n(CSV)"]
    xs = [13, 44, 78, 112, 137]
    for x, k in zip(xs, katilimcilar):
        ax.add_patch(Rectangle((x - 11, 105), 22, 7, fc="#E8F0FE", ec="black", lw=1.2))
        ax.text(x, 108.5, k, ha="center", va="center", fontsize=9.5, weight="bold")
        ax.plot([x, x], [105, 3], ls="--", color="gray", lw=1)
    y = [100]

    def mesaj(a, b, metin, donus=False):
        x1, x2 = xs[a], xs[b]
        yy = y[0]
        if a == b:
            ax.plot([x1, x1 + 8, x1 + 8, x1 + 0.5], [yy, yy, yy - 2.5, yy - 2.5], color="black", lw=1)
            ax.annotate("", xy=(x1 + 0.5, yy - 2.5), xytext=(x1 + 3, yy - 2.5),
                        arrowprops=dict(arrowstyle="-|>", lw=1, color="black", mutation_scale=10))
            ax.text(x1 + 9, yy - 1.2, metin, fontsize=9, va="center")
            y[0] -= 6
            return
        ax.annotate("", xy=(x2, yy), xytext=(x1, yy),
                    arrowprops=dict(arrowstyle="-|>" if not donus else "->", ls="--" if donus else "-", lw=1.1,
                                    color="black", mutation_scale=12))
        ax.text((x1 + x2) / 2 + (6 if abs(x1 - x2) > 60 else 0), yy + 1.4, metin, ha="center", fontsize=9,
                style="italic" if donus else "normal", bbox=dict(fc="white", ec="none", pad=0.2), zorder=4)
        y[0] -= 6

    mesaj(0, 1, "fotoğraf yükle")
    mesaj(1, 2, "oku(goruntu)")
    ax.add_patch(Rectangle((xs[2] - 1, 45), 2, 49, fc="white", ec="black", zorder=3))
    for m in ["on_isle()", "kose_isaretlerini_bul()", "perspektif_duzelt()", "esikle()", "baloncuklari_bul()",
              "doluluk_oranlari()", "isaretleri_coz()"]:
        mesaj(2, 2, m)
    mesaj(2, 1, "OkumaSonucu", donus=True)
    mesaj(1, 3, "puanla(sonuc)")
    mesaj(3, 1, "PuanSonucu", donus=True)
    mesaj(1, 2, "sonucu_ciz(sonuc, anahtar)")
    mesaj(1, 0, "puan + işaretli görüntü + uyarılar", donus=True)
    mesaj(0, 1, "CSV indir")
    mesaj(1, 4, "sonuclari_csv_yaz()")
    _kaydet(fig, "siralama_diyagrami.png")


if __name__ == "__main__":
    sinif_diyagrami()
    etkinlik_diyagrami()
    kullanim_durumu()
    siralama_diyagrami()
    print("UML PNG'leri docs/uml/ klasörüne yazıldı.")
