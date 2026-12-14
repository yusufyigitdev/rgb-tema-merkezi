# RGB Tema Merkezi 2.0: "Canlı ışıklar" tasarımı

Tarih: 2026-12-14 · Sahibi: Yusuf Yiğit · Durum: onaylandı (yön), ayrıntılar bu belgede

## Amaç ve neden

RGB Tema Merkezi bugün iyi bir ayar paneli: ışıklar ve Windows görünümü tek dokunuşla birlikte değişiyor.
Hedef, bunu açan kişinin ilk dakikada "vay" dediği, kullanırken keyif aldığı, bilgisayarının bir bütün olarak
canlı ve kendine ait hissettirdiği bir ürüne çevirmek. Kullanıcı (Yusuf) bunu ödül alacak kalitede, herkesin
kullanmak isteyeceği bir uygulama olarak tarif etti; zaman ve bütçe sınırı yok.

Bunun önkoşulu güvenilirlik: hayran kalınan uygulama önce hiç bozulmayan uygulamadır. 14 Aralık'ta Synapse
güncellemesiyle klavyenin bozulması ve art arda dört sürüm kurdurulması bunun tersiydi.

## Hedefler

1. **Ekranla yaşayan ışıklar (Ekran senkronu):** ışıklar ekrandaki görüntünün renklerini anlık taşır
   (film, oyun, masaüstü). Gecikme < 50 ms, işlemci kullanımı < %2 (6 çekirdekli Ryzen 5600X'te ölçülür).
2. **Oyunu anlayan ışıklar:** CS2'nin resmi Game State Integration verisiyle can, ölüm, bomba, raunt
   sonucu ışıklara yansır. Herhangi bir oyun açıldığında o oyuna atanmış tema kendiliğinden gelir.
3. **Müziğe nefes alan ışıklar:** bilgisayarda çalan ses (WASAPI loopback) ritim ve enerjiye göre
   yumuşak dalgalanır; sert yanıp sönme yok.
4. **Duvar kâğıdından tema:** kullanıcı bir resim seçer; ışık rengi, Windows vurgu rengi ve açık/koyu
   mod resimden çıkarılır, tek dokunuşta uygulanır ve "Kendi temalarım"a eklenir.
5. **Gün boyu yaşayan renk:** seçilen temanın tonu gün içinde (gün doğumu/batımı konuma göre) sıcaktan
   serine fark edilmeden kayar. İsteğe bağlı.
6. **İlk açılış deneyimi:** ilk açılışta 30 saniyelik karşılama: cihazları bulup canlı önizlemede gösterir,
   bir tema seçtirir, gerisini kendisi kurar.
7. **Hiç bozulmayan altyapı:** kendini onaran bağlantılar, sessiz otomatik güncelleme, her sürüm öncesi
   gerçek donanımda test.

## Hedef olmayanlar

- Corsair iCUE ve MSI Mystic Light SDK ile birlikte çalışma (lisans/yetki sorunları; 1.7.0 notu).
- Makro, tuş atama, DPI yönetimi (üretici uygulamalarının işi).
- macOS / Linux.
- Mobil uygulama ya da bulut hesabı (bu sürümde).

## Anti-hedefler (çalışsa bile başarısızlık sayılır)

- Oyunda FPS düşürmesi ya da fark edilir gecikme.
- Göz yoran yanıp sönme, sert geçiş, ışık kırpışması.
- Kullanıcıya sık sık "yeni sürüm kur" dedirtmek; test edilmemiş sürüm yayınlamak.
- Kullanıcının üretici uygulamasını silmesini şart koşmak.
- Gizlilik ihlali: ekran görüntüsü ya da ses diske yazılmaz, dışarı gönderilmez.

## Kısıtlar

- Mevcut yığın: Python 3.12, PySide6 + QFluentWidgets arayüz, OpenRGB 1.1 (programla gelir),
  PyInstaller + Inno Setup, GitHub Actions.
- Işık kanalları: OpenRGB + üretici köprüleri (Synapse, G HUB, Armoury Crate, SteelSeries GG); 1.8.2'den
  beri renk her iki yoldan birden gider.
- OpenRGB'nin yazma hızı cihaza göre ~30-60 güncelleme/sn; canlı modlar bu sınırda kalmalı.
- Windows etkinleştirilmemiş bilgisayarlarda Ayarlar'ın kişiselleştirme sayfaları kilitli; uygulama bu
  ayarları kayıt defterinden yapıyor ve öyle kalmalı.
- Test donanımı: Yusuf'un bilgisayarı (RX 6700 XT, BlackWidow V4 X, B550M PRO-VDH, G203). Başka marka
  cihazlar sahte (mock) testlerle sınanır.

## Yaklaşımlar

**A. Mevcut uygulamaya katman katman eklemek (seçilen).** Canlı modlar ortak bir "ışık motoru" etrafında
modüller olarak eklenir; arayüz aynı Fluent tasarım dilinde genişler. Artı: çalışan temel, testler ve kurulum
korunur; her aşama ayrı test edilip yayınlanabilir. Eksi: Python'da ekran yakalama ve ses analizi için
performansa dikkat gerekir (DXGI Desktop Duplication + numpy, düşük çözünürlük).

**B. Işık motorunu ayrı bir yerel hizmete (Rust/C++) taşımak.** Artı: en düşük gecikme ve işlemci kullanımı.
Eksi: iki dil, iki derleme, daha uzun yol; kullanıcıya görünür fayda aşamalı yaklaşımla da elde ediliyor.
Gerekirse ileride yalnızca ekran yakalama bölümü yerel modüle taşınır.

**C. Baştan yeniden yazmak (ör. WinUI 3 / C#).** Artı: Windows'a en yerli görünüm. Eksi: çalışan her şeyi
yeniden yapmak; aylarca görünür ilerleme yok. Reddedildi.

Seçim: A. Yön kullanıcı tarafından onaylandı ("doğru geliyor"); nasıl yapılacağı bize bırakıldı.

## Tasarım

### Işık motoru (çekirdek)
Tek bir motor iş parçacığı saniyede en fazla 60 kare üretir. Her kare için aktif **kaynak** bir renk ya da
bölge başına renk listesi verir: Sabit tema, Nefes, Renk döngüsü (mevcut), Ekran, Ses, Oyun, Gün boyu.
Kaynaklar katmanlanabilir (örnek: Oyun olayları, Ekran'ın üstüne kısa bir efekt bindirir). Motor çıktıyı
cihaz kalibrasyonundan geçirir ve kanallara (OpenRGB + üretici köprüleri) dağıtır; değişmeyen renkleri
göndermez. Pencere kapalıyken motor arka plan yardımcısında çalışır (şu an pencere ile arka plan ayrı ayrı
ışık gönderiyor; tek sahiplik kuralı korunur: pencere açıkken pencere, kapalıyken yardımcı).

### Ekran senkronu
DXGI Desktop Duplication ile birincil ekran 64x36'ya küçültülerek yakalanır; kenar bölgeleri ve baskın renk
çıkarılır. Cihazların fiziksel yeri bilinmediği için varsayılan: kasa ve ekran kartı = ekranın genel tonu,
klavye = alt kenar, mouse = sağ alt. Kullanıcı "cihaz yerleşimi" ekranında sürükleyerek değiştirebilir.
Renk yumuşatma (üstel ortalama) kırpışmayı önler; siyah sahnelerde ışık tamamen sönmez, en düşük parlaklık
korunur. Korumalı içerik (DRM) siyah gelirse son renkte kalınır.

### Oyun
- Oyun algılama: tam ekran uygulamanın exe adı; kullanıcı her oyuna bir tema atayabilir; bilinen oyunlar için
  hazır öneriler (CS2, Valorant, GTA V, Minecraft…).
- CS2 GSI: kurulumda (kullanıcı onayıyla) CS2'nin cfg klasörüne `gamestate_integration_rgbtema.cfg` yazılır;
  uygulama 127.0.0.1'de küçük bir HTTP dinleyici açar. Olaylar: can (kırmızıya kayma), ölüm (kısa sönme),
  bomba kuruldu (nabız, kalan süreye göre hızlanan), raunt kazan/kaybet (takım rengi parlaması).
  Steam kütüphane klasörü libraryfolders.vdf'ten bulunur.

### Ses
WASAPI loopback ile varsayılan çıkış cihazı; 20 ms pencereler, enerji ve bas bandı; parlaklık ve renk
doygunluğu müziğe göre nefes alır. Tema rengi korunur, yalnızca yoğunluk değişir (göz yormaz).

### Duvar kâğıdından tema
Resim seçilir (ya da mevcut duvar kâğıdı); k-means ile 5 baskın renk; en canlı ve okunaklı renk ışık,
daha koyu türevi vurgu rengi; resmin parlaklığına göre açık/koyu mod önerisi. Önizleme gösterilir,
"Uygula" ile tema olarak kaydedilir.

### Gün boyu renk
Mevcut gün doğumu/batımı hesabı kullanılır; ton gün ortasında temanın kendisi, sabah ve akşam hafif sıcak,
gece hafif serin ve kısık. Değişim dakikada en fazla %1.

### İlk açılış deneyimi
Ayarlar dosyası yoksa karşılama ekranı: (1) "Cihazların aranıyor" canlı listesi, (2) tema seçimi büyük
kartlarla, (3) "Canlı modları dene" kısa tanıtımı (Ekran senkronu 5 sn gösterim), (4) bitti. Atlanabilir.

### Arayüz
Yeni "Canlı" sayfası (gezinmede Temalar'ın altında): her canlı mod büyük bir kart, açık olan kart ışıkların
canlı önizlemesini gösterir. Tasarım dili mevcut Fluent; animasyonlar 150-250 ms, hareket azaltma ayarına uyar.

### Güvenilirlik ve sürüm süreci
- Kanal sağlığı: her kanal (OpenRGB, köprüler) son başarılı yazma zamanını tutar; Cihazlar sayfasında durum
  noktası; kopan kanal kendini yeniden kurar.
- Sessiz otomatik güncelleme (1.9.0'da yapıldı).
- Süreç: geliştirme `deneme` dalında; CI test + ön sürüm; Yusuf'un bilgisayarında gerçek test (yeniden
  başlatma dahil); ancak sonra `main` ve herkese açık sürüm. Her aşama tek sürüm.
- Performans testi CI'da: motorun kare süresi ve işlemci kullanımı ölçülür, eşik aşılırsa derleme durur.

## Aşamalar (her biri tek herkese açık sürüm)

0. 1.9.0: klavye düzeltmesi + otomatik güncelleme (bitmek üzere).
1. 2.0.0: ışık motoru yeniden yapısı + Ekran senkronu + Canlı sayfası.
2. 2.1.0: Ses + Gün boyu renk.
3. 2.2.0: Oyun teması + CS2 GSI.
4. 2.3.0: Duvar kâğıdından tema + İlk açılış deneyimi + parlatma.

## Kullanıcının kararları
- Yön ve yedi hedef: onaylandı.
- Test sürümlerinin GitHub'da "ön sürüm" olarak paylaşılması: onaylandı ("tüm imkanlar sağlanacak").

## Yapıcı incelemesinden sonra verilen kararlar (bizim kararlarımız, değiştirilebilir)
1. **Canlı modlarda kanal:** saniyede çok kare gerektiren modlar (Ekran, Ses, Oyun efektleri, Nefes, Döngü)
   yalnızca OpenRGB ile gider; üretici köprüleri o sırada duraklatılır (iki yazıcı kırpışma yapar). Sabit renk
   ve Gün boyu renk her iki yoldan gider (1.8.2 davranışı). Köprüye kare başına yol eklenmez.
2. **"İşlemci < %2" ölçüsü:** uygulamanın kendi süreci (motor + yakalama), 30 kare/sn, Yusuf'un 5600X'inde
   Görev Yöneticisi ölçüsü. OpenRGB ve üretici servisleri hariç. CI'da gerçek ekran yok: CI kapısı sentetik
   karelerle motor kare süresi (< 4 ms ortalama) ölçer; gerçek %2 kontrolü her aşamada Yusuf'un bilgisayarında.
3. **Katmanlar:** aynı anda tek bir *temel kaynak* (Sabit, Nefes, Döngü, Ekran, Ses); Ekran ile Ses birbirini
   dışlar. Üstüne *olay katmanı* (CS2 olayları) kısa efekt bindirir. Oyuna atanmış tema, oyun açıkken temel
   kaynağın rengini değiştirir. Gün boyu renk yalnızca Sabit kaynağın tonunu kaydırır. Otomatik açık/koyu tema
   etkilenmez.
4. **Pencere kapalıyken:** seçili canlı mod arka plan yardımcısında da çalışır (film izlerken pencere açık
   olmaz). Yakalama modülleri yalnızca o mod açıkken yüklenir; Sabit modda yardımcı bugünkü kadar hafif kalır.
5. **Store sürümü:** aynı özellikler (otomatik güncelleme hariç; onu Store yapar). CS2 cfg dosyası kullanıcı
   onayıyla yazılır; tam güvenli masaüstü uygulaması (runFullTrust) olduğu için mümkün; her aşamada MSIX de
   test edilir.

## Yapıcıya bırakılanlar (bizim kararlarımız, değiştirilebilir)
- Ekran yakalama kütüphanesi (dxcam ya da doğrudan d3d11 ctypes); numpy kullanımı.
- Cihaz yerleşimi varsayılanları ve yumuşatma katsayıları.
- CS2 olaylarının renk/efekt ayrıntıları.
- Canlı sayfasının kart düzeni.
