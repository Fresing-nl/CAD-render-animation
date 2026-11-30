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
WAIT_STEP = 30             # s between two looks at the twin job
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


def plan_line(plan: dict) -> str:
    return "PLAN: " + json.dumps({k: plan.get(k) or [] for k in KINDS}, separators=(",", ":"))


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
    """'success' / 'failure' when the job's test steps ran (the worst of them), '' when they did not (setup failed,
    or the group was handed over / taken from a twin run)."""
    steps = [s for s in job.get("steps") or [] if str(s.get("name", "")).startswith(TEST_STEPS)]
    concl = [s.get("conclusion") for s in steps if s.get("conclusion") not in (None, "skipped")]
    if not concl:
        return "failure" if job.get("conclusion") == "timed_out" else ""
    return "success" if all(c == "success" for c in concl) else "failure"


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


def helpers_of(run: dict, api, runs: list[dict] | None = None) -> list[dict]:
    """The helper runs of this run (any state), oldest first."""
    runs = P.runs_of(run["head_sha"], api) if runs is None else runs
    return sorted([r for r in runs if helped(r) == str(run["id"])], key=lambda r: int(r["id"]))


def precheck_log(jobs: list[dict]) -> str:
    pre = [j for j in jobs if j["name"].startswith("Precheck")]
    if not pre:
        return ""
    r = subprocess.run(["gh", "api", f"repos/{P.REPO}/actions/jobs/{pre[0]['id']}/logs"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def branch_head(branch: str, api) -> str:
    return api(f"repos/{P.REPO}/branches/{branch}")["commit"]["sha"]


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


def sweep(api, claim: dict | None, now: datetime | None = None, log_of=precheck_log, head_of=branch_head) \
        -> tuple[list[str], list[dict], list[str]]:
    """(lines for the log, helpers to start {run, branch, sha, groups}, helper runs to cancel)."""
    now = now or datetime.now(timezone.utc)
    try:
        runs = going_runs(api)
        jobs = {r["id"]: jobs_of(r["id"], api) for r in runs}
    except Exception as exc:                          # GitHub not reachable: today's behaviour
        return [f"GitHub not reachable ({str(exc)[:120]}): no helper run"], [], []
    lines, start, cancel = [], [], []
    by_id = {str(r["id"]): r for r in runs}
    running = sum(1 for js in jobs.values() for j in js if j.get("status") == "in_progress" and j.get("runner_name"))
    reserve = P.MERGE_RESERVE if claim else P.IDLE_RESERVE
    free = P.SLOTS - reserve - running
    lines.append(f"{running} jobs running, reserve {reserve} ({'claim held' if claim else 'no claim'}) → "
                 f"{max(0, free)} of {P.SLOTS} slots free")

    for h in runs:                                    # a helper whose own run was cancelled (a newer push): stop it
        rid = helped(h)
        if not rid or rid in by_id:
            continue
        try:
            orig = api(f"repos/{P.REPO}/actions/runs/{rid}")
        except Exception:
            continue
        if orig.get("status") == "completed" and orig.get("conclusion") == "cancelled":
            cancel.append(str(h["id"]))
            lines.append(f"helper run {h['id']}: its run {rid} was cancelled – the helper is cancelled too")

    # a merge-path job about to get a runner (queued a moment) comes first; one queued longer while slots stand free is
    # held by its own run's width (a run that started as work in progress and whose task took the claim since): that
    # run is a candidate below, and the first one
    waiting = [r for r in runs if merge_path(r, claim)
               and any(j.get("status") == "queued" and not j.get("runner_name") and not held(j, now)
                       for j in jobs[r["id"]])]
    if waiting:
        r = waiting[0]
        lines.append(f"run {r['id']} ({r.get('head_branch')}, merge path) waits for a runner: no helper now")
        return lines, start, cancel

    cands = []
    for r in runs:
        if r.get("head_branch") == "main" or is_helper(r) or r.get("event") != "push":
            continue
        h = [j for j in jobs[r["id"]] if held(j, now) and j["name"].startswith(P.TEST_JOBS)]
        if h:
            cands.append((r, h))
    if not cands:
        lines.append("no run has jobs held back")
    helped_now = {helped(r) for r in runs if is_helper(r)}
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
            if str(r["id"]) in helped_now or helpers_of(r, api):
                lines.append(f"{tag} – it has its helper already (one per commit)")
                continue
            if head_of(r["head_branch"], api) != r["head_sha"]:
                lines.append(f"{tag} – its branch has moved on (stale): no helper")
                continue
            plan = read_plan(log_of(jobs[r["id"]]))
        except Exception as exc:
            lines.append(f"{tag} – could not look ({str(exc)[:100]}): no helper")
            continue
        if not plan:
            lines.append(f"{tag} – no plan in its precheck's log (an older run): no helper")
            continue
        names = {j["name"] for j in h}
        order = [n for n, _k, _g in plan_jobs(plan) if n in names]
        k = min(len(order), free)
        if k < HELPER_MIN:
            lines.append(f"{tag} – {len(order)} of them in its plan: no helper")
            continue
        take = order[-k:]                             # the run itself goes on from the front of its matrices
        start.append({"run": str(r["id"]), "branch": r["head_branch"], "sha": r["head_sha"], "groups": take})
        free -= k
        lines.append(f"{tag} → helper run with {k} of them at once ({', '.join(t.split(' - ', 1)[1] for t in take)})")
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
                log_of=precheck_log) -> tuple[str, str, dict | None]:
    """In the helper's precheck: ('helper', why, plan) or ('stale', why, None) when there is nothing to help with."""
    if own_sha != sha:
        return "stale", f"helper of run {helper_for}: the branch has moved on ({own_sha[:7]} ≠ {sha[:7]})", None
    orig = api(f"repos/{P.REPO}/actions/runs/{helper_for}")
    if orig.get("status") == "completed":
        return "stale", f"helper of run {helper_for}: that run has finished ({orig.get('conclusion')})", None
    earlier = [r for r in helpers_of(orig, api) if int(r["id"]) < int(own_run)]
    if earlier:
        return "stale", f"helper of run {helper_for}: run {earlier[0]['id']} helps it already (one per commit)", None
    plan = read_plan(log_of(jobs_of(helper_for, api)))
    if not plan:
        return "stale", f"helper of run {helper_for}: no plan in its precheck's log", None
    want = set(json.loads(groups or "[]"))
    out = {k: [] for k in KINDS}
    for name, kind, g in plan_jobs(plan):
        if name in want:
            out[kind].append(g)
    n = sum(len(v) for v in out.values())
    if not n:
        return "stale", f"helper of run {helper_for}: none of the groups it was given is in that run's plan", None
    return "helper", (f"helper of run {helper_for} (same commit {sha[:7]}): {n} of its held groups, all at once – "
                      "each group runs here or there, whichever starts it first"), out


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


def job_step(name: str, run_id: str, sha: str, helper_for: str, attempt: int, runner: str, api=P.gh_api,
             sleep=time.sleep, out=print) -> str:
    """The first step of a test job: 'run' (the steps after it run), 'skip' (passed elsewhere / handed back) or
    'fail'. Any trouble asking GitHub: 'run' (as before task 0466)."""
    try:
        if attempt > 1:
            out("a re-run: this job runs its tests")
            return "run"
        if helper_for:
            twin_run = api(f"repos/{P.REPO}/actions/runs/{helper_for}")
        else:
            hs = [r for r in P.runs_of(sha, api) if helped(r) == str(run_id)]
            twin_run = min(hs, key=lambda r: int(r["id"])) if hs else None
        while True:
            twin = me = None
            if twin_run is not None:
                twin = next((j for j in jobs_of(twin_run["id"], api) if j["name"] == name), None)
                if twin is not None and helper_for:
                    twin["_original"] = True
                mine = [j for j in jobs_of(run_id, api) if j["name"] == name]
                me = next((j for j in mine if j.get("runner_name") == runner), mine[0] if mine else None)
            what, why = decide_job(name, me, twin, bool(helper_for), twin_run, attempt)
            if what != "wait":
                out(why)
                return what
            out(why)
            sleep(WAIT_STEP)
            twin_run = api(f"repos/{P.REPO}/actions/runs/{twin_run['id']}")
    except Exception as exc:
        out(f"could not ask GitHub about a twin run ({str(exc)[:160]}): this job runs its tests")
        return "run"


# ---------------------------------------------------------------------------------------------- main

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
                        os.environ.get("RUNNER_NAME", ""), out=notes.append)
        for n in notes:
            print(n)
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
