"""Yeni (Fluent) arayuz: pencere acilir, tum sayfalar kurulur, tema/efekt/cihaz islemleri hatasiz calisir.
Windows'u degistiren islevler sahte olanlarla degistirilir; test makinesine dokunulmaz."""
import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("qfluentwidgets")


class Z:
    def __init__(self, n, k):
        self.name, self.leds = n, list(range(k))


class D:
    def __init__(self, name, leds, zones):
        self.name, self.leds, self.zones, self.modes = name, list(range(leds)), zones, []


DEVS = [D("ASUS TUF Radeon RX 6700 XT Gaming OC", 4, [Z("GPU", 4)]),
        D("Razer Blackwidow V4 X", 120, [Z("Keyboard", 120)]),
        D("MSI B550M PRO-VDH (MS-7C95)", 60, [Z("JRAINBOW1", 12), Z("JRAINBOW2", 48)]),
        D("Logitech G203 Lightsync", 3, [Z("Logo", 3)])]


class C:
    devices = DEVS

    def disconnect(self):
        pass


@pytest.fixture
def win(app):
    yield from make_win(app)


@pytest.fixture
def store_win(app):
    """Microsoft Store surumu: paket icinde calisir, Windows gorunumune dokunmaz."""
    app.PACKAGED, app.WIN_LOOK = True, False
    yield from make_win(app)


def make_win(app):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import arayuz
    from PySide6.QtWidgets import QApplication
    calls = []
    app.connect = lambda retries=1, wait=2.0: C()
    app.apply_all = lambda client, snap, out_fn=None, scale=None, log=True: [(d.name, (10, 20, 30), None) for d in DEVS]
    app.get_brightness = lambda: 40
    app.km_status = lambda: None
    for fn in ("set_windows_accent", "set_wallpaper", "manual_switch", "set_taskbar_align", "set_transparency",
               "set_accent_places", "set_wall_style", "set_brightness_checked", "restart_explorer", "set_auto_theme",
               "set_startup", "make_shortcut", "start_resident"):
        setattr(app, fn, lambda *a, fn=fn, **k: calls.append(fn))
    app.check_update = lambda: None
    for k, v in arayuz.EN_EXTRA.items():
        app.EN.setdefault(k, v)
    qapp = QApplication.instance() or QApplication([])
    s = app.load_settings()
    app.GUI_SETTINGS["obj"] = s
    w = arayuz.MainWindow(app, s, None)
    w.show()
    yield w, calls, qapp
    w.close()


def pump(qapp, ms=300):
    import time
    end = time.time() + ms / 1000.0
    while time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)


def test_pencere_ve_sayfalar(win):
    w, calls, qapp = win
    for p in (w.p_themes, w.p_effects, w.p_windows, w.p_auto, w.p_devices, w.p_settings):
        w.switchTo(p)
        pump(qapp, 100)
    pump(qapp, 800)
    assert len(w.devices) == 4  # isik motoru sahte cihazlari buldu
    assert w.dev_stack.count() == 4


def test_tema_secimi_isiklari_ve_windowsu_degistirir(win):
    w, calls, qapp = win
    pump(qapp, 500)
    name, led, acc = w.m.TEMALAR[3]
    w.apply_theme(name, led, acc)
    pump(qapp, 600)
    assert w.settings["hedef"] == led and w.settings["tema"] == name
    assert "set_windows_accent" in calls
    assert w.tiles[(name, led)].selected


def test_efekt_ve_parlaklik(win):
    w, calls, qapp = win
    w.set_mode("nefes")
    assert w.engine.get("mode") == "nefes"
    w.set_lights_off(True)
    assert w.settings["isiklar_kapali"] is True
    w.set_lights_off(False)
    pump(qapp, 200)


def test_ozel_renk_ve_cihaz_sekmeleri_yeniden_kurulur(win):
    w, calls, qapp = win
    pump(qapp, 500)
    w.set_target("#123456")
    pump(qapp, 200)
    assert w.settings["hedef"] == "#123456"
    assert w.dev_stack.count() == 4


def test_ingilizce_metinler_eksiksiz(app):
    import arayuz
    for k, v in arayuz.EN_EXTRA.items():
        assert v and v != k or k in ("Mouse",), k


def test_efekt_dugmesine_tiklamak_modu_degistirir_ve_kaydeder(win):
    """Qt tiklama sinyali bool gonderir; dugme yine dogru modu secmeli ve kaydetmeli."""
    w, calls, qapp = win
    for mode in ("nefes", "dongu", "sabit"):
        w.efekt_seg.items[mode].click()
        pump(qapp, 100)
        assert w.engine.get("mode") == mode
        assert w.m.load_settings()["efekt"] == mode


def test_magaza_surumu_windowsa_dokunmaz(store_win):
    w, calls, qapp = store_win
    for p in (w.p_themes, w.p_effects, w.p_windows, w.p_auto, w.p_devices, w.p_settings):
        w.switchTo(p)
        pump(qapp, 100)
    pump(qapp, 500)
    assert len(w.devices) == 4
    name, led, acc = w.m.TEMALAR[3]
    w.apply_theme(name, led, acc)
    pump(qapp, 600)
    assert w.settings["hedef"] == led  # isiklar degisir
    assert not {"set_windows_accent", "set_wallpaper", "manual_switch", "set_auto_theme"} & set(calls)


def test_magaza_surumunde_windows_metni_gorunmez(store_win):
    from PySide6.QtWidgets import QLabel
    w, calls, qapp = store_win
    texts = " | ".join(x.text() for x in w.findChildren(QLabel))
    for bad in ("vurgu rengi", "uvar kâğıdı", "Görev çubuğu", "Dinamik Aydınlatma", "Otomatik geçiş", "Ctrl+Alt"):
        assert bad not in texts, bad
    assert "Monitör parlaklığı" in texts
