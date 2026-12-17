"""Sunum slaytlarını (HTML) üretir; şemalar proje_dosyasi.html içinden alınır.
PDF'e çevirmek için Edge/Chrome ile 'yazdır' ya da --print-to-pdf kullanılır."""
import re
from pathlib import Path

D = Path(__file__).resolve().parent
rapor = (D / "proje_dosyasi.html").read_text(encoding="utf-8")
svgler = re.findall(r"<svg.*?</svg>", rapor, flags=re.S)
mimari, akis = svgler[0], svgler[1]
mimari = re.sub(r'width="\d+" height="\d+"', 'width="100%" height="100%"', mimari, count=1)
akis = re.sub(r'width="\d+" height="\d+"', 'width="100%" height="100%"', akis, count=1)

CSS = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", Arial, sans-serif; color: #1b2a3a; }
.s { width: 1280px; height: 720px; padding: 48px 64px; position: relative; page-break-after: always; overflow: hidden; background: #fff; }
.s h2 { font-size: 38px; margin: 0 0 22px; color: #0b3d6b; }
.s h2::after { content: ""; display: block; width: 80px; height: 5px; background: #e08a00; margin-top: 10px; border-radius: 3px; }
.s p, .s li { font-size: 25px; line-height: 1.45; }
.s ul { margin: 0; padding-left: 28px; }
.s li { margin-bottom: 8px; }
.alt { position: absolute; bottom: 18px; left: 64px; right: 64px; font-size: 14px; color: #8a97a6; display: flex; justify-content: space-between; }
.kapak { background: #0b3d6b; color: #fff; display: flex; flex-direction: column; justify-content: center; }
.kapak h1 { font-size: 62px; margin: 0 0 14px; }
.kapak .k1 { font-size: 26px; opacity: .85; }
.kapak .k2 { font-size: 24px; margin-top: 50px; line-height: 1.6; }
.iki { display: flex; gap: 36px; align-items: flex-start; }
.iki > div { flex: 1; }
img { max-width: 100%; }
table { border-collapse: collapse; width: 100%; font-size: 22px; }
th, td { border-bottom: 1px solid #d5dbe3; padding: 6px 10px; text-align: left; }
th { background: #eef2f7; }
.yesil { color: #17733a; font-weight: 700; }
.kirmizi { color: #b3261e; font-weight: 700; }
.buyuk { font-size: 64px; font-weight: 800; color: #17733a; line-height: 1; }
.kutu { background: #f4f7fb; border-left: 6px solid #0b3d6b; padding: 16px 22px; border-radius: 6px; font-size: 23px; }
.demo { background: #e08a00; color: #fff; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }
.demo h1 { font-size: 80px; margin: 0; }
.demo p { font-size: 28px; }
svg text { font-family: "Segoe UI", Arial, sans-serif; }
"""


def alt(n):
    return f'<div class="alt"><span>Optik Cevap Kâğıdı Okuyucu · Ahmet Bilgin</span><span>{n}</span></div>'


slaytlar = [
    """<div class="s kapak">
  <div class="k1">Görüntü İşleme Teknikleri – Dönem Projesi</div>
  <h1>Optik Cevap Kâğıdı Okuyucu</h1>
  <div class="k1">Telefon fotoğrafından optik form okuma ve puanlama · Python + OpenCV</div>
  <div class="k2">Ahmet Bilgin · 255815051<br>github.com/bilgin14531923/optik-okuyucu</div>
</div>""",
    f"""<div class="s"><h2>Problem ve amaç</h2>
  <div class="iki"><div><ul>
    <li>Kâğıt sınavları elle okumak <b>uzun sürer ve hataya açıktır</b></li>
    <li>Uygulama, formun <b>telefon fotoğrafından</b> işaretli şıkları bulur</li>
    <li>Cevap anahtarıyla karşılaştırır, <b>puanlar</b>, sonuçları <b>CSV</b>'ye yazar</li>
    <li>Bütün sınıf <b>toplu</b> okunabilir</li>
    <li>Yalnız klasik görüntü işleme: <b>derin öğrenme yok</b>, CPU'da kâğıt başına ≈ 0,05 sn</li>
  </ul></div>
  <div style="flex:.55"><img src="gorseller/gercek_yan_cekim_foto.jpg" style="border-radius:8px;box-shadow:0 4px 16px #0003"></div></div>
  {alt(2)}</div>""",
    f"""<div class="s"><h2>Akış diyagramı</h2>
  <div class="iki"><div style="flex:1.1;height:530px">{akis}</div>
  <div style="flex:.9"><ul style="margin-top:20px">
    <li>Köşedeki 4 kare → kâğıdın yeri</li>
    <li>Kare yoksa <b>kâğıt kenarı</b> yedeği</li>
    <li><b>Yön bulma:</b> yan/ters çekim düzelir</li>
    <li>Perspektif ile düzleştir</li>
    <li>Baloncukları konturla bul</li>
    <li>Doluluk oranı → şık / <b>boş</b> / <b>çift</b></li>
  </ul></div></div>
  {alt(3)}</div>""",
    f"""<div class="s"><h2>Adım adım görüntü işleme</h2>
  <img src="gorseller/adim_adim.png" style="width:86%;display:block;margin:0 auto">
  <table style="margin-top:12px;font-size:17px">
    <tr><th>Adım</th><th>OpenCV</th><th>Parametre</th><th>Neden</th></tr>
    <tr><td>Ön işleme</td><td>cvtColor, GaussianBlur</td><td>5×5</td><td>Gürültüden sahte kontur çıkmasın</td></tr>
    <tr><td>Köşe kareleri</td><td>adaptiveThreshold, findContours, approxPolyDP</td><td>4 köşe, kenar oranı ≤ 1,4</td><td>Formun 4 köşesini bulmak</td></tr>
    <tr><td>Düzleştirme</td><td>getPerspectiveTransform, warpPerspective</td><td>4 nokta → 1240×1754</td><td>Eğik fotoğrafı düz yapmak</td></tr>
    <tr><td>Eşik + morfoloji</td><td>adaptiveThreshold, morphologyEx</td><td>Gauss, blok 51; açma 2×2</td><td>Gölgeye dayanıklı siyah-beyaz</td></tr>
    <tr><td>Baloncuk + karar</td><td>findContours (RETR_TREE), countNonZero</td><td>dairesellik ≥ 0,65; eşik 0,45</td><td>Dolu şıkkı ayırmak</td></tr>
  </table>
  {alt(4)}</div>""",
    f"""<div class="s"><h2>Mimari</h2>
  <div style="height:430px;margin-top:6px">{mimari}</div>
  <div class="kutu" style="margin-top:14px">Arayüz yalnız <b>optik/</b> paketindeki sınıfları çağırır; aynı okuyucu arayüzde, toplu okuma betiğinde ve notebook'ta kullanılır.</div>
  {alt(5)}</div>""",
    f"""<div class="s"><h2>Sonuçlar</h2>
  <div class="iki">
   <div><div class="buyuk">100/100</div><p style="margin-top:6px">gerçek telefon fotoğrafında<br>(5 basılı form, cevapları biliniyor)</p>
        <div class="buyuk" style="margin-top:26px">2000/2000</div><p style="margin-top:6px">eğik, karanlık, gölgeli, bulanık<br>sınama kâğıtlarında</p></div>
   <div><table>
     <tr><th>Zor durum</th><th>Doğruluk</th></tr>
     <tr><td>Köşe karesi kapalı</td><td class="yesil">%100</td></tr>
     <tr><td>Aşırı eğim (±35°)</td><td class="kirmizi">%36</td></tr>
     <tr><td>Çok hafif kurşun kalem</td><td class="kirmizi">%6,5</td></tr>
     <tr><td>Aşırı karanlık / bulanık</td><td class="kirmizi">%0</td></tr>
   </table>
   <p style="font-size:20px;margin-top:14px">Boş ve çift işaretlerin <b>hepsi</b> doğru uyarıldı.</p></div>
  </div>
  {alt(6)}</div>""",
    f"""<div class="s"><h2>Gerçek fotoğraf: yan çekim ve elle doldurma</h2>
  <div class="iki" style="gap:20px">
   <div><img src="gorseller/gercek_yan_cekim_foto.jpg" style="height:470px;object-fit:contain;width:100%"><p style="font-size:18px;text-align:center">Telefonla yan çekilmiş</p></div>
   <div><img src="gorseller/gercek_yan_cekim_sonuc.jpg" style="height:470px;object-fit:contain;width:100%"><p style="font-size:18px;text-align:center">Yönü bulunmuş, 20/20 doğru</p></div>
   <div><img src="gorseller/gercek_elle_doldurulmus_sonuc.jpg" style="height:470px;object-fit:contain;width:100%"><p style="font-size:18px;text-align:center">Tükenmez kalem: boş (2) ve çift (6) uyarısı</p></div>
  </div>
  {alt(7)}</div>""",
    f"""<div class="s"><h2>Ekstra özellikler ve karşılaşılan sorunlar</h2>
  <div class="iki"><div><p><b>Ekstra özellikler</b></p><ul style="font-size:22px">
    <li>Boş / çift işaret uyarısı</li><li>Bütün sınıfı toplu okuma + CSV</li>
    <li>Kâğıt kenarı yedeği</li><li>Yan / ters çekimde yön bulma</li>
    <li>Kamera ile çekim, basılabilir form üretici</li><li>Sınama verisi üretici</li></ul></div>
  <div><p><b>Sorun → çözüm</b></p><ul style="font-size:22px">
    <li>Boş halkanın iç deliği ikinci baloncuk sayılıyordu → <b>RETR_TREE</b></li>
    <li>Dolu baloncuğun ortası açık kalıyordu → blok &gt; baloncuk çapı</li>
    <li>Yan çekilen kâğıt 90° dönük okunuyordu → <b>4 yön denenir</b></li>
    <li>Köşe karesi kapanınca okunmuyordu → <b>Canny</b> ile kâğıt kenarı</li></ul></div></div>
  {alt(8)}</div>""",
    """<div class="s demo"><h1>Canlı demo</h1>
  <p>Boş form → cevap anahtarı → fotoğraf yükle → adım adım sonuç → toplu okuma</p>
  <p style="font-size:24px;margin-top:40px;opacity:.9">github.com/bilgin14531923/optik-okuyucu</p></div>""",
]

html = f'<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>Optik Okuyucu – Sunum</title><style>{CSS}</style></head><body>{"".join(slaytlar)}</body></html>'
(D / "sunum.html").write_text(html, encoding="utf-8")
print("ok", len(slaytlar))
