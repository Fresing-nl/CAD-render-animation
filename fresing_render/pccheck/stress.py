"""PC check "Stress" (task 0315): a made-up ~10,000-part model and every heavy action timed.

The model (``stress_scene.py``: an invented offshore substation topside, about 11,000 placed / 2,000 unique parts,
44 % bolts, nuts and washers, B-spline cables, lofts and fillets) is *made at run time* in a temporary folder and
deleted at the end; nothing of it is in the repository. Each line measures one heavy action – import at Draft and
Normal, the side panel's lists and search, selecting and hovering, the Solid view and the first Live-preview picture,
the joints and Build, a joint drag, the clash check, save and open, a backup, Undo, a model update with about 1 % of
the parts changed, a 4K render and the web 3D export – with its time, the peak memory while it ran and a mark against
a limit (``limit=``: about twice the owner's first Stress run, 25 Nov 2026, 0.2.257 – Ryzen 9 9900X, 24 cores,
RTX 3090; task 0325. Lines he gave no number for keep their limit from the 4-core web machine of task 0315, where
most lines are "slow" against these limits). The run is compared with the previous Stress
run on the same PC (15 % slower = flagged: ``core.SLOWER_BY_MODE``) and written as a table next to the report
(``core.stress_csv``).

``FRESING_PCCHECK_STRESS_SMALL=1`` makes the small model (a few hundred parts, seconds): tests and a quick look.
``FRESING_PCCHECK_STRESS_MODEL=ship-100k`` (or ``ship-25k``; task 0659c) runs the same lines on study 0465's invented
work vessel (``stress_ship.py``: ~99,000 / ~24,000 placed parts) instead: the ship is made once and kept by the makers'
hash (``kept_ship``), the run's key says which model (never compared with the stress model's runs), each line gets the
ship's expected time and limit (``ship_numbers``), and a PC with too little free memory stops at the first line with
one plain sentence. With ``FRESING_PCCHECK_STRESS_SMALL=1`` too it is the "tiny" ship (tests).
Without a graphics card (GitHub) the Solid view is skipped when it cannot start and the render is small, on the
processor.
"""

from __future__ import annotations

import functools
import json
import math
import os
import subprocess
import sys
import threading
import time

from .checks import _check, _update, line
from .heavy import peak_memory_mb

S = "stress"
SMALL_ENV = "FRESING_PCCHECK_STRESS_SMALL"
TABLE_NAME = "Fresing Render stress table.csv"
SINCE = "0.2.234"


def small() -> bool:
    return os.environ.get(SMALL_ENV, "") == "1"


# ---------------------------------------------------------------------------
# which model (task 0659c): the stress model, or study 0465's invented work vessel at 25k / 100k parts
# ---------------------------------------------------------------------------

MODEL_ENV = "FRESING_PCCHECK_STRESS_MODEL"
MODELS = ("stress", "ship-25k", "ship-100k")
SHIP_SIZES = {"ship-25k": "25k", "ship-100k": "100k"}
SHIP_SMALL = "tiny"                  # the ship with FRESING_PCCHECK_STRESS_SMALL=1: ~2,900 parts, seconds (tests)
SHIP_CACHE = "pccheck_models"        # folder in the app's import cache folder: the made ships, kept between runs

# Memory a ship run needs free before it starts (MB). Study 0465 (web machine, 16 GB): the 100k ship's run stopped at
# the model update – Blender 11.9 GB + the reader's helpers did not fit in 16 GB; the update alone peaked at 11.1 GB,
# the EEVEE still 13.6 GB; the 25k ship peaked at 7.3 GB (update + helpers). Need = that peak + about a quarter.
SHIP_MEMORY_MB = {"100k": 20000, "25k": 9000}

# Each line on the ship: (expected s, limit s) per size. "Measured" = study 0465's run on the 4-core web machine (no
# graphics card, app 0.2.300): limit 1.5 x that, expected 0.8 x (a 6-core / 32 GB PC – not measured there yet).
# Lines 0465 did not run (newer than it) are the stress model's numbers scaled by the part count (SHIP_SCALE) – an
# estimate. The graphics-card lines (solid, live, orbit, render) scale less: 0465 expected a 4K render of the 100k ship
# at ~1.5–2 x the stress model's on a card. A ship line is never held to a tighter limit than the stress model's.
SHIP_MEASURED = {                    # line: (25k s, 100k s) – 0465's whole line on the web machine
    "stress.model": (31.0, 81.1), "stress.import_draft": (57.8, 264.1), "stress.import_normal": (89.3, 388.9),
    "stress.lists": (32.3, 180.2), "stress.select": (2.1, 9.2), "stress.build": (27.3, 103.6),
    "stress.drag": (5.5, 19.3), "stress.clash": (234.5, 516.4), "stress.save": (5.3, 17.1),
    "stress.backup": (0.4, 1.4), "stress.undo": (2.2, 9.6), "stress.web3d": (33.0, 71.1),
    "stress.update": (218.3, 2086.8),
}
SHIP_SCALE = {"25k": 2.5, "100k": 9.0}          # parts: 23,840 / 98,933 against the stress model's 11,228
SHIP_SCALE_GPU = {"25k": 1.3, "100k": 2.0}
GPU_LINES = ("stress.solid", "stress.live", "stress.orbit", "stress.render")
EXPECTED_ON = "expected on a 6-core / 32 GB PC from study 0465's numbers, not measured there yet"


def model_name() -> str:
    """The model chosen with FRESING_PCCHECK_STRESS_MODEL ("stress" when it is not set); not checked here."""
    return os.environ.get(MODEL_ENV, "").strip().lower() or "stress"


def ship_size() -> str:
    """The ship's size for the generator ("25k", "100k"; "tiny" in the small form), "" for the stress model."""
    size = SHIP_SIZES.get(model_name(), "")
    return SHIP_SMALL if size and small() else size


def model_key() -> str:
    """The term of the run's key (``core.Run.key``): "" for the stress model, else the model's name – a ship run is
    never compared with the stress model's runs (in the small form "ship-100k-small")."""
    name = model_name()
    if name == "stress":
        return ""
    return name + ("-small" if small() else "")


def check_model_name() -> None:
    if model_name() not in MODELS:
        raise RuntimeError(f"{MODEL_ENV}={os.environ.get(MODEL_ENV, '')!r} is not a Stress model – use one of: "
                           + ", ".join(MODELS))


def ship_numbers(line_id: str, size: str, expected: float, limit: float) -> tuple:
    """(expected s, limit s) of a Stress line on the ship of ``size`` ("25k" / "100k"); the stress model's own numbers
    for any other size (the small form keeps them)."""
    if size not in SHIP_SCALE:
        return expected, limit
    k = 0 if size == "25k" else 1
    if line_id in SHIP_MEASURED:
        secs = SHIP_MEASURED[line_id][k]
        return max(expected, round(secs * 0.8)), max(limit, round(secs * 1.5))
    f = (SHIP_SCALE_GPU if line_id in GPU_LINES else SHIP_SCALE)[size]
    return round(expected * f), round(limit * f)


def bound(value: float) -> float:
    """A line's own pass mark for the model in use (a time that must stay under ``value`` on the stress model):
    scaled by the part count on a ship (SHIP_SCALE), unchanged on the stress model and in the small form."""
    return value * SHIP_SCALE.get(ship_size(), 1.0)


def available_memory_mb() -> float | None:
    """The memory free for a new program now, in MB (Windows: the physical memory available; Linux: MemAvailable);
    None when it cannot be read."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class STATUS(ctypes.Structure):
            _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(STATUS)]
            kernel32.GlobalMemoryStatusEx.restype = wintypes.BOOL
            st = STATUS()
            st.dwLength = ctypes.sizeof(STATUS)
            if kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return st.ullAvailPhys / 2 ** 20
        except Exception:  # noqa: BLE001
            pass
        return None
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("MemAvailable:"):
                    return int(ln.split()[1]) / 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def memory_problem(size: str, free_mb) -> str:
    """One plain line when ``free_mb`` is below what the ship of ``size`` needs, else ""."""
    need = SHIP_MEMORY_MB.get(size, 0)
    if not need or free_mb is None or free_mb >= need:
        return ""
    return (f"not enough free memory for the {size} ship: {free_mb / 1024:.1f} GB free, it needs about "
            f"{need / 1024:.0f} GB (close other programs, or run it on a PC with more memory) – the run stops here "
            "instead of running out")


def _sources_hash() -> str:
    """A short hash of the ship's makers (stress_ship.py, stress_scene.py, demo_model/geom.py): a changed maker makes
    the kept ship again."""
    import hashlib
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha1()
    for path in (os.path.join(here, "stress_ship.py"), os.path.join(here, "stress_scene.py"),
                 os.path.join(os.path.dirname(here), "demo_model", "geom.py")):
        with open(path, "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def ship_cache_root() -> str:
    from ..blender import ops_import
    return os.path.join(ops_import.cache_root(), SHIP_CACHE)


def ship_folder(root: str, size: str, revision: str) -> str:
    return os.path.join(root, f"ship-{size}-{revision}-{_sources_hash()}")


def kept_ship(root: str, size: str, revision: str = "A", make=None) -> tuple:
    """(STEP path, the maker's numbers, made now?) of the ship of ``size`` and ``revision``, kept in ``root`` by the
    makers' hash: made once (``make(out, size, revision)``, by default ``make_model``), then read from the folder.
    A folder of an older maker for the same size and revision is deleted when a new one is made."""
    folder = ship_folder(root, size, revision)
    step = os.path.join(folder, "ship.step")
    info_path = os.path.join(folder, "ship.info.json")
    if os.path.isfile(step) and os.path.isfile(info_path) and os.path.isfile(os.path.join(folder, "ship.joints.json")):
        try:
            with open(info_path, encoding="utf-8") as fh:
                return step, json.load(fh), False
        except (OSError, ValueError):
            pass
    import shutil
    os.makedirs(root, exist_ok=True)
    prefix = f"ship-{size}-{revision}-"
    for name in os.listdir(root):                     # an older maker's ship, or a half-made one: away
        if name.startswith(prefix) and os.path.join(root, name) != folder:
            shutil.rmtree(os.path.join(root, name), ignore_errors=True)
    tmp = folder + f".partial-{os.getpid()}"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(tmp)
    (make or make_model)(os.path.join(tmp, "ship.step"), revision=revision, size=size)
    os.replace(tmp, folder)                           # whole or not at all: a cancel leaves only a .partial folder
    with open(info_path, encoding="utf-8") as fh:
        return step, json.load(fh), True


def current_memory_mb() -> float:
    """The memory this program (Blender) uses now, in MB: Windows the working set, Linux the resident size."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class COUNTERS(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(COUNTERS), wintypes.DWORD]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            c = COUNTERS()
            c.cb = ctypes.sizeof(COUNTERS)
            if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
                return c.WorkingSetSize / 2 ** 20
        except Exception:  # noqa: BLE001
            pass
        return 0.0
    try:
        with open("/proc/self/status", encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("VmRSS:"):
                    return int(ln.split()[1]) / 1024
    except OSError:
        pass
    return 0.0


def descendants(pairs, root: int) -> list:
    """The pids below ``root`` in a list of (pid, parent pid): children, their children … (no recursion, a cycle from
    a reused pid ends it). Plain data, so it is tested without any process."""
    kids: dict = {}
    for pid, ppid in pairs:
        if pid != ppid:
            kids.setdefault(ppid, []).append(pid)
    out, seen, todo = [], {root}, [root]
    while todo:
        for k in kids.get(todo.pop(), ()):
            if k not in seen:
                seen.add(k)
                out.append(k)
                todo.append(k)
    return out


def _linux_family() -> tuple:
    """(own MB, helper programs' MB, how many) from /proc: the resident size of every process below this one."""
    me = os.getpid()
    page = os.sysconf("SC_PAGE_SIZE") / 2 ** 20
    sizes, pairs = {}, []
    try:
        names = os.listdir("/proc")
    except OSError:
        return 0.0, 0.0, 0
    for name in names:
        if not name.isdigit():
            continue
        try:
            with open(f"/proc/{name}/stat", encoding="utf-8", errors="replace") as fh:
                rest = fh.read().rsplit(")", 1)[1].split()    # the name in () may hold spaces; ppid is the 2nd field
            with open(f"/proc/{name}/statm", encoding="ascii") as fh:
                sizes[int(name)] = int(fh.read().split()[1]) * page
            if rest[0] == "Z":
                continue                                        # ended, waiting to be collected: no memory, no helper
            pairs.append((int(name), int(rest[1])))
        except (OSError, IndexError, ValueError):
            continue                                            # the process ended while we looked
    kids = descendants(pairs, me)
    return sizes.get(me, 0.0), sum(sizes.get(k, 0.0) for k in kids), len(kids)


def _windows_family() -> tuple:
    """(own MB, helper programs' MB, how many) on Windows: the process list (Toolhelp) gives every pid with its
    parent; a child counts only when it started after its parent (a reused pid does not make a stranger a helper);
    each one's working set from GetProcessMemoryInfo. Windows-only code (task 0379)."""
    import ctypes
    from ctypes import wintypes

    class ENTRY(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    class COUNTERS(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ENTRY)]
        k32.Process32FirstW.restype = wintypes.BOOL
        k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ENTRY)]
        k32.Process32NextW.restype = wintypes.BOOL
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        k32.GetProcessTimes.restype = wintypes.BOOL
        k32.GetCurrentProcessId.restype = wintypes.DWORD
        k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.GetExitCodeProcess.restype = wintypes.BOOL
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(COUNTERS), wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        me = int(k32.GetCurrentProcessId())
        snap = k32.CreateToolhelp32Snapshot(0x2, 0)                        # TH32CS_SNAPPROCESS
        if not snap or snap == wintypes.HANDLE(-1).value:
            return 0.0, 0.0, 0
        pairs = []
        try:
            e = ENTRY()
            e.dwSize = ctypes.sizeof(ENTRY)
            ok = k32.Process32FirstW(snap, ctypes.byref(e))
            while ok:
                pairs.append((int(e.th32ProcessID), int(e.th32ParentProcessID)))
                ok = k32.Process32NextW(snap, ctypes.byref(e))
        finally:
            k32.CloseHandle(snap)

        def info(pid):
            """(working set MB, start time) of a process, or None (gone, or not ours to look at)."""
            h = k32.OpenProcess(0x1010, False, pid)                        # QUERY_LIMITED_INFORMATION | VM_READ
            if not h:
                h = k32.OpenProcess(0x1000, False, pid)                    # (the documented rights; else just the first)
            if not h:
                return None
            try:
                code = wintypes.DWORD()
                if k32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value != 259:      # STILL_ACTIVE
                    return None                                            # ended, only a handle somewhere keeps it
                c = COUNTERS()
                c.cb = ctypes.sizeof(COUNTERS)
                a, b, c2, d = (wintypes.FILETIME() for _ in range(4))
                if not psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
                    return None
                started = 0
                if k32.GetProcessTimes(h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c2), ctypes.byref(d)):
                    started = (a.dwHighDateTime << 32) | a.dwLowDateTime
                return c.WorkingSetSize / 2 ** 20, started
            finally:
                k32.CloseHandle(h)

        mine = info(me)
        own = mine[0] if mine else 0.0
        kids = descendants(pairs, me)
        parent_of = dict(pairs)
        started = {me: mine[1] if mine else 0}
        total, count = 0.0, 0
        rejected = set()
        for pid in kids:                                                   # parents come before their children
            if parent_of.get(pid) in rejected:
                rejected.add(pid)                                          # a stranger's tree stays out as a whole
                continue
            got = info(pid)
            if got is None:
                continue
            started[pid] = got[1]
            before = started.get(parent_of.get(pid, 0), 0)
            if before and got[1] and got[1] < before:
                rejected.add(pid)
                continue                                                   # older than its "parent": a reused pid
            total += got[0]
            count += 1
        return own, total, count
    except Exception:  # noqa: BLE001 - a memory reading must never stop a line
        return 0.0, 0.0, 0


def family_memory_mb() -> tuple:
    """(this program's memory, the helper programs' memory below it, how many helpers), MB now: the STEP reader and
    its meshing helpers, the weld and liquid helpers, a background Blender. Task 0379. Each program's own working set /
    resident size, so a page two of them share is counted twice."""
    if sys.platform == "win32":
        return _windows_family()
    if sys.platform.startswith("linux"):
        return _linux_family()
    return current_memory_mb(), 0.0, 0


class MemoryWatch:
    """The highest memory use while a line runs (sampled four times a second in a thread): the program's own peak
    since its start (``peak_memory_mb``) says nothing about one line once an earlier line used more. Since task 0379 it
    also adds up the helper programs below this one (``peak_total``, the peak of the SUM – the two peaks need not fall
    at the same moment – with its two parts, and the most helpers at once)."""

    def __init__(self, every: float = 0.25):
        self.every = every
        own, helpers, count = family_memory_mb()
        self.peak = own or current_memory_mb()
        self.peak_total = own + helpers
        self.at_peak = (own, helpers)
        self.most_helpers = count
        self.helpers_seen = helpers > 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def _sample(self) -> None:
        own, helpers, count = family_memory_mb()
        if own:
            self.peak = max(self.peak, own)
        if own + helpers > self.peak_total:
            self.peak_total = own + helpers
            self.at_peak = (own, helpers)
        self.most_helpers = max(self.most_helpers, count)
        self.helpers_seen = self.helpers_seen or helpers > 0

    def _loop(self):
        while not self._stop.wait(self.every):
            try:
                self._sample()
            except Exception:  # noqa: BLE001 - a reading that fails once must not end the sampling
                pass

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_exc):
        self._stop.set()
        self._thread.join(timeout=2.0)
        self._sample()
        self.peak = max(self.peak, current_memory_mb())
        return False

    def metrics(self) -> list:
        """[(name, value, unit)] for a line: the app's own peak (the table's column, as before) and the family's."""
        out = []
        if self.peak:
            out.append(("peak memory", round(self.peak), "MB"))
        if self.peak_total and self.helpers_seen:
            out.append(("peak memory with helper programs", round(self.peak_total), "MB"))
            out.append(("  at that moment: the app", round(self.at_peak[0]), "MB"))
            out.append(("  at that moment: helper programs", round(self.at_peak[1]), "MB"))
            out.append(("helper programs, most at once", self.most_helpers, ""))
        return out


def stress_line(id: str, title: str, expected: int, limit: float, what: str, shows: str, not_shown: str,
                requires=(), since: str = SINCE):
    """A Stress line: its peak memory is measured while it runs (also when it fails)."""
    def deco(fn):
        @functools.wraps(fn)
        def run(ctx):
            ctx.run.stress_model = model_key()          # task 0659c: the run's key names the model
            size = ship_size()
            if ctx.result is not None and size in SHIP_SCALE:
                ctx.result.expected, ctx.result.limit = ship_numbers(id, size, expected, limit)
            with MemoryWatch() as w:
                try:
                    return fn(ctx)
                finally:
                    if ctx.result is not None:
                        w._sample()
                        for name, value, unit in w.metrics():
                            ctx.metric(name, value, unit)
        return line(id, title, since, (S,), requires=requires, what=what, expected=expected, shows=shows,
                    not_shown=not_shown, limit=limit)(run)
    return deco


def minutes_expected() -> int:
    """About how long the whole Stress run takes on the owner's PC (the lines' ``expected``), for the start text."""
    from . import checks
    size = ship_size()
    secs = sum(ship_numbers(ln.id, size, ln.expected, ln.limit)[0] for ln in checks.LINES if S in ln.modes)
    return max(1, round(secs / 60.0))


# ---------------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------------

def make_model(out: str, revision: str = "A", timeout: float = 3600, size: str = "") -> dict:
    """``stress_scene.py`` as its own program (Blender's Python with the bundled OpenCascade, like the Heavy machine) –
    or, with ``size``, the ship's ``stress_ship.py --size <size>`` (task 0659c); returns its numbers (placed, unique,
    fasteners, faces, seconds …)."""
    from ..importer import runner as import_runner
    env = dict(os.environ)
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(var, None)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stress_ship.py" if size else "stress_scene.py")
    info = os.path.splitext(out)[0] + ".info.json"
    cmd = [import_runner.python_executable(), script, out, "--revision", revision, "--json", info]
    if size:
        cmd += ["--size", size]
    elif small():
        cmd.append("--small")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True,
                            encoding="utf-8", errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    from . import runner
    t0 = time.time()
    try:
        while proc.poll() is None:              # Cancel works while it runs (it takes about a minute)
            if runner.cancel_requested() or time.time() - t0 > timeout:
                proc.kill()
                proc.wait()
                runner.check_cancel()
                raise RuntimeError(f"making the {'ship' if size else 'stress model'} took longer than "
                                   f"{timeout / 60:.0f} minutes")
            time.sleep(0.5)
        text = proc.stdout.read() if proc.stdout else ""
    finally:
        if proc.stdout:
            proc.stdout.close()
    if proc.returncode != 0 or not os.path.isfile(out) or not os.path.isfile(info):
        raise RuntimeError(f"the {'ship' if size else 'stress model'} could not be written: " + text.strip()[-300:])
    with open(info, encoding="utf-8") as fh:
        return json.load(fh)


def _step(ctx) -> str:
    path = getattr(ctx, "stress_step", "")
    if not path or not os.path.isfile(path):
        raise RuntimeError("the stress model was not made")
    return path


def _triangles(scene) -> tuple[int, int]:
    """(triangles of every placed part, of the unique parts) as the app's meshes hold them."""
    import numpy as np

    from ..blender import build
    per_mesh: dict = {}
    placed = 0
    for o in build.iter_parts(scene):
        me = o.data
        n = per_mesh.get(me.name)
        if n is None:
            sizes = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get("loop_total", sizes)
            n = per_mesh[me.name] = int((sizes - 2).sum())
        placed += n
    return placed, sum(per_mesh.values())


def _root(scene):
    from ..blender import build
    roots = build.model_roots(scene)
    _check(bool(roots), "no model in the project")
    return roots[0]


# ---------------------------------------------------------------------------
# lines
# ---------------------------------------------------------------------------

@stress_line("stress.model", "Stress model is made", 45, 120,
             what="An invented offshore substation topside of about 11,000 placed parts (2,000 unique, 44 % bolts, "
                  "nuts and washers, B-spline cables, lofts and fillets) is written as a STEP file in a temporary folder",
             shows="That OpenCascade can write a very big assembly here, and how big such a file gets",
             not_shown="Anything about your own models: it is made up and deleted afterwards")
def stress_model(ctx):
    check_model_name()
    size = ship_size()
    t0 = time.time()
    if size:                                          # task 0659c: the ship, made once and kept
        problem = memory_problem(size, available_memory_mb())
        if problem:
            raise RuntimeError(problem)
        out, info, made = kept_ship(ship_cache_root(), size)
        ctx.metric("made now (else kept from an earlier run)", 1 if made else 0, "")
    else:
        out = os.path.join(ctx.work, "stress_topside.step")
        info = make_model(out)
    ctx.stress_step = out
    ctx.stress_info = info
    ctx.metric("make", time.time() - t0, "s")
    ctx.metric("file", round(os.path.getsize(out) / 1e6, 1), "MB")
    ctx.metric("parts placed", info["placed"], "")
    ctx.metric("unique parts", info["unique"], "")
    ctx.metric("fasteners", round(100 * info["fastener_share"]), "%")
    ctx.metric("faces (unique)", info["faces_unique"], "")
    head = f"{model_name()}: " if size else ""
    tail = f"; times {EXPECTED_ON}" if size in SHIP_SCALE else ""
    return f"{head}{info['placed']} parts, {info['unique']} unique, {os.path.getsize(out) / 1e6:.0f} MB{tail}"


def _import(ctx, quality: str):
    from ..blender import build
    step = _step(ctx)
    t0 = time.time()
    scene = ctx.fresh(step, quality=quality, read_again=True)
    secs = time.time() - t0
    parts = list(build.iter_parts(scene))
    info = getattr(ctx, "stress_info", {})
    want = info.get("placed", 0)
    _check(len(parts) >= want * 0.99, f"only {len(parts)} of {want} parts came in")
    placed, unique = _triangles(scene)
    ctx.metric("import", secs, "s")
    ctx.metric("parts", len(parts), "")
    ctx.metric("triangles", round(placed / 1e6, 2), "M")
    ctx.metric("triangles (unique)", round(unique / 1e6, 2), "M")
    return scene, parts, placed


@stress_line("stress.import_draft", "Stress model: import at Draft", 50, 100, requires=("stress.model",),
             what="Reads the stress model's STEP file at Draft detail on all cores, builds the objects and sorts them",
             shows="How long a very big model takes to come in at the lightest detail, and the memory it needs",
             not_shown="Graphics-card memory (not readable here); a page two programs share counts twice")
def stress_import_draft(ctx):
    _scene, parts, placed = _import(ctx, "draft")
    return f"{len(parts)} parts, {placed / 1e6:.1f} M triangles"


@stress_line("stress.import_normal", "Stress model: import at Normal, then from the cache", 70, 150,
             requires=("stress.model",),
             what="Reads the stress model at Normal detail (the default), then opens it once more from the import cache",
             shows="Import time at the detail you use every day; build + sort time on its own (from the cache)",
             not_shown="Fine detail (about 3 times the triangles of Normal), a network drive")
def stress_import_normal(ctx):
    _scene, parts, placed = _import(ctx, "normal")
    t0 = time.time()
    ctx.fresh(_step(ctx), quality="normal")
    ctx.metric("from cache (build + sort)", time.time() - t0, "s")
    return f"{len(parts)} parts, {placed / 1e6:.1f} M triangles"


@stress_line("stress.lists", "Stress model: sorting, Structure list, groups and search", 2, 10,
             requires=("stress.import_normal",),
             what="Sort parts into groups again, the Structure list built, five of its rows clicked twice (task 0556: "
                  "the part tree is kept through a click), the list drawn (with and without a search), "
                  "Find & sort parts searching 'CABLE', a group's parts selected",
             shows="Whether the side panel stays quick with 11,000 parts (each list is worked out at every redraw)",
             not_shown="Drawing the panel on your screen (the check runs without a window)")
def stress_lists(ctx):
    import bpy

    from ..blender import finder, logic, tree
    scene = ctx.scene_of("stress.import_normal")
    s = scene.fresing
    t0 = time.time()
    res = logic.apply_rules(scene)
    ctx.metric("sort parts", time.time() - t0, "s")
    t0 = time.time()
    logic.rebuild_tree(scene)
    ctx.metric("structure list", time.time() - t0, "s")
    clicks = []                                         # task 0556: a click on a row keeps the part tree
    picks = [i for i, it in enumerate(s.tree) if it.obj is not None][1:6]
    for i in picks + picks:
        t0 = time.perf_counter()
        s.tree_index = i
        _update()
        clicks.append(time.perf_counter() - t0)
    if clicks:
        ctx.metric("a click on a Structure row, slowest of the last 5", max(clicks[len(picks):]) * 1000.0, "ms")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    t0 = time.time()
    rows = tree.visible_rows(s, "")
    ctx.metric("one redraw of the list", (time.time() - t0) * 1000.0, "ms")
    t0 = time.time()
    tree.visible_rows(s, "BOLT")
    ctx.metric("one redraw, searching", (time.time() - t0) * 1000.0, "ms")
    s.find_text = "CABLE"
    t0 = time.time()
    found = finder.run_search(scene)
    ctx.metric("find", time.time() - t0, "s")
    _check(found > 0, "the search for CABLE found nothing")
    big = max(range(len(s.groups)), key=lambda i: len(logic.parts_in_group(scene, s.groups[i].name)))
    s.groups_index = big
    t0 = time.time()
    bpy.ops.fresing.group_select()
    ctx.metric("select a group", time.time() - t0, "s")
    n_sel = len(bpy.context.selected_objects)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    return (f"{res['parts']} parts in {res['groups']} groups, {len(rows)} list rows, {found} names found, "
            f"{n_sel} selected")


@stress_line("stress.select", "Stress model: select all, hover highlight", 2, 10, requires=("stress.import_normal",),
             what="Every part selected and deselected; then 60 mouse positions over the model worked out as the hover "
                  "highlight does (a ray into the model, the CAD face under it)",
             shows="Selecting a whole big model, and the time per mouse move while picking an axis",
             not_shown="The outline drawing of a selection on your screen")
def stress_select(ctx):
    import statistics

    import bpy
    from mathutils import Vector

    from ..blender import build, hover
    scene = ctx.scene_of("stress.import_normal")
    parts = list(build.iter_parts(scene))
    t0 = time.time()
    for o in parts:
        o.select_set(True)
    _update()
    ctx.metric("select all", time.time() - t0, "s")
    t0 = time.time()
    for o in parts:
        o.select_set(False)
    _update()
    ctx.metric("deselect all", time.time() - t0, "s")
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((min(o.matrix_world.translation.x for o in parts), min(o.matrix_world.translation.y for o in parts), 0))
    hi = Vector((max(o.matrix_world.translation.x for o in parts), max(o.matrix_world.translation.y for o in parts), 0))
    top = max(o.matrix_world.translation.z for o in parts) + 30.0
    times, hits = [], 0
    for i in range(60):
        u, v = (i % 10 + 0.5) / 10.0, (i // 10 + 0.5) / 6.0
        origin = Vector((lo.x + (hi.x - lo.x) * u, lo.y + (hi.y - lo.y) * v, top))
        direction = Vector((0.0, 0.0, -1.0))            # straight down onto the roof, the crane and the decks
        t0 = time.perf_counter()
        h = hover.look(scene, dg, origin, direction)
        times.append((time.perf_counter() - t0) * 1000.0)
        hits += 1 if h.part else 0
    ctx.metric("hover, mean", statistics.mean(times), "ms")
    ctx.metric("hover, slowest", max(times), "ms")
    _check(hits >= 15, f"only {hits} of 60 mouse positions found a part")       # gratings let rays through
    return f"{len(parts)} parts; hover {statistics.mean(times):.1f} ms per mouse move ({hits} of 60 on a part)"


def _camera(scene):
    """A three-quarter camera on the whole model (as Render image's default view)."""
    from ..blender import cameras
    cameras.add_camera(scene, "ISO", name="Stress view")
    scene.camera.data.lens = 35.0
    return scene.camera


@stress_line("stress.hover", "Stress model: hover on a big model, ms a mouse move", 3, 15,
             requires=("stress.import_normal",),
             what="40 mouse rays from round the model through a part's middle, as a picker's hover works them out (task "
                  "0475: only the parts whose box the ray crosses are asked), each also asked Blender's old way (every "
                  "object); the boxes made once first",
             shows="The time per mouse move while picking an axis or a point on a big model, before and after, and "
                   "that both ways find the same part and spot (task 0561: two parts at the same distance – a tie – or a "
                   "ray along an edge count as the same; a ray that differs is named with both parts)",
             not_shown="Drawing the highlight on your screen (a few faces, the graphics card's)")
def stress_hover(ctx):
    import math
    import random
    import statistics

    import bpy
    from mathutils import Vector

    from ..blender import build, hover
    scene = ctx.scene_of("stress.import_normal")
    parts = sorted(build.iter_parts(scene), key=lambda o: o.name)
    dg = bpy.context.evaluated_depsgraph_get()
    hover.stale()
    t0 = time.perf_counter()
    idx = hover.box_index(scene, dg, build_now=True)
    make = time.perf_counter() - t0
    _check(idx is not None, "the part boxes could not be made")
    rnd = random.Random(3)
    rays = []
    for _k in range(40):
        target = rnd.choice(parts).matrix_world.translation
        a = rnd.uniform(0, 2 * math.pi)
        eye = target + Vector((math.cos(a), math.sin(a), 0.7)).normalized() * rnd.uniform(4.0, 40.0)
        rays.append((eye, (target - eye).normalized()))
    for o, d in rays[:2]:                          # the first rays make Blender's own trees: not counted
        scene.ray_cast(dg, o, d)
        hover.look(scene, dg, o, d)
    old, new, same, ties, edges, differ = [], [], 0, 0, 0, []
    for k, (o, d) in enumerate(rays, 1):
        t0 = time.perf_counter()
        a = scene.ray_cast(dg, o, d)
        old.append((time.perf_counter() - t0) * 1000.0)
        t0 = time.perf_counter()
        hover.look(scene, dg, o, d)
        new.append((time.perf_counter() - t0) * 1000.0)
        b = hover.ray(scene, dg, o, d)
        verdict, text = hover_same(a, b, o, d, again=lambda o2, d2: scene.ray_cast(dg, o2, d2))
        same += verdict == "same"
        ties += verdict == "tie"
        edges += verdict == "edge"
        if verdict == "differ":
            differ.append(f"ray {k}: {text}")
    st = hover.stats()                              # task 0561: the numbers first, so a failing run still shows them
    ctx.metric("boxes made", make, "s")
    ctx.metric("before: Blender's ray, mean", statistics.mean(old), "ms")
    ctx.metric("hover a mouse move, mean", statistics.mean(new), "ms")
    ctx.metric("hover a mouse move, slowest", max(new), "ms")
    ctx.metric("rays the same", same, "")
    ctx.metric("rays a tie (two parts at the same distance)", ties, "")
    ctx.metric("rays along an edge (Blender's ray 0.02 mm aside agrees)", edges, "")
    ctx.metric("rays different", len(differ), "")
    _check(not differ, f"{len(differ)} of {len(rays)} rays differ – " + "; ".join(differ))
    return (f"{len(parts)} parts: {statistics.mean(new):.1f} ms a mouse move (Blender's whole-scene ray "
            f"{statistics.mean(old):.1f} ms); boxes made in {make:.2f} s; {same + ties + edges} of {len(rays)} the "
            f"same part and spot ({ties} ties, {edges} along an edge; {st['objects']} objects in boxes)")


def hover_same(a, b, origin, direction, again=None):
    """Blender's ray ``a`` and the hover's ray ``b`` (as ``scene.ray_cast`` gives them) compared (task 0561):
    ("same", "") – the same part and spot; ("tie", text) – two parts' faces at the same distance along the ray (within
    ``hover.TIE``: either answer is right, the hover takes the smaller part); ("edge", text) – the ray runs along an
    edge: Blender's own ray moved ``EDGE_SHIFT`` (+ ``EDGE_SHIFT_REL`` of its distance from the origin) sideways
    (``again(origin, direction)`` = ``scene.ray_cast``) gives the hover's answer on one of ``EDGE_TRIES`` tries (the
    same part at another spot: Blender's own spot jumps) – a part the boxes skipped would never pass this; ("differ",
    text) –
    the text names both parts, both distances and how far apart the two spots are."""
    import random

    from mathutils import Vector

    from ..blender import hover
    o, d = Vector(origin), Vector(direction).normalized()

    def name(r):
        return getattr(r[4], "original", r[4]).name if r[0] else None
    an, bn = name(a), name(b)
    ta = (Vector(a[1]) - o).dot(d) if a[0] else None
    tb = (Vector(b[1]) - o).dot(d) if b[0] else None
    if an == bn and (not a[0] or (Vector(a[1]) - Vector(b[1])).length < 1e-4):
        return "same", ""

    def one(n, t):
        return f"{n} at {t:.4f} m" if n is not None else "nothing"
    text = f"Blender {one(an, ta)}, the boxes {one(bn, tb)}"
    if ta is not None and tb is not None:
        text += f", {(Vector(a[1]) - Vector(b[1])).length * 1000.0:.2f} mm apart"
        if abs(ta - tb) < hover.TIE:
            return "tie", text
    if again is not None:
        far = max(max(abs(x) for x in o), max(abs(x) for x in a[1]) if a[0] else 0.0)
        shift = EDGE_SHIFT + EDGE_SHIFT_REL * far            # float32 points are this coarse far from the origin
        rnd = random.Random(561)
        for _k in range(EDGE_TRIES):
            e = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
            e -= d * e.dot(d)
            if e.length < 1e-9:
                continue
            r = again(o + e.normalized() * shift, d)
            rn, rt = name(r), (Vector(r[1]) - o).dot(d) if r[0] else None
            if rn == bn and (not r[0] or abs(rt - tb) < 1e-3):
                return "edge", text                            # Blender's ray says what the boxes said
            if an == bn and (rn != an or abs(rt - ta) > hover.TIE):
                return "edge", text                            # the same part: Blender's own answer jumps faces
    return "differ", text


EDGE_SHIFT = 2e-5                   # m: how far "along an edge" moves Blender's ray sideways (task 0561)
EDGE_SHIFT_REL = 5e-7               # ... plus this share of how far the ray is from the origin (4 float32 steps)
EDGE_TRIES = 8


CLICK_CHILD = "click_child.py"
CLICK_TIMEOUT = 300.0            # s: a child that has not answered by then is closed


def click_command(exe: str, blend: str, answer: str, levels: str) -> list[str]:
    """The command line of the windowed Blender that measures Blender's part of a click (``click_child.py``)."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), CLICK_CHILD)
    w, h = ORBIT_WINDOW
    return [exe, "-p", "0", "0", str(w), str(h), "--app-template", "fresing_render", blend,
            "--python", script, "--", answer, levels]


def click_levels(scene):
    """(part, {"part" | "level 1" | "top": node}) for a click on the model's deepest part: what the click picks at each
    level (``core/pick.depth_of``)."""
    from ..blender import build, logic
    from ..core import pick as core
    tree = logic.cached_tree(scene)
    parts = sorted(build.iter_parts(scene), key=lambda o: o.name)
    part = max(parts, key=lambda o: len(logic.chain_of(o, tree)))
    chain = logic.chain_of(part, tree)
    return part, {name: chain[core.depth_of(lev, len(chain))]
                  for name, lev in (("part", "part"), ("level 1", 1), ("top", "top"))}


def click_metrics(work: dict, ans: dict | None) -> list[tuple]:
    """The line's numbers: per level the app's own work and Blender's update (this run), and from the windowed Blender
    the redraw of the selection and the undo step (``ans``; None = not measured)."""
    out = []
    for key in ("level 1", "top"):
        w = work[key]
        out += [(f"{key}: objects selected", w["selected"], ""),
                (f"{key}: the app's work", w["work"], "ms"),
                (f"{key}: Blender's update", w["update"], "ms")]
        if ans is not None:
            a = ans.get(key) or {}
            out += [(f"{key}: Blender's redraw of the selection", a.get("redraw", 0.0), "ms"),
                    (f"{key}: Blender's undo step", a.get("undo", 0.0), "ms"),
                    (f"{key}: Blender's update with a window", a.get("update", 0.0), "ms")]
    return out


@stress_line("stress.click_level", "Stress model: a click on a big level, ms", 40, 150,
             requires=("stress.import_normal",), since="0.2.483",
             what="A click on the model's deepest part at level 1 and at the top (task 0553d), each from the part alone, "
                  "3 times: the app's own work (the level's objects from the kept part tree, the selection changed by "
                  "the difference), then Blender's update after the selection; in a second Fresing Render with a "
                  "window (1920 x 1080, opens the saved project and closes again) Blender's redraw of the selected "
                  "level and the undo step a click makes",
             shows="How long a click on a whole deck or the whole model takes on this PC, split into the app's part "
                   "and Blender's (update, redraw, undo) – the numbers to decide whether a big level should be shown "
                   "without Blender's selection (the owner's question Q1 of task 0553)",
             not_shown="The ray that finds the part under the pointer (see the hover line); the screen's own refresh")
def stress_click_level(ctx):
    import json
    import statistics

    import bpy

    from ..blender import logic, pick
    scene = ctx.scene_of("stress.import_normal")
    _check(scene is not None, "the imported project is not open")
    context = bpy.context
    part, nodes = click_levels(scene)
    tree = logic.cached_tree(scene)
    pick.forget()
    work = {}
    for key in ("level 1", "top"):
        ws, us, n = [], [], 0
        for _k in range(3):
            pick.select_level(context, nodes["part"], part, tree)
            _update()
            t0 = time.perf_counter()
            n = pick.select_level(context, nodes[key], part, tree)
            ws.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter()
            _update()
            us.append((time.perf_counter() - t0) * 1000.0)
        work[key] = {"selected": n, "work": round(statistics.median(ws), 1), "update": round(statistics.median(us), 1)}
        _check(n == len([o for o in tree.members(nodes[key]) if o.visible_get() and not o.hide_select]),
               f"the click at {key} selected {n} objects, not the level's")
    pick.select_level(context, nodes["part"], part, tree)
    _update()
    ans = None
    exe = orbit_program()
    note = ""
    if exe:
        folder = os.path.join(ctx.work, "click")
        os.makedirs(folder, exist_ok=True)
        blend = os.path.join(folder, "Stress click.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)     # the run keeps its own project open
        levels = os.path.join(folder, "levels.json")
        with open(levels, "w", encoding="utf-8") as fh:
            json.dump({key: [o.name for o in tree.members(node)] if key != "part" else [part.name]
                       for key, node in nodes.items()}, fh)
        answer = os.path.join(folder, "answer.json")
        ans = run_orbit_child(click_command(exe, blend, answer, levels), answer, os.path.join(folder, "blender.log"),
                              timeout=CLICK_TIMEOUT)
        if ans.get("error"):
            raise RuntimeError("the Blender with a window: " + str(ans["error"])[:200])
    else:
        note = "; redraw and undo not measured (Blender as a Python module has no window)"
    for name, value, unit in click_metrics(work, ans):
        ctx.metric(name, value, unit)
    t, one = work["top"], work["level 1"]
    text = (f"top {t['selected']} objects: the app {t['work']:.0f} ms + Blender's update {t['update']:.0f} ms; "
            f"level 1 {one['selected']}: {one['work']:.0f} + {one['update']:.0f} ms")
    if ans is not None:
        a = ans.get("top") or {}
        text += f"; top's redraw {a.get('redraw', 0):.0f} ms, undo step {a.get('undo', 0):.0f} ms"
    return text + note


@stress_line("stress.pick_list", "Stress model: Alt+click Pick from list – open and show a level, ms", 3, 15,
             requires=("stress.import_normal",), since="0.2.581",
             what="Alt+click without a mouse (task 0553c): rays at 8 of the model's deepest parts from 3 sides, each opens "
                  "the list (every part on the ray front to back, the rows), right after the list's own pick of the part "
                  "before; then resting on level 1 of 3 of them shows its parts (Tint + edges, the first time and again)",
             shows="How long opening the list takes (the app's work) and how long a whole deck takes to light up when the "
                   "pointer rests on its row – the owner's question Q2 of task 0553c; and that the ray index is not made "
                   "again after a pick from the list",
             not_shown="Blender's update after the selection (see the click line); the screen's own refresh")
def stress_pick_list(ctx):
    import statistics

    import bpy

    from ..blender import build, hover, logic, pick_list
    scene = ctx.scene_of("stress.import_normal")
    _check(scene is not None, "the imported project is not open")
    context = bpy.context
    tree = logic.cached_tree(scene)
    parts = sorted(build.iter_parts(scene), key=lambda o: (-len(logic.chain_of(o, tree)), o.name))
    rays = []
    for part in parts:
        got = pick_list.aim(scene, part, behind=1, out=8.0)
        if got is not None:
            rays.append(got)
        if len(rays) >= 8:
            break
    _check(len(rays) >= 3, f"only {len(rays)} rays met a deep part first with a part behind")
    hover.box_index(scene, context.evaluated_depsgraph_get(), build_now=True)
    builds = hover.stats()["builds"]
    opens, hovers, again, sizes = [], [], [], []
    try:
        for k, (o, d) in enumerate(rays * 3):
            _check(pick_list.open_at(context, None, (400, 300), o, d), "the list did not open")
            t = pick_list.TIMES[-1]
            opens.append(t["ray_ms"] + t["rows_ms"])
            rows = pick_list._S["rows"]
            if k < 3:
                l1 = next(i for i, r in enumerate(rows) if r.kind == "level" and r.depth == 1)
                first = pick_list.show_row(l1)
                pick_list.show_row(-1)
                second = pick_list.show_row(l1)
                hovers.append(first["show_ms"] + first["members_ms"])
                again.append(second["show_ms"] + second["members_ms"])
                sizes.append(first["parts"])
            pick_list.pick_row(context, len(rows) - 1)          # the last row: a part behind (or the part)
            pick_list.close()
            context.view_layer.update()
    finally:
        pick_list.close()
    rebuilt = hover.stats()["builds"] - builds
    ctx.metric("open: the app's work (median)", round(statistics.median(opens), 2), "ms")
    ctx.metric("open: the app's work (max)", round(max(opens), 2), "ms")
    ctx.metric("level 1 shown, first time (median)", round(statistics.median(hovers), 1), "ms")
    ctx.metric("level 1 shown, again (median)", round(statistics.median(again), 1), "ms")
    ctx.metric("level 1: parts (median)", statistics.median(sizes), "")
    ctx.metric("ray index made again after a pick", rebuilt, "")
    _check(rebuilt == 0, f"the ray index was made again {rebuilt} times after the list's own picks")
    return (f"{len(opens)} openings: {statistics.median(opens):.1f} ms median, {max(opens):.1f} max; level 1 "
            f"({statistics.median(sizes):.0f} parts) shown in {statistics.median(hovers):.0f} ms, again "
            f"{statistics.median(again):.0f} ms; the ray index kept")


@stress_line("stress.panel", "Stress model: side panel redraw, part selected, ms", 2, 10,
             requires=("stress.import_normal",),
             what="a part selected, then what every redraw of the side panel asks of the whole model (task 0482: the "
                  "'Explodes:' line, the part count of 2 Structure, the model roots) – each the old way (a new part "
                  "tree, a pass over every part, a pass over every object) and as the panel does it now, kept per file "
                  "state; the same answers",
             shows="The time of one side-panel redraw's whole-model work on a big model, before and after (the panel "
                   "redraws while the mouse is over it)",
             not_shown="Drawing the buttons themselves on your screen")
def stress_panel(ctx):
    import statistics

    import bpy

    from ..blender import build, logic, ops_motion, panel_cache
    scene = ctx.scene_of("stress.import_normal")
    parts = sorted(build.iter_parts(scene), key=lambda o: o.name)
    _check(bool(parts), "the model has no parts")
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    pick = parts[len(parts) // 2]
    pick.select_set(True)
    bpy.context.view_layer.objects.active = pick
    from ..blender import pick as pick_row
    pick_row.set_row("L1", create=True)
    context = bpy.context

    def old():
        t0 = time.perf_counter()
        a = ops_motion._target_subassembly(context)
        n = sum(1 for _ in build.iter_parts(scene))
        r = build.model_roots(scene)
        return (time.perf_counter() - t0) * 1000.0, (a.name if a else None, n, [o.name for o in r])

    def new():
        t0 = time.perf_counter()
        a = panel_cache.explodes_target(context)
        n = panel_cache.part_count(scene)
        r = panel_cache.model_roots(scene)
        return (time.perf_counter() - t0) * 1000.0, (a.name if a else None, n, [o.name for o in r])

    logic.cached_tree(scene)
    panel_cache.drop()
    first, mine = new()                                   # the first redraw of a file state works everything out
    olds = [old() for _ in range(5)]
    news = [new() for _ in range(20)]
    _check(all(v == mine for _t, v in olds + news), "the kept answers differ from the ones worked out afresh")
    before = statistics.mean(t for t, _v in olds)
    after = statistics.mean(t for t, _v in news)
    ctx.metric("before: a redraw's whole-model work, mean", before, "ms")
    ctx.metric("after: a redraw's whole-model work, mean", after, "ms")
    ctx.metric("the first redraw of a file state", first, "ms")
    return (f"{len(parts)} parts: {after:.1f} ms a redraw (before {before:.1f} ms); the first redraw after a change "
            f"{first:.1f} ms; same answers")


@stress_line("stress.switch", "Stress model: the Blender switch both ways, ms", 2, 10,
             requires=("stress.import_normal",), since="0.2.472",
             what="The Blender switch's button (Show the Blender switch on for the check, your choice put back): all "
                  "of Blender and back to the Fresing window on the big model, each step timed (the workspace, the "
                  "lock, Blender's own drawing, the section tabs), and what an undo step at the switch would cost",
             shows="That the switch costs the same on a big model as on a small one (nothing in it goes over the parts)",
             not_shown="The fill's slide on your screen (the Full line app.switch counts its frames)")
def stress_switch(ctx):
    import statistics

    import bpy

    from ..blender import blender_switch as B
    from ..blender import lock, panels, workspaces
    scene = ctx.scene_of("stress.import_normal")
    ws_before = workspaces.name_of(scene)
    steps = {}
    names = ((workspaces, "switch"), (workspaces, "library"), (lock, "apply"), (lock, "blender_ui"),
             (panels, "tab_check"))
    real = {n: getattr(m, n) for m, n in names}

    def timed(fn, key):
        def run(*a, **k):
            t = time.perf_counter()
            try:
                return fn(*a, **k)
            finally:
                steps[key] = steps.get(key, 0.0) + (time.perf_counter() - t) * 1000.0
        return run

    rows = {"blender": [], "fresing": []}
    undo = []
    try:
        B.show_for_a_while()
        workspaces.switch(scene, "Essentials")
        for m, n in names:
            setattr(m, n, timed(real[n], n))
        for _ in range(3):
            for to in ("blender", "fresing"):
                steps.clear()
                t0 = time.perf_counter()
                res = bpy.ops.fresing.blender_switch(to=to)
                total = (time.perf_counter() - t0) * 1000.0
                _check(res == {"FINISHED"} and B.where(scene) == to, f"the switch to {to} did not happen ({res})")
                rows[to].append(dict(steps, total=total))
                t0 = time.perf_counter()
                bpy.ops.ed.undo_push(message="Blender switch (measured)")
                undo.append((time.perf_counter() - t0) * 1000.0)
    finally:
        for m, n in names:
            setattr(m, n, real[n])
        if B.where(scene) != "fresing":
            bpy.ops.fresing.blender_switch(to="fresing")
        B.put_back()
        try:
            workspaces.switch(scene, ws_before)
        except KeyError:
            pass
    to_b = statistics.median(r["total"] for r in rows["blender"])
    back = statistics.median(r["total"] for r in rows["fresing"])
    ctx.metric("switch to Blender", to_b, "ms")
    ctx.metric("switch back", back, "ms")
    for key in ("switch", "library", "apply", "blender_ui", "tab_check"):
        ctx.metric("  of it: " + key, statistics.median(r.get(key, 0.0) for r in rows["blender"]), "ms")
    ctx.metric("an undo step (not made by the switch)", statistics.median(undo), "ms")
    _check(to_b < bound(1000) and back < bound(1000), f"the switch took {to_b:.0f} / {back:.0f} ms on the big model")
    return f"{to_b:.0f} ms to Blender, {back:.0f} ms back; an undo step would cost {statistics.median(undo):.0f} ms"


@stress_line("stress.solid", "Stress model: Solid view as F12 renders", 15, 60,
             requires=("stress.import_normal",),
             what="12 F12 renders of the model with the Solid view's look (Workbench) at 1920 x 1080 while the camera "
                  "turns round it, after a first one: each render builds the whole picture again (task 0435: this "
                  "times renders, not the 3D view)",
             shows="How long a Workbench render of a big model takes, the first one and the next ones",
             not_shown="How smoothly the 3D view turns (see the line 'turning the 3D view'); your screen's own refresh")
def stress_solid(ctx):
    import bpy
    from mathutils import Matrix
    scene = ctx.scene_of("stress.import_normal")
    cam = _camera(scene)
    r = scene.render
    before = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath)
    out = os.path.join(ctx.work, "solid.png")
    try:
        r.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
        r.filepath = out
        t0 = time.time()
        try:
            bpy.ops.render.render(write_still=True)
        except RuntimeError as exc:
            ctx.gpu_optional(exc)
            raise
        first = time.time() - t0
        ctx.metric("first picture", first, "s")
        pivot = cam.matrix_world.copy()
        centre = sum((o.matrix_world.translation for o in scene.objects if o.type == "MESH"),
                     cam.matrix_world.translation * 0) / max(1, sum(1 for o in scene.objects if o.type == "MESH"))
        t0 = time.time()
        for k in range(12):
            turn = Matrix.Translation(centre) @ Matrix.Rotation(math.radians(5 * (k + 1)), 4, "Z") @ \
                Matrix.Translation(-centre)
            cam.matrix_world = turn @ pivot
            bpy.ops.render.render(write_still=False)
        fps = 12.0 / max(1e-6, time.time() - t0)
        ctx.metric("F12 pictures/s (Workbench render)", fps, "pictures/s")
        cam.matrix_world = pivot
    finally:
        r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = before
    ctx.picture(out, "stress_solid", "Stress model, Solid view", model_check=False, gpu_optional=True, width=760,
                settings="1920 × 1080, Workbench (Solid view)")
    return f"first render {first:.1f} s, then {fps:.1f} F12 renders a second (not the 3D view's speed)"


# --- the 3D view turned in a Blender with a window (task 0435, study 0415 V1) -----------------------------------

ORBIT_CHILD = "orbit_child.py"
ORBIT_PICTURES = 60              # with a graphics card; without one (GitHub) ORBIT_PICTURES_NO_GPU
ORBIT_PICTURES_NO_GPU = 10
ORBIT_SLOW_BELOW = 15.0          # pictures a second: "slow" below this (only with a graphics card)
ORBIT_TIMEOUT = 180.0            # s: a child that has not answered by then is closed
ORBIT_WINDOW = (1920, 1080)


def orbit_command(exe: str, blend: str, answer: str, pictures: int) -> list[str]:
    """The command line of the windowed Blender that turns the view (``orbit_child.py``)."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), ORBIT_CHILD)
    w, h = ORBIT_WINDOW
    return [exe, "-p", "0", "0", str(w), str(h), "--app-template", "fresing_render", blend,
            "--python", script, "--", answer, str(int(pictures))]


def orbit_env(base=None) -> dict:
    """The child's environment: no welcome, no notices, nothing counted; the same settings folder as this run."""
    env = dict(os.environ if base is None else base)
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE", "PYTHONPATH"):
        env.pop(var, None)
    env["FRESING_NO_WELCOME"] = "1"
    env["FRESING_NO_USAGE"] = "1"
    return env


def orbit_program() -> str:
    """This app's program (Blender or the app's own copy of it); "" for Blender as a Python module (tests)."""
    import bpy

    from .. import winexe
    exe = getattr(bpy.app, "binary_path", "") or ""
    return exe if exe and winexe.is_blender_program(exe) and os.path.isfile(exe) else ""


def run_orbit_child(cmd: list, answer: str, log: str, timeout: float = ORBIT_TIMEOUT, env=None) -> dict:
    """Starts the windowed Blender, waits for its answer file (Cancel works meanwhile) and closes it when it hangs.
    Returns the answer, with ``seconds`` = from the start to the answer."""
    from . import runner
    if os.path.exists(answer):
        os.remove(answer)
    t0 = time.time()
    with open(log, "w", encoding="utf-8", errors="replace") as out:
        proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, env=orbit_env() if env is None else env,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            while not os.path.isfile(answer):
                if proc.poll() is not None:
                    time.sleep(0.5)                 # the answer is renamed into place just before Blender closes
                    if os.path.isfile(answer):
                        break
                    raise RuntimeError(f"the Blender with a window stopped (exit code {proc.returncode}) before it "
                                       f"answered: {_tail(log)}")
                if runner.cancel_requested():
                    runner.check_cancel()
                if time.time() - t0 > timeout:
                    raise RuntimeError(f"the Blender with a window gave no answer in {timeout / 60:.0f} minutes "
                                       f"and was closed: {_tail(log)}")
                time.sleep(0.25)
            secs = time.time() - t0
            with open(answer, encoding="utf-8") as fh:
                ans = json.load(fh)
            ans["seconds"] = round(secs, 1)
            try:
                proc.wait(timeout=20)               # it closes itself
            except subprocess.TimeoutExpired:
                pass
            return ans
        finally:
            if proc.poll() is None:
                proc.kill()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass


def _tail(log: str, n: int = 300) -> str:
    try:
        with open(log, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return ""
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return " | ".join(lines[-3:])[-n:]


def orbit_metrics(ans: dict, has_gpu: bool) -> list[tuple]:
    """The line's numbers from the child's answer, as (name, value, unit); ``slow below`` only with a graphics card
    (``core.compare`` marks the line slow when "turning" is under it)."""
    turn = ans.get("turning") or {}
    off = ans.get("overlays_off") or {}
    out = [("turning", turn.get("pictures_per_s", 0.0), "pictures/s"),
           ("per picture", turn.get("median_ms", 0.0), "ms"),
           ("slowest 10 %", turn.get("slowest10_ms", 0.0), "ms"),
           ("overlays off", off.get("pictures_per_s", 0.0), "pictures/s"),
           ("still redraw", ans.get("still_ms", 0.0), "ms"),
           ("first picture", ans.get("first_picture_s", 0.0), "s"),
           ("start to answer", ans.get("seconds", 0.0), "s"),
           ("pictures", turn.get("n", 0), ""),
           ("view", "x".join(str(v) for v in ans.get("view", [])), ""),
           ("objects", ans.get("objects", 0), ""),
           ("triangles", round(ans.get("triangles", 0) / 1e6, 2), "M"),
           ("renderer", str(ans.get("renderer", ""))[:60], ""),
           ("backend", str(ans.get("backend", "")), "")]
    if has_gpu:
        out.append(("slow below", ORBIT_SLOW_BELOW, "pictures/s"))
    return out


@stress_line("stress.orbit", "Stress model: turning the 3D view", 30, 120, requires=("stress.import_normal",),
             what="The 3D view turned 60 times by 3° round the whole Stress model, each picture drawn as the mouse would "
                  "(in a second Fresing Render with a window, 1920 x 1080, that opens the saved project and closes "
                  "again); then 20 pictures with the overlays off",
             shows="How smoothly the 3D view turns a model of 11,000 parts on this PC (slow below about 15 pictures a "
                   "second)",
             not_shown="The screen's own refresh; F12 renders (see the Solid view line)")
def stress_orbit(ctx):
    import bpy

    from .core import Skipped
    scene = ctx.scene_of("stress.import_normal")
    exe = orbit_program()
    if not exe:
        raise Skipped("skipped: Blender as a Python module has no window")
    folder = os.path.join(ctx.work, "orbit")
    os.makedirs(folder, exist_ok=True)
    blend = os.path.join(folder, "Stress orbit.blend")
    _check(scene is not None, "the imported project is not open")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)     # the run keeps its own project open
    pictures = ORBIT_PICTURES if ctx.has_gpu else ORBIT_PICTURES_NO_GPU
    answer = os.path.join(folder, "answer.json")
    ans = run_orbit_child(orbit_command(exe, blend, answer, pictures), answer, os.path.join(folder, "blender.log"))
    if ans.get("error"):
        if not ctx.has_gpu:
            ctx.gpu_optional(RuntimeError(ans["error"]))
        raise RuntimeError("the Blender with a window: " + str(ans["error"])[:200])
    for name, value, unit in orbit_metrics(ans, ctx.has_gpu):
        ctx.metric(name, value, unit)
    turn = ans.get("turning") or {}
    _check(turn.get("n", 0) >= pictures, f"only {turn.get('n', 0)} of {pictures} pictures were drawn")
    _check(ans.get("objects", 0) > 0, "the 3D view showed no parts")
    fps = turn.get("pictures_per_s", 0.0)
    text = f"{fps:.1f} pictures a second while turning ({turn.get('median_ms', 0):.0f} ms each)"
    if not ctx.has_gpu:
        text += "; no graphics card here: not judged"
    elif fps < ORBIT_SLOW_BELOW:
        text += f"; slow: below {ORBIT_SLOW_BELOW:.0f}"
    return text


def _during_render(write, *args, **kwargs):
    """Time the app's registered handlers inside write_frame, without replacing them."""
    import bpy
    monitor = getattr(sys, "monitoring", None)
    tool = next((i for i in (3, 4) if monitor and monitor.get_tool(i) is None), None)
    if tool is None:
        write(*args, **kwargs)
        return None
    package = __package__.rsplit(".", 1)[0] + "."
    codes = {f.__code__ for group in bpy.app.handlers if isinstance(group, list) for f in group
             if hasattr(f, "__code__") and (getattr(f, "__module__", "") or "").startswith(package)}
    depth, start, elapsed = 0, 0., 0.

    def enter(*_):
        nonlocal depth, start
        if not depth:
            start = time.perf_counter()
        depth += 1

    def leave(*_):
        nonlocal depth, elapsed
        depth -= 1
        if not depth:
            elapsed += time.perf_counter() - start

    monitor.use_tool_id(tool, "Fresing Draft check")
    events = monitor.events
    try:
        monitor.register_callback(tool, events.PY_START, enter)
        monitor.register_callback(tool, events.PY_RETURN, leave)
        for code in codes:
            monitor.set_local_events(tool, code, events.PY_START | events.PY_RETURN)
        write(*args, **kwargs)
    finally:
        for code in codes:
            monitor.set_local_events(tool, code, 0)
        monitor.register_callback(tool, events.PY_START, None)
        monitor.register_callback(tool, events.PY_RETURN, None)
        monitor.free_tool_id(tool)
    return elapsed if depth == 0 else None


def _draft_times(render, scene, s, path):
    """Only in the PC check's own process. Keep the existing Draft render and clock."""
    write = render.write_frame
    times = []

    def timed(*args, **kwargs):
        before = time.perf_counter()
        handlers = _during_render(write, *args, **kwargs)
        times.append((before, time.perf_counter(), handlers))

    render.write_frame = timed
    try:
        start = time.perf_counter()
        info = render.render_still(scene, s, "draft", filepath=path)
        end = time.perf_counter()
    finally:
        render.write_frame = write
    (before, after, handlers), = times
    return info, before - start, after - before, end - after, handlers


@stress_line("stress.live", "Stress model: Live preview's first picture", 5, 15, requires=("stress.import_normal",),
             what="A Draft still as a stand-in for the first Live picture. See the picture for its actual size.",
             shows="Setup before the old clock, the render call including callbacks and writing, and finishing",
             not_shown="The on-screen preview, GPU time alone or later samples")
def stress_live(ctx):
    from ..blender import render
    scene = ctx.scene_of("stress.import_normal")
    if scene.camera is None:
        _camera(scene)
    s = scene.fresing
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 960, 540
    s.use_gpu = ctx.has_gpu
    path = os.path.join(ctx.work, "live.png")
    info, setup, draw, finish, handlers = _draft_times(render, scene, s, path)
    ctx.metric("first picture", info["seconds"], "s")
    ctx.metric("Draft sample limit", scene.cycles.samples)
    ctx.metric("setup before first picture clock", setup, "s")
    ctx.metric("render including callbacks and file write", draw, "s")
    if handlers is not None:
        ctx.metric("of which Fresing handlers", handlers * 1000, "ms")
    ctx.metric("finish after render", finish, "s")
    ctx.picture(path, "stress_live", "Stress model, first Live-preview picture", model_check=False, width=760,
                settings=f"{info['size'][0]} × {info['size'][1]}, Cycles Draft, {info['device']}")
    return f"{info['seconds']:.1f} s on {info['device']}"


# --- joints, Build, drag, clash -------------------------------------------------------------------------

def _sheet_joint(ctx, scene, ending: str):
    """(objects, origin, direction) of the joint sheet's joint whose name ends with ``ending``, as ``make_joints``."""
    from mathutils import Vector

    from ..blender import build, logic
    with open(os.path.splitext(_step(ctx))[0] + ".joints.json", encoding="utf-8") as fh:
        sheet = json.load(fh)
    j = next(x for x in sheet["joints"] if x["name"].endswith(ending))
    root = _root(scene)
    scope = root.get(build.PROP_UID_SCOPE, "")
    by_uid = {}
    for o in [root] + list(logic.descendants(root, logic.cached_tree(scene))):
        u = o.get(build.PROP_UID)
        if u:
            by_uid[u[len(scope):] if scope and u.startswith(scope) else u] = o
    objs = [by_uid[u] for u in j["parts"] if u in by_uid]
    _check(objs and len(objs) == len(j["parts"]), f"joint '{j['name']}': its parts are missing in the model")
    M = root.matrix_world
    return objs, M @ (Vector(j["axis"]["point"]) / 1000.0), (M.to_3x3() @ Vector(j["axis"]["direction"])).normalized()


@stress_line("stress.joint_chain", "Stress model: joint on a sub-assembly: create s", 2, 10,
             requires=("stress.import_normal",),
             what="A rotate joint on the crane's turning part made as the button makes it, then its five edits (move "
                  "the axis, slide / rotate, add and remove a part, a second joint on it swapped below it); task 0488: "
                  "each touches only the parts it moves and what carries them. The same joint made once the old way "
                  "(the whole model in its CAD pose) for comparison; both joints are removed again",
             shows="How long making a joint takes on a big model, and that it does not grow with the model",
             not_shown="Blender's own work after the click (undo step, drawing)")
def stress_joint_chain(ctx):
    from ..blender import build, joints, logic
    scene = ctx.scene_of("stress.import_normal")
    objs, origin, direction = _sheet_joint(ctx, scene, ": Slew")
    sibs = logic.cached_tree(scene).children(build.logical_parent(objs[0]))
    other = next((o for o in sibs if o not in objs and o.get(build.PROP_KIND) in build.MODEL_KINDS
                  and not any(joints._is_cad_ancestor(x, o) or joints._is_cad_ancestor(o, x) for x in objs)), None)
    _update()
    done = []
    try:
        joints.CHAIN_STATS.clear()
        t0 = time.perf_counter()
        j = joints.create(scene, "ROTATE", objs, origin, direction, name="Stress chain")
        create = time.perf_counter() - t0
        done.append(j.name)
        edits = [("move the axis", lambda: joints.set_axis(scene, joints.find(scene, "Stress chain"), origin,
                                                           -direction)),
                 ("slide", lambda: joints.set_kind(scene, joints.find(scene, "Stress chain"), "SLIDE")),
                 ("rotate", lambda: joints.set_kind(scene, joints.find(scene, "Stress chain"), "ROTATE"))]
        if other is not None:
            edits += [("add a part", lambda: joints.add_members(scene, joints.find(scene, "Stress chain"), [other])),
                      ("remove a part", lambda: joints.remove_members(scene, joints.find(scene, "Stress chain"),
                                                                      [other]))]
        edits += [("second joint", lambda: done.append(joints.create(scene, "SLIDE", objs, origin, direction,
                                                                     name="Stress chain 2").name)),
                  ("swap", lambda: joints.swap(scene, joints.find(scene, "Stress chain 2")))]
        times = []
        for name, f in edits:
            t0 = time.perf_counter()
            f()
            times.append((name, time.perf_counter() - t0))
        fast = sum(1 for st in joints.CHAIN_STATS if st["fast"])
        slow = [st["why"] for st in joints.CHAIN_STATS if not st["fast"]]
        biggest = max((st["chain"] for st in joints.CHAIN_STATS), default=0)
        for name in reversed(done):
            joints.remove(scene, joints.find(scene, name))
        done.clear()
        _update()
        real = joints.chain_reason                     # the same joint the old way: the whole model in its CAD pose
        joints.chain_reason = lambda _scene, _on: "the old way (PC check)"
        try:
            t0 = time.perf_counter()
            j = joints.create(scene, "ROTATE", objs, origin, direction, name="Stress chain")
            old = time.perf_counter() - t0
            done.append(j.name)
        finally:
            joints.chain_reason = real
    finally:
        for name in reversed(done):
            if joints.find(scene, name) is not None:
                joints.remove(scene, joints.find(scene, name))
        _update()
    ctx.metric("create", create, "s")
    ctx.metric("create the old way", old, "s")
    for name, t in times:
        ctx.metric(name, t * 1000.0, "ms")
    ctx.metric("objects on the biggest chain", biggest, "")
    _check(not slow, f"an edit took the whole-model way: {slow[0] if slow else ''}")
    return (f"create {create:.2f} s (the old way {old:.2f} s); edits {max(t for _n, t in times) * 1000:.0f} ms at most; "
            f"{fast} edits on chains of at most {biggest} objects")



def make_joints(scene, sheet: dict) -> int:
    """The maker's joints (crane slew, boom, hoist; davit; room doors) through ``joints.create`` – the buttons' own
    call – on the parts the sheet names by their importer uids."""
    from mathutils import Vector

    from ..blender import build, joints, logic
    root = _root(scene)
    scope = root.get(build.PROP_UID_SCOPE, "")
    by_uid = {}
    for o in [root] + list(logic.descendants(root)):
        u = o.get(build.PROP_UID)
        if u:
            by_uid[u[len(scope):] if scope and u.startswith(scope) else u] = o
    M = root.matrix_world
    done: dict = {}
    js = sheet["joints"]
    order, seen = [], set()
    while len(order) < len(js):                     # a joint after the one it rides on
        for j in js:
            if j["name"] not in seen and (not j.get("rides_on") or j["rides_on"] in seen):
                order.append(j)
                seen.add(j["name"])
    with joints._batch(scene):
        for j in order:
            objs = [by_uid[u] for u in j["parts"] if u in by_uid]
            _check(len(objs) == len(j["parts"]), f"joint '{j['name']}': its parts are missing in the model")
            origin = M @ (Vector(j["axis"]["point"]) / 1000.0)
            direction = (M.to_3x3() @ Vector(j["axis"]["direction"])).normalized()
            base = done[j["rides_on"]].motion if j.get("rides_on") else None
            jt = joints.create(scene, "ROTATE" if j["type"] == "rotate" else "SLIDE", objs, origin, direction,
                               name=j["name"], base=base)
            lim = j.get("limits")
            if lim is not None:
                if jt.kind == "ROTATE":
                    jt.rot_min, jt.rot_max = math.radians(lim[0]), math.radians(lim[1])
                else:
                    jt.slide_min, jt.slide_max = lim[0] / 1000.0, lim[1] / 1000.0
                jt.use_limits = True
            done[j["name"]] = jt
    return len(order)


def _joint(scene, ending: str):
    for j in scene.fresing.joints:
        if j.name.endswith(ending):
            return j
    raise RuntimeError(f"the stress model has no joint '… {ending}'")


def _animation(scene, seconds: float):
    """Slew 120°, boom up 20°, hook down 4 m, davit 90°, every door open 90°, over ``seconds``."""
    a = scene.fresing.animations.get("Stress") or scene.fresing.animations.add()
    a.name, a.fps, a.tail, a.quality, a.video = "Stress", "25", 0.0, "preview", "MP4"
    while len(a.blocks):
        a.blocks.remove(0)
    t = seconds
    steps = [(_joint(scene, ": Slew"), 0.0, t * 0.6, {"to_angle": math.radians(120)}),
             (_joint(scene, ": Boom luff"), t * 0.2, t * 0.5, {"to_angle": math.radians(20)}),
             (_joint(scene, ": Hoist"), t * 0.4, t * 0.6, {"to_dist": 4.0}),
             (_joint(scene, ": Davit slew"), 0.0, t * 0.5, {"to_angle": math.radians(90)})]
    steps += [(j, t * 0.1, t * 0.4, {"to_angle": math.radians(90)}) for j in scene.fresing.joints
              if j.name.endswith(": Swing")]
    ship = [(": Turntable turn", 0.0, 1.0, {"to_angle": math.radians(90)}),     # the ship's deck machinery (0659c)
            (": Gantry tilt", 0.3, 0.5, {"to_angle": math.radians(-40)}),
            (": Wheel turn", 0.0, 1.0, {"to_angle": math.radians(60)}),
            (": Clamp", 0.1, 0.3, {"to_dist": -0.05})]
    for end, start, dur, extra in ship:
        steps += [(j, t * start, t * dur, extra) for j in scene.fresing.joints if j.name.endswith(end)]
    for j, start, dur, extra in steps:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", j.name, start, dur, "LINEAR", False
        for k, v in extra.items():
            setattr(b, k, v)
    return a


@stress_line("stress.build", "Stress model: joints, Build and playback", 8, 30, requires=("stress.import_normal",),
             what="The crane's slew, boom and hoist, the davit and every room door made as joints; a 10 s animation "
                  "of them built (Build), then played frame by frame",
             shows="Making joints, Build and playback on a big model whose moving parts are a small share of it",
             not_shown="Cables, hoses and drag chains that follow the motion (their own lines in Heavy)")
def stress_build(ctx):
    from ..blender import animation
    scene = ctx.scene_of("stress.import_normal")
    with open(os.path.splitext(_step(ctx))[0] + ".joints.json", encoding="utf-8") as fh:
        sheet = json.load(fh)
    t0 = time.time()
    n = make_joints(scene, sheet)
    _update()
    ctx.metric("make joints", time.time() - t0, "s")
    ctx.metric("joints", n, "")
    a = _animation(scene, 2.0 if small() else 10.0)
    t0 = time.time()
    frames = animation.bake(scene, a)["frames"]
    ctx.metric("build", time.time() - t0, "s")
    t0 = time.time()
    for f in range(1, frames + 1):
        scene.frame_set(f)
    ms = (time.time() - t0) * 1000.0 / frames
    ctx.metric("playback", ms, "ms/frame")
    ctx.metric("frames", frames, "")
    from ..blender import liquid                      # task 0398: a project with no liquid pays ~0 for the coolant
    ctx.metric("coolant frame handlers, no liquid", liquid.handlers_ms(scene), "ms/frame")
    scene.frame_set(1)
    return f"{n} joints, {frames} frames, {ms:.1f} ms per frame"


@stress_line("stress.build_again", "Stress model: Build again and Stop animation, s", 6, 30, requires=("stress.build",),
             what="The animation of 'joints, Build and playback' built again and stopped (Stop animation) as the buttons "
                  "do; task 0498: both look only at the objects the Build gave keys and put back only those. The same "
                  "Build again and Stop once the old way (every part's place and visibility saved and put back, every "
                  "object looked at) for comparison; the animation is built again at the end",
             shows="How long Build and Stop take on a big model whose moving parts are a small share of it, and that the "
                   "work does not grow with the parts they do not touch",
             not_shown="Blender's own scene update after the keys change (it grows with the model whatever the app does)")
def stress_build_again(ctx):
    from ..blender import animation
    scene = ctx.scene_of("stress.import_normal")
    a = animation.active(scene) or scene.fresing.animations[-1]
    _check(animation.has_keys(scene), "the animation of 'joints, Build and playback' is not built")
    t0 = time.perf_counter()
    animation.bake(scene, a)
    again = time.perf_counter() - t0
    looked = animation.CLEAR_STATS.get("looked", -1)
    _check(animation.CLEAR_STATS.get("record"), "Build did not take the last Build off through its record")
    t0 = time.perf_counter()
    animation.clear_keys(scene, forget=True)
    stop = time.perf_counter() - t0
    _check(not any(o.get(animation.TAG) for o in scene.objects), "Stop animation left keys on an object")
    real = animation._whole_start                     # the old way: every part saved and put back, every object looked at
    animation._whole_start = lambda _scene, _anim: True
    try:
        animation.bake(scene, a)
        scene.pop(animation.BUILT, None)
        t0 = time.perf_counter()
        animation.bake(scene, a)
        old_again = time.perf_counter() - t0
        old_looked = animation.CLEAR_STATS.get("looked", -1)
        scene.pop(animation.BUILT, None)
        t0 = time.perf_counter()
        animation.clear_keys(scene, forget=True)
        old_stop = time.perf_counter() - t0
    finally:
        animation._whole_start = real
    animation.bake(scene, a)                          # built again, as 'joints, Build and playback' left it
    ctx.metric("Build again", again, "s")
    ctx.metric("Stop animation", stop, "s")
    ctx.metric("objects looked at", looked, "")
    ctx.metric("before: Build again", old_again, "s")
    ctx.metric("before: Stop animation", old_stop, "s")
    ctx.metric("before: objects looked at", old_looked, "")
    return (f"Build again {again:.2f} s (before {old_again:.2f} s), Stop {stop:.2f} s (before {old_stop:.2f} s); "
            f"{looked} objects looked at (before {old_looked})")


def _playback_ms(scene, frames: int) -> float:
    """Best of two passes over ``frames`` frames, ms a frame (a 4-core machine's single passes differ by up to 2 x)."""
    best = float("inf")
    for _ in range(2):
        scene.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, frames + 2):
            scene.frame_set(f)
        best = min(best, (time.perf_counter() - t0) * 1000.0 / frames)
    return best


def _objects_updated(scene, wet=None) -> set:
    """Compare motion and geometry separately. A shared water shader also tags dry parts."""
    import bpy
    from ..blender import water_edge
    seen = set()

    def watch(_sc, dg):
        # The evaluated material can lack the wrapper tag. Only excuse a
        # shading-only notification if its actual wet material also changed.
        mats = {u.id.original for u in dg.updates if isinstance(u.id, bpy.types.Material)
                and u.id.original.get(water_edge.TAG) and water_edge.is_wrapped(u.id.original)}
        for u in dg.updates:
            if not isinstance(u.id, bpy.types.Object):
                continue
            ob = u.id.original
            if u.is_updated_transform:
                seen.add((ob.name, "move"))
            if u.is_updated_geometry:
                seen.add((ob.name, "shape"))
            if u.is_updated_transform or u.is_updated_geometry:
                continue
            if u.is_updated_shading and any(sl.material in mats for sl in ob.material_slots):
                if wet is not None:
                    wet.add(ob.name)
            else:
                seen.add((ob.name, "other"))

    scene.frame_set(1)
    bpy.app.handlers.frame_change_post.append(watch)
    try:
        for f in (2, 3, 4):
            scene.frame_set(f)
    finally:
        bpy.app.handlers.frame_change_post.remove(watch)
    return seen


@stress_line("stress.sea", "Sea: moving sea on a big model, ms a frame", 15, 45, requires=("stress.build",),
             what="The Build animation played again with a moving sea round the model (Rough, Simple and then "
                  "Detailed, with the foam along the hull), and once without; the background put back afterwards",
             shows="What a moving sea adds to each frame of a big model's playback, next to what any frame costs "
                   "there by itself",
             not_shown="Drawing the view and rendering (the sea's look is the same)")
def stress_sea(ctx):
    # Task 0397: study 0396 blamed the hull foam for ~21 ms a frame here. It is Blender's own cost of a frame in which
    # anything moves on ~11,000 objects (one empty with a driver costs the same); the sea adds little on top of it.
    from ..blender import surroundings, world
    scene = ctx.scene_of("stress.import_normal")
    s = scene.fresing
    frames = 20 if small() else 60
    was = (s.background, s.env_detail, s.sea_state, s.sea_moving)
    out = {}
    try:
        plain = _playback_ms(scene, frames)
        ctx.metric("playback, no sea", plain, "ms/frame")
        before = _objects_updated(scene)
        for detail in ("SIMPLE", "DETAILED"):
            s.background, s.env_detail, s.sea_state, s.sea_moving = "SEA", detail, "ROUGH", True
            world.apply(scene, s)
            _update()
            ms = _playback_ms(scene, frames)
            out[detail] = ms
            wet = set()
            extra = _objects_updated(scene, wet) - before
            ctx.metric(f"wet material only, {detail.title()}", len(wet), "objects")
            model = {o.name for o in scene.objects if not o.get(surroundings.TAG)}
            more = {n for n, _kind in extra if n in model}
            _check(not more, "the moving sea updates parts of the model at every frame: "
                   + ", ".join(sorted(more))[:200])          # (task 0397: only the sea's own objects)
            ctx.metric(f"playback with a moving sea, {detail.title()}", ms, "ms/frame")
            ctx.metric(f"the sea's own share, {detail.title()}", max(ms - plain, 0.0), "ms/frame")
    finally:
        s.background, s.env_detail, s.sea_state, s.sea_moving = was
        world.apply(scene, s)
        _update()
        scene.frame_set(1)
    _check(out["SIMPLE"] < plain + bound(15.0), f"the Simple moving sea adds {out['SIMPLE'] - plain:.1f} ms a frame")
    return (f"{plain:.1f} ms a frame without a sea; with a moving sea {out['SIMPLE']:.1f} (Simple), "
            f"{out['DETAILED']:.1f} (Detailed)")


@stress_line("stress.drag", "Stress model: dragging a joint", 4, 15, requires=("stress.build",),
             what="The crane's slew joint set to 40 values one after the other, the scene updated after each – what "
                  "dragging its value in 4 Motion > Joints does at every mouse move",
             shows="Whether the crane follows the mouse smoothly in a big model",
             not_shown="Drawing the view after each step (see the Solid view line)")
def stress_drag(ctx):
    from ..blender import animation, joints
    scene = ctx.scene_of("stress.import_normal")
    animation.clear_keys(scene)
    j = _joint(scene, ": Slew")
    times = []
    for k in range(40):
        t0 = time.perf_counter()
        joints.set_value(j, math.radians(3 * (k + 1)))
        _update()
        times.append((time.perf_counter() - t0) * 1000.0)
    joints.set_value(j, 0.0)
    _update()
    ms = sum(times) / len(times)
    ctx.metric("per step", ms, "ms")
    ctx.metric("slowest step", max(times), "ms")
    return f"{ms:.1f} ms per step (slowest {max(times):.0f} ms)"


def _drag_ms(scene, j, steps: int = 40) -> float:
    from ..blender import joints
    times = []
    for k in range(steps):
        t0 = time.perf_counter()
        joints.set_value(j, math.radians(3 * (k + 1)))
        _update()
        times.append((time.perf_counter() - t0) * 1000.0)
    joints.set_value(j, 0.0)
    _update()
    return sum(times) / len(times)


@stress_line("stress.drag_hidden", "Stress model: dragging a joint with half hidden", 30, 90, requires=("stress.build",),
             what="The bolts, nuts and washers hidden (Hide, as in 2 Structure), then the crane's slew joint dragged as "
                  "in the line above – once with them only out of sight (the eye, as the app hid them before), once disabled in "
                  "the viewports as the app hides them now; shown again at the end",
             shows="How much faster a big model drags when parts you do not need are hidden",
             not_shown="Drawing the view after each step")
def stress_drag_hidden(ctx):
    from ..blender import animation, build, logic
    scene = ctx.scene_of("stress.import_normal")
    animation.clear_keys(scene)
    j = _joint(scene, ": Slew")
    tree = logic.Tree(scene)
    hide = [ob for ob in build.iter_parts(scene) if "fasten" in str(ob.get(build.PROP_GROUP, "")).lower()]
    if not hide:                                   # no fastener group: every second part
        hide = list(build.iter_parts(scene))[::2]
    parts = sum(1 for _ in build.iter_parts(scene))
    try:
        for ob in hide:
            logic.set_hidden(ob, True, tree)
        _update()
        for ob in hide:                            # the old way: the eye only
            ob.hide_viewport = False
        _update()
        eye = _drag_ms(scene, j)
        for ob in hide:
            ob.hide_viewport = True
        _update()
        off = _drag_ms(scene, j)
    finally:
        for ob in hide:
            logic.set_hidden(ob, False, tree)
        _update()
    shown = _drag_ms(scene, j, 20)
    ctx.metric("hidden parts", len(hide), "")
    ctx.metric("parts", parts, "")
    ctx.metric("per step, hidden with the eye", eye, "ms")
    ctx.metric("per step, disabled", off, "ms")
    ctx.metric("per step, all shown", shown, "ms")
    _check(off < eye * 1.05 + 1.0, f"disabling the hidden parts did not make dragging faster ({eye:.1f} -> {off:.1f} ms)")
    return (f"{len(hide)} of {parts} parts hidden: {off:.1f} ms per step disabled, {eye:.1f} ms with the eye only "
            f"({shown:.1f} ms all shown)")


@stress_line("stress.hide", "Stress model: Hide and Show a big level, ms", 10, 30,
             requires=("stress.build",), since="0.2.669",
             what="A sub-assembly of a few hundred parts and then half of the model hidden and shown again, as Hide "
                  "selected and Show do it: first everything in one go as before task 0875b, then the picture first and "
                  "the idle check apart. An unchanged large model stays ready for Show",
             shows="How long Hide and Show hold the picture on a big model: the time before and after, and how long the "
                   "work takes that waits for a resting mouse",
             not_shown="Drawing the view after it")
def stress_hide(ctx):
    import bpy

    from ..blender import animation, build, hide_later, logic
    scene = ctx.scene_of("stress.import_normal")
    animation.clear_keys(scene)
    parts = [ob for ob in build.iter_parts(scene) if not ob.hide_get() and not ob.hide_viewport]
    few, half = parts[:300], parts[::2]
    was = hide_later.ALWAYS[0]

    def took(fn):
        t0 = time.perf_counter()
        fn()
        _update()
        return (time.perf_counter() - t0) * 1000.0

    def drawn():
        dg = bpy.context.evaluated_depsgraph_get()
        return {i.object.name for i in dg.object_instances if i.show_self}
    said = []
    try:
        for name, some in (("300 parts", few), ("half of the model", half)):
            shown = drawn()
            got = {}
            for way in (False, True):
                hide_later.ALWAYS[0] = way                # without a window the app never waits: said here
                h = took(lambda: logic.set_visible_flags_many(some, True))
                _check(hide_later.waiting() is way, "the slow half of the hide " + ("did not wait" if way else "waited"))
                pic = drawn()
                later = took(hide_later.at_rest) if way else 0.0
                _check(drawn() == pic, f"{name}: the picture changed when the slow half was done")
                s = took(lambda: logic.set_visible_flags_many(some, False))
                _check(drawn() == shown, f"{name}: Show did not restore the picture")
                got[way] = (h, s, pic, later)
            _check(got[True][2] == got[False][2], f"{name} hidden: the picture differs from the old way's")
            ctx.metric(f"before: hide {name}", got[False][0], "ms")
            ctx.metric(f"after: hide {name}", got[True][0], "ms")
            ctx.metric(f"later, the mouse at rest: {name}", got[True][3], "ms")
            ctx.metric(f"before: show {name}", got[False][1], "ms")
            ctx.metric(f"show {name}", got[True][1], "ms")
            said.append(f"{name} hidden in {got[True][0]:.0f} ms (before {got[False][0]:.0f} ms)")
    finally:
        hide_later.ALWAYS[0] = was
        logic.set_visible_flags_many(half, False)
        logic.set_visible_flags_many(few, False)
        _update()
    return "; ".join(said) + "; the same picture"


@stress_line("stress.joint_show", "Stress model: what a joint moves", 10, 20, requires=("stress.build",),
             what="The crane's slew joint clicked, as in 4 Motion > Joints: the parts it moves tinted in the view. "
                  "Timed: the click until the overlay is ready, then what one redraw of the view and of the joint's box "
                  "works out (the arrow's size, the hidden count, the parts held) and the one-time merged picture",
             shows="That clicking a joint on a big sub-assembly answers at once and the view keeps turning smoothly",
             not_shown="The graphics card's own drawing time")
def stress_joint_show(ctx):
    from ..blender import joint_show
    scene = ctx.scene_of("stress.import_normal")
    j = _joint(scene, ": Slew")
    try:
        t0 = time.perf_counter()
        joint_show.show(scene, "joint", j.name)
        click = (time.perf_counter() - t0) * 1000.0
        held = joint_show._held()
        parts = len(held["main"]) + len(held["riders"])
        times = []
        for _ in range(5):
            t0 = time.perf_counter()
            joint_show._arrow()
            joint_show.hidden_count(scene, j)
            joint_show._held()
            times.append((time.perf_counter() - t0) * 1000.0)
        t0 = time.perf_counter()
        joint_show.merged_points(j.motion, held["main"])
        merge = (time.perf_counter() - t0) * 1000.0
    finally:
        joint_show.clear()
    redraw = sum(times[1:]) / len(times[1:])
    ctx.metric("parts it moves", parts, "")
    ctx.metric("click to overlay", click, "ms")
    ctx.metric("per redraw", redraw, "ms")
    ctx.metric("merged picture, once", merge, "ms")
    return f"{parts} parts: overlay ready in {click:.0f} ms, {redraw:.1f} ms per redraw (merged picture {merge:.0f} ms, once)"


@stress_line("stress.panel_lists", "Stress model: the panels' lists and what they show, ms a redraw", 3, 10,
             requires=("stress.build",), since="0.2.662",
             what="What 6 Animation, 5 Scene & Render > Web 3D model, 4 Motion > Joints and every panel's own row ask of "
                  "the whole model at each redraw (task 0875a): where the list stands in the project, the film's camera, "
                  "the parts a joint moves, how many objects there are – each the old way and as the panels do it now, "
                  "with the same answers",
             shows="Whether the side panel follows the mouse smoothly on a big model with a built animation: the time per "
                   "redraw before and after",
             not_shown="Drawing the buttons themselves on your screen")
def stress_panel_lists(ctx):
    from types import SimpleNamespace

    import bpy

    from ..blender import build, item_path, joint_show, panel_cache
    scene = ctx.scene_of("stress.import_normal")
    s = scene.fresing
    _check(len(s.animations) > 0, "the model has no animation (the line 'joints, Build and playback' makes one)")
    a, j = s.animations[len(s.animations) - 1], _joint(scene, ": Slew")
    joint_show.clear()                                    # not the joint shown in the view: that one holds its parts

    def moved():
        main, riders = joint_show.joint_parts(scene, j)
        return main + riders

    def redraw():                                         # what the panels of one redraw ask: 16 times at least
        with panel_cache.drawing(SimpleNamespace(region=True)):
            for _ in range(16):
                n = panel_cache.state_key(scene)[1]
        return n
    asks = (("where 6 Animation's list stands", a.path_from_id, lambda: item_path.path_of(a)),
            ("the film's camera", lambda: next((o for o in scene.objects if o.get("fr_anim_camera")
                                                and o.type == "CAMERA"), None),
             lambda: panel_cache.film_camera(scene)),
            ("the parts a joint moves", moved, lambda: panel_cache.joint_parts(scene, j)),
            ("the models", lambda: build.model_roots(scene), lambda: panel_cache.model_roots(scene)),
            ("how many objects, 16 times", lambda: [len(bpy.data.objects) for _ in range(16)][-1], redraw))

    def best(fn):
        times = []
        for _ in range(5):
            t0 = time.perf_counter()
            got = fn()
            times.append((time.perf_counter() - t0) * 1000.0)
        return min(times), got
    before = after = 0.0
    searched = item_path.STATS["searched"]
    for what, old, new in asks:
        t_old, was = best(old)
        t_new, now = best(new)
        _check(was == now, f"{what}: the panel's answer differs from the one worked out afresh")
        ctx.metric(f"before: {what}", t_old, "ms")
        ctx.metric(f"after: {what}", t_new, "ms")
        before, after = before + t_old, after + t_new
    _check(item_path.STATS["searched"] == searched, "the list's place was searched through the whole project")
    _check(after < before, f"the panels' questions are not quicker than the old way ({before:.1f} -> {after:.1f} ms)")
    return f"{len(bpy.data.objects)} objects: {after:.1f} ms a redraw (the old way {before:.1f} ms); same answers"


@stress_line("stress.free_way", "Stress model: how far a joint goes until something touches", 10, 30,
             requires=("stress.build",), since="0.2.657",
             what="Find the limits (task 0852j) for every joint of the model that has one to find: the doors, the crane's slew, "
                  "its 28 m lattice boom, the hoist, the davit – each against all other parts. Nothing is changed",
             shows="How long the button takes on a big model: reading the parts (the window waits) and the work (it does not)",
             not_shown="Find joints… itself on this model")
def stress_free_way(ctx):
    from ..blender import free_way
    scene = ctx.scene_of("stress.import_normal")
    read, work, slow, found = 0.0, 0.0, "", 0
    for j in scene.fresing.joints:
        if free_way.check(scene, j):
            continue
        t0 = time.perf_counter()
        try:
            r = free_way.Reading(scene, j)
        except RuntimeError:                               # (it moves only what bends)
            continue
        t1 = time.perf_counter()
        r.work()
        t2 = time.perf_counter()
        read, found = max(read, t1 - t0), found + 1
        if t2 - t1 > work:
            work, slow = t2 - t1, j.name
    if found < 3:
        raise RuntimeError(f"only {found} joints of the model could be looked at")
    ctx.metric("reading, slowest", read * 1000.0, "ms")
    ctx.metric("work, slowest", work * 1000.0, "ms")
    return f"{found} joints: reading at most {read:.2f} s, the work at most {work:.2f} s ({slow.split(':')[-1].strip()})"


@stress_line("stress.part_show", "Stress model: a list row shows its parts", 10, 30,
             requires=("stress.import_normal",), since="0.2.404",
             what="The biggest group (bolts, nuts and washers) shown as a list row in each look of Settings > Colours > "
                  "Show a row's parts. Timed per look: the click until the drawing is ready, and what one redraw "
                  "works out (the parts held, the label with its hidden count)",
             shows="That a list row of thousands of parts answers at once and the view keeps turning smoothly; whether "
                   "it falls back to boxes (the label says so)",
             not_shown="The graphics card's own drawing time")
def stress_part_show(ctx):
    from ..blender import build
    from ..blender import part_show as PS
    from ..core import part_show as P
    scene = ctx.scene_of("stress.import_normal")
    by_group = {}
    for ob in scene.objects:
        g = ob.get(build.PROP_GROUP)
        if g and ob.type == "MESH":
            by_group.setdefault(g, []).append(ob)
    _check(bool(by_group), "no groups in the Stress model")
    group, parts = max(by_group.items(), key=lambda kv: len(kv[1]))
    worst_click, worst_redraw, notes = 0.0, 0.0, set()
    try:
        for look in P.LOOK_KEYS:
            t0 = time.perf_counter()
            PS.show(scene, parts, kind="groups", label=group, look=look)
            click = (time.perf_counter() - t0) * 1000.0
            times = []
            for _ in range(5):
                t0 = time.perf_counter()
                PS.settle()                     # what a redraw works out besides the graphics card's drawing
                PS.label_text()
                times.append((time.perf_counter() - t0) * 1000.0)
            redraw = sum(times[1:]) / len(times[1:])
            worst_click, worst_redraw = max(worst_click, click), max(worst_redraw, redraw)
            ctx.metric(f"{P.TITLES[look].lower()}: click", click, "ms")
            ctx.metric(f"{P.TITLES[look].lower()}: per redraw", redraw, "ms")
            if PS._S["plan"].note:
                notes.add(PS._S["plan"].note)
            st = PS.stats()
        ctx.metric("parts in the row", int(st.get("parts", 0)), "")
        ctx.metric("triangles", int(st.get("tris", 0)), "")
    finally:
        PS.clear()
    return (f"{len(parts)} parts of '{group}': drawing ready in {worst_click:.0f} ms at most, "
            f"{worst_redraw:.2f} ms per redraw{'; ' + ', '.join(sorted(notes)) if notes else ''}")


@stress_line("stress.ground_drag", "Stress model: dragging the whole model and a prop over the ground", 10, 30,
             requires=("stress.import_normal",),
             what="Task 0797: the whole big model, then a tool trolley beside it, dragged over the floor for 120 mouse "
                  "steps each and put back: the time to take hold and the app's own work per mouse step",
             shows="That a machine of thousands of parts follows the mouse at once (own work under 5 ms a step)",
             not_shown="Blender's own drawing of the view while it is dragged")
def stress_ground_drag(ctx):
    import math

    import bpy
    import numpy as np

    from ..blender import build, ground_drag as D, surroundings
    scene = ctx.scene_of("stress.import_normal")
    root = build.model_roots(scene)[0]
    trolley = surroundings.add_prop(scene, "TOOL_TROLLEY")
    bpy.context.view_layer.update()
    notes = []
    try:
        for what, ob, r in (("model", root, 30.0), ("prop", trolley, 4.0)):
            at = np.array(ob.matrix_world)
            if what == "model":
                t0 = time.perf_counter()
                for _ in D.prepare(scene, ob):
                    time.sleep(.001)
                ctx.metric("model: preparation at rest", time.perf_counter() - t0, "s")
            dr = D.Drag(scene, [ob])
            if what == "model":
                ctx.metric("model: prepared", int(D.STATS["prepared"]))
                ctx.metric("model: ground", dr.ground.seconds, "s")
            for i in range(120):
                a = math.radians(3.0 * i)
                dr.put(dr.x0 + r * math.cos(a), dr.y0 + r * math.sin(a), None, True)
            dr.put_back()
            _check(np.abs(np.array(ob.matrix_world) - at).max() < 1e-5, f"the {what} moved though it was put back")
            step = 1000.0 * float(np.median(dr.times))
            ctx.metric(f"{what}: take hold", dr.start_s, "s")
            ctx.metric(f"{what}: per mouse step", step, "ms")
            ctx.metric(f"{what}: slowest step", 1000.0 * max(dr.times), "ms")
            _check(step < bound(5.0), f"a mouse step with the {what} took {step:.1f} ms, more than {bound(5.0):.0f}")
            notes.append(f"{what} {step:.2f} ms a step")
    finally:
        bpy.data.objects.remove(trolley)
    return ", ".join(notes)


@stress_line("stress.find_in", "Stress model: right-click Find in opens at once", 5, 15,
             requires=("stress.build",), since="0.2.484",
             what="Right-click Find in on three parts of the big model – a part the slew joint moves, a bolt of the "
                  "biggest group and a part deep in a sub-assembly: the time from the right-click until its lines are "
                  "worked out (paint group, sorting rule, joints, every list), first and again",
             shows="That the Find in sub-menu opens at once on a model of thousands of parts, and that a right-click "
                   "never passes over every part",
             not_shown="Blender's own drawing of the menu")
def stress_find_in(ctx):
    from ..blender import build, context_menu, find_in as FI, part_rows as PR
    from ..core import find_in as F
    scene = ctx.scene_of("stress.import_normal")
    j = _joint(scene, ": Slew")
    motion = j.motion
    moved = next((o for o in scene.objects if o.type == "MESH" and o.parent is not None
                  and any(p is motion for p in _parents(o))), None)
    _check(moved is not None, "the slew joint moves no part")
    by_group = {}
    deepest, depth = None, -1
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        g = ob.get(build.PROP_GROUP)
        if g:
            by_group.setdefault(g, []).append(ob)
        d = len(_parents(ob))
        if d > depth:
            deepest, depth = ob, d
    bolt = max(by_group.values(), key=len)[0] if by_group else deepest
    scans = PR.GROUP_SCANS[0]
    worst, notes = 0.0, []
    for what, ob in (("moved part", moved), ("bolt", bolt), ("deep part", deepest)):
        times = []
        for _ in range(2):
            context_menu.OPENED[0] += 1                 # a new right-click each time: nothing kept
            t0 = time.perf_counter()
            got = FI.places(scene, ob)
            times.append((time.perf_counter() - t0) * 1000.0)
        ctx.metric(f"{what}: first", times[0], "ms")
        ctx.metric(f"{what}: again", times[1], "ms")
        worst = max(worst, times[1])
        notes.append(f"{what} {len(got)} lines")
        if ob is moved:
            _check(any(p.key == "joints" and p.how == F.MOVES for p in got),
                   f"Find in of {ob.name} does not name the joint that moves it")
    _check(PR.GROUP_SCANS[0] == scans, "a right-click passed over every part (the group index was rebuilt)")
    _check(worst < bound(1000.0), f"Find in took {worst:.0f} ms to work out its lines")
    ctx.metric("parts", sum(1 for o in scene.objects if o.type == "MESH"), "")
    return f"{', '.join(notes)}; the slowest {worst:.1f} ms"


def _parents(ob) -> list:
    out, p = [], ob.parent
    while p is not None:
        out.append(p)
        p = p.parent
    return out


@stress_line("stress.clash", "Stress model: clash check of the animation", 40, 80, requires=("stress.build",),
             what="Check for clashes on the 10 s animation: the crane slews over the roof, the hook goes down, the "
                  "doors open",
             shows="How long the clash check takes when a few hundred moving parts pass 11,000 standing ones (task "
                   "0474: the parts out of reach are left out and the pair tests run in helper programs; the memory "
                   "counts the helpers too)",
             not_shown="The red parts in the view")
def stress_clash(ctx):
    from ..blender import animation, clash
    scene = ctx.scene_of("stress.import_normal")
    a = scene.fresing.animations.get("Stress") or _animation(scene, 2.0 if small() else 10.0)
    animation.bake(scene, a)
    t0 = time.time()
    run = clash.check(scene, store=False)
    secs = time.time() - t0
    st = run.stats
    ctx.metric("clash check", secs, "s")
    ctx.metric("moments", st["moments"] + st["between"], "")
    ctx.metric("clashes", len(run.rows), "")
    # task 0474: the standing parts no moving part can reach are left out; the pair tests run in helper programs
    ctx.metric("parts left out", st.get("left_out", 0), "")
    ctx.metric("helpers", st.get("helpers", 0), "")
    ctx.metric("reading the motion", st["read_s"], "s")
    ctx.metric("motion kept", st.get("motion_mb", 0.0), "MB")
    _check(st["moments"] > 0, "the check went through no frame")
    return (f"{st['parts']} parts ({st.get('left_out', 0)} out of reach), {st['moments']} frames + {st['between']} "
            f"between, {st.get('helpers', 0)} helpers: {len(run.rows)} clashes")


@stress_line("stress.save", "Stress model: save and open", 5, 15, requires=("stress.build",),
             what="The project with the model, its joints and animation saved as a .blend file, then opened again",
             shows="Save and open times, file size and memory before and after switching to a small project",
             not_shown="A slow network drive")
def stress_save(ctx):
    import bpy
    ctx.scene_of("stress.import_normal")
    path = os.path.join(ctx.work, "Stress project.blend")
    t0 = time.time()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    ctx.metric("save", time.time() - t0, "s")
    ctx.metric("project file", round(os.path.getsize(path) / 1e6, 1), "MB")
    # Measure resident memory outside both timers, before opening the big project again.
    ctx.metric("memory before switch", round(current_memory_mb()), "MB")
    _check("FINISHED" in bpy.ops.wm.read_homefile(use_empty=True), "could not open an empty project")
    ctx.metric("memory on small project", round(current_memory_mb()), "MB")
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=path)
    ctx.metric("open", time.time() - t0, "s")
    scene = bpy.context.scene
    _check(_joint(scene, ": Slew") is not None, "the joints are gone after opening the project again")
    return f"{os.path.getsize(path) / 1e6:.0f} MB"


@stress_line("stress.backup", "Stress model: an automatic backup", 2, 10, requires=("stress.save",),
             what="An automatic backup copy of the open big project written into a temporary folder (what the app does "
                  "every few minutes while you work)",
             shows="How long the app is busy with a backup of a big project",
             not_shown="Cleaning up old backups (the Full check tests that)")
def stress_backup(ctx):
    from ..blender import backups
    path = os.path.join(ctx.work, "Backups", "Stress project backup.blend")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    t0 = time.perf_counter()
    backups.write_copy(path)
    secs = time.perf_counter() - t0
    _check(os.path.isfile(path), "no backup was written")
    ctx.metric("backup", secs, "s")
    ctx.metric("backup file", round(os.path.getsize(path) / 1e6, 1), "MB")
    return f"{secs:.1f} s"


@stress_line("stress.undo", "Stress model: Undo after a big action", 10, 30, requires=("stress.save",),
             what="Every part sorted into groups again (Sort parts) and then undone with Undo, as Ctrl+Z does",
             shows="How long you wait for Undo in a big project (Blender keeps a copy of the whole project per step)",
             not_shown="Undo of an import or a model update (it works the same way: the whole project)")
def stress_undo(ctx):
    import bpy

    from ..blender import build
    scene = bpy.context.scene
    n = sum(1 for _ in build.iter_parts(scene))
    bpy.ops.ed.undo_push(message="Before the stress action")
    t0 = time.time()
    res = bpy.ops.fresing.apply_rules()
    ctx.metric("sort parts", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"Sort parts returned {res}")
    t0 = time.time()
    bpy.ops.ed.undo_push(message="Sort parts")         # what a button with Undo does after its work
    ctx.metric("undo step", time.time() - t0, "s")
    if not bpy.ops.ed.undo.poll():
        from .core import Skipped
        raise Skipped("skipped: no undo history here (Blender as a Python module keeps none)")
    t0 = time.time()
    res = bpy.ops.ed.undo()
    ctx.metric("undo", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"Undo returned {res}")
    _check(sum(1 for _ in build.iter_parts(bpy.context.scene)) == n, "the parts changed with the Undo")
    return None


@stress_line("stress.render", "Stress model: Render image 4K", 20, 40, requires=("stress.import_normal",),
             what="Render image of the whole model from a three-quarter view: 3840 x 2160, Preview, on the graphics "
                  "card (without one: Draft on the processor, 480 x 270)",
             shows="Render time and whether a big model fits the graphics card's memory at 4K",
             not_shown="Final quality (about 4 times the samples), graphics-card memory use (not readable here)")
def stress_render(ctx):
    import bpy

    from ..blender import render
    scene = bpy.context.scene
    if scene.camera is None:
        _camera(scene)
    s = scene.fresing
    s.out_format = "custom"
    if ctx.has_gpu:
        s.out_custom_w, s.out_custom_h, quality = 3840, 2160, "preview"
    else:
        s.out_custom_w, s.out_custom_h, quality = 960, 540, "draft"
    s.use_gpu = ctx.has_gpu
    path = os.path.join(ctx.work, "stress_4k.png")
    info = render.render_still(scene, s, quality, filepath=path)
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "stress_render", "Stress model, Render image", model_check=False, width=760,
                settings=f"{info['size'][0]} × {info['size'][1]}, Cycles {quality}, {info['device']}")
    return f"{info['size'][0]} × {info['size'][1]} in {info['seconds']:.0f} s on {info['device']}"


@stress_line("stress.web3d", "Stress model: web 3D model", 50, 100, requires=("stress.import_normal",),
             what="The whole model saved as a web 3D model (.glb, Texture size 1024, compressed: the panel's default) "
                  "and read back",
             shows="How long the web 3D export of a very big model takes and how big the file gets",
             not_shown="How fast a browser shows it (open the page on a phone)")
def stress_web3d(ctx):
    import bpy

    from ..blender import web3d
    from ..core import web3d as core
    out = web3d.export(bpy.context.scene, os.path.join(ctx.work, "web3d", "Stress model.glb"), size=1024, light="LIVE")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("file", round(len(data) / 1e6, 1), "MB")
    return out["text"]


@stress_line("stress.travel_check", "Stress model: the travel check before a web page or a copy, ms", 1, 10,
             requires=("stress.import_normal",),
             what="the walk of the travel check (task 0512) over the whole big model – it looks only for the stamp "
                  "fr_lib of the asset libraries and at linked files – without any library asset, then with one "
                  "stamped prop: the time and that only the prop is listed",
             shows="The time a web 3D export or Save Copy waits before its file window on a big model",
             not_shown="The question window itself; the export")
def stress_travel_check(ctx):
    import bpy

    from ..blender import travel_check as tc
    from ..core import libraries as core
    scene = ctx.scene_of("stress.import_normal")
    t0 = time.perf_counter()
    res = tc.check(scene, "page")
    plain = (time.perf_counter() - t0) * 1000.0
    _check(not res.asks, "the big model alone asks about something")
    ob = bpy.data.objects.new("fr stress travel prop", None)
    scene.collection.objects.link(ob)
    core.stamp(ob, core.sidecar("Prop", "prop", "address", licence="Editorial", pass_on=False))
    try:
        t0 = time.perf_counter()
        res = tc.check(scene, "project")
        one = (time.perf_counter() - t0) * 1000.0
        _check([r.item.name for r in res.listed] == [ob.name], "the stamped prop is not the one listed")
    finally:
        bpy.data.objects.remove(ob)
    ctx.metric("the walk, no library asset", plain, "ms")
    ctx.metric("the walk, one stamped prop", one, "ms")
    return f"{len(bpy.data.objects)} objects: {plain:.1f} ms, with one stamped prop {one:.1f} ms"


@stress_line("stress.update", "Stress model: model update with about 1 % changed", 70, 150, requires=("stress.save",),
             what="A second revision of the model (about 1 % of the placed parts changed: cables re-routed, a cabinet "
                  "type, a spool, valve bonnets, the boom's sheave) is made and read in with Model update",
             shows="How long a model update of a big model takes when only a few parts changed (unchanged parts keep "
                   "their meshes: 'N of M parts reused'), and that the joints stay",
             not_shown="An update where most parts changed (about a fresh import)")
def stress_update(ctx):
    import bpy

    from ..blender import build, joints
    scene = bpy.context.scene
    n_joints = len(scene.fresing.joints)
    t0 = time.time()
    if ship_size():                                   # the ship's revision B is kept like revision A (task 0659c)
        from ..blender import ops_import
        from ..importer import runner as import_runner
        out, info, _made = kept_ship(ship_cache_root(), ship_size(), "B")
        import shutil                                 # an earlier run's import of it: read the file itself again
        shutil.rmtree(import_runner.ImportJob(out, "normal", ops_import.cache_root()).cache_dir, ignore_errors=True)
    else:
        out = os.path.join(ctx.work, "stress_topside_rev_b.step")
        info = make_model(out, revision="B")
    ctx.metric("make revision B", time.time() - t0, "s")
    ctx.metric("parts changed", info["changed_placed"], "")
    ctx.metric("share changed", round(100.0 * info["changed_placed"] / max(1, info["placed"]), 1), "%")
    root = _root(scene)
    t0 = time.time()
    res = bpy.ops.fresing.import_step(filepath=out, quality="normal", update_root=root.name)
    secs = time.time() - t0
    _check(res == {"FINISHED"}, f"the model update returned {res}: {scene.fresing.last_message}")
    _update()
    ctx.metric("model update", secs, "s")
    scene = bpy.context.scene
    _check(len(scene.fresing.joints) == n_joints and all(joints.is_valid(j) for j in scene.fresing.joints),
           "the model update lost joints")
    parts = sum(1 for _ in build.iter_parts(scene))
    _check(parts >= info["placed"] * 0.99, f"only {parts} of {info['placed']} parts after the update")
    root = _root(scene)
    reused, unique = 0, 0                       # task 0324: unchanged parts keep their meshes
    try:
        with open(os.path.join(root.get("fr_cache", ""), "tree.json"), encoding="utf-8") as fh:
            stats = json.load(fh).get("stats", {})
        reused, unique = int(stats.get("parts_reused", 0)), int(stats.get("unique_parts", 0))
    except (OSError, ValueError, TypeError):
        pass
    ctx.metric("parts reused", reused, "")
    try:
        for name, secs in json.loads(root.get("fr_update_stats", "{}")).items():
            if name in ("build new", "take apart", "remove old"):
                ctx.metric(f"update: {name}", secs, "s")
    except (ValueError, TypeError, AttributeError):
        pass
    return (f"{info['changed_placed']} of {info['placed']} parts changed; {reused} of {unique} parts reused; "
            "joints kept")


def write_table(run, folder: str) -> str:
    """The Stress table next to the report (CSV, opens in Excel); returns its path."""
    from . import core
    path = os.path.join(folder, TABLE_NAME)
    core.write_text(path, core.stress_csv(run))
    return path
