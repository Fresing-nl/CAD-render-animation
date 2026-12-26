"""Task 0583: sum up a trial run (or any run) fetched by fetch_jobs.py.

python3 tasks/0583/trial_summary.py <run id>  -> wall time, longest job, runner minutes, set-up per kind, waves,
                                                 every job with its minutes and its planned minutes (from its summary
                                                 line "(planned N)" is not in the API: the plan is re-made from the
                                                 commit's tools/ci_layout.py when --plan <json> is given)
"""
import json, os, sys
from datetime import datetime

DATA = os.path.join(os.path.dirname(__file__), "data")


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def kind(name):
    n = name.lower()
    if n.startswith("windows") or "windows -" in n:
        return "windows"
    if "real app" in n:
        return "realapp"
    if "demo" in n:
        return "demo"
    if "pytest" in n or "test suite" in n or "xdist" in n:
        return "pytest"
    if "build" in n:
        return "build"
    return "other"


def first_test_step(j):
    for s in j["steps"]:
        nm = s["name"].lower()
        if any(w in nm for w in ("test suite (pytest", "real-app tests", "part ", "make the demo", "pytest", "build (")):
            return t(s["started"])
    return None


def main(run, plan=None):
    d = json.load(open(os.path.join(DATA, f"jobs_{run}.json")))
    created = t(d["created"])
    jobs = [j for j in d["jobs"] if j["started"] and j["completed"] and j["conclusion"] != "skipped"]
    end = max(t(j["completed"]) for j in jobs)
    print(f"run {run} ({d['branch']}): {len(jobs)} jobs, wall {(end - created).total_seconds() / 60:.1f} min "
          f"(created {d['created'][11:19]} -> last job {end.isoformat()[11:19]})")
    mins = {}
    rows = []
    for j in jobs:
        a, b = t(j["started"]), t(j["completed"])
        m = (b - a).total_seconds() / 60
        k = kind(j["name"])
        mins[k] = mins.get(k, 0) + m
        f = first_test_step(j)
        setup = (f - a).total_seconds() / 60 if f else None
        rows.append((m, j["name"], k, setup, (a - created).total_seconds() / 60, j["conclusion"]))
    rows.sort(reverse=True)
    print("runner minutes: " + ", ".join(f"{k} {v:.0f}" for k, v in sorted(mins.items())) +
          f"; total {sum(mins.values()):.0f}")
    for k in sorted(mins):
        s = [r[3] for r in rows if r[2] == k and r[3] is not None]
        if s:
            s.sort()
            print(f"  set-up before the tests, {k}: median {s[len(s) // 2]:.2f} min (min {s[0]:.2f}, max {s[-1]:.2f})")
    print(f"{'minutes':>7} {'start':>6} {'setup':>6}  job")
    for m, name, k, setup, start, concl in rows:
        print(f"{m:7.1f} {start:6.1f} {setup if setup is not None else 0:6.2f}  {name}{'' if concl == 'success' else '  [' + concl + ']'}")


if __name__ == "__main__":
    main(int(sys.argv[1]))
