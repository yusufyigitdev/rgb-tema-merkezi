# Store gönderimi — doldurulacak alanlar

## Packages
`RGB-Tema-Merkezi-<sürüm>-magaza.msix` dosyasını yükle (GitHub → Releases → son sürümün dosyaları).

## Submission options → Restricted capabilities (kısıtlı yetenek gerekçesi)
Aşağıdaki metni olduğu gibi yapıştır:

> **runFullTrust:** RGB Theme Center is a classic Win32 desktop application (Python/PySide6, packaged with PyInstaller). It talks to the locally running OpenRGB service over 127.0.0.1 to control PC lighting, and calls Win32 APIs (SystemParametersInfo, DDC/CI monitor brightness via dxva2).
>
> **unvirtualizedResources:** The app's core feature is changing the user's Windows personalization settings together with their PC lighting: accent color (HKCU\Software\Microsoft\Windows\DWM and Explorer\Accent), light/dark mode and transparency (HKCU\...\Themes\Personalize), taskbar alignment (Explorer\Advanced) and wallpaper (HKCU\Control Panel\Desktop). With registry write virtualization these writes would only reach the package's private hive and Windows would never see them, so the app could not work. The app only writes these user-level personalization values, backs up the originals before the first change, and offers a one-click "Restore original Windows look" button. File system virtualization is disabled so that settings in %APPDATA%\RGB Tema Merkezi are shared with the user's existing installation.

## Properties
- Category: **Personalization** (Kişiselleştirme), alt kategori yoksa boş bırak.
- Privacy policy URL: https://github.com/yusufyigitdev/rgb-tema-merkezi/blob/main/GIZLILIK.md
- Support contact: https://github.com/yusufyigitdev/rgb-tema-merkezi/issues
- System requirements: "Requires the free OpenRGB app for lighting control" notu.

## Age ratings
Anket: şiddet/cinsellik/kumar vb. hepsine "Hayır" → IARC 3+.

## Pricing and availability
- İlk gönderim: **Visibility → Private audience** (gizli) ya da "Hide this product" + kendi hesabını test listesine ekle. Önce kendi bilgisayarında Store'dan kurup deneriz.
- Deneme sorunsuz olunca: Public, fiyat **Free (Ücretsiz)**. Uygulama GitHub'da açık kaynak ve ücretsiz olduğu için Store politikası 10.8.7 gereği ücret alınamaz. Gelir: uygulamadaki "Destek ol" bağlantısı.

## Store listings
Metinler: `store/magaza_metinleri.md`. Ekran görüntüleri: `ekran_goruntuleri/` (Türkçe), `store/ekran_en/` (İngilizce). Logo: `store/magaza_logo_300.png`.
