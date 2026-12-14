import numpy as np
import pytest

import ekran_yakalama
from ekran_yakalama import Capturer


class SahteArka:
    def __init__(self, kareler):
        self.kareler = list(kareler)
        self.kapandi = False

    def grab(self):
        if not self.kareler:
            return None
        k = self.kareler.pop(0)
        if isinstance(k, Exception):
            raise k
        return k

    def close(self):
        self.kapandi = True


def kare(h=1080, w=1920, renk=(200, 100, 50)):
    a = np.zeros((h, w, 3), np.uint8)
    a[...] = renk
    return a


def kapali(*a, **k):
    raise ImportError("yok")


@pytest.fixture
def saat(monkeypatch):
    t = [100.0]
    monkeypatch.setattr(ekran_yakalama, "_now", lambda: t[0])
    return t


def test_kucultur(monkeypatch, saat):
    f = kare()
    f[:, :960] = (255, 0, 0)
    f[:, 960:] = (0, 0, 255)
    monkeypatch.setattr(Capturer, "_open_dxcam", lambda self: SahteArka([f]))
    c = Capturer()
    out = c.grab()
    assert out.shape == (36, 64, 3) and out.dtype == np.uint8
    assert c.backend == "dxcam"
    assert abs(float(out.mean(axis=(0, 1))[0]) - 127.5) < 2
    assert abs(float(out.mean(axis=(0, 1))[2]) - 127.5) < 2


def test_dxcam_yoksa_mss(monkeypatch, saat):
    monkeypatch.setattr(Capturer, "_open_dxcam", kapali)
    monkeypatch.setattr(Capturer, "_open_mss", lambda self: SahteArka([kare()]))
    c = Capturer()
    assert c.backend == "mss"
    assert c.grab().shape == (36, 64, 3)


def test_ikisi_de_yoksa_none(monkeypatch, saat):
    monkeypatch.setattr(Capturer, "_open_dxcam", kapali)
    monkeypatch.setattr(Capturer, "_open_mss", kapali)
    c = Capturer()
    assert c.grab() is None
    assert c.backend == "yok"


def test_hata_sonrasi_yeniden_acar(monkeypatch, saat):
    acilan = []

    def ac(self):
        b = SahteArka([RuntimeError("x")] if not acilan else [kare()])
        acilan.append(b)
        return b

    monkeypatch.setattr(Capturer, "_open_dxcam", ac)
    c = Capturer()
    assert c.grab() is None
    assert acilan[0].kapandi
    assert c.grab() is None          # 1 sn dolmadi, yeniden acilmaz
    assert len(acilan) == 1
    saat[0] += 1.1
    assert c.grab().shape == (36, 64, 3)
    assert len(acilan) == 2


def test_uc_hatadan_sonra_mss(monkeypatch, saat):
    monkeypatch.setattr(Capturer, "_open_dxcam", lambda self: SahteArka([RuntimeError("x")]))
    monkeypatch.setattr(Capturer, "_open_mss", lambda self: SahteArka([kare()]))
    c = Capturer()
    for _ in range(3):
        assert c.grab() is None
        saat[0] += 1.1
    assert c.backend == "mss"
    assert c.grab().shape == (36, 64, 3)


def test_cozunurluk_degisirse(monkeypatch, saat):
    monkeypatch.setattr(Capturer, "_open_dxcam",
                        lambda self: SahteArka([kare(1080, 1920), kare(1440, 2560)]))
    c = Capturer()
    assert c.grab().shape == (36, 64, 3)
    assert c.grab().shape == (36, 64, 3)


def test_kapat(monkeypatch, saat):
    b = SahteArka([kare()])
    monkeypatch.setattr(Capturer, "_open_dxcam", lambda self: b)
    c = Capturer()
    c.close()
    assert b.kapandi and c.grab() is None


def test_dxcam_30sn_sonra_geri_gelir(monkeypatch, saat):
    durum = {"n": 0}

    def ac(self):
        durum["n"] += 1
        if durum["n"] == 1:
            raise RuntimeError("gecici")
        return SahteArka([kare(), kare()])

    monkeypatch.setattr(Capturer, "_open_dxcam", ac)
    monkeypatch.setattr(Capturer, "_open_mss", lambda self: SahteArka([kare(), kare(), kare()]))
    c = Capturer()
    assert c.backend == "mss"
    saat[0] += 10
    assert c.grab() is not None and c.backend == "mss"
    saat[0] += 21
    assert c.grab() is not None and c.backend == "dxcam"


def test_ikisi_de_dusup_dxcam_donerse(monkeypatch, saat):
    durum = {"dxcam_var": False}

    def ac(self):
        if not durum["dxcam_var"]:
            raise RuntimeError("yok")
        return SahteArka([kare()])

    monkeypatch.setattr(Capturer, "_open_dxcam", ac)
    monkeypatch.setattr(Capturer, "_open_mss", kapali)
    c = Capturer()
    assert c.grab() is None and c.backend == "yok"
    durum["dxcam_var"] = True
    saat[0] += 31
    assert c.grab().shape == (36, 64, 3)
    assert c.backend == "dxcam"


def test_dxcam_olusturma_numpy_islemci(monkeypatch):
    import sys, types
    cagrilar = []
    sahte = types.SimpleNamespace(create=lambda **k: cagrilar.append(k) or object())
    monkeypatch.setitem(sys.modules, "dxcam", sahte)
    Capturer._open_dxcam(Capturer.__new__(Capturer))
    assert cagrilar == [{"output_color": "RGB", "processor_backend": "numpy"}]


class SahteKamera:
    def __init__(self):
        self.cagri = []

    def grab(self, region=None, copy=True, new_frame_only=True):
        self.cagri.append(copy)
        return kare(36, 64)

    def release(self):
        pass


class EskiKamera:
    def grab(self, region=None):
        return kare(36, 64)


def test_dxcam_kopyasiz_yakalar():
    # dxcam 0.3.0 grab(copy=False) destekler; kucult zaten yeni dizi urettigi icin kopya gereksiz
    k = SahteKamera()
    arka = ekran_yakalama._DxcamArka(k)
    assert arka.grab().shape == (36, 64, 3) and k.cagri == [False]
    assert ekran_yakalama._DxcamArka(EskiKamera()).grab().shape == (36, 64, 3)  # eski surum


def test_mss_yeni_sinif_adi(monkeypatch):
    import sys, types
    cagri = []

    class Sct:
        monitors = [None, {}]

        def close(self):
            pass
    yeni = types.SimpleNamespace(MSS=lambda: cagri.append("MSS") or Sct(),
                                 mss=lambda: cagri.append("mss") or Sct())
    monkeypatch.setitem(sys.modules, "mss", yeni)
    Capturer._open_mss(Capturer.__new__(Capturer))
    eski = types.SimpleNamespace(mss=lambda: cagri.append("mss") or Sct())
    monkeypatch.setitem(sys.modules, "mss", eski)
    Capturer._open_mss(Capturer.__new__(Capturer))
    assert cagri == ["MSS", "mss"]


def test_kucult_yumusak_goruntu_ortalamasi_dogru():
    from ekran_yakalama import kucult
    for H, W in ((1440, 2560), (1080, 1920), (1081, 1923), (720, 1280)):
        y, x = np.mgrid[0:H, 0:W]
        img = np.stack([x * 255 / W, y * 255 / H, (x + y) * 127 / (W + H) + 60], axis=-1).astype(np.uint8)
        out = kucult(img, 64, 36)
        assert out.shape == (36, 64, 3) and out.dtype == np.uint8
        bh, bw = H // 36, W // 64
        tam = img[:bh * 36, :bw * 64].reshape(36, bh, 64, bw, 3).mean(axis=(1, 3))
        assert np.abs(out.astype(float) - tam).max() <= 3
        assert np.abs(out.mean(axis=(0, 1)) - tam.mean(axis=(0, 1))).max() <= 3


def test_kucult_bgra_ters_gorunum_ve_kucuk_kare():
    from ekran_yakalama import kucult
    img = np.zeros((1440, 2560, 4), np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = 10, 20, 200   # BGRA
    out = kucult(img[..., 2::-1], 64, 36)                  # mss yolu: ters kanal gorunumu
    assert tuple(out[5, 5]) == (200, 20, 10)
    assert tuple(kucult(np.full((36, 64, 3), 7, np.uint8), 64, 36)[0, 0]) == (7, 7, 7)
    assert kucult(np.zeros((30, 64, 3), np.uint8), 64, 36) is None
