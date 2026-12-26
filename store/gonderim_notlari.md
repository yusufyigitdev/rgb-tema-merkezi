# Store gönderimi — doldurulacak alanlar

## Packages
`RGB-Tema-Merkezi-<sürüm>-magaza.msix` dosyasını yükle (GitHub → Releases → son sürümün dosyaları).

## Submission options → Restricted capabilities (kısıtlı yetenek gerekçesi)
Aşağıdaki metni olduğu gibi yapıştır:

> **runFullTrust:** RGB Theme Center is a classic Win32 desktop application (Python/PySide6, packaged with PyInstaller). It talks to the locally running OpenRGB service over 127.0.0.1 to control PC lighting, and calls Win32 APIs (SystemParametersInfo, DDC/CI monitor brightness via dxva2).

2.0.2: `unvirtualizedResources` izni Microsoft tarafından reddedildi (23 Aralık 2026, 10.6.3) ve paketten çıkarıldı. Store sürümü Windows görünümünü değiştirmez; yalnızca ışıkları ve monitör parlaklığını yönetir.

## Properties
- Category: **Personalization** (Kişiselleştirme), alt kategori yoksa boş bırak.
- Privacy policy: "Provide privacy policy text" seçilir, `GIZLILIK.md` içindeki metin yapıştırılır. **GitHub bağlantısı kabul edilmiyor.**
- Support contact: GitHub bağlantısı kabul edilmiyor; e-posta ya da kendi web adresi yazılır.
- System requirements: "Requires the free OpenRGB app for lighting control" notu.

## Age ratings
Anket: şiddet/cinsellik/kumar vb. hepsine "Hayır" → IARC 3+.

## Pricing and availability
- İlk gönderim: **Visibility → Private audience** (gizli) ya da "Hide this product" + kendi hesabını test listesine ekle. Önce kendi bilgisayarında Store'dan kurup deneriz.
- Deneme sorunsuz olunca: Public, fiyat **Free (Ücretsiz)**. Uygulama GitHub'da açık kaynak ve ücretsiz olduğu için Store politikası 10.8.7 gereği ücret alınamaz. Gelir: uygulamadaki "Destek ol" bağlantısı.

## Store listings
Metinler: `store/magaza_metinleri.md`. Ekran görüntüleri: `ekran_goruntuleri/` (Türkçe), `store/ekran_en/` (İngilizce). Logo: `store/magaza_logo_300.png`.
