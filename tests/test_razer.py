"""Razer Synapse ile birlikte calisma: sahte bir Chroma SDK sunucusuyla."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


@pytest.fixture
def chroma(app, monkeypatch):
    calls = []

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n).decode()) if n else None

        def _ok(self, data):
            raw = json.dumps(data).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):
            if not self.headers.get("Host", "").startswith("localhost"):
                self.send_response(400)  # gercek Synapse de boyle: "Invalid Hostname"
                self.end_headers()
                return
            calls.append(("POST", self.path, self._body()))
            self._ok({"sessionid": 1, "uri": "http://localhost:{}/chromasdk".format(srv.server_port)})

        def do_PUT(self):
            calls.append(("PUT", self.path, self._body()))
            self._ok({"result": 0})

        def do_DELETE(self):
            calls.append(("DELETE", self.path, None))
            self._ok({"result": 0})

    srv = ThreadingHTTPServer(("localhost", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(app, "CHROMA_PORT", srv.server_port)
    monkeypatch.setenv("RGB_CHROMA_TEST", "1")
    app._chroma_cache["t"] = 0.0
    yield calls
    srv.shutdown()


def wait_for(cond, t=6.0):
    end = time.time() + t
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def test_renk_bgr_sirasinda(app):
    assert app.chroma_color((0x11, 0x22, 0x33)) == 0x332211


def test_kopru_oturum_acar_renk_gonderir_ve_kapatir(app, chroma):
    b = app.ChromaBridge()
    b.set_color((80, 121, 133))
    assert wait_for(lambda: any(c[0] == "PUT" and c[1].endswith("/keyboard") for c in chroma))
    post = [c for c in chroma if c[0] == "POST"][0]
    assert post[1] == "/razer/chromasdk" and post[2]["title"] == "RGB Tema Merkezi"
    kb = [c for c in chroma if c[0] == "PUT" and c[1].endswith("/keyboard")][0]
    assert kb[2] == {"effect": "CHROMA_STATIC", "param": {"color": 80 | (121 << 8) | (133 << 16)}}
    assert wait_for(lambda: b.ok)
    b.pause(True)  # pencere acilinca arka plan oturumu birakir
    assert wait_for(lambda: any(c[0] == "DELETE" for c in chroma))


def test_kopru_oturumu_canli_tutar(app, chroma):
    b = app.ChromaBridge()
    b.set_color((1, 2, 3))
    assert wait_for(lambda: any(c[1].endswith("/heartbeat") for c in chroma), t=10)
    b.close()


def test_synapse_varken_razer_openrgb_ile_yazilmaz(app, chroma):
    class Dev:
        def __init__(self, name):
            self.name, self.leds, self.zones, self.modes, self.got = name, [0], [], [], []

        def set_color(self, c, fast=False):
            self.got.append(c)

    class Cl:
        devices = [Dev("Razer BlackWidow V4 X"), Dev("MSI B550M")]
    sent = []

    class FakeBridge:
        def set_color(self, rgb):
            sent.append(rgb)
    app.CHROMA["bridge"] = FakeBridge()
    s = {"hedef": "#A8E6FF", "cihazlar": {}}
    res = app.apply_all(Cl, s)
    razer, msi = Cl.devices
    assert razer.got == [] and msi.got  # Razer'e OpenRGB ile dokunulmadi
    assert len(sent) == 1 and all(e is None for _, _, e in res)
    assert app.prepare_device(razer) is None

    # ayar kapatilinca eskisi gibi OpenRGB ile yazilir
    s["uyumlu_mod"] = False
    app._chroma_cache["t"] = 0.0
    app.apply_all(Cl, s)
    assert razer.got


def test_synapse_birlikte_calisiyorsa_uyari_yok(app, chroma, monkeypatch):
    monkeypatch.setattr(app, "find_running_rgb_apps", lambda: [app.CHROMA_CONFLICT, "Logitech G HUB"])
    assert app.find_conflicts({}) == ["Logitech G HUB"]
    assert app.find_conflicts({"cakisma_yoksay": ["Logitech G HUB"]}) == []
    assert app.CHROMA_CONFLICT in app.find_conflicts({"uyumlu_mod": False})


def test_arka_plan_rengi_kalibrasyonla(app):
    s = {"hedef": "#A8E6FF", "cihazlar": {"Razer BlackWidow V4 X": {"parlaklik": 1.0, "gama": 1.0, "r": 1.0, "g": 1.0, "b": 1.0}}}
    cal = s["cihazlar"]["Razer BlackWidow V4 X"]
    assert app.razer_out(s) == app.calibrate((0xA8, 0xE6, 0xFF), cal)  # pencerenin gonderdigiyle ayni
    s["isiklar_kapali"] = True
    assert app.razer_out(s) == (0, 0, 0)
