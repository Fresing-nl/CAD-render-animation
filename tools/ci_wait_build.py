"""Wait until this run's build job is done (task 0583a): the Windows jobs prepare while the build runs.

    python tools/ci_wait_build.py [--job "Build the Windows installer zip"] [--queue-min 60] [--timeout-min 26]

A Windows job of tests.yml starts with the precheck, not after the build: it checks out, sets up Python and takes
Blender's zip from the cache while the build runs, then calls this. Exit 0 when the build job finished green (its files
can be downloaded with actions/download-artifact, no run id needed: same run), 1 when it failed, was skipped or
cancelled, got no machine within ``--queue-min`` or did not finish within ``--timeout-min`` of its start (task 0956). A re-run of one Windows job finds the build of the earlier attempt
(``filter=latest``). Needs GH_TOKEN (or GITHUB_TOKEN), GITHUB_REPOSITORY and GITHUB_RUN_ID; plain urllib, so it runs in
any Python on any runner.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

BUILD_JOB = "Build the Windows installer zip"
STEP = 20                                     # s between two looks (a build takes ~1.5 min)
SLOW_STEP = 45                                # s between two looks once the build has had no machine for 5 minutes
QUEUE_MIN = 60                                # min the build job may wait for a machine (ci_layout.WIN_QUEUE_WAIT)
NO_MACHINE = "the build job got no machine from GitHub"      # merge_train reads it: GitHub, not the task


def _asker(token: str):
    def _get(url):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "ci-wait-build",
                                                   "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    return _get


def jobs_of(run_id: str, repo: str, token: str, api: str = "https://api.github.com", get=None) -> list[dict]:
    """Every job of the run, page by page (a run of the layout can have more than 100 jobs, task 0583d)."""
    get = get or _asker(token)
    out, page = [], 1
    while True:
        data = get(f"{api}/repos/{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=50&page={page}")  # 0583d: 100 gave 502
        jobs = data.get("jobs", [])
        out += jobs
        if len(jobs) < 50 or len(out) >= int(data.get("total_count", 0) or 0) or page >= 40:
            return out
        page += 1


def state(jobs: list[dict], name: str = BUILD_JOB) -> tuple[str, str]:
    """(status, conclusion) of the job ``name`` ('', '') when it is not there yet."""
    for j in jobs:
        if j.get("name") == name:
            return j.get("status") or "", j.get("conclusion") or ""
    return "", ""


def finder(run_id: str, repo: str, token: str, api: str = "https://api.github.com", name: str = BUILD_JOB, get=None):
    """``look()`` for ``wait``: reads the run's list until the build job is in it, then asks for that one job (task 0956:
    16 Windows jobs that wait an hour must not read four pages each, three times a minute)."""
    get = get or _asker(token)
    known: list = []

    def look() -> list[dict]:
        if known:
            return [get(f"{api}/repos/{repo}/actions/jobs/{known[0]}")]
        jobs = jobs_of(run_id, repo, token, api, get=get)
        known.extend(j["id"] for j in jobs if j.get("name") == name and j.get("id"))
        return jobs
    return look


def wait(look, timeout_s: float, name: str = BUILD_JOB, sleep=time.sleep, clock=time.monotonic, say=print,
         queue_s: float = QUEUE_MIN * 60) -> int:
    """0 = the job went green, 1 = not. ``look()`` gives the run's jobs (an error is one missed look).

    Task 0956: ``timeout_s`` counts from the moment the build job runs, not from this wait's start; before that – the
    build job itself waits for a machine – up to ``queue_s``. (28 – 29 Dec 2026: the build got its machine after 16 – 32
    minutes, and the Windows pieces had given up after 15.)"""
    t0 = clock()
    began = None
    last = None
    good = "?"                                # the last answer that was one ('' = no such job in the run's list)
    while True:
        try:
            status, concl = state(look(), name)
        except Exception as exc:              # a hiccup of the API: look again
            status, concl = "?", str(exc)[:120]
        if status != "?":
            good = status
        if status == "in_progress" and began is None:
            began = clock()
        if (status, concl) != last:
            say(f"{name}: {status or 'not started yet'}{' – ' + concl if concl else ''} "
                f"({(clock() - t0) / 60:.1f} min)")
            last = (status, concl)
        if status == "completed":
            if concl == "success":
                return 0
            say(f"::error title=Build::the build job ended '{concl}': nothing to install")
            return 1
        if began is not None and clock() - began > timeout_s:
            say(f"::error title=Build::the build job did not finish within {timeout_s / 60:.0f} min of its start")
            return 1
        if began is None and clock() - t0 > queue_s:
            why = (NO_MACHINE if status == good and good in ("queued", "waiting", "pending") else
                   "no build job in this run's list" if status == "" else "the build job could not be read")
            say(f"::error title=Build::{why} within {queue_s / 60:.0f} min")
            return 1
        sleep(STEP if began is not None or clock() - t0 < 5 * 60 else SLOW_STEP)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", default=BUILD_JOB)
    ap.add_argument("--timeout-min", type=float, default=26, help="minutes for the build, from the moment it runs")
    ap.add_argument("--queue-min", type=float, default=QUEUE_MIN, help="minutes the build job may wait for a machine")
    a = ap.parse_args(argv)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    repo, run = os.environ.get("GITHUB_REPOSITORY", ""), os.environ.get("GITHUB_RUN_ID", "")
    if not (token and repo and run):
        print("::error::GH_TOKEN, GITHUB_REPOSITORY and GITHUB_RUN_ID are needed")
        return 1
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    return wait(finder(run, repo, token, api, a.job), a.timeout_min * 60, a.job, queue_s=a.queue_min * 60)


if __name__ == "__main__":
    sys.exit(main())
