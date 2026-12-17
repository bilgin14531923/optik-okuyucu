"""Gerçek telefon fotoğraflarını okur, sonuç görüntülerini ve özeti kaydeder.

Kullanım: python gercek_deneme/gercek_oku.py <fotoğraf klasörü>
"""
import sys
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
from optik.okuyucu import OptikOkuyucu  # noqa: E402

kaynak = Path(sys.argv[1])
cikti = Path(__file__).resolve().parent / "fotolar_sonuc"
cikti.mkdir(exist_ok=True)
okuyucu = OptikOkuyucu()
satirlar = []
for i, yol in enumerate(sorted(kaynak.glob("*.jp*g")), 1):
    resim = cv2.imdecode(np.fromfile(str(yol), np.uint8), cv2.IMREAD_COLOR)
    s = okuyucu.oku(resim)
    ad = f"gercek_{i}"
    cv2.imwrite(str(cikti / f"{ad}_foto.jpg"), resim)
    if s.basarili:
        cv2.imwrite(str(cikti / f"{ad}_sonuc.jpg"), okuyucu.sonucu_ciz(s))
    cevap = " ".join(c if c else "-" for c in s.cevaplar) if s.basarili else ""
    satirlar.append(f"{ad};{yol.name};{resim.shape[1]}x{resim.shape[0]};{s.basarili};{s.yontem};"
                    f"{len(s.bos_sorular)};{len(s.cift_sorular)};{cevap};{s.hata}")
(cikti / "ozet.csv").write_text("ad;dosya;boyut;basarili;yontem;bos;cift;cevaplar;hata\n"
                                 + "\n".join(satirlar) + "\n", encoding="utf-8-sig")
print("\n".join(satirlar))
