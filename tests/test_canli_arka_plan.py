"""Canli modlar (nefes, dongu, ekran) pencere kapaliyken arka plan yardimcisinda calisir."""
import threading
import time

import numpy as np


class Dev:
    def __init__(self, name, typ="MOTHERBOARD"):
        self.name, self.leds, self.zones, self.modes, self.got = name, [0], [], [], []
        self.type = type("T", (), {"name": typ})()

    def set_color(self, c, fast=False):
        self.got.append((c.red, c.green, c.blue))


class Client:
    def __init__(self, devs):
        self.devices = devs
        self.disconnected = False

    def disconnect(self):
        self.disconnected = True


class Cap:
    created = 0
    closed = 0

    def __init__(self, w=64, h=36):
        type(self).created += 1
        self.backend = "sahte"

    def grab(self):
        img = np.zeros((36, 64, 3), np.uint8)
        img[..., 2] = 220
        return img

    def close(self):
        type(self).closed += 1


def calistir(app, monkeypatch, efekt, gui, sure=0.5, devs=None, connect_fn=None, kosul=None, sonra=None):
    s = app.load_settings()
    s["efekt"] = efekt
    app.save_settings(s)
    monkeypatch.setattr(app, "gui_running", lambda: gui)
    devs = devs if devs is not None else [Dev("MSI B550M"), Dev("Razer BlackWidow", "KEYBOARD")]
    client = Client(devs)
    Cap.created = Cap.closed = 0
    stop = threading.Event()
    fn = connect_fn or (lambda retries=1, wait=2.0: client)
    t = threading.Thread(target=app.live_loop, args=(stop,),
                         kwargs={"fps": 30, "connect_fn": fn, "capturer_cls": Cap}, daemon=True)
    t.start()
    bitis = time.time() + 5.0  # kosul saglanana dek bekle (en cok 5 sn), yoksa sabit sure
    if kosul is not None:
        while time.time() < bitis and not kosul(devs):
            time.sleep(0.02)
        if sonra is not None:
            sonra(devs)
    else:
        time.sleep(sure)
    stop.set()
    t.join(3)
    assert not t.is_alive()
    return devs


def test_pencere_kapaliyken_ekran_modu_calisir(app, monkeypatch):
    devs = calistir(app, monkeypatch, "ekran", False, kosul=lambda ds: all(d.got for d in ds))
    assert Cap.created == 1 and Cap.closed == 1
    for d in devs:
        assert d.got
        r, g, b = d.got[-1]
        assert b > r and b > g


def test_pencere_acikken_arka_plan_yazmaz(app, monkeypatch):
    devs = calistir(app, monkeypatch, "ekran", True)
    assert all(not d.got for d in devs)
    assert Cap.created == 0


def test_sabitte_hafif_kalir(app, monkeypatch):
    devs = calistir(app, monkeypatch, "sabit", False)
    assert Cap.created == 0 and all(not d.got for d in devs)


def test_pencere_acilinca_yazma_durur(app, monkeypatch):
    s = app.load_settings()
    s["efekt"] = "ekran"
    app.save_settings(s)
    durum = {"gui": False, "sorgu": 0}

    def gui():
        durum["sorgu"] += 1
        return durum["gui"]
    monkeypatch.setattr(app, "gui_running", gui)
    devs = [Dev("MSI B550M")]
    client = Client(devs)
    Cap.created = Cap.closed = 0
    stop = threading.Event()
    t = threading.Thread(target=app.live_loop, args=(stop,),
                         kwargs={"fps": 30, "connect_fn": lambda retries=1, wait=2.0: client,
                                 "capturer_cls": Cap}, daemon=True)
    t.start()
    bitis = time.time() + 5
    while time.time() < bitis and len(devs[0].got) < 3:
        time.sleep(0.02)
    assert len(devs[0].got) >= 3
    durum["gui"] = True  # pencere acildi
    bitis = time.time() + 5
    while time.time() < bitis and Cap.closed < 1:
        time.sleep(0.02)
    assert Cap.closed == 1
    time.sleep(0.1)
    n = len(devs[0].got)
    time.sleep(0.4)
    assert len(devs[0].got) == n  # artik yazmiyor
    stop.set()
    t.join(3)
    assert Cap.closed == 1 and not t.is_alive()


def test_gui_sorgusu_sinirli(app, monkeypatch):
    sayac = []
    monkeypatch.setattr(app, "gui_running", lambda: sayac.append(1) or False)
    s = app.load_settings()
    s["efekt"] = "nefes"
    app.save_settings(s)
    devs = [Dev("MSI B550M")]
    stop = threading.Event()
    t = threading.Thread(target=app.live_loop, args=(stop,),
                         kwargs={"fps": 60, "connect_fn": lambda retries=1, wait=2.0: Client(devs),
                                 "capturer_cls": Cap}, daemon=True)
    t.start()
    time.sleep(1.0)
    stop.set()
    t.join(3)
    assert len(devs[0].got) > 20 and len(sayac) <= 6


def test_nefes_ve_dongu_yazar(app, monkeypatch):
    for mod in ("nefes", "dongu"):
        devs = calistir(app, monkeypatch, mod, False, kosul=lambda ds: all(d.got for d in ds))
        assert all(d.got for d in devs) and Cap.created == 0


def test_baglanti_hatasinda_cokmez(app, monkeypatch):
    monkeypatch.setattr(app, "LIVE_RECONNECT_WAIT", 0.05, raising=False)
    sayac = []

    def kotu(retries=1, wait=2.0):
        sayac.append(1)
        raise ConnectionError("yok")
    calistir(app, monkeypatch, "nefes", False, sure=0.4, connect_fn=kotu)
    assert len(sayac) >= 2


def test_canli_modda_tutma_dongusu_kopruyu_durdurur(app, monkeypatch):
    class B:
        def __init__(self):
            self.sent, self.paused = [], []

        def set_color(self, rgb):
            self.sent.append(rgb)

        def pause(self, flag=True):
            self.paused.append(flag)

    class V:
        key = "razer"

    b = B()
    monkeypatch.setitem(app.BRIDGES, "razer", b)
    monkeypatch.setattr(app, "VENDORS", [V])
    monkeypatch.setattr(app, "vendor_on", lambda cls, st: True)
    monkeypatch.setattr(app, "vendor_out", lambda st, cls, *a: (1, 2, 3))
    monkeypatch.setattr(app, "gui_running", lambda: False)
    monkeypatch.setattr(app.time, "sleep", lambda s: (_ for _ in ()).throw(StopIteration()))
    for mod in ("nefes", "dongu", "ekran"):
        s = app.load_settings()
        s["efekt"] = mod
        app.save_settings(s)
        try:
            app.bridges_hold_loop()
        except StopIteration:
            pass
    assert b.sent == [] and b.paused == [True] * 3
    s = app.load_settings()
    s["efekt"] = "sabit"
    app.save_settings(s)
    try:
        app.bridges_hold_loop()
    except StopIteration:
        pass
    assert b.sent == [(1, 2, 3)]
