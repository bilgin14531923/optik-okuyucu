"""Hızlı testler.  Çalıştırma:  python -m unittest discover tests"""
import unittest

import numpy as np

from optik import CevapAnahtari, FormTasarimi, OptikOkuyucu, Puanlayici
from optik.okuyucu import BOS, CIFT
from optik.ornek_uret import PROFILLER, formu_doldur, ornek_kagit


def beklenen(c):
    return BOS if c == "" else (CIFT if len(c) > 1 else c)


class TestOkuyucu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.okuyucu = OptikOkuyucu()

    def test_duz_form_tam_dogru(self):
        """Perspektifsiz, temiz doldurulmuş form birebir okunmalı."""
        rng = np.random.default_rng(1)
        cevaplar = ["A", "B", "C", "D", "E"] * 4
        cevaplar[3], cevaplar[7] = "", "AC"
        resim = formu_doldur(cevaplar, rng)
        sonuc = self.okuyucu.oku(resim)
        self.assertTrue(sonuc.basarili)
        self.assertEqual(sonuc.cevaplar, [beklenen(c) for c in cevaplar])
        self.assertEqual(sonuc.bos_sorular, [4])
        self.assertEqual(sonuc.cift_sorular, [8])

    def test_fotograf_profilleri(self):
        """Her normal fotoğraf profilinde 3 kâğıt %100 okunmalı."""
        for i, (ad, profil) in enumerate(PROFILLER.items()):
            rng = np.random.default_rng(50 + i)
            for _ in range(3):
                foto, gercek = ornek_kagit(rng, profil, bos=0.1, cift=0.1)
                sonuc = self.okuyucu.oku(foto)
                with self.subTest(profil=ad):
                    self.assertTrue(sonuc.basarili, sonuc.hata)
                    self.assertEqual(sonuc.cevaplar, [beklenen(c) for c in gercek])

    def test_bos_goruntu_okunamaz(self):
        sonuc = self.okuyucu.oku(np.full((800, 600, 3), 255, np.uint8))
        self.assertFalse(sonuc.basarili)


class TestPuanlama(unittest.TestCase):
    def test_puan(self):
        t = FormTasarimi()
        from optik.okuyucu import OkumaSonucu
        anahtar = CevapAnahtari(["A"] * t.soru_sayisi)
        cevaplar = ["A"] * 15 + ["B", "B", BOS, CIFT, "A"]
        p = Puanlayici(anahtar).puanla(OkumaSonucu(True, cevaplar))
        self.assertEqual((p.dogru, p.yanlis, p.bos, p.cift), (16, 2, 1, 1))
        self.assertAlmostEqual(p.puan, 80.0)

    def test_anahtar_csv(self):
        a = CevapAnahtari.metinden("soru,cevap\n1,a\n2,C\n3,E\n")
        self.assertEqual(a.cevaplar, ["A", "C", "E"])


if __name__ == "__main__":
    unittest.main()
