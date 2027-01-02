"""The helpers of the automatic tests on GitHub (tools/ci_*.py) and the self-test's skip switch."""

import os
import re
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
    assert ci_pytest_summary.main([str(xml)]) == 1          # an unlisted skip fails the job
    text = summary.read_text(encoding="utf-8")
    assert "1 passed, 1 failed, 1 skipped, 3 in all" in text
    assert "tests.test_core::test_bad" in text and "assert 1 == 2" in text
    assert "::error title=Failing test tests.test_core::test_bad::" in capsys.readouterr().out
    assert "Unexpected skip" in text and "tests.test_core::test_skip" in text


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
    n = R.MIN_CHECKS["ui2"]                 # (task 0585a: the "checks" of ui_test_app2.py's META)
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
    assert P.check_counts("HEAD") == []           # task 0585a: no line gone since the last commit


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


def _layout():
    import ci_layout
    return ci_layout


def test_pack_is_balanced_deterministic_and_respects_the_cap():
    """Task 0583a: longest first into the lightest bin; as few bins as keep each under the cap; the same on every run."""
    L = _layout()
    items = [("a", 9.0), ("b", 7.0), ("c", 5.0), ("d", 4.0), ("e", 3.0), ("f", 1.0)]
    bins = L.pack(items, 10.0)
    assert sorted(n for b in bins for n, _ in b) == sorted(n for n, _ in items)        # each item once
    assert all(sum(m for _, m in b) <= 10.0 for b in bins)
    assert len(bins) == 3                                                               # 29 min: 3 bins of <= 10
    assert bins == L.pack(list(reversed(items)), 10.0)                                  # the order given does not count
    assert L.pack([("big", 30.0), ("x", 1.0)], 10.0) in ([[("big", 30.0)], [("x", 1.0)]],)   # too big: a bin alone
    assert L.pack([], 10.0) == []


def test_full_plan_covers_everything_once_and_fits_the_target():
    """Task 0583a: every test file, real-app test, PC-check Full / Heavy line and tour stop in exactly one piece; the
    pieces near the target; the self-test in one pytest piece; the Windows parts u, i, j, p…, b…."""
    L = _layout()
    p = L.plan()
    assert L.cover_problems(p) == []
    s = L.summary(p)
    assert L.TARGET_MIN == 8 and max(j["minutes"] for j in p["jobs"]) <= p["target"] + 0.05, s["longest"]    # task 1022
    assert s["wall"] <= max(10, p["target"] + 1) and s["jobs"] >= 80 and not _pre().layout_too_big(s["jobs"])        # the rule (task 0792)
    assert sum(g["selftest"] for g in p["pytest"]) == 1
    assert {w["part"] for w in p["windows"]} == {"u", "repair", "j", "p", "b"}
    for g in p["pytest"]:                       # plain: an XDIST_PLAIN file, a timer, or an item too long for 4 cores
        assert g["xdist"] or g["minutes"] > (p["target"] - L.PYTEST_START) / L.XDIST_SLOWDOWN \
            or any(L.plain_reason(f) for f in g["files"].split()), g
        if g["xdist"]:
            assert not any(L.plain_reason(f) for f in g["files"].split()), g
    for g in p["pytest"] + p["demo"] + p["realapp"] + p["windows"]:
        assert g["timeout"] >= L.TIMEOUT_MIN
    assert p == L.plan()                                                                # deterministic
    names = [j["name"] for j in p["jobs"]]
    assert len(names) == len(set(names))                                                # job names are unique


def test_a_file_that_measures_time_runs_plain(tmp_path):
    """Task 0583a (run of b0ee9ee): time boxes failed under xdist (four workers on four cores) – a file whose text names
    a timer and compares what it read with a limit runs plain by itself (task 1022: not one that only waits by the clock,
    and not one on the yardstick - 212 files ran alone, half of them for a wait); XDIST_PLAIN keeps its own reasons."""
    L = _layout()
    (tmp_path / "tests").mkdir()
    head, box = "import time\nimport steady\ndef test_x():\n    t0 = ", "\n    go()\n    assert "
    texts = {"t_timer": f"{head}time.perf_counter(){box}time.perf_counter() - t0 < 2\n",
             "t_mono": f"{head}time.monotonic(){box}2.0 > time.monotonic() - t0\n",
             "t_wait": "import time\ndef test_x():\n    t0 = time.time()\n    while time.time() - t0 < 60 and not done():\n"
                       "        time.sleep(0.1)\n    assert done()\n",
             "t_yard": f"{head}steady.start(){box}steady.since(t0) < 2\n", "t_plain": "assert 1 + 1 == 2"}
    for name, text in texts.items():
        (tmp_path / "tests" / f"test_{name}.py").write_text(text, encoding="utf-8")
    got = {n for n in texts if L.plain_reason(f"tests/test_{n}.py", str(tmp_path))}
    assert got == {"t_timer", "t_mono"}
    assert L.plain_reason(next(iter(L.XDIST_PLAIN))) == next(iter(L.XDIST_PLAIN.values()))
    # the three files of that run: each in a plain piece
    p = L.plan()
    for f in ("tests/test_clash_pool.py", "tests/test_assets_light.py", "tests/test_liquid_speed.py"):
        assert [g["xdist"] for g in p["pytest"] if f in g["files"].split()] == [False], f


def test_cover_check_finds_a_lost_or_doubled_piece():
    """Task 0583a: the precheck fails when the plan leaves a test file, a real-app test, a PC-check line or a tour stop
    out, or names one twice."""
    import copy
    import json as _json
    L = _layout()
    p = L.plan()
    lost = copy.deepcopy(p)
    k = next(i for i, g in enumerate(lost["pytest"]) if not g["shards"])     # a piece of whole files (not a cut file)
    files = lost["pytest"][k]["files"].split()
    lost["pytest"][k]["files"] = " ".join(files[1:])
    assert any(files[0] in x and "in 0 pytest jobs" in x for x in L.cover_problems(lost))
    twice = copy.deepcopy(p)
    twice["pytest"][k + 1 if k + 1 < len(p["pytest"]) else k - 1]["files"] += " " + files[0]
    assert any("in 2 pytest jobs" in x for x in L.cover_problems(twice))
    real = copy.deepcopy(p)
    g = next(g for g in real["realapp"] if g["tests"])
    gone = g["tests"].split(",")[0]
    g["tests"] = ",".join(g["tests"].split(",")[1:])
    assert any(f"real-app test {gone} is in 0 jobs" in x for x in L.cover_problems(real))
    pcc = copy.deepcopy(p)
    g = next(g for g in pcc["realapp"] if '"full"' in g["pcc"])
    pieces = _json.loads(g["pcc"])
    first = next(x for x in pieces if x["pcc"] == "full")
    first["ids"] = first["ids"][1:]
    g["pcc"] = _json.dumps(pieces)
    assert any("PC-check Full lines are not in exactly one piece" in x for x in L.cover_problems(pcc))
    tour = copy.deepcopy(p)
    g = next(g for g in tour["realapp"] if '"tour"' in g["pcc"])
    pieces = _json.loads(g["pcc"])
    t = next(x for x in pieces if x["pcc"] == "tour")
    t["ids"] = t["ids"][:-1]
    g["pcc"] = _json.dumps(pieces)
    assert any("tour stops are not in exactly one piece" in x for x in L.cover_problems(tour))
    for part in ("i", "j"):
        win = copy.deepcopy(p)
        win["windows"] = [w for w in win["windows"] if w["name"] != part]
        assert any(f"Windows part {part}" in x for x in L.cover_problems(win))
    win = copy.deepcopy(p)
    next(w for w in win["windows"] if w["name"] == "i")["part"] = "i"
    assert any("Windows part i" in x for x in L.cover_problems(win))
    winp = copy.deepcopy(p)
    w = next(w for w in winp["windows"] if w["part"] == "p")
    w["own"] = ",".join(w["own"].split(",")[1:])
    assert any("Full line (Windows)" in x for x in L.cover_problems(winp))


def test_precheck_fails_when_the_plan_does_not_cover_a_test(monkeypatch):
    L = _layout()
    P = _pre()
    real = L.plan

    def broken(*a, **k):
        p = real(*a, **k)
        p["realapp"] = p["realapp"][1:]
        return p
    monkeypatch.setattr(L, "plan", broken)
    problems = P.check_groups()
    assert problems and all(x.startswith("the plan (tools/ci_layout.py)") for x in problems)
    monkeypatch.setattr(L, "XDIST_PLAIN", {"tests/test_nothing_here.py": "a reason"})
    monkeypatch.setattr(L, "plan", real)
    assert any("XDIST_PLAIN" in x for x in P.check_groups())


def test_pc_check_and_tour_pieces_carry_what_their_lines_need():
    """Task 0583a: a piece runs its own lines plus the lines they need first (``requires=``) – never fewer; a tour
    piece builds only the sets of its stops, and a set's stops stay together (a big set may come in chunks)."""
    import json as _json
    L = _layout()
    p = L.plan()
    req = L.requires()
    pcs = [x for g in p["realapp"] for x in _json.loads(g["pcc"] or "[]")]
    recorded = L.load()
    times = L.usual(recorded["pcc_linux"], recorded["_history"]["pcc_linux"])
    L.fill_missing(times, L.lines("H"), "Heavy", [])
    for x in pcs:
        if x["pcc"] == "heavy":  # 1012: half the watchdog, including prerequisites and launcher
            seconds = sum(times[i] for i in x["ids"] + x["with"])
            assert seconds + 60 * L.PCC_START <= 300, x
        have = set(x["ids"]) | set(x["with"])
        for i in x["ids"]:
            assert set(req.get(i, [])) <= have | ({"tour.build"} if x["pcc"] == "tour" else set()), (i, x["pcc"])
    stops = dict(L.tour_stops(os.path.join(ROOT, "fresing_render", "blender", "tour.py")))
    tours = [x for x in pcs if x["pcc"] == "tour"]
    assert tours and all(x["with"] == ["tour.build"] for x in tours)
    for x in tours:
        assert set(x["sets"]) == {stops[i] for i in x["ids"]}
    for g in p["realapp"]:
        n = sum(len(x["ids"]) + len(x["with"]) for x in _json.loads(g["pcc"] or "[]"))
        import ci_real_app
        n += sum(ci_real_app.MIN_CHECKS[k] for k in g["tests"].split(",") if k)
        assert g["checks"] == n
    for w in p["windows"]:
        if w["part"] in ("p", "b"):
            only = w["only"].split(",")
            assert set(w["own"].split(",")) <= set(only) and w["lines"] == len(only)


def test_subsecond_samples_do_not_trigger_a_slowdown(monkeypatch):
    import ci_slow
    key = "heavy.explode"
    monkeypatch.setattr(ci_slow, "read", lambda: {key: dict(enumerate([0.1] * 5))})
    assert ci_slow.compare({key: 0.8}) == ([], [])
    assert tuple(map(len, ci_slow.compare({key: 1.0}))) == (1, 1)


def test_five_green_measurements_per_key(tmp_path, monkeypatch):
    import ci_slow
    path = tmp_path / "times.json"
    path.write_text("{}")
    monkeypatch.setattr(ci_slow, "HISTORY", path)
    key = "heavy.motorway"
    for run, seconds in [(9, 1), (10, 4), (13, 90), (11, 2)]:
        ci_slow.record(run, {key: seconds})
    ci_slow.record(11, {key: 2})
    assert ci_slow.compare({key: 500}) == ([], [])
    ci_slow.record(12, {key: 3})
    ci_slow.record(14, {key: 12})
    assert set(ci_slow.read()[key]) == {"10", "11", "12", "13", "14"}
    for seconds, expected in [(5.99, (0, 0)), (6, (1, 0)), (12, (1, 0)), (12.01, (1, 1))]:
        assert tuple(map(len, ci_slow.compare({key: seconds}))) == expected


def test_only_green_full_runs_supply_comparable_seconds(tmp_path, monkeypatch):
    from tools import ci_slow
    import ci_status

    for module, name in [(ci_status, "TIMES"), (ci_status, "LAYOUT_TIMES"), (ci_slow, "HISTORY")]:
        path = tmp_path / name
        path.write_text("{}")
        monkeypatch.setattr(module, name, path)
    jobs = [dict(id=i, name=n, conclusion="success") for i, n in enumerate(
        ["Precheck", "Linux - test suite 2", "Linux - real app r1", "Windows - install"])]
    logs = ["MODE: lane", 'TOUR_SET_CPU {"tour_set.free_way": 6.7}',
            'PCC_LINE_SECS linux {"heavy.demo": 2, "tour.build": 10}', 'PCC_LINE_SECS windows {"heavy.demo": 14}']
    monkeypatch.setattr(ci_status, "_jobs", lambda *_: jobs)
    monkeypatch.setattr(ci_status, "_log", logs.__getitem__)
    run = dict(id=14, conclusion="failure", head_branch="test", head_sha="abcdef0", created_at="2026-12-30")
    assert ci_status.record(run) == 1
    run["conclusion"] = "success"
    assert ci_status.record(run) == 1
    assert ci_slow.read() == {}
    logs[0] = "MODE: full"
    assert ci_status.record(run) == 0
    assert ci_slow.read() == {"tour_set.free_way": {"14": 6.7}, "heavy.demo": {"14": 2}}


def test_tour_history_survives_pytest_capture(tmp_path, monkeypatch, capsys):
    import ci_slow
    import ci_status
    monkeypatch.setattr(ci_slow, "read", lambda: {"tour_set.a": dict(enumerate([2] * 5))})
    report = tmp_path / "result.xml"
    report.write_text("""<testsuite tests="1"><testcase classname="test_x"><properties>
        <property name="tour_estimates" value="Planned new_set at 4 s"/>
        <property name="tour_set_cpu" value='{"tour_set.a": 3}'/></properties></testcase></testsuite>""")
    summary = tmp_path / "summary"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert ci_pytest_summary.main([str(report)]) == 0
    assert "tour_set.a" in summary.read_text() and "Planned new_set at 4 s" in summary.read_text()
    log = capsys.readouterr().out
    samples = {}
    ci_status.layout_times_of([dict(id=1, name="Linux - test suite 2", conclusion="success")], lambda _: log, samples)
    assert samples == {"tour_set.a": 3}


def test_heavy_timing_notes_preserve_the_unfinished_lines(monkeypatch, tmp_path, capsys):
    import ci_slow
    from test_ci_rest_1022 import PIECE, ROWS, a_real_piece

    monkeypatch.setattr(ci_slow, "read", lambda: {"a.one": dict(enumerate([60] * 5))})
    plays = {"a.one": (500.0, "RESULT 3/3\n", ROWS.format(secs="30.0"))}
    code, log, left = a_real_piece(monkeypatch, tmp_path, capsys, plays, pcc=[dict(PIECE, pcc="heavy")])
    assert code == 0 and left == [{"pcc": "heavy", "ids": ["a.three", "a.four"]}], log
    assert "a.one took" in (tmp_path / "out" / "summary.md").read_text()


def test_real_app_pieces_run_their_lines_only(monkeypatch, tmp_path):
    """Task 0583a: ci_real_app.py --pcc runs each piece like its whole test, with FRESING_PCCHECK_ONLY = its lines and
    the lines they need, FRESING_TOUR_SETS = its sets, and wants exactly that many lines back."""
    import ci_real_app as R
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "github.md"))
    calls = []

    monkeypatch.delenv("FR_LEFT_TO", raising=False)                      # no job's clock (task 1022)

    def fake_run(cmd, env, log, secs):
        calls.append((cmd, dict(env)))
        n = len(env["FRESING_PCCHECK_ONLY"].split(","))
        hist = os.path.join(env["FRESING_PCCHECK_DIR"])
        os.makedirs(hist, exist_ok=True)
        rows = "".join(f"[ OK ] {i} 1.0 s\n" for i in env["FRESING_PCCHECK_ONLY"].split(","))
        with open(os.path.join(hist, "last_run.txt"), "w", encoding="utf-8") as fh:
            fh.write("Fresing Render PC check 0.2.0\n" + rows)
        return 0, 1.0, f"RESULT {n}/{n}\n"
    monkeypatch.setattr(R, "install", lambda *a, **k: None)
    monkeypatch.setattr(R, "run", fake_run)
    pcc = [{"pcc": "full", "ids": ["a.one", "a.two"], "with": ["import.crane"]},
           {"pcc": "heavy", "ids": ["heavy.motorway"], "with": []},
           {"pcc": "tour", "ids": ["tour.x"], "with": ["tour.build"], "sets": ["crane"]}]
    import json as _json
    code = R.main(["--blender", "/bin/true", "--wheels", str(tmp_path), "--out", str(tmp_path / "out"),
                   "--only", "", "--pcc", _json.dumps(pcc)])
    assert code == 0
    assert [c[1]["FRESING_PCCHECK_ONLY"] for c in calls] == [
        "a.one,a.two,import.crane", "heavy.motorway", "tour.x,tour.build"]
    assert "FRESING_TOUR_SETS" not in calls[0][1] and calls[2][1]["FRESING_TOUR_SETS"] == "crane"
    assert [cmd[-1] for cmd, _ in calls] == ["full", "heavy", "tour"]
    for cmd, _ in calls:
        scripts = [os.path.basename(cmd[i + 1]) for i, flag in enumerate(cmd) if flag == "--python"]
        assert scripts == ["launcher.py"]
    import ci_slow
    for middle, expected in [(0.5, 0), (0.3, 1)]:
        monkeypatch.setattr(ci_slow, "read", lambda: {"heavy.motorway": dict(enumerate([middle] * 5))})
        code = R.main(["--blender", "/bin/true", "--wheels", str(tmp_path), "--out", str(tmp_path / "out"),
                       "--only", "", "--pcc", _json.dumps([pcc[1]])])
        assert code == expected
        assert "heavy.motorway took" in (tmp_path / "out" / "summary.md").read_text()
    ok, _d, _f = R.judge("pccheck", 0, "RESULT 2/2", 15, minimum=3)
    assert not ok                                                        # a piece wants all of its lines back
    assert "pccheck2" not in R.TESTS and "tour2" not in R.TESTS and not hasattr(R, "GROUPS")


def test_demo_files_have_a_job_of_their_own():
    """Task 0145: the files that open the made demo project run in the demo job (which makes it first), never in a
    plain piece (which would have no made demo and make it again); the demo job has no packaged self-test."""
    L = _layout()
    p = L.plan()
    files = [f for g in p["demo"] for f in g["files"].split()]
    assert "tests/test_demo_project.py" in files and "tests/test_demo_project_park.py" in files
    assert "tests/test_demo_vessel.py" not in files                        # the maker's own tests need no made demo
    assert all(g["name"].startswith("demo ") and not g["selftest"] for g in p["demo"])
    plain = {f for g in p["pytest"] for f in g["files"].split()}
    assert not plain & set(files)


def test_a_long_file_is_cut_into_pieces_by_test(monkeypatch):
    """Task 0583a: a file longer than the target becomes pieces 1…k (its slow tests alone first); ci_shard.py gives
    each test to exactly one piece."""
    L = _layout()
    import ci_shard
    items, alone = L._pytest_items(["tests/test_x.py", "tests/test_y.py"],
                                   {"tests/test_x.py": 30 * 60, "tests/test_y.py": 60},
                                   {"tests/test_x.py::test_slow": 10 * 60}, 12.0)
    names = [n for n, _ in items]
    assert "tests/test_y.py" in names
    pieces = [n for n in names if n.startswith("tests/test_x.py@")]
    assert len(pieces) == 3 and alone["tests/test_x.py"] == ["tests/test_x.py::test_slow"]
    ids = ["tests/test_x.py::test_slow"] + [f"tests/test_x.py::t{i}" for i in range(7)]
    got = ci_shard.piece_of(ids, 3, alone["tests/test_x.py"])
    assert got["tests/test_x.py::test_slow"] == 1 and set(got.values()) == {1, 2, 3}
    assert sorted(got) == sorted(ids)


def test_a_long_files_rest_gets_as_many_pieces_as_it_needs():
    """Task 0583d: after its slow tests went alone, a file's rest was one piece however long it was – four of Thor's
    loop windows (2–2.5 min each) made a piece of 9.3 min at target 5. The rest now gets ceil(rest / target) pieces."""
    L = _layout()
    big = {f"tests/test_x.py::w[{i}]": (200 if i < 6 else 130) for i in range(10)}
    items, alone = L._pytest_items(["tests/test_x.py"], {"tests/test_x.py": 60}, big, 5.0)
    assert len(alone["tests/test_x.py"]) == 6
    pieces = [(n, m) for n, m in items if n.startswith("tests/test_x.py@")]
    assert len(pieces) == 6 + 2                                          # 4 x 130 s = 8.7 min: two pieces
    assert max(m for _, m in pieces) <= 5.0


def test_docs_only_changes():
    P = _pre()
    diff_ver = ('diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -9 +9 @@\n-__version__ = "0.2.28"\n'
                '+__version__ = "0.2.29"\n')
    diff_code = diff_ver + '@@ -20 +20 @@\n-x = 1\n+x = 2\n'
    assert P.only_version_line(diff_ver) and not P.only_version_line(diff_code)
    docs = ["docs/guide/090-motion/010-couplings.md", "CHANGELOG.md", "TASKS.md", "tasks/0036-ci-speed.md", "CLAUDE.md"]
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
        if "/jobs?" in path:
            return {"jobs": jobs}
        return {"artifacts": arts}
    run, _ = P.find_proven_run("t1", "99", api)
    assert run["id"] == 3                                                  # the newest of the two with tree t1
    assert P.find_proven_run("t1", "3", api)[0]["id"] == 1                 # never its own run
    assert P.find_proven_run("t9", "99", api)[0] is None
    run, why = P.find_proven_run("t1", "99", lambda p: api(p, arts=arts[:1]))
    assert run is None and "installer files are gone" in why
    assert P.find_proven_run("t1", "99", lambda p: api(p, jobs=NEW_JOBS[:2]))[0] is None


def test_jobs_of_a_run_are_read_page_by_page():
    """Task 0583d: a full run has more than 100 jobs and GitHub gives 100 a page – the verdict and the build came on
    the second page, so a green run with them there must still prove its tree (reuse, the release's check)."""
    P = _pre()
    import release_tools
    many = [{"name": f"Linux - test suite {i}", "conclusion": "success", "status": "completed"} for i in range(1, 121)]
    jobs = many + [j for j in NEW_JOBS]
    asked = []

    def api(path):
        if "/jobs?" not in path:
            return _run(5, "tree5")
        asked.append(path)
        page = int(re.search(r"[?&]page=(\d+)", path).group(1))
        per = int(re.search(r"per_page=(\d+)", path).group(1))
        return {"jobs": jobs[(page - 1) * per: page * per], "total_count": len(jobs)}
    got = P.run_jobs(api, 5)
    assert len(got) == len(jobs) and len(asked) == 3            # 50 a page: 125 jobs
    assert release_tools.verify_run("5", "tree5", api)[0]
    asked.clear()
    assert len(P.run_jobs(api, 5, latest=True)) == len(jobs) and all("filter=latest" in a for a in asked)
    assert not P.run_is_proven(_run(5, "tree5"), jobs[:100])[0]          # the first page alone has no verdict


def test_release_verifies_the_reused_run(monkeypatch):
    import release_tools
    run = _run(5, "tree5")

    def api(path):
        return {"jobs": NEW_JOBS} if "/jobs?" in path else run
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
    # task 0583a: the piece's planned minutes (the precheck's PLAN_MINUTES) come first – job names change per run
    assert "SLOW: planned 4.0 min" in ci_status.slow_note("Linux - real app ui", 6.5, rec, {"Linux - real app ui": 4.0})
    assert ci_status.slow_note("Linux - real app ui", 5.5, rec, {"Linux - real app ui": 4.0}) == ""


def test_ci_status_merge_commit_is_never_a_task_list_only_commit():
    import ci_status
    only = [{"filename": "TASKS.md"}, {"filename": "tasks/0060-x.md"}]
    assert ci_status.commit_only_task_list({"parents": [{}], "files": only})
    # a merge commit: its diff against the first parent is only the task list, but GitHub ran the tests
    assert not ci_status.commit_only_task_list({"parents": [{}, {}], "files": only})
    assert not ci_status.commit_only_task_list({"parents": [{}], "files": only + [{"filename": "docs/a.md"}]})
    assert not ci_status.commit_only_task_list({"parents": [{}], "files": []})


def test_pc_check_lines_split_over_the_runners():
    """Task 0063 / 0583a: Windows runs every Full line but WINDOWS_SKIPS, and keeps the lines that depend on Windows
    itself (the Linux and tour halves are gone: the planner cuts them into pieces)."""
    import ci_pccheck_lines as pl
    full = pl.full_ids()
    assert len(full) >= 46 and len(set(full)) == len(full)
    with pytest.raises(SystemExit):
        pl.ids_for("linux1")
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


def _real(plan):
    """The real-app tests of a plan: whole tests, and pccheck / pccheckheavy / tour for their pieces (task 0583a)."""
    import json as _json
    out = set()
    for g in plan["realapp"]:
        out |= {t for t in g["tests"].split(",") if t}
        out |= {{"full": "pccheck", "heavy": "pccheckheavy", "tour": "tour"}[x["pcc"]]
                for x in _json.loads(g["pcc"] or "[]")}
    return out


def test_lane_plan_web3d_picks_the_web_tests_not_milling():
    G = _groups()
    plan = G.lane_plan(["fresing_render/blender/web3d.py"])
    assert not plan["full"], plan["why"]
    files = _plan_files(plan)
    assert "tests/test_web3d.py" in files and "tests/test_machining.py" not in files and "tests/test_air.py" not in files
    real = _real(plan)
    assert real <= {"customer"} and not plan["windows"] and not plan["build"]   # no milling, no installer
    # (task 0516: the "for the customer" real-app test exports the 3D page, so it names web3d)
    assert len(plan["pytest"]) < len(_layout().plan()["pytest"])
    plan = G.lane_plan(["fresing_render/blender/ops_web3d.py"])                # ops_x: the tests of x too
    assert "tests/test_web3d.py" in _plan_files(plan)


def test_lane_plan_machining_picks_the_milling_real_app_test():
    plan = _groups().lane_plan(["fresing_render/blender/machining.py"])
    assert not plan["full"] and "tests/test_machining.py" in _plan_files(plan)
    real = _real(plan)                                                   # task 0400: only the picked tests, packed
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


def test_lane_plan_windows_code_builds_and_runs_parts_u_i_j_p():
    """Task 0583a: Windows code in a lane run builds and runs the Windows parts u, i, j and p (not Heavy)."""
    G = _groups()
    plan = G.lane_plan(["fresing_render/core/updates.py"])
    assert not plan["full"] and plan["build"]
    assert set(G.LANE_WINDOWS) == {"u", "i", "j", "p"}
    assert {p["part"] for p in plan["windows"]} == {"u", "repair", "j", "p"}
    plan = G.lane_plan(["fresing_render/selftest.py"])
    assert any(g["selftest"] for g in plan["pytest"])                          # the packaged self-test too


def test_lane_plan_documents_and_test_files():
    G = _groups()
    plan = G.lane_plan(["docs/guide/010-layout.md", "TASKS.md", "tasks/0171-ci-shorter-runs.md"])
    assert not plan["full"] and "tests/test_user_guide.py" in _plan_files(plan)
    plan = G.lane_plan(["tests/test_web3d.py"])
    assert _plan_files(plan) == {"tests/test_web3d.py"}
    plan = G.lane_plan(["tests/test_demo_project_park.py"])                    # a demo file: in a demo group
    assert not plan["pytest"] and _plan_files(plan, "demo") == {"tests/test_demo_project_park.py"}
    assert G.lane_plan(["TASKS.md"])["full"]                                    # nothing to run: not a lane run


def test_lane_plan_every_group_is_valid():
    """The lane plan's real-app pieces name real tests, never the PC check or the tour; its pytest pieces hold each
    picked file once and keep near the planner's target (task 0583a)."""
    import ci_real_app
    G = _groups()
    plan = G.lane_plan(["fresing_render/core/clash.py"])
    for g in plan["realapp"]:
        tests = set(g["tests"].split(","))
        assert g["tests"] and tests <= set(ci_real_app.TESTS) and not g["pcc"]
        assert not tests & G.LANE_SKIP_REALAPP
    import json as _json
    cut = {f for g in plan["pytest"] if g["shards"] for f in _json.loads(g["shards"])}   # a long file is cut by test
    files = [f for k in ("pytest", "demo") for g in plan[k] for f in g["files"].split() if f not in cut]
    assert len(files) == len(set(files)) and set(files) | cut <= set(G.test_files())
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
    assert '[ValidateSet("all", "a", "b", "u", "i", "repair", "j", "p")] [string]$Part = "all"' in ps
    # The two new jobs judge their own results on separate runners (task 1040e).
    assert '$uninstallAfterRepair = $Part -eq "repair"' in ps
    assert 'if ($uninstallAfterRepair) { $Part = "i" }' in ps
    assert '-File $PSCommandPath -Uninstall -WorkDir $WorkDir -OutDir $OutDir' in ps
    assert '$testApp = $Part -in @("all", "a", "j")' in ps
    assert '$Part -in @("b", "j", "p")) { @("install") }' in ps
    assert '$Part -in @("all", "a", "i")) { Check-StoppedRepair; Check-KeepsFiles }' in ps
    assert '"i" { @() } "j" { @() }' in ps
    verdict = ps.split('if ($Part -eq "j") {')[1].split('$renders =')[0]
    assert 'ci_check_selftest.py' in verdict and '--strict' in verdict and '$LASTEXITCODE -ne 0' in verdict
    for part in ("u", "p", "b"):
        assert f"matrix.part.part == '{part}'" in text


def test_only_known_reasons_can_skip(tmp_path):
    xml = tmp_path / "result.xml"
    reason = "Blender's meshopt bridge not found"
    node = "test_filters_match_blenders_meshopt"

    def verdict(name, why):
        skip = f'<skipped message="{why}"/>' if why else ""
        xml.write_text(f'<testsuite tests="1"><testcase classname="tests.test_web3d_keys" name="{name}">'
                       f'{skip}</testcase></testsuite>')
        return ci_pytest_summary.summarize(xml)

    assert verdict(node, reason)[2] == 0
    for known in (reason, "no browser (GitHub's Linux runners)", "the Windows window"):
        assert verdict("test_other", known)[2] == 0
        assert verdict("test_other", known + " unexpectedly")[2] == 1
    assert verdict("test_other", "could not import 'bpy'")[2] == 1
    assert verdict(node, reason + " unexpectedly")[2] == 1
    assert "Listed skip ran" in verdict(node, None)[0]

    # 1017s piece 58 contained all four files. Its old allowance was one.
    xml.write_text("""<testsuite tests="4">
        <testcase classname="tests.test_lifting_with_rest" name="test_hook_past_the_charts_radius_warns"/>
        <testcase classname="tests.test_web3d_xview_blender" name="test_the_page_plays_a_views_slider">
            <skipped message="no browser (GitHub's Linux runners): the page's sum is checked above in Python"/>
        </testcase>
        <testcase classname="tests.test_print_files" name="test_random_prints_with_independent_reader">
            <skipped message="could not import 'trimesh': No module named 'trimesh'"/>
        </testcase>
        <testcase classname="tests.test_web3d_keys" name="test_filters_match_blenders_meshopt">
            <skipped message="Blender's meshopt bridge not found"/>
        </testcase></testsuite>""")
    assert ci_pytest_summary.main([str(xml)]) == 0
    assert "Listed skip ran – tests.test_lifting_with_rest" in ci_pytest_summary.summarize(xml)[0]
    xml.write_text(xml.read_text().replace(reason, "unlisted reason"))
    assert ci_pytest_summary.main([str(xml)]) == 1


def test_optional_imports_and_platform_skips(tmp_path):
    xml = tmp_path / "piece.xml"

    def check(message, title="piece 58"):
        xml.write_text(f'<testsuite tests="1"><testcase classname="tests.test_place_0863f_independent" '
                       f'name="test_a_photo_that_is_not_whole_is_not_taken[the first quarter]">'
                       f'<skipped message="{message}"/></testcase></testsuite>')
        return ci_pytest_summary.summarize(xml, title)[2]

    for package in ("OpenImageIO", "lxml", "networkx"):
        assert check(f"could not import '{package}': No module named '{package}'") == 0
    assert check("could not import 'OpenImageIO': No module named 'numpy'") == 1
    for reason in ("node is not installed", "no node", "needs SIGSTOP", "rights that hold for this user"):
        assert check(reason) == 0
        assert check(reason + " unexpectedly") == 1
    # The other photo case always runs. Only report a change for the listed parameter.
    xml.write_text("""<testsuite tests="2">
        <testcase classname="tests.test_place_0863f_independent"
                  name="test_a_photo_that_is_not_whole_is_not_taken[no picture in it]"/>
        <testcase classname="tests.test_place_0863f_independent"
                  name="test_a_photo_that_is_not_whole_is_not_taken[the first quarter]"/>
        </testsuite>""")
    summary = ci_pytest_summary.summarize(xml)[0]
    assert "[the first quarter]" in summary and "[no picture in it]" not in summary

    ocp = "could not import 'OCP': No module named 'OCP'"
    assert check(ocp, "documentation checks") == 0
    assert check(ocp) == 1
    for package in ("bpy", "numpy", "manifold3d", "pypdfium2", "unknown"):
        assert check(f"could not import '{package}': No module named '{package}'") == 1


def test_thirty_new_files_do_not_break_the_suite(tmp_path, monkeypatch):
    import ci_groups
    import ci_rest
    import xml.etree.ElementTree as ET

    L = _layout()
    times = ci_groups.load_times()
    files = ci_groups.test_files()
    for i in range(30):
        name = f"tests/test_new_{i}.py"
        files.append(name)
        times["pytest_files"][name] = 1 + i * i
    monkeypatch.setattr(ci_groups, "test_files", lambda root: files)
    plan = L.plan(times=times)
    assert not L.cover_problems(plan)
    assert max(j["minutes"] for j in plan["jobs"] if j["name"].startswith("Linux - test suite")) <= 14
    xml = tmp_path / "result.xml"
    seen = set()
    for group in plan["pytest"] + plan["demo"]:
        suite = ET.Element("testsuite")
        for key, reason in ci_pytest_summary.EXPECTED_SKIPS.items():
            module, name = key.split("::")
            if module.replace(".", "/") + ".py" in group["files"].split():
                seen.add(key)
                case = ET.SubElement(suite, "testcase", classname=module, name=name)
                ET.SubElement(case, "skipped", message=reason)
        suite.set("tests", str(len(suite)))
        ET.ElementTree(suite).write(xml)
        assert ci_pytest_summary.summarize(xml)[2] == 0
    assert seen == ci_pytest_summary.EXPECTED_SKIPS.keys()
    # The suite hands over early enough to run the packaged test after pytest (1022).
    packaged, = [g for g in plan["pytest"] if g["selftest"]]
    workflow = open(os.path.join(ROOT, ".github/workflows/tests.yml"), encoding="utf-8").read()
    assert "matrix.group.selftest && '4'" in workflow and "--max-skipped" not in workflow
    env = dict(JOB_T0="0", FR_JOB_MIN=packaged["timeout"], FR_LEFT_TO="left", FR_AFTER_MIN="4")
    assert ci_rest.Clock(env).stop == (packaged["timeout"] - ci_rest.STOP_BEFORE_MIN - 4) * 60


def test_new_lines_take_the_middle_of_their_own_group():
    times = {"heavy.a": 1, "heavy.b": 7, "heavy.c": 100, "other": 40}
    notes = []
    _layout().fill_missing(times, ["heavy.a", "heavy.b", "heavy.c", "heavy.new"], "Heavy", notes)
    assert times["heavy.new"] == 7 and "heavy.new" in notes[0]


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
    assert "needs: [precheck, suite, demo, real-app, rest-plan, suite-rest, real-app-rest, build, windows, windows-late, real-pack]" in text
    assert "realpack: ${{ steps.pre.outputs.realpack }}" in text
    assert "rp_ok && rest_ok && ok=true ;;" in text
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
    assert _real(plan) >= {"pccheck", "tour"}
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


def _no_version_land_repo(r):
    """Task 0584e (M6): a branch that raises no version (G green), main brings a core shared file (props.py), the land
    step merges main (C) – the version stays where it was."""
    r.commit("M1", dict(V11, **{"fresing_render/clash.py": "c = 1\n", "tests/test_clash.py":
                                "from fresing_render import clash\n", "tests/test_other.py": "x = 1\n"}))
    r.git("checkout", "-q", "-b", "task")
    r.commit("G", {"fresing_render/clash.py": "c = 2\n"})
    r.git("checkout", "-q", "main")
    r.commit("M2", {"fresing_render/blender/props.py": "p = 1\n"})
    r.git("checkout", "-q", "task")
    r.merge("C", "main")


@pytest.mark.parametrize("ref", ["refs/heads/task", "refs/heads/train/0.2.12"])
def test_the_claim_holders_merge_whose_catchup_must_be_full_runs_full_not_lane(repo, ref):
    """M6 (0584d's report): a no-version claim whose catch-up must be full got a LANE run, which main cannot reuse
    (0584d and 0720 then ran all ~142 pieces again on main). The claim holder's merge – a session's or a train's – runs
    full; anybody else's merge of main stays a lane run as before."""
    _no_version_land_repo(repo)
    P = _pre()
    runs = _Runs({repo.sha["G"]: "green"})
    branch = ref[len("refs/heads/"):]
    if branch != "task":
        repo.git("branch", "-q", branch, "task")
    mode, _, why, plan = P.decide_plan("push", ref, repo.sha["C"], repo.sha["G"], "1", runs, sleep=runs.sleep,
                                       message="Task: merge main", claim_branch=branch)
    assert mode == "full" and plan is None, (mode, why)
    assert "holding the version claim" in why and "props.py" in why, why
    # not the claim holder (or no claim): a lane run, as before
    for other in ("task/0999-other", ""):
        mode, _, why, plan = P.decide_plan("push", ref, repo.sha["C"], repo.sha["G"], "1", runs, sleep=runs.sleep,
                                           message="Task: merge main", claim_branch=other)
        assert mode == "lane" and plan, (other, mode, why)


def test_the_claim_holders_catchup_that_need_not_be_full_stays_a_catchup(repo):
    """M6 changes nothing for a catch-up that is not full: the claim holder still gets its short catch-up."""
    _catchup_repo(repo)
    runs = _Runs({repo.sha["G"]: "green"})
    mode, _, why, plan = _pre().decide_plan("push", "refs/heads/task", repo.sha["V"], repo.sha["G"], "1", runs,
                                            sleep=runs.sleep, message="Task: merge main", claim_branch="task")
    assert mode == "catchup" and plan, why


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


def _questions(*names):
    return "[\n" + ",\n".join(f' ["{n}", ["x"]]' for n in names) + "\n]\n"


def _list_repo(r, settled):
    """Task 0792: both sides add a guide question at the end of the list; the merge leaves ``settled``."""
    Q = "tests/data/guide_questions.json"
    r.commit("M0", {Q: _questions("a", "b"), "tests/test_guide_search.py": f"Q = '{Q}'\n",
                    "fresing_render/clash.py": "c = 1\n", "tests/test_clash.py": "from fresing_render import clash\n"})
    r.git("checkout", "-q", "-b", "task")
    r.commit("G", {Q: _questions("a", "b", "ours"), "fresing_render/clash.py": "c = 2\n"})
    r.git("checkout", "-q", "main")
    r.commit("M2", {Q: _questions("a", "b", "theirs"), "fresing_render/web3d.py": "w = 2\n",
                    "tests/test_web3d.py": "from fresing_render import web3d\n"})
    r.git("checkout", "-q", "task")
    with pytest.raises(Exception):
        r.merge("C", "main")                                                         # git alone stops there
    r.commit("C", {Q: settled})


def test_a_settled_list_stays_a_catch_up_and_brings_its_own_tests(repo):
    _list_repo(repo, _questions("a", "b", "theirs", "ours"))
    mode, _, why, plan = _plan(repo, _Runs({repo.sha["G"]: "green"}), "C", "G")
    assert mode == "catchup", why
    assert "tests/test_guide_search.py" in _plan_files(plan)


def test_a_settled_list_that_lost_a_row_is_no_catch_up(repo):
    _list_repo(repo, _questions("a", "b", "theirs"))
    runs = _Runs({repo.sha["G"]: "green"})
    assert _plan(repo, runs, "C", "G")[0] == "lane"                      # proves nothing: main would run every test
    plan, why, _ = _pre().catchup_decision("push", "refs/heads/task", repo.sha["C"], "Task", runs)
    assert plan is None and "'ours' is lost" in why, why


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


def test_the_claim_expiry_rule_is_written_down():
    """Task 0880a: the claim path stands in docs/dev/merge-train.md, CLAUDE.md sends the reader there."""
    claude = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    assert "docs/dev/merge-train.md" in claude and "never take it over" not in claude
    text = open(os.path.join(ROOT, "docs", "dev", "merge-train.md"), encoding="utf-8").read()
    assert "A claim runs out by itself" in text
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
    assert "catchup) [ \"$PRE$BUILD\" = \"successsuccess\" ] && lane_ok && rp_ok && rest_ok && ok=true ;;" in text
    assert "' (catch-up)'" in text and "tests/test_tour_versions.py" in jobs["build"]


def test_matrices_start_with_the_slowest_and_every_job_fits_its_timeout():
    """Task 0583a: each matrix starts with its longest piece; every piece's timeout is 20 min (+ the runner's swing)."""
    L = _layout()
    p = L.plan()
    for key in ("pytest", "realapp", "windows"):
        mins = [g["minutes"] for g in p[key]]
        assert mins == sorted(mins, reverse=True), key
        for g in p[key]:
            assert g["timeout"] >= L.TIMEOUT_MIN and g["minutes"] * L.SLOW_RUNNER <= g["timeout"], g


def test_catchup_plan_registry_files_from_main_get_their_own_checks_core_files_stay_full():
    """Feature tasks append to the function list, the test tour, the PC check and the CI counts: brought by main in a
    catch-up they get their own checks; props / reimport / the importer still make it full. In a lane run all stay full."""
    G = _groups()
    plan = G.catchup_plan(["fresing_render/blender/tour.py", "fresing_render/core/functions/__init__.py",
                           "fresing_render/pccheck/checks.py", "tools/ci_check_pccheck.py"], [])
    assert not plan["full"], plan["why"]
    files = _plan_files(plan)
    assert {"tests/test_tour.py", "tests/test_functions.py", "tests/test_pccheck.py", "tests/test_ci_tools.py"} <= files
    assert {"tour", "pccheck"} <= _real(plan)
    assert plan["build"]
    for core in ("fresing_render/blender/props.py", "fresing_render/blender/reimport.py",
                 "fresing_render/importer/step_reader.py", "fresing_render/blender/handlers.py", "installer/Install.bat"):
        assert G.catchup_plan(["fresing_render/blender/tour.py", core], [])["full"], core
    lane = G.lane_plan(["fresing_render/blender/tour.py"])     # task 0400: a lane run runs the tour's own pytest checks,
    assert not lane["full"] and "tests/test_tour.py" in _plan_files(lane) and not lane["realapp"]   # not the real app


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
        assert [g["minutes"] for g in plan["realapp"]] == sorted((g["minutes"] for g in plan["realapp"]), reverse=True)


def test_lane_and_full_runs_are_unchanged_by_the_catchup_rule():
    """Task 0386: a lane run still never runs the PC check or the tour; a full run still runs every real-app test."""
    G = _groups()
    plan = G.lane_plan(["fresing_render/core/words.py"])
    assert not plan["full"] and not (_real(plan) & {"pccheck", "tour", "pccheckheavy"}), plan["realapp"]
    assert not any("every merge runs" in w for w in plan["why"]), plan["why"]
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_real_app
    assert _real(_layout().plan()) == set(ci_real_app.TESTS)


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
    progress."""
    P = _pre()
    claim = {"version": "0.2.302", "task": "0432", "branch": "task/0432-x", "when": "30 Nov 18:00"}
    merge, why = P.on_merge_path("push", "refs/heads/task/0432-x", "full", claim)
    assert merge and "full run of task 0432" in why
    assert not P.on_merge_path("push", "refs/heads/task/0433-y", "full", claim)[0]
    assert not P.on_merge_path("push", "refs/heads/task/0432-x", "lane", claim)[0]
    assert not P.on_merge_path("push", "refs/heads/task/0432-x", "full", None)[0]      # [full run] before the claim


def test_merge_path_runs_every_job_work_in_progress_gets_all_its_jobs_when_they_fit():
    """Task 0583a: main and the claim holder's run are never capped; a work-in-progress run gets every job when they
    fit in the slots free beyond the reserve, else what is free, at least WIP_MIN."""
    P = _pre()
    claim = {"version": "0.2.290", "task": "0400", "branch": "task/0400-x", "when": "29 Nov 18:00"}
    assert P.on_merge_path("push", "refs/heads/main", "reuse", claim)[0]
    assert P.on_merge_path("push", "refs/heads/task/0400-x", "catchup", claim)[0]
    assert not P.on_merge_path("push", "refs/heads/task/0401-y", "catchup", claim)[0]   # no claim: work in progress
    assert not P.on_merge_path("push", "refs/heads/task/0400-x", "lane", claim)[0]      # building, even with the claim
    assert not P.on_merge_path("pull_request", "refs/pull/1/merge", "full", None)[0]
    assert P.SLOTS == 500
    assert P.share(True, claim, 10_000, 50) == 0                      # merge path: all, however busy
    assert P.share(False, None, 0, 50) == 0                           # an empty organization: all 50 at once
    assert P.share(False, claim, 395, 50) == 0                        # 500 - 55 - 395 = 50 free: all 50
    free = P.SLOTS - P.MERGE_RESERVE - 420
    assert P.share(False, claim, 420, 150) == max(P.WIP_MIN, free) == 60   # 25 free: WIP_MIN (task 0752: 60)
    assert P.share(False, claim, 420, 50) == 0                        # 50 jobs, fewer than WIP_MIN: all at once
    assert P.share(False, claim, 495, 150) == P.WIP_MIN               # nothing free: still WIP_MIN
    assert P.share(False, None, 320, 150) == 0 and P.share(False, None, 321, 150) == 149   # no claim: a smaller reserve
    assert P.share(False, None, 470, 150) == P.WIP_MIN == 60


def test_widths_with_the_organizations_500_slots():
    """Task 0583a (GitHub Enterprise, 500 jobs at once): a full run of the layout fits several times over. Task 0583d:
    ~125 jobs a run – three full runs side by side, a claim held, each still runs every job at once."""
    P = _pre()
    n = len(_layout().plan()["jobs"])
    assert P.layout_too_big(n) == ""                    # task 0792: a rule, no number to raise with every new test file
    busy = 0
    for k in range(3):                                                # three full runs side by side, a claim held
        got = P.share(False, {"task": "0001"}, busy, n)
        assert got == 0 or (k == 2 and n - got <= got), (k, got)      # the third: at most one more round
        busy += n


def test_when_a_layout_has_too_many_jobs():
    """Task 0792: too many = the third full run beside two others (a claim held) needs more than one extra round."""
    P = _pre()
    assert P.beside_two(148) == (148, 0)                 # all three run every job at once (task 0698's 148)
    assert P.beside_two(152) == (141, 11)                # task 0771: all but eleven – one short round more
    most = max(n for n in range(100, 400) if not P.layout_too_big(n))
    assert most == P.max_jobs() == 178 and P.beside_two(178) == (89, 89)
    assert all(P.layout_too_big(n) for n in range(179, 400))
    assert "179 jobs" in P.layout_too_big(179) and "record the times" in P.layout_too_big(179)
    assert 178 == 2 * (P.SLOTS - P.MERGE_RESERVE) // 5    # n = 2 x (slots - reserve - 2 n): from the two numbers alone


def test_pieces_grow_by_themselves_when_new_tests_make_a_run_too_wide():
    """Task 1022: five tasks had raised the pieces' length by hand after a run with too many jobs had turned finished work
    red (0848 … 0870d, 1004). A third more tests: still a run that fits, its pieces no longer than they must be."""
    L, P = _layout(), _pre()
    now = L.plan()
    times = _groups().load_times()
    more = {"pytest_files": {f: v * 1.33 for f, v in L.usual(times["pytest_files"], times["pytest_history"]).items()}}
    p = L.plan(times=more)
    assert now["target"] < p["target"] and L.cover_problems(p) == []
    assert not P.layout_too_big(L.summary(p)["jobs"]) and max(j["minutes"] for j in p["jobs"]) <= p["target"] + 0.05
    prev = L.plan(round(p["target"] - 0.2, 1), times=more)
    assert P.layout_too_big(L.summary(prev)["jobs"]) or max(j["minutes"] for j in prev["jobs"]) > prev["target"] + 0.05
    assert L.plan(pick={"pytest": ["tests/test_ci_rest_1022.py"], "real": [], "windows": ()})["target"] == L.TARGET_MIN


def test_fitting_grows_past_ten_and_stops_even_when_no_width_fits(monkeypatch):
    L, P = _layout(), _pre()

    def pack(target, *args, **kwargs):
        # A fifth more work than a full run of nine-minute pieces. One indivisible app test.
        count = L.math.ceil((P.max_jobs() - 3) * 9 * 1.2 / target)
        jobs = [{"minutes": target, "kind": "pytest", "name": "suite"}] * (count - 1)
        return dict(target=target, jobs=jobs + [dict(minutes=11.1, kind="real", name="app")])

    monkeypatch.setattr(L, "plan", pack)
    assert L.fitting()["target"] == 11.2
    assert 11.2 < L.fitting(too_big=lambda n: "always")["target"] < 14


def test_ten_tasks_building_each_get_a_full_runs_jobs():
    """Task 0583s, in 0583a's terms: with other full runs going, a work-in-progress full run still runs wide (task
    0583d: ~125 jobs a run – two others beside it; lane runs, a few jobs each, fit beside them)."""
    P = _pre()
    n = len(_layout().plan()["jobs"])
    for claim in (None, {"task": "0001"}):
        got = P.share(False, claim, 2 * n, n)
        assert got == 0 or n - got <= got, (claim, got)      # task 0792: at most one more round, claim or not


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


def test_busy_slots_counts_the_jobs_of_other_runs_that_hold_or_wait_for_a_runner():
    P = _pre()
    runs = {"in_progress": [{"id": 1}, {"id": 9}], "queued": [{"id": 4}, {"id": 1}]}
    jobs = {"1": ["in_progress", "queued", "completed"], "4": ["queued", "waiting"], "9": ["in_progress"] * 5}

    def api(path):
        if "/jobs?" in path:
            return {"jobs": [{"status": s} for s in jobs[path.split("/runs/")[1].split("/")[0]]]}
        return {"workflow_runs": runs[path.split("status=")[1].split("&")[0]]}
    assert P.busy_slots("9", api) == 3      # run 1: 2, run 4: 1 – not my own, run 1 once; task 0752: "waiting" = an
                                            # approval, no runner asked

    def down(path):
        raise OSError("no network")
    assert P.busy_slots("9", down) == 0


def test_workflow_caps_every_test_matrix_by_the_precheck():
    text = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    assert "par: ${{ steps.pre.outputs.par }}" in text
    for key in ("pytest", "demo", "realapp", "windows"):
        assert f"max-parallel: ${{{{ fromJSON(needs.precheck.outputs.par).{key} }}}}" in text, key
    assert '--only "$TESTS" --pcc "$PCC"' in text and "PCC: ${{ matrix.group.pcc }}" in text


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
    for path, test in (("fresing_render/core/functions/__init__.py", "tests/test_functions.py"),
                       ("fresing_render/core/functions/scene.py", "tests/test_functions_split.py"),   # task 0585d2
                       ("fresing_render/pccheck/checks.py", "tests/test_pccheck.py"),
                       ("fresing_render/blender/tour.py", "tests/test_tour.py"),
                       ("fresing_render/blender/tour_sets/crane.py", "tests/test_tour_split.py"),   # task 0585d3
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
    """Task 0583a: a lane run's real-app tests are pieces of the same planner – packed up to the target, never split."""
    L = _layout()
    p = L.plan(pick={"pytest": [], "real": ["milling", "linkage", "spool"], "windows": (), "selftest": False})
    assert _real(p) == {"milling", "linkage", "spool"}
    assert len(p["realapp"]) == 1 and not p["pytest"] and not p["windows"]
    assert all(g["minutes"] <= L.TARGET_MIN + 1 for g in p["realapp"])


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


# ---------------------------------------------------------------------------------------------- task 0583a: the layout

def test_windows_waits_for_the_build_after_preparing():
    """The Windows parts start with the precheck, prepare (Python, Blender's zip) and only then wait for the build and
    take its artifacts – every part tests the one zip the build made."""
    head, steps = _wf_job(_workflow_text(), "windows")
    assert _field(head, "needs") == "precheck"
    assert _field(head, "timeout-minutes").startswith("${{ matrix.part.timeout }}")
    names = [s.split("name: ", 1)[1].split("\n", 1)[0] if "name: " in s else s for s in steps]
    wait = next(n for n, s in enumerate(steps) if "tools/ci_wait_build.py" in s)
    blender = next(n for n, s in enumerate(steps) if "cache-blender" in s)
    first_download = next(n for n, s in enumerate(steps) if "actions/download-artifact" in s)
    assert blender < wait < first_download, names


def test_no_helper_runs_and_no_pip_cache_in_the_real_app_jobs():
    text = _workflow_text()
    assert "ci_helper" not in text and "helper_for" not in text
    assert not os.path.exists(os.path.join(ROOT, "tools", "ci_helper.py"))
    head, steps = _wf_job(text, "real-app")
    assert not any("cache: pip" in s for s in steps)
    assert _field(head, "timeout-minutes").startswith("${{ matrix.group.timeout }}")
    for job in ("suite", "demo"):
        assert _field(_wf_job(text, job)[0], "timeout-minutes").startswith("${{ matrix.group.timeout }}"), job


def test_verdict_lists_every_piece():
    head, steps = _wf_job(_workflow_text(), "verdict")
    assert any("ci_status.py --run" in s and "--pieces" in s for s in steps)


def test_wait_build_goes_by_the_build_job():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_wait_build as W
    seq = [[], [{"name": W.BUILD_JOB, "status": "in_progress"}],
           [{"name": W.BUILD_JOB, "status": "completed", "conclusion": "success"}]]
    t = [0.0]
    looks = iter(seq)
    said = []
    assert W.wait(lambda: next(looks), 600, sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0],
                  say=said.append) == 0
    assert len(said) == 3
    bad = [{"name": W.BUILD_JOB, "status": "completed", "conclusion": "failure"}]
    assert W.wait(lambda: bad, 600, sleep=lambda s: None, say=said.append) == 1
    t = [0.0]

    def broken():
        raise OSError("api down")
    assert W.wait(broken, 60, sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0], say=said.append,
                  queue_s=120) == 1
    assert "could not be read" in said[-1]


def test_pieces_lists_failed_first_and_says_how_to_run_one_again():
    S = _status()
    jobs = [{"id": 1, "name": "Precheck (mode, groups, versions)", "conclusion": "success"},
            {"id": 2, "name": "Linux - test suite 1", "conclusion": "success",
             "started_at": "2026-12-10T10:00:00Z", "completed_at": "2026-12-10T10:10:00Z"},
            {"id": 3, "name": "Linux - real app r2", "conclusion": "failure",
             "started_at": "2026-12-10T10:00:00Z", "completed_at": "2026-12-10T10:05:00Z"},
            {"id": 4, "name": "Tests - verdict", "conclusion": None}]
    api = lambda path: {"jobs": jobs}
    log = lambda jid: 'PLAN_MINUTES {"Linux - test suite 1": 9.5}\n'
    lines, bad = S.pieces({"id": 7}, api=api, log=log)
    assert bad and lines[0] == "2 pieces, 1 failed"
    assert "r2" in lines[3] and "❌" in lines[3] and "test suite 1" in lines[4] and "9.5" in lines[4]
    assert any("Re-run" in ln for ln in lines)
    jobs[2]["conclusion"] = "success"
    lines, bad = S.pieces({"id": 7}, api=api, log=log)
    assert not bad and not any("Re-run" in ln for ln in lines)


def test_layout_times_are_read_from_the_logs_and_kept_as_the_slowest_of_three():
    S = _status()
    jobs = [{"id": 1, "name": "Linux - real app r1", "conclusion": "success"},
            {"id": 2, "name": "Linux - test suite 3", "conclusion": "success"},
            {"id": 3, "name": "Windows - install p1: PC check Full, 30 lines", "conclusion": "success"},
            {"id": 4, "name": "Linux - real app r2", "conclusion": "failure"}]
    logs = {1: 'REALAPP_SECS {"ui1": 700.0}\nPCC_LINE_SECS linux {"import.crane": 12.5}',
            2: "  31.20s call     tests/test_a.py::test_x\n  5.00s setup    tests/test_a.py::test_x\n"
               "  25.00s teardown tests/test_a.py::test_y\n  3.0s call tests/test_b.py::test_z",
            3: 'PCC_LINE_SECS windows {"render.cpu": 40}',
            4: 'REALAPP_SECS {"milling": 1}'}
    got = S.layout_times_of(jobs, lambda j: logs[j])
    assert got["real_app"] == {"ui1": 700.0} and got["pcc_linux"] == {"import.crane": 12.5}
    assert got["pcc_windows"] == {"render.cpu": 40} and got["pytest_big"] == {"tests/test_a.py::test_x": 36.2}
    lt = {"real_app": {"ui1": 800.0, "tour1": 5.0}}
    for secs in (600.0, 650.0, 620.0):
        S.merge_layout_times(lt, {"real_app": {"ui1": secs}})
    assert lt["real_app"]["ui1"] == 650.0 and lt["real_app"]["tour1"] == 5.0     # 800 fell out; tour1 kept
    assert lt["_history"]["real_app"]["ui1"] == [600.0, 650.0, 620.0]


def test_wait_build_reads_every_page_and_waits_less_than_the_windows_jobs_live():
    """Independent review of 0583a: with ~125 jobs (0583d) the build can be on page 2; the wait's own message must come
    before the job's timeout, with room for the build's wait on a busy day."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import re
    import ci_wait_build as W
    pages = {1: [{"name": f"j{i}"} for i in range(100)], 2: [{"name": W.BUILD_JOB, "status": "queued"}]}
    asked = []

    def get(url):
        n = int(url.rsplit("page=", 1)[1])
        asked.append(n)
        return {"total_count": 101, "jobs": pages[n]}
    jobs = W.jobs_of("1", "o/r", "t", get=get)
    assert asked == [1, 2] and W.state(jobs) == ("queued", "")
    L = _layout()
    queue, wait = map(float, re.search(r"ci_wait_build\.py --queue-min (\d+) --timeout-min (\d+)", _workflow_text()).groups())
    assert (queue, wait) == (L.WIN_QUEUE_WAIT, L.WIN_BUILD_WAIT) and queue == W.QUEUE_MIN
    assert int(_field(_wf_job(_workflow_text(), "build")[0], "timeout-minutes").split()[0]) < wait     # its end is heard
    for w in L.plan()["windows"]:
        assert w["timeout"] >= queue + wait + w["work"] and w["work"] >= L.SLOW_RUNNER * (L.SETUP["win"] + w["minutes"]), w


def test_tour_stops_that_lean_on_each_other_never_share_a_piece(monkeypatch):
    """Run 48521767983: 'Lifting: plan and drawings' failed right after 'Lifting: clearance and zones' in one piece
    (task 0583b): the planner keeps TOUR_APART pairs in different pieces; pack() keeps any 'apart' pair apart. Task
    0583d: 0583b fixed that pair (a stop's Go puts its camera back), so TOUR_APART is empty; the rule is tried here
    with that pair put back."""
    import json as _json
    L = _layout()
    assert L.TOUR_APART == ()
    monkeypatch.setattr(L, "TOUR_APART", (("tour.lifting_zones", "tour.lifting_plan"),))
    for target in (16, 12, 9, 6):
        p = L.plan(target=target)
        for g in p["realapp"]:
            for x in _json.loads(g["pcc"] or "[]"):
                for a, b in L.TOUR_APART:
                    assert not (a in x["ids"] and b in x["ids"]), (target, g["name"])
        assert L.cover_problems(p) == []
    bins = L.pack([("a", 1.0), ("b", 1.0), ("c", 1.0)], 10, apart=(("a", "b"),))
    assert len(bins) == 2 and not any({"a", "b"} <= {n for n, _ in b} for b in bins)


def test_xdist_pieces_list_their_files_longest_first_and_fit_on_four_workers():
    """Run 48526081834: xdist's own order (by number of tests) put the three longest files of a piece on one worker and
    it ran 20 min (planned 11). tests.yml runs --no-loadscope-reorder and the planner lists files longest first."""
    import json as _json
    L = _layout()
    assert "python tools/test_reach.py each" in _workflow_text()     # it starts the files in the order given (task 1022)
    times = _groups().load_times()                                   # with what a new file states itself (SECS)
    secs = L.usual(times["pytest_files"], times["pytest_history"])
    big = L.usual(L.load()["pytest_big"], L.load()["_history"]["pytest_big"])
    for g in L.plan()["pytest"]:
        fs = [f for f in g["files"].split() if not g["shards"] or f not in _json.loads(g["shards"])]
        t = [max(secs.get(f, _groups().NEW_FILE_SECS), sum(v for n, v in big.items() if n.split("::")[0] == f))
             for f in fs]
        assert t == sorted(t, reverse=True), g["label"]
    assert L._xdist_span([5.0, 5.0, 5.0, 5.0]) == max(5.0 * L.XDIST_WORKERS / L.XDIST_SPEEDUP, 5.0 * L.XDIST_SLOWDOWN)
    assert L._xdist_span([4.0, 4.0, 4.0, 4.0, 4.0]) > L._xdist_span([4.0, 4.0, 4.0, 4.0])   # a fifth file waits


def test_long_files_run_two_at_a_time():
    """Task 1004 (29 Dec 2026: a train of 180 jobs, two over the limit): a file too long for a piece of four ran alone on
    four cores though it uses 1.35 of them; now two at a time. A file that measures time still runs by itself; one too
    long even for two at a time is cut until it fits there (task 1022: alone it kept four cores for one test)."""
    L = _layout()
    assert 'each -n "$WORKERS"' in _workflow_text()
    p = L.plan()
    duo = [g for g in p["pytest"] if g["workers"] == L.DUO_WORKERS]
    assert len(duo) >= 10
    for g in p["pytest"] + p["demo"]:
        assert g["workers"] in (1, 2, 4) and g["xdist"] == (g["workers"] > 1), g
    for g in duo:
        assert not g["selftest"] and not any(L.plain_reason(f) for f in g["files"].split()), g
        assert g["minutes"] <= p["target"], g
    assert L._xdist_span([4.0, 4.0], 2) == max(4.0 * 2 / L.DUO_SPEEDUP, 4.0 * L.DUO_SLOWDOWN)
    assert L._xdist_span([4.0, 4.0, 1.0], 2) > L._xdist_span([4.0, 4.0], 2)           # a third file waits
    longest = L.TARGET_MIN - L.SETUP["pytest"] - L.PYTEST_START          # a few files picked: never longer pieces
    # made-up times: which file goes where
    root_files = _groups().test_files()
    demo = set(_groups().demo_files(root_files))
    free = [f for f in root_files if f not in demo and not L.plain_reason(f)][:4]
    mins = [longest / L.XDIST_SLOWDOWN - 0.1, longest / L.XDIST_SLOWDOWN + 0.1, longest / L.DUO_SLOWDOWN - 0.1,
            longest / L.DUO_SLOWDOWN + 0.1]
    times = {"pytest_files": {f: m * 60 for f, m in zip(free, mins)}}
    got = L.plan(times=times, lt={}, pick={"pytest": free})["pytest"]
    assert [next(g["workers"] for g in got if f in g["files"].split()) for f in free[1:]] == [2, 2, 2]
    one = [L.plan(times=times, lt={}, pick={"pytest": [f]})["pytest"] for f in free]          # each by itself
    assert [{g["workers"] for g in p} for p in one] == [{4}, {2}, {2}, {2}]
    assert not any(g["shards"] for p in one[:3] for g in p) and one[3][0]["shards"]            # too long even for two: cut


def test_times_of_a_piece_count_how_many_files_ran_at_a_time():
    """Task 1004: a log names its WORKERS; one from before says XDIST only (four or one)."""
    S = _status()
    L = _layout()
    assert [S.workers_of(t) for t in ("  XDIST: true\n  WORKERS: 2\n", "  XDIST: true\n", "  XDIST: false\n",
                                      "  XDIST: false\n  WORKERS: 1\n", "  WORKERS: 4\n")] == [2, 4, 1, 1, 4]
    jobs = [{"id": 1, "name": "Linux - test suite 1", "conclusion": "success"}]
    text = "  XDIST: true\n  WORKERS: 2\n  95.00s call     tests/test_a.py::test_x"
    got = S.layout_times_of(jobs, lambda j: text)["pytest_big"]
    assert got == {"tests/test_a.py::test_x": round(95.0 * L.DUO_SPEEDUP / 2, 1)}
    assert L.one_core(95.0, 1) == 95.0


def test_the_planner_counts_the_middle_of_three_runs():
    """Task 1004: the slowest of three for every file at once added up to 22 % more than any run took."""
    L = _layout()
    assert L.usual({"a": 90.0, "b": 50.0, "c": 7.0}, {"a": [30.0, 90.0, 40.0], "b": [50.0, 20.0], "gone": [5.0], "c": []}) \
        == {"a": 40.0, "b": 50.0, "c": 7.0}
    f = next(f for f in _groups().test_files() if not L.plain_reason(f))
    slow = {"pytest_files": {f: 300.0}, "pytest_history": {f: [60.0, 300.0, 60.0]}}
    got = L.plan(times=slow, lt={}, pick={"pytest": [f]})["pytest"]
    assert len(got) == 1 and got[0]["workers"] == 4 and got[0]["minutes"] < 3


def test_the_precheck_says_how_many_jobs_are_left():
    """Task 1004: each branch reads the room before the limit; the train found out after an hour."""
    P = _pre()
    most = max(n for n in range(100, 400) if not P.layout_too_big(n))
    assert P.room_line(most - 15) == f"a full run has {most - 15} jobs, room for 15 more (at most {most})"
    assert "room for 0 more" in P.room_line(most)
    assert "too many" in P.room_line(most + 1) and "record the times" in P.room_line(most + 1)


def test_times_measured_under_xdist_are_recorded_as_one_core_times():
    S = _status()
    L = _layout()
    jobs = [{"id": 1, "name": "Linux - test suite 1", "conclusion": "success"},
            {"id": 2, "name": "Linux - test suite 2", "conclusion": "success"}]
    logs = {1: "  XDIST: true\n  95.00s call     tests/test_a.py::test_x", 2: "  XDIST: false\n  95.00s call     tests/test_b.py::test_y"}
    got = S.layout_times_of(jobs, lambda j: logs[j])["pytest_big"]
    assert got == {"tests/test_a.py::test_x": round(L.one_core(95.0), 1), "tests/test_b.py::test_y": 95.0}
    assert L.one_core(95.0) < 95.0


def test_record_forgets_a_test_made_shorter_and_drops_a_long_test_that_got_short(tmp_path):
    """Task 0583d: the slowest of the last 3 runs kept the tests 0583c had cut at their old length (test_node_sockets
    386 s for a test of 0.8 s); ``--fresh`` forgets a test's older times, and a single test whose file ran but which is
    no longer among the long ones (renamed, or now under BIG_SECS) leaves pytest_big."""
    S = _status()
    lt = {"pytest_big": {"tests/test_a.py::test_x": 400.0, "tests/test_a.py::test_gone": 300.0,
                         "tests/test_b.py::test_y": 50.0},
          "real_app": {"ui1": 760.0}, "pcc_linux": {"tour.make": 445.0},
          "_history": {"pytest_big": {"tests/test_a.py::test_x": [400.0, 30.0]}, "real_app": {"ui1": [760.0]},
                       "pcc_linux": {"tour.make": [445.0, 0.1]}}}
    times = {"pytest_files": {"tests/test_a.py": 700.0, "tests/test_b.py": 60.0},
             "pytest_history": {"tests/test_a.py": [700.0, 40.0], "tests/test_b.py": [60.0]}}
    gone = S.forget(lt, times, ["tests/test_a.py", "ui1"])
    assert "pytest_big:tests/test_a.py::test_x" in gone and "real_app:ui1" in gone and "pytest_files:tests/test_a.py" in gone
    assert "tests/test_a.py" not in times["pytest_files"] and times["pytest_files"]["tests/test_b.py"] == 60.0
    assert lt["pytest_big"] == {"tests/test_b.py::test_y": 50.0} and "ui1" not in lt["real_app"]
    S.merge_file_times(times, {"tests/test_a.py": 45.0})
    assert times["pytest_files"]["tests/test_a.py"] == 45.0                       # the new time alone
    lt2 = {"pytest_big": {"tests/test_a.py::test_x": 400.0, "tests/test_c.py::test_z": 90.0},
           "_history": {"pytest_big": {"tests/test_a.py::test_x": [400.0], "tests/test_c.py::test_z": [90.0]}}}
    S.merge_layout_times(lt2, {"pytest_big": {"tests/test_a.py::test_new": 25.0}}, ran_files={"tests/test_a.py": 1})
    assert lt2["pytest_big"] == {"tests/test_a.py::test_new": 25.0, "tests/test_c.py::test_z": 90.0}   # c did not run
    assert "tests/test_a.py::test_x" not in lt2["_history"]["pytest_big"]


def test_real_app_queue_small_frames_writes_the_scale_and_sizes_as_the_queue(tmp_path):
    """Task 0583d: the real-app tests' queued animations in small frames – the job key the queue reads, written into
    queue.json just before the runner starts; the size the tests expect is the queue's own rounding."""
    import json as _json
    import types
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ui_queue_small as Q
    started = []
    queue = types.SimpleNamespace(_spawn=lambda qdir, exe=None: started.append((qdir, exe)) or "proc")
    (tmp_path / "queue.json").write_text(_json.dumps({"jobs": [{"kind": "ANIMATION"}, {"kind": "STILL"}]}))
    Q.small_frames(queue)
    Q.small_frames(queue)                                                   # a second call keeps one wrapper
    assert queue._spawn(str(tmp_path)) == "proc" and started == [(str(tmp_path), None)]
    assert [j["scale"] for j in _json.loads((tmp_path / "queue.json").read_text())["jobs"]] == [Q.SCALE, Q.SCALE]
    assert Q.size(960, 540) == (240, 136) and Q.size(540, 540) == (136, 136) and Q.size(40, 40) == (16, 16)
    src = open(os.path.join(ROOT, "fresing_render", "blender", "queue.py"), encoding="utf-8").read()
    assert "max(16, round(size.width * k / 2) * 2)" in src and "max(16, round(size.height * k / 2) * 2)" in src
    for script in ("ui_test_app.py", "ui_test_callouts.py", "ui_test_surroundings.py", "ui_test_video.py"):
        assert "ui_queue_small.small_frames(" in open(os.path.join(ROOT, "tools", script), encoding="utf-8").read()


def test_the_start_and_surroundings_tests_are_two_tests_each_and_clean_up():
    """Task 0583d: "start" and "surroundings" are two real-app tests each (one script, a part chosen by an environment
    variable); both start tests begin as a new user and the update half takes away the Learning hub it made, so the
    two run in either order in one job (found on the web machine: the main half's Take the test tour opened the hub
    the update half had made)."""
    import ci_real_app as R
    for key, script in (("start", "ui_test_start.py"), ("startupdate", "ui_test_start_update.py"),
                        ("surroundings", "ui_test_surroundings.py"),
                        ("surroundingshall", "ui_test_surroundings_hall.py")):
        assert R.TESTS[key][1] == script and key in R.MIN_CHECKS
    tools = os.path.join(ROOT, "tools")
    start = open(os.path.join(tools, "ui_test_start.py"), encoding="utf-8").read()
    assert 'UITEST_START_PART' in start and "tour.hub_path(folder, w.version())" in start
    assert 'os.environ["UITEST_START_PART"] = "update"' in open(os.path.join(tools, "ui_test_start_update.py"),
                                                                encoding="utf-8").read()
    runner = open(os.path.join(tools, "ci_real_app.py"), encoding="utf-8").read()
    assert 'if key in ("start", "startupdate"):' in runner and '"fresing_start.json"' in runner


def test_the_locations_test_starts_with_the_first_starts_own_folders():
    """Task 0819: "liftingmake" makes its test folder the user's own; packed before "locations" in one job, that test
    found it instead of the ready-made folders and failed on every run (51620925012, twice)."""
    with open(os.path.join(ROOT, "tools", "ci_real_app.py"), encoding="utf-8") as fh:
        runner = fh.read()
    at = runner.index('if key == "locations":')
    assert '"fresing_locations.json"' in runner[at:runner.index("if key ==", at + 10)]


def test_learning_hub_pc_check_line_is_six_lines_over_every_stop(monkeypatch):
    """Task 0583d: the PC check's Learning hub line (7.4 min) is six lines; together they take every stop once and
    make every project once (task 0879b: dealt out in turn); Windows leaves all six out as it left the one."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_pccheck_lines
    L = _layout()
    ids = [f"tour.make_{k}" for k in range(1, 7)]
    assert all(i in L.lines("F") for i in ids) and "tour.make" not in L.lines("F")
    assert all(i in ci_pccheck_lines.WINDOWS_SKIPS for i in ids) and "tour.make" not in ci_pccheck_lines.WINDOWS_SKIPS
    from fresing_render.blender import tour
    from fresing_render.pccheck import checks  # noqa: F401  (first: it loads the lines in their order)
    from fresing_render.pccheck.lines import workspaces as W
    parts = [W._tour_make_part(k) for k in range(1, len(ids) + 1)]
    assert W.TOUR_MAKE_PARTS == len(ids)
    assert sorted(f"tour.{st.id}" for mine, _sets in parts for st in mine) == sorted(i for i, _ in L.tour_stops())
    assert sorted(s for _mine, sets in parts for s in sets) == sorted(tour.SETS)
    assert all({st.set for st in mine} <= set(sets) for mine, sets in parts)
    # task 1022: dealt out by the sets' seconds: no part much longer than the others, and a new set moves no other
    cost = [sum(W.TOUR_SECS.get(s, W.TOUR_NEW_SECS) for s in sets) for _mine, sets in parts]
    assert max(cost) <= 1.15 * sum(cost) / len(cost), cost
    monkeypatch.setitem(tour.SETS, "a_new_set", next(iter(tour.SETS.values())))
    now = [W._tour_make_part(k)[1] for k in range(1, len(ids) + 1)]
    assert sorted(len(set(b) - set(a)) for (_m, a), b in zip(parts, now)) == [0, 0, 0, 0, 0, 1]
    assert all(set(a) <= set(b) for (_m, a), b in zip(parts, now))


# ------------------------------------------------------- task 0654: every task number, never a second version claim

_HEAD_0654 = ("# Version claim – one merge at a time\n\nOne line below = the task that is merging now (CLAUDE.md section 2, "
              "\"One merge at a time\"). Empty = free.\nFormat: `0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>` "
              "(Amsterdam time; `python3 tools/ci_status.py --claim` writes it). A `tasks/`-only push starts no test run.\n")
_L_0585D3 = "0.2.452 · task 0585d3 · claude/fervent-curie-5yp3bh · claimed 11 Dec 00:14"
_STATES_11_DEC = {                                  # tasks/MERGING.md on main, 11 Dec 2026 (the double claim of 0.2.452)
    "7eb32f10": _HEAD_0654 + _L_0585D3 + "\n",
    "655e55d4": _HEAD_0654 + _L_0585D3 + "\n0.2.452 · task 0600 · claude/cad-render-animation-0600-mjvnpq · claimed "
                                         "11 Dec 00:14\n",
    "795d6b8b": _HEAD_0654 + _L_0585D3 + "\nno version · task 0652 · task/0652-site-in-development · claimed 11 Dec "
                "01:10\ntook over from task 0600 (0.2.452, claude/cad-render-animation-0600-mjvnpq): no push since 11 Dec "
                "00:16, no run going\n",
}


def test_every_task_number_is_read_whole():
    """Task 0654 point 1: one pattern (ci_status.TASK_NO) reads 0585, 0551a, 0480j, 0585d3 – in branch names, claim
    lines, take-over notes, commit messages; ci_usage and the precheck use it."""
    import re
    S = _status()
    import ci_usage as U
    import ci_precheck as P
    for no in ("0585", "0551a", "0480j", "0585d3", "0350a1"):
        assert re.fullmatch(S.TASK_NO, no), no
        assert S.task_of_branch(f"task/{no}-short-name") == no and S.task_of_branch(f"task/{no}") == no
        line = f"0.2.452 · task {no} · task/{no}-x · claimed 11 Dec 00:14"
        assert S.read_claim(_HEAD_0654 + line + "\n") == {"version": "0.2.452", "task": no, "branch": f"task/{no}-x",
                                                          "when": "11 Dec 00:14"}
        note = f"took over from task {no} (0.2.452, task/{no}-x): no push since 11 Dec 00:16, no run going"
        text = S.write_claim(_HEAD_0654, f"no version · task 0652 · task/0652-y · claimed 11 Dec 01:10", note)
        assert S.claim_note(text) == note
        history = [(None, text), (None, _HEAD_0654 + line + "\n")]
        assert S.lost_claim(f"task/{no}-x", no, history)[0] == "lost"
        assert U.task_of({"message": f"Task {no}: the report", "branch": "main"}) == no
        assert U.task_of({"message": "merge", "branch": f"task/{no}-x"}) == no
        assert U.task_of({"message": "merge", "branch": f"claude/cad-render-animation-{no}-mjvnpq"}) == no
        assert U.CLAIM_RE.search(f"Version claim: 0.2.452 for task {no} (took over …)").group(2) == no
        assert U.CLAIM_RE.search(f"Version claim: no version for task {no}").group(2) == no
        for free in (f"Version claim: free again (task {no}, 0.2.452)",
                     f"Version claim: taken out for task {no} (0.2.452), task 0600 holds it",
                     f"Version claim: taken back by task {no} (0.2.452) – not the only claim line"):
            assert U.FREE_RE.search(free).group(1) == no, free
        rows = f"| Task | T |\n|---|---|\n| {no} | a |\n| {no} | b |\n"
        assert any("twice" in p for p in P.check_tasks(rows)), no
    assert S.task_of_branch("task/0585d3-x") != "0585d"                          # 11 Dec: the old rule's answer
    assert S.task_of_branch("claude/fervent-curie-5yp3bh") == "" and U.task_of({"message": "x", "branch": "b"}) == "?"


def test_the_three_claim_files_of_11_dec():
    """Task 0654 point 8: 0585d3's line was read as 'free' (7eb32f10); then 0600's, then 0652's stood under it."""
    S = _status()
    c = S.read_claims(_STATES_11_DEC["7eb32f10"])
    assert [x["task"] for x in c] == ["0585d3"] and S.read_claim(_STATES_11_DEC["7eb32f10"])["version"] == "0.2.452"
    assert [x["task"] for x in S.read_claims(_STATES_11_DEC["655e55d4"])] == ["0585d3", "0600"]
    assert [x["task"] for x in S.read_claims(_STATES_11_DEC["795d6b8b"])] == ["0585d3", "0652"]
    assert S.claim_note(_STATES_11_DEC["795d6b8b"]).startswith("took over from task 0600 ")
    from datetime import datetime, timezone
    lines = S.describe_claims(S.read_claims(_STATES_11_DEC["795d6b8b"]), datetime(2026, 12, 11, 1, 0,
                              tzinfo=timezone.utc), branch_moved=lambda b: "?")
    assert lines[0].startswith("WARNING: 2 claim lines") and "only one may" in lines[0]
    for t in ("0585d3", "0652"):
        assert "Your claim line is not the only one" in S.not_only(S.read_claims(_STATES_11_DEC["795d6b8b"]), t, "")
    assert S.not_only(S.read_claims(_STATES_11_DEC["7eb32f10"]), "0585d3", "") == ""
    # 0585d3's --unclaim takes only its own line out; 0652's line and its note stay
    left = S.remove_claims(_STATES_11_DEC["795d6b8b"], [_L_0585D3])
    assert [x["task"] for x in S.read_claims(left)] == ["0652"] and S.claim_note(left).startswith("took over from")
    assert left.startswith(_HEAD_0654)


def test_a_claim_line_the_tool_cannot_read_still_counts_as_held():
    """Task 0654 point 2: a line that starts like a claim but does not fit CLAIM_LINE means 'held', never 'free'."""
    S = _status()
    for odd in ("0.2.452 · task 05-85/d3 · claude/x · claimed 11 Dec 00:14",
                "0.2.452 · task 0585d3 · claude/x · claimed at midnight",
                "no version · task 0585D3 · claude/x",
                "0.2.452  ·  Task 0585d3 · claude/x · claimed 11 Dec 00:14"):
        c = S.read_claim(_HEAD_0654 + odd + "\n")
        assert c and c["unreadable"] == odd.strip(), odd
        assert S.write_claim(_HEAD_0654 + odd + "\n", "") == _HEAD_0654         # a new claim replaces it whole
    assert S.read_claim(_HEAD_0654) is None                                     # the Format line is no claim


def _second_clone(tmp_path, branch):
    import subprocess
    work = tmp_path / ("work_" + branch.replace("/", "_"))
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(work)], check=True, capture_output=True)
    for k, v in (("user.email", "t@example.com"), ("user.name", "t")):
        subprocess.run(["git", "-C", str(work), "config", k, v], check=True)
    subprocess.run(["git", "-C", str(work), "checkout", "-q", "-b", branch], check=True)
    return work


def _main_merging(run):
    run("git", "fetch", "-q", "origin", "main:refs/remotes/origin/main")
    return run("git", "show", "origin/main:tasks/MERGING.md")


def _claim_setup(tmp_path, monkeypatch, branch):
    S = _status()
    run = _claim_repo(tmp_path, monkeypatch, branch=branch)
    monkeypatch.setattr(S, "_released", lambda: {"0.2.451"})
    monkeypatch.setattr(S, "_branch_moved", lambda b: "?")
    fake = _ClaimApi(pushed="2026-12-11T00:10:00Z")
    monkeypatch.setattr(S, "gh", fake)
    return S, run, fake


def test_two_claimers_from_the_same_main_never_leave_two_claim_lines(tmp_path, monkeypatch, capsys):
    """Task 0654 point 3: B read main before A pushed its claim; B's push is refused, B reads again and is refused."""
    from datetime import datetime, timezone
    S, run, _ = _claim_setup(tmp_path, monkeypatch, "task/0585d3-x")
    work_a = os.getcwd()
    work_b = _second_clone(tmp_path, "task/0600-y")
    now = datetime(2026, 12, 10, 23, 14, tzinfo=timezone.utc)
    real_push, done = S.push_claim, []

    def push_b(new, msg, extra=None):                       # A's whole --claim runs between B's read and B's push
        if not done:
            done.append(1)
            here = os.getcwd()
            os.chdir(work_a)
            assert S.claim(_claim_args(claim=True), now=now) == 0
            os.chdir(here)
        return real_push(new, msg, extra)
    monkeypatch.setattr(S, "push_claim", push_b)
    os.chdir(work_b)
    assert S.claim(_claim_args(claim=True), now=now) == 1
    out = capsys.readouterr().out
    assert "refused" in out and "Held by another task" in out and "task 0585d3" in out
    os.chdir(work_a)
    claims = S.read_claims(_main_merging(run))
    assert [c["task"] for c in claims] == ["0585d3"] and claims[0]["version"] == "0.2.452"
    assert S.claim(_claim_args(check=True), now=now) == 0 and "You hold" in capsys.readouterr().out


def test_a_claim_takes_itself_back_when_a_second_line_shows_up(tmp_path, monkeypatch, capsys):
    """Task 0654 point 3: after its push --claim reads main again; another claim line beside its own (an old tool's
    write) → its own line goes back out at once, exit 1, and it says who holds the claim."""
    from datetime import datetime, timezone
    S, run, _ = _claim_setup(tmp_path, monkeypatch, "task/0600-y")
    now = datetime(2026, 12, 10, 23, 14, tzinfo=timezone.utc)
    real_push = S.push_claim
    other = "0.2.452 · task 0585d3 · claude/fervent-curie-5yp3bh · claimed 11 Dec 00:14"

    def push_then_old_tool(new, msg, extra=None):
        ok, err = real_push(new, msg, extra)
        if ok and "taken back" not in msg:          # an old tool that kept lines it could not read writes its line
            run("git", "fetch", "-q", "origin", "main:refs/remotes/origin/main")
            text = run("git", "show", "origin/main:tasks/MERGING.md")
            lines = text.splitlines()
            real_push("\n".join(lines[:-1] + [other, lines[-1]]) + "\n", "old tool")
        return ok, err
    monkeypatch.setattr(S, "push_claim", push_then_old_tool)
    assert S.claim(_claim_args(claim=True), now=now) == 1
    out = capsys.readouterr().out
    assert "taken back out" in out and "task 0585d3" in out
    text = _main_merging(run)
    assert [c["task"] for c in S.read_claims(text)] == ["0585d3"]
    assert "Version claim: taken back by task 0600" in run("git", "log", "-1", "--format=%s", "origin/main")


def test_check_wait_and_unclaim_with_two_claim_lines(tmp_path, monkeypatch, capsys):
    """Task 0654 points 4–5: --check / --wait exit 3 when the task's line is not the only one (and --check also when it
    holds none); --unclaim takes out only its own line; --unclaim --force (the lead) a line nobody can read."""
    from datetime import datetime, timezone
    S, run, _ = _claim_setup(tmp_path, monkeypatch, "task/0585d3-x")
    now = datetime(2026, 12, 11, 0, 30, tzinfo=timezone.utc)
    S.push_claim(_STATES_11_DEC["795d6b8b"], "the state of 11 Dec 01:10")
    assert S.claim(_claim_args(check=True), now=now) == 3
    assert "not the only one" in capsys.readouterr().out
    assert S.check_lost("task/0585d3-x", "0585d3") == 3 and "do not fast-forward" in capsys.readouterr().out
    monkeypatch.setattr(S, "wait", lambda a: 0)
    monkeypatch.setattr(sys, "argv", ["ci_status.py", "--wait"])
    assert S.main() == 3                                                           # green, but two claims: 3
    assert S.claim(_claim_args(check=True, task="0652", claim_branch="task/0652-site-in-development"), now=now) == 3
    assert S.claim(_claim_args(check=True, task="0700", claim_branch="task/0700-z"), now=now) == 3
    assert "does not hold the version claim" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["ci_status.py", "--wait", "--task", "0700"])
    assert S.main() == 0                                                           # no line: the wait's own code
    # 0585d3 gives its line back: only that line goes, 0652's (and its note) stay
    assert S.claim(_claim_args(unclaim=True), now=now) == 0
    text = _main_merging(run)
    assert [c["task"] for c in S.read_claims(text)] == ["0652"] and S.claim_note(text)
    assert "taken out for task 0585d3" in run("git", "log", "-1", "--format=%s", "origin/main")
    assert S.claim(_claim_args(check=True, task="0652", claim_branch="task/0652-site-in-development"), now=now) == 0
    # an unreadable line: --claim refuses and names it; --unclaim of another task refuses; --force takes it out
    odd = "0.2.453 · task 06-54 · claude/odd · claimed soon"
    S.push_claim(_HEAD_0654 + odd + "\n", "an odd line")
    capsys.readouterr()
    assert S.claim(_claim_args(claim=True, task="0654", claim_branch="claude/magical"), now=now) == 1
    out = capsys.readouterr().out
    assert "Held by another task" in out and odd in out and "cannot be read" in out
    assert S.claim(_claim_args(unclaim=True, task="0654", claim_branch="claude/magical"), now=now) == 1
    assert S.claim(_claim_args(unclaim=True, force=True, task="", claim_branch="main"), now=now) == 0
    assert S.read_claims(_main_merging(run)) == []


def test_a_merged_claim_is_freed_readable_or_not(tmp_path, monkeypatch, capsys):
    """Task 0654 point 5–6: a claim line whose branch head main has is freed by the next --claim, also one the tool
    cannot read (today's 0585d3 leftover after 0585d3 merged)."""
    from datetime import datetime, timezone
    S, run, fake = _claim_setup(tmp_path, monkeypatch, "task/0654-claim-task-numbers")
    now = datetime(2026, 12, 11, 2, 0, tzinfo=timezone.utc)
    odd = "0.2.452 · task 0585d3 · claude/fervent-curie-5yp3bh · claimed at 00:14"     # unreadable 'when'
    S.push_claim(_HEAD_0654 + odd + "\n", "an odd line")
    assert S.claim(_claim_args(claim=True), now=now) == 1                         # not merged: held
    capsys.readouterr()
    fake.cmp = "ahead"                                                            # its branch merged into main
    monkeypatch.setattr(S, "_released", lambda: {"0.2.452"})
    assert S.claim(_claim_args(claim=True), now=now) == 0
    out = capsys.readouterr().out
    assert "task 0585d3 had merged" in out and "0.2.453 · task 0654" in out
    claims = S.read_claims(_main_merging(run))
    assert [c["task"] for c in claims] == ["0654"]
    assert S.claim(_claim_args(check=True), now=now) == 0


# ---------------------------------------------------------------------------------------------- task 0585a: no counts

def _script(folder, name, meta=None, body="print('RESULT 1/1 passed')\n"):
    text = '"""A test."""\n\n' + (f"META = {meta!r}\n\n" if meta is not None else "") + body
    (folder / name).write_text(text, encoding="utf-8")


def test_real_app_tests_are_read_from_each_scripts_meta():
    """Every real-app test is a script's META; TESTS / MIN_CHECKS are built from them, no list to edit."""
    import ci_real_app as R
    src = open(R.__file__, encoding="utf-8").read()
    assert R.META_PROBLEMS == [] and "MIN_CHECKS = {" not in src and "\nTESTS = {" not in src
    assert {"pccheck", "pccheckheavy", "tour", "ui2", "update", "paths"} <= set(R.TESTS) and len(R.TESTS) > 90
    assert set(R.TESTS) == set(R.MIN_CHECKS) and set(R.MIN_CHECKS_QUICK) <= set(R.TESTS)
    meta = R.read_meta(os.path.join(ROOT, "tools", "ui_test_app2.py"))
    assert meta["key"] == "ui2" and R.MIN_CHECKS["ui2"] == meta["checks"] and R.TESTS["ui2"][1] == "ui_test_app2.py"
    assert R.TESTS["update"][2] is None and R.TESTS["paths"][2] is False and R.TESTS["ui2"][2] is True
    for key, (about, script, gui) in R.TESTS.items():            # each script declares itself once
        if gui != "pccheck":
            assert R.read_meta(os.path.join(ROOT, "tools", script))["key"] == key


def test_a_new_real_app_script_is_picked_up_with_no_list_edit(tmp_path):
    import ci_real_app as R
    _script(tmp_path, "ui_test_new.py", {"key": "new", "checks": 7, "run": "app", "about": "Real app: new"})
    _script(tmp_path, "ui_test_new_child.py")                     # started by another script: a helper
    (tmp_path / "ui_test_parent.py").write_text(
        'META = {"key": "parent", "checks": 3, "run": "background", "about": "p", "checks_quick": 2}\n'
        'CHILD = "ui_test_new_child.py"\n', encoding="utf-8")
    tests, mins, quick, problems = R.scan(str(tmp_path))
    assert problems == []
    assert tests["new"] == ("Real app: new", "ui_test_new.py", True) and mins["new"] == 7
    assert tests["parent"][2] is False and quick == {"parent": 2} and "ui_test_new_child.py" not in str(tests)
    # its verdict: fewer checks than its META says is red
    ok = "[UITEST] RESULT 7/7 passed\n"
    old = R.MIN_CHECKS.copy()
    try:
        R.MIN_CHECKS.update(mins)
        assert R.judge("new", 0, ok, 5)[0] is True
        v, detail, _f = R.judge("new", 0, "[UITEST] RESULT 6/6 passed\n", 5)
        assert v is False and "at least 7 checks" in detail
    finally:
        R.MIN_CHECKS.clear()
        R.MIN_CHECKS.update(old)


@pytest.mark.parametrize("meta, says", [
    (None, "has no META and no other test starts it"),
    ({"key": "x", "checks": 0, "run": "app", "about": "a"}, '"checks" must be a whole number'),
    ({"key": "x", "checks": True, "run": "app", "about": "a"}, '"checks" must be a whole number'),
    ({"key": "X y", "checks": 3, "run": "app", "about": "a"}, '"key" must be'),
    ({"key": "x", "checks": 3, "run": "gui", "about": "a"}, '"run" must be one of'),
    ({"key": "x", "checks": 3, "run": "app", "about": ""}, '"about" must say'),
    ({"key": "x", "checks": 3, "run": "app", "about": "a", "group": 2}, "unknown keys"),
    ({"key": "tour", "checks": 3, "run": "app", "about": "a"}, "is taken by"),
    ("not a dict", "META is not a dict"),
])
def test_a_wrong_or_missing_meta_is_refused(tmp_path, meta, says):
    import ci_real_app as R
    _script(tmp_path, "ui_test_bad.py", meta)
    problems = R.scan(str(tmp_path))[3]
    assert len(problems) == 1 and says in problems[0], problems


def test_two_scripts_with_one_key_are_refused(tmp_path):
    import ci_real_app as R
    for n in ("a", "b"):
        _script(tmp_path, f"ui_test_{n}.py", {"key": "same", "checks": 1, "run": "app", "about": n})
    assert any("is taken by tools/ui_test_a.py" in p for p in R.scan(str(tmp_path))[3])


def test_pc_check_lines_are_the_ids_the_code_declares():
    import ci_check_pccheck as chk
    import ci_pccheck_lines as L
    assert not [n for n in dir(chk) if n.startswith("MIN_LINES")]
    d = L.declared()
    assert len(d["full"]) > 200 and len(d["heavy"]) > 20 and d["tour"][0] == "tour.build"
    assert d["full"] == L.full_ids() and d["tour"] == L.tour_ids() and chk.declared("heavy") == d["heavy"]
    src = ('@line("a", "A", "0.1", (Q, F))\ndef a(ctx): pass\n@line("b", "B", "0.1")\ndef b(ctx): pass\n'
           '@line("h", "H", "0.1", modes=(H,))\ndef h(ctx): pass\n@line("o", "O", "0.1", (OWN,))\ndef o(ctx): pass\n')
    assert L.line_ids([("x", src)], "F") == ["a", "b"] and L.line_ids([("x", src)], "H") == ["h"]


def test_the_judge_wants_every_declared_line_in_the_report():
    import ci_check_pccheck as chk
    block = "Fresing Render PC check 0.2.1 – Full\n[ OK ] a 1.0 s |\n[SKIP] b 0.0 s | no graphics card\n"
    assert chk.judge(block, 0, ["a", "b"])[1] == []
    rows, problems = chk.judge(block, 0, ["a", "b", "c"])
    assert len(rows) == 2 and problems and "not in the report: c" in problems[0]
    assert chk.judge("", 0, ["a"])[1] == ["no PC check text block (the check did not run or did not finish)"]
    # a crash half-way is still red, with or without the ids
    assert any("did not finish" in p for p in chk.judge(block.replace("Full", "Full – DID NOT FINISH"), 0, ["a", "b"])[1])


def test_a_line_that_vanishes_needs_an_entry_in_pccheck_removed(tmp_path):
    import ci_pccheck_lines as L
    before = {"full": ["a", "b"], "heavy": ["heavy.x"], "tour": ["tour.build", "tour.s1"]}
    now = {"full": ["a"], "heavy": [], "tour": ["tour.build", "tour.s1", "tour.s2"]}
    assert L.dropped(before, now, set()) == ["b", "heavy.x"]
    f = tmp_path / "removed.txt"
    f.write_text("# header\nb            # task 9999: went\n\n", encoding="utf-8")
    assert L.removed(str(f)) == {"b"} and L.dropped(before, now, L.removed(str(f))) == ["heavy.x"]
    assert L.dropped(before, {"full": ["b", "a"], "heavy": ["heavy.x"], "tour": before["tour"]}, set()) == []
    # a line moved to another file (task 0585d1: pccheck/lines/<area>.py) is not gone
    assert L.dropped({"full": ["a"]}, {"heavy": [], "full": ["a"]}, set()) == []
    assert os.path.isfile(L.REMOVED)


def test_the_precheck_refuses_a_vanished_line(monkeypatch):
    P = _pre()
    import ci_pccheck_lines as L
    real = L.declared
    monkeypatch.setattr(L, "declared", lambda ref=None: (dict(real(), full=["gone.line"] + real()["full"])
                                                         if ref else real()))
    problems = P.check_counts("HEAD")
    assert len(problems) == 1 and "gone.line" in problems[0] and "pccheck_removed.txt" in problems[0]
    monkeypatch.setattr(L, "removed", lambda path=L.REMOVED: {"gone.line"})
    assert P.check_counts("HEAD") == []
    assert P.check_counts(None) == [] and P.check_counts("no-such-ref-0585a") == []


# ---------------------------------------------------------------------------------------------- task 0653

def _census_api(running: int, waiting: int, waited_s: float, now, own_run="9", own_jobs=1):
    """A fake GitHub: one repository; run `own_run` (this precheck, `own_jobs` running), run 1 with `running` jobs on a
    runner, run 2 with `waiting` jobs queued `waited_s` seconds ago."""
    from datetime import timedelta
    created = (now - timedelta(seconds=waited_s)).strftime("%Y-%m-%dT%H:%M:%SZ")
    jobs = {own_run: [{"status": "in_progress"}] * own_jobs, "1": [{"status": "in_progress"}] * running,
            "2": [{"status": "queued", "created_at": created}] * waiting}
    runs = {"in_progress": [{"id": int(own_run)}, {"id": 1}], "queued": [{"id": 2}]}

    def api(path):
        if "/jobs?" in path:
            page = int(path.split("&page=")[1].split("&")[0])
            got = jobs[path.split("/runs/")[1].split("/")[0]]
            return {"jobs": got[(page - 1) * 50: page * 50], "total_count": len(got)}
        if path.startswith("orgs/"):
            return [{"full_name": "Fresing-nl/CAD-render-animation"}]
        return {"workflow_runs": runs[path.split("status=")[1].split("&")[0]]}
    return api


def test_0653_no_waiting_jobs_means_full_width():
    from datetime import datetime, timezone
    P, now = _pre(), datetime(2026, 12, 11, 16, 34, tzinfo=timezone.utc)
    c = P.job_census("9", _census_api(40, 0, 0, now), now=now, repos=[P.REPO])
    assert c["ceiling"] is None and c["running"] == 41 and c["busy"] == 40
    assert P.slots_seen(c["ceiling"]) == P.SLOTS == 500
    assert P.share(False, None, c["busy"], 125, P.slots_seen(c["ceiling"])) == 0
    assert P.width_line(c, 0, 125) == ("GitHub gives what we ask: 41 on a runner · 0 waiting for GitHub · 0 held back "
                                       "by us. This run: 125 jobs at once.")       # task 0752: the three apart


def test_0653_a_ceiling_seen_sizes_work_in_progress_never_the_merge_path():
    from datetime import datetime, timezone
    P, now = _pre(), datetime(2026, 12, 11, 16, 34, tzinfo=timezone.utc)
    c = P.job_census("9", _census_api(75, 127, 300, now), now=now)       # 76 running (with my precheck), 127 waiting
    assert c["ceiling"] == 76 and c["waiting_long"] == 127 and c["busy"] == 75 + 127
    slots = P.slots_seen(c["ceiling"])
    assert slots == 76
    for claim in (None, {"task": "0001"}):
        free = slots - (P.MERGE_RESERVE if claim else P.IDLE_RESERVE) - c["busy"]
        assert P.share(False, claim, c["busy"], 125, slots) == max(P.WIP_MIN, free) == P.WIP_MIN
        assert P.share(True, claim, c["busy"], 125, slots) == 0                    # merge path: all, always
    assert P.share(False, None, 0, 125, slots) == P.WIP_MIN and P.share(False, None, 0, 60, slots) == 0   # 0752: 60
    line = P.width_line(c, P.WIP_MIN, 125)
    assert line == ("GitHub ran 76 jobs at once while 127 that nothing of ours holds back waited over 1 min – "
                    "Enterprise should give 500 (ticket #5132294). Now: 76 on a runner · 127 waiting for GitHub · 0 "
                    "held back by us. This run: 60 jobs at once.")                   # task 0752: the three apart, WIP_MIN 60


def test_0653_short_waits_are_no_ceiling_and_a_tiny_ceiling_counts_as_60():
    from datetime import datetime, timezone
    P, now = _pre(), datetime(2026, 12, 11, 16, 34, tzinfo=timezone.utc)
    c = P.job_census("9", _census_api(75, 127, 30, now), now=now, repos=[P.REPO])   # queued 30 s: GitHub is just slow
    assert c["ceiling"] is None and c["waiting"] == 127 and c["waiting_long"] == 0
    assert P.slots_seen(None) == 500
    c = P.job_census("9", _census_api(11, 50, 600, now), now=now, repos=[P.REPO])
    assert c["ceiling"] == 12 and P.slots_seen(12) == P.CEILING_FLOOR == 60
    assert P.share(True, None, c["busy"], 125, 60) == 0
    assert P.slots_seen(900) == 500                                          # never above SLOTS
    assert "(counted as 60" in P.width_line(c, 10, 125)


def test_0653_census_without_github_is_empty_and_nothing_is_stored():
    P = _pre()

    def down(path):
        raise OSError("no network")
    c = P.job_census("9", down)
    assert c["ceiling"] is None and c["busy"] == 0 and "could not list" in c["seen"]
    src = open(os.path.join(ROOT, "tools", "ci_precheck.py"), encoding="utf-8").read()
    body = src.split("def job_census")[1].split("\ndef share")[0]
    assert "open(" not in body and "json.dump" not in body                   # measured anew, never stored


def test_0653_usage_report_has_jobs_at_once_per_hour():
    import io
    U = _usage()

    def job(c, s, e):
        return {"name": "Linux - test suite 1", "created": c, "started": s, "completed": e, "conclusion": "success",
                "status": "completed", "labels": [], "runner": "r"}
    jobs = [job("2026-12-11T08:00:00Z", "2026-12-11T08:00:30Z", "2026-12-11T08:20:00Z") for _ in range(70)]
    jobs += [job("2026-12-11T08:01:00Z", "2026-12-11T08:21:00Z", "2026-12-11T08:30:00Z") for _ in range(30)]
    jobs += [job("2026-12-11T09:10:00Z", "2026-12-11T09:10:00Z", "2026-12-11T09:15:00Z") for _ in range(120)]
    runs = [{"id": 1, "branch": "main", "event": "push", "sha": "a", "status": "completed", "conclusion": "success",
             "created": "2026-12-11T08:00:00Z", "updated": "", "message": "x", "jobs": jobs}]
    rows, lifted = U.jobs_at_once(runs)
    by_hour = {h.hour: (rn, wn) for h, rn, wn, _, _ in rows}        # task 0752: + held back by us (none on main)
    assert by_hour[8] == (70, 30) and by_hour[9][0] == 120 and lifted.hour == 9
    buf = io.StringIO()
    U.jobs_at_once_report(runs, buf)
    assert "Jobs at once" in buf.getvalue() and "looks lifted from 11 Dec 09h" in buf.getvalue()


# ---------------------------------------------------------------------------------------------- task 0752

def _narrow_runs_api(now, *, main_queued=0, main_waited_s=0, branch="claude/a", extra=None):
    """A fake GitHub as it answered on 15 Dec 2026 evening: two work-in-progress runs held narrow by their own
    max-parallel – 10 jobs each on a runner, 120 each listed `queued` since their matrices opened 10 min ago (created =
    started, no runner) – their prechecks started within 3 s; optionally a run on main with `main_queued` jobs queued
    `main_waited_s` ago (nothing of ours holds those back)."""
    from datetime import timedelta
    iso = lambda s: (now - timedelta(seconds=s)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def narrow(rid):
        pre = {"name": "Precheck (version, counts, the plan; picks the mode)", "status": "completed",
               "created_at": iso(660), "started_at": iso(657)}
        run = [{"name": f"Linux - test suite {i}", "status": "in_progress", "created_at": iso(600),
                "started_at": iso(590)} for i in range(6)]
        run += [{"name": f"Linux - real app r{i}", "status": "in_progress", "created_at": iso(600),
                 "started_at": iso(590)} for i in range(4)]
        held = [{"name": f"Linux - test suite {i}", "status": "queued", "created_at": iso(600),
                 "started_at": iso(600), "runner_name": None} for i in range(6, 76)]
        held += [{"name": f"Linux - real app r{i}", "status": "queued", "created_at": iso(600), "started_at": iso(600),
                  "runner_name": None} for i in range(4, 44)]
        held += [{"name": f"Windows - install p{i}: x", "status": "queued", "created_at": iso(600),
                  "started_at": iso(600), "runner_name": None} for i in range(10)]
        return [pre] + run + held
    jobs = {"1": narrow(1), "2": narrow(2), "9": [{"name": "Precheck (x)", "status": "in_progress",
                                                    "created_at": iso(20), "started_at": iso(17)}]}
    runs = [{"id": 1, "head_branch": branch, "event": "push"}, {"id": 2, "head_branch": "task/0001-b", "event": "push"},
            {"id": 9, "head_branch": "claude/me", "event": "push"}]
    if main_queued:
        jobs["5"] = [{"name": f"Linux - test suite {i}", "status": "queued", "created_at": iso(main_waited_s),
                      "started_at": iso(main_waited_s)} for i in range(main_queued)]
        runs.append({"id": 5, "head_branch": "main", "event": "push"})
    for rid, (run, js) in (extra or {}).items():
        jobs[str(rid)] = js
        runs.append({"id": rid, **run})

    def api(path):
        if "/jobs?" in path:
            page = int(path.split("&page=")[1].split("&")[0])
            got = jobs[path.split("/runs/")[1].split("/")[0]]
            return {"jobs": got[(page - 1) * 50: page * 50], "total_count": len(got)}
        if path.startswith("orgs/"):
            return [{"full_name": "Fresing-nl/CAD-render-animation"}]
        return {"workflow_runs": runs if "status=in_progress" in path else []}
    return api


def test_0752_held_back_jobs_are_no_ceiling_and_take_no_slot():
    """Task 0752 step 1: two narrow runs (10 going, 120 `queued` for 10 min – held back by their own max-parallel) and
    nothing else: GitHub gives what we ask (no ceiling) and only the 20 on a runner are busy. 0.2.573 read a ceiling of
    21 and 260 busy slots, so the next run went narrow too."""
    from datetime import datetime, timezone
    P, now = _pre(), datetime(2026, 12, 15, 23, 13, tzinfo=timezone.utc)
    c = P.job_census("9", _narrow_runs_api(now), now=now, repos=[P.REPO])
    assert c["ceiling"] is None and c["waiting_long"] == 0
    assert c["running"] == 21 and c["busy"] == 20 and c["held"] == 240 and c["waiting"] == 0
    assert P.slots_seen(c["ceiling"]) == P.SLOTS
    assert P.share(False, None, c["busy"], 145, P.slots_seen(c["ceiling"])) == 0          # this run: all 145 at once
    assert P.busy_slots("9", _narrow_runs_api(now), now=now) == 20
    line = P.width_line(c, 0, 145)
    assert line == ("GitHub gives what we ask: 21 on a runner · 0 waiting for GitHub · 240 held back by us. "
                    "This run: 145 jobs at once.")


def test_0752_jobs_nothing_holds_back_still_show_a_ceiling():
    """Task 0653's ceiling still shows – from jobs nothing of ours holds back: main's, a run by hand, the claim
    holder's, another repository's, and any single job (a precheck, the build, the verdict)."""
    from datetime import datetime, timezone, timedelta
    P, now = _pre(), datetime(2026, 12, 15, 23, 13, tzinfo=timezone.utc)
    c = P.job_census("9", _narrow_runs_api(now, main_queued=30, main_waited_s=300), now=now, repos=[P.REPO])
    assert c["ceiling"] == 21 and c["waiting_long"] == 30 and c["busy"] == 20 + 30 and c["held"] == 240
    assert "while 30 that nothing of ours holds back waited over 1 min" in P.width_line(c, 10, 145)
    assert "240 held back by us (or waiting for GitHub)" in P.width_line(c, 10, 145)
    c = P.job_census("9", _narrow_runs_api(now, main_queued=30, main_waited_s=20), now=now, repos=[P.REPO])
    assert c["ceiling"] is None and c["waiting"] == 30 and c["busy"] == 50                  # 20 s: just queued
    # the claim holder's run is never narrowed: its queued matrix jobs are evidence, not held
    c = P.job_census("9", _narrow_runs_api(now), now=now, repos=[P.REPO], claim={"branch": "claude/a", "task": "1"})
    assert c["ceiling"] == 21 and c["held"] == 120 and c["waiting_long"] == 120
    iso = (now - timedelta(seconds=200)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for run, js in (({"head_branch": "claude/x", "event": "workflow_dispatch"},     # by hand: full width
                     [{"name": "Linux - real app r1", "status": "queued", "created_at": iso}]),
                    ({"head_branch": "claude/x", "event": "push"},                  # a single job of a branch run
                     [{"name": "Build the Windows installer zip", "status": "queued", "created_at": iso}])):
        c = P.job_census("9", _narrow_runs_api(now, extra={7: (run, js)}), now=now, repos=[P.REPO])
        assert c["ceiling"] == 21 and c["waiting_long"] == 1, run
    other = {"repo": "Fresing-nl/other", "id": "3", "branch": "x", "event": "push",
             "jobs": [{"name": "Linux - test suite 1", "status": "queued", "created_at": iso}]}
    c = P.census_of([other], "9", now)
    assert c["ceiling"] is None and c["waiting_long"] == 1                # nothing on a runner: no number to read
    c = P.census_of([other, {"id": "1", "jobs": [{"status": "in_progress"}] * 5}], "9", now)
    assert c["ceiling"] == 5


def test_0752_usage_report_tells_held_back_from_waiting():
    """Task 0752 step 6: ci_usage's "Jobs at once" says apart what was on a runner, waiting for GitHub and held back by
    our own runs (a branch run's matrix job queued over 1 min) – main's waiting jobs are never held back."""
    import io
    U = _usage()

    def job(name, c, s, e):
        return {"name": name, "created": c, "started": s, "completed": e, "conclusion": "success",
                "status": "completed", "labels": [], "runner": "r"}

    def run(branch, jobs):
        return {"id": 1, "branch": branch, "event": "push", "sha": "a", "status": "completed", "conclusion": "success",
                "created": "2026-12-15T21:00:00Z", "updated": "", "message": "x", "jobs": jobs}
    wip = [job("Linux - test suite 1", "2026-12-15T21:00:00Z", "2026-12-15T21:00:05Z", "2026-12-15T21:30:00Z")
           for _ in range(10)]
    wip += [job("Linux - real app r1", "2026-12-15T21:00:00Z", "2026-12-15T21:30:00Z", "2026-12-15T21:40:00Z")
            for _ in range(40)]
    wip += [job("Build the Windows installer zip", "2026-12-15T21:00:00Z", "2026-12-15T21:20:00Z",
                "2026-12-15T21:21:00Z")]
    main = [job("Linux - test suite 2", "2026-12-15T21:05:00Z", "2026-12-15T21:15:00Z", "2026-12-15T21:20:00Z")
            for _ in range(5)]
    rows = U.minute_rows([run("claude/x", wip), run("main", main)])
    at = {t.strftime("%H:%M"): (rn, wn, hn) for t, rn, wn, hn in rows}
    assert at["21:00"] == (0, 51, 0)                    # all just queued
    assert at["21:10"] == (10, 6, 40)                  # main's 5 + the build wait for GitHub, 40 held by the branch run
    rows, _ = U.jobs_at_once([run("claude/x", wip), run("main", main)])
    buf = io.StringIO()
    U.jobs_at_once_report([run("claude/x", wip), run("main", main)], buf)
    assert "| Held back by us then |" in buf.getvalue() and "| 15 Dec 21h | 40 | 0 | 0 | 21:30 |" in buf.getvalue()


def test_0877a_the_pieces_of_a_cut_file_run_with_it():
    """Task 0877a: a long test file is cut into several; each names its origin (``SPLIT_FROM``), so a lane run that
    picks the file picks the pieces too – and every marker names a file that is there."""
    G = _groups()
    texts = {"tests/test_a.py": "", "tests/test_a_b.py": 'SPLIT_FROM = "test_a"  # x\n', "tests/test_c.py": ""}
    assert G.with_pieces({"tests/test_a.py"}, texts) == {"tests/test_a.py", "tests/test_a_b.py"}
    assert G.with_pieces({"tests/test_c.py"}, texts) == {"tests/test_c.py"}
    assert G.with_pieces({"tests/test_a_b.py"}, texts) == {"tests/test_a_b.py"}
    real = {f: G._read(ROOT, f) for f in G.test_files()}
    named = {m.group(1) for m in (G.SPLIT_MARK.search(t) for t in real.values()) if m}
    assert named and [n for n in sorted(named) if f"tests/{n}.py" not in real] == []
    lane = G.lane_plan(["fresing_render/blender/ops_tour.py"])
    assert {f"tests/test_tour_go_{i}.py" for i in range(1, 11)} <= _plan_files(lane)


def test_0877a_a_file_cut_into_jobs_records_the_sum():
    """Task 0877a: a file that ran in several jobs took the sum of their seconds, not the last job's."""
    import ci_status
    files: dict = {}
    ci_status.add_file_times(files, {"tests/test_a.py": 100.0})
    ci_status.add_file_times(files, {"tests/test_a.py": 50.25, "tests/test_b.py": 1.0})
    assert files == {"tests/test_a.py": 150.2, "tests/test_b.py": 1.0}
