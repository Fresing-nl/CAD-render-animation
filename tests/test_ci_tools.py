"""The helpers of the automatic tests on GitHub (tools/ci_*.py) and the self-test's skip switch."""

import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_check_selftest  # noqa: E402
import ci_pytest_summary  # noqa: E402

HEAD = ("Fresing Render 0.2.8 self-test, 2026-11-04 22:00\n"
        "Blender 5.2.3 LTS, Python 3.13.9, Windows-11\n")
OK_LINES = "".join(f"[ OK ] Check number {i} ({i}.0 s): fine\n" for i in range(13))   # as many as a real report
GPU_SKIPS = ("[SKIP] Graphics card: skipped: no graphics card\n"
             "[SKIP] Render HD on graphics card: skipped: no graphics card\n")


def judge(text):
    return ci_check_selftest.judge(text)


def test_all_ok_with_the_graphics_card_skipped_passes():
    rows, problems = judge(HEAD + OK_LINES + GPU_SKIPS + "RESULT: ALL OK (2 skipped)\n")
    assert problems == []
    assert [r[0] for r in rows].count("skipped") == 2


def test_names_with_brackets_are_kept_whole():
    rows, _ = judge("[ OK ] STEP reader (OpenCascade) (0.6 s): OpenCascade loaded\n")
    assert rows[0][1] == "STEP reader (OpenCascade)"
    assert rows[0][2] == "0.6 s: OpenCascade loaded"


def test_a_failing_check_fails_and_is_named():
    text = HEAD + OK_LINES + GPU_SKIPS + "[FAIL] Render queue (second Blender in the background): FAILED: no output\n" \
        "Traceback (most recent call last):\n  ...\nRESULT: PROBLEMS FOUND (see above)\n"
    rows, problems = judge(text)
    assert len(problems) == 1 and problems[0].startswith("Render queue (second Blender in the background)")


def test_only_graphics_card_checks_may_be_skipped():
    _, problems = judge(HEAD + OK_LINES + GPU_SKIPS + "[SKIP] Video encoder (MP4): skipped: no graphics card\n"
                        "RESULT: ALL OK (1 skipped)\n")
    assert len(problems) == 1 and "only the graphics-card checks" in problems[0]
    _, problems = judge(HEAD + OK_LINES + "[ OK ] Render HD on graphics card (5.0 s): ok\n"
                        "[SKIP] Graphics card: driver too old\nRESULT: ALL OK\n")
    assert len(problems) == 1


def test_a_report_without_result_line_means_a_crash():
    _, problems = judge(HEAD + OK_LINES)
    assert any("no RESULT line" in p for p in problems)


def test_a_self_test_that_ran_almost_nothing_fails():
    _, problems = judge(HEAD + "[ OK ] STEP reader (OpenCascade) (0.6 s): ok\nRESULT: ALL OK\n")
    assert any("only 1 checks ran" in p for p in problems)


def test_missing_report_fails(tmp_path, monkeypatch):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert ci_check_selftest.main([str(tmp_path / "nothing.txt")]) == 1
    assert "FAILED" in summary.read_text(encoding="utf-8")


def test_report_file_verdict_and_job_summary(tmp_path, monkeypatch):
    report = tmp_path / "Fresing Render self-test.txt"
    report.write_text(HEAD + OK_LINES + GPU_SKIPS + "RESULT: ALL OK (2 skipped)\n", encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert ci_check_selftest.main([str(report), "--title", "Windows self-test"]) == 0
    text = summary.read_text(encoding="utf-8")
    assert "Windows self-test: passed" in text and "| Graphics card | ⏭️ skipped |" in text


def test_pytest_summary_names_the_failing_test(tmp_path, monkeypatch, capsys):
    xml = tmp_path / "pytest.xml"
    xml.write_text(
        '<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest" tests="3" '
        'failures="1" errors="0" skipped="1" time="12.5">'
        '<testcase classname="tests.test_core" name="test_good" time="0.1"/>'
        '<testcase classname="tests.test_core" name="test_bad" time="0.1">'
        '<failure message="assert 1 == 2">long traceback</failure></testcase>'
        '<testcase classname="tests.test_core" name="test_skip" time="0.0"><skipped/></testcase>'
        '</testsuite></testsuites>', encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert ci_pytest_summary.main([str(xml)]) == 0          # pytest's own exit code decides failures
    text = summary.read_text(encoding="utf-8")
    assert "1 passed, 1 failed, 1 skipped, 3 in all" in text
    assert "tests.test_core::test_bad" in text and "assert 1 == 2" in text
    assert "::error title=Failing test tests.test_core::test_bad::" in capsys.readouterr().out
    # skipped tests (bpy/OCP not importing) must not look green
    assert ci_pytest_summary.main([str(xml), "--max-skipped", "1"]) == 0
    assert ci_pytest_summary.main([str(xml), "--max-skipped", "0"]) == 1
    assert "1 tests were skipped (at most 0 allowed)" in summary.read_text(encoding="utf-8")


def test_pytest_summary_does_not_count_skips_this_machine_cannot_help(tmp_path, monkeypatch):
    """Task 0108: EEVEE (no GL context) and the real-Blender test skip on GitHub's machines; two of them in one of
    the 8 groups turned it red. They no longer count against --max-skipped; any other skip still does."""
    xml = tmp_path / "pytest.xml"
    xml.write_text(
        '<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest" tests="5" '
        'failures="0" errors="0" skipped="4" time="1.0">'
        '<testcase classname="tests.test_web3d_lead_blender" name="test_page" time="0.1"><skipped type="pytest.skip" '
        'message="no browser (GitHub&apos;s Linux runners): the page&apos;s sum is checked above in Python">x</skipped>'
        '</testcase>'
        '<testcase classname="tests.test_fade" name="test_eevee" time="0.1"><skipped type="pytest.skip" '
        'message="EEVEE cannot start here (no GL context)">x</skipped></testcase>'
        '<testcase classname="tests.test_section" name="test_eevee" time="0.1"><skipped type="pytest.skip" '
        'message="EEVEE cannot start here (no GL context)">x</skipped></testcase>'
        '<testcase classname="tests.test_spool_independent" name="test_real" time="0.0"><skipped '
        'type="pytest.skip" message="no real Blender here">x</skipped></testcase>'
        '<testcase classname="tests.test_core" name="test_good" time="0.1"/>'
        '</testsuite></testsuites>', encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert ci_pytest_summary.main([str(xml), "--max-skipped", "0"]) == 0
    assert "1 passed, 0 failed, 0 skipped (+ 4 that need a GL context, a real Blender or a browser), 5 in all" in \
        summary.read_text(encoding="utf-8")
    xml.write_text(xml.read_text(encoding="utf-8").replace(
        '<testcase classname="tests.test_core" name="test_good" time="0.1"/>',
        '<testcase classname="tests.test_core" name="test_good" time="0.1"><skipped type="pytest.skip" '
        'message="could not import \'bpy\'">x</skipped></testcase>'), encoding="utf-8")
    assert ci_pytest_summary.main([str(xml), "--max-skipped", "0"]) == 1


@pytest.mark.parametrize("value, expected", [("1", True), ("", False), ("0", False), (None, False)])
def test_self_test_skips_graphics_card_only_when_asked(monkeypatch, value, expected):
    """On a user's PC (switch not set) a missing graphics card stays a problem in the report."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("fr_selftest_only", os.path.join(ROOT, "fresing_render", "selftest.py"))
    st = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(st)          # module level has no Blender imports
    if value is None:
        monkeypatch.delenv(st.NO_GPU_ENV, raising=False)
    else:
        monkeypatch.setenv(st.NO_GPU_ENV, value)
    assert st._no_gpu_expected() is expected


def test_real_app_verdicts():
    import ci_real_app as R
    n = R.MIN_CHECKS["ui2"]                 # (raised whenever the test gets new checks)
    ok = "".join(f"[UITEST] PASS check {i}\n" for i in range(n)) + f"[UITEST] RESULT {n}/{n} passed\n"
    assert R.judge("ui2", 0, ok, 15)[0] is True
    # a failing check, a crash before RESULT, a timeout
    v, detail, fails = R.judge("ui2", 0, ok.replace(f"RESULT {n}/{n}", f"RESULT {n - 1}/{n}") +
                               "[UITEST] FAIL undo\n", 15)
    assert v is False and fails == ["[UITEST] FAIL undo"]
    assert "stopped half-way" in R.judge("ui2", 1, "[UITEST] PASS a\n", 15)[1]
    assert "did not finish" in R.judge("ui2", None, ok, 15)[1]
    # checks that silently disappear
    v, detail, _ = R.judge("ui2", 0, "[UITEST] RESULT 20/20 passed\n", 15)
    assert v is False and f"at least {n} checks" in detail
    q = R.MIN_CHECKS_QUICK["ui1"]
    assert R.judge("ui1", 0, f"[UITEST] RESULT {q}/{q} passed\n", 15, quick=True)[0] is True
    # a Python error outside the steps (e.g. a panel that fails to draw) turns it red ...
    stray = ok + "Traceback (most recent call last):\n  File \"ui.py\", line 3, in draw\nAttributeError: 'NoneType'\n"
    v, detail, fails = R.judge("ui2", 0, stray, 15)
    assert v is False and "outside the test steps" in detail and "AttributeError" in fails[-1]
    # ... one inside a step is already a failed check and is not counted twice
    step_err = ok + "[UITEST] ERROR in s_looks Traceback (most recent call last):\nKeyError: 'x'\n"
    assert "outside" not in R.judge("ui2", 0, step_err, 15)[1]


def test_strict_mode_wants_the_app_start_for_real():
    text = (HEAD + OK_LINES + GPU_SKIPS +
            "[ OK ] App start (Desktop shortcut) (0.0 s): skipped (not started from Blender)\n"
            "RESULT: ALL OK (2 skipped because FRESING_SELFTEST_NO_GPU=1)\n")
    assert judge(text)[1] == []                                      # Linux bpy module: fine
    _, problems = ci_check_selftest.judge(text, strict=True)          # real Windows install: not fine
    assert len(problems) == 1 and problems[0].startswith("App start (Desktop shortcut)")


def test_a_lost_check_line_is_noticed():
    lines = OK_LINES.splitlines(keepends=True)
    n = len(lines) - 2 + 2                                         # two lines lost, two graphics-card skips
    _, problems = judge(HEAD + "".join(lines[:-2]) + GPU_SKIPS + "RESULT: ALL OK (2 skipped)\n")
    assert n < ci_check_selftest.MIN_CHECKS
    assert any(f"only {n} checks ran" in p for p in problems)


# ---- task 0036: precheck, parallel groups, reuse of a green run --------------------------------------------

def _pre():
    import ci_precheck
    return ci_precheck


def _versions(v, *, on_main=False, main_v="0.2.28", base_v="0.2.28", released=("0.2.27", "0.2.28"),
              changelog=("0.2.29", "0.2.28")):
    return _pre().check_versions(v, v, list(changelog), on_main=on_main, main_v=main_v, base_v=base_v,
                                 released=set(released))


def test_precheck_versions():
    P = _pre()
    assert _versions("0.2.28")[0] == []                                   # not raised yet on the branch: fine
    assert _versions("0.2.29")[0] == []                                   # raised, newest, CHANGELOG heading
    problems, _ = _versions("0.2.29", main_v="0.2.29")                     # another task merged 0.2.29 first
    assert len(problems) == 1 and "someone took your version number" in problems[0] and "0.2.30" in problems[0]
    problems, _ = _versions("0.2.29", released=("0.2.29",), main_v="0.2.28")    # released, main not yet pulled
    assert "renumber to 0.2.30" in problems[0]
    problems, _ = _versions("0.2.30", changelog=("0.2.28",))
    assert "CHANGELOG.md has no heading for 0.2.30" in problems[0]
    problems, _ = P.check_versions("0.2.29", "0.2.28", ["0.2.29"], on_main=False, main_v="0.2.28",
                                   base_v="0.2.28", released=set())
    assert "version clash inside this commit" in problems[0]
    assert _versions("0.2.28", on_main=True)[0] == []                     # main, already released
    assert _versions("0.2.29", on_main=True)[0] == []
    assert "no heading" in _versions("0.2.30", on_main=True)[0][0]
    assert P.vtuple("0.2.10") > P.vtuple("0.2.9") and P.next_version("0.2.9") == "0.2.10"


def test_precheck_counts_groups_and_task_list_pass_on_this_repository():
    P = _pre()
    assert P.check_counts() == []
    assert P.check_groups() == []
    assert P.check_tasks(open(os.path.join(ROOT, "TASKS.md"), encoding="utf-8").read()) == []
    import ci_check_pccheck
    assert P.full_pccheck_lines(open(os.path.join(ROOT, "fresing_render", "pccheck", "checks.py"),
                                     encoding="utf-8").read()) <= ci_check_pccheck.MIN_LINES_FULL


def test_precheck_counts_full_lines_of_the_pc_check():
    src = ('Q, F, OWN = "quick", "full", "own"\n'
           '@line("a", "A", "0.1", (Q, F))\ndef a(ctx): pass\n'
           '@line("b", "B", "0.1")\ndef b(ctx): pass\n'
           '@line("c", "C", "0.1", modes=(F,))\ndef c(ctx): pass\n'
           '@line("d", "D", "0.1", (OWN,))\ndef d(ctx): pass\n'
           '@line("e", "E", "0.1", (Q,))\ndef e(ctx): pass\n')
    assert _pre().full_pccheck_lines(src) == 3


def test_precheck_finds_a_broken_task_table():
    P = _pre()
    good = "| # | Task | Who |\n| --- | --- | --- |\n| 0001 | a | lead |\n| 0002 | b | worker |\n"
    assert P.check_tasks(good) == []
    bad = good + "| 0003 | c | worker | extra |\n| 0001 | again | lead |\n"
    problems = P.check_tasks(bad)
    assert any("4 cells, the table has 3" in p for p in problems)
    assert any("task 0001 appears twice" in p for p in problems)


def test_precheck_real_app_group_rules(monkeypatch):
    import ci_real_app as R
    P = _pre()
    monkeypatch.setattr(R, "GROUPS", {"a": ["ui1", "ui2"], "b": ["ui2"]})
    problems = P.check_groups()
    assert any("'ui2' is in two groups" in p for p in problems)
    assert any("'pccheck' is in no group" in p for p in problems)


def test_pytest_groups_hold_every_file_once_and_are_balanced():
    import ci_groups
    files = [f"tests/test_{i}.py" for i in range(10)]
    secs = {"tests/test_0.py": 300, "tests/test_1.py": 200, "tests/test_2.py": 150}
    groups = ci_groups.pytest_groups(files, secs, n=4, selftest_secs=100)
    assert sorted(f for g in groups for f in g["files"]) == sorted(files)
    assert sum(g["selftest"] for g in groups) == 1
    assert max(g["secs"] for g in groups) <= 300 + 1e-9                    # the biggest file alone sets the pace
    assert groups == ci_groups.pytest_groups(list(reversed(files)), secs, n=4, selftest_secs=100)   # same split
    m = ci_groups.matrix_pytest() + ci_groups.matrix_demo()
    assert sorted(f for g in m for f in g["files"].split()) == ci_groups.test_files()


def test_demo_files_have_groups_of_their_own():
    """Task 0145: the files that open the made demo project run in the demo groups (after the one job that makes it),
    never in a plain group (which would have no made demo and make it again); demo groups have no packaged self-test."""
    import ci_groups
    demo = ci_groups.matrix_demo()
    files = [f for g in demo for f in g["files"].split()]
    assert "tests/test_demo_project.py" in files and "tests/test_demo_project_park.py" in files
    assert "tests/test_demo_vessel.py" not in files                        # the maker's own tests need no made demo
    assert all(g["name"].startswith("demo ") and not g["selftest"] for g in demo)
    plain = {f for g in ci_groups.matrix_pytest() for f in g["files"].split()}
    assert not plain & set(files)
    assert sum(g["selftest"] for g in ci_groups.matrix_pytest()) == 1


def test_docs_only_changes():
    P = _pre()
    diff_ver = ('diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -9 +9 @@\n-__version__ = "0.2.28"\n'
                '+__version__ = "0.2.29"\n')
    diff_code = diff_ver + '@@ -20 +20 @@\n-x = 1\n+x = 2\n'
    assert P.only_version_line(diff_ver) and not P.only_version_line(diff_code)
    docs = ["docs/USER-GUIDE.md", "CHANGELOG.md", "TASKS.md", "tasks/0036-ci-speed.md", "CLAUDE.md"]
    assert P.docs_only(docs, lambda f: "")
    assert P.docs_only(docs + [P.INIT, P.MANIFEST], lambda f: diff_ver)
    assert not P.docs_only(docs + [P.INIT], lambda f: diff_code)
    assert not P.docs_only(docs + ["fresing_render/blender/ui.py"], lambda f: "")
    assert not P.docs_only(docs + [".github/workflows/tests.yml"], lambda f: "")
    assert not P.docs_only([], lambda f: "")


def test_repository_basics_are_documents():
    """Task 0205: the licence, notices, security policy, contributing file and issue forms run as docs runs."""
    P = _pre()
    for f in ("LICENSE", "THIRD-PARTY-NOTICES.md", "SECURITY.md", "CONTRIBUTING.md", "docs/COMPANY-USE.md",
              ".github/ISSUE_TEMPLATE/bug_report.yml", ".github/ISSUE_TEMPLATE/config.yml"):
        assert P.is_doc_path(f), f
    assert P.docs_only(["LICENSE", ".github/ISSUE_TEMPLATE/feature_request.yml", "SECURITY.md"], lambda f: "")
    # anything else under .github (the workflows) and code stay full runs
    assert not P.is_doc_path(".github/workflows/tests.yml")
    assert not P.is_doc_path(".github/CODEOWNERS")
    assert not P.docs_only(["LICENSE", ".github/workflows/tests.yml"], lambda f: "")
    assert not P.is_doc_path("fresing_render/LICENSE")


def _run(i, tree="t1", conclusion="success"):
    return {"id": i, "status": "completed", "conclusion": conclusion, "created_at": f"2026-11-06T1{i}:00:00Z",
            "head_branch": "task/x", "head_sha": f"sha{i}", "head_commit": {"tree_id": tree}}


def _job(name, conclusion="success"):
    return {"name": name, "conclusion": conclusion}


NEW_JOBS = [_job("Precheck (version, counts, groups; picks the mode)"), _job("Linux - test suite 1"),
            _job("Build the Windows installer zip"), _job("Windows - install + self-test"), _job("Tests - verdict")]
OLD_JOBS = [_job("Linux - test suite + packaged self-test"), _job("Linux - real app (simulated clicks)"),
            _job("Build the Windows installer zip"), _job("Windows - install + self-test")]


def test_a_run_is_proven_only_when_its_tests_are_green():
    P = _pre()
    assert P.run_is_proven(_run(1), NEW_JOBS)[0]
    assert P.run_is_proven(_run(1), OLD_JOBS)[0]                          # runs from before task 0036
    assert not P.run_is_proven(_run(1, conclusion="failure"), NEW_JOBS)[0]
    assert not P.run_is_proven(_run(1), NEW_JOBS[:-1] + [_job("Tests - verdict", "failure")])[0]
    assert not P.run_is_proven(_run(1), [j for j in OLD_JOBS if "real app" not in j["name"]])[0]
    assert not P.run_is_proven(_run(1), [j for j in NEW_JOBS if "Build" not in j["name"]])[0]


def test_reuse_finds_the_green_run_of_the_same_tree():
    P = _pre()
    arts = [{"name": n, "expired": False} for n in P.ARTIFACTS]
    runs = [_run(1, "t1"), _run(2, "t2"), _run(3, "t1")]

    def api(path, jobs=NEW_JOBS, arts=arts):
        if "/runs?" in path:
            return {"workflow_runs": runs}
        if path.endswith("jobs?per_page=100"):
            return {"jobs": jobs}
        return {"artifacts": arts}
    run, _ = P.find_proven_run("t1", "99", api)
    assert run["id"] == 3                                                  # the newest of the two with tree t1
    assert P.find_proven_run("t1", "3", api)[0]["id"] == 1                 # never its own run
    assert P.find_proven_run("t9", "99", api)[0] is None
    run, why = P.find_proven_run("t1", "99", lambda p: api(p, arts=arts[:1]))
    assert run is None and "installer files are gone" in why
    assert P.find_proven_run("t1", "99", lambda p: api(p, jobs=NEW_JOBS[:2]))[0] is None


def test_release_verifies_the_reused_run(monkeypatch):
    import release_tools
    run = _run(5, "tree5")

    def api(path):
        return {"jobs": NEW_JOBS} if path.endswith("jobs?per_page=100") else run
    assert release_tools.verify_run("5", "tree5", api)[0]
    ok, why = release_tools.verify_run("5", "other", api)
    assert not ok and "tree" in why


def test_pytest_summary_seconds_per_file(tmp_path):
    xml = tmp_path / "r.xml"
    xml.write_text('<testsuites><testsuite tests="3" time="5">'
                   '<testcase classname="tests.test_a" name="x" time="1.5"/>'
                   '<testcase classname="tests.test_a.TestThing" name="y" time="2"/>'
                   '<testcase classname="tests.test_b" name="z" time="0.25"/></testsuite></testsuites>')
    assert ci_pytest_summary.file_seconds(str(xml)) == {"tests/test_a.py": 3.5, "tests/test_b.py": 0.2}


def test_ci_status_flags_a_slow_job():
    import ci_status
    rec = {"Linux - real app ui": 8.0}
    assert ci_status.slow_note("Linux - real app ui", 11.9, rec) == ""
    assert "SLOW: usually 8.0 min" in ci_status.slow_note("Linux - real app ui", 12.5, rec)
    assert ci_status.slow_note("Precheck", 0.9, {"Precheck": 0.3}) == ""            # under a minute: never
    assert ci_status.slow_note("new job", 30, rec) == ""                            # nothing recorded yet


def test_ci_status_merge_commit_is_never_a_task_list_only_commit():
    import ci_status
    only = [{"filename": "TASKS.md"}, {"filename": "tasks/0060-x.md"}]
    assert ci_status.commit_only_task_list({"parents": [{}], "files": only})
    # a merge commit: its diff against the first parent is only the task list, but GitHub ran the tests
    assert not ci_status.commit_only_task_list({"parents": [{}, {}], "files": only})
    assert not ci_status.commit_only_task_list({"parents": [{}], "files": only + [{"filename": "docs/a.md"}]})
    assert not ci_status.commit_only_task_list({"parents": [{}], "files": []})


def test_pc_check_lines_split_over_the_runners():
    """Task 0063: the two Linux halves of the PC check (Full) add up to every Full line; Windows runs a subset
    of them, and it keeps the lines that depend on Windows itself."""
    import ci_pccheck_lines as pl
    full = pl.full_ids()
    assert len(full) >= 46 and len(set(full)) == len(full)
    one, two = pl.ids_for("linux1"), pl.ids_for("linux2")
    assert set(one) | set(two) == set(full) and set(one) & set(two) == set(pl.LINUX2_NEEDS)
    win = pl.ids_for("windows")
    assert set(win) < set(full) and set(pl.WINDOWS_SKIPS) == set(full) - set(win)
    for keep in ("app.start", "import.crane", "render.cpu", "queue.frame_shown", "updates.check"):
        assert keep in win, keep
    assert pl.problems() == []
    assert pl.problems([i for i in full if i != "video.labels"]) != []          # a name that is no line any more is noticed


def test_ci_status_keeps_the_slowest_of_the_last_runs():
    import ci_status
    times = {"pytest_files": {"tests/test_a.py": 50.0}}
    ci_status.merge_file_times(times, {"tests/test_a.py": 20.0, "tests/test_b.py": 5.0})
    assert times["pytest_files"] == {"tests/test_a.py": 50.0, "tests/test_b.py": 5.0}
    for secs in (30.0, 25.0, 22.0):                      # the 50 s leaves the last three runs
        ci_status.merge_file_times(times, {"tests/test_a.py": secs})
    assert times["pytest_files"]["tests/test_a.py"] == 30.0
    assert times["pytest_history"]["tests/test_a.py"] == [30.0, 25.0, 22.0]


# ------------------------------------------------- task 0170: the mode of a task's last push (merge main + report)

class _Repo:
    """A small git repository in tmp_path; commits named by a label."""

    def __init__(self, path):
        import subprocess
        self.path, self.sha = str(path), {}
        self._sp = subprocess
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.commit("M0", {"fresing_render/__init__.py": '__version__ = "0.2.10"\nX = 1\n',
                           "fresing_render/blender_manifest.toml": 'version = "0.2.10"\n',
                           "fresing_render/a.py": "a = 1\n", "TASKS.md": "t0\n", "CHANGELOG.md": "c\n"})

    def git(self, *args):
        return self._sp.run(["git", "-C", self.path, *args], capture_output=True, text=True,
                            check=True).stdout.strip()

    def commit(self, label, files):
        for rel, text in files.items():
            full = os.path.join(self.path, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", label)
        self.sha[label] = self.git("rev-parse", "HEAD")
        return self.sha[label]

    def merge(self, label, other):
        self.git("merge", "-q", "--no-ff", "-m", label, other)
        self.sha[label] = self.git("rev-parse", "HEAD")
        return self.sha[label]


class _Runs:
    """Fake GitHub API: runs per commit. state: green | docs-green | reuse | red | cancelled | running-full |
    running-docs (turns docs-green after `turns` polls)."""

    def __init__(self, states, turns=99):
        self.states, self.turns, self.polls, self.ids = dict(states), turns, 0, {}

    def _run(self, sha, state):
        i = self.ids.setdefault(sha, 1000 + len(self.ids))
        if state == "running-docs" and self.polls >= self.turns:
            state = "docs-green"
        done = not state.startswith("running")
        concl = {"red": "failure", "cancelled": "cancelled"}.get(state, "success") if done else None
        return {"id": i, "status": "completed" if done else "in_progress", "conclusion": concl, "head_sha": sha,
                "created_at": "2026-11-16T10:00:00Z", "head_branch": "task/x", "head_commit": {"tree_id": "none"},
                "_state": state}

    def _jobs(self, state):
        pre = _job("Precheck (version, counts, groups; picks the mode)")
        if state in ("green", "red", "cancelled"):
            c = {"red": "failure", "cancelled": "cancelled"}.get(state, "success")
            return [pre, _job("Linux - test suite 1", c), _job("Build the Windows installer zip"),
                    _job("Tests - verdict", c)]
        if state == "docs-green":
            return [pre, _job("Linux - test suite 1", "skipped"), _job("Build the Windows installer zip"),
                    _job("Tests - verdict")]
        if state == "reuse":
            return [pre, _job("Linux - test suite 1", "skipped"), _job("Build the Windows installer zip", "skipped"),
                    _job("Tests - verdict")]
        if state == "lane":                                         # task 0383: a lane run proves nothing
            return [pre, _job("Linux - test suite 1"), _job("Build the Windows installer zip", "skipped"),
                    _job("Tests - verdict (lane run - not a release check)")]
        if state == "catchup":                                      # task 0383: a green catch-up proves its tree
            return [pre, _job("Linux - test suite 1"), _job("Build the Windows installer zip"),
                    _job("Tests - verdict (catch-up)")]
        if state == "running-docs":
            return [pre, _job("Linux - test suite 1", "skipped"), _job("Build the Windows installer zip", None),
                    _job("Tests - verdict", None)]
        return [pre, _job("Linux - test suite 1", None), _job("Build the Windows installer zip", None)]

    def __call__(self, path):
        import re
        if "status=success&per_page=100" in path:                     # reuse: no tree matches in these cases
            return {"workflow_runs": []}
        m = re.search(r"head_sha=([0-9a-f]+)", path)
        if m:
            sha = m.group(1)
            return {"workflow_runs": [self._run(sha, self.states[sha])] if sha in self.states else []}
        m = re.search(r"runs/(\d+)/jobs", path)
        if m:
            sha = {v: k for k, v in self.ids.items()}[int(m.group(1))]
            return {"jobs": self._jobs(self._run(sha, self.states[sha])["_state"])}
        raise AssertionError(path)

    def sleep(self, s):
        self.polls += 1


@pytest.fixture
def repo(tmp_path, monkeypatch):
    P = _pre()
    monkeypatch.setattr(P, "ROOT", str(tmp_path))
    return _Repo(tmp_path)


def _decide(repo, runs, sha, before, ref="refs/heads/main"):
    P = _pre()
    return P.decide("push", ref, repo.sha.get(sha, sha), repo.sha.get(before, before), "1", runs, sleep=runs.sleep)


def _task_branch(r):
    """main M0; the task's code B1 on its branch (ran green); main moves by the task list only (T1)."""
    r.git("checkout", "-q", "-b", "task")
    r.commit("B1", {"fresing_render/a.py": "a = 2\n", "CHANGELOG.md": "c\nnew\n"})
    r.git("checkout", "-q", "main")
    r.commit("T1", {"TASKS.md": "t1\n", "tasks/0099-x.md": "brief\n"})


def test_mode_merge_of_main_and_report_is_docs(repo):
    """Run 43894557321 / 43913541189: the green branch commit, then 'merge main' + report pushed to main."""
    _task_branch(repo)
    repo.git("checkout", "-q", "task")
    repo.merge("B2", "main")
    repo.commit("R", {"tasks/0170-x.md": "report\n", "TASKS.md": "t2\n"})
    runs = _Runs({repo.sha["M0"]: "green", repo.sha["B1"]: "green"})
    mode, _, why = _decide(repo, runs, "R", "T1")
    assert mode == "docs" and repo.sha["B1"][:7] in why, why
    # the old rule walked main's first parents only: M0 (before the task's code) -> full
    assert "TASKS.md" in why


def test_mode_report_on_a_fast_forward_is_docs(repo):
    """The code merge was a fast-forward (its run on main a reuse run); the report comes on top of it."""
    _task_branch(repo)
    repo.git("checkout", "-q", "task")
    repo.merge("B2", "main")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--ff-only", "task")
    repo.commit("R", {"tasks/0170-x.md": "report\n"})
    # B2 ran full on the branch; on main the same commit got a reuse run (no build): the branch run proves it
    runs = _Runs({repo.sha["B2"]: "green"})
    assert _decide(repo, runs, "R", "B2")[0] == "docs"
    runs = _Runs({repo.sha["B2"]: "reuse"})                      # only a reuse run: not proven by itself
    assert _decide(repo, runs, "R", "B2")[0] == "full"


def test_mode_main_moved_by_the_task_list_only(repo):
    """Run 43899493566: main moved by TASKS.md pushes (no runs) between the green code and the report."""
    _task_branch(repo)
    repo.git("checkout", "-q", "task")
    repo.merge("B2", "main")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--ff-only", "task")
    repo.commit("T2", {"TASKS.md": "t3\n"})                     # the lead's push: no run
    repo.commit("T3", {"tasks/0100-y.md": "brief\n"})
    repo.commit("R", {"TASKS.md": "t4\n"})
    runs = _Runs({repo.sha["B2"]: "green"})
    mode, _, why = _decide(repo, runs, "R", "T3")
    assert mode == "docs" and repo.sha["B2"][:7] in why, why


def test_mode_a_merge_that_brings_other_code_is_full(repo):
    _task_branch(repo)
    repo.commit("M1", {"fresing_render/b.py": "b = 1\n"})        # another task's code on main, green there
    repo.git("checkout", "-q", "task")
    repo.merge("B2", "main")
    repo.commit("R", {"tasks/0170-x.md": "report\n"})
    runs = _Runs({repo.sha["M0"]: "green", repo.sha["B1"]: "green", repo.sha["M1"]: "green"})
    mode, _, why = _decide(repo, runs, "R", "M1")
    assert mode == "full" and "code changed" in why, why


@pytest.mark.parametrize("state", ["red", "cancelled", "running-full", "reuse"])
def test_mode_a_candidate_that_did_not_run_green_gives_full(repo, state):
    _task_branch(repo)
    repo.git("checkout", "-q", "task")
    repo.merge("B2", "main")
    repo.commit("R", {"tasks/0170-x.md": "report\n"})
    runs = _Runs({repo.sha["M0"]: "green", repo.sha["B1"]: state})
    assert _decide(repo, runs, "R", "T1")[0] == "full"
    assert runs.polls == 0                                        # a full run still going is not waited for


def test_mode_waits_for_a_docs_run_still_going(repo):
    _task_branch(repo)
    repo.git("checkout", "-q", "task")
    repo.merge("B2", "main")
    repo.commit("R", {"tasks/0170-x.md": "report\n"})
    runs = _Runs({repo.sha["B2"]: "running-docs"}, turns=3)
    mode, _, why = _decide(repo, runs, "R", "T1")
    assert mode == "docs" and runs.polls == 3, (mode, why)
    runs = _Runs({repo.sha["B2"]: "running-docs"}, turns=999)    # never ends: bounded wait, then full
    mode, _, why = _decide(repo, runs, "R", "T1")
    assert mode == "full" and runs.polls == _pre().WAIT_LIMIT // _pre().WAIT_STEP and "stopped waiting" in why


def test_mode_version_line_only_is_docs_other_lines_full(repo):
    _task_branch(repo)
    repo.git("checkout", "-q", "task")
    base = repo.sha["B1"]
    repo.commit("V", {"fresing_render/__init__.py": '__version__ = "0.2.11"\nX = 1\n',
                      "fresing_render/blender_manifest.toml": 'version = "0.2.11"\n', "CHANGELOG.md": "c\n0.2.11\n"})
    runs = _Runs({base: "green"})
    assert _decide(repo, runs, "V", "B1", ref="refs/heads/task")[0] == "docs"
    repo.commit("W", {"fresing_render/__init__.py": '__version__ = "0.2.11"\nX = 2\n'})
    assert _decide(repo, runs, "W", "V", ref="refs/heads/task")[0] == "full"


# ------------------------------------------------- task 0171: Windows in two parts, lane runs while a task is built

def _groups():
    import ci_groups
    return ci_groups


def _plan_files(plan, key="pytest"):
    return {f for g in plan[key] for f in g["files"].split()}


def test_lane_plan_web3d_picks_the_web_tests_not_milling():
    G = _groups()
    plan = G.lane_plan(["fresing_render/blender/web3d.py"])
    assert not plan["full"], plan["why"]
    files = _plan_files(plan)
    assert "tests/test_web3d.py" in files and "tests/test_machining.py" not in files and "tests/test_air.py" not in files
    real = {t for g in plan["realapp"] for t in g["only"].split(",")}
    assert real <= {"customer"} and not plan["windows"] and not plan["build"]   # no milling, no installer
    # (task 0516: the "for the customer" real-app test exports the 3D page, so it names web3d)
    assert len(plan["pytest"]) < G.PYTEST_GROUPS
    plan = G.lane_plan(["fresing_render/blender/ops_web3d.py"])                # ops_x: the tests of x too
    assert "tests/test_web3d.py" in _plan_files(plan)


def test_lane_plan_machining_picks_the_milling_real_app_test():
    plan = _groups().lane_plan(["fresing_render/blender/machining.py"])
    assert not plan["full"] and "tests/test_machining.py" in _plan_files(plan)
    real = {t for g in plan["realapp"] for t in g["only"].split(",")}     # task 0400: only the picked tests, packed
    assert "milling" in real and "linkage" not in real and "cylinder" not in real
    assert "tests/test_web3d.py" not in _plan_files(plan)


@pytest.mark.parametrize("path", ["fresing_render/blender/props.py", "fresing_render/blender/ui.py",
                                  "fresing_render/__init__.py", "fresing_render/blender/handlers.py",
                                  "installer/Install.bat", "tools/build_release.py",
                                  "fresing_render/importer/step_reader.py"])
def test_lane_plan_shared_files_give_full(path):
    plan = _groups().lane_plan(["fresing_render/blender/web3d.py", path])
    assert plan["full"] and path in plan["why"][0]


def test_lane_plan_a_file_no_test_names_gives_full():
    name = "zz" + "_never_named"                       # built here, or this file would name it
    plan = _groups().lane_plan([f"fresing_render/blender/{name}.py"])
    assert plan["full"] and "named by no test" in plan["why"][0]


def test_lane_plan_windows_code_builds_and_runs_part_a():
    G = _groups()
    plan = G.lane_plan(["fresing_render/core/updates.py"])
    assert not plan["full"] and plan["build"] and [p["part"] for p in plan["windows"]] == ["a"]
    assert [p["part"] for p in G.matrix_windows()] == ["a", "b"]
    plan = G.lane_plan(["fresing_render/selftest.py"])
    assert any(g["selftest"] for g in plan["pytest"])                          # the packaged self-test too


def test_lane_plan_documents_and_test_files():
    G = _groups()
    plan = G.lane_plan(["docs/USER-GUIDE.md", "TASKS.md", "tasks/0171-ci-shorter-runs.md"])
    assert not plan["full"] and "tests/test_user_guide.py" in _plan_files(plan)
    plan = G.lane_plan(["tests/test_web3d.py"])
    assert _plan_files(plan) == {"tests/test_web3d.py"}
    plan = G.lane_plan(["tests/test_demo_project_park.py"])                    # a demo file: in a demo group
    assert not plan["pytest"] and _plan_files(plan, "demo") == {"tests/test_demo_project_park.py"}
    assert G.lane_plan(["TASKS.md"])["full"]                                    # nothing to run: not a lane run


def test_lane_plan_every_group_is_valid():
    """The lane plan's real-app groups are GROUPS' own; its pytest groups hold each picked file once."""
    import ci_real_app
    G = _groups()
    plan = G.lane_plan(["fresing_render/core/clash.py"])
    grouped = {t for ts in ci_real_app.GROUPS.values() for t in ts}
    for g in plan["realapp"]:                     # task 0400: packed lane jobs of GROUPS' tests, each runs only them
        assert g["only"] and g["tests"] == g["only"] and set(g["only"].split(",")) <= grouped
        assert not set(g["only"].split(",")) & G.LANE_SKIP_REALAPP
    files = [f for k in ("pytest", "demo") for g in plan[k] for f in g["files"].split()]
    assert len(files) == len(set(files)) and set(files) <= set(G.test_files())
    assert all(g["minutes"] < 16 for g in plan["pytest"])


def test_a_lane_run_proves_nothing():
    P = _pre()
    lane = NEW_JOBS[:-1] + [_job("Tests - verdict (lane run - not a release check)")]
    ok, why = P.run_is_proven(_run(1), lane)
    assert not ok and "lane run" in why


def _lane_repo(r):
    """main M0 (+ a web3d module and its test); the task branch changes the module, version not raised."""
    r.commit("M1", {"fresing_render/web3d.py": "w = 1\n", "tests/test_web3d.py": "from fresing_render import web3d\n",
                    "tests/test_other.py": "x = 1\n"})
    r.git("checkout", "-q", "-b", "task")
    r.commit("L1", {"fresing_render/web3d.py": "w = 2\n"})


def test_mode_lane_while_the_version_is_not_raised(repo):
    _lane_repo(repo)
    runs = _Runs({repo.sha["M1"]: "green"})
    P = _pre()
    mode, _, why, plan = P.decide_plan("push", "refs/heads/task", repo.sha["L1"], repo.sha["M1"], "1", runs,
                                       sleep=runs.sleep, message="Work on web3d")
    assert mode == "lane" and "not raised" in why, why
    assert _plan_files(plan) == {"tests/test_web3d.py"} and not plan["windows"]


def test_mode_full_on_a_version_raise_full_run_word_main(repo):
    _lane_repo(repo)
    runs = _Runs({repo.sha["M1"]: "green"})
    P = _pre()

    def mode(sha, before, ref="refs/heads/task", message="x"):
        return P.decide_plan("push", ref, repo.sha[sha], repo.sha[before], "1", runs, sleep=runs.sleep,
                             message=message)

    assert mode("L1", "M1", message="Work [full run]")[0] == "full"
    assert mode("L1", "M1", message="Try [release rehearsal]")[0] == "full"
    repo.commit("V", {"fresing_render/__init__.py": '__version__ = "0.2.11"\nX = 1\n',
                      "fresing_render/blender_manifest.toml": 'version = "0.2.11"\n', "CHANGELOG.md": "c\n0.2.11\n"})
    m, _, why, _ = mode("V", "L1")
    assert m == "full" and "version raised" in why, why
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--ff-only", "task")
    assert mode("V", "M1", ref="refs/heads/main")[0] == "full"
    assert P.decide_plan("pull_request", "refs/pull/1/merge", repo.sha["L1"], "", "1", runs,
                         sleep=runs.sleep, message="x")[0] == "full"


def test_workflow_runs_windows_in_parts_and_judges_lane_runs():
    text = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    assert "fromJSON(needs.precheck.outputs.windows)" in text and "-Part $env:PART" in text
    assert "lane run - not a release check" in text and "lane)  [ \"$PRE\" = \"success\" ] && lane_ok" in text
    ps = open(os.path.join(ROOT, "tools", "ci_windows_install.ps1"), encoding="utf-8-sig").read()
    assert '[ValidateSet("all", "a", "b")] [string]$Part = "all"' in ps
    for part in ("a", "b"):                                   # every verdict step of the job belongs to a part
        assert f"matrix.part.part == '{part}'" in text


def test_files_that_skip_on_github_never_share_a_pytest_group():
    """Task 0248: each group allows one skipped test; the files that skip one on GitHub by design go to different
    groups, however the times would pack them (here both would land in the lightest group)."""
    import ci_groups
    skippy = sorted(ci_groups.SKIPS_ON_GITHUB)
    files = [f"tests/test_big_{i}.py" for i in range(3)] + skippy
    secs = {f"tests/test_big_{i}.py": 600.0 for i in range(3)}
    secs.update({f: 1.0 for f in skippy})
    groups = ci_groups.pytest_groups(files, secs, n=max(4, len(skippy)), selftest=False)   # (0322: 5 such files)
    owners = [g["name"] for f in skippy for g in groups if f in g["files"]]
    assert len(owners) == len(skippy) == len(set(owners))
    for g in ci_groups.matrix_pytest():                                     # and in the real split
        assert len(ci_groups.SKIPS_ON_GITHUB.intersection(g["files"])) <= 1, g["name"]



# ---------------------------------------------------------------------------------------------- task 0356: assets pack

def test_precheck_every_release_without_a_v_tag_must_be_a_pre_release():
    P = _pre()
    rels = [{"tag_name": "v0.2.270", "prerelease": False}, {"tag_name": "v0.2.9-rehearsal.4", "prerelease": True},
            {"tag_name": "site-kit", "prerelease": True, "draft": True},
            {"tag_name": "assets-1.0.0", "prerelease": True}]
    assert P.check_release_kinds(rels) == []
    bad = P.check_release_kinds(rels + [{"tag_name": "assets-1.0.1", "prerelease": False},
                                        {"tag_name": "stress-model", "prerelease": False, "draft": True}])
    assert len(bad) == 2 and "'assets-1.0.1' is not a pre-release" in bad[0] and "stress-model" in bad[1]
    assert P.released_versions(rels=rels) == {"0.2.270"}          # an assets release is no app version


def test_precheck_runs_the_real_pack_job_only_once_a_pin_exists(tmp_path):
    P = _pre()
    root = str(tmp_path)
    assert not P.real_pack_wanted("full", None, root)                # today: no pin, the job is skipped
    os.makedirs(tmp_path / "installer")
    (tmp_path / "installer" / "assets_pin.json").write_text("{}")
    assert P.real_pack_wanted("full", None, root)
    assert P.real_pack_wanted("lane", {"realpack": True}, root)
    assert not P.real_pack_wanted("lane", {"realpack": False}, root)
    assert not P.real_pack_wanted("docs", None, root) and not P.real_pack_wanted("reuse", None, root)
    assert not P.real_pack_wanted("failed", None, root)


def test_lane_plan_marks_the_pack_code_for_the_real_pack_job():
    G = _groups()
    for path in ("fresing_render/core/assets_pack.py", "tools/assets_check.py"):
        plan = G.lane_plan([path])
        assert not plan["full"] and plan["realpack"], (path, plan.get("why"))
    plan = G.lane_plan(["fresing_render/core/assets_pack.py"])
    assert "tests/test_assets_pack.py" in _plan_files(plan)
    plan = G.lane_plan(["tests/real_pack/test_real_pack.py"])           # in no pytest group: only that job runs it
    assert not plan["full"] and plan["realpack"] and not plan["pytest"]
    assert not G.lane_plan(["fresing_render/blender/web3d.py"])["realpack"]
    assert not any(f.startswith("tests/real_pack/") for f in G.test_files())


def test_workflow_real_pack_job_tags_and_by_hand_check():
    text = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    on = text[text.index("\non:\n"):text.index("\nconcurrency:")]
    # GitHub: paths filters never apply to a tag push, and tags alone would stop the branch runs (task 0356)
    assert '    branches: ["**"]\n    tags-ignore: ["assets-*"]\n    paths-ignore:' in on and "    tags:" not in on
    job = text[text.index("\n  real-pack:\n"):text.index("\n  verdict:\n")]
    assert "    needs: precheck\n    if: ${{ needs.precheck.outputs.realpack == 'true' }}\n" in job
    assert "needs: [precheck, suite, demo, real-app, build, windows, real-pack]" in text
    assert "realpack: ${{ steps.pre.outputs.realpack }}" in text
    assert "rp_ok && ok=true ;;" in text
    assert "secrets." not in job and "fresing-assets-src" not in job          # no secret, nothing private
    assert "key: assets-${{ steps.pin.outputs.version }}-${{ steps.pin.outputs.sha256 }}" in job
    assert "sha256sum -c pack.sha256" in job and "tools/assets_check.py --pin installer/assets_pin.json" in job
    hand = open(os.path.join(ROOT, ".github", "workflows", "assets-check.yml"), encoding="utf-8").read()
    hon = hand[hand.index("\non:\n"):hand.index("\npermissions:")]
    assert "workflow_dispatch:" in hon and "push" not in hon and "pull_request" not in hon
    assert "secrets." not in hand and '--fetch "$TAG"' in hand and "${{ inputs.tag }}\n        run" not in hand


def test_assets_release_workflow_is_by_hand_from_main_with_one_read_only_secret():
    text = open(os.path.join(ROOT, ".github", "workflows", "assets-release.yml"), encoding="utf-8").read()
    on = text[text.index("\non:\n"):text.index("\npermissions:")]
    assert "workflow_dispatch:" in on and "push" not in on and "pull_request" not in on
    assert "if: ${{ github.ref == 'refs/heads/main' }}" in text and "-F prerelease=true" in text
    import re
    assert set(re.findall(r"secrets\.([A-Z_]+)", text)) == {"ASSETS_SRC_DEPLOY_KEY"}
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert "upload-artifact" not in code and "set -x" not in code                 # no working file leaves the runner
    for line in code.splitlines():                     # inputs reach the shell only through env (no injection)
        if "${{ inputs." in line:
            assert re.match(r"\s*(- )?([A-Z]+|name):\s", line), line


# ------------------------------------------------- task 0383: catch-up runs, stale runs, the claim helper, fewer jobs

V11 = {"fresing_render/__init__.py": '__version__ = "0.2.11"\nX = 1\n',
       "fresing_render/blender_manifest.toml": 'version = "0.2.11"\n', "CHANGELOG.md": "c\n0.2.11\n"}


def _catchup_repo(r, main_change=None):
    """main M1 (modules web3d + clash, their tests, the tour); the task branch changes clash and adds a tour stop with
    no version yet (G, its [full run] green); main moves on by another task's change (M2); the branch merges main (C)
    and raises its version, setting the stop's since= (V)."""
    r.commit("M1", {"fresing_render/web3d.py": "w = 1\n", "fresing_render/clash.py": "c = 1\n",
                    "fresing_render/blender/tour.py": 'stop("a", since="0.2.9")\n',
                    "tests/test_web3d.py": "from fresing_render import web3d\n",
                    "tests/test_clash.py": "from fresing_render import clash\n", "tests/test_other.py": "x = 1\n"})
    r.git("checkout", "-q", "-b", "task")
    r.commit("G", {"fresing_render/clash.py": "c = 2\n", "tests/test_other.py": "x = 2\n",
                   "fresing_render/blender/tour.py": 'stop("a", since="0.2.9")\nstop("b", since="")\n'})
    r.git("checkout", "-q", "main")
    r.commit("M2", main_change or {"fresing_render/web3d.py": "w = 2\n"})
    r.git("checkout", "-q", "task")
    try:
        r.merge("C", "main")
    except Exception:                                   # a conflict: the worker settles it by hand
        r.commit("C", {"fresing_render/clash.py": "c = 2\nc9 = 9\n"})
    r.commit("V", dict(V11, **{"fresing_render/blender/tour.py": 'stop("a", since="0.2.9")\nstop("b", since="0.2.11")\n'}))


def _plan(repo, runs, sha, before, message="Task: merge main, version 0.2.11"):
    P = _pre()
    return P.decide_plan("push", "refs/heads/task", repo.sha[sha], repo.sha[before], "1", runs, sleep=runs.sleep,
                         message=message)


def test_a_full_run_word_run_with_the_version_not_raised_is_full_and_proves_its_commit(repo):
    """Row A: '[full run]' while the version is not raised gives a full run, and such a run proves the commit."""
    _lane_repo(repo)
    runs = _Runs({repo.sha["M1"]: "green"})
    assert _plan(repo, runs, "L1", "M1", message="Task: done [full run]")[0] == "full"
    assert _pre().run_is_proven(_run(1), NEW_JOBS)[0]
    assert _pre().proven_state(repo.sha["M1"], runs)[0] == "proven"


def test_stamps_only():
    P = _pre()
    old = 'stop("a", since="0.2.9")\n@tour_set("x", added="0.2.51", changed="0.2.207")\nstop("b", since="")\n'
    new = 'stop("a", since="0.2.9")\n@tour_set("x", added="0.2.51", changed="0.2.11")\nstop("b", since="0.2.11")\n'
    assert P.stamps_only(old, new, "0.2.11") and P.stamps_only(old, old, "0.2.11")
    assert not P.stamps_only(old, new.replace("0.2.11", "0.2.12"), "0.2.11")        # another number than the version
    assert not P.stamps_only(old, new + "x = 1\n", "0.2.11")                         # a line more
    assert not P.stamps_only(old, new.replace('stop("b"', 'stop("c"'), "0.2.11")     # code around the stamp
    assert not P.stamps_only('pin = "3.5.4"\n', 'pin = "3.5.5"\n', "0.2.11")         # a dependency pin is no stamp
    assert not P.stamps_only('x = ""\n', 'x = "0.2.11"\n', "0.2.11")                 # only since= / added= / changed=


def test_catchup_after_a_green_full_run_and_a_merge_of_main(repo):
    _catchup_repo(repo)
    runs = _Runs({repo.sha["G"]: "green"})
    mode, _, why, plan = _plan(repo, runs, "V", "G")
    assert mode == "catchup" and repo.sha["G"][:7] in why, why
    # the tests of main's module + the test the branch changed; a branch module's own tests ran green in G's full run
    assert _plan_files(plan) == {"tests/test_web3d.py", "tests/test_other.py"}
    assert "tests/test_clash.py" not in _plan_files(plan)
    assert plan["build"] and not plan["windows"]
    # task 0386: no real-app test names main's module, yet every merge runs the PC check and the test tour
    assert {t for g in plan["realapp"] for t in g["tests"].split(",")} >= {"pccheck", "pccheck2", "tour", "tour2"}
    # the merge alone (version not raised yet) is a catch-up too: it proves the tree, a lane run would not
    assert _plan(repo, runs, "C", "G")[0] == "catchup"
    # '[full run]' in the message: full
    assert _plan(repo, runs, "V", "G", message="version [full run]")[0] == "full"


@pytest.mark.parametrize("state", ["lane", "red", "cancelled", "running-full", None])
def test_no_catchup_without_a_proven_full_run(repo, state):
    _catchup_repo(repo)
    runs = _Runs({repo.sha["G"]: state} if state else {})
    mode, _, why, _ = _plan(repo, runs, "V", "G")
    assert mode == "full" and "not a catch-up" in why, why


def test_catchup_falls_back_to_full_when_main_brought_a_shared_file(repo):
    _catchup_repo(repo, main_change={"fresing_render/blender/props.py": "p = 1\n"})
    mode, _, why, _ = _plan(repo, _Runs({repo.sha["G"]: "green"}), "V", "G")
    assert mode == "full" and "props.py is shared" in why, why


def test_catchup_with_only_documents_from_main_builds_and_runs_no_test(repo):
    _catchup_repo(repo, main_change={"tasks/0001-x.md": "brief\n", "README.md": "r\n"})
    mode, _, why, plan = _plan(repo, _Runs({repo.sha["G"]: "green"}), "V", "G")
    assert mode == "catchup", why
    assert _plan_files(plan) == {"tests/test_other.py"} and plan["build"]          # the branch's own test only


def test_no_catchup_when_the_push_changes_code_beyond_the_merge(repo):
    _catchup_repo(repo)
    repo.commit("W", {"fresing_render/clash.py": "c = 3\n"})                          # a code change after the merge
    mode, _, why, _ = _plan(repo, _Runs({repo.sha["G"]: "green"}), "W", "V")
    assert mode == "full" and "clash.py" in why and "beyond" in why, why


def test_no_catchup_when_main_and_the_branch_changed_the_same_lines(repo):
    _catchup_repo(repo, main_change={"fresing_render/clash.py": "c = 9\n"})        # the merge needed a hand
    mode, _, why, _ = _plan(repo, _Runs({repo.sha["G"]: "green"}), "V", "G")
    assert mode == "full" and "conflict" in why, why


def test_a_green_catchup_proves_its_tree_and_can_be_the_next_basis(repo):
    """Row C: a green catch-up is a proven run (a fast-forward of main to it is a reuse) and the basis of the next
    catch-up when main moves once more."""
    P = _pre()
    catchup_jobs = NEW_JOBS[:-1] + [_job("Tests - verdict (catch-up)")]
    assert P.run_is_proven(_run(1), catchup_jobs)[0]
    _catchup_repo(repo)
    repo.git("checkout", "-q", "main")
    repo.commit("M3", {"fresing_render/web3d.py": "w = 3\n"})
    repo.git("checkout", "-q", "task")
    repo.merge("C2", "main")
    runs = _Runs({repo.sha["V"]: "catchup"})
    mode, _, why, plan = _plan(repo, runs, "C2", "V")
    assert mode == "catchup" and repo.sha["V"][:7] in why, why
    assert "tests/test_web3d.py" in _plan_files(plan)


class _BranchApi:
    def __init__(self, head, files, status="ahead"):
        self.head, self.files, self.status = head, files, status

    def __call__(self, path):
        if "/branches/" in path:
            return {"commit": {"sha": self.head}}
        if "/compare/" in path:
            return {"status": self.status, "files": [{"filename": f} for f in self.files]}
        raise AssertionError(path)


def test_stale_runs_stop_at_the_precheck():
    P = _pre()
    old, new = "a" * 40, "b" * 40
    assert P.stale_decision("push", "refs/heads/task/x", old, _BranchApi(new, ["fresing_render/a.py"]))
    assert P.stale_decision("push", "refs/heads/task/x", old, _BranchApi(new, ["tasks/0383-x.md", "TASKS.md"])) == ""
    assert P.stale_decision("push", "refs/heads/task/x", old, _BranchApi(old, [])) == ""        # still the head
    assert P.stale_decision("push", "refs/heads/main", old, _BranchApi(new, ["fresing_render/a.py"])) == ""
    assert P.stale_decision("pull_request", "refs/pull/3/merge", old, _BranchApi(new, ["a.py"])) == ""

    def broken(path):
        raise RuntimeError("gh api: 502")
    assert P.stale_decision("push", "refs/heads/task/x", old, broken) == ""                 # never stop for that
    mode, _, why, plan = P.decide_plan("push", "refs/heads/task/x", old, "", "1", _BranchApi(new, ["x.py"]),
                                       message="x")
    assert mode == "stale" and plan is None and new[:7] in why


def _status():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_status
    return ci_status


def test_claim_line_read_written_and_described():
    S = _status()
    from datetime import datetime, timezone
    head = "# Version claim – one merge at a time\n\nOne line below …\n"
    assert S.read_claim(head) is None
    text = S.write_claim(head, "0.2.277 · task 0371 · task/0371-demo-kit · claimed 28 Nov 18:38")
    c = S.read_claim(text)
    assert c == {"version": "0.2.277", "task": "0371", "branch": "task/0371-demo-kit", "when": "28 Nov 18:38"}
    assert S.write_claim(text, "") == head and S.read_claim(S.write_claim(head, "no version · task 0383 · "
                                                                          "task/0383-x · claimed 3 Dec 09:05"))
    now = datetime(2026, 11, 28, 19, 30, tzinfo=timezone.utc)          # 20:30 in Amsterdam (winter time, +1 h)
    lines = S.describe_claim(c, now, branch_moved=lambda b: "2026-11-28T17:40:00Z", api=_ClaimApi(
        pushed="2026-11-28T17:40:00Z"))
    assert "112 min ago" in lines[0] and "110 min ago" in lines[1]
    assert "expired – the next `--claim` takes it over" in lines[2] and "ask the owner" not in " ".join(lines)
    assert "(Amsterdam)" in lines[0]
    assert len(S.describe_claim(c, now, branch_moved=lambda b: "2026-11-28T19:10:00Z")) == 2   # it still moves
    assert S.claim_time("31 Dec 23:50", datetime(2026, 12, 31, 23, 5, tzinfo=timezone.utc)).year == 2026
    assert S.next_version("0.2.276", {"0.2.275", "0.2.276"}) == "0.2.277"
    assert S.next_version("0.2.276", {"0.2.278"}) == "0.2.279"
    assert "taken" not in S.describe_claim(None, now)[0] and "free" in S.describe_claim(None, now)[0]


class _ClaimApi:
    """A fake GitHub for claim_expired (task 0438): the claim's branch, its runs and the compare with main."""

    def __init__(self, pushed="2026-11-30T02:00:00Z", runs=(), cmp="diverged", down=False):
        self.pushed, self.runs, self.cmp, self.down = pushed, list(runs), cmp, down

    def __call__(self, path, raw=False):
        if self.down:
            raise RuntimeError("gh api: 502")
        if "/branches/" in path:
            return {"commit": {"sha": "abc123", "commit": {"committer": {"date": self.pushed}}}}
        if "/actions/runs" in path:
            return {"workflow_runs": [dict(head_branch=path.split("branch=")[1].split("&")[0], **r) for r in self.runs]}
        if "/compare/" in path:
            return {"status": self.cmp}
        raise AssertionError(path)


def test_claim_expires_only_when_old_quiet_runless_and_unmerged():
    """Task 0438 point 1: each condition alone keeps the claim alive; the 0382 case (merged, never unclaimed) frees it."""
    S = _status()
    from datetime import datetime, timezone
    c = {"version": "0.2.296", "task": "0382", "branch": "task/0382-x", "when": "30 Nov 00:26"}    # 23:26 UTC
    now = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)
    done = {"status": "completed", "conclusion": "success", "created_at": "2026-11-30T01:00:00Z"}
    why = S.claim_expired(c, now, _ClaimApi(runs=[done]))
    assert why == "took over from task 0382 (0.2.296, task/0382-x): no push since 30 Nov 03:00, no run going"
    assert S.EXPIRE_MIN == 45
    assert not S.claim_expired(c, datetime(2026, 11, 29, 23, 50, tzinfo=timezone.utc),
                               _ClaimApi(pushed="2026-11-29T22:00:00Z"))                        # young claim (24 min)
    assert not S.claim_expired(c, now, _ClaimApi(pushed="2026-11-30T05:30:00Z"))                 # pushed 30 min ago
    assert not S.claim_expired(c, now, _ClaimApi(runs=[dict(done, created_at="2026-11-30T05:40:00Z")]))  # a new run
    for going in ("queued", "in_progress", "waiting"):
        assert not S.claim_expired(c, now, _ClaimApi(runs=[done, {"status": going}])), going   # a run still going
    assert not S.claim_expired(c, now, _ClaimApi(down=True))                                    # GitHub down
    assert not S.claim_expired(None, now, _ClaimApi())
    assert not S.claim_expired(dict(c, when="garbled"), now, _ClaimApi())
    # 0382, 30 Nov: claimed 00:26, fast-forwarded main 03:51, never unclaimed – main has its head → freed at once
    merged = S.claim_expired(c, now, _ClaimApi(cmp="ahead", pushed="2026-11-30T05:55:00Z"))
    assert merged == "merged: task 0382 had merged (0.2.296, task/0382-x), claim freed"
    assert S.claim_expired(c, now, _ClaimApi(cmp="identical")).startswith("merged: ")
    assert not S.claim_expired(c, now, _ClaimApi(cmp="ahead", runs=[{"status": "in_progress"}]))
    lines = S.describe_claim(c, now, branch_moved=lambda b: "2026-11-30T02:00:00Z", api=_ClaimApi(cmp="ahead"))
    assert "its task has merged" in lines[-1]


def _claim_repo(tmp_path, monkeypatch, branch="task/0438-claim-runs-out"):
    import subprocess
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    run = lambda *a, cwd=work: subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout  # noqa
    run("git", "init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("git", "clone", "-q", str(origin), str(work), cwd=tmp_path)
    run("git", "config", "user.email", "t@example.com")
    run("git", "config", "user.name", "t")
    (work / "tasks").mkdir()
    (work / "tasks" / "MERGING.md").write_text("# Version claim\n\nOne line below.\n", encoding="utf-8")
    (work / "fresing_render").mkdir()
    (work / "fresing_render" / "blender_manifest.toml").write_text('version = "0.2.296"\n', encoding="utf-8")
    run("git", "add", "-A")
    run("git", "commit", "-q", "-m", "m0")
    run("git", "push", "-q", "origin", "HEAD:main")
    run("git", "checkout", "-q", "-b", branch)
    monkeypatch.chdir(work)
    return run


def _claim_args(**kw):
    import argparse
    base = dict(claim=False, unclaim=False, claimed=False, no_version=False, task=None, claim_branch=None, force=False,
                check=False, trailer=None)
    base.update(kw)
    return argparse.Namespace(**base)


def test_claim_takes_an_expired_claim_over_and_the_old_holder_finds_out(tmp_path, monkeypatch, capsys):
    """Task 0438 points 2–3: --claim takes an expired claim over (the line under it, printed too, the next free
    number); the old holder's --check and --wait exit 3; an unexpired claim is still refused with today's text."""
    from datetime import datetime, timezone
    S = _status()
    run = _claim_repo(tmp_path, monkeypatch, branch="task/0382-x")
    monkeypatch.setattr(S, "_released", lambda: {"0.2.296"})
    monkeypatch.setattr(S, "_branch_moved", lambda b: "?")
    fake = _ClaimApi(runs=[{"status": "completed", "created_at": "2026-11-30T01:00:00Z"}])
    monkeypatch.setattr(S, "gh", fake)
    t0 = datetime(2026, 11, 29, 23, 26, tzinfo=timezone.utc)
    assert S.claim(_claim_args(claim=True), now=t0) == 0                            # 0382 claims 0.2.297
    assert S.claim(_claim_args(check=True), now=t0) == 0 and "You hold" in capsys.readouterr().out
    # 30 min later the other task is refused as before (young claim)
    fake.pushed = "2026-11-29T23:30:00Z"
    later = datetime(2026, 11, 29, 23, 56, tzinfo=timezone.utc)
    assert S.claim(_claim_args(claim=True, task="0438", claim_branch="task/0438-y"), now=later) == 1
    out = capsys.readouterr().out
    assert "Held by another task" in out and "expired" not in out
    # 03:00 UTC: claim 3½ h old, no push since 01:00, no run going → taken over
    fake.pushed = "2026-11-30T00:00:00Z"
    now = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)
    assert S.claim(_claim_args(claim=True, task="0438", claim_branch="task/0438-y"), now=now) == 0
    out = capsys.readouterr().out
    note = "took over from task 0382 (0.2.297, task/0382-x): no push since 30 Nov 02:00, no run going"
    assert note in out
    run("git", "fetch", "-q", "origin", "main:refs/remotes/origin/main")
    text = run("git", "show", "origin/main:tasks/MERGING.md")
    assert text.splitlines()[-2].startswith("0.2.297 · task 0438 · task/0438-y")      # 0.2.297 was never released and text.splitlines()[-1] == note
    assert S.read_claim(text)["task"] == "0438" and S.claim_note(text) == note
    assert "(took over from task 0382" in run("git", "log", "-1", "--format=%s", "origin/main")
    # the old holder (still on task/0382-x) finds out
    assert S.claim(_claim_args(check=True), now=now) == 3
    assert "You lost the version claim to task 0438" in capsys.readouterr().out
    assert S.check_lost("task/0382-x", "") == 3                                     # found by branch alone too
    assert "do not fast-forward main" in capsys.readouterr().out
    assert S.check_lost("task/0438-y", "0438") == 0 and not capsys.readouterr().out   # the taker holds it
    assert S.claim(_claim_args(unclaim=True), now=now) == 1 and "You lost" in capsys.readouterr().out
    # --wait: every exit says it (here: no run found → 2 becomes 3)
    monkeypatch.setattr(S, "wait", lambda a: 2)
    monkeypatch.setattr(sys, "argv", ["ci_status.py", "--wait"])
    assert S.main() == 3 and "You lost the version claim" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["ci_status.py", "--wait", "--task", "0438"])
    assert S.main() == 2                                                            # not lost: the wait's own code
    # the taker unclaims; the old holder still knows what happened, and the next claim writes no stale note
    assert S.claim(_claim_args(unclaim=True, task="0438"), now=now) == 0
    assert S.claim(_claim_args(check=True), now=now) == 3
    capsys.readouterr()
    assert S.claim(_claim_args(claim=True, task="0440", claim_branch="task/0440-z"), now=now) == 0
    run("git", "fetch", "-q", "origin", "main:refs/remotes/origin/main")
    assert S.claim_note(run("git", "show", "origin/main:tasks/MERGING.md")) == ""


def test_claim_frees_a_merged_claim_and_tells_the_old_holder(tmp_path, monkeypatch, capsys):
    """Task 0438, the 0382 case: merged into main but never unclaimed → the next --claim frees it ('had merged')."""
    from datetime import datetime, timezone
    S = _status()
    _claim_repo(tmp_path, monkeypatch, branch="task/0382-x")
    monkeypatch.setattr(S, "_released", lambda: {"0.2.296"})
    monkeypatch.setattr(S, "_branch_moved", lambda b: "?")
    fake = _ClaimApi(pushed="2026-11-30T02:40:00Z")
    monkeypatch.setattr(S, "gh", fake)
    assert S.claim(_claim_args(claim=True), now=datetime(2026, 11, 29, 23, 26, tzinfo=timezone.utc)) == 0
    fake.cmp = "ahead"                                          # 03:51: main fast-forwarded to the branch, no unclaim
    monkeypatch.setattr(S, "_released", lambda: {"0.2.296", "0.2.297"})                 # … and 0.2.297 was released
    now = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)
    assert S.claim(_claim_args(claim=True, task="0430", claim_branch="task/0430-y"), now=now) == 0
    out = capsys.readouterr().out
    assert "task 0382 had merged (0.2.297, task/0382-x), claim freed" in out and "0.2.298 · task 0430" in out
    assert S.claim(_claim_args(check=True), now=now) == 0                         # merged: nothing lost
    assert "freed" in capsys.readouterr().out


def test_claude_md_has_the_claim_expiry_rule():
    text = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    assert "never take it over" not in text and "ci_status.py --check" in text and "--unclaim --force" in text


def test_claim_and_unclaim_push_only_the_claim_file(tmp_path, monkeypatch, capsys):
    """--claim against a local 'GitHub': writes tasks/MERGING.md on main, refuses while another task holds it,
    --unclaim empties it; the task's own work is never pushed."""
    import argparse
    import subprocess
    S = _status()
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    run = lambda *a, cwd=work: subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout  # noqa
    run("git", "init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("git", "clone", "-q", str(origin), str(work), cwd=tmp_path)
    run("git", "config", "user.email", "t@example.com")
    run("git", "config", "user.name", "t")
    (work / "tasks").mkdir()
    (work / "tasks" / "MERGING.md").write_text("# Version claim\n\nOne line below.\n", encoding="utf-8")
    (work / "fresing_render").mkdir()
    (work / "fresing_render" / "blender_manifest.toml").write_text('version = "0.2.276"\n', encoding="utf-8")
    run("git", "add", "-A")
    run("git", "commit", "-q", "-m", "m0")
    run("git", "push", "-q", "origin", "HEAD:main")
    run("git", "checkout", "-q", "-b", "task/0383-ci-catch-up")
    (work / "mine.py").write_text("x = 1\n", encoding="utf-8")
    run("git", "add", "-A")
    run("git", "commit", "-q", "-m", "my work")
    monkeypatch.chdir(work)
    monkeypatch.setattr(S, "_released", lambda: {"0.2.276"})
    monkeypatch.setattr(S, "_branch_moved", lambda b: "?")

    def down(path, raw=False):
        raise RuntimeError("gh api: no network")
    monkeypatch.setattr(S, "gh", down)                  # GitHub not reachable: a claim never expires

    def args(**kw):
        base = dict(claim=False, unclaim=False, claimed=False, no_version=False, task=None, claim_branch=None,
                    force=False, check=False, trailer=["Co-Authored-By: x"])
        base.update(kw)
        return argparse.Namespace(**base)

    def on_main():
        run("git", "fetch", "-q", "origin", "main:refs/remotes/origin/main")
        return run("git", "show", "origin/main:tasks/MERGING.md"), run("git", "log", "-1", "--format=%B%n%H",
                                                                       "origin/main")

    assert S.claim(args(claim=True)) == 0
    text, log = on_main()
    assert S.read_claim(text)["version"] == "0.2.277" and S.read_claim(text)["task"] == "0383"
    assert "Version claim: 0.2.277 for task 0383" in log and "Co-Authored-By: x" in log
    assert run("git", "ls-tree", "--name-only", "-r", "origin/main").split() == [
        "fresing_render/blender_manifest.toml", "tasks/MERGING.md"]                    # my work stays on my branch
    assert run("git", "rev-parse", "--abbrev-ref", "HEAD").strip() == "task/0383-ci-catch-up"
    assert S.claim(args(claim=True)) == 0 and "already" in capsys.readouterr().out    # mine: nothing pushed again
    assert S.claim(args(claim=True, task="0390")) == 1                                 # another task: refused
    assert "Held by another task" in capsys.readouterr().out
    assert S.claim(args(unclaim=True, task="0390")) == 1                               # not theirs to give back
    assert S.claim(args(unclaim=True)) == 0
    assert S.read_claim(on_main()[0]) is None
    assert S.claim(args(claim=True, no_version=True)) == 0
    assert S.read_claim(on_main()[0])["version"] == "no version"


def test_workflow_runs_catchup_and_stale_modes():
    text = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    jobs = {name: text[text.index(f"\n  {name}:\n"):] for name in ("suite", "demo", "real-app", "build", "windows")}
    for name, body in jobs.items():
        cond = body[:body.index("runs-on:")]
        assert "catchup" in cond, name                                    # every test job runs in a catch-up
    assert "demo-make" not in text and 'python tests/demo_made.py "$RUNNER_TEMP/demo-made"' in jobs["demo"]
    pre = text[text.index("\n  precheck:\n"):text.index("\n  suite:\n")]
    assert "actions: write" in pre and "fetch-depth: 300" in pre               # cancels itself; merge-base reach
    assert "catchup) [ \"$PRE$BUILD\" = \"successsuccess\" ] && lane_ok && rp_ok && ok=true ;;" in text
    assert "' (catch-up)'" in text and "tests/test_tour_versions.py" in jobs["build"]


def test_matrices_start_with_the_slowest_and_one_full_run_takes_at_most_20_jobs_at_once():
    G = _groups()
    for m in (G.matrix_pytest(), G.matrix_real_app()):
        mins = [g["minutes"] for g in m]
        assert mins == sorted(mins, reverse=True)
    # task 0383: GitHub Pro runs 40 jobs at once – two full runs side by side: the test jobs that start together
    at_once = len(G.matrix_pytest()) + len(G.matrix_demo()) + len(G.matrix_real_app()) + 1       # + the build
    assert at_once <= 20, at_once


def test_catchup_plan_registry_files_from_main_get_their_own_checks_core_files_stay_full():
    """Feature tasks append to the function list, the test tour, the PC check and the CI counts: brought by main in a
    catch-up they get their own checks; props / reimport / the importer still make it full. In a lane run all stay full."""
    G = _groups()
    plan = G.catchup_plan(["fresing_render/blender/tour.py", "fresing_render/core/functions.py",
                           "fresing_render/pccheck/checks.py", "tools/ci_check_pccheck.py"], [])
    assert not plan["full"], plan["why"]
    files = _plan_files(plan)
    assert {"tests/test_tour.py", "tests/test_functions.py", "tests/test_pccheck.py", "tests/test_ci_tools.py"} <= files
    real = {t for g in plan["realapp"] for t in g["tests"].split(",")}
    assert {"tour", "tour2", "pccheck", "pccheck2"} <= real
    import ci_real_app                                       # only the groups of the PC check and the tour (task 0386)
    assert {g["name"] for g in plan["realapp"]} == {g for g, ts in ci_real_app.GROUPS.items()
                                                    if set(ts) & set(G.CATCHUP_ALWAYS)}
    assert plan["build"]
    for core in ("fresing_render/blender/props.py", "fresing_render/blender/reimport.py",
                 "fresing_render/importer/step_reader.py", "fresing_render/blender/handlers.py", "installer/Install.bat"):
        assert G.catchup_plan(["fresing_render/blender/tour.py", core], [])["full"], core
    lane = G.lane_plan(["fresing_render/blender/tour.py"])     # task 0400: a lane run runs the tour's own pytest checks,
    assert not lane["full"] and "tests/test_tour.py" in _plan_files(lane) and not lane["realapp"]   # not the real app


def _real(plan):
    return {t for g in plan["realapp"] for t in g["tests"].split(",")}


def test_every_catchup_runs_the_pc_check_and_the_test_tour():
    """Task 0386: the owner often installs only every 4-10 updates, so every merge runs the PC check (both halves) and
    the test tour (both halves) on the merged code – also when no test names what main brought. Looked up by test name:
    whatever group holds them."""
    G = _groups()
    for main_files, own in (([], []), (["README.md", "tasks/0001-x.md"], []), (["fresing_render/core/words.py"], []),
                            ([], ["tests/test_ci_tools.py"])):
        plan = G.catchup_plan(main_files, own)
        assert not plan["full"], plan["why"]
        assert set(G.CATCHUP_ALWAYS) <= _real(plan), (main_files, plan["realapp"])
        assert "pccheckheavy" not in G.CATCHUP_ALWAYS
        groups = [g["name"] for g in plan["realapp"]]
        assert len(groups) == len(set(groups))
        assert plan["realapp"] == G.slowest_first(plan["realapp"])
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_real_app
    held = {g for g, ts in ci_real_app.GROUPS.items() if set(ts) & set(G.CATCHUP_ALWAYS)}
    assert {g["name"] for g in G.catchup_plan([], [])["realapp"]} == held


def test_lane_and_full_runs_are_unchanged_by_the_catchup_rule():
    """Task 0386: a lane run still never runs the PC check or the tour; a full run still runs every group."""
    G = _groups()
    plan = G.lane_plan(["fresing_render/core/words.py"])
    assert not plan["full"] and "pccheck" not in {g["name"] for g in plan["realapp"]}, plan["realapp"]
    assert not any("every merge runs" in w for w in plan["why"]), plan["why"]
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_real_app
    assert {g["name"] for g in G.matrix_real_app()} == set(ci_real_app.GROUPS)


def test_claim_times_are_amsterdam_time_summer_and_winter():
    """The owner's times (CLAUDE.md) are Amsterdam time: a claim line too, or the 90-minute rule reads an hour wrong."""
    S = _status()
    from datetime import datetime, timezone
    winter = datetime(2026, 11, 28, 20, 23, tzinfo=timezone.utc)
    summer = datetime(2026, 7, 1, 20, 23, tzinfo=timezone.utc)
    assert S.amsterdam(winter).strftime("%d %b %H:%M") == "28 Nov 21:23"
    assert S.amsterdam(summer).strftime("%d %b %H:%M") == "01 Jul 22:23"
    assert S.claim_time("28 Nov 21:23", winter) == winter and S.claim_time("1 Jul 22:23", summer) == summer
    # the switch: last Sunday of March / October, 01:00 UTC
    assert S.amsterdam(datetime(2026, 3, 29, 0, 59, tzinfo=timezone.utc)).hour == 1
    assert S.amsterdam(datetime(2026, 3, 29, 1, 0, tzinfo=timezone.utc)).hour == 3
    assert S.amsterdam(datetime(2026, 10, 25, 0, 59, tzinfo=timezone.utc)).hour == 2
    assert S.amsterdam(datetime(2026, 10, 25, 1, 0, tzinfo=timezone.utc)).hour == 2
    from zoneinfo import ZoneInfo                                       # the same as the time-zone database
    for m in range(1, 13):
        for d in (1, 15, 28):
            u = datetime(2026, m, d, 12, tzinfo=timezone.utc)
            assert S.amsterdam(u).utcoffset() == u.astimezone(ZoneInfo("Europe/Amsterdam")).utcoffset()


# ------------------------------------------------- task 0400: merges first, small runs while building

def _usage():
    import ci_usage
    return ci_usage


def _ujob(name, created, started, completed, conclusion="success", runner="GitHub Actions 1"):
    return {"name": name, "created": created, "started": started, "completed": completed, "conclusion": conclusion,
            "status": "completed", "labels": ["ubuntu-24.04"], "runner": runner}


def test_usage_modes_waits_and_jobs_that_never_ran():
    """Point 1: the measuring tool – a run's mode from its jobs, minutes queued and running, the waits along a merge
    run's chain, and a job cancelled while it waited (no runner) counts no running minute."""
    U = _usage()
    t = lambda m: f"2026-11-29T10:{m:02d}:00Z"                       # noqa: E731
    pre = _ujob("Precheck (version, counts, groups; picks the mode)", t(0), t(1), t(2))
    full = {"id": 1, "branch": "task/x", "conclusion": "success", "created": t(0), "message": "Task 0123: x [full run]",
            "jobs": [pre, _ujob("Linux - test suite 1", t(2), t(12), t(30)),
                     _ujob("Linux - real app ui", t(2), t(5), t(15)), _ujob("Tests - verdict", t(30), t(34), t(35))]}
    lane = {"id": 2, "branch": "task/y", "conclusion": "cancelled", "created": t(0), "message": "Task 0124: y",
            "jobs": [pre, _ujob("Linux - test suite 1", t(2), t(3), t(9), "cancelled"),
                     _ujob("Linux - test suite 2", t(2), t(2), t(9), "cancelled", runner=""),   # never got a runner
                     _ujob("Tests - verdict (lane run - not a release check)", t(9), t(9), t(10))]}
    reuse = {"id": 3, "branch": "main", "conclusion": "success", "created": t(0), "message": "Task 0123: merge",
             "jobs": [pre, _ujob("Tests - verdict", t(2), t(5), t(6)),
                      _ujob("Publish the release (new version on main)", t(6), t(10), t(11))]}
    assert [U.mode_of(r) for r in (full, lane, reuse)] == ["full", "lane", "reuse"]
    from datetime import datetime, timezone
    now = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
    run_m, queue_m, n = U.job_stats(lane, now)
    assert n == 4 and run_m == 1 + 6 + 0 + 1 and queue_m == 1 + 1 + 7 + 0
    longest, chain, length = U.merge_wait(reuse)
    assert longest == 4 and chain == 1 + 3 + 4 and length == 11     # every single job of main's chain waits again
    assert U.task_of(full) == "0123"
    import io
    out = io.StringIO()
    res = U.report([full, lane, reuse], out)
    assert res["tasks"]["0123"]["full_tag"] == 1 and res["modes"]["lane"]["cancelled_runs"] == 1
    assert "| lane |" in out.getvalue() and "Merge path" in out.getvalue()


def test_usage_reads_the_version_claims_from_main(tmp_path):
    import subprocess
    from datetime import datetime, timezone
    U = _usage()
    g = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)   # noqa: E731
    g("init", "-q", "-b", "main")
    g("config", "user.email", "t@example.com")
    g("config", "user.name", "t")
    (tmp_path / "tasks").mkdir()
    for subject, text in (("Version claim: 0.2.290 for task 0400", "a"), ("Version claim: free again (task 0400, "
                          "0.2.290)", "b"), ("Version claim: no version for task 0401", "c")):
        (tmp_path / "tasks" / "MERGING.md").write_text(text)
        g("add", "-A")
        g("commit", "-q", "-m", subject)
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        rows = U.claims(datetime(2020, 1, 1, tzinfo=timezone.utc), ref="main")
    finally:
        os.chdir(cwd)
    assert [(c["task"], c["version"], c["freed"] is not None) for c in rows] == \
        [("0400", "0.2.290", True), ("0401", "", False)]


def test_claim_holders_full_run_is_on_the_merge_path():
    """Task 0466 point 7: the claim holder's full run (its last push had to run full) gets every job at once, like its
    catch-up; a full run of another branch, a lane run of the claim holder and a full run with no claim stay work in
    progress, and wip_runs keeps leaving the claim holder's runs out."""
    P = _pre()
    claim = {"version": "0.2.302", "task": "0432", "branch": "task/0432-x", "when": "30 Nov 18:00"}
    merge, why = P.on_merge_path("push", "refs/heads/task/0432-x", "full", claim)
    assert merge and "full run of task 0432" in why
    assert not P.on_merge_path("push", "refs/heads/task/0433-y", "full", claim)[0]
    assert not P.on_merge_path("push", "refs/heads/task/0432-x", "lane", claim)[0]
    assert not P.on_merge_path("push", "refs/heads/task/0432-x", "full", None)[0]      # [full run] before the claim
    runs = {"in_progress": [{"id": 1, "head_branch": "task/0432-x"}, {"id": 2, "head_branch": "task/0433-y"}],
            "queued": []}
    api = lambda path: {"workflow_runs": runs["queued" if "status=queued" in path else "in_progress"]}
    assert P.wip_runs("9", claim, api=api) == 2                       # this run + task/0433-y, not the claim holder


def test_merge_path_runs_every_job_work_in_progress_shares_the_slots():
    """Point 2: main and the claim holder's catch-up are never capped; work in progress shares what the reserve
    leaves, at least WIP_MIN, at most WIP_MAX jobs at once."""
    P = _pre()
    claim = {"version": "0.2.290", "task": "0400", "branch": "task/0400-x", "when": "29 Nov 18:00"}
    assert P.on_merge_path("push", "refs/heads/main", "reuse", claim)[0]
    assert P.on_merge_path("push", "refs/heads/task/0400-x", "catchup", claim)[0]
    assert not P.on_merge_path("push", "refs/heads/task/0401-y", "catchup", claim)[0]   # no claim: work in progress
    assert not P.on_merge_path("push", "refs/heads/task/0400-x", "lane", claim)[0]      # building, even with the claim
    assert not P.on_merge_path("pull_request", "refs/pull/1/merge", "full", None)[0]
    assert P.share(True, claim, 10) == 0
    assert P.share(False, claim, 1) == P.WIP_MAX
    assert P.share(False, claim, 10) == (P.SLOTS - P.MERGE_RESERVE) // 10   # 10 tasks building: 48 jobs each
    assert P.share(False, None, 10) == (P.SLOTS - P.IDLE_RESERVE) // 10
    assert P.share(False, claim, 10) < P.share(False, None, 10)       # a claim keeps more slots free
    n = 10
    assert n * P.share(False, claim, n) <= P.SLOTS - P.MERGE_RESERVE           # the reserve stays free


def test_widths_with_the_organizations_500_slots():
    """Task 0583s (GitHub Enterprise, 500 jobs at once): runs -> jobs at once, without / with a version claim."""
    P = _pre()
    assert P.SLOTS == 500
    claim = {"task": "0001"}
    table = {n: (P.share(False, None, n), P.share(False, claim, n)) for n in (1, 3, 6, 10, 20)}
    assert table == {1: (64, 64), 3: (64, 64), 6: (64, 64), 10: (49, 48), 20: (24, 24)}, table
    for n in table:
        assert n * table[n][0] <= P.SLOTS - P.IDLE_RESERVE and n * table[n][1] <= P.SLOTS - P.MERGE_RESERVE
    assert P.share(True, claim, 10) == 0                                    # the merge path runs every job at once


def test_ten_tasks_building_each_get_a_full_runs_jobs():
    P = _pre()
    for claim in (None, {"task": "0001"}):
        assert P.share(False, claim, 10) >= 32


def test_split_width_shares_a_run_over_its_matrices():
    P = _pre()
    sizes = {"pytest": 10, "demo": 1, "realapp": 8, "windows": 2}
    w = P.split_width(6, sizes)
    assert sum(w.values()) == 6 and all(v >= 1 for v in w.values()) and w["pytest"] >= w["realapp"] >= w["demo"]
    assert P.split_width(0, sizes) == sizes                          # merge path: everything at once
    assert P.split_width(40, sizes) == sizes
    w = P.split_width(2, {"pytest": 3, "demo": 0, "realapp": 1, "windows": 0})
    assert w == {"pytest": 1, "demo": 1, "realapp": 1, "windows": 1}   # empty matrices: 1 (their job is skipped)
    for width in range(1, 25):                                       # never above the width (one each at least)
        w = P.split_width(width, sizes)
        assert sum(w.values()) == min(max(width, 4), 21) and all(1 <= w[k] <= sizes[k] for k in sizes)


def test_wip_runs_counts_work_in_progress_only():
    P = _pre()
    claim = {"version": "0.2.290", "task": "0400", "branch": "task/0400-x", "when": "29 Nov 18:00"}
    runs = {"in_progress": [{"id": 1, "head_branch": "task/a"}, {"id": 2, "head_branch": "main"},
                            {"id": 3, "head_branch": "task/0400-x"}, {"id": 9, "head_branch": "task/me"}],
            "queued": [{"id": 4, "head_branch": "task/b"}, {"id": 1, "head_branch": "task/a"}]}

    def api(path):
        status = path.split("status=")[1].split("&")[0]
        return {"workflow_runs": runs[status]}
    assert P.wip_runs("9", claim, api) == 3                           # me, a, b – not main, not the claim holder


def test_workflow_caps_every_test_matrix_by_the_precheck():
    text = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    assert "par: ${{ steps.pre.outputs.par }}" in text
    for key in ("pytest", "demo", "realapp", "windows"):
        assert f"max-parallel: ${{{{ fromJSON(needs.precheck.outputs.par).{key} }}}}" in text, key
    assert 'SELECT="--only $ONLY"' in text and "ONLY: ${{ matrix.group.only }}" in text


def test_names_and_strict_names():
    """Point 3: a module is named by a whole name (matrix_world does not name world.py), first by its use as a module."""
    G = _groups()
    assert not G._names("ob.matrix_world.translation", {"world"}) and G._names("the world is round", {"world"})
    for text in ("from fresing_render.blender import build, world, render", "import world", "world.apply(scene)",
                 "x = mod('blender.world')", "from fresing_render.blender.world import apply", "see world.py"):
        assert G._strict(text, {"world", "world.py"}), text
    for text in ("ob.matrix_world.x", "scene.world.color", "the world is round", "new_world = 1"):
        assert not G._strict(text, {"world", "world.py"}), text


def test_added_only():
    G = _groups()
    ok, words = G.added_only("@@ -1 +1,2 @@\n+    from .blender import ops_assets   # task 0357\n"
                             "-x = a.CLASSES + b.CLASSES\n+x = a.CLASSES + b.CLASSES + ops_assets.CLASSES\n")
    assert ok and "ops_assets" in words
    assert not G.added_only("-    update=_old,\n+    update=_new,\n")[0]          # an edit, not an addition
    assert G.added_only("") == (True, set())


def test_lane_plan_additive_shared_files_run_the_named_modules_tests():
    G = _groups()
    diff = {"fresing_render/__init__.py": "+    from .blender import measure\n",
            "fresing_render/blender/props.py": "+    fr_x: bpy.props.BoolProperty(name='X')\n",
            "fresing_render/blender/ui.py": "-    a = 1\n+    a = 2\n"}
    plan = G.lane_plan(["fresing_render/__init__.py"], diff_of=diff.get)
    assert not plan["full"], plan["why"]
    files = _plan_files(plan)
    assert "tests/test_measure.py" in files and G.ADDITIVE_TESTS <= files and "tests/test_web3d.py" not in files
    assert not G.lane_plan(["fresing_render/blender/props.py"], diff_of=diff.get)["full"]
    assert G.lane_plan(["fresing_render/blender/ui.py"], diff_of=diff.get)["full"]           # an edit: full
    assert G.lane_plan(["fresing_render/__init__.py"])["full"]                                # no diff: full
    assert G.catchup_plan(["fresing_render/blender/props.py"], [])["full"]                   # a catch-up: as before


def test_lane_plan_registry_files_run_their_own_checks_without_the_real_app():
    G = _groups()
    for path, test in (("fresing_render/core/functions.py", "tests/test_functions.py"),
                       ("fresing_render/pccheck/checks.py", "tests/test_pccheck.py"),
                       ("fresing_render/blender/tour.py", "tests/test_tour.py"),
                       ("tools/ci_precheck.py", "tests/test_ci_tools.py"),
                       (".github/workflows/tests.yml", "tests/test_ci_tools.py")):
        plan = G.lane_plan([path])
        assert not plan["full"] and test in _plan_files(plan) and not plan["realapp"], path


def test_lane_plan_windows_only_when_the_change_touches_windows_code():
    G = _groups()
    path = "fresing_render/blender/decals.py"                       # has os.name == "nt" somewhere
    assert G.lane_plan([path])["windows"]                           # no diff: the whole file (as before)
    plan = G.lane_plan([path], diff_of=lambda f: "+    size = 2\n")
    assert not plan["windows"] and not plan["build"]
    plan = G.lane_plan([path], diff_of=lambda f: '+    if os.name == "nt":\n')
    assert plan["windows"] and plan["build"]


def test_lane_plan_follows_importers_of_a_file_no_test_names(tmp_path):
    G = _groups()
    root = tmp_path
    (root / "tools").mkdir()
    (root / "tests").mkdir()
    for rel in ("tools/ci_real_app.py", "tools/ci_times.json"):
        (root / rel).write_text(open(os.path.join(ROOT, rel), encoding="utf-8").read())
    (root / "tools" / "zz_helper_parts.py").write_text("def rail(): return 1\n")
    (root / "tools" / "zz_make_model.py").write_text("import zz_helper_parts\n")
    (root / "tests" / "test_zz_model.py").write_text("import zz_make_model\n")
    (root / "tests" / "test_other.py").write_text("x = 1\n")
    plan = G.lane_plan(["tools/zz_helper_parts.py"], str(root))
    assert not plan["full"] and _plan_files(plan) == {"tests/test_zz_model.py"}
    assert "which import it" in plan["why"][0]
    (root / "tools" / "zz_lonely.py").write_text("x = 1\n")
    assert G.lane_plan(["tools/zz_lonely.py"], str(root))["full"]


def test_lane_real_app_tests_are_packed_into_few_jobs():
    G = _groups()
    groups = {"machines": ["milling", "cylinder", "linkage", "waycover"], "ui": ["ui1", "spool"]}
    jobs = {"Linux - real app machines": 16.0, "Linux - real app ui": 6.0}
    packs = G.pack_real_app({"milling", "linkage", "spool"}, groups, jobs)
    assert len(packs) == 1 and set(packs[0]["only"].split(",")) == {"milling", "linkage", "spool"}
    packs = G.pack_real_app({"milling", "cylinder", "linkage", "waycover"}, groups, {"Linux - real app machines": 40.0})
    assert len(packs) == 4 and all(p["minutes"] <= 10 for p in packs)


def test_full_run_warnings_second_full_run_and_a_catchup_would_do(repo):
    """Point 4: a [full run] where a catch-up would do, and a branch's second [full run], are warned about."""
    _catchup_repo(repo)
    P = _pre()
    runs = _Runs({repo.sha["G"]: "green"})
    warns = P.full_run_warnings("push", "refs/heads/task", repo.sha["V"], "merge main, version [full run]", runs)
    assert any("catch-up" in w for w in warns), warns
    assert not P.full_run_warnings("push", "refs/heads/task", repo.sha["V"], "merge main, version", runs)
    assert not P.full_run_warnings("push", "refs/heads/main", repo.sha["V"], "x [full run]", runs)
    repo.git("commit", "-q", "--amend", "-m", "G2 [full run]")            # V itself is now a [full run] commit …
    repo.commit("W", {"fresing_render/clash.py": "c = 3\n"})               # … and W comes after it
    warns = P.full_run_warnings("push", "refs/heads/task", repo.sha["W"], "fix [full run]", _Runs({}))
    assert any("number 2" in w for w in warns), warns


def test_claim_quiet_warns_when_a_green_claim_sits():
    """Point 4b: the claim held > 20 min after its branch's run went green, and main lacks it → a warning."""
    S = _status()
    from datetime import datetime, timezone
    claim = {"version": "0.2.287", "task": "0389", "branch": "task/0389-x", "when": "29 Nov 16:10"}
    state = {"conclusion": "success", "status": "completed", "updated": "2026-11-29T14:32:00Z", "cmp": "diverged"}

    def api(path):
        if "/compare/" in path:
            return {"status": state["cmp"]}
        return {"workflow_runs": [{"head_branch": "task/0389-x", "created_at": "2026-11-29T14:10:00Z",
                                   "updated_at": state["updated"], "status": state["status"],
                                   "conclusion": state["conclusion"], "head_sha": "abc"}]}
    now = datetime(2026, 11, 29, 15, 35, tzinfo=timezone.utc)
    w = S.claim_quiet(claim, now, api)
    assert "0389" in w and "63 min ago" in w
    assert not S.claim_quiet(claim, datetime(2026, 11, 29, 14, 45, tzinfo=timezone.utc), api)   # 13 min: fine
    state["cmp"] = "ahead"
    assert not S.claim_quiet(claim, now, api)                       # main has it: only the unclaim is left
    state.update(cmp="diverged", conclusion="failure")
    assert not S.claim_quiet(claim, now, api)                       # red: the session has work
    assert not S.claim_quiet(None, now, api)


def test_wait_stays_under_a_tool_calls_ten_minutes_and_says_call_again():
    S = _status()
    assert S.WAIT_CALL_MIN < 10 and "call `python3 tools/ci_status.py --wait` again" in S.still_running_note()
    text = open(os.path.join(ROOT, "tools", "ci_status.py"), encoding="utf-8").read()
    assert "90 * 60" not in text and "WAIT_CALL_MIN" in text


def test_claude_md_has_the_merge_rules():
    text = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    assert "never ends its turn while it holds the version claim" in text and "WAITING FOR YOU:" in text
    assert "ONE `[full run]`" in text and "tools/ci_usage.py" in text


def test_claim_of_a_task_with_a_letter_is_read():
    """0381a's claim line was not read (task \\d{4} only): the precheck would have counted the claim as free."""
    S = _status()
    c = S.read_claim("0.2.290 · task 0381a · task/0381a-hide-viewport · claimed 29 Nov 16:20")
    assert c and c["task"] == "0381a" and S._current_task("task/0381a-hide-viewport") == "0381a"


# ---------------------------------------------------------------------------------------------- task 0466: helper runs

def _helper():
    import ci_helper
    return ci_helper


@pytest.fixture(autouse=True)
def _helper_tests_count_40_slots(request, monkeypatch):
    """The sweep's tests below were written with 40 slots (their numbers say so); task 0470 raised SLOTS to 60 – the
    sweep reads P.SLOTS, so these tests pin it (the widths with 60 have their own test)."""
    if "sweep" in request.node.name or "helper" in request.node.name:
        import ci_precheck
        monkeypatch.setattr(ci_precheck, "SLOTS", 40)


PLAN = {"pytest": [{"name": str(i), "files": f"tests/test_{i}.py", "selftest": i == 8} for i in range(1, 11)],
        "demo": [{"name": "demo 1", "files": "tests/test_demo_project.py"}],
        "realapp": [{"name": n} for n in ("pccheck", "tour", "ui", "scenes")],
        "par": {"pytest": 2, "demo": 1, "realapp": 1}}       # a narrow run: it started with 4 of its 15 jobs at once
NOW = "2026-11-30T17:30:00Z"


def _hjob(name, status="queued", conclusion=None, runner="", started=None, created="2026-11-30T16:30:15Z", steps=None,
         jid=None):
    return {"id": jid or abs(hash(name)) % 10 ** 9, "name": name, "status": status, "conclusion": conclusion,
            "runner_name": runner, "created_at": created, "started_at": started or created, "steps": steps or []}


def _hrun(rid, branch, sha="s" * 40, event="push", status="queued", conclusion=None, title="x",
         created="2026-11-30T16:29:00Z"):
    return {"id": rid, "head_branch": branch, "head_sha": sha, "event": event, "status": status,
            "conclusion": conclusion, "display_title": title, "created_at": created}


class FakeGitHub:
    """GitHub's answers for the sweep and the job step: runs going, every run's jobs, runs by commit, branch heads."""

    def __init__(self, runs, jobs, heads=None, extra=None, compare=None):
        self.runs, self.jobs, self.heads, self.extra = runs, jobs, heads or {}, extra or {}
        self.compare = compare or ["fresing_render/x.py"]
        self.calls = []

    def __call__(self, path):
        self.calls.append(path)
        if "/runs?status=" in path:
            st = path.split("status=")[1].split("&")[0]
            return {"workflow_runs": [r for r in self.runs if r["status"] == st]}
        if "runs?head_sha=" in path:
            sha = path.split("head_sha=")[1].split("&")[0]
            return {"workflow_runs": [r for r in self.runs + list(self.extra.values()) if r["head_sha"] == sha]}
        if path.endswith("/jobs?per_page=100"):
            return {"jobs": self.jobs[int(path.split("/runs/")[1].split("/")[0])]}
        if "/actions/jobs/" in path:
            jid = int(path.rsplit("/", 1)[1])
            return dict(next(j for js in self.jobs.values() for j in js if j["id"] == jid))
        if "/compare/" in path:
            return {"files": [{"filename": f} for f in self.compare]}
        if "/branches/" in path:
            b = path.split("/branches/")[1]
            return {"commit": {"sha": self.heads.get(b, "s" * 40)}}
        if "/actions/runs/" in path:
            rid = int(path.rsplit("/", 1)[1])
            return next(r for r in self.runs + list(self.extra.values()) if r["id"] == rid)
        raise AssertionError(path)


def _busy(n, rid_jobs):
    """n running jobs (with a runner)."""
    return [_hjob(f"Linux - real app busy{i}", "in_progress", runner=f"GitHub Actions {i}", jid=10 ** 6 + i)
            for i in range(n)] + rid_jobs


def _held_run(rid, branch, n_running=2, held_names=None, sha="s" * 40):
    """A narrow run: two jobs running, the rest of PLAN held back."""
    H = _helper()
    names = [n for n, _k, _g in H.plan_jobs(PLAN)]
    held_names = names[n_running:] if held_names is None else held_names
    jobs = [_hjob("Precheck (version, counts, groups; picks the mode)", "completed", "success", runner="r")]
    jobs += [_hjob(n, "in_progress", runner=f"r{i}", started="2026-11-30T16:31:00Z") for i, n in enumerate(names[:n_running])]
    jobs += [_hjob(n) for n in held_names]
    return _hrun(rid, branch, sha=sha), jobs


AVAIL = ["Linux - test suite " + str(i) for i in range(5, 8)] + ["Linux - test suite 8 + packaged self-test",
         "Linux - test suite 9", "Linux - test suite 10", "Linux - real app tour", "Linux - real app ui",
         "Linux - real app scenes"]       # held, less what the run starts next itself (pytest 3, 4; demo 1; pccheck)


def _now():
    from datetime import datetime
    return datetime.fromisoformat(NOW.replace("Z", "+00:00"))


def test_plan_line_is_read_back_from_a_log_with_time_stamps():
    H = _helper()
    line = H.plan_line(dict(PLAN, windows=[{"name": "A"}], build=True), dict(PLAN["par"], windows=1))
    log = f"2026-11-30T16:29:59.1234567Z MODE: full\n2026-11-30T16:29:59.2Z {line}\n2026-11-30T16:30:00Z done\n"
    assert H.read_plan(log) == PLAN                                  # only the three Linux kinds and their widths
    assert H.narrow(PLAN) and not H.narrow(dict(PLAN, par={"pytest": 10, "demo": 1, "realapp": 4}))
    assert not H.narrow(H.read_plan(H.plan_line(PLAN)))              # no widths given: every job at once
    assert H.read_plan("no plan here") is None and H.read_plan("x PLAN: {broken") is None
    names = [n for n, _k, _g in H.plan_jobs(PLAN)]
    assert "Linux - test suite 8 + packaged self-test" in names and "Linux - test suite demo 1" in names
    assert names[-1] == "Linux - real app scenes" and len(names) == 15


def test_sweep_starts_a_helper_for_the_held_jobs_when_slots_are_free():
    H = _helper()
    r, jobs = _held_run(1, "task/a")
    api = FakeGitHub([r, _hrun(9, "task/b", sha="b" * 40, status="in_progress")], {1: jobs, 9: _busy(10, [])})
    lines, start, cancel = H.sweep(api, None, _now(), log_of=lambda js: "PLAN: " + __import__("json").dumps(PLAN))
    assert not cancel and len(start) == 1
    s = start[0]
    assert s["run"] == "1" and s["branch"] == "task/a" and s["sha"] == "s" * 40
    assert s["groups"] == AVAIL                                       # 40 - 6 - 12 running = 22 free: all 9 it can take
    assert any("22 of 40 slots free" in ln for ln in lines) and any("helper run with 9" in ln for ln in lines)
    assert H.to_take(PLAN, set(AVAIL) | {"Linux - test suite 3"}, 4) == [
        "Linux - test suite 9", "Linux - test suite 10", "Linux - real app ui", "Linux - real app scenes"]


def test_sweep_gives_the_last_held_groups_when_slots_are_few_and_shares_oldest_first():
    import json
    H = _helper()
    r1, j1 = _held_run(1, "task/a")
    r2, j2 = _held_run(2, "task/b", sha="b" * 40)
    r2["created_at"] = "2026-11-30T16:40:00Z"
    api = FakeGitHub([r1, r2, _hrun(9, "task/c", sha="c" * 40, status="in_progress")],
                     {1: j1, 2: j2, 9: _busy(22, [])}, heads={"task/b": "b" * 40})
    lines, start, _c = H.sweep(api, None, _now(), log_of=lambda js: "PLAN: " + json.dumps(PLAN))
    # 40 - 6 - 26 running = 8 free: run 1 (oldest) gets the last 8 of what it does not start next, every matrix in turn
    assert [s["run"] for s in start] == ["1"] and start[0]["groups"] == AVAIL[1:]
    assert any("run 2" in ln and "only 0 slots free" in ln for ln in lines)


def test_sweep_starts_nothing_for_few_held_jobs_stale_runs_and_runs_with_a_helper():
    import json
    H = _helper()
    names = [n for n, _k, _g in H.plan_jobs(PLAN)]
    log = lambda js: "PLAN: " + json.dumps(PLAN)                     # noqa: E731
    r, j = _held_run(1, "task/a", held_names=names[2:4])            # 2 held: too few
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}), None, _now(), log_of=log)
    assert not start and any("fewer than 3" in ln for ln in lines)
    r, j = _held_run(1, "task/a")                                   # the branch moved on: stale
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}, heads={"task/a": "n" * 40}), None, _now(), log_of=log)
    assert not start and any("newer commit" in ln for ln in lines)
    helper = _hrun(5, "task/a", event="workflow_dispatch", status="completed", conclusion="success",
                  title="Helper for run 1")                         # one helper per commit, also a finished one
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}, extra={5: helper}), None, _now(), log_of=log)
    assert not start and any("helper already" in ln for ln in lines)
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}, heads={"task/a": "n" * 40}, compare=["TASKS.md", "tasks/x.md"]),
                               None, _now(), log_of=log)    # a report push: a helper would test THAT commit – none
    assert not start
    wide = lambda js: "PLAN: " + json.dumps(dict(PLAN, par={"pytest": 10, "demo": 1, "realapp": 4}))   # noqa: E731
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}), None, _now(), log_of=wide)
    assert not start and any("every job at once" in ln for ln in lines)       # queued for runners, not by its width
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}), None, _now(), log_of=lambda js: "")    # an older run: no plan
    assert not start and any("no plan" in ln for ln in lines)
    young = [dict(x, created_at=NOW) if x["status"] == "queued" else x for x in j]   # queued a moment: not held yet
    lines, start, _c = H.sweep(FakeGitHub([r], {1: young}), None, _now(), log_of=log)
    assert not start and any("no run has jobs held back" in ln for ln in lines)


def test_sweep_keeps_the_merge_path_first():
    """Point 3: no helper while main, the claim holder's catch-up or a run by hand waits for a job; the claim's bigger
    reserve leaves fewer slots to helpers; merge-path runs never get a helper themselves."""
    import json
    H = _helper()
    log = lambda js: "PLAN: " + json.dumps(PLAN)                     # noqa: E731
    claim = {"version": "0.2.302", "task": "0432", "branch": "task/claim", "when": "30 Nov 17:27"}
    r, j = _held_run(1, "task/a")
    for merge_run in (_hrun(7, "main", sha="m" * 40), _hrun(7, "task/claim", sha="c" * 40),
                      _hrun(7, "task/x", sha="x" * 40, event="workflow_dispatch", title="by hand")):
        api = FakeGitHub([r, merge_run], {1: j, 7: [_hjob("Linux - test suite 1", created=NOW)]})
        lines, start, _c = H.sweep(api, claim, _now(), log_of=log)
        assert not start and any("merge path" in ln and "waits" in ln for ln in lines), merge_run
        held_long = FakeGitHub([r, merge_run], {1: j, 7: [_hjob("Linux - test suite 1", "in_progress", runner="m"),
                                                          _hjob("Linux - test suite 2")]})     # held by its own width
        assert H.sweep(held_long, claim, _now(), log_of=log)[1], merge_run
        wide = lambda js: "PLAN: " + json.dumps(dict(PLAN, par={"pytest": 10, "demo": 1, "realapp": 4}))  # noqa: E731
        lines, start, _c = H.sweep(held_long, claim, _now(), log_of=wide)  # every job at once: 4 min for a runner
        assert not start and any("waits for a runner" in ln for ln in lines), merge_run
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}), claim, _now(), log_of=log)
    assert start and len(start[0]["groups"]) == 9 and any("reserve 16" in ln for ln in lines)
    lines, start, _c = H.sweep(FakeGitHub([r, _hrun(8, "x", status="in_progress")], {1: j, 8: _busy(16, [])}),
                               claim, _now(), log_of=log)
    assert start and len(start[0]["groups"]) == 40 - 16 - 18       # what the reserve leaves
    lines, start, _c = H.sweep(FakeGitHub([r], {1: j}), None, _now(), log_of=log, own_width=30)
    assert not start and any("starts 30 jobs itself" in ln for ln in lines)   # a precheck leaves room for its own jobs
    young = _hrun(8, "x", sha="x" * 40, status="queued")              # 17 jobs queued a moment ago: about to start
    lines, start, _c = H.sweep(FakeGitHub([r, young], {1: j, 8: [_hjob(f"Linux - real app y{i}", created=NOW, jid=i)
                                                                   for i in range(17)]}), claim, _now(), log_of=log)
    assert len(start[0]["groups"]) == 40 - 16 - 2 - 17
    held_main, jm = _held_run(1, "main")                            # main itself never gets a helper
    assert not H.sweep(FakeGitHub([held_main], {1: [x for x in jm if x["status"] != "queued"]}), None, _now(),
                       log_of=log)[1]
    # a run that started narrow as work in progress, before its task took the claim: it is helped, and first
    older, jo = _held_run(1, "task/a")
    narrow, jn = _held_run(2, "task/claim", sha="c" * 40)
    narrow["created_at"] = "2026-11-30T17:00:00Z"
    api = FakeGitHub([older, narrow, _hrun(8, "x", status="in_progress")], {1: jo, 2: jn, 8: _busy(4, [])},
                     heads={"task/claim": "c" * 40})
    lines, start, _c = H.sweep(api, claim, _now(), log_of=log)
    assert [s["run"] for s in start] == ["2", "1"]                  # 40 - 16 - 8 running = 16 free
    assert len(start[0]["groups"]) == 9 and len(start[1]["groups"]) == 7


def test_sweep_without_github_starts_nothing_and_cancels_a_helper_whose_run_was_cancelled():
    import json
    H = _helper()

    def down(path):
        raise RuntimeError("HTTP 502")
    lines, start, cancel = H.sweep(down, None, _now())
    assert not start and not cancel and "not reachable" in lines[0]
    helper = _hrun(5, "task/a", event="workflow_dispatch", status="in_progress", title="Helper for run 1")
    gone = _hrun(1, "task/a", status="completed", conclusion="cancelled")
    lines, start, cancel = H.sweep(FakeGitHub([helper], {5: []}, extra={1: gone}), None, _now(),
                                   log_of=lambda js: "PLAN: " + json.dumps(PLAN))
    assert cancel == ["5"] and not start
    going = dict(gone, status="in_progress", conclusion=None)          # its branch moved on: the helper is stale
    lines, start, cancel = H.sweep(FakeGitHub([helper, going], {5: [], 1: []}, heads={"task/a": "n" * 40}), None,
                                   _now(), log_of=lambda js: "")
    assert cancel == ["5"] and any("moved on" in ln for ln in lines)
    api = FakeGitHub([helper, going], {5: [], 1: []}, heads={"task/a": "n" * 40}, compare=["TASKS.md"])
    assert not H.sweep(api, None, _now(), log_of=lambda js: "")[2]    # a report push: the helper goes on

    def no_compare(path, base=FakeGitHub([helper, going], {5: [], 1: []}, heads={"task/a": "n" * 40})):
        if "/compare/" in path:
            raise RuntimeError("HTTP 502")
        return base(path)
    assert not H.sweep(no_compare, None, _now(), log_of=lambda js: "")[2]   # not sure: never stopped
    posted = []
    H.do_sweep(FakeGitHub([helper], {5: []}, extra={1: gone}), None, post=lambda p, b=None: posted.append((p, b)) or True,
               now=_now())
    assert posted == [(f"repos/{H.P.REPO}/actions/runs/5/cancel", None)]


def test_do_sweep_dispatches_the_helper_on_the_runs_branch_with_its_commit_and_groups():
    import json
    H = _helper()
    r, j = _held_run(1, "task/a")
    posted = []
    H.do_sweep(FakeGitHub([r], {1: j}), None, post=lambda p, b=None: posted.append((p, b)) or True, now=_now(),
               log_of=lambda js: "PLAN: " + json.dumps(PLAN))
    (path, body), = posted
    assert path.endswith("/actions/workflows/tests.yml/dispatches") and body["ref"] == "task/a"
    assert body["inputs"]["helper_for"] == "1" and body["inputs"]["sha"] == "s" * 40
    assert json.loads(body["inputs"]["groups"]) == AVAIL


def test_helper_plan_takes_its_groups_from_the_helped_runs_plan():
    import json
    H = _helper()
    r, j = _held_run(1, "task/a")
    r["status"] = "in_progress"
    want = ["Linux - test suite 9", "Linux - real app scenes", "Linux - test suite demo 1"]
    log = lambda js: "PLAN: " + json.dumps(PLAN)                     # noqa: E731
    api = FakeGitHub([r], {1: j})
    mode, why, plan = H.helper_plan("1", "s" * 40, json.dumps(want), "s" * 40, "5", api, log_of=log)
    assert mode == "helper" and "3 of its held groups" in why and "32 slots free now" in why
    assert [g["name"] for g in plan["pytest"]] == ["9"] and [g["name"] for g in plan["demo"]] == ["demo 1"]
    assert [g["name"] for g in plan["realapp"]] == ["scenes"] and plan["pytest"][0]["files"] == "tests/test_9.py"
    assert H.helper_plan("1", "s" * 40, json.dumps(want), "n" * 40, "5", api, log_of=log)[0] == "stale"  # moved on
    busy = FakeGitHub([r, _hrun(8, "x", status="in_progress")], {1: j, 8: _busy(31, [])})   # 40 - 6 - 33 = 1 free now
    m, why, _p = H.helper_plan("1", "s" * 40, json.dumps(want), "s" * 40, "5", busy, log_of=log)
    assert m == "stale" and "only 1 slots free now" in why
    busy = FakeGitHub([r, _hrun(8, "x", status="in_progress")], {1: j, 8: _busy(30, [])})   # 2 free: 2 of 3 is too few
    assert H.helper_plan("1", "s" * 40, json.dumps(want), "s" * 40, "5", busy, log_of=log)[0] == "stale"
    main_waits = FakeGitHub([r, _hrun(7, "main", sha="m" * 40)], {1: j, 7: [_hjob("Linux - test suite 1", created=NOW)]})
    m, why, _p = H.helper_plan("1", "s" * 40, json.dumps(want), "s" * 40, "5", main_waits, log_of=log, now=_now())
    assert m == "stale" and "merge path" in why
    other = _hrun(4, "task/a", event="workflow_dispatch", status="in_progress", title="Helper for run 1")
    api2 = FakeGitHub([r, other], {1: j})
    m, why, _p = H.helper_plan("1", "s" * 40, json.dumps(want), "s" * 40, "5", api2, log_of=log)
    assert m == "stale" and "run 4 helps this commit already" in why     # a second helper does nothing
    r2 = dict(r, status="completed", conclusion="success")
    assert H.helper_plan("1", "s" * 40, json.dumps(want), "s" * 40, "5", FakeGitHub([r2], {1: j}), log_of=log)[0] \
        == "stale"
    assert H.helper_plan("1", "s" * 40, json.dumps(["Linux - real app nope"]), "s" * 40, "5", api, log_of=log)[0] \
        == "stale"


TEST_STEP = "Test suite (pytest, this group's files)"


def test_a_job_takes_its_twins_result_or_runs_whoever_started_first():
    """Point 2: a group runs once – in whichever run started it first; the original run's job carries the result."""
    H = _helper()
    D = H.decide_job
    orig, helper = _hrun(1, "task/a", status="in_progress"), _hrun(5, "task/a", event="workflow_dispatch",
                                                                   status="in_progress", title="Helper for run 1")
    me = _hjob("Linux - test suite 9", "in_progress", runner="r", started="2026-11-30T17:00:00Z")
    early = dict(_hjob("Linux - test suite 9", "in_progress", runner="h", started="2026-11-30T16:50:00Z"))
    late = dict(_hjob("Linux - test suite 9", "in_progress", runner="h", started="2026-11-30T17:05:00Z"))
    green = _hjob("Linux - test suite 9", "completed", "success", runner="h",
                 steps=[{"name": TEST_STEP, "conclusion": "success"}])
    red = _hjob("Linux - test suite 9", "completed", "failure", runner="h",
               steps=[{"name": TEST_STEP, "conclusion": "failure"}])
    setup_broke = _hjob("Linux - test suite 9", "completed", "failure", runner="h",
                       steps=[{"name": "Install packages", "conclusion": "failure"}, {"name": TEST_STEP,
                                                                                      "conclusion": "skipped"}])
    handed_back = _hjob("Linux - test suite 9", "completed", "success", runner="h",
                       steps=[{"name": TEST_STEP, "conclusion": "skipped"}])
    # the original run's job
    assert D("x", me, None, False, None)[0] == "run"                              # no helper
    assert D("x", me, _hjob("Linux - test suite 9"), False, helper)[0] == "run"     # helper's job not started
    assert D("x", me, early, False, helper)[0] == "wait"                          # helper started it first
    assert D("x", me, late, False, helper)[0] == "run"                            # this job was first
    assert D("x", me, green, False, helper)[0] == "skip"
    assert D("x", me, red, False, helper)[0] == "fail"
    assert D("x", me, setup_broke, False, helper)[0] == "run"                     # its tests never ran
    assert D("x", me, handed_back, False, helper)[0] == "run"
    for concl, step in (("cancelled", "cancelled"), ("failure", "cancelled"), ("timed_out", "skipped")):
        broken = _hjob("Linux - test suite 9", "completed", concl, runner="h", steps=[{"name": TEST_STEP,
                                                                                         "conclusion": step}])
        assert D("x", me, broken, False, helper)[0] == "run", concl     # cancelled, lost runner, setup hung: no red
    hung = _hjob("Linux - test suite 9", "completed", "timed_out", runner="h",
                 steps=[{"name": TEST_STEP, "conclusion": "cancelled"}])
    assert D("x", me, hung, False, helper)[0] == "fail"                 # the tests themselves hung
    assert D("x", me, green, False, helper, attempt=2)[0] == "run"                # a re-run runs itself
    # the helper's job
    mine = dict(late)
    first = dict(early, _original=True)
    assert D("x", mine, dict(_hjob("Linux - test suite 9"), _original=True), True, orig)[0] == "run"   # still held
    assert D("x", mine, first, True, orig)[0] == "skip"                            # handed back
    assert D("x", dict(early), dict(late, _original=True), True, orig)[0] == "run"
    same = "2026-11-30T17:00:00Z"
    tie_o = dict(_hjob("Linux - test suite 9", "in_progress", runner="r", started=same), _original=True)
    tie_h = _hjob("Linux - test suite 9", "in_progress", runner="h", started=same)
    assert D("x", tie_h, tie_o, True, orig)[0] == "skip" and D("x", tie_o, tie_h, False, helper)[0] == "run"  # one runs
    gone = dict(orig, status="completed", conclusion="cancelled")
    assert D("x", mine, dict(_hjob("Linux - test suite 9"), _original=True), True, gone)[0] == "skip"


def test_job_step_waits_for_the_helper_and_falls_back_to_running():
    H = _helper()
    orig = _hrun(1, "task/a", status="in_progress")
    helper = _hrun(5, "task/a", event="workflow_dispatch", status="in_progress", title="Helper for run 1")
    me = _hjob("Linux - test suite 9", "in_progress", runner="r", started="2026-11-30T17:00:00Z", jid=1)
    states = [_hjob("Linux - test suite 9", "in_progress", runner="h", started="2026-11-30T16:50:00Z", jid=2),
              _hjob("Linux - test suite 9", "completed", "success", runner="h", started="2026-11-30T16:50:00Z", jid=2,
                   steps=[{"name": TEST_STEP, "conclusion": "success"}])]
    jobs = {1: [me], 5: [states[0]]}
    api = FakeGitHub([orig, helper], jobs)
    slept, said = [], []

    def sleep(s):
        slept.append(s)
        jobs[5] = [states[1]]
    assert H.job_step("Linux - test suite 9", "1", "s" * 40, "", 1, "r", api, sleep, said.append) == "skip"
    assert slept == [H.POLL] and "waiting" in said[0] and "passed in helper run 5" in said[-1]
    assert sum("/actions/jobs/" in c for c in api.calls) == 1             # one call per look while waiting

    from datetime import datetime, timezone
    cancelled = _hjob("Linux - test suite 9", "completed", "cancelled", runner="h", started="2026-11-30T16:50:00Z", jid=2,
                      steps=[{"name": TEST_STEP, "conclusion": "cancelled"}])
    for at, group_min, want in ((datetime(2026, 11, 30, 17, 5, tzinfo=timezone.utc), 0, "run"),   # 35 of 40 min left
                                (datetime(2026, 11, 30, 17, 25, tzinfo=timezone.utc), 7, "run"),    # 15 left, a 7-min group
                                (datetime(2026, 11, 30, 17, 25, tzinfo=timezone.utc), 0, "fail"),   # 15 left, unknown group
                                (datetime(2026, 11, 30, 17, 25, tzinfo=timezone.utc), 20, "fail")):  # 15 left, 20-min group
        jobs = {1: [me], 5: [states[0]]}

        def sleep2(s, jobs=jobs):
            jobs[5] = [cancelled]
        said = []
        assert H.job_step("Linux - test suite 9", "1", "s" * 40, "", 1, "r", FakeGitHub([orig, helper], jobs), sleep2,
                          said.append, timeout_min=40, now=lambda at=at: at, group_min=group_min) == want, (at, group_min)
    assert "re-run this job" in said[-1]

    errors = {"n": 0}

    def flaky(path, base=FakeGitHub([orig, helper], {1: [me], 5: [states[0]]})):
        if "/actions/jobs/" in path:
            errors["n"] += 1
            raise RuntimeError("HTTP 502")
        return base(path)
    said = []
    early = datetime(2026, 11, 30, 17, 1, tzinfo=timezone.utc)
    assert H.job_step("Linux - test suite 9", "1", "s" * 40, "", 1, "r", flaky, lambda s: None, said.append,
                      now=lambda: early) == "run"
    assert errors["n"] == H.ERRORS_FOR // H.POLL                          # it rode out errors for 10 min first

    def down(path):
        raise RuntimeError("HTTP 403 rate limit")
    said = []
    assert H.job_step("Linux - test suite 9", "1", "s" * 40, "", 1, "r", down, sleep, said.append) == "run"
    assert "runs its tests" in said[-1]
    # in the helper: the original run has not started the group yet
    jobs = {1: [_hjob("Linux - test suite 9")], 5: [states[0]]}
    assert H.job_step("Linux - test suite 9", "5", "s" * 40, "1", 1, "h", FakeGitHub([orig, helper], jobs),
                      sleep, said.append) == "run"


def test_job_step_main_writes_the_output_and_fails_on_a_red_twin(tmp_path, monkeypatch):
    H = _helper()
    out, summ = tmp_path / "out", tmp_path / "summary"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summ))
    for what, code, run in (("skip", 0, "false"), ("fail", H.FAILED, "false"), ("run", 0, "true")):
        out.write_text("")
        monkeypatch.setattr(H, "job_step", lambda *a, w=what, **k: (k["out"]("why"), w)[1])
        assert H.main(["--job", "Linux - test suite 9"]) == code
        assert out.read_text() == f"run={run}\n"


def test_helper_runs_prove_nothing_and_are_never_the_merge_path():
    P = _pre()
    run = {"id": 5, "status": "completed", "conclusion": "success"}
    jobs = [{"name": "Build the Windows installer zip", "conclusion": "success"},
            {"name": "Tests - verdict (helper run - its groups count in run 1)", "conclusion": "success"}]
    ok, why = P.run_is_proven(run, jobs)
    assert not ok and "helper run" in why
    assert not P.run_is_proven(run, jobs[1:])[0]                                  # no build either
    assert not P.on_merge_path("workflow_dispatch", "refs/heads/task/a", "helper", None)[0]
    assert P.on_merge_path("workflow_dispatch", "refs/heads/task/a", "full", None)[0]    # by hand: as before


def test_status_points_from_a_run_to_its_helper_and_records_no_taken_minutes():
    S = _status()
    run = {"id": 1, "head_sha": "s" * 40, "event": "push", "display_title": "x"}
    helper = {"id": 5, "event": "workflow_dispatch", "display_title": "Helper for run 1", "status": "completed",
              "conclusion": "success"}
    notes = S.helper_notes(run, lambda p: {"workflow_runs": [helper, dict(helper, display_title="Helper for run 2")]})
    assert len(notes) == 1 and "Helper run 5" in notes[0]
    assert "count in run 1" in S.helper_notes(helper)[0]
    taken = {"steps": [{"name": "Run here, or take the result of the twin run? (task 0466, tools/ci_helper.py)",
                        "conclusion": "success"}, {"name": TEST_STEP, "conclusion": "skipped"}]}
    ran = {"steps": [taken["steps"][0], {"name": TEST_STEP, "conclusion": "success"}]}
    assert S.taken_from_twin(taken) and not S.taken_from_twin(ran) and not S.taken_from_twin({"steps": []})
    # the run of a commit is never its helper: a helper alone on a commit (or beside the push run) is not read
    push = {"id": 1, "head_sha": "s" * 40, "head_branch": "task/c", "event": "push", "display_title": "x",
            "created_at": "2026-11-30T17:00:00Z"}
    hl = dict(helper, head_sha="s" * 40, head_branch="task/c", created_at="2026-11-30T17:10:00Z")
    import types
    old = S.gh
    try:
        for runs, want in (([push, hl], 1), ([hl], None)):
            S.gh = lambda p, raw=False, runs=runs: {"workflow_runs": runs}
            got = S.find_run(types.SimpleNamespace(run=None, sha="s" * 40, branch="task/c"))
            assert (got or {}).get("id") == want
    finally:
        S.gh = old
    # a helper that went green before its run is not "the claim holder's run went green" (task 0400's warning)
    from datetime import datetime, timezone
    claim = {"version": "0.2.302", "task": "0432", "branch": "task/c", "when": "30 Nov 17:27"}
    orig = {"id": 1, "head_branch": "task/c", "event": "push", "status": "in_progress", "conclusion": None,
            "created_at": "2026-11-30T17:00:00Z", "head_sha": "s"}
    h = dict(helper, head_branch="task/c", created_at="2026-11-30T17:10:00Z", updated_at="2026-11-30T17:20:00Z",
             head_sha="s")
    assert not S.claim_quiet(claim, datetime(2026, 11, 30, 18, 30, tzinfo=timezone.utc),
                             lambda p: {"workflow_runs": [orig, h]})


def _workflow_text():
    with open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8") as fh:
        return fh.read()


def _wf_job(text, job):
    """(the job's header lines, its steps as text blocks) – plain text, no YAML reader on the test machines."""
    import re
    lines = text.split("\n")
    a = lines.index(f"  {job}:")
    b = next(n for n in range(a + 1, len(lines)) if re.match(r"^  [a-z][\w-]*:$", lines[n]) or n == len(lines) - 1)
    block = lines[a:b]
    starts = [n for n, ln in enumerate(block) if ln.startswith("      - ")]
    steps = ["\n".join(block[x:y]) for x, y in zip(starts, starts[1:] + [len(block)])]
    return "\n".join(block[:starts[0]] if starts else block), steps


def _field(head, key):
    return next(ln.split(f"{key}: ", 1)[1] for ln in head.split("\n") if ln.startswith(f"    {key}: "))


def test_workflow_test_jobs_ask_their_twin_first_and_skip_everything_after_it():
    text = _workflow_text()
    H = _helper()
    for job in ("suite", "demo", "real-app"):
        head, steps = _wf_job(text, job)
        assert '"helper"]' in _field(head, "if")
        i = next(n for n, st in enumerate(steps) if "id: reuse" in st)
        assert f"JOB_NAME: {_field(head, 'name')}\n" in steps[i], job                 # the job's own name
        assert 'python3 tools/ci_helper.py --job "$JOB_NAME" && exit 0 || rc=$?' in steps[i]
        assert f'[ "$rc" = {H.FAILED} ] && exit 1' in steps[i]
        assert "Start the clock" in steps[0] and steps[1].startswith("      - uses: actions/checkout@v7") and i == 2
        for st in steps[i + 1:]:
            if "- name: Minutes" in st:
                continue
            ifs = [ln for ln in st.split("\n") if ln.startswith("        if: ")]
            assert len(ifs) == 1 and "steps.reuse.outputs.run != 'false'" in ifs[0], (job, st.split("\n")[0])
    # the names the helper rebuilds are the ones tests.yml gives
    name = lambda job: _field(_wf_job(text, job)[0], "name")                     # noqa: E731
    assert H.job_name("pytest", {"name": "8", "selftest": True}) == name("suite").replace(
        "${{ matrix.group.name }}", "8").replace("${{ matrix.group.selftest && ' + packaged self-test' || '' }}",
                                                 " + packaged self-test")
    assert H.job_name("realapp", {"name": "ui"}) == name("real-app").replace("${{ matrix.group.name }}", "ui")
    assert H.job_name("demo", {"name": "demo 1"}) == name("demo").replace("${{ matrix.group.name }}", "demo 1")
    assert "helper" not in _wf_job(text, "windows")[0] and "helper" not in _wf_job(text, "build")[0]


def test_workflow_helper_runs_have_their_own_name_and_group_and_every_end_sweeps():
    text = _workflow_text()
    on = text.split("\non:\n", 1)[1].split("\nconcurrency:", 1)[0]
    for key in ("helper_for", "sha", "groups"):
        assert f"      {key}:\n" in on and on.split(f"      {key}:\n", 1)[1].split("\n")[1] == "        required: false"
    assert "run-name: ${{ inputs.helper_for && format('Helper for run {0}', inputs.helper_for) || '' }}" in text
    assert _helper().TITLE == "Helper for run " == _status().HELPER_TITLE
    assert "  group: tests-${{ github.ref }}${{ inputs.helper_for && format('-helper-{0}', github.run_id) || '' }}" \
        in text
    head, steps = _wf_job(text, "precheck")
    pre = next(st for st in steps if "id: pre" in st)
    assert "HELPER_FOR: ${{ inputs.helper_for }}" in pre and "HELPER_SHA: ${{ inputs.sha }}" in pre
    assert "      actions: write" in head
    head, steps = _wf_job(text, "verdict")
    assert "      actions: write" in head and "(helper run - its groups count in run {0})" in head
    assert "python3 tools/ci_helper.py --sweep" in steps[-1] and "continue-on-error: true" in steps[-1]
    assert "helper)" in steps[0]
