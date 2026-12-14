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
