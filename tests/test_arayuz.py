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
def win(app, request):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import arayuz
    from PySide6.QtWidgets import QApplication
    calls = []
    app.connect = lambda retries=1, wait=2.0: C()
    outs = []

    def fake_apply_all(client, snap, out_fn=None, scale=None, log=True, live=False):
        # out_fn sonuclarini ve live bayragini kaydet: ekran modu testleri okur
        outs.append({"live": live, **({d.name: out_fn(d.name, None) for d in DEVS} if out_fn else {})})
        return [(d.name, (10, 20, 30), None) for d in DEVS]
    app.apply_all = fake_apply_all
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
    s.update(getattr(request, "param", {}))  # parametreli testler ayar verebilir
    app.GUI_SETTINGS["obj"] = s
    w = arayuz.MainWindow(app, s, None)
    w.show()
    w.outs = outs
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


class SahteYakalayici:
    son = None

    def __init__(self, width=64, height=36):
        import numpy as np
        self.backend = "sahte"
        self.closed = False
        self.kare = np.zeros((36, 64, 3), dtype=np.uint8)
        self.kare[:, :, 0] = 255
        SahteYakalayici.son = self

    def grab(self):
        return self.kare

    def close(self):
        self.closed = True


def test_ekran_modu_isiklara_ekran_rengini_yollar(win, monkeypatch):
    import ekran_yakalama
    w, calls, qapp = win
    monkeypatch.setattr(ekran_yakalama, "Capturer", SahteYakalayici)
    monkeypatch.setattr(w.m, "calibrate", lambda rgb, cal: tuple(rgb))  # kalibrasyon bu testin konusu degil
    w.set_mode("ekran")
    pump(qapp, 600)
    r, g, b = w.outs[-1]["Razer Blackwidow V4 X"]
    assert r > g and r > b
    assert w.engine.get("ekran_backend") == "sahte"
    rol = w.engine.get("preview_roller")
    assert set(rol) == {"genel", "alt", "sag_alt"}


def test_ekran_modundan_cikinca_yakalama_kapanir(win, monkeypatch):
    import ekran_yakalama
    w, calls, qapp = win
    monkeypatch.setattr(ekran_yakalama, "Capturer", SahteYakalayici)
    monkeypatch.setattr(w.m, "calibrate", lambda rgb, cal: tuple(rgb))
    w.set_mode("ekran")
    pump(qapp, 400)
    assert SahteYakalayici.son is not None and not SahteYakalayici.son.closed
    w.set_mode("sabit")
    pump(qapp, 400)
    assert SahteYakalayici.son.closed is True


def test_diger_modlarda_onizleme_rolleri_ayni_renk(win):
    w, calls, qapp = win
    w.set_mode("nefes")
    pump(qapp, 300)
    rol = w.engine.get("preview_roller")
    assert len(set(rol.values())) == 1


def _ekran_hazirla(w, monkeypatch):
    import ekran_yakalama
    monkeypatch.setattr(ekran_yakalama, "Capturer", SahteYakalayici)
    monkeypatch.setattr(w.m, "calibrate", lambda rgb, cal: tuple(rgb))


def test_live_bayragi_modlara_gore(win, monkeypatch):
    import numpy as np
    w, calls, qapp = win
    _ekran_hazirla(w, monkeypatch)
    rng = np.random.default_rng(5)
    monkeypatch.setattr(SahteYakalayici, "grab",
                        lambda self: rng.integers(0, 256, (36, 64, 3), dtype=np.uint8))
    for mod, beklenen in (("ekran", True), ("nefes", True), ("sabit", False)):
        w.set_mode(mod)
        pump(qapp, 500)
        w.outs.clear()
        pump(qapp, 300)
        if mod == "sabit":
            continue
        assert w.outs and all(o["live"] is beklenen for o in w.outs), mod
    # sabit: bir kez live=False ile yazildi mi (gecis sonrasi)
    w.set_mode("ekran")
    pump(qapp, 400)
    w.outs.clear()
    w.set_mode("sabit")
    pump(qapp, 900)
    # gecis aninda yolda olan bir ekran karesi kaydedilebilir; onemli olan son yazimin sabit olmasi
    assert w.outs and w.outs[-1]["live"] is False
    ilk_sabit = next(i for i, o in enumerate(w.outs) if o["live"] is False)
    assert all(o["live"] is False for o in w.outs[ilk_sabit:])


def test_ekrandan_sabite_tema_rengi_doner(win, monkeypatch):
    w, calls, qapp = win
    _ekran_hazirla(w, monkeypatch)
    w.set_mode("ekran")
    pump(qapp, 400)
    cap = SahteYakalayici.son
    w.outs.clear()
    w.set_mode("sabit")
    pump(qapp, 1200)
    assert cap.closed is True
    assert w.outs and w.outs[-1]["live"] is False
    assert w.engine.get("preview") == w.settings["hedef"]


def test_siyah_kare_son_rengi_korur(win, monkeypatch):
    w, calls, qapp = win
    _ekran_hazirla(w, monkeypatch)
    w.set_mode("ekran")
    pump(qapp, 500)
    SahteYakalayici.son.kare[:] = 0  # siyah / DRM kare
    pump(qapp, 400)
    r, g, b = w.outs[-1]["Razer Blackwidow V4 X"]
    assert r > 200 and g < 60 and b < 60
    assert w.engine.get("ekran_backend") == "sahte"


CANLI_YENI_METINLER = [
    "Canlı ışıklar", "Ekran senkronu", "Kasa ve ekran kartı", "Klavye", "Fare", "Canlılık", "Yumuşaklık",
    "Cihaz yerleşimi", "Ekranın tamamı", "Alt kenar", "Sağ alt",
    "Işıklar ekranla, efektle ya da temayla yaşasın. Pencere kapalıyken de çalışır.",
    "Ekran yakalanamıyor; ışıklar tema renginde kalıyor.",
]


def test_canli_sayfa_ekran_secenekleri(win):
    w, calls, qapp = win
    pump(qapp, 800)  # cihaz listesi motordan gelsin
    assert w.ekran_grup.isHidden()
    w.set_mode("ekran")
    pump(qapp, 100)
    assert not w.ekran_grup.isHidden()
    assert len(w.yerlesim_combos) == len(DEVS)
    name, cb = list(w.yerlesim_combos.items())[0]
    cb.setCurrentIndex(1)
    assert w.settings["cihaz_yerlesimi"][name] == "alt"
    cb.setCurrentIndex(2)
    assert w.settings["cihaz_yerlesimi"][name] == "sag_alt"
    # klavye varsayilan olarak "Alt kenar" gosterir
    assert w.yerlesim_combos["Razer Blackwidow V4 X"].currentIndex() == 1
    assert w.yerlesim_combos["MSI B550M PRO-VDH (MS-7C95)"].currentIndex() == 0
    assert w.hiz_karti.isHidden()
    w.set_mode("sabit")
    pump(qapp, 100)
    assert w.ekran_grup.isHidden()
    w.set_mode("nefes")
    assert not w.hiz_karti.isHidden() and w.ekran_grup.isHidden()


def test_canli_sayfa_yakalama_yok_mesaji(win):
    w, calls, qapp = win
    w.set_mode("ekran")
    with w.engine.lock:
        w.engine.state["ekran_backend"] = "yok"
    w.refresh_ekran_durum()
    assert "yakalanamıyor" in w.ekran_durum.text()
    with w.engine.lock:
        w.engine.state["ekran_backend"] = "mss"
    w.refresh_ekran_durum()
    assert "yakalanamıyor" not in w.ekran_durum.text()


def test_canli_sayfa_ceviri_tam(win):
    import arayuz
    for tr in CANLI_YENI_METINLER:
        assert tr in arayuz.EN_EXTRA, tr


def test_canli_sayfa_yerlesim_yeniden_kurulunca_cogalmaz(win):
    w, calls, qapp = win
    pump(qapp, 800)
    w.build_device_tabs()
    w.build_device_tabs()
    pump(qapp, 100)
    assert len(w.yerlesim_combos) == len(DEVS)
    assert len(w.yerlesim_card.widgets) == len(DEVS)


def test_canli_sayfa_efekt_aciklamasi_moda_uyar(win):
    w, calls, qapp = win
    w.set_mode("ekran")
    a = w.efekt_karti.contentLabel.text()
    w.set_mode("nefes")
    assert w.efekt_karti.contentLabel.text() != a


class SayanYakalayici(SahteYakalayici):
    grabs = 0

    def grab(self):
        SayanYakalayici.grabs += 1
        return self.kare


def test_canli_yazim_seyreltme_ve_kapanis(win, monkeypatch):
    # (pencere kurulumu yavas: birkac davranis tek pencerede sinanir)
    import ekran_yakalama
    w, calls, qapp = win
    monkeypatch.setattr(ekran_yakalama, "Capturer", SayanYakalayici)
    monkeypatch.setattr(w.m, "calibrate", lambda rgb, cal: tuple(rgb))
    # 1) ekran sabitken ayni renk her karede tekrar yazilmaz
    w.set_mode("ekran")
    pump(qapp, 1000)
    assert w.outs
    w.outs.clear()
    pump(qapp, 500)
    assert w.outs == []
    # 2) isiklar kapaliyken ekran yakalanmaz, onizleme rolleri karanlik
    w.set_lights_off(True)
    pump(qapp, 300)
    SayanYakalayici.grabs = 0
    pump(qapp, 300)
    assert SayanYakalayici.grabs == 0
    assert set(w.engine.get("preview_roller").values()) == {"#202020"}
    # 3) canli modda kapanis: arka plan yardimcisi devralacak, araya sabit renk yazilmaz
    w.set_lights_off(False)
    w.settings["arkaplan"] = True
    w.set_mode("nefes")
    pump(qapp, 400)
    w.outs.clear()
    w.engine.stop()
    assert all(o["live"] for o in w.outs)


@pytest.mark.parametrize("win", [{"efekt": "bozuk"}], indirect=True)
def test_bilinmeyen_efekt_sabit_ve_arka_plansiz_kapanis(win):
    w, calls, qapp = win
    pump(qapp, 600)
    assert w.engine.get("mode") == "sabit"  # bilinmeyen efekt sabit sayilir
    assert w.outs and all(o["live"] is False for o in w.outs)
    # arka plan kapaliysa canli moddan cikista tema rengi yazilir
    w.settings["arkaplan"] = False
    w.set_mode("nefes")
    pump(qapp, 400)
    w.outs.clear()
    w.engine.stop()
    assert w.outs and w.outs[-1]["live"] is False


def test_numpy_olmadan_arayuz_yuklenir():
    # numpy paketlenemese de Fluent arayuz acilmali; ekran yakalama yalniz Ekran modunda yuklenir
    import subprocess
    kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    kod = ("import sys; sys.modules['numpy'] = None; import arayuz; "
           "assert 'ekran_yakalama' not in sys.modules; print('ok')")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    r = subprocess.run([sys.executable, "-c", kod], cwd=kok, capture_output=True, text=True, env=env)
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr


def test_efekt_dugmesi_gercek_sinyalle_modu_degistirir(win, monkeypatch):
    """Pivot.insertWidget onClick'i itemClicked(bool)'a baglar: varsayilan-arguman lambda'si bool ile ezilirdi."""
    import ekran_yakalama
    w, calls, qapp = win
    monkeypatch.setattr(ekran_yakalama, "Capturer", SahteYakalayici)
    pump(qapp, 300)
    saved = []
    orig = w.save
    monkeypatch.setattr(w, "save", lambda: (saved.append(w.settings.get("efekt")), orig())[1])
    w.efekt_seg.items["ekran"].itemClicked.emit(True)
    pump(qapp, 300)
    assert w.settings["efekt"] == "ekran"
    assert w.engine.get("mode") == "ekran"
    assert not w.ekran_grup.isHidden()
    assert "ekran" in saved  # set_mode ayari kalici yazar
    w.efekt_seg.items["sabit"].itemClicked.emit(False)
    pump(qapp, 300)
    assert w.settings["efekt"] == "sabit"
    assert w.ekran_grup.isHidden()


def test_cihaz_sekmesi_gercek_sinyalle_paneli_degistirir(win):
    w, calls, qapp = win
    pump(qapp, 500)
    keys = list(w.dev_seg.items)
    assert len(keys) >= 2
    hedef = keys[1]
    w.dev_seg.items[hedef].itemClicked.emit(True)
    pump(qapp, 100)
    assert w.dev_stack.currentIndex() == 1
    w.dev_seg.items[keys[0]].itemClicked.emit(False)
    pump(qapp, 100)
    assert w.dev_stack.currentIndex() == 0


def test_ekran_modu_koyu_rengi_ekran_renk_ile_yollar(win, monkeypatch):
    # gercek donanim teshisi: koyu turuncu ekran LED'de sonuk kirmiziya donuyordu
    import ekran_yakalama
    from isik_motoru import ekran_renk
    w, calls, qapp = win

    class Koyu(SahteYakalayici):
        def __init__(self, width=64, height=36):
            super().__init__(width, height)
            self.kare[...] = (0x70, 0x2a, 0x00)
    monkeypatch.setattr(ekran_yakalama, "Capturer", Koyu)
    monkeypatch.setattr(w.m, "calibrate", lambda rgb, cal: tuple(rgb))
    w.set_mode("ekran")
    pump(qapp, 600)
    vivid = float(w.settings.get("ekran_canlilik", 0.6))
    beklenen = ekran_renk((0x70, 0x2a, 0x00), vivid)
    assert w.outs[-1]["MSI B550M PRO-VDH (MS-7C95)"] == beklenen
    assert max(beklenen) >= 0.45 * 255
