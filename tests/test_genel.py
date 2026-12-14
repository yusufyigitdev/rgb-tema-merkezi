import re
import string
import types


def test_renk_donusumu(app):
    assert app.hex_to_rgb("#834633") == (0x83, 0x46, 0x33)
    assert app.rgb_to_hex((1, 2, 255)) == "#0102FF"


def test_kalibrasyon_sinirlar(app):
    cal = {"r": 1.0, "g": 1.0, "b": 1.0, "gama": 1.0, "parlaklik": 1.0}
    assert app.calibrate((255, 255, 255), cal) == (255, 255, 255)
    assert app.calibrate((0, 0, 0), cal) == (0, 0, 0)
    cal["r"] = 5.0
    assert max(app.calibrate((255, 10, 10), cal)) <= 255


def test_ceviri_yer_tutuculari_eslesir(app):
    fmt = string.Formatter()
    for tr, en in app.EN.items():
        a = sorted(f for _, f, _, _ in fmt.parse(tr) if f is not None)
        b = sorted(f for _, f, _, _ in fmt.parse(en) if f is not None)
        assert a == b, (tr, en)


def test_ceviri_desenleri_derlenir(app):
    for pat, _tpl in app.EN_PATTERNS:
        re.compile(pat)


def test_kendi_openrgb_varsa_ikincisi_baslatilmaz(app):
    app.sys = types.SimpleNamespace(platform="win32", argv=[], executable="x")
    app._port_open = lambda timeout=0.5: False
    app.os = types.SimpleNamespace(path=app.os.path, environ={})
    calls = []
    app.subprocess = types.SimpleNamespace(run=lambda *a, **k: calls.append(a), Popen=lambda *a, **k: calls.append(a),
                                           DEVNULL=None)
    app._openrgb_process_running = lambda: True
    app._system_openrgb_installed = lambda: False
    import os as real_os
    real_exists = real_os.path.exists
    try:
        real_os.path.exists = lambda p: True if p == app.BUNDLED_OPENRGB else real_exists(p)
        assert app.ensure_openrgb() is False
    finally:
        real_os.path.exists = real_exists
    assert calls == []


def test_tek_kopya_kilidi_yoklamalarla_tikanmaz(app):
    import socket
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    kilit = app._lock_port(port)
    assert kilit is not None
    assert app._lock_port(port) is None  # ikinci kopya acilamaz
    for _ in range(40):  # eskiden birkac yoklamadan sonra 'calismiyor' gorunuyordu
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            pass
    kilit.close()


def test_donanima_kayit_yalnizca_degisince(app):
    class Dev:
        def __init__(self, name):
            self.name, self.saves = name, 0

        def save_mode(self):
            self.saves += 1

    class Cl:
        devices = [Dev("Fan"), Dev("Mouse")]
    s = {"cihazlar": {"Fan": {"r": 1.0}, "Mouse": {"r": 1.0}}}
    res = [("Fan", (10, 20, 30), None), ("Mouse", (10, 20, 30), None)]
    assert app.save_to_hardware(Cl, s, res) is True
    assert app.save_to_hardware(Cl, s, res) is False  # ayni renk: hafizaya tekrar yazilmaz
    assert [d.saves for d in Cl.devices] == [1, 1]
    res2 = [("Fan", (40, 50, 60), None), ("Mouse", (10, 20, 30), RuntimeError("x"))]
    app.save_to_hardware(Cl, s, res2)
    assert [d.saves for d in Cl.devices] == [2, 1]
