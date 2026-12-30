"""Task 1022: a piece that runs out of time is no red – what it finished counts, two new pieces do the rest.

30 Dec 2026: GitHub's machines differ by 1 : 2 in speed. A test piece on a slow one ran into its job's limit, was ended
"cancelled", and a merge train of six finished tasks was red though no test had failed. Now a piece looks at the clock:

  * ``STOP_MIN`` minutes after its job began (earlier where something runs after the tests) it stops what still runs and
    begins nothing new. The test files / real-app tests / PC-check lines it finished count as always; a failure is red at
    once. What is left goes into a small file (``hand_over``), which the job stores as ``left-<t|r>-<piece>-<attempt>``.
  * The job "What is left over" reads those files (``--plan``) and starts the rest in NEW pieces – two or more – on other
    machines ("Linux - test suite rest 1", "Linux - real app rest 1" …). It only runs when a piece handed something over.
  * In those (``FR_ROUND`` = 2) nothing is handed over again. A single test that ran for ``HANG_MIN`` minutes (or 4 x its
    recorded time) without an end is a fault, and it is named (``FAILED tests/test_x.py::test_y - did not end …``). Anything else that has no time
    there says ``OUT OF TIME``: the merge train takes that as a slow machine, not as a task's fault.

The run is green only when every handed-over piece is among those the rest was planned from (tests.yml, the verdict).
The Windows pieces and the demo piece have no such clock: they are planned with more room, and the train runs a stopped
one again.

    python tools/ci_rest.py --plan --run <run id>       # in the job "What is left over": writes suite= and realapp=
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

STOP_BEFORE_MIN = 4.0          # so long before the job's own limit the tests stop: results are written and stored after it
LAST_START_MIN = 4.0           # so long before that stop nothing new begins, unless it is known to be short
SLOW = 2.0                     # a machine may be this much slower than the recorded times
HANG_MIN = 8.0                 # one single test that runs this long hangs (the longest one takes ~4 min, ~7 on a slow machine)
KNOWN_HANG_MIN = 5.0           # one with a recorded time: at least so long, and 4 x that time (a slow machine: up to 2 x)
REST_MIN = 6.0                 # planned minutes of a new piece, at most
STOOD_MIN = 2.0                # a file stopped in a test it had been in for so long is a new piece of its own
SOFT_MIN = 2.0                 # so long before the stop a piece of the PC check is asked to end after its line
LEFT = "left.json"
OUT_OF_TIME = "OUT OF TIME "
NAME = re.compile(r"left-(?P<kind>[tr])-(?P<piece>[\w.-]+)-(?P<attempt>\d+)\Z")


class Clock:
    """When this piece stops. ``on`` False (a chat machine, a job that has no clock): never."""

    def __init__(self, env=os.environ, now=time.time):
        self.now = now
        self.to, self.round = env.get("FR_LEFT_TO", ""), 2 if env.get("FR_ROUND") == "2" else 1
        self.piece = env.get("FR_PIECE", "")
        try:
            start, limit = float(env["JOB_T0"]), float(env["FR_JOB_MIN"])
            self.stop = start + (limit - STOP_BEFORE_MIN - float(env.get("FR_AFTER_MIN") or 0)) * 60
            self.on = bool(self.to)
        except (KeyError, ValueError):
            self.stop, self.on = 0.0, False

    def left(self) -> float:
        """Seconds until the stop."""
        return self.stop - self.now() if self.on else float("inf")

    def may_start(self, secs: float = 0.0) -> bool:
        """Is there time for something that took ``secs`` when it was recorded (0 = not known)?"""
        return self.left() > (min(LAST_START_MIN * 60, secs * SLOW + 5) if secs else LAST_START_MIN * 60)


def hand_over(clock: Clock, kind: str, items: list[dict], env=os.environ) -> None:
    """Write what this piece did not finish, for the job "What is left over", and tell the job there is something."""
    os.makedirs(clock.to, exist_ok=True)
    with open(os.path.join(clock.to, LEFT), "w", encoding="utf-8") as fh:
        json.dump({"kind": kind, "piece": clock.piece, "items": items}, fh, ensure_ascii=False)
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"left={clock.piece or 'yes'}\n")
    names = ", ".join(i.get("file") or i.get("key") or f"{len(i.get('ids', ()))} lines" for i in items)
    print(f"\nThe time of this piece is over (a slow machine): what it finished counts, new pieces do the rest: {names}",
          flush=True)
    if env.get("GITHUB_STEP_SUMMARY"):
        with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(f"⏳ Out of time on a slow machine – handed over to new pieces: {names}\n\n")


def hangs(secs: float, known: float = 0.0) -> bool:
    """Has one single test run so long that it hangs? ``known``: its recorded seconds (0 = none)."""
    return secs >= max(HANG_MIN * 60, 1.7 * known) or bool(known) and secs >= max(KNOWN_HANG_MIN * 60, 4 * known)


def over_words(name: str, secs: float, at: str = "") -> str:
    """The line of something a NEW piece had no time for either."""
    return (f"{OUT_OF_TIME}{name}" + (f" - {secs / 60:.0f} min" if secs else " - not begun") + (f", in {at}" if at else ""))


def out_of_time(log: str) -> list[str]:
    """The names behind ``OUT OF TIME`` in a job's log (its lines begin with GitHub's time stamp or not)."""
    return list(dict.fromkeys(re.findall(rf"(?m)^(?:\S+Z )?{OUT_OF_TIME}(\S+)", log)))


# ------------------------------------------------------------------------------------------------ the rest's plan

def newest(names) -> dict[tuple[str, str], str]:
    """{(kind, piece): its artifact of the newest attempt}"""
    best: dict[tuple[str, str], tuple[int, str]] = {}
    for n in names:
        m = NAME.match(n)
        if m:
            k = (m["kind"], m["piece"])
            best[k] = max(best.get(k, (0, "")), (int(m["attempt"]), n))
    return {k: n for k, (_a, n) in best.items()}


def plan_suite(items: list[dict], times: dict | None = None) -> list[dict]:
    """The new pieces of the test suite: at least two when there are two files. Two files at a time; one that measures
    time, or had been running for long, is a piece of its own. The files a piece had begun come first: a test that hangs
    then has the most time to show it."""
    import ci_groups
    import ci_layout
    if times is None:
        t = ci_groups.load_times()
        times = ci_layout.usual(t.get("pytest_files", {}), t.get("pytest_history", {}))
    todo: dict[str, dict] = {}
    for it in items:                                  # a file cut into pieces may come from two of them
        f, s = it["file"], it.get("shard")
        if f in todo and s and todo[f].get("shard"):
            todo[f]["shard"] = dict(s, i=sorted({*todo[f]["shard"]["i"], *s["i"]}))
            todo[f]["secs"] = max(todo[f]["secs"], it.get("secs", 0.0))
        elif f not in todo:
            todo[f] = {"file": f, "shard": dict(s, i=list(s["i"])) if s else None, "secs": it.get("secs", 0.0)}
        else:                                         # once whole, once a part of it: whole
            todo[f]["shard"] = None
    stood = {it["file"]: max((x.get("at_secs", 0.0) for x in items if x["file"] == it["file"])) for it in items}
    lone, rest = [], []
    for f, it in sorted(todo.items()):
        share = len(it["shard"]["i"]) / int(it["shard"]["k"]) if it["shard"] else 1.0
        m = max(float(times.get(f, ci_groups.NEW_FILE_SECS)) * share, it["secs"] / 2, 10.0) / 60
        (lone if it["secs"] >= REST_MIN * 60 or stood[f] >= STOOD_MIN * 60 or m > REST_MIN or ci_layout.plain_reason(f) else rest).append((f, m))
    cap = REST_MIN * ci_layout.DUO_SPEEDUP
    bins = [(1, b) for b in ci_layout.pack(lone, REST_MIN)]
    two = ci_layout.pack(rest, cap, floor_jobs=max(1, 2 - len(bins)))
    while any(len(b) > 1 and ci_layout._pytest_minutes([m for _, m in b], ci_layout.DUO_WORKERS) > REST_MIN + 0.5 for b in two):
        two = ci_layout.pack(rest, cap, floor_jobs=len(two) + 1)      # each of the two at a time must fit, not only the sum
    bins += [(ci_layout.DUO_WORKERS, b) for b in two]
    out = []
    for workers, b in bins:
        fs = [f for f, _ in sorted(b, key=lambda x: (not stood[x[0]], -x[1], x[0]))]
        shards = {f: todo[f]["shard"] for f in fs if todo[f]["shard"]}
        minutes = round(ci_layout._pytest_minutes([m for _, m in b], workers), 1)
        out.append({"files": " ".join(fs), "shards": json.dumps(shards, sort_keys=True) if shards else "", "selftest": False,
                    "xdist": workers > 1, "workers": workers, "minutes": minutes, "round": "2",
                    "skips": max(1, len(set(fs) & ci_groups.SKIPS_ON_GITHUB)),
                    "timeout": ci_layout.timeout(ci_layout.SETUP["pytest"] + minutes)})
    for n, g in enumerate(out, 1):
        g["name"], g["label"] = f"rest{n}", f"rest {n}"
    return out


def plan_real(items: list[dict], lt: dict | None = None) -> list[dict]:
    """The new pieces of the real app: a test alone in its piece when it had begun, else packed; what is left of the PC
    check, its Heavy part and the test tour put together and packed again, each at least two pieces."""
    import ci_layout
    lt = ci_layout.load() if lt is None else lt
    ra, lin = lt.get("real_app", {}), lt.get("pcc_linux", {})
    keys = {i["key"]: i for i in items if i.get("key")}
    lone = [k for k, i in keys.items() if i.get("secs")]
    mins = lambda k: float(ra.get(k, ci_layout.REAL_DEFAULT)) / 60  # noqa: E731
    bins = [([k], []) for k in sorted(lone)]
    bins += [([k for k, _ in b], []) for b in ci_layout.pack([(k, mins(k)) for k in sorted(keys) if k not in lone], REST_MIN)]
    req = ci_layout.requires()
    orders = {"full": ci_layout.lines("F"), "heavy": ci_layout.lines("H")}
    stops = dict(ci_layout.tour_stops())
    left: dict[str, list] = {}
    for it in (i for i in items if i.get("ids")):
        left.setdefault(it["pcc"], []).extend(i for i in it["ids"] if i not in left.get(it["pcc"], ()))
    line = lambda i: float(lin.get(i, ci_layout.LINE_DEFAULT)) / 60  # noqa: E731
    parts = []                                        # (minutes, the piece's words for ci_real_app.py)
    for kind, ids in left.items():
        order = orders.get(kind) or list(stops)
        ids = [i for i in order if i in ids] + [i for i in ids if i not in order]
        work, of = [(i, line(i)) for i in ids], {i: [i] for i in ids}
        if kind == "tour":                            # a set's stops share its project: together, a long set in parts
            build = line("tour.build") / max(1, len(set(stops.values())))
            work, of = [], {}
            for name in dict.fromkeys(stops.get(i, "") for i in ids):
                own = [(i, line(i)) for i in ids if stops.get(i, "") == name]
                apart = tuple(p for p in ci_layout.TOUR_APART if {*p} <= {i for i, _ in own})
                for k, b in enumerate(ci_layout.pack(own, REST_MIN / 2, apart=apart)):
                    of[f"{name}#{k}"] = [i for i, _ in b]
                    work.append((f"{name}#{k}", sum(m for _, m in b) + build))
        where = {i: name for name, own in of.items() for i in own}
        apart = tuple((where[a], where[b]) for a, b in ci_layout.TOUR_APART if a in where and b in where) if kind == "tour" else ()
        for b in ci_layout.pack(work, REST_MIN, apart=apart, floor_jobs=2 if sum(m for _, m in work) > REST_MIN / 2 else 1):
            mine = [i for i in ids if i in {x for name, _ in b for x in of[name]}]
            p = {"pcc": kind, "ids": mine, "with": ["tour.build"] if kind == "tour" else ci_layout.with_requires(mine, order, req)}
            if kind == "tour":
                p["sets"] = sorted({stops[i] for i in mine if i in stops})
            parts.append((sum(m for _, m in b) + sum(line(i) for i in p["with"] if kind != "tour") + ci_layout.PCC_START, p))
    few = ci_layout.pack([(str(n), m) for n, (m, _) in enumerate(parts)], REST_MIN + 1, floor_jobs=min(len(parts), max(1, 2 - len(bins))))
    minutes_of = {id(p): m for m, p in parts}
    bins += [([], [parts[int(n)][1] for n, _ in b]) for b in few]
    out = []
    for n, (tests, pcs) in enumerate(bins, 1):
        import ci_real_app
        minutes = round(sum(mins(k) for k in tests) + sum(minutes_of[id(p)] for p in pcs), 1)
        own = max((ci_real_app.LONG_MIN.get(k, 0) for k in tests), default=0)
        out.append({"tests": ",".join(tests), "pcc": json.dumps(pcs) if pcs else "", "minutes": minutes, "round": "2",
                    "what": ", ".join([f"{p['pcc']} ({len(p['ids'])} lines)" for p in pcs] + tests)[:200], "name": f"rest{n}",
                    "timeout": max(ci_layout.timeout(ci_layout.SETUP["real"] + minutes), int(own + 1 + STOP_BEFORE_MIN + 1.5) if own else 0)})
    return out


def the_plan(parts: list[dict]) -> dict:
    """[what ``hand_over`` wrote, one per piece] -> {"suite": [...], "realapp": [...]}, the groups of tests.yml"""
    suite = [i for p in parts if p["kind"] == "t" for i in p["items"]]
    real = [i for p in parts if p["kind"] == "r" for i in p["items"]]
    return {"suite": plan_suite(suite) if suite else [], "realapp": plan_real(real) if real else []}


# ------------------------------------------------------------------------------------------------ the job

def _artifacts(run: str) -> list[dict]:
    import test_reach
    out, page = [], 1
    while True:
        got = test_reach.api(f"repos/{test_reach.REPO}/actions/runs/{run}/artifacts?per_page=100&page={page}")["artifacts"]
        out += got
        if len(got) < 100:
            return out
        page += 1


def cmd_plan(run: str, env=os.environ, sleep=time.sleep) -> int:
    import test_reach
    said = env.get("FR_LEFT", "").split()              # pieces that said they hand something over
    for _ in range(12):                                # GitHub's list can be some seconds behind
        every = {a["name"]: a for a in _artifacts(run)}
        there = {piece for _kind, piece in newest(every)}
        if there.issuperset(said):
            break
        sleep(5)
    else:
        print(f"::error title=What is left over::not stored: what {', '.join(sorted(set(said) - there))} handed over")
        return 1
    names = sorted(newest(every).values())
    parts = []
    for n in names:
        parts.append(json.loads(test_reach.download(every[n]["id"])[LEFT]))
    p = the_plan(parts)
    if parts and not (p["suite"] or p["realapp"]):
        print("::error title=What is left over::a piece handed over nothing that can be run")
        return 1
    for n, part in zip(names, parts):
        print(f"{n}: " + ", ".join(i.get("file") or i.get("key") or " ".join(i["ids"]) for i in part["items"]))
    for g in p["suite"]:
        print(f"-> Linux - test suite {g['label']}: ~{g['minutes']} min: {g['files']}")
    for g in p["realapp"]:
        print(f"-> Linux - real app {g['name']}: ~{g['minutes']} min: {g['what']}")
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"suite={json.dumps(p['suite'])}\nrealapp={json.dumps(p['realapp'])}\ntaken={' '.join(names)}\n")
    if env.get("GITHUB_STEP_SUMMARY") and names:
        with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(f"⏳ {len(names)} piece(s) had no time to finish: {len(p['suite']) + len(p['realapp'])} new pieces do the rest\n")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", action="store_true", help="the new pieces for what this run's pieces handed over")
    ap.add_argument("--run", default=os.environ.get("GITHUB_RUN_ID", ""))
    a = ap.parse_args(argv)
    if not a.plan or not re.fullmatch(r"\d+", a.run):
        ap.error("--plan --run <run id>")
    return cmd_plan(a.run)


if __name__ == "__main__":
    sys.exit(main())
