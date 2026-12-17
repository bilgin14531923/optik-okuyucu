"""Optik form tasarımı ve basılabilir boş form çizimi.

Form A4 boyutunda, 300 dpi çözünürlükte (2480 x 3508 piksel) tasarlanır.
Dört köşede dolu siyah kare işaret vardır; okuyucu bu işaretleri bularak
fotoğraftaki perspektif bozulmasını düzeltir.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def yazi_tipi(boyut: int) -> ImageFont.FreeTypeFont:
    """Türkçe harfleri gösterebilen bir yazı tipi döndürür (DejaVu Sans)."""
    try:
        from matplotlib import font_manager
        yol = font_manager.findfont("DejaVu Sans")
        return ImageFont.truetype(yol, boyut)
    except Exception:  # yazı tipi bulunamazsa PIL'in varsayılanı
        return ImageFont.load_default()


@dataclass
class FormTasarimi:
    """Optik formun tüm ölçüleri (piksel, 300 dpi A4)."""

    soru_sayisi: int = 20
    sik_sayisi: int = 5
    sutun_sayisi: int = 2
    genislik: int = 2480           # A4, 300 dpi
    yukseklik: int = 3508
    isaret_boyu: int = 110         # köşe işaretinin kenar uzunluğu
    isaret_payi: int = 90          # işaretin sayfa kenarına uzaklığı
    baloncuk_yaricap: int = 32
    halka_kalinlik: int = 6
    sik_araligi: int = 110         # aynı sorudaki iki şık merkezi arası
    satir_araligi: int = 200       # iki soru satırı arası
    ilk_satir_y: int = 900
    sutun_baslangic_x: tuple = (560, 1560)   # her sütunun A şıkkı merkezi
    baslik: str = "OPTİK CEVAP FORMU"

    @property
    def harfler(self) -> list[str]:
        return [chr(ord("A") + i) for i in range(self.sik_sayisi)]

    @property
    def soru_per_sutun(self) -> int:
        return int(np.ceil(self.soru_sayisi / self.sutun_sayisi))

    def isaret_merkezleri(self) -> np.ndarray:
        """Dört köşe işaretinin merkezleri: sol-üst, sağ-üst, sağ-alt, sol-alt."""
        p, b = self.isaret_payi, self.isaret_boyu
        y, g = self.yukseklik, self.genislik
        m = p + b / 2
        return np.array([[m, m], [g - m, m], [g - m, y - m], [m, y - m]], dtype=np.float32)

    def baloncuk_merkezi(self, soru: int, sik: int) -> tuple[int, int]:
        """soru: 0'dan başlar, sik: 0=A ... 4=E. Dönüş (x, y)."""
        sutun = soru // self.soru_per_sutun
        satir = soru % self.soru_per_sutun
        x = self.sutun_baslangic_x[sutun] + sik * self.sik_araligi
        y = self.ilk_satir_y + satir * self.satir_araligi
        return int(x), int(y)

    def tum_merkezler(self, olcek: float = 1.0) -> np.ndarray:
        """(soru_sayisi, sik_sayisi, 2) boyutlu merkez dizisi."""
        m = np.zeros((self.soru_sayisi, self.sik_sayisi, 2), dtype=np.float32)
        for s in range(self.soru_sayisi):
            for k in range(self.sik_sayisi):
                m[s, k] = self.baloncuk_merkezi(s, k)
        return m * olcek


def formu_ciz(tasarim: FormTasarimi | None = None, png_yolu: str | Path | None = None,
              pdf_yolu: str | Path | None = None) -> Image.Image:
    """Basılabilir boş optik formu çizer; istenirse PNG ve PDF olarak kaydeder."""
    t = tasarim or FormTasarimi()
    resim = Image.new("L", (t.genislik, t.yukseklik), 255)
    c = ImageDraw.Draw(resim)

    # 1) Dört köşe işareti (dolu siyah kare)
    p, b = t.isaret_payi, t.isaret_boyu
    for x0, y0 in [(p, p), (t.genislik - p - b, p), (t.genislik - p - b, t.yukseklik - p - b),
                   (p, t.yukseklik - p - b)]:
        c.rectangle([x0, y0, x0 + b, y0 + b], fill=0)

    # 2) Başlık ve öğrenci bilgisi satırları
    c.text((t.genislik / 2, 330), t.baslik, font=yazi_tipi(90), fill=0, anchor="mm")
    f_bilgi = yazi_tipi(54)
    c.text((300, 520), "Ad Soyad:", font=f_bilgi, fill=0, anchor="lm")
    c.line([(600, 550), (1500, 550)], fill=0, width=4)
    c.text((1580, 520), "No:", font=f_bilgi, fill=0, anchor="lm")
    c.line([(1700, 550), (2180, 550)], fill=0, width=4)
    c.text((t.genislik / 2, 680), "Her soru için yalnız BİR şıkkı koyu kalemle tamamen doldurunuz.",
           font=yazi_tipi(40), fill=80, anchor="mm")

    # 3) Sütun başlıkları (A B C D E) ve baloncuklar
    f_harf = yazi_tipi(44)
    f_no = yazi_tipi(48)
    r, k = t.baloncuk_yaricap, t.halka_kalinlik
    for sutun in range(t.sutun_sayisi):
        for sik, harf in enumerate(t.harfler):
            x = t.sutun_baslangic_x[sutun] + sik * t.sik_araligi
            c.text((x, t.ilk_satir_y - 100), harf, font=f_harf, fill=0, anchor="mm")
    for s in range(t.soru_sayisi):
        x0, y0 = t.baloncuk_merkezi(s, 0)
        c.text((x0 - 90, y0), f"{s + 1}.", font=f_no, fill=0, anchor="rm")
        for sik in range(t.sik_sayisi):
            x, y = t.baloncuk_merkezi(s, sik)
            c.ellipse([x - r, y - r, x + r, y + r], outline=0, width=k)

    # 4) Alt bilgi
    c.text((t.genislik / 2, t.yukseklik - 260), "Görüntü İşleme Teknikleri - Optik Okuyucu Projesi",
           font=yazi_tipi(36), fill=120, anchor="mm")

    if png_yolu:
        Path(png_yolu).parent.mkdir(parents=True, exist_ok=True)
        resim.save(png_yolu, dpi=(300, 300))
    if pdf_yolu:
        Path(pdf_yolu).parent.mkdir(parents=True, exist_ok=True)
        resim.convert("RGB").save(pdf_yolu, "PDF", resolution=300.0)
    return resim


if __name__ == "__main__":
    formu_ciz(png_yolu="ornekler/bos_form.png", pdf_yolu="ornekler/bos_form.pdf")
    print("Boş form ornekler/ klasörüne yazıldı.")
