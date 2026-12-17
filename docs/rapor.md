# Teknik Rapor — Optik Cevap Kâğıdı Okuyucu

**Ders:** Görüntü İşleme Teknikleri — Dönem Projesi (Konu 3, bireysel)
**Hazırlayan:** Ahmet Bilgin — 255815051

## 1. Amaç

Telefonla çekilmiş bir optik cevap kâğıdı fotoğrafından her sorunun işaretli şıkkını bulmak, cevap anahtarıyla
karşılaştırıp puanlamak ve sonuçları CSV'ye yazmak. Yalnız klasik görüntü işleme kullanılır (OpenCV, NumPy);
derin öğrenme / hazır model kullanılmaz. Hedef: CPU'da hızlı (kâğıt başına < 100 ms), eğik, gölgeli, karanlık ve
hafif bulanık fotoğraflara dayanıklı okuma; boş ve çift işaretli soruların uyarı olarak bildirilmesi.

## 2. Form tasarımı

Form A4, 300 dpi (2480 x 3508 px) olarak `optik/form.py` içinde tanımlanır (`FormTasarimi`):
20 soru, A–E şıkları, 2 sütun, baloncuk yarıçapı 32 px, halka kalınlığı 6 px.
Dört köşede 110 x 110 px **dolu siyah kare** işaret vardır. Bu işaretler:

- kâğıdın geri kalanından şekilce ayrılır (baloncuklar yuvarlak, yazılar ince),
- merkezleri formda bilinen noktalardır, dolayısıyla perspektif dönüşümünün 4 nokta çifti doğrudan elde edilir.

Şık harfleri baloncuğun içine değil sütun başına yazıldı; böylece harf çizgileri doluluk oranını bozmaz.

## 3. Yöntem akışı

![Adımlar](gorseller/adim_adim.png)

| # | Adım | Kullanılan OpenCV işlevleri | Parametre ve gerekçe |
|---|---|---|---|
| 1 | Ön işleme | `cvtColor(BGR2GRAY)`, `GaussianBlur(5x5)` | Renk bilgi taşımaz. 5x5: JPEG/sensör gürültüsünü bastırır; daha büyük çekirdek ince halkaları siler. |
| 2 | Köşe işareti bulma | `adaptiveThreshold(MEAN, blok = kısa kenar/8, C = 15)`, `findContours(RETR_LIST)`, `approxPolyDP(0,04·çevre)`, `isContourConvex`, `minAreaRect`, `moments` | Uyarlamalı eşik ışık farkına dayanıklı; blok işaretten büyük seçildi ki işaretin içi de koyu kalsın. `RETR_LIST`: kâğıdın çevresindeki koyu masa bandı her şeyi "içine" aldığı için yalnız dış konturlar yetmedi (geliştirmede bulunan hata). Süzgeçler: alan (görüntünün %0,015–%2'si), 4 köşe, en-boy < 1,4, **dörtgenlik** = alan / yaklaşık dörtgen alanı ∈ (0,85; 1,15) (perspektifle bozulmuş kare ≈ 1, daire ≈ 1,3–1,6), **çevre kontrastı** ≥ 40 gri düzeyi (işaret koyu, çevresi kâğıt; masa dokusu elenir). Dört köşe `x+y` ve `y−x` uç değerleriyle sıralanır; dört işaretin alan oranı < 3 ve dörtgen alanı > görüntünün %15'i olmalı. |
| 2b | Yedek yol | `Canny(50,150)`, `dilate`, en büyük 4 köşeli kontur | İşaretlerden biri kapanırsa kâğıdın kendi kenarı kullanılır, sonuçta uyarı yazılır. |
| 3 | Perspektif düzeltme | `getPerspectiveTransform`, `warpPerspective` | 4 işaret merkezi formdaki gerçek yerlerine (0,5 ölçekte) taşınır → 1240 x 1754 sabit boyutlu kuşbakışı görüntü. Böylece baloncukların beklenen konumları bilinir. |
| 4 | Eşikleme | `adaptiveThreshold(GAUSSIAN, 51, 12, BINARY_INV)`, `morphologyEx(OPEN, 2x2)` | Otsu tek genel eşik verir, gölgeli bölgeyi topluca "mürekkep" sayabilir (bkz. şekil). Blok 51 > baloncuk çapı 32: dolu baloncuğun içi de koyu kalır. C = 12 kâğıt dokusunu bastırır. Açma tek piksellik gürültüyü siler. |
| 5 | Baloncuk bulma | `findContours(RETR_TREE)`, `contourArea`, `boundingRect`, `arcLength` | Alan beklenen π·r²'nin 0,5–1,8 katı; en-boy 0,75–1,33; dairesellik 4π·A/P² ≥ 0,65. Hiyerarşi: ebeveyni baloncuk olan kontur (boş halkanın iç deliği) atlanır. Merkezler x'e göre 10, y'ye göre 10 kümeye ayrılır (en az 3 üyeli kümeler; rakam "0" gibi tek tük konturlar böylece elenir) → (soru, şık) ızgarası. Küme sayısı tutmazsa en yakın şablon konumuna eşleme yapılır. |
| 6 | Doluluk oranı | `circle` maske, `bitwise_and`, `countNonZero` | Baloncuğun iç dairesi (yarıçapın %65'i) — halka çizgisi sayılmaz, boş baloncuk ≈ 0 çıkar. |
| 7 | Karar | eşik = 0,45 | En yüksek oran < 0,45 → **BOŞ**; ikinci en yüksek ≥ 0,45 → **ÇİFT**; aksi hâlde en yüksek oranlı şık. |
| 8 | Puan + CSV | — | Puan = doğru / 20 · 100. Çift işaret puan almaz, ayrı sayılır. CSV `;` ayraçlı, UTF-8-BOM. |

![Otsu ve uyarlamalı eşik](gorseller/otsu_uyarlamali.png)

### Karar eşiğinin seçimi

Normal profillerden 50 sentetik kâğıtta 4013 boş ve 987 dolu baloncuğun oranı ölçüldü (defter, bölüm 8):
boşların en yükseği **0,006**, doluların en düşüğü **0,536**. Aradaki her değer bu veride hatasız ayırır.
**0,45** seçildi: yarım karalanmış/silinmiş izlerin (0,2–0,4) işaret sayılmaması için boşluğun ortasından (~0,27)
yüksek, karanlık/gölgeli fotoğraflarda dolu oranların 0,54'e kadar inmesi nedeniyle 0,5'ten biraz düşük.

## 4. Müfredat haftası eşlemesi

| Müfredat haftası | Projedeki karşılığı | Kod |
|---|---|---|
| Geometrik dönüşüm | Homografi ile perspektif düzeltme; form ölçek dönüşümü | `perspektif_duzelt` |
| Filtreleme | Gauss bulanıklığı (gürültü bastırma), Canny öncesi yumuşatma | `on_isle` |
| Nesne tespiti | Köşe işaretlerinin ve baloncukların kontur + şekil süzgeciyle bulunması | `kose_isaretlerini_bul`, `baloncuklari_bul` |
| Morfoloji | Eşik sonrası 2x2 açma; yedek yolda kenar genişletme (dilate) | `esikle`, `kose_isaretlerini_bul` |
| Segmentasyon | Uyarlamalı / Otsu eşikleme ile mürekkep–kâğıt ayrımı | `esikle`, `kose_isaretlerini_bul` |
| Özellik çıkarma | Alan, en-boy, dairesellik, dörtgenlik, çevre kontrastı; baloncuk doluluk oranı | `_isaret_adaylari`, `doluluk_oranlari` |

## 5. Sınama

### Veri
Gerçek fotoğraf toplamak süre gerektirdiğinden `optik/ornek_uret.py` ile sentetik veri üretildi: form rastgele
cevaplarla düzensiz "kalem" dolgusuyla doldurulur (her soru %5 boş, %5 çift), sonra fotoğraf benzetimi uygulanır
(perspektif köşe kayması, döndürme, ölçek, ışık gradyanı, yumuşak gölge, karanlık, Gauss gürültü, bulanıklık,
JPEG, ahşap masa dokusu). Her kâğıdın gerçek cevapları bilindiği için doğruluk birebir ölçülür.

### Sonuçlar (`python degerlendir.py 20`, Windows, CPU)

| Profil | Kâğıt | Okunamayan | Kâğıt doğruluğu | Soru doğruluğu | Boş/çift tespiti | Köşe işaretiyle | ms/kâğıt |
|---|---|---|---|---|---|---|---|
| kolay | 20 | 0 | %100 | %100 | 44/44 | 20 | 45,8 |
| eğik (±12°, %10 perspektif) | 20 | 0 | %100 | %100 | 38/38 | 19 | 44,7 |
| karanlık (%45 ışık) | 20 | 0 | %100 | %100 | 45/45 | 20 | 47,7 |
| gölgeli | 20 | 0 | %100 | %100 | 42/42 | 20 | 48,0 |
| bulanık (7x7) | 20 | 0 | %100 | %100 | 33/33 | 20 | 44,3 |
| **Toplam normal** | **100** | **0** | **%100** | **%100 (2000/2000)** | **202/202** | **99** | **~46** |

"Kâğıt doğruluğu": 20 sorunun hepsi doğru okunan kâğıt oranı. Eğik profilde 1 kâğıtta köşe işaretleri yerine
kâğıt kenarı yedeği kullanıldı ve yine hatasız okundu. Defterde ayrıca `ornekler/kagitlar` içindeki 12 kâğıt
gerçek cevaplarla karşılaştırıldı: 240/240.

### Başarılı örnek

Eğik çekilmiş `ogrenci_04_egik.jpg`: 4 işaret bulundu, 100/100 baloncuk konturu kontur sıralamasıyla yerleşti,
soru 16 ÇİFT (B+E), soru 19 BOŞ olarak doğru uyarıldı; okuma 45 ms.

![Sonuç](gorseller/adim_7.jpg)

### Başarısız ve zor örnekler (ölçülmüş)

![Zor örnekler](gorseller/zor_ornekler.png)

| Zor profil | 10 kâğıtta sonuç | Ne oldu? | Neden? |
|---|---|---|---|
| Aşırı eğim (±35°, %30 perspektif) | 1 okunamadı; 3 kâğıt tam doğru; soru doğruluğu %36 | Köşe işaretleri hiç bulunamadı (0/10), kâğıt kenarı yedeği kullanıldı. | Güçlü perspektifte işaretler en-boy > 1,4 ve çok küçük çıkar, süzgeçten geçemez. Kenar yedeğinde kâğıt köşesi birkaç piksel kaçınca uzak taraftaki baloncuklar şablon konumundan kayar; okunan oranlar yanlış baloncuktan gelir. |
| Köşe işareti kapalı (sağ-üst işaret beyaz parçayla örtülü) | **10/10 doğru** (kurtarıldı) | İşaret bulunamadı, kâğıt kenarı yedeği devreye girdi, uyarı verildi. | Kâğıt kenarı masadan ayırt edilebildiği için yedek yol başarılı. Kâğıt da kenardan kesik/kapalı olsaydı okuma başarısız olurdu. |
| Çok hafif kurşun kalem (kalem tonu ~215, kâğıt ~240) | 0/10 kâğıt doğru, soru doğruluğu %6,5 | İşaretli şıkların hemen hepsi BOŞ okundu. | Kalem–kâğıt farkı (~25 gri düzeyi) uyarlamalı eşiğin C = 12 payını aşmasına rağmen bulanıklık ve JPEG sonrası dolgu parçalı kalıyor; iç dairedeki oran 0,45'in çok altında. C düşürülürse kâğıt dokusu gürültüsü işaret sayılır. |
| Aşırı karanlık (%12 ışık + gürültü σ = 10) | 10/10 okunamadı | "Köşe işaretleri ve kâğıt kenarı bulunamadı" hatası. | Kâğıt ~28, işaret ~5 gri düzeyi: çevre kontrastı 40 eşiğinin altında; Canny de kâğıt kenarını gürültüden ayıramıyor. |
| Çok bulanık (31x31 Gauss) | 10/10 okunamadı | İşaretler ve kâğıt kenarı bulunamadı. | Kare işaretin köşeleri yuvarlanıyor: `approxPolyDP` 4 köşe vermiyor / dörtgenlik süzgecini geçemiyor. **Not:** dörtgenlik süzgeci eklenmeden önce bu profil %80–100 okunuyordu; süzgeç, eğik profilde köşe işaretinin bulunma oranını 4 kâğıtlık denemede 1/4'ten 3/4'e (20 kâğıtta 19/20) çıkardığı için tercih edildi (bilinçli ödünleşim). |

## 6. Sınırlılıklar

- Sınama sentetik fotoğraflarla yapıldı; gerçek kâğıt/kamera ile ayrıca sınanmalıdır (kâğıt kıvrılması, parlama,
  farklı kalem türleri sentetik veride yoktur).
- Form ölçüleri sabittir; farklı bir form için `FormTasarimi` alanları değiştirilmelidir.
- Ad Soyad / numara alanı okunmaz; öğrenci dosya adıyla tanımlanır.
- Kâğıt kıvrımı (düzlem dışı bükülme) homografiyle düzeltilemez.

## 7. Geliştirme fikirleri

- Öğrenci numarası için baloncuklu numara alanı (aynı doluluk yöntemiyle okunur).
- Çok hafif işaretler için uyarlamalı karar: her sorunun kendi şıkları arasında göreli karşılaştırma
  (en yüksek oran diğerlerinin k katı ise işaretli say).
- Karanlık fotoğraflar için CLAHE ile yerel kontrast artırma ön adımı.
- Köşe işaretlerinin içine küçük beyaz kare koyup (iç içe kontur) yanlış adayları tamamen elemek.
- Bulanıklık için işaret süzgecinde `approxPolyDP` yerine `minAreaRect` doluluğu + hiyerarşi kontrolü.

## 8. Kullanılan araçlar

Python 3.14, OpenCV 5.1, NumPy 2.5, Matplotlib 3.11, Pillow 13, Streamlit 1.68, nbformat/nbclient (defter).
