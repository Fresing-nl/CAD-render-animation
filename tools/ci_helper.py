"""Task 0466: free job slots go to the runs that wait – a helper run on the same commit.

Task 0400 gives each work-in-progress run a width (`max-parallel`) when it starts, and GitHub cannot change it later:
ten runs that start together get 2 jobs each and keep 2 after the others have finished (30 Nov 17:2x: 8 runs, 14 of 40
slots busy, jobs held back for up to 3 hours). Two pieces fix that, without ever cancelling a started job:

- **The sweep** (`--sweep`; run by every precheck and every verdict – a run's start and its end): it counts the jobs
  running now, keeps the reserve of task 0400 free, and for a run with at least `HELPER_MIN` jobs held back it starts a
  **helper run** on the same commit (`workflow_dispatch` of tests.yml with `helper_for`, `sha`, `groups`) that runs
  the last of those held groups all at once – the claim holder's run first (a run that started as work in progress
  before its task took the claim), then the oldest. Never while a run on main, the claim holder's or a run started by
  hand waits for a runner; at most one helper per commit; none for a run whose branch has
  moved on (it is stale); GitHub not reachable → no helper (the run goes on as before). It also cancels a helper whose
  own run was cancelled (a newer push): nothing would use its result.
- **Each test job's first step** (`--job "<the job's name>"`): it looks at the same job in the twin run (the helper of
  this run, or – in a helper – the run it helps). Whoever *started* that group first runs it; the other one does not
  run it again: the original run's job takes the helper's result (green → passed at once, red → failed, still going →
  it waits for it), a helper's job hands the group back when the original run has started it. So the original run's
  jobs and verdict always carry the real result: "the newest run of the branch head is green" (tools/ci_status.py, the
  merge train) needs no second look. A re-run (attempt 2 and on) always runs its tests itself.

The original run's precheck prints its plan (`PLAN: {...}` in its log): the helper's precheck takes its groups from
there (tools/ci_precheck.py `--helper-for`). Plain standard library: the job step runs on the runner's own Python.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ci_precheck as P  # noqa: E402

HELPER_MIN = 3             # a run gets a helper only for at least this many held jobs (and this many free slots)
HELD_AFTER = 120           # s: a job queued this long while slots are free is held back by max-parallel
TITLE = "Helper for run "  # the helper run's name (tests.yml run-name): "Helper for run 46462509723"
POLL = 60                  # s between two looks at the twin job while waiting (one API call each)
ERRORS_FOR = 600           # s of GitHub errors in a row while waiting before the job gives up waiting
LATE_SHARE = 0.6           # a job that waited runs its own tests only with this share of its time limit left …
SETUP_MIN = 5              # … or, when its group's usual minutes are known, with 1.3 x those + this much left
FAILED = 3                 # --job's exit code for "this group is red in the twin run" (any other failure: run the tests)
KINDS = ("pytest", "demo", "realapp")
TEST_STEPS = ("Test suite (pytest", "Real-app tests", "Packaged self-test", "Test suite verdict")
PLAN_RE = re.compile(r"^(?:\S+Z )?PLAN: (\{.*\})\s*$", re.M)


# ---------------------------------------------------------------------------------------------- names and plans

def job_name(kind: str, g: dict) -> str:
    """The name tests.yml gives a matrix job (`name:` of suite / demo / real-app)."""
    if kind == "pytest":
        return f"Linux - test suite {g['name']}" + (" + packaged self-test" if g.get("selftest") else "")
    if kind == "demo":
        return f"Linux - test suite {g['name']}"
    return f"Linux - real app {g['name']}"


def plan_jobs(plan: dict) -> list[tuple[str, str, dict]]:
    """(job name, kind, group) of a plan's test matrices, in the plan's order (GitHub starts a matrix in its order)."""
    return [(job_name(k, g), k, g) for k in KINDS for g in plan.get(k) or []]


def plan_line(plan: dict, par: dict | None = None) -> str:
    """The run's test matrices and their widths (max-parallel) as one log line."""
    body = {k: plan.get(k) or [] for k in KINDS}
    body["par"] = {k: (par or {}).get(k, len(body[k])) for k in KINDS}
    return "PLAN: " + json.dumps(body, separators=(",", ":"))


def read_plan(log: str) -> dict | None:
    m = PLAN_RE.search(log or "")
    try:
        return json.loads(m.group(1)) if m else None
    except ValueError:
        return None


def title(run_id) -> str:
    return f"{TITLE}{run_id}"


def is_helper(run: dict) -> bool:
    return run.get("event") == "workflow_dispatch" and str(run.get("display_title") or "").startswith(TITLE)


def helped(run: dict) -> str:
    """The id of the run a helper run helps ('' for any other run)."""
    return str(run["display_title"])[len(TITLE):].split()[0] if is_helper(run) else ""


def started(job: dict | None) -> bool:
    """A job that a runner has taken (a held job is "queued", with started_at = created_at and no runner)."""
    return bool(job) and (job.get("status") == "in_progress" and bool(job.get("runner_name"))
                          or job.get("status") == "completed")


def held(job: dict, now: datetime) -> bool:
    if job.get("status") != "queued" or job.get("runner_name"):
        return False
    t = _when(job.get("created_at"))
    return t is not None and (now - t).total_seconds() >= HELD_AFTER


def _when(iso: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None


def ran_tests(job: dict) -> str:
    """'success' when the job's test steps ran green, 'failure' only when a test step failed (or hung until the job's
    time limit), '' when the tests did not really run: setup failed, the job was cancelled or lost its runner, or the
    group was handed over / taken from a twin run (review of task 0466: a cancelled helper is no red result)."""
    steps = [s for s in job.get("steps") or [] if str(s.get("name", "")).startswith(TEST_STEPS)]
    concl = [s.get("conclusion") for s in steps]
    if "failure" in concl:
        return "failure"
    if job.get("conclusion") == "timed_out" and "cancelled" in concl:
        return "failure"                                  # the tests themselves ran into the time limit
    ran = [c for c in concl if c not in (None, "skipped")]
    return "success" if ran and all(c == "success" for c in ran) else ""


# ---------------------------------------------------------------------------------------------- GitHub

def going_runs(api) -> list[dict]:
    seen, out = set(), []
    for status in ("in_progress", "queued"):
        for r in api(f"repos/{P.REPO}/actions/workflows/{P.WORKFLOW}/runs?status={status}&per_page=100")["workflow_runs"]:
            if r["id"] not in seen:
                seen.add(r["id"])
                out.append(r)
    return out


def jobs_of(run_id, api) -> list[dict]:
    return api(f"repos/{P.REPO}/actions/runs/{run_id}/jobs?per_page=100")["jobs"]


def helpers_of(run: dict, api, runs: list[dict] | None = None, any_run: bool = False) -> list[dict]:
    """The helper runs of this run (any state), oldest first; any_run: every helper on this run's commit."""
    runs = P.runs_of(run["head_sha"], api) if runs is None else runs
    return sorted([r for r in runs if is_helper(r) and (any_run or helped(r) == str(run["id"]))],
                  key=lambda r: int(r["id"]))


def precheck_log(jobs: list[dict]) -> str:
    pre = [j for j in jobs if j["name"].startswith("Precheck")]
    if not pre:
        return ""
    r = subprocess.run(["gh", "api", f"repos/{P.REPO}/actions/jobs/{pre[0]['id']}/logs"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def branch_head(branch: str, api) -> str:
    return api(f"repos/{P.REPO}/branches/{branch}")["commit"]["sha"]


def task_list_only(files: list[str]) -> bool:
    return bool(files) and all(f == "TASKS.md" or f.startswith("tasks/") for f in files)


def moved_on(branch: str, sha: str, api, head_of=branch_head) -> bool:
    """Has the branch moved past this commit with more than the task list? (a report or "running" push changes only
    TASKS.md / tasks/, starts no run and leaves the run as it was – such a run still gets help)"""
    head = head_of(branch, api)
    if head == sha:
        return False
    try:
        files = [f["filename"] for f in api(f"repos/{P.REPO}/compare/{sha}...{head}").get("files", [])]
    except Exception:
        return False                      # not sure: a helper is stopped only for certain (review of task 0466)
    return not task_list_only(files)


def gh_post(path: str, body: dict | None = None) -> bool:
    cmd = ["gh", "api", "-X", "POST", path] + (["--input", "-"] if body is not None else [])
    r = subprocess.run(cmd, input=json.dumps(body) if body is not None else None, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"::warning title=Helper::gh api POST {path}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.returncode == 0


def claim_from_main(api) -> dict | None:
    """The version claim on main through the API (the verdict job has no copy of main)."""
    import base64
    import ci_status
    data = api(f"repos/{P.REPO}/contents/{P.MERGING}?ref=main")
    return ci_status.read_claim(base64.b64decode(data.get("content", "")).decode("utf-8", "replace"))


# ---------------------------------------------------------------------------------------------- the sweep

def merge_path(run: dict, claim: dict | None) -> bool:
    """main, the claim holder's branch, or a run started by hand (not a helper): never waits behind a helper."""
    return (run.get("head_branch") == "main" or bool(claim and run.get("head_branch") == claim.get("branch"))
            or (run.get("event") == "workflow_dispatch" and not is_helper(run)))


def narrow(plan: dict | None) -> bool:
    """Was this run started with fewer jobs at once than it has (task 0400's width)? Only such a run holds jobs back:
    a queued job of any other run waits for a runner."""
    par = (plan or {}).get("par") or {}
    return any(int(par.get(k, 0) or 0) < len(plan.get(k) or []) for k in KINDS) if par else False


def to_take(plan: dict, held_names: set[str], k: int) -> list[str]:
    """Which held groups a helper takes: in each matrix the run itself starts its next `par` held groups when its
    running ones end, so those stay; of the rest, the last ones of every matrix in turn (review point 7)."""
    par = plan.get("par") or {}
    tails = []
    for kind in KINDS:
        names = [job_name(kind, g) for g in plan.get(kind) or [] if job_name(kind, g) in held_names]
        tails.append(names[int(par.get(kind, 1) or 1):])
    take = []
    while len(take) < k and any(tails):
        for t in tails:
            if t and len(take) < k:
                take.append(t.pop())
    order = [n for n, _k, _g in plan_jobs(plan)]
    return sorted(take, key=order.index)


def capacity(runs: list[dict], jobs: dict, claim: dict | None, now: datetime, plans) -> tuple[int, str, list[str]]:
    """(free slots for helpers, '' or why a merge waits, lines). Busy = every job running plus every queued job that
    is not held back by its run's own width (about to take a runner). `plans(run)` reads a run's plan, only asked for
    a merge-path run with a job queued longer than a moment."""
    running = sum(1 for js in jobs.values() for j in js if j.get("status") == "in_progress" and j.get("runner_name"))
    young = sum(1 for js in jobs.values() for j in js
                if j.get("status") == "queued" and not j.get("runner_name") and not held(j, now))
    reserve = P.MERGE_RESERVE if claim else P.IDLE_RESERVE
    free = P.SLOTS - reserve - running - young
    lines = [f"{running} jobs running, {young} about to start, reserve {reserve} "
             f"({'claim held' if claim else 'no claim'}) → {max(0, free)} of {P.SLOTS} slots free"]
    for r in runs:
        if not merge_path(r, claim):
            continue
        queued = [j for j in jobs[r["id"]] if j.get("status") == "queued" and not j.get("runner_name")]
        if not queued:
            continue
        if any(not held(j, now) for j in queued) or not narrow(plans(r)):      # it waits for a runner, whatever age
            return free, f"run {r['id']} ({r.get('head_branch')}, merge path) waits for a runner: no helper now", lines
    return free, "", lines


def sweep(api, claim: dict | None, now: datetime | None = None, log_of=precheck_log, head_of=branch_head,
          own_width: int = 0) -> tuple[list[str], list[dict], list[str]]:
    """(lines for the log, helpers to start {run, branch, sha, groups}, helper runs to cancel). own_width: the jobs
    the sweeping run is about to start itself (a precheck's sweep runs before its own test jobs exist)."""
    now = now or datetime.now(timezone.utc)
    try:
        runs = going_runs(api)
        jobs = {r["id"]: jobs_of(r["id"], api) for r in runs}
    except Exception as exc:                          # GitHub not reachable: today's behaviour
        return [f"GitHub not reachable ({str(exc)[:120]}): no helper run"], [], []
    plans: dict = {}

    def plan_of(r):
        if r["id"] not in plans:
            plans[r["id"]] = read_plan(log_of(jobs[r["id"]]))
        return plans[r["id"]]

    start, cancel = [], []
    try:
        free, waits, lines = capacity(runs, jobs, claim, now, plan_of)
    except Exception as exc:
        return [f"could not count the slots ({str(exc)[:120]}): no helper run"], [], []
    if own_width:
        free -= own_width
        lines.append(f"this run starts {own_width} jobs itself → {max(0, free)} left for helpers")
    by_id = {str(r["id"]): r for r in runs}

    for h in runs:                                    # a helper nothing will use any more (a newer push): stop it
        rid = helped(h)
        if not rid:
            continue
        try:
            orig = by_id.get(rid) or api(f"repos/{P.REPO}/actions/runs/{rid}")
            if orig.get("status") == "completed" and orig.get("conclusion") == "cancelled":
                why = f"its run {rid} was cancelled"
            elif moved_on(h["head_branch"], h["head_sha"], api, head_of):
                why = "its branch has moved on"
            else:
                continue
        except Exception:
            continue
        cancel.append(str(h["id"]))
        lines.append(f"helper run {h['id']}: {why} – the helper is cancelled too")

    if waits:
        return lines + [waits], start, cancel

    cands = []
    for r in runs:
        if r.get("head_branch") == "main" or is_helper(r) or r.get("event") != "push":
            continue
        h = [j for j in jobs[r["id"]] if held(j, now) and j["name"].startswith(P.TEST_JOBS)]
        if h:
            cands.append((r, h))
    if not cands:
        lines.append("no run has jobs held back")
    first = lambda c: (not merge_path(c[0], claim), c[0].get("created_at", ""))   # noqa: E731 – the claim holder first
    for r, h in sorted(cands, key=first):
        tag = f"run {r['id']} ({r.get('head_branch')}): {len(h)} held"
        if len(h) < HELPER_MIN:
            lines.append(f"{tag} – fewer than {HELPER_MIN}: no helper")
            continue
        if free < HELPER_MIN:
            lines.append(f"{tag} – only {max(0, free)} slots free: no helper")
            continue
        try:
            if any(helped(x) for x in runs if x["head_sha"] == r["head_sha"]) or helpers_of(r, api, any_run=True):
                lines.append(f"{tag} – its commit has its helper already (one per commit)")
                continue
            if head_of(r["head_branch"], api) != r["head_sha"]:
                # a helper is dispatched on the branch, so it would test the branch's head: only while that IS this
                # run's commit (after a report push it would be another commit, which no job of this run looks at)
                lines.append(f"{tag} – its branch has a newer commit: no helper")
                continue
            plan = plan_of(r)
        except Exception as exc:
            lines.append(f"{tag} – could not look ({str(exc)[:100]}): no helper")
            continue
        if not plan or not plan.get("par"):
            lines.append(f"{tag} – no plan in its precheck's log (an older run): no helper")
            continue
        if not narrow(plan):
            lines.append(f"{tag} – it runs every job at once: its jobs wait for runners, not for its width")
            continue
        take = to_take(plan, {j["name"] for j in h}, free)
        if len(take) < HELPER_MIN:
            lines.append(f"{tag} – only {len(take)} beyond what it starts next itself: no helper")
            continue
        start.append({"run": str(r["id"]), "branch": r["head_branch"], "sha": r["head_sha"], "groups": take})
        free -= len(take)
        lines.append(f"{tag} → helper run with {len(take)} of them at once "
                     f"({', '.join(t.split(' - ', 1)[1] for t in take)})")
    return lines, start, cancel


def start_helper(h: dict, post=gh_post) -> bool:
    return post(f"repos/{P.REPO}/actions/workflows/{P.WORKFLOW}/dispatches",
                {"ref": h["branch"], "inputs": {"helper_for": h["run"], "sha": h["sha"],
                                                "groups": json.dumps(h["groups"])}})


def do_sweep(api=P.gh_api, claim: dict | None = None, post=gh_post, **kw) -> list[str]:
    """The sweep and its actions; the lines say what was decided and done."""
    lines, start, cancel = sweep(api, claim, **kw)
    for rid in cancel:
        if not post(f"repos/{P.REPO}/actions/runs/{rid}/cancel"):
            lines.append(f"could not cancel helper run {rid}")
    for h in start:
        if not start_helper(h, post):
            lines.append(f"could not start the helper of run {h['run']}")
    return lines


# ---------------------------------------------------------------------------------------------- the helper's plan

def helper_plan(helper_for: str, sha: str, groups: str, own_sha: str, own_run: str, api=P.gh_api,
                log_of=precheck_log, claim: dict | None = None, now: datetime | None = None,
                ) -> tuple[str, str, dict | None]:
    """In the helper's precheck: ('helper', why, plan) or ('stale', why, None) when there is nothing to help with. It
    counts the slots again (a minute has passed since the sweep) and takes fewer groups when fewer are free."""
    now = now or datetime.now(timezone.utc)
    if own_sha != sha:                    # the run's jobs look for their twin on their own commit only
        return "stale", f"helper of run {helper_for}: the branch has moved on ({own_sha[:7]} ≠ {sha[:7]})", None
    orig = api(f"repos/{P.REPO}/actions/runs/{helper_for}")
    if orig.get("status") == "completed":
        return "stale", f"helper of run {helper_for}: that run has finished ({orig.get('conclusion')})", None
    earlier = [r for r in helpers_of(orig, api, any_run=True) if int(r["id"]) < int(own_run)]
    if earlier:
        return "stale", f"helper of run {helper_for}: run {earlier[0]['id']} helps this commit already", None
    plan = read_plan(log_of(jobs_of(helper_for, api)))
    if not plan:
        return "stale", f"helper of run {helper_for}: no plan in its precheck's log", None
    runs = [r for r in going_runs(api) if str(r["id"]) != str(own_run)]
    jobs = {r["id"]: jobs_of(r["id"], api) for r in runs}
    free, waits, _lines = capacity(runs, jobs, claim, now, lambda r: read_plan(log_of(jobs[r["id"]])))
    if waits:
        return "stale", f"helper of run {helper_for}: {waits}", None
    order = [n for n in json.loads(groups or "[]")]
    mine = [j for j in jobs.get(int(helper_for), jobs.get(helper_for, [])) if j["name"] in order]
    order = [n for n in order if not any(j["name"] == n and started(j) for j in mine)]   # started there meanwhile
    want = set(order[-free:]) if free > 0 else set()
    out = {k: [] for k in KINDS}
    for name, kind, g in plan_jobs(plan):
        if name in want:
            out[kind].append(g)
    n = sum(len(v) for v in out.values())
    if n < min(HELPER_MIN, len(order)) or not n:
        return "stale", (f"helper of run {helper_for}: only {max(0, free)} slots free now for "
                         f"{len(order)} groups – nothing to help with"), None
    return "helper", (f"helper of run {helper_for} (commit {sha[:7]}): {n} of its held groups, all at once "
                      f"({max(0, free)} slots free now) – each group runs here or there, whichever starts it first"), out


# ---------------------------------------------------------------------------------------------- a job's first step

def decide_job(name: str, me: dict | None, twin: dict | None, i_am_helper: bool, twin_run: dict | None,
               attempt: int = 1) -> tuple[str, str]:
    """('run' | 'skip' | 'fail' | 'wait', why) for one test job, from its twin job in the other run."""
    if attempt > 1:
        return "run", "a re-run runs its tests itself"
    if twin_run is None or twin is None:
        return "run", "no twin run of this group" if twin_run is None else "the twin run does not have this group"
    tid = twin_run["id"]
    if i_am_helper:
        if twin_run.get("status") == "completed" and twin_run.get("conclusion") == "cancelled":
            return "skip", f"run {tid} was cancelled: nothing needs this group any more"
        if not started(twin):
            return "run", f"run {tid} has not started this group: this helper runs it"
        if _first(twin, me):
            return "skip", f"run {tid} started this group first – it runs it there (handed back)"
        return "run", f"this helper started the group before run {tid} did"
    if not started(twin):
        return "run", f"helper run {tid} has not started this group: this run runs it"
    if twin.get("status") != "completed":
        return ("wait", f"helper run {tid} runs this group already – waiting for its result") if _first(twin, me) \
            else ("run", f"this job started the group before helper run {tid} did")
    got = ran_tests(twin)
    if got == "success" and twin.get("conclusion") == "success":
        return "skip", f"passed in helper run {tid} on the same commit – not run again"
    if got == "failure":
        return "fail", f"this group failed in helper run {tid} on the same commit (see that run's job)"
    return "run", f"helper run {tid} did not run this group's tests ({twin.get('conclusion')}): run here"


def _first(twin: dict, me: dict | None) -> bool:
    """Did the twin job start before this one? (ties: the original run's job counts as first)"""
    if not me or not me.get("started_at"):
        return True
    a, b = _when(twin.get("started_at")), _when(me.get("started_at"))
    if a is None or b is None:
        return True
    return a < b or (a == b and twin.get("_original", False))


def time_left(me: dict | None, timeout_min: float, now: datetime) -> float:
    """Minutes this job has left before its time limit."""
    t = _when((me or {}).get("started_at"))
    return timeout_min if t is None else timeout_min - (now - t).total_seconds() / 60


def time_enough(me: dict | None, timeout_min: float, now: datetime, group_min: float = 0) -> bool:
    """Has a job that waited enough time left to run its tests itself?"""
    need = 1.3 * group_min + SETUP_MIN if group_min > 0 else LATE_SHARE * timeout_min
    return time_left(me, timeout_min, now) >= min(need, timeout_min)


def job_step(name: str, run_id: str, sha: str, helper_for: str, attempt: int, runner: str, api=P.gh_api,
             sleep=time.sleep, out=print, timeout_min: float = 40, now=lambda: datetime.now(timezone.utc),
             group_min: float = 0) -> str:
    """The first step of a test job: 'run' (the steps after it run), 'skip' (passed elsewhere / handed back) or
    'fail'. Any trouble asking GitHub before waiting: 'run' (as before task 0466). While it waits it looks at the twin
    job alone, once a minute, and rides out errors; a job that has waited and then must run its tests itself with too
    little time left fails with "re-run this job" instead of running into its time limit (a re-run runs its tests)."""
    if attempt > 1:
        out("a re-run: this job runs its tests")
        return "run"
    try:
        if helper_for:
            twin_run = api(f"repos/{P.REPO}/actions/runs/{helper_for}")
        else:
            hs = [r for r in P.runs_of(sha, api) if helped(r) == str(run_id)]
            twin_run = min(hs, key=lambda r: int(r["id"])) if hs else None
        twin = me = None
        if twin_run is not None:
            twin = next((j for j in jobs_of(twin_run["id"], api) if j["name"] == name), None)
            if twin is not None and helper_for:
                twin["_original"] = True
            mine = [j for j in jobs_of(run_id, api) if j["name"] == name]
            me = next((j for j in mine if j.get("runner_name") == runner), mine[0] if mine else None)
    except Exception as exc:
        out(f"could not ask GitHub about a twin run ({str(exc)[:160]}): this job runs its tests")
        return "run"
    waited, errors = False, 0
    while True:
        what, why = decide_job(name, me, twin, bool(helper_for), twin_run, attempt)
        if what == "run" and waited and not time_enough(me, timeout_min, now(), group_min):
            out(f"{why} – but this job waited for it and has too little time left: re-run this job (a re-run runs "
                "its tests)")
            return "fail"
        out(why)
        if what != "wait":
            return what
        waited = True
        sleep(POLL)
        try:
            twin = dict(api(f"repos/{P.REPO}/actions/jobs/{twin['id']}"), _original=twin.get("_original", False))
            errors = 0
        except Exception as exc:
            errors += 1
            out(f"could not look at the helper's job ({str(exc)[:120]}) – trying again")
            if errors * POLL >= ERRORS_FOR:
                what, why = "run", "GitHub did not answer for a while"
                if not time_enough(me, timeout_min, now(), group_min):
                    out(f"{why} and too little time is left: re-run this job (a re-run runs its tests)")
                    return "fail"
                out(f"{why}: this job runs its tests")
                return "run"


# ---------------------------------------------------------------------------------------------- main

def _number(text: str) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        return 0.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweep", action="store_true", help="start helper runs for runs with jobs held back")
    ap.add_argument("--job", help="the first step of a test job: its name as tests.yml gives it")
    a = ap.parse_args(argv)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if a.sweep:
        try:
            claim = claim_from_main(P.gh_api)
        except Exception as exc:
            claim = None
            print(f"could not read the version claim ({str(exc)[:120]}): counted as none")
        lines = do_sweep(P.gh_api, claim)
        text = "\n".join(["### Helper runs (task 0466)", ""] + [f"- {ln}" for ln in lines]) + "\n"
        print(text)
        if summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(text)
        return 0
    if a.job:
        notes = []
        what = job_step(a.job, os.environ.get("GITHUB_RUN_ID", "0"), os.environ.get("GITHUB_SHA", ""),
                        os.environ.get("HELPER_FOR", ""), int(os.environ.get("GITHUB_RUN_ATTEMPT", "1") or 1),
                        os.environ.get("RUNNER_NAME", ""), out=lambda t: (notes.append(t), print(t, flush=True)),
                        timeout_min=float(os.environ.get("TIMEOUT_MIN", "40") or 40),
                        group_min=_number(os.environ.get("GROUP_MIN", "")))
        last = notes[-1] if notes else ""
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
                fh.write(f"run={'true' if what == 'run' else 'false'}\n")
        if summary and what != "run":
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(f"### {'♻️' if what == 'skip' else '❌'} {a.job}: {last}\n")
        if what == "fail":
            print(f"::error title=Helper run::{last}")
            return FAILED
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
