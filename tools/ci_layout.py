"""Task 0583 (prototype, branch only): the automatic tests cut for up to 500 jobs at once.

    python tools/ci_layout.py                    # the layouts side by side: jobs, expected wall time, runner minutes
    python tools/ci_layout.py --target 6 --json  # one layout's matrices (what the trial workflow runs)
    python tools/ci_layout.py --target 6 --show  # its jobs, one line each

Today (`ci_groups.py`) a full run is ~21 test jobs of 16-36 minutes; the run lasts as long as its slowest job. Here
every kind of work is cut into pieces of about ``--target`` minutes of work and packed into jobs (longest first into
the lightest job – the same rule as ``ci_groups.pytest_groups``):

- pytest: files by recorded time (``ci_times.json``); a file longer than the target is cut by test
  (``tools/ci_shard.py``: ``FR_SHARD=i/k``, its slow tests – ``pytest_big`` – each alone in a shard first);
- the demo: one job as today (make ~1.5 min + checks);
- real app: every test of ``ci_real_app.TESTS`` an item by its measured time; the PC check (Full: ``pccheck`` and
  ``pccheck2`` together), its Heavy part and the test tour are cut by LINE (``FRESING_CI_PCC_ONLY``, each piece takes
  the lines its lines ``requires=``; a tour piece builds only the tour sets of its stops: ``FRESING_TOUR_SETS``);
- Windows: part A cut in "u" (the in-app update), "i" (install, repair, icons, toolbox W2/W3, self-test, uninstall)
  and "p" pieces (install + some PC-check lines); part B ("b": install + Heavy) in pieces too;
- every job pays its measured set-up (``SETUP``) before its work.

Measured numbers: ``tools/ci_layout_times.json`` (task 0583, three green full runs of 9 Dec 2026).
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ci_groups  # noqa: E402

LAYOUT_TIMES = os.path.join(ROOT, "tools", "ci_layout_times.json")
# Minutes before a job's work starts (measured 9 Dec 2026, task 0583): checkout, Python, caches, apt, the extension
# built and installed (real app), Windows: artifacts + Blender zip from the cache + Install.bat of a fresh machine.
SETUP = {"pytest": 0.7, "demo": 0.6, "real": 1.3, "win": 0.7, "win_install": 1.1}
PCC_START = 0.25           # one more background Blender started by the PC check's launcher, before its first line
PYTEST_START = 0.15        # pytest's start (bpy imported, files collected)
LINE_DEFAULT = 5.0         # a line or stop not measured yet
REAL_DEFAULT = 60.0        # a real-app test not measured yet
PRECHECK = 0.75            # the precheck's minutes (every job waits for it)
BUILD = 1.3                # the Windows zip's build (the Windows jobs wait for it)
WIN_UPDATE = 1.6           # Windows "u": old build installed, Update now, helper, restart (measured 1.0-1.5 + checks)
WIN_INSTALL = 4.6          # Windows "i": kit windows 0.6, install + repair 0.6, W2/W3 0.9, icons 0.2, self-test 2.1, uninstall 0.2
REAL_PCC = {"pccheck", "pccheck2", "pccheckheavy", "tour", "tour2"}   # cut by line instead of run whole


def load(path: str = LAYOUT_TIMES) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------------------------------------ the lines

def _lines_of(path: str, mode: str) -> list[str]:
    """Line ids of one mode ('F' Full, 'H' Heavy) in file order, read without Blender."""
    out = []
    for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            if not (isinstance(dec, ast.Call) and getattr(dec.func, "id", "") == "line" and dec.args):
                continue
            modes = dec.args[3] if len(dec.args) > 3 else next((k.value for k in dec.keywords if k.arg == "modes"), None)
            names = [getattr(e, "id", "") for e in getattr(modes, "elts", [])] if modes is not None else ["F"]
            if mode in names:
                out.append((dec.lineno, dec.args[0].value))
    return [i for _n, i in sorted(out)]


def full_lines() -> list[str]:
    return _lines_of(os.path.join(ROOT, "fresing_render", "pccheck", "checks.py"), "F")


def heavy_lines() -> list[str]:
    return _lines_of(os.path.join(ROOT, "fresing_render", "pccheck", "heavy.py"), "H")


def with_requires(ids: list[str], order: list[str], requires: dict) -> list[str]:
    """``ids`` plus every line they need (``requires=``, followed through), in the check's own order."""
    need, todo = set(ids), list(ids)
    while todo:
        for r in requires.get(todo.pop(), []):
            if r not in need:
                need.add(r)
                todo.append(r)
    return [i for i in order if i in need]


# ------------------------------------------------------------------------------------------------ packing

def pack(items: list[tuple[str, float]], cap: float, floor_jobs: int = 1) -> list[list[tuple[str, float]]]:
    """Items (name, minutes) into as few bins as keep every bin <= cap (an item above cap gets a bin of its own);
    longest first into the lightest bin, ties by name: the same on every machine."""
    items = sorted(items, key=lambda x: (-x[1], x[0]))
    total = sum(m for _, m in items)
    n = max(floor_jobs, math.ceil(total / cap) if cap > 0 else 1, 1)
    while True:
        bins = [[] for _ in range(n)]
        load_ = [0.0] * n
        for it in items:
            i = min(range(n), key=lambda k: (load_[k], k))
            bins[i].append(it)
            load_[i] += it[1]
        over = [l for l, b in zip(load_, bins) if l > cap + 1e-9 and len(b) > 1]
        if not over or n >= len(items):
            return [b for b in bins if b]
        n += 1


# ------------------------------------------------------------------------------------------------ the plan

def plan(target: float, times: dict | None = None, lt: dict | None = None, win_target: float | None = None) -> dict:
    """The layout for ``target`` minutes of work per job: {"pytest": [...], "demo": [...], "realapp": [...],
    "windows": [...], "jobs": [{"kind", "name", "minutes"}]} – the lists are the matrices of the trial workflow."""
    times = ci_groups.load_times() if times is None else times
    lt = load() if lt is None else lt
    win_target = target if win_target is None else win_target
    secs = times.get("pytest_files", {})
    files = ci_groups.test_files()
    demo = set(ci_groups.demo_files(files))
    big = lt.get("pytest_big", {})
    jobs = []

    # pytest: files, a long file cut by test; the packaged self-test is one more item (as today)
    items = []
    alone_of = {}
    for f in files:
        if f in demo:
            continue
        m = float(secs.get(f, ci_groups.NEW_FILE_SECS)) / 60
        if m <= target:
            items.append((f, m))
            continue
        alone = sorted((n for n in big if n.split("::")[0] == f and big[n] / 60 >= target / 2), key=lambda n: -big[n])
        setup = max([big[n] for n in big if n.split("::")[0] == f and "setup" in n] or [0]) / 60
        k = max(2, math.ceil(m / target), len(alone) + 1)
        alone_of[f] = [n.split(" ")[0] for n in alone]
        rest = max(0.0, m - sum(big[n] / 60 for n in alone))
        for i in range(1, k + 1):
            share = big[alone[i - 1]] / 60 if i <= len(alone) else rest / max(1, k - len(alone))
            items.append((f"{f}@{i}/{k}", share + (0.1 if i > 1 else 0) + setup * (i > 1 and setup > 0)))
    items.append((ci_groups.SELFTEST, float(secs.get(ci_groups.SELFTEST, 150)) / 60))
    pytest = []
    for b in pack(items, max(0.5, target - PYTEST_START)):
        names = [n for n, _ in b]
        m = sum(x for _, x in b) + PYTEST_START
        plain = [n for n in names if n != ci_groups.SELFTEST]
        shards = {}
        for n in plain:
            if "@" in n:
                f, ik = n.split("@")
                i, k = ik.split("/")
                got = shards.setdefault(f, {"i": [], "k": int(k), "alone": alone_of.get(f, [])})
                got["i"].append(int(i))          # two pieces of one file in one job: both
        pytest.append({"name": f"{len(pytest) + 1}", "files": " ".join(sorted({n.split("@")[0] for n in plain})),
                       "shards": json.dumps(shards) if shards else "",
                       "selftest": ci_groups.SELFTEST in names, "minutes": round(m, 1)})
        jobs.append({"kind": "pytest", "name": f"pytest {len(pytest)}", "minutes": SETUP["pytest"] + m})
    demo_m = 1.5 + sum(float(secs.get(f, 60)) for f in demo) / 60
    demo_g = [{"name": "demo 1", "files": " ".join(sorted(demo)), "selftest": False, "minutes": round(demo_m, 1)}]
    jobs.append({"kind": "demo", "name": "demo 1", "minutes": SETUP["demo"] + demo_m})

    # real app: whole tests + PC check / Heavy / tour pieces by line
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_real_app
    ra = lt.get("real_app", {})
    pcc = lt.get("pcc_linux", {})
    req = lt.get("requires", {})
    split = lt.get("real_app_split", {})
    real = [(k, ra.get(k, REAL_DEFAULT) / 60) for k in ci_real_app.TESTS
            if k not in REAL_PCC and not any(x.split("~")[0] == k for x in split)]
    real += [(k, v / 60) for k, v in split.items()]
    full = full_lines()
    heavy = heavy_lines()
    pieces = []          # (name, minutes, {"pcc": mode, "ids": [...], "sets": [...]})

    def cut(mode: str, ids: list[str], order: list[str], fixed: float):
        work = [(i, pcc.get(i, LINE_DEFAULT) / 60) for i in ids]
        cap = max(0.5, target - SETUP["real"] - PCC_START - fixed)
        for b in pack(work, cap):
            got = [i for i, _ in b]
            need = with_requires(got, order, req)
            extra = sum(pcc.get(i, LINE_DEFAULT) / 60 for i in need if i not in got)
            pieces.append((f"{mode} {len(pieces) + 1}", sum(m for _, m in b) + extra + PCC_START,
                           {"pcc": mode, "ids": need}))

    cut("full", full, full, 0.1)
    cut("heavy", [i for i in heavy if i != "heavy.scene"], heavy, pcc.get("heavy.scene", 30) / 60)
    tour_sets = lt.get("tour_sets", {})
    stops = [i for i in tour_sets]
    # a tour piece takes whole sets where it can (a set's stops share its project, built once per piece); a set with
    # more work than a piece holds (the crane: 61 stops) is cut into chunks, each piece building it again
    set_work = {}
    for i in stops:
        set_work.setdefault(tour_sets[i], []).append(i)
    per_set_build = pcc.get("tour.build", 240) / max(1, len(set_work)) / 60
    cap = max(0.5, target - SETUP["real"] - PCC_START - 0.3)
    chunks = []
    for s_, v in set_work.items():
        work = [(i, pcc.get(i, LINE_DEFAULT) / 60) for i in v]
        for k, b in enumerate(pack(work, cap / 2) if sum(m for _, m in work) > cap / 2 else [work]):
            chunks.append((f"{s_}#{k}", sum(m for _, m in b) + per_set_build, [i for i, _ in b]))
    stops_of = {name: ids for name, _m, ids in chunks}
    for b in pack([(n, m) for n, m, _ in chunks], cap):
        ids = [i for i in stops if any(i in stops_of[n] for n, _ in b)]
        sets = sorted({tour_sets[i] for i in ids})
        pieces.append((f"tour {len(pieces) + 1}", sum(m for _, m in b) + PCC_START,
                       {"pcc": "tour", "ids": ["tour.build"] + ids, "sets": sets}))
    realapp = []
    piece_of = {name: extra for name, _m, extra in pieces}
    for b in pack(real + [(n, m) for n, m, _ in pieces], max(0.5, target - SETUP["real"])):
        tests = [n for n, _ in b if n not in piece_of]
        pcs = [piece_of[n] for n, _ in b if n in piece_of]
        m = sum(x for _, x in b)
        name = f"r{len(realapp) + 1}"
        realapp.append({"name": name, "tests": ",".join(tests), "pcc": json.dumps(pcs) if pcs else "",
                        "minutes": round(m, 1)})
        jobs.append({"kind": "real", "name": name, "minutes": SETUP["real"] + m})

    # Windows: u, i, p pieces (Full lines minus the Linux-only ones), b pieces (Heavy)
    import ci_pccheck_lines
    win = lt.get("pcc_windows", {})
    wfull = [i for i in full if i not in ci_pccheck_lines.WINDOWS_SKIPS]
    windows = [{"name": "u", "part": "u", "what": "the in-app update", "only": "", "minutes": WIN_UPDATE},
               {"name": "i", "part": "i", "what": "install, repair, icons, toolbox W2/W3, self-test, uninstall",
                "only": "", "minutes": WIN_INSTALL}]
    wcap = max(0.5, win_target - SETUP["win"] - SETUP["win_install"] - PCC_START)
    for b in pack([(i, win.get(i, LINE_DEFAULT) / 60) for i in wfull], wcap):
        need = with_requires([i for i, _ in b], wfull, req)
        m = sum(win.get(i, LINE_DEFAULT) / 60 for i in need) + SETUP["win_install"] + PCC_START
        windows.append({"name": f"p{len(windows) - 1}", "part": "p", "what": f"PC check Full, {len(need)} lines",
                        "only": ",".join(need), "minutes": round(m, 1)})
    hv = [i for i in heavy if i != "heavy.scene"]
    for b in pack([(i, win.get(i, LINE_DEFAULT) / 60) for i in hv], wcap):
        need = with_requires([i for i, _ in b], heavy, req)
        m = sum(win.get(i, LINE_DEFAULT) / 60 for i in need) + SETUP["win_install"] + PCC_START
        windows.append({"name": f"b{sum(1 for w in windows if w['part'] == 'b') + 1}", "part": "b",
                        "what": f"PC check Heavy (scaled down), {len(need)} lines", "only": ",".join(need),
                        "minutes": round(m, 1)})
    for w in windows:
        jobs.append({"kind": "win", "name": "windows " + w["name"], "minutes": SETUP["win"] + w["minutes"]})
    return {"target": target, "pytest": ci_groups.slowest_first(pytest), "demo": demo_g,
            "realapp": ci_groups.slowest_first(realapp), "windows": windows, "jobs": jobs}


def capped(target: float, times: dict | None = None, lt: dict | None = None) -> tuple[dict, dict]:
    """What if (task 0583's build task 2): every single test, PC-check line and stop longer than ``target`` minutes of
    work were cut or trimmed to it – the times as if, for ``plan(target, times, lt)``."""
    import copy
    times = copy.deepcopy(ci_groups.load_times() if times is None else times)
    lt = copy.deepcopy(load() if lt is None else lt)
    cap = target * 60
    for k in ("real_app", "pcc_linux", "pcc_windows"):
        lt[k] = {i: min(v, cap - (SETUP["real"] + PCC_START) * 60) for i, v in lt.get(k, {}).items()}
    lt["pytest_big"] = {i: min(v, cap - 60) for i, v in lt.get("pytest_big", {}).items()}
    for f, v in list(times.get("pytest_files", {}).items()):
        times["pytest_files"][f] = v       # files are cut by test anyway
    # a real-app test longer than the cap is taken as cut into pieces: one item per piece
    extra = {}
    for k, v in load().get("real_app", {}).items():
        if v > cap - (SETUP["real"]) * 60:
            n = math.ceil(v / (cap - SETUP["real"] * 60))
            for i in range(n):
                extra[f"{k}~{i + 1}"] = v / n
    lt["real_app_split"] = extra
    return times, lt


def summary(p: dict) -> dict:
    lin = [j for j in p["jobs"] if j["kind"] != "win"]
    win = [j for j in p["jobs"] if j["kind"] == "win"]
    longest_lin = max(j["minutes"] for j in lin)
    longest_win = max(j["minutes"] for j in win)
    wall = PRECHECK + max(longest_lin, BUILD + longest_win)
    return {"target": p["target"], "jobs": len(p["jobs"]) + 2, "linux_jobs": len(lin), "windows_jobs": len(win),
            "longest_linux": round(longest_lin, 1), "longest_windows": round(longest_win, 1),
            "wall": round(wall, 1), "linux_min": round(sum(j["minutes"] for j in lin) + PRECHECK + BUILD),
            "windows_min": round(sum(j["minutes"] for j in win)),
            "longest": max(p["jobs"], key=lambda j: j["minutes"] + (BUILD if j["kind"] == "win" else 0))["name"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=float, help="minutes of work per job")
    ap.add_argument("--win-target", type=float, help="the Windows jobs' target (default: --target)")
    ap.add_argument("--if-cut", action="store_true", help="as if every single test / line longer than the target "
                    "were cut to it (the long ones need a change of the test: build task 2)")
    ap.add_argument("--json", action="store_true", help="the matrices as JSON (one line)")
    ap.add_argument("--show", action="store_true", help="every job of the layout")
    a = ap.parse_args(argv)
    if a.target is None:
        print(f"{'target':>6} {'jobs':>5} {'linux':>5} {'win':>4} {'longest L':>9} {'longest W':>9} {'wall':>6} "
              f"{'Linux min':>9} {'Win min':>7}  longest job")
        for t in (30, 16, 12, 9, 7, 6, 5, 4, 3):
            s = summary(plan(t, *capped(t)) if a.if_cut else plan(t))
            print(f"{t:6} {s['jobs']:5} {s['linux_jobs']:5} {s['windows_jobs']:4} {s['longest_linux']:9} "
                  f"{s['longest_windows']:9} {s['wall']:6} {s['linux_min']:9} {s['windows_min']:7}  {s['longest']}")
        return 0
    p = plan(a.target, *capped(a.target), win_target=a.win_target) if a.if_cut else plan(a.target, win_target=a.win_target)
    if a.json:
        print(json.dumps({k: p[k] for k in ("pytest", "demo", "realapp", "windows")}))
    if a.show:
        for j in sorted(p["jobs"], key=lambda j: -j["minutes"]):
            print(f"{j['minutes']:6.1f}  {j['kind']:6} {j['name']}")
        print(json.dumps(summary(p)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
