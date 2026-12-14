import datetime
import types


def kur(app, gece=True):
    durum = {"light": 1, "uygulanan": []}
    app.sys = types.SimpleNamespace(platform="win32", argv=[], executable="x")
    app._reg_get = lambda path, name, default=None: durum["light"] if name == "AppsUseLightTheme" else default

    def gecis(dark, manual=False, wait_game=True):
        if not manual and app.postponed(app.load_settings()):
            durum["uygulanan"].append("atlandi")
            return
        durum["uygulanan"].append(dark)
        durum["light"] = 0 if dark else 1
        s = app.load_settings()
        s["son_mod"] = "koyu" if dark else "acik"
        app.save_settings(s)
    app.run_scheduled_theme = gecis
    app.fullscreen_app_running = lambda: False
    app.on_battery = lambda: False
    app.sun_times = (lambda settings=None: ("00:00", "00:01")) if gece else (lambda settings=None: ("00:00", "23:59"))
    s = app.load_settings()
    s["oto_tema"] = True
    app.save_settings(s)
    return durum


def test_gece_koyuya_gecer(app):
    d = kur(app)
    app.auto_tick()
    assert d["uygulanan"] == [True]


def test_elle_degisiklige_karismaz_sonra_devam_eder(app):
    d = kur(app)
    app.auto_tick()
    d["light"] = 1  # kullanici Windows ayarlarindan acik yapti
    app.auto_tick()
    assert d["uygulanan"] == [True]
    assert app.postponed(app.load_settings())
    s = app.load_settings()
    s["ertele_bitis"] = 0
    app.save_settings(s)
    app.auto_tick()
    assert d["uygulanan"] == [True, True]


def test_ertelemede_zamanli_gorev_atlanir(app):
    d = kur(app)
    app.manual_switch(False)
    app.run_scheduled_theme(True)
    assert d["uygulanan"] == [False, "atlandi"]


def test_pil_ile_koyu(app):
    d = kur(app, gece=False)
    s = app.load_settings()
    s["oto_tema"] = False
    s["pil_koyu"] = True
    app.save_settings(s)
    app.on_battery = lambda: True
    app.auto_tick()
    assert d["uygulanan"] == [True]


def test_oyun_aciksa_beklenir(app):
    d = kur(app)
    app.fullscreen_app_running = lambda: True
    app.auto_tick()
    assert d["uygulanan"] == []


def test_sonraki_gecis_zamani(app):
    s = {"oto_gunes": False, "oto_acik": "07:30", "oto_koyu": "17:30"}
    simdi = datetime.datetime(2026, 12, 14, 12, 0)
    t = datetime.datetime.fromtimestamp(app.next_switch_epoch(s, simdi))
    assert (t.hour, t.minute) == (17, 30)
    t = datetime.datetime.fromtimestamp(app.next_switch_epoch(s, datetime.datetime(2026, 12, 14, 20, 0)))
    assert (t.day, t.hour, t.minute) == (15, 7, 30)


def test_gun_dogumu_mantikli(app):
    for il in ("Muş", "İstanbul", "İzmir"):
        rise, sset = app.sun_times(day=datetime.date(2026, 12, 14), tz=3, settings={"konum": {"ad": il}})
        assert "06:00" < rise < "09:00", (il, rise)
        assert "16:00" < sset < "18:30", (il, sset)
        rise, sset = app.sun_times(day=datetime.date(2026, 6, 21), tz=3, settings={"konum": {"ad": il}})
        assert "04:00" < rise < "06:30" and "19:00" < sset < "21:00", (il, rise, sset)
