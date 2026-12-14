"""Otomatik guncelleme karari ve sessiz kurulum komutu."""
import pytest


def test_sessiz_kurulum_komutu(app):
    a = app.setup_args("k.exe", relaunch_gui=True)
    assert a[0] == "k.exe" and "/VERYSILENT" in a and "/MERGETASKS=!surucu" in a and "/GUIAC=1" in a
    assert "/GUIAC=1" not in app.setup_args("k.exe", relaunch_gui=False)


def test_yalnizca_kendi_depomuzdan_indirir(app):
    with pytest.raises(ValueError):
        app.download_setup("https://kotu.example.com/x.exe", "9.9.9")


def test_surum_karsilastirma(app):
    assert app._version_tuple("1.10.0") > app._version_tuple("1.9.9")


@pytest.fixture
def ortam(app, monkeypatch):
    kur = []
    monkeypatch.setattr(app, "auto_update_supported", lambda: True)
    monkeypatch.setattr(app, "fullscreen_app_running", lambda: False)
    monkeypatch.setattr(app, "gui_running", lambda: True)
    monkeypatch.setattr(app, "install_update", lambda info, relaunch_gui: kur.append((info["surum"], relaunch_gui)))
    rel = {"surum": "99.0.0", "sayfa": "x", "kurulum": app.RELEASE_DL_PREFIX + "v99.0.0/a-kurulum.exe"}
    monkeypatch.setattr(app, "latest_release", lambda: dict(rel))
    return kur, rel


def test_yeni_surum_kurulur_ve_tekrar_denenmez(app, ortam):
    kur, rel = ortam
    assert app.maybe_auto_update() == "99.0.0"
    assert kur == [("99.0.0", True)]  # pencere acikti: yeniden acilacak
    assert app.maybe_auto_update() is None  # ayni surum 12 saat icinde tekrar denenmez
    assert app.maybe_auto_update(force=True) == "99.0.0"  # dugmeyle her zaman


def test_eski_ya_da_ayni_surum_kurulmaz(app, ortam):
    kur, rel = ortam
    rel["surum"] = app.VERSION
    assert app.maybe_auto_update() is None and kur == []


def test_kapaliysa_ya_da_oyun_aciksa_kurulmaz(app, ortam, monkeypatch):
    kur, rel = ortam
    s = app.load_settings()
    s["otomatik_guncelle"] = False
    app.save_settings(s)
    assert app.maybe_auto_update() is None
    s["otomatik_guncelle"] = True
    app.save_settings(s)
    monkeypatch.setattr(app, "fullscreen_app_running", lambda: True)
    assert app.maybe_auto_update() is None and kur == []
