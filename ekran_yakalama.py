"""Ekran yakalama: DXGI (dxcam), olmazsa mss. Kucuk bir RGB kare dondurur.

Goruntu hicbir yere yazilmaz ve gonderilmez; sadece bellekte kucultulur.
dxcam / mss yalnizca ilgili _open_* icinde ice aktarilir (Ekran modu disinda yuklenmesin).
"""
import time

import numpy as np

_now = time.monotonic          # testlerde degistirilebilir
YENIDEN_ACMA_ARALIGI = 1.0     # sn: yeniden acma en fazla saniyede bir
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
        self._dxcam_olu = False
        self._ac()

    # -- arka uclar (testlerde degistirilir) --
    def _open_dxcam(self):
        import dxcam
        return dxcam.create(output_color="RGB")

    def _open_mss(self):
        import mss
        return _MssArka(mss.mss())

    # -- yonetim --
    def _ac(self):
        """Siradaki arka ucu acar; acilamayani birakip digerine gecer."""
        self._son_deneme = _now()
        if not self._dxcam_olu:
            try:
                self._arka = self._open_dxcam()
                self.backend = "dxcam"
                return
            except Exception:
                self._dxcam_olu = True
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
        if self.backend == "yok" and self._dxcam_olu:
            return None                         # ikisi de yok: bir daha deneme
        if self._arka is None:
            if self._son_deneme is not None and _now() - self._son_deneme < YENIDEN_ACMA_ARALIGI:
                return None
            self._ac()
            if self._arka is None:
                return None
        try:
            kare = self._arka.grab()
        except Exception:
            self._birak()
            self._son_deneme = _now()
            self._hata += 1
            if self.backend == "dxcam" and self._hata >= DXCAM_HATA_SINIRI:
                self._dxcam_olu = True
                self._hata = 0
                self._ac()                      # hemen mss'e gec
            return None
        if kare is None:
            return None
        self._hata = 0
        return kucult(np.asarray(kare), self.width, self.height)

    def close(self):
        self._birak()
        self.backend = "yok"
        self._dxcam_olu = True                  # kapaliyken yeniden acilmasin
