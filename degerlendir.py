"""Sentetik veri üzerinde okuma doğruluğunu ölçer.

Her profil için N kâğıt üretir (bellekte), okur ve gerçek cevaplarla karşılaştırır.
Sonuçları docs/sonuclar.json ve docs/sonuc_tablosu.md dosyalarına yazar.

Kullanım:  python degerlendir.py [kagit_sayisi]
"""
import json
import sys
from pathlib import Path

import numpy as np

from optik import OptikOkuyucu
from optik.okuyucu import BOS, CIFT
from optik.ornek_uret import PROFILLER, ZOR_PROFILLER, ornek_kagit


def beklenen(c: str) -> str:
    return BOS if c == "" else (CIFT if len(c) > 1 else c)


def profil_olc(okuyucu, ad, profil, n, tohum):
    rng = np.random.default_rng(tohum)
    kagit_dogru, soru_dogru, soru_top, sureler, okunamayan = 0, 0, 0, [], 0
    bos_cift_dogru, bos_cift_top = 0, 0
    oranlar_dolu, oranlar_bos = [], []
    kose_isareti = 0
    for _ in range(n):
        foto, gercek = ornek_kagit(rng, profil, bos=0.05, cift=0.05)
        s = okuyucu.oku(foto)
        sureler.append(s.sure_ms)
        if not s.basarili:
            okunamayan += 1
            soru_top += len(gercek)
            continue
        kose_isareti += s.yontem == "kose_isareti"
        dogrular = [s.cevaplar[i] == beklenen(g) for i, g in enumerate(gercek)]
        soru_dogru += sum(dogrular)
        soru_top += len(gercek)
        kagit_dogru += all(dogrular)
        for i, g in enumerate(gercek):
            if len(g) != 1:
                bos_cift_top += 1
                bos_cift_dogru += dogrular[i]
            for k, harf in enumerate(okuyucu.tasarim.harfler):
                (oranlar_dolu if harf in g else oranlar_bos).append(float(s.oranlar[i, k]))
    return dict(profil=ad, kagit=n, okunamayan=okunamayan, kose_isareti_bulunan=kose_isareti,
                kagit_dogrulugu=round(100 * kagit_dogru / n, 1),
                soru_dogrulugu=round(100 * soru_dogru / soru_top, 2),
                bos_cift_tespiti=f"{bos_cift_dogru}/{bos_cift_top}",
                ort_sure_ms=round(float(np.mean(sureler)), 1),
                dolu_oran_min=round(min(oranlar_dolu), 3) if oranlar_dolu else None,
                bos_oran_max=round(max(oranlar_bos), 3) if oranlar_bos else None)


def main(n=20):
    okuyucu = OptikOkuyucu()
    sonuclar = {"normal": [], "zor": []}
    for i, (ad, p) in enumerate(PROFILLER.items()):
        sonuclar["normal"].append(profil_olc(okuyucu, ad, p, n, 100 + i))
        print(sonuclar["normal"][-1])
    for i, (ad, p) in enumerate(ZOR_PROFILLER.items()):
        sonuclar["zor"].append(profil_olc(okuyucu, ad, p, max(n // 2, 5), 200 + i))
        print(sonuclar["zor"][-1])
    Path("docs").mkdir(exist_ok=True)
    Path("docs/sonuclar.json").write_text(json.dumps(sonuclar, indent=2, ensure_ascii=False), encoding="utf-8")
    satir = ["| Profil | Kâğıt | Okunamayan | Kâğıt doğruluğu (%) | Soru doğruluğu (%) | Boş/çift tespiti | "
             "Köşe işaretiyle | Süre (ms/kâğıt) | En düşük dolu oran | En yüksek boş oran |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for grup in ("normal", "zor"):
        for r in sonuclar[grup]:
            satir.append(f"| {r['profil']}{' (zor)' if grup == 'zor' else ''} | {r['kagit']} | {r['okunamayan']} | "
                         f"{r['kagit_dogrulugu']} | {r['soru_dogrulugu']} | {r['bos_cift_tespiti']} | {r['kose_isareti_bulunan']} | "
                         f"{r['ort_sure_ms']} | {r['dolu_oran_min']} | {r['bos_oran_max']} |")
    Path("docs/sonuc_tablosu.md").write_text("\n".join(satir) + "\n", encoding="utf-8")
    print("docs/sonuclar.json ve docs/sonuc_tablosu.md yazıldı.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
