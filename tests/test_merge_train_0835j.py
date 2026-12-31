"""Task 0835j: the merge train tries again by itself (review 0829c, findings 26 and 27, and the evening of 22 Dec 2026).

- main moved while the train took its claim or landed: once more in the same step; a step that got nowhere starts the
  next one itself, at most ``WAKES`` times in a row.
- a piece GitHub stopped at its time limit ("cancelled" / "timed_out") is read, named and run once more; no halving.
- a test that fails on trains with no task in common: main or the test, not the tasks – they wait again in front."""

import datetime as dt
import os
import re
import subprocess
import sys
import textwrap

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ci_status as cs  # noqa: E402
import merge_train as mt  # noqa: E402
from test_merge_train import FakeEnv, commit, git, main_file, repo, three_tasks  # noqa: E402,F401
from test_merge_train_breaker import FaithfulEnv, queue_all, silent, train  # noqa: E402


def lead_pushes(r, files, name="lead"):
    """Somebody else's push to main, from another clone."""
    o = os.path.join(os.path.dirname(r), name)
    if not os.path.exists(o):
        git(os.path.dirname(r), "clone", "-q", git(r, "remote", "get-url", "origin"), o)
        git(o, "config", "user.email", "l@l")
        git(o, "config", "user.name", "l")
    git(o, "fetch", "-q", "origin")
    git(o, "checkout", "-q", "-B", "main", "origin/main")
    commit(o, files, "a push of somebody else")
    git(o, "push", "-q", "origin", "main")


def before_each_claim(env, monkeypatch, push, times):
    """``push(n)`` lands on main just before the train's n-th claim push, ``times`` times."""
    real, n = env.push_main, []

    def first(files, message):
        if message.endswith(" claim") and len(n) < times:
            n.append(1)
            push(len(n))
        return real(files, message)
    monkeypatch.setattr(env, "push_main", first)
    return n


# ------------------------------------------------------------------------------------------ 1: main moved

@pytest.fixture
def builds(monkeypatch):
    real, n = mt.build, []
    monkeypatch.setattr(mt, "build", lambda *a, **k: n.append(1) or real(*a, **k))
    return n


def ready(repo, *tasks):
    env = FaithfulEnv(repo)
    three_tasks(repo)
    queue_all(env, *tasks, no_version=("0603",))
    return env


def test_a_lost_race_for_the_claim_is_run_again_in_the_same_step(repo, monkeypatch, builds):
    """22 Dec 12:46, 10:06 and 21:38: a task-list push beat the claim and the step ended red."""
    env = ready(repo, "0601", "0602")
    before_each_claim(env, monkeypatch, lambda n: lead_pushes(repo, {"tasks/lead.md": f"{n}\n"}), 3)
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    assert st["train"]["tasks"] == ["0601", "0602"] and builds == [1]            # not built again: only the list moved
    assert main_file(env, "tasks/lead.md") == "3" and env.paused > 0
    env.give_run(st["train"]["sha"], st["train"]["branch"])
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1]
    assert main_file(env, "tasks/lead.md") == "3"


def test_code_that_came_to_main_meanwhile_builds_the_train_again(repo, monkeypatch, builds):
    env = ready(repo, "0601")
    before_each_claim(env, monkeypatch, lambda n: lead_pushes(repo, {"fresing_render/z.py": f"Z = {n}\n"}), 1)
    out = []
    assert mt.step(env, log=out.append) == 0, out
    t = train(env)["train"]
    assert builds == [1, 1] and git(repo, "show", f"{t['sha']}:fresing_render/z.py") == "Z = 1"
    assert any("new code (fresing_render/z.py)" in x for x in out)


def test_a_claim_taken_meanwhile_is_never_written_over(repo, monkeypatch, builds):
    env = ready(repo, "0601")
    now = cs._hm(cs.amsterdam(dt.datetime.now(dt.timezone.utc)))
    line = f"0.2.545 · task 0699 · task/0699-x · claimed {now}"
    before_each_claim(env, monkeypatch, lambda n: lead_pushes(
        repo, {cs.MERGING: cs.write_claim(main_file(env, cs.MERGING), line)}), 1)
    out = []
    assert mt.step(env, log=out.append) == 0 and "held by task 0699" in out[-1], out
    assert train(env)["train"] is None and cs.read_claim(main_file(env, cs.MERGING))["task"] == "0699"


def test_a_rider_that_queued_a_newer_commit_meanwhile_rides_with_that_one(repo, monkeypatch, builds):
    env = ready(repo, "0601")
    git(repo, "checkout", "-q", "task/0601-x")
    fix = commit(repo, {"fresing_render/fix.py": "F = 1\n"}, "a fix")
    git(repo, "push", "-q", "origin", "task/0601-x:refs/heads/later")
    git(repo, "checkout", "-q", "--detach", "origin/main")

    def requeue(n):
        git(repo, "push", "-q", "origin", f"{fix}:refs/heads/task/0601-x")
        run = env.give_run(fix, "task/0601-x")
        st = mt.read_train(main_file(env, mt.TRAIN))
        st["waiting"][0].update(sha=fix, run=str(run["id"]))
        lead_pushes(repo, {mt.TRAIN: mt.write_train(st)})
    before_each_claim(env, monkeypatch, requeue, 1)
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    assert env.is_ancestor(fix, st["train"]["sha"]) and st["riding"][0]["sha"] == fix and st["waiting"] == []


def test_a_push_whose_answer_was_lost_is_not_a_lost_race(repo, monkeypatch, builds):
    env = ready(repo, "0601")
    real, n = env.push_main, []

    def lost_answer(files, message):
        ok, err = real(files, message)
        n.append(1)
        return (False, "the connection was reset") if len(n) == 1 else (ok, err)
    monkeypatch.setattr(env, "push_main", lost_answer)
    out = []
    assert mt.step(env, log=out.append) == 0, out
    t = train(env)["train"]
    assert n == [1] and git(repo, "ls-remote", "origin", f"refs/heads/{t['branch']}").split()[0] == t["sha"]


def test_a_race_lost_every_time_starts_the_next_step_itself_a_few_times(repo, monkeypatch, builds):
    env = ready(repo, "0601")
    env.again_n = 0
    before_each_claim(env, monkeypatch, lambda n: lead_pushes(repo, {"tasks/lead.md": f"{n}\n"}), 10**6)
    before, out = train(env)["waiting"], []
    assert mt.step(env, log=out.append) == 0, out                 # not red: the next step is on its way
    assert env.started == [1] and "started by the train itself (1 of at most 5" in out[-1]
    assert len(builds) == mt.BUILDS and train(env)["waiting"] == before
    env.again_n = mt.WAKES                                        # and it ends: red, with the words for a person
    assert mt.step(env, log=out.append) == 1 and env.started == [1] and "Run workflow" in out[-1]


def test_a_step_that_could_not_reach_github_starts_the_next_one(repo, monkeypatch):
    env = ready(repo, "0601")
    env.again_n = 1

    def down(*a):
        raise mt.Later("HTTP 502")
    monkeypatch.setattr(mt, "_start", down)
    out = []
    assert mt.step(env, log=out.append) == 0 and env.started == [2] and env.paused >= 30
    monkeypatch.setattr(env, "start_step", lambda n: False)
    assert mt.step(env, log=out.append) == 1 and "could not be started" in out[-1]
    env.again_n = None                                            # on a chat machine nothing is started
    assert mt.step(env, log=out.append) == 0 and env.started == [2]


def test_a_step_that_stops_on_an_error_is_red_and_wakes_the_next_one(repo, monkeypatch):
    env = ready(repo, "0601")
    monkeypatch.setattr(mt, "_start", lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):                        # on a chat machine: the error itself
        mt.step(env, log=silent)
    env.again_n, out = 0, []
    assert mt.step(env, log=out.append) == 1 and env.started == [1] and any("ZeroDivisionError" in x for x in out)


def test_steps_with_nothing_to_do_start_nothing(repo):
    env = FakeEnv(repo)
    env.again_n = 0
    assert mt.step(env, log=silent) == 0 and not hasattr(env, "started")
    three_tasks(repo)
    queue_all(env, "0601")
    assert mt.step(env, log=silent) == 0
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"], conclusion=None, status="in_progress")
    assert mt.step(env, log=silent) == 0 and not hasattr(env, "started")


def test_the_real_env_starts_the_workflow_by_hand_with_its_count(monkeypatch):
    env, asked = mt.Env(), []
    monkeypatch.setattr(mt.subprocess, "run", lambda cmd, **k: asked.append(cmd) or
                        subprocess.CompletedProcess(cmd, 0, "", ""))
    assert env.start_step(3)
    assert asked[0][-6:] == ["-f", "ref=main", "-F", "inputs[dry]=false", "-f", "inputs[again]=3"]
    assert asked[0][4].endswith("/actions/workflows/merge-train.yml/dispatches")
    monkeypatch.delenv("TRAIN_AGAIN", raising=False)
    assert env.again() is None
    monkeypatch.setenv("TRAIN_AGAIN", "2")
    assert env.again() == 2


@pytest.mark.skipif(os.name == "nt", reason="the workflow's shell is bash")
def test_the_workflow_tells_a_persons_step_from_the_trains_own(tmp_path):
    wf = open(os.path.join(ROOT, ".github", "workflows", "merge-train.yml"), encoding="utf-8").read()
    assert re.search(r'\n      again:\n.*\n        type: string\n        default: "0"\n', wf)
    step = wf[wf.index("- name: One train step"):]
    assert "TRAIN_AGAIN: ${{ inputs.again || '0' }}" in step
    script = re.sub(r"\$\{\{.*?\}\}", "x", textwrap.dedent(step[step.index("run: |\n") + 7:]))
    (tmp_path / "python3").write_text('#!/bin/sh\necho "$@" >> "$SAID"\n')
    (tmp_path / "git").write_text("#!/bin/sh\n")
    for f in ("python3", "git"):
        (tmp_path / f).chmod(0o755)

    def says(**env):
        said = tmp_path / "said"
        said.write_text("")
        subprocess.run(["bash", "-e", "-c", script], check=True, capture_output=True, cwd=tmp_path, env={
            "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "SAID": str(said), "K": "6", "BUILDS": "1", "DRY": "",
            "BRANCHES": "", "GITHUB_STEP_SUMMARY": str(tmp_path / "sum"), "GITHUB_SERVER_URL": "h",
            "GITHUB_REPOSITORY": "r", "GITHUB_RUN_ID": "1", **env})
        return said.read_text().splitlines()[0]
    assert "--by-hand" in says(TRIGGER="workflow_dispatch", TRAIN_AGAIN="0")
    assert "--by-hand" not in says(TRIGGER="workflow_dispatch", TRAIN_AGAIN="1")
    assert "--by-hand" not in says(TRIGGER="push", TRAIN_AGAIN="0")
    assert "--dry" in says(TRIGGER="workflow_dispatch", TRAIN_AGAIN="0", DRY="1")


# ------------------------------------------------------------------------------------ 2: a stopped piece

DUMP = ("......                                    [ 40%]\n"
        "Timeout (0:06:22.393312)!\nThread 0x00007fd04bfff6c0 (most recent call first):\n"
        '  File "/w/fresing_render/blender/lesson.py", line 341 in run\n'
        '  File "/w/tests/test_review_motions.py", line 446 in test_no_false_alarm\n')
LIMIT = [{"annotation_level": "failure", "title": "", "message": "The job has exceeded the maximum execution time of 15m0s"}]


def real_env(monkeypatch, jobs, logs, notes=None, earlier=()):
    env = mt.Env()
    monkeypatch.setattr(env.cs, "_jobs", lambda gh, i, latest: list(earlier) if str(i).endswith("/attempts/1") else list(jobs))
    monkeypatch.setattr(env.cs, "_log", lambda i: logs[i])
    monkeypatch.setattr(env.cs, "gh", lambda path: (notes or {}).get(int(path.split("/")[-2]), []))
    return env


@pytest.mark.parametrize("how", ["cancelled", "timed_out"])
def test_a_stopped_piece_is_read_and_named(monkeypatch, how):
    jobs = [{"id": 1, "name": "Linux - test suite 58", "conclusion": how, "run_attempt": 1},
            {"id": 2, "name": "Tests - verdict", "conclusion": "failure", "run_attempt": 1},
            {"id": 3, "name": "Linux - real assets pack", "conclusion": "skipped", "run_attempt": 1}]
    env = real_env(monkeypatch, jobs, {1: DUMP}, {1: LIMIT})
    text = env.failed_logs({"id": 5, "run_attempt": 1})
    assert mt.stopped_pieces(text) == [{"job": "Linux - test suite 58", "minutes": "15",
                                        "tests": ["tests/test_review_motions.py"], "before": False}]
    assert mt.failing_names(text) == set()                       # the threads' places blame no file
    assert mt.shown(set(), text) == "Linux - test suite 58 stopped at its 15 minutes in tests/test_review_motions.py"


def test_a_piece_stopped_in_an_earlier_attempt_too_is_said(monkeypatch):
    jobs = [{"id": 1, "name": "Linux - test suite 58", "conclusion": "cancelled", "run_attempt": 2},
            {"id": 4, "name": "Linux - test suite 9", "conclusion": "cancelled", "run_attempt": 2}]
    earlier = [{"id": 7, "name": "Linux - test suite 58", "conclusion": "cancelled", "run_attempt": 1},
               {"id": 8, "name": "Linux - test suite 9", "conclusion": "failure", "run_attempt": 1}]
    env = real_env(monkeypatch, jobs, {1: "", 4: "(log not available: 404)"}, earlier=earlier)
    got = mt.stopped_pieces(env.failed_logs({"id": 5, "run_attempt": 2}))
    assert [(p["job"][-2:].strip(), p["before"]) for p in got] == [("58", True), ("9", False)]
    assert "stopped before its end twice" in mt.stop_words(got[0])


def test_a_stopped_piece_that_had_failed_already_names_its_test(monkeypatch):
    jobs = [{"id": 1, "name": "Linux - test suite 7", "conclusion": "cancelled"}]
    env = real_env(monkeypatch, jobs, {1: DUMP + "==================== short test summary ====\n"
                                       "FAILED tests/test_cables.py::test_slow - Timeout\n"})
    assert mt.failing_names(env.failed_logs({"id": 5})) == {"tests/test_cables.py"}


def test_a_real_app_piece_stopped_names_the_test_it_was_in():
    log = "== installing the extension\n== installed in 9 s\n== Sea: a\n== Sea: a: PASS - 3/3 (9 s)\n== Real app: weld x\n"
    assert mt.stood_in(log) == ["realapp:Real app: weld x"]
    assert mt.stood_in(log + "== Real app: weld x: FAIL - 1/3 (9 s)\n") == []


def test_a_cancelled_run_reads_only_a_few_logs(monkeypatch):
    jobs = [{"id": i, "name": f"Linux - test suite {i}", "conclusion": "cancelled"} for i in range(1, 151)]
    read = []

    class Logs(dict):
        def __missing__(self, i):
            read.append(i)
            return ""
    env = real_env(monkeypatch, jobs, Logs())
    text = env.failed_logs({"id": 5})
    assert len(read) == mt.STOP_READ and len(mt.stopped_pieces(text)) == 150
    assert mt.shown(set(), text).endswith("147 more pieces stopped")


def red(env, logs, attempt=1):
    t = train(env)["train"]
    run = env.give_run(t["sha"], t["branch"], conclusion="failure")
    run["run_attempt"] = attempt
    env.logs = logs
    return run


def picks(monkeypatch, **by_file):
    """tests_of: the tests a lane run of the task that owns fresing_render/<x>.py picks."""
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {
        x for k, v in by_file.items() if f"fresing_render/{k}.py" in files for x in v} or {"tests/test_own.py"})


def stop(tests="", before=False, job="Linux - test suite 58"):
    return mt.stop_line(job, "15", tests.split(), before)


def test_a_stopped_piece_is_run_once_more_and_never_halves_the_train(repo, monkeypatch):
    env = ready(repo, "0601", "0602")
    picks(monkeypatch)
    mt.step(env, log=silent)
    run = red(env, stop())
    out = []
    assert mt.step(env, log=out.append) == 0 and env.reruns == [run["id"]]
    assert "Linux - test suite 58 stopped at its 15 minutes" in out[-1]
    env.logs = stop(before=True)                                  # stopped again: once more (task 1022), then not halved
    assert mt.step(env, log=out.append) == 0 and env.reruns == [run["id"]] * 2 and train(env)["train"]
    assert mt.step(env, log=out.append) == 0 and env.reruns == [run["id"]] * 2
    st = train(env)
    assert st["train"] is None and st["hold"] is None and [e["task"] for e in st["waiting"]] == ["0601", "0602"]
    assert "no test failed – tasks 0601, 0602 wait again in front" in st["log"][-1]
    # task 1022: the next trains stopped too – still nobody goes back and none is halved; the third in a row: a person looks
    for n in (2, 3):
        assert not st["main_red"]
        mt.step(env, log=silent)
        red(env, stop(before=True), attempt=3)
        mt.step(env, log=silent)
        st = train(env)
        assert st["hold"] is None and [e["task"] for e in st["waiting"]] == ["0601", "0602"], n
    assert st["main_red"] and "NO NEW TRAIN, the 3rd in a row" in st["log"][-1] and "at the pieces named here" in st["log"][-1]


def test_a_piece_first_stopped_in_the_re_run_of_a_failure_is_run_once_more(repo, monkeypatch):
    env = ready(repo, "0601")
    picks(monkeypatch)
    mt.step(env, log=silent)
    red(env, "FAILED tests/test_x.py::t\n")
    mt.step(env, log=silent)
    env.logs = stop()
    mt.step(env, log=silent)
    assert len(env.reruns) == 2 and train(env)["train"]["reruns"] == 2
    env.logs = stop(job="Linux - test suite 9")                   # and that is all
    mt.step(env, log=silent)
    assert len(env.reruns) == 2 and train(env)["train"] is None


def test_a_piece_stopped_in_a_tasks_own_test_sends_nobody_back(repo, monkeypatch):
    """Task 1022: where a slow machine stood is no proof. A test that hangs fails, by its name (tools/ci_rest.py)."""
    env = ready(repo, "0601", "0602")
    picks(monkeypatch, b=["tests/test_b.py"])
    mt.step(env, log=silent)
    red(env, stop("tests/test_b.py", before=True), attempt=3)
    mt.step(env, log=silent)
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0601", "0602"] and st["hold"] is None
    assert "stopped at its 15 minutes twice in tests/test_b.py" in st["log"][-1] and "sent back" not in st["log"][-1]
    mt.step(env, log=silent)
    red(env, "FAILED tests/test_b.py::test_b - did not end in 9 min (it hangs)\n" + stop("tests/test_c.py"), attempt=2)
    mt.step(env, log=silent)                                      # a real fault beside a slow piece: the fault counts
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0601"] and "task 0602 sent back" in st["log"][-1]


def test_three_trains_in_a_row_stopped_in_the_same_test_look_for_the_task():
    """Task 1022: nine tries on nine machines, always in one test, always with 0602: that is no slow machine."""
    log = [f"- 30 Dec 1{n}:00 " + mt.red_words({"version": f"0.2.{n}", "tasks": ["0601", "0602"]}, n,
                                               mt.shown(set(), stop("tests/test_b.py", True))) + ": no test failed" for n in (1, 2)]
    tests = {"0601": {"tests/test_a.py"}, "0602": {"tests/test_b.py"}}
    ask = lambda where, batch, history: mt.judge(batch, set(), stop(where, True), tests, {}, history, "9")  # noqa: E731
    got = ask("tests/test_b.py", ["0601", "0602"], log)
    assert got["back"] == ["0602"] and got["again"] == ["0601"] and not got["stop"]
    for where, batch in (("tests/test_c.py", ["0601", "0602"]), ("tests/test_b.py", ["0603"]), ("", ["0601", "0602"])):
        got = ask(where, batch, log)
        assert got["stop"] and not got["back"] and got["hold"] is None, where
    assert not ask("tests/test_b.py", ["0601", "0602"], log[:1])["stop"]
    landed = log + ["- 30 Dec 13:00 train 0.2.3 landed on main: tasks 0604 (abc)"]
    assert ask("tests/test_b.py", ["0601", "0602"], landed)["back"] == []


@pytest.mark.parametrize("name, log", [("Windows - install p3", "== Windows p3: FAIL - cables.lay: the cable is broken\n"),
                                       ("Linux - build the installer", "SyntaxError: x\n##[error]Process completed with exit code 1.\n"),
                                       ("Linux - test suite 5", ""), ("Linux - test suite 5", mt.UNREAD + ": HTTP 500)")])
def test_a_slow_piece_hides_no_failure_beside_it(monkeypatch, name, log):
    """Task 1022, found by an independent tester: only when nothing else is red do the tasks simply wait again."""
    env = real_env(monkeypatch, [{"id": 1, "name": "Linux - test suite rest 1", "conclusion": "failure"},
                                 {"id": 2, "name": name, "conclusion": "failure"}],
                   {1: "OUT OF TIME tests/test_long.py - 12 min, in tests/test_long.py::t\n", 2: log})
    text = env.failed_logs({"id": 5, "run_attempt": 1})
    assert mt.stopped_pieces(text) and not mt.only_stopped(text)
    both = mt.judge(["0601", "0602"], mt.failing_names(text), text, {}, {}, [], "9")
    env = real_env(monkeypatch, [{"id": 2, "name": name, "conclusion": "failure"}], {2: log})
    alone = env.failed_logs({"id": 5, "run_attempt": 1})
    assert both == mt.judge(["0601", "0602"], mt.failing_names(alone), alone, {}, {}, [], "9") and both["hold"]


def test_a_new_piece_without_time_is_a_stopped_piece_not_a_failure(monkeypatch):
    log = ("2026-12-30T18:00:00.1234567Z RED tests/test_long.py 700.0 s, 800.0 s of processor\n"
           "2026-12-30T18:00:00.1234567Z OUT OF TIME tests/test_long.py - 12 min, in tests/test_long.py::test_x\n")
    jobs = [{"id": 1, "name": "Linux - test suite rest 1", "conclusion": "failure", "run_attempt": 1},
            {"id": 2, "name": "Linux - real app rest2", "conclusion": "failure", "run_attempt": 1}]
    env = real_env(monkeypatch, jobs, {1: log, 2: "OUT OF TIME pccheck#1 - 12 min, in a.one\n"})
    text = env.failed_logs({"id": 5, "run_attempt": 1})
    assert [(p["job"][-6:], p["tests"]) for p in mt.stopped_pieces(text)] == [
        ("rest 1", ["tests/test_long.py"]), (" rest2", ["realapp:pccheck"])] and mt.failing_names(text) == set()
    env = real_env(monkeypatch, jobs[:1], {1: log + "FAILED tests/test_b.py::t - x\n"})       # and a real one in it
    text = env.failed_logs({"id": 5, "run_attempt": 1})
    assert mt.failing_names(text) == {"tests/test_b.py"} and mt.stopped_pieces(text) == []


# ------------------------------------------------------------------------ 3: main or the test, not the tasks

CRASH = "== Real app: crash start: FAIL - 15/16 passed (75 s)\n"


def test_the_evening_of_22_december_sends_nobody_away_twice(repo, monkeypatch):
    """0813 rode alone and went back for crashstart; then 0732 + 0824 failed on the same test: main or the test."""
    env = ready(repo, "0601", "0602", "0603")
    picks(monkeypatch)
    mt.step(env, k=1, log=silent)
    assert train(env)["train"]["tasks"] == ["0601"]
    red(env, CRASH, attempt=2)
    mt.step(env, log=silent)
    st = train(env)
    assert "task 0601 sent back: train 0.2.545 (tasks 0601) red in run" in st["log"][-1]    # one train proves nothing
    mt.step(env, log=silent)
    assert train(env)["train"]["tasks"] == ["0602", "0603"]
    red(env, CRASH, attempt=2)
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0602", "0603"] and st["hold"] is None and st["main_red"] is None
    assert mt.LOOKS in st["log"][-1] and "failed with task(s) 0601 on board too" in st["log"][-1]
    assert not any(f"task {t} sent back" in x for t in ("0602", "0603") for x in st["log"])
    assert cs.read_claim(main_file(env, cs.MERGING)) is None
    mt.step(env, log=out.append)                                  # they ride again, and this time it passes
    t = train(env)["train"]
    assert t["tasks"] == ["0602", "0603"]
    env.give_run(t["sha"], t["branch"])
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1]


def failed_thrice(repo, monkeypatch):
    env = ready(repo, "0601", "0602")
    picks(monkeypatch)
    for k in (1, 6, 6):
        mt.step(env, k=k, log=silent)
        run = red(env, "FAILED tests/test_broken_on_main.py::t - x\n", attempt=2)
        mt.step(env, log=silent)
    return env, run


def test_a_test_broken_on_main_stops_the_trains_instead_of_going_round(repo, monkeypatch):
    env, run = failed_thrice(repo, monkeypatch)
    st = train(env)
    assert st["main_red"]["run"] == str(run["id"]) and [e["task"] for e in st["waiting"]] == ["0602"]
    assert "NO NEW TRAIN until main has new code" in st["log"][-1]
    said = "\n".join(mt.describe_train(main_file(env, mt.TRAIN)))
    assert "NO NEW TRAIN: a test failed" in said and "Run workflow" in said
    main_run = env.give_run(git(repo, "rev-parse", "origin/main"), "main")       # main's own run is green: no proof
    assert main_run["conclusion"] == "success"
    lead_pushes(repo, {"TASKS.md": "lead\n", "CLAUDE.md": "words\n"})
    out, n = [], len(st["log"])
    for _ in range(3):
        assert mt.step(env, log=out.append) == 0 and "No new train" in out[-1], out
    assert train(env)["train"] is None and len(train(env)["log"]) == n
    lead_pushes(repo, {"fresing_render/mended.py": "M = 1\n"})                   # the fix, by the claim path
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    assert st["train"]["tasks"] == ["0602"] and st["main_red"] is None and "the train goes on" in st["log"][-1]


def test_a_person_can_let_the_train_go_and_then_the_tasks_are_judged(repo, monkeypatch):
    """The other reading: 0601 and 0602 each broke the same test. The stop must not hold the line for ever."""
    env, _ = failed_thrice(repo, monkeypatch)
    out = []
    assert mt.step(env, log=out.append, by_hand=True) == 0 and train(env)["train"]["tasks"] == ["0602"], out
    red(env, "FAILED tests/test_broken_on_main.py::t - x\n", attempt=2)
    mt.step(env, log=silent)
    st = train(env)
    assert st["waiting"] == [] and "task 0602 sent back" in st["log"][-1] and st["main_red"] is None


def test_an_older_sessions_queue_keeps_the_mark(repo, monkeypatch):
    """A session's checkout from before 0835j writes tasks/TRAIN.md again: run and time of the mark must survive it."""
    env, run = failed_thrice(repo, monkeypatch)
    text = main_file(env, mt.TRAIN)
    old = mt.read_train(text)
    line = next(x for x in text.splitlines() if x.startswith("main red: "))
    assert mt.MAIN_RED_LINE.match(line).groupdict() == old["main_red"]
    assert mt.read_train(mt.write_train(old)) == old and mt._any_tasks_mark(old)


H = "- 22 Dec 22:03 "
NONE = {"1": set(), "2": set(), "3": set()}


def told(tasks, names, run=7, more=""):
    return f"{H}train 0.2.638 (tasks {tasks}) red in run {run} ({names}){more}"


def test_judge_needs_trains_without_a_task_in_common():
    x = "FAILED tests/test_a.py::t - x\n"
    ask = lambda batch, hist, log=x: mt.judge(batch, mt.failing_names(log), log, {t: {"q"} for t in batch},
                                              {t: set() for t in batch}, hist, run_id=9)
    assert ask(["0002"], [told("0001", "tests/test_a.py::t")])["looks"] == ["tests/test_a.py::t"]
    # the task that rode both may be the one; another test of the file is another test; the run itself is no witness
    assert ask(["0002", "0003"], [told("0001, 0002", "tests/test_a.py::t")])["looks"] == []
    assert ask(["0002"], [told("0001", "tests/test_a.py::other")])["back"] == ["0002"]
    assert ask(["0002"], [told("0001", "tests/test_a.py::t", run=9)])["back"] == ["0002"]
    # an old line without the tasks on board, and a landed train, are no witnesses
    assert ask(["0002"], [f"{H}task 0001 sent back: train 0.2.1 red in run 7 (tests/test_a.py::t) – fix",
                          f"{H}train 0.2.1 landed on main: tasks 0001 (abc)"])["back"] == ["0002"]
    # a log that names only the file (annotations) still counts
    assert ask(["0002"], [told("0001", "tests/test_a.py")])["looks"]


def test_judge_keeps_a_tasks_own_fault_apart_from_mains():
    log = "FAILED tests/test_a.py::t - x\nFAILED tests/test_b.py::own - x\n"
    res = mt.judge(["0002", "0003"], mt.failing_names(log), log, {"0002": {"tests/test_b.py"}, "0003": {"q"}},
                   {"0002": set(), "0003": set()}, [told("0001", "tests/test_a.py::t")], run_id=9)
    assert res["back"] == ["0002"] and res["again"] == ["0003"] and res["looks"] == ["tests/test_a.py::t"]


def test_the_pc_check_is_many_tests_not_one():
    log = "== PC check, Full: FAIL - 3/4 passed; scene.props: no person (9 s)\n"
    failing = {"realapp:pccheck"}
    assert mt.failing_tests(failing, log) == ["realapp:pccheck:scene.props"]
    ask = lambda names: mt.judge(["0002"], failing, log, {"0002": set()}, {"0002": set()}, [told("0001", names)])
    assert ask("realapp:pccheck:scene.sea")["looks"] == []
    assert ask("realapp:pccheck:scene.props")["looks"] == ["realapp:pccheck:scene.props"]


def test_the_log_lines_are_read_back_as_written():
    t = {"version": "no version", "tasks": ["0585d3", "0601"]}
    names = "realapp:switch, tests/test_a.py::t, Linux - test suite 5 stopped at its 15 minutes in tests/test_c.py"
    for tail in (" – fix, push", ", no single task named: x", f": {mt.LOOKS} (a) – tasks 1", ""):
        reds, _ = mt.red_history([H + mt.red_words(t, 12, names) + tail])
        assert reds == [{"run": "12", "tasks": {"0585d3", "0601"}, "tests": {"realapp:switch", "tests/test_a.py::t"},
                         "more": False, "stuck": {"tests/test_c.py"}, "looks": mt.LOOKS in tail, "github": False,
                         "at": 0}], tail


# ------------------------------------------------------------- what the independent tester's faults led to

def test_a_task_whose_run_is_gone_goes_back_and_does_not_hold_the_line(repo):
    env = ready(repo, "0601", "0602")
    del env.runs[train(env)["waiting"][0]["sha"]]
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    assert st["train"]["tasks"] == ["0602"] and "task 0601 sent back: its run" in "".join(st["log"])


def test_a_first_task_github_was_not_asked_about_wakes_the_next_step(repo, monkeypatch):
    env = ready(repo, "0601")
    env.again_n = 0

    def down(run_id):
        raise mt.Later("HTTP 502")
    monkeypatch.setattr(env, "run", down)
    assert mt.step(env, log=silent) == 0 and env.started == [1] and train(env)["waiting"]


def test_a_refused_train_branch_is_tried_again_after_an_hour_or_by_hand(repo, monkeypatch):
    env = ready(repo, "0601")
    real = env.push_branch
    monkeypatch.setattr(env, "push_branch", lambda sha, b: (False, "refused"))
    for _ in range(7):
        mt.step(env, log=silent)
    out = []
    assert mt.step(env, log=out.append) == 0 and "refused the train's branch 3 times in a row" in out[-1]
    monkeypatch.setattr(env, "push_branch", real)
    assert mt.step(env, log=silent) == 0 and train(env)["train"] is None              # not yet
    env.clock = "15 Dec 02:01"
    assert mt.step(env, log=silent) == 0 and train(env)["train"]["tasks"] == ["0601"]


def test_a_log_line_names_tests_before_the_files_a_traceback_runs_through():
    log = "FAILED tests/test_z.py::t - x\n" + "".join(f'  File "/w/fresing_render/core/m{i}.py", line 1, in f\n' for i in range(9))
    names = mt.shown(mt.failing_names(log), log)
    assert names.startswith("tests/test_z.py::t, fresing_render/core/m0.py") and names.count(", ") == mt.SHOWN - 1


def test_a_shortened_line_counts_only_when_most_of_its_tests_failed_now_too():
    five = [f"tests/test_a.py::t{i}" for i in range(5)]
    hist = [told("0001", ", ".join(five) + ", 3 " + mt.MORE_TESTS)]

    def ask(names):
        log = "".join(f"FAILED {x} - y\n" for x in names)
        return mt.judge(["0002"], mt.failing_names(log), log, {"0002": {"q"}}, {"0002": set()}, hist, run_id=9)["looks"]
    assert ask(five + ["tests/test_b.py::u"]) == five + ["tests/test_b.py::u"]
    assert ask(five[:2] + ["tests/test_b.py::u"]) == five[:2]
