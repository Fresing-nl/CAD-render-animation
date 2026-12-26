"""Task 0752, independent tests (written by a tester who did not write the code): the precheck's job census
(`open_runs`, `census_of`, `job_census`), the width (`share`, `split_width`, `width_line`) and ci_usage's minute rows.
No network: every GitHub answer comes from a fake `api`."""

import os
import random
import sys
from datetime import datetime, timedelta, timezone

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_precheck as P  # noqa: E402
import ci_usage as U  # noqa: E402

NOW = datetime(2026, 12, 15, 23, 13, tzinfo=timezone.utc)
OTHER = "Fresing-nl/other-repo"


def iso(seconds_ago: float) -> str:
    return (NOW - timedelta(seconds=seconds_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def queued(name, seconds_ago, **kw):
    return {"name": name, "status": "queued", "created_at": iso(seconds_ago), "started_at": iso(seconds_ago),
            "runner_name": None, **kw}


def going(name="Linux - test suite 1"):
    return {"name": name, "status": "in_progress", "created_at": iso(900), "started_at": iso(890)}


def fake_github(runs_by_repo, jobs_by_run, *, fail_pages=None, org_repos=None, calls=None):
    """runs_by_repo: {repo: {"in_progress": [run…], "queued": [run…]}}; jobs_by_run: {(repo, id): [job…]};
    fail_pages: {(repo, id, page): how many times that page fails with a RuntimeError (a 502) before it answers –
    a large number = it never answers}."""
    fail_pages = dict(fail_pages or {})

    def api(path):
        if calls is not None:
            calls.append(path)
        if path.startswith("orgs/"):
            if org_repos is None:
                raise RuntimeError("gh api: HTTP 403")
            return [{"full_name": r} for r in org_repos]
        repo = "/".join(path.split("/")[1:3])
        if "/jobs?" in path:
            rid = path.split("/runs/")[1].split("/")[0]
            page = int(path.split("&page=")[1].split("&")[0])
            key = (repo, rid, page)
            if fail_pages.get(key, 0) > 0:
                fail_pages[key] -= 1
                raise RuntimeError(f"gh api {path}: HTTP 502: Server Error")
            got = jobs_by_run.get((repo, rid), [])
            return {"jobs": got[(page - 1) * 50: page * 50], "total_count": len(got)}
        status = path.split("status=")[1].split("&")[0]
        return {"workflow_runs": runs_by_repo.get(repo, {}).get(status, [])}
    return api


@pytest.fixture
def no_sleep(monkeypatch):
    slept = []
    monkeypatch.setattr(P.time, "sleep", lambda s: slept.append(s))
    return slept


# ---------------------------------------------------------------------------------------------- 1. GitHub down

def test_github_unreachable_gives_an_empty_census_and_a_note(no_sleep):
    def down(path):
        raise RuntimeError("gh api: could not resolve host api.github.com")
    c = P.job_census("9", down, now=NOW)
    assert (c["running"], c["waiting"], c["waiting_long"], c["held"], c["busy"], c["ceiling"]) == (0, 0, 0, 0, 0, None)
    assert "could not list" in c["seen"] and P.REPO in c["seen"]
    assert no_sleep == []                                          # nothing to page through, nothing retried
    assert P.slots_seen(c["ceiling"]) == P.SLOTS
    assert P.share(False, None, c["busy"], 145, P.slots_seen(c["ceiling"])) == 0
    assert P.width_line(c, 0, 145).startswith("GitHub gives what we ask: 0 on a runner")


def test_github_unreachable_with_an_oserror_too():
    def down(path):
        raise OSError("network is unreachable")
    c = P.job_census("9", down, now=NOW, repos=[P.REPO, OTHER])
    assert c["busy"] == 0 and c["ceiling"] is None and c["seen"] == ""     # repos given: no note to make


def test_precheck_main_does_not_crash_when_github_is_down(monkeypatch, tmp_path, capsys, no_sleep):
    """main() --github with every GitHub call failing: the run is not failed, a width is still written."""
    def down(path):
        raise RuntimeError("gh api: HTTP 503")
    real_census = P.job_census
    monkeypatch.setattr(P, "job_census", lambda own, api=None, now=None, repos=None, claim=None:
                        real_census(own, down, now=now, repos=repos, claim=claim))
    monkeypatch.setattr(P, "gh_api", down)

    def no_releases(*a, **k):
        raise RuntimeError("gh api: HTTP 503")
    monkeypatch.setattr(P, "list_releases", no_releases)
    for name in ("check_pin", "check_counts", "check_groups", "check_functions", "check_compat", "check_tasks",
                 "check_release_kinds"):
        monkeypatch.setattr(P, name, lambda *a, **k: [])
    for name in ("check_versions", "check_tour_versions", "check_next"):
        monkeypatch.setattr(P, name, lambda *a, **k: ([], []))
    monkeypatch.setattr(P, "version_at", lambda ref: "0.2.1")
    monkeypatch.setattr(P, "current_claim", lambda *a, **k: None)
    monkeypatch.setattr(P, "full_run_warnings", lambda *a, **k: [])
    monkeypatch.setattr(P, "real_pack_wanted", lambda *a, **k: False)
    monkeypatch.setattr(P, "decide_plan", lambda *a, **k: ("full", "9", "test", None))
    import ci_status
    monkeypatch.setattr(ci_status, "claim_quiet", lambda *a, **k: None)
    out_file = tmp_path / "out.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    rc = P.main(["--github", "--event", "push", "--ref", "refs/heads/claude/x", "--sha", "HEAD", "--run", "9"])
    text = capsys.readouterr().out
    assert rc == 0, text
    assert "Jobs at once:** GitHub gives what we ask: 0 on a runner" in text
    assert "could not list" in text                                     # the note says what was not counted
    assert "par=" in out_file.read_text()


# ---------------------------------------------------------------------------------------------- 2. one 502 page

def _two_runs(n_jobs_1=120):
    runs = {P.REPO: {"in_progress": [{"id": 1, "head_branch": "claude/a", "event": "push"},
                                     {"id": 2, "head_branch": "main", "event": "push"},
                                     {"id": 9, "head_branch": "claude/me", "event": "push"}]}}
    jobs = {(P.REPO, "1"): [going() for _ in range(n_jobs_1)],
            (P.REPO, "2"): [going() for _ in range(5)] + [queued("Linux - test suite 9", 300) for _ in range(7)],
            (P.REPO, "9"): [going("Precheck (x)")]}
    return runs, jobs


def test_a_502_once_is_retried_and_the_run_counted(no_sleep):
    runs, jobs = _two_runs()
    api = fake_github(runs, jobs, fail_pages={(P.REPO, "1", 2): 1})
    c = P.job_census("9", api, now=NOW, repos=[P.REPO])
    assert c["running"] == 120 + 5 + 1 and no_sleep == [3]


def test_a_page_that_never_answers_leaves_only_that_run_out(no_sleep):
    runs, jobs = _two_runs()
    api = fake_github(runs, jobs, fail_pages={(P.REPO, "1", 2): 99})
    c = P.job_census("9", api, now=NOW, repos=[P.REPO])
    assert c["running"] == 5 + 1                                      # run 1 left out whole, main's and mine counted
    assert c["waiting_long"] == 7 and c["ceiling"] == 6 and c["busy"] == 12
    assert no_sleep == [3, 6]                                          # two retries, no more: the test did not hang


def test_502s_on_every_run_cost_bounded_sleep(no_sleep):
    """Every job page failing: each run costs two retries (3 + 6 s on GitHub) – bounded, never a loop."""
    runs, jobs = _two_runs()
    api = fake_github(runs, jobs, fail_pages={(P.REPO, rid, 1): 99 for rid in ("1", "2", "9")})
    c = P.job_census("9", api, now=NOW, repos=[P.REPO])
    assert c["running"] == 0 and c["busy"] == 0
    assert len(no_sleep) == 6 and sum(no_sleep) == 27


def test_run_list_fails_for_one_status_only():
    runs, jobs = _two_runs()
    base = fake_github(runs, jobs)

    def api(path):
        if "status=queued" in path:
            raise RuntimeError("HTTP 502")
        return base(path)
    c = P.job_census("9", api, now=NOW, repos=[P.REPO])
    assert c["running"] == 126


def test_run_list_answers_rubbish():
    for answer in ({}, {"workflow_runs": None}, {"message": "Bad credentials"}, [], "x"):
        def api(path, answer=answer):
            if "/jobs?" in path:
                return {"jobs": []}
            return answer
        c = P.job_census("9", api, now=NOW, repos=[P.REPO])
        assert c["busy"] == 0 and c["ceiling"] is None, answer


def test_org_list_answers_rubbish_falls_back_to_this_repo():
    def api(path):
        if path.startswith("orgs/"):
            return {"message": "Not Found"}
        if "/jobs?" in path:
            return {"jobs": [going()], "total_count": 1}
        return {"workflow_runs": [{"id": 1, "head_branch": "x", "event": "push"}] if "in_progress" in path else []}
    c = P.job_census("9", api, now=NOW)
    assert c["running"] == 1 and "could not list" in c["seen"]


# ---------------------------------------------------------------------------------------------- 3. ghost run

def test_a_ghost_queued_run_with_no_jobs_adds_nothing():
    runs = {P.REPO: {"queued": [{"id": 47899524649, "head_branch": "claude/old", "event": "push"}],
                     "in_progress": [{"id": 9, "head_branch": "claude/me", "event": "push"}]}}
    jobs = {(P.REPO, "9"): [going("Precheck (x)")]}
    c = P.job_census("9", fake_github(runs, jobs), now=NOW, repos=[P.REPO])
    assert (c["running"], c["waiting"], c["held"], c["busy"], c["ceiling"]) == (1, 0, 0, 0, None)
    # the ghost answering `{"jobs": null}` or no `jobs` key at all
    for ans in ({"jobs": None, "total_count": 0}, {"total_count": 0}, {}):
        def api(path, ans=ans):
            if "/jobs?" in path:
                return ans
            return {"workflow_runs": [{"id": 1, "head_branch": "x", "event": "push"}]}
        assert P.job_census("9", api, now=NOW, repos=[P.REPO])["busy"] == 0


def test_a_run_listed_both_in_progress_and_queued_is_counted_once():
    run = {"id": 1, "head_branch": "main", "event": "push"}
    runs = {P.REPO: {"in_progress": [run], "queued": [dict(run)]}}
    jobs = {(P.REPO, "1"): [going() for _ in range(4)]}
    assert P.job_census("9", fake_github(runs, jobs), now=NOW, repos=[P.REPO])["running"] == 4


# ---------------------------------------------------------------------------------------------- 4. other repositories

def test_other_repositories_queued_jobs_are_evidence_and_running_ones_busy():
    runs = {P.REPO: {"in_progress": [{"id": 9, "head_branch": "claude/me", "event": "push"}]},
            OTHER: {"in_progress": [{"id": 9, "head_branch": "claude/me", "event": "push"}],   # same id, other repo
                    "queued": [{"id": 3, "head_branch": "feature", "event": "push"}]}}
    jobs = {(P.REPO, "9"): [going("Precheck (x)")],
            (OTHER, "9"): [going("Linux - test suite 1") for _ in range(30)],
            (OTHER, "3"): [queued("Linux - test suite 2", 400) for _ in range(12)]}
    api = fake_github(runs, jobs, org_repos=[OTHER])                   # the org list lacks this repo: it is put first
    c = P.job_census("9", api, now=NOW)
    assert c["running"] == 31 and c["held"] == 0 and c["waiting_long"] == 12
    assert c["busy"] == 30 + 12                                        # the other repo's run 9 is not "my own run"
    assert c["ceiling"] == 31 and "2 repositories" in c["seen"]
    assert P.slots_seen(c["ceiling"]) == P.CEILING_FLOOR


def test_other_repository_on_a_branch_named_like_the_claim_is_still_never_held():
    claim = {"task": "0752", "branch": "claude/a"}
    r = {"repo": OTHER, "id": "1", "branch": "claude/zzz", "event": "push",
         "jobs": [queued("Linux - real app r1", 300)]}
    c = P.census_of([r], "9", NOW, claim)
    assert c["held"] == 0 and c["waiting_long"] == 1


# ---------------------------------------------------------------------------------------------- 5. edge cases

def wip(jobs, rid="1", branch="claude/a", event="push", repo=None):
    r = {"id": rid, "branch": branch, "event": event, "jobs": jobs}
    if repo:
        r["repo"] = repo
    return r


def test_missing_or_malformed_created_at_is_a_fresh_wait_never_a_crash():
    jobs = [{"name": "Linux - test suite 1", "status": "queued"},
            {"name": "Linux - test suite 2", "status": "queued", "created_at": None},
            {"name": "Linux - test suite 3", "status": "queued", "created_at": "yesterday"},
            {"name": "Linux - test suite 4", "status": "queued", "created_at": 12345},
            {"name": "Linux - test suite 5", "status": "queued", "created_at": "2026-12-15T23:00:00"},   # no zone
            {"name": "Build", "status": "queued", "created_at": ""}]
    c = P.census_of([wip(jobs)], "9", NOW)
    assert c["waiting"] == 6 and c["waiting_long"] == 0 and c["held"] == 0 and c["ceiling"] is None


def test_started_at_is_used_when_created_at_is_missing():
    j = {"name": "Build the Windows installer zip", "status": "queued", "started_at": iso(500)}
    c = P.census_of([wip([j]), wip([going()], rid="2")], "9", NOW)
    assert c["waiting_long"] == 1 and c["ceiling"] == 1


def test_pending_counts_like_queued_and_waiting_for_an_approval_counts_nothing():
    for st, want in (("pending", (1, 1, 2)), ("waiting", (0, 0, 1))):   # "waiting" = an approval, asks no runner
        c = P.census_of([wip([{"name": "Linux - test suite 1", "status": st, "created_at": iso(300)},
                              {"name": "Precheck (x)", "status": st, "created_at": iso(300)}]),
                         wip([going()], rid="2")], "9", NOW)
        assert (c["held"], c["waiting_long"], c["busy"]) == want, st


def test_completed_and_unknown_statuses_count_nothing():
    jobs = [{"name": "Linux - test suite 1", "status": s, "created_at": iso(300)}
            for s in ("completed", "requested", None, "")]
    c = P.census_of([wip(jobs)], "9", NOW)
    assert c == {"running": 0, "waiting": 0, "waiting_long": 0, "held": 0, "busy": 0, "ceiling": None, "seen": ""}


def test_exactly_sixty_seconds_is_not_long():
    at60 = [queued("Linux - test suite 1", P.WAIT_SEEN_S), queued("Precheck (x)", P.WAIT_SEEN_S)]
    c = P.census_of([wip(at60), wip([going()], rid="2")], "9", NOW)
    assert c["held"] == 0 and c["waiting"] == 2 and c["waiting_long"] == 0 and c["ceiling"] is None
    at61 = [queued("Linux - test suite 1", P.WAIT_SEEN_S + 1), queued("Precheck (x)", P.WAIT_SEEN_S + 1)]
    c = P.census_of([wip(at61), wip([going()], rid="2")], "9", NOW)
    assert c["held"] == 1 and c["waiting_long"] == 1 and c["ceiling"] == 1


def test_head_branch_none_is_work_in_progress():
    runs = {P.REPO: {"in_progress": [{"id": 1, "head_branch": None, "event": None}]}}
    jobs = {(P.REPO, "1"): [queued("Linux - real app r3", 300), going()]}
    c = P.job_census("9", fake_github(runs, jobs), now=NOW, repos=[P.REPO])
    assert c["held"] == 1 and c["ceiling"] is None and c["busy"] == 1


def test_own_run_id_int_or_str_and_its_jobs_never_busy():
    for own_id, arg in ((9, "9"), ("9", 9), (9, 9), ("9", "9")):
        mine = wip([going("Precheck (x)"), queued("Build the Windows installer zip", 5)], rid=own_id)
        c = P.census_of([mine], arg, NOW)
        assert c["running"] == 1 and c["waiting"] == 1 and c["busy"] == 0, (own_id, arg)


def test_own_run_id_in_another_repository_is_not_mine():
    c = P.census_of([wip([going()], rid="9", repo=OTHER)], "9", NOW)
    assert c["busy"] == 1


def test_claim_without_branch_or_with_empty_branch():
    js = [queued("Linux - test suite 1", 300)]
    for claim in ({"task": "0752"}, {"task": "0752", "branch": ""}, {"task": "0752", "branch": None}, {}):
        c = P.census_of([wip(js, branch="")], "9", NOW, claim)       # a run with no branch never matches "no branch"
        assert c["held"] == 1 and c["waiting_long"] == 0, claim
        assert P.on_merge_path("push", "refs/heads/claude/a", "catchup", claim)[0] is False


def test_claim_holder_main_and_by_hand_are_never_held():
    js = [queued("Windows - install p3: x", 300)]
    claim = {"task": "0752", "branch": "claude/a"}
    for run in (wip(js, branch="claude/a"), wip(js, branch="main"), wip(js, event="workflow_dispatch")):
        c = P.census_of([run, wip([going()], rid="2")], "9", NOW, claim)
        assert c["held"] == 0 and c["waiting_long"] == 1 and c["ceiling"] == 1, run


def test_matrix_name_must_start_the_job_name():
    js = [queued("Tests - verdict (Linux - test suite)", 300), queued("linux - test suite 1", 300),
          queued(None, 300), queued("Windows - installer", 300)]
    c = P.census_of([wip(js), wip([going()], rid="2")], "9", NOW)
    # only "Windows - installer" starts with a matrix prefix ("Windows - install"); the others are single jobs
    assert c["held"] == 1 and c["waiting_long"] == 3


def test_held_jobs_are_not_busy_and_short_waits_are():
    js = [queued("Linux - test suite 1", 30), queued("Linux - test suite 2", 600)]
    c = P.census_of([wip(js)], "9", NOW)
    assert c["busy"] == 1 and c["held"] == 1 and c["waiting"] == 1


def test_ceiling_needs_something_running():
    c = P.census_of([wip([queued("Precheck (x)", 600)], branch="main")], "9", NOW)
    assert c["waiting_long"] == 1 and c["ceiling"] is None


def test_naive_now_does_not_crash():
    c = P.census_of([wip([queued("Precheck (x)", 600)])], "9", NOW.replace(tzinfo=None))
    assert c["waiting"] == 1                                           # cannot compare: treated as a fresh wait


# ---------------------------------------------------------------------------------------------- share / split

def test_share_never_narrows_the_merge_path():
    for busy in (0, 100, 499, 500, 10_000):
        for slots in (P.CEILING_FLOOR, 76, P.SLOTS):
            for claim in (None, {"task": "1", "branch": "b"}):
                assert P.share(True, claim, busy, 145, slots) == 0


def test_share_small_runs_always_run_whole():
    for n in range(0, P.WIP_MIN + 1):
        for busy in (0, 400, 5000):
            assert P.share(False, {"task": "1"}, busy, n, P.CEILING_FLOOR) == 0, (n, busy)


def test_share_work_in_progress_is_at_least_wip_min_and_never_more_than_free():
    for busy in range(0, 600, 7):
        for slots in (60, 76, 360, 500):
            for claim in (None, {"task": "1"}):
                w = P.share(False, claim, busy, 145, slots)
                free = slots - (P.MERGE_RESERVE if claim else P.IDLE_RESERVE) - busy
                if w == 0:
                    assert 145 <= max(P.WIP_MIN, free)
                else:
                    assert w == max(P.WIP_MIN, free) and P.WIP_MIN <= w < 145


def test_share_negative_busy_is_harmless():
    assert P.share(False, None, -5, 145, P.SLOTS) == 0


@pytest.mark.parametrize("seed", range(40))
def test_split_width_never_exceeds_the_width_nor_a_matrix_size(seed):
    rnd = random.Random(seed)
    counts = {k: rnd.choice([0, 0, 1, 2, rnd.randint(1, 80)]) for k in ("pytest", "demo", "realapp", "windows")}
    have = {k: v for k, v in counts.items() if v}
    for width in (0, 1, 2, 3, 4, 5, 10, 59, 60, 61, 100, 145, 500):
        out = P.split_width(width, counts)
        assert set(out) == set(counts)
        assert all(v >= 1 for v in out.values())
        for k, v in have.items():
            assert out[k] <= v, (counts, width, out)
        used = sum(out[k] for k in have)
        if width <= 0:
            assert used == sum(have.values())
        else:
            assert used <= max(width, len(have)), (counts, width, out)
            if sum(have.values()) > width >= len(have):
                assert used == width, (counts, width, out)          # the whole width is used


# ---------------------------------------------------------------------------------------------- width_line

def test_width_line_with_an_old_census_without_held():
    c = {"running": 3, "waiting": 1, "busy": 2, "ceiling": None}
    assert P.width_line(c, 0, 10) == ("GitHub gives what we ask: 3 on a runner · 1 waiting for GitHub · 0 held back by "
                                      "us. This run: 10 jobs at once.")


def test_width_line_ceiling_without_held_has_no_or_waiting_note():
    c = {"running": 70, "waiting": 5, "waiting_long": 5, "held": 0, "busy": 75, "ceiling": 70}
    line = P.width_line(c, 60, 145)
    assert "(or waiting for GitHub)" not in line and "while 5 that nothing of ours holds back" in line
    assert "(counted as" not in line


# ---------------------------------------------------------------------------------------------- 6. ci_usage

def _ujob(name, c, s, e, runner="r", status="completed", conclusion="success"):
    return {"name": name, "created": c, "started": s, "completed": e, "conclusion": conclusion, "status": status,
            "labels": [], "runner": runner}


def _urun(branch, jobs, event="push", rid=1):
    return {"id": rid, "branch": branch, "event": event, "sha": "a", "status": "completed", "conclusion": "success",
            "created": "2026-12-15T20:00:00Z", "updated": "", "message": "x", "jobs": jobs}


def test_minute_rows_small_evening():
    T = "2026-12-15T20:"
    wip_jobs = [_ujob("Precheck (x)", T + "00:00Z", T + "00:10Z", T + "01:00Z")]
    wip_jobs += [_ujob("Linux - test suite 1", T + "01:00Z", T + "01:00Z", T + "05:00Z") for _ in range(2)]
    wip_jobs += [_ujob("Linux - real app r2", T + "01:00Z", T + "05:00Z", T + "08:00Z") for _ in range(3)]
    hand = [_ujob("Linux - real app r9", T + "02:00Z", T + "04:00Z", T + "06:00Z")]         # by hand: never held
    main = [_ujob("Precheck (x)", T + "03:00Z", T + "03:30Z", T + "04:00Z")]
    skipped = [_ujob("Linux - test suite 7", T + "01:00Z", None, None, conclusion="skipped")]
    rows = U.minute_rows([_urun("claude/x", wip_jobs + skipped), _urun("claude/y", hand, event="workflow_dispatch"),
                          _urun("main", main)])
    at = {t.strftime("%H:%M"): (rn, wn, hn) for t, rn, wn, hn in rows}
    assert at["20:00"] == (0, 1, 0)                 # the precheck just queued
    assert at["20:01"] == (2, 3, 0)                 # precheck ended at :01; 3 real-app jobs queued 0 s ago: waiting
    assert at["20:02"] == (2, 4, 0)                 # exactly 60 s is not over WAIT_SEEN_S: still waiting
    assert at["20:03"] == (2, 2, 3)                 # 3 held (120 s); by-hand job (60 s) + main's precheck waiting
    assert at["20:04"] == (3, 0, 3)                 # the by-hand job on a runner; main's precheck ended at :04
    assert at["20:05"] == (4, 0, 0)                 # the 3 real-app jobs + the by-hand one on a runner
    assert at["20:08"] == (0, 0, 0)
    assert list(at) == sorted(at) and len(rows) == 9


def test_minute_rows_cancelled_while_waiting_is_never_on_a_runner():
    T = "2026-12-15T20:"
    j = _ujob("Linux - real app r1", T + "00:00Z", T + "03:00Z", T + "03:00Z", runner="")    # GitHub gives a start
    rows = U.minute_rows([_urun("claude/x", [j])])
    at = {t.strftime("%H:%M"): (rn, wn, hn) for t, rn, wn, hn in rows}
    assert at["20:00"] == (0, 1, 0) and at["20:02"] == (0, 0, 1) and all(r[1] == 0 for r in rows)


def test_minute_rows_empty_and_jobs_at_once_empty():
    assert U.minute_rows([]) == [] and U.minute_rows([_urun("main", [])]) == []
    assert U.jobs_at_once([]) == ([], None)


def test_jobs_at_once_keeps_the_held_column_of_the_busiest_minute():
    T = "2026-12-15T21:"
    js = [_ujob("Linux - test suite 1", T + "00:00Z", T + "00:00Z", T + "30:00Z") for _ in range(5)]
    js += [_ujob("Linux - test suite 2", T + "00:00Z", T + "20:00Z", T + "40:00Z") for _ in range(8)]
    rows, lifted = U.jobs_at_once([_urun("claude/x", js)])
    assert len(rows) == 1 and lifted is None
    h, rn, wn, hn, t = rows[0]
    assert (rn, wn, hn) == (13, 0, 0) and t.strftime("%H:%M") == "21:20"


# ---------------------------------------------------------------------------------------------- the claim's pull request

def test_a_pull_request_run_of_the_claim_branch_is_held_back_like_any_work_in_progress():
    """tests.yml also runs on pull_request. Such a run's ref is refs/pull/N/merge, so `on_merge_path` gives it no full
    width even when its head branch holds the claim – `share` narrows it. Its queued matrix jobs are then held back by
    us and must not be read as a ceiling. (Found by the independent tester: `never_held` looks at head_branch only.)"""
    claim = {"task": "0752", "branch": "claude/a"}
    assert P.on_merge_path("pull_request", "refs/pull/12/merge", "full", claim)[0] is False
    pr = wip([queued("Linux - test suite 9", 300) for _ in range(40)], branch="claude/a", event="pull_request")
    c = P.census_of([pr, wip([going() for _ in range(20)], rid="2")], "9", NOW, claim)
    assert c["held"] == 40 and c["waiting_long"] == 0 and c["ceiling"] is None, c
