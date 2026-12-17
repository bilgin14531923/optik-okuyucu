# UML Diyagramları

PNG'ler `python docs/uml/uml_ciz.py` ile matplotlib kullanılarak çizilir. Aşağıda aynı diyagramların
Mermaid kaynakları vardır (GitHub bunları doğrudan çizer).

## 1. Sınıf diyagramı

![Sınıf](sinif_diyagrami.png)

```mermaid
classDiagram
    class Arayuz {
        <<Streamlit arayüzü>>
        +okuyucu_al() OptikOkuyucu
        +anahtar_al() CevapAnahtari
        +bos_form_dosyalari()
    }
    class TopluOku {
        <<betik>>
        +klasoru_oku(klasor, anahtar, cikti)
    }
    class FormTasarimi {
        <<dataclass>>
        +int soru_sayisi = 20
        +int sik_sayisi = 5
        +int sutun_sayisi = 2
        +int genislik = 2480
        +int yukseklik = 3508
        +int isaret_boyu = 110
        +int baloncuk_yaricap = 32
        +isaret_merkezleri() ndarray
        +baloncuk_merkezi(soru, sik)
        +tum_merkezler(olcek) ndarray
    }
    class OptikOkuyucu {
        -FormTasarimi tasarim
        -float olcek = 0.5
        -float doluluk_esigi = 0.45
        +on_isle(goruntu) ndarray
        +kose_isaretlerini_bul(gri)
        +perspektif_duzelt(goruntu, noktalar, yontem)
        +esikle(duz_gri) ndarray
        +baloncuklari_bul(ikili)
        +doluluk_oranlari(ikili, merkezler) ndarray
        +isaretleri_coz(oranlar)
        +oku(goruntu) OkumaSonucu
        +sonucu_ciz(sonuc, anahtar) ndarray
    }
    class OkumaSonucu {
        <<dataclass>>
        +bool basarili
        +list cevaplar
        +ndarray oranlar
        +list uyarilar
        +str hata
        +str yontem
        +str izgara_yontemi
        +float sure_ms
        +dict ara_goruntuler
        +ndarray merkezler
        +bos_sorular() list
        +cift_sorular() list
    }
    class CevapAnahtari {
        <<dataclass>>
        +list cevaplar
        +csv_den_yukle(yol)$
        +metinden(metin)$
        +json_dan_yukle(yol)$
        +csv_ye_yaz(yol)
    }
    class Puanlayici {
        -CevapAnahtari anahtar
        +puanla(sonuc) PuanSonucu
    }
    class PuanSonucu {
        <<dataclass>>
        +int dogru
        +int yanlis
        +int bos
        +int cift
        +float puan
        +list soru_durumlari
    }
    Arayuz --> OptikOkuyucu : kullanır
    Arayuz --> Puanlayici : kullanır
    TopluOku --> OptikOkuyucu : kullanır
    TopluOku --> Puanlayici : kullanır
    OptikOkuyucu *-- "1" FormTasarimi
    OptikOkuyucu ..> OkumaSonucu : üretir
    Puanlayici o-- "1" CevapAnahtari
    Puanlayici ..> OkumaSonucu : okur
    Puanlayici ..> PuanSonucu : üretir
```

## 2. Etkinlik (activity) diyagramı

![Etkinlik](etkinlik_diyagrami.png)

```mermaid
flowchart TD
    B((Başla)) --> A1[Fotoğraf yükle / kamera ile çek]
    A1 --> A2[Gri tonlama + Gauss 5x5]
    A2 --> A3[Uyarlamalı eşik + konturlar]
    A3 --> K1{4 köşe işareti bulundu mu?}
    K1 -- evet --> P[Perspektif düzelt]
    K1 -- hayır --> K2{Kâğıt konturu dörtgen var mı?}
    K2 -- evet, uyarı --> P
    K2 -- hayır --> H[Hata: okunamadı] --> S1((Bitir))
    P --> E[Uyarlamalı eşik ters + morfolojik açma]
    E --> BK[Baloncuk konturları: alan, en-boy, dairesellik]
    BK --> K3{10 sütun x 10 satır kümesi tam mı?}
    K3 -- evet --> KS[Kontur sıralama]
    K3 -- hayır --> SE[Şablonla eşleştirme]
    KS --> D[Doluluk oranları]
    SE --> D
    D --> Q1{Her soru: en yüksek oran < 0,45?}
    Q1 -- evet --> BOS[BOŞ + uyarı]
    Q1 -- hayır --> Q2{İkinci en yüksek >= 0,45?}
    Q2 -- evet --> CIFT[ÇİFT + uyarı]
    Q2 -- hayır --> TEK[İşaretli şık = en yüksek oran]
    BOS --> PU[Anahtarla karşılaştır, puan]
    CIFT --> PU
    TEK --> PU
    PU --> CSV[Sonucu göster + CSV yaz] --> S2((Bitir))
```

## 3. Kullanım durumu (use case) diyagramı

![Kullanım durumu](kullanim_durumu_diyagrami.png)

```mermaid
flowchart LR
    O(["👤 Öğretmen"])
    subgraph Sistem[Optik Okuyucu Sistemi]
        U1([Boş form oluştur / indir])
        U2([Cevap anahtarı gir])
        U3([Tek kâğıt oku])
        U4([Klasör / çoklu toplu oku])
        U5([Sonuçları CSV indir])
        U6([Anahtarı CSV'den yükle])
        U7([Kamera ile çek])
        U8([Kâğıdı puanla])
        U9([Boş/çift uyarısı göster])
    end
    O --- U1
    O --- U2
    O --- U3
    O --- U4
    O --- U5
    U6 -. extend .-> U2
    U7 -. extend .-> U3
    U3 -. include .-> U8
    U4 -. include .-> U8
    U3 -. include .-> U9
```

## 4. Sıralama (sequence) diyagramı

![Sıralama](siralama_diyagrami.png)

```mermaid
sequenceDiagram
    actor Ogretmen as Öğretmen
    participant A as arayuz.py
    participant O as OptikOkuyucu
    participant P as Puanlayici
    participant C as puanlama (CSV)
    Ogretmen->>A: fotoğraf yükle
    A->>O: oku(goruntu)
    activate O
    O->>O: on_isle()
    O->>O: kose_isaretlerini_bul()
    O->>O: perspektif_duzelt()
    O->>O: esikle()
    O->>O: baloncuklari_bul()
    O->>O: doluluk_oranlari()
    O->>O: isaretleri_coz()
    O-->>A: OkumaSonucu
    deactivate O
    A->>P: puanla(sonuc)
    P-->>A: PuanSonucu
    A->>O: sonucu_ciz(sonuc, anahtar)
    A-->>Ogretmen: puan + işaretli görüntü + uyarılar
    Ogretmen->>A: CSV indir
    A->>C: sonuclari_csv_yaz()
```
