"""Komut satırından toplu okuma.

Kullanım:
    python toplu_oku.py ornekler/kagitlar --anahtar ornekler/cevap_anahtari.csv --cikti sonuclar.csv
"""
import argparse
from pathlib import Path

import cv2

from optik import CevapAnahtari, OptikOkuyucu, Puanlayici, sonuclari_csv_yaz

UZANTILAR = {".jpg", ".jpeg", ".png", ".bmp"}


def klasoru_oku(klasor, anahtar_yolu=None, cikti="sonuclar.csv"):
    okuyucu = OptikOkuyucu()
    puanlayici = Puanlayici(CevapAnahtari.csv_den_yukle(anahtar_yolu)) if anahtar_yolu else None
    satirlar = []
    for dosya in sorted(Path(klasor).iterdir()):
        if dosya.suffix.lower() not in UZANTILAR:
            continue
        sonuc = okuyucu.oku(cv2.imread(str(dosya)))
        puan = puanlayici.puanla(sonuc) if (puanlayici and sonuc.basarili) else None
        satirlar.append((dosya.name, sonuc, puan))
        durum = f"puan {puan.puan:6.1f}" if puan else ("okundu" if sonuc.basarili else "OKUNAMADI")
        print(f"{dosya.name:35s} {durum}  uyarı: {len(sonuc.uyarilar)}  ({sonuc.sure_ms:.0f} ms)")
    yol = sonuclari_csv_yaz(satirlar, cikti, okuyucu.tasarim.soru_sayisi)
    print(f"\n{len(satirlar)} kâğıt okundu, sonuçlar: {yol}")
    return satirlar


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Klasördeki tüm optik formları okur ve CSV'ye yazar.")
    ap.add_argument("klasor", help="Fotoğrafların bulunduğu klasör")
    ap.add_argument("--anahtar", help="Cevap anahtarı CSV (soru,cevap)")
    ap.add_argument("--cikti", default="sonuclar.csv", help="Çıktı CSV dosyası")
    a = ap.parse_args()
    klasoru_oku(a.klasor, a.anahtar, a.cikti)
