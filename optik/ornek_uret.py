"""Sentetik test verisi üretici.

1) Boş formu verilen cevaplarla "kalemle" doldurur (hafif düzensiz dolgu).
2) Telefonla çekilmiş fotoğraf benzetimi yapar: perspektif, döndürme, ölçek,
   ışık gradyanı, gölge, karanlık, Gauss gürültü, bulanıklık, JPEG sıkıştırma,
   masa dokusu arka planı.
"""
from __future__ import annotations

import csv
from pathlib import Path

import cv2
import numpy as np

from .form import FormTasarimi, formu_ciz

# Fotoğraf koşulu profilleri
PROFILLER = {
    "kolay":    dict(egim=0.02, aci=3,  isik=0.15, golge=0.0, karanlik=1.0,  gurultu=3,  bulaniklik=0, jpeg=90),
    "egik":     dict(egim=0.10, aci=12, isik=0.20, golge=0.0, karanlik=1.0,  gurultu=4,  bulaniklik=0, jpeg=85),
    "karanlik": dict(egim=0.04, aci=5,  isik=0.25, golge=0.0, karanlik=0.45, gurultu=8,  bulaniklik=0, jpeg=80),
    "golgeli":  dict(egim=0.05, aci=6,  isik=0.20, golge=0.55, karanlik=1.0, gurultu=4,  bulaniklik=0, jpeg=85),
    "bulanik":  dict(egim=0.04, aci=5,  isik=0.15, golge=0.0, karanlik=1.0,  gurultu=4,  bulaniklik=7, jpeg=75),
}
# Bilerek zorlaştırılmış (başarısızlık sınırını görmek için) profiller
ZOR_PROFILLER = {
    "asiri_egim":     dict(egim=0.30, aci=35, isik=0.20, golge=0.0, karanlik=1.0, gurultu=4, bulaniklik=0, jpeg=85),
    "kose_kapali":    dict(egim=0.04, aci=4,  isik=0.15, golge=0.0, karanlik=1.0, gurultu=3, bulaniklik=0, jpeg=85,
                           kose_kapat=True),
    "hafif_kalem":    dict(egim=0.03, aci=3,  isik=0.15, golge=0.0, karanlik=1.0, gurultu=3, bulaniklik=0, jpeg=85,
                           kalem_tonu=215),
    "asiri_karanlik": dict(egim=0.04, aci=5,  isik=0.30, golge=0.0, karanlik=0.12, gurultu=10, bulaniklik=3, jpeg=70),
    "cok_bulanik":    dict(egim=0.04, aci=5,  isik=0.15, golge=0.0, karanlik=1.0, gurultu=4, bulaniklik=31, jpeg=70),
}


def rastgele_cevaplar(rng: np.random.Generator, tasarim: FormTasarimi, bos_olasiligi=0.0,
                      cift_olasiligi=0.0) -> list[str]:
    """Her soru için 'A'..'E', boş için '' ve çift için 'AC' gibi iki harf döndürür."""
    cevaplar = []
    for _ in range(tasarim.soru_sayisi):
        u = rng.random()
        if u < bos_olasiligi:
            cevaplar.append("")
        elif u < bos_olasiligi + cift_olasiligi:
            iki = rng.choice(tasarim.sik_sayisi, 2, replace=False)
            cevaplar.append("".join(sorted(tasarim.harfler[i] for i in iki)))
        else:
            cevaplar.append(tasarim.harfler[rng.integers(tasarim.sik_sayisi)])
    return cevaplar


def formu_doldur(cevaplar: list[str], rng: np.random.Generator, tasarim: FormTasarimi | None = None,
                 kalem_tonu: int = 45) -> np.ndarray:
    """Boş formu, cevaplardaki baloncukları kalemle karalanmış gibi doldurur (gri görüntü)."""
    t = tasarim or FormTasarimi()
    resim = np.array(formu_ciz(t))
    r = t.baloncuk_yaricap
    for s, cevap in enumerate(cevaplar):
        for harf in cevap:
            x, y = t.baloncuk_merkezi(s, t.harfler.index(harf))
            x += int(rng.integers(-3, 4))
            y += int(rng.integers(-3, 4))
            ton = int(np.clip(kalem_tonu + rng.integers(-15, 16), 0, 255))
            eks = (int(r * rng.uniform(0.85, 1.0)), int(r * rng.uniform(0.85, 1.0)))
            cv2.ellipse(resim, (x, y), eks, float(rng.uniform(0, 180)), 0, 360, ton, -1, cv2.LINE_AA)
            # kalem çizgisi dokusu: birkaç rastgele açık/koyu çizik
            for _ in range(6):
                p1 = (x + int(rng.integers(-r, r)), y + int(rng.integers(-r // 2, r // 2)))
                p2 = (x + int(rng.integers(-r, r)), y + int(rng.integers(-r // 2, r // 2)))
                cv2.line(resim, p1, p2, int(min(255, ton + rng.integers(20, 60))), 2, cv2.LINE_AA)
    return resim


def masa_dokusu(boyut: tuple[int, int], rng: np.random.Generator) -> np.ndarray:
    """Ahşap masa benzeri arka plan (BGR)."""
    h, w = boyut
    gurultu = rng.normal(0, 1, (h // 8, w // 8)).astype(np.float32)
    gurultu = cv2.resize(cv2.GaussianBlur(gurultu, (0, 0), 3), (w, h))
    damar = np.sin(np.linspace(0, rng.uniform(20, 40), w))[None, :] * 0.5 + gurultu
    taban = np.array([rng.uniform(40, 90), rng.uniform(70, 120), rng.uniform(110, 160)], np.float32)
    arka = taban[None, None, :] + damar[..., None] * 18
    return np.clip(arka, 0, 255).astype(np.uint8)


def fotograf_benzet(form_gri: np.ndarray, rng: np.random.Generator, egim=0.03, aci=5, isik=0.15,
                    golge=0.0, karanlik=1.0, gurultu=3, bulaniklik=0, jpeg=85, kose_kapat=False,
                    **_) -> np.ndarray:
    """Düz form görüntüsünü, telefonla çekilmiş fotoğraf gibi gösterir (BGR döner)."""
    kagit = cv2.cvtColor(form_gri, cv2.COLOR_GRAY2BGR).astype(np.float32)
    kagit *= np.array([0.93, 0.97, 1.0], np.float32)        # hafif sarımsı kâğıt
    if kose_kapat:   # sağ-üst köşe işaretinin üstüne parmak/kâğıt parçası gelmiş gibi
        t = FormTasarimi()
        x0 = t.genislik - t.isaret_payi - t.isaret_boyu - 40
        cv2.rectangle(kagit, (x0, 0), (t.genislik, t.isaret_payi + t.isaret_boyu + 60), (235, 240, 245), -1)
    kagit = np.clip(kagit, 0, 255).astype(np.uint8)

    H, W = 2000, 1500                                          # fotoğraf boyutu
    h, w = kagit.shape[:2]
    olcek = rng.uniform(0.75, 0.85) * min(W / w, H / h)
    kw, kh = w * olcek, h * olcek
    merkez = np.array([W / 2, H / 2]) + rng.uniform(-30, 30, 2)
    koseler = np.array([[-kw / 2, -kh / 2], [kw / 2, -kh / 2], [kw / 2, kh / 2], [-kw / 2, kh / 2]])
    a = np.deg2rad(rng.uniform(-aci, aci))
    dondur = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    koseler = koseler @ dondur.T
    koseler += rng.uniform(-egim, egim, (4, 2)) * np.array([kw, kh])   # perspektif bozulması
    # Kâğıt kadraja sığmıyorsa küçült
    tasma = max(np.abs(koseler[:, 0]).max() / (W / 2 - 10), np.abs(koseler[:, 1]).max() / (H / 2 - 10), 1)
    koseler = koseler / tasma + merkez
    kaynak = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
    M = cv2.getPerspectiveTransform(kaynak, koseler.astype(np.float32))
    foto = masa_dokusu((H, W), rng)
    egik_kagit = cv2.warpPerspective(kagit, M, (W, H), flags=cv2.INTER_AREA)
    maske = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H))
    foto[maske > 0] = egik_kagit[maske > 0]
    foto = foto.astype(np.float32)

    # Işık gradyanı (bir yönden diğerine kararma)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yon = rng.uniform(0, 2 * np.pi)
    g = (np.cos(yon) * xx / W + np.sin(yon) * yy / H)
    g = (g - g.min()) / (g.max() - g.min() + 1e-6)
    foto *= (1 - isik * g)[..., None]
    # Gölge (yumuşak kenarlı koyu bölge; ör. telefonun/elin gölgesi)
    if golge > 0:
        gm = np.zeros((H, W), np.float32)
        p = np.array([[rng.uniform(0, W * 0.3), 0], [rng.uniform(W * 0.5, W), 0],
                      [rng.uniform(W * 0.2, W * 0.7), H], [0, H]], np.int32)
        cv2.fillPoly(gm, [p], 1.0)
        gm = cv2.GaussianBlur(gm, (0, 0), 40)
        foto *= (1 - golge * gm)[..., None]
    foto *= karanlik
    foto += rng.normal(0, gurultu, foto.shape)
    foto = np.clip(foto, 0, 255).astype(np.uint8)
    if bulaniklik:
        k = bulaniklik | 1
        foto = cv2.GaussianBlur(foto, (k, k), 0)
    _, kod = cv2.imencode(".jpg", foto, [cv2.IMWRITE_JPEG_QUALITY, jpeg])
    return cv2.imdecode(kod, cv2.IMREAD_COLOR)


def ornek_kagit(rng: np.random.Generator, profil: dict, bos=0.05, cift=0.05,
                tasarim: FormTasarimi | None = None, anahtar: list[str] | None = None, basari=0.7):
    """(fotoğraf, gerçek cevaplar) döndürür.

    anahtar verilirse öğrenci her soruyu 'basari' olasılığıyla anahtardaki gibi işaretler.
    """
    t = tasarim or FormTasarimi()
    cevaplar = rastgele_cevaplar(rng, t, bos, cift)
    if anahtar:
        cevaplar = [a if (len(c) == 1 and rng.random() < basari) else c for c, a in zip(cevaplar, anahtar)]
    dolu = formu_doldur(cevaplar, rng, t, kalem_tonu=profil.get("kalem_tonu", 45))
    return fotograf_benzet(dolu, rng, **profil), cevaplar


def gercek_cevap_metni(c: str) -> str:
    return "BOS" if c == "" else ("CIFT" if len(c) > 1 else c)


def ornekleri_uret(klasor: str | Path = "ornekler", tohum: int = 7) -> None:
    """Klasöre 12 normal + 5 zor örnek, cevap anahtarı ve gerçek cevapları yazar."""
    klasor = Path(klasor)
    (klasor / "kagitlar").mkdir(parents=True, exist_ok=True)
    (klasor / "zor").mkdir(parents=True, exist_ok=True)
    t = FormTasarimi()
    rng = np.random.default_rng(tohum)
    formu_ciz(t, klasor / "bos_form.png", klasor / "bos_form.pdf")

    anahtar = rastgele_cevaplar(rng, t)
    with open(klasor / "cevap_anahtari.csv", "w", newline="", encoding="utf-8-sig") as f:
        y = csv.writer(f)
        y.writerow(["soru", "cevap"])
        y.writerows([i + 1, c] for i, c in enumerate(anahtar))

    plan = (["kolay"] * 3 + ["egik"] * 3 + ["karanlik"] * 2 + ["golgeli"] * 2 + ["bulanik"] * 2)
    satirlar = []
    for i, ad in enumerate(plan, 1):
        foto, cevaplar = ornek_kagit(rng, PROFILLER[ad], bos=0.05, cift=0.05, anahtar=anahtar,
                                     basari=rng.uniform(0.5, 0.95))
        dosya = f"ogrenci_{i:02d}_{ad}.jpg"
        cv2.imwrite(str(klasor / "kagitlar" / dosya), foto)
        satirlar.append([dosya] + [gercek_cevap_metni(c) for c in cevaplar])
    for ad, profil in ZOR_PROFILLER.items():
        foto, cevaplar = ornek_kagit(rng, profil, bos=0.05, cift=0.05, anahtar=anahtar)
        dosya = f"zor_{ad}.jpg"
        cv2.imwrite(str(klasor / "zor" / dosya), foto)
        satirlar.append([dosya] + [gercek_cevap_metni(c) for c in cevaplar])
    with open(klasor / "gercek_cevaplar.csv", "w", newline="", encoding="utf-8-sig") as f:
        y = csv.writer(f, delimiter=";")
        y.writerow(["dosya"] + [f"S{i}" for i in range(1, t.soru_sayisi + 1)])
        y.writerows(satirlar)


if __name__ == "__main__":
    ornekleri_uret()
    print("Örnekler ornekler/ klasörüne yazıldı.")
