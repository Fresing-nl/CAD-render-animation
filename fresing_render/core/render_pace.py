"""The graphics-card limiter (task 0567; the rules came from the site render kit's ``kit_run.py``, task 0144).

No Blender, plain Python (standard library only): the render kit loads this file by itself, next to its own
scripts.

- the choices: **load %** (40 … 100: after a frame of t s the card rests t × (100 / load − 1) s), **max temperature**
  (70 … 85 °C or off: above it the next frame waits until the card is ``COOL_BY`` °C cooler), **quiet hours** with
  their own load and max temperature (22:00–07:00 crosses midnight), **when the queue is done** (nothing / sleep /
  shut down) – ``clean`` makes any dict valid, ``DEFAULT_STANDARD`` = full speed, no quiet hours, nothing;
- ``in_quiet`` / ``limits_at`` by the PC's clock, ``wall_seconds`` = the expected time with the rests;
- the card's temperature from ``nvidia-smi`` (read only: a query, never a setting, no admin rights);
- the ``Pacer`` (clock, sleep, nvidia-smi and the stop check injected: tested with a fake renderer and a fake clock);
- the words: ``short`` for a queue row, ``resting_words`` / ``cooling_words`` for a job's status;
- the end of a queue: ``shutdown_command`` / ``abort_command`` (a 2-minute warning here, then a shut-down that is never forced) and
  ``end_queue`` (the 2-minute wait that the app's Cancel ends; sleep after it).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time

DEFAULT_STANDARD = {
    "load": 100,                  # % of the time the graphics card renders (40 … 100)
    "max_temp": 0,                # °C; 0 = no temperature guard (else 70 … 85)
    "quiet_on": False,            # quiet hours: their own load and max temperature
    "quiet_start": "22:00",
    "quiet_end": "07:00",
    "quiet_load": 60,
    "quiet_max_temp": 70,
    "when_done": "nothing",       # nothing | sleep | shutdown
}
JOB_KEYS = ("load", "max_temp", "quiet_on", "quiet_start", "quiet_end", "quiet_load", "quiet_max_temp")
WHEN_DONE = ("nothing", "sleep", "shutdown")
LOAD_MIN, LOAD_MAX = 40, 100
TEMP_MIN, TEMP_MAX = 70, 85
COOL_BY = 3.0                     # the guard waits until this far below the max (no on/off at every frame)
GPU_READ_EVERY = 10.0             # s between two nvidia-smi reads
STEP = 300.0                      # s: the time step of the expected-time loop (kit_window.ps1 uses the same)
END_WAIT = 120                    # s of warning before the PC sleeps or shuts down when the queue is done
NO_GPU_WORDS = "the graphics card's temperature cannot be read (nvidia-smi): no temperature guard"


class Stopped(Exception):
    """Stop was pressed (the kit's status window, the queue's Stop)."""


# ---------------------------------------------------------------------------
# choices
# ---------------------------------------------------------------------------

def _clock_ok(text) -> bool:
    try:
        h, m = (int(x) for x in str(text).strip().split(":"))
    except ValueError:
        return False
    return 0 <= h < 24 and 0 <= m < 60


def clean(raw: dict | None) -> dict:
    """Any choices dict (a file written by hand, an older kit, a job of an older app) -> valid values; unknown keys
    are kept."""
    out = dict(DEFAULT_STANDARD)
    raw = raw if isinstance(raw, dict) else {}
    out.update({k: v for k, v in raw.items() if k not in DEFAULT_STANDARD})

    def num(key, lo, hi, zero_ok=False):
        try:
            v = int(round(float(raw.get(key, DEFAULT_STANDARD[key]))))
        except (TypeError, ValueError, OverflowError):
            return DEFAULT_STANDARD[key]
        if zero_ok and v <= 0:
            return 0
        return min(hi, max(lo, v))

    out["load"] = num("load", LOAD_MIN, LOAD_MAX)
    out["max_temp"] = num("max_temp", TEMP_MIN, TEMP_MAX, zero_ok=True)
    out["quiet_load"] = num("quiet_load", LOAD_MIN, LOAD_MAX)
    out["quiet_max_temp"] = num("quiet_max_temp", TEMP_MIN, TEMP_MAX, zero_ok=True)
    out["quiet_on"] = bool(raw.get("quiet_on", False)) and str(raw.get("quiet_on")).lower() not in ("false", "0")
    for key in ("quiet_start", "quiet_end"):
        out[key] = str(raw.get(key, DEFAULT_STANDARD[key])).strip()
        if not _clock_ok(out[key]):
            out[key] = DEFAULT_STANDARD[key]
        h, m = (int(x) for x in out[key].split(":"))
        out[key] = f"{h:02d}:{m:02d}"
    wd = str(raw.get("when_done", "nothing")).strip().lower().replace(" ", "").replace("_", "")
    out["when_done"] = {"shutdown": "shutdown", "sleep": "sleep"}.get(wd, "nothing")
    return out


def job_value(choices: dict | None) -> dict:
    """What a queue job carries: the limits only (when the queue is done belongs to the whole queue)."""
    c = clean(choices)
    return {k: c[k] for k in JOB_KEYS}


def is_full(choices: dict | None) -> bool:
    """Full speed at every hour, no temperature guard: the pacer does nothing."""
    c = clean(choices)
    return (c["load"] >= LOAD_MAX and not c["max_temp"]
            and (not c["quiet_on"] or (c["quiet_load"] >= LOAD_MAX and not c["quiet_max_temp"])))


def quiet_always(choices: dict | None) -> dict:
    """The quiet hours' load and max temperature at every hour (the question's "Quiet" row)."""
    c = clean(choices)
    return job_value(dict(c, load=c["quiet_load"], max_temp=c["quiet_max_temp"], quiet_on=False))


# ---------------------------------------------------------------------------
# quiet hours and the expected time
# ---------------------------------------------------------------------------

def _minutes(clock: str) -> int:
    h, m = (int(x) for x in clock.split(":"))
    return h * 60 + m


def in_quiet(choices: dict, epoch: float) -> bool:
    if not choices.get("quiet_on"):
        return False
    lt = time.localtime(epoch)
    now = lt.tm_hour * 60 + lt.tm_min
    a, b = _minutes(choices["quiet_start"]), _minutes(choices["quiet_end"])
    if a == b:
        return False
    return a <= now < b if a < b else (now >= a or now < b)        # 22:00–07:00 goes over midnight


def limits_at(choices: dict, epoch: float) -> tuple[int, int]:
    """(load %, max °C or 0) that apply at ``epoch``."""
    if in_quiet(choices, epoch):
        return choices["quiet_load"], choices["quiet_max_temp"]
    return choices["load"], choices["max_temp"]


def wall_seconds(gpu_s: float, cpu_s: float, start: float, choices: dict) -> float:
    """Wall time of ``gpu_s`` seconds of graphics-card work (frames, stills) and ``cpu_s`` of other work (imports,
    projects, video encoding) started at ``start``: in steps of STEP seconds, each step does work at the speed of
    the load that applies then (pauses stretch a GPU second to 100 / load). The temperature guard's waits are not
    counted (they depend on the room). kit_window.ps1 ``Get-WallSeconds`` is the same loop."""
    choices = clean(choices)
    total = gpu_s + cpu_s
    if total <= 0:
        return 0.0
    gshare = gpu_s / total
    left, t = total, 0.0
    for _ in range(100000):
        load = limits_at(choices, start + t)[0]
        stretch = (1.0 - gshare) + gshare * 100.0 / load        # wall seconds per second of work
        work = STEP / stretch
        if work >= left:
            return t + left * stretch
        left -= work
        t += STEP
    return t


def say_time(seconds: float) -> str:
    m = int(round(seconds / 60.0))
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{max(1, m)} min"


# ---------------------------------------------------------------------------
# words
# ---------------------------------------------------------------------------

def _hours(c: dict) -> str:
    return f"{c['quiet_start']}–{c['quiet_end']}"


def short(choices: dict | None) -> str:
    """A queue row's few words: "Full speed", "70 % · 80 °C", "70 % · quiet 22:00–07:00"."""
    if choices is None:
        return "Full speed"
    c = clean(choices)
    if is_full(c):
        return "Full speed"
    day = []
    if c["load"] < LOAD_MAX:
        day.append(f"{c['load']} %")
    if c["max_temp"]:
        day.append(f"{c['max_temp']} °C")
    if not day:
        day.append("Full")
    if c["quiet_on"]:
        day.append(f"quiet {_hours(c)}")
    return " · ".join(day)


def tiny(choices: dict | None) -> str:
    """The fewest words for a narrow queue row: "" (full speed), "70 %", "quiet", "70 % · quiet", "80 °C"."""
    if choices is None or is_full(choices):
        return ""
    c = clean(choices)
    parts = [f"{c['load']} %"] if c["load"] < LOAD_MAX else []
    if c["quiet_on"]:
        parts.append("quiet")
    if not parts and c["max_temp"]:
        parts.append(f"{c['max_temp']} °C")
    return " · ".join(parts)


def long_words(choices: dict | None) -> str:
    """The whole choice in one line: "70 % load, max 80 °C; quiet hours 22:00–07:00: 60 %, max 75 °C"."""
    c = clean(choices)
    if is_full(c):
        return "Full speed – no rests, no temperature limit"

    def part(load, temp):
        bits = ["full speed" if load >= LOAD_MAX else f"{load} % load"]
        bits.append(f"max {temp} °C" if temp else "no temperature limit")
        return ", ".join(bits)
    text = part(c["load"], c["max_temp"])
    if c["quiet_on"]:
        text += f"; quiet hours {_hours(c)}: " + part(c["quiet_load"], c["quiet_max_temp"])
    return text[0].upper() + text[1:]


def resting_words(choices: dict, epoch: float) -> str:
    """The status line while the card rests after a frame: "resting – quiet hours, 60 %"."""
    load = limits_at(choices, epoch)[0]
    return f"resting – quiet hours, {load} %" if in_quiet(choices, epoch) else f"resting – {load} % load"


def cooling_words(temp: float, max_t: int) -> str:
    return f"waiting for the card to cool: {temp:.0f} °C (max {max_t} °C, goes on at {max_t - COOL_BY:.0f} °C)"


def when_done_words(what: str) -> str:
    return {"sleep": "the PC goes to sleep", "shutdown": "the PC shuts down"}.get(what, "")


# ---------------------------------------------------------------------------
# the graphics card's temperature (read-only, no admin rights)
# ---------------------------------------------------------------------------

GPU_QUERY = ["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu,power.draw", "--format=csv,noheader,nounits"]


def _nvidia_smi() -> str:
    """nvidia-smi by its full path on Windows: System32 (drivers since 2019), then the older drivers' NVSMI folder
    (not on PATH), then the PATH. Never a program of that name in Blender's or the queue's own folder."""
    if sys.platform == "win32":
        root = os.environ.get("SystemRoot") or r"C:\Windows"
        for path in (os.path.join(root, "System32", "nvidia-smi.exe"),
                     os.path.join(os.environ.get("ProgramFiles") or r"C:\Program Files", "NVIDIA Corporation", "NVSMI",
                                  "nvidia-smi.exe")):
            if os.path.isfile(path):
                return path
    return shutil.which("nvidia-smi") or "nvidia-smi"


def read_gpu() -> dict | None:
    """{'temp': °C, 'util': %, 'power': W} of the first NVIDIA card, or None (no nvidia-smi, no card).
    ``FRESING_FAKE_NVIDIA_SMI`` = a program to run instead (the PC check's fake card)."""
    flags = 0x08000000 if sys.platform == "win32" else 0          # CREATE_NO_WINDOW: no console popping up
    cmd = [_nvidia_smi()] + GPU_QUERY[1:]
    fake = os.environ.get("FRESING_FAKE_NVIDIA_SMI")
    if fake:
        cmd = [sys.executable, fake] if fake.endswith(".py") else [fake]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10, creationflags=flags, errors="replace")
    except Exception:  # noqa: BLE001
        return None
    if res.returncode != 0 or not res.stdout.strip():
        return None
    return parse_gpu(res.stdout)


def parse_gpu(text: str) -> dict | None:
    lines = text.strip().splitlines()
    if not lines:
        return None
    vals = [v.strip() for v in lines[0].split(",")]

    def num(i):
        try:
            return float(vals[i])
        except (IndexError, ValueError):
            return None                          # "[N/A]" (power on some cards)
    if num(0) is None:
        return None
    return {"temp": num(0), "util": num(1), "power": num(2)}


# ---------------------------------------------------------------------------
# the pacer
# ---------------------------------------------------------------------------

class Pacer:
    """Called around every frame of a render. Injected ``clock``, ``sleep`` and ``gpu`` make it testable with a fake
    renderer. ``say(words)`` hears what it waits for ('' when it goes on); ``control()`` -> "run" / "pause" / "stop"
    (the kit's status window overrides it; the queue's Stop file is ``stop``)."""

    def __init__(self, choices: dict, log=print, clock=time.time, sleep=time.sleep, gpu=read_gpu, stop=None,
                 say=None):
        self.c = clean(choices)
        self.log = log
        self.clock, self.sleep, self.gpu = clock, sleep, gpu
        self.stop_fn = stop
        self.say = say
        self.waited = 0.0               # s of duty-cycle pauses
        self.cooled = 0.0               # s waited for the temperature
        self.paused_s = 0.0
        self.frames = 0
        self.rests = 0                  # pauses after a frame
        self.cools = 0                  # temperature waits
        self._mark = None               # end of the last pacing (start of the frame being rendered)
        self._gpu_at, self._gpu_val = -1e18, None
        self._gpu_warned = False
        self.status = {"state": "starting", "clip": 0.0, "pid": os.getpid()}
        self.progress_fn = None         # () -> (share done 0 … 1, expected end epoch): the kit's status window

    # --- control and status (the kit's status window overrides these) ---
    def control(self) -> str:
        if self.stop_fn is not None and self.stop_fn():
            return "stop"
        return "run"

    def publish(self) -> None:
        """The kit writes the status for its window; the app's queue hears ``say``."""

    def show(self, **kw) -> None:
        self.status.update(kw)
        if "step" in kw and "clip" not in kw:
            self.status["clip"] = 0.0
        if self.progress_fn is not None:
            try:
                share, end = self.progress_fn()
                self.status["pct"] = round(100.0 * min(1.0, max(0.0, share)), 1)
                self.status["end"] = time.strftime("%H:%M", time.localtime(end)) if end else ""
            except Exception:                    # the status must never stop a render
                pass
        self.status.setdefault("load", limits_at(self.c, self.clock())[0])
        self.publish()

    def _say(self, words: str) -> None:
        if self.say is not None:
            try:
                self.say(words)
            except Exception:                    # the words must never stop a render
                pass

    def temperature(self, force: bool = False) -> float | None:
        now = self.clock()
        if force or now - self._gpu_at >= GPU_READ_EVERY:
            self._gpu_at = now
            self._gpu_val = self.gpu()
            if self._gpu_val:
                self.status.update(temp=self._gpu_val["temp"], util=self._gpu_val.get("util"))
        return self._gpu_val["temp"] if self._gpu_val else None

    # --- waiting that stays responsive ---
    def _nap(self, seconds: float, why: str) -> float:
        """Sleep ``seconds`` in slices of at most 1 s, honouring Pause and Stop. Returns the time spent."""
        t0 = self.clock()
        end = t0 + seconds
        while True:
            self.checkpoint()
            now = self.clock()
            if now >= end:
                return now - t0
            self.sleep(min(1.0, end - now))

    def checkpoint(self) -> None:
        """Pause (waits while control() says pause) and Stop (raises Stopped)."""
        word = self.control()
        if word == "stop":
            raise Stopped()
        if word == "pause":
            before = self.status.get("state")
            self.show(state="paused")
            self.log("  paused (status window) – press Resume to go on")
            t0 = self.clock()
            while True:
                self.sleep(1.0)
                word = self.control()
                if word == "stop":
                    raise Stopped()
                if word != "pause":
                    break
            self.paused_s += self.clock() - t0
            self.log("  going on")
            self.show(state=before or "running")

    def guard(self) -> None:
        """Before a frame: wait while the card is at or above the max temperature of this hour."""
        self.checkpoint()
        max_t = limits_at(self.c, self.clock())[1]
        if not max_t:
            return
        temp = self.temperature()
        if temp is None:
            if not self._gpu_warned:
                self._gpu_warned = True
                self.log("  NOTE: " + NO_GPU_WORDS)
            return
        if temp < max_t:
            return
        self.log(f"  graphics card at {temp:.0f} °C (max {max_t} °C): waiting until it is {max_t - COOL_BY:.0f} °C")
        before = self.status.get("state")
        t0 = self.clock()
        self.cools += 1
        while temp is not None and temp > max_t - COOL_BY:
            self.show(state="cooling")
            self._say(cooling_words(temp, max_t))
            self._nap(10.0, "cooling")
            temp = self.temperature(force=True)
            max_t = limits_at(self.c, self.clock())[1]
            if not max_t:
                break
        took = self.clock() - t0
        self.cooled += took
        self.log(f"  cooled down in {took:.0f} s")
        self._say("")
        self.show(state=before or "running")

    def after_frame(self, took: float) -> float:
        """A frame (still or clip frame) took ``took`` s of rendering: pause so the card works ``load`` % of the
        time. Returns the pause."""
        self.frames += 1
        now = self.clock()
        load = limits_at(self.c, now)[0]
        if load != self.status.get("load"):
            self.show(load=load)
        wait = max(0.0, took) * (100.0 / load - 1.0)
        if wait > 0:
            self.rests += 1
            self._say(resting_words(self.c, now))
            self.waited += self._nap(wait, "pause")
            self._say("")
        return wait

    # --- the two ways frames are made ---
    def before_still(self) -> None:
        self.guard()
        self._mark = self.clock()

    def after_still(self) -> float:
        took = self.clock() - (self._mark if self._mark is not None else self.clock())
        self._mark = None
        return self.after_frame(took)

    def clip_progress(self, pct: float, msg: str) -> None:
        """The queue's progress (0 … 95 % for the frames): the status window's line."""
        self.show(step=f"Video: {msg}", clip=min(1.0, max(0.0, pct / 95.0)))

    def start_clip(self) -> None:
        """Before the app's queue renders a clip: its set-up is not a frame."""
        self._mark = None

    def frame_hook(self) -> bool:
        """The queue's ``should_stop``: called before every frame. Paces the frame that just ended (from the last
        call to now), guards the temperature, honours Pause; Stop raises Stopped (the queue never sees True)."""
        if self._mark is not None:
            self.after_frame(self.clock() - self._mark)
        self.guard()
        self._mark = self.clock()
        return False

    def end_clip(self) -> None:
        """After the queue's last frame (no call follows it): pace that one too."""
        if self._mark is not None:
            self.after_frame(self.clock() - self._mark)
        self._mark = None

    def summary(self) -> str:
        """The log's line at the end of a job: what the rests and waits cost."""
        if not (self.rests or self.cools):
            return ""
        text = f"Graphics card: {self.rests} rests, {say_time(self.waited)}"
        if self.cools:
            text += f"; {self.cools} waits to cool, {say_time(self.cooled)}"
        return text


# ---------------------------------------------------------------------------
# when the queue is done: sleep or shut down (Windows; elsewhere a log line)
# ---------------------------------------------------------------------------

def shutdown_text(seconds: int = END_WAIT) -> str:
    """Windows' own shut-down message (``shutdown /c``, at most 512 characters). Task 0703: Blender never answers
    Windows' "may I close?" (no WM_QUERYENDSESSION in Blender 5.2.3), so the app's own windows were checked before."""
    return ("Fresing Render: the render queue is done, so this PC shuts down. No Fresing Render window had unsaved "
            "work.")


def _system32(exe: str) -> str:
    """A Windows program by its full path in System32 (never one of the same name in Blender's or the queue's
    folder); its bare name elsewhere."""
    root = os.environ.get("SystemRoot") or os.environ.get("windir")
    if sys.platform == "win32" and root:
        path = os.path.join(root, "System32", exe + ".exe")
        if os.path.exists(path):
            return path
    return exe


def shutdown_command(seconds: int = END_WAIT) -> list[str]:
    """Windows' own shut-down, run at the END of the 2-minute warning (the wait is this program's, so Cancel needs
    no ``shutdown /a``). ``/t 0`` on purpose: Windows takes any delay above 0 as ``/f`` (forced – programs with
    unsaved work closed without asking). Without ``/f`` a program that answers Windows' "may I close?" can keep it on –
    Blender does not answer (review 0668 H1), so the renderer asks the open Fresing windows first (``open_apps_keep_on``)."""
    return [_system32("shutdown"), "/s", "/t", "0", "/c", shutdown_text(seconds)]


def abort_command() -> list[str]:
    return [_system32("shutdown"), "/a"]


def _run_windows(cmd: list[str]) -> bool:
    try:                                     # bytes, never decoded: shutdown.exe writes its errors in the OEM page
        res = subprocess.run(cmd, capture_output=True, timeout=30, creationflags=0x08000000)   # CREATE_NO_WINDOW
    except Exception:  # noqa: BLE001
        return False
    return res.returncode == 0


def _sleep_pc() -> bool:
    """Windows: suspend (not hibernate, no forced close). The queue's keep-awake request is cleared first."""
    try:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState.restype = ctypes.c_uint32
        ctypes.windll.kernel32.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)  # ES_CONTINUOUS: may sleep again
        suspend = ctypes.windll.powrprof.SetSuspendState
        suspend.restype = ctypes.c_ubyte                              # BOOLEAN: one byte
        suspend.argtypes = [ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_ubyte]
        return bool(suspend(0, 0, 0))                                 # hibernate no, force no, wake events yes
    except Exception:  # noqa: BLE001
        return False


def end_queue(what: str, cancelled, log=print, clock=time.time, sleep=time.sleep, windows: bool | None = None,
              run=None, suspend=None, wait: float = END_WAIT, say=None, keep_on=None) -> str:
    """The whole queue is done: ``what`` = nothing / sleep / shutdown. A 2-minute warning (``cancelled()`` = the app's
    Cancel, or a new render started, ends it), then the PC sleeps or Windows' shut-down runs (never forced). Task
    0703: ``keep_on()`` = why the PC must stay on ('' = nothing; an open Fresing window with unsaved work or a long job
    – ``open_apps_keep_on``), asked during the warning and once more right before Windows is asked. Not on Windows
    (Linux, tests): nothing happens, a log line says what would. Returns what happened: "nothing" / "cancelled" /
    "kept on" / "shutdown" / "sleep" / "would shutdown" / "would sleep" / "failed"."""
    if what not in ("sleep", "shutdown"):
        return "nothing"
    windows = sys.platform == "win32" if windows is None else windows
    run = run or _run_windows
    suspend = suspend or _sleep_pc
    say = say or (lambda words: None)
    keep_on = keep_on or (lambda: "")

    def kept() -> bool:
        why = keep_on()
        if why:
            log(f"When the queue is done: the PC stays on – {why}")
        return bool(why)
    if kept():
        return "kept on"
    if not windows:
        log(f"When the queue is done: {when_done_words(what)} – only on Windows; nothing happens here")
        return "would " + what
    at = clock() + wait
    log(f"When the queue is done: {when_done_words(what)} at {time.strftime('%H:%M', time.localtime(at))} "
        "– Cancel in the render queue stops it")
    say(f"{when_done_words(what).capitalize()} at {time.strftime('%H:%M', time.localtime(at))}")
    while clock() < at:
        if cancelled():
            log("When the queue is done: cancelled")
            return "cancelled"
        if kept():
            return "kept on"
        sleep(min(1.0, max(0.0, at - clock())))
    if cancelled():
        log("When the queue is done: cancelled")
        return "cancelled"
    if kept():
        return "kept on"
    if what == "shutdown":
        if not run(shutdown_command(int(wait))):
            log("When the queue is done: Windows refused to shut down (shutdown /s)")
            return "failed"
    elif not suspend():
        log("When the queue is done: Windows refused to sleep")
        return "failed"
    return what


# ---------------------------------------------------------------------------
# task 0703: the open Fresing windows tell the renderer whether they have unsaved work or a long job running
# ---------------------------------------------------------------------------

OPEN_APPS = "open_apps"           # a folder beside the PC queue's file: one note per open Fresing window
APP_EVERY = 10.0                  # s: a window writes its note at least this often (and at once when it changes)
APP_STALE = 45.0                  # s: a note older than this from a window that still runs = it does not answer
#                                   (a window blocked by a long Build or model update writes nothing: it keeps the PC on)


def app_note_path(folder: str, pid: int) -> str:
    return os.path.join(folder, f"app_{int(pid)}.json")


def write_app_note(folder: str, pid: int, dirty: bool, busy: str = "", project: str = "", now=None) -> bool:
    """An open window's note: {"pid", "time", "dirty", "busy", "project"} (written whole: a temporary file, then
    replaced). False when it could not be written now (Windows: the renderer reads it at that moment) – the window
    writes it again at its next look."""
    import json
    note = {"pid": int(pid), "time": float(time.time() if now is None else now), "dirty": bool(dirty),
            "busy": str(busy or ""), "project": str(project or "")}
    path = app_note_path(folder, pid)
    tmp = path + ".tmp"
    try:
        os.makedirs(folder, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(note, fh)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def drop_app_note(folder: str, pid: int) -> None:
    """The window closes: its note goes (a crashed window's note is ignored: its program no longer runs)."""
    for path in (app_note_path(folder, pid), app_note_path(folder, pid) + ".tmp"):
        try:
            os.remove(path)
        except OSError:
            pass


def _read_note(path: str, tries: int = 5, pause=time.sleep):
    """The note's dict, or None when it cannot be read even after ``tries`` (0.1 s apart: it is being replaced)."""
    import json
    for n in range(tries):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else None
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            if n + 1 < tries:
                pause(0.1)
    return None


def _project_words(project: str) -> str:
    name = os.path.basename(project or "")
    return f" ('{name}')" if name else " (a project not saved yet)"


def open_apps_keep_on(folder: str, what: str, alive, now=None, pause=time.sleep, expect=()) -> str:
    """Why the PC must stay on now, in one plain sentence part, or '' (task 0703, review 0668 H1 / H5). Blender does
    not answer Windows' "may I close?": a shut-down would close an open Fresing window with unsaved work without a
    question. So each open window keeps a note here and the renderer asks it before it sleeps or shuts down:
    - a window with unsaved work keeps the PC on before a shut-down (sleep keeps the work in memory);
    - a window running a long job (a render, a Web 3D export, a clash check …) keeps it on before either;
    - a window whose program still runs but whose note is old or cannot be read keeps it on (it may be busy);
    - a note whose program no longer runs (``alive(pid)`` False: closed or crashed) is left out and removed.
    A folder that cannot be listed keeps the PC on before a shut-down (nothing could be checked). ``expect``: the pids
    of windows that must have a note (the one that started the queue): one that still runs without a note keeps the PC
    on before a shut-down (its notes could not be written – independent review of task 0703)."""
    now = time.time() if now is None else now
    try:
        names = sorted(n for n in os.listdir(folder) if n.startswith("app_") and n.endswith(".json"))
    except FileNotFoundError:
        names = []
    except OSError:
        return "the open Fresing Render windows could not be asked" if what == "shutdown" else ""
    for name in names:
        try:
            pid = int(name[4:-5])
        except ValueError:
            continue
        if not alive(pid):
            drop_app_note(folder, pid)
            continue
        note = _read_note(os.path.join(folder, name), pause=pause)
        if note == {}:                       # gone while it was read: that window has just closed
            continue
        if note is None:
            return "an open Fresing Render window could not be asked whether it has unsaved work"
        try:
            age = now - float(note.get("time", 0) or 0)
        except (TypeError, ValueError):
            return "an open Fresing Render window could not be asked whether it has unsaved work"
        if age > APP_STALE:
            return "an open Fresing Render window does not answer (it may be busy)"
        if note.get("busy"):
            return f"an open Fresing Render window is busy: {note['busy']}"
        if what == "shutdown" and note.get("dirty"):
            return "an open Fresing Render window has unsaved work" + _project_words(note.get("project", ""))
    if what == "shutdown":
        have = set(names)
        for pid in expect:
            if pid and f"app_{int(pid)}.json" not in have and alive(int(pid)):
                return "the Fresing Render window that started the queue could not be asked whether it has unsaved work"
    return ""
