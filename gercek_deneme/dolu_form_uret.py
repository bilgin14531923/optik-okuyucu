"""Gerçek fotoğraf denemesi için 5 adet önceden doldurulmuş form üretir.

Formlar basılır (ya da ekranda açılır), telefonla fotoğrafı çekilir ve arayüze
yüklenir. Doğru cevaplar `dolu_formlar_cevaplar.csv` içindedir.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from optik.form import FormTasarimi  # noqa: E402
from optik.ornek_uret import formu_doldur, rastgele_cevaplar  # noqa: E402

klasor = Path(__file__).resolve().parent
tasarim = FormTasarimi()
rng = np.random.default_rng(2026)
sayfalar, satirlar = [], ["kagit;" + ";".join(f"S{i + 1}" for i in range(tasarim.soru_sayisi))]
for n in range(1, 6):
    cevaplar = rastgele_cevaplar(rng, tasarim, bos_olasiligi=0.05, cift_olasiligi=0.05)
    resim = Image.fromarray(formu_doldur(cevaplar, rng, tasarim)).convert("RGB")
    resim.save(klasor / f"dolu_form_{n}.png")
    sayfalar.append(resim)
    satirlar.append(f"dolu_form_{n};" + ";".join(c if c else "-" for c in cevaplar))
sayfalar[0].save(klasor / "dolu_formlar_basilacak.pdf", save_all=True,
                 append_images=sayfalar[1:], resolution=300)
(klasor / "dolu_formlar_cevaplar.csv").write_text("\n".join(satirlar) + "\n", encoding="utf-8-sig")
print("5 form hazır:", klasor)
