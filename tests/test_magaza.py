"""Microsoft Store surumu: Windows gorunum ayarlarini hic yazmaz, paket ozel izin istemez."""
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_paket_yalnizca_verilen_izinleri_ister():
    with open(os.path.join(ROOT, "store", "AppxManifest.xml"), encoding="utf-8") as f:
        x = f.read()
    assert "runFullTrust" in x
    assert "unvirtualizedResources" not in x and "WriteVirtualization" not in x


def test_gorunum_islevleri_kayit_defterine_yazmaz(app, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("Store surumu kayit defterine yazmamali")
    monkeypatch.setitem(sys.modules, "winreg", types.SimpleNamespace(
        HKEY_CURRENT_USER=0, REG_DWORD=4, REG_SZ=1, REG_BINARY=3, CreateKey=boom, OpenKey=boom, SetValueEx=boom))
    app.WIN_LOOK = False
    app.set_windows_accent("#123456")
    app.set_wallpaper(app.wallpaper_path(app.TEMALAR[0][0]))
    app.set_dark_mode(True)
    app.set_transparency(True)
    app.set_taskbar_align(True)
    app.set_accent_places(True, True)
    app.set_wall_style("Doldur")
    app.set_dynamic_lighting_follow(True)
    app.set_auto_theme(True)
    app.run_scheduled_theme(True)
    app.manual_switch(True)
    assert app.restore_windows() is False


def test_gece_modu_windowsun_moduna_uyar(app):
    app.WIN_LOOK = False
    app.gui_running = lambda: False
    sent = []
    app.connect = lambda **k: types.SimpleNamespace(disconnect=lambda: None)
    app.apply_all = lambda client, s, **k: sent.append(s["gece_modu"])
    s = app.load_settings()
    s["gece_kis"] = True
    app.save_settings(s)
    mode = {"acik": 0}
    app._reg_get = lambda path, name, default=None: mode["acik"]
    app.night_follow()
    app.night_follow()  # degisiklik yoksa yeniden gondermez
    assert app.load_settings()["gece_modu"] is True and sent == [True]
    mode["acik"] = 1
    app.night_follow()
    assert app.load_settings()["gece_modu"] is False and sent == [True, False]


def test_magaza_adi_her_dilde_ingilizce():
    with open(os.path.join(ROOT, "store", "AppxManifest.xml"), encoding="utf-8") as f:
        x = f.read()
    assert x.count("RGB Theme Center") == 3 and "RGB Tema Merkezi" not in x
