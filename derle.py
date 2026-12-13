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
        import PyInstaller  # noqa: F401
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


if __name__ == "__main__":
    v = version()
    ensure_pyinstaller()
    build()
    make_zip(v)
    if os.name == "nt":
        make_installer(v)
    print("Bitti. Surum", v)
