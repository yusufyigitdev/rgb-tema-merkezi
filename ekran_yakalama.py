"""Ekran yakalama: DXGI (dxcam), olmazsa mss. Kucuk bir RGB kare dondurur.

Goruntu hicbir yere yazilmaz ve gonderilmez; sadece bellekte kucultulur.
dxcam / mss yalnizca ilgili _open_* icinde ice aktarilir (Ekran modu disinda yuklenmesin).
"""
import time

import numpy as np

import teshis as _teshis

_now = time.monotonic          # testlerde degistirilebilir
YENIDEN_ACMA_ARALIGI = 1.0     # sn: yeniden acma en fazla saniyede bir
DXCAM_YENIDEN_ARALIGI = 30.0   # sn: dxcam dusunce bu aralikla tekrar denenir
DXCAM_HATA_SINIRI = 3          # bu kadar hatadan sonra mss'e gec


def _bolen(blok):
    """Blok icinde ornekleme adimi: blok'u tam bolen, ~8 ornek birakan en buyuk adim."""
    for d in range(max(1, blok // 8), 0, -1):
        if blok % d == 0:
            return d
    return 1


def kucult(kare, w, h):
    """(H,W,3) uint8 kareyi (h,w,3)'e blok ortalamasiyla kucultur."""
    kh, kw = kare.shape[0], kare.shape[1]
    if kh < h or kw < w:
        return None
    bh, bw = kh // h, kw // w
    kare = kare[:bh * h, :bw * w, :3]          # hedefin kati olacak sekilde kirp
    sh, sw = _bolen(bh), _bolen(bw)
    kare = kare[::sh, ::sw]                    # blok icinden seyrek ornekle (hiz)
    ort = kare.reshape(h, bh // sh, w, bw // sw, 3).mean(axis=(1, 3))
    return ort.astype(np.uint8)


class _DxcamArka:
    """dxcam kamerasi: kopyasiz yakalar (kucult zaten yeni, kucuk bir dizi uretir)."""

    def __init__(self, cam):
        self.cam = cam
        try:
            import inspect
            self.kopyasiz = "copy" in inspect.signature(cam.grab).parameters
        except Exception:
            self.kopyasiz = False

    def grab(self):
        if self.kopyasiz:
            return self.cam.grab(copy=False)   # dxcam 0.3.0: sonraki yakalamada yeniden kullanilir
        return self.cam.grab()

    def release(self):
        self.cam.release()


class _MssArka:
    def __init__(self, sct):
        self.sct = sct

    def grab(self):
        img = self.sct.grab(self.sct.monitors[1])
        bgra = np.asarray(img, dtype=np.uint8).reshape(img.height, img.width, 4)
        return bgra[..., 2::-1]                # BGRA -> RGB

    def close(self):
        self.sct.close()


class Capturer:
    def __init__(self, width=64, height=36):
        self.width, self.height = width, height
        self.backend = "yok"
        self._arka = None
        self._hata = 0
        self._son_deneme = None
        self._dxcam_sonra = None       # dxcam bu ana kadar denenmez
        self._kapali = False
        self._ac()

    # -- arka uclar (testlerde degistirilir) --
    def _open_dxcam(self):
        import dxcam
        try:
            # dxcam 0.3.0 varsayilani cv2 (opencv yok); numpy islemcisi gerekli
            cam = dxcam.create(output_color="RGB", processor_backend="numpy")
        except TypeError:
            cam = dxcam.create(output_color="RGB")    # eski surum
        return _DxcamArka(cam)

    def _open_mss(self):
        import mss
        sinif = getattr(mss, "MSS", None) or mss.mss   # mss 10.2: mss.mss() eskidi
        return _MssArka(sinif())

    # -- yonetim --
    def _dxcam_hazir(self):
        return self._dxcam_sonra is None or _now() >= self._dxcam_sonra

    def _dxcam_dene(self):
        """dxcam'i acmayi dener; basarisizsa 30 sn sonraya erteler."""
        try:
            self._arka = self._open_dxcam()
            self.backend = "dxcam"
            self._dxcam_sonra = None
            return True
        except Exception:
            self._dxcam_sonra = _now() + DXCAM_YENIDEN_ARALIGI
            return False

    def _ac(self):
        """Arka ucu acar: once dxcam (sirasi geldiyse), olmazsa mss."""
        self._son_deneme = _now()
        if self._dxcam_hazir() and self._dxcam_dene():
            return
        try:
            self._arka = self._open_mss()
            self.backend = "mss"
        except Exception:
            self._arka = None
            self.backend = "yok"

    def _birak(self):
        arka, self._arka = self._arka, None
        for ad in ("close", "release"):
            f = getattr(arka, ad, None)
            if f:
                try:
                    f()
                except Exception:
                    pass
                break

    def grab(self):
        if self._kapali:
            return None
        if self._arka is None:
            if self._son_deneme is not None and _now() - self._son_deneme < YENIDEN_ACMA_ARALIGI:
                return None
            self._ac()
            if self._arka is None:
                return None
        elif self.backend == "mss" and self._dxcam_sonra is not None and self._dxcam_hazir():
            eski = self._arka                   # dxcam geri geldi mi diye bak
            self._arka = None
            if self._dxcam_dene():
                yeni, self._arka = self._arka, eski
                self._birak()                   # mss'i kapat
                self._arka = yeni
            else:
                self._arka = eski
        tz = _teshis.aktif()
        try:
            if tz is not None:
                _t = time.perf_counter()
            kare = self._arka.grab()
            if tz is not None:
                tz.ekle("ham_grab", (time.perf_counter() - _t) * 1000)
        except Exception:
            self._birak()
            self._son_deneme = _now()
            self._hata += 1
            if self.backend == "dxcam" and self._hata >= DXCAM_HATA_SINIRI:
                self._dxcam_sonra = _now() + DXCAM_YENIDEN_ARALIGI
                self._hata = 0
                self._ac()                      # gecici olarak mss'e dus
            return None
        if kare is None:
            return None
        self._hata = 0
        kare = np.asarray(kare)
        if tz is None:
            return kucult(kare, self.width, self.height)
        tz.kaydet(kaynak=kare.shape)
        _t = time.perf_counter()
        sonuc = kucult(kare, self.width, self.height)
        tz.ekle("kucult", (time.perf_counter() - _t) * 1000)
        return sonuc

    def close(self):
        self._birak()
        self.backend = "yok"
        self._kapali = True
