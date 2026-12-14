# -*- coding: utf-8 -*-
"""RGB Tema Merkezi'ni Windows icin derler.

Cikti (dist/ klasorunde):
  - RGB Tema Merkezi/                     -> programin kendisi (exe + dosyalari)
  - RGB-Tema-Merkezi-<surum>-tasinabilir.zip  -> kurulumsuz, klasorden calisir
  - RGB-Tema-Merkezi-<surum>-kurulum.exe      -> kurulum sihirbazi (Inno Setup kuruluysa)

Kullanim:  python derle.py
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "rgb_tema_merkezi.pyw")
NAME = "RGB Tema Merkezi"


def version():
    with open(SRC, encoding="utf-8") as f:
        m = re.search(r'^VERSION = "([^"]+)"', f.read(), re.M)
    return m.group(1) if m else "0.0.0"


def ensure_pyinstaller():
    try:
        import importlib
        importlib.import_module("PyInstaller")
    except ImportError:
        print("PyInstaller kuruluyor...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", "pyinstaller"])


def build():
    sep = ";" if os.name == "nt" else ":"
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
        "--name", NAME,
        "--icon", os.path.join(ROOT, "rgb_tema_merkezi.ico"),
        "--add-data", "{}{}temalar".format(os.path.join(ROOT, "temalar"), sep),
        "--add-data", "{}{}.".format(os.path.join(ROOT, "rgb_tema_merkezi.ico"), sep),
        "--paths", ROOT,
        "--collect-submodules", "openrgb",
        # Windows 11 (Fluent) arayuzu
        "--hidden-import", "arayuz",
        "--hidden-import", "isik_motoru",
        "--hidden-import", "ekran_yakalama",
        "--hidden-import", "teshis",
        "--collect-submodules", "dxcam",
        # dxcam'in numpy islemcisi derlenmis Cython cekirdegi: dinamik yuklendigi icin acikca eklenir
        # (yoksa dxcam sessizce cv2'ye duser, cv2 de yok: ekran senkronu mss'e kalir)
        "--hidden-import", "dxcam.processor._numpy_kernels",
        "--collect-submodules", "comtypes",
        "--hidden-import", "win32com.client",  # ASUS Aura SDK (COM) icin
        "--hidden-import", "pythoncom",
        "--collect-submodules", "qfluentwidgets",
        "--collect-data", "qfluentwidgets",
        "--collect-submodules", "darkdetect",  # Windows acik/koyu mod algilama (yoksa hep acik sanir)
        # kullanilmayan buyuk Qt parcalari pakete girmesin
        "--exclude-module", "PySide6.QtWebEngineCore", "--exclude-module", "PySide6.QtWebEngineWidgets",
        "--exclude-module", "PySide6.QtQml", "--exclude-module", "PySide6.QtQuick", "--exclude-module", "PySide6.Qt3DCore",
        "--exclude-module", "PySide6.QtMultimedia", "--exclude-module", "PySide6.QtCharts",
        "--exclude-module", "PySide6.QtDataVisualization", "--exclude-module", "PySide6.QtPdf",
        "--distpath", os.path.join(ROOT, "dist"),
        "--workpath", os.path.join(ROOT, "build"),
        "--specpath", os.path.join(ROOT, "build"),
        SRC,
    ]
    print("Derleniyor...")
    subprocess.check_call(cmd, cwd=ROOT)


def make_zip(v):
    folder = os.path.join(ROOT, "dist", NAME)
    out = os.path.join(ROOT, "dist", "RGB-Tema-Merkezi-{}-tasinabilir.zip".format(v))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(folder):
            for fn in files:
                full = os.path.join(base, fn)
                z.write(full, os.path.join(NAME, os.path.relpath(full, folder)))
    print("Tasinabilir paket:", out)


def find_makeappx():
    import glob
    roots = [os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), os.environ.get("ProgramFiles", r"C:\Program Files")]
    hits = []
    for r in roots:
        hits += glob.glob(os.path.join(r, "Windows Kits", "10", "bin", "*", "x64", "makeappx.exe"))
    hits.sort()
    return hits[-1] if hits else shutil.which("makeappx")


def make_msix(v):
    """Microsoft Store icin MSIX paketi (Store imzalar; burada imza gerekmez)."""
    tool = find_makeappx()
    if not tool:
        print("makeappx bulunamadi (Windows SDK); MSIX atlandi.")
        return
    src = os.path.join(ROOT, "dist", NAME)
    lay = os.path.join(ROOT, "build", "msix")
    shutil.rmtree(lay, ignore_errors=True)
    shutil.copytree(src, lay)
    exe = os.path.join(lay, NAME + ".exe")
    os.replace(exe, os.path.join(lay, "RGBTemaMerkezi.exe"))
    # acilis gorevi ayni programin baska adli kopyasidir; bu adla calisinca pencere acmadan isiklari uygular
    shutil.copyfile(os.path.join(lay, "RGBTemaMerkezi.exe"), os.path.join(lay, "RGBTemaBaslangic.exe"))
    shutil.copytree(os.path.join(ROOT, "store", "Assets"), os.path.join(lay, "Assets"))
    parts = (v.split(".") + ["0", "0", "0"])[:3]
    msix_version = ".".join(parts) + ".0"  # Store dort haneli surum ister, son hane 0 olmali
    with open(os.path.join(ROOT, "store", "AppxManifest.xml"), encoding="utf-8") as f:
        manifest = f.read().replace("{SURUM}", msix_version)
    with open(os.path.join(lay, "AppxManifest.xml"), "w", encoding="utf-8") as f:
        f.write(manifest)
    out = os.path.join(ROOT, "dist", "RGB-Tema-Merkezi-{}-magaza.msix".format(v))
    subprocess.check_call([tool, "pack", "/o", "/d", lay, "/p", out])
    print("Store paketi:", out)


def find_iscc():
    cands = [shutil.which("iscc"), shutil.which("ISCC")]
    for pf in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
               os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if pf:
            cands.append(os.path.join(pf, "Inno Setup 6", "ISCC.exe"))
    return next((c for c in cands if c and os.path.exists(c)), None)


def make_installer(v):
    iscc = find_iscc()
    if not iscc:
        print("Inno Setup bulunamadi; kurulum dosyasi atlandi (tasinabilir zip hazir).")
        return
    subprocess.check_call([iscc, "/DSurum=" + v, os.path.join(ROOT, "kurulum.iss")], cwd=ROOT)
    print("Kurulum dosyasi dist/ klasorunde.")


def add_openrgb():
    """openrgb_dagitim/ klasorune indirilmis OpenRGB'yi (GPL-2.0) programin yanina koy.
    Boylece kullanici OpenRGB'yi ayrica indirip kurmak zorunda kalmaz."""
    src_root = os.path.join(ROOT, "openrgb_dagitim")
    exe_dir = None
    for dirpath, _dirs, files in os.walk(src_root):
        if "OpenRGB.exe" in files:
            exe_dir = dirpath
            break
    if not exe_dir:
        print("openrgb_dagitim/ icinde OpenRGB.exe yok; OpenRGB eklenmedi.")
        return
    dst = os.path.join(ROOT, "dist", NAME, "OpenRGB")
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(exe_dir, dst)
    with open(os.path.join(dst, "KAYNAK_VE_LISANS.txt"), "w", encoding="utf-8") as f:
        f.write("OpenRGB 1.1 - GPL-2.0 lisansi ile dagitilir, degistirilmemistir.\n"
                "Kaynak kodu: https://codeberg.org/OpenRGB/OpenRGB/src/tag/release_1.1\n"
                "Lisans metni: https://www.gnu.org/licenses/old-licenses/gpl-2.0.html\n")
    araclar = os.path.join(ROOT, "dist", NAME, "araclar")
    os.makedirs(araclar, exist_ok=True)
    for name in ("yonetici_kur.cmd", "yonetici_kaldir.cmd"):
        shutil.copyfile(os.path.join(ROOT, "araclar", name), os.path.join(araclar, name))
    print("OpenRGB eklendi:", exe_dir)


if __name__ == "__main__":
    v = version()
    ensure_pyinstaller()
    build()
    add_openrgb()
    make_zip(v)
    if os.name == "nt":
        make_installer(v)
        make_msix(v)
    print("Bitti. Surum", v)
