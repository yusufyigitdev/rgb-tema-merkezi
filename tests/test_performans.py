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
