"""Cevap anahtarı, puanlama ve CSV'ye yazma."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from .okuyucu import BOS, CIFT, OkumaSonucu


@dataclass
class CevapAnahtari:
    """Doğru cevaplar listesi: ["A", "C", ...]."""
    cevaplar: list[str]

    @classmethod
    def csv_den_yukle(cls, yol: str | Path) -> "CevapAnahtari":
        """CSV biçimi: her satır 'soru,cevap' (ilk satır başlık olabilir)."""
        metin = Path(yol).read_text(encoding="utf-8-sig")
        return cls.metinden(metin)

    @classmethod
    def metinden(cls, metin: str) -> "CevapAnahtari":
        cevaplar = {}
        for satir in csv.reader(metin.splitlines()):
            if len(satir) < 2 or not satir[0].strip().isdigit():
                continue                      # başlık veya boş satır
            cevaplar[int(satir[0])] = satir[1].strip().upper()
        return cls([cevaplar[k] for k in sorted(cevaplar)])

    @classmethod
    def json_dan_yukle(cls, yol: str | Path) -> "CevapAnahtari":
        veri = json.loads(Path(yol).read_text(encoding="utf-8"))
        return cls([str(c).upper() for c in (veri["cevaplar"] if isinstance(veri, dict) else veri)])

    def csv_ye_yaz(self, yol: str | Path) -> None:
        with open(yol, "w", newline="", encoding="utf-8-sig") as f:
            y = csv.writer(f)
            y.writerow(["soru", "cevap"])
            for i, c in enumerate(self.cevaplar, 1):
                y.writerow([i, c])


@dataclass
class PuanSonucu:
    dogru: int
    yanlis: int
    bos: int
    cift: int
    puan: float
    soru_durumlari: list[str] = field(default_factory=list)   # "dogru"/"yanlis"/"bos"/"cift"


class Puanlayici:
    """Okuma sonucunu anahtarla karşılaştırır. Puan 100 üzerindendir; çift işaret yanlış sayılmaz
    ama puan da almaz (ayrı sayılır)."""

    def __init__(self, anahtar: CevapAnahtari):
        self.anahtar = anahtar

    def puanla(self, sonuc: OkumaSonucu) -> PuanSonucu:
        durumlar = []
        for i, dogru_cevap in enumerate(self.anahtar.cevaplar):
            c = sonuc.cevaplar[i] if i < len(sonuc.cevaplar) else BOS
            if c == BOS:
                durumlar.append("bos")
            elif c == CIFT:
                durumlar.append("cift")
            elif c == dogru_cevap:
                durumlar.append("dogru")
            else:
                durumlar.append("yanlis")
        n = len(self.anahtar.cevaplar)
        d = durumlar.count("dogru")
        return PuanSonucu(d, durumlar.count("yanlis"), durumlar.count("bos"), durumlar.count("cift"),
                          round(100 * d / n, 2) if n else 0.0, durumlar)


def sonuclari_csv_yaz(satirlar: list[tuple[str, OkumaSonucu, PuanSonucu | None]], yol: str | Path,
                      soru_sayisi: int = 20) -> Path:
    """Her kâğıt için bir satır yazar. Excel'de Türkçe karakterler için UTF-8-BOM kullanılır."""
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        y = csv.writer(f, delimiter=";")
        y.writerow(["dosya"] + [f"S{i}" for i in range(1, soru_sayisi + 1)]
                   + ["dogru", "yanlis", "bos", "cift", "puan", "uyarilar"])
        y.writerows(csv_satiri(ad, s, p, soru_sayisi) for ad, s, p in satirlar)
    return yol


def csv_satiri(ad: str, sonuc: OkumaSonucu, puan: PuanSonucu | None, soru_sayisi: int = 20) -> list:
    if not sonuc.basarili:
        return [ad] + [""] * soru_sayisi + ["", "", "", "", "", "OKUNAMADI: " + sonuc.hata]
    cevaplar = [("BOS" if c == BOS else "CIFT" if c == CIFT else c) for c in sonuc.cevaplar]
    p = [puan.dogru, puan.yanlis, puan.bos, puan.cift, puan.puan] if puan else [""] * 5
    return [ad] + cevaplar + p + [" | ".join(sonuc.uyarilar)]
