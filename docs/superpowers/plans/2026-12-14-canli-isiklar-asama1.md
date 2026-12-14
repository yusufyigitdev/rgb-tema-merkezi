# Canlı Işıklar — Aşama 1 (2.0.0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Shared live-light engine logic, a "Screen sync" mode that makes lights follow on-screen colors (window open or closed), and the effects page reworked into a "Canlı ışıklar" page.

**Architecture:** Pure effect/colour math moves into a new module `isik_motoru.py` used by both the window's `LightEngine` (arayuz.py) and the background helper. Screen capture lives in `ekran_yakalama.py` (DXGI Desktop Duplication through `dxcam`, `mss` fallback), returning a small frame that `isik_motoru.analyze_screen` turns into per-role colours. `apply_all` gains a `live` flag: in live modes only OpenRGB writes, vendor bridges are paused (spec decision 1).

**Tech Stack:** Python 3.12, numpy, dxcam (MIT) + comtypes, mss (MIT, fallback), PySide6/QFluentWidgets, openrgb-python, pytest, PyInstaller, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-14-canli-isiklar-design.md`

## Global Constraints

- Screen sync latency < 50 ms; whole app process CPU < 2 % at 30 fps on the Ryzen 5 5600X (measured on Yusuf's PC, Task Manager); CI proxy: engine frame time < 4 ms average with synthetic frames.
- Live modes (Nefes, Renk döngüsü, Ekran) write only through OpenRGB; vendor bridges are paused while one runs. Sabit writes both ways (1.8.2 behaviour).
- One base source at a time; Ekran and (later) Ses exclude each other.
- Live mode keeps running in the background helper when the window is closed; capture modules load only while Ekran is the active mode.
- No screen image is written to disk or sent anywhere.
- No harsh flashing: colour changes are smoothed; dark scenes never drop below a minimum level; DRM/black capture keeps the last colour.
- Default device roles: case/GPU/motherboard/RAM = whole screen ("genel"), keyboard = bottom edge ("alt"), mouse = bottom-right ("sag_alt"); user can change per device.
- Settings keys: `efekt` ∈ {"sabit","nefes","dongu","ekran"}; `ekran_canlilik` float 0–1 (default 0.6); `ekran_yumusaklik` float 0–1 (default 0.5); `cihaz_yerlesimi` dict device name → role.
- Every user-facing string Turkish with an English entry in `arayuz.EN_EXTRA`.
- Release process: develop on `deneme`, CI + pre-release, verify on Yusuf's PC (incl. CPU measurement and a reboot), then merge to `main` — one public release (2.0.0).

## Review Focus

1. Multiple monitors or monitor unplugged/resolution change mid-capture → capture recreates itself, lights keep last colour, no crash (Task 2).
2. Full-screen game with exclusive mode / DRM video → black or failed frames hold the last colour instead of going dark (Tasks 1, 2).
3. Window opened while the helper runs Ekran → only one process captures and writes; no double-writer flicker (Task 5).
4. dxcam missing or failing (frozen build, old GPU driver) → falls back to mss; if both fail the mode shows a clear message and lights stay on the theme colour (Tasks 2, 6).
5. Switching from Ekran back to Sabit → vendor bridges resume and the theme colour returns within a second (Tasks 3, 4).

---

### Task 1: Pure light math module

**Files:**
- Create: `isik_motoru.py`
- Modify: `arayuz.py` (LightEngine uses `breathe_level`, `cycle_colors` instead of inline math)
- Test: `tests/test_isik_motoru.py`

**Interfaces:**
- Produces:
  - `ROLES = ("genel", "alt", "sag_alt")`
  - `breathe_level(t: float, speed: float) -> float` (0.18–1.0, period `9.0 - 7.0*speed` s; same formula as today's LightEngine)
  - `cycle_colors(t: float, speed: float, colors: list[str]) -> tuple[str, str, float]` (from-hex, to-hex, blend 0–1; same formula as today)
  - `device_role(name: str, dev_type: str | None, layout: dict) -> str` — layout override first; else `dev_type` "KEYBOARD" → "alt", "MOUSE"/"MOUSEMAT" → "sag_alt"; else name keywords (keyboard/klavye/blackwidow/huntsman/apex → alt; mouse/fare/g203/g502/viper/deathadder → sag_alt); else "genel".
  - `analyze_screen(img: numpy.ndarray, vivid: float, floor: float = 0.06) -> dict[str, tuple[int,int,int]]` — img H×W×3 uint8 RGB (any size ≥ 8×8). "genel" = saturation-weighted mean of the whole frame; "alt" = bottom 25 % rows; "sag_alt" = bottom-right quarter. Saturation boosted by `vivid` (0 = none, 1 = strong). Each colour's max channel ≥ `floor*255` unless the whole frame is black (then return `None` for that role → caller keeps last).
  - `class Smoother(alpha: float)` with `step(target: tuple|None) -> tuple` — exponential smoothing per channel; `None` target returns the last value.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
from isik_motoru import analyze_screen, device_role, Smoother, breathe_level, cycle_colors

def test_kirmizi_ekran_kirmizi_isik():
    img = np.zeros((36, 64, 3), np.uint8); img[..., 0] = 200
    out = analyze_screen(img, vivid=0.0)
    assert out["genel"][0] > 150 and out["genel"][1] < 30 and out["genel"][2] < 30

def test_alt_kenar_klavyeye():
    img = np.zeros((36, 64, 3), np.uint8); img[27:, :, 2] = 220   # alt %25 mavi
    out = analyze_screen(img, vivid=0.0)
    assert out["alt"][2] > 180 and out["alt"][0] < 30

def test_siyah_kare_son_rengi_korur():
    out = analyze_screen(np.zeros((36, 64, 3), np.uint8), vivid=0.5)
    s = Smoother(0.5); s.step((10, 20, 30))
    assert out["genel"] is None and s.step(out["genel"]) == (10, 20, 30)

def test_karanlik_sahne_tamamen_sonmez():
    img = np.full((36, 64, 3), 3, np.uint8); img[..., 0] = 9
    assert max(analyze_screen(img, vivid=0.5, floor=0.06)["genel"]) >= 15

def test_yumusatma_kirpismaz():
    s = Smoother(0.25); s.step((0, 0, 0))
    assert s.step((255, 255, 255))[0] < 100

def test_cihaz_rolleri():
    assert device_role("Razer Blackwidow V4 X", "KEYBOARD", {}) == "alt"
    assert device_role("Logitech G203 Lightsync", None, {}) == "sag_alt"
    assert device_role("MSI B550M PRO-VDH (MS-7C95)", "MOTHERBOARD", {}) == "genel"
    assert device_role("Razer Blackwidow V4 X", "KEYBOARD", {"Razer Blackwidow V4 X": "genel"}) == "genel"

def test_nefes_ve_dongu_eski_formul():
    assert abs(breathe_level(0.0, 0.5) - 0.18) < 1e-6
    a, b, f = cycle_colors(0.0, 0.5, ["#FF0000", "#00FF00"])
    assert (a, b, f) == ("#FF0000", "#00FF00", 0.0)
```

- [ ] **Step 2: Run to see them fail** — `python -m pytest tests/test_isik_motoru.py -q` → FAIL (ModuleNotFoundError: isik_motoru)
- [ ] **Step 3: Implement the module** (numpy only; no Qt, no OpenRGB imports). Saturation boost: convert mean colour to HSV-like by scaling distance from grey by `1 + 1.5*vivid`, clamp 0–255.
- [ ] **Step 4: Replace LightEngine's inline nefes/dongu math in `arayuz.py` with `breathe_level`/`cycle_colors`; run whole suite** — `QT_QPA_PLATFORM=offscreen python -m pytest -q` → all PASS
- [ ] **Step 5: Commit** — `git commit -am "isik_motoru: ortak isik hesaplari ve ekran analizi"`

### Task 2: Screen capture with fallback

**Files:**
- Create: `ekran_yakalama.py`
- Test: `tests/test_ekran_yakalama.py`

**Interfaces:**
- Produces: `class Capturer(width: int = 64, height: int = 36)` with `grab() -> numpy.ndarray | None` (H×W×3 uint8 RGB, already downscaled; `None` when no new frame or capture failed), `backend: str` ("dxcam" | "mss" | "yok"), `close()`. Internals: `_open_dxcam()`, `_open_mss()` — each returns an object with `.grab()` returning a full-res RGB array or None; tests replace them.
- Downscale by block-averaging with numpy reshape (crop to a multiple of the target size first).
- On exception from the backend: close, reopen on the next `grab()` (max once per second); after 3 dxcam failures switch to mss; if both unavailable `backend == "yok"` and `grab()` returns None.

- [ ] **Step 1: Failing tests** (fakes via monkeypatch of `_open_dxcam` / `_open_mss`):

```python
def test_kucultur(monkeypatch):            # 1080x1920 frame -> (36,64,3), mean colour preserved
def test_dxcam_yoksa_mss(monkeypatch):     # _open_dxcam raises ImportError -> backend == "mss"
def test_ikisi_de_yoksa_none(monkeypatch): # both raise -> grab() is None, backend == "yok"
def test_hata_sonrasi_yeniden_acar(monkeypatch):  # backend.grab raises once -> next grab (after 1 s) works
def test_cozunurluk_degisirse(monkeypatch):       # frame size changes 1080p -> 1440p -> still (36,64,3)
```
- [ ] **Step 2:** `python -m pytest tests/test_ekran_yakalama.py -q` → FAIL
- [ ] **Step 3: Implement** (`dxcam.create(output_color="RGB")`, `.grab()`; mss: `mss.mss().grab(monitors[1])` → numpy BGRA → RGB).
- [ ] **Step 4:** tests PASS
- [ ] **Step 5: Build deps** — `.github/workflows/derle.yml` pip line add `numpy dxcam mss comtypes`; `derle.py` add `--hidden-import isik_motoru --hidden-import ekran_yakalama --collect-submodules dxcam --collect-submodules comtypes`; `UCUNCU_TARAF.md` rows for numpy (BSD-3), dxcam (MIT), mss (MIT), comtypes (MIT).
- [ ] **Step 6: Commit** — `"ekran_yakalama: DXGI yakalama, mss yedegi"`

### Task 3: Live writes pause vendor bridges

**Files:**
- Modify: `rgb_tema_merkezi.pyw` (`apply_all`)
- Test: `tests/test_razer.py`

**Interfaces:**
- Produces: `apply_all(client, settings, prepare=False, out_fn=None, scale=None, log=True, live=False)`. With `live=True`: for every active vendor, call `BRIDGES[key].pause(True)` once and do not call `set_color`; OpenRGB writes as usual. With `live=False`: unchanged 1.8.2 behaviour (bridge `set_color` + OpenRGB).

- [ ] **Step 1: Failing test** `test_canli_modda_kopru_durur`: FakeBridge gains `paused` list; `apply_all(Cl, s, live=True)` → `rz.sent == []`, `rz.paused == [True]`, `razer.got` non-empty; then `apply_all(Cl, s)` → `len(rz.sent) == 1`.
- [ ] **Step 2:** run → FAIL (unexpected keyword `live`)
- [ ] **Step 3:** implement
- [ ] **Step 4:** full suite PASS
- [ ] **Step 5: Commit** — `"canli modda uretici kopruleri duraklatilir"`

### Task 4: Screen mode in the window's LightEngine

**Files:**
- Modify: `arayuz.py` (`LightEngine._run`)
- Test: `tests/test_arayuz.py`

**Interfaces:**
- Consumes: `isik_motoru.analyze_screen`, `Smoother`, `device_role`; `ekran_yakalama.Capturer`; `apply_all(..., live=True)`.
- Produces: LightEngine mode `"ekran"`: 30 fps loop; `Capturer` created lazily when entering the mode and closed when leaving; per frame `out_fn(name, cal)` = `m.calibrate(role_colour, cal)` using `device_role(name, dev_type, settings["cihaz_yerlesimi"])`; `state["preview"]` = hex of "genel"; `state["ekran_backend"]` = capturer backend; device types read from `dev.type.name` when present. Nefes/Dongu also call `apply_all(..., live=True)`; Sabit calls with `live=False`.

- [ ] **Step 1: Failing tests** in `tests/test_arayuz.py` (fake `Capturer` returning a red 36×64 frame via monkeypatch of `ekran_yakalama.Capturer`):
  - `test_ekran_modu_isiklara_ekran_rengini_yollar`: `w.set_mode("ekran")`, pump 600 ms → recorded `out_fn("Razer Blackwidow V4 X", cal)` red channel > green and blue; `w.engine.get("ekran_backend") == "sahte"`.
  - `test_ekran_modundan_cikinca_yakalama_kapanir`: after `w.set_mode("sabit")`, fake capturer `.closed is True`.
- [ ] **Step 2:** run → FAIL
- [ ] **Step 3:** implement
- [ ] **Step 4:** full suite PASS
- [ ] **Step 5: Commit** — `"pencere: ekran senkronu modu"`

### Task 5: Live modes run in the background helper

**Files:**
- Modify: `rgb_tema_merkezi.pyw` (new `live_loop()`, started from `run_resident`)
- Test: `tests/test_canli_arka_plan.py`

**Interfaces:**
- Produces: `live_loop(stop: threading.Event, fps: int = 30, connect_fn=connect, capturer_cls=None)` — while not stopped: if `gui_running()` or `load_settings()["efekt"] == "sabit"` → sleep 1 s (close capturer if open); else connect (reuse client), compute frame for nefes/dongu/ekran with `isik_motoru`, call `apply_all(client, settings, out_fn=..., scale=..., log=False, live=True)`. Settings re-read at most once per second. `run_resident` starts it in a daemon thread.

- [ ] **Step 1: Failing tests:**
  - `test_pencere_kapaliyken_ekran_modu_calisir`: settings efekt="ekran", gui_running→False, fake client + fake capturer (blue frame); run loop in a thread 0.5 s → fake devices received blue-dominant colours.
  - `test_pencere_acikken_arka_plan_yazmaz`: gui_running→True → fake devices received nothing and capturer never created.
  - `test_sabitte_hafif_kalir`: efekt="sabit" → capturer never created.
- [ ] **Step 2:** run → FAIL
- [ ] **Step 3:** implement
- [ ] **Step 4:** full suite PASS
- [ ] **Step 5: Commit** — `"arka plan: canli modlar pencere kapaliyken de calisir"`

### Task 6: "Canlı ışıklar" page

**Files:**
- Modify: `arayuz.py` (`build_effects` → page title "Canlı ışıklar", nav label "Canlı ışıklar"; new strings in `EN_EXTRA`; `refresh_all` effect names)
- Test: `tests/test_arayuz.py`

**Interfaces:**
- Consumes: LightEngine modes from Task 4; `isik_motoru.ROLES`, `device_role`.
- UI (Fluent, existing card style):
  - Mode selector: `SegmentedWidget` items Sabit · Nefes · Renk döngüsü · Ekran senkronu (key "ekran").
  - Live preview: three `GlowPreview` swatches labelled "Kasa ve ekran kartı", "Klavye", "Fare" fed from `engine.get("preview_roller")` (dict role→hex) — LightEngine fills it in every mode.
  - "Ekran senkronu" group (visible only in ekran mode): sliders "Canlılık" (`ekran_canlilik`) and "Yumuşaklık" (`ekran_yumusaklik`); expander "Cihaz yerleşimi" with one `ComboBox` per device (Ekranın tamamı / Alt kenar / Sağ alt) writing `cihaz_yerlesimi`; status caption from `engine.get("ekran_backend")`: "yok" → "Ekran yakalanamıyor; ışıklar tema renginde kalıyor."
  - Page subtitle: "Işıklar ekranla, efektle ya da temayla yaşasın. Pencere kapalıyken de çalışır."
- [ ] **Step 1: Failing tests:** `test_canli_sayfa_ekran_secenekleri` — switching to "ekran" shows the Ekran group, yerleşim combobox count == number of devices, changing a combobox writes `settings["cihaz_yerlesimi"][name]`; `test_ceviri_tam` — every new Turkish string has an `EN_EXTRA` entry (reuse the existing placeholder test).
- [ ] **Step 2:** run → FAIL
- [ ] **Step 3:** implement
- [ ] **Step 4:** suite PASS; offscreen screenshot of the page at 1100×820 checked by eye (no truncated text)
- [ ] **Step 5: Commit** — `"Canli isiklar sayfasi"`

### Task 7: Performance gate, version, docs

**Files:**
- Create: `tests/test_performans.py`
- Modify: `rgb_tema_merkezi.pyw` (`VERSION = "2.0.0"`), `README.md`, `README.en.md`

- [ ] **Step 1: Test** `test_ekran_karesi_hizli`: 300 iterations of `analyze_screen` on random 36×64 frames + `Smoother.step` + `calibrate` for 4 devices; average < 4 ms per frame.
- [ ] **Step 2:** run → PASS (if FAIL, optimise `analyze_screen` until it passes)
- [ ] **Step 3:** README feature line "Ekran senkronu: ışıklar ekrandaki renkleri taşır (film, oyun, masaüstü)"; English equivalent.
- [ ] **Step 4:** full suite + pyflakes clean; commit `"2.0.0: ekran senkronu ve Canli isiklar sayfasi"`; push `deneme`.

### Task 8: Real-hardware verification and release

- [ ] **Step 1:** CI green on `deneme`, pre-release built.
- [ ] **Step 2:** Install silently on Yusuf's PC (same script method as 1.9.0); confirm Ayarlar shows 2.0.0.
- [ ] **Step 3:** Set Ekran senkronu; open a colourful full-screen video; Yusuf confirms case, keyboard and mouse follow the screen; Task Manager CPU for "RGB Tema Merkezi" ≤ 2 % at 30 fps (read by screenshot).
- [ ] **Step 4:** Close the window; confirm lights keep following the screen (background helper).
- [ ] **Step 4b:** In Ekran mode: reboot, and separately sleep/wake; lights resume following the screen with no blink to the theme colour; `rgb_tema_hata.log` shows "ekran yakalama basladi...: dxcam" (not mss).
- [ ] **Step 4c:** In Ekran mode with G HUB and Synapse running, watch the G203 and BlackWidow for flicker for a few minutes (window open and closed).
- [ ] **Step 5:** Switch back to Sabit; theme colour returns, Synapse bridge resumes; reboot; lights correct after one minute.
- [ ] **Step 6:** Merge `deneme` → `main`; CI publishes 2.0.0; Yusuf's PC auto-updates? — no (already on 2.0.0); confirm the 1.9.0 → 2.0.0 auto-update path in CI's update test instead.
