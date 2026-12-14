import math

import numpy as np
from isik_motoru import analyze_screen, device_role, Smoother, breathe_level, cycle_colors

def test_kirmizi_ekran_kirmizi_isik():
    img = np.zeros((36, 64, 3), np.uint8); img[..., 0] = 200
    out = analyze_screen(img, vivid=0.0)
    assert out["genel"][0] > 150 and out["genel"][1] < 30 and out["genel"][2] < 30

def test_alt_kenar_klavyeye():
    img = np.zeros((36, 64, 3), np.uint8); img[27:, :, 2] = 220   # alt %25 mavi
    out = analyze_screen(img, vivid=0.0)
    assert out["alt"][2] > 180 and out["alt"][0] < 30

def test_siyah_kare_son_rengi_korur():
    out = analyze_screen(np.zeros((36, 64, 3), np.uint8), vivid=0.5)
    s = Smoother(0.5); s.step((10, 20, 30))
    assert out["genel"] is None and s.step(out["genel"]) == (10, 20, 30)

def test_karanlik_sahne_tamamen_sonmez():
    img = np.full((36, 64, 3), 3, np.uint8); img[..., 0] = 9
    assert max(analyze_screen(img, vivid=0.5, floor=0.06)["genel"]) >= math.ceil(0.06 * 255)

def test_yumusatma_kirpismaz():
    s = Smoother(0.25); s.step((0, 0, 0))
    assert s.step((255, 255, 255))[0] < 100

def test_cihaz_rolleri():
    assert device_role("Razer Blackwidow V4 X", "KEYBOARD", {}) == "alt"
    assert device_role("Logitech G203 Lightsync", None, {}) == "sag_alt"
    assert device_role("MSI B550M PRO-VDH (MS-7C95)", "MOTHERBOARD", {}) == "genel"
    assert device_role("Razer Blackwidow V4 X", "KEYBOARD", {"Razer Blackwidow V4 X": "genel"}) == "genel"

def test_nefes_ve_dongu_eski_formul():
    assert abs(breathe_level(0.0, 0.5) - 0.18) < 1e-6
    a, b, f = cycle_colors(0.0, 0.5, ["#FF0000", "#00FF00"])
    assert (a, b, f) == ("#FF0000", "#00FF00", 0.0)

def test_siyah_bant_olu_degil_taban_alir():
    img = np.zeros((36, 64, 3), np.uint8); img[:27] = 200
    out = analyze_screen(img, vivid=0.0)
    assert out["alt"] is not None and max(out["alt"]) >= math.ceil(0.06 * 255)

def test_tam_siyah_tum_roller_none():
    out = analyze_screen(np.zeros((36, 64, 3), np.uint8), vivid=0.0)
    assert all(v is None for v in out.values())

def test_sag_alt_ceyrek():
    img = np.zeros((36, 64, 3), np.uint8); img[18:, 32:, 1] = 220
    out = analyze_screen(img, vivid=0.0)
    assert out["sag_alt"][1] > 180 and out["sag_alt"][0] < 30

def test_gecersiz_yerlesim_otomatige_doner():
    assert device_role("Razer Blackwidow V4 X", "KEYBOARD", {"Razer Blackwidow V4 X": "bozuk"}) == "alt"


def test_numpy_olmadan_saf_yardimcilar_yuklenir():
    # numpy paketlenemezse arayuz yine acilmali: isik_motoru numpy'yi yalniz ekran analizinde yukler
    import os, subprocess, sys
    kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    kod = ("import sys; sys.modules['numpy'] = None; import isik_motoru as m; "
           "assert 0.18 <= m.breathe_level(1.0, 0.5) <= 1.0; m.cycle_colors(1.0, 0.5, ['#000000', '#ffffff']); "
           "assert m.device_role('Razer BlackWidow', None, {}) == 'alt'; print('ok')")
    r = subprocess.run([sys.executable, "-c", kod], cwd=kok, capture_output=True, text=True)
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr


# -- ekran_renk: video renkleri LED'de sonmesin, ton korunsun (gercek donanim teshisi) --
import colorsys

from isik_motoru import ekran_renk


def _hsv(rgb):
    return colorsys.rgb_to_hsv(*(v / 255.0 for v in rgb))


def _ton_farki(a, b):
    d = abs(a - b) * 360.0
    return min(d, 360.0 - d)


def test_ekran_renk_koyu_turuncu_tonu_korur_ve_parlak():
    giris = (0x70, 0x2a, 0x00)
    out = ekran_renk(giris, 0.6)
    assert _ton_farki(_hsv(giris)[0], _hsv(out)[0]) <= 8
    assert max(out) >= 0.45 * 255


def test_ekran_renk_koyu_gri_yumusak_beyaz():
    out = ekran_renk((0x10, 0x0c, 0x0e), 0.6)
    h, s, v = _hsv(out)
    assert 0.45 <= v <= 0.6
    assert s < 0.15 and min(out) >= 0.8 * max(out)  # beyazimsi


def test_ekran_renk_doygun_parlak_degismez():
    for giris in ((255, 0, 0), (0, 0, 255), (0, 255, 0), (255, 128, 0)):
        out = ekran_renk(giris, 0.6)
        h, s, v = _hsv(out)
        assert _ton_farki(_hsv(giris)[0], h) <= 2 and abs(v - 1.0) < 1e-9


def test_ekran_renk_canlilik_doygunlugu_artirir_cift_artirma_yok():
    giris = (150, 110, 90)  # soluk ton
    az, cok = ekran_renk(giris, 0.0), ekran_renk(giris, 1.0)
    assert _hsv(cok)[1] > _hsv(az)[1]
    assert abs(_hsv(az)[1] - _hsv(giris)[1]) < 0.02  # canlilik 0: doygunluk ayni
    assert abs(_hsv(cok)[1] - min(1.0, _hsv(giris)[1] * 2.5)) < 0.02


def test_ekran_renk_parlaklik_egrisi():
    for v_in in (0.0, 0.1, 0.3, 0.6, 0.9):
        c = int(round(v_in * 255))
        out = ekran_renk((c, 0, 0) if c else (0, 0, 0), 0.5)
        beklenen = 0.45 + 0.55 * min(1.0, (c / 255.0) / 0.6)
        assert abs(max(out) / 255.0 - beklenen) <= 1.0 / 255 + 1e-9


def test_ekran_renk_kalibrasyon_sonrasi_koyu_turuncu_yanar(app):
    msi = {"parlaklik": 0.8, "gama": 1.0, "r": 1.0, "g": 0.75, "b": 0.65}
    out = app.calibrate(ekran_renk((0x70, 0x2a, 0x00), 0.6), msi)
    assert out[0] >= 60 and out[0] > out[1] >= out[2]
    eski = app.calibrate((0x70, 0x2a, 0x00), msi)
    assert eski[0] < 40  # duzeltme oncesi neredeyse sonuktu
