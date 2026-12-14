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
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            pass
    kilit.close()


def test_donanima_kayit_yalnizca_degisince(app):
    class Mode:
        def __init__(self, name, flags):
            self.name, self.flags, self.color_mode = name, flags, 3

    class Dev:
        def __init__(self, name, savable):
            self.name = name
            self.modes = [Mode("Direct", 32), Mode("Static", 304 if savable else 64)]
            self.log = []
            self.leds, self.zones = [0], []

        def set_mode(self, md, save=False):
            self.log.append((md.name, save, md.color_mode))

        def set_color(self, c, fast=False):
            self.log.append(("renk",))

    class Cl:
        devices = [Dev("Anakart", True), Dev("Klavye", False)]
    s = {"cihazlar": {"Anakart": {"r": 1.0}, "Klavye": {"r": 1.0}}}
    res = [("Anakart", (10, 20, 30), None), ("Klavye", (10, 20, 30), None)]
    assert app.save_to_hardware(Cl, s, res) is False  # varsayilan kapali: hafizaya hic yazilmaz
    assert Cl.devices[0].log == []
    s["donanima_yaz"] = True
    assert app.save_to_hardware(Cl, s, res) is True
    fan, kb = Cl.devices
    # kaydedilebilir moda gec, renk yaz, kaydet, canli moda (Direct) don ve rengi yeniden yaz
    assert fan.log == [("Static", False, 1), ("renk",), ("Static", True, 1), ("Direct", False, 3), ("renk",)]
    assert kb.log == []  # kayit desteklemeyen cihaza dokunulmaz
    fan.log.clear()
    assert app.save_to_hardware(Cl, s, res) is False  # ayni renk: hafizaya tekrar yazilmaz
    assert fan.log == []
    app.save_to_hardware(Cl, s, [("Anakart", (40, 50, 60), None)])
    assert ("Static", True, 1) in fan.log


def test_dugmeyle_kayit_anahtar_kapaliyken_de_yazar(app):
    class Mode:
        def __init__(self, name, flags):
            self.name, self.flags, self.color_mode = name, flags, 3

    class Dev:
        name = "Anakart"
        modes = [Mode("Direct", 32), Mode("Static", 304)]
        leds, zones, saves = [0], [], 0

        def set_mode(self, md, save=False):
            Dev.saves += int(save)

        def set_color(self, c, fast=False):
            pass

    class Cl:
        devices = [Dev()]
    s = {"cihazlar": {"Anakart": {}}, "donanim_kayit": {"Anakart": "v2:#000000:1"}}
    res = [("Anakart", (1, 2, 3), None)]
    assert app.save_to_hardware(Cl, s, res, force=True) is True
    assert app.save_to_hardware(Cl, s, res, force=True) is True  # dugme her basista yazar
    assert Dev.saves == 2


def test_cakisan_program_listesi(app):
    names = [n for n, _ in app.CONFLICTS]
    assert any("MSI" in n for n in names) and any("Razer" in n for n in names)
