"""README ve rapor için görselleri ve demo GIF'i üretir.

Çalıştırma (proje kökünden):  python docs/gorsel_uret.py
"""
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
from optik import CevapAnahtari, OptikOkuyucu, Puanlayici  # noqa: E402
from optik.form import yazi_tipi  # noqa: E402

GORSEL = KOK / "docs" / "gorseller"
GORSEL.mkdir(parents=True, exist_ok=True)
okuyucu = OptikOkuyucu()
anahtar = CevapAnahtari.csv_den_yukle(KOK / "ornekler" / "cevap_anahtari.csv")


def rgb(g):
    return cv2.cvtColor(g, cv2.COLOR_GRAY2RGB) if g.ndim == 2 else cv2.cvtColor(g, cv2.COLOR_BGR2RGB)


# 1) Adım adım görsel (eğik örnek)
ornek = KOK / "ornekler" / "kagitlar" / "ogrenci_04_egik.jpg"
s = okuyucu.oku(cv2.imread(str(ornek)))
p = Puanlayici(anahtar).puanla(s)
sonuc_resmi = okuyucu.sonucu_ciz(s, anahtar.cevaplar)
adimlar = [("1. Fotoğraf", s.ara_goruntuler["1_orijinal"]), ("2. Gri + Gauss", s.ara_goruntuler["2_on_isleme"]),
           ("3. Köşe işaretleri", s.ara_goruntuler["3_koseler"]),
           ("4. Perspektif düzeltme", s.ara_goruntuler["4_duzeltilmis"]),
           ("5. Uyarlamalı eşik", s.ara_goruntuler["5_esik"]),
           ("6. Baloncuk konturları", s.ara_goruntuler["6_baloncuklar"]),
           (f"7. Sonuç: {p.puan:.0f} puan", sonuc_resmi)]
fig, axs = plt.subplots(1, 7, figsize=(28, 6))
for ax, (ad, g) in zip(axs, adimlar):
    ax.imshow(rgb(g))
    ax.set_title(ad, fontsize=15)
    ax.axis("off")
plt.tight_layout()
plt.savefig(GORSEL / "adim_adim.png", dpi=80)
plt.close()
for i, (ad, g) in enumerate(adimlar, 1):
    cv2.imwrite(str(GORSEL / f"adim_{i}.jpg"), cv2.resize(g, None, fx=0.5, fy=0.5) if g.shape[0] > 1500
                else g, [cv2.IMWRITE_JPEG_QUALITY, 85])

# 2) Demo GIF: her kare bir adım, altında başlık
kareler = []
for ad, g in adimlar:
    r = rgb(g)
    olcek = 700 / r.shape[0]
    r = cv2.resize(r, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA)
    tuval = Image.new("RGB", (560, 760), "white")
    im = Image.fromarray(r)
    tuval.paste(im, ((560 - im.width) // 2, 0))
    ImageDraw.Draw(tuval).text((280, 732), ad, font=yazi_tipi(26), fill="black", anchor="mm")
    kareler.append(tuval)
kareler[0].save(KOK / "docs" / "demo.gif", save_all=True, append_images=kareler[1:],
                duration=[1400] * (len(kareler) - 1) + [3000], loop=0, optimize=True)

# 3) Başarısız / zor örnekler paneli
zorlar = sorted((KOK / "ornekler" / "zor").glob("*.jpg"))
fig, axs = plt.subplots(2, len(zorlar), figsize=(5 * len(zorlar), 12))
for j, z in enumerate(zorlar):
    sz = okuyucu.oku(cv2.imread(str(z)))
    axs[0, j].imshow(rgb(sz.ara_goruntuler["3_koseler"]))
    axs[0, j].set_title(z.stem.replace("zor_", ""), fontsize=15)
    if sz.basarili:
        alt = okuyucu.sonucu_ciz(sz, anahtar.cevaplar)
        baslik = f"yöntem: {sz.yontem}\nboş: {len(sz.bos_sorular)}  çift: {len(sz.cift_sorular)}"
    else:
        alt = np.full((400, 300, 3), 255, np.uint8)
        baslik = "OKUNAMADI\n" + sz.hata[:40]
    axs[1, j].imshow(rgb(alt))
    axs[1, j].set_title(baslik, fontsize=12)
    for a in axs[:, j]:
        a.axis("off")
plt.tight_layout()
plt.savefig(GORSEL / "zor_ornekler.png", dpi=70)
plt.close()

# 4) Otsu - uyarlamalı eşik karşılaştırması (gölgeli örnek)
g = okuyucu.oku(cv2.imread(str(KOK / "ornekler" / "kagitlar" / "ogrenci_09_golgeli.jpg")))
duz_gri = okuyucu.on_isle(g.ara_goruntuler["4_duzeltilmis"])
fig, axs = plt.subplots(1, 3, figsize=(15, 7))
for ax, (ad, im) in zip(axs, [("Düzeltilmiş (gölgeli)", duz_gri), ("Otsu (genel eşik)", okuyucu.esikle(duz_gri, "otsu")),
                              ("Uyarlamalı eşik", okuyucu.esikle(duz_gri))]):
    ax.imshow(im, cmap="gray")
    ax.set_title(ad, fontsize=15)
    ax.axis("off")
plt.tight_layout()
plt.savefig(GORSEL / "otsu_uyarlamali.png", dpi=70)
plt.close()
print("Görseller docs/gorseller/ ve docs/demo.gif yazıldı.")
