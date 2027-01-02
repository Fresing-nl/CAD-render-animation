"""Runs the PC check inside a background Blender and writes the report.

Started by ``launcher.py`` (Tools-folder shortcuts, Help > Fresing Render PC check…). The report is
written after every line (a crash still leaves one), and opened in the web browser at the end.

Where things go:
  report      <Desktop>\\Fresing Render PC check.html (the Desktop the shortcut passes; OneDrive-safe)
  history     <Blender settings>\\config\\fresing_pccheck\\history.json + pictures\\ (last runs' numbers
              and small pictures, to compare with; survives updates)
  work files  a temporary folder, removed at the end

Environment: FRESING_SELFTEST_NO_GPU=1 (test servers without a graphics card: graphics-card lines are
"skipped: no graphics card"; a PC with only built-in graphics skips them by itself, task 0659a), FRESING_PCCHECK_NO_OPEN=1 (do not open the report), FRESING_PCCHECK_DIR
(another history folder), FRESING_PCCHECK_ONLY (comma-separated line ids: run only those; tests).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback

from . import core
from .core import FAILED, OK, SKIPPED, Skipped

REPORT_NAME = "Fresing Render PC check.html"
TOUR_REPORT_NAME = "Fresing Render test tour.html"
NO_GPU_ENV = "FRESING_SELFTEST_NO_GPU"
NO_OPEN_ENV = "FRESING_PCCHECK_NO_OPEN"
DIR_ENV = "FRESING_PCCHECK_DIR"
ONLY_ENV = "FRESING_PCCHECK_ONLY"
NO_GPU_TEXT = "no graphics card"
CANCEL_FILE = "cancel.flag"
BUILT_IN_TEXT = ("built-in graphics only – Cycles renders on the processor here (a supported graphics card: NVIDIA, "
                 "AMD Radeon RX 5000 or newer, Intel Arc)")
BUILT_IN_PC = "the processor (built-in graphics only: no graphics card Cycles can use on this PC – renders are slower)"
NO_DEVICE_TEXT = "no supported graphics card found: renders use the processor (slow)"
DRIVER_HINTS = {                       # task 0659a: the hint for the maker of the card Cycles did not find
    "NVIDIA": "Update the NVIDIA driver (535 or newer)",
    "AMD": "Update the AMD driver (AMD Software: Adrenalin Edition 24.9.1 or newer)",
    "Intel": "Update the Intel Arc graphics driver",
}
UNKNOWN_HINT = DRIVER_HINTS["NVIDIA"]   # nothing known about the PC's graphics (Linux, no adapter list): as before 0659a

DEVICE, BUILT_IN_ONLY, CARD_NOT_FOUND, NONE_EXPECTED, UNKNOWN = (
    "device", "built_in_only", "card_not_found", "none_expected", "unknown")


def no_gpu_expected() -> bool:
    return os.environ.get(NO_GPU_ENV, "") == "1"


class GpuState:
    """What the PC check and the self-test make of this PC's graphics (task 0659a): ``state`` is DEVICE (Cycles has a
    graphics device: the GPU lines run), NONE_EXPECTED (``FRESING_SELFTEST_NO_GPU=1``, GitHub's machines: "skipped: no
    graphics card"), BUILT_IN_ONLY (only the processor's built-in graphics, which Cycles cannot use: skipped, not an
    error), CARD_NOT_FOUND (a graphics card is there but Cycles finds no device: FAILED with that maker's driver hint)
    or UNKNOWN (no adapter list – Linux, DXGI failed – and no device: FAILED as before 0659a)."""

    def __init__(self, state: str, card: str = "", maker: str = ""):
        self.state, self.card, self.maker = state, card, maker

    def __repr__(self) -> str:
        return f"GpuState({self.state!r}, {self.card!r}, {self.maker!r})"

    @property
    def skipped(self) -> str:
        """The skip reason ("skipped: …"), or "" when the GPU lines run or fail."""
        if self.state == NONE_EXPECTED:
            return f"skipped: {NO_GPU_TEXT}"
        if self.state == BUILT_IN_ONLY:
            return f"skipped: {BUILT_IN_TEXT}"
        return ""

    @property
    def hint(self) -> str:
        return DRIVER_HINTS.get(self.maker, UNKNOWN_HINT) if self.state == CARD_NOT_FOUND else UNKNOWN_HINT

    def problem(self, again: str = "the PC check") -> str:
        """The FAILED text (CARD_NOT_FOUND / UNKNOWN)."""
        if self.state == CARD_NOT_FOUND:
            return (f"{NO_DEVICE_TEXT}: Cycles finds no device on {self.card}. {self.hint}, then run {again} again")
        return f"{NO_DEVICE_TEXT}. {self.hint}, then run {again} again"


def decide_gpu(has_device: bool, adapters=(), none_expected: bool = False) -> GpuState:
    """The one decision (task 0659a), plain Python: ``has_device`` = Cycles found a graphics device, ``adapters`` =
    Windows' adapter list (``core.gpu_choice.Adapter``; [] elsewhere). Built-in graphics only = no adapter of kind CARD,
    no Cycles device, and every real adapter known as built-in (an unknown one keeps the old FAILED text)."""
    from ..core import gpu_choice as gc
    if has_device:
        return GpuState(DEVICE)
    if none_expected:
        return GpuState(NONE_EXPECTED)
    cards = gc.cards(adapters) + [a for a in gc.built_in(adapters) if cycles_built_in(a.name)]
    if cards:
        return GpuState(CARD_NOT_FOUND, gc.short(cards[0].name), gc.vendor(cards[0].name, cards[0].vendor_id))
    real = gc.hardware(adapters)
    if real and all(a.kind == gc.BUILT_IN for a in real):
        return GpuState(BUILT_IN_ONLY, gc.short(real[0].name), gc.vendor(real[0].name, real[0].vendor_id))
    return GpuState(UNKNOWN)


_CYCLES_BUILT_IN = re.compile(r"\bintel\b.*\barc\b.*graphics|\bradeon (6[0-9]0|7[0-9]0|8[0-9]0)m\b")


def cycles_built_in(name: str) -> bool:
    """A built-in chip Blender 5.2's Cycles can render on (Intel Core Ultra's "Arc Graphics" by oneAPI; AMD Radeon
    660M–890M, RDNA2 and newer, by HIP): when Cycles does not find it, that is a driver to update, not "built-in
    graphics only". The plain "AMD Radeon Graphics" name stays built-in only (older Vega chips carry it too)."""
    from ..core import gpu_choice as gc
    return bool(_CYCLES_BUILT_IN.search(gc.norm(name)))


def gpu_state(device: str, strict: bool = False) -> GpuState:
    """``decide_gpu`` for this PC: ``device`` is ``render.setup_gpu()``'s text ("GPU (…): …" or "CPU"). Any other text
    ("CPU (Cycles add-on not loaded)") is a fault of its own: never "built-in graphics only", never a driver hint
    (UNKNOWN); with ``FRESING_SELFTEST_NO_GPU=1`` the PC check skips it as before, the self-test (``strict``) does not."""
    if not device.startswith("GPU") and device != "CPU" and (strict or not no_gpu_expected()):
        return GpuState(UNKNOWN)
    has = device.startswith("GPU")
    found = []
    if not has:
        try:
            from ..blender import gpu_choice
            found = gpu_choice.adapters()
        except Exception:  # noqa: BLE001 - no list: today's behaviour
            found = []
    return decide_gpu(has, found, no_gpu_expected())


def history_dir() -> str:
    if os.environ.get(DIR_ENV):
        return os.environ[DIR_ENV]
    import bpy
    return bpy.utils.user_resource("CONFIG", path="fresing_pccheck")


def cancel_path() -> str:
    return os.path.join(history_dir(), CANCEL_FILE)


def cancel_requested() -> bool:
    return os.path.isfile(cancel_path())


def check_cancel() -> None:
    """Called between steps of long lines: stops the check when the owner asked for it."""
    if cancel_requested():
        raise core.Cancelled("cancelled")


def desktop_dir(given: str = "") -> str:
    """The Desktop: the one the shortcut passes, else Windows' own (OneDrive may have moved it)."""
    if given and os.path.isdir(given):
        return given
    if sys.platform == "win32":
        path = _known_folder("B4BFCC3A-DB2C-424C-B029-7FE99A87C641")      # FOLDERID_Desktop
        if path:
            return path
    for cand in (os.path.join(os.path.expanduser("~"), "Desktop"),
                 os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"), os.path.expanduser("~")):
        if os.path.isdir(cand):
            return cand
    return os.getcwd()


def _known_folder(guid_text: str) -> str:
    try:
        import ctypes
        import uuid
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                        ("Data4", ctypes.c_ubyte * 8)]

        u = uuid.UUID(guid_text)
        guid = GUID(u.fields[0], u.fields[1], u.fields[2], (ctypes.c_ubyte * 8)(*u.bytes[8:]))
        path = ctypes.c_wchar_p()
        shell32 = ctypes.WinDLL("shell32")
        shell32.SHGetKnownFolderPath.argtypes = [ctypes.POINTER(GUID), wintypes.DWORD, wintypes.HANDLE,
                                                 ctypes.POINTER(ctypes.c_wchar_p)]
        shell32.SHGetKnownFolderPath.restype = ctypes.c_long
        if shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(path)) == 0 and path.value:
            result = path.value
            ctypes.windll.ole32.CoTaskMemFree(path)
            if os.path.isdir(result):
                return result
    except Exception:  # noqa: BLE001 - fall back to the usual places
        pass
    return ""


# ---------------------------------------------------------------------------
# this PC
# ---------------------------------------------------------------------------

def _run_quiet(cmd: list, timeout: float = 10) -> str:
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=flags)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def cpu_name() -> str:
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return " ".join(str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).split())
        except OSError:
            pass
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for ln in fh:
                if ln.lower().startswith("model name"):
                    return " ".join(ln.split(":", 1)[1].split())
    except OSError:
        pass
    return platform.processor() or "unknown processor"


def ram_gb() -> int | str:
    if sys.platform == "win32":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return round(m.ullTotalPhys / 2 ** 30)
        except Exception:  # noqa: BLE001
            pass
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("MemTotal:"):
                    return round(int(ln.split()[1]) / 2 ** 20)
    except OSError:
        pass
    return "?"


def gpu_driver() -> str:
    exe = shutil.which("nvidia-smi")
    if not exe and sys.platform == "win32":
        cand = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe")
        exe = cand if os.path.isfile(cand) else ""
    if exe:
        out = _run_quiet([exe, "--query-gpu=driver_version", "--format=csv,noheader"])
        if out:
            return out.splitlines()[0].strip()
    return "unknown"


def window_gpu() -> str:
    """Task 0296: the GPU that drew the app's window at its last start (this run is in the background)."""
    try:
        from ..blender import gpu_choice
        w = gpu_choice.load().get("window") or {}
    except Exception:  # noqa: BLE001
        return ""
    if not w.get("drawn"):
        return ""
    words = {"card": "graphics card", "built-in": "built-in graphics", "software": "no GPU"}.get(w.get("kind", ""), "")
    return w["drawn"] + (f" ({words})" if words else "")


def pc_info(gpu: str) -> dict:
    return {"cpu": cpu_name(), "cores": os.cpu_count() or "?", "ram_gb": ram_gb(), "gpu": gpu,
            "driver": gpu_driver() if gpu.startswith("GPU") else "-", "draws": window_gpu(),
            "os": f"{platform.system()} {platform.release()} ({platform.version()})"}


# ---------------------------------------------------------------------------
# pictures (Blender reads and writes the PNGs: Blender's Python has no Pillow)
# ---------------------------------------------------------------------------

def read_pixels(path: str):
    """Screen values 0..1, rows top to bottom, RGB."""
    import bpy
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = img.size
        if w == 0 or h == 0:
            raise RuntimeError("the picture file is empty or damaged")
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        linear = img.is_float or img.depth > 32       # 16-bit PNGs load as linear values (CLAUDE.md section 8)
    finally:
        bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)[::-1, :, :3]
    if linear:
        px = np.where(px <= 0.0031308, px * 12.92, 1.055 * np.power(np.clip(px, 0, None), 1 / 2.4) - 0.055)
    return np.clip(px, 0.0, 1.0)


def write_png(path: str, px) -> bytes:
    import bpy
    import numpy as np
    h, w = px.shape[:2]
    img = bpy.data.images.new("fr_pccheck_thumb", w, h, alpha=False)
    try:
        rgba = np.ones((h, w, 4), np.float32)
        rgba[..., :3] = px[::-1]
        img.pixels.foreach_set(rgba.ravel())
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
    finally:
        bpy.data.images.remove(img)
    with open(path, "rb") as fh:
        return fh.read()


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------

class Context:
    """What a line gets: helpers for fresh projects, numbers, pictures and the graphics card."""

    def __init__(self, work: str, hist: str, run: core.Run, model: str = "", gpu: str = ""):
        self.work = work
        self.hist = hist
        self.run = run
        self.model = model
        self.gpu = gpu
        self.has_gpu = gpu.startswith("GPU")
        self.gpu_state = gpu_state(gpu)
        self.result: core.Result | None = None
        self.secrets: set = set()
        self.loaded = ("", "")                  # (line id, model path) of the project open now
        self.models: dict = {}                  # line id -> (model, quality) it imported

    # --- projects
    def fresh(self, step: str, quality: str = "draft", read_again: bool = False):
        """A new, empty project with ``step`` imported (built-in sorting rules). ``read_again``: read the
        STEP file itself, not the import cache of an earlier import (for the import times); the import
        makes the same cache again."""
        import bpy

        from ..blender import ops_import
        from ..blender import prefs as fr_prefs
        from ..importer import runner as import_runner
        if read_again:                          # (a mesh file's cache key has its options: ImportJob knows it)
            shutil.rmtree(import_runner.ImportJob(step, quality, ops_import.cache_root()).cache_dir,
                          ignore_errors=True)
        bpy.ops.wm.read_homefile(use_empty=True)
        from ..blender import workspaces
        workspaces.use_all(bpy.context.scene)   # the check's own project: every function, never locked (task 0062)
        p = fr_prefs.get()
        saved = p.default_template if p else ""
        if p:
            p.default_template = ""
        try:
            scene = bpy.context.scene
            scene.fresing.out_folder = os.path.join(self.work, "renders")
            if import_runner.is_mesh(step):      # a mesh model (task 0117)
                res = bpy.ops.fresing.import_mesh(filepath=step)
            else:
                res = bpy.ops.fresing.import_step(filepath=step, quality=quality)
            if res != {"FINISHED"}:
                raise RuntimeError(f"the import returned {res}: {scene.fresing.last_message}")
        finally:
            if p:
                p.default_template = saved
        line_id = self.result.id if self.result else ""
        self.loaded = (line_id, step)
        self.models[line_id] = (step, quality)
        return bpy.context.scene

    def scene_of(self, line_id: str):
        """The project an earlier line imported: still open, or imported again."""
        import bpy
        if self.loaded[0] == line_id:
            return bpy.context.scene
        step, quality = self.models.get(line_id, ("", ""))
        if not step:
            raise RuntimeError(f"no project of '{line_id}'")
        current = self.result
        scene = self.fresh(step, quality)
        self.loaded = (line_id, step)
        self.result = current
        return scene

    def ok(self, line_id: str) -> bool:
        return any(r.id == line_id and r.status == OK for r in self.run.results)

    # --- numbers and pictures
    def metric(self, name: str, value, unit: str = "") -> None:
        if isinstance(value, float):
            value = round(value, 3)
        self.result.metrics[name] = (value, unit)

    def add_secrets(self, objs) -> None:
        """Names that must never get into the text block (the owner's part and assembly names)."""
        from ..blender import build
        for o in objs:
            self.secrets.add(o.get(build.PROP_NAME, ""))
            parent = build.parent_assembly(o)
            while parent is not None:
                self.secrets.add(parent.get(build.PROP_NAME, ""))
                parent = build.parent_assembly(parent)

    def picture(self, path: str, key: str, title: str, model_check: bool = True, gpu_optional: bool = False,
                width: int = 0, settings: str = ""):
        """``width``: a larger picture in the report (Heavy); ``settings``: shown under it (size, quality)."""
        if not path or not os.path.isfile(path):
            raise RuntimeError(f"the picture '{title}' was not written")
        px = read_pixels(path)
        self.picture_pixels(px, key, title, model_check, gpu_optional, width, settings)

    def picture_pixels(self, px, key: str, title: str, model_check: bool = True, gpu_optional: bool = False,
                       width: int = 0, settings: str = ""):
        thumb = core.thumbnail(px, width or core.THUMB_WIDTH)
        pic = core.Picture(key, title, problems=core.picture_problems(px, model_check), width=width,
                           settings=settings)
        old_path = os.path.join(self.hist, "pictures", self.run.key, key + ".png")
        old = read_pixels(old_path) if os.path.isfile(old_path) else None
        pic.difference = core.picture_difference(thumb, old)
        pic.flagged = pic.difference is not None and pic.difference > core.PICTURE_DIFF
        pic.thumb_png = write_png(old_path, thumb)
        if pic.problems and gpu_optional and not self.has_gpu and no_gpu_expected():
            pic.problems = []
            pic.title += " (no graphics card here: not judged)"
        self.result.pictures.append(pic)

    # --- graphics card
    def need_gpu(self) -> None:
        """A line that needs Cycles on a graphics device: runs, is skipped (no card expected, or built-in graphics
        only) or fails with the driver hint for the card that is there (task 0659a)."""
        st = self.gpu_state
        if st.state == DEVICE:
            return
        if st.skipped:
            raise Skipped(st.skipped)
        raise RuntimeError(st.problem())

    def gpu_optional(self, exc: BaseException) -> None:
        """EEVEE runs on built-in graphics too; only when it could not start on a PC without a card (a test server, or
        built-in graphics only) the failure is "skipped"."""
        st = self.gpu_state
        if st.state in (NONE_EXPECTED, BUILT_IN_ONLY):
            raise Skipped(f"{st.skipped} (EEVEE could not start here)") from exc


def is_own(ln) -> bool:
    """A line on the owner's own model ("own", or "ownheavy" in Heavy): numbers only in the text block."""
    return any(m.startswith("own") for m in ln.modes)


def _fingerprint(path: str) -> str:
    """A short code for "the same model file" (its size and content), never its name."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()[:10]
    except OSError:
        return "unknown"


def _console(text: str) -> None:
    print(text, flush=True)



def screen_units() -> str:
    """Task 0536b: the label of the user's own screen units (``fresing_units.json``), read without the app's state –
    the check runs in a background Blender, which is always metric (pick 9). "Metric" when there is no file."""
    try:
        from ..core import units_store
        return units_store.read(os.path.join(bpy.utils.user_resource("CONFIG"), units_store.FILE_NAME)).label()
    except Exception:  # noqa: BLE001
        return "Metric"

def run(mode: str = "quick", desktop: str = "", model: str = "", open_report: bool | None = None,
        lines: list | None = None) -> core.Run:
    import bpy

    from .. import __version__
    from ..blender import render
    from . import checks
    mode = mode if mode in core.MODES else "quick"
    if mode == "overlays":
        from . import overlays
        deadline = time.monotonic() + 570
        lines = overlays.lines(checks.LINES)
    if mode in ("tour", "overlays"):
        model = ""                                     # the tour has its own models
    hist = history_dir()
    os.makedirs(hist, exist_ok=True)
    report_path = os.path.join(desktop_dir(desktop), TOUR_REPORT_NAME if mode == "tour" else REPORT_NAME)
    history_path = os.path.join(hist, "history.json")
    history = core.load_history(history_path)
    gpu = render.setup_gpu()
    run = core.Run(__version__, mode, core.now(), blender=bpy.app.version_string, pc=pc_info(gpu),
                   own_model=bool(model), model_tag=_fingerprint(model) if model else "")
    run.screen_units = screen_units()                  # task 0536b: the check itself is always metric
    work = tempfile.mkdtemp(prefix="fresing_pccheck_")
    ctx = Context(work, hist, run, model=model, gpu=gpu)
    if mode == "overlays":
        ctx.overlay_deadline = deadline
    if ctx.gpu_state.state == BUILT_IN_ONLY:          # task 0659a: the report's top says why renders are slow
        run.pc["gpu"] = BUILT_IN_PC
    if model:
        stem = os.path.splitext(os.path.basename(model))[0]
        ctx.secrets.update({os.path.basename(model), stem, os.path.dirname(model)})
    ctx.secrets.update({platform.node(), os.path.basename(os.path.expanduser("~"))})
    try:
        os.remove(cancel_path())            # an old request must not stop this run
    except OSError:
        pass
    from . import heavy, stress
    run.scaled = (mode == "heavy" and heavy.small()) or (mode == "stress" and stress.small())
    if lines is None and mode == "tour":               # the automatic test tour (task 0059)
        from . import tour
        tour.attach()
        lines = tour.lines()
    todo = core.lines_for(lines if lines is not None else checks.LINES, mode, bool(model))
    only = [x.strip() for x in os.environ.get(ONLY_ENV, "").split(",") if x.strip()]
    if only:
        todo = [ln for ln in todo if ln.id in only]
    if model:
        todo = [ln for ln in todo if not is_own(ln)] + [ln for ln in todo if is_own(ln)]
    _console(f"Fresing Render {__version__} PC check ({core.MODE_TITLES[mode]}{' + own model' if model else ''}), "
             f"{len(todo)} steps. The report opens by itself at the end: {report_path}")
    if mode == "stress":                               # task 0315: say before it starts that it takes long
        _console(f"Stress run: this takes long - about {stress.minutes_expected()} minutes on a fast PC, more on a "
                 "small one. It makes a 10,000-part model and times every heavy action. Stop it any time: "
                 "Help > Cancel Fresing Render PC check in the app (or close this window).")
    t_run = time.time()
    running = os.path.join(hist, "running.json")
    try:
        core.write_text(running, json.dumps({"pid": os.getpid(), "mode": mode, "date": run.date}))
    except OSError:
        pass

    lock = threading.RLock()

    def write_report():
        with lock:
            run.seconds = time.time() - t_run
            core.compare(run, history)
            try:
                block = core.text_block(run, ctx.secrets)
                core.write_text(report_path, core.html_report(run, block))
            except Exception as exc:  # noqa: BLE001 - the check goes on; the console shows every line anyway
                _console(f"Could not write the report: {exc}")
                block = ""
            return block

    stop_beat = threading.Event()

    def heartbeat():
        """The report shows the running line's time: write it again every few seconds (Heavy lines last minutes)."""
        while not stop_beat.wait(8.0):
            if run.finished:
                break
            write_report()

    if mode in ("heavy", "stress", "overlays"):
        threading.Thread(target=heartbeat, daemon=True).start()

    for i, ln in enumerate(todo):
        res = core.Result(ln.id, ln.title, ln.since, own=is_own(ln), what=ln.what, expected=ln.expected,
                          started=time.time(), shows=ln.shows, not_shown=ln.not_shown, limit=ln.limit)
        run.results.append(res)
        run.planned = [x.title for x in todo[i + 1:]]
        ctx.result = res
        write_report()
        _console(f"[{i + 1}/{len(todo)}] {ln.title} …")
        t0 = time.time()
        missing = [r for r in ln.requires if not ctx.ok(r)]
        cancelled = False
        try:
            check_cancel()
            if missing:
                raise Skipped("skipped: needs " + ", ".join(
                    next((x.title for x in todo if x.id == r), r) for r in missing) + " to work first")
            # A different Heavy line may have replaced the project (e.g. the crane).
            # Count restoring the prerequisite in the run, never as work by this line.
            if mode == "heavy":
                for project in ln.requires:
                    if project in ("heavy.import", "own.import") and ctx.loaded[0] != project:
                        ctx.scene_of(project)
                        t0 = res.started = time.time()
            note = ln.fn(ctx)
            bad = [f"{p.title}: {'; '.join(p.problems)}" for p in res.pictures if p.problems]
            if bad:
                raise RuntimeError("picture check: " + " | ".join(bad))
            res.status, res.note = OK, (note or "") if not res.own else ""
        except (core.Cancelled, KeyboardInterrupt):
            res.status, res.reason, cancelled = SKIPPED, "cancelled by you", True
        except Skipped as exc:
            res.status, res.reason = SKIPPED, str(exc).removeprefix("skipped: ")
        except Exception as exc:  # noqa: BLE001 - a line that fails is reported, the check goes on
            res.status, res.reason, res.error_type = FAILED, str(exc) or type(exc).__name__, type(exc).__name__
            res.trace = traceback.format_exc()
        res.seconds = time.time() - t0
        mark = {OK: "[ OK ]", FAILED: "[FAIL]", SKIPPED: "[SKIP]"}[res.status]
        extra = f": {res.reason}" if res.reason else (f": {res.note}" if res.note else "")
        _console(f"{mark} {ln.title} ({res.seconds:.1f} s){extra}")
        if res.status == FAILED:
            _console(f"FAIL {ln.id}: {res.reason}")
        if cancelled:
            run.cancelled = True
            _console("Cancelled: the lines done so far are in the report.")
            break
    stop_beat.set()
    run.finished, run.planned = True, []
    block = write_report()
    if mode == "stress":                               # task 0315: the table next to the report
        try:
            table = stress.write_table(run, os.path.dirname(report_path))
            block += "\n\nStress table:\n" + core.stress_text(run)
            _console(f"Stress table: {table}")
        except OSError as exc:
            _console(f"Could not write the stress table: {exc}")
    try:
        core.save_history(history_path, core.add_to_history(history, core.run_record(run)))
        core.write_text(os.path.join(hist, "last_run.txt"), block + "\n")
    except OSError as exc:
        _console(f"Could not save the numbers of this run: {exc}")
    shutil.rmtree(work, ignore_errors=True)
    for leftover in (running, cancel_path()):
        try:
            os.remove(leftover)
        except OSError:
            pass
    c = run.counts()
    _console(block)
    _console(f"RESULT {c[OK] + c[SKIPPED]}/{len(run.results)} "
             f"({c[OK]} OK, {c[FAILED]} failed, {c[SKIPPED]} skipped) in {run.seconds:.0f} s")
    _console(f"Report: {report_path}")
    if open_report is None:
        open_report = os.environ.get(NO_OPEN_ENV, "") != "1"
    if open_report:
        try:
            from ..blender import files
            files.open_path(report_path)
        except Exception as exc:  # noqa: BLE001
            _console(f"Open the report yourself: {report_path} ({exc})")
    return run


def run_from_argv(argv: list | None = None) -> core.Run:
    """Entry point of the launcher: arguments after Blender's "--"."""
    argv = sys.argv if argv is None else argv
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    if extra and extra[0].strip().lower() == "tourbuild":       # Help > Make test tour project (task 0059)
        from ..blender import tour
        only = next((x.split("=", 1)[1] for x in extra[2:] if x.startswith("only=")), "")   # task 0199
        code = tour.build_main(extra[1] if len(extra) > 1 else "", tuple(k for k in only.split(",") if k))
        if code:
            raise SystemExit(code)
        return None
    if extra and extra[0].strip().lower() == "demobuild":       # Help > Make demo project (task 0077)
        from ..blender import demo
        rest = extra[2:]
        kit = rest[rest.index("--kit") + 1] if "--kit" in rest[:-1] else ""        # task 0228: a demo kit's demo
        code = demo.build_main(extra[1] if len(extra) > 1 else "", small="small" in rest, kit=kit)
        if code:
            raise SystemExit(code)
        return None
    args = core.parse_args(extra)
    return run(args["mode"], args["desktop"], args["model"])
