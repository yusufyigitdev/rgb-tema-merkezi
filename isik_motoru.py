"""Ortak isik hesaplari: nefes, renk dongusu, ekran analizi, yumusatma.
Sadece numpy ve standart kutuphane; Qt ya da OpenRGB icermez. numpy yalniz ekran analizinde
yuklenir: paketlenemese bile arayuz ve diger efektler calisir."""
import colorsys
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
    """img HxWx3 uint8 RGB -> rol basina (r, g, b) ya da None (siyah kare).
    Ekran modu motorlari vivid=0 verir: doygunluk ve parlaklik ekran_renk() ile ayarlanir."""
    if img.max() < 4:  # tum kare siyah: DRM / bos kare, arayan son rengi korusun
        return {k: None for k in ROLES}
    h, w = img.shape[:2]
    regions = {
        "genel": img,
        "alt": img[int(h * 0.75):, :],
        "sag_alt": img[h // 2:, w // 2:],
    }
    return {k: _region_color(v, vivid, floor) for k, v in regions.items()}


EKRAN_GRI_DOYGUNLUK = 0.12             # bunun altindaki renkler gri sayilir: yumusak beyaz
EKRAN_TABAN = 0.45                     # karanlik sahnede bile LED'ler acikca yansin
EKRAN_TAM = 0.6                        # bu parlaklik ve ustu tam parlaklik
EKRAN_KOYU = 0.25                      # doygunluk hesabinda en kucuk payda (koyu gurultu)
_YUMUSAK_BEYAZ = (1.0, 0.96, 0.9)


def ekran_renk(rgb, canlilik):
    """Ekran modu: yumusatilmis ekran rengini LED'e uygun hale getirir (calibrate'ten once).

    calibrate() sRGB'yi dogrusal isiga cevirir; bu sabit tema rengi icin dogru ama koyu/orta tonlu
    video renklerini neredeyse sonuk yapar ve dusuk kanallar kaybolunca ton kayar (turuncu ->
    kirmizi). Burada ton korunur, doygunluk canliliga gore artar, parlaklik (HSV value)
    0.45 + 0.55*min(1, v/0.6) olur. Neredeyse gri renkler (doygunluk < 0.12) o parlaklikta
    yumusak beyaz olur.
    Doygunluk artirma yalniz burada yapilir (analyze_screen'e canlilik 0 verilir)."""
    r, g, b = (max(0.0, min(255.0, float(v))) / 255.0 for v in rgb[:3])
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    # cok koyu renklerde HSV doygunlugu gurultulu (#100c0e -> 0.25): koyu tonda kroma en az
    # 0.25'lik parlakliga bolunur; parlak renklerde (v >= 0.25) bu tam HSV doygunlugudur
    s = (max(r, g, b) - min(r, g, b)) / max(v, EKRAN_KOYU)
    deger = EKRAN_TABAN + (1.0 - EKRAN_TABAN) * min(1.0, v / EKRAN_TAM)
    if s < EKRAN_GRI_DOYGUNLUK:
        out = tuple(deger * k for k in _YUMUSAK_BEYAZ)
    else:
        canlilik = max(0.0, min(1.0, float(canlilik)))
        s = min(1.0, s * (1.0 + 1.5 * canlilik))
        out = colorsys.hsv_to_rgb(h, s, deger)
    return tuple(int(round(max(0.0, min(1.0, c)) * 255)) for c in out)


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
