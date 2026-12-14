# -*- coding: utf-8 -*-
"""RGB Tema Merkezi - Windows 11 (Fluent Design) arayuzu.

PySide6 (LGPL-3.0) ve QFluentWidgets (GPL-3.0) ile yazildi. Isik motoru, ayarlar ve Windows
islemleri ana programdadir (rgb_tema_merkezi.pyw); bu dosya yalnizca gorunen yuzdur.
run(m) cagrilir; m ana programin modulu.
"""
import json
import os
import queue
import sys
import threading
import time

from PySide6.QtCore import QObject, QPoint, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap, QRadialGradient)
from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget
from qfluentwidgets import (Action, BodyLabel, CaptionLabel, CardWidget, ColorDialog, ComboBox,
                            ExpandGroupSettingCard, FlowLayout, FluentIcon as FIF, FluentWindow,
                            HyperlinkButton, InfoBar, InfoBarPosition, LineEdit, MessageBox,
                            NavigationItemPosition, PrimaryPushButton, PushButton, RoundMenu, ScrollArea,
                            SegmentedWidget, SettingCard, SettingCardGroup, Slider, SplashScreen,
                            StrongBodyLabel, SubtitleLabel, SwitchButton, SystemThemeListener, Theme,
                            TitleLabel, TransparentPushButton, isDarkTheme, setTheme, setThemeColor)

from isik_motoru import (ROLES, Smoother, analyze_screen, breathe_level, cycle_colors, device_role,
                         ekran_renk)

# Yeni arayuzun Ingilizce metinleri (ana programdaki EN sozlugune eklenir)
EN_EXTRA = {
    "Ayar ve hata kaydı klasörü": "Settings and log folder", "Ayarlar": "Settings", "Ayarları aç": "Open settings",
    "Aynı renk her cihazda gözle aynı görünsün diye her cihazın renk gücünü ayarla. Ayarlar her renk için ayrı saklanır.":
        "Tune each device's color strength so the same color looks the same everywhere. Settings are stored per color.",
    "Açık kaynak, GPL-3.0 lisanslı": "Open source, GPL-3.0 licensed", "Açık tema": "Light theme",
    "Koyu tema": "Dark theme", "Açık ve koyu mod saatleri (SS:DD)": "Light and dark mode times (HH:MM)",
    "Açılışta ışıkları uygulama: ": "Apply lights at startup: ", "Betik / program": "Script / program",
    "Bileşenler": "Components", "Bilgisayar açılınca ışıkları uygula": "Apply lights at startup",
    "Bir tema seç: ışıklar yumuşakça geçer, Windows vurgu rengi ve duvar kâğıdı da birlikte değişir.":
        "Pick a theme: lights fade smoothly and the Windows accent color and wallpaper change with them.",
    "Bu cihaza giden değer": "Value sent to this device", "Bu moda geçince uygulanacaklar": "Applied when switching to this mode",
    "Bu pencerenin açık ya da koyu görünmesi": "Whether this window looks light or dark",
    "Bu program ilk değişiklikten önce Windows ayarlarının yedeğini aldı.": "This app backed up your Windows settings before its first change.",
    "Bölgeler (her bağlantı ayrı, 1.00 = cihaz ayarıyla aynı)": "Zones (each header separately, 1.00 = same as device)",
    "Canlılık: solgunluğu/grimsiliği giderir": "Vibrance: removes a washed-out, grayish look", "Cihazlar": "Devices",
    "DDC/CI ile ayarlanır (monitör menüsünde DDC/CI açık olmalı).": "Set via DDC/CI (DDC/CI must be on in the monitor menu).",
    "Destek ol": "Support", "Değişiklik için program yeniden başlar.": "The app restarts to apply this.",
    "Efekt türü": "Effect", "En son sürümü kullanıyorsun.": "You're on the latest version.", "Etkin tema": "Active theme",
    "Etkinleştirilmemiş Windows'ta da çalışan kişiselleştirme ayarları.": "Personalization settings that work even on unactivated Windows.",
    "Fare imleci": "Mouse pointer", "Vurgu rengi": "Accent color", "Dokunmatik klavye": "Touch keyboard",
    "Duvar kâğıdı": "Wallpaper", "Windows tema dosyası (.theme)": "Windows theme file (.theme)",
    "Çalıştırılacak betik / program": "Script / program to run",
    "Gece modunda ışıkların parlaklığı": "Light brightness in night mode", "Geri döndür": "Restore", "Gizlilik": "Privacy",
    "Gözat": "Browse", "Gün doğumu ve batımı bu şehre göre hesaplanır.": "Sunrise and sunset are calculated for this city.",
    "Güncelleme denetlenemedi": "Couldn't check for updates", "Güncellemeler": "Updates",
    "Güncellemeleri denetle": "Check for updates",
    "Hafif yardımcı: kısayollar, erteleme, pil durumu ve kaçırılan geçişler. Penceresi yoktur.":
        "A light helper for shortcuts, postpone, battery state and missed switches. It has no window.",
    "Hakkında": "About", "Hata": "Error", "Işık": "Light", "Işık sunucusu bekleniyor…": "Waiting for the lighting server…",
    "Işık sunucusuna (OpenRGB) bağlanılamadı. Windows görünümü özellikleri çalışıyor; bağlantı gelince kendim bağlanırım.":
        "Couldn't reach the lighting server (OpenRGB). Windows appearance features still work; I'll connect when it's available.",
    "Işıklar": "Lights", "Işıklar bağlı · {} cihaz": "Lights connected · {} devices", "Işıkları aç": "Turn lights on",
    "Işıkları kapat": "Turn lights off", "Işıklı cihaz bulunamadı": "No RGB devices found",
    "Kapat": "Turn off", "Kaydet": "Save", "Vazgeç": "Cancel", "Kendi duvar kâğıdımı seç": "Choose my own wallpaper",
    "Kendi saatlerim": "My own times", "Klasörü aç": "Open folder",
    "Kısayol ayarı yarım dakika içinde geçerli olur.": "The shortcut setting takes effect within half a minute.",
    "Kısayol: Ctrl+Alt+E": "Shortcut: Ctrl+Alt+E", "LED başına ayar": "Per-LED tuning", "LED {} canlılık": "LED {} vibrance",
    "LED {} parlaklık": "LED {} brightness", "LED'ler": "LEDs", "Monitör parlaklığı": "Monitor brightness",
    "Oluştur": "Create", "OpenRGB hakkında": "About OpenRGB",
    "Otomatik geçiş açıksa bir sonraki geçişe kadar bu seçim geçerli olur.": "If auto switching is on, this choice holds until the next switch.",
    "Otomatik ve açılış": "Automation & startup", "Oyun ya da tam ekran uygulama açıkken geçiş bekler.":
        "Waits while a game or full-screen app is open.", "Pencere görünümü": "Window appearance",
    "Program hiçbir kişisel veri toplamaz.": "The app collects no personal data.",
    "Program ücretsizdir; beğendiysen destek olabilirsin.": "The app is free; if you like it, you can support it.",
    "Program ışıkları OpenRGB ile yönetir ve onu arka planda kendisi başlatır. Birkaç saniye içinde cihazlar burada görünür. "
    "Görünmezse anakart ve RAM ışıkları için kurulumdaki PawnIO seçeneğini işaretleyip programı yeniden kur.":
        "The app drives lights through OpenRGB and starts it in the background by itself. Devices appear here within a few seconds. "
        "If they don't, reinstall the app with the PawnIO option checked for motherboard and RAM lighting.",
    "Projeyi destekle": "Support the project", "RGB Tema Merkezi {} yayınlandı. İndirme sayfasını açayım mı?":
        "RGB Tema Merkezi {} is out. Open the download page?",
    "Renk döngüsü hazır temaları ve kendi temalarını sırayla gezer.": "Color cycle goes through the built-in and your own themes.",
    "Renk kodunu yaz ya da yukarıdan Renk seç'e bas.": "Type a color code or use Pick color above.",
    "Seçenekler": "Options", "Sonra": "Later", "Sürüm": "Version", "Tema adı": "Theme name",
    "Tüm cihazları birlikte kısar, renk ayarlarını bozmaz.": "Dims all devices together without changing color tuning.",
    "Uygulama": "App", "Uygulama ve Windows modu": "App and Windows mode", "Varsayılana döndür": "Reset",
    "Windows bunu yalnızca koyu modda gösterir.": "Windows only shows this in dark mode.", "Windows teması": "Windows theme",
    "Windows'a uy": "Use Windows setting", "Windows'un Başlangıç uygulamaları listesinden yönetilir.":
        "Managed from Windows' Startup apps list.", "Yeni sürüm var": "Update available", "Yeniden başlat": "Restart",
    "Yeniden etkinleştir": "Re-enable", "açılışta başlamıyor": "doesn't start at login", "açılışta başlıyor": "starts at login",
    "desteklenmiyor": "not supported", "monitör parlaklığı okunamadı": "couldn't read monitor brightness", "{} LED": "{} LEDs",
    "{} cihaz bulundu.": "{} devices found.", "{} saatine kadar ertelendi": "postponed until {}",
    "Önce Windows'ta istediğin gibi ayarla, sonra kaydet.": "Set it up in Windows first, then save.",
    "Özel renk": "Custom color", "Üçüncü taraf bileşenler": "Third-party components", "İndir": "Download",
    "Şimdikini kullan": "Use current", "Şu an: ": "Now: ", "Renk seç": "Pick color", "Temalar": "Themes",
    "Canlı ışıklar": "Live lights", "Ekran senkronu": "Screen sync", "Kasa ve ekran kartı": "Case and graphics card",
    "Fare": "Mouse", "Canlılık": "Vividness", "Yumuşaklık": "Smoothness",
    "Cihaz yerleşimi": "Device placement", "Ekranın tamamı": "Whole screen", "Alt kenar": "Bottom edge",
    "Sağ alt": "Bottom right",
    "Işıklar ekranla, efektle ya da temayla yaşasın. Pencere kapalıyken de çalışır.":
        "Let your lights follow the screen, an effect or your theme. Works even when the window is closed.",
    "Ekran yakalanamıyor; ışıklar tema renginde kalıyor.": "The screen can't be captured; lights stay on the theme color.",
    "Tüm cihazlar seçili tema renginde sabit yanar.": "All devices stay on the selected theme color.",
    "Tema rengi nefes alır gibi yavaşça parlar ve söner.": "The theme color slowly glows and fades like breathing.",
    "Hazır temaları ve kendi temalarını sırayla gezer.": "Steps through the built-in and your own themes in turn.",
    "Işıklar ekrandaki renkleri izler.": "Lights follow the colors on your screen.",
    "Ekran renklerini daha doygun yapar.": "Makes screen colors more saturated.",
    "Yüksekse renk geçişleri daha yavaş ve yumuşak olur.": "Higher values make color changes slower and smoother.",
    "Her cihaz ekranın hangi bölgesini izlesin?": "Which part of the screen should each device follow?",
    "Işık efektleri": "Lighting effects", "Windows görünümü": "Windows appearance", "Kişiselleştirme Merkezi": "Personalization Center",
    "Ekran kartı": "Graphics card", "Klavye": "Keyboard", "Mouse": "Mouse", "Kulaklık": "Headset", "Bellek": "Memory",
    "Anakart · fanlar": "Motherboard · fans", "Gece ışığı": "Night light", "Hız": "Speed", "Efekt": "Effect",
    "Açılış rengi": "Startup color", "Şimdiki rengi açılış rengi olarak kaydet": "Save the current color as the startup color",
    "Anakart bu rengi kendi hafızasında tutar; bilgisayar açılırken, Windows yüklenmeden önce de bu renkte yanar.":
        "The motherboard keeps this color in its own memory, so it lights up in it while the PC boots, even before Windows loads.",
    "Tema değişince açılış rengini de güncelle": "Update the startup color when the theme changes",
    "Kapalıyken kart hafızasına yalnızca düğmeye bastığında yazılır.": "When off, the board memory is written only when you press the button.",
    "Açılış rengi anakarta kaydedildi. Bilgisayar açılırken bu renkte yanacak.": "Startup color saved to the motherboard. It will light up in this color at boot.",
    "Bu cihazlar açılış rengini kaydetmeyi desteklemiyor.": "These devices don't support saving a startup color.",
    "Açılış rengini kaydetmek için efekti Sabit yap.": "Set the effect to Static to save a startup color.",
    "Işıklarla çakışan program çalışıyor": "A conflicting lighting app is running",
    "bu program ışıkları kendi rengine çeviriyor; renkler açılışta ve arada eski haline dönebilir. Kaldırmanı öneririm.":
        "it switches the lights to its own colors, so colors may revert at startup or randomly. I recommend uninstalling it.",
    "Uygulamaları aç": "Open apps",
    "Kalsın, bir daha gösterme": "Keep it, don't show again",
    "bu program ışıkları kendi rengine çeviriyor; renkler arada eski haline dönebilir. Bu programın başka özelliklerini (makro, tuş, DPI) kullanıyorsan kalabilir; kullanmıyorsan kaldırabilirsin.":
        "this app switches the lights to its own colors; they may sometimes revert. If you use its other features (macros, keys, DPI) keep it; otherwise you can uninstall it.",
    "Üretici uygulamaları": "Manufacturer apps",
    "Üretici uygulamalarıyla birlikte çalış": "Work together with manufacturer apps",
    "Synapse, G HUB, Armoury Crate ve SteelSeries GG silinmeden, onların kanalından renk gönderilir":
        "Synapse, G HUB, Armoury Crate and SteelSeries GG stay installed; color goes through their channel",
    "Şu an birlikte çalışılıyor: {}": "Currently working together with: {}",
    "Windows Dinamik Aydınlatma": "Windows Dynamic Lighting",
    "Dinamik Aydınlatma cihazlarını temaya bağla": "Link Dynamic Lighting devices to the theme",
    "Bunu destekleyen her marka cihaz, temanın Windows vurgu rengiyle yanar":
        "Any brand of device that supports it lights up in the theme's Windows accent color",
    "Ayarları aç": "Open settings",
    "Güncellemeleri otomatik kur": "Install updates automatically",
    "Yeni sürüm çıkınca arka planda indirilip kurulur; oyun oynarken beklenir.":
        "New versions are downloaded and installed in the background; it waits while you're gaming.",
    "RGB Tema Merkezi {} kuruluyor. Pencere birkaç saniye içinde kapanıp yeniden açılacak.":
        "Installing RGB Tema Merkezi {}. The window will close and reopen in a few seconds.",
    "Ayar değiştirilemedi.": "The setting could not be changed.",
    "Bunun için \"Tema seçince Windows vurgu rengini de değiştir\" açık olmalı (Temalar sayfası).":
        "This needs \"Also change the Windows accent color\" turned on (Themes page).",
    "Gösterilmeyen uyarıları geri getir": "Bring back hidden warnings",
    "Geri getir": "Restore",
    "Uyarılar geri getirildi.": "Warnings restored.",
    "Yerleşim": "Fit", "Dil": "Language", "Ertele": "Postpone", "Devam et": "Resume", "Şehir": "City",
}

APP_COLORS = ("#FF2D55", "#22E06A", "#3C6EFF")  # logodaki kirmizi, yesil, mavi isik (toplaninca beyaz)


# ----------------------------------------------------------------------------
# Logo: koyu, yuvarlak koseli Windows 11 uygulama simgesi; uzerinde ust uste binen
# kirmizi, yesil ve mavi isik halkalari; kesistikleri yerde temanin rengi yanar.
# ----------------------------------------------------------------------------
def draw_app_icon(p, size, core=None):
    s = float(size)
    p.setRenderHint(QPainter.Antialiasing)
    r = s * 0.22
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(s * 0.04, s * 0.04, s * 0.92, s * 0.92), r, r)
    g = QLinearGradient(0, 0, 0, s)
    g.setColorAt(0, QColor("#2B2F3A"))
    g.setColorAt(1, QColor("#14161C"))
    p.fillPath(tile, QBrush(g))
    p.setPen(QPen(QColor(255, 255, 255, 34), max(1.0, s / 96)))
    p.drawPath(tile)
    cx, cy, rad, off = s * 0.5, s * 0.53, s * 0.2, s * 0.125
    centers = [(cx, cy - off), (cx - off * 0.95, cy + off * 0.62), (cx + off * 0.95, cy + off * 0.62)]
    p.setPen(Qt.NoPen)
    # hafif dis parlama
    for (x, y), col in zip(centers, APP_COLORS):
        c = QColor(col)
        rg = QRadialGradient(x, y, rad * 1.6)
        g1 = QColor(c)
        g1.setAlpha(45)
        g2 = QColor(c)
        g2.setAlpha(0)
        rg.setColorAt(0.55, g1)
        rg.setColorAt(1.0, g2)
        p.setBrush(QBrush(rg))
        p.drawEllipse(QRectF(x - rad * 1.6, y - rad * 1.6, rad * 3.2, rad * 3.2))
    p.setCompositionMode(QPainter.CompositionMode_Plus)  # isiklar toplanir: kesisimler beyaza doner
    edge = max(0.6, s / 160)
    for (x, y), col in zip(centers, APP_COLORS):
        c = QColor(col)
        rg = QRadialGradient(x, y, rad + edge)
        c1 = QColor(c)
        c1.setAlpha(205)
        c2 = QColor(c)
        c2.setAlpha(0)
        rg.setColorAt(0.0, c1)
        rg.setColorAt(max(0.0, 1 - 2 * edge / (rad + edge)), c1)
        rg.setColorAt(1.0, c2)
        p.setBrush(QBrush(rg))
        p.drawEllipse(QRectF(x - rad - edge, y - rad - edge, (rad + edge) * 2, (rad + edge) * 2))
    p.setCompositionMode(QPainter.CompositionMode_SourceOver)


def app_icon_pixmap(size, core="#FFFFFF"):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_app_icon(p, size, core)
    p.end()
    return pm


def app_icon(core="#FFFFFF"):
    ic = QIcon()
    for n in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(app_icon_pixmap(n, core))
    return ic


# ----------------------------------------------------------------------------
# Kucuk yardimcilar
# ----------------------------------------------------------------------------
def mix(a, b, t):
    ca, cb = QColor(a), QColor(b)
    return QColor(int(ca.red() + (cb.red() - ca.red()) * t), int(ca.green() + (cb.green() - ca.green()) * t),
                  int(ca.blue() + (cb.blue() - ca.blue()) * t)).name()


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Bridge(QObject):
    """Arka plan is parcaciklarindan arayuze guvenli cagri."""
    call = Signal(object)

    def __init__(self):
        super().__init__()
        self.call.connect(lambda fn: fn())


def kind_name(m, name):
    low = name.lower()
    for keys, label, icon in (
            (("radeon", "geforce", "rtx", "gtx", "rx "), "Ekran kartı", FIF.GAME),
            (("keyboard", "klavye", "blackwidow", "huntsman", "k70", "k95", "alloy"), "Klavye", FIF.FONT),
            (("mouse", "g203", "g102", "g502", "deathadder", "viper", "basilisk", "rival", "sensei",
              "model o", "pulsefire"), "Mouse", FIF.MOVE),
            (("headset", "kulaklık"), "Kulaklık", FIF.HEADPHONE), (("dram", "ram", "vengeance", "trident"), "Bellek", FIF.TILES),
            (("b450", "b550", "x570", "z690", "b650", "x670", "z790", "b760", "pro-vdh", "aura",
              "mystic", "motherboard"), "Anakart · fanlar", FIF.IOT)):
        if any(k in low for k in keys):
            return m.T(label), icon
    return name[:28], FIF.IOT


# ----------------------------------------------------------------------------
# Isik motoru: ayri is parcacigi. Renk gecisleri, nefes ve renk dongusu efektleri.
# ----------------------------------------------------------------------------
class LightEngine:
    def __init__(self, m, settings):
        self.m = m
        self.settings = settings
        self.lock = threading.RLock()
        mode = settings.get("efekt", "sabit")
        if mode not in ("sabit",) + tuple(m.LIVE_MODES):
            mode = "sabit"  # bilinmeyen efekt: sabit say
        self.state = {"mode": mode, "hiz": float(settings.get("efekt_hiz", 0.5)),
                      "dirty": True, "prev": settings["hedef"], "stop": False, "preview": settings["hedef"],
                      "preview_roller": {r: settings["hedef"] for r in ROLES}, "ekran_backend": "",
                      "connected": False, "uyardi": False}
        self.wake = threading.Event()
        self.out = queue.Queue()
        self.thread = threading.Thread(target=self._run, name="isik-motoru", daemon=True)

    def start(self):
        self.thread.start()

    def request(self, prev=None):
        with self.lock:
            if prev:
                self.state["prev"] = prev
            self.state["dirty"] = True
        self.wake.set()

    def set(self, **kw):
        with self.lock:
            self.state.update(kw)
        self.request()

    def get(self, key):
        with self.lock:
            return self.state[key]

    def stop(self):
        with self.lock:
            self.state["stop"] = True
            self.state["dirty"] = True
        self.wake.set()
        self.thread.join(timeout=2.5)

    def _snapshot(self):
        keys = ("hedef", "cihazlar", "profiller", "isiklar_kapali", "genel_parlaklik",
                "gece_modu", "gece_kis", "gece_parlaklik", "ozel_temalar")
        with self.lock:
            return json.loads(json.dumps({k: self.settings[k] for k in keys if k in self.settings}))

    def _ekran_out_fn(self, renk, tipler, yerlesim):
        m = self.m

        def fn(name, cal):
            return m.calibrate(renk[device_role(name, tipler.get(name), yerlesim)], cal)
        return fn

    def _run(self):
        m = self.m
        client, snap, fade = None, None, None
        t0 = time.perf_counter()
        last_post = last_static = 0.0
        sent_static = False
        save_at = 0.0
        last_results = None
        dark_bg = "#202020"
        cap = None  # ekran yakalayici: yalniz ekran modunda, bu is parcaciginda yasar
        smooth = {}
        cap_dead = False
        gate = m.LiveWriteGate()  # canli modlarda ayni kare tekrar yazilmaz
        import teshis
        tz = teshis.Teshis("pencere", m.VERSION, m.DATA_DIR)
        teshis.bagla(tz)
        pc = time.perf_counter
        while True:
            with self.lock:
                stop = self.state["stop"]
                mode, hiz = self.state["mode"], self.state["hiz"]
                dirty = self.state["dirty"]
                self.state["dirty"] = False
                prev = self.state["prev"]
                arkaplan = self.settings.get("arkaplan", True)
            if mode not in m.LIVE_MODES:
                mode = "sabit"  # bilinmeyen efekt: sabit say
            tz.tick(mode)
            if dirty or snap is None:
                try:
                    snap = self._snapshot()
                except Exception:
                    snap = None
                    time.sleep(0.05)
                    continue
                if mode == "sabit" and prev and prev != snap["hedef"]:
                    fade = (time.perf_counter(), prev)
                with self.lock:
                    self.state["prev"] = snap["hedef"]
                sent_static = False
            if stop and mode in m.LIVE_MODES and arkaplan:
                break  # arka plan yardimcisi canli modu devralir: araya sabit renk yazip kirptirma
            if stop:
                mode, fade = "sabit", None
            if mode != "ekran" and cap is not None:  # moddan cikildi: yakalama hemen kapanir
                try:
                    cap.close()
                except Exception:
                    pass
                cap = None
            if mode != "ekran":
                cap_dead = False
            if client is None:
                try:
                    client = m.connect(retries=1)
                    for d in client.devices:
                        m.prepare_device(d)
                    with self.lock:
                        self.state["connected"] = True
                    sent_static = False
                    self.out.put(("cihazlar", list(client.devices)))
                except Exception:
                    with self.lock:
                        was = self.state["connected"]
                        self.state["connected"] = False
                        first = not self.state["uyardi"]
                        self.state["uyardi"] = True
                    if was or first:
                        self.out.put(("baglanti_yok", None))
                    if stop:
                        return
                    self.wake.wait(3.0)
                    self.wake.clear()
                    continue
            now = time.perf_counter()
            target = snap["hedef"]
            scale = m.master_scale(snap)
            if mode == "sabit":
                if fade and now - fade[0] >= 0.7:
                    fade = None
                    sent_static = False
                if not fade and sent_static:
                    with self.lock:
                        force = self.state.pop("save_now", False)
                    if (force or (save_at and now >= save_at)) and last_results and not stop:
                        save_at = 0.0
                        try:  # renk sabit: acilis rengi olarak cihaz hafizasina da yaz
                            with self.lock:
                                ok = m.save_to_hardware(client, self.settings, last_results, force=force)
                            if force:
                                self.out.put(("kayit", ok))
                        except Exception as e:
                            m.log_error("donanima kayit: " + repr(e))
                            if force:
                                self.out.put(("kayit", False))
                    if stop:
                        break
                    if now - last_static < 30.0:
                        self.wake.wait(0.5)
                        self.wake.clear()
                        continue
                    sent_static = False  # baska bir program rengi degistirmis olabilir: tazele
                if fade:
                    s = ease((now - fade[0]) / 0.7)
                    a, b = fade[1], target

                    def out_fn(name, cal, a=a, b=b, s=s):
                        return m.lerp_rgb(m.color_out(snap, name, a), m.color_out(snap, name, b), s)
                    preview = mix(a, b, s)
                else:
                    out_fn = None
                    preview = target
                    sent_static = True
                    if now - last_static > 29.0 or not save_at:
                        save_at = now + 4.0
                    last_static = now
            elif mode == "nefes":
                f = breathe_level(now - t0, hiz)
                scale *= f
                out_fn = None
                preview = mix(dark_bg, target, f)
            elif mode == "ekran":
                if cap is None and not cap_dead:
                    try:
                        import ekran_yakalama  # numpy/dxcam yalniz Ekran modunda yuklenir
                        cap = ekran_yakalama.Capturer(64, 36)  # kendi icinde yeniden dener/yedege duser
                        m.log_error("ekran yakalama basladi: " + str(getattr(cap, "backend", "?")))
                    except Exception as e:
                        m.log_error("ekran yakalama: " + repr(e))
                        cap_dead = True  # bu modda bir daha denenmez
                    smooth = {}
                with self.lock:  # Capturer kendini toparlar: her karede guncel
                    self.state["ekran_backend"] = getattr(cap, "backend", "yok")
                bolge = {r: None for r in ROLES}
                try:  # isiklar kapaliyken ekran yakalanmaz
                    if tz.on:
                        _t = pc()
                    kare = cap.grab() if cap is not None and scale > 0.001 else None
                    if tz.on:
                        tz.ekle("grab", (pc() - _t) * 1000)
                        tz.kaydet(arka=getattr(cap, "backend", None))
                    if kare is not None:
                        if tz.on:
                            _t = pc()
                        bolge = analyze_screen(kare, 0.0)  # canlilik ekran_renk'te uygulanir
                        if tz.on:
                            tz.ekle("analiz", (pc() - _t) * 1000)
                except Exception as e:
                    m.log_error("ekran analizi: " + repr(e))
                with self.lock:
                    yum = float(self.settings.get("ekran_yumusaklik", 0.5))
                    vivid = float(self.settings.get("ekran_canlilik", 0.6))
                    yerlesim = dict(self.settings.get("cihaz_yerlesimi", {}))
                alpha = 0.6 - 0.5 * min(1.0, max(0.0, yum))
                renk, ham = {}, {}
                if tz.on:
                    _t = pc()
                for r in ROLES:
                    sm = smooth.setdefault(r, Smoother(alpha))
                    sm.alpha = alpha
                    c = sm.step(bolge[r])
                    ham[r] = c
                    # yumusatmadan sonra, calibrate'ten once: ton korunur, LED'ler sonmez
                    renk[r] = ekran_renk(c, vivid) if c is not None else m.hex_to_rgb(target)  # renk yoksa tema rengi
                if tz.on:
                    tz.ekle("yumusat", (pc() - _t) * 1000)
                    tz.kaydet(hedef=renk, ham=ham)
                tipler = {d.name: getattr(getattr(d, "type", None), "name", None) for d in client.devices}
                out_fn = self._ekran_out_fn(renk, tipler, yerlesim)
                roller = {r: m.rgb_to_hex(renk[r]) for r in ROLES}
                preview = roller["genel"]
            else:  # renk dongusu
                cols = [t[1] for t in m.all_themes(snap)]
                a, b, s = cycle_colors(now - t0, hiz, cols)

                def out_fn(name, cal, a=a, b=b, s=s):
                    return m.lerp_rgb(m.color_out(snap, name, a), m.color_out(snap, name, b), s)
                preview = mix(a, b, s)
            if scale <= 0.001:
                preview = dark_bg
            if mode != "ekran" or scale <= 0.001:
                roller = {r: preview for r in ROLES}
            with self.lock:
                self.state["preview"] = preview
                self.state["preview_roller"] = roller
            if mode == "sabit":
                gate.reset()  # sabit yazim kopruleri surdurur: canliya donunce ilk kare mutlaka yazilsin
            elif not gate.due(client, snap, out_fn, scale):
                if tz.on:
                    tz.atlanan += 1
                time.sleep(1.0 / 30 if mode == "ekran" else 1.0 / 24)  # ayni kare: yazma
                continue
            try:
                if tz.on:
                    _t = pc()
                results = m.apply_all(client, snap, out_fn=out_fn, scale=scale, log=False, live=(mode != "sabit"))
                if tz.on:
                    tz.ekle("apply", (pc() - _t) * 1000)
                    tz.yazilan += 1
                    tz.kaydet(cikis={r[0]: r[1] for r in results})
                bad = [r for r in results if r[2]]
                if bad:
                    raise bad[0][2]
            except Exception as e:
                gate.reset()
                m.log_error("isik motoru: " + repr(e))
                try:
                    client.disconnect()
                except Exception:
                    pass
                client = None
                sent_static = False
                with self.lock:
                    self.state["connected"] = False
                self.out.put(("koptu", None))
                time.sleep(1.0)
                continue
            last_results = results
            if mode != "sabit" or fade:
                save_at = 0.0  # efekt ya da gecis suruyor: kaydetme
            if now - last_post > 0.25 or (mode == "sabit" and not fade):
                self.out.put(("sonuc", results))
                last_post = now
            if stop and mode == "sabit" and not fade:
                break
            time.sleep(1.0 / 30 if mode == "ekran" else 1.0 / 24)
        if cap is not None:
            try:
                cap.close()
            except Exception:
                pass
        try:
            client.disconnect()
        except Exception:
            pass


# ----------------------------------------------------------------------------
# Bilesenler
# ----------------------------------------------------------------------------
class ThemeTile(QWidget):
    """Tema karti: duvar kagidi onizlemesi, isik rengi ve ad. Windows Ayarlar > Temalar gibi."""
    clicked = Signal()
    W, H = 176, 128

    def __init__(self, name, led, wallpaper=None, parent=None, add=False):
        super().__init__(parent)
        self.name, self.led, self.add = name, led, add
        self.selected = False
        self.hover = False
        self.menu_cb = None
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.PointingHandCursor)
        self.pm = None
        if wallpaper and os.path.exists(wallpaper):
            src = QPixmap(wallpaper)
            if not src.isNull():
                self.pm = src.scaled(self.W * 2, (self.H - 30) * 2, Qt.KeepAspectRatioByExpanding,
                                     Qt.SmoothTransformation)

    def set_selected(self, on):
        self.selected = on
        self.update()

    def enterEvent(self, e):
        self.hover = True
        self.update()

    def leaveEvent(self, e):
        self.hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        elif e.button() == Qt.RightButton and self.menu_cb:
            self.menu_cb(self, e.globalPosition().toPoint())

    def paintEvent(self, e):
        dark = isDarkTheme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        rect = QRectF(1.5, 1.5, self.W - 3, self.H - 3)
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        base = QColor(255, 255, 255, 13) if dark else QColor(255, 255, 255, 200)
        if self.hover:
            base = QColor(255, 255, 255, 24) if dark else QColor(249, 249, 249)
        p.fillPath(path, base)
        img = QRectF(rect.x() + 5, rect.y() + 5, rect.width() - 10, rect.height() - 38)
        ipath = QPainterPath()
        ipath.addRoundedRect(img, 5, 5)
        p.save()
        p.setClipPath(ipath)
        if self.add:
            p.fillPath(ipath, QColor(255, 255, 255, 10) if dark else QColor(0, 0, 0, 8))
            pen = QPen(QColor(255, 255, 255, 120) if dark else QColor(0, 0, 0, 110), 1.6)
            p.setPen(pen)
            c = img.center()
            p.drawLine(int(c.x() - 9), int(c.y()), int(c.x() + 9), int(c.y()))
            p.drawLine(int(c.x()), int(c.y() - 9), int(c.x()), int(c.y() + 9))
        elif self.pm is not None:
            sx = (self.pm.width() - img.width() * 2) / 2
            sy = (self.pm.height() - img.height() * 2) / 2
            p.drawPixmap(img, self.pm, QRectF(sx, sy, img.width() * 2, img.height() * 2))
        else:
            g = QLinearGradient(img.topLeft(), img.bottomRight())
            g.setColorAt(0, QColor(self.led).darker(260))
            g.setColorAt(1, QColor(self.led).darker(120))
            p.fillPath(ipath, g)
        p.restore()
        if not self.add and self.led:
            # isik rengi: kucuk parlayan nokta
            c = QColor(self.led)
            cx, cy = img.right() - 14, img.bottom() - 14
            glow = QRadialGradient(cx, cy, 14)
            g1 = QColor(c)
            g1.setAlpha(150)
            g2 = QColor(c)
            g2.setAlpha(0)
            glow.setColorAt(0, g1)
            glow.setColorAt(1, g2)
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QRectF(cx - 14, cy - 14, 28, 28))
            p.setBrush(c)
            p.setPen(QPen(QColor(255, 255, 255, 220), 1.5))
            p.drawEllipse(QRectF(cx - 6, cy - 6, 12, 12))
        p.setPen(QColor(255, 255, 255) if dark else QColor(26, 26, 26))
        f = QFont(self.font())
        f.setPointSizeF(9.5)
        p.setFont(f)
        p.drawText(QRectF(rect.x() + 10, img.bottom() + 4, rect.width() - 20, 26),
                   Qt.AlignVCenter | Qt.AlignLeft, self.fontMetrics().elidedText(self.name, Qt.ElideRight,
                                                                                 int(rect.width() - 20)))
        border = QColor(255, 255, 255, 18) if dark else QColor(0, 0, 0, 22)
        width = 1.0
        if self.selected:
            from qfluentwidgets import themeColor
            border, width = themeColor(), 2.0
        p.setPen(QPen(border, width))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


class GlowPreview(QWidget):
    """Canli isik onizlemesi: cihazlara giden rengin yumusak parlamasi."""

    def __init__(self, color_fn, parent=None, height=120):
        super().__init__(parent)
        self.color_fn = color_fn
        self.setMinimumHeight(height)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(40)

    def paintEvent(self, e):
        col = QColor(self.color_fn())
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 8, 8)
        dark = isDarkTheme()
        p.fillPath(path, QColor("#1C1C1C") if dark else QColor("#2A2A2A"))
        g = QRadialGradient(r.center(), r.width() * 0.55)
        c1 = QColor(col)
        c1.setAlpha(210)
        c2 = QColor(col)
        c2.setAlpha(0)
        g.setColorAt(0, c1)
        g.setColorAt(1, c2)
        p.save()
        p.setClipPath(path)
        p.scale(1, 0.45)
        p.translate(0, r.height() * 0.6)
        p.fillRect(QRectF(r.x(), r.y() - r.height(), r.width(), r.height() * 3), g)
        p.restore()
        bar = QRectF(r.center().x() - r.width() * 0.3, r.center().y() - 3, r.width() * 0.6, 6)
        bp = QPainterPath()
        bp.addRoundedRect(bar, 3, 3)
        p.fillPath(bp, col)
        p.setPen(QColor(255, 255, 255, 200))
        f = QFont(self.font())
        f.setPointSizeF(9)
        p.setFont(f)
        p.drawText(r.adjusted(14, 10, -14, -10), Qt.AlignTop | Qt.AlignRight, col.name().upper())


class StatusDot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ok = False
        self.setFixedSize(10, 10)

    def set_ok(self, ok):
        if ok != self.ok:
            self.ok = ok
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#6CCB5F") if self.ok else QColor("#FCE100"))
        p.drawEllipse(QRectF(1, 1, 8, 8))


def switch(checked, on_change, m):
    sw = SwitchButton()
    en = m.LANG["v"] == "en"  # "Açık" hem "acik mod" hem "acik/kapali" anlamina geldigi icin ayri
    sw.setOnText("On" if en else "Açık")
    sw.setOffText("Off" if en else "Kapalı")
    sw.setChecked(bool(checked))
    sw.checkedChanged.connect(on_change)
    return sw


def card_with(icon, title, content, widgets, parent=None):
    card = SettingCard(icon, title, content, parent)
    for w in widgets:
        card.hBoxLayout.addWidget(w, 0, Qt.AlignRight)
        card.hBoxLayout.addSpacing(8)
    card.hBoxLayout.addSpacing(8)
    return card


class Row(QWidget):
    """Genisletilebilir kartin icindeki satir: baslik solda, denetimler sagda."""

    def __init__(self, title, widgets, hint=None, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(48, 10, 48, 10)
        lab = QVBoxLayout()
        lab.setSpacing(0)
        t = BodyLabel(title)
        lab.addWidget(t)
        if hint:
            h = CaptionLabel(hint)
            h.setTextColor(QColor(96, 96, 96), QColor(206, 206, 206))
            lab.addWidget(h)
        lay.addLayout(lab)
        lay.addStretch(1)
        for w in widgets:
            lay.addWidget(w)
        self.setMinimumHeight(56)


class Page(ScrollArea):
    def __init__(self, key, title, subtitle, parent=None):
        super().__init__(parent)
        self.setObjectName(key)
        self.view = QWidget()
        self.view.setObjectName("view")
        self.lay = QVBoxLayout(self.view)
        self.lay.setContentsMargins(36, 24, 36, 36)
        self.lay.setSpacing(6)
        self.lay.setAlignment(Qt.AlignTop)
        t = TitleLabel(title)
        self.lay.addWidget(t)
        if subtitle:
            s = BodyLabel(subtitle)
            s.setTextColor(QColor(96, 96, 96), QColor(206, 206, 206))
            s.setWordWrap(True)
            self.lay.addWidget(s)
        self.lay.addSpacing(14)
        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea{background:transparent;border:none}")
        self.view.setStyleSheet("QWidget#view{background:transparent}")

    def add(self, w, space=0):
        self.lay.addWidget(w)
        if space:
            self.lay.addSpacing(space)
        return w

    def section(self, title):
        g = SettingCardGroup(title, self.view)
        self.lay.addWidget(g)
        self.lay.addSpacing(18)
        return g


# ----------------------------------------------------------------------------
# Ana pencere
# ----------------------------------------------------------------------------
class MainWindow(FluentWindow):
    def __init__(self, m, settings, lock_sock):
        super().__init__()
        self.m = m
        T = m.T
        self.T = T
        self.settings = settings
        self.lock_sock = lock_sock  # tek kopya kilidi pencere acik kaldikca tutulur
        self.bridge = Bridge()
        self.engine = LightEngine(m, settings)
        self.devices = []
        self.out_labels = {}
        self.tiles = {}
        self.setWindowTitle(T("RGB Tema Merkezi"))
        self.setWindowIcon(app_icon(settings["hedef"]))
        self.resize(1120, 800)
        self.setMinimumSize(920, 640)
        self.apply_theme_color()
        try:
            from qfluentwidgets import qconfig
            qconfig.themeChanged.connect(lambda *_: self.apply_theme_color())
        except Exception:
            pass

        self.p_themes = self.build_themes()
        self.p_effects = self.build_effects()
        self.p_windows = self.build_windows()
        self.p_auto = self.build_auto()
        self.p_devices = self.build_devices()
        self.p_settings = self.build_settings()
        self.addSubInterface(self.p_themes, FIF.PALETTE, T("Temalar"))
        self.addSubInterface(self.p_effects, FIF.BRIGHTNESS, T("Canlı ışıklar"))
        self.addSubInterface(self.p_windows, FIF.BRUSH, T("Windows görünümü"))
        self.addSubInterface(self.p_auto, FIF.DATE_TIME, T("Otomatik ve açılış"))
        self.addSubInterface(self.p_devices, FIF.IOT, T("Cihazlar"))
        self.navigationInterface.addItem("destek", FIF.HEART, T("Destek ol"), self.open_support,
                                         selectable=False, position=NavigationItemPosition.BOTTOM)
        self.addSubInterface(self.p_settings, FIF.SETTING, T("Ayarlar"), NavigationItemPosition.BOTTOM)
        try:
            nav = self.navigationInterface
            nav.setExpandWidth(250)
            nav.setReturnButtonVisible(False)
            nav.setMinimumExpandWidth(980)  # genis pencerede menu yazilariyla acik dursun
            QTimer.singleShot(0, lambda: nav.expand(useAni=False) if self.width() >= 980 else None)
        except Exception:
            pass

        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll)
        self.poll_timer.start(120)
        self.file_timer = QTimer(self)
        self.file_timer.timeout.connect(self.watch_file)
        self.file_timer.start(15000)
        self.save_timer = QTimer(self)
        self.save_timer.timeout.connect(self.autosave)
        self.save_timer.start(60000)
        self.last_mtime = os.path.getmtime(m.SETTINGS_PATH) if os.path.exists(m.SETTINGS_PATH) else 0
        self.engine.start()
        self.refresh_all()

    # ------------------------------------------------------------------ genel
    def apply_theme_color(self):
        """Pencerenin vurgu rengi temanin rengi olsun; acik modda okunakli olsun diye koyulastir
        (Windows da acik modda vurgu renginin koyu tonunu kullanir)."""
        c = QColor(self.accent_of(self.settings["hedef"]))
        if not isDarkTheme():
            h, sat, v, a = c.getHsv()
            c.setHsv(h, max(sat, 120), min(v, 175), a)
        try:
            setThemeColor(c)
        except Exception:
            pass

    def pct(self, v):
        return "{}%".format(v) if self.m.LANG["v"] == "en" else "%{}".format(v)

    def accent_of(self, led):
        for n, l, a in self.m.TEMALAR:
            if l == led:
                return a
        for t in self.settings.get("ozel_temalar", []):
            if t["led"] == led:
                return t["vurgu"]
        return self.m.accent_for(led)

    def toast(self, text, error=False, title=None):
        text = self.T(text)
        fn = InfoBar.warning if error else InfoBar.success
        fn(title=self.T(title) if title else "", content=text, orient=Qt.Horizontal, isClosable=True,
           position=InfoBarPosition.BOTTOM_RIGHT, duration=4500 if error else 2600, parent=self)

    def run_bg(self, fn, ok_text, *args, after=None):
        def work():
            try:
                res = fn(*args)
                self.bridge.call.emit(lambda: self.toast(ok_text))
                if after:
                    self.bridge.call.emit(lambda: after(res))
            except Exception as e:
                self.m.log_error("{}: {}".format(getattr(fn, "__name__", "islem"), repr(e)))
                msg = "{}: {}".format(self.T("Hata"), e)
                self.bridge.call.emit(lambda: self.toast(msg, error=True))
        threading.Thread(target=work, name="arayuz-is", daemon=True).start()

    def save(self):
        with self.engine.lock:
            self.m.save_settings(self.settings)
        try:
            self.last_mtime = os.path.getmtime(self.m.SETTINGS_PATH)
        except OSError:
            pass

    def open_support(self):
        import webbrowser
        webbrowser.open(self.m.SUPPORT_URL)

    def hint_label(self, text):
        lab = CaptionLabel(self.T(text))
        lab.setTextColor(QColor(96, 96, 96), QColor(206, 206, 206))
        lab.setWordWrap(True)
        return lab

    # ================================================================== TEMALAR
    def build_themes(self):
        m, T, s = self.m, self.T, self.settings
        pg = Page("temalar", T("Temalar"), T("Bir tema seç: ışıklar yumuşakça geçer, Windows vurgu rengi ve duvar kâğıdı da birlikte değişir."))

        hero = CardWidget(pg.view)
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(16, 16, 20, 16)
        hl.setSpacing(20)
        self.hero_glow = GlowPreview(lambda: self.engine.get("preview"), hero, height=112)
        self.hero_glow.setFixedWidth(260)
        hl.addWidget(self.hero_glow)
        info = QVBoxLayout()
        info.setSpacing(4)
        cap = CaptionLabel(T("Etkin tema"))
        cap.setTextColor(QColor(96, 96, 96), QColor(206, 206, 206))
        info.addWidget(cap)
        self.hero_name = SubtitleLabel("")
        info.addWidget(self.hero_name)
        self.hero_meta = BodyLabel("")
        self.hero_meta.setTextColor(QColor(96, 96, 96), QColor(206, 206, 206))
        info.addWidget(self.hero_meta)
        conn = QHBoxLayout()
        conn.setSpacing(8)
        self.hero_dot = StatusDot()
        conn.addWidget(self.hero_dot)
        self.hero_conn = CaptionLabel("")
        conn.addWidget(self.hero_conn)
        conn.addStretch(1)
        info.addLayout(conn)
        info.addStretch(1)
        hl.addLayout(info, 1)
        btns = QVBoxLayout()
        btns.setSpacing(8)
        b1 = PrimaryPushButton(FIF.PALETTE, T("Renk seç"))
        b1.clicked.connect(self.pick_color)
        btns.addWidget(b1)
        self.off_btn = PushButton(FIF.POWER_BUTTON, T("Işıkları kapat"))
        self.off_btn.clicked.connect(lambda: self.set_lights_off(not s.get("isiklar_kapali")))
        btns.addWidget(self.off_btn)
        btns.addStretch(1)
        hl.addLayout(btns)
        pg.add(hero, 22)

        pg.add(StrongBodyLabel(T("Hazır temalar")), 6)
        self.grid_ready = QWidget(pg.view)
        self.flow_ready = FlowLayout(self.grid_ready, needAni=False)
        self.flow_ready.setContentsMargins(0, 0, 0, 0)
        self.flow_ready.setHorizontalSpacing(10)
        self.flow_ready.setVerticalSpacing(10)
        pg.add(self.grid_ready, 20)
        pg.add(StrongBodyLabel(T("Kendi temalarım")), 2)
        pg.add(self.hint_label("Şu anki rengi tema olarak kaydet. Silmek için temaya sağ tıkla."), 6)
        self.grid_own = QWidget(pg.view)
        self.flow_own = FlowLayout(self.grid_own, needAni=False)
        self.flow_own.setContentsMargins(0, 0, 0, 0)
        self.flow_own.setHorizontalSpacing(10)
        self.flow_own.setVerticalSpacing(10)
        pg.add(self.grid_own, 24)

        g = pg.section(T("Seçenekler"))
        self.hex_edit = LineEdit()
        self.hex_edit.setFixedWidth(110)
        self.hex_edit.setText(s["hedef"])
        self.hex_edit.returnPressed.connect(lambda: self.set_target(self.hex_edit.text()))
        ap = PushButton(T("Uygula"))
        ap.clicked.connect(lambda: self.set_target(self.hex_edit.text()))
        g.addSettingCard(card_with(FIF.PALETTE, T("Özel renk"), T("Renk kodunu yaz ya da yukarıdan Renk seç'e bas."),
                                   [self.hex_edit, ap]))

        def opt(key):
            def f(v):
                s[key] = bool(v)
                self.save()
            return f
        g.addSettingCard(card_with(FIF.BRUSH, T("Tema seçince Windows vurgu rengini de değiştir"),
                                   T("görev çubuğu, Başlat, pencere başlıkları"),
                                   [switch(s.get("windows_renk", True), opt("windows_renk"), m)]))
        g.addSettingCard(card_with(FIF.PHOTO, T("Tema seçince duvar kâğıdını da değiştir"), None,
                                   [switch(s.get("duvar_kagidi", True), opt("duvar_kagidi"), m)]))
        rb = PushButton(FIF.HISTORY, T("Geri döndür"))
        rb.clicked.connect(self.do_restore)
        g.addSettingCard(card_with(FIF.HISTORY, T("Windows'u eski haline döndür"),
                                   T("Bu program ilk değişiklikten önce Windows ayarlarının yedeğini aldı."), [rb]))
        self.build_tiles()
        return pg

    def build_tiles(self):
        m, s = self.m, self.settings
        for flow in (self.flow_ready, self.flow_own):
            while flow.count():
                item = flow.takeAt(0)
                w = item.widget() if item is not None and hasattr(item, "widget") else item
                if w is not None:
                    w.deleteLater()
        self.tiles.clear()
        for name, led, acc in m.TEMALAR:
            t = ThemeTile(m.T(m.tr_ad(name)), led, m.wallpaper_path(name), self.grid_ready)
            t.clicked.connect(lambda n=name, l=led, a=acc: self.apply_theme(n, l, a))
            self.flow_ready.addWidget(t)
            self.tiles[(name, led)] = t
        for th in s.get("ozel_temalar", []):
            t = ThemeTile(th["ad"], th["led"], None, self.grid_own)
            t.clicked.connect(lambda th=th: self.apply_theme(th["ad"], th["led"], th["vurgu"]))
            t.menu_cb = self.tile_menu
            self.flow_own.addWidget(t)
            self.tiles[(th["ad"], th["led"])] = t
        add = ThemeTile(self.T("Şu anki rengi kaydet"), None, None, self.grid_own, add=True)
        add.clicked.connect(self.save_custom)
        self.flow_own.addWidget(add)
        self.mark_selected()

    def mark_selected(self):
        s = self.settings
        for (n, l), t in self.tiles.items():
            t.set_selected(l == s["hedef"] and s.get("tema") in (None, n))

    def tile_menu(self, tile, pos):
        menu = RoundMenu(parent=self)
        menu.addAction(Action(FIF.DELETE, self.T("“{}” temasını sil").format(tile.name),
                              triggered=lambda: self.delete_custom(tile.name)))
        menu.exec(pos)

    def delete_custom(self, name):
        with self.engine.lock:
            self.settings["ozel_temalar"] = [t for t in self.settings.get("ozel_temalar", []) if t["ad"] != name]
        self.save()
        self.build_tiles()
        self.toast(self.T("“{}” silindi.").format(name))

    def save_custom(self):
        from qfluentwidgets import MessageBoxBase
        T = self.T

        class NameBox(MessageBoxBase):
            def __init__(self, parent):
                super().__init__(parent)
                self.viewLayout.addWidget(SubtitleLabel(T("Kendi temam")))
                self.edit = LineEdit()
                self.edit.setPlaceholderText(T("Tema adı"))
                self.edit.setMaxLength(22)
                self.viewLayout.addWidget(self.edit)
                self.yesButton.setText(T("Kaydet"))
                self.cancelButton.setText(T("Vazgeç"))
                self.widget.setMinimumWidth(340)
        box = NameBox(self)
        if not box.exec():
            return
        name = box.edit.text().strip()[:22]
        if not name:
            return
        with self.engine.lock:
            lst = [t for t in self.settings.get("ozel_temalar", []) if t["ad"] != name]
            lst.append({"ad": name, "led": self.settings["hedef"], "vurgu": self.m.accent_for(self.settings["hedef"])})
            self.settings["ozel_temalar"] = lst
            self.settings["tema"] = name
        self.save()
        self.build_tiles()
        self.refresh_all()
        self.toast(T("“{}” kaydedildi.").format(name))

    def set_target(self, h, theme_name=None):
        m = self.m
        try:
            rgb = m.hex_to_rgb(h)
        except ValueError as e:
            self.toast(str(e), error=True)
            return
        new = m.rgb_to_hex(rgb)
        with self.engine.lock:
            prev = self.settings["hedef"]
            m.switch_profile(self.settings, new)
            self.settings["tema"] = theme_name
        self.hex_edit.setText(new)
        self.apply_theme_color()
        self.setWindowIcon(app_icon(new))
        self.build_device_tabs()
        self.mark_selected()
        self.refresh_all()
        self.engine.request(prev=prev)

    def apply_theme(self, name, led, acc):
        m, s = self.m, self.settings
        self.set_target(led, name)
        jobs = []
        if s.get("windows_renk", True):
            jobs.append(("Windows renkleri", lambda: m.set_windows_accent(
                acc, dark=not (s.get("oto_tema") or s.get("pil_koyu")), taskbar=s.get("renk_gorev", True),
                titlebars=s.get("renk_baslik", True))))
        wp = m.wallpaper_path(name)
        if s.get("duvar_kagidi", True) and os.path.exists(wp):
            jobs.append(("duvar kâğıdı", lambda: m.set_wallpaper(wp)))

        def work():
            msgs = []
            for title, fn in jobs:
                try:
                    fn()
                    msgs.append(self.T(title))
                except Exception as e:
                    m.log_error("{}: {}".format(title, repr(e)))
                    msgs.append(self.T(title) + " ⚠")
            txt = self.T("Işıklar") + ((", " + ", ".join(msgs)) if msgs else "")
            self.bridge.call.emit(lambda: self.toast(txt, title=m.T(m.tr_ad(name))))
        threading.Thread(target=work, name="arayuz-is", daemon=True).start()

    def pick_color(self):
        dlg = ColorDialog(QColor(self.settings["hedef"]), self.T("Renk seç"), self)
        dlg.colorChanged.connect(lambda c: self.set_target(c.name()))
        dlg.exec()

    def set_lights_off(self, off):
        with self.engine.lock:
            self.settings["isiklar_kapali"] = bool(off)
        self.engine.request()
        self.refresh_all()
        try:
            self.off_switch.blockSignals(True)
            self.off_switch.setChecked(bool(off))
            self.off_switch.blockSignals(False)
        except Exception:
            pass
        self.toast("Işıklar kapatıldı." if off else "Işıklar açıldı.")

    def do_restore(self):
        if self.m.restore_windows():
            self.toast("Windows renkleri ve duvar kâğıdı eski haline döndü.")
        else:
            self.toast("Geri dönülecek yedek yok (henüz tema uygulanmamış).", error=True)

    # ================================================================== EFEKTLER
    def build_effects(self):
        m, T, s = self.m, self.T, self.settings
        pg = Page("efektler", T("Canlı ışıklar"),
                  T("Işıklar ekranla, efektle ya da temayla yaşasın. Pencere kapalıyken de çalışır."))
        prev = CardWidget(pg.view)
        pl = QVBoxLayout(prev)
        pl.setContentsMargins(16, 16, 16, 16)
        pl.addWidget(StrongBodyLabel(T("Canlı önizleme")))
        pl.addSpacing(8)
        sw = QHBoxLayout()
        sw.setSpacing(12)
        for role, text in (("genel", "Kasa ve ekran kartı"), ("alt", "Klavye"), ("sag_alt", "Fare")):
            col = QVBoxLayout()
            col.setSpacing(4)
            col.addWidget(GlowPreview(lambda r=role: self.engine.get("preview_roller").get(r, "#000000"),
                                      prev, height=84))
            lab = CaptionLabel(T(text))
            lab.setAlignment(Qt.AlignCenter)
            col.addWidget(lab)
            sw.addLayout(col, 1)
        pl.addLayout(sw)
        pg.add(prev, 22)

        g = pg.section(T("Efekt"))
        seg = self.efekt_seg = SegmentedWidget()
        for key, text in (("sabit", "Sabit"), ("nefes", "Nefes"), ("dongu", "Renk döngüsü"),
                          ("ekran", "Ekran senkronu")):
            seg.addItem(key, T(text), onClick=lambda *_, k=key: self.set_mode(k))
        efekt = s.get("efekt", "sabit")
        efekt = efekt if efekt in self.EFEKT_ACIKLAMA else "sabit"  # bilinmeyen efekt: sabit say
        seg.setCurrentItem(efekt)
        self.efekt_karti = card_with(FIF.SYNC, T("Efekt türü"), T(self.EFEKT_ACIKLAMA[efekt]), [seg])
        g.addSettingCard(self.efekt_karti)
        hiz = Slider(Qt.Horizontal)
        hiz.setRange(0, 100)
        hiz.setFixedWidth(260)
        hiz.setValue(int(float(s.get("efekt_hiz", 0.5)) * 100))

        def on_hiz(v):
            self.engine.set(hiz=v / 100.0)
            s["efekt_hiz"] = v / 100.0
        hiz.valueChanged.connect(on_hiz)
        self.hiz_karti = card_with(FIF.SPEED_HIGH, T("Hız"), T("yavaş ← → hızlı"), [hiz])
        g.addSettingCard(self.hiz_karti)
        self.efekt_grup = g

        # Ekran senkronu ayarlari: yalnizca ekran modunda gorunur
        eg = pg.section(T("Ekran senkronu"))
        self.ekran_grup = eg
        self.efekt_sayfa = pg
        self.ekran_kaydet = QTimer(self)
        self.ekran_kaydet.setSingleShot(True)
        self.ekran_kaydet.setInterval(300)
        self.ekran_kaydet.timeout.connect(self.save)
        self.ekran_son = None
        for key, varsayilan, ad, aciklama in (
                ("ekran_canlilik", 0.6, "Canlılık", "Ekran renklerini daha doygun yapar."),
                ("ekran_yumusaklik", 0.5, "Yumuşaklık", "Yüksekse renk geçişleri daha yavaş ve yumuşak olur.")):
            sl = Slider(Qt.Horizontal)
            sl.setRange(0, 100)
            sl.setFixedWidth(260)
            sl.setValue(int(round(float(s.get(key, varsayilan)) * 100)))

            def on_sl(v, key=key):
                with self.engine.lock:
                    s[key] = v / 100.0
                self.engine.request()
                self.ekran_kaydet.start()  # 300 ms sonra tek kayit
            sl.valueChanged.connect(on_sl)
            eg.addSettingCard(card_with(FIF.PALETTE if key == "ekran_canlilik" else FIF.SPEED_OFF,
                                        T(ad), T(aciklama), [sl]))
        self.ekran_durum = CaptionLabel("")
        self.ekran_durum.setWordWrap(True)
        self.ekran_durum.setContentsMargins(16, 6, 16, 0)
        self.ekran_durum.setTextColor(QColor(96, 96, 96), QColor(206, 206, 206))
        eg.layout().addWidget(self.ekran_durum)
        self.yerlesim_combos = {}
        self.yerlesim_card = None
        self.rebuild_yerlesim()
        self.refresh_ekran_durum()

        g = pg.section(T("Parlaklık"))
        gp_lbl = BodyLabel("")
        gp = Slider(Qt.Horizontal)
        gp.setRange(5, 100)
        gp.setFixedWidth(260)
        gp.setValue(int(round(float(s.get("genel_parlaklik", 1.0)) * 100)))
        gp_lbl.setText(self.pct(gp.value()))

        def on_gp(v):
            with self.engine.lock:
                s["genel_parlaklik"] = v / 100.0
            gp_lbl.setText(self.pct(v))
            self.engine.request()
            self.refresh_all()
        gp.valueChanged.connect(on_gp)
        g.addSettingCard(card_with(FIF.BRIGHTNESS, T("Genel ışık"), T("Tüm cihazları birlikte kısar, renk ayarlarını bozmaz."),
                                   [gp_lbl, gp]))
        self.off_switch = switch(s.get("isiklar_kapali"), lambda v: self.set_lights_off(v), m)
        g.addSettingCard(card_with(FIF.POWER_BUTTON, T("Tüm ışıkları kapat"), None, [self.off_switch]))

        def on_gk(v):
            with self.engine.lock:
                s["gece_kis"] = bool(v)
            self.save()
            self.engine.request()
            self.refresh_all()
        g.addSettingCard(card_with(FIF.QUIET_HOURS, T("Koyu temaya geçince ışıkları kıs (gece modu)"),
                                   T("Otomatik açık/koyu tema ile birlikte çalışır"),
                                   [switch(s.get("gece_kis"), on_gk, m)]))
        gn_lbl = BodyLabel("")
        gn = Slider(Qt.Horizontal)
        gn.setRange(5, 100)
        gn.setFixedWidth(260)
        gn.setValue(int(round(float(s.get("gece_parlaklik", 0.4)) * 100)))
        gn_lbl.setText(self.pct(gn.value()))

        def on_gn(v):
            with self.engine.lock:
                s["gece_parlaklik"] = v / 100.0
            gn_lbl.setText(self.pct(v))
            self.engine.request()
        gn.valueChanged.connect(on_gn)
        g.addSettingCard(card_with(FIF.QUIET_HOURS, T("Gece ışığı"), T("Gece modunda ışıkların parlaklığı"),
                                   [gn_lbl, gn]))
        pg.lay.addStretch(1)  # sayfa pencereden uzunsa fazla bosluk sona gitsin
        return pg

    def set_mode(self, mode):
        with self.engine.lock:
            self.settings["efekt"] = mode
        self.save()
        self.engine.set(mode=mode)
        self.refresh_all()
        self.refresh_ekran_durum()

    EFEKT_ACIKLAMA = {
        "sabit": "Tüm cihazlar seçili tema renginde sabit yanar.",
        "nefes": "Tema rengi nefes alır gibi yavaşça parlar ve söner.",
        "dongu": "Hazır temaları ve kendi temalarını sırayla gezer.",
        "ekran": "Işıklar ekrandaki renkleri izler.",
    }

    def refresh_ekran_durum(self):
        """Moda gore Hiz karti ve Ekran senkronu grubunu goster/gizle; yakalama durumunu yaz.
        Yalnizca durum degistiyse dokunur (poll her turda cagirir)."""
        if not hasattr(self, "ekran_grup"):
            return
        mod = self.settings.get("efekt", "sabit")
        yok = mod == "ekran" and self.engine.get("ekran_backend") == "yok"
        durum = (mod, yok)
        if durum == self.ekran_son:
            return
        self.ekran_son = durum
        T = self.T
        self.efekt_karti.setContent(T(self.EFEKT_ACIKLAMA.get(mod, self.EFEKT_ACIKLAMA["sabit"])))
        self.hiz_karti.setVisible(mod in ("nefes", "dongu"))
        self.ekran_grup.setVisible(mod == "ekran")
        self.ekran_durum.setText(T("Ekran yakalanamıyor; ışıklar tema renginde kalıyor.") if yok else "")
        self.ekran_durum.setVisible(yok)
        # gizlenen/gosterilen kartlar sonrasi gruplarin boyu bayat kalmasin (bosluk olusmasin)
        QTimer.singleShot(0, self.relayout_efekt)
        self.relayout_efekt()

    def relayout_efekt(self):
        """Gruplarin boyunu icerige gore sabitler. Sayfa QVBoxLayout oldugu icin ExpandLayout'un
        grup boyunu kendiliginden toparlamasina guvenemeyiz; yoksa bos bosluk kalir."""
        pg = self.efekt_sayfa
        for g in pg.view.findChildren(SettingCardGroup):
            g.cardLayout.invalidate()
            h = g.cardLayout.heightForWidth(max(g.width(), 1)) + 46
            if g is self.ekran_grup and not self.ekran_durum.isHidden():
                h += self.ekran_durum.heightForWidth(max(g.width(), 1))
            g.setFixedHeight(max(h, 60))
        pg.lay.invalidate()

    def rebuild_yerlesim(self):
        """Cihaz yerlesimi acilir kutusunu cihaz listesine gore yeniden kurar."""
        if not hasattr(self, "ekran_grup"):
            return
        T, s = self.T, self.settings
        card = self.yerlesim_card
        if card is None:
            card = ExpandGroupSettingCard(FIF.IOT, T("Cihaz yerleşimi"),
                                          T("Her cihaz ekranın hangi bölgesini izlesin?"))
            self.ekran_grup.addSettingCard(card)
            self.yerlesim_card = card
            card.expandAni.valueChanged.connect(lambda _v: self.relayout_efekt())
        for w in list(card.widgets):
            card.removeGroupWidget(w)
            w.deleteLater()
        self.yerlesim_combos = {}
        etiket = (("genel", "Ekranın tamamı"), ("alt", "Alt kenar"), ("sag_alt", "Sağ alt"))
        for d in self.devices:
            tip = getattr(getattr(d, "type", None), "name", None)
            with self.engine.lock:
                rol = device_role(d.name, tip, s.get("cihaz_yerlesimi", {}))
            cb = ComboBox()
            cb.addItems([T(x) for _, x in etiket])
            cb.setCurrentIndex([r for r, _ in etiket].index(rol))
            cb.setMinimumWidth(170)

            def on_cb(i, name=d.name):
                with self.engine.lock:
                    s.setdefault("cihaz_yerlesimi", {})[name] = etiket[i][0]
                self.save()
                self.engine.request()
            cb.currentIndexChanged.connect(on_cb)
            self.yerlesim_combos[d.name] = cb
            card.addGroupWidget(Row(d.name, [cb]))
        if hasattr(self, "relayout_efekt"):
            self.relayout_efekt()

    # ================================================================== WINDOWS
    def build_windows(self):
        m, T, s = self.m, self.T, self.settings
        pg = Page("windows", T("Windows görünümü"), T("Etkinleştirilmemiş Windows'ta da çalışan kişiselleştirme ayarları."))
        g = pg.section(T("Görünüm"))
        dm = ComboBox()
        dm.addItems([T("Koyu"), T("Açık")])
        dm.setCurrentIndex(1 if m._reg_get(m.K_PERS, "AppsUseLightTheme", 0) else 0)
        dm.currentIndexChanged.connect(lambda i: self.run_bg(m.manual_switch, "Koyu tema" if i == 0 else "Açık tema", i == 0))
        self.dm_combo = dm
        g.addSettingCard(card_with(FIF.CONSTRACT, T("Uygulama ve Windows modu"),
                                   T("Otomatik geçiş açıksa bir sonraki geçişe kadar bu seçim geçerli olur."), [dm]))
        al = ComboBox()
        al.addItems([T("Ortada"), T("Solda")])
        al.setCurrentIndex(0 if m._reg_get(m.K_ADV, "TaskbarAl", 1) else 1)
        al.currentIndexChanged.connect(lambda i: self.run_bg(m.set_taskbar_align, "Görev çubuğu " + ("ortada" if i == 0 else "solda"), i == 0))
        g.addSettingCard(card_with(FIF.ALIGNMENT, T("Görev çubuğu hizası"), None, [al]))
        g.addSettingCard(card_with(FIF.TRANSPARENT, T("Şeffaflık efektleri"), None,
                                   [switch(m._reg_get(m.K_PERS, "EnableTransparency", 1), lambda v: self.run_bg(
                                       m.set_transparency, "Şeffaflık " + ("açık" if v else "kapalı"), bool(v)), m)]))
        st = {"tb": bool(m._reg_get(m.K_PERS, "ColorPrevalence", 1)), "tl": bool(m._reg_get(m.K_DWM, "ColorPrevalence", 1))}

        def places(key, v):
            st[key] = bool(v)
            s["renk_gorev"], s["renk_baslik"] = st["tb"], st["tl"]
            self.run_bg(m.set_accent_places, "Vurgu rengi yerleri ayarlandı", st["tb"], st["tl"])
        g.addSettingCard(card_with(FIF.TILES, T("Vurgu rengi: Başlat ve görev çubuğu"), T("Windows bunu yalnızca koyu modda gösterir."),
                                   [switch(st["tb"], lambda v: places("tb", v), m)]))
        g.addSettingCard(card_with(FIF.APPLICATION, T("Vurgu rengi: pencere başlıkları ve kenarlıkları"), None,
                                   [switch(st["tl"], lambda v: places("tl", v), m)]))

        g = pg.section(T("Duvar kâğıdı"))
        wb = PushButton(FIF.FOLDER, T("Gözat"))

        def own_wall():
            pth, _ = QFileDialog.getOpenFileName(self, T("Duvar kâğıdı seç"), "", T("Resimler") + " (*.jpg *.jpeg *.png *.bmp)")
            if pth:
                self.run_bg(m.set_wallpaper, "Duvar kâğıdı değişti", os.path.normpath(pth))
        wb.clicked.connect(own_wall)
        g.addSettingCard(card_with(FIF.PHOTO, T("Kendi duvar kâğıdımı seç"), None, [wb]))
        yer = [("Doldur", "Doldur"), ("Sigdir", "Sığdır"), ("Uzat", "Uzat"), ("Dose", "Döşe"), ("Ortala", "Ortala"), ("Yay", "Yay")]
        fit = ComboBox()
        fit.addItems([T(v) for _, v in yer])
        keys = [k for k, _ in yer]
        cur = s.get("yerlesim", "Doldur")
        fit.setCurrentIndex(keys.index(cur) if cur in keys else 0)
        m.CUR_STYLE["v"] = cur

        def on_fit(i):
            s["yerlesim"] = keys[i]
            m.CUR_STYLE["v"] = keys[i]
            self.run_bg(m.set_wall_style, T("Yerleşim") + ": " + T(yer[i][1]), keys[i])
        fit.currentIndexChanged.connect(on_fit)
        g.addSettingCard(card_with(FIF.FIT_PAGE, T("Yerleşim"), None, [fit]))

        g = pg.section(T("Ekran"))
        br_lbl = BodyLabel("…")
        br = Slider(Qt.Horizontal)
        br.setRange(0, 100)
        br.setFixedWidth(260)
        br.setEnabled(False)
        br_timer = QTimer(self)
        br_timer.setSingleShot(True)
        br_timer.timeout.connect(lambda: self.run_bg(m.set_brightness_checked, T("Monitör parlaklığı") + " " + self.pct(br.value()), br.value()))
        br.valueChanged.connect(lambda v: (br_lbl.setText(self.pct(v)), br_timer.start(350)))
        g.addSettingCard(card_with(FIF.BRIGHTNESS, T("Monitör parlaklığı"),
                                   T("DDC/CI ile ayarlanır (monitör menüsünde DDC/CI açık olmalı)."), [br_lbl, br]))

        def load_br():
            try:
                v = m.get_brightness()
            except Exception:
                v = None

            def done():
                if v is not None:
                    br.blockSignals(True)
                    br.setValue(int(v))
                    br.blockSignals(False)
                    br_lbl.setText(self.pct(int(v)))
                    br.setEnabled(True)
                else:
                    br_lbl.setText(T("desteklenmiyor"))
            self.bridge.call.emit(done)
        threading.Thread(target=load_br, name="parlaklik-oku", daemon=True).start()

        g = pg.section(T("Araçlar"))
        eb = PushButton(T("Yeniden başlat"))
        eb.clicked.connect(lambda: self.run_bg(m.restart_explorer, "Gezgin yeniden başlatıldı"))
        g.addSettingCard(card_with(FIF.SYNC, T("Gezgini yeniden başlat"),
                                   T("Görev çubuğu bir an kaybolup geri gelir; açık pencereler kapanmaz."), [eb]))
        rb = PushButton(T("Geri döndür"))
        rb.clicked.connect(self.do_restore)
        g.addSettingCard(card_with(FIF.HISTORY, T("Windows'u eski haline döndür"), None, [rb]))
        return pg

    # ================================================================== OTOMATIK
    def build_auto(self):
        m, T, s = self.m, self.T, self.settings
        pg = Page("otomatik", T("Otomatik ve açılış"), T("Bunlar program kapalıyken de çalışır."))
        sunv = {}

        def recompute():
            sunv["ad"], _, _ = m.user_location(s)
            sunv["rise"], sunv["set"] = m.sun_times(settings=s)
        recompute()

        g = pg.section(T("Otomatik açık / koyu tema"))
        auto_sw = switch(s.get("oto_tema"), lambda v: save_auto(), m)
        g.addSettingCard(card_with(FIF.DATE_TIME, T("Otomatik geçiş"),
                                   T("Oyun ya da tam ekran uygulama açıkken geçiş bekler."), [auto_sw]))
        sun_sw = switch(s.get("oto_gunes", True), lambda v: (time_state(), save_auto()), m)
        sun_card = card_with(FIF.BRIGHTNESS, T("Gün doğumu / batımına göre"), "", [sun_sw])
        g.addSettingCard(sun_card)
        city = ComboBox()
        cities = sorted(m.ILLER.keys(), key=lambda k: k.replace("İ", "I"))
        city.addItems(cities)
        city.setMaxVisibleItems(12)
        if sunv["ad"] in cities:
            city.setCurrentIndex(cities.index(sunv["ad"]))

        def on_city(i):
            s["konum"] = {"ad": cities[i]}
            self.save()
            recompute()
            show_sun()
            if auto_sw.isChecked():
                save_auto()
        city.currentIndexChanged.connect(on_city)
        g.addSettingCard(card_with(FIF.GLOBE, T("Şehir"), T("Gün doğumu ve batımı bu şehre göre hesaplanır."), [city]))
        la = LineEdit()
        la.setFixedWidth(80)
        la.setText(s.get("oto_acik", sunv["rise"]))
        da = LineEdit()
        da.setFixedWidth(80)
        da.setText(s.get("oto_koyu", sunv["set"]))
        save_t = PushButton(T("Kaydet"))
        save_t.clicked.connect(lambda: save_auto())
        times_card = card_with(FIF.HISTORY, T("Kendi saatlerim"), T("Açık ve koyu mod saatleri (SS:DD)"),
                               [BodyLabel(T("Açık")), la, BodyLabel(T("Koyu")), da, save_t])
        g.addSettingCard(times_card)

        def show_sun():
            sun_card.setContent(T("{}: bugün {} / {} — mevsime göre kendini günceller").format(sunv["ad"], sunv["rise"], sunv["set"]))
            if sun_sw.isChecked():
                la.setText(sunv["rise"])
                da.setText(sunv["set"])

        def time_state():
            on = not sun_sw.isChecked()
            for w in (la, da, save_t):
                w.setEnabled(on)
            show_sun()

        def save_auto():
            import re
            a_, d_ = (sunv["rise"], sunv["set"]) if sun_sw.isChecked() else (la.text().strip(), da.text().strip())
            for t in (a_, d_):
                if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
                    self.toast("Saat SS:DD biçiminde olmalı (ör. 07:30)", error=True)
                    return
            s.update({"oto_tema": auto_sw.isChecked(), "oto_gunes": sun_sw.isChecked(), "oto_acik": a_, "oto_koyu": d_})
            self.save()
            self.run_bg(m.set_auto_theme, (T("Otomatik tema açık: {} açık, {} koyu").format(a_, d_)
                                           if auto_sw.isChecked() else T("Otomatik tema kapalı")),
                        auto_sw.isChecked(), a_, d_)
        time_state()

        pp_info = CaptionLabel("")

        def pp_text():
            import datetime
            s_ = m.load_settings()
            s["ertele_bitis"] = s_.get("ertele_bitis", 0)
            if m.postponed(s_):
                t = datetime.datetime.fromtimestamp(float(s_["ertele_bitis"])).strftime("%H:%M")
                pp_info.setText(T("{} saatine kadar ertelendi").format(t))
            else:
                pp_info.setText(T("ertelenmedi"))

        def do_pp(hours):
            s_ = m.load_settings()
            if hours == 0:
                s_["ertele_bitis"] = 0
                m.save_settings(s_)
                self.run_bg(m.auto_tick, "Otomatik geçiş devam ediyor.", after=lambda _r: pp_text())
                return
            m.postpone(s_, None if hours < 0 else time.time() + hours * 3600)
            pp_text()
            self.toast("Ertelendi.")
        pp_btn = PushButton(FIF.PAUSE, T("Ertele"))
        pp_menu = RoundMenu(parent=pp_btn)
        for t_, h_ in (("1 saat", 1), ("3 saat", 3), ("Sonraki geçişe kadar", -1)):
            pp_menu.addAction(Action(T(t_), triggered=lambda _=False, h_=h_: do_pp(h_)))
        pp_btn.clicked.connect(lambda: pp_menu.exec(pp_btn.mapToGlobal(QPoint(0, pp_btn.height() + 2))))
        res_btn = TransparentPushButton(FIF.PLAY, T("Devam et"))
        res_btn.clicked.connect(lambda: do_pp(0))
        g.addSettingCard(card_with(FIF.PAUSE, T("Ertele"), T("Kısayol: Ctrl+Alt+E"), [pp_info, pp_btn, res_btn]))
        pp_text()

        def save_bat(v):
            s["pil_koyu"] = bool(v)
            self.save()
        g.addSettingCard(card_with(FIF.POWER_BUTTON, T("Pil ile çalışırken koyu tema"),
                                   T("dizüstü bilgisayarlar için; şarja takınca normale döner"),
                                   [switch(s.get("pil_koyu"), save_bat, m)]))

        g = pg.section(T("Geçişte değişenler"))
        for mode, title, icon in (("acik", "Açık tema", FIF.BRIGHTNESS), ("koyu", "Koyu tema", FIF.QUIET_HOURS)):
            g.addSettingCard(self.mode_card(mode, title, icon))

        def save_gray(v):
            s["gri_koyu"] = bool(v)
            self.save()
        g.addSettingCard(card_with(FIF.FILTER, T("Koyu temada ekranı gri tonlamaya al"),
                                   T("gece göz yorgunluğu için siyah-beyaz ekran"),
                                   [switch(s.get("gri_koyu"), save_gray, m)]))

        g = pg.section(T("Kısayollar ve arka plan"))

        def save_bg(v):
            s["arkaplan"] = bool(v)
            self.save()
            if v:
                m.start_resident()

        def save_hk(v):
            s["kisayollar"] = bool(v)
            self.save()

            def job():
                time.sleep(32)  # eski yardimci 30 sn icinde kapanir
                m.start_resident()
            threading.Thread(target=lambda: m._quiet(job), name="kisayol-kayit", daemon=True).start()
            self.toast("Kısayol ayarı yarım dakika içinde geçerli olur.")
        g.addSettingCard(card_with(FIF.APPLICATION, T("Arka planda çalış"),
                                   T("Hafif yardımcı: kısayollar, erteleme, pil durumu ve kaçırılan geçişler. Penceresi yoktur."),
                                   [switch(s.get("arkaplan", True), save_bg, m)]))
        g.addSettingCard(card_with(FIF.COMMAND_PROMPT, T("Kısayollar"),
                                   T("Ctrl+Alt+D: açık/koyu değiştir   ·   Ctrl+Alt+E: ertele / devam et"),
                                   [switch(s.get("kisayollar", True), save_hk, m)]))

        g = pg.section(T("Windows açılışı"))
        if m.PACKAGED:
            ob = PushButton(T("Ayarları aç"))
            ob.clicked.connect(lambda: os.startfile("ms-settings:startupapps"))
            g.addSettingCard(card_with(FIF.POWER_BUTTON, T("Bilgisayar açılınca ışıkları uygula"),
                                       T("Windows'un Başlangıç uygulamaları listesinden yönetilir."), [ob]))
        else:
            def toggle_startup(v):
                try:
                    m.set_startup(bool(v))
                    self.toast(T("Açılışta ışıkları uygulama: ") + T("açık" if v else "kapalı"))
                except Exception as e:
                    self.toast("{}: {}".format(T("Hata"), e), error=True)
            g.addSettingCard(card_with(FIF.POWER_BUTTON, T("Bilgisayar açılınca ışıkları ve parlaklığı uygula"),
                                       T("pencere açılmadan, arka planda"),
                                       [switch(m.startup_enabled(), toggle_startup, m)]))
            sb = PushButton(T("Oluştur"))
            sb.clicked.connect(lambda: self.run_bg(m.make_shortcut, "Masaüstüne kısayol oluşturuldu."))
            g.addSettingCard(card_with(FIF.LINK, T("Masaüstüne kısayol oluştur"), None, [sb]))
        db = PushButton(FIF.FOLDER, T("Klasörü aç"))
        db.clicked.connect(lambda: os.startfile(m.DATA_DIR))
        g.addSettingCard(card_with(FIF.DOCUMENT, T("Ayar ve hata kaydı klasörü"), m.DATA_DIR, [db]))

        self.km_group = pg.section(T("Kişiselleştirme Merkezi"))
        self.km_group.hide()
        self.km_card = None
        if sys.platform == "win32":
            threading.Thread(target=lambda: (lambda r: self.bridge.call.emit(lambda: self.km_show(r)))(
                m.km_status()), name="km-durum", daemon=True).start()
        return pg

    def mode_card(self, mode, title, icon):
        m, T, s = self.m, self.T, self.settings
        card = ExpandGroupSettingCard(icon, T(title), T("Bu moda geçince uygulanacaklar"))
        info = {}

        def wall_text(key):
            v = s.get(key)
            return os.path.basename(v) if v else T("değişmesin")

        def pick(key, ttl, flt):
            pth, _ = QFileDialog.getOpenFileName(self, T(ttl), "", flt)
            if pth:
                s[key] = os.path.normpath(pth)
                self.save()
                info[key].setText(wall_text(key))
                self.toast("Kaydedildi.")

        def clear(key):
            s.pop(key, None)
            self.save()
            info[key].setText(wall_text(key))

        def file_row(key, ttl, flt):
            info[key] = CaptionLabel(wall_text(key))
            b1 = PushButton(T("Seç…"))
            b1.clicked.connect(lambda: pick(key, ttl, flt))
            b2 = TransparentPushButton(T("Temizle"))
            b2.clicked.connect(lambda: clear(key))
            card.addGroupWidget(Row(T(ttl), [info[key], b1, b2]))

        file_row("duvar_" + mode, "Duvar kâğıdı", T("Resimler") + " (*.jpg *.jpeg *.png *.bmp)")
        bkey = "parlaklik_" + mode
        info[bkey] = CaptionLabel(self.pct(s[bkey]) if s.get(bkey) is not None else T("değişmesin"))

        def keep_br():
            def job():
                v = m.get_brightness()
                if v is None:
                    raise RuntimeError(T("monitör parlaklığı okunamadı"))
                s[bkey] = int(v)
                self.save()
                return v
            self.run_bg(job, "Kaydedildi.", after=lambda v: info[bkey].setText(self.pct(v)))
        bb = PushButton(T("Şimdikini kullan"))
        bb.clicked.connect(keep_br)
        bc = TransparentPushButton(T("Temizle"))
        bc.clicked.connect(lambda: (s.pop(bkey, None), self.save(), info[bkey].setText(T("değişmesin"))))
        card.addGroupWidget(Row(T("Monitör parlaklığı"), [info[bkey], bb, bc]))

        for part, ttl in (("imlec", "Fare imleci"), ("vurgu", "Vurgu rengi"), ("klavye", "Dokunmatik klavye")):
            k = (mode, part)
            info[k] = CaptionLabel(T("kaydedildi") if (s.get("yakala_" + mode) or {}).get(part) else T("değişmesin"))

            def snap_save(part=part, k=k):
                def job():
                    d = s.setdefault("yakala_" + mode, {})
                    d[part] = m.take_snapshot(part)
                    self.save()
                self.run_bg(job, "Kaydedildi. Geçişte bu ayar geri getirilecek.",
                            after=lambda _r, k=k: info[k].setText(T("kaydedildi")))

            def snap_clear(part=part, k=k):
                (s.get("yakala_" + mode) or {}).pop(part, None)
                self.save()
                info[k].setText(T("değişmesin"))
            b1 = PushButton(T("Şimdikini kaydet"))
            b1.clicked.connect(snap_save)
            b2 = TransparentPushButton(T("Temizle"))
            b2.clicked.connect(snap_clear)
            card.addGroupWidget(Row(T(ttl), [info[k], b1, b2], T("Önce Windows'ta istediğin gibi ayarla, sonra kaydet.")))

        file_row("tema_dosyasi_" + mode, "Windows tema dosyası (.theme)", T("Windows teması") + " (*.theme)")
        file_row("betik_" + mode, "Çalıştırılacak betik / program", T("Betik / program") + " (*.bat *.cmd *.ps1 *.exe *.py *.pyw);;* (*.*)")
        return card

    def km_show(self, stt):
        if stt is None or not (stt["calisiyor"] or stt["acilis"]):
            return
        T, m = self.T, self.m
        on_start = [a for a in stt["acilis"] if a[2]]
        txt = T("Şu an: ") + (T("ÇALIŞIYOR") if stt["calisiyor"] else T("kapalı")) + "   ·   " + (
            T("açılışta başlıyor") if on_start else T("açılışta başlamıyor"))
        if self.km_card is None:
            b1 = PrimaryPushButton(T("Kapat"))
            b1.clicked.connect(lambda: self.run_bg(m.km_set_enabled, "Kişiselleştirme Merkezi kapatıldı, açılışta başlamayacak.",
                                                   False, after=self.km_show))
            b2 = PushButton(T("Yeniden etkinleştir"))
            b2.clicked.connect(lambda: self.run_bg(m.km_set_enabled, "Kişiselleştirme Merkezi açılışta yeniden başlayacak.",
                                                   True, after=self.km_show))
            self.km_card = card_with(FIF.INFO, T("Kişiselleştirme Merkezi"), txt, [b1, b2])
            self.km_group.addSettingCard(self.km_card)
            self.km_group.show()
        else:
            self.km_card.setContent(txt)

    # ================================================================== CIHAZLAR
    def build_devices(self):
        T = self.T
        pg = Page("cihazlar", T("Cihazlar"), T("Aynı renk her cihazda gözle aynı görünsün diye her cihazın renk gücünü ayarla. Ayarlar her renk için ayrı saklanır."))
        self.dev_hint = BodyLabel("")
        pg.add(self.dev_hint, 10)
        self.dev_seg = SegmentedWidget(pg.view)
        pg.add(self.dev_seg, 12)
        self.dev_stack = QStackedWidget(pg.view)
        pg.add(self.dev_stack, 18)
        g = pg.section(T("Açılış rengi"))
        sb = PrimaryPushButton(FIF.SAVE, T("Kaydet"))

        def save_now():
            if not self.engine.get("connected"):
                self.toast("Işık sunucusu bekleniyor…", error=True)
                return
            if self.settings.get("efekt", "sabit") != "sabit":
                self.toast("Açılış rengini kaydetmek için efekti Sabit yap.", error=True)
                return
            self.engine.set(save_now=True)
        sb.clicked.connect(save_now)
        g.addSettingCard(card_with(FIF.SAVE, T("Şimdiki rengi açılış rengi olarak kaydet"),
                                   T("Anakart bu rengi kendi hafızasında tutar; bilgisayar açılırken, Windows yüklenmeden önce de bu renkte yanar."),
                                   [sb]))

        def auto_save(v):
            with self.engine.lock:
                self.settings["donanima_yaz"] = bool(v)
            self.save()
            if v:
                self.engine.request()
        g.addSettingCard(card_with(FIF.SYNC, T("Tema değişince açılış rengini de güncelle"),
                                   T("Kapalıyken kart hafızasına yalnızca düğmeye bastığında yazılır."),
                                   [switch(self.settings.get("donanima_yaz"), auto_save, self.m)]))
        g2 = pg.section(T("Üretici uygulamaları"))

        def coop(v):
            with self.engine.lock:
                self.settings["uyumlu_mod"] = bool(v)
            self.save()
            self.m.reset_vendor_cache()
            self.engine.request()
            QTimer.singleShot(400, self.refresh_coop)
        self.coop_card = card_with(FIF.LINK, T("Üretici uygulamalarıyla birlikte çalış"),
                                   T("Synapse, G HUB, Armoury Crate ve SteelSeries GG silinmeden, onların kanalından renk gönderilir"),
                                   [switch(self.settings.get("uyumlu_mod", True), coop, self.m)])
        g2.addSettingCard(self.coop_card)

        def restore():
            with self.engine.lock:
                self.settings["cakisma_yoksay"] = []
            self.save()
            self.toast("Uyarılar geri getirildi.")
            self.check_conflicts()
        rb = PushButton(T("Geri getir"))
        rb.clicked.connect(restore)
        g2.addSettingCard(card_with(FIF.HISTORY, T("Gösterilmeyen uyarıları geri getir"), None, [rb]))
        g3 = pg.section(T("Windows Dinamik Aydınlatma"))

        def dl(v):
            try:
                self.m.set_dynamic_lighting_follow(bool(v))
                if v and not self.settings.get("windows_renk", True):
                    self.toast("Bunun için \"Tema seçince Windows vurgu rengini de değiştir\" açık olmalı (Temalar sayfası).", error=True)
            except Exception as e:
                self.m.log_error("dinamik aydinlatma: " + repr(e))
                self.toast("Ayar değiştirilemedi.", error=True)
        ob = PushButton(T("Ayarları aç"))
        ob.clicked.connect(lambda: os.startfile("ms-settings:personalization-lighting"))
        g3.addSettingCard(card_with(FIF.BRIGHTNESS, T("Dinamik Aydınlatma cihazlarını temaya bağla"),
                                    T("Bunu destekleyen her marka cihaz, temanın Windows vurgu rengiyle yanar"),
                                    [ob, switch(self.m.dynamic_lighting_follows_theme(), dl, self.m)]))
        QTimer.singleShot(1500, self.refresh_coop)
        self._coop_timer = QTimer(self)
        self._coop_timer.timeout.connect(self.refresh_coop)
        self._coop_timer.start(15000)  # uretici programi sonradan acilip kapanabilir
        self.dev_page = pg
        self.build_device_tabs()
        return pg

    def refresh_coop(self):
        T, m = self.T, self.m

        def work():
            names = m.coop_status(self.settings) if self.settings.get("uyumlu_mod", True) else []
            txt = T("Şu an birlikte çalışılıyor: {}").format(", ".join(names)) if names else \
                T("Synapse, G HUB, Armoury Crate ve SteelSeries GG silinmeden, onların kanalından renk gönderilir")
            self.bridge.call.emit(lambda: self.coop_card.setContent(txt))
        threading.Thread(target=work, name="arayuz-is", daemon=True).start()

    def empty_devices(self):
        T, m = self.T, self.m
        w = CardWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(8)
        lay.addWidget(SubtitleLabel(T("Işıklı cihaz bulunamadı")))
        lay.addWidget(self.hint_label(
            "Program ışıkları OpenRGB ile yönetir ve onu arka planda kendisi başlatır. Birkaç saniye içinde cihazlar burada görünür. "
            "Görünmezse anakart ve RAM ışıkları için kurulumdaki PawnIO seçeneğini işaretleyip programı yeniden kur."))
        h = HyperlinkButton(m.OPENRGB_URL, T("OpenRGB hakkında"))
        lay.addWidget(h, 0, Qt.AlignLeft)
        return w

    def build_device_tabs(self):
        self.rebuild_yerlesim()
        if not hasattr(self, "dev_stack"):
            return
        m, T, s = self.m, self.T, self.settings
        self.dev_hint.setText(T("Şu an ayarlanan renk: {}").format(s["hedef"]))
        cur = self.dev_seg.currentRouteKey() if self.dev_seg.items else None
        while self.dev_stack.count():
            w = self.dev_stack.widget(0)
            self.dev_stack.removeWidget(w)
            w.deleteLater()
        self.dev_seg.clear()
        self.out_labels.clear()
        if not self.devices:
            self.dev_seg.hide()
            self.dev_stack.addWidget(self.empty_devices())
            return
        self.dev_seg.show()
        with self.engine.lock:
            for dev in self.devices:
                s["cihazlar"].setdefault(dev.name, m.default_cal_for(dev.name))
        seen = {}
        for dev in self.devices:
            nm, _icon = kind_name(m, dev.name)
            seen[nm] = seen.get(nm, 0) + 1
            if seen[nm] > 1:
                nm += " {}".format(seen[nm])
            panel = self.device_panel(dev)
            self.dev_stack.addWidget(panel)
            self.dev_seg.addItem(dev.name, nm, onClick=lambda *_, p=panel: self.dev_stack.setCurrentWidget(p))
        key = cur if cur in self.dev_seg.items else self.devices[0].name
        self.dev_seg.setCurrentItem(key)
        idx = [d.name for d in self.devices].index(key)
        self.dev_stack.setCurrentIndex(idx)

    def device_panel(self, dev):
        m, T, s = self.m, self.T, self.settings
        cal = s["cihazlar"][dev.name]
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(18)
        g = SettingCardGroup(dev.name, w)

        def slider_card(icon, title, hint, key, frm, to, step, target):
            sl = Slider(Qt.Horizontal)
            n = int(round((to - frm) / step))
            sl.setRange(0, n)
            sl.setFixedWidth(260)
            val = BodyLabel("")
            val.setFixedWidth(44)

            def to_v(i):
                return round(frm + i * step, 3)
            sl.setValue(int(round((float(target.get(key, 1.0)) - frm) / step)))
            val.setText("{:.2f}".format(to_v(sl.value())))

            def on(i, key=key):
                target[key] = to_v(i)
                val.setText("{:.2f}".format(target[key]))
                self.engine.request()
            sl.valueChanged.connect(on)
            return card_with(icon, T(title), T(hint) if hint else None, [val, sl])
        g.addSettingCard(slider_card(FIF.BRIGHTNESS, "Parlaklık", "Genel ışık şiddeti", "parlaklik", 0.02, 1.0, 0.01, cal))
        g.addSettingCard(slider_card(FIF.PALETTE, "Kırmızı gücü", "Fazla turuncu/kırmızıysa azalt", "r", 0.0, 1.0, 0.01, cal))
        g.addSettingCard(slider_card(FIF.PALETTE, "Yeşil gücü", "Sarı görünürse azalt", "g", 0.0, 1.0, 0.01, cal))
        g.addSettingCard(slider_card(FIF.PALETTE, "Mavi gücü", "Pembe görünürse azalt", "b", 0.0, 1.0, 0.01, cal))
        g.addSettingCard(slider_card(FIF.CONSTRACT, "Gama", "Koyu tonlar fazla parlaksa büyüt", "gama", 0.5, 3.0, 0.05, cal))
        out = CaptionLabel("")
        self.out_labels[dev.name] = out
        rb = PushButton(T("Varsayılana döndür"))

        def reset():
            with self.engine.lock:
                s["cihazlar"][dev.name] = m.neutral_cal_from(s["cihazlar"][dev.name])
            self.build_device_tabs()
            self.engine.request()
        rb.clicked.connect(reset)
        g.addSettingCard(card_with(FIF.INFO, T("Bu cihaza giden değer"), "", [out, rb]))
        lay.addWidget(g)

        zones = [z for z in dev.zones if z.leds]
        if len(dev.leds) > m.MAX_LED_SLIDERS and len(zones) > 1:
            zc_all = cal.setdefault("bolgeler", {})
            zg = SettingCardGroup(T("Bölgeler (her bağlantı ayrı, 1.00 = cihaz ayarıyla aynı)"), w)
            for zone in zones:
                zc = zc_all.setdefault(zone.name, {"parlaklik": 1.0, "r": 1.0, "g": 1.0, "b": 1.0})
                card = ExpandGroupSettingCard(FIF.IOT, zone.name, T("{} LED").format(len(zone.leds)))
                for key, title, frm, to in (("parlaklik", "Parlaklık", 0.2, 2.5), ("r", "Kırmızı", 0.0, 2.0),
                                            ("g", "Yeşil", 0.0, 2.0), ("b", "Mavi", 0.0, 2.0)):
                    card.addGroupWidget(self.mini_slider(T(title), key, frm, to, 0.01, zc))
                zg.addSettingCard(card)
            lay.addWidget(zg)
        if 1 < len(dev.leds) <= m.MAX_LED_SLIDERS:
            lc_all = cal.setdefault("ledler", {})
            lg = SettingCardGroup(T("LED başına ayar"), w)
            card = ExpandGroupSettingCard(FIF.TILES, T("LED'ler"), T("Canlılık: solgunluğu/grimsiliği giderir"))
            for i, _led in enumerate(dev.leds):
                lc = lc_all.setdefault(str(i), {"parlaklik": 1.0, "canlilik": 0.0})
                card.addGroupWidget(self.mini_slider(T("LED {} parlaklık").format(i + 1), "parlaklik", 0.1, 1.5, 0.01, lc))
                card.addGroupWidget(self.mini_slider(T("LED {} canlılık").format(i + 1), "canlilik", 0.0, 1.0, 0.01, lc))
            lg.addSettingCard(card)
            lay.addWidget(lg)
        lay.addStretch(1)
        return w

    def mini_slider(self, title, key, frm, to, step, target):
        sl = Slider(Qt.Horizontal)
        n = int(round((to - frm) / step))
        sl.setRange(0, n)
        sl.setFixedWidth(240)
        val = BodyLabel("")
        val.setFixedWidth(44)
        default = 0.0 if key == "canlilik" else 1.0
        sl.setValue(int(round((float(target.get(key, default)) - frm) / step)))
        val.setText("{:.2f}".format(frm + sl.value() * step))

        def on(i):
            target[key] = round(frm + i * step, 3)
            val.setText("{:.2f}".format(target[key]))
            self.engine.request()
        sl.valueChanged.connect(on)
        return Row(title, [val, sl])

    # ================================================================== AYARLAR
    def build_settings(self):
        m, T, s = self.m, self.T, self.settings
        pg = Page("ayarlar", T("Ayarlar"), None)
        g = pg.section(T("Uygulama"))
        lang = ComboBox()
        lang.addItems(["Türkçe", "English"])
        lang.setCurrentIndex(0 if m.LANG["v"] == "tr" else 1)
        lang.currentIndexChanged.connect(lambda i: self.switch_lang("tr" if i == 0 else "en"))
        g.addSettingCard(card_with(FIF.LANGUAGE, T("Dil"), T("Değişiklik için program yeniden başlar."), [lang]))
        look = ComboBox()
        look.addItems([T("Windows'a uy"), T("Açık"), T("Koyu")])
        look.setCurrentIndex({"oto": 0, "acik": 1, "koyu": 2}.get(s.get("arayuz_tema", "oto"), 0))

        def on_look(i):
            s["arayuz_tema"] = ("oto", "acik", "koyu")[i]
            self.save()
            setTheme((Theme.AUTO, Theme.LIGHT, Theme.DARK)[i])
        look.currentIndexChanged.connect(on_look)
        g.addSettingCard(card_with(FIF.CONSTRACT, T("Pencere görünümü"), T("Bu pencerenin açık ya da koyu görünmesi"), [look]))

        g = pg.section(T("Hakkında"))
        if not m.PACKAGED:
            ub = PushButton(FIF.UPDATE, T("Güncellemeleri denetle"))
            ub.clicked.connect(lambda: self.check_update(manual=True))
            g.addSettingCard(card_with(FIF.UPDATE, T("Güncellemeler"), T("Sürüm") + " " + m.VERSION, [ub]))
            if m.auto_update_supported():
                def au(v):
                    s["otomatik_guncelle"] = bool(v)
                    self.save()
                g.addSettingCard(card_with(FIF.DOWNLOAD, T("Güncellemeleri otomatik kur"),
                                           T("Yeni sürüm çıkınca arka planda indirilip kurulur; oyun oynarken beklenir."),
                                           [switch(s.get("otomatik_guncelle", True), au, m)]))
        gh = HyperlinkButton("https://github.com/yusufyigitdev/rgb-tema-merkezi", "GitHub")
        g.addSettingCard(card_with(FIF.GITHUB, "RGB Tema Merkezi " + m.VERSION,
                                   "© Yusuf Yiğit · " + T("Açık kaynak, GPL-3.0 lisanslı"), [gh]))
        sup = PushButton(FIF.HEART, T("Destek ol"))
        sup.clicked.connect(self.open_support)
        g.addSettingCard(card_with(FIF.HEART, T("Projeyi destekle"), T("Program ücretsizdir; beğendiysen destek olabilirsin."), [sup]))
        tp = HyperlinkButton("https://github.com/yusufyigitdev/rgb-tema-merkezi/blob/main/UCUNCU_TARAF.md", T("Bileşenler"))
        g.addSettingCard(card_with(FIF.LIBRARY, T("Üçüncü taraf bileşenler"),
                                   "OpenRGB (GPL-2.0), openrgb-python, PySide6 (LGPL-3.0), QFluentWidgets (GPL-3.0)", [tp]))
        gz = HyperlinkButton("https://github.com/yusufyigitdev/rgb-tema-merkezi/blob/main/GIZLILIK.md", T("Gizlilik"))
        g.addSettingCard(card_with(FIF.CERTIFICATE, T("Gizlilik"), T("Program hiçbir kişisel veri toplamaz."), [gz]))
        return pg

    def switch_lang(self, code):
        if code == self.m.LANG["v"]:
            return
        import subprocess
        self.settings["dil"] = code
        self.save()
        try:
            subprocess.Popen(self.m.launch_cmd("--bekle"))
        except Exception as e:
            self.m.log_error("dil: " + repr(e))
            return
        QTimer.singleShot(300, self.close)

    def check_update(self, manual=False):
        m = self.m

        def work():
            if m.auto_update_supported() and self.settings.get("otomatik_guncelle", True):
                try:  # yeni surum varsa sessizce kur; pencere kapanip yeniden acilir
                    v = m.maybe_auto_update(force=manual, relaunch_gui=True)
                except Exception as e:
                    m.log_error("otomatik guncelleme: " + repr(e))
                    v = None
                    if manual:
                        msg = "{}: {}".format(self.T("Güncelleme denetlenemedi"), e)
                        self.bridge.call.emit(lambda: self.toast(msg, error=True))
                        return
                if v:
                    txt = self.T("RGB Tema Merkezi {} kuruluyor. Pencere birkaç saniye içinde kapanıp yeniden açılacak.").format(v)
                    self.bridge.call.emit(lambda: self.toast(txt))
                elif manual:
                    self.bridge.call.emit(lambda: self.toast("En son sürümü kullanıyorsun."))
                return
            try:
                res = m.check_update()
            except Exception as e:
                msg = "{}: {}".format(self.T("Güncelleme denetlenemedi"), e)
                if manual:
                    self.bridge.call.emit(lambda: self.toast(msg, error=True))
                return
            if not res:
                if manual:
                    self.bridge.call.emit(lambda: self.toast("En son sürümü kullanıyorsun."))
                return
            if not manual and self.settings.get("guncelleme_sorulan") == res[0]:
                return

            def ask():
                self.settings["guncelleme_sorulan"] = res[0]
                self.save()
                box = MessageBox(self.T("Yeni sürüm var"),
                                 self.T("RGB Tema Merkezi {} yayınlandı. İndirme sayfasını açayım mı?").format(res[0]), self)
                box.yesButton.setText(self.T("İndir"))
                box.cancelButton.setText(self.T("Sonra"))
                if box.exec():
                    import webbrowser
                    webbrowser.open(res[1])
            self.bridge.call.emit(ask)
        threading.Thread(target=work, name="arayuz-is", daemon=True).start()

    def check_conflicts(self):
        """Isiklarla kavga eden uretici programlari calisiyorsa kalici bir uyari goster."""
        def work():
            names = self.m.find_conflicts(self.settings)
            if names:
                self.bridge.call.emit(lambda: self.show_conflicts(names))
        threading.Thread(target=work, name="arayuz-is", daemon=True).start()

    def show_conflicts(self, names):
        T = self.T
        bar = InfoBar.warning(
            title=T("Işıklarla çakışan program çalışıyor"),
            content=", ".join(names) + " — " + T("bu program ışıkları kendi rengine çeviriyor; renkler arada eski haline dönebilir. Bu programın başka özelliklerini (makro, tuş, DPI) kullanıyorsan kalabilir; kullanmıyorsan kaldırabilirsin."),
            orient=Qt.Vertical, isClosable=True, position=InfoBarPosition.TOP, duration=-1, parent=self)

        def keep():
            with self.engine.lock:
                ign = list(self.settings.get("cakisma_yoksay") or [])
                self.settings["cakisma_yoksay"] = sorted(set(ign) | set(names))
            self.save()
            bar.close()
        k = PushButton(T("Kalsın, bir daha gösterme"))
        k.clicked.connect(keep)
        bar.addWidget(k)
        btn = PushButton(T("Uygulamaları aç"))
        btn.clicked.connect(lambda: os.startfile("ms-settings:appsfeatures"))
        bar.addWidget(btn)

    # ================================================================== durum
    def refresh_all(self):
        m, T, s = self.m, self.T, self.settings
        name = s.get("tema")
        self.hero_name.setText(m.T(m.tr_ad(name)) if name else s["hedef"])
        eff = {"sabit": "Sabit", "nefes": "Nefes", "dongu": "Renk döngüsü", "ekran": "Ekran senkronu"}.get(s.get("efekt", "sabit"), "Sabit")
        lvl = 0 if s.get("isiklar_kapali") else int(round(m.master_scale(s) * 100))
        self.hero_meta.setText("{}: {}   ·   {}: {}".format(T("Efekt"), T(eff), T("Işık"), self.pct(lvl)))
        self.off_btn.setText(T("Işıkları aç") if s.get("isiklar_kapali") else T("Işıkları kapat"))

    def poll(self):
        m, T = self.m, self.T
        try:
            while True:
                kind, data = self.engine.out.get_nowait()
                if kind == "baglanti_yok":
                    self.toast("Işık sunucusuna (OpenRGB) bağlanılamadı. Windows görünümü özellikleri çalışıyor; bağlantı gelince kendim bağlanırım.", error=True)
                elif kind == "kayit":
                    if data:
                        self.toast("Açılış rengi anakarta kaydedildi. Bilgisayar açılırken bu renkte yanacak.")
                    else:
                        self.toast("Bu cihazlar açılış rengini kaydetmeyi desteklemiyor.", error=True)
                elif kind == "koptu":
                    self.toast("Bağlantı koptu, yeniden bağlanıyor…", error=True)
                elif kind == "cihazlar":
                    if [d.name for d in data] != [d.name for d in self.devices]:
                        self.devices = data
                        self.build_device_tabs()
                        self.toast(T("{} cihaz bulundu.").format(len(data)))
                elif kind == "sonuc":
                    for name, out, err in data:
                        lab = self.out_labels.get(name)
                        if lab is not None:
                            lab.setText("R {}  G {}  B {}   {}".format(out[0], out[1], out[2], m.rgb_to_hex(out)))
        except queue.Empty:
            pass
        ok = self.engine.get("connected")
        self.hero_dot.set_ok(ok)
        self.refresh_ekran_durum()
        if ok:
            n = len(self.devices)
            self.hero_conn.setText(T("Işıklar bağlı · {} cihaz").format(n))
        else:
            self.hero_conn.setText(T("Işık sunucusu bekleniyor…"))

    def watch_file(self):
        try:
            mt = os.path.getmtime(self.m.SETTINGS_PATH)
            if mt != self.last_mtime:
                self.last_mtime = mt
                disk = self.m._read_json(self.m.SETTINGS_PATH)
                if bool(disk.get("gece_modu")) != bool(self.settings.get("gece_modu")):
                    with self.engine.lock:
                        self.settings["gece_modu"] = bool(disk.get("gece_modu"))
                    self.engine.request()
                    self.refresh_all()
        except Exception:
            pass

    def autosave(self):
        try:
            self.save()
        except Exception as e:
            self.m.log_error("otomatik kayit: " + repr(e))

    def closeEvent(self, e):
        try:
            self.engine.stop()
        except Exception:
            pass
        try:
            self.save()
        except Exception:
            pass
        super().closeEvent(e)


def run(m, lock_sock):
    """Pencereyi ac. m: ana program modulu; lock_sock: tek kopya kilidi."""
    if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("RGB Tema Merkezi")
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("YusufYigit.RGBTemaMerkezi")
    except Exception:
        pass
    for k, v in EN_EXTRA.items():
        m.EN.setdefault(k, v)
    settings = m.load_settings()
    m.GUI_SETTINGS["obj"] = settings
    look = settings.get("arayuz_tema", "oto")
    setTheme({"acik": Theme.LIGHT, "koyu": Theme.DARK}.get(look, Theme.AUTO))
    app.setWindowIcon(app_icon(settings["hedef"]))
    win = MainWindow(m, settings, lock_sock)
    splash = SplashScreen(app_icon(settings["hedef"]), win)
    splash.setIconSize(QSize(96, 96))
    win.show()
    QTimer.singleShot(700, splash.finish)
    listener = None
    try:
        import darkdetect
        can_listen = not darkdetect.listener.__module__.endswith("_dummy")
    except Exception:
        can_listen = False
    if look == "oto" and can_listen:
        try:  # Windows acik/koyu moda gecince pencere de gecsin
            listener = SystemThemeListener(app)
            listener.start()
        except Exception:
            listener = None
    if "--deneme" in sys.argv:  # derleme testi: pencere acilip kapanabiliyor mu?
        def done():
            with open(os.path.join(m.DATA_DIR, "deneme_ok"), "w", encoding="utf-8") as f:
                f.write("{} {}".format(m.VERSION, len(win.devices)))
            win.close()
        QTimer.singleShot(4000, done)
    else:
        QTimer.singleShot(5000, lambda: win.check_update(manual=False))
        QTimer.singleShot(2500, win.check_conflicts)
    rc = app.exec()
    if listener is not None:
        try:
            listener.terminate()
            listener.deleteLater()
        except Exception:
            pass
    return rc
