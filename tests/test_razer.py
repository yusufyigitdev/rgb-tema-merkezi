"""Uretici programlariyla birlikte calisma: sahte Synapse, G HUB, Aura ve GameSense ile."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


def fake_server(handler_fn):
    calls = []

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _do(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n).decode()) if n else None
            code, data = handler_fn(self, body, calls)
            raw = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        do_POST = do_PUT = do_DELETE = do_GET = _do

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, calls


@pytest.fixture
def chroma(app, monkeypatch):
    def h(req, body, calls):
        if not req.headers.get("Host", "").startswith("localhost"):
            return 400, {}  # gercek Synapse de boyle: "Invalid Hostname"
        calls.append((req.command, req.path, body))
        if req.command == "POST":
            return 200, {"sessionid": 1, "uri": "http://localhost:{}/chromasdk".format(srv.server_port)}
        return 200, {"result": 0}
    srv, calls = fake_server(h)
    monkeypatch.setattr(app, "CHROMA_PORT", srv.server_port)
    monkeypatch.setattr(app.RazerBridge, "settle", 0.1)
    monkeypatch.setattr(app, "running_exes", lambda: {"razerappengine.exe"})  # Synapse acik
    monkeypatch.setenv("RGB_CHROMA_TEST", "1")
    app.reset_vendor_cache()
    yield calls
    srv.shutdown()


def wait_for(cond, t=8.0):
    end = time.time() + t
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def test_renk_bgr_sirasinda(app):
    assert app.chroma_color((0x11, 0x22, 0x33)) == 0x332211


def test_synapse_oturum_acar_renk_gonderir_ve_kapatir(app, chroma):
    b = app.RazerBridge()
    b.set_color((80, 121, 133))
    assert wait_for(lambda: any(c[0] == "PUT" and c[1].endswith("/keyboard") for c in chroma))
    post = [c for c in chroma if c[0] == "POST"][0]
    assert post[1] == "/razer/chromasdk" and post[2]["title"] == "RGB Tema Merkezi"
    kb = [c for c in chroma if c[0] == "PUT" and c[1].endswith("/keyboard")][0]
    assert kb[2] == {"effect": "CHROMA_STATIC", "param": {"color": 80 | (121 << 8) | (133 << 16)}}
    assert wait_for(lambda: b.ok)
    b.pause(True)  # pencere acilinca arka plan oturumu birakir
    assert wait_for(lambda: any(c[0] == "DELETE" for c in chroma))


def test_oturum_acilinca_renk_tekrar_gonderilir(app, chroma):
    """Synapse yeni oturumda ilk rengi yok sayabiliyor: ilk saniyelerde birkac kez gonderilmeli."""
    b = app.RazerBridge()
    b.set_color((1, 2, 3))
    assert wait_for(lambda: sum(1 for c in chroma if c[1].endswith("/keyboard")) >= 3)
    b.close()


class Dev:
    def __init__(self, name):
        self.name, self.leds, self.zones, self.modes, self.got = name, [0], [], [], []

    def set_color(self, c, fast=False):
        self.got.append(c)


class FakeBridge:
    broken = False

    def __init__(self):
        self.sent = []
        self.paused = []

    def set_color(self, rgb):
        self.sent.append(rgb)

    def pause(self, flag=True):
        self.paused.append(flag)


def test_uretici_varken_o_markaya_openrgb_ile_yazilmaz(app, monkeypatch):
    monkeypatch.setattr(app.RazerBridge, "available", classmethod(lambda c: True))
    monkeypatch.setattr(app.LogitechBridge, "available", classmethod(lambda c: True))
    for cls in (app.AsusBridge, app.SteelSeriesBridge):
        monkeypatch.setattr(cls, "available", classmethod(lambda c: False))
    app.reset_vendor_cache()

    class Cl:
        devices = [Dev("Razer BlackWidow V4 X"), Dev("Logitech G203 Lightsync"), Dev("MSI B550M"),
                   Dev("ASUS TUF Radeon RX 6700 XT")]
    rz, lg = FakeBridge(), FakeBridge()
    monkeypatch.setitem(app.BRIDGES, "razer", rz)
    monkeypatch.setitem(app.BRIDGES, "logitech", lg)
    s = {"hedef": "#A8E6FF", "cihazlar": {}}
    res = app.apply_all(Cl, s)
    razer, logi, msi, asus = Cl.devices
    # ayni renk hem ureticinin programina hem OpenRGB ile cihaza gider
    assert razer.got and logi.got and msi.got and asus.got
    assert len(rz.sent) == 1 and len(lg.sent) == 1 and all(e is None for _, _, e in res)

    # ayar kapatilinca ureticinin programina gonderilmez
    s["uyumlu_mod"] = False
    app.reset_vendor_cache()
    app.apply_all(Cl, s)
    assert len(rz.sent) == 1


def test_canli_modda_kopru_durur(app, monkeypatch):
    monkeypatch.setattr(app.RazerBridge, "available", classmethod(lambda c: True))
    for cls in (app.LogitechBridge, app.AsusBridge, app.SteelSeriesBridge):
        monkeypatch.setattr(cls, "available", classmethod(lambda c: False))
    app.reset_vendor_cache()

    class Cl:
        devices = [Dev("Razer BlackWidow V4 X"), Dev("MSI B550M")]
    rz = FakeBridge()
    monkeypatch.setitem(app.BRIDGES, "razer", rz)
    s = {"hedef": "#A8E6FF", "cihazlar": {}}
    app.apply_all(Cl, s, live=True)
    assert rz.sent == [] and rz.paused == [True]
    assert Cl.devices[0].got and Cl.devices[1].got  # OpenRGB yazimi suruyor
    app.apply_all(Cl, s)
    assert len(rz.sent) == 1


def test_openrgbnin_gormedigi_cihazlara_da_gonderilir(app, monkeypatch):
    for cls in app.VENDORS:
        monkeypatch.setattr(cls, "available", classmethod(lambda c, k=cls.key: k == "steelseries"))
    app.reset_vendor_cache()
    ss = FakeBridge()
    monkeypatch.setitem(app.BRIDGES, "steelseries", ss)

    class Cl:
        devices = [Dev("MSI B550M")]
    app.apply_all(Cl, {"hedef": "#A8E6FF", "cihazlar": {}})
    assert len(ss.sent) == 1


def test_birlikte_calisilan_program_icin_uyari_yok(app, monkeypatch):
    monkeypatch.setattr(app, "find_running_rgb_apps",
                        lambda: [app.CHROMA_CONFLICT, "Logitech G HUB", "Corsair iCUE"])
    monkeypatch.setattr(app.RazerBridge, "available", classmethod(lambda c: True))
    monkeypatch.setattr(app.LogitechBridge, "available", classmethod(lambda c: True))
    app.reset_vendor_cache()
    assert app.find_conflicts({}) == ["Corsair iCUE"]
    assert app.find_conflicts({"cakisma_yoksay": ["Corsair iCUE"]}) == []
    app.reset_vendor_cache()
    assert app.CHROMA_CONFLICT in app.find_conflicts({"uyumlu_mod": False})


def test_arka_plan_rengi_kalibrasyonla(app):
    cal = {"parlaklik": 1.0, "gama": 1.0, "r": 1.0, "g": 1.0, "b": 1.0}
    s = {"hedef": "#A8E6FF", "cihazlar": {"Razer BlackWidow V4 X": cal}}
    assert app.razer_out(s) == app.calibrate((0xA8, 0xE6, 0xFF), cal)  # pencerenin gonderdigiyle ayni
    s["isiklar_kapali"] = True
    assert app.razer_out(s) == (0, 0, 0)


def test_logitech_yuzde_olarak_gonderir(app, monkeypatch):
    log = []

    class Fn:
        def __init__(self, name, ret=True):
            self.name, self.ret = name, ret

        def __call__(self, *a):
            log.append((self.name,) + a)
            return self.ret

    class Dll:
        LogiLedInit = Fn("init")
        LogiLedSetTargetDevice = Fn("hedef")
        LogiLedSetLighting = Fn("renk")
        LogiLedShutdown = Fn("kapat")
    monkeypatch.setattr(app.LogitechBridge, "available", classmethod(lambda c: True))
    monkeypatch.setattr(app.LogitechBridge, "_load", lambda self: Dll())
    monkeypatch.setattr(app.LogitechBridge, "settle", 0.0)
    b = app.LogitechBridge()
    b.set_color((255, 128, 0))
    assert wait_for(lambda: ("renk", 100, 50, 0) in log)
    assert log[0] == ("init",) and ("hedef", 7) in log
    b.pause(True)
    assert wait_for(lambda: ("kapat",) in log)


def test_logitech_izin_yoksa_hata_ve_geri_donus(app, monkeypatch):
    class Dll:
        @staticmethod
        def LogiLedInit():
            return False
    monkeypatch.setattr(app.LogitechBridge, "available", classmethod(lambda c: True))
    monkeypatch.setattr(app.LogitechBridge, "_load", lambda self: Dll())
    b = app.LogitechBridge()
    b.last_try = -100
    b.set_color((1, 2, 3))
    assert wait_for(lambda: b.fails >= 1)
    assert not b.ok


def test_aura_her_isiga_bgr_yazar_ve_uygular(app, monkeypatch):
    class Light:
        Color = 0

    class AuraDev:
        def __init__(self):
            self.Lights = [Light(), Light()]
            self.applied = 0

        def Apply(self):
            self.applied += 1

    devs = [AuraDev(), AuraDev()]

    class Sdk:
        released = False

        def SwitchMode(self):
            pass

        def Enumerate(self, t):
            assert t == 0
            return devs

        def ReleaseControl(self, f):
            Sdk.released = True
    monkeypatch.setattr(app.AsusBridge, "_thread_init", lambda self: setattr(self, "sdk", None))
    monkeypatch.setattr(app.AsusBridge, "_connect", lambda self: Sdk())
    monkeypatch.setattr(app.AsusBridge, "available", classmethod(lambda c: True))
    b = app.AsusBridge()
    b.set_color((0x11, 0x22, 0x33))
    assert wait_for(lambda: all(d.applied for d in devs))
    assert all(lt.Color == 0x332211 for d in devs for lt in d.Lights)
    b.pause(True)
    assert wait_for(lambda: Sdk.released)


def test_steelseries_gamesense(app, monkeypatch):
    def h(req, body, calls):
        calls.append((req.path, body))
        if req.path == "/bind_game_event" and body["handlers"][0]["device-type"] == "rgb-103-zone":
            return 400, {"error": "bilinmeyen"}
        return 200, {}
    srv, calls = fake_server(h)
    monkeypatch.setattr(app, "steelseries_address", lambda: "127.0.0.1:{}".format(srv.server_port))
    monkeypatch.setattr(app.SteelSeriesBridge, "available", classmethod(lambda c: True))
    b = app.SteelSeriesBridge()
    b.set_color((10, 20, 30))
    assert wait_for(lambda: any(p == "/game_event" for p, _ in calls))
    meta = [bd for p, bd in calls if p == "/game_metadata"][0]
    assert meta["game"] == app.SS_GAME
    binds = [bd for p, bd in calls if p == "/bind_game_event"]
    kb = [bd for bd in binds if bd["event"] == "RENK_KLAVYE"][0]
    assert kb["handlers"] == [{"device-type": "rgb-per-key-zones", "zone": "all", "mode": "context-color",
                               "context-frame-key": "renk"}]
    ev = [bd for p, bd in calls if p == "/game_event"][0]
    assert ev["data"]["frame"] == {"renk": {"red": 10, "green": 20, "blue": 30}}
    b.pause(True)
    assert wait_for(lambda: any(p == "/stop_game" for p, _ in calls))
    srv.shutdown()


def test_cihaz_sahipligi(app):
    assert app.RazerBridge.owns("Razer BlackWidow V4 X")
    assert app.LogitechBridge.owns("Logitech G203 Lightsync")
    assert app.AsusBridge.owns("ASUS TUF Radeon RX 6700 XT Gaming OC")
    assert app.SteelSeriesBridge.owns("SteelSeries Apex 7")
    assert not app.AsusBridge.owns("MSI B550M PRO-VDH (MS-7C95)")


def test_dinamik_aydinlatma_temaya_baglanir(app, monkeypatch):
    import sys
    import types
    reg = {}

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    w = types.SimpleNamespace(
        HKEY_CURRENT_USER=1, REG_DWORD=4,
        CreateKey=lambda root, path: Key(),
        OpenKey=lambda root, path: Key(),
        SetValueEx=lambda k, name, _r, _t, v: reg.__setitem__(name, v),
        QueryValueEx=lambda k, name: (reg[name], 4) if name in reg else (_ for _ in ()).throw(OSError()))
    monkeypatch.setitem(sys.modules, "winreg", w)
    monkeypatch.setattr(app.sys, "platform", "win32")
    assert app.dynamic_lighting_follows_theme()  # Windows varsayilani: acik
    app.set_dynamic_lighting_follow(False)
    assert reg == {"UseSystemAccentColor": 0} and not app.dynamic_lighting_follows_theme()
    app.set_dynamic_lighting_follow(True)
    assert reg == {"UseSystemAccentColor": 1, "AmbientLightingEnabled": 1}
    assert app.dynamic_lighting_follows_theme()


def test_synapse_kapaliyken_kanal_acik_olsa_da_openrgb_kullanilir(app, chroma, monkeypatch):
    """Chroma servisi Synapse kapaliyken de oturum kabul ediyor; klavye o zaman gokkusagina dusuyordu."""
    monkeypatch.setattr(app, "running_exes", lambda: {"rzsdkserver.exe", "rzappengine.exe"})
    app.reset_vendor_cache()
    assert not app.RazerBridge.available()
    monkeypatch.setattr(app, "running_exes", lambda: {"razerappengine.exe"})
    app.reset_vendor_cache()
    assert app.RazerBridge.available()




class WantBridge:
    """Gercek kopru gibi son istenen rengi (want) ve durdurulma durumunu (paused) tutar."""
    broken = False

    def __init__(self):
        self.sent, self.pauses = [], []
        self.want, self.paused = None, False

    def set_color(self, rgb):
        self.sent.append(rgb)
        self.want, self.paused = tuple(rgb), False

    def pause(self, flag=True):
        self.pauses.append(flag)
        self.paused = bool(flag)


def test_canli_modda_openrgbde_cihazi_olmayan_uretici_tema_rengini_tutar(app, monkeypatch):
    # OpenRGB'nin goremedigi Logitech fare: kopru durursa tema rengini kaybeder
    monkeypatch.setattr(app.RazerBridge, "available", classmethod(lambda c: True))
    monkeypatch.setattr(app.LogitechBridge, "available", classmethod(lambda c: True))
    for cls in (app.AsusBridge, app.SteelSeriesBridge):
        monkeypatch.setattr(cls, "available", classmethod(lambda c: False))
    app.reset_vendor_cache()

    class Cl:
        devices = [Dev("Razer BlackWidow V4 X"), Dev("MSI B550M")]
    rz, lg = FakeBridge(), WantBridge()
    monkeypatch.setitem(app.BRIDGES, "razer", rz)
    monkeypatch.setitem(app.BRIDGES, "logitech", lg)
    s = {"hedef": "#A8E6FF", "cihazlar": {}}
    renk = lambda name, cal: (255, 0, 0)  # canli renk (ekran)
    for _ in range(5):
        app.apply_all(Cl, s, out_fn=renk, live=True)
    assert rz.sent == [] and rz.paused and all(rz.paused)
    assert lg.pauses == [] and lg.sent == [app.vendor_out(s, app.LogitechBridge)]  # bir kez, sabit renk
    assert lg.sent[0] != (255, 0, 0)
    lg.pause(True)  # pencere acilip kapandi: kopru durduruldu
    app.apply_all(Cl, s, out_fn=renk, live=True)
    assert len(lg.sent) == 2
    s["hedef"] = "#FF8800"  # tema degisti
    app.apply_all(Cl, s, out_fn=renk, live=True)
    assert len(lg.sent) == 3 and lg.sent[-1] == app.vendor_out(s, app.LogitechBridge)
