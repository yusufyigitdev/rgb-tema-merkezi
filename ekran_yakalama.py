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


ORNEK = 4                      # hedef hucre basina her eksende ornek sayisi (4x4 = 16 piksel)
_dizin_onbellek = {}


def _dizinler(boy, n, ornek):
    """boy pikselli ekseni n hucreye bol; her hucreden esit aralikli `ornek` piksel dizini."""
    anahtar = (boy, n, ornek)
    d = _dizin_onbellek.get(anahtar)
    if d is None:
        blok = boy // n
        k = max(1, min(ornek, blok))
        ofs = ((np.arange(k) + 0.5) * blok / k).astype(np.intp)    # hucre icinde ortalanmis
        d = (np.arange(n)[:, None] * blok + ofs[None, :]).ravel()
        if len(_dizin_onbellek) > 16:
            _dizin_onbellek.clear()
        _dizin_onbellek[anahtar] = d = (d, k)
    return d


def kucult(kare, w, h):
    """(H,W,3) uint8 kareyi (h,w,3)'e kucultur: once seyrek ornekleme (hucre basina 4x4 piksel),
    sonra blok ortalamasi. 1440p'de tum pikselleri gezmek ~4 ms suruyordu; boylece <1 ms."""
    kh, kw = kare.shape[0], kare.shape[1]
    if kh < h or kw < w:
        return None
    sat, ky = _dizinler(kh, h, ORNEK)
    sut, kx = _dizinler(kw, w, ORNEK)
    # take: once satirlar sonra sutunlar (adimli / ters kanalli gorunumlerde de calisir, hizli)
    ornek = kare.take(sat, axis=0).take(sut, axis=1)[..., :3]
    # iki adimli toplam (uint16 yeter: en fazla 16 * 255)
    top = ornek.reshape(h, ky, w * kx * 3).sum(axis=1, dtype=np.uint16)
    top = top.reshape(h, w, kx, 3).sum(axis=2, dtype=np.uint16)
    n = ky * kx
    return ((top + n // 2) // n).astype(np.uint8)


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
