import json
import multiprocessing
import os
import sys

from conftest import load_app


def test_kaydet_ve_oku(app):
    s = app.load_settings()
    s["tema"] = "Petrol"
    s["cihazlar"]["Klavye"] = {"r": 1.0, "g": 0.5, "b": 0.5, "gama": 1.0, "parlaklik": 1.0}
    app.save_settings(s)
    t = app.load_settings()
    assert t["tema"] == "Petrol"
    assert t["cihazlar"]["Klavye"]["g"] == 0.5
    assert not os.path.exists(app.SETTINGS_PATH + ".tmp")


def test_bozuk_dosya_yedekten_kurtarilir(app):
    s = app.load_settings()
    s["tema"] = "Neon"
    app.save_settings(s)
    s["tema"] = "Sakura"
    app.save_settings(s)  # bir onceki saglam hali yedege gecer
    with open(app.SETTINGS_PATH, "w", encoding="utf-8") as f:
        f.write('{"hedef": "#FFFFFF", "cihaz')  # yarim kalmis dosya
    t = app.load_settings()
    assert t["tema"] == "Neon"
    bozuk = [n for n in os.listdir(app.DATA_DIR) if ".bozuk-" in n]
    assert bozuk, "bozuk dosya kenara alinmali, silinmemeli"
    assert app.load_settings()["tema"] == "Neon"


def test_pencere_arka_plan_anahtarlarini_ezmez(app):
    gui = app.load_settings()
    app.GUI_SETTINGS["obj"] = gui
    bg = app.load_settings()
    bg["ertele_bitis"] = 12345.0
    bg["son_mod"] = "koyu"
    app.save_settings(bg)  # arka plan yazdi
    gui["tema"] = "Lavanta"
    app.save_settings(gui)  # pencere eski kopyasiyla yazdi
    t = app.load_settings()
    assert t["tema"] == "Lavanta"
    assert t["ertele_bitis"] == 12345.0 and t["son_mod"] == "koyu"


def _yazici(appdata, n, q):
    mod = load_app(appdata)
    try:
        for i in range(40):
            s = mod.load_settings()
            s["yazici_" + str(n)] = i
            s["dolgu"] = "x" * 20000
            mod.save_settings(s)
        q.put("ok")
    except Exception as e:  # pragma: no cover
        q.put(repr(e))


def test_es_zamanli_yazma_dosyayi_bozmaz(app):
    appdata = os.path.dirname(app.DATA_DIR)
    ctx = multiprocessing.get_context("spawn")
    q = ctx.Queue()
    sys.path.insert(0, os.path.dirname(__file__))
    ps = [ctx.Process(target=_yazici, args=(appdata, n, q)) for n in range(4)]
    for p in ps:
        p.start()
    for p in ps:
        p.join(120)
    sonuclar = [q.get(timeout=5) for _ in ps]
    assert sonuclar == ["ok"] * 4, sonuclar
    with open(app.SETTINGS_PATH, encoding="utf-8") as f:
        json.load(f)  # her zaman saglam JSON


def test_kayit_dosyasi_sismez(app):
    app.LOG_MAX = 2000
    for i in range(200):
        app.log_error("deneme satiri {}".format(i))
    assert os.path.getsize(app.LOG_PATH) < 4000
    assert os.path.exists(app.LOG_PATH + ".1")


def test_es_zamanli_yazma_gercekten_calisti(app):
    test_es_zamanli_yazma_dosyayi_bozmaz(app)
    s = app.load_settings()
    assert any(k.startswith("yazici_") for k in s)


def test_artik_olmayan_efekt_modu_sabite_doner(app):
    s = app.load_settings()
    s["efekt"] = "ekran"  # 2.0 test surumunden kalan ayar
    with open(app.SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(s, f)
    assert app.load_settings()["efekt"] == "sabit"
