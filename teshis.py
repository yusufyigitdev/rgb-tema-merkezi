"""Teshis gunlugu: DATA_DIR icinde `teshis.on` dosyasi varsa 5 sn'de bir `teshis.log`'a kisa bir
olcum blogu yazar (fps, evre sureleri, cihaz yazim sureleri, CPU). Saf Python; dosya yoksa maliyet
kare basina tek bir `tz.on` bool denetimidir. Davranisi degistirmez."""
import os
import sys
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


# -- Windows: is parcacigi ve surec CPU sureleri (teshis kaniti; baska yerde kullanilmaz) --
_K32 = []


def _k32():
    """kernel32 (argtype'lari ayarli) ya da None (Windows degil / yuklenemedi)."""
    if sys.platform != "win32":
        return None
    if not _K32:
        try:
            import ctypes
            from ctypes import wintypes
            k = ctypes.WinDLL("kernel32", use_last_error=True)
            ft = ctypes.POINTER(ctypes.c_ulonglong)  # FILETIME = 64 bit, 100 ns birimi
            k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
            k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
            k.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            k.OpenThread.restype = ctypes.c_void_p
            k.GetThreadTimes.argtypes = [ctypes.c_void_p, ft, ft, ft, ft]
            k.GetProcessTimes.argtypes = [ctypes.c_void_p, ft, ft, ft, ft]
            k.GetCurrentProcess.restype = ctypes.c_void_p
            k.CloseHandle.argtypes = [ctypes.c_void_p]
            _K32.append(k)
        except Exception:
            _K32.append(None)
    return _K32[0]


def _zamanlar(fn, h):
    """GetThreadTimes / GetProcessTimes -> cekirdek + kullanici saniye ya da None."""
    import ctypes
    c, e, kt, ut = (ctypes.c_ulonglong() for _ in range(4))
    if not fn(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut)):
        return None
    return (kt.value + ut.value) / 1e7


def win_surec_cpu():
    """Bu surecin toplam CPU suresi (sn, GetProcessTimes) ya da None (Windows degil)."""
    k = _k32()
    if k is None:
        return None
    try:
        return _zamanlar(k.GetProcessTimes, k.GetCurrentProcess())
    except Exception:
        return None


def win_is_parcacigi_cpu():
    """{native thread id: CPU sn} bu surecin TUM is parcaciklari icin (Python disindakiler dahil:
    Qt, numpy, surucu is parcaciklari da gorunsun) ya da None (Windows degil)."""
    k = _k32()
    if k is None:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class THREADENTRY32(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ThreadID", wintypes.DWORD), ("th32OwnerProcessID", wintypes.DWORD),
                        ("tpBasePri", wintypes.LONG), ("tpDeltaPri", wintypes.LONG),
                        ("dwFlags", wintypes.DWORD)]
        pid = os.getpid()
        tids = []
        snap = k.CreateToolhelp32Snapshot(0x4, 0)  # TH32CS_SNAPTHREAD
        if snap is None or snap == ctypes.c_void_p(-1).value:
            tids = [t.native_id for t in threading.enumerate() if t.native_id]
        else:
            try:
                te = THREADENTRY32()
                te.dwSize = ctypes.sizeof(te)
                hs = ctypes.c_void_p(snap)  # 64 bit tutamac: argtypes'siz cagrida tasmasin
                ok = k.Thread32First(hs, ctypes.byref(te))
                while ok:
                    if te.th32OwnerProcessID == pid:
                        tids.append(te.th32ThreadID)
                    ok = k.Thread32Next(hs, ctypes.byref(te))
            finally:
                k.CloseHandle(snap)
        out = {}
        for tid in tids:
            h = k.OpenThread(0x0800, False, tid)  # THREAD_QUERY_LIMITED_INFORMATION
            if not h:
                continue
            try:
                v = _zamanlar(k.GetThreadTimes, h)
            finally:
                k.CloseHandle(h)
            if v is not None:
                out[tid] = v
        return out
    except Exception:
        return None


def _guvenli(fn):
    try:
        return fn() if fn is not None else None
    except Exception:
        return None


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
    def __init__(self, rol, surum, data_dir, clock=time.perf_counter, cpu_clock=time.process_time,
                 is_cpu=win_is_parcacigi_cpu, surec_cpu=win_surec_cpu):
        self.rol, self.surum, self.data_dir = rol, str(surum), data_dir
        self.clock, self.cpu_clock = clock, cpu_clock
        self.is_cpu, self.surec_cpu = is_cpu, surec_cpu  # Windows disinda None dondururler
        self.on = False
        self.mod = ""
        self._kontrol = -1e18
        self._reset(clock(), cpu_clock())

    # -- bayrak ve donem --
    def _reset(self, now, cpu, is0=False, surec0=False):
        self.t0, self.cpu0 = now, cpu
        self.kare = self.yazilan = self.atlanan = 0
        self.evre, self.cihaz = {}, {}
        self.kaynak = self.arka = None
        self.hedef = self.cikis = self.ham = None
        # is parcacigi / surec CPU tabani: yalniz acikken (kapaliyken maliyet olmasin)
        # is0/surec0 verilmisse (flush'taki son olcum) yeniden olculmez
        self.is0 = is0 if is0 is not False else (_guvenli(self.is_cpu) if self.on else None)
        self.surec0 = surec0 if surec0 is not False else (_guvenli(self.surec_cpu) if self.on else None)

    def tick(self, mod=""):
        """Her dongu turunda bir kez cagrilir."""
        now = self.clock()
        self.mod = mod
        if now - self._kontrol >= ARALIK:
            self._kontrol = now
            var = os.path.exists(os.path.join(self.data_dir, BAYRAK))
            if var and not self.on:
                self.on = True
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

    def kaydet(self, hedef=None, cikis=None, kaynak=None, arka=None, ham=None):
        if hedef is not None:
            self.hedef = hedef
        if ham is not None:
            self.ham = ham
        if cikis is not None:
            self.cikis = cikis
        if kaynak is not None:
            self.kaynak = kaynak
        if arka is not None:
            self.arka = arka

    # -- blok --
    def blok(self, now, cpu, is1=None, surec1=None):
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
        for ad in ("grab", "ham_grab", "kucult", "analiz", "yumusat", "apply", "gui"):
            a = self.evre.get(ad)
            L.append("  ms.%s=%s" % (ad, "%.2f/%.2f n=%d" % (a.ort, a.mx, a.n) if a else "-"))
        h = self.hedef or {}
        L.append("  hedef " + " ".join("%s=%s" % (r, hex_renk(h.get(r))) for r in ("genel", "alt", "sag_alt")))
        if self.ham:  # ekran_renk oncesi (yumusatilmis ham ekran rengi)
            L.append("  ham " + " ".join("%s=%s" % (r, hex_renk(self.ham.get(r))) for r in ("genel", "alt", "sag_alt")))
        for ad in sorted(set(self.cihaz) | set(self.cikis or {})):
            a = self.cihaz.get(ad)
            L.append('  cihaz "%s" yaz_ms=%s cikis=%s' % (
                ad, "%.2f/%.2f n=%d" % (a.ort, a.mx, a.n) if a else "-",
                hex_renk((self.cikis or {}).get(ad))))
        L.append("  cpu tek_cekirdek=%.1f%% tum_makine=%.1f%% is_parcacigi=%d"
                 % (tek, tum, threading.active_count()))
        L.extend(self._win_cpu_satirlari(dt, is1, surec1))
        return "\n".join(L) + "\n"

    def _win_cpu_satirlari(self, dt, is1, surec1):
        """Windows: GetProcessTimes ile surec CPU'su (process_time ile karsilastirma icin) ve en cok
        CPU kullanan 5 is parcacigi (tek cekirdegin %'si). Windows disinda bos."""
        L = []
        cek = os.cpu_count() or 1
        if surec1 is not None and self.surec0 is not None:
            p = 100.0 * max(0.0, surec1 - self.surec0) / dt
            L.append("  cpu_win tek_cekirdek=%.1f%% tum_makine=%.1f%%" % (p, p / cek))
        if is1 is not None and self.is0 is not None:
            adlar = {}
            for t in threading.enumerate():
                if getattr(t, "native_id", None):
                    adlar[t.native_id] = t.name
            satir = []
            py = yerel = 0.0
            for tid, sn in is1.items():
                yuzde = 100.0 * max(0.0, sn - self.is0.get(tid, 0.0)) / dt
                if tid in adlar:
                    py += yuzde
                else:
                    yerel += yuzde
                satir.append((yuzde, tid))
            satir.sort(reverse=True)
            L.append("  is_cpu toplam=%d python=%.1f%% yerel=%.1f%%" % (len(is1), py, yerel))
            for yuzde, tid in satir[:5]:
                L.append('  is "%s" tid=%d cpu=%.1f%%' % (adlar.get(tid, "(yerel)"), tid, yuzde))
        return L

    def flush(self, now=None):
        now = self.clock() if now is None else now
        cpu = self.cpu_clock()
        is1 = _guvenli(self.is_cpu) if self.is0 is not None else None
        surec1 = _guvenli(self.surec_cpu) if self.surec0 is not None else None
        try:
            yol = os.path.join(self.data_dir, GUNLUK)
            try:
                if os.path.getsize(yol) > SINIR:
                    os.replace(yol, yol + ".1")
            except OSError:
                pass
            with open(yol, "a", encoding="utf-8") as f:
                f.write(self.blok(now, cpu, is1, surec1))
        except Exception:
            pass
        self._reset(now, cpu, is1 if is1 is not None else False,
                    surec1 if surec1 is not None else False)
