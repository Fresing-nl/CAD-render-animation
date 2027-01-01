"""Helper processes for the clash check (task 0474). No Blender data here.

The clash check's pair tests (``core/clash_pairs.py``) are pure calculation, but they use Blender's BVH trees
(``mathutils.bvhtree``), and those exist only inside Blender's program. So a helper is **Blender's own program started
empty** – ``blender --background --factory-startup`` with this file as its script: no project, no add-ons, no window
(about 0.3 GB each; a helper that opened the project, as study 0468 tried, needed ~2 GB at 11,000 parts). Where the app
runs as a Python module (tests), a helper is this Python with the ``bpy`` module. A helper never reads the project: the
master (Blender's main thread) reads the motion and sends plain arrays – the parts every shard needs once per helper
(``share``), each job its own parts.

The helpers start as soon as a check of a big model starts and come up while the master reads the motion. Jobs are
handed out one at a time (a job is a shard of the check: seconds of work); the master works jobs too, a moment at a
time, so the window stays live. A helper says how far its job is ("tick") about four times a second: the progress line
counts the moments of every job. A helper that does not come up, stops, answers wrongly or goes quiet for
``ANSWER_TIMEOUT`` only costs time: its job goes back to the list (the master works it if no helper is left). ``close``
ends every helper at once (Stop, the end of the check, an error); on Windows a job object also ends them with the
master, and every helper watches its parent (``liquid_pool``'s Windows parts, as the weld helpers, task 0368).

Messages are ``weld_pool``'s (pickled, a tag and a length; classes renamed between the two package names). Blender
prints a line or two before the script runs: the master skips to the first tag (``_first``).
"""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time

if __name__ == "__main__" and __package__ in (None, ""):      # started as a helper: become ``core.clash_pool``
    _HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(_HERE))
    import core.clash_pool as _me                             # noqa: E402

    _args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    _code = _me.helper_main(int(_args[1]), _args[2]) if len(_args) > 2 and _args[0] == "--helper" else 2
    sys.stdout.flush()
    os._exit(_code)                                            # (inside Blender: no clean-up of an empty session)

from . import liquid_pool as _lp                              # noqa: E402  (the Windows parts of starting helpers)
from . import weld_pool as _wp                                # noqa: E402  (the messages)

MAX_HELPERS = 8            # each helper is a Blender (~0.3 GB) and sends its shard's meshes' trees; more win little
START_TIMEOUT = 90.0       # s for a helper to come up (Blender's first start after an install can be slow)
ANSWER_TIMEOUT = 600.0     # s a busy helper may go without a word: longer = it hangs (its job goes elsewhere)
TICK_S = 0.25              # s between a helper's progress messages
SKIP_MAX = 1 << 20         # bytes a helper may print before its first message (Blender's start-up lines)
OWN = __package__ or "core"


def default_helpers() -> int:
    """All cores but one (the master works too), at most ``MAX_HELPERS``; 0 on a machine with fewer than 3 cores.
    ``FRESING_CLASH_HELPERS=<n>`` sets it (tests, measuring; 0 = the master alone)."""
    env = os.environ.get("FRESING_CLASH_HELPERS", "").strip()
    if env.isdigit():
        return min(int(env), MAX_HELPERS)
    cores = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    n = min(cores - 1, MAX_HELPERS)
    return n if n >= 2 else 0


def free_memory() -> int | None:
    """Free physical memory in bytes, None if unknown (as the STEP reader's helpers ask it).
    ``FRESING_CLASH_FREE_MB=<n>`` sets it (tests)."""
    env = os.environ.get("FRESING_CLASH_FREE_MB", "").strip()
    if env.isdigit():
        return int(env) * 1024 * 1024
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
            k32.GlobalMemoryStatusEx.restype = ctypes.c_int
            return int(st.ullAvailPhys) if k32.GlobalMemoryStatusEx(ctypes.byref(st)) else None
        if sys.platform.startswith("linux"):
            with open("/proc/meminfo", encoding="ascii") as fh:      # MemAvailable: what can be had without swapping
                for line in fh:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) * 1024
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except Exception:
        return None


def helper_command(blender: str | None = None) -> list:
    """How a helper is started: Blender's program in the background with this file as its script, or (no Blender
    program: the app as a Python module) this Python with this file."""
    me = os.path.abspath(__file__)
    args = ["--helper", str(os.getpid()), OWN]
    if blender:
        return [blender, "--background", "--factory-startup", "-noaudio", "--python-exit-code", "1",
                "--python", me, "--"] + args
    return [sys.executable, "-s", me] + args


# ---- in a helper ---------------------------------------------------------------------------------------------------

def helper_main(parent_pid: int, prefix: str) -> int:
    """Helper loop: messages in on stdin, answers out on stdout, until stdin closes."""
    _lp._no_crash_dialog()
    _lp._exit_with_parent(parent_pid)
    if os.name != "nt":
        try:
            os.nice(5)               # Windows: the master starts helpers below normal priority
        except OSError:
            pass
    out_fd = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 1)              # anything printed (Blender's own lines too) must not end up in the answer stream
    sys.stdout = open(os.devnull, "w")
    if os.name == "nt":
        import msvcrt
        msvcrt.setmode(0, os.O_BINARY)
        msvcrt.setmode(out_fd, os.O_BINARY)
    out = os.fdopen(out_fd, "wb")
    inp = sys.stdin.buffer
    import numpy  # noqa: F401  (loaded before "ready": the first job does not pay for it)
    try:
        import mathutils.bvhtree  # noqa: F401
    except ImportError:
        import bpy  # noqa: F401  (the bpy module brings mathutils)
    from . import clash_pairs  # noqa: F401
    send = _wp._send_bytes
    send(out, _wp._dumps(("ready", os.getpid())))
    shared: dict = {}
    while True:
        try:
            data = _wp._recv_bytes(inp)
        except EOFError:
            return 0
        try:
            msg = _wp._loads(data, prefix)
        except Exception as exc:          # a message this helper cannot read: it says so and stops
            send(out, _wp._dumps(("broken", f"{type(exc).__name__}: {exc}")))
            return 1
        kind = msg[0]
        if kind == "share":
            shared[msg[1]] = msg[2]
            continue
        if kind != "job":
            send(out, _wp._dumps(("error", None, f"unknown message {kind!r}")))
            continue
        jid, fn, args = msg[1], msg[2], msg[3]
        try:
            send(out, _wp._dumps(("tick", jid, 0.0)))           # taken (a big job's set-up can take a while)
            gen = _wp._function(fn)(shared, *args)
            last = time.monotonic()
            while True:
                try:
                    f = next(gen)
                except StopIteration as stop:
                    send(out, _wp._dumps(("done", jid, stop.value)))
                    break
                now = time.monotonic()
                if now - last >= TICK_S:
                    send(out, _wp._dumps(("tick", jid, float(f))))
                    last = now
        except Exception as exc:          # the master works this job out itself
            send(out, _wp._dumps(("error", jid, f"{type(exc).__name__}: {exc}")))


def _test_job(shared: dict, job: tuple):
    """A job for the tests (``tests/test_clash_pool.py``): ``job`` = (i, *extra); yields three times, returns i * i
    (+ shared["add"]). ``extra``: ("fail",) fails in a helper; ("sleep", s) a helper sleeps s seconds first; ("die",) a
    helper ends; ("pause", s) anyone sleeps s seconds first."""
    i, *extra = job
    helper = OWN == "core"
    if extra and extra[0] == "fail" and helper:
        raise RuntimeError("test")
    if extra and extra[0] == "sleep" and helper:
        time.sleep(extra[1])
    if extra and extra[0] == "die" and helper:
        os._exit(3)
    if extra and extra[0] == "pause":
        time.sleep(extra[1])
    for k in range(3):
        yield k / 3
    return i * i + shared.get("add", 0)


# ---- in the master -------------------------------------------------------------------------------------------------

class _Helper:
    def __init__(self, proc):
        self.proc = proc
        self.pid = proc.pid
        self.out: queue.Queue = queue.Queue()
        self.ready = False
        self.job = None                   # (job number, when last heard of)


class Pool:
    """Up to ``n`` helper processes (``n=0``: the master alone – the same answers). ``start`` starts them and returns at
    once; ``run`` is a generator that works the jobs (helpers and master) and returns their answers in order."""

    def __init__(self, n: int | None = None, blender: str | None = None, command: list | None = None,
                 master_waits: bool = False, master_helps: bool = True):
        self.n = default_helpers() if n is None else max(0, min(int(n), MAX_HELPERS))
        self.master_waits = master_waits   # the master takes no job while a helper is still coming up (PC check)
        self.master_helps = master_helps   # False: the master takes a job only when no helper is left (long jobs that cannot be cut up)
        self.command = command or helper_command(blender)
        self.helpers: list = []
        self.shared: list = []             # (name, pickled message) in order: a helper that comes up gets them all
        self.stats = {"helpers": 0, "jobs": 0, "by_helpers": 0, "start_s": None, "errors": []}
        self._answers: queue.Queue = queue.Queue()
        self._job = None
        self._job_close = None
        self._t0 = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def start(self) -> None:
        if self.n <= 0 or self._t0 is not None:
            return
        self._t0 = time.monotonic()
        kwargs: dict = {}
        assign = None
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000 | 0x00004000   # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
            try:
                self._job, assign, self._job_close = _lp._kill_on_close_job()
            except Exception:
                assign = None                  # the helpers still stop by themselves, a bit later
        env = dict(os.environ)
        for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
            env.pop(var, None)                 # another program's Python settings must not leak in (as runner.py)
        # (not Blender's own script folders: there ``bpy`` is a plain folder that hides the bpy module from a helper)
        env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p)
                                            and os.path.basename(os.path.dirname(os.path.abspath(p))) != "scripts")
        kwargs["env"] = env
        for _ in range(self.n):
            try:
                proc = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, **kwargs)
            except OSError as exc:
                self.stats["errors"].append(f"start: {exc}")
                break
            if assign is not None:
                try:
                    assign(proc)
                except Exception:
                    pass
            h = _Helper(proc)
            self.helpers.append(h)
            threading.Thread(target=self._reader, args=(h, self._answers), daemon=True).start()
            threading.Thread(target=self._writer, args=(h, self._answers), daemon=True).start()

    @staticmethod
    def _first(stream) -> None:
        """Skip what Blender prints before the helper's script runs, up to the first message's tag."""
        tag, seen = _wp._MSG, b""
        for _ in range(SKIP_MAX):
            b = stream.read(1)
            if not b:
                raise EOFError("helper stopped")
            seen = (seen + b)[-len(tag):]
            if seen == tag:
                return
        raise RuntimeError("a clash helper sent no message")

    @classmethod
    def _reader(cls, h, answers):
        try:
            cls._first(h.proc.stdout)
            size = _wp._HEAD.unpack(_wp._MSG + _wp._read(h.proc.stdout, _wp._HEAD.size - len(_wp._MSG)))[1]
            answers.put((h, _wp._loads(_wp._read(h.proc.stdout, size), "core")))
            while True:
                answers.put((h, _wp._loads(_wp._recv_bytes(h.proc.stdout), "core")))   # a helper's package: "core"
        except BaseException as exc:      # noqa: BLE001 – end of the stream or a broken message
            answers.put((h, exc))

    @staticmethod
    def _writer(h, answers):
        """Sends a helper its messages in order (a big one never blocks the master); a broken pipe is an answer."""
        while True:
            data = h.out.get()
            if data is None:
                return
            try:
                _wp._send_bytes(h.proc.stdin, data)
            except BaseException as exc:      # noqa: BLE001
                answers.put((h, exc))
                return

    def limit(self, n: int) -> None:
        """Keep at most ``n`` helpers (the rest are ended: not enough memory for them)."""
        n = max(0, int(n))
        self.n = min(self.n, n)
        for h in sorted(self.helpers, key=lambda h: h.ready)[:max(0, len(self.helpers) - n)]:
            self.helpers.remove(h)
            h.out.put(None)
            self._kill(h.proc)

    def share(self, name: str, obj) -> None:
        """Hand ``obj`` to every helper once (a job reads it as ``shared[name]``); also to helpers that come up later."""
        try:
            data = _wp._dumps(("share", name, obj))
        except Exception as exc:              # cannot be sent: the master works every job
            self.stats["errors"].append(f"share {name}: {exc}")
            self._drop_all()
            return
        self.shared.append((name, data))
        for h in self.helpers:
            if h.ready:
                h.out.put(data)

    def _lose(self, h, why: str, todo: list, frac: list) -> None:
        if h not in self.helpers:
            return
        self.stats["errors"].append(why)
        self.helpers.remove(h)
        if h.job is not None:
            todo.insert(0, h.job[0])
            frac[h.job[0]] = 0.0
            h.job = None
        h.out.put(None)
        self._kill(h.proc)

    def _drop_all(self) -> None:
        for h in list(self.helpers):
            h.out.put(None)
            self._kill(h.proc)
        self.helpers = []

    # -- work ----------------------------------------------------------------------------------------------------
    def run(self, fn: str, jobs: list, local: dict, progress=lambda f: f):
        """Work ``function(shared, job)`` for every job (``fn`` = "module.function" of this package; the function is a
        generator yielding its share done and returning its answer). Yields ``progress(share of all jobs done)`` as it
        goes; returns the answers in the order of ``jobs``. The master's own jobs read ``local``. Put the biggest jobs
        first: the helpers take them from the front, the master from the back."""
        f = _wp._function(fn)
        n = len(jobs)
        out: list = [None] * n
        done = [False] * n
        frac = [0.0] * n
        todo = list(range(n))
        only_mine: list = []                          # jobs that cannot be sent: the master's
        mine = None                                   # (job number, generator): the master's job
        self.stats["jobs"] += n
        self._calls = getattr(self, "_calls", 0) + 1
        call = self._calls                            # every job tagged (call, number): a late answer of an
        shown = 0.0                                   # earlier call is never taken; the progress shown never drops

        def take(h, msg) -> None:
            if h not in self.helpers:
                return
            if isinstance(msg, tuple) and msg[0] == "ready":
                h.ready = True
                if self.stats["start_s"] is None:
                    self.stats["start_s"] = round(time.monotonic() - self._t0, 2)
                self.stats["helpers"] += 1
                for _name, data in self.shared:
                    h.out.put(data)
                return
            if isinstance(msg, tuple) and msg[0] in ("tick", "done", "error") and h.job is not None \
                    and msg[1] == (call, h.job[0]):
                i = h.job[0]
                if msg[0] == "tick":
                    frac[i] = max(frac[i], float(msg[2]))
                    h.job = (i, time.monotonic())
                    return
                h.job = None
                if msg[0] == "done":
                    if not done[i]:
                        out[i], done[i], frac[i] = msg[2], True, 1.0
                        self.stats["by_helpers"] += 1
                else:
                    self.stats["errors"].append(str(msg[2]))
                    frac[i] = 0.0
                    todo.insert(0, i)
                    self._lose(h, "a helper failed a job", todo, frac)
                return
            if isinstance(msg, tuple) and msg[0] in ("tick", "done", "error"):
                return                                # an answer of an earlier call
            self._lose(h, f"helper: {msg!r}", todo, frac)   # stopped, a broken pipe or message

        while not all(done):
            while True:                               # the answers that are in
                try:
                    h, msg = self._answers.get_nowait()
                except queue.Empty:
                    break
                take(h, msg)
            now = time.monotonic()
            for h in list(self.helpers):
                if not h.ready and self._t0 is not None and now - self._t0 > START_TIMEOUT:
                    self._lose(h, "start: no answer", todo, frac)
                elif h.job is not None and now - h.job[1] > ANSWER_TIMEOUT:
                    self._lose(h, "a helper hangs", todo, frac)
            for h in self.helpers:
                if h.ready and h.job is None and todo:
                    i = todo.pop(0)
                    try:
                        data = _wp._dumps(("job", (call, i), fn, (jobs[i],)))
                    except Exception as exc:          # cannot be sent: the master's
                        self.stats["errors"].append(f"job {i}: {exc}")
                        only_mine.append(i)
                        continue
                    h.out.put(data)
                    h.job = (i, time.monotonic())
            starting = self.master_waits and any(not h.ready for h in self.helpers)
            if mine is None and (only_mine or todo and not starting and (self.master_helps or not self.helpers)
                                 and not any(h.ready and h.job is None for h in self.helpers)):
                # the helpers take jobs from the front (the biggest first), the master from the back: it also keeps
                # the window going, and a big job of its own would be the last to end
                i = only_mine.pop(0) if only_mine else todo.pop(-1 if self.helpers else 0)
                mine = (i, f(local, jobs[i]))
            if mine is not None:
                i, gen = mine
                try:
                    frac[i] = float(next(gen))
                except StopIteration as stop:
                    if not done[i]:
                        out[i], done[i], frac[i] = stop.value, True, 1.0
                    mine = None
            elif not all(done):
                try:
                    h, msg = self._answers.get(timeout=0.05)
                    take(h, msg)
                except queue.Empty:
                    pass
            shown = max(shown, sum(frac) / max(1, n))   # (a lost helper's job starts again: not shown as going back)
            yield progress(shown)
        return out

    # -- end -----------------------------------------------------------------------------------------------------
    @staticmethod
    def _kill(p):
        try:
            p.kill()
            p.wait(timeout=5.0)
        except Exception:
            pass
        for stream in (p.stdin, p.stdout):
            try:
                stream.close()
            except Exception:
                pass

    def close(self) -> None:
        """End every helper now (they hold nothing worth keeping)."""
        self._drop_all()
        if self._job_close is not None:
            try:
                self._job_close()
            except Exception:
                pass
            self._job_close = None
