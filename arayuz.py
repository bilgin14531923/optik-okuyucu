"""Optik Cevap Kâğıdı Okuyucu - Streamlit arayüzü.

Çalıştırma:  streamlit run arayuz.py
"""
import csv
import io
import tempfile
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

from optik import CevapAnahtari, FormTasarimi, OptikOkuyucu, Puanlayici, formu_ciz
from optik.puanlama import csv_satiri, sonuclari_csv_yaz

KLASOR = Path(__file__).parent
TASARIM = FormTasarimi()
HARFLER = TASARIM.harfler

st.set_page_config(page_title="Optik Okuyucu", page_icon="📝", layout="wide")


@st.cache_resource
def okuyucu_al() -> OptikOkuyucu:
    return OptikOkuyucu(TASARIM)


@st.cache_data
def bos_form_dosyalari():
    """Boş formu PNG ve PDF bayt dizisi olarak üretir."""
    resim = formu_ciz(TASARIM)
    png, pdf = io.BytesIO(), io.BytesIO()
    resim.save(png, "PNG", dpi=(300, 300))
    resim.convert("RGB").save(pdf, "PDF", resolution=300.0)
    return png.getvalue(), pdf.getvalue()


def baytlardan_goruntu(baytlar: bytes) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(baytlar, np.uint8), cv2.IMREAD_COLOR)


def anahtar_al() -> CevapAnahtari:
    if "anahtar" not in st.session_state:
        varsayilan = KLASOR / "ornekler" / "cevap_anahtari.csv"
        st.session_state.anahtar = (CevapAnahtari.csv_den_yukle(varsayilan).cevaplar if varsayilan.exists()
                                    else ["A"] * TASARIM.soru_sayisi)
    return CevapAnahtari(st.session_state.anahtar)


def gri_ise_renkli(g: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR) if g.ndim == 2 else g


st.title("📝 Optik Cevap Kâğıdı Okuyucu")
st.caption("Klasik görüntü işleme (OpenCV): perspektif düzeltme, eşikleme, kontur, doluluk oranı. "
           "Derin öğrenme kullanılmaz.")

sekme_form, sekme_anahtar, sekme_tek, sekme_toplu = st.tabs(
    ["1) Boş form", "2) Cevap anahtarı", "3) Tek kâğıt oku", "4) Toplu okuma"])

# ---------------------------------------------------------------- 1) Boş form
with sekme_form:
    st.subheader("Basılabilir boş optik form")
    png, pdf = bos_form_dosyalari()
    c1, c2 = st.columns([1, 2])
    with c1:
        st.download_button("PDF indir", pdf, "bos_optik_form.pdf", "application/pdf")
        st.download_button("PNG indir", png, "bos_optik_form.png", "image/png")
        st.info(f"{TASARIM.soru_sayisi} soru, {TASARIM.sik_sayisi} şık (A–E), {TASARIM.sutun_sayisi} sütun. "
                "Dört köşedeki siyah kareler perspektif düzeltme için kullanılır; fotoğrafta "
                "dördü de görünmelidir.")
    with c2:
        st.image(png, caption="Boş form önizleme", width=420)

# ---------------------------------------------------------------- 2) Anahtar
with sekme_anahtar:
    st.subheader("Cevap anahtarı")
    anahtar = anahtar_al()
    yuklenen = st.file_uploader("CSV'den yükle (satırlar: soru,cevap)", type=["csv"], key="anahtar_csv")
    if yuklenen is not None:
        try:
            st.session_state.anahtar = CevapAnahtari.metinden(yuklenen.getvalue().decode("utf-8-sig")).cevaplar
            anahtar = anahtar_al()
            st.success("Anahtar CSV'den yüklendi.")
        except Exception as e:  # hatalı CSV
            st.error(f"CSV okunamadı: {e}")
    st.write("veya elle seçin:")
    sutunlar = st.columns(4)
    yeni = []
    for i in range(TASARIM.soru_sayisi):
        with sutunlar[i % 4]:
            varsayilan = anahtar.cevaplar[i] if i < len(anahtar.cevaplar) else "A"
            yeni.append(st.selectbox(f"Soru {i + 1}", HARFLER, index=HARFLER.index(varsayilan),
                                     key=f"soru_{i}_{varsayilan}"))
    st.session_state.anahtar = yeni
    csv_metni = "soru,cevap\n" + "\n".join(f"{i + 1},{c}" for i, c in enumerate(yeni))
    st.download_button("Anahtarı CSV olarak indir", csv_metni.encode("utf-8-sig"), "cevap_anahtari.csv",
                       "text/csv")

# ---------------------------------------------------------------- 3) Tek kâğıt
with sekme_tek:
    st.subheader("Tek kâğıt oku")
    kaynak = st.radio("Görüntü kaynağı", ["Dosya yükle", "Kamera ile çek", "Örnek kâğıt"], horizontal=True)
    baytlar = None
    if kaynak == "Dosya yükle":
        f = st.file_uploader("Fotoğraf (jpg/png)", type=["jpg", "jpeg", "png", "bmp"], key="tek")
        baytlar = f.getvalue() if f else None
    elif kaynak == "Kamera ile çek":
        f = st.camera_input("Formu kadraja alın (dört köşe işareti görünsün)")
        baytlar = f.getvalue() if f else None
    else:
        ornekler = sorted((KLASOR / "ornekler").glob("*/*.jpg"))
        if ornekler:
            secim = st.selectbox("Örnek", ornekler, format_func=lambda p: f"{p.parent.name}/{p.name}")
            baytlar = secim.read_bytes()
        else:
            st.warning("ornekler/ klasöründe örnek yok. `python -m optik.ornek_uret` ile üretin.")

    if baytlar:
        okuyucu = okuyucu_al()
        sonuc = okuyucu.oku(baytlardan_goruntu(baytlar))
        if not sonuc.basarili:
            st.error(f"Okunamadı: {sonuc.hata}")
            st.image(sonuc.ara_goruntuler.get("3_koseler"), channels="BGR", caption="Köşe arama", width=420)
        else:
            anahtar = anahtar_al()
            puan = Puanlayici(anahtar).puanla(sonuc)
            m = st.columns(5)
            m[0].metric("Puan", f"{puan.puan:.0f} / 100")
            m[1].metric("Doğru", puan.dogru)
            m[2].metric("Yanlış", puan.yanlis)
            m[3].metric("Boş", puan.bos)
            m[4].metric("Çift", puan.cift)
            for u in sonuc.uyarilar:
                st.warning(u)
            st.caption(f"Köşe yöntemi: {sonuc.yontem} · Izgara: {sonuc.izgara_yontemi} · "
                       f"Bulunan baloncuk: {sonuc.bulunan_baloncuk} · Süre: {sonuc.sure_ms:.0f} ms")
            sol, sag = st.columns([3, 2])
            with sol:
                st.image(okuyucu.sonucu_ciz(sonuc, anahtar.cevaplar), channels="BGR",
                         caption="Sonuç: yeşil = doğru, kırmızı = yanlış, turuncu = boş/çift")
            with sag:
                tablo = [{"Soru": i + 1, "Okunan": {"": "BOŞ", "*": "ÇİFT"}.get(c, c),
                          "Anahtar": anahtar.cevaplar[i], "Durum": puan.soru_durumlari[i],
                          "Doluluk (A..E)": " ".join(f"{o:.2f}" for o in sonuc.oranlar[i])}
                         for i, c in enumerate(sonuc.cevaplar)]
                st.dataframe(tablo, hide_index=True, height=740)
            with st.expander("Adım adım ara görüntüler", expanded=False):
                adlar = {"1_orijinal": "1. Orijinal", "2_on_isleme": "2. Gri + Gauss",
                         "3_koseler": "3. Köşe işaretleri", "4_duzeltilmis": "4. Perspektif düzeltme",
                         "5_esik": "5. Uyarlamalı eşik (ters)", "6_baloncuklar": "6. Baloncuk konturları"}
                ss = st.columns(3)
                for j, (anah, ad) in enumerate(adlar.items()):
                    if anah in sonuc.ara_goruntuler:
                        ss[j % 3].image(gri_ise_renkli(sonuc.ara_goruntuler[anah]), channels="BGR", caption=ad)
            tek_csv = io.StringIO()
            y = csv.writer(tek_csv, delimiter=";")
            y.writerow(["dosya"] + [f"S{i}" for i in range(1, TASARIM.soru_sayisi + 1)]
                       + ["dogru", "yanlis", "bos", "cift", "puan", "uyarilar"])
            y.writerow(csv_satiri("kagit", sonuc, puan, TASARIM.soru_sayisi))
            st.download_button("Sonucu CSV indir", tek_csv.getvalue().encode("utf-8-sig"), "sonuc.csv", "text/csv")

# ---------------------------------------------------------------- 4) Toplu
with sekme_toplu:
    st.subheader("Toplu okuma")
    dosyalar = st.file_uploader("Birden çok fotoğraf seçin", type=["jpg", "jpeg", "png", "bmp"],
                                accept_multiple_files=True, key="toplu")
    ornek_klasor = st.checkbox("Ya da örnek klasörü oku (ornekler/kagitlar)")
    girdiler = [(f.name, f.getvalue()) for f in (dosyalar or [])]
    if ornek_klasor:
        girdiler += [(p.name, p.read_bytes()) for p in sorted((KLASOR / "ornekler" / "kagitlar").glob("*.jpg"))]
    if girdiler and st.button(f"{len(girdiler)} kâğıdı oku", type="primary"):
        okuyucu = okuyucu_al()
        puanlayici = Puanlayici(anahtar_al())
        satirlar, ilerleme = [], st.progress(0.0)
        for i, (ad, b) in enumerate(girdiler):
            s = okuyucu.oku(baytlardan_goruntu(b))
            satirlar.append((ad, s, puanlayici.puanla(s) if s.basarili else None))
            ilerleme.progress((i + 1) / len(girdiler))
        tablo = [{"Dosya": ad, "Puan": p.puan if p else None, "Doğru": p.dogru if p else None,
                  "Yanlış": p.yanlis if p else None, "Boş": p.bos if p else None, "Çift": p.cift if p else None,
                  "Uyarılar": " | ".join(s.uyarilar) if s.basarili else "OKUNAMADI: " + s.hata}
                 for ad, s, p in satirlar]
        st.dataframe(tablo, hide_index=True)
        gecici = Path(tempfile.gettempdir()) / "optik_sonuclar_toplu.csv"
        sonuclari_csv_yaz(satirlar, gecici, TASARIM.soru_sayisi)
        st.download_button("Tüm sonuçları CSV indir", gecici.read_bytes(), "sonuclar.csv", "text/csv")
