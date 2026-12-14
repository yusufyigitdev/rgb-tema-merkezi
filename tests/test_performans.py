"""Performans kapisi: ekran karesi isleme CI'da ortalama 4 ms altinda kalmali."""
import time

import numpy as np

from isik_motoru import ROLES, Smoother, analyze_screen


def test_ekran_karesi_hizli(app):
    rng = np.random.default_rng(1234)
    kareler = [rng.integers(0, 256, (36, 64, 3), dtype=np.uint8) for _ in range(30)]
    cals = [app.default_cal_for(n) for n in ("Klavye", "Mouse", "Fan", "Anakart")]
    smoothers = {(i, r): Smoother(0.3) for i in range(4) for r in ROLES}
    n = 300
    t0 = time.perf_counter()
    for k in range(n):
        sonuc = analyze_screen(kareler[k % len(kareler)], 0.6)
        for i, cal in enumerate(cals):
            rol = ROLES[i % len(ROLES)]
            rgb = smoothers[(i, rol)].step(sonuc[rol])
            if rgb is not None:
                app.calibrate(rgb, cal)
    ort_ms = (time.perf_counter() - t0) / n * 1000
    print(f"ortalama kare suresi: {ort_ms:.3f} ms")
    assert ort_ms < 4


def test_kucult_1080p_hizli():
    from ekran_yakalama import kucult
    rng = np.random.default_rng(99)
    kare = rng.integers(0, 256, (1080, 1920, 3), dtype=np.uint8)
    kucult(kare, 64, 36)  # isinma
    n = 50
    t0 = time.perf_counter()
    for _ in range(n):
        k = kucult(kare, 64, 36)
    ort_ms = (time.perf_counter() - t0) / n * 1000
    print(f"kucult 1080p ortalama: {ort_ms:.3f} ms")
    assert k.shape == (36, 64, 3) and ort_ms < 8


def _eski_kucult(kare, w, h):
    """Onceki surum (karsilastirma icin): hucre basina ~8x8 ornek, float ortalama."""
    def bolen(blok):
        for d in range(max(1, blok // 8), 0, -1):
            if blok % d == 0:
                return d
        return 1
    kh, kw = kare.shape[0], kare.shape[1]
    bh, bw = kh // h, kw // w
    kare = kare[:bh * h, :bw * w, :3]
    sh, sw = bolen(bh), bolen(bw)
    kare = kare[::sh, ::sw]
    return kare.reshape(h, bh // sh, w, bw // sw, 3).mean(axis=(1, 3)).astype(np.uint8)


def _ort_ms(fn, n=60):
    fn()
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - t0) / n * 1000


def test_kucult_1440p_hizli():
    # sahibinin bilgisayarinda 2560x1440 kucultme ~4 ms suruyordu; hedef < 1 ms
    from ekran_yakalama import kucult
    rng = np.random.default_rng(7)
    kare = rng.integers(0, 256, (1440, 2560, 3), dtype=np.uint8)
    yeni = _ort_ms(lambda: kucult(kare, 64, 36))
    eski = _ort_ms(lambda: _eski_kucult(kare, 64, 36), n=20)
    print(f"kucult 1440p ortalama: {yeni:.3f} ms (eski {eski:.3f} ms)")
    assert yeni < 1.5
    assert yeni < eski / 2  # Windows CI daha yavas; mutlak sinir yukarida
