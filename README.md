# RGB Theme Center

🇬🇧 [English](README.en.md)

<p align="center"><img src="ekran_goruntuleri/acilis.png" width="520" alt="RGB Theme Center açılış ekranı"></p>

<p align="center"><b><a href="https://apps.microsoft.com/detail/9P47K8K792B1">⬇️ Microsoft Store'dan ücretsiz indir</a></b></p>

**Tek tıkla bilgisayarının ışıklarını ve Windows görünümünü aynı renge getirir.**
Bir tema seçtiğinde klavye, mouse, fanlar, ekran kartı ve anakart ışıkları; Windows vurgu rengi (görev çubuğu, Başlat, pencere başlıkları) ve duvar kâğıdı birlikte değişir.

![Temalar](ekran_goruntuleri/temalar.png)

## Neden?

Işıklar için bir program, Windows rengi için ayarlar, duvar kâğıdı için başka bir şey… Üstelik aynı renk kodu her cihazda farklı görünür: klavye pembeye, fanlar turuncuya kaçar. RGB Theme Center bunu çözer:

- **Tek tıkla tema:** ışıklar + Windows vurgu rengi + duvar kâğıdı birlikte.
- **Cihaz başına renk eşitleme:** her cihazın kırmızı/yeşil/mavi gücü ayrı ayarlanır, böylece aynı renk her cihazda gözle aynı görünür. Ayarlar her renk için ayrı saklanır.
- **Markadan bağımsız:** Razer, Logitech, Corsair, MSI, ASUS, Gigabyte… [OpenRGB](https://openrgb.org)'nin tanıdığı her cihaz.

## Özellikler

- **Windows 11 tasarımı:** Ayarlar uygulamasıyla aynı görünüm; Windows açık/koyu moduna kendiliğinden uyar
- 12 hazır tema ve kendi temalarını kaydetme
- Yumuşak renk geçişi, **Nefes** ve **Renk döngüsü** efektleri
- Genel parlaklık, tüm ışıkları kapatma, **gece modu** (koyu temada ışıkları kısar)
- **Otomatik açık/koyu tema:** şehrine göre gün doğumu/batımı ya da kendi saatlerin; oyun oynarken geçişi bekler
- Geçişte o moda ait duvar kâğıdı, parlaklık, **fare imleci, vurgu rengi, dokunmatik klavye teması, .theme dosyası**, gri tonlama filtresi ve kendi betiğin
- **Erteleme** (1 saat, 3 saat, sonraki geçişe kadar), **kısayollar** (Ctrl+Alt+D, Ctrl+Alt+E), **pil ile koyu tema**
- Uykudan uyanınca ışıkları ve doğru modu yeniden uygular; yeni sürüm çıkınca haber verir
- Koyu/açık tema, şeffaflık, görev çubuğu hizası, duvar kâğıdı yerleşimi, monitör parlaklığı (DDC/CI)
- Windows açılışında ışıkları pencere açmadan uygular
- **Üretici uygulamalarıyla birlikte çalışır:** Razer Synapse, Logitech G HUB, ASUS Armoury Crate ya da SteelSeries GG kuruluysa o markanın cihazlarına renk, uygulamanın kendi resmi kanalından gönderilir; makroların, DPI ve tuş ayarların yerinde kalır. Diğer üretici programları için uyarı gösterir, istersen "kalsın" diyebilirsin
- **Windows Dinamik Aydınlatma:** Windows 11'in ışık sistemini destekleyen her marka cihaz, tek anahtarla temanın Windows vurgu rengine bağlanır
- Windows ayarlarını değiştirmeden önce yedek alır; tek tıkla eski haline döner

![Işık efektleri](ekran_goruntuleri/efekt.png)

## Kurulum

**Kolay yol:** [Microsoft Store'dan indir](https://apps.microsoft.com/detail/9P47K8K792B1). Store sürümü ışıkları ve monitör parlaklığını yönetir; Windows vurgu rengini, duvar kâğıdını ve koyu/açık temayı **değiştirmez** (Microsoft kuralları gereği).

**Windows görünümü özellikleri de dahil tam sürüm:**

1. [Sürümler](../../releases) sayfasından **RGB-Tema-Merkezi-…-kurulum.exe** dosyasını indirip çalıştır. Hepsi bu.
   - **OpenRGB programla birlikte gelir**, ayrıca indirmen gerekmez; program onu arka planda kendisi başlatır.
   - Kurulumdaki **"PawnIO sürücüsünü kur"** kutusu anakart, RAM ve fan ışıkları içindir. Windows bir kez onay ister.
   - Kurulumsuz kullanmak istersen **…-tasinabilir.zip** dosyasını bir klasöre aç ve `RGB Tema Merkezi.exe`'yi çalıştır.
   - OpenRGB'yi zaten kendin kurup kullanıyorsan program seninkine bağlanır, kendi kopyasını başlatmaz.

> Program yönetici izni istemez. Ayarların `%APPDATA%\RGB Tema Merkezi` klasöründe saklanır.
> Windows SmartScreen "tanınmayan uygulama" uyarısı verirse: **Ek bilgi → Yine de çalıştır**. (Program imzalı değil; kaynak kodu bu depoda.)

Işıklara bağlanamazsa program yine açılır: Windows görünümü özellikleri çalışır, ışıklar bulunduğunda kendiliğinden bağlanır.

## İlk ayar: renkleri eşitleme

1. Bir tema seç (ör. **Buz mavisi**).
2. **Cihaz ayarı** sayfasında her cihaz için sekme var. Bir cihaz diğerlerinden farklı görünüyorsa:
   - pembe/mor kaçıyorsa **Mavi gücü**'nü,
   - sarı/turuncu kaçıyorsa **Yeşil gücü**'nü azalt,
   - fazla parlaksa **Parlaklık**'ı düşür.
3. Fan ve soğutucu gibi anakarta bağlı ışıklarda her bağlantı (JRAINBOW1, JRAINBOW2…) ayrı ayarlanabilir.

Ayarlar her renk için ayrı saklanır; bir rengi bir kez eşitlemen yeter.

## Kaynaktan çalıştırma

Python 3.10+ (Windows):

```
python rgb_tema_merkezi.pyw
```

Gerekli tek kütüphane (`openrgb-python`) `openrgb/` klasöründe gelir.

## Derleme

```
python derle.py
```

`dist/` klasörüne exe'yi, taşınabilir zip'i ve ([Inno Setup](https://jrsoftware.org/isinfo.php) kuruluysa) kurulum dosyasını üretir.
GitHub'da `main` dalına her gönderimde **Derle** iş akışı bunları otomatik oluşturur ve programdaki sürüm numarasıyla (ör. v1.0.0) Sürümler sayfasına ekler.

## Bilinen sınırlar

- Yalnızca Windows 10/11.
- Corsair iCUE ve MSI Center ile birlikte çalışma yok: Corsair'in lisansı gerekli dosyasının başka programla dağıtılmasına izin vermiyor, MSI'ın arayüzü yönetici yetkisi istiyor. Bu programlar açıkken uyarı çıkar; istersen "kalsın" diyebilirsin.
- Çok koyu renklerde (ör. Petrol, kahverengi) LED'ler kademeli değişebilir; bu LED donanımının sınırıdır.
- Efektler (Nefes, Renk döngüsü) program açıkken çalışır; kapatınca ışıklar seçili renkte sabit kalır.

## Destek ol

RGB Theme Center ücretsiz ve açık kaynaklı; tek bir kişi tarafından geliştiriliyor. İşine yaradıysa:

- ☕ **[Kreosus'tan destek ol](https://kreosus.com/yusufyigit)** — tek seferlik ya da aylık, istediğin kadar. Uygulamanın gelişmesine doğrudan katkı olur.
- ⭐ Bu depoya **yıldız** ver; daha çok kişinin bulmasını sağlar.
- 💬 Hata ve öneri için [Issues](../../issues) sayfasına yaz.

## Lisans

GPL-3.0 — bkz. [LICENSE](LICENSE). Üçüncü taraf bileşenler: [UCUNCU_TARAF.md](UCUNCU_TARAF.md).
