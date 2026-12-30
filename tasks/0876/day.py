"""Task 0876a: the day on a rented machine, one step per hour of the plan. Runs on the rented machine by itself
(``rent.sh start`` puts it there); every step can also be started alone and again.

    python3 tasks/0876/day.py all                 # every step that has no result yet, in order; then the machine goes off
    python3 tasks/0876/day.py setup | c64 | c32 | c96 | disk | skip | speed   [--again]
    python3 tasks/0876/day.py summary             # writes RESULT.txt again
    python3 tasks/0876/day.py all --small         # the whole day in small, on a web machine (~10 min, nothing goes off)

Every step has a time limit, stops itself, writes ``~/day/<step>.json`` and brings ``~/day/RESULT.txt`` up to date. A step
that was cut off keeps what it measured and says so. A smaller machine is imitated by switching cores OFF in Linux
(``/sys/devices/system/cpu/cpuN/online``): the programs then really see 64 or 128 threads, which pinning would not do.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HOME = os.path.expanduser("~")
DAY = os.environ.get("FR_DAY", os.path.join(HOME, "day"))
VPY = os.path.join(os.environ.get("FR_VENV", os.path.join(HOME, "venv")), "bin", "python")
PROTO = "claude/keen-pascal-cnlr1p"                  # 0788's prototype (tools/testsel), never merged
PROTO_AT = "355d1884b26f81fda5e66f2d8e8c7575daf13ce5"
CPU = "/sys/devices/system/cpu"
LONG_S = 300                                         # test files longer than this stay out of the "skip" step (0877a cuts them)

# step: (minutes it may take, what it answers)
STEPS = {
    "setup": (40, "does everything run?"),
    "c64": (75, "a full run on 64 cores (2 x 32), test folders in memory"),
    "c32": (105, "a full run on 32 cores (one processor), test folders in memory"),
    "c96": (45, "a full run on all cores; the speed checks beside it"),
    "disk": (60, "the 64 cores again, test folders on the disk"),
    "skip": (90, "only what can have changed: 20 real changes one by one, then 10 at once"),
    "speed": (35, "the speed checks alone"),
}
SMALL = {"setup": 5, "c64": 5, "c32": 5, "c96": 5, "disk": 5, "skip": 15, "speed": 3}
A = argparse.Namespace(small=False, again=False)


def say(*a):
    print(dt.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def path(name):
    return os.path.join(DAY, name)


def load(name):
    try:
        with open(path(name + ".json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def save(name, data):
    os.makedirs(DAY, exist_ok=True)
    with open(path(name + ".part"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(path(name + ".part"), path(name + ".json"))


# ------------------------------------------------------------------------------------------ cores on and off

def _num(p):
    with open(p, encoding="ascii") as fh:
        return int(fh.read())


def cpus_there():
    return sorted(int(re.search(r"cpu(\d+)$", p)[1]) for p in glob.glob(CPU + "/cpu[0-9]*"))


def switch(n, on):
    p = f"{CPU}/cpu{n}/online"
    if os.path.exists(p) and _num(p) != int(on):     # cpu0 has no switch on most machines
        subprocess.run(["sudo", "-n", "tee", p], input=str(int(on)), text=True, stdout=subprocess.DEVNULL, check=True)


def all_on():
    for n in cpus_there():
        switch(n, True)


def layout():
    """[(processor, cache group, core, thread number)] of every thread (all cores must be on)."""
    out = []
    for n in cpus_there():
        t = f"{CPU}/cpu{n}/topology/"
        try:
            l3 = _num(f"{CPU}/cpu{n}/cache/index3/id")
        except (OSError, ValueError):
            l3 = 0
        out.append((_num(t + "physical_package_id"), l3, _num(t + "core_id"), n))
    return sorted(out)


def choose(lay, sockets, cores):
    """The thread numbers of ``cores`` cores on each of ``sockets`` processors: whole cache groups first (4 groups of 8 =
    the 128 MB of an EPYC 7513); the processor that holds thread 0 comes first, thread 0 is always in."""
    first = next(s for s, _g, _c, n in lay if n == 0)
    socks = sorted({s for s, *_ in lay}, key=lambda s: (s != first, s))[:sockets]
    keep = set()
    for s in socks:
        mine = [x for x in lay if x[0] == s]
        g0 = next((g for _s, g, _c, n in mine if n == 0), None)
        order = []
        for _s, g, c, _n in sorted(mine, key=lambda x: (x[1] != g0, x[1], x[2])):
            if (g, c) not in order:
                order.append((g, c))
        if len(order) < cores:
            raise SystemExit(f"this machine has {len(order)} cores on processor {s}, {cores} asked")
        keep |= {n for _s, g, c, n in mine if (g, c) in order[:cores]}
    return keep


def only(sockets, cores):
    """Leaves ``sockets`` x ``cores`` cores on (0 = all). Returns (cores, threads) that are on now."""
    all_on()
    lay = layout()
    if cores:
        keep = choose(lay, sockets, cores)
        for *_x, n in lay:
            if n not in keep:
                switch(n, False)
        lay = [x for x in lay if x[3] in keep]
    got = len({x[:3] for x in lay}), os.cpu_count()
    if got[1] != len(lay):
        raise SystemExit(f"{len(lay)} threads should be on, Linux says {got[1]}")
    say(f"cores on: {got[0]}, threads: {got[1]}")
    return got


# ------------------------------------------------------------------------------------------ programs with a limit

def run(cmd, log, limit_s, env=None, cwd=ROOT, soft_s=90):
    """Runs ``cmd`` into the file ``log``; at the limit it gets a polite end (Ctrl+C's sort), then a hard one.
    (exit code, seconds, cut off?)"""
    t0, cut = time.time(), False
    with open(log, "ab") as fh:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            p.wait(limit_s)
        except subprocess.TimeoutExpired:
            cut = True
            p.send_signal(signal.SIGTERM)
            try:
                p.wait(soft_s)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.killpg(p.pid, signal.SIGKILL)          # what it left running
        except (ProcessLookupError, PermissionError):
            pass
        p.wait()
    return p.returncode, time.time() - t0, cut


def limit(step):
    if os.environ.get("FR_LIMIT"):                    # minutes, by hand
        return float(os.environ["FR_LIMIT"]) * 60
    return (SMALL if A.small else {k: v[0] for k, v in STEPS.items()})[step] * 60


# ------------------------------------------------------------------------------------------ the full runs

def digest(d):
    """What the summary needs from a result.json of tools/local_run.py."""
    ps = [d["pieces"][i] for i in d["plan"]["picked"] if i in d["pieces"]]
    s = d["sessions"]
    wall = sum(x.get("wall_s", 0) for x in s)
    return {"cpu": d["machine"]["cpu"], "yardstick": d["machine"].get("yardstick"), "at_once": d["options"]["max_parallel"],
            "minutes": round(wall / 60, 1), "pieces": len(d["plan"]["picked"]), "done": len(ps),
            "planned_min": round(sum(x["planned"] for x in d["plan"]["pieces"] if x["id"] in d["plan"]["picked"])),
            "passed": sum(x["status"] == "passed" for x in ps),
            "bad": {x["id"]: x["status"] for x in ps if x["status"] != "passed"},
            "cpu_hours": round(sum(x.get("cpu_s", 0) for x in ps) / 3600, 2),
            "busy": round(sum(x.get("machine_cpu", 0) * x.get("wall_s", 0) for x in s) / max(1, wall), 2),
            "peak_mem_gb": max((x.get("peak_mem_gb", 0) for x in s), default=0),
            "peak_folders_gb": max((x.get("peak_disk_gb", 0) for x in s), default=0),
            "written_gb": round(sum(x.get("written_mb", 0) for x in ps) / 1024, 1),
            "longest": sorted(([round(x.get("wall_s", 0) / 60, 1), x["id"]] for x in ps), reverse=True)[:5],
            "finished": bool(d.get("finished"))}


def full(step, sockets, cores, where, beside=None, extra=()):
    """One full run of the test pieces on so many cores with the test folders in ``where``."""
    out = os.path.join(where, "fr-" + step)
    old = sorted(glob.glob(os.path.join(out, "*", "result.json")), key=os.path.getmtime)
    n_cores, threads = only(sockets, cores)
    at_once = max(1, threads // 4)
    cmd = ["python3", "tools/local_run.py", "--out-root", out, "--max-parallel", str(at_once), "--min-free-gb",
           "2" if A.small else "8", *extra]
    if old and not A.again:                           # cut off by a restart or a limit: go on
        cmd += ["--resume", old[-1]]
    else:
        shutil.rmtree(out, ignore_errors=True)
        if A.small:
            cmd += ["--only", small_pieces()]
    os.makedirs(out, exist_ok=True)
    th = threading.Thread(target=beside, daemon=True) if beside else None
    if th:
        th.start()
    try:
        code, secs, cut = run(cmd, path(step + ".log"), limit(step))
    finally:
        STOP.set()
        if th:
            th.join(120)
        all_on()
    got = sorted(glob.glob(os.path.join(out, "*", "result.json")), key=os.path.getmtime)
    if not got:
        return {"error": f"no result (exit {code}), see {step}.log"}
    with open(got[-1], encoding="utf-8") as fh:
        d = json.load(fh)
    shutil.copy(got[-1], path(step + "-pieces.json"))
    r = dict(digest(d), cores=n_cores, threads=threads, where="disk" if where == HOME else "memory", cut=cut,
             commit=d["commit"][:9])
    logs = os.path.join(DAY, "failed-" + step)        # the logs of what failed: the rest goes with the folders
    for i in list(r["bad"])[:40]:
        src = os.path.join(os.path.dirname(got[-1]), "pieces", i, "log.txt")
        if os.path.isfile(src):
            os.makedirs(logs, exist_ok=True)
            with open(src, "rb") as a, open(os.path.join(logs, i + ".txt"), "wb") as b:
                a.seek(max(0, os.path.getsize(src) - 60000))
                b.write(a.read())
    if r["finished"]:                                 # cut off: the folders stay, started again it goes on
        shutil.rmtree(out, ignore_errors=True)
        subprocess.run(["git", "worktree", "prune"], cwd=ROOT)
    return r


def small_pieces():
    """The shortest test-suite piece and the shortest real-app piece."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    r = subprocess.run([VPY, "-c", "import sys; sys.path.insert(0, 'tools'); import local_run as R, ci_layout as L; "
                        "p = R.pieces_of(L.plan()); print(','.join(min((x['planned'], x['id']) for x in p if x['kind'] == k)[1] "
                        "for k in ('pytest', 'real')))"], cwd=ROOT, capture_output=True, text=True, check=True)
    return r.stdout.split()[-1]


# ------------------------------------------------------------------------------------------ the speed checks

STOP = threading.Event()


def speed_list():
    """[(test file, [checks])] of tasks/0788/SPEED-CHECKS.md, in its order: the ones that were red most often first."""
    out = {}
    with open(os.path.join(ROOT, "tasks", "0788", "SPEED-CHECKS.md"), encoding="utf-8") as fh:
        for f, t in re.findall(r"^\| `(test_\w+\.py)` \| `(test_\w+)` \|", fh.read(), re.M):
            out.setdefault(f, []).append(t)
    return list(out.items())


def speeds(name, limit_s):
    """Every speed check, one after another, into {check: passed | failed | gone}; stops at the limit or at STOP."""
    todo, got, t0 = speed_list(), {}, time.time()
    if A.small:
        todo = todo[:3]
    env = dict(os.environ, FRESING_SELFTEST_NO_GPU="1", PYTHONUTF8="1")
    for f, tests in todo:
        left = limit_s - (time.time() - t0)
        if left < 5 or STOP.is_set():
            break
        x = path(name + "-junit.xml")
        if os.path.exists(x):
            os.remove(x)
        if not os.path.isfile(os.path.join(ROOT, "tests", f)):
            got.update({f"{f}::{t}": "gone" for t in tests})
            continue
        run([VPY, "-m", "pytest", "tests/" + f, "-q", "-k", " or ".join(tests), "-p", "no:cacheprovider", "--disable-warnings",
             "--junitxml=" + x], path(name + ".log"), min(left, 300), env, soft_s=5)
        text = open(x, encoding="utf-8").read() if os.path.exists(x) else ""
        for t in tests:
            m = re.findall(r'<testcase [^>]*name="' + t + r'(?:\[[^"]*)?"[^>]*?(/?)>(.*?)(?=<testcase|</testsuite)', text, re.S)
            got[f"{f}::{t}"] = ("not finished" if not text else "gone" if not m else
                                "failed" if any("<failure" in b or "<error" in b for _a, b in m) else
                                "skipped" if all("<skipped" in b for _a, b in m) else "passed")
    r = {"checks": got, "files": len(todo), "minutes": round((time.time() - t0) / 60, 1),
         "complete": len({k.split("::")[0] for k in got}) == len(todo)}
    save(name, r)
    return r


# ------------------------------------------------------------------------------------------ only what can have changed

def git(*a, cwd=ROOT):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def changes(n):
    """n + 1 states of main, oldest first: each one is the state before it + one finished task, as the merge train made it."""
    log = git("log", "HEAD", "--topo-order", "--reverse", "--format=%H %s")
    rows = re.findall(r"^(\w+) Train: (?:main into )?task (\w+) ", log, re.M)
    if len(rows) < n + 1:
        raise SystemExit(f"only {len(rows)} finished tasks in this history, {n + 1} needed (git fetch --deepen 1000)")
    return rows[-(n + 1):]


def skip_files(state):
    """The test files of the measure: all but the ones over LONG_S, which would each take as long as everything else."""
    with open(os.path.join(ROOT, "tools", "ci_times.json"), encoding="utf-8") as fh:
        secs = json.load(fh)["pytest_files"]
    there = [os.path.relpath(p, state) for p in sorted(glob.glob(os.path.join(state, "tests", "test_*.py")))]
    if A.small:
        want = ("test_axis_radii.py", "test_joint_ways.py", "test_free_way.py", "test_soil.py", "test_workshop_sets.py", "test_shared_lists.py")
        return [f for f in there if os.path.basename(f) in want], []
    return [f for f in there if secs.get(f, 0) <= LONG_S], [f for f in there if secs.get(f, 0) > LONG_S]


def state_at(folder, commit):
    """A clean copy of the repository at ``commit`` with the prototype laid over it."""
    if not os.path.isdir(folder):
        git("worktree", "add", "--force", "--detach", folder, commit)
    else:
        git("checkout", "--quiet", "--force", "--detach", commit, cwd=folder)
        git("clean", "-ffdxq", cwd=folder)
    tar = subprocess.run(["git", "archive", PROTO_AT, "tools/testsel"], cwd=ROOT, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", folder], input=tar, check=True)
    # its check "every name used in a file is made there" stops everything on two files of today's main: left out here
    p = os.path.join(folder, "tools", "testsel", "start_check.py")
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    if s.count("    if not star and ") != 1:
        raise SystemExit("the prototype's start_check.py is not the one this was written for")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s.replace("    if not star and ", "    if False and "))


def handlers(folder, to=None, back=None):
    """The list of what Blender calls in the app, as the prototype keeps it: written anew for this state, kept in the file
    ``to``, or put back from ``back`` (the state before a change: a changed list makes every test run)."""
    p = os.path.join(folder, "tools", "testsel", "handlers.txt")
    if back:
        shutil.copy(back, p)
        return
    r = subprocess.run([VPY, "tools/testsel/start_check.py", "--write"], cwd=folder, capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise SystemExit("the app does not start at this state: " + r.stdout[-300:])
    shutil.copy(p, to)


def pick_run(folder, store, n, files, log, limit_s, all_=False):
    at = os.path.getsize(log) if os.path.exists(log) else 0
    code, secs, cut = run([VPY, "tools/testsel/run.py", "--store", store, "-n", str(n), *(["--all"] if all_ else []), *files],
                          log, limit_s, cwd=folder, soft_s=5)
    with open(log, "rb") as fh:
        fh.seek(at)
        text = fh.read().decode("utf-8", "replace")
    m = re.search(r'^\{"kept".*\}$', text, re.M)
    r = json.loads(m[0]) if m else {}
    reds = re.findall(r"^RED (\S+) ([\d.]+) s", text, re.M)
    cpu = sum(float(x) for x in re.findall(r" s, ([\d.]+) s processor$", text, re.M))
    return {"minutes": round(secs / 60, 2), "kept": r.get("kept"), "ran": r.get("ran"), "red": r.get("red", [x[0] for x in reds]),
            "all_ran": "HANDLERS DIFFER" in text,
            "cpu_min": round(cpu / 60, 1), "cut": cut, "exit": code}


def step_skip():
    cores, threads = only(2, 1 if A.small else 32) if len({x[0] for x in layout()}) > 1 else only(1, 0)
    end = time.time() + limit("skip")
    try:
        if subprocess.run(["git", "cat-file", "-e", PROTO_AT], cwd=ROOT, capture_output=True).returncode:
            git("fetch", "--quiet", "--depth=1", "origin", PROTO)
        rows = changes(2 if A.small else 20)
        base = os.path.join(memory(), "fr-skip")
        shutil.rmtree(base, ignore_errors=True)
        subprocess.run(["git", "worktree", "prune"], cwd=ROOT)
        os.makedirs(base)
        log, store, one = path("skip.log"), os.path.join(base, "store"), os.path.join(base, "one")
        n = max(1, threads * 3 // 4)
        state_at(one, rows[0][0])
        files, left_out = skip_files(one)
        handlers(one, to=os.path.join(base, "h1"))
        r = {"cores": cores, "threads": threads, "workers": n, "files": len(files), "left_out": left_out, "one": [], "ten": [],
             "first": pick_run(one, store, n, files, log, end - time.time(), all_=True)}
        say("first time, everything:", r["first"])
        save("skip", dict(r, partial=True))
        ten_s = 60 if A.small else 25 * 60            # kept free for the ten at once
        for i, (commit, task) in enumerate(rows[1:], 1):
            if r["first"]["cut"] or end - time.time() < ten_s + 60:
                break
            shutil.copytree(store, f"{store}-{i}")    # what was known before this change: the ten at once start from it
            state_at(one, commit)
            handlers(one, back=os.path.join(base, f"h{i}"))
            files, _long = skip_files(one)
            x = dict(task=task, **pick_run(one, store, n, files, log, end - time.time() - ten_s))
            r["one"].append(x)
            if x["all_ran"]:
                handlers(one, to=os.path.join(base, f"h{i + 1}"))
            else:
                shutil.copy(os.path.join(base, f"h{i}"), os.path.join(base, f"h{i + 1}"))
            say(f"change {i} (task {task}):", x)
            save("skip", dict(r, partial=True))
        some = list(range(1, len(r["one"]) + 1))[-(2 if A.small else 10):]
        if len(some) > 1:
            for i in some:
                state_at(os.path.join(base, f"t{i}"), rows[i][0])
                handlers(os.path.join(base, f"t{i}"), back=os.path.join(base, f"h{i}"))
            t0, got = time.time(), {}

            def go(i):
                d = os.path.join(base, f"t{i}")
                got[i] = dict(task=rows[i][1], **pick_run(d, f"{store}-{i}", max(1, n // len(some)), skip_files(d)[0],
                                                          path(f"skip-ten-{i}.log"), max(30, end - time.time())))
            ts = [threading.Thread(target=go, args=(i,)) for i in some]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            r["ten"] = [got[i] for i in some]
            r["ten_minutes"] = round((time.time() - t0) / 60, 1)
        save("skip", r)
        shutil.rmtree(base, ignore_errors=True)
        return r
    finally:
        all_on()
        subprocess.run(["git", "worktree", "prune"], cwd=ROOT)
        for p in glob.glob(os.path.join(os.path.dirname(os.path.dirname(VPY)), "lib", "python3*", "site-packages", "fr_deps.pth*")):
            os.remove(p)                              # the recorder's start line: other steps run without it


# ------------------------------------------------------------------------------------------ the steps

def memory():
    return "/dev/shm"


def step_setup():
    log = path("setup.log")
    t0 = time.time()
    code, _s, cut = run(["python3", "tools/local_run.py", "--setup"], log, limit("setup"))
    r = {"setup_ok": code == 0, "setup_minutes": round((time.time() - t0) / 60, 1), "cut": cut}
    if code:
        with open(log, encoding="utf-8", errors="replace") as fh:
            bad = [x.strip() for x in fh if re.search(r"\[FAIL\]|FAILED", x)]
        if bad and all("xdotool" in x for x in bad) and shutil.which("xdotool"):
            r["setup_ok"] = True                      # the check itself was wrong: xdotool wants a screen for "version"
        else:
            r["error"] = " | ".join(bad)[:300] or f"exit {code}"
            return r
    left = max(60, limit("setup") - (time.time() - t0))
    out = os.path.join(memory(), "fr-sample")
    shutil.rmtree(out, ignore_errors=True)
    run(["python3", "tools/local_run.py", *(["--only", small_pieces()] if A.small else ["--sample"]), "--out-root", out], log, left)
    got = glob.glob(os.path.join(out, "*", "result.json"))
    if got:
        with open(got[0], encoding="utf-8") as fh:
            r["sample"] = digest(json.load(fh))
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run(["git", "worktree", "prune"], cwd=ROOT)
    r["sockets"] = len({x[0] for x in layout()})
    r["cores"] = len({x[:3] for x in layout()})
    return r


def per_socket():
    lay = layout()
    socks = {x[0] for x in lay}
    return len(socks), min(len({x[1:3] for x in lay if x[0] == s}) for s in socks)


def two_by_32():
    """(processors, cores each) that make 64 cores here; the web machine's small day: half of its cores."""
    socks, each = per_socket()
    if A.small:
        return 1, max(1, each // 2)
    return (2, 32) if socks > 1 and each >= 32 else (1, min(64, each))


def step_c96():
    STOP.clear()

    def beside():
        time.sleep(5 if A.small else 120)
        speeds("speed-beside", limit("c96"))
    return full("c96", 0, 0, memory(), beside)


DO = {"setup": step_setup,
      "c64": lambda: full("c64", *two_by_32(), memory()),
      "c32": lambda: full("c32", 1, 1 if A.small else min(32, per_socket()[1]), memory()),
      "c96": step_c96,
      "disk": lambda: full("disk", *two_by_32(), HOME),
      "skip": step_skip,
      "speed": lambda: (STOP.clear(), speeds("speed", limit("speed")))[1]}


# ------------------------------------------------------------------------------------------ the summary

def verdict(v, good, bad, unit="min"):
    """The words behind a number: at most ``good`` = as expected, above ``bad`` = the purchase changes."""
    return (f"as expected (up to {good} {unit})" if v <= good else
            f"ABOVE THE LIMIT of {bad} {unit}: see WHAT-IT-MEANS.md before buying" if v > bad else
            f"slower than expected, below the limit of {bad} {unit}")


def summary():
    r = {k: load(k) for k in STEPS}
    w = ["RESULT of the rented day (task 0876a) - " + dt.datetime.now().strftime("%d %b %Y %H:%M") + (" - SMALL TRY" if A.small else "")]
    s = r["setup"]
    if s:
        w.append(f"set-up: {'ok' if s['setup_ok'] else 'FAILED ' + s.get('error', '')}, {s['setup_minutes']} min; "
                 f"{s.get('sockets')} processors, {s.get('cores')} cores")
        if s.get("sample"):
            w.append(f"  sample: {s['sample']['passed']} of {s['sample']['pieces']} pieces passed; speed per thread "
                     f"{s['sample']['yardstick']} x the web machine; {s['sample']['cpu']['model']}")
    goal = {"c64": (40, 55), "c32": (80, 110), "c96": (30, 45), "disk": (45, 65)}
    for k, (good, bad) in goal.items():
        d = r[k]
        if not d:
            w.append(f"{k}: not run")
            continue
        if d.get("error"):
            w.append(f"{k}: FAILED - {d['error']}")
            continue
        w.append(f"{k}: {d['minutes']} min on {d['cores']} cores, {d['at_once']} pieces at once, folders in {d['where']}"
                 + ("" if A.small else f" - {verdict(d['minutes'], good, bad) if d['finished'] else 'CUT OFF'}"))
        w.append(f"  {d['done']} of {d['pieces']} pieces done ({d['planned_min']} planned minutes), {d['passed']} passed; {d['cpu_hours']} "
                 f"processor-hours, {d['busy']:.0%} busy; memory {d['peak_mem_gb']} GB at most (folders {d['peak_folders_gb']} GB); "
                 f"{d['written_gb']} GB written")
        w.append("  longest: " + ", ".join(f"{i} {m}" for m, i in d["longest"]) + "; not passed: "
                 + (", ".join(f"{i} {v}" for i, v in d["bad"].items()) or "none"))
    d = r["skip"]
    if d:
        f = d["first"]
        w.append(f"skip: {d['files']} test files on {d['cores']} cores, {d['workers']} at once, {len(d['left_out'])} long ones left out"
                 + (" - NOT FINISHED" if d.get("partial") else ""))
        w.append(f"  first time, everything: {f['minutes']} min, {f['cpu_min']} processor-min, red: {len(f['red'])}")
        for name in ("one", "ten"):
            xs = [x for x in d[name] if not x["cut"]]
            if xs:
                m = sorted(x["minutes"] for x in xs)
                share = sum(x["cpu_min"] for x in xs) / len(xs) / max(0.1, f["cpu_min"])
                w.append(f"  {len(xs)} changes {'one after another' if name == 'one' else 'at once'}: half within {m[len(m) // 2]} min, longest "
                         f"{m[-1]} min; {share:.0%} of the work left on average")
                w.append("    " + ", ".join(f"{x['task']} {x['minutes']}m{' (all)' if x['all_ran'] else ''} {x['ran']}/{(x['ran'] or 0) + (x['kept'] or 0)}" for x in xs))
    a, b = r["speed"], load("speed-beside")
    for name, d in (("alone", a), ("beside a full run", b)):
        if d:
            c = d["checks"]
            bad = [k for k, v in c.items() if v in ("failed", "not finished")]
            w.append(f"speed checks {name}: {sum(v == 'passed' for v in c.values())} passed, {len(bad)} failed, "
                     f"{sum(v in ('gone', 'skipped') for v in c.values())} gone or skipped, {d['minutes']} min"
                     + ("" if d["complete"] else " - not all of them"))
            if bad:
                w.append("  " + ", ".join(bad))
    for k, d in r.items():
        if d and d.get("crash"):
            w.append(f"{k}: STOPPED - {d['crash']}")
    text = "\n".join(w) + "\n"
    os.makedirs(DAY, exist_ok=True)
    with open(path("RESULT.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    with tarfile.open(path("day-result.tgz.part"), "w:gz") as t:
        for p in sorted(glob.glob(path("*.json")) + glob.glob(path("*.txt")) + glob.glob(path("*.log")) + glob.glob(path("failed-*"))):
            t.add(p, "day/" + os.path.basename(p))
    os.replace(path("day-result.tgz.part"), path("day-result.tgz"))
    return text


def one(step):
    if load(step) and not load(step).get("crash") and not load(step).get("partial") and not A.again:
        say(f"{step}: has its result already")
        return
    say(f"== {step}: {STEPS[step][1]} (at most {limit(step) // 60} min)")
    t0 = time.time()
    try:
        r = DO[step]() or {}
    except (Exception, SystemExit) as e:  # noqa: BLE001 - the next step runs anyway
        r = {"crash": f"{type(e).__name__}: {e}"[:300]}
        old = load(step)
        if old and old.get("partial"):
            r = dict(old, **r)
        say(f"{step}: {r['crash']}")
    if step == "setup" and "error" in r:
        r["crash"] = r["error"]
    r["step_minutes"] = round((time.time() - t0) / 60, 1)
    save(step, r)
    summary()
    say(f"== {step}: done in {r['step_minutes']} min")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["all", "summary", *STEPS])
    ap.add_argument("--small", action="store_true")
    ap.add_argument("--again", action="store_true")
    ap.parse_args(argv, A)
    os.makedirs(DAY, exist_ok=True)
    if A.step == "summary":
        print(summary())
        return 0
    if A.step != "all":
        one(A.step)
        return 0
    for s in STEPS:
        one(s)
        if s == "setup" and load(s).get("crash"):
            say("the set-up failed: nothing else can run")
            break
    print(summary())
    if not A.small:                                   # finished early: the machine goes off 15 min from now (the disk stays)
        open(path("DONE"), "w").close()               # rent.sh fetch / delete look for it
        subprocess.run(["sudo", "-n", "shutdown", "-h", "+15", "the rented day is done"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
