"""Task 0583: where the time goes. Reads tasks/0583/data/jobs_*.json (fetch_jobs.py) and prints, per kind of job,
the set-up steps vs. the test step, the queue wait, and the run's wall time; only runs whose jobs all ran (full
runs and catch-ups; mode read from the verdict job's name and the job count)."""
import glob, json, os, statistics as st, sys
from datetime import datetime

D = os.path.join(os.path.dirname(__file__), "data")


def t(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ") if s else None


def mins(a, b):
    return (t(b) - t(a)).total_seconds() / 60 if a and b else None


def kind(name):
    if name.startswith("Linux - test suite demo"): return "demo"
    if name.startswith("Linux - test suite"): return "pytest"
    if name.startswith("Linux - real app"): return "realapp:" + name.split("real app ")[1]
    if name.startswith("Windows - install A"): return "winA"
    if name.startswith("Windows - install B"): return "winB"
    if name.startswith("Build"): return "build"
    if name.startswith("Precheck"): return "precheck"
    if name.startswith("Tests - verdict"): return "verdict"
    return name[:30]


TEST_STEP = ("Test suite (pytest", "Real-app tests", "Part ", "Make the demo")


def main():
    runs = []
    for p in sorted(glob.glob(os.path.join(D, "jobs_*.json"))):
        r = json.load(open(p))
        verdict = [j for j in r["jobs"] if j["name"].startswith("Tests - verdict")]
        vname = verdict[0]["name"] if verdict else ""
        ran = [j for j in r["jobs"] if j["started"] and j["conclusion"] == "success"
               and any(s["name"].startswith(TEST_STEP) and s["conclusion"] == "success" for s in j["steps"])]
        mode = "full" if vname == "Tests - verdict" else vname.replace("Tests - verdict", "").strip(" ()")
        r["mode"], r["ran"] = mode, ran
        runs.append(r)
    full = [r for r in runs if r["mode"] in ("full", "catch-up") and len(r["ran"]) >= 15]
    print(f"{len(runs)} runs read, {len(full)} with >=15 test jobs that ran (full / catch-up)\n")
    per = {}
    for r in full:
        pre = [j for j in r["jobs"] if j["name"].startswith("Precheck")][0]
        for j in r["ran"]:
            k = kind(j["name"])
            setup = test = 0.0
            seen_test = False
            after = 0.0
            for s in j["steps"]:
                m = mins(s["started"], s["completed"]) or 0.0
                if s["name"].startswith(TEST_STEP):
                    test += m; seen_test = True
                elif not seen_test:
                    setup += m
                else:
                    after += m
            per.setdefault(k, []).append({"run": r["id"], "total": mins(j["started"], j["completed"]),
                                          "setup": setup, "test": test, "after": after,
                                          "wait": mins(pre["completed"], j["started"]), "runner": j["runner"]})
    print(f"{'job':28} {'n':>3} {'total':>6} {'setup':>6} {'test':>6} {'after':>6} {'wait':>6} (median minutes; max total)")
    for k in sorted(per, key=lambda k: -st.median([x['total'] for x in per[k]])):
        xs = per[k]
        med = lambda f: st.median([x[f] for x in xs if x[f] is not None])
        print(f"{k:28} {len(xs):3} {med('total'):6.1f} {med('setup'):6.1f} {med('test'):6.1f} {med('after'):6.1f} "
              f"{med('wait'):6.1f}  max {max(x['total'] for x in xs):5.1f}")
    print("\nruns: id, mode, jobs ran, wall (precheck start -> last test job end), longest job")
    for r in full:
        pre = [j for j in r["jobs"] if j["name"].startswith("Precheck")][0]
        end = max(r["ran"], key=lambda j: t(j["completed"]))
        lj = max(r["ran"], key=lambda j: mins(j["started"], j["completed"]))
        print(f"  {r['id']} {r['mode']:9} {len(r['ran']):3} {mins(pre['started'], end['completed']):6.1f}  "
              f"{lj['name'][:40]} {mins(lj['started'], lj['completed']):.1f}  {r['branch'][:30]}")
    json.dump(per, open(os.path.join(os.path.dirname(__file__), "per_job.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
