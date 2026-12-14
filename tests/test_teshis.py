"""teshis.py: birikim, bayrak dosyasi, gunluk blogu."""
import os

import teshis


def _mk(tmp_path, t):
    cpu = [0.0]
    tz = teshis.Teshis("pencere", "9.9", str(tmp_path), clock=lambda: t[0], cpu_clock=lambda: cpu[0])
    return tz, cpu


def test_acc_math():
    a = teshis.Acc()
    assert a.ort == 0.0
    for v in (1.0, 3.0, 8.0):
        a.add(v)
    assert a.n == 3 and a.ort == 4.0 and a.mx == 8.0


def test_flag_toggle_live(tmp_path):
    t = [0.0]
    tz, _ = _mk(tmp_path, t)
    tz.tick("ekran")
    assert tz.on is False
    (tmp_path / "teshis.on").write_text("")
    t[0] = 1.0
    tz.tick("ekran")
    assert tz.on is False  # 5 sn dolmadi: dosya henuz yeniden denetlenmez
    t[0] = 6.0
    tz.tick("ekran")
    assert tz.on is True
    os.remove(tmp_path / "teshis.on")
    t[0] = 12.0
    tz.tick("ekran")
    assert tz.on is False


def test_block_written_with_keys(tmp_path):
    t = [0.0]
    tz, cpu = _mk(tmp_path, t)
    (tmp_path / "teshis.on").write_text("")
    tz.tick("ekran")
    assert tz.on
    tz.ekle("grab", 2.0)
    tz.ekle("grab", 4.0)
    tz.cihaz_ekle("MSI B550", 1.5)
    tz.yazilan, tz.atlanan = 3, 7
    tz.kaydet(hedef={"genel": (255, 0, 0), "alt": (0, 255, 0), "sag_alt": "#0000ff"},
              cikis={"MSI B550": (1, 2, 3)}, kaynak=(1440, 2560, 3), arka="dxcam")
    cpu[0] = 0.5
    t[0] = 5.0
    tz.tick("ekran")
    s = (tmp_path / "teshis.log").read_text(encoding="utf-8")
    for k in ("rol=pencere", "surum=9.9", "mod=ekran", "fps=", "yazilan=3", "atlanan=7",
              "kaynak=1440x2560x3", "arka=dxcam", "ms.grab=3.00/4.00 n=2",
              "ms.ham_grab=-", "hedef genel=#ff0000 alt=#00ff00 sag_alt=#0000ff",
              'cihaz "MSI B550" yaz_ms=1.50/1.50 n=1 cikis=#010203', "tek_cekirdek=10.0%",
              "tum_makine=", "is_parcacigi="):
        assert k in s, k
    assert s.count("[") == 1
    assert tz.yazilan == 0 and not tz.evre  # donem sifirlandi


def test_nothing_written_without_flag(tmp_path):
    t = [0.0]
    tz, _ = _mk(tmp_path, t)
    for i in range(5):
        t[0] = i * 6.0
        tz.tick("nefes")
    assert not (tmp_path / "teshis.log").exists()


def test_rotate(tmp_path):
    t = [0.0]
    tz, _ = _mk(tmp_path, t)
    (tmp_path / "teshis.log").write_bytes(b"x" * (teshis.SINIR + 1))
    tz.flush(1.0)
    assert (tmp_path / "teshis.log.1").exists()
    assert (tmp_path / "teshis.log").stat().st_size < 4096


def test_thread_binding(tmp_path):
    t = [0.0]
    tz, _ = _mk(tmp_path, t)
    teshis.bagla(tz)
    assert teshis.aktif() is None
    tz.on = True
    assert teshis.aktif() is tz
    teshis.bagla(None)


def test_windows_is_parcacigi_ve_surec_cpu(tmp_path):
    import threading
    t = [0.0]
    cpu = [0.0]
    ben = threading.current_thread()
    isler = {"v": {ben.native_id: 1.0, 999001: 0.0, 999002: 5.0, 999003: 0.1, 999004: 0.2, 999005: 0.0}}
    surec = {"v": 10.0}
    tz = teshis.Teshis("pencere", "9.9", str(tmp_path), clock=lambda: t[0], cpu_clock=lambda: cpu[0],
                       is_cpu=lambda: dict(isler["v"]), surec_cpu=lambda: surec["v"])
    (tmp_path / "teshis.on").write_text("")
    tz.tick("ekran")
    assert tz.on and tz.is0 is not None and tz.surec0 == 10.0
    isler["v"] = {ben.native_id: 3.5, 999001: 4.0, 999002: 5.0, 999003: 0.6, 999004: 0.3, 999005: 0.05,
                  999006: 0.25}
    surec["v"] = 20.0
    t[0] = 5.0
    tz.tick("ekran")
    s = (tmp_path / "teshis.log").read_text(encoding="utf-8")
    assert "cpu_win tek_cekirdek=200.0%" in s
    satirlar = [x for x in s.splitlines() if x.startswith('  is "')]
    assert len(satirlar) == 5
    assert satirlar[0] == '  is "(yerel)" tid=999001 cpu=80.0%'
    assert satirlar[1] == '  is "%s" tid=%d cpu=50.0%%' % (ben.name, ben.native_id)
    assert not any("tid=999002" in x or "tid=999005" in x for x in satirlar)  # ilk 5'te degil
    assert "is_cpu toplam=7 python=50.0%" in s
    assert "ms.gui=-" in s
    # yeni donemin tabani son olcum: ikinci olcum yapilmadan kullanilir
    assert tz.surec0 == 20.0 and tz.is0[999001] == 4.0


def test_windows_disi_cpu_satirlari_yok(tmp_path):
    import sys
    if sys.platform == "win32":
        return
    assert teshis.win_surec_cpu() is None and teshis.win_is_parcacigi_cpu() is None
    t = [0.0]
    tz, cpu = _mk(tmp_path, t)
    (tmp_path / "teshis.on").write_text("")
    tz.tick("ekran")
    tz.kaydet(ham={"genel": (1, 2, 3)})
    t[0] = 5.0
    tz.tick("ekran")
    s = (tmp_path / "teshis.log").read_text(encoding="utf-8")
    assert "cpu_win" not in s and "is_cpu" not in s and 'is "' not in s
    assert "ham genel=#010203 alt=- sag_alt=-" in s


def test_cpu_olcum_hatasi_bloku_bozmaz(tmp_path):
    t = [0.0]

    def bozuk():
        raise OSError("x")
    tz = teshis.Teshis("pencere", "9.9", str(tmp_path), clock=lambda: t[0], cpu_clock=lambda: 0.0,
                       is_cpu=bozuk, surec_cpu=bozuk)
    (tmp_path / "teshis.on").write_text("")
    tz.tick("ekran")
    t[0] = 5.0
    tz.tick("ekran")
    assert "rol=pencere" in (tmp_path / "teshis.log").read_text(encoding="utf-8")
