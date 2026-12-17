# Optik Cevap Kâğıdı Okuyucu

**Görüntü İşleme Teknikleri – Dönem Projesi (Konu 3, bireysel)**
Hazırlayan: Ahmet Bilgin – 255815051

Telefonla çekilmiş bir optik cevap kâğıdı fotoğrafını **klasik görüntü işleme** (OpenCV) ile okuyan,
cevap anahtarıyla karşılaştırıp puanlayan ve sonuçları CSV'ye yazan uygulama.
Derin öğrenme ya da hazır eğitilmiş model (YOLO, MediaPipe, `cv2.dnn` …) **kullanılmamıştır**; her şey CPU'da,
kâğıt başına ~50 ms'de çalışır.

![Demo](docs/demo.gif)

## Özellikler

- Basılabilir **köşe işaretli optik form** (A4, 20 soru, A–E şıkları; PNG + PDF)
- **Perspektif düzeltme**: 4 köşe işareti konturla bulunur, homografi ile kuşbakışı görüntü elde edilir
  (işaretler bulunamazsa yedek olarak kâğıdın kenarı kullanılır)
- **Uyarlamalı eşikleme** + morfolojik açma (gölgeye ve ışık farkına dayanıklı)
- Cevap baloncuklarının **konturla** bulunması (alan, en-boy oranı, dairesellik süzgeci)
- **Piksel doluluk oranı** ile işaretli şıkkın belirlenmesi
- **Boş** ve **çift işaretli** soru uyarısı
- Cevap anahtarıyla **puanlama** (100 üzerinden) ve **CSV** çıktısı
- **Toplu okuma**: arayüzden çoklu dosya veya komut satırından klasör
- Streamlit arayüzü: dosya yükleme veya **kamera ile çekme**, adım adım ara görüntüler
- Sentetik test verisi üreticisi (perspektif, gölge, karanlık, bulanıklık, gürültü, JPEG)

## Kurulum

Python 3.10+ gerekir (3.14 ile denendi).

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate
pip install -r requirements.txt
```

## Kullanım

### Arayüz

```bash
streamlit run arayuz.py
```

Tarayıcıda `http://localhost:8501` açılır. Sekmeler:

1. **Boş form** – formu PDF/PNG indirip yazdırın.
2. **Cevap anahtarı** – 20 soru için açılır listelerden seçin ya da `soru,cevap` biçiminde CSV yükleyin.
3. **Tek kâğıt oku** – doldurulmuş formun fotoğrafını yükleyin veya kamerayla çekin
   (dört köşe işareti görünmeli). Puan, uyarılar, işaretlenmiş sonuç görüntüsü
   (yeşil = doğru, kırmızı = yanlış, turuncu = boş/çift) ve adım adım ara görüntüler gösterilir.
4. **Toplu okuma** – birden çok fotoğraf seçin; tablo ve CSV indirme.

### Komut satırı

```bash
python -m optik.ornek_uret                     # boş form + 12 örnek + 5 zor örnek üretir (ornekler/)
python toplu_oku.py ornekler/kagitlar --anahtar ornekler/cevap_anahtari.csv --cikti sonuclar.csv
python degerlendir.py 20                       # doğruluk ölçümü -> docs/sonuc_tablosu.md
python -m unittest discover tests              # testler
python notebook/olustur.py                     # defteri yeniden oluşturup çalıştırır
python docs/uml/uml_ciz.py                     # UML PNG'leri
python docs/gorsel_uret.py                     # README görselleri + demo GIF
```

CSV çıktısı `;` ile ayrılır ve UTF-8 (BOM) kodludur; Türkçe Excel doğrudan açar.
Sütunlar: `dosya; S1..S20; dogru; yanlis; bos; cift; puan; uyarilar` (boş = `BOS`, çift = `CIFT`).

## Klasör yapısı

```
Optik-Okuyucu/
├── arayuz.py                 Streamlit arayüzü
├── toplu_oku.py              Komut satırından klasör okuma
├── degerlendir.py            Sentetik veride doğruluk ölçümü
├── requirements.txt
├── optik/
│   ├── form.py               FormTasarimi + formu_ciz()
│   ├── okuyucu.py            OptikOkuyucu + OkumaSonucu (tüm görüntü işleme adımları)
│   ├── puanlama.py           CevapAnahtari, Puanlayici, PuanSonucu, CSV
│   └── ornek_uret.py         Sentetik kâğıt + fotoğraf benzetimi
├── ornekler/
│   ├── bos_form.png / .pdf   Basılabilir form
│   ├── cevap_anahtari.csv
│   ├── gercek_cevaplar.csv   Örneklerin gerçek cevapları (doğrulama için)
│   ├── kagitlar/             12 örnek (kolay, eğik, karanlık, gölgeli, bulanık)
│   ├── zor/                  5 bilerek zorlaştırılmış örnek
│   └── sonuclar.csv          Toplu okuma çıktısı
├── notebook/
│   ├── Yontem_Adim_Adim.ipynb   Çalıştırılmış defter (çıktılar içinde)
│   └── olustur.py
├── tests/test_okuyucu.py
└── docs/
    ├── rapor.md              Teknik rapor
    ├── demo.gif
    ├── sonuc_tablosu.md / sonuclar.json
    ├── gorseller/            Adım görselleri, zor örnekler, arayüz ekran görüntüleri
    └── uml/                  Sınıf, etkinlik, kullanım durumu, sıralama diyagramları (PNG + Mermaid)
```

## Yöntem özeti

| # | Adım | OpenCV | Müfredat haftası |
|---|---|---|---|
| 1 | Gri tonlama + Gauss 5x5 | `cvtColor`, `GaussianBlur` | Filtreleme |
| 2 | Köşe işareti bulma | `adaptiveThreshold`, `findContours`, `approxPolyDP`, `minAreaRect` | Segmentasyon, Nesne tespiti |
| 3 | Perspektif düzeltme | `getPerspectiveTransform`, `warpPerspective` | Geometrik dönüşüm |
| 4 | Ters ikili eşik + açma | `adaptiveThreshold`, `morphologyEx(MORPH_OPEN)` | Segmentasyon, Morfoloji |
| 5 | Baloncuk konturları | `findContours(RETR_TREE)`, alan / en-boy / dairesellik | Nesne tespiti, Özellik çıkarma |
| 6 | Doluluk oranı + karar | `countNonZero` ile maske içi oran, eşik 0,45 | Özellik çıkarma |

![Adımlar](docs/gorseller/adim_adim.png)

Ayrıntılar ve parametre gerekçeleri: [docs/rapor.md](docs/rapor.md) ve
[notebook/Yontem_Adim_Adim.ipynb](notebook/Yontem_Adim_Adim.ipynb).

## Sonuçlar (sentetik veri, ölçülmüş)

Her normal profilde 20, her zor profilde 10 kâğıt (`python degerlendir.py 20`):

| Profil | Kâğıt | Kâğıt doğruluğu | Soru doğruluğu | Boş/çift tespiti | Süre |
|---|---|---|---|---|---|
| kolay | 20 | %100 | %100 | 44/44 | ~46 ms |
| eğik | 20 | %100 | %100 | 38/38 | ~45 ms |
| karanlık | 20 | %100 | %100 | 45/45 | ~48 ms |
| gölgeli | 20 | %100 | %100 | 42/42 | ~48 ms |
| bulanık | 20 | %100 | %100 | 33/33 | ~44 ms |
| aşırı eğim (zor) | 10 | %30 | %36 | – | – |
| köşe işareti kapalı (zor) | 10 | %100 (kâğıt kenarı yedeğiyle) | %100 | 20/20 | – |
| çok hafif kalem (zor) | 10 | %0 | %6,5 | – | – |
| aşırı karanlık (zor) | 10 | okunamadı | – | – | – |
| çok bulanık (zor) | 10 | okunamadı | – | – | – |

Tam tablo: [docs/sonuc_tablosu.md](docs/sonuc_tablosu.md). Başarısız örneklerin nedenleri raporda.

![Zor örnekler](docs/gorseller/zor_ornekler.png)

## Gerçek telefon fotoğrafı sonuçları

Form yazıcıdan basıldı, telefonla (bazıları yan, bazıları dik) çekildi; 6 fotoğraf `gercek_deneme/gercek_oku.py` ile okundu.

| Kâğıt | Sonuç |
|---|---|
| 5 hazır doldurulmuş form (cevapları `gercek_deneme/dolu_formlar_cevaplar.csv`) | **100/100 soru doğru**, boş ve çift işaretler doğru uyarıldı |
| 1 elle tükenmez kalemle doldurulmuş form | Okuma gözle doğrulandı; boş (2. soru) ve çift (6. soru) uyarıldı |

Yan çekilen fotoğraflar ilk denemede 90° dönük okunuyordu; okuyucuya **yön bulma** eklendi (dört yön denenir, baloncukların şablona en çok oturduğu yön seçilir).

| Yan çekilmiş fotoğraf | Okuma sonucu | Elle doldurulmuş form |
|---|---|---|
| ![](docs/gorseller/gercek_yan_cekim_foto.jpg) | ![](docs/gorseller/gercek_yan_cekim_sonuc.jpg) | ![](docs/gorseller/gercek_elle_doldurulmus_sonuc.jpg) |

## Arayüz ekran görüntüleri

![Boş form sekmesi](docs/gorseller/arayuz_1_bos_form.jpg)
![Tek kâğıt okuma](docs/gorseller/arayuz_2_tek_kagit.jpg)
![Toplu okuma](docs/gorseller/arayuz_3_toplu.jpg)

## UML diyagramları

PNG'ler `docs/uml/` klasöründe; Mermaid kaynakları [docs/uml/UML.md](docs/uml/UML.md) içinde.

| Sınıf | Etkinlik |
|---|---|
| ![](docs/uml/sinif_diyagrami.png) | ![](docs/uml/etkinlik_diyagrami.png) |
| **Kullanım durumu** | **Sıralama** |
| ![](docs/uml/kullanim_durumu_diyagrami.png) | ![](docs/uml/siralama_diyagrami.png) |

```mermaid
classDiagram
    class FormTasarimi {
        +int soru_sayisi
        +int sik_sayisi
        +isaret_merkezleri()
        +baloncuk_merkezi(soru, sik)
    }
    class OptikOkuyucu {
        -FormTasarimi tasarim
        -float doluluk_esigi
        +on_isle()
        +kose_isaretlerini_bul()
        +perspektif_duzelt()
        +esikle()
        +baloncuklari_bul()
        +doluluk_oranlari()
        +isaretleri_coz()
        +oku() OkumaSonucu
    }
    class OkumaSonucu {
        +bool basarili
        +list cevaplar
        +ndarray oranlar
        +list uyarilar
    }
    class CevapAnahtari {
        +list cevaplar
        +csv_den_yukle()
    }
    class Puanlayici {
        +puanla(sonuc) PuanSonucu
    }
    class PuanSonucu {
        +int dogru
        +int yanlis
        +int bos
        +int cift
        +float puan
    }
    OptikOkuyucu *-- FormTasarimi
    OptikOkuyucu ..> OkumaSonucu : üretir
    Puanlayici o-- CevapAnahtari
    Puanlayici ..> OkumaSonucu : okur
    Puanlayici ..> PuanSonucu : üretir
```

## Şartlara uyum

- Python + OpenCV, yardımcı olarak NumPy, Matplotlib, Pillow; arayüz Streamlit.
- **Derin öğrenme / hazır model kullanılmadı.** Tüm kararlar kontur geometrisi ve piksel oranlarına dayanır.
- CPU'da kâğıt başına ~45–55 ms (Windows, tek çekirdek ölçümü).

## Bilinen sınırlılıklar

- Sınama sentetik fotoğraflarla yapıldı; gerçek telefon fotoğraflarıyla ayrıca denenmelidir.
- Ad Soyad / numara alanı okunmaz (el yazısı tanıma kapsam dışı); öğrenci dosya adıyla tanımlanır.
- Çok hafif kurşun kalem, aşırı karanlık, aşırı bulanık ve çok eğik (≈35°+ ve güçlü perspektif) çekimler başarısız olur.
