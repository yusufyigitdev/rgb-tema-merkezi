"""Testler programi ayri bir ayar klasoruyle yukler; gercek ayarlara dokunulmaz."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "rgb_tema_merkezi.pyw")


def load_app(appdata):
    os.environ["APPDATA"] = appdata
    loader = importlib.machinery.SourceFileLoader("rgb_app_" + str(abs(hash(appdata))), SRC)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    os.makedirs(mod.DATA_DIR, exist_ok=True)
    return mod


@pytest.fixture
def app():
    d = tempfile.mkdtemp()
    mod = load_app(d)
    sys.modules[mod.__name__] = mod  # alt surec testleri icin
    return mod
