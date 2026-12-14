"""Teshis gunlugu: DATA_DIR icinde `teshis.on` dosyasi varsa 5 sn'de bir `teshis.log`'a kisa bir
olcum blogu yazar (fps, evre sureleri, cihaz yazim sureleri, CPU). Saf Python; dosya yoksa maliyet
kare basina tek bir `tz.on` bool denetimidir. Davranisi degistirmez."""
import os
import threading
import time

ARALIK = 5.0               # sn: blok yazma ve bayrak denetimi
BAYRAK = "teshis.on"
GUNLUK = "teshis.log"
SINIR = 1024 * 1024        # 1 MB'ta .1'e dondur

_yerel = threading.local()


def bagla(tz):
    """Bu is parcacigini tz'ye bagla (ekran_yakalama / apply_all icindeki olcumler buraya yazar)."""
    _yerel.tz = tz


def aktif():
    """Bu is parcacigi icin acik Teshis ya da None."""
    tz = getattr(_yerel, "tz", None)
    return tz if tz is not None and tz.on else None


def hex_renk(c):
    if c is None:
        return "-"
    if isinstance(c, str):
        return c
    try:
        return "#%02x%02x%02x" % tuple(int(v) for v in c[:3])
    except Exception:
        return "?"


class Acc:
    """n / toplam / en buyuk."""
    __slots__ = ("n", "top", "mx")

    def __init__(self):
        self.n, self.top, self.mx = 0, 0.0, 0.0

    def add(self, v):
        self.n += 1
        self.top += v
        if v > self.mx:
            self.mx = v

    @property
    def ort(self):
        return self.top / self.n if self.n else 0.0


class Teshis:
    def __init__(self, rol, surum, data_dir, clock=time.perf_counter, cpu_clock=time.process_time):
        self.rol, self.surum, self.data_dir = rol, str(surum), data_dir
        self.clock, self.cpu_clock = clock, cpu_clock
        self.on = False
        self.mod = ""
        self._kontrol = -1e18
        self._reset(clock(), cpu_clock())

    # -- bayrak ve donem --
    def _reset(self, now, cpu):
        self.t0, self.cpu0 = now, cpu
        self.kare = self.yazilan = self.atlanan = 0
        self.evre, self.cihaz = {}, {}
        self.kaynak = self.arka = None
        self.hedef = self.cikis = None

    def tick(self, mod=""):
        """Her dongu turunda bir kez cagrilir."""
        now = self.clock()
        self.mod = mod
        if now - self._kontrol >= ARALIK:
            self._kontrol = now
            var = os.path.exists(os.path.join(self.data_dir, BAYRAK))
            if var and not self.on:
                self._reset(now, self.cpu_clock())
            self.on = var
        if not self.on:
            return
        self.kare += 1
        if now - self.t0 >= ARALIK:
            self.flush(now)

    # -- olcum girisleri (yalniz tz.on iken cagrilir) --
    def ekle(self, ad, ms):
        a = self.evre.get(ad)
        if a is None:
            a = self.evre[ad] = Acc()
        a.add(ms)

    def cihaz_ekle(self, ad, ms):
        a = self.cihaz.get(ad)
        if a is None:
            a = self.cihaz[ad] = Acc()
        a.add(ms)

    def kaydet(self, hedef=None, cikis=None, kaynak=None, arka=None):
        if hedef is not None:
            self.hedef = hedef
        if cikis is not None:
            self.cikis = cikis
        if kaynak is not None:
            self.kaynak = kaynak
        if arka is not None:
            self.arka = arka

    # -- blok --
    def blok(self, now, cpu):
        dt = max(1e-6, now - self.t0)
        dcpu = max(0.0, cpu - self.cpu0)
        tek = 100.0 * dcpu / dt
        tum = tek / (os.cpu_count() or 1)
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        L = ["[%s] rol=%s surum=%s mod=%s sure=%.2fs fps=%.1f kare=%d yazilan=%d atlanan=%d"
             % (ts, self.rol, self.surum, self.mod or "-", dt, self.kare / dt, self.kare,
                self.yazilan, self.atlanan),
             "  kaynak=%s arka=%s" % ("x".join(str(v) for v in self.kaynak) if self.kaynak else "-",
                                      self.arka or "-")]
        for ad in ("grab", "ham_grab", "kucult", "analiz", "yumusat", "apply"):
            a = self.evre.get(ad)
            L.append("  ms.%s=%s" % (ad, "%.2f/%.2f n=%d" % (a.ort, a.mx, a.n) if a else "-"))
        h = self.hedef or {}
        L.append("  hedef " + " ".join("%s=%s" % (r, hex_renk(h.get(r))) for r in ("genel", "alt", "sag_alt")))
        for ad in sorted(set(self.cihaz) | set(self.cikis or {})):
            a = self.cihaz.get(ad)
            L.append('  cihaz "%s" yaz_ms=%s cikis=%s' % (
                ad, "%.2f/%.2f n=%d" % (a.ort, a.mx, a.n) if a else "-",
                hex_renk((self.cikis or {}).get(ad))))
        L.append("  cpu tek_cekirdek=%.1f%% tum_makine=%.1f%% is_parcacigi=%d"
                 % (tek, tum, threading.active_count()))
        return "\n".join(L) + "\n"

    def flush(self, now=None):
        now = self.clock() if now is None else now
        cpu = self.cpu_clock()
        try:
            yol = os.path.join(self.data_dir, GUNLUK)
            try:
                if os.path.getsize(yol) > SINIR:
                    os.replace(yol, yol + ".1")
            except OSError:
                pass
            with open(yol, "a", encoding="utf-8") as f:
                f.write(self.blok(now, cpu))
        except Exception:
            pass
        self._reset(now, cpu)
