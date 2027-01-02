"""1051a – Queue during a full run. Real git branches and train steps, fake GitHub Actions."""

SECS = 109      # until a run has recorded it (task 1022)
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_merge_train import FakeEnv, commit, git, main_file, mt, queued, repo, three_tasks  # noqa: E402,F401


def train(env):
    return mt.read_train(main_file(env, mt.TRAIN))


def running(env, task="0601", message="feature [full run]", report=False):
    branch = f"task/{task}-x"
    git(env.cwd, "checkout", "-q", branch)
    sha = commit(env.cwd, {f"{task}.py": f"x = {env.next_id}\n"}, message)
    if report:
        commit(env.cwd, {f"tasks/{task}.md": "report\n"}, "report")
    git(env.cwd, "push", "-q", "origin", branch)
    return env.give_run(sha, branch, None, "in_progress")


@pytest.fixture
def ahead(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    run = running(env, report=True)
    assert mt.queue("0601", run["head_branch"], False, env=env, when_green=True) == 0
    return env, run


def test_pending_needs_both_switch_and_marker_and_all_the_normal_checks(repo, monkeypatch):
    import shared_lists
    env, out = FakeEnv(repo), []
    three_tasks(repo)
    lane = running(env, message="lane")
    branch = lane["head_branch"]
    assert mt.queue("0601", branch, False, env=env, when_green=True) == 1
    run = running(env)
    assert mt.queue("0601", branch, False, env=env) == 1
    run["status"] = "queued"

    def refused(task, no, expected, **kwargs):
        assert mt.queue(task, branch, no, env=env, log=out.append, when_green=True, **kwargs) == 1
        assert expected in out[-1] and not train(env)["waiting"]

    refused("0602", False, "changes/0602.md")
    refused("0601", True, "--no-version")
    refused("0601", False, "0602", also=["0602"])
    monkeypatch.setattr(shared_lists, "lost_by_hand", lambda *a: ["missing row"])
    refused("0601", False, "missing row")
    assert mt.queue("0601", branch, False, env=env, when_green=True, as_merged=True) == 0
    assert "waits for its run" in main_file(env, mt.TRAIN)


def test_second_rides_then_first_with_its_report(ahead):
    env, run = ahead
    env.again_n = 0
    first = train(env)["waiting"]
    assert first[0]["sha"] == run["head_sha"]
    assert mt.step(env) == 0 and not hasattr(env, "started")
    queued(env, "0602")
    assert mt.step(env, k=1) == 0
    st = train(env)
    assert st["waiting"] == first and st["train"]["tasks"] == ["0602"]
    env.give_run(st["train"]["sha"], st["train"]["branch"])
    assert mt.step(env) == 0 and train(env)["waiting"] == first
    run.update(status="completed", conclusion="success")
    assert mt.step(env) == 0
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and not st["waiting"]
    assert "waits for its run" not in mt.format_wait(st["riding"][0])
    env.give_run(st["train"]["sha"], st["train"]["branch"])
    assert mt.step(env) == 0 and main_file(env, "tasks/0601.md").strip() == "report"


@pytest.mark.parametrize("cause, words", [
    ("lane", "lane run"), ("red", "tests/test_a.py::test_bad"), ("gone", "branch task/0601-x is gone"),
    ("newer", "changed"), ("cancelled", "cancelled"), ("missing", "no longer on GitHub"),
    ("stuck", "within a day"), ("wrong run", "queued commit"), ("other branch", "queued branch"),
])
def test_unproven_never_rides(ahead, cause, words, monkeypatch):
    import ci_precheck as cp
    env, run = ahead
    if cause == "gone":
        git(env.cwd, "push", "-q", "origin", ":refs/heads/task/0601-x")
    elif cause == "newer":
        commit(env.cwd, {"tasks/0601.md": "changed after queue\n"}, "new report")
        git(env.cwd, "push", "-q", "origin", "task/0601-x")
    elif cause == "missing":
        env.runs.clear()
    elif cause == "stuck":
        env.clock = "16 Dec 01:01"
    else:
        run.update(status="completed", conclusion="success")
        if cause == "lane":
            jobs = [{"name": n, "conclusion": "success"} for n in (cp.BUILD_JOB, cp.VERDICT_JOB + " (lane run)")]
            monkeypatch.setattr(env.cs, "_jobs", lambda *a, **k: jobs)
            monkeypatch.setattr(env, "proven", mt.Env.proven.__get__(env))
        elif cause == "red":
            run["conclusion"] = "failure"
            env.logs = mt.stop_line("slow", "15", [], False) + "\nFAILED tests/test_a.py::test_bad - problem"
        elif cause == "cancelled":
            run["conclusion"] = "cancelled"
            env.logs = mt.stop_line("slow", "15", [], False)
        elif cause == "wrong run":
            run["head_sha"] = "a" * 40
        else:
            run["head_branch"] = "other"
    assert mt.step(env) == 0
    st = train(env)
    assert not st["train"] and not st["waiting"] and not env.reruns
    assert "0601 sent back" in st["log"][-1] and words in st["log"][-1]


@pytest.mark.parametrize("logs", [mt.stop_line("slow", "15", [], False), mt.GITHUB + "checkout | " + mt.HUNG])
def test_retry_once_even_if_github_still_shows_attempt_one(ahead, logs, monkeypatch):
    env, run = ahead
    env.logs = logs
    run.update(status="completed", conclusion="failure")
    monkeypatch.setattr(env, "rerun_failed", lambda r: env.reruns.append(r["id"]) or True)
    assert mt.step(env, dry=True) == 1 and not env.reruns
    assert mt.step(env) == 0 and train(env)["waiting"]
    assert mt.step(env) == 0 and env.reruns == [run["id"]]
    run.update(run_attempt=2, status="in_progress", conclusion=None)
    assert mt.step(env) == 0 and train(env)["waiting"]
    run.update(status="completed", conclusion="failure")
    assert mt.step(env) == 0 and env.reruns == [run["id"]]
    st = train(env)
    assert not st["train"] and not st["waiting"] and "failed" in st["log"][-1]


def test_no_answer_keeps_the_line_then_green_counts(ahead, monkeypatch):
    env, run = ahead
    env.again_n = 0
    before = train(env)

    def down(*a, **k):
        raise RuntimeError("HTTP 502")
    with monkeypatch.context() as m:
        m.setattr(env, "run", down)
        m.setattr(env.cs, "_jobs", down)
        assert mt.step(env) == 0 and env.started == [1] and train(env) == before
        assert "job count unknown" in "\n".join(mt.describe_train(mt.write_train(before), env=env))
    run.update(status="completed", conclusion="success")
    assert mt.step(env) == 0 and train(env)["train"]["tasks"] == ["0601"]


def test_cli_counts_every_page_for_waiting_runs_only(ahead, monkeypatch, capsys):
    env, run = ahead
    queued(env, "0602")
    calls = []

    def jobs(path):
        assert f"/runs/{run['id']}/jobs?" in path and "filter=latest" in path
        page = int(path.split("&page=")[1].split("&")[0])
        calls.append(page)
        rows = [{"status": "completed"}] * 156 + [{"status": "in_progress"}] * 12
        return {"total_count": len(rows), "jobs": rows[(page - 1) * 50:page * 50]}

    monkeypatch.setattr(env.cs, "gh", jobs)
    monkeypatch.setattr(mt, "Env", lambda: env)
    monkeypatch.setattr(mt, "main_lost_line", lambda env: "")
    monkeypatch.setattr(mt, "git", lambda *a, **k: None)  # --queued must not fetch the project's origin
    assert mt.main(["--queued"]) == 0
    assert "waits for its run, 12 of 168 jobs open" in capsys.readouterr().out
    assert sorted(calls) == [1, 2, 3, 4]


def test_one_path_with_spaces_cannot_pass_as_two_report_paths(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    run = running(env)
    commit(repo, {"TASKS.md tasks/extra.py": "unproven = True\n"}, "looks like a report")
    git(repo, "push", "-q", "origin", run["head_branch"])
    assert mt.queue("0601", run["head_branch"], False, env=env, when_green=True) == 1
    assert not train(env)["waiting"]


def test_two_lines_one_retry_even_if_github_never_starts_it(repo, monkeypatch):
    env = FakeEnv(repo)
    three_tasks(repo)
    run = running(env, "0603")
    for task in ("0603", "0604"):
        assert mt.queue(task, run["head_branch"], True, env=env, when_green=True) == 0
    run.update(status="completed", conclusion="failure")
    env.logs = mt.stop_line("slow", "15", [], False)
    monkeypatch.setattr(env, "rerun_failed", lambda r: env.reruns.append(r["id"]) or False)
    assert mt.step(env) == 0 and env.reruns == [run["id"]]
    env.clock = "15 Dec 01:21"
    assert mt.step(env) == 0 and not train(env)["waiting"] and "never started" in train(env)["log"][-1]


def test_replay_january_1_and_2(repo):
    """TRAIN.md through c80ccb751, Amsterdam times. Each old queue time is a known-green bound.
    The stand-in queues earlier, then supplies green at that bound. The 03:41 claim had already
    picked its riders when 1032 joined. The last three branches waited behind 1036g.
    Use small files, including the 1044b/1041e conflict, with the real build and landing steps.
    """
    env = FakeEnv(repo)
    runs, landed = {}, []
    no_version = {"1020k", "1032", "1040e", "1036g"}

    def begin(when, *tasks):
        env.clock = when
        for task in tasks:
            branch = f"task/{task}-x"
            git(repo, "checkout", "-qb", branch, "origin/main")
            path = "motion.py" if task in ("1044b", "1041e") else f"{task}.py"
            files = {path: f'task = "{task}"\n'}
            if task not in no_version:
                files[f"changes/{task}.md"] = f"# Feature {task}\n\n- A change.\n"
            sha = commit(repo, files, f"{task} [full run]")
            git(repo, "push", "-q", "origin", branch)
            runs[task] = env.give_run(sha, branch, None, "in_progress")
            assert mt.queue(task, branch, task in no_version, env=env, when_green=True) == 0
        assert mt.step(env) == 0 and not train(env)["train"]

    def green(when, task):
        env.clock = when
        runs[task].update(status="completed", conclusion="success")

    def start(when):
        env.clock = when
        assert mt.step(env) == 0
        t = train(env)["train"]
        assert t and all(runs[n]["conclusion"] == "success" for n in t["tasks"])
        env.give_run(t["sha"], t["branch"], None, "in_progress")

    def land(when):
        env.clock = when
        t = train(env)["train"]
        env.runs[t["sha"]].update(status="completed", conclusion="success")
        assert mt.step(env) == 0 and not train(env)["train"]
        assert env.is_ancestor(t["sha"], env.fetch_main())
        landed.append(t["tasks"])

    begin("1 Jan 03:30", "1020k", "1036c", "1032")
    green("1 Jan 03:39", "1020k")
    green("1 Jan 03:40", "1036c")
    start("1 Jan 03:41")
    green("1 Jan 03:41", "1032")
    land("1 Jan 04:15")
    start("1 Jan 04:16")
    land("1 Jan 04:48")
    for day, task, at, took, done in [
            ("1 Jan ", "1038a", "14:00", "14:02", "14:16"),
            ("1 Jan ", "1036e", "14:40", "14:42", "14:58"),
            ("1 Jan ", "1038b", "15:49", "15:51", "16:22"),
            ("1 Jan ", "1038c", "22:57", "22:58", "23:17"),
            ("2 Jan ", "1040e", "00:02", "00:04", "00:33")]:
        begin(day + at, task)
        green(day + at, task)
        start(day + took)
        land(day + done)
    begin("2 Jan 01:40", "1036g", "1044b", "1044a", "1041e")
    green("2 Jan 01:46", "1036g")
    start("2 Jan 01:48")
    green("2 Jan 01:58", "1044b")
    green("2 Jan 02:10", "1044a")
    green("2 Jan 02:15", "1041e")
    land("2 Jan 02:17")
    start("2 Jan 02:19")
    land("2 Jan 03:18")
    env.clock = "2 Jan 03:20"
    assert mt.step(env) == 0
    st = train(env)
    assert not st["train"] and not st["waiting"]
    assert "1041e sent back: a conflict with main" in st["log"][-1]
    assert landed == [["1020k", "1036c"], ["1032"], ["1038a"], ["1036e"], ["1038b"], ["1038c"],
                      ["1040e"], ["1036g"], ["1044b", "1044a"]]


def test_incomplete_answer_eventually_expires(ahead, monkeypatch):
    env, run = ahead
    monkeypatch.setattr(env, "run", lambda rid: {"id": int(rid)})
    assert mt.step(env) == 0 and train(env)["waiting"]
    env.clock = "16 Dec 01:01"
    assert mt.step(env) == 0 and not train(env)["waiting"]
    assert "could not be checked" in train(env)["log"][-1]


def test_run_id_containing_404_does_not_turn_an_outage_into_a_missing_run(monkeypatch):
    env = mt.Env()

    def down(path):
        raise RuntimeError(f"gh api {path}: HTTP 502")

    monkeypatch.setattr(env.cs, "gh", down)
    with pytest.raises(mt.Later):
        env.run("14042")


def test_cli_when_green_needs_queue_and_forwards_the_switch(monkeypatch):
    from types import SimpleNamespace
    with pytest.raises(SystemExit) as exc:
        mt.main(["--when-green"])
    assert exc.value.code == 2
    calls = []
    monkeypatch.setattr(mt, "git", lambda *a: SimpleNamespace(stdout="task/0603-x\n"))
    monkeypatch.setattr(mt, "queue", lambda *a, **k: calls.append((a, k)) or 0)
    assert mt.main(["--queue", "--when-green", "--no-version"]) == 0
    assert calls == [(("0603", "task/0603-x", True), {"when_green": True, "as_merged": False, "also": []})]
