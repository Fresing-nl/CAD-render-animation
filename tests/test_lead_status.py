"""Read-only lead snapshot (1051d)."""

SECS = 2      # until a run has recorded it (task 1022)
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import lead_status as lead  # noqa: E402


def test_waits():
    assert lead.startable("open – after 1051a and 1051b", {"1051a", "1051b"})
    assert not lead.startable("open – after 1051a and 1051b", {"1051a"})
    assert not lead.startable("open – after 1051a; brief later (lead)", {"1051a"})


SINCE = lead.instant("2027-01-02T13:40Z")
BRANCH = "task/1051d-lead-status"
HEAD = "a" * 40
OLD = "b" * 40
REPO = "example/app"


def run(sha=HEAD, branch=BRANCH, result="success", number=1):
    return dict(id=number, head_sha=sha, head_branch=branch, conclusion=result,
                created_at=f"2027-01-02T13:4{number}:00Z", status="completed")


def jobs(mode=""):
    return [dict(id=i, name=n, conclusion="success") for i, n in enumerate(
        [lead.ci_precheck.BUILD_JOB, lead.ci_precheck.VERDICT_JOB + mode])]


def test_proof(monkeypatch):
    entry = lead.Entry(BRANCH, SINCE, "push")
    answers = {"workflow_runs": [run()], "total_count": 1}
    work = {"jobs": jobs(), "total_count": 2}
    monkeypatch.setattr(lead.ci_precheck, "gh_api", lambda path, limit: work if "/jobs?" in path else answers)
    lead.check_run(entry, REPO, HEAD, False, None, ".")
    assert entry.state == "green"
    work["jobs"] = jobs(" lane run")
    lead.check_run(entry, REPO, HEAD, False, None, ".")
    assert entry.state == "unproven"
    answers.update(workflow_runs=[run(), run(result="cancelled", number=2)], total_count=2)
    lead.check_run(entry, REPO, HEAD, False, None, ".")
    assert entry.state == "cancelled"


def test_report_push_and_new_code(monkeypatch):
    def api(path, limit):
        if "/jobs?" in path:
            return dict(jobs=jobs(), total_count=2)
        if "/commits/" in path:
            return dict(sha=HEAD, parents=[dict(sha=OLD)], files=[dict(filename=changed)])
        runs = [run(OLD)] if OLD in path else [run(HEAD, "another", number=2), run(OLD)]
        return dict(total_count=len(runs), workflow_runs=runs)

    monkeypatch.setattr(lead.ci_precheck, "gh_api", api)
    for changed, expected in (("tools/code.py", "no run"), ("tasks/1051/d/REPORT.md", "green")):
        entry = lead.Entry(BRANCH, SINCE, "push")
        lead.check_run(entry, REPO, HEAD, False, None, ".")
        assert entry.state == expected


def test_partial_or_moved(monkeypatch):
    refs = {BRANCH: HEAD}
    work = dict(total_count=2, jobs=jobs())
    runs = dict(total_count=1, workflow_runs=[run()])
    monkeypatch.setattr(lead, "changed", lambda *args: {BRANCH: (SINCE, "push")})
    monkeypatch.setattr(lead, "read_file", lambda *args: "READY FOR THE LEAD: 1051d")
    monkeypatch.setattr(lead.ci_precheck, "gh_api", lambda path, limit: work if "/jobs?" in path else runs)

    def check(final):
        reads = iter([refs, final])
        monkeypatch.setattr(lead, "heads", lambda folder: next(reads))
        page = lead.snapshot(".", REPO, SINCE)
        assert BRANCH in page and "unknown" in page and "green" not in page

    check({BRANCH: OLD})
    work["total_count"] = 3
    check(refs)
    work["total_count"] = 2
    runs["total_count"] = 2
    check(refs)


def test_no_answer(monkeypatch, capsys):
    def offline(*args):
        raise RuntimeError("offline")

    monkeypatch.setattr(lead, "heads", offline)
    monkeypatch.setattr(sys, "argv", ["lead_status", "--since", "2027-01-02T13:40Z"])
    lead.main()
    assert "unknown" in capsys.readouterr().out
    monkeypatch.setattr(lead, "heads", lambda folder: {BRANCH: HEAD})
    monkeypatch.setattr(lead.ci_precheck, "gh_api", offline)
    page = lead.snapshot(".", REPO, SINCE)
    assert BRANCH in page and "unknown" in page and "green" not in page


def test_activity_1800(monkeypatch):
    refs = {f"old/{i}": f"{i:040x}" for i in range(1799)}
    refs[BRANCH] = HEAD
    events = [dict(timestamp="2027-01-02T13:41Z", ref="refs/heads/" + BRANCH, after=HEAD),
              dict(timestamp="2027-01-01T10:00Z")]
    monkeypatch.setattr(lead.ci_precheck, "gh_api", lambda path, limit: events)
    changed = lead.changed(".", REPO, refs, SINCE, set(), {})
    assert changed == {BRANCH: (lead.instant("2027-01-02T13:41Z"), "push")}


def test_grouping_and_rows(monkeypatch):
    rows, done = lead.task_rows("""## Open and running
| # | Task | Who | Model | Status | Branch / file |
| --- | --- | --- | --- | --- | --- |
| 1051d | status | AI | M | **can start** | tasks/file.md |
| 1051e | next | AI | M | open – after 1051a | tasks/file.md |
| 1051b | missing | AI | M | running | tasks/file.md |
| 1051c | other | AI | M | running – claude/other | tasks/file.md |

## Done
| # | Task | Version |
| --- | --- | --- |
| 1051a | one | 1 |
""")
    entries = [lead.Entry(b, SINCE, "push") for b in (BRANCH, "main", "claude/other", "other", "study")]
    entries[0].state = entries[1].state = "red"
    entries[0].failures = {"test_one", "test_two"}
    entries[1].failures = {"test_one", "test_main"}
    entries[3].marker = "WAITING FOR YOU"
    entries[4].marker = "READY FOR THE LEAD"
    page = lead.page(entries, rows, done, [e.branch for e in entries], SINCE + lead.timedelta(minutes=45), [])
    assert page.startswith("Red for several or main")
    assert page.count("test_one") == page.count("test_main") == page.count("test_two") == 1
    assert "Can start now\n  1051e" in page and "1051d can start" in page
    assert "1051b running · branch unknown" in page and "1051c running" not in page
    assert "Waits for the owner" in page and "Running, no push for 45 minutes" in page and "To read" in page


def test_red_reader(monkeypatch):
    entry = lead.Entry(BRANCH, SINCE, "push")
    monkeypatch.setattr(lead, "runs_at", lambda *args: [run(branch="other", result="failure")])
    env = lead.Reader()
    monkeypatch.setattr(env, "failed_logs", lambda r: "FAILED tests/test_a.py::test_breaks\n" + lead.train.UNREAD)
    lead.check_run(entry, REPO, HEAD, False, env, ".")
    assert entry.state == "red" and "other" in entry.run
    assert entry.failures == {"tests/test_a.py::test_breaks", "unknown"}


def test_handoff(monkeypatch):
    entry = lead.Entry(BRANCH, SINCE, "push")
    monkeypatch.setattr(lead, "read_file", lambda *a: "WAITING FOR YOU: one\n**READY FOR THE LEAD: 1051d**")
    lead.handoff(entry, ".", REPO, HEAD, "", "")
    assert entry.report == "tasks/1051/d/REPORT.md" and entry.marker == "READY FOR THE LEAD"
    lead.handoff(entry, ".", REPO, HEAD, "", "STOPPED: 1051d")
    assert entry.marker == "STOPPED"


def test_other_repo_only(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["lead_status", "--repo", str(tmp_path), "--since", "2027-01-02"])
    monkeypatch.setattr(lead, "git", lambda folder, *args: "git@github.com:someone/other.git")
    monkeypatch.setattr(lead, "heads", lambda folder: {BRANCH: HEAD})
    monkeypatch.setattr(lead, "changed", lambda *args: {BRANCH: (SINCE, "push")})
    monkeypatch.setattr(lead, "read_file", lambda *args: sys.exit("must not read any files"))

    def api(path, limit):
        assert path.startswith("repos/someone/other/actions/runs?")
        return dict(total_count=1, workflow_runs=[dict(run(), workflow_id=7, name="Check")])

    monkeypatch.setattr(lead.ci_precheck, "gh_api", api)
    lead.main()
    text = capsys.readouterr().out
    assert "Check #1 success" in text and "train" not in text and "TASKS" not in text
    assert not list(tmp_path.iterdir())


def test_clock(monkeypatch, tmp_path):
    times = iter([0, 60, 150])
    monkeypatch.setattr(lead, "Path", lambda path: tmp_path / "clock")
    monkeypatch.setattr(lead.time, "time", lambda: next(times))
    lead.clock("reports")
    lead.clock("red runs")
    assert lead.clock("end") == "reports 1.0 min · red runs 1.5 min"
    assert not list(tmp_path.iterdir())


def test_quiet_row_does_not_read_old_runs(monkeypatch):
    refs = {BRANCH: HEAD}
    monkeypatch.setattr(lead, "heads", lambda folder: refs)
    monkeypatch.setattr(lead, "activity", lambda *args: ({}, False))
    monkeypatch.setattr(lead, "local_dates", lambda *args: {HEAD: SINCE - lead.timedelta(hours=1)})
    monkeypatch.setattr(lead, "check_run", lambda *args: sys.exit("old run read"))
    assert not lead.changed(".", REPO, refs, SINCE, set(), {})
    selected = lead.changed(".", REPO, refs, SINCE, {BRANCH}, {})
    assert BRANCH in selected
    monkeypatch.setattr(lead, "changed", lambda *args: selected)
    assert "Running, no push for 45 minutes" in lead.snapshot(".", REPO, SINCE)


def test_partial_activity_and_missing_dates(monkeypatch):
    refs = {BRANCH: HEAD, "another": OLD}
    monkeypatch.setattr(lead, "local_dates", lambda *args: {})

    def api(path, limit):
        if "activity" in path:
            return [dict(ref="refs/heads/" + BRANCH, after=HEAD, timestamp="2027-01-02T13:41Z"), {}]
        raise RuntimeError("offline")

    monkeypatch.setattr(lead.ci_precheck, "gh_api", api)
    dates = lead.changed(".", REPO, refs, SINCE, set(), {})
    assert dates[BRANCH][1] == "push" and dates["another"][0] is None


def test_shared_brief_is_scoped(monkeypatch):
    brief = "tasks/1051-shorter-lead-turns.md"

    def read(folder, repo, sha, path):
        if path != brief:
            raise RuntimeError("no separate report")
        return "## Report 1051d\nWAITING FOR YOU: 1051d\n## Report 1051e\nREADY FOR THE LEAD: 1051e"

    entry = lead.Entry(BRANCH, SINCE, "push")
    monkeypatch.setattr(lead, "read_file", read)
    lead.handoff(entry, ".", REPO, HEAD, brief, "")
    assert entry.marker == "WAITING FOR YOU" and entry.report == brief
