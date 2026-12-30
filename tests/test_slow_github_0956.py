"""Task 0956: a GitHub short of machines turns nothing red – and a real fault never looks green because of it."""
import json
import os
import re
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ci_precheck as P  # noqa: E402
import ci_status as S  # noqa: E402
import ci_wait_build as W  # noqa: E402
import merge_train as mt  # noqa: E402


def wf():
    with open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8") as fh:
        return fh.read()


def job(name):
    t = wf()
    a = t.index(f"\n  {name}:\n") + 1
    m = re.search(r"(?m)^  [a-z][\w-]*:$", t[a + len(name) + 4:])
    return t[a:a + len(name) + 4 + m.start()] if m else t[a:]


# ------------------------------------------------------------------------------------ 1: the wait for the installer

class Clock:
    def __init__(self):
        self.t = 0.0

    def sleep(self, s):
        self.t += s


def waits(at, timeout_min=26, queue_min=60):
    """(exit code, minutes waited, last line); ``at(minute)`` = (status, conclusion) of the build job."""
    c, said = Clock(), []

    def look():
        status, concl = at(c.t / 60)
        return [{"name": W.BUILD_JOB, "status": status, "conclusion": concl}] if status else []
    code = W.wait(look, timeout_min * 60, sleep=c.sleep, clock=lambda: c.t, say=said.append, queue_s=queue_min * 60)
    return code, c.t / 60, said[-1]


@pytest.mark.parametrize("late", [0, 20, 32, 55])
def test_a_build_that_gets_its_machine_late_is_waited_for(late):
    code, took, _ = waits(lambda m: ("queued", "") if m < late else ("in_progress", "") if m < late + 20 else ("completed", "success"))
    assert code == 0 and took == pytest.approx(late + 20, abs=1)


def test_the_builds_own_time_counts_from_its_start_and_no_machine_is_said_as_such():
    code, took, last = waits(lambda m: ("queued", "") if m < 30 else ("in_progress", ""))
    assert code == 1 and took == pytest.approx(56, abs=2) and "did not finish within 26 min of its start" in last
    code, took, last = waits(lambda m: ("queued", ""))
    assert code == 1 and took == pytest.approx(60, abs=2) and W.NO_MACHINE in last


@pytest.mark.parametrize("concl", ["failure", "cancelled", "skipped", "timed_out"])
def test_a_build_that_failed_is_said_at_once(concl):
    code, took, last = waits(lambda m: ("queued", "") if m < 4 else ("completed", concl))
    assert code == 1 and took < 5 and concl in last


def test_a_long_wait_asks_for_the_one_job_not_for_every_page():
    asked = []

    def get(url):
        asked.append(url)
        if "/runs/" in url:
            return {"total_count": 1, "jobs": [{"id": 7, "name": W.BUILD_JOB, "status": "queued"}]}
        return {"id": 7, "name": W.BUILD_JOB, "status": "completed", "conclusion": "success"}
    look = W.finder("1", "o/r", "t", get=get)
    assert W.state(look()) == ("queued", "") and W.state(look()) == ("completed", "success") == W.state(look())
    assert [u.rsplit("/actions/", 1)[1].split("?")[0] for u in asked] == ["runs/1/jobs", "jobs/7", "jobs/7"]


def census(**k):
    return dict({"running": 0, "waiting": 0, "waiting_long": 0, "held": 0, "busy": 0, "ceiling": None, "seen": ""}, **k)


@pytest.mark.parametrize("waited, c, width, late", [      # read from the runs of 28 – 29 Dec 2026
    (2, census(running=6, busy=5), 175, False),                                              # 52444540006, a quiet hour
    (18, census(running=336, busy=335), 110, False),                                         # 52435532682, build in seconds
    (0, census(running=170, waiting=5, busy=175), 175, False),                               # another run just starting
    (2, census(), 176, False),                                                               # the merge path, quiet
    (1686, census(), 176, True),                                                             # 52417232976: no answer to the count
    (13, census(running=359, waiting=185, waiting_long=2, busy=543, ceiling=359), 60, True), # 52430793116
    (15, census(running=364, waiting=615, busy=978), 60, True),                              # 52430853440: build 7.5 min
])
def test_when_the_windows_pieces_wait_for_the_build_first(waited, c, width, late):
    assert bool(P.windows_after_build(waited, c, width)) is late


def test_the_prechecks_own_wait():
    api = lambda path: {"run_started_at": "2026-12-29T00:00:00Z", "created_at": "2026-12-28T00:00:00Z"}
    t0 = 1798502400                                          # 29 Dec 2026 00:00 UTC
    assert P.own_wait("1", api, {"JOB_T0": str(t0 + 600)}) == 600.0
    assert P.own_wait("1", api, {}) == 0.0

    def down(path):
        raise RuntimeError("no answer")
    assert P.own_wait("1", down, {"JOB_T0": "5"}) == 0.0


# ------------------------------------------------------------------------- the verdict: a real fault never looks green

GOOD = {"PRE": "success", "SUITE": "success", "DEMO": "success", "REAL": "success", "BUILD": "success", "RPACK": "skipped",
        "RPACK_WANT": "false", "MODE": "full", "ART": "", "WIN_EARLY": "success", "WIN_LATE": "skipped", "LATE": "false",
        "WIN_WANT": "true", "GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "5", "REST_PLAN": "skipped", "REST_TAKEN": "",
        "REST_SUITE": "skipped", "REST_SUITE_WANT": "", "REST_REAL": "skipped", "REST_REAL_WANT": ""}


def verdict(tmp_path, left=("linux-test-suite-1", "windows-installer"), gh_fails=0, **change):
    """``left``: the names of the run's artifacts, as GitHub lists them (task 1022)."""
    (tmp_path / "gh").write_text("#!/bin/bash\nn=$(cat %s/n 2>/dev/null || echo 0); echo $((n + 1)) > %s/n\n"
                                 "[ \"$n\" -ge %d ] || exit 1\nprintf '%%s\\n' %s\n" % (tmp_path, tmp_path, gh_fails, " ".join(left)))
    (tmp_path / "gh").chmod(0o755)
    (tmp_path / "sleep").write_text("#!/bin/bash\n")
    (tmp_path / "sleep").chmod(0o755)
    (tmp_path / "n").write_text("0")
    text = job("verdict")
    step = text[text.index("- name: All tests of this mode passed?"):]
    script = "\n".join(ln[10:] for ln in step[step.index("run: |\n") + 7:].split("\n"))
    env = dict(os.environ, **dict(GOOD, **change), GITHUB_STEP_SUMMARY=str(tmp_path / "s"),
               PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    return subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True).returncode == 0


@pytest.mark.skipif(sys.platform == "win32", reason="the verdict runs on Linux")
def test_the_verdict_takes_the_windows_job_that_was_planned(tmp_path):
    late = dict(LATE="true", WIN_EARLY="skipped", WIN_LATE="success")
    for mode in ("full", "catchup", "lane"):
        assert verdict(tmp_path, MODE=mode) and verdict(tmp_path, MODE=mode, **late), mode
        for bad in ("failure", "cancelled", "skipped", ""):
            assert not verdict(tmp_path, MODE=mode, WIN_EARLY=bad), (mode, bad)
            assert not verdict(tmp_path, MODE=mode, **dict(late, WIN_LATE=bad)), (mode, bad)
        assert not verdict(tmp_path, MODE=mode, **dict(late, WIN_EARLY="failure"))
        assert not verdict(tmp_path, MODE=mode, WIN_LATE="failure")
        assert not verdict(tmp_path, MODE=mode, BUILD="failure", **dict(late, WIN_LATE="skipped"))
    none = dict(WIN_WANT="false", WIN_EARLY="skipped")
    assert verdict(tmp_path, MODE="lane", **none) and verdict(tmp_path, MODE="catchup", **none)
    assert not verdict(tmp_path, MODE="full", **none)
    assert verdict(tmp_path, MODE="docs", **none) and verdict(tmp_path, MODE="reuse", BUILD="skipped", **none)


@pytest.mark.skipif(sys.platform == "win32", reason="the verdict runs on Linux")
@pytest.mark.parametrize("mode", ["full", "lane", "catchup"])
def test_the_verdict_wants_everything_that_was_left_over(tmp_path, mode):
    """Task 1022: a piece on a slow machine is green although it left something: only green when that was run too."""
    ok = lambda *left, **c: verdict(tmp_path, left=left, MODE=mode, **c)
    done = dict(REST_PLAN="success", REST_TAKEN="left-t-7-1", REST_SUITE="success", REST_SUITE_WANT='[{"name": "rest1"}]',
                REST_REAL_WANT="[]")
    assert ok("left-t-7-1", "reach-rec-t-7-1", **done)
    assert not ok("left-t-7-1")                                              # its word got lost: nobody ran the rest
    assert not ok("left-t-7-1", "left-t-17-1", **done) and not ok("left-t-7-1", "left-r-r7-1", **done)
    assert not ok("left-t-7-2", **done)                                      # a later attempt left something else
    assert ok("left-t-7-1", "left-t-7-2", **dict(done, REST_TAKEN="left-t-7-2"))
    for bad in ("failure", "cancelled", "skipped", ""):
        assert not ok("left-t-7-1", **dict(done, REST_SUITE=bad)), bad
        assert not ok("left-r-r7-1", **dict(done, REST_TAKEN="left-r-r7-1", REST_REAL=bad, REST_REAL_WANT='[{"name": "rest1"}]')), bad
    for bad in ("failure", "cancelled", ""):
        assert not ok(REST_PLAN=bad), bad
    assert ok(REST_PLAN="success", REST_SUITE_WANT="[]", REST_REAL_WANT="[]")      # a re-run: nothing was left
    assert verdict(tmp_path, MODE=mode, gh_fails=3) and not verdict(tmp_path, MODE=mode, gh_fails=9)


def test_the_new_pieces_run_as_the_first_ones_do():
    for name, steps, kind in (("suite", "suite", "t"), ("real-app", "real", "r")):
        first, rest = job(name), job(name + "-rest")
        assert f"    steps: &{steps}_steps\n" in first and f"    steps: *{steps}_steps\n" in rest
        assert re.search(r"    name: .*", first).group(0) in rest            # --record, the train and the planner read it
        assert f"name: left-{kind}-${{{{ matrix.group.name }}}}-${{{{ github.run_attempt }}}}" in first
        assert "left: ${{ steps.tests.outputs.left }}" in first and "outputs:" not in rest
        up = first[first.index("- name: What is left over"):]
        assert "if-no-files-found: error" in up[:up.index("\n\n")] and "continue-on-error" not in up[:up.index("\n\n")]
        assert "FR_LEFT_TO: ${{ runner.temp }}/left" in first and "FR_ROUND: ${{ matrix.group.round }}" in first
    plan = job("rest-plan")
    assert "needs: [precheck, suite, real-app]" in plan and "github.run_attempt > 1" in plan
    assert "actions: read" in wf()[:wf().index("\njobs:")]


def test_exactly_one_of_the_two_windows_jobs_runs():
    early, late = job("windows"), job("windows-late")
    assert "needs.precheck.outputs.winlate != 'true'" in early and "needs.precheck.outputs.winlate == 'true'" in late
    assert "needs: precheck\n" in early and "needs: [precheck, build]\n" in late
    assert "steps: &windows_steps\n" in early and "steps: *windows_steps\n" in late
    name = re.search(r"    name: .*", early).group(0)
    assert name in late                                      # one name: --record, the train and the planner read it
    assert "timeout-minutes: ${{ matrix.part.work }}" in early


# --------------------------------------------------------------------------------- 2: a checkout that hangs, every job

def test_every_jobs_checkout_is_stopped_and_tried_again():
    text = wf()
    names = re.findall(r"(?m)^  ([a-z][\w-]*):$", text[text.index("\njobs:\n"):])
    for name in names:
        body = job(name)
        if name in ("windows-late", "suite-rest", "real-app-rest", "release-rehearsal-cleanup", "pages"):    # the same steps
            assert "checkout" not in body.replace("windows_steps", ""), name                        # · none · a file of its own
        elif name == "verdict":                              # only its list of pieces needs one: never red for it
            assert re.search(r"uses: actions/checkout@v7\n        timeout-minutes: 2 .*\n        if: .*\n        continue-on-error: true", body)
        elif name in ("precheck", "suite"):
            assert body.count("uses: actions/checkout@v7") == 3, name
            assert re.findall(r"uses: actions/checkout@v7\n        timeout-minutes: (\d)", body) == ["2", "2", "3"], name
            third = body[body.index("Checkout, third try"):]
            assert "continue-on-error" not in third[:third.index("\n\n")], name     # the last try's failure is a red job
        else:
            assert re.findall(r"- \*(checkout_\w+)", body) == ["checkout_1", "checkout_stop", "checkout_2", "checkout_stop2",
                                                              "checkout_3"], name
            assert "uses: actions/checkout" not in body, name
    assert job("precheck").count("fetch-depth: 300") == 3


# ------------------------------------------------------------------------------------------------ 3: a push with no run

@pytest.fixture
def no_run(monkeypatch, capsys):
    now = [1000.0]
    monkeypatch.setattr(S.time, "time", lambda: now[0])
    monkeypatch.setattr(S.time, "sleep", lambda s: now.__setitem__(0, now[0] + s))
    monkeypatch.setattr(S, "find_run", lambda a: None)
    monkeypatch.setattr(S, "only_task_list", lambda sha: False)
    monkeypatch.setattr(S, "commit_of", lambda a: "dbf2a72a" + "0" * 32)
    monkeypatch.setattr(S, "_git", lambda *a: "0883m: the buses [full run]\n")
    args = SimpleNamespace(run=None, sha=None, branch=None, wait=True, wait_min=None, log=None, record=False, fresh=None)
    return lambda **k: (S.wait(SimpleNamespace(**dict(vars(args), **k))), now[0] - 1000, capsys.readouterr().out)


def test_a_push_without_a_run_is_said_after_five_minutes(no_run, monkeypatch):
    monkeypatch.setattr(S, "on_github", lambda sha: True)
    code, took, out = no_run()
    assert code == 1 and 300 <= took <= 330
    assert "no run for dbf2a72a in 5 min" in out and "/dispatches -f ref=" in out and "--allow-empty" not in out and "STILL RUNNING" not in out
    code, took, out = no_run(wait_min=2)
    assert "STILL RUNNING" in out and "NO RUN" not in out


def test_a_commit_never_pushed_is_said_as_that(no_run, monkeypatch):
    def gh(path, raw=False):
        raise RuntimeError("gh api x: gh: No commit found for SHA: dbf2 (HTTP 422)")
    monkeypatch.setattr(S, "gh", gh)
    assert "not on GitHub" in no_run()[2]


# --------------------------------------------------------------------------------------- 4: GitHub's trouble, by name

def step(name, concl, secs=20):
    return {"name": name, "conclusion": concl, "started_at": "2026-12-29T00:00:00Z",
            "completed_at": f"2026-12-29T00:{secs // 60:02d}:{secs % 60:02d}Z"}


BUILD = {"id": 1, "name": W.BUILD_JOB, "conclusion": "success", "created_at": "2026-12-29T00:00:00Z",
         "started_at": "2026-12-29T01:10:00Z", "steps": [step("Checkout", "success")]}
WIN = {"id": 2, "name": "Windows - install p7: PC check Full, 37 lines", "conclusion": "failure"}
SUITE = {"id": 3, "name": "Linux - test suite 15", "conclusion": "cancelled", "steps": [step("Run actions/checkout@v7", "cancelled", 890)]}
OLD, NEW = "the build job did not finish within 15 min", W.NO_MACHINE + " within 60 min"


def logs(monkeypatch, jobs, text="", said=()):
    env = mt.Env()
    monkeypatch.setattr(env.cs, "_jobs", lambda *a, **k: jobs)
    monkeypatch.setattr(env.cs, "_log", lambda i: text)
    monkeypatch.setattr(env.cs, "gh", lambda path: [{"annotation_level": "failure", "title": "Build", "message": m} for m in said])
    return env.failed_logs({"id": 9})


@pytest.mark.parametrize("said", [OLD, NEW])
def test_a_wait_in_vain_and_a_checkout_that_hung_are_githubs(monkeypatch, said):
    text = logs(monkeypatch, [BUILD, WIN, SUITE], said=[said])
    assert mt.github_pieces(text) == [(WIN["name"], mt.NO_ZIP), (SUITE["name"], mt.HUNG)]
    assert mt.only_github(text) and not mt.stopped_pieces(text) and not mt.failing_names(text)
    words = mt.shown(set(), text)
    assert words == ("GitHub, not the task: Windows - install p7 waited in vain for the installer and Linux - test suite 15 "
                     "checkout hung")
    got = mt.judge(["0001"], set(), text, {}, {}, [])
    assert got["back"] == [] and got["again"] == ["0001"] and not got["stop"] and got["hold"] is None
    line = "29 Dec 02:00 " + mt.red_words({"version": "0.2.9", "tasks": ["0001"]}, 9, words) + ": no test failed"
    reds, _ = mt.red_history([line])
    assert reds[0]["tests"] == set() == reds[0]["stuck"]     # the log's memory holds nothing against a test


def test_a_real_fault_is_never_called_githubs(monkeypatch):
    # the build really failed, or never came to its end by itself
    for build, said in (("failure", "the build job ended 'failure': nothing to install"),
                        ("cancelled", "the build job did not finish within 26 min of its start")):
        text = logs(monkeypatch, [dict(BUILD, conclusion=build), WIN], text="##[error]Process completed with exit code 1", said=[said])
        assert not mt.github_pieces(text) and not mt.only_github(text)
    # a test failed beside it: that is judged as always
    bad = {"id": 4, "name": "Linux - test suite 2", "conclusion": "failure", "steps": [step("Checkout", "success")]}
    text = logs(monkeypatch, [BUILD, SUITE, bad], text="FAILED tests/test_cables.py::test_a - no")
    assert not mt.only_github(text) and mt.failing_names(text) == {"tests/test_cables.py"}
    assert mt.shown({"tests/test_cables.py"}, text) == ("tests/test_cables.py::test_a, GitHub, not the task: Linux - test suite 15 "
                                                        "checkout hung")
    assert mt.judge(["0001"], {"tests/test_cables.py"}, text, {"0001": {"tests/test_cables.py"}}, {}, [])["back"] == ["0001"]
    # a red job with an empty log is not nothing
    assert not mt.only_github(logs(monkeypatch, [BUILD, SUITE, bad], text=""))
    # stopped after its checkout, or cancelled early in it
    late = dict(SUITE, steps=[step("Checkout", "success"), step("Test suite (pytest, this piece's files)", "cancelled", 800)])
    early = dict(SUITE, steps=[step("Checkout", "cancelled", 12)])
    for j in (late, early):
        assert mt.stopped_pieces(logs(monkeypatch, [BUILD, j])) and not mt.github_pieces(logs(monkeypatch, [BUILD, j]))


def test_a_checkout_that_went_well_the_second_time_blames_nothing(monkeypatch):
    j = {"id": 4, "name": "Linux - test suite 2", "conclusion": "failure",
         "steps": [step("Checkout", "success", 120), step("Checkout, second try", "success"), step("Test suite", "failure")]}
    text = logs(monkeypatch, [BUILD, j], text="##[error]The action 'Checkout' has timed out after 2 minutes.\nboom")
    assert not mt.github_pieces(text) and not mt.stopped_pieces(text)


def test_a_windows_piece_stopped_by_its_steps_own_limit_is_a_stopped_piece(monkeypatch):
    log = "##[error]The action 'Part p7: PC check Full, 37 lines' has timed out after 15 minutes."
    text = logs(monkeypatch, [BUILD, WIN], text=log)
    assert [(p["job"], p["minutes"]) for p in mt.stopped_pieces(text)] == [(WIN["name"], "15")]
    text = logs(monkeypatch, [BUILD, WIN], text=log + "\nFAILED tests/test_cables.py::test_a - no")
    assert not mt.stopped_pieces(text) and mt.failing_names(text) == {"tests/test_cables.py"}


def test_a_checkout_that_fails_in_seconds_is_a_fault_not_a_slow_github(monkeypatch):
    j = dict(WIN, steps=[step("Checkout", "success", 9), step("Checkout, third try", "failure", 9)])
    text = logs(monkeypatch, [BUILD, j], text="error: invalid path 'fresing_render/data/aux.txt'")
    assert not mt.github_pieces(text) and "invalid path" in text
    assert mt.github_pieces(logs(monkeypatch, [BUILD, dict(j, steps=[step("Checkout, third try", "failure", 180)])]))


def test_no_machine_is_believed_only_when_the_build_job_shows_it(monkeypatch):
    quick = dict(BUILD, started_at="2026-12-29T00:00:20Z")
    assert not mt.github_pieces(logs(monkeypatch, [quick, WIN], text="x", said=[NEW]))
    assert not mt.github_pieces(logs(monkeypatch, [dict(BUILD, name="Make the zip"), WIN], text="x", said=[NEW]))
    assert f"\n    name: {W.BUILD_JOB}\n" in job("build")      # the name the wait looks for


@pytest.mark.parametrize("answer, words", [(None, "could not be read"), ("", "no build job in this run's list")])
def test_a_wait_that_saw_no_queued_job_does_not_say_no_machine(answer, words):
    def at(m):
        if answer is None:
            raise OSError("403")
        return answer, ""
    code, _, last = waits(at)
    assert code == 1 and words in last and W.NO_MACHINE not in last


def test_the_third_train_in_a_row_red_by_github_alone_is_the_last():
    text = f"{mt.GITHUB}Linux - test suite 15 | {mt.HUNG}"
    log = []
    for n, stop in ((1, False), (2, False), (3, True)):
        got = mt.judge(["0001"], set(), text, {}, {}, log, run_id=n)
        assert got["stop"] is stop and got["back"] == [] and got["again"] == ["0001"], n
        log.append("29 Dec 02:00 " + mt.red_words({"version": f"0.2.{n}", "tasks": ["0001"]}, n, mt.shown(set(), text))
                   + ": no test failed – tasks 0001 wait again in front")
    log.append(f"29 Dec 03:00 a step was started by hand: {mt.GOES_ON}")
    assert not mt.judge(["0001"], set(), text, {}, {}, log, run_id=4)["stop"]


def test_a_steps_own_limit_twice_is_said(monkeypatch):
    env = mt.Env()
    monkeypatch.setattr(env.cs, "_jobs", lambda *a, **k: [BUILD, WIN])
    monkeypatch.setattr(env.cs, "_log", lambda i: "##[error]The action 'Part p7: x' has timed out after 15 minutes.")
    monkeypatch.setattr(env.cs, "gh", lambda path: [])
    assert [p["before"] for p in mt.stopped_pieces(env.failed_logs({"id": 9, "run_attempt": 2}))] == [True]


def test_a_commit_that_asks_for_no_run_is_said_as_that(no_run, monkeypatch):
    monkeypatch.setattr(S, "on_github", lambda sha: True)
    monkeypatch.setattr(S, "_git", lambda *a: "words only [skip ci]\n")
    out = no_run()[2]
    assert "none will come" in out and "dispatches" not in out


def test_every_step_of_a_windows_piece_has_a_limit():
    """The job's own limit holds an hour of waiting: no step may lean on it."""
    body = job("windows")
    steps = body[body.index("steps: &windows_steps"):].split("\n      - ")[1:]
    loose = [s.split("\n")[0] for s in steps if "timeout-minutes:" not in s and not s.startswith("*checkout_")]
    assert loose == ["name: Start the clock"]


def test_red_prints_them(monkeypatch, capsys):
    monkeypatch.setattr(mt.Env, "failed_logs", lambda self, run: f"{mt.GITHUB}Linux - test suite 15 | {mt.HUNG}")
    monkeypatch.setattr(S, "gh", lambda path: {"id": 9})
    assert mt.main(["--red", "9"]) == 0
    out = capsys.readouterr().out
    assert "GitHub, not the task: Linux - test suite 15" in out and "Re-run failed jobs" in out


def test_the_train_runs_githubs_pieces_again_up_to_three_times(monkeypatch):
    env = SimpleNamespace(reruns=0, failed_logs=lambda run: f"{mt.GITHUB}Linux - test suite 15 | {mt.HUNG}")
    env.rerun_failed = lambda run: setattr(env, "reruns", env.reruns + 1) or True
    monkeypatch.setattr(mt, "_write_state", lambda *a, **k: (True, ""))
    t = {"version": "0.2.9", "tasks": ["0001"], "branch": "train/0.2.9", "sha": "a" * 40, "when": "29 Dec 02:00"}
    for n in range(mt.GITHUB_RERUNS):
        assert mt._red(env, {"riding": []}, dict(t, reruns=n), {"id": 9, "run_attempt": n + 1}, "29 Dec 02:00", lambda s: None) == 0
    assert env.reruns == mt.GITHUB_RERUNS == 3


def test_mains_run_too(monkeypatch):
    env = SimpleNamespace(reruns=0, failed_logs=lambda run: f"{mt.GITHUB}Linux - test suite 15 | {mt.HUNG}")
    env.rerun_failed = lambda run: setattr(env, "reruns", env.reruns + 1) or True
    monkeypatch.setattr(mt, "_main_run", lambda e, sha: ("red", {"id": 9, "run_attempt": 3}))
    assert mt._main_check(env, {}, "a" * 40, "29 Dec 02:00", lambda s: None) == 0 and env.reruns == 1


def test_the_planner_writes_the_steps_own_limit():
    import ci_layout as L
    assert all(set(json.loads(json.dumps(w))) >= {"work", "timeout"} for w in L.plan()["windows"])
