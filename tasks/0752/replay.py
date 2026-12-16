"""Task 0752: replay a real evening of test runs under several width rules, at 360 and at 500 job slots.

    python3 tasks/0752/replay.py <runs.json> [--from 2026-12-15T20:00] [--until 2026-12-16T00:00]

<runs.json> is what `tools/ci_usage.py --cache <file>` stores (every run of tests.yml with its jobs, GitHub's own times).
Each run arrives when it arrived; its precheck, its body (every job after the precheck that ran: the matrices' pieces,
the build, the assets pack) and its verdict + release chain (single jobs one after another) take the minutes they took
that evening; a job that never ran (held back, then cancelled) takes the median of its name's other runs, else 5 min.
A cancelled run is cut at the moment it was cancelled. GitHub is a pool of SLOTS runners handing them to the jobs that
may start in the order they became startable (no priority). The width of a run is chosen at the end of its precheck by
the rule replayed, from a census built the way GitHub's API shows it (held-back jobs are `queued`) and handed to the
real functions of tools/ci_precheck.py.

Rules: "today" = the census and share of 0.2.573 (held-back jobs count as waiting and busy), "count, WIP_MIN n" = task
0752's census (``census_of``) with share's WIP_MIN n, "full" = every run every job at once.
Out: per rule and pool – branch runs that ran tests (full / lane / catch-up, not on the merge path): median and longest
minutes from arrival to verdict; merge-path runs: the longest any of their jobs waited for a runner once startable, and
their median length. Other repositories' jobs are not in the data (this repository's runs only).
"""

from __future__ import annotations

import argparse
import heapq
import json
import os
import statistics
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import ci_precheck as P  # noqa: E402

STEP = 5                                   # s
OPEN: list[int] = []                       # runs open (arrived, not done) at each step of the last replay
RELEASE = ("Publish the release", "Windows - an installed old version", "Offer the release", "Delete the rehearsal")


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def matrix_of(name: str) -> str | None:
    if name.startswith("Linux - test suite"):
        return "demo" if "demo" in name else "pytest"
    if name.startswith("Linux - real app"):
        return "realapp"
    if name.startswith("Windows - install"):
        return "windows"
    return None


def dur(j) -> float | None:
    s, e = ts(j.get("started")), ts(j.get("completed"))
    if not j.get("runner") or not s or not e or j.get("conclusion") == "skipped":
        return None
    return max(1.0, (e - s).total_seconds())


def runs_of(data, t0, t1):
    medians: dict[str, list[float]] = {}
    for r in data:
        for j in r["jobs"]:
            d = dur(j)
            if d is not None and j.get("conclusion") != "cancelled":
                medians.setdefault(j["name"], []).append(d)
    med = {k: statistics.median(v) for k, v in medians.items()}
    out = []
    for r in data:
        arr = ts(r["created"])
        if not (t0 <= arr < t1):
            continue
        pre = next((j for j in r["jobs"] if j["name"].startswith("Precheck")), None)
        if not pre:
            continue
        body, tail = [], []
        for j in r["jobs"]:
            n = j["name"]
            if j is pre or j.get("conclusion") == "skipped":
                continue
            d = dur(j)
            if d is None:
                if j.get("conclusion") != "cancelled" and j.get("status") == "completed":
                    continue                               # skipped by a needs chain
                d = med.get(n, 300.0)
            if n.startswith("Tests - verdict") or n.startswith(RELEASE):
                tail.append((ts(j["created"]) or arr, d, n))
            else:
                body.append({"name": n, "d": d, "m": matrix_of(n)})
        tail.sort()
        cancel = None
        if r.get("conclusion") == "cancelled":
            ends = [ts(j["completed"]) for j in r["jobs"] if j.get("completed")]
            cancel = max(ends) if ends else arr
        pre_d = dur(pre) or 60.0
        out.append({"id": r["id"], "branch": r["branch"] or "", "event": r["event"], "arr": arr, "pre": pre_d,
                    "body": body, "tail": [d for _, d, _ in tail], "cancel": cancel, "msg": r.get("message", ""),
                    "tests": any(b["m"] for b in body)})
    return sorted(out, key=lambda r: r["arr"])


def claims_of(runs, data_claims):
    """merge path: main, by hand, or a run of a branch whose task held the claim when it arrived (catch-up / full)."""
    import ci_usage as U
    for r in runs:
        mp = r["branch"] == "main" or r["event"] == "workflow_dispatch"
        if not mp:
            task = U.task_of({"message": r["msg"], "branch": r["branch"]})
            for c in data_claims:
                if c["task"] == task and c["claimed"] <= r["arr"] and (c["freed"] is None or r["arr"] < c["freed"]):
                    mp = True
        r["merge"] = mp
        r["claim"] = any(c["claimed"] <= r["arr"] and (c["freed"] is None or r["arr"] < c["freed"])
                         for c in data_claims)


def replay(runs, slots, rule, wip_min=10, reserve=None):
    t = min(r["arr"] for r in runs)
    OPEN.clear()
    T = lambda x: (x - t).total_seconds()
    for r in runs:
        r["s"] = {"state": "new", "jobs": [], "end": None, "tail": list(r["tail"]), "width": None}
    free = slots
    running = []                     # heap of (end time, seq, job)
    queue = []                       # heap of (startable time, seq, job)
    seq = 0
    now = 0.0
    pending = list(runs)
    horizon = max(T(r["arr"]) for r in runs) + 6 * 3600

    def add_job(r, name, d, m, created, startable):
        nonlocal seq
        j = {"run": r, "name": name, "d": d, "m": m, "created": created, "status": "queued", "start": None,
             "startable": startable}
        r["s"]["jobs"].append(j)
        if startable is not None:
            seq += 1
            heapq.heappush(queue, (startable, seq, j))
        return j

    def census(own):
        api_runs = []
        for r in runs:
            st = r["s"]
            if st["state"] in ("new", "done"):
                continue
            jobs = []
            for j in st["jobs"]:
                if j["status"] == "done":
                    continue
                jobs.append({"name": j["name"], "status": "in_progress" if j["status"] == "running" else "queued",
                             "created_at": (t + timedelta(seconds=j["created"])).isoformat()})
            api_runs.append({"repo": P.REPO, "id": r["id"], "branch": r["branch"], "event": r["event"], "jobs": jobs})
        when = t + timedelta(seconds=now)
        claim = {"branch": own["branch"]} if own["merge"] and own["branch"] != "main" else None
        if rule == "today":
            return old_census(api_runs, own["id"], when)
        return P.census_of(api_runs, own["id"], when, claim)

    def width_for(r):
        n = len(r["body"])
        if rule == "full" or not r["tests"]:
            return 0
        c = census(r)
        cl = {"task": "x"} if r["claim"] else None
        if rule == "today":
            return old_share(r["merge"], cl, c["busy"], n, P.slots_seen(c["ceiling"]))
        old = P.WIP_MIN, P.MERGE_RESERVE, P.IDLE_RESERVE
        P.WIP_MIN = wip_min
        if reserve:
            P.MERGE_RESERVE = P.IDLE_RESERVE = reserve
        try:
            return P.share(r["merge"], cl, c["busy"], n, P.slots_seen(c["ceiling"]))
        finally:
            P.WIP_MIN, P.MERGE_RESERVE, P.IDLE_RESERVE = old

    def open_body(r):
        st = r["s"]
        w = width_for(r)
        st["width"] = w
        counts = {k: sum(1 for b in r["body"] if b["m"] == k) for k in ("pytest", "demo", "realapp", "windows")}
        par = P.split_width(w, counts)
        st["par"] = par
        st["run_n"] = {k: 0 for k in par}
        st["held"] = {k: [] for k in par}
        for b in sorted(r["body"], key=lambda b: -b["d"]):   # each matrix starts with its longest piece
            m = b["m"]
            if m and st["run_n"][m] + sum(1 for j in st["jobs"] if j["m"] == m and j["status"] == "queued") >= par[m]:
                st["held"][m].append(add_job(r, b["name"], b["d"], m, now, None))
            else:
                add_job(r, b["name"], b["d"], m, now, now)
        st["state"] = "body"

    def cancel_run(r):
        nonlocal free
        st = r["s"]
        for j in st["jobs"]:
            if j["status"] == "running":
                free += 1
            j["status"] = "done"
        st["state"] = "done"
        st["end"] = now
        st["cancelled"] = True

    while now < horizon:
        while pending and T(pending[0]["arr"]) <= now:
            r = pending.pop(0)
            r["s"]["state"] = "pre"
            r["s"]["pre_job"] = add_job(r, "Precheck", r["pre"], None, now, now)
        for r in runs:                                   # cancels
            st = r["s"]
            if r["cancel"] and st["state"] not in ("new", "done") and T(r["cancel"]) <= now:
                cancel_run(r)
        while running and running[0][0] <= now:          # ends
            _, _, j = heapq.heappop(running)
            if j["status"] != "running":
                continue
            j["status"] = "done"
            free += 1
            r, st = j["run"], j["run"]["s"]
            if j["name"] == "Precheck":
                open_body(r)
                if not r["body"]:
                    st["state"] = "tail"
            elif st["state"] == "body":
                m = j["m"]
                if m:
                    st["run_n"][m] -= 1
                    if st["held"][m]:
                        h = st["held"][m].pop(0)
                        h["startable"] = now
                        heapq.heappush(queue, (now, id(h), h))
                if all(x["status"] == "done" for x in st["jobs"] if x["name"] != "Precheck"):
                    st["state"] = "tail"
            elif st["state"] == "tailrun":
                st["state"] = "tail"
            if st["state"] == "tail":
                if st["tail"]:
                    d = st["tail"].pop(0)
                    add_job(r, "Tests - verdict" if len(st["tail"]) + 1 == len(r["tail"]) else "release", d, None,
                            now, now)
                    st["state"] = "tailrun"
                else:
                    st["state"] = "done"
                    st["end"] = now
        while free > 0 and queue:                         # GitHub hands out runners in order
            _, _, j = heapq.heappop(queue)
            if j["status"] != "queued":
                continue
            j["status"] = "running"
            j["start"] = now
            if j["m"]:
                j["run"]["s"]["run_n"][j["m"]] += 1
            free -= 1
            heapq.heappush(running, (now + j["d"], id(j), j))
        OPEN.append(sum(1 for r in runs if r["s"]["state"] not in ("new", "done")))
        if not pending and all(r["s"]["state"] == "done" for r in runs):
            break
        now += STEP
    return summary(runs, T)


def summary(runs, T):
    branch, merge_wait, merge_len, widths = [], [], [], []
    for r in runs:
        st = r["s"]
        if st.get("cancelled") or st["end"] is None:
            continue
        length = (st["end"] - T(r["arr"])) / 60
        if r["merge"]:
            waits = [(j["start"] - j["startable"]) / 60 for j in st["jobs"] if j["start"] is not None]
            merge_wait.append(max(waits) if waits else 0.0)
            merge_len.append(length)
        elif r["tests"] and len(r["body"]) > 40:
            branch.append(length)
            widths.append(st["width"] or len(r["body"]))
    f = lambda v, fn: round(fn(v), 1) if v else None
    return {"over_20": sum(1 for b in branch if b > 20), "branch_runs": len(branch), "branch_median": f(branch, statistics.median), "branch_max": f(branch, max),
            "merge_runs": len(merge_len), "merge_wait_max": f(merge_wait, max),
            "merge_wait_median": f(merge_wait, statistics.median), "merge_median": f(merge_len, statistics.median),
            "width_median": f(widths, statistics.median), "open_max": max(OPEN) if OPEN else 0}


def old_share(merge, claim, busy, n_jobs, slots):
    """0.2.573's share (WIP_MIN 10)."""
    if merge:
        return 0
    free = slots - (P.MERGE_RESERVE if claim else P.IDLE_RESERVE) - busy
    return 0 if n_jobs <= free else max(10, free)


def old_census(runs, own_run, now) -> dict:
    """0.2.573's job_census, on the same list (every queued job counts as waiting for GitHub and as busy)."""
    out = {"running": 0, "waiting": 0, "waiting_long": 0, "busy": 0, "ceiling": None, "seen": ""}
    for r in runs:
        own = str(r["id"]) == str(own_run)
        for j in r["jobs"]:
            if j["status"] == "in_progress":
                out["running"] += 1
            else:
                out["waiting"] += 1
                out["waiting_long"] += (now - ts(j["created_at"])).total_seconds() > P.WAIT_SEEN_S
            out["busy"] += not own
    if out["waiting_long"] and out["running"]:
        out["ceiling"] = out["running"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("--from", dest="t0", default="2026-12-15T20:00:00+00:00")
    ap.add_argument("--until", dest="t1", default="2026-12-16T00:00:00+00:00")
    ap.add_argument("--claims", help="claims as JSON (from ci_usage.claims), else read from git")
    ap.add_argument("--squeeze", type=float, default=1.0, help="arrivals this many times closer together (a busier "
                    "evening: 2 = twice the runs an hour)")
    a = ap.parse_args(argv)
    data = json.load(open(a.runs))
    t0, t1 = ts(a.t0), ts(a.t1)
    runs = runs_of(data, t0, t1)
    if a.claims:
        cl = [{**c, "claimed": ts(c["claimed"]), "freed": ts(c["freed"])} for c in json.load(open(a.claims))]
    else:
        import ci_usage as U
        cl = U.claims(t0 - timedelta(hours=6))
    claims_of(runs, cl)
    if a.squeeze != 1.0:
        for r in runs:
            shift = (r["arr"] - t0) * (1 - 1 / a.squeeze)
            r["arr"] -= shift
            r["cancel"] = r["cancel"] - shift if r["cancel"] else None
    print(f"squeezed {a.squeeze} x: " if a.squeeze != 1 else "", end="")
    print(f"{len(runs)} runs from {t0:%d %b %H:%M} to {t1:%d %b %H:%M} UTC, "
          f"{sum(len(r['body']) + 1 + len(r['tail']) for r in runs)} jobs, "
          f"{sum(1 for r in runs if r['merge'])} on the merge path")
    rules = [("today", 10, None), ("count", 10, None), ("count", 30, None), ("count", 40, None), ("count", 60, None),
             ("count", 60, 150), ("full", 0, None)]
    print("| Rule | Slots | Branch runs | Branch run min (median / longest) | Over 20 min | Width (median) | Merge runs | "
          "Merge job wait min (median / longest) | Merge run min (median) | Runs open (most) |")
    print("| --- | ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |")
    for slots in (360, 500):
        for rule, wm, res in rules:
            s = replay(runs, slots, rule, wm, res)
            name = {"today": "today (0.2.573)", "full": "every run full width"}.get(rule, f"count, WIP_MIN {wm}")
            name += f", reserve {res}" if res else ""
            print(f"| {name} | {slots} | {s['branch_runs']} | {s['branch_median']} / {s['branch_max']} | {s['over_20']} | "
                  f"{s['width_median']} | {s['merge_runs']} | {s['merge_wait_median']} / {s['merge_wait_max']} | "
                  f"{s['merge_median']} | {s['open_max']} |", flush=True)


if __name__ == "__main__":
    main()
