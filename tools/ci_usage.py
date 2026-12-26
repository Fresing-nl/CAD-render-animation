"""Where GitHub's job slots go (task 0400): the test runs of a time window, their mode, jobs, minutes queued and running.

    python3 tools/ci_usage.py --since 2026-11-27T16:00 [--until 2026-11-29T16:00] [--cache /tmp/runs.json]
    python3 tools/ci_usage.py --cache /tmp/runs.json --offline      # read the cache only, no GitHub calls

Reads the runs of `tests.yml` and each run's jobs through `gh api` (the same calls as tools/ci_status.py), works out
each run's mode from the jobs it ran (the verdict job's name says lane / catch-up; docs = build without tests, reuse =
the release without tests, stale = the precheck alone, cancelled), and prints:

- one row per mode: runs, jobs, slot-minutes running, minutes queued (job start - job created, summed and median),
  slot-minutes thrown away by cancelled runs;
- the merge path: every run on `main` and every catch-up run – how long its first test job (or, with no test job,
  its first job after the precheck) waited for a runner;
- per task (from "Task NNNN" in the commit message or the branch): runs, `[full run]` runs, slot-minutes;
- the busiest moments: how many jobs ran, waited for GitHub and were held back by our own runs (every minute).

Times are GitHub's own (job `created_at`, `started_at`, `completed_at`). A slot-minute is one job running for one
minute on one runner (Linux or Windows; the limit counts both – 500 at a time for the organization on GitHub Enterprise
since 10 Dec 2026, 60 on Team from 1 Dec, 40 on Pro before). Task 0583a: a run has ~40-50 jobs of ~12 min (the pieces of
tools/ci_layout.py); the helper runs of task 0466 are gone, older ones still count as mode "helper".
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import time
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from fresing_render.core import repo as _repo  # noqa: E402  (task 0384: one place for the address)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ci_status import TASK_NO  # noqa: E402  (task 0654: one task-number pattern – 0585d3 too)
REPO = os.environ.get("GITHUB_REPOSITORY") or _repo.REPO
WORKFLOW = "tests.yml"
TEST_PREFIXES = ("Linux - test suite", "Linux - real app", "Windows - install", "Linux - real assets pack")


def gh(path: str, tries: int = 3):
    """One GitHub API call; a failing call is asked twice more (task 0653: a 502 on one job page ended the report)."""
    for n in range(tries):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return json.loads(r.stdout)
        if n < tries - 1:
            time.sleep(3 * (n + 1))
    raise RuntimeError(f"gh api {path}: {r.stderr.strip() or r.stdout.strip()}")


def ts(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def fetch(since: str, until: str | None) -> list[dict]:
    """The runs created in the window, each with its jobs (only the fields used here)."""
    rng = f">={since}" if not until else f"{since}..{until}"
    runs, page = [], 1
    while True:
        data = gh(f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?per_page=100&page={page}&created={rng}")
        batch = data.get("workflow_runs", [])
        runs += batch
        if len(batch) < 100:
            break
        page += 1
    out = []
    for r in runs:
        jobs, jp = [], 1
        while True:
            jd = gh(f"repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=50&page={jp}&filter=latest")  # 0583d: 100 gave 502
            jobs += jd.get("jobs", [])
            if len(jd.get("jobs", [])) < 50:
                break
            jp += 1
        out.append({
            "id": r["id"], "branch": r.get("head_branch"), "event": r.get("event"), "sha": r.get("head_sha"),
            "status": r.get("status"), "conclusion": r.get("conclusion"), "created": r.get("created_at"),
            "updated": r.get("updated_at"), "message": ((r.get("head_commit") or {}).get("message") or ""),
            "jobs": [{"name": j["name"], "created": j.get("created_at"), "started": j.get("started_at"),
                      "completed": j.get("completed_at"), "conclusion": j.get("conclusion"),
                      "status": j.get("status"), "labels": j.get("labels", []),
                      "runner": j.get("runner_name") or ""} for j in jobs],
        })
    return out


def is_test_job(name: str) -> bool:
    return name.startswith(TEST_PREFIXES)


def mode_of(run: dict) -> str:
    """The run's mode from the jobs it ran (the precheck's own output is in its log only)."""
    names = {j["name"]: j for j in run["jobs"]}
    ran = {n for n, j in names.items() if j["conclusion"] not in ("skipped", None) or j["status"] != "completed"}
    verdict = next((n for n in names if n.startswith("Tests - verdict")), "")
    if "lane run" in verdict:
        return "lane"
    if "catch-up" in verdict:
        return "catchup"
    if "helper run" in verdict:                      # task 0466 (until 0583a): groups held back in another run
        return "helper"
    pre = next((j for n, j in names.items() if n.startswith("Precheck")), None)
    tests = [n for n in ran if is_test_job(n)]
    if pre and pre["conclusion"] == "failure":
        return "precheck-failed"
    if tests:
        return "full"
    if any(n.startswith("Build the Windows") for n in ran):
        return "docs"
    if any(n.startswith("Publish the release") for n in ran):
        return "reuse"
    if run["conclusion"] == "cancelled" or (pre and pre["conclusion"] == "cancelled"):
        return "stale"
    return "other"


def minutes(a: datetime | None, b: datetime | None) -> float:
    if not a or not b:
        return 0.0
    return max(0.0, (b - a).total_seconds() / 60)


def task_of(run: dict) -> str:
    m = re.search(rf"\b(?:Task|task|Study)[ /-]?({TASK_NO})(?![0-9A-Za-z])", run["message"]) or \
        re.search(rf"(?<![0-9A-Za-z])({TASK_NO})(?![0-9A-Za-z])", run["branch"] or "")
    return m.group(1) if m else "?"


def span(j: dict) -> tuple[datetime | None, datetime | None, datetime | None]:
    """(created, started, completed) of a job; started is None for a job that never got a runner (cancelled while it
    waited – GitHub still gives it a start time)."""
    c, s, e = ts(j["created"]), ts(j["started"]), ts(j["completed"])
    if "runner" in j and not j["runner"] and j["status"] == "completed":
        s = None
    if s and e and e < s:
        s = e
    return c, s, e


def job_stats(run: dict, now: datetime) -> tuple[float, float, int]:
    """(slot-minutes running, minutes queued, jobs that ran) of a run's jobs."""
    run_m = queue_m = 0.0
    n = 0
    for j in run["jobs"]:
        c, s, e = span(j)
        if j["conclusion"] == "skipped" or not c:
            continue
        n += 1
        queue_m += minutes(c, s or e or now)
        run_m += minutes(s, e or now) if s else 0.0
    return run_m, queue_m, n


def merge_wait(run: dict) -> tuple[float, float, float] | None:
    """(longest wait of one job for a runner, all jobs' waits summed along the run's chain, run's length) in minutes:
    the run's length is its creation to its last job's end; the chain sums the waits of the precheck, the slowest
    test job's wait, and every later job (verdict, release …) – each waits in the queue again."""
    jobs = [(j, *span(j)) for j in run["jobs"] if j["conclusion"] != "skipped" and j["created"]]
    ran = [(j, c, s, e) for j, c, s, e in jobs if s]
    if not ran:
        return None
    waits = {j["name"]: minutes(c, s) for j, c, s, e in ran}
    longest = max(waits.values())
    tests = [w for n, w in waits.items() if is_test_job(n) or n.startswith(("Build the Windows",))]
    chain = (max(tests) if tests else 0.0) + sum(w for n, w in waits.items()
                                                 if not (is_test_job(n) or n.startswith("Build the Windows")))
    end = max((e for _, _, _, e in ran if e), default=None)
    return longest, chain, minutes(ts(run["created"]), end)


def busiest(runs: list[dict], top: int = 8) -> list[tuple[datetime, int, int, int]]:
    """Every minute of the window: jobs on a runner, waiting for GitHub, held back by us; the `top` busiest minutes."""
    rows = minute_rows(runs)
    return sorted(rows, key=lambda r: (-r[1] - r[2] - r[3], r[0]))[:top]


LIFTED_AT = 100                    # task 0653: more than this many jobs at once = GitHub's limit (~75) looks lifted
MATRIX_JOBS = ("Linux - test suite", "Linux - real app", "Windows - install")   # = ci_precheck.MATRIX_JOBS
WAIT_SEEN_S = 60                                                                  # = ci_precheck.WAIT_SEEN_S


def jobs_at_once(runs: list[dict]) -> tuple[list[tuple[datetime, int, int, int, datetime]], datetime | None]:
    """Task 0653: per hour (UTC) the most jobs on a runner at one minute, how many waited for GitHub and how many our
    own runs held back at that minute (task 0752), and that minute; plus the first hour in which more than LIFTED_AT ran
    at once (None: never)."""
    hours: dict[datetime, tuple[int, int, int, datetime]] = {}
    for t, rn, wn, hn in minute_rows(runs):
        h = t.replace(minute=0)
        if h not in hours or rn > hours[h][0]:
            hours[h] = (rn, wn, hn, t)
    rows = [(h, *hours[h]) for h in sorted(hours)]
    lifted = next((h for h, rn, *_ in rows if rn > LIFTED_AT), None)
    return rows, lifted


def never_held(run: dict) -> bool:
    """Task 0752: a run our width rule never narrows (main, started by hand). The claim holder's catch-up is not known
    here: its waiting matrix jobs count as held back, which only makes "waiting for GitHub" smaller."""
    return run.get("branch") == "main" or run.get("event") == "workflow_dispatch"


def minute_rows(runs: list[dict]) -> list[tuple[datetime, int, int, int]]:
    """Every minute of the window, in order: (minute, jobs on a runner, jobs waiting for GitHub, jobs held back by us).
    Task 0752: GitHub lists a matrix job held back by its run's max-parallel as queued from the moment its matrix
    opened; a work-in-progress run's matrix job queued over WAIT_SEEN_S counts as held back by us (as the precheck's
    census does), every other waiting job as waiting for GitHub."""
    spans = []
    for r in runs:
        free = never_held(r)
        for j in r["jobs"]:
            c, s, e = span(j)
            if j["conclusion"] == "skipped" or not c:
                continue
            spans.append((c, s, e, not free and j["name"].startswith(MATRIX_JOBS)))
    if not spans:
        return []
    t0 = min(c for c, *_ in spans).replace(second=0, microsecond=0)
    t1 = max((e or s or c) for c, s, e, _ in spans)
    rows, t = [], t0
    while t <= t1:
        run_n = wait_n = held_n = 0
        for c, s, e, may_hold in spans:
            if s and s <= t and (e is None or e > t):
                run_n += 1
            elif c <= t and (s is None or s > t) and (e is None or e > t):
                if may_hold and (t - c).total_seconds() > WAIT_SEEN_S:
                    held_n += 1
                else:
                    wait_n += 1
        rows.append((t, run_n, wait_n, held_n))
        t += timedelta(minutes=1)
    return rows


CLAIM_RE = re.compile(rf"Version claim: (?:(\d+\.\d+\.\d+) for|no version for) task ({TASK_NO})\b")
FREE_RE = re.compile(rf"(?:Version claim: (?:free again \(task|taken out for task|taken back by task) ({TASK_NO})\b"
                     rf"|Task ({TASK_NO}): .*version claim emptied)")


def claims(since: datetime, ref: str = "origin/main") -> list[dict]:
    """The version claims on main since ``since`` (task 0383's commits of tasks/MERGING.md): task, version, claimed,
    freed (UTC)."""
    r = subprocess.run(["git", "log", ref, "--reverse", f"--since={since.isoformat()}", "--format=%cI%x09%s", "--",
                        "tasks/MERGING.md"], capture_output=True, text=True)
    out: list[dict] = []
    for line in r.stdout.splitlines():
        when, _, subject = line.partition("\t")
        t = ts(when)
        m = CLAIM_RE.search(subject)
        if m:
            out.append({"task": m.group(2), "version": m.group(1) or "", "claimed": t, "freed": None})
            continue
        m = FREE_RE.search(subject)
        if m:
            task = m.group(1) or m.group(2)
            for c in reversed(out):
                if c["task"] == task and c["freed"] is None:
                    c["freed"] = t
                    break
    return out


def releases() -> dict[str, datetime]:
    """version -> when its release was published."""
    try:
        rels = gh(f"repos/{REPO}/releases?per_page=100")
    except RuntimeError:
        return {}
    return {r["tag_name"][1:]: ts(r["published_at"]) for r in rels
            if r["tag_name"].startswith("v") and r.get("published_at")}


def claim_report(runs: list[dict], since: datetime, out=sys.stdout, rels: dict | None = None) -> list[dict]:
    """Per claim: how long it was held, claim → release, and the time between the branch's last green run while it
    held the claim and the claim's end (a session gone quiet, point 4b)."""
    rels = releases() if rels is None else rels
    rows = claims(since)
    p = lambda *a: print(*a, file=out)
    p("")
    p("Version claims (UTC): held, claim → release published, last green run of the task's branch → claim freed")
    p("")
    p("| Task | Version | Claimed | Held min | Claim → release min | Green → freed min |")
    p("| --- | --- | --- | ---: | ---: | ---: |")
    for c in rows:
        held = minutes(c["claimed"], c["freed"]) if c["freed"] else None
        rel = rels.get(c["version"]) if c["version"] else None
        green = [ts(r["updated"]) for r in runs if r["branch"] != "main" and task_of(r) == c["task"]
                 and r["conclusion"] == "success" and c["claimed"] <= ts(r["updated"]) <= (c["freed"] or c["claimed"])]
        c["held"], c["to_release"] = held, (minutes(c["claimed"], rel) if rel else None)
        c["green_to_free"] = minutes(max(green), c["freed"]) if green and c["freed"] else None
        f = lambda v: "–" if v is None else f"{v:.0f}"
        p(f"| {c['task']} | {c['version'] or '(none)'} | {c['claimed']:%d %b %H:%M} | {f(held)} | "
          f"{f(c['to_release'])} | {f(c['green_to_free'])} |")
    return rows


def report(runs: list[dict], out=sys.stdout) -> dict:
    now = datetime.now(timezone.utc)
    by_mode: dict[str, dict] = defaultdict(lambda: {"runs": 0, "jobs": 0, "run": 0.0, "queue": 0.0, "waits": [],
                                                    "cancelled": 0.0, "cancelled_runs": 0})
    by_task: dict[str, dict] = defaultdict(lambda: {"runs": 0, "full_tag": 0, "full": 0, "run": 0.0, "cancelled": 0.0})
    merge_rows = []
    for r in runs:
        mode = mode_of(r)
        run_m, queue_m, n = job_stats(r, now)
        m = by_mode[mode]
        m["runs"] += 1
        m["jobs"] += n
        m["run"] += run_m
        m["queue"] += queue_m
        w = merge_wait(r)
        if w is not None:
            m["waits"].append(w[0])
        if r["conclusion"] == "cancelled":
            m["cancelled"] += run_m
            m["cancelled_runs"] += 1
        if r["branch"] != "main":
            t = by_task[task_of(r)]
            t["runs"] += 1
            t["run"] += run_m
            t["full_tag"] += "[full run]" in r["message"]
            t["full"] += mode == "full"
            if r["conclusion"] == "cancelled":
                t["cancelled"] += run_m
        if r["branch"] == "main" or mode == "catchup":
            merge_rows.append((r["created"], r["branch"], mode, n, w, run_m, r["conclusion"] or r["status"]))
    total = sum(m["run"] for m in by_mode.values()) or 1.0
    p = lambda *a: print(*a, file=out)
    p(f"{len(runs)} runs, {sum(m['jobs'] for m in by_mode.values())} jobs, {total:.0f} slot-minutes running")
    p("")
    p("| Mode | Runs | Jobs | Slot-min running | Share | Min queued (sum) | First test job waited (median / max) | "
      "Cancelled runs | Slot-min thrown away |")
    p("| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |")
    for mode, m in sorted(by_mode.items(), key=lambda kv: -kv[1]["run"]):
        w = m["waits"]
        wt = f"{statistics.median(w):.1f} / {max(w):.1f}" if w else "–"
        p(f"| {mode} | {m['runs']} | {m['jobs']} | {m['run']:.0f} | {100 * m['run'] / total:.0f} % | {m['queue']:.0f} | "
          f"{wt} | {m['cancelled_runs']} | {m['cancelled']:.0f} |")
    p("")
    p("Merge path (runs on main, catch-up runs): the longest wait of one job for a runner, the waits along the run's "
      "chain of jobs, and the run's length (minutes)")
    p("")
    p("| Created (UTC) | Branch | Mode | Jobs | Longest wait | Waits along the chain | Run length | Slot-min | Result |")
    p("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |")
    for c, b, mode, n, w, rm, res in sorted(merge_rows):
        cells = "– | – | –" if w is None else f"{w[0]:.1f} | {w[1]:.1f} | {w[2]:.0f}"
        p(f"| {c[5:16]} | {b} | {mode} | {n} | {cells} | {rm:.0f} | {res} |")
    chains = [x[4][1] for x in merge_rows if x[4]]
    if chains:
        p("")
        p(f"Waits along the merge path's chains: median {statistics.median(chains):.1f} min, max {max(chains):.1f} min")
    p("")
    p("Per task (branch runs)")
    p("")
    p("| Task | Runs | [full run] in message | Ran full | Slot-min | Thrown away (cancelled) |")
    p("| --- | ---: | ---: | ---: | ---: | ---: |")
    for t, v in sorted(by_task.items(), key=lambda kv: -kv[1]["run"]):
        p(f"| {t} | {v['runs']} | {v['full_tag']} | {v['full']} | {v['run']:.0f} | {v['cancelled']:.0f} |")
    p("")
    p("Busiest minutes (UTC): jobs on a runner / waiting for GitHub / held back by us")
    for t, rn, wn, hn in busiest(runs):
        p(f"- {t:%d %b %H:%M}: {rn} on a runner, {wn} waiting for GitHub, {hn} held back by us")
    p("")
    jobs_at_once_report(runs, out)
    return {"modes": dict(by_mode), "tasks": dict(by_task), "merge": merge_rows}


def jobs_at_once_report(runs: list[dict], out=sys.stdout) -> None:
    """Task 0653: the section "Jobs at once" (this repository's test runs only – the precheck counts the organization)."""
    p = lambda *a: print(*a, file=out)
    rows, lifted = jobs_at_once(runs)
    p("Jobs at once (task 0653): per hour (UTC) the most jobs of this workflow on a runner at one minute, and at that "
      "minute the jobs waiting for GitHub and those held back by our own runs' max-parallel (task 0752)")
    p("")
    p("| Hour (UTC) | Most on a runner | Waiting for GitHub then | Held back by us then | At |")
    p("| --- | ---: | ---: | ---: | --- |")
    for h, rn, wn, hn, t in rows:
        p(f"| {h:%d %b %H}h | {rn} | {wn} | {hn} | {t:%H:%M} |")
    p("")
    p(f"The limit looks lifted from {lifted:%d %b %H}h UTC (more than {LIFTED_AT} jobs at once)." if lifted else
      f"No hour with more than {LIFTED_AT} jobs at once: the limit is not seen lifted.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since", default=(datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"))
    ap.add_argument("--until")
    ap.add_argument("--cache", help="keep the fetched runs in this JSON file (and read it with --offline)")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    if a.offline:
        runs = json.load(open(a.cache, encoding="utf-8"))
    else:
        runs = fetch(a.since, a.until)
        if a.cache:
            json.dump(runs, open(a.cache, "w", encoding="utf-8"))
    report(runs)
    claim_report(runs, ts(a.since + ("" if "+" in a.since or a.since.endswith("Z") else "+00:00")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
