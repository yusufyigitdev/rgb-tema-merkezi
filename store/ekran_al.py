"""Store sayfasi icin ekran goruntuleri: Store surumunun penceresini ornek cihazlarla acip kaydeder.
Kullanim: QT_QPA_PLATFORM=offscreen python store/ekran_al.py"""
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import arayuz  # noqa: E402
from conftest import load_app  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from qfluentwidgets import Theme, setTheme  # noqa: E402
from test_arayuz import DEVS, C  # noqa: E402

qapp = QApplication([])
setTheme(Theme.DARK)


def pump(sec):
    end = time.time() + sec
    while time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)


for lang in ("tr", "en"):
    m = load_app(tempfile.mkdtemp())
    sys.modules[m.__name__] = m
    m.PACKAGED, m.WIN_LOOK = True, False
    m.connect = lambda retries=1, wait=2.0: C()
    m.apply_all = lambda client, snap, out_fn=None, scale=None, log=True: [
        (d.name, m.hex_to_rgb(snap["hedef"]), None) for d in DEVS]
    m.get_brightness = lambda: 70
    m.start_resident = lambda: None
    m.LANG["v"] = lang
    for k, v in arayuz.EN_EXTRA.items():
        m.EN.setdefault(k, v)
    s = m.load_settings()
    name, led, acc = m.TEMALAR[2]
    s.update(hedef=led, tema=name)
    w = arayuz.MainWindow(m, s, None)
    w.resize(1376, 917)
    w.show()
    pump(6)  # "cihaz bulundu" bildirimi kapansin
    out = os.path.join(ROOT, "store", "ekran_" + lang)
    os.makedirs(out, exist_ok=True)
    for fn, page in (("temalar", w.p_themes), ("efekt", w.p_effects), ("cihaz", w.p_devices), ("ekran", w.p_windows),
                     ("acilis", w.p_auto)):
        w.switchTo(page)
        pump(1.2)
        w.grab().save(os.path.join(out, fn + ".png"))
    w.close()
