"""Task 0770: the pieces of a full GitHub run, run on ONE Linux machine – a web machine, a Linux PC or WSL2 on Windows.

    python3 tools/local_run.py --setup              # installs what is missing (Blender, the venv, xvfb …), then checks
    python3 tools/local_run.py                      # every Linux piece of a full run, the PC's cores in use
    python3 tools/local_run.py --gpu                # the same, renders on the graphics card (CUDA / OptiX)
    python3 tools/local_run.py --only 1,7,r3,demo   # some pieces (names as on GitHub: 7 = "Linux - test suite 7")
    python3 tools/local_run.py --sample             # a few pieces of every kind (~1 h on 4 cores): a first measure
    python3 tools/local_run.py --resume             # go on with the newest run that did not finish
    python3 tools/local_run.py --plan               # list the pieces with their planned minutes, run nothing
    python3 tools/local_run.py --gpu-list           # the tests that could check more with a graphics card

The plan is GitHub's own: ``tools/ci_layout.plan()`` – the same pytest pieces (files, shards, xdist or plain, the
packaged self-test), the demo piece and the real-app pieces (whole tests and pieces of the PC check / Heavy / test
tour) with the same commands as ``.github/workflows/tests.yml``. The Windows parts need Windows: they are listed in the
result with their planned minutes and not run.

**Like a GitHub runner, every piece starts clean:** its own git worktree of the commit (``git clean`` between pieces;
one per slot), its own home folder and temp folder (no Blender at ``~/blender-5.2.3``, no import cache, nothing a
piece before it left), ``FRESING_SELFTEST_NO_GPU=1`` and the PC's graphics card hidden – except with ``--gpu``. Never
the PC's own screen, also not with ``--gpu``: Cycles needs none, and in WSL2 Blender would open on the Windows desktop
and stop there (52 pieces, 22 Dec 2026). So the windows and EEVEE are still drawn by the processor with ``--gpu``.

**Measured per piece** (a sampler reads ``/proc`` every ``SAMPLE_S`` seconds for the piece's whole process tree):
wall time, processor time (user + system of every process of the piece), the average number of cores it kept busy,
peak memory (PSS – shared libraries counted once – and RSS), the largest single process, disk written (``write_bytes``)
and the disk its folders still held at its end; with ``--gpu`` the card's peak memory and use while it ran. For the
run: the whole time, the machine's peak memory / swap / disk in use, its average processor use, a single-thread
yardstick (``tests/steady.py``: 1.0 = the 4-core web machine of 15 Dec 2026) and what the machine is (cores, threads,
memory, card, WSL or not). ``tools/local_sizing.py`` reads the result files.

**The result:** ``~/fr-local/<host>-<date>[-gpu]/result.json`` (one file, rewritten after every piece – send this one),
beside it ``pieces/<name>/`` with each piece's log. Stopped (Ctrl+C, the PC turned off): ``--resume`` goes on with the
pieces not finished (``--retry-failed`` runs the failed ones again too).

Pieces run longest first (as GitHub's matrices), ``--max-parallel`` at a time (default: one per 4 threads, as a
GitHub runner has 4 cores; each pytest piece runs ``--workers`` xdist workers, default 4 like GitHub). A piece starts
only while the machine has ``--min-free-gb`` memory free.

Set-up (``--setup``, plain Ubuntu 24.04 / WSL2): the system packages with ``sudo apt-get`` (the list of
``tools/web_setup.sh``), then ``web_setup.sh``'s own parts – Blender 5.2.3 (checked against its SHA-256), the venv
``~/venv`` with ``tools/requirements-dev.txt`` and the Linux wheels. Ubuntu 24.04 has Python 3.12 and ``bpy`` needs
3.13: without a ``python3.13`` the venv is made from **Blender's own Python 3.13** (measured on the web machine:
``bpy``, ``OCP`` and numpy import from such a venv).
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import platform
import queue
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

FORMAT = 1                                           # result.json's format (local_sizing.py reads it)
BLENDER_VERSION = "5.2.3"
HOME = os.path.expanduser("~")
VENV = os.environ.get("FR_VENV", os.path.join(HOME, "venv"))
BLENDER = os.environ.get("FR_BLENDER", os.path.join(HOME, f"blender-{BLENDER_VERSION}",
                                                    f"blender-{BLENDER_VERSION}-linux-x64", "blender"))
WHEELS = os.environ.get("FR_WHEELS", os.path.join(HOME, "linux-wheels"))
OUT_ROOT = os.environ.get("FR_LOCAL_OUT", os.path.join(HOME, "fr-local"))
SAMPLE_S = 2.0                                       # s between two looks at /proc
GPU_SAMPLE_S = 4.0                                   # s between two calls of nvidia-smi (with --gpu)
TIMEOUT_MIN = 45.0                                   # a piece's time limit here (GitHub: 15, or 1.5 x its plan)
KEEP_ENV = ("PATH", "LANG", "LC_ALL", "TERM", "USER", "LOGNAME", "SHELL", "TZ", "LD_LIBRARY_PATH",
            "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy",
            "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "PIP_CERT", "NODE_EXTRA_CA_CERTS",
            "WSL_DISTRO_NAME", "WSL_INTEROP", "WSLENV")
# Without --gpu a card in the PC is hidden: FRESING_SELFTEST_NO_GPU alone only changes what the app says when Cycles finds
# no card – the owner's first run "without the card" (21 Dec 2026) rendered on his RTX 3090 all the same.
HIDE_CARD = {"CUDA_VISIBLE_DEVICES": "-1", "HIP_VISIBLE_DEVICES": "-1"}
CERTIFICATES = "/etc/ssl/certs/ca-certificates.crt"              # Ubuntu's own
CARD_USED = re.compile(r"GPU \((CUDA|OPTIX|HIP|ONEAPI)\)")      # render.setup_gpu()'s text in a piece's log

# What a test text says when a graphics card would let it check more (--gpu-list, and the skips of a run)
GPU_WORDS = re.compile(r"no GL context|EEVEE cannot|EEVEE could not|no graphics card|NO_GPU|use_gpu=True|"
                       r"graphics card", re.I)


# ----------------------------------------------------------------------------------------------- the plan's pieces

def pieces_of(p: dict) -> list[dict]:
    """The Linux pieces of a plan of ``ci_layout.plan()`` with what runs them: [{"id", "kind", "github", "planned",
    "spec"}], longest planned first (GitHub starts every matrix with its longest)."""
    import ci_layout as L
    out = []
    for g in p["pytest"]:
        out.append({"id": g["name"], "kind": "pytest", "github": "Linux - test suite " + g["label"],
                    "planned": round(L.SETUP["pytest"] + g["minutes"], 2),
                    "spec": {k: g[k] for k in ("files", "shards", "xdist", "workers", "selftest", "skips") if k in g}})
    for g in p["demo"]:
        out.append({"id": "demo", "kind": "demo", "github": "Linux - test suite " + g["label"],
                    "planned": round(L.SETUP["demo"] + g["minutes"], 2),
                    "spec": {"files": g["files"], "skips": g["skips"]}})
    for g in p["realapp"]:
        out.append({"id": g["name"], "kind": "real", "github": "Linux - real app " + g["name"],
                    "planned": round(L.SETUP["real"] + g["minutes"], 2),
                    "spec": {"tests": g["tests"], "pcc": g["pcc"], "what": g["what"], "checks": g["checks"]}})
    out.sort(key=lambda x: (-x["planned"], x["id"]))
    return out


def windows_of(p: dict) -> list[dict]:
    import ci_layout as L
    return [{"id": "w" + w["name"], "github": f"Windows - install {w['name']}: {w['what']}",
             "planned": round(L.SETUP["win"] + w["minutes"], 2)} for w in p["windows"]]


def plan_hash(pieces: list[dict]) -> str:
    return hashlib.sha256(json.dumps([(x["id"], x["spec"]) for x in pieces], sort_keys=True).encode()).hexdigest()[:12]


def what_kind(x: dict) -> str:
    """A piece's sub-kind for --sample / --only: pytest | pytest-plain | pytest-selftest | demo | real | r-pccheck |
    r-heavy | r-tour."""
    s = x["spec"]
    if x["kind"] == "pytest":
        return "pytest-selftest" if s["selftest"] else ("pytest" if s["xdist"] else "pytest-plain")
    if x["kind"] == "real" and s["pcc"]:
        kinds = {c["pcc"] for c in json.loads(s["pcc"])}
        return {"full": "r-pccheck", "heavy": "r-heavy", "tour": "r-tour"}[sorted(kinds)[0]]
    return x["kind"]


def pick(pieces: list[dict], only: str = "", sample: bool = False) -> list[dict]:
    """The pieces a run takes. ``only``: comma-separated ids (``7``, ``r3``, ``demo``) or kinds (``pytest``, ``real``,
    ``r-pccheck`` …). ``sample``: the two longest pytest pieces, the longest plain one and the one with the
    self-test, the longest real-app piece and one PC-check and one tour piece (the shortest of each, to save time)."""
    if sample:
        got, seen = [], set()

        def add(x):
            if x and x["id"] not in seen:
                seen.add(x["id"])
                got.append(x)
        add(next((x for x in pieces if x["id"] == "1"), None))
        add(next((x for x in pieces if x["id"] == "2"), None))
        for k in ("pytest-plain", "pytest-selftest"):
            add(next((x for x in pieces if what_kind(x) == k and x["id"] not in seen), None))
        add(next((x for x in pieces if x["kind"] == "real"), None))
        for k in ("r-pccheck", "r-tour"):
            add(min((x for x in pieces if what_kind(x) == k), key=lambda x: x["planned"], default=None))
        return got
    if not only:
        return list(pieces)
    want = [w.strip() for w in only.split(",") if w.strip()]
    return [x for x in pieces if x["id"] in want or x["kind"] in want or what_kind(x) in want]


# ----------------------------------------------------------------------------------------------- the machine

def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def meminfo() -> dict[str, int]:
    """/proc/meminfo in bytes."""
    out = {}
    for line in _read("/proc/meminfo").splitlines():
        k, _, v = line.partition(":")
        parts = v.split()
        if parts:
            out[k] = int(parts[0]) * (1024 if len(parts) > 1 else 1)
    return out


def cpu_info() -> dict:
    text = _read("/proc/cpuinfo")
    model = next((ln.split(":", 1)[1].strip() for ln in text.splitlines() if ln.startswith("model name")), "")
    cores, phys, core = set(), None, None
    for ln in text.splitlines():
        if ln.startswith("physical id"):
            phys = ln.split(":")[1].strip()
        elif ln.startswith("core id"):
            core = ln.split(":")[1].strip()
        elif not ln.strip():
            if core is not None:
                cores.add((phys, core))
            phys = core = None
    if core is not None:
        cores.add((phys, core))
    threads = os.cpu_count() or 1
    try:
        usable = len(os.sched_getaffinity(0))
    except AttributeError:
        usable = threads
    return {"model": model or platform.processor(), "cores": len(cores) or threads, "threads": threads,
            "usable_threads": usable}


def gpu_info() -> list[dict]:
    """The NVIDIA cards nvidia-smi sees (WSL2: /usr/lib/wsl/lib/nvidia-smi), [] without one."""
    exe = shutil.which("nvidia-smi") or ("/usr/lib/wsl/lib/nvidia-smi" if os.path.exists("/usr/lib/wsl/lib/nvidia-smi")
                                         else None)
    if not exe:
        return []
    try:
        r = subprocess.run([exe, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return []
    cards = []
    for ln in r.stdout.splitlines():
        parts = [s.strip() for s in ln.split(",")]
        if len(parts) >= 3:
            cards.append({"name": parts[0], "memory_mb": int(float(parts[1] or 0)), "driver": parts[2]})
    return cards


def machine(out: str) -> dict:
    m = meminfo()
    os_rel = dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', _read("/etc/os-release"), re.M))
    du = shutil.disk_usage(out)
    try:
        fs = subprocess.run(["df", "--output=fstype", out], capture_output=True, text=True, timeout=10).stdout.split()[-1]
    except (OSError, IndexError, subprocess.TimeoutExpired):
        fs = ""
    return {"host": socket.gethostname(), "cpu": cpu_info(), "memory_gb": round(m.get("MemTotal", 0) / 2**30, 1),
            "swap_gb": round(m.get("SwapTotal", 0) / 2**30, 1), "gpus": gpu_info(),
            "wsl": "microsoft" in _read("/proc/version").lower(), "kernel": platform.release(),
            "os": os_rel.get("PRETTY_NAME", platform.platform()), "disk_free_gb": round(du.free / 2**30, 1),
            "disk_total_gb": round(du.total / 2**30, 1), "filesystem": fs, "python": platform.python_version()}


def yardstick(python: str) -> float | None:
    """tests/steady.py's yardstick in the venv's Python, best of 5, as a speed: 1.0 = the 4-core web machine of 15 Dec
    2026 (Y_REF), 1.3 = 30 % quicker per thread."""
    code = ("import sys; sys.path.insert(0, 'tests'); import steady; "
            "print(min(steady.yardstick() for _ in range(5)), steady.Y_REF)")
    try:
        r = subprocess.run([python, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
        best, ref = (float(v) for v in r.stdout.split()[-2:])
        return round(ref / best, 3)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


# ----------------------------------------------------------------------------------------------- the sampler

class Sampler(threading.Thread):
    """Every SAMPLE_S seconds: the process tree of every running piece (from /proc), summed; the machine's memory,
    swap, disk in use and processor use. Processes are told apart by (pid, start time)."""

    def __init__(self, disk_path: str, gpu: bool):
        super().__init__(daemon=True)
        self.lock = threading.Lock()
        self.roots: dict[str, int] = {}                  # piece id -> root pid
        self.stats: dict[str, dict] = {}
        self.disk_path, self.gpu = disk_path, gpu
        self.stop_ev = threading.Event()
        m = meminfo()
        self.mem_base = m.get("MemTotal", 0) - m.get("MemAvailable", 0)
        self.disk_base = shutil.disk_usage(disk_path).used
        self.peak = {"mem_used": self.mem_base, "swap_used": m.get("SwapTotal", 0) - m.get("SwapFree", 0),
                     "disk_used": self.disk_base, "running": 0}
        self.cpu_busy = self.cpu_all = 0
        self._cpu0 = self._cpu_now()
        self.own_cpu = 0.0
        self.gpu_last = 0.0
        self.tick = os.sysconf("SC_CLK_TCK")
        self.page = os.sysconf("SC_PAGE_SIZE")

    @staticmethod
    def _cpu_now() -> tuple[int, int]:
        f = _read("/proc/stat").splitlines()[0].split()[1:]
        v = [int(x) for x in f]
        idle = v[3] + (v[4] if len(v) > 4 else 0)
        return sum(v) - idle, sum(v)

    def add(self, piece: str, pid: int) -> None:
        with self.lock:
            self.roots[piece] = pid
            self.stats[piece] = {"procs": {}, "pss": 0, "rss": 0, "one": 0, "gpu_mem": 0, "gpu_util": [],
                                 "running_with": 0}

    def done(self, piece: str) -> dict:
        """The piece's totals (call once its root has ended)."""
        self.sample_once()
        with self.lock:
            self.roots.pop(piece, None)
            s = self.stats.pop(piece)
        procs = s["procs"].values()
        util = s["gpu_util"]
        return {"cpu_s": round(sum(p["cpu"] for p in procs) / self.tick, 1),
                "peak_pss_mb": round(s["pss"] / 2**20), "peak_rss_mb": round(s["rss"] / 2**20),
                "max_process_mb": round(s["one"] / 2**20), "written_mb": round(sum(p["wb"] for p in procs) / 2**20),
                "processes": len(s["procs"]), "running_with": s["running_with"],
                **({"gpu_mem_mb": s["gpu_mem"], "gpu_util_pct": round(sum(util) / len(util), 1) if util else 0.0}
                   if self.gpu else {})}

    def _tree(self) -> dict[int, list[int]]:
        kids: dict[int, list[int]] = {}
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            st = _read(f"/proc/{d}/stat")
            if not st:
                continue
            try:
                ppid = int(st[st.rindex(")") + 2:].split()[1])
            except (ValueError, IndexError):
                continue
            kids.setdefault(ppid, []).append(int(d))
        return kids

    def _proc(self, pid: int) -> tuple | None:
        st = _read(f"/proc/{pid}/stat")
        if not st:
            return None
        f = st[st.rindex(")") + 2:].split()
        cpu = int(f[11]) + int(f[12])                    # utime + stime (ticks)
        start, rss = int(f[19]), int(f[21]) * self.page
        pss = rss
        for ln in _read(f"/proc/{pid}/smaps_rollup").splitlines():
            if ln.startswith("Pss:"):
                pss = int(ln.split()[1]) * 1024
                break
        wb = 0
        for ln in _read(f"/proc/{pid}/io").splitlines():
            if ln.startswith("write_bytes:"):
                wb = int(ln.split()[1])
                break
        return start, cpu, rss, pss, wb

    def sample_once(self) -> None:
        t0 = time.process_time()
        with self.lock:
            roots = dict(self.roots)
        kids = self._tree() if roots else {}
        gpu_mem = gpu_util = None
        if self.gpu and roots and time.time() - self.gpu_last >= GPU_SAMPLE_S:
            self.gpu_last = time.time()
            g = _gpu_now()
            if g:
                gpu_mem, gpu_util = g
        for piece, root in roots.items():
            todo, seen = [root], []
            while todo:
                p = todo.pop()
                seen.append(p)
                todo += kids.get(p, [])
            pss = rss = one = 0
            with self.lock:
                s = self.stats.get(piece)
                if s is None:
                    continue
                for pid in seen:
                    got = self._proc(pid)
                    if not got:
                        continue
                    start, cpu, r, ps, wb = got
                    rec = s["procs"].setdefault((pid, start), {"cpu": 0, "wb": 0})
                    rec["cpu"], rec["wb"] = max(rec["cpu"], cpu), max(rec["wb"], wb)
                    rss, pss, one = rss + r, pss + ps, max(one, r)
                s["pss"], s["rss"], s["one"] = max(s["pss"], pss), max(s["rss"], rss), max(s["one"], one)
                s["running_with"] = max(s["running_with"], len(roots) - 1)
                if gpu_mem is not None:
                    s["gpu_mem"] = max(s["gpu_mem"], gpu_mem)
                    s["gpu_util"].append(gpu_util)
        m = meminfo()
        self.peak["mem_used"] = max(self.peak["mem_used"], m.get("MemTotal", 0) - m.get("MemAvailable", 0))
        self.peak["swap_used"] = max(self.peak["swap_used"], m.get("SwapTotal", 0) - m.get("SwapFree", 0))
        try:
            self.peak["disk_used"] = max(self.peak["disk_used"], shutil.disk_usage(self.disk_path).used)
        except OSError:
            pass
        self.peak["running"] = max(self.peak["running"], len(roots))
        self.own_cpu += time.process_time() - t0

    def run(self) -> None:
        while not self.stop_ev.wait(SAMPLE_S):
            try:
                self.sample_once()
            except Exception as e:  # noqa: BLE001 - a look that failed must never stop the run
                print(f"(sampler: {e})", flush=True)

    def machine_cpu(self) -> float:
        """The machine's average processor use since the start, 0 … 1."""
        busy, total = self._cpu_now()
        return round((busy - self._cpu0[0]) / max(1, total - self._cpu0[1]), 3)


def _gpu_now() -> tuple[int, float] | None:
    exe = shutil.which("nvidia-smi") or "/usr/lib/wsl/lib/nvidia-smi"
    try:
        r = subprocess.run([exe, "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        a, b = r.stdout.splitlines()[0].split(",")
        return int(float(a)), float(b)
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


# ----------------------------------------------------------------------------------------------- one piece

def folder_mb(path: str) -> int:
    total = 0
    for dirpath, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.lstat(os.path.join(dirpath, f)).st_blocks * 512
            except OSError:
                pass
    return round(total / 2**20)


def piece_env(piece_dir: str, opts) -> dict:
    """A clean environment like a fresh GitHub runner's: own home and temp folder, the venv first on PATH, GitHub's
    workflow variables, no screen (each test starts its own Xvfb); without --gpu the graphics card is hidden."""
    home, tmp = os.path.join(piece_dir, "home"), os.path.join(piece_dir, "tmp")
    os.makedirs(home, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    env = {k: os.environ[k] for k in KEEP_ENV if k in os.environ}
    env.update(HOME=home, TMPDIR=tmp, PYTHONUNBUFFERED="1", PYTHONUTF8="1", FRESING_PCCHECK_NO_OPEN="1",
               CI_LOCAL_RUN="1", PATH=os.path.join(VENV, "bin") + os.pathsep + env.get("PATH", "/usr/bin:/bin"))
    if "SSL_CERT_FILE" not in env and os.path.isfile(CERTIFICATES):
        env["SSL_CERT_FILE"] = CERTIFICATES             # a venv made from Blender's own Python does not find them itself
    if not opts.gpu:
        env.update(HIDE_CARD, FRESING_SELFTEST_NO_GPU="1")
    if os.path.isdir("/usr/lib/wsl/lib"):                    # WSL2: the card's libraries (CUDA, nvidia-smi)
        env["LD_LIBRARY_PATH"] = "/usr/lib/wsl/lib" + (os.pathsep + env["LD_LIBRARY_PATH"]
                                                       if env.get("LD_LIBRARY_PATH") else "")
    return env


def steps_of(x: dict, piece_dir: str, opts) -> list[tuple[str, list[str], dict]]:
    """(name, command, extra env) of the piece's steps – the commands of .github/workflows/tests.yml."""
    py = os.path.join(VENV, "bin", "python")
    s = x["spec"]
    res = os.path.join(piece_dir, "results")
    common = ["-q", "-rfE", "--durations=0", "--durations-min=20", "--disable-warnings", "-p", "no:cacheprovider",
              "--junitxml=" + os.path.join(res, "pytest.xml")]
    if x["kind"] == "pytest":
        out = []
        if s["files"]:
            n = ["-n", str(min(opts.workers, s.get("workers", 4))), "--dist", "loadfile", "--no-loadscope-reorder"] if s["xdist"] else []
            out.append(("pytest", [py, "-m", "pytest", *s["files"].split(), *n, "-p", "ci_shard", *common],
                        {"FR_SHARDS": s["shards"], "PYTHONPATH": "tools"}))
            out.append(("verdict", [py, "tools/ci_pytest_summary.py", os.path.join(res, "pytest.xml"), "--max-skipped",
                                    str(s["skips"]), "--title", "piece " + x["id"]], {}))
        if s["selftest"]:
            report = os.path.join(res, "selftest-linux.txt")
            out.append(("self-test", [py, "tools/test_install_linux.py", WHEELS, report],
                        {"BLENDER_USER_RESOURCES": os.path.join(piece_dir, "tmp", "fr_user")}))
            out.append(("self-test verdict", [py, "tools/ci_check_selftest.py", report, "--title",
                                              "Linux packaged self-test"], {}))
        return out
    if x["kind"] == "demo":
        made = os.path.join(piece_dir, "tmp", "demo-made")
        return [("make the demo", [py, "tests/demo_made.py", made], {}),
                ("pytest", [py, "-m", "pytest", *s["files"].split(), *common], {"FRESING_DEMO_MADE": made}),
                ("verdict", [py, "tools/ci_pytest_summary.py", os.path.join(res, "pytest.xml"), "--max-skipped",
                             str(s["skips"]), "--title", "piece demo"], {})]
    return [("real app", [py, "tools/ci_real_app.py", "--blender", BLENDER, "--wheels", WHEELS, "--out",
                          os.path.join(res, "real-app"), "--only", s["tests"], "--pcc", s["pcc"],
                          "--timeout-min", str(opts.real_timeout_min)], {})]


def junit_counts(path: str) -> dict:
    """{"tests", "failed", "skipped", "skips": [reason …]} of a junit file ({} without one)."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return {}
    tests = failed = skipped = 0
    skips = []
    for tc in root.iter("testcase"):
        tests += 1
        if tc.find("failure") is not None or tc.find("error") is not None:
            failed += 1
        sk = tc.find("skipped")
        if sk is not None:
            skipped += 1
            skips.append(f"{tc.get('classname', '')}::{tc.get('name', '')} – {(sk.get('message') or '')[:160]}")
    return {"tests": tests, "failed": failed, "skipped": skipped, "skips": skips}


REAL_ROW = re.compile(r"^== (.+?): (PASS|FAIL) - (.*) \((\d+) s\)$", re.M)


def real_rows(log_text: str) -> list[dict]:
    return [{"title": t, "ok": v == "PASS", "detail": d[:200], "secs": int(s)}
            for t, v, d, s in REAL_ROW.findall(log_text)]


def gpu_skips_in(folder: str) -> list[str]:
    """PC-check / self-test lines in a piece's reports that were skipped for want of a graphics card."""
    out = []
    for f in glob.glob(os.path.join(folder, "**", "*.txt"), recursive=True):
        for ln in _read(f).splitlines():
            if "skipped" in ln.lower() and GPU_WORDS.search(ln):
                out.append(ln.strip()[:200])
    return sorted(set(out))


class Stopped(Exception):
    pass


def run_piece(x: dict, slot: str, piece_dir: str, opts, sampler: Sampler, stop: threading.Event) -> dict:
    """Run one piece in its slot's worktree; its measures and verdict."""
    shutil.rmtree(piece_dir, ignore_errors=True)
    os.makedirs(os.path.join(piece_dir, "results"), exist_ok=True)
    env0 = piece_env(piece_dir, opts)
    log_path = os.path.join(piece_dir, "log.txt")
    t0 = time.time()
    started = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    steps, status = [], "passed"
    limit = opts.timeout_min * 60
    with open(log_path, "w", encoding="utf-8") as log:
        for name, cmd, extra in steps_of(x, piece_dir, opts):
            log.write(f"\n### {name}: {' '.join(cmd)}\n")
            log.flush()
            ts = time.time()
            proc = subprocess.Popen(cmd, cwd=slot, env=dict(env0, **extra), stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            sampler.add(f"{x['id']}#{name}", proc.pid)
            code = None
            while code is None:
                try:
                    code = proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    if stop.is_set() or time.time() - t0 > limit:
                        _kill(proc)
                        code = proc.wait()
                        status = "stopped" if stop.is_set() else "timeout"
            m = sampler.done(f"{x['id']}#{name}")
            _kill(proc)                                    # anything the step left running (xvfb, a helper)
            steps.append({"name": name, "exit": code, "wall_s": round(time.time() - ts, 1), **m})
            if status in ("stopped", "timeout"):
                break
            if code != 0 and status == "passed":
                status = "failed"
    wall = time.time() - t0
    text = _read(log_path)
    res = os.path.join(piece_dir, "results")
    out = {"id": x["id"], "kind": x["kind"], "sub": what_kind(x), "github": x["github"], "planned_min": x["planned"],
           "status": status, "started": started, "wall_s": round(wall, 1),
           "cpu_s": round(sum(s["cpu_s"] for s in steps), 1),
           "peak_pss_mb": max((s["peak_pss_mb"] for s in steps), default=0),
           "peak_rss_mb": max((s["peak_rss_mb"] for s in steps), default=0),
           "max_process_mb": max((s["max_process_mb"] for s in steps), default=0),
           "written_mb": sum(s["written_mb"] for s in steps),
           "kept_mb": folder_mb(piece_dir),
           "running_with": max((s["running_with"] for s in steps), default=0),
           "steps": steps}
    out["cores_busy"] = round(out["cpu_s"] / max(1.0, wall), 2)
    out["card_used"] = bool(CARD_USED.search(text))
    if opts.gpu:
        out["gpu_mem_mb"] = max((s.get("gpu_mem_mb", 0) for s in steps), default=0)
        util = [s.get("gpu_util_pct", 0) for s in steps if s.get("gpu_util_pct")]
        out["gpu_util_pct"] = round(sum(util) / len(util), 1) if util else 0.0
    j = junit_counts(os.path.join(res, "pytest.xml"))
    if j:
        out["tests"] = {k: j[k] for k in ("tests", "failed", "skipped")}
        out["skips"] = j["skips"][:40]
    if x["kind"] == "real":
        rows = real_rows(text)
        out["real"] = rows
        if rows and not all(r["ok"] for r in rows) and status == "passed":
            out["status"] = "failed"
    gs = gpu_skips_in(res)
    if gs:
        out["gpu_skips"] = gs[:40]
    if not opts.keep:                                     # the logs stay; the made files go (disk)
        for sub in ("home", "tmp"):
            shutil.rmtree(os.path.join(piece_dir, sub), ignore_errors=True)
        if out["status"] == "passed":
            shutil.rmtree(os.path.join(res, "real-app"), ignore_errors=True)
    return out


def _kill(proc) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


# ----------------------------------------------------------------------------------------------- slots (worktrees)

def git(*args, cwd=ROOT, check=True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


WORKTREE_LOCK = threading.Lock()                     # one `git worktree add` at a time (the repository's own files)


def slot_ready(path: str, commit: str) -> str:
    """A clean worktree of ``commit`` at ``path`` (made once, cleaned before every piece)."""
    if not os.path.isdir(os.path.join(path, ".git")) and not os.path.isfile(os.path.join(path, ".git")):
        shutil.rmtree(path, ignore_errors=True)
        with WORKTREE_LOCK:
            git("worktree", "prune", check=False)
            git("worktree", "add", "--force", "--detach", path, commit)
    else:
        git("checkout", "--quiet", "--force", "--detach", commit, cwd=path)
        git("clean", "-ffdxq", cwd=path)
    return path


# ----------------------------------------------------------------------------------------------- the run

def save(path: str, data: dict) -> None:
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(tmp, path)


def newest_unfinished(root: str) -> str | None:
    best = None
    for f in glob.glob(os.path.join(root, "*", "result.json")):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not d.get("finished") and (best is None or os.path.getmtime(f) > os.path.getmtime(best)):
            best = f
    return best


def run(opts) -> int:
    import ci_layout as L
    if opts.resume:
        path = opts.resume if opts.resume.endswith(".json") else newest_unfinished(opts.out_root)
        if not path or not os.path.isfile(path):
            print("No run to go on with: start one without --resume.")
            return 2
        data = json.load(open(path, encoding="utf-8"))
        out = os.path.dirname(path)
        for k in ("gpu", "workers", "max_parallel", "timeout_min", "real_timeout_min", "min_free_gb", "keep"):
            if k in data["options"] and getattr(opts, k, None) in (None, False):
                setattr(opts, k, data["options"][k])
        commit = data["commit"]
        all_pieces = data["plan"]["pieces"]
        todo_ids = data["plan"]["picked"]
    else:
        commit = git("rev-parse", "HEAD")
        if git("status", "--porcelain", "--untracked-files=no"):
            print("Note: this checkout has changes that are not committed – the run uses the commit "
                  f"{commit[:9]} as it is.")
        p = L.plan()
        all_pieces = pieces_of(p)
        picked = pick(all_pieces, opts.only, opts.sample)
        if not picked:
            print(f"No piece matches --only {opts.only!r} (try --plan).")
            return 2
        todo_ids = [x["id"] for x in picked]
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
        out = os.path.join(opts.out_root, f"{socket.gethostname()}-{stamp}{'-gpu' if opts.gpu else ''}")
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, "result.json")
        data = {"format": FORMAT, "tool": "tools/local_run.py", "commit": commit, "finished": False,
                "started": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                "machine": machine(out), "options": {}, "plan": {
                    "hash": plan_hash(all_pieces), "summary": L.summary(p), "target_min": p["target"],
                    "pieces": all_pieces, "picked": todo_ids, "windows": windows_of(p)},
                "pieces": {}, "sessions": []}
    data["options"] = {"gpu": bool(opts.gpu), "workers": opts.workers, "max_parallel": opts.max_parallel,
                       "timeout_min": opts.timeout_min, "real_timeout_min": opts.real_timeout_min,
                       "min_free_gb": opts.min_free_gb, "keep": bool(opts.keep), "only": opts.only,
                       "card_hidden": not opts.gpu,
                       "sample": bool(opts.sample)}
    by_id = {x["id"]: x for x in all_pieces}
    redo = ("passed", "failed") if not opts.retry_failed else ("passed",)
    todo = [by_id[i] for i in todo_ids if data["pieces"].get(i, {}).get("status") not in redo]
    todo.sort(key=lambda x: (-x["planned"], x["id"]))
    if "yardstick" not in data["machine"]:
        print("Measuring this PC's speed per thread (tests/steady.py's yardstick) …", flush=True)
        data["machine"]["yardstick"] = yardstick(os.path.join(VENV, "bin", "python"))
    save(path, data)
    mc = data["machine"]
    print(f"{mc['cpu']['model']} – {mc['cpu']['cores']} cores / {mc['cpu']['threads']} threads, {mc['memory_gb']} GB"
          f"{', ' + mc['gpus'][0]['name'] if mc['gpus'] else ''}{' (WSL2)' if mc['wsl'] else ''}; speed per thread "
          f"{mc.get('yardstick')} x the web machine")
    print(f"{len(todo)} of {len(todo_ids)} pieces to run, {opts.max_parallel} at a time; result: {path}", flush=True)
    if not todo:
        data["finished"] = True
        save(path, data)
        return 0

    stop = threading.Event()
    sampler = Sampler(out, opts.gpu)
    sampler.start()
    q: queue.Queue = queue.Queue()
    for x in todo:
        q.put(x)
    lock = threading.Lock()
    session = {"started": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "pieces": 0,
               "max_parallel": opts.max_parallel}
    data["sessions"].append(session)
    t_run = time.time()
    min_free = opts.min_free_gb * 2**30

    def worker(n: int):
        slot = os.path.join(out, "slots", f"s{n}")
        while not stop.is_set():
            try:
                x = q.get_nowait()
            except queue.Empty:
                return
            while not stop.is_set() and meminfo().get("MemAvailable", min_free) < min_free:
                time.sleep(5)                            # wait for memory (another piece is at its peak)
            if stop.is_set():
                return
            try:
                slot_ready(slot, commit)
                r = run_piece(x, slot, os.path.join(out, "pieces", x["id"]), opts, sampler, stop)
            except Exception as e:  # noqa: BLE001 - one piece that cannot start must not stop the others
                r = {"id": x["id"], "kind": x["kind"], "status": "error", "error": str(e)[:400]}
            r["slot"] = n
            with lock:
                if r["status"] != "stopped":
                    data["pieces"][x["id"]] = r
                    session["pieces"] += 1
                done = sum(1 for i in todo_ids if data["pieces"].get(i, {}).get("status") in ("passed", "failed"))
                save(path, data)
            print(f"[{done}/{len(todo_ids)}] {x['id']:>6} {r['status']:<8} {r.get('wall_s', 0) / 60:5.1f} min "
                  f"(planned {x['planned']:.1f}), {r.get('cores_busy', 0):.1f} cores, "
                  f"{r.get('peak_pss_mb', 0) / 1024:.1f} GB, {r.get('written_mb', 0) / 1024:.1f} GB written", flush=True)

    def on_signal(_s, _f):
        print("\nStopping: the running pieces are ended; --resume goes on from here.", flush=True)
        stop.set()
    old = signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)
    threads = [threading.Thread(target=worker, args=(n,), daemon=True) for n in range(1, opts.max_parallel + 1)]
    for t in threads:
        t.start()
    for t in threads:
        while t.is_alive():
            t.join(timeout=1)
    signal.signal(signal.SIGINT, old)
    sampler.stop_ev.set()
    session.update(wall_s=round(time.time() - t_run, 1), machine_cpu=sampler.machine_cpu(),
                   peak_mem_gb=round(sampler.peak["mem_used"] / 2**30, 2),
                   base_mem_gb=round(sampler.mem_base / 2**30, 2),
                   peak_swap_gb=round(sampler.peak["swap_used"] / 2**30, 2),
                   peak_disk_gb=round((sampler.peak["disk_used"] - sampler.disk_base) / 2**30, 2),
                   most_running=sampler.peak["running"], sampler_cpu_s=round(sampler.own_cpu, 1),
                   stopped=stop.is_set())
    data["finished"] = not stop.is_set() and all(data["pieces"].get(i, {}).get("status") in ("passed", "failed")
                                                 for i in todo_ids)
    save(path, data)
    if data["finished"]:
        for s in glob.glob(os.path.join(out, "slots", "s*")):
            git("worktree", "remove", "--force", s, check=False)
        shutil.rmtree(os.path.join(out, "slots"), ignore_errors=True)
        git("worktree", "prune", check=False)
    rows = [data["pieces"][i] for i in todo_ids if i in data["pieces"]]
    bad = [r["id"] for r in rows if r["status"] != "passed"]
    print(f"\nDone: {len(rows)} pieces in {session['wall_s'] / 60:.1f} min (this session), peak memory "
          f"{session['peak_mem_gb']} GB, disk {session['peak_disk_gb']} GB, processor {session['machine_cpu']:.0%} "
          f"busy on average. Not passed: {', '.join(bad) or 'none'}.\nResult: {path}")
    seen = [r["id"] for r in rows if r.get("card_used")]
    if seen and not opts.gpu:
        print(f"Note: {len(seen)} pieces rendered on the graphics card although it was hidden ({', '.join(seen[:8])}).")
    return 0 if data["finished"] else 3


# ----------------------------------------------------------------------------------------------- set-up and lists

def apt_packages() -> list[str]:
    """The system packages of tools/web_setup.sh (one list for both) + what a bare WSL2 Ubuntu lacks."""
    m = re.search(r'local pk="([^"]+)"', _read(os.path.join(ROOT, "tools", "web_setup.sh")))
    pk = (m.group(1).split() if m else []) + ["git", "curl", "xz-utils", "ca-certificates", "python3-venv", "xdotool"]
    return pk + ([] if shutil.which("node") else ["nodejs"])      # GitHub's runners have Node.js; any install will do


def setup() -> int:
    """Installs what a run needs (Ubuntu 24.04, WSL2 too) and checks it."""
    sh = os.path.join(ROOT, "tools", "web_setup.sh")
    missing = [p for p in apt_packages()
               if subprocess.run(["dpkg", "-s", p], capture_output=True).returncode]
    if missing:
        sudo = [] if os.geteuid() == 0 else ["sudo"]
        print(f"System packages ({len(missing)}): {' '.join(missing)} – sudo may ask for your Ubuntu password.",
              flush=True)
        if subprocess.run(sudo + ["apt-get", "update", "-q"]).returncode or \
                subprocess.run(sudo + ["apt-get", "install", "-y", "-q", "--no-install-recommends", *missing]).returncode:
            print("FAILED: the system packages (see above).")
            return 1

    def part(fn: str, env=None) -> bool:
        print(f"== {fn} …", flush=True)
        r = subprocess.run(["bash", "-c", f'source "{sh}"; set +u; {fn}'], env=env)
        print(f"   {fn}: {'ok' if r.returncode == 0 else 'FAILED'}", flush=True)
        return r.returncode == 0
    ok = part("do_blender")
    env = dict(os.environ)
    if ok and not shutil.which("python3.13"):            # Ubuntu 24.04: Python 3.12 – use Blender's own 3.13
        bpy313 = glob.glob(os.path.join(os.path.dirname(BLENDER), "*", "python", "bin", "python3.13"))
        if bpy313:
            shim = os.path.join(HOME, ".local", "share", "fr-local", "python", "bin")
            os.makedirs(shim, exist_ok=True)
            link = os.path.join(shim, "python3.13")
            if os.path.lexists(link):
                os.remove(link)
            with open(link, "w") as f:       # a start script, not a link: a venv made through a link lost its pip
                f.write(f'#!/bin/sh\nexec "{bpy313[0]}" "$@"\n')
            os.chmod(link, 0o755)
            env["PATH"] = shim + os.pathsep + env.get("PATH", "")
            print(f"   no python3.13 on this system: the venv is made from Blender's own ({bpy313[0]})")
    vpy = os.path.join(VENV, "bin", "python")
    if os.path.lexists(vpy) and not os.path.exists(os.path.join(VENV, "bin", "pip")):
        print(f"   {VENV} is half made (no pip): made again")
        shutil.rmtree(VENV)
    ok = part("do_venv", env) and ok
    ok = part("do_wheels", env) and ok
    py = os.path.join(VENV, "bin", "python")
    checks = [("bpy and OpenCascade load in the venv", [py, "-c", "import bpy, OCP; print(bpy.app.version_string)"]),
              ("Blender starts", [BLENDER, "--version"]),
              ("a virtual screen (xvfb-run)", ["xvfb-run", "-a", "true"]),
              ("Node.js (the web pages' tests)", ["node", "--version"]),
              ("xdotool (real mouse and key events)", ["xvfb-run", "-a", "xdotool", "version"])]   # it wants a screen even for this
    for title, cmd in checks:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            good = r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            good = False
        print(f"[{'ok' if good else 'FAIL'}] {title}")
        ok = ok and good
    cards = gpu_info()
    print(f"[info] graphics card: {', '.join(c['name'] for c in cards) if cards else 'none seen (nvidia-smi)'}")
    mc = machine(HOME)
    print(f"[info] {mc['cpu']['model']}: {mc['cpu']['cores']} cores / {mc['cpu']['threads']} threads, "
          f"{mc['memory_gb']} GB memory{' (WSL2: see .wslconfig)' if mc['wsl'] else ''}, {mc['disk_free_gb']} GB free")
    print("ready" if ok else "NOT ready – see the FAIL lines")
    return 0 if ok else 1


SKIP_CALL = re.compile(r"pytest\.skip\(|skipif\(|mark\.skip\(|pytest\.importorskip")
APP_GPU = re.compile(r"gpu_state\(|decide_gpu\(|no_gpu_expected\(\)|\.skipped\b")


def gpu_list(root: str = ROOT) -> list[tuple[str, int, str]]:
    """(file, line, text) where a graphics card (and a screen with one) would let a test check more: a test that skips
    for want of a GL context / EEVEE / a card, and the self-test's and PC check's places that skip their graphics-card
    lines (``FRESING_SELFTEST_NO_GPU=1``)."""
    out = []
    for f in sorted(glob.glob(os.path.join(root, "tests", "test_*.py"))):
        for n, ln in enumerate(_read(f).splitlines(), 1):
            if SKIP_CALL.search(ln) and GPU_WORDS.search(ln):
                out.append((os.path.relpath(f, root), n, ln.strip()[:150]))
    app = [os.path.join(root, "fresing_render", "selftest.py")] + sorted(
        glob.glob(os.path.join(root, "fresing_render", "pccheck", "**", "*.py"), recursive=True))
    for f in app:
        for n, ln in enumerate(_read(f).splitlines(), 1):
            if APP_GPU.search(ln) and not ln.lstrip().startswith(("def ", "#", "class ")):
                out.append((os.path.relpath(f, root), n, ln.strip()[:150]))
    return out


def print_plan(only: str, sample: bool) -> None:
    import ci_layout as L
    p = L.plan()
    pieces = pick(pieces_of(p), only, sample)
    print(f"{'piece':>7}  {'kind':<16} {'planned':>7}  what")
    for x in pieces:
        s = x["spec"]
        what = s.get("what") or s.get("files", "")
        print(f"{x['id']:>7}  {what_kind(x):<16} {x['planned']:6.1f}m  {what[:90]}")
    total = sum(x["planned"] for x in pieces)
    print(f"{len(pieces)} Linux pieces, {total:.0f} planned runner-minutes (4 cores each on GitHub); "
          f"Windows parts (not run here): {len(p['windows'])}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    threads = os.cpu_count() or 4
    ap.add_argument("--setup", action="store_true", help="install what is missing, then check")
    ap.add_argument("--plan", action="store_true", help="list the pieces, run nothing")
    ap.add_argument("--gpu-list", action="store_true", help="the tests that could check more with a graphics card")
    ap.add_argument("--only", default="", help="pieces or kinds, comma-separated (7,r3,demo,pytest,real,r-tour …)")
    ap.add_argument("--sample", action="store_true", help="a few pieces of every kind")
    ap.add_argument("--gpu", action="store_true", help="use the graphics card (renders on CUDA / OptiX, its checks on)")
    ap.add_argument("--max-parallel", type=int, default=None, help=f"pieces at once (default: threads / 4 = "
                    f"{max(1, threads // 4)})")
    ap.add_argument("--workers", type=int, default=4, help="pytest-xdist workers per piece (GitHub: 4)")
    ap.add_argument("--timeout-min", type=float, default=TIMEOUT_MIN, help="a piece's time limit")
    ap.add_argument("--real-timeout-min", type=float, default=10.0, help="a real-app test's limit (GitHub: 10)")
    ap.add_argument("--min-free-gb", type=float, default=2.0, help="start a piece only with this much memory free")
    ap.add_argument("--keep", action="store_true", help="keep each piece's home and temp folders (disk!)")
    ap.add_argument("--resume", nargs="?", const="newest", default=None,
                    help="go on with a run that did not finish (its result.json, or the newest)")
    ap.add_argument("--retry-failed", action="store_true", help="with --resume: run the failed pieces again too")
    ap.add_argument("--out-root", default=OUT_ROOT)
    a = ap.parse_args(argv)
    if a.setup:
        return setup()
    py = os.path.join(VENV, "bin", "python")
    if argv is None and sys.version_info < (3, 13) and os.path.exists(py):
        os.execv(py, [py, os.path.abspath(__file__), *sys.argv[1:]])     # Ubuntu 24.04's python3 is 3.12: the venv's
    if a.plan:
        print_plan(a.only, a.sample)
        return 0
    if a.gpu_list:
        rows = gpu_list()
        for f, n, t in rows:
            print(f"{f}:{n}: {t}")
        print(f"{len(rows)} places")
        return 0
    if a.max_parallel is None:
        a.max_parallel = max(1, threads // 4)
    missing = [p for p in (os.path.join(VENV, "bin", "python"), BLENDER, WHEELS) if not os.path.exists(p)]
    if missing:
        print("Missing: " + ", ".join(missing) + " – run  python3 tools/local_run.py --setup  first.")
        return 2
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
