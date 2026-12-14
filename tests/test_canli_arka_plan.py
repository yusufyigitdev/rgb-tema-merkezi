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
        Cap.created += 1
        self.backend = "sahte"

    def grab(self):
        img = np.zeros((36, 64, 3), np.uint8)
        img[..., 2] = 220
        return img

    def close(self):
        Cap.closed += 1


class DegisenCap(Cap):
    """Ilk kareler degisir, sonra ekran sabit kalir."""

    def __init__(self, w=64, h=36):
        super().__init__(w, h)
        self.i = 0

    def grab(self):
        self.i += 1
        img = np.zeros((36, 64, 3), np.uint8)
        img[..., 2] = 100 + 10 * min(self.i, 12)
        return img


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
                                 "capturer_cls": DegisenCap}, daemon=True)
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


def test_canli_modda_tutma_dongusu_kopruye_karismaz(app, monkeypatch):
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
    # canli modda koprulere canli dongu karar verir (OpenRGB'de cihazi olan durur, olmayan tema
    # rengini tutar); tutma dongusu her 3 sn'de durdurup ona karsi calismaz
    assert b.sent == [] and b.paused == []
    s = app.load_settings()
    s["efekt"] = "sabit"
    app.save_settings(s)
    try:
        app.bridges_hold_loop()
    except StopIteration:
        pass
    assert b.sent == [(1, 2, 3)]


class Mode:
    def __init__(self, name):
        self.name = name


class ModDev(Dev):
    def __init__(self, name, typ="MOTHERBOARD"):
        super().__init__(name, typ)
        self.modes = [Mode("Direct"), Mode("Static")]
        self.set_mode_n = 0
        self.patla = 0

    def set_mode(self, md, save=False):
        self.set_mode_n += 1

    def set_color(self, c, fast=False):
        if self.patla:
            self.patla -= 1
            raise ConnectionError("koptu")
        super().set_color(c, fast)


def test_yeniden_baglaninca_mod_tekrar_ayarlanmaz(app, monkeypatch):
    # anakart her Direct ayarinda bir an kendi rengine donup kirpiyor: cihaz basina bir kez
    monkeypatch.setattr(app, "LIVE_RECONNECT_WAIT", 0.05, raising=False)
    d = ModDev("MSI B550M")
    d.patla = 2
    baglanti = []

    def fn(retries=1, wait=2.0):
        baglanti.append(1)
        return Client([d])
    calistir(app, monkeypatch, "nefes", False, devs=[d], connect_fn=fn,
             kosul=lambda ds: len(baglanti) >= 3 and ds[0].got)
    assert len(baglanti) >= 3 and d.set_mode_n == 1


class SabitCap(Cap):
    grabs = 0

    def grab(self):
        type(self).grabs += 1
        return super().grab()


def test_ekran_ayni_renkte_yazmayi_keser(app, monkeypatch):
    # ekran sabitken (ayni kare) yumusatma oturunca isiklara her karede ayni renk yazilmaz
    s = app.load_settings()
    s["efekt"] = "ekran"
    app.save_settings(s)
    monkeypatch.setattr(app, "gui_running", lambda: False)
    devs = [Dev("MSI B550M")]
    stop = threading.Event()
    t = threading.Thread(target=app.live_loop, args=(stop,),
                         kwargs={"fps": 60, "connect_fn": lambda retries=1, wait=2.0: Client(devs),
                                 "capturer_cls": DegisenCap}, daemon=True)
    t.start()
    time.sleep(1.5)  # ekran durdu, yumusatma oturdu
    n = len(devs[0].got)
    time.sleep(0.5)
    stop.set()
    t.join(3)
    assert n > 5 and len(devs[0].got) == n


def test_isiklar_kapaliyken_ekran_yakalanmaz(app, monkeypatch):
    s = app.load_settings()
    s["isiklar_kapali"] = True
    app.save_settings(s)
    SabitCap.grabs = 0
    devs = [Dev("MSI B550M")]
    monkeypatch.setattr(app, "gui_running", lambda: False)
    s["efekt"] = "ekran"
    app.save_settings(s)
    stop = threading.Event()
    t = threading.Thread(target=app.live_loop, args=(stop,),
                         kwargs={"fps": 30, "connect_fn": lambda retries=1, wait=2.0: Client(devs),
                                 "capturer_cls": SabitCap}, daemon=True)
    t.start()
    bitis = time.time() + 5
    while time.time() < bitis and not devs[0].got:
        time.sleep(0.02)
    time.sleep(0.2)
    stop.set()
    t.join(3)
    assert devs[0].got and devs[0].got[-1] == (0, 0, 0)
    assert SabitCap.grabs == 0


def test_ekran_yakalama_arka_ucu_kayda_yazilir(app, monkeypatch):
    kayit = []
    monkeypatch.setattr(app, "log_error", lambda t: kayit.append(t))
    calistir(app, monkeypatch, "ekran", False, kosul=lambda ds: all(d.got for d in ds))
    assert sum("sahte" in k for k in kayit) == 1


def test_bostayken_ayarlar_seyrek_okunur(app, monkeypatch):
    s = app.load_settings()
    s["efekt"] = "sabit"
    app.save_settings(s)
    gercek = app.load_settings
    sayac = []
    monkeypatch.setattr(app, "load_settings", lambda: sayac.append(1) or gercek())
    monkeypatch.setattr(app, "gui_running", lambda: False)
    stop = threading.Event()
    t = threading.Thread(target=app.live_loop, args=(stop,), daemon=True)
    t.start()
    time.sleep(1.4)
    stop.set()
    t.join(3)
    assert len(sayac) == 1  # bosta 3 sn'de bir


def test_yazma_kapisi_ayni_kareyi_atlar_30_snde_tazeler(app):
    saat = [0.0]
    kapi = app.LiveWriteGate(clock=lambda: saat[0])
    cl = Client([Dev("MSI B550M")])
    s = {"hedef": "#A8E6FF", "cihazlar": {}}
    fn = lambda name, cal: (10, 20, 30)
    assert kapi.due(cl, s, fn, 1.0)
    saat[0] = 1.0
    assert not kapi.due(cl, s, fn, 1.0)
    assert kapi.due(cl, s, lambda name, cal: (11, 20, 30), 1.0)  # renk degisti
    assert kapi.due(cl, s, lambda name, cal: (11, 20, 30), 0.5)  # parlaklik degisti
    assert not kapi.due(cl, s, lambda name, cal: (11, 20, 30), 0.5)
    assert kapi.due(Client(cl.devices), s, lambda name, cal: (11, 20, 30), 0.5)  # yeni baglanti
    kapi.reset()
    assert kapi.due(cl, s, fn, 1.0)
    saat[0] = 71.0
    assert kapi.due(cl, s, fn, 1.0)  # 30 sn gecti: tazele


def test_acilista_canli_modda_sabit_renk_yazilmaz(app, monkeypatch):
    # acilis/uyanis tekrarlari canli modu her seferinde tema rengine cevirip kirptirmasin
    for efekt, beklenen in (("ekran", 0), ("sabit", 1)):
        s = app.load_settings()
        s["efekt"] = efekt
        s["cihazlar"] = {}
        app.save_settings(s)
        d = ModDev("MSI B550M")
        yazim, kayit = [], []
        monkeypatch.setattr(app, "headless_lock", lambda: object())
        monkeypatch.setattr(app, "catch_up_theme", lambda st: None)
        monkeypatch.setattr(app, "gui_running", lambda: False)
        monkeypatch.setattr(app.time, "sleep", lambda s: None)
        monkeypatch.setattr(app, "connect", lambda retries=1, wait=2.0: Client([d]))
        monkeypatch.setattr(app, "apply_all", lambda *a, **k: yazim.append(1) or [])
        monkeypatch.setattr(app, "save_to_hardware", lambda cl, st, res: kayit.append(res))
        app.run_headless(wake=True)
        assert (len(yazim) > 0) == bool(beklenen), efekt
        assert d.set_mode_n == 1 and kayit  # mod bir kez ayarlandi, donanim kaydi suruyor
        if efekt == "ekran":
            name, out, err = kayit[-1][0]
            assert name == "MSI B550M" and err is None and len(out) == 3


class KoyuCap(Cap):
    def grab(self):
        img = np.zeros((36, 64, 3), np.uint8)
        img[...] = (0x70, 0x2a, 0x00)
        return img


def test_arka_plan_ekran_renk_kalibrasyondan_once(app, monkeypatch):
    from isik_motoru import ekran_renk
    monkeypatch.setattr(app, "calibrate", lambda rgb, cal: tuple(rgb))
    s = app.load_settings()
    s["efekt"] = "ekran"
    app.save_settings(s)
    vivid = float(s.get("ekran_canlilik", 0.6))
    monkeypatch.setattr(app, "gui_running", lambda: False)
    devs = [Dev("MSI B550M")]
    stop = threading.Event()
    t = threading.Thread(target=app.live_loop, args=(stop,),
                         kwargs={"fps": 30, "connect_fn": lambda retries=1, wait=2.0: Client(devs),
                                 "capturer_cls": KoyuCap}, daemon=True)
    t.start()
    bitis = time.time() + 5
    while time.time() < bitis and not devs[0].got:
        time.sleep(0.02)
    stop.set()
    t.join(3)
    beklenen = ekran_renk((0x70, 0x2a, 0x00), vivid)
    sc = app.master_scale(app.load_settings())
    assert devs[0].got and devs[0].got[-1] == tuple(int(round(v * sc)) for v in beklenen)


# -- pencere varligi: Windows'ta adli mutex (aninda), digerlerinde kisa TCP yoklamasi --
class SahteK32:
    def __init__(self):
        self.mutexler, self.acik = set(), []

    def CreateMutexW(self, attr, owner, ad):
        self.mutexler.add(ad)
        return 1000 + len(self.mutexler)

    def OpenMutexW(self, erisim, miras, ad):
        assert erisim == 0x00100000  # SYNCHRONIZE
        if ad in self.mutexler:
            self.acik.append(ad)
            return 77
        return 0

    def CloseHandle(self, h):
        assert h == 77
        self.acik.pop()


def test_gui_running_windowsta_mutex(app, monkeypatch):
    k = SahteK32()
    monkeypatch.setattr(app, "_kernel32", lambda: k)
    monkeypatch.setattr(app, "_gui_mutex", [])
    t0 = time.perf_counter()
    assert app.gui_running() is False
    assert time.perf_counter() - t0 < 0.05  # bekleme yok
    app.mark_gui_running()
    app.mark_gui_running()  # ikinci cagri yeni tutamac acmaz
    assert app._gui_mutex == [1001] and app.GUI_MUTEX in k.mutexler
    assert app.gui_running() is True
    assert not k.acik  # yoklama tutamaci kapatildi


def test_gui_running_windows_disi_kisa_tcp(app, monkeypatch):
    import socket
    monkeypatch.setattr(app, "_kernel32", lambda: None)
    zaman = []
    gercek = socket.create_connection

    def baglan(adres, timeout=None):
        zaman.append(timeout)
        raise OSError("kapali")
    monkeypatch.setattr(socket, "create_connection", baglan)
    assert app.gui_running() is False and zaman == [0.05]
    monkeypatch.setattr(socket, "create_connection", gercek)
    app.mark_gui_running()  # Windows disinda sessizce hicbir sey yapmaz
    assert app._kernel32() is None


def test_arka_plan_gui_suresi_teshise_yazilir(app, monkeypatch):
    import os
    open(os.path.join(app.DATA_DIR, "teshis.on"), "w").close()
    import teshis
    monkeypatch.setattr(teshis, "ARALIK", 0.3)
    devs = calistir(app, monkeypatch, "nefes", False, sure=1.2)
    assert devs
    s = open(os.path.join(app.DATA_DIR, "teshis.log"), encoding="utf-8").read()
    assert "rol=arkaplan" in s and "ms.gui=" in s and "ms.gui=-" not in s.split("rol=arkaplan")[-1]
