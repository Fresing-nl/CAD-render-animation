"""Show the result of the automatic tests on GitHub, from a chat (or any machine with `gh`).

    python3 tools/ci_status.py                      # run of the current commit (HEAD)
    python3 tools/ci_status.py --branch main        # run of the newest commit on main (on GitHub)
    python3 tools/ci_status.py --sha 1a2b3c4        # run of one commit
    python3 tools/ci_status.py --wait               # wait until the run has finished – at most 9 min per call
                                                    # (task 0400): exit 2 + "STILL RUNNING" → call it again
    python3 tools/ci_status.py --run 123456789 --log "Windows"   # whole log of the job(s) matching "Windows"
    python3 tools/ci_status.py --run 123456789 --record   # copy a green full run's times into tools/ci_times.json and
                                                    # tools/ci_layout_times.json (the planner packs the jobs by them)
    python3 tools/ci_status.py --run 123456789 --record --fresh tests/test_x.py   # the same, the older times of a
                                                    # test made shorter on purpose forgotten first (task 0583d)
    python3 tools/ci_status.py --run 123456789 --pieces   # every job of the run with its result and planned minutes
                                                    # (the verdict job prints this; task 0583a)
    python3 tools/ci_status.py --claimed             # the version claim (tasks/MERGING.md on main) and its age
    python3 tools/ci_status.py --claim               # take the claim: the next version, for this branch's task
    python3 tools/ci_status.py --claim --no-version  # a task that raises no version (tools, docs) takes its turn
    python3 tools/ci_status.py --unclaim             # give the claim back (after the merge, or after a second red run)
    python3 tools/ci_status.py --check               # do I still hold it? exit 3 = lost: do not fast-forward main
    python3 tools/ci_status.py --claim --when-free   # task 0584b: join the merge queue and take the claim in turn
                                                    # (exit 0 claimed, 2 still waiting: call again, 1 out of the queue)

The claim (task 0383, CLAUDE.md section 2 "One merge at a time"): one line in tasks/MERGING.md on main. --claim and
--unclaim read it from GitHub's main, write only that file in a checkout of its own (a git worktree of origin/main)
and push only that commit to main – a tasks/-only push starts no test run. --claim refuses while another task holds
the claim and shows who holds it, since when, and when its branch last moved. The task number comes from the branch
name (task/NNNN-…) or --task; --trailer "Co-Authored-By: …" lines end the commit message.

An expired claim (task 0438): older than EXPIRE_MIN minutes, its branch quiet as long, no run of it going, and main
without the branch's head – the next --claim takes it over and writes under its own line "took over from task NNNN
(…)". A claim whose task merged (main has its head) but never unclaimed is freed by the next --claim ("task NNNN had
merged …"). The old holder's --wait (every exit) and --check then print "You lost the version claim …" and exit 3.

The merge queue (task 0584b): `--claim --when-free` adds this task to tasks/QUEUE.md on main (only once its branch's
newest run is green), renews its "seen" time while it waits, and takes the claim when the claim is free and every
older queued task has stopped waiting (its branch red, merged, or its line not renewed for QUEUE_STALE_MIN minutes);
the queue line goes out in the same commit as the claim line. It reads main by git every QUEUE_POLL_S seconds and asks
GitHub's API at most every QUEUE_API_MIN minutes. A plain --claim refuses while a queued task is still waiting ahead.

--wait (task 0400): a tool call in a Claude Code session ends after 10 minutes, and a wait that was moved to the
background let sessions end their turn while they held the version claim (0389 sat 63 min after its green run, 0386
15 h). So one call waits at most WAIT_CALL_MIN minutes (--wait-min) and ends with exit code 0 (green), 1 (red) or 2
(still running / no run yet: call it again – CLAUDE.md section 2: never end the turn while you hold the claim).

Prints the mode of the run (full / docs / reuse, chosen by the precheck job, task 0036), each job with its
time, the run's total, a flag for a job that took more than 1.5 x its planned minutes (task 0583a: the precheck's
PLAN_MINUTES line; else its recorded time), and for a failed job
the failing step, the error annotations and the last lines of its log. Exit code: 0 = all jobs passed, 1 = something failed
(--wait: or GitHub started no run in 5 minutes, task 0956), 2 = still running or no run found, 3 = this branch's task lost the version claim (task 0438). Uses the `gh` command (set up in the chats); only the GitHub API paths for runs,
jobs, job logs and annotations are needed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from fresing_render.core import repo as _repo  # noqa: E402  (task 0384: one place for the address)
REPO = os.environ.get("GITHUB_REPOSITORY") or _repo.REPO
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _jobs(api, run_id, latest: bool = False) -> list:
    """Every job of a run, page by page (``ci_precheck.run_jobs``; task 0583d: more than 100 jobs a run)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ci_precheck
    return ci_precheck.run_jobs(api, run_id, latest=latest, repo=REPO)


# task 0823: a job's log has colour codes. A newer gh refuses such an answer without this flag; an older one (2.89)
# does not know the flag and stops on it
ESCAPES = "--allow-escape-sequences"
COLOUR = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-_])")


def gh(path: str, raw: bool = False):
    """``gh api path``: the JSON answer, or with ``raw`` the text itself without colour codes (a job's log)."""
    def ask(*flags):
        return subprocess.run(["gh", "api", *flags, path], capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
    r = ask(ESCAPES) if raw else ask()
    if raw and r.returncode != 0 and "unknown flag" in r.stderr:
        r = ask()
    if r.returncode != 0:
        raise RuntimeError(f"gh api {path}: {r.stderr.strip() or r.stdout.strip()}")
    return COLOUR.sub("", r.stdout) if raw else json.loads(r.stdout)


def _git(*args) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


WORKFLOW = "tests.yml"
SKIPPED_PATHS = ("TASKS.md", "tasks/")          # the workflow's paths-ignore: such commits get no run


def only_task_list(sha: str) -> bool:
    """True when the commit changes only the task list: GitHub starts no test run for it."""
    try:
        commit = gh(f"repos/{REPO}/commits/{sha}")
    except RuntimeError:
        return False
    return commit_only_task_list(commit)


def commit_only_task_list(commit: dict) -> bool:
    """The judgement on one commit's API answer. A merge commit (two parents) is never judged by its diff against
    the first parent: GitHub looks at what the push brought in and runs the tests (task 0060)."""
    if len(commit.get("parents", [])) > 1:
        return False
    files = [f["filename"] for f in commit.get("files", [])]
    return bool(files) and all(f == SKIPPED_PATHS[0] or f.startswith(SKIPPED_PATHS[1]) for f in files)


def commit_of(args) -> str:
    if args.sha:
        return _git("rev-parse", args.sha) or args.sha
    if args.branch:
        return gh(f"repos/{REPO}/commits/{args.branch}")["sha"]
    return _git("rev-parse", "HEAD")


def find_run(args):
    """The run of exactly one commit: --sha, or the newest commit of --branch on GitHub, or HEAD.

    Never an older commit's run: right after a push GitHub needs a few seconds to create the
    run, and an older green run must not stand in for it."""
    if args.run:
        return gh(f"repos/{REPO}/actions/runs/{args.run}")
    if args.sha:
        sha = _git("rev-parse", args.sha) or args.sha
    elif args.branch:
        sha = gh(f"repos/{REPO}/commits/{args.branch}")["sha"]
    else:
        sha = _git("rev-parse", "HEAD")
    runs = gh(f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?head_sha={sha}&per_page=20")["workflow_runs"]
    runs = [r for r in runs if r["head_sha"] == sha]
    if args.branch:          # a commit pushed to a task branch and to main has a run on each
        runs = [r for r in runs if r["head_branch"] == args.branch]
    return _prefer_push(runs) if runs else None


def _prefer_push(runs):
    runs = sorted(runs, key=lambda r: r["created_at"], reverse=True)
    push = [r for r in runs if r["event"] == "push"]
    return (push or runs)[0]


WAIT_CALL_MIN = 9.0                              # task 0400: one --wait call stays under a tool call's 10-minute limit


def still_running_note() -> str:
    return ("STILL RUNNING – call `python3 tools/ci_status.py --wait` again (each call waits at most "
            f"{WAIT_CALL_MIN:g} min). Do not end your turn while you hold the version claim (CLAUDE.md section 2).")


NO_RUN_S = 5 * 60                                # task 0956: --wait says after this long that GitHub started no run
TASK_LIST_GRACE = 90                             # s: --wait looks this long for a run before "task list only: no run"
TIMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ci_times.json")
LAYOUT_TIMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ci_layout_times.json")
SLOW = 1.5                                       # flag a job that takes more than 1.5 x its planned (or recorded) time


def _minutes(a: str | None, b: str | None) -> float | None:
    try:
        ta = datetime.fromisoformat(a.replace("Z", "+00:00"))
        tb = datetime.fromisoformat(b.replace("Z", "+00:00"))
        return (tb - ta).total_seconds() / 60
    except (TypeError, ValueError, AttributeError):
        return None


def _secs(job) -> str:
    m = _minutes(job.get("started_at"), job.get("completed_at"))
    return "running" if m is None else f"{m:.1f} min"


def _recorded() -> dict:
    try:
        with open(TIMES, encoding="utf-8") as fh:
            return json.load(fh).get("jobs", {})
    except (OSError, ValueError):
        return {}


def slow_note(name: str, minutes: float | None, recorded: dict, planned: dict | None = None) -> str:
    """' - SLOW: planned 11.0 min' when the job took more than SLOW x its planned minutes (task 0583a: the precheck's
    PLAN_MINUTES, the piece's own plan – job names change from run to run), else ' - SLOW: usually …' against its
    recorded minutes; never under a minute."""
    plan = (planned or {}).get(name)
    usual = plan or recorded.get(name)
    if minutes is None or not usual or minutes <= max(1.0, SLOW * usual):
        return ""
    return f" - SLOW: {'planned' if plan else 'usually'} {usual:.1f} min"


def plan_minutes(jobs) -> dict:
    """{job name: planned minutes} from the precheck's PLAN_MINUTES line (task 0583a), {} for older runs."""
    pre = [j for j in jobs if j["name"].startswith("Precheck") and j.get("conclusion") == "success"]
    if not pre:
        return {}
    m = re.search(r"^PLAN_MINUTES (\{.*\})\s*$", _log(pre[0]["id"]), re.M)
    try:
        return json.loads(m.group(1)) if m else {}
    except ValueError:
        return {}


def run_mode(jobs) -> str:
    """The precheck job's 'MODE: …' line (task 0036), '' for older runs or while it runs."""
    pre = [j for j in jobs if j["name"].startswith("Precheck") and j.get("conclusion") == "success"]
    if not pre:
        return ""
    m = re.search(r"^MODE: (\w+)(?: (\d+))?\s*$", _log(pre[0]["id"]), re.M)
    if not m:
        return ""
    if m.group(1) == "reuse":
        return f"reuse - no tests: this tree already ran green in run {m.group(2)}"
    return {"docs": "docs - documentation-only change: build, tooltip check, guide",
            "full": "full - all tests",
            "lane": "lane - only the tests of the changed files (version not raised yet); not a release check: the "
                    "full run comes with the version raise or '[full run]' in the commit message",
            "catchup": "catch-up - the branch's full run was green; only the tests of what main brought (and of the "
                       "branch's files) and the build; proves the tree like a full run",
            "stale": "stale - the branch has moved on to a commit with its own run; this run was cancelled",
            }.get(m.group(1), m.group(1))


def show(run, log_filter: str | None) -> int:
    print(f"Run {run['id']} ({run['event']}) on {run['head_branch']} @ {run['head_sha'][:7]}: "
          f"{run['status']} {run.get('conclusion') or ''}")
    print(f"  {run['html_url']}")
    jobs = _jobs(gh, run['id'])
    mode = run_mode(jobs)
    if mode:
        print(f"  Mode: {mode}")
    recorded = _recorded()
    planned = plan_minutes(jobs)
    bad = False
    for job in jobs:
        state = job["conclusion"] or job["status"]
        mark = {"success": "OK  ", "failure": "FAIL", "cancelled": "STOP", "skipped": "skip"}.get(state, state)
        mins = _minutes(job.get("started_at"), job.get("completed_at")) if state != "skipped" else None
        print(f"  [{mark}] {job['name']} ({'-' if state == 'skipped' else _secs(job)})"
              f"{slow_note(job['name'], mins, recorded, planned)}")
        if state in ("failure", "cancelled", "timed_out"):
            bad = True
            for st in job["steps"]:
                if st.get("conclusion") == "failure":
                    print(f"         failed step: {st['name']}")
            try:
                for a in gh(f"repos/{REPO}/check-runs/{job['id']}/annotations"):
                    if a.get("annotation_level") == "failure":
                        title = f"{a['title']}: " if a.get("title") else ""
                        print(f"         ! {title}{a.get('message', '')[:300]}")
            except RuntimeError:
                pass
            if not log_filter:
                lines = [ln for ln in _log(job["id"]).splitlines() if ln.strip()]
                errors = [i for i, ln in enumerate(lines) if "##[error]" in ln]
                errors = [i for i in errors if "has timed out after" not in lines[i]] or errors   # 0956: a checkout tried again
                end = errors[0] + 1 if errors else len(lines)      # the lines that lead to the first error
                tail = lines[max(0, end - 40):end]
                print("         --- the log up to the first error ---")
                for ln in tail:
                    print("         " + ln[:240])
        if log_filter and log_filter.lower() in job["name"].lower():
            print(_log(job["id"]))
    if run["status"] == "completed":
        total = _minutes(run.get("run_started_at") or run.get("created_at"), run.get("updated_at"))
        busy = sum(m for j in jobs if (m := _minutes(j.get("started_at"), j.get("completed_at"))) is not None
                   and j.get("conclusion") != "skipped")
        if total is not None:
            print(f"  Total: {total:.1f} min from start to end ({busy:.0f} job-minutes on {len(jobs)} jobs)")
    if run["status"] != "completed":
        return 2
    return 1 if bad or run.get("conclusion") != "success" else 0


def pieces(run, api=None, log=None) -> tuple[list[str], bool]:
    """Task 0583a: the verdict's list – every test job of the run (a piece) with its result, minutes and planned
    minutes, failed ones first, and how to run one failed piece again. (lines, any failed)."""
    api = api or gh
    log = log or _log
    jobs = _jobs(api, run['id'], latest=True)
    planned = {}
    pre = [j for j in jobs if j["name"].startswith("Precheck") and j.get("conclusion") == "success"]
    if pre:
        m = re.search(r"^PLAN_MINUTES (\{.*\})\s*$", log(pre[0]["id"]), re.M)
        try:
            planned = json.loads(m.group(1)) if m else {}
        except ValueError:
            planned = {}
    tests = [j for j in jobs if j["name"].startswith(("Linux - test suite", "Linux - real app", "Windows - install",
                                                      "Build the Windows", "Linux - real assets"))]
    bad = [j for j in tests if j.get("conclusion") not in ("success", "skipped", None)]
    rows = ["| Piece | Result | Minutes | Planned |", "| --- | --- | --- | --- |"]
    for j in sorted(tests, key=lambda j: (j.get("conclusion") in ("success", "skipped"), j["name"])):
        state = j.get("conclusion") or j.get("status") or "?"
        mark = {"success": "✅", "skipped": "⏭️"}.get(state, "❌")
        m = _minutes(j.get("started_at"), j.get("completed_at")) if state != "skipped" else None
        p = planned.get(j["name"])
        rows.append(f"| {j['name']} | {mark} {state} | {'-' if m is None else f'{m:.1f}'} | "
                    f"{'-' if p is None else f'{p:.1f}'} |")
    out = [f"{len(tests)} pieces, {len(bad)} failed"] + rows
    if bad:
        out += ["", "A failed piece runs again by itself: the run's page → the failed job → Re-run this job (or "
                "\"Re-run failed jobs\"). The verdict and the release follow when it goes green (CLAUDE.md section 5)."]
    return out, bool(bad)


def _log(job_id: int) -> str:
    try:
        text = gh(f"repos/{REPO}/actions/jobs/{job_id}/logs", raw=True)
    except RuntimeError as exc:
        return f"(log not available: {exc})"
    # drop the timestamp GitHub puts before every line
    return "\n".join(ln[29:] if len(ln) > 29 and ln[4] == "-" and ln[10] == "T" else ln for ln in text.splitlines())


HISTORY = 3                                       # runs whose file times are kept; the slowest of them balances the groups
DURATION = re.compile(r"^\s*(?P<secs>\d+(?:\.\d+)?)s (?P<when>call|setup|teardown)\s+(?P<node>tests/\S+::\S+)\s*$")
BIG_SECS = 20.0                                   # single pytest tests this long are kept (pytest_big: cutting a file)
LOGGED = ("Linux - test suite", "Linux - real app", "Windows - install")      # the jobs whose logs hold recorded times
LAYOUT_KINDS = ("real_app", "pcc_linux", "pcc_windows", "pytest_big")
XDIST_ON = re.compile(r"^\s*XDIST: true\s*$", re.M)   # the env line of an xdist piece's pytest step
WORKERS_LINE = re.compile(r"^\s*WORKERS: (\d+)\s*$", re.M)      # task 1004: how many files at a time


def workers_of(text: str) -> int:
    """How many test files a pytest piece ran at a time, by the env lines of its log (before task 1004: 4 or 1)."""
    m = WORKERS_LINE.search(text)
    return int(m.group(1)) if m else 4 if XDIST_ON.search(text) else 1


def _one_core(secs: float, workers: int) -> float:
    import ci_layout
    return ci_layout.one_core(secs, workers)


def layout_times_of(jobs, log, samples=None) -> dict:
    """Task 0583a: one green full run's seconds for tools/ci_layout_times.json – real_app (REALAPP_SECS lines of the
    real-app jobs), pcc_linux / pcc_windows (PCC_LINE_SECS of the PC-check pieces), pytest_big (pytest's --durations
    lines of BIG_SECS and more, call + setup of one test)."""
    out = {k: {} for k in LAYOUT_KINDS}
    for j in jobs:
        if j.get("conclusion") != "success" or not j["name"].startswith(LOGGED):
            continue
        text = log(j["id"])
        n = workers_of(text)
        for line in text.splitlines():
            line = line.strip()
            if samples is not None and line.startswith("TOUR_SET_CPU "):
                samples.update(json.loads(line[len("TOUR_SET_CPU "):]))
            elif line.startswith("REALAPP_SECS "):
                out["real_app"].update(json.loads(line[len("REALAPP_SECS "):]))
            elif line.startswith("PCC_LINE_SECS "):
                plat, _, rest = line[len("PCC_LINE_SECS "):].partition(" ")
                if plat in ("linux", "windows"):
                    out[f"pcc_{plat}"].update(json.loads(rest))
            elif (m := DURATION.match(line)) and m.group("when") != "teardown":
                node = m.group("node")
                secs = float(m.group("secs"))
                out["pytest_big"][node] = round(out["pytest_big"].get(node, 0.0) + _one_core(secs, n), 1)
    out["pytest_big"] = {k: v for k, v in out["pytest_big"].items() if v >= BIG_SECS}
    return out


def forget(lt: dict, times: dict, fresh) -> list[str]:
    """Task 0583d: drop the recorded history of tests made shorter on purpose, so the next record counts only the new
    time (the slowest of the last HISTORY runs kept a test cut by 0583c at its old length for two more runs). ``fresh``:
    test files (``tests/test_x.py``: the file and its single tests), single tests (``file::name``), real-app tests and
    PC-check line ids. Returns the keys dropped."""
    gone = []
    for want in fresh or ():
        for kind in ("real_app", "pcc_linux", "pcc_windows", "pytest_big"):
            for d in (lt.get(kind, {}), lt.get("_history", {}).get(kind, {})):
                for key in [k for k in d if k == want or k.startswith(want + "::")]:
                    del d[key]
                    gone.append(f"{kind}:{key}")
        for d in (times.get("pytest_files", {}), times.get("pytest_history", {})):
            if want in d:
                del d[want]
                gone.append(f"pytest_files:{want}")
    return sorted(set(gone))


def merge_layout_times(lt: dict, new: dict, ran_files=None) -> None:
    """Keep the last HISTORY values of every key (``_history``) and the slowest of them as the planner's value; a key
    missing from this run keeps what it had (a test that was not run here is not forgotten). Task 0583d: a single
    pytest test (``pytest_big``) whose file ran in this run (``ran_files``) but which is not among this run's long tests
    is dropped – it got shorter than BIG_SECS, or it was renamed or removed."""
    hist = lt.setdefault("_history", {})
    if ran_files:
        ran = set(ran_files)
        big = new.get("pytest_big", {})
        for d in (lt.get("pytest_big", {}), hist.get("pytest_big", {})):
            for key in [k for k in d if k.split("::")[0] in ran and k not in big]:
                del d[key]
    for kind, values in new.items():
        h = hist.setdefault(kind, {})
        have = lt.setdefault(kind, {})
        for key, secs in values.items():
            if key not in h:
                h[key] = [have[key]] if key in have else []
            h[key] = (h[key] + [round(float(secs), 1)])[-HISTORY:]
            have[key] = round(max(h[key]), 1)
        lt[kind] = dict(sorted(have.items()))
        hist[kind] = dict(sorted(h.items()))


def add_file_times(files: dict, got: dict) -> None:
    """Add one job's seconds per file: a file cut into several jobs (tools/ci_shard.py) took the sum of them (task 0877a:
    the last job's time overwrote the others)."""
    for name, secs in got.items():
        files[name] = round(files.get(name, 0.0) + secs, 1)


FILE_ROW = re.compile(r"^(?:ok |RED) (tests/\S+) ([\d.]+) s, ([\d.]+) s of processor\s*$")


def file_rows(text: str) -> tuple[dict, dict]:
    """({file: seconds}, {file: seconds of processor}) of one suite job's log (task 1022): the lines of
    ``test_reach.py each``, which hold the whole time of the file's process – pytest's own sums (``PYTEST_FILE_SECS``,
    for older logs) leave out its start, 2 – 3 s for every file."""
    wall, cpu = {}, {}
    for line in text.splitlines():
        if m := FILE_ROW.match(line):
            add_file_times(wall, {m[1]: float(m[2])})
            add_file_times(cpu, {m[1]: float(m[3])})
    if not wall:
        for line in text.splitlines():
            if line.startswith("PYTEST_FILE_SECS "):
                add_file_times(wall, json.loads(line[len("PYTEST_FILE_SECS "):]))
    return wall, cpu


def machine_speed(cpu: dict, known: dict) -> float:
    """How much processor time this job's machine needed for one second of the usual (task 1022: 0.7 to 1.6 on GitHub's
    machines – recorded as they were, a file that met a slow one was planned 1.5 x too long, one that met a fast one too
    short, and three of those in one piece ran out of its time). 1.0 when the job has too little to compare."""
    both = [(cpu[f], known[f]) for f in cpu if known.get(f, 0.0) >= 5.0]
    if sum(k for _, k in both) < 30.0:
        return 1.0
    # the middle, weighted by the files' time: one file that really changed does not move it
    both.sort(key=lambda b: b[0] / b[1])
    half, run = sum(k for _, k in both) / 2, 0.0
    for c, k in both:
        run += k
        if run >= half:
            return min(3.0, max(0.33, c / k))
    return 1.0


def merge_file_times(times: dict, files: dict) -> None:
    """Add one run's seconds per test file. `pytest_history` keeps the last HISTORY values per file and
    `pytest_files` (what tools/ci_groups.py balances by) is the slowest of them, so one fast run (or a runner that
    happened to be quick) does not unbalance the next split (task 0063)."""
    hist = times.setdefault("pytest_history", {})
    for name, secs in files.items():
        if name not in hist:                       # the first time: the old single value counts as one sample
            old = times.get("pytest_files", {}).get(name)
            hist[name] = [old] if old is not None else []
        hist[name] = (hist[name] + [secs])[-HISTORY:]
    times.setdefault("pytest_files", {})
    for name, values in hist.items():
        if values:
            times["pytest_files"][name] = round(max(values), 1)


def record(run, fresh=()) -> int:
    """Copy a green run's job minutes and pytest file seconds into tools/ci_times.json (balances the groups).
    ``fresh``: tests whose older times are forgotten first (``forget``)."""
    if run.get("conclusion") != "success":
        print(f"Run {run['id']} is not green: its times are not recorded.")
        return 1
    jobs = _jobs(gh, run['id'])
    if not run_mode(jobs).startswith("full"):
        print(f"Run {run['id']} is not a full run (mode {run_mode(jobs).split(' ')[0] or '?'}): its times are not "
              "recorded (its groups are not the full run's).")
        return 1
    with open(TIMES, encoding="utf-8") as fh:
        times = json.load(fh)
    for j in jobs:
        m = _minutes(j.get("started_at"), j.get("completed_at"))
        if j.get("conclusion") == "success" and m is not None and m > 0.05:
            times.setdefault("jobs", {})[j["name"]] = round(m, 1)
    from concurrent.futures import ThreadPoolExecutor
    want = [j["id"] for j in jobs if j.get("conclusion") == "success" and j["name"].startswith(LOGGED)]
    with ThreadPoolExecutor(8) as ex:                      # ~160 logs: a minute instead of six
        logs = dict(zip(want, ex.map(_log, want)))
    files, cpus = {}, {}
    speeds: list[float] = []
    rows = {j["id"]: file_rows(logs[j["id"]]) for j in jobs if j["id"] in logs and j["name"].startswith("Linux - test suite")}
    seen = [f for wall, _ in rows.values() for f in wall]
    whole = {f: t for f, t in times.get("pytest_cpu", {}).items() if seen.count(f) == 1}       # not one cut over jobs
    for j in jobs:
        if j["name"].startswith("Linux - test suite") and j.get("conclusion") == "success":
            text = logs[j["id"]]
            n = workers_of(text)                           # task 0583a: times under xdist -> one-core times
            got, cpu = rows[j["id"]]
            v = machine_speed(cpu, whole)
            speeds.append(v)
            add_file_times(files, {k: _one_core(t, n) / v for k, t in got.items()})
            add_file_times(cpus, {k: t / v for k, t in cpu.items()})
            if j["name"].endswith("packaged self-test"):
                steps = [s for s in j["steps"] if s["name"].startswith("Packaged self-test")]
                m = _minutes(steps[0].get("started_at"), steps[0].get("completed_at")) if steps else None
                if m:
                    files["packaged self-test"] = round(m * 60, 1)
    with open(LAYOUT_TIMES, encoding="utf-8") as fh:
        lt = json.load(fh)
    for key in forget(lt, times, fresh):
        print(f"Forgot the older times of {key}")
    merge_file_times(times, files)
    from tools import ci_slow
    samples = {}
    layout = layout_times_of(jobs, logs.__getitem__, samples)
    samples.update({k: v for k, v in layout["pcc_linux"].items() if k.startswith("heavy.")})
    if samples:
        ci_slow.record(run["id"], samples)
    for f, t in cpus.items():                              # the middle of what it was and what it is
        have = times.setdefault("pytest_cpu", {})
        have[f] = round((have[f] + t) / 2 if f in have and f not in (fresh or ()) else t, 1)
    if speeds:
        print(f"The machines of the suite's pieces took {min(speeds):.2f} to {max(speeds):.2f} times the usual processor "
              "time: taken out of the files' times")
    merge_layout_times(lt, layout, ran_files=files)
    lt["recorded_from"] = f"run {run['id']} ({run['head_branch']} @ {run['head_sha'][:7]}, {run['created_at'][:10]})"
    with open(LAYOUT_TIMES, "w", encoding="utf-8") as fh:
        json.dump(lt, fh, indent=1, ensure_ascii=False, sort_keys=False)
        fh.write("\n")
    print("Recorded into tools/ci_layout_times.json: " + ", ".join(f"{len(v)} {k}" for k, v in layout.items()))
    times["recorded_from"] = f"run {run['id']} ({run['head_branch']} @ {run['head_sha'][:7]}, {run['created_at'][:10]})"
    with open(TIMES, "w", encoding="utf-8") as fh:
        json.dump(times, fh, indent=1)
        fh.write("\n")
    print(f"Recorded {len(jobs)} jobs and {len(files)} test files from run {run['id']} into {TIMES}")
    return 0


def state_time(path: str, secs: float) -> None:
    """Write the seconds a test file states until a run has recorded it: ``SECS = 40`` after the docstring of a pytest
    file, ``"secs": 40`` in a real-app script's META."""
    import ast
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    n = max(1, int(-(-secs // 1)))
    if os.path.basename(path).startswith("test_"):
        import ci_groups
        new, k = ci_groups.SECS_MARK.subn(lambda m: m[0].replace(m[1], str(n), 1), text)
        if not k:
            body = ast.parse(text).body
            at = 0
            for x in body:                                # after the docstring and "from __future__"
                if (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant) or
                        isinstance(x, ast.ImportFrom) and x.module == "__future__"):
                    at = x.end_lineno
                else:
                    break
            lines = text.splitlines(keepends=True)
            new = "".join(lines[:at]) + ("\n" if at else "") + f"SECS = {n}      # until a run has recorded it (task 1022)\n" + \
                "".join(lines[at:])
    else:
        new, k = re.subn(r'(?m)^(\s*)"secs": \d+,', rf'\g<1>"secs": {n},', text, count=1)
        if not k:
            new, k = re.subn(r'(?m)^(META = \{)(\s*)', rf'\g<1>\g<2>"secs": {n}, ', text, count=1)
        if not k:
            raise SystemExit(f"{path} has no META to write its seconds into")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new)


RUNNER_YARD = 0.10        # s: tests/steady.py's yardstick on the middle one of GitHub's machines (30 Dec 2026)


def time_files(files) -> int:
    """``--time``: each file run by itself, its seconds as GitHub's usual machine would take, written at its top."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import ci_layout
    bad = 0
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), ROOT).replace(os.sep, "/")
        py = sys.executable
        speed = float(subprocess.run([py, "-c", "import steady; print(steady.yard())"], cwd=os.path.join(ROOT, "tests"),
                                     capture_output=True, text=True, check=True).stdout)
        t0 = time.monotonic()
        if rel.startswith("tests/"):
            code = subprocess.run([py, "-m", "pytest", rel, "-q"], cwd=ROOT).returncode
            secs = time.monotonic() - t0
        else:
            import ci_real_app
            key = (ci_real_app.read_meta(os.path.join(ROOT, rel)) or {}).get("key", "")
            home = os.path.expanduser("~")
            r = subprocess.run([py, "tools/ci_real_app.py", "--only", key, "--blender", os.path.join(
                home, "blender-5.2.3", "blender-5.2.3-linux-x64", "blender"), "--wheels", os.path.join(home, "linux-wheels"),
                "--out", os.path.join(tempfile.gettempdir(), "fr_time_" + key)], cwd=ROOT, capture_output=True, text=True)
            code, m = r.returncode, re.search(r"(?m)^REALAPP_SECS (\{.*\})", r.stdout)
            secs = float(json.loads(m[1]).get(key, 0.0)) if m else 0.0
        if code or not secs:
            print(f"{rel}: not green here (exit code {code}) – no time written")
            bad = 1
            continue
        secs *= max(1.0, RUNNER_YARD / speed)
        state_time(os.path.join(ROOT, rel), secs)
        most = 60 * ci_layout.TARGET_MIN / 2
        print(f"{rel}: {secs:.0f} s on GitHub's usual machine, written at its top" + (
            f" – long: cut it into files of under {most:.0f} s (CLAUDE.md, \"A long test file\")" if secs > most else ""))
    return bad


# ---------------------------------------------------------------------------------------------- the version claim

MERGING = "tasks/MERGING.md"
# Task 0654: ONE task-number pattern for every tool (ci_usage.py, the precheck import it): four digits, then letters and
# digits starting with a letter – 0585, 0551a, 0480j, 0585d3. `\d{4}[a-z]?` could not read 0585d3 (11 Dec 2026: its
# claim line read as "free", and task 0600 claimed the same version under it).
TASK_NO = r"\d{4}(?:[a-z][a-z0-9]*)?"
TASK_NO_ALONE = re.compile(rf"(?<![0-9A-Za-z]){TASK_NO}(?![0-9A-Za-z])")   # a task number standing alone in a text
CLAIM_LINE = re.compile(rf"^(?P<version>\d+\.\d+\.\d+|no version) · task (?P<task>{TASK_NO}) · (?P<branch>\S+) · "
                        r"claimed (?P<when>\d{1,2} \w{3} \d{1,2}:\d{2})\s*$")
# task 0654: anything that LOOKS like a claim line counts as a claim (held), also when CLAIM_LINE cannot read it
CLAIM_LIKE = re.compile(r"^(?:\d+\.\d+\.\d+|no version)\s*·\s*task\b", re.I)
EXPIRE_MIN = 45                                   # task 0438: a claim this old, its branch this quiet, no run → expired
NOTE_LINE = re.compile(r"^(took over from task \S+ \(|task \S+ had merged \()")    # the line under a taken-over claim
GOING = ("queued", "in_progress", "waiting", "requested", "pending")


def task_of_branch(branch: str) -> str:
    """The task number a branch is named after: the whole number up to the next '-' (task/0585d3-x → 0585d3); '' when
    the branch is not task/NNNN…."""
    m = re.match(rf"task/({TASK_NO})(?![^-/])", branch or "")
    return m.group(1) if m else ""


def is_claim_line(line: str) -> bool:
    return bool(CLAIM_LIKE.match(line.strip()))


def _loose_claim(line: str) -> dict:
    """A claim-looking line CLAIM_LINE cannot read, read as far as it goes (task 0654): it still counts as held. The
    dict has the usual keys ('?' where unreadable) and ``unreadable`` = the line itself."""
    parts = [p.strip() for p in line.strip().split("·")]
    task = re.match(r"(?i)task\s+(\S+)", parts[1]) if len(parts) > 1 else None
    when = re.search(r"claimed\s+(.+)$", parts[3]) if len(parts) > 3 else None
    return {"version": parts[0] or "?", "task": task.group(1) if task else "?",
            "branch": parts[2] if len(parts) > 2 and parts[2] and " " not in parts[2] else "?",
            "when": when.group(1).strip() if when else "?", "unreadable": line.strip()}


def claim_blocks(text: str) -> list[tuple[str, dict, list[str]]]:
    """Every claim line of tasks/MERGING.md, in file order: (the line, its dict, the note lines under it). A line that
    only looks like a claim is in it too (``dict['unreadable']``)."""
    out: list[tuple[str, dict, list[str]]] = []
    for line in text.splitlines():
        s_ = line.strip()
        m = CLAIM_LINE.match(s_)
        if m:
            out.append((s_, m.groupdict(), []))
        elif is_claim_line(s_):
            out.append((s_, _loose_claim(s_), []))
        elif out and NOTE_LINE.match(s_):
            out[-1][2].append(s_)
    return out


def read_claims(text: str) -> list[dict]:
    """Every claim of tasks/MERGING.md (task 0654: there must be at most one; [] = free)."""
    return [c for _, c, _ in claim_blocks(text)]


def read_claim(text: str) -> dict | None:
    """The (first) claim line of tasks/MERGING.md as a dict (version, task, branch, when), None when it is free. A line
    that looks like a claim but cannot be read counts too (task 0654), with ``unreadable`` = the line."""
    claims = read_claims(text)
    return claims[0] if claims else None


def is_me(c: dict | None, task: str, branch: str) -> bool:
    """Is this claim the task's own (by task number; without one, by branch)?"""
    return bool(c) and ((bool(task) and c["task"] == task) or (not task and c["branch"] == branch))


def _last_sunday(year: int, month: int) -> int:
    d = datetime(year, month, 31 if month in (3, 10) else 30)
    return d.day - (d.weekday() + 1) % 7


def amsterdam_offset(utc: datetime) -> timedelta:
    """The Netherlands' offset from UTC at that moment: +2 h from the last Sunday of March 01:00 UTC to the last Sunday
    of October 01:00 UTC (summer time, EU rule), else +1 h. Plain arithmetic: no time-zone database needed."""
    utc = utc.astimezone(timezone.utc).replace(tzinfo=None)
    start = datetime(utc.year, 3, _last_sunday(utc.year, 3), 1)
    end = datetime(utc.year, 10, _last_sunday(utc.year, 10), 1)
    return timedelta(hours=2 if start <= utc < end else 1)


def amsterdam(utc: datetime) -> datetime:
    """A moment as Amsterdam time (CLAUDE.md gives every time that way)."""
    off = amsterdam_offset(utc)
    return utc.astimezone(timezone(off))


def claim_time(when: str, now: datetime) -> datetime | None:
    """'28 Nov 21:23' (Amsterdam time) as a moment, in now's year (the year before when that would lie in the
    future)."""
    try:
        local = datetime.strptime(f"{when} {now.year}", "%d %b %H:%M %Y")
    except ValueError:
        return None

    def at(lt):                        # the offset of that local time: try +1 h, keep it when it gives that offset
        for h in (1, 2):
            u = (lt - timedelta(hours=h)).replace(tzinfo=timezone.utc)
            if amsterdam_offset(u) == timedelta(hours=h):
                return u
        return (lt - timedelta(hours=1)).replace(tzinfo=timezone.utc)
    t = at(local)
    return at(local.replace(year=now.year - 1)) if (t - now).days > 1 else t


def write_claim(text: str, line: str, note: str = "") -> str:
    """tasks/MERGING.md with its claim line replaced by ``line`` ('' empties it) and, under it, ``note`` (task 0438: who
    it was taken over from); an older note goes with the old claim line, the header lines stay."""
    keep = [ln for ln in text.splitlines() if not is_claim_line(ln) and not NOTE_LINE.match(ln.strip())]
    while keep and not keep[-1].strip():
        keep.pop()
    return "\n".join(keep + ([line] if line else []) + ([note] if line and note else [])) + "\n"


def remove_claims(text: str, lines: list[str]) -> str:
    """tasks/MERGING.md without the claim lines ``lines`` (and the notes under them); every other line stays."""
    gone, out, dropping = {ln.strip() for ln in lines}, [], False
    for ln in text.splitlines():
        s_ = ln.strip()
        if is_claim_line(s_):
            dropping = s_ in gone
        elif not NOTE_LINE.match(s_):
            dropping = False
        if not dropping:
            out.append(ln)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out) + "\n"


def claim_note(text: str) -> str:
    """The (first) take-over line under a claim line ('' = none)."""
    for _, _, notes in claim_blocks(text):
        if notes:
            return notes[0]
    return ""


def next_version(main_version: str, released: set[str]) -> str:
    def vt(v):
        return tuple(int(x) for x in re.findall(r"\d+", v)[:3])
    newest = max([main_version] + list(released), key=vt)
    a = list(vt(newest)) + [0, 0, 0]
    return f"{a[0]}.{a[1]}.{a[2] + 1}"


def _released() -> set[str]:
    rels = gh(f"repos/{REPO}/releases?per_page=100")
    return {r["tag_name"][1:] for r in rels if r["tag_name"].startswith("v") and "rehearsal" not in r["tag_name"]}


def _main_text(path: str, cwd: str | None = None) -> str:
    """The file on main ('' = none). A file under tasks/ – the claim, the queue, the train's list – that somebody's push
    took out (task 0914): as it was last there, never "the claim is free" or "nobody waits"."""
    run = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", cwd=cwd)
    r = run("show", f"origin/main:{path}")
    if r.returncode and path.startswith("tasks/"):
        last = run("log", "-1", "--format=%H", "--diff-filter=AM", "origin/main", "--", path).stdout.strip()
        r = run("show", f"{last}:{path}") if last else r
    return r.stdout if r.returncode == 0 else ""


def _branch_moved(branch: str) -> str:
    try:
        c = gh(f"repos/{REPO}/branches/{branch}")["commit"]["commit"]["committer"]["date"]
    except (RuntimeError, KeyError, TypeError):
        return "?"
    return c


QUIET_CLAIM_MIN = 20                              # task 0400: claim held this long after its branch's green run → warn


def claim_quiet(claim: dict | None, now: datetime, api=None) -> str:
    """Task 0400 (point 4b): a warning when the task holding the claim has a green run on its branch that finished more
    than QUIET_CLAIM_MIN minutes ago and main still does not contain that commit ('' = nothing to say). The session
    may have ended its turn: the owner sees the warning on GitHub (every run's precheck) and in --claimed."""
    if not claim:
        return ""
    api = api or gh
    try:
        runs = api(f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?branch={claim['branch']}&per_page=10")
        runs = [r for r in runs.get("workflow_runs", []) if r.get("head_branch") == claim["branch"]]
    except (RuntimeError, ValueError, KeyError):
        return ""
    if not runs:
        return ""
    newest = max(runs, key=lambda r: r.get("created_at", ""))
    if newest.get("status") != "completed" or newest.get("conclusion") != "success":
        return ""                                  # still running, or red: the session has work to do
    try:
        done = datetime.fromisoformat(newest["updated_at"].replace("Z", "+00:00"))
    except (KeyError, ValueError, AttributeError):
        return ""
    idle = (now - done).total_seconds() / 60
    if idle <= QUIET_CLAIM_MIN:
        return ""
    try:
        cmp = api(f"repos/{REPO}/compare/{newest['head_sha']}...main")
        if cmp.get("status") in ("ahead", "identical"):
            return ""                              # merged: the unclaim push is all that is left
    except (RuntimeError, ValueError, KeyError):
        pass
    return (f"task {claim['task']} holds the version claim ({claim['version']}, {claim['branch']}) and its run went green "
            f"{idle:.0f} min ago, but main does not have that commit yet: the session may have stopped – tell it to "
            "go on (fast-forward main, then --unclaim)")


def _when(iso: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError, TypeError):
        return None


def _hm(t: datetime) -> str:
    """A moment as the claim lines write it: '30 Nov 03:51' (Amsterdam time)."""
    return amsterdam(t).strftime("%d %b %H:%M").lstrip("0")


def claim_expired(claim: dict | None, now: datetime, api=None) -> str:
    """Task 0438: why the claim has expired ('' = it has not). Expired when ALL hold: the claim is older than
    EXPIRE_MIN; its branch had no push for EXPIRE_MIN (the newest of its head commit's date and its newest run's start);
    no run of its branch is queued / in progress / waiting; main does not have the branch's head. When main HAS the
    head, the task merged and only its unclaim is left: 'merged: …' (the claim is free, whatever its age, once no run of
    the branch is going). GitHub not reachable, or anything unreadable → never expired."""
    if not claim:
        return ""
    api = api or gh
    try:
        head = api(f"repos/{REPO}/branches/{claim['branch']}")["commit"]
        sha, pushed = head["sha"], _when(head["commit"]["committer"]["date"])
        runs = api(f"repos/{REPO}/actions/runs?branch={claim['branch']}&per_page=30").get("workflow_runs", [])
        runs = [r for r in runs if r.get("head_branch") == claim["branch"]]
        cmp = api(f"repos/{REPO}/compare/{sha}...main").get("status")
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError):
        return ""
    if pushed is None:
        return ""
    if any(r.get("status") in GOING for r in runs):
        return ""                                  # a run still going (a catch-up in the queue): a live claim
    if cmp in ("ahead", "identical"):
        return f"merged: task {claim['task']} had merged ({claim['version']}, {claim['branch']}), claim freed"
    started = [t for t in (_when(r.get("created_at")) for r in runs) if t]
    last = max([pushed] + started)
    t = claim_time(claim["when"], now)
    if t is None or (now - t).total_seconds() / 60 <= EXPIRE_MIN or (now - last).total_seconds() / 60 <= EXPIRE_MIN:
        return ""
    return (f"took over from task {claim['task']} ({claim['version']}, {claim['branch']}): no push since {_hm(last)}, "
            "no run going")


def describe_claim(claim: dict | None, now: datetime, branch_moved=_branch_moved, api=None) -> list[str]:
    if not claim:
        return ["The version claim is free (tasks/MERGING.md on main has no claim line)."]
    t = claim_time(claim["when"], now)
    age = (now - t).total_seconds() / 60 if t else None
    out = [f"Claimed: {claim['version']} · task {claim['task']} · {claim['branch']} · since {claim['when']} (Amsterdam)"
           + (f" ({age:.0f} min ago)" if age is not None else "")]
    if claim.get("unreadable"):
        out.append(f"  this claim line cannot be read by the claim tool, but it counts as held: «{claim['unreadable']}»"
                   " (the lead: `--unclaim --force`)")
    moved = branch_moved(claim["branch"])
    mt = None
    try:
        mt = datetime.fromisoformat(moved.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        pass
    if mt:
        out.append(f"  its branch last moved {(now - mt).total_seconds() / 60:.0f} min ago")
    quiet = claim_quiet(claim, now) if branch_moved is _branch_moved else ""
    if quiet:
        out.append("  WARNING: " + quiet)
    expired = claim_expired(claim, now, api) if (api or branch_moved is _branch_moved) else ""
    if expired.startswith("merged: "):
        out.append(f"  expired – its task has merged (main has its branch's head): the next `--claim` frees it")
    elif expired:
        out.append(f"  expired – the next `--claim` takes it over (no push and no run for {EXPIRE_MIN} min)")
    return out


def describe_claims(claims: list[dict], now: datetime, branch_moved=_branch_moved, api=None) -> list[str]:
    """describe_claim for each claim line; more than one = a warning first (task 0654: there may be only one)."""
    if len(claims) <= 1:
        return describe_claim(claims[0] if claims else None, now, branch_moved, api)
    out = [f"WARNING: {len(claims)} claim lines stand in tasks/MERGING.md – only one may: "
           + ", ".join(f"task {c['task']} ({c['version']})" for c in claims)]
    for c in claims:
        out += describe_claim(c, now, branch_moved, api)
    return out


def _claim_history(n: int = 60) -> list[tuple[datetime | None, str]]:
    """tasks/MERGING.md on origin/main, newest first: (commit time, text) of its last ``n`` changes."""
    out = []
    for line in _git("log", "origin/main", f"-n{n}", "--format=%H %cI", "--", MERGING).splitlines():
        sha, _, when = line.partition(" ")
        out.append((_when(when), _git("show", f"{sha}:{MERGING}")))
    return out


def lost_claim(branch: str, task: str, history) -> tuple[str, str]:
    """Task 0438: did this branch's task lose the version claim? ('lost' | 'freed' | '', the line to print).
    ``history`` = [(time, MERGING.md text)] newest first. Finds the newest version where this task (or, without a task
    number, this branch) held the claim; the version right after it tells: taken over by another task = 'lost', freed
    after the task had merged = 'freed', emptied (an unclaim) or still held = ''."""
    for i, (_, text) in enumerate(history):
        mine = [c for c in read_claims(text) if is_me(c, task, branch)]
        if not mine:
            continue
        if i == 0:
            return "", ""                          # still yours (whether it is the only one: check_lost / --check)
        c = mine[0]
        when, after = history[i - 1]
        me = f"task {c['task']} "
        hm = amsterdam(when).strftime("%H:%M") if when else "?"
        for _, taker, notes in claim_blocks(after):
            if is_me(taker, task, branch):
                continue
            if any(n.startswith("took over from " + me) for n in notes):
                return "lost", (f"You lost the version claim to task {taker['task']} at {hm}: do not fast-forward main; "
                                "when your branch is green again, `--claim` once more (you get a new number).")
            if any(n.startswith(me) and "had merged" in n for n in notes):
                return "freed", (f"Your version claim was freed at {hm} by task {taker['task']} after your merge: "
                                 "nothing left to unclaim.")
        return "", ""
    return "", ""


def not_only(claims: list[dict], task: str, branch: str) -> str:
    """Task 0654: the line to print when this task has a claim line but it is not the only one ('' = fine)."""
    if len(claims) < 2 or not any(is_me(c, task, branch) for c in claims):
        return ""
    others = ", ".join(f"task {c['task']} ({c['version']})" for c in claims if not is_me(c, task, branch))
    return (f"Your claim line is not the only one on main (also: {others}): do not fast-forward main. Give yours back "
            "(`--unclaim`) and `--claim` again when the claim is free (you get a new number).")


def check_lost(branch: str, task: str) -> int:
    """Print the lost-claim line and give 3 when this branch's task lost the claim, else 0 (nothing printed). Never fails
    on git or GitHub trouble."""
    if subprocess.run(["git", "fetch", "-q", "origin", "main:refs/remotes/origin/main"], capture_output=True).returncode:
        return 0
    state, line = lost_claim(branch, task, _claim_history())
    if line:
        print(line)
    if state == "lost":
        return 3
    twice = not_only(read_claims(_main_text(MERGING)), task, branch)
    if twice:
        print(twice)
        return 3
    return 0


def _current_task(branch: str) -> str:
    return task_of_branch(branch)


def push_claim(new_text: str | None, message: str, extra: dict | None = None, base: str = "origin/main") -> tuple[bool, str]:
    """Commit tasks/MERGING.md = new_text (None: leave it) and the files in ``extra`` (path -> text or bytes; task 0584b:
    the queue; task 0914: tools/push_tasks.py) on top of origin/main in a worktree of its own, as ONE commit, and push it
    to main. ``base``: the commit of main the texts were made from – with it a fetch by anybody else in this clone in between
    cannot put them on top of a newer main (GitHub refuses the push then). Only the named files are staged, and a commit that holds anything else is not pushed (task 0914)."""
    files = dict(extra or {})
    if new_text is not None:
        files[MERGING] = new_text
    import tempfile
    tmp = tempfile.mkdtemp(prefix="fr-claim-")
    wt = os.path.join(tmp, "main")
    try:
        r = subprocess.run(["git", "worktree", "add", "-q", "--detach", wt, base], capture_output=True, text=True)
        if r.returncode:
            return False, r.stderr.strip()
        for path, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(wt, path)), exist_ok=True)      # main may have lost the folder
            with open(os.path.join(wt, path), "wb") as fh:
                fh.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        for cmd in (["add", "--sparse", "--", *files], ["commit", "-q", "-m", message],
                    ["diff", "--name-only", "--no-renames", "-z", "HEAD^", "HEAD"], ["push", "-q", "origin", "HEAD:main"]):
            r = subprocess.run(["git", "-C", wt, *cmd], capture_output=True, text=True)
            if r.returncode:
                return False, (r.stderr or r.stdout).strip()
            more = set(r.stdout.split("\0")) - {""} - set(files) if cmd[0] == "diff" else ()
            if more:
                return False, f"not pushed: the commit would change {len(more)} other file(s) too ({', '.join(sorted(more)[:3])})"
        return True, ""
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", wt], capture_output=True)
        subprocess.run(["git", "worktree", "prune"], capture_output=True)


# ------------------------------------------------------------------ task 0584b: the queue – the claim taken by itself
# A session whose [full run] is green runs `--claim --when-free`: it adds a line to tasks/QUEUE.md on main, waits, and
# takes the claim itself when the claim is free and no older queued task is still waiting. The queue line is taken out
# in the same commit that writes the claim line. A queued task whose branch goes red, merges, or whose session stops
# waiting (no "seen" for QUEUE_STALE_MIN) is passed over and taken out by the next claim; its reason goes in the log.

QUEUE = "tasks/QUEUE.md"
QUEUE_HEAD = ("# Merge queue – green tasks waiting for the version claim\n\n"
              "One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, \"One merge "
              "at a time\").\n`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – "
              "never edit them by hand.\nThe first task still waiting takes the claim when it is free; its line goes "
              "in the same commit as the claim line.\nFormat: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen "
              "<dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.\n")
QUEUE_LINE = re.compile(rf"^task (?P<task>{TASK_NO}) · (?P<branch>\S+) · queued (?P<when>\d{{1,2}} \w{{3}} \d{{1,2}}:\d{{2}})"
                        rf" · seen (?P<seen>\d{{1,2}} \w{{3}} \d{{1,2}}:\d{{2}})\s*$")
QUEUE_LOG_HEAD = "## Left the queue"
QUEUE_LOG_KEEP = 20                               # log lines kept, newest last
QUEUE_STALE_MIN = 30                              # a line not seen this long: its session stopped waiting – passed over
QUEUE_REFRESH_MIN = 12                            # a waiting session renews its "seen" when it is older than this
QUEUE_POLL_S = 60                                 # how often a waiting session reads main (git fetch: no API call)
QUEUE_API_MIN = 10                                # how often it asks GitHub's API (lesson 0574: the API limit)


def read_queue(text: str) -> list[dict]:
    """The queue's lines in order (oldest first)."""
    return [m.groupdict() for m in (QUEUE_LINE.match(ln.strip()) for ln in (text or "").splitlines()) if m]


def queue_log(text: str) -> list[str]:
    lines = (text or "").splitlines()
    if QUEUE_LOG_HEAD not in lines:
        return []
    return [ln for ln in lines[lines.index(QUEUE_LOG_HEAD) + 1:] if ln.startswith("- ")]


def format_queue_entry(e: dict) -> str:
    return f"task {e['task']} · {e['branch']} · queued {e['when']} · seen {e['seen']}"


def write_queue(text: str, entries: list[dict], log_add=()) -> str:
    """tasks/QUEUE.md with these entries and the log (old lines + ``log_add``, the newest QUEUE_LOG_KEEP)."""
    log = (queue_log(text) + [f"- {ln}" for ln in log_add])[-QUEUE_LOG_KEEP:]
    out = QUEUE_HEAD + "\n" + "".join(format_queue_entry(e) + "\n" for e in entries)
    if log:
        out += "\n" + QUEUE_LOG_HEAD + "\n\n" + "".join(ln + "\n" for ln in log)
    return out


def enqueue(text: str, entry: dict) -> str:
    """The queue with ``entry`` at the end; a task already in it keeps its place (only its line is renewed)."""
    entries = read_queue(text)
    for i, e in enumerate(entries):
        if e["task"] == entry["task"]:
            entries[i] = dict(entry, when=e["when"])
            break
    else:
        entries.append(entry)
    return write_queue(text, entries)


def dequeue(text: str, gone: dict) -> str:
    """The queue without the tasks in ``gone`` (task -> why; a why ends up in the log, '' = no log line)."""
    entries = read_queue(text)
    log = [why for e in entries if e["task"] in gone and (why := gone[e["task"]])]
    return write_queue(text, [e for e in entries if e["task"] not in gone], log)


def queue_ahead(entries: list[dict], task: str) -> list[dict]:
    """The entries before this task's line (all of them when the task is not queued: a plain --claim waits for all)."""
    for i, e in enumerate(entries):
        if e["task"] == task:
            return entries[:i]
    return list(entries)


def branch_state(branch: str, api=None) -> tuple[str, dict | None]:
    """The newest test run of a branch on GitHub (cancelled runs passed over): ('green' | 'red' | 'going' | '?', run)."""
    api = api or gh
    try:
        runs = api(f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?branch={branch}&per_page=10")
        runs = [r for r in runs.get("workflow_runs", []) if r.get("head_branch") == branch
                and r.get("conclusion") != "cancelled"]
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError):
        return "?", None
    if not runs:
        return "?", None
    r = max(runs, key=lambda r: r.get("created_at", ""))
    if r.get("status") in GOING:
        return "going", r
    if r.get("status") == "completed":
        return ("green" if r.get("conclusion") == "success" else "red"), r
    return "?", r


def entry_gone(e: dict, now: datetime, api=None) -> str:
    """Why a queued task is no longer waiting ('' = it still is). Without ``api`` only the free test: its session has
    not renewed its line for QUEUE_STALE_MIN. With it also: its branch's newest run is red, or main has its head."""
    seen = claim_time(e["seen"], now)
    if seen is not None and (now - seen).total_seconds() / 60 > QUEUE_STALE_MIN:
        return f"{_hm(now)} task {e['task']} passed over: its session stopped waiting (last seen {e['seen']})"
    if api is None:
        return ""
    state, run = branch_state(e["branch"], api)
    if state == "red":
        return f"{_hm(now)} task {e['task']} passed over: its branch went red (run {run.get('id', '?')})"
    try:
        sha = api(f"repos/{REPO}/branches/{e['branch']}")["commit"]["sha"]
        if api(f"repos/{REPO}/compare/{sha}...main").get("status") in ("ahead", "identical"):
            return f"{_hm(now)} task {e['task']} taken out: main has its branch's head"
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return ""


def queue_gate(task: str, now: datetime, gone: dict | None = None, api=None) -> tuple[list[dict], dict, str]:
    """Before a claim is written: (queued tasks still waiting ahead of this one, the gone ones -> why, the queue's
    text). ``gone`` = reasons the caller already knows; the others are asked (``api``, default GitHub)."""
    text = _main_text(QUEUE)
    ahead = queue_ahead(read_queue(text), task)
    gone = dict(gone or {})
    for e in ahead:
        if e["task"] not in gone:
            why = entry_gone(e, now, api or gh)
            if why:
                gone[e["task"]] = why
    return [e for e in ahead if e["task"] not in gone], gone, text


def plural_tasks(n: int) -> str:
    return "1 task" if n == 1 else f"{n} tasks"


def describe_queue(text: str, now: datetime) -> list[str]:
    entries = read_queue(text)
    if not entries:
        return ["The merge queue is empty (tasks/QUEUE.md on main)."]
    out = [f"Merge queue ({len(entries)}):"]
    for i, e in enumerate(entries, 1):
        stale = entry_gone(e, now)
        out.append(f"  {i}. task {e['task']} · {e['branch']} · queued {e['when']} · seen {e['seen']}"
                   + ("  (stopped waiting: the next claim passes it over)" if stale else ""))
    return out


def _quiet_fetch() -> bool:
    return subprocess.run(["git", "fetch", "-q", "origin", "main:refs/remotes/origin/main"],
                          capture_output=True).returncode == 0


def claim_when_free(args, now_fn=None, sleep=None, clock=None, api=None) -> int:
    """`--claim --when-free` (task 0584b): queue this task, wait, take the claim in queue order. One call waits at most
    --wait-min minutes (default WAIT_CALL_MIN). Reads main by git every QUEUE_POLL_S seconds and asks GitHub's API at
    most every QUEUE_API_MIN minutes. Exit 0 = claimed (go on with the merge steps), 2 = still waiting (call again –
    the line stays and keeps its place while calls follow each other), 1 = out of the queue (the branch is red or not
    green yet, or an error)."""
    now_fn = now_fn or (lambda: datetime.now(timezone.utc))
    sleep, clock, api = sleep or time.sleep, clock or time.monotonic, api or gh
    branch = args.claim_branch or _git("rev-parse", "--abbrev-ref", "HEAD")
    task = args.task or _current_task(branch)
    if not task:
        print("No task number: work on a branch task/NNNN-… or give --task NNNN.")
        return 2
    trailer = ("\n\n" + "\n".join(args.trailer)) if args.trailer else ""
    end = clock() + 60 * (args.wait_min if getattr(args, "wait_min", None) is not None else WAIT_CALL_MIN)
    last_api, own, gone, status = None, "?", {}, ""
    while True:
        now = now_fn()
        if not _quiet_fetch():
            status = "could not read main from GitHub"
        else:
            qtext = _main_text(QUEUE)
            entries = read_queue(qtext)
            mine = next((e for e in entries if e["task"] == task), None)
            claims = read_claims(_main_text(MERGING))
            if any(is_me(c, task, branch) for c in claims):
                if mine:                           # claimed in an earlier call: only the line is left to take out
                    push_claim(None, f"Merge queue: task {task} holds the claim [skip ci]{trailer}",
                               {QUEUE: dequeue(qtext, {task: ""})})
                print("You hold the version claim already: go on with the merge steps (`--check` before the fast-forward).")
                return 0
            api_due = last_api is None or clock() - last_api >= QUEUE_API_MIN * 60
            if api_due:
                last_api = clock()
                own, run = branch_state(branch, api)
                if own == "red":
                    if mine:
                        push_claim(None, f"Merge queue: task {task} leaves it (red) [skip ci]{trailer}",
                                   {QUEUE: dequeue(qtext, {task: f"{_hm(now)} task {task} left: its branch went red "
                                                                 f"(run {run.get('id', '?')})"})})
                    print(f"Your branch's newest run is red (run {run.get('id', '?')}): out of the merge queue. Fix it, "
                          "push once, and when it is green `--claim --when-free` again (you go to the back).")
                    return 1
                if not mine and own != "green":
                    print("Your branch has no green run yet (" + {"going": "a run is still going",
                          "?": "no run found, or GitHub not reachable"}.get(own, own) + "): the queue takes only green "
                          "tasks. Wait for your `[full run]` (`--wait`), then call this again.")
                    return 1
                gone = {e["task"]: why for e in queue_ahead(entries, task) if (why := entry_gone(e, now, api))}
            if not mine:
                entry = dict(task=task, branch=branch, when=_hm(now), seen=_hm(now))
                ok, err = push_claim(None, f"Merge queue: task {task} queued [skip ci]{trailer}",
                                     {QUEUE: enqueue(qtext, entry)})
                if ok:
                    print(f"Queued: task {task} · {branch} (tasks/QUEUE.md on main).")
                    continue
                status = f"could not write the queue ({err.splitlines()[-1] if err else '?'}) – trying again"
            elif (seen := claim_time(mine["seen"], now)) is None or \
                    (now - seen).total_seconds() / 60 > QUEUE_REFRESH_MIN:
                ok, err = push_claim(None, f"Merge queue: task {task} still waiting [skip ci]{trailer}",
                                     {QUEUE: enqueue(qtext, dict(mine, seen=_hm(now)))})
                if ok:
                    continue
                status = f"could not renew the queue line ({err.splitlines()[-1] if err else '?'}) – trying again"
            else:
                status = _turn(args, task, entries, mine, claims, gone, own, api_due, now)
                if status in (0, 1):
                    return status
        if clock() + QUEUE_POLL_S > end:
            print(f"Still waiting ({status}). Start `--claim --when-free` again now, the same way (exit 2; CLAUDE.md "
                  "section 2: a background command, then end the turn).")
            return 2
        sleep(QUEUE_POLL_S)


def _turn(args, task, entries, mine, claims, gone, own, api_due, now):
    """One look at the queue and the claim for a queued task: 0 = claimed, 1 = error, else the status line."""
    stale = {e["task"]: why for e in queue_ahead(entries, task) if (why := entry_gone(e, now))}
    known = {**gone, **stale}
    live = [e for e in queue_ahead(entries, task) if e["task"] not in known]
    if live:
        status = (f"place {entries.index(mine) + 1} of {len(entries)} – waiting for task "
                  f"{', task '.join(e['task'] for e in live)} first")
    elif own != "green":
        status = "your branch's newest run is not green (a run is going?): waiting for it"
    elif claims and not api_due:
        status = f"first in the queue; the claim is held by task {claims[0]['task']} ({claims[0]['version']})"
    else:
        code = claim(args, now=now, queue_known=known)
        if code == 0:
            return 0
        if code != 1:
            return 1
        held = read_claims(_main_text(MERGING))
        status = ("first in the queue; the claim is held by task " + held[0]["task"]) if held else \
            "first in the queue; the claim push was refused – trying again"
    return status


def claim(args, now: datetime | None = None, queue_known: dict | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    branch = args.claim_branch or _git("rev-parse", "--abbrev-ref", "HEAD")
    task = args.task or _current_task(branch)
    for attempt in range(3):
        if subprocess.run(["git", "fetch", "-q", "origin", "main:refs/remotes/origin/main"]).returncode:
            print("Could not fetch main from GitHub.")
            return 2
        text = _main_text(MERGING)                 # task 0654: read right before writing, every attempt
        blocks = claim_blocks(text)
        claims = [c for _, c, _ in blocks]
        if args.claimed:
            print("\n".join(describe_claims(claims, now) + describe_queue(_main_text(QUEUE), now)))
            return 0
        mine = [(ln, c) for ln, c, _ in blocks if is_me(c, task, branch)]
        others = [(ln, c) for ln, c, _ in blocks if not is_me(c, task, branch)]
        if getattr(args, "check", False):
            state, line = lost_claim(branch, task, _claim_history())
            if line:
                print(line)
            if state == "lost":
                return 3
            if mine and not others:
                print(f"You hold the version claim ({mine[0][1]['version']}): go on.")
                return 0
            if state == "freed":
                return 0
            print("\n".join(describe_claims(claims, now)))
            print(not_only(claims, task, branch) or
                  f"Task {task or '?'} does not hold the version claim: do not fast-forward main; `--claim` when it is "
                  "free (you get a new number).")
            return 3
        note, extra = "", None
        if args.unclaim:
            if not claims:
                print("The claim is free already.")
                return 0
            if not mine and not args.force:
                print("\n".join(describe_claims(claims, now)))
                print(f"Not yours (task {task or '?'}): only the task that holds a claim gives it back.")
                line = lost_claim(branch, task, _claim_history())[1]
                if line:
                    print(line)
                return 1
            gone = mine or others                  # --force (the lead): its own line if it has one, else every line
            new = remove_claims(text, [ln for ln, _ in gone])
            left = read_claims(new)
            g = gone[0][1]
            msg = (f"Version claim: free again (task {g['task']}, {g['version']})" if not left else
                   f"Version claim: taken out for task {g['task']} ({g['version']}), task {left[0]['task']} holds it")
            why = getattr(args, "why", None)
            if why:                                # task 0584b: a claim given back unmerged says so in the log
                qtext = _main_text(QUEUE)
                extra = {QUEUE: write_queue(qtext, read_queue(qtext),
                                            [f"{_hm(now)} task {g['task']} gave the claim back ({g['version']}): {why}"])}
                msg += f": {why}"
        else:
            if not task:
                print("No task number: work on a branch task/NNNN-… or give --task NNNN.")
                return 2
            live, notes = [], []
            for ln, c in others:                   # an expired or merged line is freed, readable or not
                why = claim_expired(c, now)
                if why:
                    notes.append(why[len("merged: "):] if why.startswith("merged: ") else why)
                else:
                    live.append(c)
            if live:
                print("\n".join(describe_claims(live, now)))
                print("Held by another task: do not merge main, do not raise the version, do not push code. Queue for "
                      "it: `--claim --when-free` (CLAUDE.md section 2) takes it when it is your turn.")
                return 1
            if mine and not others:
                print("\n".join(describe_claims(claims, now)))
                print("You hold the claim already.")
                return 0
            if not mine:                           # task 0584b: queued tasks still waiting go first
                ahead, qgone, qtext = queue_gate(task, now, queue_known)
                if ahead:
                    print("\n".join(describe_queue(qtext, now)))
                    print(f"{plural_tasks(len(ahead))} in the merge queue go first: run `--claim --when-free` – it "
                          "queues you and takes the claim when it is your turn.")
                    return 1
                if any(e["task"] in qgone or e["task"] == task for e in read_queue(qtext)):
                    extra = {QUEUE: dequeue(qtext, {**qgone, task: ""})}
            if mine:                               # mine + only expired / merged others: keep mine, free them
                line, version = mine[0][0], mine[0][1]["version"]
            else:
                if args.no_version:
                    version = "no version"
                else:
                    main_v = re.search(r'(?m)^version\s*=\s*"([^"]+)"', _main_text("fresing_render/blender_manifest.toml"))
                    version = next_version(main_v.group(1) if main_v else "0.0.0", _released())
                line = (f"{version} · task {task} · {branch} · claimed "
                        f"{amsterdam(now).strftime('%d %b %H:%M').lstrip('0')}")
            note = "\n".join(notes)
            new = write_claim(text, line, note)
            msg = f"Version claim: {version} for task {task}" + (f" ({notes[0].split(':')[0]})" if notes else "")
        if args.trailer:                           # the session's attribution lines, after a blank line
            msg += "\n\n" + "\n".join(args.trailer)
        ok, err = push_claim(new, msg, extra)
        if ok:
            if args.unclaim:
                print("The claim is free again (tasks/MERGING.md on main)." if not left else
                      f"Your claim line is out of tasks/MERGING.md; task {left[0]['task']} holds the claim.")
                return 0
            return _after_claim(args, task, branch, line, version, note, now)
        print(f"The push to main was refused ({err.splitlines()[-1] if err else '?'}): someone pushed first; reading "
              "the claim again.")
    return 1


def _after_claim(args, task: str, branch: str, line: str, version: str, note: str, now: datetime) -> int:
    """Task 0654: after the claim's push, read main once more. Our line must be the one and only claim line; if another
    showed up beside it, take ours back out at once and say who holds the claim."""
    if subprocess.run(["git", "fetch", "-q", "origin", "main:refs/remotes/origin/main"]).returncode:
        print(f"Claimed: {line} (could not read main again to check it is the only claim: run --check)")
        return 0
    text = _main_text(MERGING)
    claims = read_claims(text)
    if len(claims) == 1 and is_me(claims[0], task, branch):
        print(f"Claimed: {line}")
        if note:
            print(note)
        if version != "no version":
            print(f"Next: python3 tools/stamps.py --land (merges main, writes {version} into the version files, "
                  "every \"next\" stamp, the tour sets and changes/ -> CHANGELOG, one commit), push once (a catch-up "
                  "run when your [full run] was green). Green: fast-forward main, then --unclaim.")
        return 0
    others = [c for c in claims if not is_me(c, task, branch)]
    mine = [ln for ln, c, _ in claim_blocks(text) if is_me(c, task, branch)]
    if mine:
        msg = f"Version claim: taken back by task {task} ({version}) – not the only claim line"
        if args.trailer:
            msg += "\n\n" + "\n".join(args.trailer)
        for _ in range(3):
            ok, err = push_claim(remove_claims(text, mine), msg)
            if ok:
                break
            subprocess.run(["git", "fetch", "-q", "origin", "main:refs/remotes/origin/main"])
            text = _main_text(MERGING)
            mine = [ln for ln, c, _ in claim_blocks(text) if is_me(c, task, branch)]
            if not mine:
                break
        else:
            print(f"Could not take the claim line back out ({err}): tell the lead.")
    print("\n".join(describe_claims(others, now)))
    print(f"Another claim line stood beside yours, so yours was taken back out: do not merge main, do not raise the "
          "version; `--claim` again in about 15 minutes.")
    return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--branch")
    ap.add_argument("--sha")
    ap.add_argument("--run", type=int)
    ap.add_argument("--wait", action="store_true",
                    help="wait for the run to finish, at most --wait-min minutes per call (exit 2: call again)")
    ap.add_argument("--wait-min", type=float, default=None,
                    help=f"minutes one --wait call waits at most (default {WAIT_CALL_MIN:g})")
    ap.add_argument("--log", metavar="JOB_NAME_PART")
    ap.add_argument("--record", action="store_true", help="copy this green full run's times into tools/ci_times.json "
                    "and tools/ci_layout_times.json")
    ap.add_argument("--time", nargs="+", metavar="FILE", help="task 1022: run these new test files (tests/test_x.py, "
                    "tools/ui_test_x.py) here and write their seconds at their top, for the plan")
    ap.add_argument("--fresh", action="append", metavar="TEST",
                    help="with --record: forget the older times of this test file, single test, real-app test or "
                         "PC-check line first (one made shorter on purpose; repeat for several)")
    ap.add_argument("--pieces", action="store_true", help="every test job of the run (--run) with its result and "
                    "planned minutes, as a table (the verdict job's summary; task 0583a)")
    ap.add_argument("--claim", action="store_true", help="take the version claim (tasks/MERGING.md on main)")
    ap.add_argument("--unclaim", action="store_true", help="give the version claim back")
    ap.add_argument("--claimed", action="store_true", help="show the version claim and its age")
    ap.add_argument("--no-version", action="store_true", help="with --claim: a task that raises no version")
    ap.add_argument("--task", help="the task number for --claim / --unclaim (default: from the branch name)")
    ap.add_argument("--claim-branch", help="the branch named in the claim (default: the current branch)")
    ap.add_argument("--check", action="store_true",
                    help="does this branch's task still hold the version claim? (exit 3: lost it – do not fast-forward)")
    ap.add_argument("--force", action="store_true",
                    help="with --unclaim: also another task's claim (the lead only)")
    ap.add_argument("--trailer", action="append", help="a line for the end of the claim's commit message")
    ap.add_argument("--when-free", action="store_true",
                    help="with --claim (task 0584b): join the merge queue (tasks/QUEUE.md) and wait – at most --wait-min "
                         "minutes per call – until it is your turn and the claim is free, then take it (exit 0); exit 2 "
                         "= still waiting, call again; exit 1 = out of the queue (red, or not green yet)")
    ap.add_argument("--why", help="with --unclaim: why the claim goes back unmerged (written in the queue's log)")
    args = ap.parse_args()
    if args.time:
        return time_files(args.time)
    if args.claim and args.when_free:
        return claim_when_free(args)
    if args.claim or args.unclaim or args.claimed or args.check:
        return claim(args)
    if args.pieces:
        run = find_run(args)
        if run is None:
            print("No run found.")
            return 2
        lines, _bad = pieces(run)
        text = "\n".join(["### The pieces of this run", ""] + lines) + "\n"
        print(text)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
                fh.write(text + "\n")
        return 0
    if args.wait:                                  # task 0438: every exit of --wait also says when the claim was lost
        code = wait(args)
        branch = args.claim_branch or args.branch or _git("rev-parse", "--abbrev-ref", "HEAD")
        lost = check_lost(branch, args.task or _current_task(branch))
        return 3 if lost == 3 else code
    return wait(args)


def on_github(sha: str) -> bool:
    """Has GitHub this commit? (False only when it says no.)"""
    try:
        gh(f"repos/{REPO}/commits/{sha}")
    except RuntimeError as exc:
        return not any(w in str(exc) for w in ("404", "422", "Not Found", "No commit found"))
    return True


SKIP_WORDS = ("[skip ci]", "[ci skip]", "[no ci]", "[skip actions]", "[actions skip]")      # GitHub starts no run for these


def no_run_note(sha: str, minutes: float) -> str:
    """Task 0956: what --wait says when GitHub has started no run (seen 29 Dec 2026, task 0883m, dbf2a72a)."""
    if not on_github(sha):
        return f"No run for {sha[:8]}: this commit is not on GitHub – push it, then wait again."
    subject = _git("log", "-1", "--format=%B", sha)
    skip = next((w for w in SKIP_WORDS if w in subject), "")
    if skip:
        return f"No run for {sha[:8]}, and none will come: its commit message holds {skip}."
    # an empty commit starts none either (tried 29 Dec 2026, d5116d2e0): paths-ignore skips a push that changes no file
    branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    return (f"NO RUN: GitHub has started no run for {sha[:8]} in {minutes:.0f} min; calling again does not help "
            "(it lost the push, or the push brought only task-list files: those get none). An older commit's run does "
            "not count for this one, and an empty commit starts none. Start a full run of the branch's newest commit "
            "by hand, then wait again:\n"
            f"  gh api -X POST repos/{REPO}/actions/workflows/{WORKFLOW}/dispatches -f ref={branch}")


def wait(args) -> int:
    asked = time.time()
    end = time.time() + 60 * (args.wait_min if args.wait_min is not None else WAIT_CALL_MIN)
    grace = time.time() + TASK_LIST_GRACE
    while True:
        run = find_run(args)
        # task 0171 (0170's open point): a push of "merge main + report" whose LAST commit touches only tasks/ does get
        # a run (GitHub looks at everything the push brought); it just appears a few seconds after the push
        if run is None and args.wait and not args.run and time.time() < grace:
            time.sleep(15)
            continue
        if run is None and not args.run and only_task_list(commit_of(args)):
            print("No test run for this commit: it changes only the task list (TASKS.md, tasks/), which the "
                  "tests skip. The run of the commit before it counts.")
            return 0
        if run is None:
            if args.wait and not args.run and time.time() - asked >= NO_RUN_S:
                print(no_run_note(commit_of(args), (time.time() - asked) / 60))
                return 1
            if args.wait and time.time() < end:
                time.sleep(15)
                continue
            print("No run for this commit yet (GitHub starts one a few seconds after a push; "
                  "an unpushed commit has none).")
            if args.wait:
                print(still_running_note())
            return 2
        if args.wait and run["status"] != "completed" and time.time() < end:
            time.sleep(30)
            continue
        code = show(run, args.log)
        if args.wait and run["status"] != "completed":
            print(still_running_note())
        return record(run, args.fresh or ()) if args.record and run["status"] == "completed" else code


if __name__ == "__main__":
    sys.exit(main())
