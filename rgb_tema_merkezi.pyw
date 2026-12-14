# -*- coding: utf-8 -*-
"""
RGB Tema Merkezi - PC isiklari (OpenRGB) ve Windows gorunumu tek yerde.

Ozellikler
- Tek bir "hedef renk" secersin (ornegin duvar kagidindaki kahve).
- Her cihazin kendi kalibrasyonu vardir (parlaklik, gama, R/G/B kazanci).
  Boylece ayni hedef renk, farkli LED'lerde goze ayni gorunur.
- Kaydirma cubuklari oynatildikca isiklar canli degisir.
- Ayarlar ayni klasordeki rgb_tema_ayarlar.json dosyasina kaydedilir.
- "Windows acilisinda uygula" secenegi: bilgisayar acilinca kayitli renkler
  otomatik uygulanir (pencere acilmadan).

Gereksinimler
- OpenRGB acik olmali (sistem servisi olarak kurulduysa zaten arka planda calisir).
- Python paketi: openrgb-python  (ilk calistirmada otomatik kurulmaya calisilir)

Kullanim
  "RGB Tema Merkezi.pyw"            -> pencereyi acar (masaustu kisayolu)
  pythonw "RGB Tema Merkezi.pyw" --uygula  -> pencere acmadan kayitli renkleri uygular
"""

import json
import os
import subprocess
import sys
import time

VERSION = "2.0.0"
APP_NAME = "RGB Tema Merkezi"
FROZEN = getattr(sys, "frozen", False)  # PyInstaller ile derlenmis exe mi?
# Programin kendi dosyalari (logo, duvar kagitlari, kutuphane)
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__)))
# Programin yanindaki klasor (eski surumlerin ayar dosyalari burada olabilir)
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__))
# Kullaniciya ait ayarlar: %APPDATA%\RGB Tema Merkezi  (Program Files yazilamaz oldugu icin)
DATA_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), APP_NAME)
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except OSError:
    DATA_DIR = APP_DIR
SETTINGS_PATH = os.path.join(DATA_DIR, "rgb_tema_ayarlar.json")
ICON_PATH = os.path.join(BASE_DIR, "rgb_tema_merkezi.ico")
OPENRGB_URL = "https://openrgb.org/releases.html"
HOST = "127.0.0.1"
PORT = 6742


# ----------------------------------------------------------------------------
# openrgb-python yukleme
# ----------------------------------------------------------------------------
def ensure_openrgb_package():
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)  # programla gelen openrgb kutuphanesi
    import importlib
    try:
        importlib.import_module("openrgb")
        return True
    except ImportError:
        pass
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--user", "openrgb-python"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        importlib.import_module("openrgb")
        return True
    except Exception:
        return False


# ----------------------------------------------------------------------------
# Renk matematigi
# ----------------------------------------------------------------------------
def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) != 6:
        raise ValueError("Renk kodu 6 haneli olmali, ornek: 834633")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def calibrate(target_rgb, cal):
    """Hedef rengi (ekranda gorunen sRGB) cihazin LED degerine cevirir.

    1) sRGB -> dogrusal isik (insan gozunun algiladigi parlakliga gore duzeltme)
    2) cihazin kendi gama ayari (LED'in parlaklik egrisine uydurma)
    3) kanal kazanclari (bu LED'in kirmizi/yesil/mavi gucu farkli oldugu icin)
    4) genel parlaklik
    """
    out = []
    gains = (cal["r"], cal["g"], cal["b"])
    gamma = max(0.3, cal["gama"])
    for value, gain in zip(target_rgb, gains):
        lin = srgb_to_linear(value)
        dev = lin ** (1.0 / gamma) if lin > 0 else 0.0
        dev *= gain * cal["parlaklik"]
        out.append(int(round(max(0.0, min(1.0, dev)) * 255)))
    return tuple(out)


# ----------------------------------------------------------------------------
# Ayarlar
# ----------------------------------------------------------------------------
# Baslangic kalibrasyonlari: bu aksamki denemelerden cikan gozlemlere gore.
#  - Razer klavye ve MSI kasa ayni kodda daha acik/pembemsi gorundu -> yesil ve
#    mavi kazanci dusuk, parlaklik dusuk.
#  - Logitech mouse daha dengeli gorundu.
#  - Ekran karti logosu icin genel bir baslangic.
DEFAULT_CAL = {"parlaklik": 0.6, "gama": 1.0, "r": 1.0, "g": 0.55, "b": 0.25}
KNOWN_DEFAULTS = {
    "razer": {"parlaklik": 0.70, "gama": 1.0, "r": 1.0, "g": 0.45, "b": 0.15},
    "msi": {"parlaklik": 0.70, "gama": 1.0, "r": 1.0, "g": 0.45, "b": 0.10},
    "logitech": {"parlaklik": 0.80, "gama": 1.0, "r": 1.0, "g": 0.60, "b": 0.30},
    "asus": {"parlaklik": 0.70, "gama": 1.0, "r": 1.0, "g": 0.50, "b": 0.20},
}

# Tema: ad, LED rengi, Windows vurgu rengi
TEMALAR = [
    ("Buz mavisi",      "#A8E6FF", "#4CC2FF"),
    ("Soguk beyaz",     "#DDE8FF", "#5D7FA3"),
    ("Turkuaz",         "#00C8C8", "#00B7C3"),
    ("Petrol",          "#006D77", "#038387"),
    ("Gok mavisi",      "#2FA8FF", "#0078D4"),
    ("Elektrik mavisi", "#1E50FF", "#0063B1"),
    ("Neon mor",        "#8A2BE2", "#8764B8"),
    ("Lavanta",         "#B4A0FF", "#8E8CD8"),
    ("Nane",            "#3CF0B4", "#00B294"),
    ("Zumrut",          "#00C878", "#00CC6A"),
    ("Sakura",          "#FF4FA3", "#E3008C"),
    ("Sicak beyaz",     "#FFD8A8", "#E8A33D"),
]
PRESETS = [(t[0], t[1]) for t in TEMALAR]
WALL_DIR = os.path.join(BASE_DIR, "temalar")


def wallpaper_path(theme_name):
    return os.path.join(WALL_DIR, theme_name.lower().replace(" ", "_") + ".jpg")


# ----------------------------------------------------------------------------
# Windows gorunumu (vurgu rengi, koyu mod, duvar kagidi)
# ----------------------------------------------------------------------------
K_ACCENT = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent"
K_DWM = r"Software\Microsoft\Windows\DWM"
K_PERS = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
REG_ITEMS = [
    (K_ACCENT, "AccentPalette"), (K_ACCENT, "AccentColorMenu"), (K_ACCENT, "StartColorMenu"),
    (K_DWM, "AccentColor"), (K_DWM, "ColorizationColor"), (K_DWM, "ColorizationAfterglow"),
    (K_DWM, "ColorPrevalence"),
    (K_PERS, "ColorPrevalence"), (K_PERS, "AppsUseLightTheme"), (K_PERS, "SystemUsesLightTheme"),
    (K_PERS, "EnableTransparency"),
    (r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAl"),
    (r"Control Panel\Desktop", "WallpaperStyle"),
    (r"Control Panel\Desktop", "TileWallpaper"),
    (r"Control Panel\Desktop", "WallPaper"),
]
BACKUP_PATH = os.path.join(DATA_DIR, "windows_yedek.json")


def _shade(rgb, f):
    if f >= 0:
        return tuple(int(round(c + (255 - c) * f)) for c in rgb)
    return tuple(int(round(c * (1 + f))) for c in rgb)


def _abgr(rgb):
    r, g, b = rgb
    return 0xFF000000 | (b << 16) | (g << 8) | r


def backup_windows():
    """Ilk tema uygulanmadan once Windows'un mevcut ayarlarini saklar (bir kez)."""
    import base64
    import winreg
    if os.path.exists(BACKUP_PATH):
        return
    data = []
    for path, name in REG_ITEMS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
                val, typ = winreg.QueryValueEx(k, name)
            if isinstance(val, bytes):
                val = {"b64": base64.b64encode(val).decode()}
            data.append([path, name, val, typ])
        except OSError:
            data.append([path, name, None, None])
    with open(BACKUP_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def _broadcast():
    import ctypes
    HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG = 0xFFFF, 0x1A, 0x2
    res = ctypes.c_size_t()
    for area in ("ImmersiveColorSet", "WindowsThemeElement", None):
        ctypes.windll.user32.SendMessageTimeoutW(
            HWND_BROADCAST, WM_SETTINGCHANGE, 0, area, SMTO_ABORTIFHUNG, 3000, ctypes.byref(res))


def set_windows_accent(accent_hex, dark=True, taskbar=True, titlebars=True):
    import winreg
    backup_windows()
    base = hex_to_rgb(accent_hex)
    palette = [_shade(base, f) for f in (0.6, 0.4, 0.2, 0.0, -0.25, -0.45, -0.65)] + [(0x88, 0x88, 0x88)]
    pal_bytes = b"".join(bytes([r, g, b, 0]) for r, g, b in palette)
    hk = winreg.HKEY_CURRENT_USER
    with winreg.CreateKey(hk, K_ACCENT) as k:
        winreg.SetValueEx(k, "AccentPalette", 0, winreg.REG_BINARY, pal_bytes)
        winreg.SetValueEx(k, "AccentColorMenu", 0, winreg.REG_DWORD, _abgr(palette[4]))
        winreg.SetValueEx(k, "StartColorMenu", 0, winreg.REG_DWORD, _abgr(palette[5]))
    argb = 0xC4000000 | (base[0] << 16) | (base[1] << 8) | base[2]
    with winreg.CreateKey(hk, K_DWM) as k:
        winreg.SetValueEx(k, "AccentColor", 0, winreg.REG_DWORD, _abgr(palette[4]))
        winreg.SetValueEx(k, "ColorizationColor", 0, winreg.REG_DWORD, argb)
        winreg.SetValueEx(k, "ColorizationAfterglow", 0, winreg.REG_DWORD, argb)
        winreg.SetValueEx(k, "ColorPrevalence", 0, winreg.REG_DWORD, 1 if titlebars else 0)  # pencere basliklari
    with winreg.CreateKey(hk, K_PERS) as k:
        winreg.SetValueEx(k, "ColorPrevalence", 0, winreg.REG_DWORD, 1 if taskbar else 0)  # Baslat ve gorev cubugu
        if dark:
            winreg.SetValueEx(k, "AppsUseLightTheme", 0, winreg.REG_DWORD, 0)
            winreg.SetValueEx(k, "SystemUsesLightTheme", 0, winreg.REG_DWORD, 0)
    _broadcast()


def set_wallpaper(path):
    import ctypes
    import shutil
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    backup_windows()
    # programla gelen duvar kagitlarini kullanici klasorune kopyala (Store paketinin klasoru korumali)
    if os.path.abspath(path).startswith(os.path.abspath(BASE_DIR)):
        dst_dir = os.path.join(DATA_DIR, "duvar_kagitlari")
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, os.path.basename(path))
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(path):
            shutil.copyfile(path, dst)
        path = dst
    import winreg
    style = next((w for w in WALL_STYLES if w[0] == CUR_STYLE["v"]), WALL_STYLES[0])
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as k:
        winreg.SetValueEx(k, "WallpaperStyle", 0, winreg.REG_SZ, style[1])
        winreg.SetValueEx(k, "TileWallpaper", 0, winreg.REG_SZ, style[2])
    ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 0x03)


def restore_windows():
    import base64
    import ctypes
    import winreg
    if not os.path.exists(BACKUP_PATH):
        return False
    with open(BACKUP_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    wall = None
    for path, name, val, typ in data:
        if name == "WallPaper":
            wall = val
            continue
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
                if val is None:
                    try:
                        winreg.DeleteValue(k, name)
                    except OSError:
                        pass
                else:
                    if isinstance(val, dict):
                        val = base64.b64decode(val["b64"])
                    winreg.SetValueEx(k, name, 0, typ, val)
        except OSError:
            pass
    if wall:
        ctypes.windll.user32.SystemParametersInfoW(20, 0, wall, 0x03)
    _broadcast()
    return True

# ----------------------------------------------------------------------------
# Kisisellestirme Merkezi'nden tasinan Windows ayarlari
# ----------------------------------------------------------------------------
K_ADV = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
CUR_STYLE = {"v": "Doldur"}
K_DESK = r"Control Panel\Desktop"
WALL_STYLES = [  # ad, WallpaperStyle, TileWallpaper
    ("Doldur", "10", "0"), ("Sigdir", "6", "0"), ("Uzat", "2", "0"),
    ("Dose", "0", "1"), ("Ortala", "0", "0"), ("Yay", "22", "0"),
]


def _reg_get(path, name, default=None):
    try:
        import winreg
    except ImportError:
        return default
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return default


def _reg_set_dword(path, name, value):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))


def set_dark_mode(dark):
    backup_windows()
    _reg_set_dword(K_PERS, "AppsUseLightTheme", 0 if dark else 1)
    _reg_set_dword(K_PERS, "SystemUsesLightTheme", 0 if dark else 1)
    _broadcast()


def set_transparency(on):
    _reg_set_dword(K_PERS, "EnableTransparency", 1 if on else 0)
    _broadcast()


def set_taskbar_align(center):
    _reg_set_dword(K_ADV, "TaskbarAl", 1 if center else 0)
    _broadcast()


def set_accent_places(taskbar, titlebars):
    _reg_set_dword(K_PERS, "ColorPrevalence", 1 if taskbar else 0)
    _reg_set_dword(K_DWM, "ColorPrevalence", 1 if titlebars else 0)
    _broadcast()


def set_wall_style(style_name):
    import winreg
    for name, style, tile in WALL_STYLES:
        if name == style_name:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, K_DESK) as k:
                winreg.SetValueEx(k, "WallpaperStyle", 0, winreg.REG_SZ, style)
                winreg.SetValueEx(k, "TileWallpaper", 0, winreg.REG_SZ, tile)
            cur = _reg_get(K_DESK, "WallPaper")
            if cur and os.path.exists(cur):
                import ctypes
                ctypes.windll.user32.SystemParametersInfoW(20, 0, cur, 0x03)
            return


def restart_explorer():
    flags = 0x08000000  # CREATE_NO_WINDOW
    subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], creationflags=flags,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    subprocess.Popen(["explorer.exe"], creationflags=flags)


def _physical_monitors():
    import ctypes
    from ctypes import wintypes

    class PHYSICAL_MONITOR(ctypes.Structure):
        _fields_ = [("hPhysicalMonitor", wintypes.HANDLE),
                    ("szPhysicalMonitorDescription", wintypes.WCHAR * 128)]

    user32, dxva2 = ctypes.windll.user32, ctypes.windll.dxva2
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                              ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    hmons = []
    cb = proc(lambda h, hdc, rc, lp: hmons.append(h) or True)
    user32.EnumDisplayMonitors(None, None, cb, 0)
    result = []
    for hm in hmons:
        n = wintypes.DWORD()
        if not dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR(hm, ctypes.byref(n)) or not n.value:
            continue
        arr = (PHYSICAL_MONITOR * n.value)()
        if dxva2.GetPhysicalMonitorsFromHMONITOR(hm, n, arr):
            result.append((n, arr))
    return result


def get_brightness():
    import ctypes
    from ctypes import wintypes
    dxva2 = ctypes.windll.dxva2
    val = None
    for n, arr in _physical_monitors():
        for pm in arr:
            lo, cur, hi = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
            if val is None and dxva2.GetMonitorBrightness(pm.hPhysicalMonitor, ctypes.byref(lo),
                                                          ctypes.byref(cur), ctypes.byref(hi)):
                val = cur.value
        dxva2.DestroyPhysicalMonitors(n, arr)
    return val


def set_brightness_checked(pct):
    if not set_brightness(pct):
        raise RuntimeError("Monitor yanit vermedi (monitor menusunde DDC/CI acik olmali)")


def set_brightness(pct):
    import ctypes
    dxva2 = ctypes.windll.dxva2
    ok = 0
    for n, arr in _physical_monitors():
        for pm in arr:
            if dxva2.SetMonitorBrightness(pm.hPhysicalMonitor, int(pct)):
                ok += 1
        dxva2.DestroyPhysicalMonitors(n, arr)
    return ok


# ----------------------------------------------------------------------------
# Otomatik acik/koyu tema (Windows Gorev Zamanlayicisi ile; program kapali olsa da calisir)
# ----------------------------------------------------------------------------
ILLER = {
    "Adana": (37.00, 35.32), "Adıyaman": (37.76, 38.28), "Afyonkarahisar": (38.76, 30.54),
    "Ağrı": (39.72, 43.05), "Aksaray": (38.37, 34.03), "Amasya": (40.65, 35.83), "Ankara": (39.93, 32.86),
    "Antalya": (36.89, 30.71), "Ardahan": (41.11, 42.70), "Artvin": (41.18, 41.82), "Aydın": (37.84, 27.84),
    "Balıkesir": (39.65, 27.88), "Bartın": (41.64, 32.34), "Batman": (37.88, 41.13), "Bayburt": (40.26, 40.23),
    "Bilecik": (40.14, 29.98), "Bingöl": (38.88, 40.50), "Bitlis": (38.40, 42.11), "Bolu": (40.74, 31.61),
    "Burdur": (37.72, 30.29), "Bursa": (40.19, 29.06), "Çanakkale": (40.15, 26.41), "Çankırı": (40.60, 33.62),
    "Çorum": (40.55, 34.95), "Denizli": (37.78, 29.09), "Diyarbakır": (37.91, 40.24), "Düzce": (40.84, 31.16),
    "Edirne": (41.68, 26.56), "Elazığ": (38.68, 39.22), "Erzincan": (39.75, 39.49), "Erzurum": (39.90, 41.27),
    "Eskişehir": (39.78, 30.52), "Gaziantep": (37.07, 37.38), "Giresun": (40.91, 38.39),
    "Gümüşhane": (40.46, 39.48), "Hakkari": (37.58, 43.74), "Hatay": (36.20, 36.16), "Iğdır": (39.92, 44.05),
    "Isparta": (37.76, 30.55), "İstanbul": (41.01, 28.98), "İzmir": (38.42, 27.14),
    "Kahramanmaraş": (37.58, 36.94), "Karabük": (41.20, 32.62), "Karaman": (37.18, 33.22), "Kars": (40.60, 43.10),
    "Kastamonu": (41.38, 33.78), "Kayseri": (38.72, 35.49), "Kilis": (36.72, 37.12), "Kırıkkale": (39.85, 33.51),
    "Kırklareli": (41.74, 27.22), "Kırşehir": (39.15, 34.17), "Kocaeli": (40.77, 29.92), "Konya": (37.87, 32.48),
    "Kütahya": (39.42, 29.98), "Malatya": (38.35, 38.31), "Manisa": (38.61, 27.43), "Mardin": (37.31, 40.74),
    "Mersin": (36.80, 34.64), "Muğla": (37.22, 28.36), "Muş": (38.75, 41.50), "Nevşehir": (38.62, 34.71),
    "Niğde": (37.97, 34.68), "Ordu": (40.98, 37.88), "Osmaniye": (37.07, 36.25), "Rize": (41.03, 40.52),
    "Sakarya": (40.78, 30.40), "Samsun": (41.29, 36.33), "Siirt": (37.93, 41.94), "Sinop": (42.03, 35.15),
    "Sivas": (39.75, 37.02), "Şanlıurfa": (37.17, 38.79), "Şırnak": (37.52, 42.46), "Tekirdağ": (40.98, 27.51),
    "Tokat": (40.31, 36.55), "Trabzon": (41.00, 39.72), "Tunceli": (39.11, 39.55), "Uşak": (38.68, 29.41),
    "Van": (38.50, 43.38), "Yalova": (40.65, 29.27), "Yozgat": (39.82, 34.81), "Zonguldak": (41.45, 31.79),
}


def local_utc_offset():
    t = time.localtime()
    off = getattr(t, "tm_gmtoff", None)
    if off is None:
        off = -(time.altzone if t.tm_isdst else time.timezone)
    return off / 3600.0


def user_location(settings=None):
    """(ad, enlem, boylam) - ayarlardaki sehir, yoksa Istanbul."""
    s = settings or {}
    k = s.get("konum") or {}
    if k.get("ad") in ILLER:
        lat, lon = ILLER[k["ad"]]
        return k["ad"], lat, lon
    if "lat" in k and "lon" in k:
        return k.get("ad", "Özel konum"), float(k["lat"]), float(k["lon"])
    return "İstanbul", ILLER["İstanbul"][0], ILLER["İstanbul"][1]


def sun_times(day=None, lat=None, lon=None, tz=None, settings=None):
    """Gun dogumu / batimi (yerel saat, 'SS:DD')."""
    import datetime
    import math
    if lat is None or lon is None:
        _, lat, lon = user_location(settings if settings is not None else load_settings())
    if tz is None:
        tz = local_utc_offset()
    day = day or datetime.date.today()
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g))
    la = math.radians(lat)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(decl))
                                - math.tan(la) * math.tan(decl)))

    def fmt(minutes):
        minutes = int(round(minutes)) % 1440
        return "{:02d}:{:02d}".format(minutes // 60, minutes % 60)
    rise = 720 - 4 * (lon + ha) - eqt + tz * 60
    sett = 720 - 4 * (lon - ha) - eqt + tz * 60
    return fmt(rise), fmt(sett)


def _pythonw():
    pyw = sys.executable
    if pyw.lower().endswith("python.exe"):
        cand = pyw[:-10] + "pythonw.exe"
        if os.path.exists(cand):
            pyw = cand
    return pyw


def is_packaged():
    """Microsoft Store (MSIX) paketi icinden mi calisiyoruz?"""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        n = ctypes.c_uint32(0)
        rc = ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(n), None)
        return rc != 15700  # APPMODEL_ERROR_NO_PACKAGE
    except Exception:
        return False


PACKAGED = is_packaged()
STORE_ALIAS = "rgbtemamerkezi.exe"


def launch_cmd(*args):
    """Programi yeniden baslatan komut satiri (exe ya da pythonw + betik)."""
    if PACKAGED:  # Store paketindeki exe dogrudan yoldan acilamaz; uygulama takma adi kullanilir
        parts = [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps", STORE_ALIAS)]
    elif FROZEN:
        parts = [sys.executable]
    else:
        parts = [_pythonw(), os.path.abspath(__file__)]
    return " ".join('"{}"'.format(p) for p in parts) + ("" if not args else " " + " ".join(args))


def set_auto_theme(enabled, light_at="07:30", dark_at="17:30"):
    flags = 0x08000000
    for tn in ("RGBTema_Acik", "RGBTema_Koyu"):
        subprocess.run(["schtasks", "/delete", "/tn", tn, "/f"], creationflags=flags,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not enabled:
        return
    for tn, at, arg in (("RGBTema_Acik", light_at, "--acik"), ("RGBTema_Koyu", dark_at, "--koyu")):
        cmd = launch_cmd(arg)
        r = subprocess.run(["schtasks", "/create", "/tn", tn, "/sc", "daily", "/st", at,
                            "/tr", cmd, "/f"], creationflags=flags,
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout or "schtasks hatasi").strip())


WAKE_TASK = "RGBTema_Uyanis"
# Uyku/hazirda bekletmeden donus olaylari: Power-Troubleshooter 1, Kernel-Power 107 ve 507
WAKE_QUERY = ("*[System[(Provider[@Name='Microsoft-Windows-Power-Troubleshooter'] and EventID=1)"
              " or (Provider[@Name='Microsoft-Windows-Kernel-Power'] and (EventID=107 or EventID=507))]]")


def set_wake_task(enabled):
    """Bilgisayar uykudan uyaninca isiklari yeniden uygula. Uykuda USB gucu kesilen
    cihazlar (fanlar, mouse) kendi hafizalarindaki eski renge doner; baslangic kaydi ise
    uyanista calismaz."""
    flags = 0x08000000
    subprocess.run(["schtasks", "/delete", "/tn", WAKE_TASK, "/f"], creationflags=flags,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not enabled:
        return
    r = subprocess.run(["schtasks", "/create", "/tn", WAKE_TASK, "/sc", "onevent", "/ec", "System",
                        "/mo", WAKE_QUERY, "/tr", launch_cmd("--uyanis"), "/f"],
                       creationflags=flags, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or "schtasks hatasi").strip())


def wake_task_exists():
    r = subprocess.run(["schtasks", "/query", "/tn", WAKE_TASK, "/xml"], creationflags=0x08000000,
                       capture_output=True, text=True)
    return r.returncode == 0 and launch_cmd("--uyanis").split('"')[1].lower() in r.stdout.lower()


def ensure_wake_task():
    if sys.platform != "win32":
        return
    want = startup_enabled()
    if want and not wake_task_exists():
        set_wake_task(True)
    elif not want:
        set_wake_task(False)


def fullscreen_app_running():
    """Oyun veya tam ekran uygulama acik mi? (o sirada tema degistirme)"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd or hwnd in (user32.GetDesktopWindow(), user32.GetShellWindow()):
        return False
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
        return False
    rc = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rc))
    return (rc.right - rc.left) >= user32.GetSystemMetrics(0) and \
           (rc.bottom - rc.top) >= user32.GetSystemMetrics(1)


def run_scheduled_theme(dark, manual=False, wait_game=True):
    """Acik/koyu gecisi: Windows modu + o moda ait duvar kagidi, parlaklik, imlec, vurgu rengi,
    dokunmatik klavye, .theme dosyasi, gri tonlama ve kullanicinin betigi."""
    if not manual and postponed(load_settings()):
        return  # kullanici ertelemis
    if wait_game:  # tam ekran oyun varken en fazla 2 saat bekle, sonra uygula
        for _ in range(240):
            try:
                if not fullscreen_app_running():
                    break
            except Exception:
                break
            time.sleep(30)
    s = load_settings()
    key = "koyu" if dark else "acik"
    theme_file = s.get("tema_dosyasi_" + key)
    if theme_file and os.path.exists(theme_file):
        try:
            apply_theme_file(theme_file)
        except Exception as e:
            log_error(".theme: " + repr(e))
    set_dark_mode(dark)
    s["gece_modu"] = bool(dark)
    s["son_mod"] = "koyu" if dark else "acik"  # kendi uyguladigimiz mod (elle degisikligi anlamak icin)
    save_settings(s)
    if s.get("gece_kis"):
        try:
            client = connect(retries=5, wait=3.0)
            apply_all(client, s)
            client.disconnect()
        except Exception as e:
            log_error("gece kismasi: " + repr(e))
    name = s.get("duvar_" + key)
    if name and os.path.exists(name):
        CUR_STYLE["v"] = s.get("yerlesim", "Doldur")
        set_wallpaper(name)
    br = s.get("parlaklik_" + key)
    if br is not None:
        try:
            set_brightness(int(br))
        except Exception:
            pass
    for part in ("imlec", "vurgu", "klavye"):
        snap = (s.get("yakala_" + key) or {}).get(part)
        if snap:
            try:
                restore_snapshot(snap)
                if part == "imlec":
                    import ctypes
                    ctypes.windll.user32.SystemParametersInfoW(0x57, 0, None, 0)  # SPI_SETCURSORS
            except Exception as e:
                log_error("{} geri yukleme: {}".format(part, repr(e)))
    if any((s.get("yakala_" + key) or {}).get(p_) for p_ in ("vurgu", "klavye")):
        _broadcast()
    if s.get("gri_koyu"):
        try:
            set_grayscale(bool(dark))
        except Exception as e:
            log_error("gri tonlama: " + repr(e))
    script = s.get("betik_" + key)
    if script:
        try:
            run_user_script(script)
        except Exception as e:
            log_error("betik: " + repr(e))


# ----------------------------------------------------------------------------
# Auto Dark Mode'dan esinlenen ek ozellikler: erteleme, kisayol, pil, imlec, vurgu,
# dokunmatik klavye, .theme dosyasi, gri tonlama, betik
# ----------------------------------------------------------------------------
SNAP_KEYS = {
    "imlec": [r"Control Panel\Cursors"],
    "vurgu": [K_ACCENT, K_DWM, K_PERS],
    "klavye": [r"Software\Microsoft\TabletTip\1.7"],
}
SNAP_NAMES = {  # vurgu: sadece renkle ilgili degerler (acik/koyu mod degerlerine dokunma)
    "vurgu": {"AccentPalette", "AccentColorMenu", "StartColorMenu", "AccentColor", "ColorizationColor",
              "ColorizationAfterglow", "ColorPrevalence"},
}


def take_snapshot(part):
    """Windows'taki su anki imleci / vurgu rengini / dokunmatik klavye temasini kaydet."""
    import winreg
    out = {}
    for path in SNAP_KEYS[part]:
        vals = {}
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
                i = 0
                while True:
                    try:
                        name, val, typ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    i += 1
                    if part in SNAP_NAMES and name not in SNAP_NAMES[part]:
                        continue
                    if typ == winreg.REG_BINARY:
                        val = {"hex": bytes(val).hex()}
                    elif typ not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ, winreg.REG_DWORD, winreg.REG_QWORD):
                        continue
                    vals[name] = [typ, val]
        except OSError:
            continue
        out[path] = vals
    return out


def restore_snapshot(snap):
    import winreg
    for path, vals in snap.items():
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
            for name, (typ, val) in vals.items():
                if isinstance(val, dict) and "hex" in val:
                    val = bytes.fromhex(val["hex"])
                winreg.SetValueEx(k, name, 0, typ, val)


def apply_theme_file(path):
    """Windows .theme dosyasini uygula (etkinlestirilmemis Windows'ta da calisir); acilan Ayarlar
    penceresini kapat."""
    os.startfile(path)
    time.sleep(4)
    subprocess.run(["taskkill", "/im", "SystemSettings.exe", "/f"], capture_output=True,
                   creationflags=0x08000000)


def set_grayscale(on):
    """Windows'un gri tonlama renk filtresi. Windows ayari ancak Win+Ctrl+C kisayoluyla aninda
    uyguladigi icin filtre ayarlanip kisayol gonderilir."""
    import ctypes
    import winreg
    key = r"Software\Microsoft\ColorFiltering"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k:
        winreg.SetValueEx(k, "FilterType", 0, winreg.REG_DWORD, 0)  # 0 = gri tonlama
        winreg.SetValueEx(k, "HotkeyEnabled", 0, winreg.REG_DWORD, 1)
    if bool(_reg_get(key, "Active", 0)) == bool(on):
        return
    ke = ctypes.windll.user32.keybd_event
    VK_LWIN, VK_CTRL, VK_C, UP = 0x5B, 0x11, 0x43, 0x2
    for vk in (VK_LWIN, VK_CTRL, VK_C):
        ke(vk, 0, 0, 0)
    for vk in (VK_C, VK_CTRL, VK_LWIN):
        ke(vk, 0, UP, 0)


def run_user_script(path):
    """Gecis olunca kullanicinin sectigi betigi/programi penceresiz calistir."""
    flags = 0x08000000
    ext = os.path.splitext(path)[1].lower()
    if ext == ".ps1":
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                          "-File", path], creationflags=flags)
    elif ext in (".bat", ".cmd"):
        subprocess.Popen(["cmd", "/c", path], creationflags=flags)
    else:
        os.startfile(path)


def on_battery():
    import ctypes

    class SPS(ctypes.Structure):
        _fields_ = [("ac", ctypes.c_byte), ("flag", ctypes.c_byte), ("pct", ctypes.c_byte),
                    ("saver", ctypes.c_byte), ("life", ctypes.c_ulong), ("full", ctypes.c_ulong)]
    st = SPS()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
        return False
    no_battery = st.flag & 128 or st.flag == -1
    return st.ac == 0 and not no_battery


def switch_times(settings):
    return (sun_times(settings=settings) if settings.get("oto_gunes", True)
            else (settings.get("oto_acik", "07:30"), settings.get("oto_koyu", "17:30")))


def next_switch_epoch(settings, now=None):
    """Bir sonraki otomatik gecisin zamani (epoch saniye)."""
    import datetime
    now = now or datetime.datetime.now()
    best = None
    for add in (0, 1, 2):
        day = (now + datetime.timedelta(days=add)).date()
        for t in switch_times(settings):
            hh, mm = (int(x) for x in t.split(":"))
            cand = datetime.datetime.combine(day, datetime.time(hh, mm))
            if cand > now and (best is None or cand < best):
                best = cand
    return best.timestamp() if best else time.time() + 12 * 3600


def postponed(settings):
    return float(settings.get("ertele_bitis", 0) or 0) > time.time()


def postpone(settings, until=None):
    """Otomatik gecisi ertele. until verilmezse bir sonraki gecise kadar (o gecis yapilir)."""
    settings["ertele_bitis"] = until if until else next_switch_epoch(settings) - 30
    save_settings(settings)


def expected_dark(settings):
    """Su an hangi mod olmali? Otomatik yonetim yoksa ya da ertelendiyse None."""
    import datetime
    if postponed(settings):
        return None
    want = None
    if settings.get("oto_tema"):
        la, da = switch_times(settings)
        now = datetime.datetime.now().strftime("%H:%M")
        want = not (la <= now < da)
    if settings.get("pil_koyu"):
        try:
            if on_battery():
                want = True
        except Exception:
            pass
    return want


def manual_switch(dark):
    """Elle (pencereden ya da kisayolla) gecis: tum gecis ayarlari uygulanir, otomatik gecis
    bir sonraki gecis saatine kadar beklenir (Auto Dark Mode da boyle davranir)."""
    s = load_settings()
    if s.get("oto_tema") or s.get("pil_koyu"):
        postpone(s)
    run_scheduled_theme(dark, manual=True, wait_game=False)


def auto_tick(wait_game=False):
    """Olmasi gereken modu uygula. Kullanici modu Windows ayarlarindan elle degistirdiyse onu
    bir sonraki gecise kadar rahat birak."""
    if sys.platform != "win32":
        return
    s = load_settings()
    want = expected_dark(s)
    if want is None:
        return
    cur_dark = not bool(_reg_get(K_PERS, "AppsUseLightTheme", 1))
    if cur_dark == want:
        return
    last = s.get("son_mod")
    if last is not None and (last == "koyu") != cur_dark:
        s["son_mod"] = None  # erteleme bitince olmasi gereken mod uygulansin
        postpone(s)  # bizim uyguladigimizdan farkli: kullanici elle degistirmis
        return
    try:
        if fullscreen_app_running():
            if not wait_game:
                return  # oyun aciksa sonraki turda dene
    except Exception:
        pass
    run_scheduled_theme(want, manual=True, wait_game=wait_game)


HOTKEYS = ((1, 0x44, "tema"), (2, 0x45, "ertele"))  # Ctrl+Alt+D, Ctrl+Alt+E


def hotkey_loop():
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    MOD = 0x0001 | 0x0002 | 0x4000  # Alt + Ctrl + tekrarlama yok
    names = {}
    for hid, vk, name in HOTKEYS:
        if user32.RegisterHotKey(None, hid, MOD, vk):
            names[hid] = name
        else:
            log_error("kisayol kaydedilemedi (baska program kullaniyor olabilir): " + name)
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message != 0x0312:  # WM_HOTKEY
            continue
        try:
            name = names.get(msg.wParam)
            if name == "tema":
                manual_switch(bool(_reg_get(K_PERS, "AppsUseLightTheme", 1)))
            elif name == "ertele":
                s = load_settings()
                if postponed(s):
                    s["ertele_bitis"] = 0
                    save_settings(s)
                    auto_tick()
                else:
                    postpone(s)
        except Exception as e:
            log_error("kisayol: " + repr(e))


def _quiet(fn):
    try:
        fn()
    except Exception as e:
        log_error("{}: {}".format(getattr(fn, "__name__", "?"), repr(e)))


def resident_running():
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 56745), timeout=0.5):
            return True
    except OSError:
        return False


def start_resident():
    if sys.platform == "win32" and load_settings().get("arkaplan", True) and not resident_running():
        subprocess.Popen(launch_cmd("--arkaplan"), creationflags=0x08000000 | 0x00000008)


RELEASES_API = "https://api.github.com/repos/yusufyigitdev/rgb-tema-merkezi/releases/latest"


RELEASE_DL_PREFIX = "https://github.com/yusufyigitdev/rgb-tema-merkezi/releases/download/"


def _version_tuple(v):
    import re
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def latest_release():
    """GitHub'daki son surum: {"surum", "sayfa", "kurulum"} (kurulum dosyasinin adresi ya da None)."""
    import json as _json
    import urllib.request
    req = urllib.request.Request(RELEASES_API, headers={"User-Agent": APP_NAME, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=8) as r:
        data = _json.loads(r.read().decode("utf-8"))
    setup = None
    for a in data.get("assets") or []:
        url = str(a.get("browser_download_url") or "")
        if str(a.get("name", "")).endswith("-kurulum.exe") and url.startswith(RELEASE_DL_PREFIX):
            setup = url
    return {"surum": str(data.get("tag_name", "")).lstrip("vV"),
            "sayfa": data.get("html_url") or "https://github.com/yusufyigitdev/rgb-tema-merkezi/releases/latest",
            "kurulum": setup}


def check_update():
    """GitHub'da daha yeni surum varsa (surum, sayfa adresi) doner. Store surumunu Store gunceller."""
    info = latest_release()
    if info["surum"] and _version_tuple(info["surum"]) > _version_tuple(VERSION):
        return info["surum"], info["sayfa"]
    return None


# ----------------------------------------------------------------------------
# Otomatik guncelleme: kurulumla gelen surumde yeni surum cikinca kurulum dosyasi arka planda
# indirilir ve sessizce calistirilir. Kurulum programi kapatir, gunceller, arka plan yardimcisini
# (ve pencere acikti ise pencereyi) yeniden baslatir. Store surumunu Store, tasinabilir surumu
# kullanici gunceller.
# ----------------------------------------------------------------------------
def auto_update_supported():
    return (sys.platform == "win32" and FROZEN and not PACKAGED
            and os.path.isfile(os.path.join(APP_DIR, "unins000.exe")))


def download_setup(url, version):
    import urllib.request
    if not url.startswith(RELEASE_DL_PREFIX):
        raise ValueError("beklenmeyen indirme adresi: " + url)
    folder = os.path.join(DATA_DIR, "guncelleme")
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):  # eski indirmeler
        try:
            os.remove(os.path.join(folder, f))
        except OSError:
            pass
    dest = os.path.join(folder, "RGB-Tema-Merkezi-{}-kurulum.exe".format(version))
    req = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest + ".part", "wb") as f:
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
    with open(dest + ".part", "rb") as f:
        head = f.read(2)
    if head != b"MZ" or os.path.getsize(dest + ".part") < 1_000_000:
        raise ValueError("indirilen kurulum dosyasi gecersiz")
    os.replace(dest + ".part", dest)
    return dest


def setup_args(setup, relaunch_gui):
    """Sessiz guncelleme komutu. Surucu (PawnIO) adimi atlanir: o bir kez kurulur ve her
    guncellemede Windows onayi istemesin."""
    args = [setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/MERGETASKS=!surucu"]
    if relaunch_gui:
        args.append("/GUIAC=1")
    return args


def install_update(info, relaunch_gui):
    setup = download_setup(info["kurulum"], info["surum"])
    log_error("otomatik guncelleme: {} -> {} kuruluyor".format(VERSION, info["surum"]))
    # Kurulum programi bizi kapatacak: ondan bagimsiz baslat
    subprocess.Popen(setup_args(setup, relaunch_gui), close_fds=True,
                     creationflags=0x00000008 | 0x00000200)  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP


def maybe_auto_update(force=False, relaunch_gui=None):
    """Yeni surum varsa kur. Ayni surumu 12 saatte bir kereden fazla denemez; tam ekran bir uygulama
    (oyun, film) aciksa kurmaz, sonraki denemeye birakir."""
    st = load_settings()
    if not auto_update_supported() or not st.get("otomatik_guncelle", True):
        return None
    info = latest_release()
    if not info["kurulum"] or _version_tuple(info["surum"]) <= _version_tuple(VERSION):
        return None
    tried = st.get("guncelleme_denendi") or {}
    if not force and tried.get("surum") == info["surum"] and time.time() - float(tried.get("t", 0)) < 12 * 3600:
        return None
    if not force and fullscreen_app_running():
        return None  # oyun ya da film acik: sonra
    st["guncelleme_denendi"] = {"surum": info["surum"], "t": time.time()}
    save_settings(st)
    install_update(info, gui_running() if relaunch_gui is None else relaunch_gui)
    return info["surum"]


def resident_lock():
    return _lock_port(56745)


def run_resident():
    """Arka planda kalan hafif yardimci: kisayollar, erteleme bitisi, pil durumu ve kacirilan
    gecisler. Pencere yoktur; ayarlardan kapatilabilir."""
    if sys.platform != "win32" or not load_settings().get("arkaplan", True):
        return
    lock = resident_lock()
    if lock is None:
        return  # zaten calisiyor
    import threading
    hk = load_settings().get("kisayollar", True)
    if hk:
        threading.Thread(target=hotkey_loop, name="kisayollar", daemon=True).start()
    if load_settings().get("uyumlu_mod", True):
        start_bridges()
        threading.Thread(target=bridges_hold_loop, name="kopru-tutma", daemon=True).start()
    threading.Thread(target=live_loop, args=(threading.Event(),), name="canli-dongu", daemon=True).start()
    next_update = time.time() + 120  # acilistan 2 dk sonra, sonra 6 saatte bir
    while True:
        try:
            st = load_settings()
            if not st.get("arkaplan", True) or st.get("kisayollar", True) != hk:
                return  # kapatildi ya da kisayol ayari degisti (pencere yeniden baslatir)
            auto_tick()
        except Exception as e:
            log_error("arka plan: " + repr(e))
        if time.time() >= next_update:
            next_update = time.time() + 6 * 3600
            try:
                maybe_auto_update()
            except Exception as e:
                next_update = time.time() + 1800
                log_error("otomatik guncelleme: " + repr(e))
        time.sleep(30)


def catch_up_theme(settings):
    """Bilgisayar gecis saatinde uykudaysa ya da kapaliysa Windows o gorevi kacirir.
    Acilista ve uyanista olmasi gereken modu uygula."""
    auto_tick()


GUI_MUTEX = "Local\\RGBTemaMerkezi_Pencere"
_gui_mutex = []  # pencere surecinin mutex tutamaci: surec boyunca acik kalir


_k32_cache = []


def _kernel32():
    """Windows'ta kernel32 (testlerde degistirilir), degilse None."""
    if sys.platform != "win32":
        return None
    if _k32_cache:
        return _k32_cache[0]
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateMutexW.restype = ctypes.c_void_p
    k.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    k.OpenMutexW.restype = ctypes.c_void_p
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    _k32_cache.append(k)
    return k


def mark_gui_running():
    """Pencere sureci acilista cagirir: adli mutex pencere varligini aninda gosterir."""
    try:
        k = _kernel32()
        if k is not None and not _gui_mutex:
            h = k.CreateMutexW(None, False, GUI_MUTEX)
            if h:
                _gui_mutex.append(h)  # kapatilmaz: surec bitince Windows birakir
    except Exception as e:
        log_error("pencere isareti: " + repr(e))


def gui_running():
    """Pencere acik mi? Windows'ta adli mutex (aninda). Eskiden TCP baglantisiydi: Windows'ta
    kapali loopback portuna baglanti zaman asimina kadar bekliyordu (0.5 sn) ve arka plan canli
    dongusu 1.8 fps'e dusuyordu. Windows disinda kisa zaman asimli TCP yoklamasi kalir."""
    k = None
    try:
        k = _kernel32()
    except Exception:
        k = None
    if k is not None:
        h = k.OpenMutexW(0x00100000, False, GUI_MUTEX)  # SYNCHRONIZE
        if h:
            k.CloseHandle(h)
            return True
        import ctypes
        return getattr(ctypes, "get_last_error", lambda: 0)() == 5  # erisim engeli: mutex var
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 56743), timeout=0.05):
            return True
    except OSError:
        return False


def _lock_port(port):
    """Tek kopya kilidi: portu ac ve gelen yoklamalari hemen kabul edip kapat. (Kabul edilmeyen
    yoklamalar kuyrukta birikiyor, bir sure sonra 'calismiyor' gibi gorunuyordu.)"""
    import socket
    import threading
    sk = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sk.bind(("127.0.0.1", port))
        sk.listen(8)
    except OSError:
        sk.close()
        return None

    def serve():
        while True:
            try:
                c, _ = sk.accept()
                c.close()
            except OSError:
                return
    threading.Thread(target=serve, name="kilit-kabul", daemon=True).start()
    return sk


def single_instance():
    """Ayni anda iki pencere acilip isiklari birbirine karistirmasin."""
    return _lock_port(56743)



# Kahve disindaki renkler icin baslangic: LED'lerin dogal beyaz dengesine yakin
NEUTRAL_CAL = {"parlaklik": 0.8, "gama": 1.0, "r": 1.0, "g": 0.75, "b": 0.65}


def neutral_cal_from(base):
    """Bir cihazin kahve ayarindan, diger renkler icin tarafsiz bir baslangic uretir.
    Bolge/LED parlaklik farklari korunur (fiziksel farklar), renk duzeltmeleri sifirlanir."""
    import copy
    cal = dict(NEUTRAL_CAL)
    if "ledler" in base:
        cal["ledler"] = {k: {"parlaklik": v.get("parlaklik", 1.0), "canlilik": 0.0}
                         for k, v in base["ledler"].items()}
    if "bolgeler" in base:
        cal["bolgeler"] = {}
        for k, v in base["bolgeler"].items():
            cal["bolgeler"][k] = {"parlaklik": 0.85 if k == "JRAINBOW1" else 1.0,
                                  "r": 1.0, "g": 1.0, "b": 1.0}
    return copy.deepcopy(cal)


def switch_profile(settings, new_hex):
    """Her hedef renk kendi kalibrasyonunu saklar."""
    prof = settings.setdefault("profiller", {})
    prof[settings["hedef"]] = settings["cihazlar"]
    if new_hex not in prof:
        base = settings["cihazlar"]
        prof[new_hex] = {name: neutral_cal_from(c) for name, c in base.items()}
    settings["hedef"] = new_hex
    settings["cihazlar"] = prof[new_hex]


def default_cal_for(name):
    """Yeni bir cihaz icin baslangic: cogu RGB LED'inde mavi ve yesil kirmizidan guclu
    oldugu icin hafif dengelenmis bir beyaz. Kullanici Cihaz ayari sayfasindan ince ayar yapar."""
    return dict(NEUTRAL_CAL)


SETTINGS_BACKUP = SETTINGS_PATH[:-5] + ".yedek.json"
# Arka plan parcalarinin (yardimci, zamanlanmis gorev) yazdigi anahtarlar: pencerenin bellekteki
# eski kopyasi bunlari ezmesin.
BG_KEYS = ("son_mod", "ertele_bitis", "gece_modu", "guncelleme_denendi")
GUI_SETTINGS = {"obj": None}


class _SettingsLock:
    """Pencere, arka plan yardimcisi ve gorevler ayni dosyaya ayni anda yazmasin (surecler arasi kilit)."""

    def __enter__(self):
        self.f = open(SETTINGS_PATH + ".lock", "a+")
        try:
            if os.name == "nt":
                import msvcrt
                for _ in range(50):
                    try:
                        self.f.seek(0)
                        msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                        self.locked = True
                        break
                    except OSError:
                        time.sleep(0.1)
                else:
                    self.locked = False
            else:
                import fcntl
                fcntl.flock(self.f.fileno(), fcntl.LOCK_EX)
                self.locked = True
        except Exception:
            self.locked = False
        return self

    def __exit__(self, *a):
        try:
            if self.locked:
                if os.name == "nt":
                    import msvcrt
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_UN)
        finally:
            self.f.close()


def _read_json(path):
    for i in range(20):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            break
        except PermissionError:  # o an yerine yenisi konuyor
            if i == 19:
                raise
            time.sleep(0.05)
    if not isinstance(data, dict):
        raise ValueError("ayar dosyasi sozluk degil")
    return data


def _normalize_settings(data):
    data.setdefault("hedef", "#A8E6FF")
    data.setdefault("cihazlar", {})
    prof = data.setdefault("profiller", {})
    if not prof and data["cihazlar"] and data["hedef"] == "#834633":  # en eski surum
        import copy
        prof[data["hedef"]] = data["cihazlar"]
        # Kahve ve sicak beyaz bugune kadarki (kahve icin yapilmis) ayarla baslasin
        prof.setdefault("#834633", copy.deepcopy(data["cihazlar"]))
        prof.setdefault("#FFD8A8", copy.deepcopy(data["cihazlar"]))
    data["cihazlar"] = prof.setdefault(data["hedef"], data["cihazlar"])
    return data


def load_settings():
    if os.path.exists(SETTINGS_PATH):
        try:
            return _normalize_settings(_read_json(SETTINGS_PATH))
        except Exception as e:
            # Dosya bozuk: yedekten kurtar; bozuk dosyayi ezmeden kenara al
            log_error("ayar dosyasi okunamadi: " + repr(e))
            try:
                data = _normalize_settings(_read_json(SETTINGS_BACKUP))
                try:
                    os.replace(SETTINGS_PATH, SETTINGS_PATH + ".bozuk-" + time.strftime("%Y%m%d-%H%M%S"))
                except OSError:
                    pass
                save_settings(data)
                log_error("ayarlar yedekten kurtarildi")
                return data
            except Exception as e2:
                log_error("ayar yedegi de okunamadi: " + repr(e2))
    return {"hedef": "#A8E6FF", "tema": "Buz mavisi", "cihazlar": {}, "profiller": {}}


def save_settings(data):
    """Kilitli ve atomik kayit: once gecici dosyaya yazar, sonra tek hamlede yerine koyar.
    Elektrik kesilse ya da iki parca ayni anda yazsa bile dosya yarim kalmaz."""
    with _SettingsLock():
        if data is GUI_SETTINGS["obj"] and os.path.exists(SETTINGS_PATH):
            try:
                disk = _read_json(SETTINGS_PATH)
                for k in BG_KEYS:
                    if k in disk:
                        data[k] = disk[k]
            except Exception:
                pass
        text = json.dumps(data, ensure_ascii=False, indent=2)
        tmp = SETTINGS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        if os.path.exists(SETTINGS_PATH):
            try:
                _read_json(SETTINGS_PATH)  # sadece saglam dosya yedeklenir
                import shutil
                shutil.copyfile(SETTINGS_PATH, SETTINGS_BACKUP)
            except Exception:
                pass
        for i in range(40):  # Windows'ta baska bir parca dosyayi o an okuyorsa kisa bir sure bekle
            try:
                os.replace(tmp, SETTINGS_PATH)
                break
            except PermissionError:
                if i == 39:
                    raise
                time.sleep(0.05)


# ----------------------------------------------------------------------------
# OpenRGB baglantisi
# ----------------------------------------------------------------------------
BUNDLED_OPENRGB = os.path.join(APP_DIR, "OpenRGB", "OpenRGB.exe")
OPENRGB_TASK = "RGBTema_OpenRGB"  # eski surumlerin gorevi (kaldirirken temizlenir)
OPENRGB_SERVICE = "RGBTemaOpenRGB"  # kurulumda (istenirse) olusturulan, yonetici yetkili OpenRGB hizmeti
_openrgb_started = {"v": False}


def _port_open(timeout=0.5):
    import socket
    try:
        with socket.create_connection((HOST, PORT), timeout=timeout):
            return True
    except OSError:
        return False


def _openrgb_process_running():
    try:
        r = subprocess.run(["tasklist", "/fi", "imagename eq OpenRGB.exe", "/fo", "csv", "/nh"],
                           capture_output=True, text=True, creationflags=0x08000000)
        return "openrgb.exe" in r.stdout.lower()
    except Exception:
        return False


def _system_openrgb_installed():
    for env in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(env)
        if base and os.path.exists(os.path.join(base, "OpenRGB", "OpenRGB.exe")):
            return True
    return False


def ensure_openrgb(wait_s=20):
    """Programla gelen OpenRGB'yi arka planda (penceresiz) baslat. Kullanici OpenRGB'yi ayrica
    kurmus ve kendisi calistiriyorsa ona dokunma. Her surecte en fazla bir kez dener."""
    if _port_open():
        return True
    if sys.platform != "win32" or _openrgb_started["v"] or not os.path.exists(BUNDLED_OPENRGB):
        return False
    if _openrgb_process_running() or _system_openrgb_installed():
        return False  # kullanicinin kendi OpenRGB'si; sunucusu acilinca baglaniriz
    _openrgb_started["v"] = True
    flags = 0x08000000
    started = False
    if not PACKAGED:  # kurulumda olusturulan OpenRGB hizmeti durmussa onu baslat (yonetici yetkili)
        r = subprocess.run(["sc", "start", OPENRGB_SERVICE], capture_output=True, creationflags=flags)
        started = r.returncode == 0
    if not started:
        try:
            subprocess.Popen([BUNDLED_OPENRGB, "--server", "--server-host", "127.0.0.1"],
                             cwd=os.path.dirname(BUNDLED_OPENRGB),
                             creationflags=flags | 0x00000008,  # penceresiz, bagimsiz
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            log_error("OpenRGB baslatma: " + repr(e))
            return False
    for _ in range(int(wait_s * 2)):
        if _port_open():
            time.sleep(2)  # cihaz taramasini bitirsin
            return True
        time.sleep(0.5)
    return _port_open()


def connect(retries=1, wait=2.0):
    from openrgb import OpenRGBClient
    last = None
    for i in range(max(1, retries)):
        try:
            return OpenRGBClient(HOST, PORT, APP_NAME)
        except Exception as e:  # baglanti reddedildi vb.
            last = e
            if i == 0 and ensure_openrgb():
                continue
            time.sleep(wait)
    raise ConnectionError(
        "OpenRGB'ye baglanilamadi. OpenRGB acik mi? Settings > SDK Server "
        "bolumunde sunucunun calistigindan emin ol.\nAyrinti: {}".format(last)
    )


def prepare_device(dev):
    """Cihazi tek renk verilebilecek moda al (Direct > Static > Custom)."""
    names = [m.name.lower() for m in dev.modes]
    for wanted in ("direct", "static", "custom"):
        if wanted in names:
            try:
                dev.set_mode(dev.modes[names.index(wanted)])
            except Exception:
                pass
            return wanted
    return None


MODE_FLAG_PER_LED = 1 << 5
MODE_FLAG_MANUAL_SAVE = 1 << 8  # OpenRGB: bu mod cihazin kendi hafizasina kaydedilebilir


# Isiklari kendi bildigi renge ceviren uretici programlari: calisirlarsa renkler acilista ve arada
# eski haline doner (MSI Mystic Light bu bilgisayarda bunu yapiyordu).
CHROMA_CONFLICT = "Razer Synapse / Chroma"
# (ad, calisan dosyalar, birlikte calisabildigimiz koprunun anahtari ya da None)
CONFLICTS = (
    ("MSI Center (Mystic Light)", ("ledkeeper2.exe", "mystic_light_service.exe", "lightkeeperservice.exe"), None),
    (CHROMA_CONFLICT, ("razerappengine.exe", "razer synapse 3.exe", "razer synapse.exe"), "razer"),
    ("ASUS Armoury Crate", ("armourycrate.service.exe", "lightingservice.exe", "armourycrate.usersessionhelper.exe"), "asus"),
    ("Corsair iCUE", ("icue.exe", "corsair.service.exe"), None),
    ("Logitech G HUB", ("lghub_agent.exe", "lghub.exe"), "logitech"),
    ("SteelSeries GG", ("steelseriesgg.exe", "steelseriesengine.exe", "steelseriesggclient.exe"), "steelseries"),
    ("SignalRGB", ("signalrgb.exe",), None),
    ("Gigabyte RGB Fusion", ("rgbfusion.exe",), None),
)


def find_conflicts(settings=None):
    """Calisan ve kullanicinin 'kalsin' demedigi, isiklarla cakisan programlarin adlari.
    Birlikte calisabildigimiz programlar (Synapse, G HUB, Armoury Crate, SteelSeries GG) cakisma sayilmaz."""
    names = find_running_rgb_apps()
    st = settings if settings is not None else load_settings()
    ignored = set(st.get("cakisma_yoksay") or [])
    keys = {n: k for n, _e, k in CONFLICTS}
    out = []
    for n in names:
        if n in ignored:
            continue
        k = keys.get(n)
        if k and vendor_on(VENDOR_BY_KEY[k], st):
            continue
        out.append(n)
    return out


def find_running_rgb_apps():
    """Calisan uretici isik programlarinin adlari."""
    if sys.platform != "win32":
        return []
    running = running_exes()
    return [name for name, exes, _k in CONFLICTS if any(e in running for e in exes)]


def coop_status(settings=None):
    """Su an birlikte calisilan uretici programlarinin adlari."""
    return [cls.title for cls in active_vendors(settings)]


def hardware_save_mode(dev):
    """Cihazin hafizasina kaydedilebilen, LED basina renk alan modu (ornek: MSI anakartta 'Static').
    'Direct' modu (canli kontrol) hafizaya kaydedilemez; acilista eski renk o yuzden gorunuyordu."""
    for i, md in enumerate(dev.modes):
        fl = int(md.flags or 0)
        if fl & MODE_FLAG_MANUAL_SAVE and fl & MODE_FLAG_PER_LED:
            return i
    return None


def save_to_hardware(client, settings, results, force=False):
    """Sabit rengi cihazlarin kendi hafizasina yaz. Boylece bilgisayar acilirken, kapanirken ve
    program ya da OpenRGB calismadan once de (BIOS ekranindan itibaren) dogru renk yanar.
    Hafizayi yormamak icin yalnizca renk ya da ayar degistiyse yazar. Cihaz kisa bir an kaydedilebilir
    moda gecer, renk yazilir, sonra canli kontrol moduna (Direct) geri doner."""
    if not (force or settings.get("donanima_yaz")):
        # Otomatik yazma varsayilan kapali: kart hafizasini gereksiz yere yormamak icin kullanici
        # "Acilis rengini anakarta kaydet" dugmesine basinca (force) ya da anahtari acinca yazilir.
        return False
    import zlib
    from openrgb.utils import ModeColors
    saved = settings.setdefault("donanim_kayit", {})
    if force:
        saved.clear()
    by_name = {name: (out, err) for name, out, err in results}
    changed = False
    for dev in client.devices:
        out, err = by_name.get(dev.name, (None, True))
        if out is None or err:
            continue
        idx = hardware_save_mode(dev)
        if idx is None:
            continue  # bu cihaz hafizaya kayit desteklemiyor
        cal = (settings.get("cihazlar") or {}).get(dev.name) or default_cal_for(dev.name)
        key = "v2:{}:{}".format(rgb_to_hex(out), zlib.crc32(json.dumps(cal, sort_keys=True).encode()))
        if saved.get(dev.name) == key:
            continue
        names = [m_.name.lower() for m_ in dev.modes]
        live = names.index("direct") if "direct" in names else None
        try:
            md = dev.modes[idx]
            md.color_mode = ModeColors.PER_LED
            dev.set_mode(md)
            send_device_color(dev, out, cal)
            dev.set_mode(md, save=True)
            saved[dev.name] = key
            changed = True
        except Exception as e:
            log_error("donanima kayit ({}): {}".format(dev.name, repr(e)))
        finally:
            if live is not None:
                try:
                    dev.set_mode(dev.modes[live])
                    send_device_color(dev, out, cal)
                except Exception as e:
                    log_error("canli moda donus ({}): {}".format(dev.name, repr(e)))
    return changed


MAX_LED_SLIDERS = 8  # bu kadar ya da daha az LED'i olan cihazlarda LED basina ayar gosterilir


def adjust_led(rgb, led):
    """Tek bir LED icin ek duzeltme.
    parlaklik: o LED'in isigini carpar (orta bolge cok aciksa azalt)
    canlilik: yesili biraz, maviyi daha cok kisar -> renk doygunlasir (soluklugu giderir)
    """
    m = led.get("parlaklik", 1.0)
    c = led.get("canlilik", 0.0)
    r, g, b = rgb
    g = g * (1.0 - 0.5 * c)
    b = b * (1.0 - c)
    return tuple(int(round(max(0, min(255, v * m)))) for v in (r, g, b))


def apply_leds(dev, rgb, led_cal):
    from openrgb.utils import RGBColor
    colors = []
    for i, led in enumerate(dev.leds):
        lc = led_cal.get(str(i), {})
        colors.append(RGBColor(*adjust_led(rgb, lc)))
    dev.set_colors(colors, fast=True)


def adjust_zone(rgb, z):
    """Bolge (ornegin JRAINBOW1 / JRAINBOW2) icin cihaz ayarinin uzerine ek carpanlar."""
    m = z.get("parlaklik", 1.0)
    mults = (z.get("r", 1.0), z.get("g", 1.0), z.get("b", 1.0))
    return tuple(int(round(max(0, min(255, v * k * m)))) for v, k in zip(rgb, mults))


def apply_zones(dev, rgb, zone_cal):
    from openrgb.utils import RGBColor
    for zone in dev.zones:
        if not zone.leds:
            continue
        zc = zone_cal.get(zone.name, {})
        zone.set_color(RGBColor(*adjust_zone(rgb, zc)), fast=True)


def apply_to_device(dev, rgb):
    from openrgb.utils import RGBColor
    dev.set_color(RGBColor(*rgb), fast=True)


LOG_PATH = os.path.join(DATA_DIR, "rgb_tema_hata.log")


LOG_MAX = 512 * 1024  # kayit dosyasi bu boyutu gecince eskisi .1 olarak saklanir


def log_error(text):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > LOG_MAX:
            os.replace(LOG_PATH, LOG_PATH + ".1")
        role = next((a for a in sys.argv[1:] if a.startswith("--")), "pencere")
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("{} [{} {} pid {}] {}\n".format(time.strftime("%Y-%m-%d %H:%M:%S"), VERSION, role,
                                                     os.getpid(), text))
    except Exception:
        pass


def install_crash_logging():
    """Yakalanmamis her hatayi (ana akista ve is parcaciklarinda) kayda gecir."""
    import threading
    import traceback

    def hook(et, ev, tb):
        log_error("BEKLENMEYEN HATA:\n" + "".join(traceback.format_exception(et, ev, tb)))
    sys.excepthook = hook

    def thook(args):
        if args.exc_type is SystemExit:
            return
        log_error("BEKLENMEYEN HATA ({}):\n".format(getattr(args.thread, "name", "?")) +
                  "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))
    threading.excepthook = thook


# ----------------------------------------------------------------------------
# Uretici programlariyla birlikte calisma
# Kullanici Razer Synapse, Logitech G HUB, ASUS Armoury Crate ya da SteelSeries GG kullaniyorsa
# o markanin cihazlarina OpenRGB ile dogrudan yazmayiz (program ile kavga eder; kullanici da
# makrolarini, DPI ve tus ayarlarini kaybetmek istemez). Rengi o programin resmi kanalindan
# gondeririz. Programin kendi dosyalarini/baglantisini kullaniriz; hicbir ureticinin dosyasini
# programla birlikte dagitmayiz.
#   Razer Synapse    : Chroma SDK, yerel REST (localhost:54235)
#   Logitech G HUB   : LED SDK, G HUB'in kendi kurdugu DLL (kayit defterindeki ServerBinary)
#   ASUS Armoury Crate: Aura SDK, COM nesnesi "aura.sdk.1"
#   SteelSeries GG   : GameSense, yerel REST (coreProps.json'daki adres)
# Corsair iCUE SDK'nin lisansi DLL'in baska programla dagitilmasina izin vermiyor: desteklenmiyor.
# ----------------------------------------------------------------------------
CHROMA_PORT = 54235
CHROMA_DEVICES = ("keyboard", "mouse", "mousepad", "headset", "keypad", "chromalink")
CHROMA_APP = {
    "title": "RGB Tema Merkezi",
    "description": "Windows temasiyla uyumlu isik rengi",
    "author": {"name": "Yusuf Yigit", "contact": "https://github.com/yusufyigitdev/rgb-tema-merkezi"},
    "device_supported": list(CHROMA_DEVICES),
    "category": "application",
}
BRIDGES = {}  # anahtar -> bu surecteki kopru
_vendor_cache = {}
_running_cache = {"t": 0.0, "v": set()}


def _scan_running():
    v = set()
    if sys.platform == "win32":
        try:
            r = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True,
                               encoding="oem", errors="replace", creationflags=0x08000000, timeout=10)
            v = {line.split('","')[0].strip('"').lower() for line in r.stdout.splitlines() if line}
        except Exception:
            v = _running_cache["v"]
    _running_cache.update(t=time.time(), v=v, busy=False)
    return v


def running_exes():
    """Calisan programlarin (kucuk harf) adlari; 10 sn onbellekli. Ilk seferden sonra arka planda
    yenilenir (isik efektleri her karede buraya ugruyor, takilmasin)."""
    if _running_cache["t"] == 0.0:
        return _scan_running()
    if time.time() - _running_cache["t"] >= 10 and not _running_cache.get("busy"):
        import threading
        _running_cache["busy"] = True
        threading.Thread(target=_scan_running, name="uretici-tarama", daemon=True).start()
    return _running_cache["v"]


def chroma_color(rgb):
    """Chroma ve Aura renkleri BGR sirasinda bekler."""
    r, g, b = (int(max(0, min(255, v))) for v in rgb)
    return r | (g << 8) | (b << 16)


def _http_json(opener, method, url, body=None, timeout=6.0, host=None):
    import urllib.request
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"}
    if host:
        headers["Host"] = host
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with opener.open(req, timeout=timeout) as r:
        raw = r.read()
    try:
        return json.loads(raw.decode("utf-8")) if raw else {}
    except ValueError:
        return {}


class VendorBridge:
    """Bir uretici programiyla tek oturum. Son istenen rengi gonderir; oturum acilinca ilk
    saniyelerde birkac kez, sonra ara ara yeniden gonderir; program yeniden baslarsa yeniden
    baglanir. Hizli gelen renkler (efektler) birlestirilir. Alt siniflar _open/_send/_beat/_close."""
    key = ""
    title = ""
    exes = ()          # bu program calisiyor mu? (en az biri)
    name_words = ()    # OpenRGB'deki hangi cihazlar bu programa ait
    settle = 0.0       # oturum acilinca beklenecek sure

    def __init__(self):
        import threading
        self.lock = threading.Lock()
        self.event = threading.Event()
        self.want = None
        self.sent = None
        self.open_ = False
        self.paused = False
        self.ok = False
        self.fails = 0
        self.last_try = 0.0
        self.last_beat = 0.0
        self.last_err = 0.0
        self.opened = 0.0
        self.last_send = 0.0
        threading.Thread(target=self._run, daemon=True, name="kopru-" + self.key).start()
        import atexit
        atexit.register(self.close)

    # --- sinif duzeyi
    @classmethod
    def owns(cls, dev_name):
        n = (dev_name or "").lower()
        return any(w in n for w in cls.name_words)

    @classmethod
    def app_running(cls):
        run = running_exes()
        return any(e in run for e in cls.exes)

    @classmethod
    def available(cls):
        """Ureticinin programi bu bilgisayarda calisiyor ve bize kanal aciyor mu? (ucuz kontrol)"""
        return cls.app_running()

    # --- alt siniflarin dolduracagi
    def _thread_init(self):
        pass

    def _open(self):
        raise NotImplementedError

    def _send(self, rgb):
        raise NotImplementedError

    def _beat(self):
        pass

    def _close(self):
        pass

    # --- ortak
    @property
    def broken(self):
        return self.fails >= 3  # ust uste acilamadi: OpenRGB'ye geri don

    def set_color(self, rgb):
        with self.lock:
            self.want = tuple(int(v) for v in rgb)
            self.paused = False
        self.event.set()

    def pause(self, flag=True):
        with self.lock:
            self.paused = bool(flag)
        self.event.set()

    def close(self):
        if self.open_:
            self.open_, self.ok, self.sent = False, False, None
            try:
                self._close()
            except Exception:
                pass

    def _send_now(self, rgb):
        self._send(rgb)
        self.sent = rgb
        self.last_send = self.last_beat = time.time()

    def _run(self):
        try:
            self._thread_init()
        except Exception as e:  # ornek: pywin32 yok. Bu kopru hic calismayacak: OpenRGB'ye don
            self.fails = 99
            log_error("{}: {}".format(self.title, repr(e)))
            return
        while True:
            self.event.wait(1.0)
            self.event.clear()
            with self.lock:
                want, paused = self.want, self.paused
            try:
                if paused or want is None:
                    self.close()
                    continue
                if not self.open_:
                    if time.time() - self.last_try < 10:
                        continue
                    self.last_try = time.time()
                    if not self.available():
                        self.ok = False
                        continue
                    self._open()
                    self.open_, self.sent = True, None
                    if self.settle:
                        time.sleep(self.settle)
                    self.opened = self.last_beat = time.time()
                    with self.lock:
                        want = self.want
                now = time.time()
                # yeni renk; oturumun ilk saniyeleri (program o arada gelen rengi yok sayabiliyor);
                # ya da ara ara tazele
                if want != self.sent or now - self.opened < 8 or now - self.last_send > 30:
                    self._send_now(want)
                elif now - self.last_beat > 5:
                    self._beat()
                    self.last_beat = now
                self.ok, self.fails = True, 0
            except Exception as e:
                self.fails += 1
                if time.time() - self.last_err > 300:  # kayit dosyasini doldurmasin
                    self.last_err = time.time()
                    log_error("{}: {}".format(self.title, repr(e)))
                self.close()
                self.open_, self.ok, self.sent = False, False, None


class RazerBridge(VendorBridge):
    key = "razer"
    title = "Razer Synapse"
    # Yalnizca Synapse uygulamasinin kendisi. Chroma servisi (RzSDKServer, RzChromaSDKService)
    # Synapse kapaliyken de calisiyor ve oturum kabul ediyor, ama rengi isleyecek Synapse
    # olmadigi icin klavye kendi fabrika efektine (gokkusagi) dusuyordu.
    exes = ("razerappengine.exe", "razer synapse 3.exe", "razer synapse.exe")
    name_words = ("razer",)
    settle = 2.0  # Synapse yeni oturumu hazirlarken cihazi karartiyor ve o arada gelen rengi yok sayiyor

    @classmethod
    def available(cls):
        if not cls.app_running():
            return False
        import socket
        try:
            with socket.create_connection(("127.0.0.1", CHROMA_PORT), timeout=0.3):
                return True
        except OSError:
            return False

    def _thread_init(self):
        import urllib.request
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.uri = None

    def _req(self, method, url, body=None):
        # Synapse yalnizca "localhost" adini kabul ediyor (127.0.0.1 ile "400 Invalid Hostname");
        # ama Windows'ta localhost once IPv6'yi deneyip bekletebiliyor: 127.0.0.1'e baglan, adi gonder.
        import urllib.parse
        u = urllib.parse.urlsplit(url)
        port = u.port or 80
        url = urllib.parse.urlunsplit((u.scheme, "127.0.0.1:{}".format(port), u.path, u.query, ""))
        return _http_json(self.opener, method, url, body, host="localhost:{}".format(port))

    def _open(self):
        res = self._req("POST", "http://localhost:{}/razer/chromasdk".format(CHROMA_PORT), CHROMA_APP)
        uri = res.get("uri") if isinstance(res, dict) else None
        if not uri:
            raise RuntimeError("Chroma SDK oturum acmadi: {}".format(res))
        self.uri = uri.rstrip("/")

    def _send(self, rgb):
        body = {"effect": "CHROMA_STATIC", "param": {"color": chroma_color(rgb)}}
        ok, last = 0, None
        for d in CHROMA_DEVICES:
            try:
                self._req("PUT", "{}/{}".format(self.uri, d), body)
                ok += 1
            except Exception as e:  # bir cihaz turu yanit vermezse digerlerini birakma
                last = e
        if not ok:
            raise last

    def _beat(self):
        self._req("PUT", self.uri + "/heartbeat")

    def _close(self):
        uri, self.uri = self.uri, None
        if uri:
            self._req("DELETE", uri)


LOGI_CLSID_KEY = r"SOFTWARE\Classes\CLSID\{a6519e67-7632-4375-afdf-caa889744403}\ServerBinary"
LOGI_DLLS = (r"C:\Program Files\LGHUB\sdk_legacy_led_x64.dll",
             r"C:\Program Files\Logitech Gaming Software\SDK\LED\x64\LogitechLed.dll")


def logitech_dll_path():
    """G HUB'in (ya da eski LGS'nin) kurdugu LED SDK DLL'i. Oyunlar da bunu bu kayitla bulur."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        for view in (winreg.KEY_WOW64_64KEY, 0):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, LOGI_CLSID_KEY, 0, winreg.KEY_READ | view) as k:
                    p = winreg.QueryValueEx(k, "")[0]
                if p and os.path.isfile(p):
                    return p
            except OSError:
                pass
    except Exception:
        pass
    for p in LOGI_DLLS:
        if os.path.isfile(p):
            return p
    return None


class LogitechBridge(VendorBridge):
    key = "logitech"
    title = "Logitech G HUB"
    exes = ("lghub_agent.exe", "lghub.exe", "lcore.exe")
    name_words = ("logitech",)
    settle = 0.5
    LOGI_DEVICETYPE_ALL = 0x7  # tek renkli + RGB + tus basina RGB

    @classmethod
    def available(cls):
        return cls.app_running() and logitech_dll_path() is not None

    def _thread_init(self):
        self.dll = None

    def _load(self):
        import ctypes
        dll = ctypes.CDLL(logitech_dll_path())
        dll.LogiLedInit.restype = ctypes.c_bool
        dll.LogiLedSetLighting.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        dll.LogiLedSetLighting.restype = ctypes.c_bool
        return dll

    def _open(self):
        if self.dll is None:
            self.dll = self._load()
        if not self.dll.LogiLedInit():
            raise RuntimeError("G HUB isik kontrolu vermedi (G HUB ayarlarinda uygulamalarin isigi "
                               "kontrol etmesine izin verilmemis olabilir)")
        try:
            self.dll.LogiLedSetTargetDevice(self.LOGI_DEVICETYPE_ALL)
        except Exception:
            pass

    def _send(self, rgb):
        pct = [int(round(v * 100 / 255)) for v in rgb]  # SDK yuzde ister (0-100)
        if not self.dll.LogiLedSetLighting(*pct):
            raise RuntimeError("G HUB rengi kabul etmedi")

    def _close(self):
        if self.dll is not None:
            self.dll.LogiLedShutdown()


class AsusBridge(VendorBridge):
    key = "asus"
    title = "ASUS Armoury Crate"
    exes = ("lightingservice.exe", "armourycrate.service.exe", "armourycrate.usersessionhelper.exe")
    name_words = ("asus", "rog ", "tuf ", "aura")

    def _thread_init(self):
        import pythoncom  # pywin32
        pythoncom.CoInitializeEx(0)  # Aura SDK cok is parcacikli COM ister
        self.sdk = None

    def _connect(self):
        import win32com.client
        return win32com.client.Dispatch("aura.sdk.1")

    def _open(self):
        self.sdk = self._connect()
        self.sdk.SwitchMode()  # isik kontrolunu al
        self.devs = list(self.sdk.Enumerate(0))  # 0 = tum cihazlar
        if not self.devs:
            raise RuntimeError("Aura cihaz bulunamadi")

    def _send(self, rgb):
        col = chroma_color(rgb)
        for dev in self.devs:
            for light in dev.Lights:
                light.Color = col
            dev.Apply()

    def _close(self):
        sdk, self.sdk = self.sdk, None
        if sdk is not None:
            try:
                sdk.ReleaseControl(0)
            except Exception:
                pass


SS_GAME = "RGB_TEMA_MERKEZI"
_NUM = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
# (olay, cihaz turu, bolgeler): GameSense standart bolgeleri. Her cihaz turu ayri olayla
# baglanir; bilgisayarda o turde cihaz yoksa ya da tur desteklenmezse digerleri etkilenmez.
SS_BINDINGS = (
    ("RENK_KLAVYE", "rgb-per-key-zones", ("all",)),
    ("RENK_FARE", "mouse", ("wheel", "logo")),
    ("RENK_KULAKLIK", "headset", ("earcups",)),
    ("RENK_1", "rgb-1-zone", _NUM[:1]),
    ("RENK_2", "rgb-2-zone", _NUM[:2]),
    ("RENK_3", "rgb-3-zone", _NUM[:3]),
    ("RENK_5", "rgb-5-zone", _NUM[:5]),
    ("RENK_8", "rgb-8-zone", _NUM[:8]),
    ("RENK_12", "rgb-12-zone", _NUM[:12]),
)


def steelseries_address():
    base = os.environ.get("PROGRAMDATA") or r"C:\ProgramData"
    try:
        with open(os.path.join(base, "SteelSeries", "SteelSeries Engine 3", "coreProps.json"), encoding="utf-8") as f:
            addr = json.load(f).get("address")
        return addr or None
    except Exception:
        return None


class SteelSeriesBridge(VendorBridge):
    key = "steelseries"
    title = "SteelSeries GG"
    exes = ("steelseriesgg.exe", "steelseriesengine.exe", "steelseriesggclient.exe", "steelseriesengine3.exe")
    name_words = ("steelseries",)

    @classmethod
    def available(cls):
        return cls.app_running() and steelseries_address() is not None

    def _thread_init(self):
        import urllib.request
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.events = []
        self.tick = 0

    def _post(self, path, body):
        return _http_json(self.opener, "POST", "http://{}/{}".format(self.addr, path), body)

    def _open(self):
        self.addr = steelseries_address()
        self._post("game_metadata", {"game": SS_GAME, "game_display_name": "RGB Tema Merkezi",
                                     "developer": "Yusuf Yigit", "deinitialize_timer_length_ms": 60000})
        self.events = []
        for ev, dtype, zones in SS_BINDINGS:
            handlers = [{"device-type": dtype, "zone": z, "mode": "context-color", "context-frame-key": "renk"}
                        for z in zones]
            try:
                self._post("bind_game_event", {"game": SS_GAME, "event": ev, "min_value": 0, "max_value": 100,
                                               "icon_id": 0, "value_optional": True, "handlers": handlers})
                self.events.append(ev)
            except Exception:
                pass
        if not self.events:
            raise RuntimeError("GameSense olaylari baglanamadi")

    def _send(self, rgb):
        self.tick = (self.tick + 1) % 100
        frame = {"renk": {"red": int(rgb[0]), "green": int(rgb[1]), "blue": int(rgb[2])}}
        for ev in self.events:
            self._post("game_event", {"game": SS_GAME, "event": ev, "data": {"value": self.tick, "frame": frame}})

    def _beat(self):
        self._post("game_heartbeat", {"game": SS_GAME})

    def _close(self):
        self._post("stop_game", {"game": SS_GAME})


# ----------------------------------------------------------------------------
# Windows Dinamik Aydinlatma (Windows 11)
# HID LampArray standardini destekleyen cihazlar (marka fark etmez) Windows'un kendi isik
# sisteminden yonetilir. Paketsiz bir uygulama bunlari arka planda dogrudan kontrol edemez
# (bunun icin Store paketi ve "com.microsoft.windows.lighting" uzantisi gerekir). Ama Windows'un
# kendi ayari "Windows vurgu rengimi eslestir" acikken cihazlar vurgu rengiyle yanar; biz de her
# temada vurgu rengini degistiriyoruz. Bu ayari acmak, cihazlari temaya baglamaya yeter.
# ----------------------------------------------------------------------------
K_LIGHTING = r"Software\Microsoft\Lighting"


def dynamic_lighting_follows_theme():
    """Dinamik Aydinlatma acik ve Windows vurgu rengini izliyor mu?"""
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, K_LIGHTING) as k:
            def val(name, default):
                try:
                    return int(winreg.QueryValueEx(k, name)[0])
                except OSError:
                    return default
            # Windows bu degerleri ilk ayarlanana kadar yazmiyor; varsayilanlar ikisi de acik
            return bool(val("AmbientLightingEnabled", 1)) and bool(val("UseSystemAccentColor", 1))
    except OSError:
        return True


def set_dynamic_lighting_follow(on):
    """Dinamik Aydinlatma'yi Windows vurgu rengine bagla ya da bagi coz (Ayarlar'daki anahtarlarin aynisi)."""
    if sys.platform != "win32":
        return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, K_LIGHTING) as k:
        if on:
            winreg.SetValueEx(k, "AmbientLightingEnabled", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "UseSystemAccentColor", 0, winreg.REG_DWORD, 1 if on else 0)


VENDORS = (RazerBridge, LogitechBridge, AsusBridge, SteelSeriesBridge)
VENDOR_BY_KEY = {v.key: v for v in VENDORS}


def start_bridges():
    """Bu surecte uretici koprulerini baslat (pencere ve arka plan yardimcisi kullanir)."""
    if sys.platform == "win32" or os.environ.get("RGB_CHROMA_TEST"):
        for cls in VENDORS:
            if cls.key not in BRIDGES:
                BRIDGES[cls.key] = cls()
    return BRIDGES


def vendor_on(cls, settings=None):
    """Bu markanin cihazlari uretici programi uzerinden mi yonetilecek? (5 sn onbellekli)"""
    now = time.time()
    t, v = _vendor_cache.get(cls.key, (0.0, False))
    if now - t >= 5:
        st = settings if settings is not None else load_settings()
        v = bool(st.get("uyumlu_mod", True)) and cls.available()
        _vendor_cache[cls.key] = (now, v)
    b = BRIDGES.get(cls.key)
    return v and not (b is not None and b.broken)


def active_vendors(settings=None):
    return [cls for cls in VENDORS if vendor_on(cls, settings)]


def reset_vendor_cache():
    _vendor_cache.clear()
    _running_cache["t"] = 0.0


def vendor_owner(dev_name, active):
    for cls in active:
        if cls.owns(dev_name):
            return cls
    return None


def vendor_out(settings, cls, out_fn=None, scale=None):
    """Bir uretici programina gidecek renk: o markanin (OpenRGB'de gorulen) cihazinin kalibrasyonuyla."""
    devs = settings.get("cihazlar") or {}
    names = [n for n in devs if cls.owns(n)]
    name = names[0] if names else cls.title
    cal = devs.get(name) or default_cal_for(name)
    if scale is None:
        scale = master_scale(settings)
    base = out_fn(name, cal) if out_fn else calibrate(hex_to_rgb(settings["hedef"]), cal)
    return tuple(int(round(max(0, min(255, v * scale)))) for v in base)


def razer_out(settings):
    return vendor_out(settings, RazerBridge)


def bridges_hold_loop():
    """Arka plan yardimcisi: pencere kapaliyken uretici programlarindaki rengi tutar. Pencere
    acikken renkleri o gonderir; iki oturum birbirini ezmesin diye burada oturumlari kapatiriz."""
    while True:
        try:
            st = load_settings()
            if not st.get("arkaplan", True):
                for b in BRIDGES.values():
                    b.close()
                return
            gui = gui_running()
            # canli modda kopruleri canli dongu yonetir (OpenRGB'de cihazi olan durur, olmayan tema
            # rengini tutar); burada durdurursak her 3 sn'de ona karsi calisiriz
            canli = st.get("efekt", "sabit") in LIVE_MODES
            for cls in VENDORS:
                b = BRIDGES.get(cls.key)
                if b is None:
                    continue
                if gui or not vendor_on(cls, st):
                    b.pause(True)
                elif not canli:
                    b.set_color(vendor_out(st, cls))
        except Exception as e:
            log_error("uretici renk tutma: " + repr(e))
        time.sleep(3)


LIVE_MODES = ("nefes", "dongu", "ekran")
LIVE_RECONNECT_WAIT = 3.0
LIVE_IDLE_WAIT = 3.0  # sn: bosta (Sabit ya da pencere acik) ayarlar bu aralikla okunur


class LiveWriteGate:
    """Canli modlarda ayni kareyi tekrar yazma: her cihazin cikisi son yazilanla ayniysa atla.
    Baska bir program rengi degistirmis olabilir diye 30 sn'de bir yine de yazar.
    Pencerenin isik motoru ve arka plan canli dongusu ortak kullanir."""
    REFRESH = 30.0

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.reset()

    def reset(self):
        self.client, self.key, self.at = None, None, -1e9

    def due(self, client, settings, out_fn, scale):
        """Bu kare yazilmali mi? Evetse kareyi 'yazildi' sayar (yazim basarisizsa reset cagrilir)."""
        target = hex_to_rgb(settings["hedef"])
        cals = settings.get("cihazlar") or {}
        outs, used = [], []
        for dev in client.devices:
            cal = cals.get(dev.name) or default_cal_for(dev.name)
            out = out_fn(dev.name, cal) if out_fn else calibrate(target, cal)
            outs.append(tuple(int(round(max(0, min(255, v * scale)))) for v in out))
            used.append(cal)  # LED/bolge ayari degisince de yazilsin
        key = (settings.get("hedef"), tuple(outs), json.dumps(used, sort_keys=True, default=str))
        now = self.clock()
        if client is self.client and key == self.key and now - self.at < self.REFRESH:
            return False
        self.client, self.key, self.at = client, key, now
        return True


def live_loop(stop, fps=30, connect_fn=None, capturer_cls=None, clock=time.monotonic):
    """Arka plan yardimcisi: pencere kapaliyken canli modlari (nefes, dongu, ekran) surer.
    Pencere aciksa ya da mod sabitse hicbir sey yazmaz (tek yazici kurali). Pencerenin
    LightEngine'inin kucuk bir yerel esdegeri; renkler ayni isik_motoru islevlerinden gelir."""
    from isik_motoru import (ROLES, Smoother, analyze_screen, breathe_level, cycle_colors,
                             device_role, ekran_renk)
    connect_fn = connect_fn or connect
    client, cap, smooth = None, None, {}
    gate = LiveWriteGate(clock)
    import teshis
    tz = teshis.Teshis("arkaplan", VERSION, DATA_DIR)
    teshis.bagla(tz)
    pc = time.perf_counter
    prepared = set()  # Direct modu cihaz basina bir kez: her yeniden baglantida anakart kirpiyordu
    settings, read_at = None, 0.0
    t0 = clock()
    last_log = 0.0
    cap_dead = False
    gui_at, gui_on = -1e9, False  # gui_running en cok 0.25 sn'de bir sorulur (Windows'ta mutex: aninda)

    def kapat_capturer():
        nonlocal cap
        if cap is not None:
            try:
                cap.close()
            except Exception:
                pass
            cap = None

    def kapat_istemci():
        nonlocal client
        if client is not None:
            try:
                client.disconnect()
            except Exception:
                pass
            client = None

    def hata(text):
        nonlocal last_log
        if time.time() - last_log > 60:  # en cok dakikada bir kez
            last_log = time.time()
            log_error(text)

    while not stop.is_set():
        try:
            now = clock()
            if settings is None or now - read_at >= 1.0:
                settings, read_at = load_settings(), now
            mode = settings.get("efekt", "sabit")
            tz.tick(mode)
            if now - gui_at >= 0.25 and mode in LIVE_MODES:
                if tz.on:
                    _t = pc()
                gui_on, gui_at = gui_running(), now
                if tz.on:
                    tz.ekle("gui", (pc() - _t) * 1000)
            if mode not in LIVE_MODES or gui_on:
                kapat_capturer()
                cap_dead = False
                kapat_istemci()  # bosta OpenRGB'ye bagli kalma
                gate.reset()
                stop.wait(LIVE_IDLE_WAIT)
                settings = None
                continue
            if mode != "ekran":
                kapat_capturer()
                cap_dead = False
            if client is None:
                client = connect_fn(retries=1)
                for d in client.devices:
                    if d.name not in prepared:
                        prepare_device(d)
                        prepared.add(d.name)
            snap = settings
            scale = master_scale(snap)
            hiz = float(snap.get("efekt_hiz", 0.5))
            out_fn = None
            if mode == "nefes":
                scale *= breathe_level(now - t0, hiz)
            elif mode == "dongu":
                cols = [t[1] for t in all_themes(snap)]
                a, b, s = cycle_colors(now - t0, hiz, cols)

                def dongu_fn(name, cal, a=a, b=b, s=s):
                    return lerp_rgb(color_out(snap, name, a), color_out(snap, name, b), s)
                out_fn = dongu_fn
            else:
                if cap is None and not cap_dead:
                    try:
                        if capturer_cls is None:
                            import ekran_yakalama
                            capturer_cls = ekran_yakalama.Capturer
                        cap = capturer_cls(64, 36)
                        log_error("ekran yakalama basladi (arka plan): " + str(getattr(cap, "backend", "?")))
                    except Exception as e:
                        hata("ekran yakalama (arka plan): " + repr(e))
                        cap_dead = True
                    smooth = {}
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
                    hata("ekran analizi (arka plan): " + repr(e))
                yum = float(snap.get("ekran_yumusaklik", 0.5))
                alpha = 0.6 - 0.5 * min(1.0, max(0.0, yum))
                vivid = float(snap.get("ekran_canlilik", 0.6))
                renk, ham = {}, {}
                if tz.on:
                    _t = pc()
                for r in ROLES:
                    sm = smooth.setdefault(r, Smoother(alpha))
                    sm.alpha = alpha
                    c = sm.step(bolge[r])
                    ham[r] = c
                    # yumusatmadan sonra, calibrate'ten once: ton korunur, LED'ler sonmez
                    renk[r] = ekran_renk(c, vivid) if c is not None else hex_to_rgb(snap["hedef"])
                if tz.on:
                    tz.ekle("yumusat", (pc() - _t) * 1000)
                    tz.kaydet(hedef=renk, ham=ham)
                tipler = {d.name: getattr(getattr(d, "type", None), "name", None) for d in client.devices}
                yerlesim = dict(snap.get("cihaz_yerlesimi", {}))

                def ekran_fn(name, cal):
                    return calibrate(renk[device_role(name, tipler.get(name), yerlesim)], cal)
                out_fn = ekran_fn
            if gate.due(client, snap, out_fn, scale):  # ayni kare tekrar yazilmaz
                if tz.on:
                    _t = pc()
                results = apply_all(client, snap, out_fn=out_fn, scale=scale, log=False, live=True)
                if tz.on:
                    tz.ekle("apply", (pc() - _t) * 1000)
                    tz.yazilan += 1
                    tz.kaydet(cikis={r[0]: r[1] for r in results})
                bad = [r for r in results if r[2]]
                if bad:
                    raise bad[0][2]
            elif tz.on:
                tz.atlanan += 1
            stop.wait(1.0 / fps)
        except Exception as e:
            hata("canli isiklar (arka plan): " + repr(e))
            gate.reset()
            kapat_istemci()
            stop.wait(LIVE_RECONNECT_WAIT)
    kapat_capturer()
    kapat_istemci()


def send_device_color(dev, out, cal):
    """Bir cihaza rengi gonder: LED basina, bolge basina ya da tek renk (kalibrasyona gore)."""
    led_cal = cal.get("ledler") or {}
    zone_cal = cal.get("bolgeler") or {}
    if led_cal and len(dev.leds) <= MAX_LED_SLIDERS:
        apply_leds(dev, out, led_cal)
    elif zone_cal and len(dev.zones) > 1:
        apply_zones(dev, out, zone_cal)
    else:
        apply_to_device(dev, out)


def static_results(client, settings):
    """Sabit tema renginin cihaz basina cikisi; hicbir sey gondermeden (apply_all sonucu bicimi)."""
    target = hex_to_rgb(settings["hedef"])
    scale = master_scale(settings)
    out = []
    for dev in client.devices:
        cal = settings["cihazlar"].get(dev.name) or default_cal_for(dev.name)
        rgb = calibrate(target, cal)
        out.append((dev.name, tuple(int(round(max(0, min(255, v * scale)))) for v in rgb), None))
    return out


def bridge_keep(bridge, rgb):
    """Kopruye rengi yalniz degistiyse ya da kopru durmussa gonder (canli modda her karede uyandirmaz)."""
    rgb = tuple(int(v) for v in rgb)
    if getattr(bridge, "paused", False) is not False or getattr(bridge, "want", None) != rgb:
        bridge.set_color(rgb)


def apply_all(client, settings, prepare=False, out_fn=None, scale=None, log=True, live=False):
    import traceback
    import teshis
    tz = teshis.aktif()
    target = hex_to_rgb(settings["hedef"])
    if scale is None:
        scale = master_scale(settings)
    results = []
    active = active_vendors(settings)
    vendor_sent = set()
    if live:
        # Canli modda (nefes, dongu, ekran) OpenRGB'nin gordugu cihazlara yalniz OpenRGB yazar; o
        # ureticilerin kopruleri duraklatilir (bir sonraki set_color onlari kendiliginden surdurur).
        # OpenRGB'nin hic gormedigi cihazlar yalniz kopruden ulasilir: onlar sabit tema renginde kalir.
        names = [d.name for d in client.devices]
        for cls in active:
            bridge = BRIDGES.get(cls.key)
            if bridge is not None:
                if any(cls.owns(n) for n in names):
                    if getattr(bridge, "paused", None) is not True:
                        bridge.pause(True)
                else:
                    bridge_keep(bridge, vendor_out(settings, cls))
            vendor_sent.add(cls.key)
    for dev in client.devices:
        cal = settings["cihazlar"].get(dev.name) or default_cal_for(dev.name)
        settings["cihazlar"][dev.name] = cal
        out = out_fn(dev.name, cal) if out_fn else calibrate(target, cal)
        out = tuple(int(round(max(0, min(255, v * scale)))) for v in out)
        owner = vendor_owner(dev.name, active)
        if owner is not None:
            # Ureticinin programi acik: ayni rengi onun kanalindan da gonder (bu surecte kopru yoksa
            # arka plan yardimcisi gonderir). OpenRGB ile de yazmaya devam ediyoruz: Synapse'in
            # yeni surumu Chroma rengini klavyeye uygulamadi ve klavye fabrika efektinde kaldi.
            # Iki yoldan da ayni renk gidince hangisi kazanirsa kazansin sonuc dogru olur.
            bridge = BRIDGES.get(owner.key)
            if bridge is not None and owner.key not in vendor_sent:
                bridge.set_color(out)
                vendor_sent.add(owner.key)
        if prepare:
            prepare_device(dev)
        try:
            if tz is not None:
                _t = time.perf_counter()
            send_device_color(dev, out, cal)
            if tz is not None:
                tz.cihaz_ekle(dev.name, (time.perf_counter() - _t) * 1000)
            results.append((dev.name, out, None))
        except Exception as e:
            if log:
                log_error("{}: {}\n{}".format(dev.name, repr(e), traceback.format_exc()))
            results.append((dev.name, out, e))
    # OpenRGB'nin hic gormedigi (ya da ureticinin programi yuzunden goremedigi) cihazlar icin de
    # uretici programina rengi gonder
    for cls in active:
        bridge = BRIDGES.get(cls.key)
        if bridge is not None and cls.key not in vendor_sent:
            bridge.set_color(vendor_out(settings, cls, out_fn, scale))
    return results


# ----------------------------------------------------------------------------
# Isik seviyesi, efektler ve tema yardimcilari
# ----------------------------------------------------------------------------
TR_AD = {"Soguk beyaz": "Soğuk beyaz", "Gok mavisi": "Gök mavisi",
         "Zumrut": "Zümrüt", "Sicak beyaz": "Sıcak beyaz"}


def tr_ad(name):
    return TR_AD.get(name, name)


def master_scale(settings):
    """Tum isiklara uygulanan genel carpan (genel parlaklik, gece kismasi, kapali)."""
    if settings.get("isiklar_kapali"):
        return 0.0
    g = float(settings.get("genel_parlaklik", 1.0))
    if settings.get("gece_modu") and settings.get("gece_kis"):
        g *= float(settings.get("gece_parlaklik", 0.4))
    return max(0.0, min(1.0, g))


def color_out(settings, dev_name, hex_color):
    """Bir rengin bu cihaza giden degeri; o rengin kendi kalibrasyon profiliyle."""
    hex_color = rgb_to_hex(hex_to_rgb(hex_color))
    if hex_color == settings.get("hedef"):
        cal = settings["cihazlar"].get(dev_name)
    else:
        prof = (settings.get("profiller") or {}).get(hex_color) or {}
        cal = prof.get(dev_name)
        if cal is None:
            base = settings["cihazlar"].get(dev_name) or default_cal_for(dev_name)
            cal = neutral_cal_from(base)
    cal = cal or default_cal_for(dev_name)
    return calibrate(hex_to_rgb(hex_color), cal)


def lerp_rgb(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def all_themes(settings):
    """Hazir temalar + kendi kaydettiklerin: (ad, LED, vurgu, ozel_mi)."""
    out = [(n, l, a, False) for n, l, a in TEMALAR]
    for t in settings.get("ozel_temalar", []):
        out.append((t["ad"], t["led"], t["vurgu"], True))
    return out


def accent_for(led_hex):
    """Kendi temalarin icin: LED renginden okunakli bir Windows vurgu rengi."""
    r, g, b = hex_to_rgb(led_hex)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    f = 0.62 if lum > 0.75 else (0.8 if lum > 0.5 else 1.0)
    return rgb_to_hex(tuple(int(v * f) for v in (r, g, b)))


# ----------------------------------------------------------------------------
# Kisisellestirme Merkezi'ni kapali tutma (Gorev Yoneticisi'ndeki "Devre disi" ile ayni yontem)
# ----------------------------------------------------------------------------
KM_EXE = "Kisisellestirme Merkezi.exe"
K_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
K_APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"


def _is_km(text):
    t = (text or "").lower()
    return any(k in t for k in ("kisisellestirme", "kişiselleştirme", "ki̇şi̇selleşti̇rme"))


def _startup_dir():
    return os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup")


def km_status():
    """Kisisellestirme Merkezi calisiyor mu, acilista baslatiliyor mu?"""
    import winreg
    flags = 0x08000000
    res = {"calisiyor": False, "acilis": []}  # acilis: (tur, ad, etkin)
    try:
        r = subprocess.run(["tasklist", "/fi", "imagename eq " + KM_EXE, "/fo", "csv", "/nh"],
                           capture_output=True, text=True, errors="ignore", creationflags=flags)
        res["calisiyor"] = KM_EXE.lower() in (r.stdout or "").lower()
    except Exception:
        pass

    def approved(sub, name):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, K_APPROVED + "\\" + sub) as k:
                data = winreg.QueryValueEx(k, name)[0]
                return not (data and data[0] & 1)  # tek sayi = devre disi
        except OSError:
            return True

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, K_RUN) as k:
            i = 0
            while True:
                try:
                    name, data, _ = winreg.EnumValue(k, i)
                except OSError:
                    break
                if _is_km(name) or _is_km(str(data)):
                    res["acilis"].append(("Run", name, approved("Run", name)))
                i += 1
    except OSError:
        pass
    try:
        for fn in os.listdir(_startup_dir()):
            if _is_km(fn):
                res["acilis"].append(("StartupFolder", fn, approved("StartupFolder", fn)))
    except OSError:
        pass
    try:
        r = subprocess.run(["schtasks", "/query", "/fo", "csv", "/nh"], capture_output=True,
                           text=True, errors="ignore", creationflags=flags)
        for line in (r.stdout or "").splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if parts and _is_km(parts[0]):
                res["acilis"].append(("Gorev", parts[0], "Disabled" not in line and "Devre" not in line))
    except Exception:
        pass
    return res


def km_set_enabled(enabled):
    """Acilista baslatmayi ac/kapat; kapatirken calisani da kapatir."""
    import winreg
    flags = 0x08000000
    st = km_status()
    data = bytes([2 if enabled else 3] + [0] * 11)
    for kind, name, _ in st["acilis"]:
        if kind in ("Run", "StartupFolder"):
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, K_APPROVED + "\\" + kind) as k:
                winreg.SetValueEx(k, name, 0, winreg.REG_BINARY, data)
        elif kind == "Gorev":
            subprocess.run(["schtasks", "/change", "/tn", name, "/enable" if enabled else "/disable"],
                           creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not enabled and st["calisiyor"]:
        subprocess.run(["taskkill", "/im", KM_EXE, "/f"], creationflags=flags,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return km_status()


# ----------------------------------------------------------------------------
# Windows acilisi
# ----------------------------------------------------------------------------
def startup_bat_path():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, r"Microsoft\Windows\Start Menu\Programs\Startup",
                        "RGB Tema Merkezi.bat")


def old_startup_bat_path():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, r"Microsoft\Windows\Start Menu\Programs\Startup", "KahveRGB_uygula.bat")


def make_shortcut():
    """Masaustune logolu 'RGB Tema Merkezi' kisayolu."""
    if FROZEN:
        exe, arg = sys.executable, ""
    else:
        exe, arg = _pythonw(), '"{}"'.format(os.path.abspath(__file__))
    q = lambda v: v.replace("'", "''")
    ps = (
        "$d=[Environment]::GetFolderPath('Desktop');"
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'RGB Tema Merkezi.lnk'));"
        "$s.TargetPath='{exe}';$s.Arguments='{arg}';$s.WorkingDirectory='{wd}';"
        "$s.IconLocation='{ico}';$s.Description='RGB Tema Merkezi';$s.Save()"
    ).format(exe=q(exe), arg=q(arg), wd=q(APP_DIR), ico=q(ICON_PATH))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                   creationflags=0x08000000, check=True, capture_output=True)


def migrate_old_versions():
    """Eski surumlerden gecis: ayarlari %APPDATA% klasorune tasir, acilis kaydini ve
    zamanlanmis gorevleri yeni programa yonlendirir. Yeni kullanicilarda hicbir sey yapmaz."""
    import shutil
    flag = os.path.join(DATA_DIR, ".gecis_tamam")
    if os.path.exists(flag):
        return
    try:
        found = False
        if not os.path.exists(SETTINGS_PATH):
            for name in ("rgb_tema_ayarlar.json", "kahve_rgb_ayarlar.json"):
                old = os.path.join(APP_DIR, name)
                if os.path.exists(old):
                    shutil.copyfile(old, SETTINGS_PATH)
                    found = True
                    break
        old_bk = os.path.join(APP_DIR, "windows_yedek.json")
        if os.path.exists(old_bk) and not os.path.exists(BACKUP_PATH):
            shutil.copyfile(old_bk, BACKUP_PATH)
        startup_dir = os.path.dirname(startup_bat_path())
        for old_bat in ("KahveRGB_uygula.bat",):
            pth = os.path.join(startup_dir, old_bat)
            if os.path.exists(pth):
                os.remove(pth)
                found = True
        if found or os.path.exists(startup_bat_path()):
            if os.path.exists(startup_bat_path()) or found:
                set_startup(True)
            s = load_settings()
            s.setdefault("konum", {"ad": "Muş"} if os.path.exists(os.path.join(APP_DIR, "kahve_rgb_ayarlar.json"))
                         else {"ad": "İstanbul"})
            save_settings(s)
            if s.get("oto_tema"):
                set_auto_theme(True, s.get("oto_acik", "07:30"), s.get("oto_koyu", "17:30"))
        with open(flag, "w") as f:
            f.write(VERSION)
    except Exception as e:
        log_error("gecis: " + repr(e))


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _old_startup_files():
    folder = os.path.dirname(startup_bat_path())
    return [os.path.join(folder, n) for n in ("RGB Tema Merkezi.bat", "KahveRGB_uygula.bat")]


def set_startup(enabled):
    if PACKAGED:  # Store surumunde acilis Windows'un "Baslangic uygulamalari" listesinden yonetilir
        os.startfile("ms-settings:startupapps")
        return
    _set_startup_registry(enabled)
    try:
        set_wake_task(enabled)
    except Exception as e:
        log_error("uyanis gorevi: " + repr(e))


def _set_startup_registry(enabled):
    """Windows acilisinda isiklari uygula. Kayit Defteri'ndeki Run anahtarina yazilir:
    eski .bat yonteminin aksine acilista siyah komut penceresi (CMD) acilmaz."""
    import winreg
    for old in _old_startup_files():  # eski surumlerin .bat dosyalari
        if os.path.exists(old):
            os.remove(old)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        if enabled:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, launch_cmd("--uygula"))
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except OSError:
                pass


def startup_enabled():
    if PACKAGED:
        return True
    if any(os.path.exists(p) for p in _old_startup_files()):
        return True
    return _reg_get(RUN_KEY, APP_NAME) is not None


# ----------------------------------------------------------------------------
# Pencere (tkinter)
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# Logo: "Isik Petegi" - altigen cerceve icinde kesisen R, G, B halkalari;
# halkalarin bulustugu merkezde temanin rengi yanar (isiklar birlesip temaya donusur).
# ----------------------------------------------------------------------------
LOGO_R, LOGO_G, LOGO_B = "#FF4D6D", "#3CF0B4", "#4C8DFF"


def _mixhex(a, b, t):
    t = max(0.0, min(1.0, t))
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(tuple(int(round(x + (y - x) * t)) for x, y in zip(ra, rb)))


def _ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _ease_back(t):
    t = max(0.0, min(1.0, t))
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def hex_points(cx, cy, r, rot=-90.0):
    import math
    pts = []
    for k in range(6):
        a = math.radians(rot + 60 * k)
        pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return pts


def draw_logo(cv, cx, cy, s, accent, bg, tag="logo", p_hex=1.0, p_ring=1.0, p_core=1.0,
              spin=0.0, glow=1.0):
    """Logoyu bir tuvale ciz. p_* degerleri 0..1 arasi animasyon asamalari.
    Once tum parlamalar, sonra cizgiler cizilir; boylece halkalar birbirini ortmez."""
    import math
    cv.delete(tag)
    w_line = max(1.0, s * 0.075)
    glows, lines = [], []
    # 1) altigen: cevre boyunca cizilerek ortaya cikar
    if p_hex > 0:
        pts = hex_points(cx, cy, s)
        pts += pts[:2]
        upto = 6.0 * min(1.0, p_hex)
        path = [pts[0], pts[1]]
        for k in range(6):
            if upto <= k:
                break
            x1, y1, x2, y2 = pts[2 * k], pts[2 * k + 1], pts[2 * k + 2], pts[2 * k + 3]
            f = min(1.0, upto - k)
            path += [x1 + (x2 - x1) * f, y1 + (y2 - y1) * f]
        if len(path) >= 4:
            glows.append(("line", path, dict(fill=_mixhex(bg, accent, 0.22 * glow), width=w_line * 3.2,
                                             capstyle="round", joinstyle="round")))
            lines.append(("line", path, dict(fill=accent, width=w_line, capstyle="round", joinstyle="round")))
    # 2) uc halka: disaridan donerek gelir, cizilerek tamamlanir
    if p_ring > 0:
        rr_ = s * 0.36
        for i, col in enumerate((LOGO_R, LOGO_G, LOGO_B)):
            pi = max(0.0, min(1.0, (p_ring - i * 0.12) / 0.76))
            if pi <= 0:
                continue
            e = _ease_out(pi)
            ang = math.radians(-90 + 120 * i + (1 - e) * 140 + spin)
            d = s * 0.29 * (1 + (1 - e) * 1.4)
            x, y = cx + d * math.cos(ang), cy + d * math.sin(ang)
            box = [x - rr_, y - rr_, x + rr_, y + rr_]
            arc = dict(start=(-90 - 120 * i) + (1 - e) * 90, extent=-359.0 * e, style="arc")
            glows.append(("arc", box, dict(arc, width=w_line * 2.6, outline=_mixhex(bg, col, 0.22 * glow * e))))
            lines.append(("arc", box, dict(arc, width=w_line * 0.95, outline=_mixhex(bg, col, 0.35 + 0.65 * e))))
    # 3) merkez: tema renginde yanan cekirdek
    if p_core > 0:
        k = _ease_back(p_core)
        rc = s * 0.16 * k
        for j, f in enumerate((2.5, 1.7)):
            r2 = rc * f
            glows.append(("oval", [cx - r2, cy - r2, cx + r2, cy + r2],
                          dict(width=0, fill=_mixhex(bg, accent, (0.10, 0.22)[j] * glow))))
        lines.append(("poly", hex_points(cx, cy, rc), dict(width=0, fill=accent)))
        ri = rc * 0.45
        lines.append(("oval", [cx - ri, cy - ri, cx + ri, cy + ri],
                      dict(width=0, fill=_mixhex(accent, "#FFFFFF", 0.65))))
    make = {"line": cv.create_line, "arc": cv.create_arc, "oval": cv.create_oval, "poly": cv.create_polygon}
    for kind, coords, kw in (glows if glow > 0 else []) + lines:
        make[kind](*coords, tags=tag, **kw)


def logo_pixels(n, accent, bg):
    """Pencere simgesi icin logonun kucuk bir resmi (PhotoImage.put verisi)."""
    import math
    c = (n - 1) / 2.0
    R = n * 0.47
    verts = [(c + R * math.cos(math.radians(-90 + 60 * k)), c + R * math.sin(math.radians(-90 + 60 * k)))
             for k in range(6)]

    def seg_dist(px_, py_, a, b):
        (x1, y1), (x2, y2) = a, b
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((px_ - x1) * dx + (py_ - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px_ - (x1 + t * dx), py_ - (y1 + t * dy))
    rings = []
    for i, col in enumerate((LOGO_R, LOGO_G, LOGO_B)):
        a = math.radians(-90 + 120 * i)
        rings.append((c + R * 0.29 * math.cos(a), c + R * 0.29 * math.sin(a), col))
    rows = []
    lw = max(1.0, n * 0.06)
    for y in range(n):
        row = []
        for x in range(n):
            col = bg
            d_hex = min(seg_dist(x, y, verts[k], verts[(k + 1) % 6]) for k in range(6))
            if d_hex < lw:
                col = accent
            for rx, ry, rc in rings:
                if abs(math.hypot(x - rx, y - ry) - R * 0.36) < lw * 0.8:
                    col = rc
            if math.hypot(x - c, y - c) < R * 0.17:
                col = accent
            row.append(col)
        rows.append("{" + " ".join(row) + "}")
    return " ".join(rows)


# ----------------------------------------------------------------------------
# Dil desteği (Türkçe / English). Arayüz Türkçe yazılır; İngilizce seçiliyse
# Tk'ye giden her "text" bu sözlükten çevrilir.
# ----------------------------------------------------------------------------
EN = {
    "Ayar ve hata kaydı klasörünü aç": "Open settings and log folder",
    "Beklenmeyen bir hata oldu; ayrıntı hata kaydında.": "An unexpected error occurred; details are in the log.",
    "Ertele": "Postpone",
    "1 saat": "1 hour",
    "3 saat": "3 hours",
    "Sonraki geçişe kadar": "Until next switch",
    "Devam et": "Resume",
    "ertelenmedi": "not postponed",
    "Ertelendi.": "Postponed.",
    "Otomatik geçiş devam ediyor.": "Automatic switching resumed.",
    "Pil ile çalışırken koyu tema": "Dark theme on battery",
    "dizüstü bilgisayarlar için; şarja takınca normale döner": "for laptops; returns to normal when plugged in",
    "Şimdikini kaydet": "Save current",
    "kaydedildi": "saved",
    "Kaydedildi. Geçişte bu ayar geri getirilecek.": "Saved. It will be restored on switch.",
    "Açık tema fare imleci": "Light theme mouse cursor",
    "Koyu tema fare imleci": "Dark theme mouse cursor",
    "Açık tema vurgu rengi": "Light theme accent color",
    "Koyu tema vurgu rengi": "Dark theme accent color",
    "Açık tema dokunmatik klavye": "Light theme touch keyboard",
    "Koyu tema dokunmatik klavye": "Dark theme touch keyboard",
    "Açık tema .theme dosyası": "Light theme .theme file",
    "Koyu tema .theme dosyası": "Dark theme .theme file",
    "Açık temada çalıştır": "Run on light theme",
    "Koyu temada çalıştır": "Run on dark theme",
    "Koyu temada ekranı gri tonlamaya al": "Grayscale screen in dark theme",
    "gece göz yorgunluğu için siyah-beyaz ekran": "black-and-white screen to ease eye strain at night",
    "Kısayollar ve arka plan": "Shortcuts and background",
    "Hafif bir yardımcı arka planda çalışır: kısayollar, erteleme, pil durumu ve kaçırılan geçişler. Penceresi yoktur.":
        "A light helper runs in the background: shortcuts, postpone, battery state and missed switches. It has no window.",
    "Arka planda çalış": "Run in background",
    "Kısayollar": "Shortcuts",
    "Ctrl+Alt+D: açık/koyu değiştir": "Ctrl+Alt+D: toggle light/dark",
    "Ctrl+Alt+E: ertele / devam et": "Ctrl+Alt+E: postpone / resume",
    "Yeni sürüm var: {}. İndirme sayfasını açayım mı?": "A new version is available: {}. Open the download page?",

    "RGB Tema Merkezi": "RGB Theme Center", "RGB TEMA MERKEZİ": "RGB THEME CENTER",
    "ışık  ·  renk  ·  düzen": "light  ·  color  ·  harmony",
    "Işıklara bağlanılıyor…": "Connecting to your lights…", "Hazır": "Ready", "Hazır.": "Ready.",
    "OpenRGB bulunamadı": "OpenRGB not found",
    "Program zaten açık. Görev çubuğundaki pencereye bak.": "The app is already open. Check the taskbar.",
    # menü
    "Temalar": "Themes", "Işık efektleri": "Light effects", "Windows": "Windows",
    "Otomatik & açılış": "Automation & startup", "Cihaz ayarı": "Device tuning",
    "CİHAZLAR": "DEVICES", "Cihaz bulunamadı": "No devices found", "OpenRGB'yi indir ↗": "Get OpenRGB ↗",
    "Ekran kartı": "Graphics card", "Klavye": "Keyboard", "Mouse": "Mouse", "Kulaklık": "Headset",
    "Bellek": "Memory", "Anakart · fanlar": "Motherboard · fans",
    "♥ Destek ol": "♥ Support", "Dil": "Language",
    # temalar
    "Buz mavisi": "Ice blue", "Soğuk beyaz": "Cool white", "Turkuaz": "Turquoise", "Petrol": "Deep teal",
    "Gök mavisi": "Sky blue", "Elektrik mavisi": "Electric blue", "Neon mor": "Neon purple",
    "Lavanta": "Lavender", "Nane": "Mint", "Zümrüt": "Emerald", "Sakura": "Sakura", "Sıcak beyaz": "Warm white",
    "Bir temaya tıkla: ışıklar yumuşakça geçer, Windows vurgu rengi ve duvar kâğıdı da birlikte değişir.":
        "Click a theme: your lights fade over, and the Windows accent color and wallpaper change with them.",
    "Hazır temalar": "Built-in themes", "Kendi temalarım": "My themes",
    "Şu anki rengi tema olarak kaydet. Silmek için temaya sağ tıkla.":
        "Save the current color as a theme. Right-click a theme to delete it.",
    "Şu anki rengi kaydet": "Save current color", "Özel renk ve seçenekler": "Custom color & options",
    "Uygula": "Apply", "Renk seç…": "Pick color…", "Renk seç": "Pick color", "Renk kodu": "Color code",
    "Tema seçince Windows vurgu rengini de değiştir": "Also change the Windows accent color",
    "görev çubuğu, Başlat, pencere başlıkları": "taskbar, Start, title bars",
    "Tema seçince duvar kâğıdını da değiştir": "Also change the wallpaper",
    "Windows'u eski haline döndür": "Restore original Windows look",
    "Windows renkleri ve duvar kâğıdı eski haline döndü.": "Windows colors and wallpaper restored.",
    "Geri dönülecek yedek yok (henüz tema uygulanmamış).": "Nothing to restore yet (no theme applied).",
    "Kendi temam": "My theme", "Tema adı:": "Theme name:", "Windows renkleri": "Windows colors",
    "duvar kâğıdı": "wallpaper",
    # efektler
    "Efektler program açıkken çalışır. Program kapanınca ışıklar seçili renkte sabit kalır.":
        "Effects run while the app is open. When you close it, the lights stay on the selected color.",
    "Canlı önizleme": "Live preview", "Efekt": "Effect", "Sabit": "Static", "Nefes": "Breathing",
    "Renk döngüsü": "Color cycle", "Hız": "Speed", "yavaş ← → hızlı": "slow ← → fast",
    "Renk döngüsü hazır temaları ve kendi temalarını sırayla gezer. Koyu renklerde fan ışıkları kademeli değişebilir; bu LED'lerin sınırı.":
        "Color cycle steps through the built-in themes and your own. With dark colors fan LEDs may change in steps; that is a hardware limit.",
    "Işıklar sabit.": "Lights are static.", "Nefes efekti: ışıklar yavaşça sönüp parlıyor.": "Breathing: the lights slowly dim and glow.",
    "Renk döngüsü: temalar arasında yumuşak geçiş.": "Color cycle: smooth fades between themes.",
    "Parlaklık": "Brightness", "Genel ışık": "Overall light",
    "%  — tüm cihazları birlikte kısar, renk ayarlarını bozmaz": "%  — dims every device together without changing color tuning",
    "Tüm ışıkları kapat": "Turn off all lights", "Işıklar kapatıldı.": "Lights turned off.", "Işıklar açıldı.": "Lights turned on.",
    "Koyu temaya geçince ışıkları kıs (gece modu)": "Dim the lights in dark mode (night mode)",
    "Otomatik açık/koyu tema ile birlikte çalışır": "works with automatic light/dark theme",
    "Gece ışığı": "Night light",
    # windows
    "Windows görünümü": "Windows appearance",
    "Kişiselleştirme Merkezi'ndeki ayarların hepsi burada.": "All your Windows personalization in one place.",
    "Görünüm": "Appearance", "Tema": "Theme", "Koyu": "Dark", "Açık": "Light", "Görev çubuğu": "Taskbar",
    "Ortada": "Center", "Solda": "Left", "Şeffaflık efektleri": "Transparency effects",
    "Vurgu rengi: Başlat ve görev çubuğu": "Accent color on Start and taskbar",
    "Vurgu rengi: pencere başlıkları ve kenarlıkları": "Accent color on title bars and borders",
    "Vurgu rengi yerleri ayarlandı": "Accent color places updated",
    "Koyu tema": "Dark mode", "Açık tema (vurgu rengi görev çubuğunda koyu temada görünür)":
        "Light mode (the taskbar shows the accent color only in dark mode)",
    "Duvar kâğıdı": "Wallpaper", "Kendi duvar kâğıdımı seç…": "Choose my own wallpaper…",
    "Duvar kâğıdı seç": "Choose wallpaper", "Duvar kâğıdı değişti": "Wallpaper changed", "Yerleşim": "Fit",
    "Doldur": "Fill", "Sığdır": "Fit", "Uzat": "Stretch", "Döşe": "Tile", "Ortala": "Center", "Yay": "Span",
    "Ekran": "Display",
    "Monitör parlaklığı DDC/CI ile ayarlanır (monitör menüsünde DDC/CI açık olmalı).":
        "Monitor brightness uses DDC/CI (DDC/CI must be enabled in your monitor's menu).",
    "Araçlar": "Tools", "Gezgini yeniden başlat": "Restart Explorer", "Gezgin yeniden başlatıldı": "Explorer restarted",
    "Gezgin yeniden başlatılınca görev çubuğu bir an kaybolup geri gelir; açık pencereler kapanmaz.":
        "Restarting Explorer makes the taskbar blink for a moment; open windows stay open.",
    "Resimler": "Images", "Tüm dosyalar": "All files",
    # otomatik
    "Bunlar program kapalıyken de çalışır.": "These keep working even when the app is closed.",
    "Otomatik açık / koyu tema": "Automatic light / dark theme",
    "Oyun ya da tam ekran uygulama açıkken geçiş bekler (en fazla 2 saat).":
        "Waits while a game or full-screen app is running (up to 2 hours).",
    "Otomatik geçiş": "Automatic switching", "Gün doğumu / batımına göre": "Follow sunrise / sunset",
    "Şehir": "City", "Kendi saatlerim:  Açık": "My own times:  Light", "Saatleri kaydet": "Save times",
    "Otomatik tema kapalı": "Automatic theme off", "Saat SS:DD biçiminde olmalı (ör. 07:30)": "Use HH:MM format (e.g. 07:30)",
    "Geçişte değişenler": "What changes on switch",
    "Geçişte o temaya ait ayarlar da uygulanır. “Şimdikini kaydet” için önce Windows'ta istediğin gibi ayarla, sonra kaydet.":
        "That theme's settings are applied on switch too. For “Save current”, set it up in Windows first, then save.",
    "Açık tema duvar kâğıdı": "Light mode wallpaper", "Koyu tema duvar kâğıdı": "Dark mode wallpaper",
    "Açık tema parlaklığı": "Light mode brightness", "Koyu tema parlaklığı": "Dark mode brightness",
    "Seç…": "Choose…", "Temizle": "Clear", "değişmesin": "unchanged", "Şimdiki parlaklığı kullan": "Use current brightness",
    "Kaydedildi.": "Saved.",
    "Windows açılışı": "Windows startup",
    "Bilgisayar açılınca ışıkları ve parlaklığı uygula": "Apply lights and brightness when Windows starts",
    "pencere açılmadan, arka planda": "in the background, no window",
    "Masaüstüne kısayol oluştur": "Create desktop shortcut", "Masaüstüne kısayol oluşturuldu.": "Desktop shortcut created.",
    "Kişiselleştirme Merkezi": "Personalization Center",
    "Aynı ayarları değiştiren iki program çakışmasın diye kapalı tutulur. Program silinmez, istersen geri açarsın.":
        "Kept closed so two apps don't fight over the same settings. Nothing is deleted; you can turn it back on.",
    "Kontrol ediliyor…": "Checking…", "Kapat ve açılışta başlatma": "Close it and don't start at login",
    "Açılışta yeniden etkinleştir": "Re-enable at login",
    "Kişiselleştirme Merkezi kapatıldı, açılışta başlamayacak.": "Personalization Center closed and won't start at login.",
    "Kişiselleştirme Merkezi açılışta yeniden başlayacak.": "Personalization Center will start at login again.",
    "ÇALIŞIYOR": "RUNNING", "kapalı": "off", "açık": "on", "başlıyor": "starts", "başlamıyor (devre dışı)": "doesn't start (disabled)",
    "açılışta başlatma kaydı bulunamadı": "no startup entry found",
    # cihaz
    "Renk eşitleme": "Color matching",
    "Aynı renk her cihazda aynı görünsün diye. Ayarlar her renk için ayrı saklanır.":
        "So the same color looks the same on every device. Settings are saved per color.",
    "Genel ışık şiddeti": "Overall intensity", "Kırmızı gücü": "Red strength", "Yeşil gücü": "Green strength",
    "Mavi gücü": "Blue strength", "Gama": "Gamma", "Fazla turuncu/kırmızıysa azalt": "Lower it if too orange/red",
    "Sarı görünürse azalt": "Lower it if it looks yellow", "Pembe görünürse azalt": "Lower it if it looks pink",
    "Koyu tonlar fazla parlaksa büyüt": "Raise it if dark shades are too bright",
    "Bu cihazı varsayılana döndür": "Reset this device", "Cihaz yok": "No devices",
    "Bölge ayarı (her bağlantı ayrı, 1.00 = cihaz ayarıyla aynı)": "Zone tuning (each header separately, 1.00 = same as device)",
    "LED başına ayar  (Canlılık: solgunluğu/grimsiliği giderir)": "Per-LED tuning  (Vividness removes a washed-out/greyish look)",
    "Kırmızı": "Red", "Yeşil": "Green", "Mavi": "Blue", "Canlılık": "Vividness",
    "Işıklı cihazlarına ulaşmak için OpenRGB gerekiyor.": "OpenRGB is needed to reach your RGB devices.",
    "1) OpenRGB'yi indirip kur.   2) OpenRGB'de Settings → SDK Server → Start Server.   3) Bu program kendiliğinden bağlanır.":
        "1) Download and install OpenRGB.   2) In OpenRGB: Settings → SDK Server → Start Server.   3) This app connects by itself.",
    "OpenRGB'yi indir": "Get OpenRGB",
    "● OpenRGB bağlı": "● OpenRGB connected", "● OpenRGB bulunamadı — indirmek için tıkla": "● OpenRGB not found — click to download",
    "OpenRGB bulunamadı — ışıklar olmadan çalışıyorum. OpenRGB açılınca kendim bağlanırım.":
        "OpenRGB not found — running without lights. I'll connect as soon as OpenRGB starts.",
    "Bağlantı koptu, yeniden bağlanıyor…": "Connection lost, reconnecting…",
    "Dil değişikliği için program yeniden başlıyor…": "Restarting the app to change the language…",
    "ortada": "centered", "solda": "left",
    "Bilgisayar açılınca ışıklar ve parlaklık otomatik uygulanır.": "Lights and brightness are applied automatically when Windows starts.",
    "Windows başlangıç ayarlarını aç": "Open Windows startup settings",
}
EN_PATTERNS = [
    (r"Aktif tema: (.+)", "Active theme: {0}"), (r"Özel renk (.+)", "Custom color {0}"),
    (r"Efekt: (.+)", "Effect: {0}"), (r"Işık: %(\d+)", "Light: {0}%"), (r"Işık: (.+)", "Light: {0}"), (r"Şu an: (.+)", "Now: {0}"),
    (r"açılışta: (.+)", "at login: {0}"), (r"Tema: (.+?)  \(ışıklar(.*)\)", "Theme: {0}  (lights{1})"),
    (r"“(.+)” kaydedildi\.", "“{0}” saved."), (r"“(.+)” silindi\.", "“{0}” deleted."),
    (r"“(.+)” temasını sil", "Delete theme “{0}”"),
    (r"Bu cihaza giden değer: (.*)", "Sent to this device: {0}"), (r"Şu an ayarlanan renk: (.+)", "Tuning color: {0}"),
    (r"Monitör parlaklığı %(\d+) olarak kaydedildi\.", "Monitor brightness saved as {0}%."),
    (r"Monitör parlaklığı %(\d+)", "Monitor brightness {0}%"),
    (r"Otomatik tema açık: (.+) açık, (.+) koyu", "Automatic theme on: light at {0}, dark at {1}"),
    (r"(\d+) cihaz bulundu\.", "{0} device(s) found."),
    (r"(.+): bugün (.+) / (.+) — mevsime göre kendini günceller", "{0}: today {1} / {2} — follows the seasons"),
    (r"Şehir: (.+)", "City: {0}"), (r"Görev çubuğu (.+)", "Taskbar {0}"), (r"Şeffaflık (.+)", "Transparency {0}"),
    (r"Açılışta ışıkları uygulama: (.+)", "Apply lights at startup: {0}"), (r"Yerleşim: (.+)", "Fit: {0}"),
    (r"Hata: (.+)", "Error: {0}"), (r"Ayarların burada saklanır: (.+)", "Your settings are stored in: {0}"),
    (r"(.+) HATA", "{0} ERROR"),
]
LANG = {"v": "tr"}


def T(s):
    """Arayüz metnini seçili dile çevirir (Türkçe ise olduğu gibi döner)."""
    import re
    if LANG["v"] == "tr" or not isinstance(s, str) or not s:
        return s
    if s in EN:
        return EN[s]
    if "   ·   " in s:
        return "   ·   ".join(T(p) for p in s.split("   ·   "))
    for pat, tpl in EN_PATTERNS:
        m = re.fullmatch(pat, s, re.S)
        if m:
            parts = []
            for g in m.groups():
                if g.startswith(", "):  # ", Windows renkleri, duvar kâğıdı"
                    parts.append(", " + ", ".join(T(x) for x in g[2:].split(", ")))
                else:
                    parts.append(T(g) if g in EN else g)
            return tpl.format(*parts)
    return s


def detect_language(settings):
    if settings.get("dil") in ("tr", "en"):
        return settings["dil"]
    try:
        import ctypes
        if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x1F:
            return "tr"
        return "en"
    except Exception:
        return "tr"


def install_tk_translation(tk):
    """Tk'ye giden tüm 'text' seçeneklerini (etiket, düğme, tuval yazıları) çevirir."""
    if getattr(tk.Misc, "_tr_patched", False):
        return
    orig = tk.Misc._options

    def _options(self, cnf, kw=None):
        res = orig(self, cnf, kw)
        if LANG["v"] == "tr":
            return res
        out = list(res)
        for i in range(0, len(out) - 1, 2):
            if out[i] == "-text" and isinstance(out[i + 1], str):
                out[i + 1] = T(out[i + 1])
        return tuple(out)
    tk.Misc._options = _options
    tk.Misc._tr_patched = True


SUPPORT_URL = "https://github.com/yusufyigitdev/rgb-tema-merkezi#destek-ol"


def run_gui():
    import math
    import queue
    import threading
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

    LANG["v"] = detect_language(load_settings())
    install_tk_translation(tk)
    if "--bekle" in sys.argv:
        time.sleep(1.5)  # dil degisikliginden sonra eski pencerenin kapanmasini bekle
    lock = single_instance()
    if lock is None:
        r = tk.Tk(); r.withdraw()
        messagebox.showinfo(T("RGB Tema Merkezi"), T("Program zaten açık. Görev çubuğundaki pencereye bak."))
        r.destroy()
        return
    mark_gui_running()  # arka plan yardimcisi pencereyi aninda gorsun (gui_running)

    try:
        start_bridges()
    except Exception as e:
        log_error("uretici kopruleri: " + repr(e))

    def _wake_bg():
        try:
            ensure_wake_task()
        except Exception as e:
            log_error("uyanis gorevi: " + repr(e))
        try:
            start_resident()
        except Exception as e:
            log_error("arka plan baslatma: " + repr(e))
    threading.Thread(target=_wake_bg, name="uyanis-gorevi", daemon=True).start()

    if os.environ.get("RGB_ARAYUZ") != "eski":
        try:  # Windows 11 (Fluent) arayuzu; yuklenemezse eski arayuz acilir
            import arayuz
        except Exception as e:
            log_error("yeni arayuz yuklenemedi, eski arayuz aciliyor: " + repr(e))
        else:
            arayuz.run(sys.modules[__name__], lock)
            return

    try:  # net (bulanik olmayan) yazilar
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    settings = load_settings()
    GUI_SETTINGS["obj"] = settings  # kaydederken arka planin yazdigi anahtarlari ezme
    root = tk.Tk()

    def tk_error(et, ev, tb):  # pencere icindeki bir tiklamada hata olursa program kapanmasin, kayda gecsin
        import traceback
        log_error("arayuz hatasi:\n" + "".join(traceback.format_exception(et, ev, tb)))
        try:
            set_status("Beklenmeyen bir hata oldu; ayrıntı hata kaydında.", error=True)
        except Exception:
            pass
    root.report_callback_exception = tk_error
    root.title(T("RGB Tema Merkezi"))
    S = max(1.0, root.winfo_fpixels("1i") / 96.0)

    def px(n):
        return int(round(n * S))

    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    W0, H0 = min(px(1320), sw - px(40)), min(px(900), sh - px(80))
    root.geometry("{}x{}+{}+{}".format(W0, H0, max(0, (sw - W0) // 2), max(0, (sh - H0) // 2 - px(20))))
    root.minsize(px(1040), px(680))
    root.withdraw()

    # ------------------------------------------------------------------ renkler
    BG, PANEL, PANEL2, BORDER = "#0E1016", "#151821", "#1C202B", "#2A3040"
    TEXT, MUTED, DIM = "#E9EBF1", "#8B92A5", "#5C6375"
    F_TITLE = ("Segoe UI Semibold", 19)
    F_H = ("Segoe UI Semibold", 12)
    F_B = ("Segoe UI", 10)
    F_BB = ("Segoe UI Semibold", 10)
    F_S = ("Segoe UI", 9)
    root.configure(bg=BG)

    def mix(a, b, t):
        t = max(0.0, min(1.0, t))
        ra, rb = hex_to_rgb(a), hex_to_rgb(b)
        return rgb_to_hex(tuple(int(round(x + (y - x) * t)) for x, y in zip(ra, rb)))

    def lum(h):
        r, g, b = hex_to_rgb(h)
        return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255

    def on_color(h):
        return "#0E1016" if lum(h) > 0.55 else "#FFFFFF"

    def ease(t):
        return 1 - (1 - t) ** 3

    def rr(x1, y1, x2, y2, r):
        r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]

    def ch(x1, y1, x2, y2, c):
        """Pah kirilmis (kosesi kesik) dikdortgen: uygulamanin imza bicimi, logodaki altigenden."""
        c = max(0, min(c, (x2 - x1) / 2, (y2 - y1) / 2))
        return [x1 + c, y1, x2, y1, x2, y2 - c, x2 - c, y2, x1, y2, x1, y1 + c]

    ui = {"accent": settings["hedef"], "acc_from": settings["hedef"], "acc_to": settings["hedef"]}
    accent_listeners = []
    anims = {}

    def ACC():
        return ui["accent"]

    def animate(key, ms, step, done=None):
        """step(t) 0..1 arasi; ayni anahtardaki eski animasyon iptal olur."""
        if key in anims:
            try:
                root.after_cancel(anims[key])
            except Exception:
                pass
        start = time.perf_counter()

        def tick():
            t = min(1.0, (time.perf_counter() - start) * 1000.0 / ms)
            try:
                step(t)
            except tk.TclError:
                anims.pop(key, None)
                return
            if t < 1.0:
                anims[key] = root.after(15, tick)
            else:
                anims.pop(key, None)
                if done:
                    done()
        tick()

    def set_accent(new):
        if not new or new == ui["acc_to"]:
            return
        ui["acc_from"], ui["acc_to"] = ui["accent"], new

        def step(t):
            ui["accent"] = mix(ui["acc_from"], ui["acc_to"], ease(t))
            for fn in list(accent_listeners):
                try:
                    fn()
                except tk.TclError:
                    accent_listeners.remove(fn)
        animate("accent", 650, step)
        set_icon(new)

    icon_img = {"img": None}

    def set_icon(color):
        try:
            if os.path.exists(ICON_PATH):
                root.iconbitmap(default=ICON_PATH)
        except Exception:
            pass
        try:
            n = 32
            img = tk.PhotoImage(width=n, height=n)
            img.put(logo_pixels(n, color, BG))
            root.iconphoto(True, img)
            icon_img["img"] = img
        except Exception:
            pass
    set_icon(settings["hedef"])

    # ------------------------------------------------------------------ acilis animasyonu
    boot_res = {"client": None, "err": None, "done": False}

    def boot_connect():
        try:
            boot_res["client"] = connect(retries=3)
        except Exception as e:
            boot_res["err"] = e
        boot_res["done"] = True
    threading.Thread(target=boot_connect, name="acilis-baglanti", daemon=True).start()

    KEY = "#010203"
    SW_, SH_ = px(620), px(400)
    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    splash.geometry("{}x{}+{}+{}".format(SW_, SH_, (sw - SW_) // 2, (sh - SH_) // 2 - px(20)))
    try:
        splash.attributes("-topmost", True)
        splash.attributes("-transparentcolor", KEY)
        cut_bg = KEY
    except tk.TclError:
        cut_bg = BG
    try:
        splash.attributes("-alpha", 0.0)
    except tk.TclError:
        pass
    sc = tk.Canvas(splash, width=SW_, height=SH_, bg=cut_bg, highlightthickness=0, cursor="hand2")
    sc.pack(fill="both", expand=True)
    acc0 = settings["hedef"]
    C = px(26)
    sc.create_polygon(ch(1, 1, SW_ - 1, SH_ - 1, C), fill=BG, outline=_mixhex(BG, acc0, 0.35), width=1)
    sc.create_polygon(ch(px(8), px(8), SW_ - px(8), SH_ - px(8), C - px(5)), fill="", outline=_mixhex(BG, acc0, 0.10))
    import random
    rnd = random.Random(7)
    parts = [(rnd.random(), rnd.random(), rnd.uniform(0.3, 1.0), rnd.uniform(0, 6.28)) for _ in range(34)]
    LX, LY, LS = SW_ / 2, SH_ * 0.38, px(66)
    word = T("RGB TEMA MERKEZİ")
    wf = tkfont.Font(root=root, family="Segoe UI Semibold", size=20)
    spacing = px(7)
    widths = [wf.measure(ch_) for ch_ in word]
    total_w = sum(widths) + spacing * (len(word) - 1)
    letters = []
    x = SW_ / 2 - total_w / 2
    for ch_, w_ in zip(word, widths):
        letters.append(sc.create_text(x + w_ / 2, SH_ * 0.70, text=ch_, font=wf, fill=BG))
        x += w_ + spacing
    tagline = sc.create_text(SW_ / 2, SH_ * 0.79, text="ışık  ·  renk  ·  düzen", font=F_B, fill=BG)
    boot_txt = sc.create_text(SW_ / 2, SH_ - px(30), text="", font=F_S, fill=BG)
    bar_bg = sc.create_line(SW_ / 2 - px(70), SH_ - px(48), SW_ / 2 + px(70), SH_ - px(48),
                            fill=_mixhex(BG, BORDER, 1.0), width=px(2), capstyle="round")
    bar_fg = sc.create_line(0, 0, 0, 0, fill=acc0, width=px(2), capstyle="round")
    sp = {"t0": time.perf_counter(), "skip": False, "phase": "in"}
    END = 2.75
    done_var = tk.BooleanVar(value=False)

    def seg(t, a, b):
        return max(0.0, min(1.0, (t - a) / (b - a)))

    def splash_frame():
        t = time.perf_counter() - sp["t0"]
        if sp["skip"]:
            t = max(t, END)
        try:
            splash.attributes("-alpha", min(1.0, t / 0.25))
        except tk.TclError:
            pass
        sc.delete("fx")
        for (px0, py0, sz, ph) in parts:  # yavasca suzulen isik parcaciklari
            x = SW_ * (0.08 + 0.84 * px0) + px(10) * math.sin(t * 0.7 + ph)
            y = SH_ * (0.1 + 0.8 * ((py0 - t * 0.03 * sz) % 1.0))
            a = 0.25 * sz * min(1.0, t / 0.8) * (0.6 + 0.4 * math.sin(t * 2 + ph))
            r = px(1.6) * sz
            sc.create_oval(x - r, y - r, x + r, y + r, width=0, fill=_mixhex(BG, acc0, a), tags="fx")
        pulse = seg(t, 1.45, 2.35)
        if 0 < pulse < 1:
            r = LS * (0.3 + 1.6 * _ease_out(pulse))
            sc.create_polygon(hex_points(LX, LY, r), fill="", width=px(2),
                              outline=_mixhex(BG, acc0, 0.6 * (1 - pulse)), tags="fx")
        draw_logo(sc, LX, LY, LS, acc0, BG, tag="splashlogo",
                  p_hex=_ease_out(seg(t, 0.15, 0.95)), p_ring=seg(t, 0.55, 1.5),
                  p_core=seg(t, 1.35, 1.75), spin=0.0, glow=1.0)
        for i, it in enumerate(letters):
            f = _ease_out(seg(t, 1.55 + i * 0.035, 1.95 + i * 0.035))
            sc.itemconfig(it, fill=_mixhex(BG, TEXT, f))
            sc.coords(it, sc.coords(it)[0], SH_ * 0.70 + px(10) * (1 - f))
        sc.itemconfig(tagline, fill=_mixhex(BG, MUTED, seg(t, 2.05, 2.45)))
        ready = boot_res["done"]
        msg = ("Hazır" if boot_res["client"] else "OpenRGB bulunamadı") if ready else "Işıklara bağlanılıyor…"
        sc.itemconfig(boot_txt, text=msg, fill=_mixhex(BG, DIM, seg(t, 0.4, 0.9)))
        prog = min(seg(t, 0.2, END), 1.0 if ready else 0.85)
        sc.coords(bar_fg, SW_ / 2 - px(70), SH_ - px(48), SW_ / 2 - px(70) + px(140) * prog, SH_ - px(48))
        for it in (bar_bg, bar_fg):
            sc.tag_raise(it)
        if t >= END and ready:
            done_var.set(True)
            return
        splash.after(16, splash_frame)

    sc.bind("<Button-1>", lambda e: sp.update(skip=True))
    splash_frame()
    root.wait_variable(done_var)

    def finish_intro():
        """Acilis ekrani kaybolurken ana pencere belirir."""
        try:
            root.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        root.deiconify()
        start = time.perf_counter()

        def step():
            f = min(1.0, (time.perf_counter() - start) / 0.35)
            try:
                splash.attributes("-alpha", 1.0 - f)
                root.attributes("-alpha", _ease_out(f))
            except tk.TclError:
                pass
            if f < 1.0:
                root.after(15, step)
            else:
                splash.destroy()
        step()

    # ------------------------------------------------------------------ ttk stili
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure(".", background=BG, foreground=TEXT, font=F_B, bordercolor=BORDER,
                 fieldbackground=PANEL2, troughcolor=PANEL2, lightcolor=PANEL2, darkcolor=PANEL2)
    st.configure("TFrame", background=PANEL)
    st.configure("Bg.TFrame", background=BG)
    st.configure("TLabel", background=PANEL, foreground=TEXT)
    st.configure("Muted.TLabel", background=PANEL, foreground=MUTED, font=F_S)
    st.configure("TEntry", fieldbackground=PANEL2, foreground=TEXT, insertcolor=TEXT, padding=4)
    st.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2, foreground=TEXT,
                 arrowcolor=TEXT, padding=3)
    st.map("TCombobox", fieldbackground=[("readonly", PANEL2)], foreground=[("readonly", TEXT)],
           selectbackground=[("readonly", PANEL2)], selectforeground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.background", PANEL2)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    st.configure("TNotebook", background=PANEL, borderwidth=0, tabmargins=(0, 0, 0, 0))
    st.configure("TNotebook.Tab", background=PANEL2, foreground=MUTED, padding=(px(12), px(6)),
                 borderwidth=0, font=F_S)
    st.map("TNotebook.Tab", background=[("selected", BORDER)], foreground=[("selected", TEXT)])
    st.configure("Vertical.TScrollbar", background=PANEL2, troughcolor=PANEL, arrowcolor=MUTED,
                 bordercolor=PANEL, gripcount=0)

    def dark_scale(parent, from_=0.0, to=1.0, resolution=0.01, length=200, variable=None,
                   command=None, showvalue=True, **_):
        return Slider(parent, from_, to, resolution, length, variable, command, showvalue)

    # ------------------------------------------------------------------ ozel bilesenler
    font_cache = {}

    def fnt(spec):
        if spec not in font_cache:
            font_cache[spec] = tkfont.Font(root=root, font=spec)
        return font_cache[spec]

    class Toggle(tk.Canvas):
        def __init__(self, parent, var, command=None, bg=PANEL):
            self.w, self.h = px(44), px(24)
            super().__init__(parent, width=self.w, height=self.h, bg=bg, highlightthickness=0,
                             cursor="hand2")
            self.var, self.command = var, command
            self.pos = 1.0 if var.get() else 0.0
            self.track = self.create_polygon(rr(1, 1, self.w - 1, self.h - 1, self.h / 2), smooth=True)
            self.knob = self.create_oval(0, 0, 0, 0, width=0)
            self.bind("<Button-1>", self.click)
            accent_listeners.append(self.draw)
            self.draw()

        def draw(self):
            col = mix(BORDER, ACC(), self.pos)
            self.itemconfig(self.track, fill=col, outline="")
            p = px(3)
            d = self.h - 2 * p
            x = p + (self.w - 2 * p - d) * self.pos
            self.coords(self.knob, x, p, x + d, p + d)
            self.itemconfig(self.knob, fill="#11141B" if (self.pos > 0.5 and lum(col) > 0.6) else "#F4F6FA")

        def click(self, _=None):
            self.var.set(not self.var.get())
            self.slide()
            if self.command:
                self.command()

        def slide(self):
            target = 1.0 if self.var.get() else 0.0
            start = self.pos

            def step(t):
                self.pos = start + (target - start) * ease(t)
                self.draw()
            animate(("tg", id(self)), 200, step)

    class Pill(tk.Canvas):
        def __init__(self, parent, text, command=None, kind="ghost", bg=PANEL, width=None):
            f = fnt(F_BB if kind == "accent" else F_B)
            text = T(text)
            self.w = width or f.measure(text) + px(30)
            self.h = px(32)
            super().__init__(parent, width=self.w, height=self.h, bg=bg, highlightthickness=0,
                             cursor="hand2")
            self.kind, self.command, self.hov, self.text = kind, command, 0.0, text
            self.body = self.create_polygon(ch(1, 1, self.w - 1, self.h - 1, px(9)), smooth=False, width=1)
            self.label = self.create_text(self.w / 2, self.h / 2, text=text,
                                          font=F_BB if kind == "accent" else F_B)
            self.bind("<Enter>", lambda e: self.hover(1.0))
            self.bind("<Leave>", lambda e: self.hover(0.0))
            self.bind("<ButtonPress-1>", self.press)
            self.bind("<ButtonRelease-1>", self.release)
            accent_listeners.append(self.draw)
            self.draw()

        def draw(self):
            if self.kind == "accent":
                base = ACC()
                fill = mix(base, "#FFFFFF", 0.18 * self.hov)
                self.itemconfig(self.body, fill=fill, outline=fill)
                self.itemconfig(self.label, fill=on_color(base))
            else:
                fill = mix(PANEL2, BORDER, self.hov)
                self.itemconfig(self.body, fill=fill, outline=mix(BORDER, ACC(), 0.55 * self.hov))
                self.itemconfig(self.label, fill=TEXT)

        def hover(self, target):
            start = self.hov

            def step(t):
                self.hov = start + (target - start) * ease(t)
                self.draw()
            animate(("pill", id(self)), 140, step)

        def press(self, _=None):
            self.move(self.label, 0, 1)

        def release(self, e=None):
            self.move(self.label, 0, -1)
            if e is not None and 0 <= e.x <= self.w and 0 <= e.y <= self.h and self.command:
                self.command()

    class Segmented(tk.Canvas):
        def __init__(self, parent, options, var, command=None, bg=PANEL, seg_w=None):
            f = fnt(F_B)
            self.opts = options  # [(deger, yazi)]
            self.sw = seg_w or max(f.measure(T(t)) for _, t in options) + px(30)
            self.w, self.h = self.sw * len(options) + px(6), px(34)
            super().__init__(parent, width=self.w, height=self.h, bg=bg, highlightthickness=0,
                             cursor="hand2")
            self.var, self.command = var, command
            self.create_polygon(ch(0, 0, self.w, self.h, px(10)), smooth=False, fill=PANEL2, outline=BORDER)
            self.pos = float(self.index())
            self.hl = self.create_polygon(ch(0, 0, 1, 1, 1), smooth=False)
            self.labels = [self.create_text(px(3) + self.sw * (i + 0.5), self.h / 2, text=t, font=F_B)
                           for i, (_, t) in enumerate(options)]
            self.bind("<Button-1>", self.click)
            accent_listeners.append(self.draw)
            self.draw()

        def index(self):
            vals = [v for v, _ in self.opts]
            return vals.index(self.var.get()) if self.var.get() in vals else 0

        def draw(self):
            x = px(3) + self.sw * self.pos
            self.coords(self.hl, *ch(x, px(3), x + self.sw, self.h - px(3), px(8)))
            self.itemconfig(self.hl, fill=ACC(), outline=ACC())
            for i, lab in enumerate(self.labels):
                near = max(0.0, 1.0 - abs(self.pos - i))
                self.itemconfig(lab, fill=mix(MUTED, on_color(ACC()), near))

        def click(self, e):
            i = int(max(0, min(len(self.opts) - 1, (e.x - px(3)) // self.sw)))
            self.select(self.opts[i][0], fire=True)

        def select(self, value, fire=False):
            self.var.set(value)
            start, target = self.pos, float(self.index())

            def step(t):
                self.pos = start + (target - start) * ease(t)
                self.draw()
            animate(("seg", id(self)), 260, step)
            if fire and self.command:
                self.command()

    class Slider(tk.Canvas):
        """Koyu temaya uygun, vurgu renginde dolan kaydirma cubugu."""

        def __init__(self, parent, frm, to, res, length, var, command, showvalue):
            self.frm, self.to, self.res = float(frm), float(to), float(res)
            self.var, self.command, self.show = var, command, showvalue
            self.L = length
            self.vw = px(48) if showvalue else 0
            self.w, self.h = length + self.vw, px(28)
            super().__init__(parent, width=self.w, height=self.h, bg=PANEL, highlightthickness=0,
                             cursor="hand2")
            self.pad = px(9)
            y = self.h / 2
            self.track = self.create_line(self.pad, y, self.L - self.pad, y, width=px(5), capstyle="round",
                                          fill=PANEL2)
            self.fill = self.create_line(self.pad, y, self.pad, y, width=px(5), capstyle="round")
            self.halo = self.create_oval(0, 0, 0, 0, width=0)
            self.knob = self.create_oval(0, 0, 0, 0, width=0, fill="#F4F6FA")
            self.txt = self.create_text(self.w - px(4), y, anchor="e", font=F_S, fill=TEXT)
            self.hov = 0.0
            self.bind("<Button-1>", self.drag)
            self.bind("<B1-Motion>", self.drag)
            self.bind("<Enter>", lambda e: self.hover(1.0))
            self.bind("<Leave>", lambda e: self.hover(0.0))
            self.bind("<MouseWheel>", self.wheel)
            if var is not None:
                var.trace_add("write", lambda *a: self.after_idle(self.draw))
            accent_listeners.append(self.draw)
            self.draw()

        def value(self):
            try:
                return float(self.var.get())
            except Exception:
                return self.frm

        def draw(self):
            v = self.value()
            span = (self.to - self.frm) or 1.0
            f = max(0.0, min(1.0, (v - self.frm) / span))
            x = self.pad + f * (self.L - 2 * self.pad)
            y = self.h / 2
            self.coords(self.fill, self.pad, y, x, y)
            self.itemconfig(self.fill, fill=ACC())
            r = px(7) + px(1.5) * self.hov
            hr = r + px(5) * self.hov
            self.coords(self.halo, x - hr, y - hr, x + hr, y + hr)
            self.itemconfig(self.halo, fill=mix(PANEL, ACC(), 0.35 * self.hov))
            self.coords(self.knob, x - r, y - r, x + r, y + r)
            if self.show:
                dec = 0 if self.res >= 1 else (1 if self.res >= 0.1 else 2)
                self.itemconfig(self.txt, text=("{:." + str(dec) + "f}").format(v))

        def set_value(self, v):
            v = max(min(self.frm, self.to), min(max(self.frm, self.to), v))
            v = round(round((v - self.frm) / self.res) * self.res + self.frm, 6)
            if isinstance(self.var, tk.IntVar):
                v = int(round(v))
            if abs(self.value() - v) < 1e-9:
                return
            self.var.set(v)
            self.draw()
            if self.command:
                self.command(str(v))

        def drag(self, e):
            f = (e.x - self.pad) / max(1, (self.L - 2 * self.pad))
            self.set_value(self.frm + max(0.0, min(1.0, f)) * (self.to - self.frm))

        def wheel(self, e):
            self.set_value(self.value() + (self.res if e.delta > 0 else -self.res))
            return "break"

        def hover(self, target):
            start = self.hov

            def step(t):
                self.hov = start + (target - start) * ease(t)
                self.draw()
            animate(("sl", id(self)), 140, step)

    class ThemeCard(tk.Canvas):
        def __init__(self, parent, name, led, acc, command, menu=None):
            self.w, self.h = px(150), px(108)
            super().__init__(parent, width=self.w, height=self.h, bg=PANEL, highlightthickness=0,
                             cursor="hand2")
            self.name, self.led, self.acc, self.command = name, led, acc, command
            self.hov, self.sel = 0.0, 0.0
            self.body = self.create_polygon(ch(2, 2, self.w - 2, self.h - 2, px(14)), smooth=False, width=1)
            self.orbs = [self.create_polygon(0, 0, 0, 0, 0, 0, width=0) for _ in range(7)]
            self.dot = self.create_polygon(0, 0, 0, 0, 0, 0, width=0)
            self.title = self.create_text(self.w / 2, self.h - px(17), text=tr_ad(name) if led else name,
                                          font=F_S, fill=TEXT)
            self.bind("<Enter>", lambda e: self.hover(1.0))
            self.bind("<Leave>", lambda e: self.hover(0.0))
            self.bind("<Button-1>", lambda e: command())
            if menu:
                self.bind("<Button-3>", lambda e: menu(e, self))
            self.draw()

        def draw(self):
            card = mix(PANEL2, "#232836", self.hov * 0.6)
            outline = mix(mix(BORDER, MUTED, self.hov * 0.5), self.led or ACC(), self.sel)
            self.itemconfig(self.body, fill=card, outline=outline, width=1 + int(round(self.sel * px(1.5))))
            cx, cy = self.w / 2, self.h * 0.40
            if self.led:
                grow = 1.0 + 0.14 * self.hov + 0.06 * self.sel
                n = len(self.orbs)
                for i, o in enumerate(self.orbs):
                    k = i / (n - 1)
                    r = px(36 - 24 * k) * grow
                    self.coords(o, *hex_points(cx, cy, r, rot=-90 + 30 * self.hov * (1 - k)))
                    self.itemconfig(o, fill=mix(card, self.led, 0.10 + 0.9 * k ** 1.6))
                self.coords(self.dot, *hex_points(self.w - px(16), px(16), px(5)))
                self.itemconfig(self.dot, fill=self.acc)
            else:
                for o in self.orbs:
                    self.coords(o, 0, 0, 0, 0, 0, 0)
                r = px(18) * (1.0 + 0.1 * self.hov)
                self.coords(self.orbs[0], *hex_points(cx, cy, r, rot=-90 + 60 * self.hov))
                self.itemconfig(self.orbs[0], fill=mix(card, ACC(), 0.25 + 0.35 * self.hov))
                self.delete("plus")
                self.create_text(cx, cy - 1, text="+", font=("Segoe UI Semibold", 16),
                                 fill=TEXT, tags="plus")

        def hover(self, target):
            start = self.hov

            def step(t):
                self.hov = start + (target - start) * ease(t)
                self.draw()
            animate(("card", id(self)), 160, step)

        def set_selected(self, on):
            start, target = self.sel, 1.0 if on else 0.0
            if abs(start - target) < 0.01:
                return

            def step(t):
                self.sel = start + (target - start) * ease(t)
                self.draw()
            animate(("csel", id(self)), 300, step)

    def card(parent, title, subtitle=None):
        """Yuvarlak koseli panel: baslik + icerik cercevesi doner."""
        outer = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
        inner = tk.Frame(outer, bg=PANEL, padx=px(18), pady=px(14))
        inner.pack(fill="both", expand=True)
        th_ = tk.Frame(inner, bg=PANEL)
        th_.pack(anchor="w", fill="x")
        mk = tk.Canvas(th_, width=px(16), height=px(16), bg=PANEL, highlightthickness=0)
        mk.pack(side="left", padx=(0, px(8)))
        hx = mk.create_polygon(*hex_points(px(8), px(8), px(6.5)), fill="", width=max(1, px(1.6)))
        dt = mk.create_oval(px(5.5), px(5.5), px(10.5), px(10.5), width=0)

        def recolor_mk(mk=mk, hx=hx, dt=dt):
            mk.itemconfig(hx, outline=ACC())
            mk.itemconfig(dt, fill=ACC())
        accent_listeners.append(recolor_mk)
        recolor_mk()
        tk.Label(th_, text=title, font=F_H, bg=PANEL, fg=TEXT).pack(side="left")
        if subtitle:
            tk.Label(inner, text=subtitle, font=F_S, bg=PANEL, fg=MUTED, justify="left",
                     wraplength=px(900)).pack(anchor="w", pady=(px(2), 0))
        body = tk.Frame(inner, bg=PANEL)
        body.pack(fill="both", expand=True, pady=(px(10), 0))
        return outer, body

    def row(parent, pady=4):
        f = tk.Frame(parent, bg=PANEL)
        f.pack(fill="x", pady=(px(pady), 0))
        return f

    def lbl(parent, text, muted=False, font=None, **kw):
        return tk.Label(parent, text=text, bg=PANEL, fg=MUTED if muted else TEXT,
                        font=font or (F_S if muted else F_B), **kw)

    def toggle_row(parent, text, var, command, hint=None):
        f = row(parent, 6)
        Toggle(f, var, command).pack(side="left")
        lbl(f, text).pack(side="left", padx=(px(10), 0))
        if hint:
            lbl(f, hint, muted=True).pack(side="left", padx=(px(8), 0))
        return f

    # ------------------------------------------------------------------ isik motoru (ayri is parcacigi)
    slock = threading.RLock()
    eng = {"mode": settings.get("efekt", "sabit"), "hiz": float(settings.get("efekt_hiz", 0.5)),
           "dirty": True, "prev": settings["hedef"], "stop": False, "preview": settings["hedef"],
           "connected": False, "reprepare": True}
    wake = threading.Event()
    outq = queue.Queue()

    def request_apply(prev=None):
        with slock:
            if prev:
                eng["prev"] = prev
            eng["dirty"] = True
        wake.set()

    def snapshot():
        keys = ("hedef", "cihazlar", "profiller", "isiklar_kapali", "genel_parlaklik",
                "gece_modu", "gece_kis", "gece_parlaklik", "ozel_temalar")
        with slock:
            return json.loads(json.dumps({k: settings[k] for k in keys if k in settings}))

    def engine():
        client = None
        snap = None
        fade = None  # (baslangic, onceki_renk)
        t0 = time.perf_counter()
        last_post = 0.0
        last_static = 0.0
        sent_static = False
        while True:
            with slock:
                stop = eng["stop"]
                mode, hiz = eng["mode"], eng["hiz"]
                dirty = eng["dirty"]
                eng["dirty"] = False
                prev = eng["prev"]
            if dirty or snap is None:
                try:
                    snap = snapshot()
                except Exception:
                    snap = None
                    time.sleep(0.05)
                    continue
                if mode == "sabit" and prev and prev != snap["hedef"]:
                    fade = (time.perf_counter(), prev)
                with slock:
                    eng["prev"] = snap["hedef"]
                sent_static = False
            if stop:
                mode, fade = "sabit", None
            if client is None:
                try:
                    client = connect(retries=1)
                    for d in client.devices:
                        prepare_device(d)
                    with slock:
                        eng["connected"] = True
                    sent_static = False
                    outq.put(("cihazlar", list(client.devices)))
                except Exception:
                    with slock:
                        was = eng["connected"]
                        eng["connected"] = False
                    if was or not eng.get("uyardi"):
                        eng["uyardi"] = True
                        outq.put(("hata", "OpenRGB bulunamadı — ışıklar olmadan çalışıyorum. OpenRGB açılınca kendim bağlanırım."))
                    if stop:
                        return
                    wake.wait(3.0)
                    wake.clear()
                    continue
            now = time.perf_counter()
            target = snap["hedef"]
            scale = master_scale(snap)
            if mode == "sabit":
                if fade and now - fade[0] >= 0.7:
                    fade = None
                    sent_static = False
                if not fade and sent_static:
                    if stop:
                        break
                    if now - last_static < 30.0:
                        wake.wait(0.5)
                        wake.clear()
                        continue
                    # baska bir program (Razer Synapse vb.) rengi degistirmis olabilir: tazele
                    sent_static = False
                if fade:
                    s = ease((now - fade[0]) / 0.7)
                    a, b = fade[1], target

                    def out_fn(name, cal, a=a, b=b, s=s):
                        return lerp_rgb(color_out(snap, name, a), color_out(snap, name, b), s)
                    preview = mix(a, b, s)
                else:
                    out_fn = None
                    preview = target
                    sent_static = True
                    last_static = now
            elif mode == "nefes":
                period = 9.0 - 7.0 * hiz
                f = 0.18 + 0.82 * (0.5 - 0.5 * math.cos(2 * math.pi * (now - t0) / period))
                scale *= f
                out_fn = None
                preview = mix(BG, target, f)
            else:  # renk dongusu
                cols = [t[1] for t in all_themes(snap)]
                seg = 9.0 - 6.5 * hiz
                pos = ((now - t0) / seg) % len(cols)
                i = int(pos)
                frac = pos - i
                s = 0.0 if frac < 0.35 else ease((frac - 0.35) / 0.65)
                a, b = cols[i], cols[(i + 1) % len(cols)]

                def out_fn(name, cal, a=a, b=b, s=s):
                    return lerp_rgb(color_out(snap, name, a), color_out(snap, name, b), s)
                preview = mix(a, b, s)
            if scale <= 0.001:
                preview = BG
            with slock:
                eng["preview"] = preview
            try:
                results = apply_all(client, snap, out_fn=out_fn, scale=scale, log=False)
                bad = [r for r in results if r[2]]
                if bad:
                    raise bad[0][2]
            except Exception as e:
                log_error("isik motoru: " + repr(e))
                try:
                    client.disconnect()
                except Exception:
                    pass
                client = None
                sent_static = False
                with slock:
                    eng["connected"] = False
                outq.put(("hata", "Bağlantı koptu, yeniden bağlanıyor…"))
                time.sleep(1.0)
                continue
            if now - last_post > 0.25 or (mode == "sabit" and not fade):
                outq.put(("sonuc", results))
                last_post = now
            if stop and mode == "sabit" and not fade:
                break
            time.sleep(1.0 / 24)
        try:
            client.disconnect()
        except Exception:
            pass

    # ------------------------------------------------------------------ ana yerlesim
    root.grid_columnconfigure(1, weight=1)
    root.grid_rowconfigure(1, weight=1)

    # Ust bant: canli dalgalar
    HH = px(112)
    header = tk.Canvas(root, height=HH, bg=BG, highlightthickness=0)
    header.grid(row=0, column=0, columnspan=2, sticky="we")
    waves = []
    for k in range(3):
        waves.append([header.create_line(0, 0, 1, 1, smooth=True, width=w, capstyle="round")
                      for w in (px(14), px(7), px(2))])
    h_title = header.create_text(px(86), px(44), anchor="w", text="RGB Tema Merkezi", font=F_TITLE, fill=TEXT)
    h_sub = header.create_text(px(88), px(78), anchor="w", text="", font=F_B, fill=MUTED)
    h_chip = header.create_text(0, px(42), anchor="e", text="", font=F_BB, fill=TEXT)
    h_orb = [header.create_polygon(0, 0, 0, 0, 0, 0, width=0) for _ in range(4)]

    def header_frame():
        if not root.winfo_exists():
            return
        if root.state() != "iconic":
            w = max(10, header.winfo_width())
            t = time.perf_counter()
            col = ACC()
            for k, lines in enumerate(waves):
                amp = px(14 + 6 * k)
                freq = (1.6 + 0.7 * k) * math.pi / w
                sp = 0.6 + 0.35 * k
                base = HH * (0.58 + 0.1 * k)
                pts = []
                for i in range(0, 41):
                    x = w * i / 40
                    fade_in = min(1.0, max(0.15, (x - w * 0.18) / (w * 0.35)))
                    y = base + amp * fade_in * math.sin(x * freq + t * sp + k * 1.7) \
                        + amp * 0.35 * math.sin(x * freq * 2.3 - t * sp * 1.3)
                    pts += [x, y]
                for j, line in enumerate(lines):
                    header.coords(line, *pts)
                    header.itemconfig(line, fill=mix(BG, col, (0.06, 0.16, 0.55)[j] * (1 - 0.22 * k)))
            with slock:
                pv = eng["preview"]
            cx, cy = w - px(46), px(42)
            for i, o in enumerate(h_orb):
                r = px(19 - 4 * i) * (1 + 0.04 * math.sin(t * 2.2))
                header.coords(o, *hex_points(cx, cy, r, rot=-90 + (t * 12 if i == 0 else 0)))
                header.itemconfig(o, fill=mix(BG, pv, (0.18, 0.35, 0.65, 1.0)[i]))
            header.coords(h_chip, cx - px(30), cy)
            draw_logo(header, px(46), px(58), px(25), col, BG, tag="hlogo",
                      spin=0.0, glow=0.75 + 0.25 * math.sin(t * 1.8))
            for it in (h_title, h_sub, h_chip):
                header.tag_raise(it)
            for o in h_orb:
                header.tag_raise(o)
        root.after(40, header_frame)

    MODE_AD = {"sabit": "Sabit", "nefes": "Nefes", "dongu": "Renk döngüsü"}

    def update_header():
        tema = settings.get("tema")
        txt = "Aktif tema: {}".format(tr_ad(tema)) if tema else "Özel renk {}".format(settings["hedef"])
        g = int(round(master_scale(settings) * 100))
        txt += "   ·   Efekt: {}   ·   Işık: {}".format(MODE_AD.get(eng["mode"], ""),
                                                      "kapalı" if g == 0 else "%{}".format(g))
        header.itemconfig(h_sub, text=txt)

    # Sol menu
    SBW = px(220)
    side = tk.Canvas(root, width=SBW, bg=BG, highlightthickness=0)
    side.grid(row=1, column=0, sticky="ns")
    NAV = [("temalar", "◆", "Temalar"), ("efekt", "✦", "Işık efektleri"), ("windows", "▣", "Windows"),
           ("oto", "◷", "Otomatik & açılış"), ("cihaz", "⚙", "Cihaz ayarı")]
    NAV_Y0, NAV_H = px(14), px(46)
    nav_ind = side.create_polygon(ch(0, 0, 1, 1, 1), smooth=False)
    nav_bar = side.create_polygon(rr(0, 0, 1, 1, 1), smooth=True)
    nav_items = []
    for i, (key, ico, text) in enumerate(NAV):
        y = NAV_Y0 + i * NAV_H + NAV_H / 2
        a = y  # simge draw_nav icinde cizilir
        b = side.create_text(px(58), y, text=text, anchor="w", font=F_B, fill=MUTED)
        nav_items.append((key, a, b))
    nav = {"pos": 0.0, "cur": "temalar"}

    def nav_icon(key, cx, cy, col):
        """Menu simgeleri (cizgi ikonlar, logo diliyle)."""
        w = max(1, px(1.6))
        kw = dict(fill="", outline=col, width=w, tags="navico")
        if key == "temalar":  # mini logo: uc halka
            for i in range(3):
                a = math.radians(-90 + 120 * i)
                x, y, r = cx + px(3.2) * math.cos(a), cy + px(3.2) * math.sin(a), px(4.6)
                side.create_oval(x - r, y - r, x + r, y + r, **kw)
        elif key == "efekt":  # dalga
            pts = []
            for i in range(13):
                x = cx - px(8) + px(16) * i / 12
                pts += [x, cy + px(4.5) * math.sin(i / 12 * 2 * math.pi)]
            side.create_line(*pts, fill=col, width=w, smooth=True, tags="navico")
        elif key == "windows":  # dort pencere
            g, q = px(1.5), px(6.5)
            for dx in (-1, 1):
                for dy in (-1, 1):
                    x0 = cx + (g if dx > 0 else -g - q)
                    y0 = cy + (g if dy > 0 else -g - q)
                    side.create_rectangle(x0, y0, x0 + q, y0 + q, **kw)
        elif key == "oto":  # gunes/ay: yarisi dolu altigen
            side.create_polygon(*hex_points(cx, cy, px(8)), **kw)
            side.create_arc(cx - px(4.5), cy - px(4.5), cx + px(4.5), cy + px(4.5), start=90, extent=180,
                            style="pieslice", fill=col, outline=col, tags="navico")
        else:  # cihaz: kaydirma cubuklari
            for j, f in enumerate((0.3, 0.7, 0.45)):
                y = cy - px(5) + px(5) * j
                side.create_line(cx - px(8), y, cx + px(8), y, fill=col, width=w, tags="navico")
                x = cx - px(8) + px(16) * f
                side.create_oval(x - px(2.2), y - px(2.2), x + px(2.2), y + px(2.2), fill=col, outline=col,
                                 tags="navico")

    def draw_nav():
        y = NAV_Y0 + nav["pos"] * NAV_H
        side.coords(nav_ind, *ch(px(12), y + px(3), SBW - px(12), y + NAV_H - px(3), px(12)))
        side.itemconfig(nav_ind, fill=mix(BG, ACC(), 0.13), outline=mix(BG, ACC(), 0.28))
        side.coords(nav_bar, *rr(px(12), y + px(13), px(16), y + NAV_H - px(13), px(2)))
        side.itemconfig(nav_bar, fill=ACC(), outline=ACC())
        side.delete("navico")
        for i, (key, a, b) in enumerate(nav_items):
            near = max(0.0, 1.0 - abs(nav["pos"] - i))
            nav_icon(key, px(36), a, mix(MUTED, ACC(), near))
            side.itemconfig(b, fill=mix(MUTED, TEXT, near))
    accent_listeners.append(draw_nav)

    # cihaz durumlari (sol alt)
    dev_items = []
    devices = []

    def open_openrgb():
        import webbrowser
        webbrowser.open(OPENRGB_URL)

    def _safe(fn):
        try:
            fn()
        except Exception as e:
            log_error("{}: {}".format(getattr(fn, "__name__", "islem"), repr(e)))

    content = tk.Frame(root, bg=BG)
    content.grid(row=1, column=1, sticky="nsew", padx=(0, px(16)), pady=(0, px(6)))
    content.grid_rowconfigure(0, weight=1)
    content.grid_columnconfigure(0, weight=1)

    pages = {}

    def make_page(key):
        """Kaydirilabilir sayfa."""
        holder = tk.Frame(content, bg=BG)
        holder.grid(row=0, column=0, sticky="nsew")
        cv = tk.Canvas(holder, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(holder, orient="vertical", command=cv.yview)
        inner = tk.Frame(cv, bg=BG)
        win = cv.create_window(0, 0, window=inner, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)

        def on_conf(_=None):
            cv.configure(scrollregion=cv.bbox("all"))
            need = inner.winfo_reqheight() > cv.winfo_height()
            if need and not sb.winfo_ismapped():
                sb.pack(side="right", fill="y")
            elif not need and sb.winfo_ismapped():
                sb.pack_forget()
        inner.bind("<Configure>", on_conf)
        cv.bind("<Configure>", lambda e: (cv.itemconfig(win, width=e.width), on_conf()))
        holder.cv = cv
        pages[key] = holder
        return inner

    def on_wheel(e):
        holder = pages.get(nav["cur"])
        if holder is None:
            return
        w = root.winfo_containing(e.x_root, e.y_root)
        if w is None or str(w).startswith(str(side)):
            return
        if isinstance(w, (tk.Scale, Slider)):
            return
        cv = holder.cv
        if cv.bbox("all") and cv.bbox("all")[3] > cv.winfo_height():
            cv.yview_scroll(int(-e.delta / 120), "units")
    root.bind_all("<MouseWheel>", on_wheel)

    def show_page(key):
        idx = [k for k, _, _ in NAV].index(key)
        nav["cur"] = key
        pages[key].tkraise()
        start = nav["pos"]

        def step(t):
            nav["pos"] = start + (idx - start) * ease(t)
            draw_nav()
        animate("nav", 320, step)

    def side_click(e):
        i = int((e.y - NAV_Y0) // NAV_H)
        if 0 <= i < len(NAV):
            show_page(NAV[i][0])
    side.bind("<Button-1>", side_click)
    side.config(cursor="hand2")

    # Durum cubugu
    bar = tk.Frame(root, bg=BG)
    bar.grid(row=2, column=0, columnspan=2, sticky="we", padx=px(16), pady=(0, px(10)))
    status = tk.Label(bar, text="Hazır.", bg=BG, fg=MUTED, font=F_S, anchor="w")
    status.pack(side="left", fill="x", expand=True)
    conn_lbl = tk.Label(bar, text="", bg=BG, fg=MUTED, font=F_S)
    conn_lbl.pack(side="right")
    conn_lbl.bind("<Button-1>", lambda e: (None if eng.get("connected") else open_openrgb()))

    def set_status(text, error=False):
        status.config(text=text)
        hot = "#FF6B6B" if error else ACC()

        def step(t):
            status.config(fg=mix(hot, MUTED if not error else "#E07A7A", ease(t)))
        animate("status", 1600, step)

    def run_bg(fn, ok_text, *args, after=None):
        def work():
            try:
                res = fn(*args)
                root.after(0, lambda: set_status(ok_text))
                if after:
                    root.after(0, lambda: after(res))
            except Exception as e:
                log_error("{}: {}".format(getattr(fn, "__name__", "islem"), repr(e)))
                msg = "Hata: {}".format(e)
                root.after(0, lambda: set_status(msg, error=True))
        threading.Thread(target=work, name="arka-is", daemon=True).start()

    # ================================================================== SAYFA: TEMALAR
    p = make_page("temalar")
    hdr = tk.Frame(p, bg=BG)
    hdr.pack(fill="x", pady=(px(4), px(10)))
    tk.Label(hdr, text="Temalar", font=("Segoe UI Semibold", 15), bg=BG, fg=TEXT).pack(anchor="w")
    tk.Label(hdr, text="Bir temaya tıkla: ışıklar yumuşakça geçer, Windows vurgu rengi ve duvar kâğıdı da birlikte değişir.",
             font=F_S, bg=BG, fg=MUTED).pack(anchor="w")

    c1, b1 = card(p, "Hazır temalar")
    c1.pack(fill="x")
    grid1 = tk.Frame(b1, bg=PANEL)
    grid1.pack(anchor="w")
    c2, b2 = card(p, "Kendi temalarım", "Şu anki rengi tema olarak kaydet. Silmek için temaya sağ tıkla.")
    c2.pack(fill="x", pady=(px(12), 0))
    grid2 = tk.Frame(b2, bg=PANEL)
    grid2.pack(anchor="w")

    cards = {}
    win_var = tk.BooleanVar(value=settings.get("windows_renk", True))
    wall_var = tk.BooleanVar(value=settings.get("duvar_kagidi", True))

    def mark_selected():
        for (n, l), cw in cards.items():
            try:
                cw.set_selected(l == settings["hedef"] and settings.get("tema") in (None, n))
            except tk.TclError:
                pass

    def set_target(h, theme_name=None):
        try:
            rgb = hex_to_rgb(h)
        except ValueError as e:
            messagebox.showwarning("Renk kodu", str(e))
            return
        new = rgb_to_hex(rgb)
        with slock:
            prev = settings["hedef"]
            switch_profile(settings, new)
            settings["tema"] = theme_name
        hex_var.set(new)
        swatch.itemconfig(sw_item, fill=new)
        set_accent(new)
        build_tabs()
        mark_selected()
        update_header()
        request_apply(prev=prev)

    def apply_theme(name, led_hex, acc_hex):
        set_target(led_hex, name)
        jobs = []
        if win_var.get():
            jobs.append(("Windows renkleri", lambda: set_windows_accent(
                acc_hex, dark=not (settings.get("oto_tema") or settings.get("pil_koyu")), taskbar=settings.get("renk_gorev", True), titlebars=settings.get("renk_baslik", True))))
        wp = wallpaper_path(name)
        if wall_var.get() and os.path.exists(wp):
            jobs.append(("duvar kâğıdı", lambda: set_wallpaper(wp)))

        def work():
            msgs = []
            for title, fn in jobs:
                try:
                    fn()
                    msgs.append(title)
                except Exception as e:
                    log_error("{}: {}".format(title, repr(e)))
                    msgs.append(title + " HATA")
            root.after(0, lambda: set_status("Tema: {}  (ışıklar{})".format(
                tr_ad(name), (", " + ", ".join(msgs)) if msgs else "")))
        threading.Thread(target=work, name="arka-is", daemon=True).start()

    def card_menu(e, cw):
        m = tk.Menu(root, tearoff=0, bg=PANEL2, fg=TEXT, activebackground=BORDER, activeforeground=TEXT)
        m.add_command(label="“{}” temasını sil".format(cw.name), command=lambda: delete_custom(cw.name))
        m.tk_popup(e.x_root, e.y_root)

    def delete_custom(name):
        with slock:
            settings["ozel_temalar"] = [t for t in settings.get("ozel_temalar", []) if t["ad"] != name]
        save_settings(settings)
        build_cards()
        set_status("“{}” silindi.".format(name))

    def save_custom():
        name = simpledialog.askstring(T("Kendi temam"), T("Tema adı:"), parent=root)
        if not name or not name.strip():
            return
        name = name.strip()[:22]
        with slock:
            lst = [t for t in settings.get("ozel_temalar", []) if t["ad"] != name]
            lst.append({"ad": name, "led": settings["hedef"], "vurgu": accent_for(settings["hedef"])})
            settings["ozel_temalar"] = lst
            settings["tema"] = name
        save_settings(settings)
        build_cards()
        update_header()
        set_status("“{}” kaydedildi.".format(name))

    def build_cards():
        for g in (grid1, grid2):
            for w in g.winfo_children():
                w.destroy()
        cards.clear()
        per = 6
        for i, (name, led, acc) in enumerate(TEMALAR):
            cw = ThemeCard(grid1, name, led, acc, lambda n=name, l=led, a=acc: apply_theme(n, l, a))
            cw.grid(row=i // per, column=i % per, padx=px(5), pady=px(5))
            cards[(name, led)] = cw
        cust = settings.get("ozel_temalar", [])
        for i, t in enumerate(cust):
            cw = ThemeCard(grid2, t["ad"], t["led"], t["vurgu"],
                           lambda t=t: apply_theme(t["ad"], t["led"], t["vurgu"]), menu=card_menu)
            cw.grid(row=i // per, column=i % per, padx=px(5), pady=px(5))
            cards[(t["ad"], t["led"])] = cw
        add = ThemeCard(grid2, "Şu anki rengi kaydet", None, None, save_custom)
        n = len(cust)
        add.grid(row=n // per, column=n % per, padx=px(5), pady=px(5))
        mark_selected()

    c3, b3 = card(p, "Özel renk ve seçenekler")
    c3.pack(fill="x", pady=(px(12), px(8)))
    r = row(b3, 0)
    swatch = tk.Canvas(r, width=px(46), height=px(32), bg=PANEL, highlightthickness=0)
    sw_item = swatch.create_polygon(ch(1, 1, px(45), px(31), px(8)), smooth=False, fill=settings["hedef"],
                                    outline=BORDER)
    swatch.pack(side="left")
    hex_var = tk.StringVar(value=settings["hedef"])
    ttk.Entry(r, textvariable=hex_var, width=10, font=("Consolas", 11)).pack(side="left", padx=px(10))
    Pill(r, "Uygula", lambda: set_target(hex_var.get()), kind="accent").pack(side="left")

    def pick_color():
        res = colorchooser.askcolor(color=settings["hedef"], title=T("Renk seç"))
        if res and res[1]:
            set_target(res[1])
    Pill(r, "Renk seç…", pick_color).pack(side="left", padx=px(8))

    def save_opts():
        settings["windows_renk"] = win_var.get()
        settings["duvar_kagidi"] = wall_var.get()
    toggle_row(b3, "Tema seçince Windows vurgu rengini de değiştir", win_var, save_opts,
               "görev çubuğu, Başlat, pencere başlıkları")
    toggle_row(b3, "Tema seçince duvar kâğıdını da değiştir", wall_var, save_opts)
    r = row(b3, 10)

    def do_restore():
        if restore_windows():
            set_status("Windows renkleri ve duvar kâğıdı eski haline döndü.")
        else:
            set_status("Geri dönülecek yedek yok (henüz tema uygulanmamış).")
    Pill(r, "Windows'u eski haline döndür", do_restore).pack(side="left")

    # ================================================================== SAYFA: EFEKTLER
    p = make_page("efekt")
    hdr = tk.Frame(p, bg=BG)
    hdr.pack(fill="x", pady=(px(4), px(10)))
    tk.Label(hdr, text="Işık efektleri", font=("Segoe UI Semibold", 15), bg=BG, fg=TEXT).pack(anchor="w")
    tk.Label(hdr, text="Efektler program açıkken çalışır. Program kapanınca ışıklar seçili renkte sabit kalır.",
             font=F_S, bg=BG, fg=MUTED).pack(anchor="w")

    c, b = card(p, "Canlı önizleme")
    c.pack(fill="x")
    prev_cv = tk.Canvas(b, height=px(84), bg=PANEL, highlightthickness=0)
    prev_cv.pack(fill="x")
    pv_glow = [prev_cv.create_polygon(ch(0, 0, 1, 1, 1), smooth=False, width=0) for _ in range(4)]
    pv_text = prev_cv.create_text(0, 0, text="", font=F_BB)

    def preview_frame():
        if not root.winfo_exists():
            return
        if nav["cur"] == "efekt" and root.state() != "iconic":
            with slock:
                col = eng["preview"]
            w = max(20, prev_cv.winfo_width())
            h = px(84)
            for i, it in enumerate(pv_glow):
                inset = px(10) - i * px(3)
                prev_cv.coords(it, *ch(inset + i * px(6), inset + i * px(6), w - inset - i * px(6),
                                       h - inset - i * px(6), px(26 - 4 * i)))
                prev_cv.itemconfig(it, fill=mix(PANEL, col, (0.15, 0.35, 0.7, 1.0)[i]))
            prev_cv.coords(pv_text, w / 2, h / 2)
            prev_cv.itemconfig(pv_text, text=col.upper(), fill=on_color(col))
            for it in pv_glow:
                prev_cv.tag_raise(it)
            prev_cv.tag_raise(pv_text)
        root.after(50, preview_frame)

    c, b = card(p, "Efekt")
    c.pack(fill="x", pady=(px(12), 0))
    mode_var = tk.StringVar(value=eng["mode"])

    def set_mode():
        with slock:
            eng["mode"] = mode_var.get()
            settings["efekt"] = mode_var.get()
        request_apply()
        update_header()
        set_status({"sabit": "Işıklar sabit.", "nefes": "Nefes efekti: ışıklar yavaşça sönüp parlıyor.",
                    "dongu": "Renk döngüsü: temalar arasında yumuşak geçiş."}[mode_var.get()])
    Segmented(b, [("sabit", "Sabit"), ("nefes", "Nefes"), ("dongu", "Renk döngüsü")], mode_var,
              set_mode).pack(anchor="w")
    r = row(b, 12)
    lbl(r, "Hız", width=12, anchor="w").pack(side="left")
    hiz_var = tk.DoubleVar(value=eng["hiz"] * 100)

    def on_hiz(_=None):
        with slock:
            eng["hiz"] = hiz_var.get() / 100.0
            settings["efekt_hiz"] = eng["hiz"]
    dark_scale(r, from_=0, to=100, resolution=1, length=px(360), variable=hiz_var, command=on_hiz,
               showvalue=False).pack(side="left")
    lbl(r, "yavaş ← → hızlı", muted=True).pack(side="left", padx=px(10))
    lbl(b, "Renk döngüsü hazır temaları ve kendi temalarını sırayla gezer. "
           "Koyu renklerde fan ışıkları kademeli değişebilir; bu LED'lerin sınırı.", muted=True,
        wraplength=px(800), justify="left").pack(anchor="w", pady=(px(8), 0))

    c, b = card(p, "Parlaklık")
    c.pack(fill="x", pady=(px(12), 0))
    r = row(b, 0)
    lbl(r, "Genel ışık", width=12, anchor="w").pack(side="left")
    gp_var = tk.IntVar(value=int(round(float(settings.get("genel_parlaklik", 1.0)) * 100)))

    def on_gp(_=None):
        with slock:
            settings["genel_parlaklik"] = gp_var.get() / 100.0
        request_apply()
        update_header()
    dark_scale(r, from_=5, to=100, resolution=1, length=px(360), variable=gp_var, command=on_gp).pack(side="left")
    lbl(r, "%  — tüm cihazları birlikte kısar, renk ayarlarını bozmaz", muted=True).pack(side="left", padx=px(8))
    off_var = tk.BooleanVar(value=bool(settings.get("isiklar_kapali")))

    def on_off():
        with slock:
            settings["isiklar_kapali"] = off_var.get()
        request_apply()
        update_header()
        set_status("Işıklar kapatıldı." if off_var.get() else "Işıklar açıldı.")
    toggle_row(b, "Tüm ışıkları kapat", off_var, on_off)

    gk_var = tk.BooleanVar(value=bool(settings.get("gece_kis")))

    def on_gk():
        with slock:
            settings["gece_kis"] = gk_var.get()
        save_settings(settings)
        request_apply()
        update_header()
    toggle_row(b, "Koyu temaya geçince ışıkları kıs (gece modu)", gk_var, on_gk,
               "Otomatik açık/koyu tema ile birlikte çalışır")
    r = row(b, 4)
    lbl(r, "Gece ışığı", width=12, anchor="w").pack(side="left")
    gn_var = tk.IntVar(value=int(round(float(settings.get("gece_parlaklik", 0.4)) * 100)))

    def on_gn(_=None):
        with slock:
            settings["gece_parlaklik"] = gn_var.get() / 100.0
        request_apply()
    dark_scale(r, from_=5, to=100, resolution=1, length=px(360), variable=gn_var, command=on_gn).pack(side="left")
    lbl(r, "%", muted=True).pack(side="left", padx=px(8))

    # ================================================================== SAYFA: WINDOWS
    p = make_page("windows")
    hdr = tk.Frame(p, bg=BG)
    hdr.pack(fill="x", pady=(px(4), px(10)))
    tk.Label(hdr, text="Windows görünümü", font=("Segoe UI Semibold", 15), bg=BG, fg=TEXT).pack(anchor="w")
    tk.Label(hdr, text="Kişiselleştirme Merkezi'ndeki ayarların hepsi burada.", font=F_S, bg=BG, fg=MUTED).pack(anchor="w")

    c, b = card(p, "Görünüm")
    c.pack(fill="x")
    r = row(b, 0)
    lbl(r, "Tema", width=16, anchor="w").pack(side="left")
    dm_var = tk.StringVar(value="acik" if _reg_get(K_PERS, "AppsUseLightTheme", 0) else "koyu")
    Segmented(r, [("koyu", "Koyu"), ("acik", "Açık")], dm_var,
              lambda: run_bg(manual_switch, "Koyu tema" if dm_var.get() == "koyu"
                             else "Açık tema (vurgu rengi görev çubuğunda koyu temada görünür)",
                             dm_var.get() == "koyu")).pack(side="left")
    r = row(b, 10)
    lbl(r, "Görev çubuğu", width=16, anchor="w").pack(side="left")
    al_var = tk.StringVar(value="orta" if _reg_get(K_ADV, "TaskbarAl", 1) else "sol")
    Segmented(r, [("orta", "Ortada"), ("sol", "Solda")], al_var,
              lambda: run_bg(set_taskbar_align, "Görev çubuğu " + ("ortada" if al_var.get() == "orta" else "solda"),
                             al_var.get() == "orta")).pack(side="left")
    tr_var = tk.BooleanVar(value=bool(_reg_get(K_PERS, "EnableTransparency", 1)))
    toggle_row(b, "Şeffaflık efektleri", tr_var,
               lambda: run_bg(set_transparency, "Şeffaflık " + ("açık" if tr_var.get() else "kapalı"), tr_var.get()))
    tb_var = tk.BooleanVar(value=bool(_reg_get(K_PERS, "ColorPrevalence", 1)))
    tl_var = tk.BooleanVar(value=bool(_reg_get(K_DWM, "ColorPrevalence", 1)))

    def places():
        settings["renk_gorev"] = tb_var.get()
        settings["renk_baslik"] = tl_var.get()
        run_bg(set_accent_places, "Vurgu rengi yerleri ayarlandı", tb_var.get(), tl_var.get())
    toggle_row(b, "Vurgu rengi: Başlat ve görev çubuğu", tb_var, places)
    toggle_row(b, "Vurgu rengi: pencere başlıkları ve kenarlıkları", tl_var, places)

    c, b = card(p, "Duvar kâğıdı")
    c.pack(fill="x", pady=(px(12), 0))
    r = row(b, 0)

    def own_wall():
        pth = filedialog.askopenfilename(title=T("Duvar kâğıdı seç"),
                                         filetypes=[(T("Resimler"), "*.jpg *.jpeg *.png *.bmp"), (T("Tüm dosyalar"), "*.*")])
        if pth:
            run_bg(set_wallpaper, "Duvar kâğıdı değişti", os.path.normpath(pth))
    Pill(r, "Kendi duvar kâğıdımı seç…", own_wall, kind="accent").pack(side="left")
    lbl(r, "Yerleşim").pack(side="left", padx=(px(18), px(8)))
    style_var = tk.StringVar(value=settings.get("yerlesim", "Doldur"))
    CUR_STYLE["v"] = style_var.get()
    YER_AD = {"Doldur": "Doldur", "Sigdir": "Sığdır", "Uzat": "Uzat", "Dose": "Döşe", "Ortala": "Ortala", "Yay": "Yay"}
    cbv = tk.StringVar(value=YER_AD.get(style_var.get(), style_var.get()))
    cb = ttk.Combobox(r, textvariable=cbv, values=list(YER_AD.values()), width=9, state="readonly")
    cb.pack(side="left")

    def on_style(_=None):
        key = next(k for k, v in YER_AD.items() if v == cbv.get())
        style_var.set(key)
        settings["yerlesim"] = key
        CUR_STYLE["v"] = key
        run_bg(set_wall_style, "Yerleşim: " + cbv.get(), key)
    cb.bind("<<ComboboxSelected>>", on_style)

    c, b = card(p, "Ekran", "Monitör parlaklığı DDC/CI ile ayarlanır (monitör menüsünde DDC/CI açık olmalı).")
    c.pack(fill="x", pady=(px(12), 0))
    r = row(b, 0)
    lbl(r, "Parlaklık", width=16, anchor="w").pack(side="left")
    br_var = tk.IntVar(value=50)
    br_state = {"job": None, "ready": False}

    def on_br(_=None):
        if not br_state["ready"]:
            return
        if br_state["job"]:
            root.after_cancel(br_state["job"])
        br_state["job"] = root.after(350, lambda: run_bg(
            set_brightness_checked, "Monitör parlaklığı %{}".format(br_var.get()), br_var.get()))
    dark_scale(r, from_=0, to=100, resolution=1, length=px(360), variable=br_var, command=on_br).pack(side="left")

    def load_br():
        try:
            v = get_brightness()
        except Exception:
            v = None

        def done():
            if v is not None:
                br_var.set(v)
            br_state["ready"] = True
        root.after(0, done)
    threading.Thread(target=load_br, name="parlaklik-oku", daemon=True).start()

    c, b = card(p, "Araçlar")
    c.pack(fill="x", pady=(px(12), px(8)))
    r = row(b, 0)
    Pill(r, "Gezgini yeniden başlat", lambda: run_bg(restart_explorer, "Gezgin yeniden başlatıldı")).pack(side="left")
    Pill(r, "Windows'u eski haline döndür", do_restore).pack(side="left", padx=px(8))
    lbl(b, "Gezgin yeniden başlatılınca görev çubuğu bir an kaybolup geri gelir; açık pencereler kapanmaz.",
        muted=True).pack(anchor="w", pady=(px(8), 0))

    # ================================================================== SAYFA: OTOMATIK
    p = make_page("oto")
    hdr = tk.Frame(p, bg=BG)
    hdr.pack(fill="x", pady=(px(4), px(10)))
    tk.Label(hdr, text="Otomatik & açılış", font=("Segoe UI Semibold", 15), bg=BG, fg=TEXT).pack(anchor="w")
    tk.Label(hdr, text="Bunlar program kapalıyken de çalışır.", font=F_S, bg=BG, fg=MUTED).pack(anchor="w")

    sunv = {}

    def recompute_sun():
        sunv["ad"], _, _ = user_location(settings)
        sunv["rise"], sunv["set"] = sun_times(settings=settings)
    recompute_sun()
    rise, sset = sunv["rise"], sunv["set"]
    c, b = card(p, "Otomatik açık / koyu tema",
                "Oyun ya da tam ekran uygulama açıkken geçiş bekler (en fazla 2 saat).")
    c.pack(fill="x")
    auto_var = tk.BooleanVar(value=settings.get("oto_tema", False))
    sun_var = tk.BooleanVar(value=settings.get("oto_gunes", True))
    la_var = tk.StringVar(value=settings.get("oto_acik", rise))
    da_var = tk.StringVar(value=settings.get("oto_koyu", sset))

    def save_auto():
        import re
        la, da = (sunv["rise"], sunv["set"]) if sun_var.get() else (la_var.get().strip(), da_var.get().strip())
        for t in (la, da):
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
                set_status("Saat SS:DD biçiminde olmalı (ör. 07:30)", error=True)
                return
        settings.update({"oto_tema": auto_var.get(), "oto_gunes": sun_var.get(), "oto_acik": la, "oto_koyu": da})
        save_settings(settings)
        run_bg(set_auto_theme, ("Otomatik tema açık: {} açık, {} koyu".format(la, da)
                                if auto_var.get() else "Otomatik tema kapalı"), auto_var.get(), la, da)

    toggle_row(b, "Otomatik geçiş", auto_var, save_auto)
    sun_row = toggle_row(b, "Gün doğumu / batımına göre", sun_var, lambda: (time_state(), save_auto()))
    sun_info = lbl(sun_row, "", muted=True)
    sun_info.pack(side="left", padx=(px(8), 0))
    r = row(b, 8)
    lbl(r, "Şehir", width=16, anchor="w").pack(side="left")
    city_var = tk.StringVar(value=sunv["ad"])
    city_cb = ttk.Combobox(r, textvariable=city_var, values=sorted(ILLER.keys(), key=lambda k: k.replace("İ", "I")),
                           width=16, state="readonly")
    city_cb.pack(side="left")

    def show_sun():
        sun_info.config(text="{}: bugün {} / {} — mevsime göre kendini günceller".format(
            sunv["ad"], sunv["rise"], sunv["set"]))
        if sun_var.get():
            la_var.set(sunv["rise"])
            da_var.set(sunv["set"])

    def on_city(_=None):
        settings["konum"] = {"ad": city_var.get()}
        save_settings(settings)
        recompute_sun()
        show_sun()
        if auto_var.get():
            save_auto()
        else:
            set_status("Şehir: {}".format(city_var.get()))
    city_cb.bind("<<ComboboxSelected>>", on_city)
    show_sun()
    r = row(b, 8)
    lbl(r, "Kendi saatlerim:  Açık").pack(side="left")
    e1 = ttk.Entry(r, textvariable=la_var, width=6)
    e1.pack(side="left", padx=px(6))
    lbl(r, "Koyu").pack(side="left", padx=(px(8), 0))
    e2 = ttk.Entry(r, textvariable=da_var, width=6)
    e2.pack(side="left", padx=px(6))
    Pill(r, "Saatleri kaydet", save_auto).pack(side="left", padx=px(10))

    def time_state():
        stt = "disabled" if sun_var.get() else "normal"
        e1.config(state=stt)
        e2.config(state=stt)
    time_state()

    r = row(b, 10)
    lbl(r, "Ertele", width=16, anchor="w").pack(side="left")
    pp_info = lbl(r, "", muted=True)

    def pp_text():
        import datetime
        s_ = load_settings()
        settings["ertele_bitis"] = s_.get("ertele_bitis", 0)
        if postponed(s_):
            t = datetime.datetime.fromtimestamp(float(s_["ertele_bitis"])).strftime("%H:%M")
            pp_info.config(text="Otomatik geçiş {} saatine kadar ertelendi".format(t))
        else:
            pp_info.config(text="ertelenmedi")

    def do_pp(hours):
        s_ = load_settings()
        if hours == 0:
            s_["ertele_bitis"] = 0
            save_settings(s_)
            run_bg(auto_tick, "Otomatik geçiş devam ediyor.", after=lambda _r: pp_text())
            return
        postpone(s_, None if hours < 0 else time.time() + hours * 3600)
        pp_text()
        set_status("Ertelendi.")
    for t_, h_ in (("1 saat", 1), ("3 saat", 3), ("Sonraki geçişe kadar", -1), ("Devam et", 0)):
        Pill(r, t_, lambda h_=h_: do_pp(h_)).pack(side="left", padx=(0, px(6)))
    pp_info.pack(side="left", padx=px(8))
    pp_text()
    bat_var = tk.BooleanVar(value=settings.get("pil_koyu", False))

    def save_bat():
        settings["pil_koyu"] = bat_var.get()
        save_settings(settings)
        set_status("Pil ile koyu tema: " + ("açık" if bat_var.get() else "kapalı"))
    toggle_row(b, "Pil ile çalışırken koyu tema", bat_var, save_bat, "dizüstü bilgisayarlar için; şarja takınca normale döner")

    c, b = card(p, "Geçişte değişenler", "Geçişte o temaya ait ayarlar da uygulanır. “Şimdikini kaydet” için önce Windows'ta istediğin gibi ayarla, sonra kaydet.")
    c.pack(fill="x", pady=(px(12), 0))
    info = {}

    def wall_text(key):
        v = settings.get(key)
        return os.path.basename(v) if v else "değişmesin"

    def pick_for(key):
        pth = filedialog.askopenfilename(title=T("Duvar kâğıdı seç"), filetypes=[(T("Resimler"), "*.jpg *.jpeg *.png *.bmp")])
        if pth:
            settings[key] = os.path.normpath(pth)
            save_settings(settings)
            info[key].config(text=wall_text(key))
            set_status("Kaydedildi.")

    def clear_for(key):
        settings.pop(key, None)
        save_settings(settings)
        info[key].config(text=wall_text(key))

    for key, title in (("duvar_acik", "Açık tema duvar kâğıdı"), ("duvar_koyu", "Koyu tema duvar kâğıdı")):
        r = row(b, 6)
        lbl(r, title, width=22, anchor="w").pack(side="left")
        Pill(r, "Seç…", lambda k=key: pick_for(k)).pack(side="left")
        Pill(r, "Temizle", lambda k=key: clear_for(k)).pack(side="left", padx=px(6))
        info[key] = lbl(r, wall_text(key), muted=True)
        info[key].pack(side="left", padx=px(10))

    def br_text(key):
        v = settings.get(key)
        return "%{}".format(v) if v is not None else "değişmesin"

    def keep_br(key):
        settings[key] = br_var.get()
        save_settings(settings)
        info[key].config(text=br_text(key))
        set_status("Monitör parlaklığı %{} olarak kaydedildi.".format(br_var.get()))

    for key, title in (("parlaklik_acik", "Açık tema parlaklığı"), ("parlaklik_koyu", "Koyu tema parlaklığı")):
        r = row(b, 6)
        lbl(r, title, width=22, anchor="w").pack(side="left")
        Pill(r, "Şimdiki parlaklığı kullan", lambda k=key: keep_br(k)).pack(side="left")
        info[key] = lbl(r, br_text(key), muted=True)
        info[key].pack(side="left", padx=px(10))

    def snap_text(mode, part):
        return "kaydedildi" if (settings.get("yakala_" + mode) or {}).get(part) else "değişmesin"

    def snap_save(mode, part):
        def job():
            snap = take_snapshot(part)
            d = settings.setdefault("yakala_" + mode, {})
            d[part] = snap
            save_settings(settings)
        run_bg(job, "Kaydedildi. Geçişte bu ayar geri getirilecek.",
               after=lambda _r: info[(mode, part)].config(text=snap_text(mode, part)))

    def snap_clear(mode, part):
        (settings.get("yakala_" + mode) or {}).pop(part, None)
        save_settings(settings)
        info[(mode, part)].config(text=snap_text(mode, part))

    for part, title in (("imlec", "fare imleci"), ("vurgu", "vurgu rengi"), ("klavye", "dokunmatik klavye")):
        for mode, mname in (("acik", "Açık tema"), ("koyu", "Koyu tema")):
            r = row(b, 6)
            lbl(r, "{} {}".format(mname, title), width=26, anchor="w").pack(side="left")
            Pill(r, "Şimdikini kaydet", lambda m=mode, pt=part: snap_save(m, pt)).pack(side="left")
            Pill(r, "Temizle", lambda m=mode, pt=part: snap_clear(m, pt)).pack(side="left", padx=px(6))
            info[(mode, part)] = lbl(r, snap_text(mode, part), muted=True)
            info[(mode, part)].pack(side="left", padx=px(10))

    def file_for(key, title, types):
        pth = filedialog.askopenfilename(title=T(title), filetypes=types)
        if pth:
            settings[key] = os.path.normpath(pth)
            save_settings(settings)
            info[key].config(text=wall_text(key))
            set_status("Kaydedildi.")
    for key, title, types in (
            ("tema_dosyasi_acik", "Açık tema .theme dosyası", [("Windows teması", "*.theme")]),
            ("tema_dosyasi_koyu", "Koyu tema .theme dosyası", [("Windows teması", "*.theme")]),
            ("betik_acik", "Açık temada çalıştır", [("Betik / program", "*.bat *.cmd *.ps1 *.exe *.py *.pyw"), ("Tümü", "*.*")]),
            ("betik_koyu", "Koyu temada çalıştır", [("Betik / program", "*.bat *.cmd *.ps1 *.exe *.py *.pyw"), ("Tümü", "*.*")])):
        r = row(b, 6)
        lbl(r, title, width=22, anchor="w").pack(side="left")
        Pill(r, "Seç…", lambda k=key, t=title, ty=types: file_for(k, t, ty)).pack(side="left")
        Pill(r, "Temizle", lambda k=key: clear_for(k)).pack(side="left", padx=px(6))
        info[key] = lbl(r, wall_text(key), muted=True)
        info[key].pack(side="left", padx=px(10))
    gray_var = tk.BooleanVar(value=settings.get("gri_koyu", False))

    def save_gray():
        settings["gri_koyu"] = gray_var.get()
        save_settings(settings)
        set_status("Koyu temada gri tonlama: " + ("açık" if gray_var.get() else "kapalı"))
    toggle_row(b, "Koyu temada ekranı gri tonlamaya al", gray_var, save_gray, "gece göz yorgunluğu için siyah-beyaz ekran")

    c, b = card(p, "Kısayollar ve arka plan",
                "Hafif bir yardımcı arka planda çalışır: kısayollar, erteleme, pil durumu ve kaçırılan geçişler. Penceresi yoktur.")
    c.pack(fill="x", pady=(px(12), 0))
    bg_var = tk.BooleanVar(value=settings.get("arkaplan", True))
    hk_var = tk.BooleanVar(value=settings.get("kisayollar", True))

    def restart_resident_later():
        def job():
            time.sleep(32)  # eski yardimci 30 sn icinde kapanir
            start_resident()
        threading.Thread(target=lambda: _quiet(job), name="kisayol-kayit", daemon=True).start()

    def save_bg():
        settings["arkaplan"] = bg_var.get()
        save_settings(settings)
        if bg_var.get():
            start_resident()
        set_status("Arka plan yardımcısı: " + ("açık" if bg_var.get() else "kapalı"))

    def save_hk():
        settings["kisayollar"] = hk_var.get()
        save_settings(settings)
        restart_resident_later()
        set_status("Kısayollar: " + ("açık" if hk_var.get() else "kapalı") + " (yarım dakika içinde geçerli olur)")
    toggle_row(b, "Arka planda çalış", bg_var, save_bg)
    toggle_row(b, "Kısayollar", hk_var, save_hk, "Ctrl+Alt+D: açık/koyu değiştir   ·   Ctrl+Alt+E: ertele / devam et")

    c, b = card(p, "Windows açılışı")
    c.pack(fill="x", pady=(px(12), 0))
    startup_var = tk.BooleanVar(value=startup_enabled())

    def toggle_startup():
        try:
            set_startup(startup_var.get())
            set_status("Açılışta ışıkları uygulama: " + ("açık" if startup_var.get() else "kapalı"))
        except Exception as e:
            set_status("Hata: {}".format(e), error=True)
    if PACKAGED:
        r = row(b, 0)
        lbl(r, "Bilgisayar açılınca ışıklar ve parlaklık otomatik uygulanır.").pack(side="left")
        r = row(b, 10)
        Pill(r, "Windows başlangıç ayarlarını aç", lambda: os.startfile("ms-settings:startupapps")).pack(side="left")
    else:
        toggle_row(b, "Bilgisayar açılınca ışıkları ve parlaklığı uygula", startup_var, toggle_startup,
                   "pencere açılmadan, arka planda")
        r = row(b, 10)
        Pill(r, "Masaüstüne kısayol oluştur", lambda: run_bg(make_shortcut, "Masaüstüne kısayol oluşturuldu.")).pack(side="left")
    Pill(r, "Ayar ve hata kaydı klasörünü aç", lambda: os.startfile(DATA_DIR)).pack(side="left", padx=(px(6), 0))
    lbl(r, "Ayarların burada saklanır: " + DATA_DIR, muted=True).pack(side="left", padx=px(12))

    km_card, b = card(p, "Kişiselleştirme Merkezi",
                      "Aynı ayarları değiştiren iki program çakışmasın diye kapalı tutulur. Program silinmez, istersen geri açarsın.")
    km_lbl = lbl(b, "Kontrol ediliyor…")
    km_lbl.pack(anchor="w")
    r = row(b, 8)

    def km_show(stt):
        if stt is None:
            return
        if not (stt["calisiyor"] or stt["acilis"]):
            return  # bu bilgisayarda yok: kart gosterilmez
        if not km_card.winfo_ismapped():
            km_card.pack(fill="x", pady=(px(12), px(8)))
        on_start = [a for a in stt["acilis"] if a[2]]
        parts = ["Şu an: " + ("ÇALIŞIYOR" if stt["calisiyor"] else "kapalı")]
        if not stt["acilis"]:
            parts.append("açılışta başlatma kaydı bulunamadı")
        else:
            parts.append("açılışta: " + ("başlıyor" if on_start else "başlamıyor (devre dışı)"))
        km_lbl.config(text="   ·   ".join(parts), fg="#FFB86B" if (stt["calisiyor"] or on_start) else "#7BD88F")

    Pill(r, "Kapat ve açılışta başlatma", lambda: run_bg(
        km_set_enabled, "Kişiselleştirme Merkezi kapatıldı, açılışta başlamayacak.", False, after=km_show),
        kind="accent").pack(side="left")
    Pill(r, "Açılışta yeniden etkinleştir", lambda: run_bg(
        km_set_enabled, "Kişiselleştirme Merkezi açılışta yeniden başlayacak.", True, after=km_show)).pack(
        side="left", padx=px(8))
    if sys.platform == "win32":
        threading.Thread(target=lambda: (lambda r: root.after(0, lambda: km_show(r)))(km_status()),
                         name="km-durum", daemon=True).start()

    # ================================================================== SAYFA: CIHAZ AYARI
    p = make_page("cihaz")
    hdr = tk.Frame(p, bg=BG)
    hdr.pack(fill="x", pady=(px(4), px(10)))
    tk.Label(hdr, text="Cihaz ayarı", font=("Segoe UI Semibold", 15), bg=BG, fg=TEXT).pack(anchor="w")
    hint = tk.Label(hdr, text="", font=F_S, bg=BG, fg=MUTED)
    hint.pack(anchor="w")
    c, b = card(p, "Renk eşitleme", "Aynı renk her cihazda aynı görünsün diye. Ayarlar her renk için ayrı saklanır.")
    c.pack(fill="both", expand=True)
    nb = ttk.Notebook(b)
    nb.pack(fill="both", expand=True)
    out_labels = {}

    def make_slider(parent, r_, text, key, cal, frm, to, res, tip):
        tk.Label(parent, text=text, bg=PANEL, fg=TEXT, font=F_B).grid(row=r_, column=0, sticky="w", pady=px(3))
        var = tk.DoubleVar(value=cal[key])

        def on_change(_=None, key=key, var=var, cal=cal):
            cal[key] = round(var.get(), 3)
            request_apply()
        dark_scale(parent, from_=frm, to=to, resolution=res, length=px(380), variable=var,
                   command=on_change).grid(row=r_, column=1, sticky="we", padx=px(10))
        tk.Label(parent, text=tip, bg=PANEL, fg=MUTED, font=F_S).grid(row=r_, column=2, sticky="w")

    def build_tabs():
        sel = None
        try:
            sel = nb.index("current")
        except tk.TclError:
            pass
        for t in nb.tabs():
            w = nb.nametowidget(t)
            nb.forget(t)
            w.destroy()
        out_labels.clear()
        hint.config(text="Şu an ayarlanan renk: {}".format(settings["hedef"]))
        if not devices:
            tab = tk.Frame(nb, bg=PANEL, padx=px(14), pady=px(14))
            nb.add(tab, text="Cihaz yok")
            tk.Label(tab, text="Işıklı cihazlarına ulaşmak için OpenRGB gerekiyor.", bg=PANEL, fg=TEXT,
                     font=F_BB).pack(anchor="w")
            tk.Label(tab, text="1) OpenRGB'yi indirip kur.   2) OpenRGB'de Settings → SDK Server → Start Server.   "
                               "3) Bu program kendiliğinden bağlanır.", bg=PANEL, fg=MUTED, font=F_S,
                     justify="left", wraplength=px(820)).pack(anchor="w", pady=(px(6), px(10)))
            Pill(tab, "OpenRGB'yi indir", open_openrgb, kind="accent").pack(anchor="w")
            return
        with slock:
            for dev in devices:
                settings["cihazlar"].setdefault(dev.name, default_cal_for(dev.name))
        for dev in devices:
            cal = settings["cihazlar"][dev.name]
            tab = tk.Frame(nb, bg=PANEL, padx=px(10), pady=px(10))
            nb.add(tab, text=dev.name[:30])
            make_slider(tab, 0, "Parlaklık", "parlaklik", cal, 0.02, 1.0, 0.01, "Genel ışık şiddeti")
            make_slider(tab, 1, "Kırmızı gücü", "r", cal, 0.0, 1.0, 0.01, "Fazla turuncu/kırmızıysa azalt")
            make_slider(tab, 2, "Yeşil gücü", "g", cal, 0.0, 1.0, 0.01, "Sarı görünürse azalt")
            make_slider(tab, 3, "Mavi gücü", "b", cal, 0.0, 1.0, 0.01, "Pembe görünürse azalt")
            make_slider(tab, 4, "Gama", "gama", cal, 0.5, 3.0, 0.05, "Koyu tonlar fazla parlaksa büyüt")
            lb = tk.Label(tab, text="", bg=PANEL, fg=MUTED, font=("Consolas", 9), justify="left")
            lb.grid(row=5, column=0, columnspan=3, sticky="w", pady=(px(8), 0))
            out_labels[dev.name] = lb

            zones_with_leds = [z for z in dev.zones if z.leds]
            if len(dev.leds) > MAX_LED_SLIDERS and len(zones_with_leds) > 1:
                zone_cal = cal.setdefault("bolgeler", {})
                zb = tk.Frame(tab, bg=PANEL)
                zb.grid(row=7, column=0, columnspan=3, sticky="we", pady=(px(10), 0))
                tk.Label(zb, text="Bölge ayarı (her bağlantı ayrı, 1.00 = cihaz ayarıyla aynı)", bg=PANEL,
                         fg=TEXT, font=F_BB).grid(row=0, column=0, columnspan=9, sticky="w")
                for i, zone in enumerate(zones_with_leds):
                    zc = zone_cal.setdefault(zone.name, {"parlaklik": 1.0, "r": 1.0, "g": 1.0, "b": 1.0})
                    tk.Label(zb, text=zone.name, bg=PANEL, fg=TEXT, font=F_S).grid(row=i + 1, column=0, sticky="w")
                    for col, (key, title, frm, to) in enumerate((
                            ("parlaklik", "Parlaklık", 0.2, 2.5), ("r", "Kırmızı", 0.0, 2.0),
                            ("g", "Yeşil", 0.0, 2.0), ("b", "Mavi", 0.0, 2.0))):
                        tk.Label(zb, text=title, bg=PANEL, fg=MUTED, font=F_S).grid(
                            row=i + 1, column=1 + col * 2, sticky="e", padx=(px(8), 0))
                        v = tk.DoubleVar(value=zc.get(key, 1.0))

                        def on_zone(_=None, key=key, v=v, zc=zc):
                            zc[key] = round(v.get(), 3)
                            request_apply()
                        dark_scale(zb, from_=frm, to=to, resolution=0.01, length=px(110), variable=v,
                                   command=on_zone).grid(row=i + 1, column=2 + col * 2)

            if 1 < len(dev.leds) <= MAX_LED_SLIDERS:
                led_cal = cal.setdefault("ledler", {})
                lb2 = tk.Frame(tab, bg=PANEL)
                lb2.grid(row=7, column=0, columnspan=3, sticky="we", pady=(px(10), 0))
                tk.Label(lb2, text="LED başına ayar  (Canlılık: solgunluğu/grimsiliği giderir)", bg=PANEL,
                         fg=TEXT, font=F_BB).grid(row=0, column=0, columnspan=5, sticky="w")
                for i, led in enumerate(dev.leds):
                    lc = led_cal.setdefault(str(i), {"parlaklik": 1.0, "canlilik": 0.0})
                    tk.Label(lb2, text="LED {}".format(i + 1), bg=PANEL, fg=TEXT, font=F_S).grid(
                        row=i + 1, column=0, sticky="w")
                    for col, (key, frm, to, res) in enumerate(
                            (("parlaklik", 0.1, 1.5, 0.01), ("canlilik", 0.0, 1.0, 0.01))):
                        tk.Label(lb2, text="Parlaklık" if key == "parlaklik" else "Canlılık", bg=PANEL,
                                 fg=MUTED, font=F_S).grid(row=i + 1, column=1 + col * 2, sticky="e", padx=(px(8), 0))
                        v = tk.DoubleVar(value=lc.get(key, 1.0 if key == "parlaklik" else 0.0))

                        def on_led(_=None, key=key, v=v, lc=lc):
                            lc[key] = round(v.get(), 3)
                            request_apply()
                        dark_scale(lb2, from_=frm, to=to, resolution=res, length=px(170), variable=v,
                                   command=on_led).grid(row=i + 1, column=2 + col * 2)

            def reset(dev=dev):
                with slock:
                    settings["cihazlar"][dev.name] = neutral_cal_from(settings["cihazlar"][dev.name])
                build_tabs()
                request_apply()
            rr_ = tk.Frame(tab, bg=PANEL)
            rr_.grid(row=6, column=0, columnspan=3, sticky="w", pady=(px(8), 0))
            Pill(rr_, "Bu cihazı varsayılana döndür", reset).pack(side="left")
        if sel is not None and sel < len(nb.tabs()):
            nb.select(sel)

    # ------------------------------------------------------------------ baglan ve baslat
    boot = boot_res["client"]
    if boot is not None:
        devices[:] = list(boot.devices)
        try:
            boot.disconnect()
        except Exception:
            pass

    # sol alt: cihazlar
    dev_y = NAV_Y0 + len(NAV) * NAV_H + px(30)
    side.create_text(px(24), dev_y, text="CİHAZLAR", anchor="w", font=("Segoe UI Semibold", 8), fill=DIM)

    def kind_name(name):
        low = name.lower()
        for keys, label in ((("radeon", "geforce", "rtx", "gtx", "rx "), "Ekran kartı"),
                            (("keyboard", "klavye", "blackwidow", "huntsman", "k70", "k95", "alloy"), "Klavye"),
                            (("mouse", "g203", "g102", "g502", "deathadder", "viper", "basilisk", "rival", "sensei",
                              "model o", "pulsefire"), "Mouse"),
                            (("headset", "kulaklık"), "Kulaklık"), (("dram", "ram", "vengeance", "trident"), "Bellek"),
                            (("b450", "b550", "x570", "z690", "b650", "x670", "z790", "b760", "pro-vdh", "aura",
                              "mystic", "motherboard"), "Anakart · fanlar")):
            if any(k in low for k in keys):
                return label
        return name[:20]

    def build_devlist():
        side.delete("devlist")
        dev_items.clear()
        if not devices:
            side.create_text(px(24), dev_y + px(26), text="Cihaz bulunamadı", anchor="w", font=F_S,
                             fill=MUTED, tags="devlist")
            t = side.create_text(px(24), dev_y + px(48), text="OpenRGB'yi indir ↗", anchor="w", font=F_S,
                                 fill=ACC(), tags=("devlist", "orgb"))
            side.tag_bind("orgb", "<Button-1>", lambda e: open_openrgb())
            return t
        seen = {}
        for i, dev in enumerate(devices):
            y = dev_y + px(26) + i * px(28)
            nm = kind_name(dev.name)
            seen[nm] = seen.get(nm, 0) + 1
            if seen[nm] > 1:
                nm += " {}".format(seen[nm])
            dot = side.create_oval(px(24), y - px(5), px(34), y + px(5), width=0, fill=settings["hedef"],
                                   tags="devlist")
            side.create_text(px(44), y, text=nm, anchor="w", font=F_S, fill=MUTED, tags="devlist")
            dev_items.append((dev.name, dot))

    side.create_text(px(24), 0, text="v" + VERSION, anchor="w", font=("Segoe UI", 8), fill=DIM, tags="ver")
    side.create_text(px(24), 0, text="♥ Destek ol", anchor="w", font=F_BB, fill=ACC(), tags=("sup", "supt"))
    side.tag_bind("sup", "<Button-1>", lambda e: __import__("webbrowser").open(SUPPORT_URL))
    side.create_text(px(24), 0, text="TR", anchor="w", font=F_S, tags=("lang", "lang_tr"))
    side.create_text(px(24), 0, text="·", anchor="w", font=F_S, fill=DIM, tags=("lang", "lang_dot"))
    side.create_text(px(24), 0, text="EN", anchor="w", font=F_S, tags=("lang", "lang_en"))

    def lang_colors():
        side.itemconfig("lang_tr", fill=ACC() if LANG["v"] == "tr" else MUTED)
        side.itemconfig("lang_en", fill=ACC() if LANG["v"] == "en" else MUTED)
        side.itemconfig("supt", fill=ACC())
    accent_listeners.append(lang_colors)
    lang_colors()

    def switch_lang(code):
        if code == LANG["v"]:
            return
        settings["dil"] = code
        save_settings(settings)
        set_status(T("Dil değişikliği için program yeniden başlıyor…"))
        try:
            subprocess.Popen(launch_cmd("--bekle"))
        except Exception as e:
            log_error("dil: " + repr(e))
            return
        root.after(300, on_close)
    side.tag_bind("lang_tr", "<Button-1>", lambda e: switch_lang("tr"))
    side.tag_bind("lang_en", "<Button-1>", lambda e: switch_lang("en"))

    def place_ver(e=None):
        h = side.winfo_height()
        side.coords("ver", px(24), h - px(16))
        side.coords("supt", px(24), h - px(66))
        side.coords("lang_tr", px(24), h - px(40))
        side.coords("lang_dot", px(44), h - px(40))
        side.coords("lang_en", px(54), h - px(40))
    side.bind("<Configure>", place_ver)
    build_devlist()

    if sys.platform == "win32":
        def refresh_registrations():
            # program tasindiysa ya da exe'ye gecildiyse acilis kaydi ve zamanlanmis gorevler yeni yolu gostersin
            if startup_enabled() and not PACKAGED:
                set_startup(True)
            if settings.get("oto_tema"):
                la, da = (sun_times(settings=settings) if settings.get("oto_gunes", True)
                          else (settings.get("oto_acik", "07:30"), settings.get("oto_koyu", "17:30")))
                set_auto_theme(True, la, da)
        threading.Thread(target=lambda: _safe(refresh_registrations), name="kayit-tazele", daemon=True).start()

    def update_check():
        if PACKAGED:
            return
        res = check_update()
        if not res or settings.get("guncelleme_sorulan") == res[0]:
            return

        def ask():
            settings["guncelleme_sorulan"] = res[0]
            save_settings(settings)
            if messagebox.askyesno(T("RGB Tema Merkezi"),
                                   T("Yeni sürüm var: {}. İndirme sayfasını açayım mı?").format(res[0])):
                import webbrowser
                webbrowser.open(res[1])
        root.after(4000, ask)
    threading.Thread(target=lambda: _safe(update_check), name="guncelleme", daemon=True).start()

    build_cards()
    build_tabs()
    update_header()
    draw_nav()
    pages["temalar"].tkraise()

    last_mtime = {"v": os.path.getmtime(SETTINGS_PATH) if os.path.exists(SETTINGS_PATH) else 0}

    def poll():
        try:
            while True:
                kind, data = outq.get_nowait()
                if kind == "hata":
                    set_status(data, error=True)
                elif kind == "cihazlar":
                    if [d.name for d in data] != [d.name for d in devices]:
                        devices[:] = data
                        build_devlist()
                        build_tabs()
                        set_status("{} cihaz bulundu.".format(len(devices)))
                elif kind == "sonuc":
                    for name, out, err in data:
                        if name in out_labels:
                            text = "Bu cihaza giden değer: R {} G {} B {}  ({})".format(*out, rgb_to_hex(out))
                            zc = settings["cihazlar"].get(name, {}).get("bolgeler") or {}
                            for zname, z in zc.items():
                                text += "\n  {} → R {} G {} B {}".format(zname, *adjust_zone(out, z))
                            try:
                                out_labels[name].config(text=text)
                            except tk.TclError:
                                pass
        except queue.Empty:
            pass
        with slock:
            pv, ok = eng["preview"], eng["connected"]
        for name, dot in dev_items:
            side.itemconfig(dot, fill=pv if ok else "#3A3F4D")
        conn_lbl.config(text="● OpenRGB bağlı" if ok else "● OpenRGB bulunamadı — indirmek için tıkla",
                        fg="#7BD88F" if ok else "#FFB86B", cursor="" if ok else "hand2")
        root.after(120, poll)

    def watch_file():
        # otomatik gece/gunduz gecisi programi acikken olursa isiklari ona gore guncelle
        try:
            m = os.path.getmtime(SETTINGS_PATH)
            if m != last_mtime["v"]:
                last_mtime["v"] = m
                with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                    disk = json.load(f)
                if bool(disk.get("gece_modu")) != bool(settings.get("gece_modu")):
                    with slock:
                        settings["gece_modu"] = bool(disk.get("gece_modu"))
                    request_apply()
                    update_header()
        except Exception:
            pass
        root.after(15000, watch_file)

    orig_save = save_settings

    def save_and_mark(data):
        orig_save(data)
        try:
            last_mtime["v"] = os.path.getmtime(SETTINGS_PATH)
        except OSError:
            pass
    globals()["save_settings"] = save_and_mark

    th = threading.Thread(target=engine, name="isik-motoru", daemon=True)
    th.start()

    def autosave():
        try:
            with slock:
                save_settings(settings)
        except Exception as e:
            log_error("otomatik kayit: " + repr(e))
        root.after(60000, autosave)

    def on_close():
        with slock:
            eng["stop"] = True
            eng["dirty"] = True
        wake.set()
        th.join(timeout=2.5)
        try:
            with slock:
                save_settings(settings)
        except Exception:
            pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    header_frame()
    preview_frame()
    poll()
    root.after(15000, watch_file)
    root.after(60000, autosave)
    set_status("Hazır.")
    finish_intro()
    root.mainloop()


def headless_lock():
    """Acilis ve uyanis gorevleri ayni anda iki kez calismasin."""
    return _lock_port(56744)


def run_headless(wake=False):
    lock = headless_lock()
    if lock is None:
        return  # baska bir arka plan kopyasi zaten isiklari uyguluyor
    if not wake:
        if any(os.path.exists(p) for p in _old_startup_files()):
            try:
                set_startup(True)  # eski .bat -> Kayit Defteri (CMD penceresi bir daha acilmaz)
            except Exception as e:
                log_error("acilis kaydi: " + repr(e))
        try:  # eski surumden gelenlerde uyanis gorevini de kur
            ensure_wake_task()
        except Exception as e:
            log_error("uyanis gorevi: " + repr(e))
        settings = load_settings()
        if settings.get("oto_tema") and settings.get("oto_gunes", True):
            try:  # gun dogumu/batimi mevsimle kayar; her acilista saatleri guncelle
                set_auto_theme(True, *sun_times(settings=settings))
            except Exception as e:
                log_error("oto tema guncelleme: " + repr(e))
    try:
        catch_up_theme(load_settings())
    except Exception as e:
        log_error("tema telafisi: " + repr(e))
    if gui_running():
        return  # pencere aciksa isiklari o yonetiyor (30 sn'de bir yeniden gonderir)
    known = set(load_settings().get("cihazlar", {}))
    # Acilista ve uykudan uyanista USB cihazlari (anakart/fan, mouse) gec taninabilir;
    # uretici programlari da renkleri kendi rengine cevirebilir. Birkac dakika boyunca
    # renkleri yeniden uygula; daha once gorulen her cihaz bulunana kadar bekle.
    waits = (0, 5, 10, 15, 20, 30, 45, 60, 90)
    elapsed = 0
    seen = set()
    prepared = set()
    for i, wait_s in enumerate(waits):
        time.sleep(wait_s)
        elapsed += wait_s
        if i and gui_running():
            return  # pencere acildiysa isleri o devraldi
        try:
            client = connect(retries=15 if i == 0 else 2, wait=4.0 if i == 0 else 3.0)
            settings = load_settings()
            # Modu (Direct) yalnizca ilk kez gorulen cihazlarda ayarla: her denemede mod degistirmek
            # anakarti bir an kendi kayitli rengine dondurup isiklari kirptiriyordu.
            for d in client.devices:
                if d.name not in prepared:
                    prepare_device(d)
                    prepared.add(d.name)
            if settings.get("efekt", "sabit") in LIVE_MODES:
                # canli modu arka plan canli dongusu yazar; sabit rengi burada yazmak her tekrarda
                # isiklari bir an tema rengine cevirip kirptiriyordu. Donanim kaydi icin sabit rengi hesapla.
                results = static_results(client, settings)
            else:
                results = apply_all(client, settings)
            seen = {d.name for d in client.devices}
            if known <= seen and elapsed >= 20:
                try:  # renk oturdu: bir sonraki acilis icin cihaz hafizasina da yaz
                    save_to_hardware(client, settings, results)
                except Exception as e:
                    log_error("donanima kayit: " + repr(e))
            save_settings(settings)
            try:
                client.disconnect()
            except Exception:
                pass
        except Exception as e:
            log_error(("uyanis" if wake else "acilis") + " tekrar: " + repr(e))
            continue
        if known <= seen and elapsed >= 60:
            return  # tum cihazlar ayarlandi ve ilk dakika gecti
    missing = known - seen
    if missing:
        log_error("bulunamayan cihazlar: " + ", ".join(sorted(missing)))


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    install_crash_logging()
    if not ensure_openrgb_package():
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk(); r.withdraw()
            messagebox.showerror("RGB Tema Merkezi", "openrgb-python paketi kurulamadi.\n"
                                 "Internet baglantisini kontrol edip tekrar dene.")
        except Exception:
            print("openrgb-python paketi kurulamadi.")
        sys.exit(1)
    if sys.platform == "win32":
        migrate_old_versions()
    if os.path.basename(sys.executable).lower().startswith("rgbtemabaslangic"):
        sys.argv.append("--uygula")  # Store paketinin acilis gorevi bu adla calisir
    if "--kaldir" in sys.argv:  # kaldirici calistirir: acilis kaydini ve zamanlanmis gorevleri temizle
        for fn in (lambda: set_startup(False), lambda: set_auto_theme(False), lambda: set_wake_task(False),
                   lambda: subprocess.run(["schtasks", "/delete", "/tn", OPENRGB_TASK, "/f"],
                                          creationflags=0x08000000, capture_output=True),
                   lambda: subprocess.run(  # programla gelen OpenRGB'yi kapat ki dosyalari silinebilsin
                       ["powershell", "-NoProfile", "-Command",
                        "Get-Process OpenRGB -ErrorAction SilentlyContinue | Where-Object "
                        "{ $_.Path -like '" + os.path.dirname(BUNDLED_OPENRGB) + "*' } | Stop-Process -Force"],
                       creationflags=0x08000000, capture_output=True)):
            try:
                fn()
            except Exception:
                pass
        sys.exit(0)
    if "--acik" in sys.argv or "--koyu" in sys.argv:
        try:
            run_scheduled_theme("--koyu" in sys.argv)
        except Exception as e:
            log_error("otomatik tema: " + repr(e))
    elif "--uyanis" in sys.argv:
        try:
            run_headless(wake=True)
        except Exception as e:
            log_error("uyanis: " + repr(e))
    elif "--arkaplan" in sys.argv:
        try:
            run_resident()
        except Exception as e:
            log_error("arka plan: " + repr(e))
    elif "--uygula" in sys.argv:
        import threading
        threading.Thread(target=lambda: _quiet(run_resident), name="arka-plan", daemon=False).start()
        try:
            run_headless()
        except Exception as e:
            log_error("acilis: " + repr(e))
    else:
        run_gui()
