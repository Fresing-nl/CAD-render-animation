"""Task 0877b – "a test only has to run again when something it uses has changed", ON TRIAL: every test still runs.

In a full run on GitHub (switched off for all runs by the repository variable ``FR_REACH`` = ``off``):

1. every Linux test job runs its tests in clean processes and records what each one used (``each`` for the test suite,
   ``RealApp`` for tools/ci_real_app.py; the recorder is tools/test_reach_rec.py) -> artifact ``reach-rec-<piece>-<attempt>``
2. beside the tests, the job "Trial - what could have been kept" (``plan``) holds the newest records of any branch against
   this code and says in the run's summary which tests would have kept their green result, and the hours that saves
3. after the run, the workflow "Test reach" (.github/workflows/test-reach.yml, ``collect``) turns the run's own records into
   the artifact ``reach-records`` (kept 10 days) and writes down each red result the skipping would have kept as green
4. once a week, or on a chat machine: ``python3 tools/test_reach.py week --days 7`` = the list of those, with the cause

What always runs, whatever the records say: the load check (``start``: every module loads, the app switches on and off,
the list of what Blender calls is the same), the tests that read the app's lists (``pick.is_guard``), and every test
without a record, that asks git, or that starts a program the recorder cannot see. In doubt it runs.

On a chat machine: ``~/venv/bin/python tools/test_reach.py local --store <folder> tests/test_a.py …`` runs those tests
whose result can have changed since the last time, and says why (``--ask``: only says it).
"""

from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import io
import itertools
import json
import lzma
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
import zlib
from array import array
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_reach_pick as pick  # noqa: E402
import test_reach_pieces  # noqa: E402
import test_reach_rec as rec  # noqa: E402

ROOT = os.path.dirname(HERE)
REPO = os.environ.get("GITHUB_REPOSITORY") or "Fresing-nl/CAD-render-animation"
VERSION = 3                                            # raise it when the recorder, the pieces or the keys change meaning
RECORDS, PLAN, PART = "reach-records", "reach-plan", "reach-rec-"      # the artifacts' names
WORKFLOW = "test-reach.yml"
LOOK_AT = 16                                           # so many of the newest records are held against a run
KINDS = "FOLDESXPYB"
CAUSES = os.path.join(HERE, "test_reach_causes.json")


# ---------------------------------------------------------------------------------------------- a state of the repository

def _git(root, *a) -> bytes:
    return subprocess.run(["git", *a], cwd=root, capture_output=True, check=True).stdout


def _blob_id(b: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def state_of(root: str = ROOT, commit: str = "", cache: dict | None = None) -> pick.State:
    """The repository at ``commit``, or ('') the working tree as it is, new files too. The two version files count
    without their version number. ``cache``: {content id: pieces}."""
    files, cache = {}, {} if cache is None else cache
    if commit:
        for ln in _git(root, "ls-tree", "-r", "-z", commit).decode("utf-8", "replace").split("\0"):
            if ln:
                a, p = ln.split("\t", 1)
                files[p] = a.split()[2]

        def read(p):
            return _git(root, "cat-file", "blob", f"{commit}:{p}")
    else:
        for ln in _git(root, "ls-files", "-s", "-z").decode("utf-8", "replace").split("\0"):
            if ln:
                a, p = ln.split("\t", 1)
                files[p] = a.split()[1]

        def read(p):
            with open(os.path.join(root, p), "rb") as fh:
                return fh.read()
        for p in set(_git(root, "ls-files", "-z", "-m", "-o", "-d", "--exclude-standard").decode("utf-8", "replace").split("\0")):
            if p and not os.path.isfile(os.path.join(root, p)):
                files.pop(p, None)
            elif p:
                files[p] = _blob_id(read(p))
    for p in pick.VERSION_FILES:
        if p in files:
            files[p] = _blob_id(pick._VER.sub(rb'\1"', read(p)))

    def of(p):
        c = files[p]
        if c not in cache:
            cache[c] = _pieces(read(p))
        return cache[c]
    s = pick.State(files, of)
    s.read, s.cache = read, cache
    return s


def _pieces(b: bytes):
    try:
        return test_reach_pieces.pieces(b.decode("utf-8"))
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return {"*": _blob_id(b)}, {}, {}


def read_all(s: pick.State, n: int = 4) -> None:
    """Every Python file's pieces at once, on ``n`` processes."""
    todo = [p for p in s.files if p.endswith(".py") and s.files[p] not in s.cache]
    with ThreadPoolExecutor(8) as th:
        texts = list(th.map(s.read, todo))
    if n < 2 or len(todo) < 60:
        s.cache.update((s.files[p], _pieces(b)) for p, b in zip(todo, texts))
        return
    with ProcessPoolExecutor(n) as ex:                # after the threads have ended: it forks
        for p, got in zip(todo, ex.map(_pieces, texts, chunksize=20)):
            s.cache[s.files[p]] = got


# ---------------------------------------------------------------------------------------------- the recorder's files

def _empty() -> dict:
    return {**{k: set() for k in KINDS if k != "F"}, "F": {}, "G": 0}


def pack(folder: str) -> dict:
    """The recorder's process files -> {test: {"F": {file: lines}, "O": files, …, "G": 0 | 1}}"""
    out: dict = {}
    if glob.glob(os.path.join(folder, "*" + rec.LOST)):              # a process that could not write all of it down
        out["-"] = {**_empty(), "B": {"cut off"}}
    for p in glob.glob(os.path.join(folder, "*.txt")):
        cur = "-"
        with open(p, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                k, _, v = ln.rstrip("\n").partition(" ")
                if k == "T":
                    cur = v
                    out.setdefault(cur, _empty())
                    continue
                t = out.setdefault(cur, _empty())
                if k == "F":
                    f, _, n = v.rpartition(":")
                    if n.isdigit():
                        t["F"].setdefault(f, set()).add(int(n))
                elif k == "G":
                    t["G"] = 1
                elif k in KINDS and v:
                    t[k].add(v)
    return out


def merge(a: dict, b: dict) -> dict:
    for f, ls in b["F"].items():
        a["F"].setdefault(f, set()).update(ls)
    for k in KINDS:
        if k != "F":
            a[k] |= b[k]
    a["G"] |= b["G"]
    return a


def small(r: dict) -> dict:
    return {**{k: sorted(r[k]) for k in KINDS if k != "F"}, "F": {f: sorted(x) for f, x in sorted(r["F"].items())}, "G": r["G"]}


def large(r: dict) -> dict:
    return {**{k: set(r.get(k, ())) for k in KINDS if k != "F"}, "F": {f: set(x) for f, x in r["F"].items()}, "G": r["G"]}


def write_part(out: str, job: str, units: dict) -> None:
    """A test job's result: {unit: {"ok", "secs", "cpu", "red": [checks], "rec": small(…) or None, …}} – names of tests
    and paths of the repository only, no message, no path of the machine."""
    os.makedirs(out, exist_ok=True)
    d = {"v": VERSION, "job": job, "attempt": int(os.environ.get("GITHUB_RUN_ATTEMPT") or 1), "py": sys.version.split()[0],
         "units": units}
    with lzma.open(os.path.join(out, f"part-{re.sub(r'[^A-Za-z0-9]+', '-', job)}-{d['attempt']}.json.xz"), "wt",
                   encoding="utf-8", preset=1) as fh:
        json.dump(d, fh, separators=(",", ":"))


# ---------------------------------------------------------------------------------------------- the test suite: each file alone

def _site() -> str:
    import sysconfig
    return sysconfig.get_paths()["purelib"]


KILL_S = 20.0                  # so long after the Ctrl+C a test file has to write its results


class _Stop:
    """Task 1022: ends a test file's process when the piece's time is over (tools/ci_rest.py): it says where it is, then
    Ctrl+C – pytest writes the results it has –, 20 s later the end of it and of all it started."""

    def __init__(self, pid: int, clock, at: str, dumps: bool):
        self.pid, self.at_file, self.dumps, self.sent, self.at, self.at_secs = pid, at, dumps, False, "", 0.0
        self.red: list[dict] = []                     # what had failed before the stop (tools/ci_shard.py writes it down)
        self.lock, self.ended, self.timers = threading.Lock(), False, []
        if clock is not None and clock.on:
            for wait, f in ((0.0, self.ask), (KILL_S, self.kill)):
                t = threading.Timer(max(0.0, clock.left()) + wait, f)
                t.daemon = True
                t.start()
                self.timers.append(t)

    def _send(self, sig, group: bool = False) -> bool:
        with self.lock:
            if not self.ended:
                try:
                    (os.killpg if group else os.kill)(self.pid, sig)
                    return True
                except OSError:
                    pass
        return False

    def ask(self) -> None:
        try:
            with open(self.at_file, encoding="utf-8") as fh:
                self.at = fh.read().strip()
            self.at_secs = time.time() - os.path.getmtime(self.at_file)
        except OSError:
            pass
        if self.dumps and self.at:                    # tools/ci_shard.py is there and listens
            self._send(signal.SIGUSR1)
            time.sleep(1.0)
        try:
            with open(self.at_file + ".red", encoding="utf-8") as fh:
                self.red = [json.loads(ln) for ln in fh if ln.endswith("\n")]
        except (OSError, ValueError):
            pass
        self.sent = self._send(signal.SIGINT)

    def where(self) -> str:
        try:
            with open(self.at_file + ".where", encoding="utf-8", errors="replace") as fh:
                return fh.read()[-4000:]
        except OSError:
            return ""

    def kill(self) -> None:
        self._send(signal.SIGKILL, group=True)

    def end(self) -> None:
        """The process has been waited for: its number may be another's from now on – but its group is still its own."""
        with self.lock:
            self.ended = True
        for t in self.timers:
            t.cancel()
        if self.sent:
            try:
                os.killpg(self.pid, signal.SIGKILL)   # what the stopped tests had started
            except OSError:
                pass


def _shard_of(file: str) -> dict | None:
    s = json.loads(os.environ.get("FR_SHARDS") or "{}").get(file)
    return dict(s, i=list(s["i"]) if isinstance(s["i"], list) else [s["i"]]) if s else None


def _case(parent, node: str, why: str, text: str, secs: float = 0.0):
    """A failed test in pytest's own form of a results file."""
    head, bracket, params = node.partition("[")
    names = head.split("::")
    c = ET.SubElement(parent, "testcase", classname=".".join([names[0][:-3].replace("/", "."), *names[1:-1]]),
                      name=(names[-1] if len(names) > 1 else "start") + bracket + params, time=f"{secs:.1f}")
    ET.SubElement(c, "failure", message=why).text = re.sub(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd]", "?", text)
    return f"{c.get('classname')}::{c.get('name')}"


def _known(test: str, file: str) -> float:
    """The recorded seconds of one test (0 = not known). One under ``ci_status.BIG_SECS`` has no time of its own: so long
    at most, when its file is recorded."""
    import ci_groups
    import ci_layout
    big = ci_layout.load().get("pytest_big", {}).get(test)
    return float(big or (20.0 if test and file in ci_groups.load_times().get("pytest_files", {}) else 0.0))


def _stopped(file: str, g: dict, st: _Stop, again: bool) -> dict:
    """What a test file the clock ended says: only what had failed before the stop counts (``st.red``) – whatever its
    process says after it, its exit code too: a test can swallow the Ctrl+C and end green, or turn it into an error of its
    own. The rest is left over. In a piece that already does the rest (``again``) a test without an end is a fault, by name."""
    import ci_rest
    secs = st.at_secs if st.at else g["secs"]          # it never came to a first test: the file itself
    s = ET.Element("testsuite", name="pytest", errors="0", skipped="0", time="0")
    red, text = [], ""
    for r in {r["id"]: r for r in st.red}.values():
        first = next((ln for ln in reversed(r["text"].splitlines()) if ln.strip()), "").strip()
        red.append(_case(s, r["id"], first[:300], r["text"]))
        text += f"{r['text']}\nFAILED {r['id']} - {first[:300]}\n"
    text += "".join(f"  | {ln}\n" for ln in g["text"].splitlines()[-40:]).replace('File "', 'in "')    # pytest's own words: they
    # name the stop as a fault (merge_train.failing_names reads them)
    left = {"file": file, "shard": _shard_of(file), "secs": round(g["secs"], 1), "at": st.at, "at_secs": round(secs, 1)}
    if again and ci_rest.hangs(secs, _known(st.at, file)):
        why = f"did not end in {secs / 60:.0f} min (it hangs: the piece had nothing else to wait for)"
        text += f"\nIt stood here:\n{st.where()}\nFAILED {st.at or file} - {why}\n"
        red.append(_case(s, st.at or file, why, why, secs))
    elif again:
        text += "\n" + ci_rest.over_words(file, g["secs"], st.at) + "\n"
    s.set("tests", str(len(red)))
    s.set("failures", str(len(red)))
    g.update(suites=[s] if red else [], red=red, code=1 if red or again else 0, idle=False, left=left, text=text)
    return g


def one(file: str, opts, rec_dir: str = "", root: str = ROOT, clock=None) -> dict:
    """One test file in a process of its own – own home, settings and temp folder: no file sees what another left, in
    memory or on disk, so what it uses is recorded whole and its order is no input. ``clock`` (``ci_rest.Clock``): when
    the piece's time is over the file is stopped; ``left`` then says what it did not finish."""
    work = tempfile.mkdtemp(prefix="fr_each_")
    try:
        env = dict(os.environ, TMPDIR=os.path.join(work, "tmp"), HOME=os.path.join(work, "home"),
                   BLENDER_USER_RESOURCES=os.path.join(work, "blender"), FR_EACH_AT=os.path.join(work, "at.txt"))
        for k in ("TMPDIR", "HOME", "BLENDER_USER_RESOURCES"):
            os.makedirs(env[k])
        env.setdefault("FRESING_TEST_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "fresing-tests"))
        for k in [k for k in env if k.startswith(("PYTEST_", "FR_REACH")) or k in ("FR_LEFT_TO", "FR_PIECE", "FR_ROUND")]:
            del env[k]                                # task 1022: a tool a test starts must not hand over in this job's name
        if env.get("JOB_T0") and not env.get("FR_DUMP_TO") and os.path.exists(f"/proc/{os.getpid()}/fd/2"):
            env["FR_DUMP_TO"] = f"/proc/{os.getpid()}/fd/2"      # tools/ci_shard.py: where a stopped piece says it stood
        if rec_dir:
            env.update(FR_REACH_OUT=rec_dir, FR_REACH_ROOT=root, FR_REACH_TEST="T:" + file)
        x, out = os.path.join(work, "junit.xml"), os.path.join(work, "out.txt")
        t0 = time.time()
        with open(out, "wb") as fh:
            p = subprocess.Popen([sys.executable, "-m", "pytest", file, *opts, "-p", "no:cacheprovider", "--junitxml=" + x],
                                 cwd=root, env=env, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
            stop = _Stop(p.pid, clock, env["FR_EACH_AT"], "ci_shard" in opts)
            _pid, st, ru = os.wait4(p.pid, 0)         # processor time of the file with every program it waited for
            p.returncode = os.waitstatus_to_exitcode(st)
            stop.end()
        secs = time.time() - t0
        with open(out, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        try:
            suites = list(ET.parse(x).getroot())
        except (OSError, ET.ParseError):
            suites = []
        code = 0 if p.returncode == 5 else p.returncode           # 5 = no test in this piece of the file
        if stop.sent:
            return _stopped(file, {"file": file, "secs": secs, "cpu": ru.ru_utime + ru.ru_stime, "text": text, "suites": suites},
                            stop, clock.round == 2)
        if not suites:                                # the process itself stopped, with code 0 too: name the test it was in
            code = code or 1
            try:
                with open(env["FR_EACH_AT"], encoding="utf-8") as fh:
                    at = fh.read().strip()
            except OSError:
                at = file
            why = f"the test process stopped (exit code {p.returncode}) and wrote no results"
            text += f"\nFAILED {at} - {why}\n"
            s = ET.Element("testsuite", name="pytest", tests="1", errors="1", failures="0", skipped="0", time=f"{secs:.3f}")
            c = ET.SubElement(s, "testcase", classname=file[:-3].replace("/", "."), name=at.partition("::")[2] or "start",
                              time=f"{secs:.3f}")
            ET.SubElement(c, "error", message=why).text = why
            suites = [s]
        red = [f"{c.get('classname', '')}::{c.get('name', '')}" for s in suites for c in s.iter("testcase")
               if c.find("failure") is not None or c.find("error") is not None]
        cases = [c for s in suites for c in s.iter("testcase")]
        idle = bool(cases) and all(c.find("skipped") is not None for c in cases)
        return {"file": file, "idle": idle, "code": code, "secs": secs, "cpu": ru.ru_utime + ru.ru_stime, "text": text, "suites": suites,
                "red": red}
    finally:
        shutil.rmtree(work, ignore_errors=True)


TALK = re.compile(r"^(\s*[\d.]+s (call|setup|teardown) |ci_shard: |PC: )")      # what a green file still says in the log


def _known_secs(files) -> dict[str, float]:
    """What the files took when their times were recorded; a part of a file counts as the whole."""
    try:
        import ci_groups
        t = ci_groups.load_times()["pytest_files"]
        return {f: float(t.get(f, 0.0)) for f in files}
    except Exception:  # noqa: BLE001 – then nothing is known to be short
        return {}


def _not_begun(file: str, again: bool) -> dict:
    import ci_rest
    return {"file": file, "idle": False, "code": int(again), "secs": 0.0, "cpu": 0.0, "suites": [], "red": [],
            "text": ci_rest.over_words(file, 0.0) if again else "", "left": {"file": file, "shard": _shard_of(file), "secs": 0.0}}


def each(files, opts=(), n: int = 4, junit: str = "", out: str = "", job: str = "", root: str = ROOT) -> int:
    """The test files, ``n`` at a time in the order given, each alone; 0 = all green. ``out``: also record what each
    uses, into ``out``/part-….json.xz. Task 1022: when the piece's time is over (``ci_rest.Clock``) what is not finished
    is handed over to new pieces, and is no red."""
    import ci_rest
    clock = ci_rest.Clock()
    known = _known_secs(files) if clock.on else {}

    def run(f):
        if not clock.may_start(known.get(f, 0.0) * max(1.0, n / 2)):
            return _not_begun(f, clock.round == 2)
        return one(f, list(opts), raw and _folder(raw, f), root, clock)
    raw = tempfile.mkdtemp(prefix="fr_reach_") if out else ""
    site = ""
    if raw:
        try:
            site = _site()
            rec.install_pth(site)
        except Exception as e:  # noqa: BLE001 – without the recorder the tests run all the same
            print(f"test_reach: not recording ({e})", flush=True)
            raw = site = ""
    all_, units, bad, left = ET.Element("testsuites"), {}, [], []
    try:
        with ThreadPoolExecutor(max(1, n)) as ex:
            for g in ex.map(run, files):
                if g.get("left"):
                    left.append(g["left"])
                print(f"{'RED' if g['code'] else 'ok ' if not g.get('left') else '-- '} {g['file']} {g['secs']:.1f} s, {g['cpu']:.1f} s of processor", flush=True)
                if g["code"]:
                    bad.append(g["file"])                      # (where a stopped one stood is in its text)
                    print(g["text"][-60000:], flush=True)
                else:
                    print("".join(ln + "\n" for ln in g["text"].splitlines() if TALK.match(ln)), end="", flush=True)
                for s in g["suites"]:
                    all_.append(s)
                if out and not g.get("left"):
                    units["T:" + g["file"]] = _unit(g["file"], g, raw and _folder(raw, g["file"]))
    finally:
        if site:
            rec.remove_pth(site)
        if raw:
            shutil.rmtree(raw, ignore_errors=True)
    if junit:
        os.makedirs(os.path.dirname(os.path.abspath(junit)), exist_ok=True)
        ET.ElementTree(all_).write(junit, encoding="utf-8")
    if out:
        _safely(write_part, out, job, units)
    if left and clock.round == 1:
        ci_rest.hand_over(clock, "t", left)
    print(f"{len(files) - len({*bad, *(x['file'] for x in left)})} of {len(files)} test files green, each in a process of its own" +
          (": red " + ", ".join(bad) if bad else ""), flush=True)
    return 1 if bad else 0


def _folder(raw: str, file: str) -> str:
    d = os.path.join(raw, file.replace("/", "_"))
    os.makedirs(d, exist_ok=True)
    return d


def _unit(file: str, g: dict, folder: str) -> dict:
    r = None
    if folder:
        r = _empty()
        for x in (_safely(pack, folder) or {}).values():
            merge(r, x)
        # it does not even name the test itself, or every test in it was skipped here: nothing was tested, nothing to keep
        if g.get("idle") or not any(os.path.normpath(f) == file for f in r["F"]):
            r = None
        shutil.rmtree(folder, ignore_errors=True)
    shard = json.loads(os.environ.get("FR_SHARDS") or "{}").get(file)
    i = (shard["i"] if isinstance(shard["i"], list) else [shard["i"]]) if shard else [1]
    return {"ok": not g["code"], "secs": round(g["secs"], 1), "cpu": round(g["cpu"], 1), "red": g["red"][:50],
            "part": i, "of": int(shard["k"]) if shard else 1, "rec": small(r) if r else None}


def _safely(fn, *a):
    """The trial never turns a test red."""
    try:
        return fn(*a)
    except Exception as e:  # noqa: BLE001
        print(f"test_reach: {fn.__name__}: {type(e).__name__}: {e}", flush=True)
        return None


# ---------------------------------------------------------------------------------------------- the real app's tests

class RealApp:
    """What tools/ci_real_app.py calls round each of its tests. ``on`` is False = nothing is recorded."""

    def __init__(self, blender: str, out: str):
        self.on, self.out, self.units, self.sites = bool(out), out, {}, []
        if not self.on:
            return
        try:
            self.raw = tempfile.mkdtemp(prefix="fr_reach_")
            folder = os.path.dirname(os.path.realpath(blender))
            self.sites = [_site()] + glob.glob(os.path.join(folder, "*", "python", "lib", "python3*", "site-packages"))
            for s in self.sites:
                rec.install_pth(s)
        except Exception as e:  # noqa: BLE001
            print(f"test_reach: not recording ({e})", flush=True)
            self.on = False

    def before(self, env: dict, part: str) -> None:
        if self.on:
            import resource
            r = resource.getrusage(resource.RUSAGE_CHILDREN)
            self.cpu = r.ru_utime + r.ru_stime
            env.update(FR_REACH_OUT=_folder(self.raw, part.replace("#", "_")), FR_REACH_ROOT=ROOT, FR_REACH_TEST="R:" + part)

    def after(self, part: str, ok: bool, secs: float, red, ids=(), line_secs=None) -> None:
        """``ids``: the lines of a piece of the PC check or the test tour; ``red``: the failing checks or lines"""
        if self.on:
            import resource
            r = resource.getrusage(resource.RUSAGE_CHILDREN)
            self.units["R:" + part] = {"ok": bool(ok), "secs": round(secs, 1), "ids": list(ids), "lines": line_secs or {},
                                       "cpu": round(r.ru_utime + r.ru_stime - self.cpu, 1),
                                       "red": [str(x)[:120] if ids else re.sub(r"[/\\]\S+", "…", str(x))[:120] for x in red][:50]}

    def close(self, job: str) -> None:
        if self.on:
            for u, d in self.units.items():
                r = _empty()
                for x in (_safely(pack, _folder(self.raw, u[2:].replace("#", "_"))) or {}).values():
                    merge(r, x)
                d["rec"] = small(r) if r["F"] else None
            _safely(write_part, self.out, job, self.units)
            for s in self.sites:
                rec.remove_pth(s)
            shutil.rmtree(self.raw, ignore_errors=True)


# ---------------------------------------------------------------------------------------------- records of one run

class Records:
    """The green tests of one full run: what each depends on, and the values there. One zip file, no pickle (it may come
    from any branch): ``meta.json`` + ``bits`` (per test and level one bit per key)."""

    def __init__(self, meta: dict, bits: dict):
        self.meta, self.bits = meta, bits              # bits {(unit, level): int}

    def write(self, path: str) -> None:
        n = (len(self.meta["keys"]) + 7) // 8
        order = sorted(self.bits)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_LZMA) as z:
            z.writestr("meta.json", json.dumps({**self.meta, "order": order}, separators=(",", ":")))
            z.writestr("bits", b"".join(self.bits[k].to_bytes(n, "little") for k in order))

    @classmethod
    def read(cls, path_or_bytes) -> "Records | None":
        src = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else path_or_bytes
        with zipfile.ZipFile(src) as z:
            meta = json.loads(z.read("meta.json"))
            if meta.get("v") != VERSION or meta.get("py", "").split(".")[:2] != sys.version.split()[0].split(".")[:2]:
                return None                            # another meaning, or another Python: its syntax trees may differ
            raw, n = z.read("bits"), (len(meta["keys"]) + 7) // 8
        return cls(meta, {tuple(k): int.from_bytes(raw[i * n:(i + 1) * n], "little") for i, k in enumerate(meta.pop("order"))})

    def changed(self, now: pick.State, data=None) -> int:
        """The keys whose value is not what it was, as bits. ``data``: what the app's modules hold once it is on (the load
        check's): a table another file changed counts as changed for every test that reads it."""
        had = self.meta.get("data") or {}
        other = {k for k in had.keys() | data.keys() if had.get(k) != data.get(k)} if data is not None and had else set()
        same = {f for f, c in self.meta["files"].items() if now.files.get(f, "")[:12] == c}
        diff = bytearray((len(self.meta["keys"]) + 7) // 8)
        for i, (k, v) in enumerate(zip(self.meta["keys"], self.meta["vals"])):
            if not (k[0] in "WPE" and k[1] in same) and now.value(tuple(k)) != v or \
                    other and k[0] in "PE" and f"{k[1]}:{k[2].lstrip('=')}" in other:
                diff[i >> 3] |= 1 << (i & 7)
        return int.from_bytes(diff, "little")

    def names(self, bits: int, most: int = 4) -> list[str]:
        out = []
        while bits and len(out) < most:
            i = (bits & -bits).bit_length() - 1
            bits &= bits - 1
            k = self.meta["keys"][i]
            out.append(k[1] + (":" + k[2] if k[2] else ""))
        return out


_JOB: tuple = ()


def _keys_of(a):
    dep, real = a
    g, start, calls = _JOB
    return [pick.keys(dep, g, lv, start, real, calls) for lv in pick.LEVELS]


def make_records(units: dict, state: pick.State, meta: dict, start=None, n: int = 4, least: int = 600) -> Records:
    """``units`` {name: {"ok", "cpu", "rec": large(…), "ids", "lines"}} -> the records of the green ones"""
    global _JOB
    deps, blind = {}, {}
    for u, d in units.items():
        if d["rec"] is None:
            blind[u] = "no record"
            continue
        dep = pick.clean(unpacked(d["rec"]), state)
        if dep["blind"]:
            blind[u] = dep["blind"]
        deps[u] = dep
    # the STEP reader keeps what it read in a folder the tests of one job share: count it for every real-app piece
    reader = {}
    for u, dep in deps.items():
        for f, x in dep["mods"].items():
            if u.startswith("R:") and f.startswith(pick.APP + "importer/"):
                reader.setdefault(f, set()).update(x)
    for u, dep in deps.items():
        if u.startswith("R:"):
            for f, x in reader.items():
                dep["mods"].setdefault(f, set()).update(x)
    start = pick.start_code(deps.values(), least=least) if start is None else start
    good = [u for u, d in units.items() if d["ok"] and u in deps and u not in blind]
    g = pick.Graph(state)
    g.names()
    _JOB = (g, frozenset(start), pick.called(meta.get("handlers")))
    import multiprocessing
    # Do not keep a set of thousands of repeated key tuples per test. Number each key
    # once as it arrives, then remap those small integers to the usual sorted table.
    numbers, rows = {}, {}

    def take(results):
        for u, levels in zip(good, results, strict=True):
            for lv, ks in zip(pick.LEVELS, levels):
                rows[u, lv] = array("I", (numbers.setdefault(k, len(numbers)) for k in ks))

    jobs = ((deps[u], u.startswith("R:")) for u in good)
    if n > 1 and len(good) > 8:                       # forked: the graph is shared, not copied
        with multiprocessing.get_context("fork").Pool(n) as p:
            take(p.imap(_keys_of, jobs, chunksize=4))
    else:
        take(map(_keys_of, jobs))
    table = sorted(numbers)
    index = [0] * len(table)
    for i, key in enumerate(table):
        index[numbers[key]] = i
    bits = {}
    for row, keys in rows.items():
        b = bytearray((len(table) + 7) // 8)
        for k in keys:
            i = index[k]
            b[i >> 3] |= 1 << (i & 7)
        bits[row] = int.from_bytes(b, "little")
    used = {k[1] for k in table if k[0] in "WPE"}
    names = {f"{k[1]}:{k[2].lstrip('=')}" for k in table if k[0] in "PE"}
    meta = {**meta, "data": {k: v for k, v in (meta.get("data") or {}).items() if k in names}}
    meta = {"v": VERSION, "py": sys.version.split()[0], **meta, "keys": table, "vals": [state.value(k) for k in table],
            "files": {f: c[:12] for f, c in state.files.items() if f in used}, "blind": blind,
            "start": sorted(start), "units": {u: {"cpu": units[u]["cpu"], "ids": units[u].get("ids", []),
                                                  "lines": units[u].get("lines", {})} for u in good}}
    return Records(meta, bits)


# ---------------------------------------------------------------------------------------------- the decision

def guards(state: pick.State, tests) -> set[str]:
    """The tests that read the app's lists: they run whatever the records say."""
    script = {}
    if any(t.startswith("R:") for t in tests):
        import ci_real_app
        script = {"R:" + k: "tools/" + v[1] for k, v in ci_real_app.TESTS.items() if v[1]}
    where = {t: t[2:] if t.startswith("T:") else script.get(t) for t in tests}
    return {t for t, f in where.items() if f in state.files and pick.is_guard(state.read(f).decode("utf-8", "replace"))}


def decide(state: pick.State, records: list, wanted: dict, handlers=None, data=None) -> dict:
    """Which of the ``wanted`` tests {name: seconds, a guess} would keep their result.

    -> {test: {"cpu", "own": source or "", "careful": source or "", "why": …}}; ``source`` = the run whose green result
    holds. A test is a file ("T:…"), a real-app test ("R:…") or one line of the PC check or tour ("P:…"): a line holds as
    long as everything the piece it ran in used is the same."""
    out = {t: {"cpu": s, "own": "", "careful": "", "why": "no green result yet", "n": 1 << 60} for t, s in wanted.items()}
    for r in records:
        if handlers is not None and (not handlers or r.meta.get("handlers") != handlers):     # or nobody could tell
            for d in out.values():
                if not d["own"] and d["n"] == 1 << 60:
                    d["why"] = "what Blender calls in the app differs"
            continue
        ch = r.changed(state, data)
        for u, m in r.meta["units"].items():
            here = {lv: r.bits[(u, lv)] & ch for lv in pick.LEVELS}
            n = here["own"].bit_count()
            for t in ["P:" + i for i in m["ids"]] or [u]:
                d = out.get(t)
                if d is None:
                    continue
                if d["n"] == 1 << 60:
                    d["cpu"] = m["lines"].get(t[2:], d["cpu"]) if m["ids"] else m["cpu"]
                for lv in pick.LEVELS:
                    if not here[lv] and not d[lv]:
                        d[lv] = str(r.meta.get("run", "?"))
                if n < d["n"]:
                    d["n"] = n
                    if n:
                        d["why"] = f"{n} changed: " + ", ".join(r.names(here["own"]))
        for u, why in r.meta.get("blind", {}).items():
            if u in out and out[u]["n"] == 1 << 60:
                out[u]["why"] = why
    fixed = guards(state, out)
    for t, d in out.items():
        if t in fixed:
            d["careful"] = ""
            if d["cpu"] < pick.GUARD_MOST:
                d.update(own="", why="it reads the app's lists")
        if d["own"]:
            d["why"] = ""
        del d["n"]
    return out


def wanted_now(root: str = ROOT) -> dict:
    """Every test of a full run that is on trial, with its seconds as far as known. (The made demo's files, the packaged
    self-test, the build and the Windows parts always run.)"""
    import ci_groups
    import ci_layout
    import ci_real_app
    times, lt = ci_groups.load_times(), ci_layout.load()
    files = ci_groups.test_files(root)
    demo = set(ci_groups.demo_files(files, root))
    out = {"T:" + f: float(times.get("pytest_files", {}).get(f, 10)) for f in files if f not in demo}
    out.update({"R:" + k: 1.6 * float(lt.get("real_app", {}).get(k, 60)) for k in ci_real_app.TESTS if k not in ci_layout.PCC_KEYS})
    ids = ci_layout.lines("F") + ci_layout.lines("H") + [i for i, _ in ci_layout.tour_stops()]
    out.update({"P:" + i: 1.6 * float(lt.get("pcc_linux", {}).get(i, 10)) for i in ids})
    return out


def hours(plan: dict, level: str = "") -> float:
    return sum(d["cpu"] for d in plan.values() if not level or d[level]) / 3600


# ---------------------------------------------------------------------------------------------- the load check

def start_check(root: str = ROOT) -> tuple[list[str], list[str], dict]:
    """Does the app still start? Always runs: every module loads, every name a function uses exists in its file, the
    extension switches on and off. -> (what is wrong, the functions Blender calls, in its order, what
    the app's modules hold once it is on: {"file:NAME": hash})."""
    root = os.path.abspath(root)
    code = "import sys; sys.path[:0] = [sys.argv[1], sys.argv[2]]; import test_reach_start as s; s.main(sys.argv[2])"

    def once(seed):
        p = subprocess.run([sys.executable, "-c", code, HERE, root], capture_output=True, text=True, errors="replace", cwd=root,
                           env=dict(os.environ, PYTHONHASHSEED=seed))
        m = re.search(r"^START_CHECK (\{.*\})$", p.stdout, re.M)
        if m:
            return json.loads(m[1])
        last = (p.stderr or p.stdout).strip().splitlines()[-1:] or ["nothing said"]
        return {"bad": [f"the load check stopped (exit code {p.returncode}): {last[0][:200]}"], "handlers": [], "data": {}}
    with ThreadPoolExecutor(2) as ex:                 # twice: what differs between two starts (a time, an id) says nothing
        d, e = ex.map(once, ("0", "1"))
    return d["bad"] or e["bad"], d["handlers"], {k: v for k, v in d["data"].items() if e["data"].get(k) == v}


# ---------------------------------------------------------------------------------------------- GitHub

def api(path: str, raw: bool = False):
    for wait in (2, 8, 0):
        r = subprocess.run(["gh", "api", path], capture_output=True)
        if not r.returncode:
            return r.stdout if raw else json.loads(r.stdout)
        if not wait:
            raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:200])
        time.sleep(wait)


def download(artifact_id) -> dict[str, bytes]:
    """The files of an artifact {name: bytes}"""
    with zipfile.ZipFile(io.BytesIO(api(f"repos/{REPO}/actions/artifacts/{artifact_id}/zip", raw=True))) as z:
        return {n: z.read(n) for n in z.namelist()}


def newest_records(most: int = LOOK_AT) -> list:
    """The newest records of any branch (made on main by the workflow "Test reach"), newest first."""
    got = api(f"repos/{REPO}/actions/artifacts?name={RECORDS}&per_page={most * 2}")["artifacts"]
    ids = [a["id"] for a in got if not a["expired"]][:most]

    def load(i):
        try:
            got = download(i)
            return Records.read(got[RECORDS + ".zip"]) if RECORDS + ".zip" in got else None      # its load check was red
        except Exception as e:  # noqa: BLE001 – one unreadable record less
            print(f"records {i}: {type(e).__name__}: {e}")
            return None
    with ThreadPoolExecutor(6) as ex:
        return [r for r in ex.map(load, ids) if r]


def summary(text: str) -> None:
    print(text, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def pct(a: float, b: float) -> str:
    return f"{a / b:.0%}" if b else "–"


def reasons(plan: dict, most: int = 12) -> list[tuple[str, float, int]]:
    """What makes the most hours run: [(reason, hours, tests)] – the first changed piece names a test's reason."""
    by: dict = {}
    for d in plan.values():
        if d["own"]:
            continue
        w = re.sub(r"^\d+ changed: ([^,]+).*", r"\1", d["why"])
        h, n = by.get(w, (0.0, 0))
        by[w] = (h + d["cpu"] / 3600, n + 1)
    return [(w, h, n) for w, (h, n) in sorted(by.items(), key=lambda x: -x[1][0])[:most]]


def plan_text(plan: dict, records: list, bad: list[str], secs: float) -> str:
    n, all_ = len(plan), hours(plan)
    o = ["### Trial: what could have kept its green result (every test ran)", ""]
    if not records:
        return "\n".join(o + ["No records yet: nothing could have been kept.", ""])
    if bad:
        o += ["**The load check is red** – with the skipping on, that would be the answer: " + bad[0][:200], ""]
    o += ["| | Tests kept | Processor-hours saved | Left to run |", "| --- | ---: | ---: | ---: |"]
    for lv, name in (("own", "as study 0788 recommends"), ("careful", "the more careful way")):
        k = sum(1 for d in plan.values() if d[lv])
        o.append(f"| {name} | {k} of {n} | **{hours(plan, lv):.1f} h** of {all_:.1f} h ({pct(hours(plan, lv), all_)}) | "
                 f"{all_ - hours(plan, lv):.1f} h |")
    o += ["", f"Held against the records of the {len(records)} newest full runs of any branch, in {secs:.0f} s. The build, the "
          "Windows parts, the made demo and the packaged self-test always run and are not counted.", "",
          "| What would make tests run | Hours | Tests |", "| --- | ---: | ---: |"]
    o += [f"| {w.replace('|', '/')[:140]} | {h:.1f} | {k} |" for w, h, k in reasons(plan)]
    return "\n".join(o) + "\n"


def cmd_plan(out: str, look_at: int = LOOK_AT) -> int:
    t0 = time.time()
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.submit(start_check), ex.submit(lambda: _safely(newest_records, look_at) or [])
        (bad, handlers, data), records = a.result(), b.result()
    now = state_of(ROOT)
    plan = decide(now, records, wanted_now(), handlers, data)
    os.makedirs(out, exist_ok=True)
    with lzma.open(os.path.join(out, PLAN + ".json.xz"), "wt", encoding="utf-8") as fh:
        json.dump({"v": VERSION, "plan": plan, "start_bad": bad, "handlers": handlers, "data": data, "records": [
            {k: r.meta.get(k) for k in ("run", "branch", "sha", "at")} for r in records]}, fh)
    summary(plan_text(plan, records, bad, time.time() - t0))
    for x in bad[:20]:
        print("load check:", x)
    print("REACH_PLAN " + json.dumps({"tests": len(plan), "records": len(records), "hours": round(hours(plan), 2),
                                      **{lv: round(hours(plan, lv), 2) for lv in pick.LEVELS}}))
    return 0


# ---------------------------------------------------------------------------------------------- after the run

def unpacked(record):
    """Expand only the winning shards of one test. Local runs already hold a merged record."""
    if not isinstance(record, list):
        return record
    result = _empty()
    for part in record:
        merge(result, large(json.loads(zlib.decompress(part))))
    return result


def merge_parts(parts, compact: bool = False) -> tuple[dict, dict]:
    """The job files of one run -> ({unit: the newest result, a cut file's pieces put together}, {test: its red checks in
    any attempt, and whether a later attempt was green}). A line of the PC check or tour counts by itself."""
    got: dict = {}                                    # unit -> {attempt: [results]}
    for p in parts:
        if p.get("v") != VERSION:
            continue
        for u, d in p["units"].items():
            name = u + " " + p["job"] if d.get("ids") else u       # "R:pccheck#1" of another job is another piece
            if compact and d["rec"]:
                # Artifacts can arrive out of order. Keep the candidate shards compressed
                # until all attempts are known, without holding the downloaded job.
                d = dict(d, rec=zlib.compress(json.dumps(d["rec"]).encode(), 1))
            got.setdefault(name, {}).setdefault(p["attempt"], []).append(d)
    units, red = {}, {}

    def say(test, checks, ok, attempt):
        if checks and not ok:
            red.setdefault(test, {"checks": [], "again": False})["checks"] += [c for c in checks if c not in red[test]["checks"]]
        elif test in red:
            red[test]["again"] = True
    for u, by in got.items():
        pieces: dict = {}
        for a in sorted(by):
            for d in by[a]:
                for i in d.get("part") or [1]:
                    pieces[i] = d                     # a later attempt's result stands for the earlier one's
                if d.get("ids"):
                    for x in d["ids"]:
                        say("P:" + x, [c for c in d["red"] if c == x], x not in d["red"], a)
                else:
                    say(u, d["red"] or ["it stopped"], d["ok"], a)
        mine = list({id(d): d for d in pieces.values()}.values())
        r = None
        if len(pieces) >= max(d.get("of", 1) for d in mine) and all(d["rec"] for d in mine):
            if compact:
                r = [d["rec"] for d in mine]
            else:
                r = _empty()
                for d in mine:
                    merge(r, large(d["rec"]))
        units[u] = {"ok": all(d["ok"] for d in mine) and r is not None, "secs": sum(d["secs"] for d in mine),
                    "cpu": round(sum(d["cpu"] for d in mine), 1), "ids": mine[0].get("ids", []), "rec": r,
                    "lines": mine[0].get("lines", {})}
        if units[u]["ids"]:                            # a line's share of its piece's processor time
            total = sum(units[u]["lines"].values()) or 1
            units[u]["lines"] = {i: round(units[u]["cpu"] * units[u]["lines"].get(i, 0) / total, 1) for i in units[u]["ids"]}
    return units, red


def judge(plan: dict, units: dict, red: dict, start_bad) -> dict:
    """The run's own processor time put into the plan, and every red result the skipping would have kept as green."""
    cpu = {}
    for u, d in units.items():
        cpu.update({"P:" + i: s for i, s in d["lines"].items()} if d["ids"] else {u: d["cpu"]})
    plan = {t: {**d, "cpu": cpu.get(t, d["cpu"])} for t, d in plan.items()}
    missed = [{"test": t, "checks": red[t]["checks"][:6], "own": plan[t]["own"], "careful": plan[t]["careful"],
               "again": red[t]["again"]} for t in sorted(red) if t in plan and plan[t]["own"]]
    return {"tests": len(plan), "ran": len(cpu), "hours": round(hours(plan), 2), "kept": sum(1 for d in plan.values() if d["own"]),
            **{lv: round(hours(plan, lv), 2) for lv in pick.LEVELS}, "red": len([t for t in red if t in plan]),
            "load_check_red": bool(start_bad), "missed": missed}


def cmd_collect(run_id: str, out: str, commit_root: str = ROOT, folder: str = "") -> int:
    """After a full run: its records -> ``out``/reach-records.zip, and the line REACH_RUN the weekly list reads.
    ``folder``: the run's artifacts already on disk (tests)."""
    run = api(f"repos/{REPO}/actions/runs/{run_id}")
    if (run.get("head_repository") or {}).get("full_name", "").lower() != REPO.lower():
        print("a run of another repository: nothing is taken from it")
        return 0
    arts, page = [], 1
    while True:
        b = api(f"repos/{REPO}/actions/runs/{run_id}/artifacts?per_page=100&page={page}")["artifacts"]
        arts += b
        if len(b) < 100:
            break
        page += 1
    def records(artifacts):
        for a in artifacts:
            if not a["expired"]:
                for b in (_safely(download, a["id"]) or {}).values():
                    yield json.loads(lzma.decompress(b))

    plans = records(a for a in arts if a["name"] == PLAN)
    plan = next(plans, None)
    parts = records(a for a in arts if a["name"].startswith(PART))
    first = next(parts, None)
    if first is None:
        print("no records in this run (not a full run, or the trial is switched off)")
        return 0
    return finish(run, itertools.chain((first,), parts), plan, out, commit_root)


def finish(run: dict, parts, plan: dict | None, out: str, root: str = ROOT) -> int:
    t0, sha = time.time(), run["head_sha"]
    units, red = merge_parts(parts, compact=True)
    if subprocess.run(["git", "cat-file", "-e", sha + "^{commit}"], cwd=root, capture_output=True).returncode:
        subprocess.run(["git", "fetch", "-q", "--no-tags", "--depth=1", "origin", sha], cwd=root, check=True)
    state = state_of(root, sha)
    read_all(state)
    recs = make_records(units, state, {"run": run["id"], "attempt": run.get("run_attempt", 1), "sha": sha,
                                       "branch": run["head_branch"], "at": run["created_at"],
                                       "handlers": (plan or {}).get("handlers") or [], "data": (plan or {}).get("data") or {}})
    os.makedirs(out, exist_ok=True)
    if (plan or {}).get("handlers") and not plan.get("start_bad"):
        recs.write(os.path.join(out, RECORDS + ".zip"))
    j = judge((plan or {}).get("plan", {}), units, red, (plan or {}).get("start_bad"))
    j = {"run": run["id"], "attempt": run.get("run_attempt", 1), "branch": run["head_branch"], "sha": sha[:9],
         "at": run["created_at"], **j, "recorded": len(recs.meta["units"]), "blind": len(recs.meta["blind"])}
    summary(f"### Test reach of run [{run['id']}](https://github.com/{REPO}/actions/runs/{run['id']}) ({run['head_branch']})\n\n"
            f"- {j['recorded']} green tests recorded for the runs to come ({j['blind']} cannot be: they ask git, start a "
            "program the recorder cannot see, or left no record)\n"
            f"- with the skipping on: **{j['own']:.1f} of {j['hours']:.1f} processor-hours saved** ({pct(j['own'], j['hours'])}), "
            f"the careful way {j['careful']:.1f}\n- red tests: {j['red']}, of them kept as green by the skipping: "
            f"**{len(j['missed'])}**\n" + "".join(f"  - `{m['test'][2:]}`: {', '.join(m['checks'])[:200]}\n" for m in j["missed"]) +
            f"\nWorked out in {time.time() - t0:.0f} s.")
    with open(os.path.join(out, "run.json"), "w", encoding="utf-8") as fh:      # so the weekly list finds this run always
        json.dump(j, fh, ensure_ascii=False)
    print("REACH_RUN " + json.dumps(j, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------------------------- the weekly list

def speed_checks(root: str = ROOT) -> set[str]:
    """The checks that compare a time with a limit (study 0788's list): on a server they run apart, at night."""
    try:
        with open(os.path.join(root, "tasks", "0788", "SPEED-CHECKS.md"), encoding="utf-8") as fh:
            return set(re.findall(r"\btest_\w+", fh.read()))
    except OSError:
        return set()


def cause_of(m: dict, rows: list[dict], known: list[dict], speed: set[str]) -> str:
    """Why a kept-as-green result was red, as far as it can be told; '' = unexplained."""
    text = m["test"] + " " + " ".join(m["checks"])
    for k in known:                                   # tools/test_reach_causes.json: written down after looking
        if k["test"] in text and (not k.get("run") or k["run"] == m["run"]):
            return k["cause"]
    names = [re.sub(r"\[.*", "", c.rpartition("::")[2]) for c in m["checks"]]
    if m["again"] or any(r["test"] == m["test"] and r["run"] == m["run"] and r["again"] for r in rows):
        return "chance: green when run again on the same code"
    if names and all(n in speed for n in names):
        return "speed check: it measures the time (runs apart, at night)"
    if m.get("load_check_red"):
        return "found by the load check, which always runs"
    return ""


def week_text(runs: list[dict], days: int, known=(), speed=frozenset()) -> str:
    newest = {}
    for r in runs:
        if r["run"] not in newest or r["attempt"] >= newest[r["run"]]["attempt"]:
            newest[r["run"]] = r
    rows = [{**m, "run": r["run"], "at": r["at"], "branch": r["branch"], "load_check_red": r["load_check_red"]}
            for r in runs for m in r["missed"]]
    seen, lines, open_ = set(), [], 0
    for m in sorted(rows, key=lambda m: (m["at"], m["test"])):
        if (m["run"], m["test"]) in seen:
            continue
        seen.add((m["run"], m["test"]))
        why = cause_of(m, rows, list(known), set(speed))
        open_ += not why
        lines.append(f"| {m['at'][:16].replace('T', ' ')} | [{m['run']}](https://github.com/{REPO}/actions/runs/{m['run']}) "
                     f"{m['branch']} | `{m['test'][2:]}` | {', '.join(c.rpartition('::')[2] for c in m['checks'])[:160].replace('|', '/')} | "
                     f"{'also' if m['careful'] else 'no'} | {why or '**unexplained**'} |")
    r = list(newest.values())
    all_, own, careful = (sum(x[k] for x in r) for k in ("hours", "own", "careful"))
    o = [f"## Tests on trial: the last {days} days", "",
         f"- {len(r)} full runs, {all_:.0f} processor-hours of tests",
         f"- the skipping would have saved **{own:.0f} h ({pct(own, all_)})**; the more careful way {careful:.0f} h ({pct(careful, all_)})",
         f"- red results: {sum(x['red'] for x in r)}; kept as green by the skipping: {len(lines)}, of them **{open_} unexplained**", ""]
    if lines:
        o += ["| When (UTC) | Run | Test | Red | Careful way too | Cause |", "| --- | --- | --- | --- | --- | --- |", *lines, "",
              "A cause found by looking goes into `tools/test_reach_causes.json`. No unexplained line for two weeks is the "
              "condition for switching the skipping on (task 0877d)."]
    return "\n".join(o) + "\n"


def cmd_week(days: float) -> int:
    """Reads the line REACH_RUN in the log of every "Test reach" run of the last days."""
    from datetime import datetime, timedelta, timezone
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids, page = [], 1
    while True:
        b = api(f"repos/{REPO}/actions/artifacts?name={RECORDS}&per_page=100&page={page}")["artifacts"]
        ids += [a["workflow_run"]["id"] for a in b if a["created_at"] >= since]
        if len(b) < 100 or b[-1]["created_at"] < since:
            break
        page += 1

    def line(i):
        try:
            for j in api(f"repos/{REPO}/actions/runs/{i}/jobs")["jobs"]:
                if j["conclusion"] not in ("skipped", None):
                    m = re.search(r"REACH_RUN (\{.*\})", api(f"repos/{REPO}/actions/jobs/{j['id']}/logs", raw=True).decode("utf-8", "replace"))
                    if m:
                        return json.loads(m[1])
        except (RuntimeError, ValueError) as e:
            print(f"run {i}: {e}", file=sys.stderr)
        return None
    with ThreadPoolExecutor(12) as ex:
        runs = [r for r in ex.map(line, sorted(set(ids))) if r]
    with open(CAUSES, encoding="utf-8") as fh:
        known = json.load(fh)["causes"]
    summary(week_text(runs, int(days), known, speed_checks()))
    return 0


# ---------------------------------------------------------------------------------------------- on a chat machine

def cmd_local(store: str, files: list[str], ask: bool, start_file: str, n: int, root: str = ROOT) -> int:
    """Run the tests whose result can have changed since they last ran green here; the others keep it."""
    os.makedirs(store, exist_ok=True)
    now = state_of(root)
    old = [r for p in sorted(glob.glob(os.path.join(store, "*.zip")), key=os.path.getmtime, reverse=True) if (r := Records.read(p))]
    files = [os.path.relpath(os.path.abspath(f), root) for f in files]
    plan = decide(now, old, {"T:" + f: 0.0 for f in files})
    todo = []
    for t, d in plan.items():
        kept = "kept, the more careful way too" if d["careful"] else "kept"
        print(f"{kept if d['own'] else 'runs'}: {t[2:]}" + (f" – {d['why']}" if d["why"] else ""), flush=True)
        if not d["own"]:
            todo.append(t[2:])
    if ask or not todo:
        return 0
    out = tempfile.mkdtemp(prefix="fr_reach_local_")
    code = each(todo, ["-q", "-rfE", "--disable-warnings"], n, out=out, job="local", root=root)
    parts = []
    for p in glob.glob(os.path.join(out, "*.xz")):
        with lzma.open(p, "rt", encoding="utf-8") as fh:
            parts.append(json.load(fh))
    shutil.rmtree(out, ignore_errors=True)
    start = []
    if start_file:
        with open(start_file, encoding="utf-8") as fh:
            start = [tuple(x) for x in json.load(fh)]
    read_all(now, n)
    make_records(merge_parts(parts)[0], now, {"run": "local", "at": str(time.time())}, start=start, n=n).write(
        os.path.join(store, f"{time.time():.0f}.zip"))
    return code


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = []
    if "--" in argv:
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("each", help="run test files, each in a process of its own (after --: pytest's options)")
    p.add_argument("-n", type=int, default=4)
    p.add_argument("--junit", default="")
    p.add_argument("--out", default="", help="also record what each test uses, into this folder")
    p.add_argument("--job", default="local")
    p.add_argument("files", nargs="+")
    p = sub.add_parser("plan", help="in a full run: what the records of earlier runs would keep")
    p.add_argument("--out", required=True)
    p = sub.add_parser("collect", help="after a full run: its records, and what the skipping would have missed")
    p.add_argument("--run", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("week", help="the list of red results the skipping would have kept as green")
    p.add_argument("--days", type=float, default=7)
    p = sub.add_parser("local", help="on a chat machine: run only the tests whose result can have changed")
    p.add_argument("--store", required=True)
    p.add_argument("--ask", action="store_true", help="only say it")
    p.add_argument("--start", default="", help="the start code of a full run (JSON); without it every start function counts")
    p.add_argument("-n", type=int, default=4)
    p.add_argument("files", nargs="+")
    sub.add_parser("start", help="the load check")
    a = ap.parse_args(argv)
    if a.do == "each":
        return each(a.files, rest, a.n, a.junit, a.out, a.job)
    if a.do == "plan":
        return cmd_plan(a.out)
    if a.do == "collect":
        return cmd_collect(a.run, a.out)
    if a.do == "week":
        return cmd_week(a.days)
    if a.do == "local":
        return cmd_local(a.store, a.files, a.ask, a.start, a.n)
    bad, handlers, _data = start_check()
    print("\n".join(bad) if bad else f"the load check is green ({len(handlers)} functions Blender calls)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
