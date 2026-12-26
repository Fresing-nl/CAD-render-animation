"""Task 0770, part 1: the job-minutes of December's test runs and what they would cost in a private repository.

    python3 tasks/0770/minutes.py --fetch <folder>     # the runs of tests.yml from 1 Dec to today + every job (gh api)
    python3 tasks/0770/minutes.py <folder>             # the tables (reads <folder>/runs_dec.json + jobs_dec.json)

A job's minutes: from its start on a runner to its end (GitHub's ``started_at`` / ``completed_at``); a job that never
got a runner counts 0. **Billed** minutes: GitHub rounds every job up to a whole minute (actions-runner-pricing.md,
"rounds the minutes and partial minutes each job uses up to the nearest whole minute"). Every attempt counts (a
re-run of failed jobs is billed again). Linux and Windows apart (other prices). The run's mode as tools/ci_usage.py
reads it (full, lane, catch-up, docs, reuse …).

Prices: tasks/0770/SIZING.md, section "Sources" (GitHub's docs, read 21 Dec 2026).
"""

from __future__ import annotations

import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import ci_usage  # noqa: E402

REPO = "Fresing-nl/CAD-render-animation"
# USD per minute (GitHub docs, read 21 Dec 2026): standard runners in a private repository are 2-core; the 4-core
# runners this public repository gets free are "larger runners" there.
PRICE = {"std": {"linux": 0.006, "windows": 0.010}, "4core": {"linux": 0.012, "windows": 0.022}}
INCLUDED_USD = {"Free / Pro / Team": (12, 18, 18), "Enterprise Cloud": 300}
ENTERPRISE_INCLUDED = 300.0


def gh(path: str):
    for n in range(4):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        time.sleep(3 * (n + 1))
    raise RuntimeError(r.stderr)


def fetch(folder: str, days: int) -> None:
    import concurrent.futures as cf
    os.makedirs(folder, exist_ok=True)
    runs = []
    for d in range(1, days + 1):
        page = 1
        while True:
            b = gh(f"repos/{REPO}/actions/workflows/tests.yml/runs?per_page=100&page={page}&created=2026-12-{d:02d}")
            runs += b.get("workflow_runs", [])
            if len(b.get("workflow_runs", [])) < 100:
                break
            page += 1
    keep = ("id", "created_at", "updated_at", "head_branch", "conclusion", "event", "run_attempt")
    json.dump([{k: x.get(k) for k in keep} | {"msg": (x.get("head_commit") or {}).get("message", "")[:200]}
               for x in runs], open(os.path.join(folder, "runs_dec.json"), "w"))

    def jobs(rid):
        js, jp = [], 1
        while True:
            b = gh(f"repos/{REPO}/actions/runs/{rid}/jobs?per_page=50&page={jp}&filter=all")["jobs"]
            js += b
            if len(b) < 50:
                break
            jp += 1
        return [{"name": j["name"], "created": j.get("created_at"), "started": j.get("started_at"),
                 "completed": j.get("completed_at"), "conclusion": j.get("conclusion"), "status": j.get("status"),
                 "labels": j.get("labels", []), "runner": j.get("runner_name") or "", "attempt": j.get("run_attempt")}
                for j in js]
    with cf.ThreadPoolExecutor(6) as ex:
        got = dict(zip([str(r["id"]) for r in runs], ex.map(jobs, [r["id"] for r in runs])))
    json.dump(got, open(os.path.join(folder, "jobs_dec.json"), "w"))


def os_of(j: dict) -> str:
    lab = " ".join(j.get("labels") or []).lower() + " " + j["name"].lower()
    return "windows" if "windows" in lab else "linux"


def job_minutes(j: dict) -> float:
    c, s, e = ci_usage.span(dict(j, runner=j.get("runner", "")))
    if not s or not e:
        return 0.0
    return max(0.0, (e - s).total_seconds() / 60)


def tables(folder: str) -> dict:
    runs = json.load(open(os.path.join(folder, "runs_dec.json")))
    jobs = json.load(open(os.path.join(folder, "jobs_dec.json")))
    per_run, per_day = [], defaultdict(lambda: defaultdict(float))
    for r in runs:
        js = jobs.get(str(r["id"]), [])
        # the mode from the latest attempt of each job (as ci_usage reads it)
        latest = {}
        for j in js:
            if j["name"] not in latest or (j.get("attempt") or 0) >= (latest[j["name"]].get("attempt") or 0):
                latest[j["name"]] = j
        mode = ci_usage.mode_of({"jobs": list(latest.values()), "conclusion": r.get("conclusion")})
        m = {"linux": 0.0, "windows": 0.0}
        b = {"linux": 0, "windows": 0}
        n = Counter()
        for j in js:
            mins = job_minutes(j)
            if mins <= 0:
                continue
            o = os_of(j)
            m[o] += mins
            b[o] += math.ceil(mins)
            n[o] += 1
        day = r["created_at"][:10]
        per_run.append({"id": r["id"], "day": day, "mode": mode, "raw": m, "billed": b, "jobs": n})
        for o in ("linux", "windows"):
            per_day[day]["raw_" + o] += m[o]
            per_day[day]["billed_" + o] += b[o]
        per_day[day]["runs"] += 1
    return {"runs": per_run, "days": {d: dict(v) for d, v in sorted(per_day.items())}}


def cost(billed_linux: float, billed_windows: float, kind: str) -> float:
    return billed_linux * PRICE[kind]["linux"] + billed_windows * PRICE[kind]["windows"]


ERA = "2026-12-11"   # task 0583d: from this day a full run is ~150 short jobs (before: ~24-50 longer ones)


def report(folder: str) -> None:
    t = tables(folder)
    for label, keep in (("All of December so far", lambda d: True),
                        (f"Since {ERA} (today's layout: ~150 jobs a full run)", lambda d: d >= ERA)):
        runs = [r for r in t["runs"] if keep(r["day"])]
        days = {d: v for d, v in t["days"].items() if keep(d)}
        print(f"=== {label}: {len(runs)} runs of tests.yml, {min(days)} … {max(days)}\n")
        section(runs, days)
        print()


def section(runs: list, days: dict) -> None:
    print("Per run, by mode (billed minutes = every job rounded up to a whole minute; all attempts):")
    print(f"{'mode':<16} {'runs':>5} {'Linux min (median)':>19} {'Windows min (median)':>21} {'jobs (median)':>14}")
    by = defaultdict(list)
    for r in runs:
        by[r["mode"]].append(r)
    for mode, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        lm = statistics.median(r["billed"]["linux"] for r in rs)
        wm = statistics.median(r["billed"]["windows"] for r in rs)
        jn = statistics.median(r["jobs"]["linux"] + r["jobs"]["windows"] for r in rs)
        print(f"{mode:<16} {len(rs):>5} {lm:>19.0f} {wm:>21.0f} {jn:>14.0f}")
    print("\nPer day (billed minutes; cost at the 4-core price | the 2-core standard price, same minutes):")
    for d, v in days.items():
        c4 = cost(v["billed_linux"], v["billed_windows"], "4core")
        c2 = cost(v["billed_linux"], v["billed_windows"], "std")
        print(f"  {d}  runs {v['runs']:>4.0f}  Linux {v['billed_linux']:>7.0f}  Windows {v['billed_windows']:>6.0f}"
              f"  ${c4:>7.2f} | ${c2:>6.2f}")
    active = {d: v for d, v in days.items() if v["runs"] >= 20}
    order = sorted(active.items(), key=lambda kv: kv[1]["billed_linux"] + kv[1]["billed_windows"])
    (md, med), (bd, busy) = order[len(order) // 2], order[-1]
    print(f"\nDays with 20+ runs: {len(active)}; a normal (median) day {md}: Linux {med['billed_linux']:.0f}, "
          f"Windows {med['billed_windows']:.0f} min (${cost(med['billed_linux'], med['billed_windows'], '4core'):.0f}"
          f" at 4-core prices); the busiest {bd}: Linux {busy['billed_linux']:.0f}, Windows "
          f"{busy['billed_windows']:.0f} min (${cost(busy['billed_linux'], busy['billed_windows'], '4core'):.0f})")
    tot_l = sum(v["billed_linux"] for v in active.values())
    tot_w = sum(v["billed_windows"] for v in active.values())
    print(f"The {len(active)} working days together: Linux {tot_l:.0f}, Windows {tot_w:.0f} billed minutes")
    per_month = {k: v * 30 / max(1, len(active)) for k, v in (("linux", tot_l), ("windows", tot_w))}
    for kind, what in (("4core", "the same 4-core runners (larger runners)"), ("std", "2-core standard runners")):
        c = cost(per_month["linux"], per_month["windows"], kind)
        print(f"30 such days on {what}: ${c:,.0f}; after the Enterprise plan's included ${ENTERPRISE_INCLUDED:.0f}: "
              f"${max(0.0, c - ENTERPRISE_INCLUDED):,.0f}")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--fetch":
        fetch(argv[1], int(argv[2]) if len(argv) > 2 else 21)
        return 0
    report(argv[0] if argv else os.path.dirname(os.path.abspath(__file__)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
