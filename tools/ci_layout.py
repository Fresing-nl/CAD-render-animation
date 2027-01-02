"""The plan of a test run on GitHub: every test cut into short jobs that all run at once (task 0583a; study 0583).

    python tools/ci_layout.py                 # the full run's jobs, longest first, with their planned minutes
    python tools/ci_layout.py --target 6      # the same with another target (what 0583d will do)
    python tools/ci_layout.py --table         # several targets side by side: jobs, wall time, runner minutes
    python tools/ci_layout.py --fits          # room for how many more jobs (exit 3 = too many, task 1004)
    python tools/ci_layout.py --json          # the matrices as the precheck hands them to tests.yml

Since GitHub Enterprise (10 Dec 2026, 500 jobs at once) the run lasts as long as its longest job, not as long as the
queue: every kind of work is cut into pieces of about ``TARGET_MIN`` minutes and packed into jobs (longest first into
the lightest job, ties by name, so the plan is the same on every machine):

- **pytest** (``Linux - test suite <n>``): the test files by their recorded seconds (``tools/ci_times.json``), run with
  pytest-xdist (``-n 4 --dist loadfile``: a file's tests stay in one worker) – a job does ~``XDIST_SPEEDUP`` minutes of
  work per minute; a file longer than the target is cut by test (``tools/ci_shard.py``: its slow tests – recorded in
  ``pytest_big`` – each in a piece of its own first). Files too long for four at a time run two at a
  time, filled up with short ones (``DUO_WORKERS``, task 1004). Files that fail under xdist run plain: ``XDIST_PLAIN``. The
  packaged self-test is one more item (it runs after the job's pytest).
- **the demo** (``Linux - test suite demo 1``): one job as before (makes the demo, then its files).
- **real app** (``Linux - real app r<n>``): every test of ``ci_real_app.TESTS`` by its recorded seconds; the PC check
  (Full), its Heavy part and the test tour are cut by LINE into pieces (``PCC``): each piece installs the app once, runs
  only its lines plus the lines they need (``requires=``; the tour's ``tour.build``) and builds only the tour sets of its
  stops (``FRESING_TOUR_SETS``). A tour set's stops stay together where they fit (they share its project).
- **Windows** (``Windows - install <part>``): ``u`` the in-app update, ``i`` install + repairs + uninstall,
  ``j`` install + icons + toolbox + render server + self-test, ``p1 …`` install + a piece of the PC check Full (every Full line but ``WINDOWS_SKIPS``),
  ``b1 …`` install + a piece of Heavy. They prepare while the build runs and test the one zip that is released.

``cover_problems(plan)`` – run by the precheck on the full plan – says when the pieces together do not name every test
file, real-app test, PC-check Full / Heavy line and tour stop exactly once (a test can never silently stop running).

Lane and catch-up runs (``ci_groups.lane_plan``) are pieces of the same planner: ``plan(pick=…)`` with only their files,
tests and lines.

Times: ``tools/ci_layout_times.json`` (real-app tests, PC-check lines on Linux and Windows, single slow pytest tests;
the slowest of the last 3 recorded runs) and ``tools/ci_times.json`` (pytest files). For pytest the planner takes the
middle of the 3 (``usual``, task 1004). Both are written by ``python3 tools/ci_status.py --run <green full run> --record``.
"""

from __future__ import annotations

import argparse
import ast
import functools
import json
import math
import os
import re
import sys
from statistics import median

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ci_groups  # noqa: E402
import ci_timed  # noqa: E402

LAYOUT_TIMES = os.path.join(ROOT, "tools", "ci_layout_times.json")
CHECKS = os.path.join(ROOT, "fresing_render", "pccheck", "checks.py")
HEAVY = os.path.join(ROOT, "fresing_render", "pccheck", "heavy.py")
TOUR = os.path.join(ROOT, "fresing_render", "blender", "tour.py")

# Minutes of work per job. Task 0583a: 12 (~50 jobs, a full run ~16 min). Task 0583d: 5 (~120 jobs, ~8 min) – the long
# single tests cut (0583c pytest; 0583d the real-app tests' queued videos in small frames, the surroundings test in two,
# the Learning hub's PC-check line in four). 6 gave ~95 jobs; the owner asked for at least ~125.
# Task 0848 (23 Dec 2026): 6.5 – at 5 a full run had grown to ~190 jobs, more than three runs at once can hold
# (ci_precheck.layout_too_big); ~163 now, and the longest single piece, which sets the run's length, is the same.
# Task 0908a (26 Dec 2026): 7 – `main` had grown to 179 jobs at 6.5, one over that rule; 163 now, the same planned length.
# Task 0915 (26 Dec 2026): 8 – the finished vehicle tasks together bring ~55 test files (195 jobs at 7); ~162 now, the same planned length.
# Task 0870d (29 Dec 2026): 8.8 – `main` 0.2.713 and this task with every recorded time make 181 jobs at 8.4, over the rule; 170 now, planned length 9.9 min.
# Task 1022 (30 Dec 2026): 8.0, now the whole job with its set-up (it was 9.2 – 9.9 with it, and 4 to 15 pieces a run took over
# 13 minutes): times without the machine's speed, two files at a time for all that is long, and no whole machine for a file
# that only waits by the clock.
# Task 1022 (31 Dec 2026): 8.0 is what it aims at. Every number above was raised by hand once new tests had made a run too
# wide (178 jobs, ci_precheck.layout_too_big), and each time it had turned finished work red first. `fitting` does it now: the
# next fifth of a minute at which the run fits. Task 1038a: the search grows with the work, as do the timeouts.
TARGET_MIN = 8.0
GROWTH = 1.20
PCC_TARGET_MIN = 7.6               # pieces of the PC check and the tour in the real app (7.0 while a piece was red after 10 min)
# The Windows pieces' target (None: TARGET_MIN). Task 0656a (28 Dec 2026): 7.6 – they wait for the build too, so at 8 they set
# the run's planned length to exactly the 10 min of tests/test_ci_tools.py and every task with a new check broke it; 9.6 now,
# one job more.
WIN_TARGET_MIN = 7.6
HEAVY_TARGET_MIN = 5.0             # half the 10 minute watchdog, including launcher and repeated prerequisites

# pytest-xdist (task 0583 trial 2: two groups 2.3x and 2.9x faster on GitHub's 4-core runner, no test broken)
XDIST_WORKERS = 4
XDIST_SPEEDUP = 2.1                # minutes of recorded (one-core) work a job does per minute (run 48521767983: median
                                   # 2.2 over 11 pieces; trial 2 of study 0583 measured 2.3-2.9 on two groups)
XDIST_SLOWDOWN = 2.4               # one long item under xdist takes this x its one-core time (the four workers share the
                                   # four cores: test_video_labels' queued animation 304 s -> 725 s, a crane made in the
                                   # app 97 s -> 278 s). An item that would not fit the target this way runs plain.
# Two files at a time (task 1004): a file too long for a piece of four (over ~3.5 min alone) ran alone on the four cores,
# though it uses ~1.35 of them (median of 190 such files in runs 52587710915, 52600760184 and 52608010354). Measured in pairs
# on a 4-core web machine, six such files: four took 0.7 – 1.06 x their time alone; the two that compute on several cores,
# paired, 1.2 x and 1.8 x. 1.6 / 1.3 leave room for that.
DUO_WORKERS = 2
# Task 1022: 1.8 / 1.2 – in 20 green runs since they came (0.2.728 – 0.2.738) such pieces took 0.83 – 0.97 of their plan.
DUO_SPEEDUP = 1.8
DUO_SLOWDOWN = 1.2
SPEEDUP = {XDIST_WORKERS: XDIST_SPEEDUP, DUO_WORKERS: DUO_SPEEDUP, 1: 1.0}
SLOWDOWN = {XDIST_WORKERS: XDIST_SLOWDOWN, DUO_WORKERS: DUO_SLOWDOWN, 1: 1.0}
# Files that fail under xdist and pass without it: {file: why}. They go into pieces that run plain.
XDIST_PLAIN: dict[str, str] = {        # found by run 48521767983 (task 0583a), each green on its own before
    "tests/test_moving_lowering.py": "a time box (< 60 s) for the lowering; 66 s with 4 workers on 4 cores",
    "tests/test_sea_view_cut.py": "measures the view cut's cost (< 1.5 s more); 8.9 s more with 4 workers",
    "tests/test_drum_side_0409_independent.py": "a wind-speed time box (< 1.5 s); 1.53 s with 4 workers",
    "tests/test_lifting_path_app.py": "a drag compared with a whole search (<= 5 %); 6 % with 4 workers",
    "tests/test_liquid_cache.py": "a frame read in under 2 ms; 4.6 ms with 4 workers",
    "tests/test_cable_lay_0374_independent.py": "4,500 moments in under 1.2 s; 1.3-1.6 s with 4 workers (run "
                                                "48534890131)",
    "tests/test_liquid_speed.py": "ms a frame, timed inside tests/liquid_scenes.py, with three helper programs of its own",
    "tests/test_workspaces_independent.py": "its last test checks Blender's File menu is as it was; another file in "
                                            "the same worker process left its own draw there",
}

# Task 0583a (run of b0ee9ee): a file that measures time fails under xdist now and then (four workers share the four
# cores) – 125 files, ~86 of ~304 one-core minutes. Such a file runs plain by itself: its text names a timer or a
# "time box" (a helper module that times, as tests/liquid_scenes.py, is named by the test's "time box").
# Task 1022: a timer in the text is not enough – ci_timed.py asks whether a time read from it is compared with a limit
# (110 of 212 such files only wait for something, or time on the yardstick: 62 of 128 minutes alone on four cores).
TIMER_WORDS = re.compile(r"perf_counter|time\.time\(|monotonic|process_time|time box|time_box|timeit")


def plain_reason(f: str, root: str = ROOT) -> str:
    """Why test file ``f`` runs without xdist, or "" (XDIST_PLAIN first, then a timer in its text)."""
    if f in XDIST_PLAIN:
        return XDIST_PLAIN[f]
    try:
        with open(os.path.join(root, f), encoding="utf-8") as fh:
            return "it measures time" if TIMER_WORDS.search(fh.read()) and ci_timed.by_the_clock(os.path.join(root, f)) else ""
    except OSError:
        return ""


# Minutes a job spends before its work (measured in study 0583's trial 1, 10 Dec 2026): checkout, Python, caches, apt,
# the extension built and installed (real app); Windows: artifacts, the Blender zip, Install.bat on a fresh machine.
SETUP = {"pytest": 0.4, "demo": 0.4, "real": 1.0, "win": 0.6, "win_install": 1.1}
PYTEST_START = 0.3                 # pytest's start with 4 workers (each imports bpy, collects)
PCC_START = 0.25                   # one more background Blender started by the PC check's launcher
LINE_DEFAULT = 5.0                 # s: a PC-check line or tour stop not recorded yet
REAL_DEFAULT = 90.0                # s: a real-app test not recorded yet
PRECHECK = 0.8                     # every job waits for the precheck
BUILD = 1.3                        # the Windows jobs wait for the zip's build (they prepare meanwhile)
WIN_UPDATE = 1.6                   # Windows u: old build installed, Update now, helper, restart
# Task 1040e: estimates until the first split run. The old combined step took 12–15 min.
WIN_INSTALL = 7.3                  # i: install, repair, six stops, recovery, kept files and uninstall
WIN_APP = 6.9                      # j: one install, kit window, icons, W2/W3, render server and self-test
DEMO_MAKE = 1.5                    # the demo project made before its files (tests/demo_made.py)
TIMEOUT_MIN = 15                   # a job's timeout (40 before 0583a, 20 before 0583d): a stuck job fails within this; a
                                   # piece planned longer gets
SLOW_RUNNER = 1.5                  # 1.5 x its plan (a slow runner is ~1.4 x slower)
CHECKOUT_LOST = 4                  # min on top of every job's timeout: a checkout that hangs is stopped after 2 minutes and
                                   # tried again, twice at most (task 0956) – that time is not the piece's
WIN_QUEUE_WAIT = 60                # min: a Windows job starts with the precheck and waits this long for the build job to GET
WIN_BUILD_WAIT = 26                # a machine (28 – 29 Dec 2026: up to 32 min), then this long for the build itself – longer
                                   # than the build job's own timeout, so the build's end is what it hears. Both on top of
                                   # its timeout (tools/ci_wait_build.py --queue-min 60 --timeout-min 26 in tests.yml); the
                                   # piece's own work has a limit of its own ("work", its step's timeout-minutes)
WIN_PARTS = ("u", "i", "j", "p", "b")   # the Windows parts: update, install, app, PC check Full pieces, Heavy pieces
ST_ITEM = "(packaged self-test)"   # its item while packing
SELFTEST_SECS = 150.0              # the packaged self-test when not recorded

# The real-app tests that are cut by line instead of run whole (``ci_real_app.TESTS`` keeps them for a run on a chat
# machine: the whole PC check / Heavy / tour).
PCC = {"full": "pccheck", "heavy": "pccheckheavy", "tour": "tour"}
# Tour stops that fail when the first runs before the second in one piece (a stop's Go leans on what ran before it):
# kept in different pieces until the stop is fixed. Take a pair out when its task is merged. (Task 0583d: empty – the
# lifting pair of task 0583b is fixed.)
TOUR_APART: tuple = ()
PCC_KEYS = set(PCC.values())


def load(path: str = LAYOUT_TIMES) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            lt = json.load(fh)
    except (OSError, ValueError):
        return {}
    import ci_real_app
    have = lt.setdefault("real_app", {})
    have.update(ci_real_app.stated_secs(k for k in ci_real_app.TESTS if k not in have))      # task 1022: until it is recorded
    return lt


# ---------------------------------------------------------------------------------------------- lines, read from code

@functools.lru_cache(maxsize=8)
def _declared(srcs: tuple) -> tuple:
    """The same sources are read once (task 1022: five times a plan, 3 of its 6 s)."""
    from fresing_render.core import pccheck_files
    return tuple((0, r["id"], tuple(r["modes"]), tuple(r["requires"]), r["file"]) for r in pccheck_files.declared(srcs))


def _line_decorators(which: str = "all"):
    """(0, id, modes, requires) of every ``@line(...)`` of the PC check - ``pccheck/checks.py``, the area files in
    ``pccheck/lines/`` (task 0585d1) and, for ``which`` "heavy" / "all", ``heavy.py`` - in the PC check's order, without
    importing it."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from fresing_render.core import pccheck_files
    try:
        srcs = pccheck_files.sources(CHECKS)
    except OSError:
        return []
    return [(n, i, list(modes), list(reqs)) for n, i, modes, reqs, file in _declared(tuple(srcs))
            if which == "all" or (file == "heavy.py") == (which == "heavy")]


def lines(mode: str) -> list[str]:
    """Line ids of one mode in the PC check's order: 'F' Full (checks.py and the area files, by ``order=``), 'H' Heavy
    (heavy.py)."""
    return [i for _n, i, modes, _r in _line_decorators("heavy" if mode == "H" else "light") if mode in modes]


def requires() -> dict[str, list[str]]:
    return {i: reqs for _n, i, _m, reqs in _line_decorators() if reqs}


def tour_stops(path: str = TOUR) -> list[tuple[str, str]]:
    """[(line id 'tour.<stop>', its set)] of every ``stop(...)`` of the test tour (blender/tour.py and the set files in
    blender/tour_sets/, task 0585d3), in tour order."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from fresing_render.core import tour_files
    return [(f"tour.{i}", s or "?") for i, s in tour_files.stops(path)]


def with_requires(ids: list[str], order: list[str], req: dict) -> list[str]:
    """The lines ``ids`` need first (``requires=``, followed through) that are not among them, in the check's order."""
    need, todo = set(ids), list(ids)
    while todo:
        for r in req.get(todo.pop(), []):
            if r not in need:
                need.add(r)
                todo.append(r)
    return [i for i in order if i in need and i not in ids]


def windows_skips() -> tuple:
    import ci_pccheck_lines
    return ci_pccheck_lines.WINDOWS_SKIPS


# ---------------------------------------------------------------------------------------------- packing

def pack(items: list[tuple[str, float]], cap: float, floor_jobs: int = 1,
         apart: tuple = ()) -> list[list[tuple[str, float]]]:
    """Items (name, minutes) into as few bins as keep every bin <= cap (an item above cap gets a bin of its own);
    longest first into the lightest bin, ties by name: the same on every machine. ``apart``: pairs of item names that
    never share a bin."""
    clash = {}
    for a, b in apart:
        clash.setdefault(a, set()).add(b)
        clash.setdefault(b, set()).add(a)
    items = sorted(items, key=lambda x: (-x[1], x[0]))
    if not items:
        return []
    total = sum(m for _, m in items)
    n = min(len(items), max(floor_jobs, math.ceil(total / cap) if cap > 0 else 1, 1))
    while True:
        bins: list[list[tuple[str, float]]] = [[] for _ in range(n)]
        load_ = [0.0] * n
        names: list[set] = [set() for _ in range(n)]
        for it in items:
            ok = [k for k in range(n) if not (clash.get(it[0], set()) & names[k])] or list(range(n))
            i = min(ok, key=lambda k: (load_[k], k))
            names[i].add(it[0])
            bins[i].append(it)
            load_[i] += it[1]
        over = [ld for ld, b in zip(load_, bins) if ld > cap + 1e-9 and len(b) > 1]
        mixed = any(clash.get(x, set()) & nm for nm in names for x in nm)
        if (not over and not mixed) or n >= len(items):
            return [b for b in bins if b]
        n += 1


# ---------------------------------------------------------------------------------------------- the plan

def usual(slowest: dict, history: dict) -> dict:
    """{test: its seconds} for the pytest pieces: the middle of its last three recorded runs (of two the slower), else the
    number in ``slowest``. Task 1004: a piece holds many files and never meets the slowest run of all of them at once – on
    29 Dec 2026 the slowest-of-3 added up to 1322 one-core minutes, the last three runs took 1044, 1077 and 1088, the
    middle ones add up to 1086. A piece on a slow machine (1.5 x) still ends within its job's 15 minutes. Task 1022: the real
    app and the PC check too."""
    return {**slowest, **{k: sorted(v)[len(v) // 2] for k, v in history.items() if v and k in slowest}}


def one_core(secs: float, workers: int = XDIST_WORKERS) -> float:
    """A time measured in a piece of ``workers`` files at a time (four or two sharing the four cores) as the time the file
    takes alone, as the planner counts."""
    return secs * SPEEDUP[workers] / workers


def _xdist_span(raw: list[float], workers: int = XDIST_WORKERS) -> float:
    """Minutes of a piece's files on ``workers`` workers as tests.yml runs them: listed longest first with
    --no-loadscope-reorder, xdist gives each free worker the next file (greedy, longest first); a file takes
    workers / SPEEDUP x its one-core time, a long one alone no less than SLOWDOWN x."""
    f = workers / SPEEDUP[workers]
    load = [0.0] * workers
    for m in sorted(raw, reverse=True):
        k = min(range(workers), key=lambda i: (load[i], i))
        load[k] += m * f
    return max(max(load), max(raw) * SLOWDOWN[workers])


def _pytest_minutes(raw: list[float], workers: int, selftest_min: float = 0.0) -> float:
    """A pytest job's minutes of work: ``workers`` files at a time (never shorter than the longest item)."""
    if not raw:
        return selftest_min
    work = _xdist_span(raw, workers)
    return PYTEST_START + work + selftest_min


def _fill(bins: list[list], items: list, workers: int, most: float) -> list:
    """Put short ``items`` into the pieces ``bins`` where they still end within ``most`` minutes, longest first into the
    piece with the most room; what fits nowhere comes back. Task 1004: two long files leave ~a third of their piece free."""
    sums = [sum(m for _, m in b) for b in bins]
    left = []
    for it in sorted(items, key=lambda x: (-x[1], x[0])):
        room = [k for k in range(len(bins)) if sums[k] + it[1] <= most * SPEEDUP[workers]]
        for k in sorted(room, key=lambda k: (sums[k], k)):
            if _xdist_span([m for _, m in bins[k]] + [it[1]], workers) <= most + 1e-9:
                bins[k].append(it)
                sums[k] += it[1]
                break
        else:
            left.append(it)
    return left


def _pytest_items(files: list[str], secs: dict, big: dict, target: float):
    """(items [(name, raw minutes)], {file: alone list}): a file longer than the target becomes pieces 'f@i/k'."""
    items, alone_of = [], {}
    by_file = {}                                     # grouped once per pack, not a scan of all times for each file
    for name, seconds in big.items():
        by_file.setdefault(name.split("::")[0], {})[name] = seconds
    for f in files:
        mine = by_file.get(f, {})
        long_tests = sum(mine.values())
        m = max(float(secs.get(f, ci_groups.NEW_FILE_SECS)), long_tests) / 60   # a file is no shorter than its tests
        if m <= target:
            items.append((f, m))
            continue
        alone = sorted((n for n, v in mine.items() if v / 60 >= target / 2 and " " not in n), key=lambda n: -mine[n])
        rest = max(0.0, m - sum(mine[n] / 60 for n in alone))
        # task 0583d: the rest gets as many pieces as it needs (it was one piece: four of Thor's loop windows left
        # over after six went alone made a piece of 9.3 min at target 5)
        k = max(2, math.ceil(m / target), len(alone) + max(1, math.ceil(rest / target)))
        alone_of[f] = alone
        for i in range(1, k + 1):
            share = mine[alone[i - 1]] / 60 if i <= len(alone) else rest / max(1, k - len(alone))
            items.append((f"{f}@{i}/{k}", share + 0.1))
    return items, alone_of


def fill_missing(times, ids, title, notes):
    """Estimate only in this plan. A green run supplies the first real observation."""
    missing = sorted(set(ids) - times.keys())
    if missing:
        have = [times[i] for i in ids if i in times]
        seconds = median(have) if have else LINE_DEFAULT
        times.update(dict.fromkeys(missing, seconds))
        notes.append(f"{title} without a time, planned at {seconds:g} s each – {', '.join(missing)}")


def fitting(times: dict | None = None, lt: dict | None = None, root: str = ROOT, too_big=None) -> dict:
    """The full run's plan at the smallest target, from TARGET_MIN up in fifths of a minute, that is not too wide."""
    import ci_precheck
    too_big = too_big or ci_precheck.layout_too_big
    target = TARGET_MIN
    p = plan(target, times, lt, root=root)
    # Windows has its own target. Divide the Linux work among the remaining slots, allowing
    # a fifth for growth and uneven packing. Even an impossible width must end the search.
    first = summary(p)
    slots = max(1, ci_precheck.max_jobs() - first["windows_jobs"] - 3)
    limit = math.ceil(5 * GROWTH * max(TARGET_MIN, first["linux_min"] / slots, first["longest_linux"])) / 5
    while target < limit:
        if not too_big(summary(p)["jobs"]) and all(j["minutes"] <= target + 0.05 for j in p["jobs"]):
            break
        target = round(target + 0.2, 1)
        p = plan(target, times, lt, root=root)
    return p


def plan(target: float | None = None, times: dict | None = None, lt: dict | None = None, pick: dict | None = None,
         win_target: float | None = None, root: str = ROOT) -> dict:
    """The matrices of a run: {"pytest", "demo", "realapp", "windows": [...], "jobs": [{"kind", "name", "minutes"}]}.

    ``pick`` (lane and catch-up runs): {"pytest": files (demo files too), "real": real-app test keys – ``pccheck`` /
    ``pccheckheavy`` / ``tour`` mean every Full / Heavy line / stop –, "windows": parts (WIN_PARTS) or True for all,
    "selftest": bool}; None =
    everything (the full run). ``target`` None: TARGET_MIN, for a full run as much longer as it needs (``fitting``)."""
    if target is None:
        if pick is None:
            return fitting(times, lt, root)
        target = TARGET_MIN
    times = ci_groups.load_times() if times is None else times
    lt = load() if lt is None else lt
    win_target = target if win_target is None else win_target
    if WIN_TARGET_MIN and win_target == target:
        win_target = WIN_TARGET_MIN
    secs = usual(times.get("pytest_files", {}), times.get("pytest_history", {}))
    big = usual(lt.get("pytest_big", {}), lt.get("_history", {}).get("pytest_big", {}))
    all_files = ci_groups.test_files(root)
    demo_all = set(ci_groups.demo_files(all_files, root))
    files = all_files if pick is None else [f for f in all_files if f in set(pick.get("pytest", ()))]
    selftest = True if pick is None else bool(pick.get("selftest"))
    real_keys = None if pick is None else set(pick.get("real", ()))
    w_pick = True if pick is None else pick.get("windows")
    win_parts = WIN_PARTS if w_pick is True else tuple(w_pick or ())
    windows_on = bool(win_parts)
    jobs, notes = [], []

    st_min = float(secs.get(ci_groups.SELFTEST, SELFTEST_SECS)) / 60
    # pytest: xdist pieces and plain pieces (XDIST_PLAIN) packed apart; the self-test rides in the lightest xdist piece
    pytest = []
    plain = {f: plain_reason(f, root) for f in files}
    longest_item = target - SETUP["pytest"] - PYTEST_START
    # task 1022: a file too long for two at a time is cut until it fits there – alone it kept four cores for one test
    free, free_alone = _pytest_items([f for f in files if f not in demo_all and not plain[f]], secs, big,
                                     longest_item / SLOWDOWN[DUO_WORKERS] - 0.1)
    timed, timed_alone = _pytest_items([f for f in files if f not in demo_all and plain[f]], secs, big, longest_item - 0.1)
    alone_of = {**free_alone, **timed_alone}
    by_workers: dict[int, list] = {XDIST_WORKERS: [], DUO_WORKERS: [], 1: list(timed)}
    for n, m in free:                                 # as many at a time as leave the longest one time enough
        by_workers[next((w for w in (XDIST_WORKERS, DUO_WORKERS) if m * SLOWDOWN[w] <= longest_item), 1)].append((n, m))
    packed: dict[int, list] = {}
    for workers in (DUO_WORKERS, XDIST_WORKERS, 1):   # the pairs first: they take the short files that fill them up
        items = by_workers[workers]
        xd = workers == XDIST_WORKERS
        if xd and selftest and items:                 # the self-test packed as an item of its own (it runs after pytest)
            items.append((ST_ITEM, st_min * XDIST_SPEEDUP))
        if not items:
            continue
        cap = max(0.5, longest_item * SPEEDUP[workers])
        bins = pack(items, cap)
        while workers > 1 and len(bins) < len(items) and any(   # a worker's share must fit too, not only the sum
                _xdist_span([m for n, m in b if n != ST_ITEM] or [0.0], workers) > longest_item + 1e-9 for b in bins):
            bins = pack(items, cap, floor_jobs=len(bins) + 1)
        if workers == DUO_WORKERS:
            by_workers[XDIST_WORKERS] = _fill(bins, by_workers[XDIST_WORKERS], workers, longest_item)
        packed[workers] = bins
    for workers in (XDIST_WORKERS, DUO_WORKERS, 1):
        for b in packed.get(workers, []):
            has_st = any(n == ST_ITEM for n, _ in b)
            b = [(n, m) for n, m in b if n != ST_ITEM]
            names = [n for n, _ in b]
            shards: dict = {}
            for n in names:
                if "@" in n:
                    f, ik = n.split("@")
                    i, k = ik.split("/")
                    got = shards.setdefault(f, {"i": [], "k": int(k), "alone": alone_of.get(f, [])})
                    got["i"].append(int(i))
            longest: dict = {}
            for n, m in b:
                f = n.split("@")[0]
                longest[f] = longest.get(f, 0.0) + m
            fs = sorted(longest, key=lambda f: (-longest[f], f))   # longest first: xdist hands them out in this order
            pytest.append({"files": " ".join(fs), "shards": json.dumps(shards, sort_keys=True) if shards else "",
                           "selftest": has_st, "xdist": workers > 1, "workers": workers, "raw": [m for _, m in b],
                           "skips": 0})
    if selftest and not any(g["selftest"] for g in pytest):
        if not pytest:
            pytest.append({"files": "", "shards": "", "selftest": False, "xdist": False, "workers": 1, "raw": [],
                           "skips": 0})
        light = min(pytest, key=lambda g: (_pytest_minutes(g["raw"], g["workers"]), g["files"]))
        light["selftest"] = True
    for g in pytest:
        g["minutes"] = round(_pytest_minutes(g["raw"], g["workers"], st_min if g["selftest"] else 0.0), 1)
        del g["raw"]
    pytest = ci_groups.slowest_first(pytest)
    for n, g in enumerate(pytest, 1):
        g["name"] = str(n)
        g["label"] = f"{n}{' + packaged self-test' if g['selftest'] else ''}"
        g["timeout"] = timeout(SETUP["pytest"] + g["minutes"])
        jobs.append({"kind": "pytest", "name": "Linux - test suite " + g["label"], "minutes": SETUP["pytest"] + g["minutes"]})

    demo = sorted(f for f in files if f in demo_all)
    demo_g = []
    if demo:
        m = DEMO_MAKE + sum(float(secs.get(f, 60)) for f in demo) / 60
        demo_g = [{"name": "demo 1", "label": "demo 1", "files": " ".join(demo), "selftest": False,
                   "minutes": round(m, 1), "timeout": timeout(SETUP["demo"] + m), "shards": "", "xdist": False, "workers": 1,
                   "skips": 0}]
        jobs.append({"kind": "demo", "name": "Linux - test suite demo 1", "minutes": SETUP["demo"] + m})

    # real app: whole tests + pieces of the PC check / Heavy / the tour
    import ci_real_app
    hist = lt.get("_history", {})                      # the middle of the last three here too (task 1022: a piece that meets a
    ra = usual(lt.get("real_app", {}), hist.get("real_app", {}))              # slow machine hands its rest over)
    pcc_lin = usual(lt.get("pcc_linux", {}), hist.get("pcc_linux", {}))
    req = requires()
    keys = [k for k in ci_real_app.TESTS if k not in PCC_KEYS and (real_keys is None or k in real_keys)]
    real = [(k, float(ra.get(k, REAL_DEFAULT)) / 60) for k in keys]
    pieces: list[tuple[str, float, dict]] = []
    cap_line = max(0.5, min(target, PCC_TARGET_MIN) - SETUP["real"] - PCC_START)

    def cut(kind: str, own: list[str], order: list[str], fixed: float = 0.0):
        work = [(i, float(pcc_lin.get(i, LINE_DEFAULT)) / 60) for i in own]
        cap = min(cap_line, HEAVY_TARGET_MIN - PCC_START) if kind == "heavy" else cap_line
        for b in pack(work, max(0.5, cap - fixed)):
            ids = [i for i in order if i in {x for x, _ in b}]
            extra = with_requires(ids, order, req)
            m = sum(x for _, x in b) + sum(float(pcc_lin.get(i, LINE_DEFAULT)) / 60 for i in extra) + PCC_START
            pieces.append((f"{kind} {len(pieces) + 1}", m, {"pcc": kind, "ids": ids, "with": extra}))

    want = lambda k: real_keys is None or PCC[k] in real_keys  # noqa: E731
    if want("full"):
        full = lines("F")
        fill_missing(pcc_lin, full, "Linux Full", notes)
        cut("full", full, full)
    if want("heavy"):
        heavy = lines("H")
        fill_missing(pcc_lin, heavy, "Linux Heavy", notes)
        needed = {r for i in heavy for r in req.get(i, []) if r in heavy}
        fixed = sum(float(pcc_lin.get(i, 30)) / 60 for i in needed)
        cut("heavy", heavy, heavy, fixed)
    if want("tour"):
        stops = tour_stops(os.path.join(root, "fresing_render", "blender", "tour.py"))
        order = [i for i, _ in stops]
        fill_missing(pcc_lin, order, "Tour stops", notes)
        set_of = dict(stops)
        by_set: dict[str, list[str]] = {}
        for i, s in stops:
            by_set.setdefault(s, []).append(i)
        n_sets = max(1, len(by_set))
        per_set_build = float(pcc_lin.get("tour.build", 240)) / n_sets / 60
        cap = max(0.5, cap_line - 0.3)
        chunks = []                                    # a set's stops together, a big set (the crane) in chunks
        for s, ids in by_set.items():
            work = [(i, float(pcc_lin.get(i, LINE_DEFAULT)) / 60) for i in ids]
            apart = tuple(p for p in TOUR_APART if p[0] in ids and p[1] in ids)
            parts = pack(work, cap / 2, apart=apart) if sum(m for _, m in work) > cap / 2 or apart else [work]
            for k, b in enumerate(parts):
                chunks.append((f"{s}#{k}", sum(m for _, m in b) + per_set_build, [i for i, _ in b]))
        stops_of = {name: ids for name, _m, ids in chunks}
        chunk_of = {i: name for name, _m, ids in chunks for i in ids}
        apart = tuple((chunk_of[a], chunk_of[b]) for a, b in TOUR_APART if a in chunk_of and b in chunk_of)
        for b in pack([(n, m) for n, m, _ in chunks], cap, apart=apart):
            mine = {i for n, _ in b for i in stops_of[n]}
            ids = [i for i in order if i in mine]
            sets = sorted({set_of[i] for i in ids})
            pieces.append((f"tour {len(pieces) + 1}", sum(m for _, m in b) + PCC_START,
                           {"pcc": "tour", "ids": ids, "with": ["tour.build"], "sets": sets}))
    realapp = []
    piece_of = {name: extra for name, _m, extra in pieces}
    for b in pack(real + [(n, m) for n, m, _ in pieces], max(0.5, target - SETUP["real"])):
        tests = [n for n, _ in b if n not in piece_of]
        pcs = [piece_of[n] for n, _ in b if n in piece_of]
        what = [f"{p['pcc'] if p['pcc'] != 'full' else 'PC check'} ({len(p['ids'])} lines)" for p in pcs] + tests
        realapp.append({"tests": ",".join(tests), "pcc": json.dumps(pcs) if pcs else "",
                        "what": ", ".join(what)[:200], "minutes": round(sum(x for _, x in b), 1)})
    realapp = ci_groups.slowest_first(realapp)
    for n, g in enumerate(realapp, 1):
        g["name"] = f"r{n}"
        g["checks"] = sum(len(p["ids"]) + len(p["with"]) for p in json.loads(g["pcc"] or "[]")) + \
            sum(ci_real_app.MIN_CHECKS.get(k, 0) for k in g["tests"].split(",") if k)
        own = max((ci_real_app.LONG_MIN.get(k, 0) for k in g["tests"].split(",")), default=0)      # its own longer box
        g["timeout"] = max(timeout(SETUP["real"] + g["minutes"]), math.ceil(SETUP["real"] + own + 1.5) if own else 0)
        jobs.append({"kind": "real", "name": "Linux - real app " + g["name"], "minutes": SETUP["real"] + g["minutes"]})

    # Windows: u, i, p pieces (Full lines but WINDOWS_SKIPS), b pieces (Heavy)
    windows = []
    if windows_on:
        win = usual(lt.get("pcc_windows", {}), hist.get("pcc_windows", {}))
        full = lines("F")
        heavy = lines("H")
        skips = windows_skips()
        wfull = [i for i in full if i not in skips]
        # tests.yml couples the strict self-test verdict and uninstall to -Part i. Use the
        # repair entry point so each split job can run its own verdict in ci_windows_install.ps1.
        windows = [w for w in ({"name": "u", "part": "u", "what": "the in-app update", "only": "", "lines": 0,
                                "minutes": WIN_UPDATE},
                               {"name": "i", "part": "repair", "what": "install, repairs, kept files, uninstall",
                                "only": "", "lines": 0, "minutes": WIN_INSTALL},
                               {"name": "j", "part": "j", "what": "install, kit window, icons, toolbox, server, self-test",
                                "only": "", "lines": 0, "minutes": WIN_APP}) if w["name"] in win_parts]
        wcap = max(0.5, win_target - SETUP["win"] - SETUP["win_install"] - PCC_START)

        def wcut(part: str, own: list[str], order: list[str], what: str, fixed: float = 0.0):
            k = 0
            for b in pack([(i, float(win.get(i, pcc_lin.get(i, LINE_DEFAULT))) / 60) for i in own], max(0.5, wcap - fixed)):
                k += 1
                ids = [i for i in order if i in {x for x, _ in b}]
                need = sorted(set(ids) | set(with_requires(ids, order, req)), key=order.index)
                m = sum(float(win.get(i, pcc_lin.get(i, LINE_DEFAULT))) / 60 for i in need) + SETUP["win_install"] + PCC_START
                windows.append({"name": f"{part}{k}", "part": part, "what": f"{what}, {len(need)} lines",
                                "only": ",".join(need), "own": ",".join(ids), "lines": len(need),
                                "minutes": round(m, 1)})

        if "p" in win_parts:
            fill_missing(win, wfull, "Windows Full", notes)
            wcut("p", wfull, wfull, "PC check Full")
        if "b" in win_parts:
            fill_missing(win, heavy, "Windows Heavy", notes)
            needed = {r for i in heavy for r in req.get(i, []) if r in heavy}
            wcut("b", heavy, heavy, "PC check Heavy (scaled down)",
                 sum(float(win.get(i, 30)) / 60 for i in needed))
        windows.sort(key=lambda w: -w["minutes"])                  # the longest part first, as every matrix
        for w in windows:
            w.setdefault("own", "")
            w["work"] = int(max(TIMEOUT_MIN, math.ceil((SETUP["win"] + w["minutes"]) * SLOW_RUNNER)))     # task 0956
            w["timeout"] = timeout(SETUP["win"] + w["minutes"], WIN_QUEUE_WAIT + WIN_BUILD_WAIT)
            jobs.append({"kind": "win", "name": f"Windows - install {w['name']}: {w['what']}",
                         "minutes": SETUP["win"] + w["minutes"]})
    return {"target": target, "pytest": pytest, "demo": demo_g, "realapp": realapp, "windows": windows, "jobs": jobs, "notes": notes}


def timeout(minutes: float, extra: float = 0.0) -> int:
    """timeout-minutes of a job planned at ``minutes`` (set-up included), with room for two checkouts that hang."""
    return int(max(TIMEOUT_MIN, math.ceil(minutes * SLOW_RUNNER)) + CHECKOUT_LOST + math.ceil(extra))


def matrices(p: dict) -> dict:
    return {k: p[k] for k in ("pytest", "demo", "realapp", "windows")}


def plan_minutes(p: dict) -> dict[str, float]:
    """{job name: planned minutes} – ci_status.py flags a job SLOW against these."""
    return {j["name"]: round(j["minutes"], 1) for j in p["jobs"]}


def summary(p: dict) -> dict:
    lin = [j for j in p["jobs"] if j["kind"] != "win"]
    win = [j for j in p["jobs"] if j["kind"] == "win"]
    longest_lin = max([j["minutes"] for j in lin] or [0])
    longest_win = max([j["minutes"] for j in win] or [0])
    wall = PRECHECK + max(longest_lin, (BUILD + longest_win) if win else 0)
    return {"target": p["target"], "jobs": len(p["jobs"]) + 3, "linux_jobs": len(lin), "windows_jobs": len(win),
            "longest_linux": round(longest_lin, 1), "longest_windows": round(longest_win, 1),
            "wall": round(wall, 1), "linux_min": round(sum(j["minutes"] for j in lin) + PRECHECK + BUILD),
            "windows_min": round(sum(j["minutes"] for j in win)),
            "longest": max(p["jobs"], key=lambda j: j["minutes"] + (BUILD if j["kind"] == "win" else 0))["name"]
            if p["jobs"] else ""}


# ---------------------------------------------------------------------------------------------- the cover check

def cover_problems(p: dict, root: str = ROOT) -> list[str]:
    """What the full plan ``p`` leaves out or runs twice: every test file, every real-app test, every PC-check Full and
    Heavy line and every tour stop must be in exactly one piece (Windows: every Full line but WINDOWS_SKIPS and every
    Heavy line once). [] = all there."""
    import ci_real_app
    out = []
    files = ci_groups.test_files(root)
    whole: dict[str, int] = {}
    shard: dict[str, list] = {}
    for g in p["pytest"] + p["demo"]:
        sh = json.loads(g.get("shards") or "{}")
        for f in (g.get("files") or "").split():
            if f in sh:
                shard.setdefault(f, []).append((sh[f]["k"], sh[f]["i"]))
            else:
                whole[f] = whole.get(f, 0) + 1
    for f in files:
        if f in shard:
            ks = {k for k, _ in shard[f]}
            got = sorted(i for _, ii in shard[f] for i in ii)
            if f in whole or len(ks) != 1 or got != list(range(1, next(iter(ks)) + 1)):
                out.append(f"{f}: its pieces are not 1…k exactly once")
        elif whole.get(f, 0) != 1:
            out.append(f"{f} is in {whole.get(f, 0)} pytest jobs (must be 1)")
    gone = sorted((set(whole) | set(shard)) - set(files))
    if gone:
        out.append(f"the plan names test files that do not exist: {', '.join(gone[:5])}")
    if sum(1 for g in p["pytest"] if g.get("selftest")) != 1:
        out.append("the packaged self-test is not in exactly one pytest job")
    count: dict[str, int] = {}
    for g in p["realapp"]:
        for k in (g.get("tests") or "").split(","):
            if k:
                count[k] = count.get(k, 0) + 1
    for k in ci_real_app.TESTS:
        if k in PCC_KEYS:
            if count.get(k):
                out.append(f"real-app test {k} runs whole: it is cut by line (ci_layout.PCC)")
            continue
        if count.get(k, 0) != 1:
            out.append(f"real-app test {k} is in {count.get(k, 0)} jobs (must be 1)")
    for k in sorted(set(count) - set(ci_real_app.TESTS)):
        out.append(f"the plan names a real-app test that does not exist: {k}")
    pcs = [x for g in p["realapp"] for x in json.loads(g.get("pcc") or "[]")]
    stops = [i for i, _ in tour_stops(os.path.join(root, "fresing_render", "blender", "tour.py"))]
    for kind, want, title in (("full", lines("F"), "PC-check Full line"), ("heavy", lines("H"), "PC-check Heavy line"),
                              ("tour", stops, "tour stop")):
        own: dict[str, int] = {}
        for x in pcs:
            if x.get("pcc") == kind:
                for i in x.get("ids", []):
                    own[i] = own.get(i, 0) + 1
                extra = set(x.get("with", [])) - set(want) - ({"tour.build"} if kind == "tour" else set())
                if extra:
                    out.append(f"a {kind} piece needs lines that are not {title}s: {', '.join(sorted(extra)[:4])}")
        miss = [i for i in want if own.get(i, 0) != 1]
        if miss:
            out.append(f"{len(miss)} {title}s are not in exactly one piece: {', '.join(miss[:5])}"
                       f"{' …' if len(miss) > 5 else ''}")
        extra = sorted(set(own) - set(want))
        if extra:
            out.append(f"the plan names {title}s that do not exist: {', '.join(extra[:5])}")
    win = p["windows"]
    for name, part in (("u", "u"), ("i", "repair"), ("j", "j")):
        if [w["name"] for w in win if w["part"] == part] != [name]:
            out.append(f"Windows part {name} is not in the plan exactly once with -Part {part}")
    for part, want, title in (("p", [i for i in lines("F") if i not in windows_skips()], "Full line (Windows)"),
                              ("b", lines("H"), "Heavy line (Windows)")):
        own: dict[str, int] = {}
        for w in win:
            if w["part"] == part:
                for i in (w.get("own") or "").split(","):
                    if i:
                        own[i] = own.get(i, 0) + 1
        miss = [i for i in want if own.get(i, 0) != 1]
        if miss:
            out.append(f"{len(miss)} PC-check {title}s are not in exactly one Windows piece: {', '.join(miss[:5])}")
    return out


# ---------------------------------------------------------------------------------------------- command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=float, default=None, help="minutes of work per job (else: as few as fit)")
    ap.add_argument("--table", action="store_true", help="several targets side by side")
    ap.add_argument("--json", action="store_true", help="the matrices as JSON (one line)")
    ap.add_argument("--fits", action="store_true", help="only: has a full run of this tree too many jobs? exit 3 = yes")
    a = ap.parse_args(argv)
    if a.fits:                                        # task 1004: the merge train asks this of its merged tree
        import ci_precheck
        n = summary(plan(a.target))["jobs"]
        print(ci_precheck.room_line(n))
        return 3 if ci_precheck.layout_too_big(n) else 0
    if a.table:
        print(f"{'target':>6} {'jobs':>5} {'linux':>5} {'win':>4} {'longest L':>9} {'longest W':>9} {'wall':>6} "
              f"{'Linux min':>9} {'Win min':>7}  longest job")
        for t in (16, 12, 9, 6, 4):
            s = summary(plan(t))
            print(f"{t:6} {s['jobs']:5} {s['linux_jobs']:5} {s['windows_jobs']:4} {s['longest_linux']:9} "
                  f"{s['longest_windows']:9} {s['wall']:6} {s['linux_min']:9} {s['windows_min']:7}  {s['longest']}")
        return 0
    p = plan(a.target)
    if a.json:
        print(json.dumps(matrices(p)))
        return 0
    for j in sorted(p["jobs"], key=lambda j: -j["minutes"]):
        print(f"{j['minutes']:6.1f}  {j['name']}")
    print(json.dumps(summary(p)))
    for prob in cover_problems(p):
        print("PROBLEM:", prob)
    return 0


if __name__ == "__main__":
    sys.exit(main())
