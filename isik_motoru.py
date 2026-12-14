"""Ortak isik hesaplari: nefes, renk dongusu, ekran analizi, yumusatma.
Sadece numpy ve standart kutuphane; Qt ya da OpenRGB icermez. numpy yalniz ekran analizinde
yuklenir: paketlenemese bile arayuz ve diger efektler calisir."""
import math

ROLES = ("genel", "alt", "sag_alt")

_ALT_ANAHTAR = ("keyboard", "klavye", "blackwidow", "huntsman", "apex")
_SAG_ALT_ANAHTAR = ("mouse", "fare", "g203", "g502", "viper", "deathadder")


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def breathe_level(t, speed):
    """Nefes parlakligi 0.18-1.0; periyot 9.0 - 7.0*speed saniye."""
    period = 9.0 - 7.0 * speed
    return 0.18 + 0.82 * (0.5 - 0.5 * math.cos(2 * math.pi * t / period))


def cycle_colors(t, speed, colors):
    """Renk dongusu: (nereden, nereye, gecis 0-1)."""
    seg = 9.0 - 6.5 * speed
    pos = (t / seg) % len(colors)
    i = int(pos)
    frac = pos - i
    s = 0.0 if frac < 0.35 else _ease((frac - 0.35) / 0.65)
    return colors[i], colors[(i + 1) % len(colors)], s


def device_role(name, dev_type, layout):
    """Cihazin ekran bolgesi rolu: once kullanici yerlesimi, sonra tur, sonra isim."""
    if layout.get(name) in ROLES:
        return layout[name]
    kind = (dev_type or "").upper()
    if kind == "KEYBOARD":
        return "alt"
    if kind in ("MOUSE", "MOUSEMAT"):
        return "sag_alt"
    low = (name or "").lower()
    if any(k in low for k in _ALT_ANAHTAR):
        return "alt"
    if any(k in low for k in _SAG_ALT_ANAHTAR):
        return "sag_alt"
    return "genel"


def _region_color(reg, vivid, floor):
    import numpy as np
    px = reg.reshape(-1, 3).astype(np.float32)
    mx, mn = px.max(axis=1), px.min(axis=1)
    w = (mx - mn) / 255.0 + 0.02  # doygun pikseller daha agir
    mean = (px * w[:, None]).sum(axis=0) / w.sum()
    grey = mean.mean()
    mean = np.clip(grey + (mean - grey) * (1.0 + 1.5 * vivid), 0, 255)
    low = floor * 255.0
    top = mean.max()
    if top < low:  # karanlik sahne tamamen sonmesin
        mean = mean * (low / top) if top > 0 else np.full(3, low)
    return tuple(int(min(255, math.ceil(v - 1e-6))) for v in mean)


def analyze_screen(img, vivid, floor=0.06):
    """img HxWx3 uint8 RGB -> rol basina (r, g, b) ya da None (siyah kare)."""
    if img.max() < 4:  # tum kare siyah: DRM / bos kare, arayan son rengi korusun
        return {k: None for k in ROLES}
    h, w = img.shape[:2]
    regions = {
        "genel": img,
        "alt": img[int(h * 0.75):, :],
        "sag_alt": img[h // 2:, w // 2:],
    }
    return {k: _region_color(v, vivid, floor) for k, v in regions.items()}


class Smoother:
    """Kanal basina ussel yumusatma; None hedef son degeri korur."""

    def __init__(self, alpha):
        self.alpha = alpha
        self.cur = None

    def step(self, target):
        if target is not None:
            self._ilerle(target)
        if self.cur is None:
            return None
        return tuple(int(round(v)) for v in self.cur)

    def _ilerle(self, target):
        if self.cur is None:
            self.cur = tuple(target)
        else:
            a = self.alpha
            self.cur = tuple(c + (t - c) * a for c, t in zip(self.cur, target))
