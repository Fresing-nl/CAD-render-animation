"""Task 0584e, the independent tester ("breaker"): tries to break the three rules task 0584e added to
tools/merge_train.py, from their spec –

- M1: a session pushes its report (task list only) to its own branch, THEN runs --queue; the train merges the branch's
  head as it is when the train starts (main gets the report and the "done" row), the queued line names the green commit.
- M2: before a NEW train the step looks at main's newest Tests run (walking back over task-list-only commits): red ->
  failed jobs re-run once, no train; red after the re-run -> no new train, ONE log line per red run, a "main red" mark;
  main green (or a new commit with a green or going run) -> the mark goes, the train starts. A riding train still rides.
- Passenger rule: a task (not the first) whose merge conflicts with an earlier passenger but merges cleanly with main
  alone waits at its place with "waits for the next train"; one that conflicts with main is sent back.

Tests named ``test_fault_*`` show a fault (they fail on the branch as written); ``test_held_*`` are what held.
Same small repositories and fake GitHub as tests/test_merge_train.py and tests/test_merge_train_breaker.py."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import merge_train as mt  # noqa: E402
from test_merge_train import (TASKS, FakeEnv, commit, git, main_file, repo, show,  # noqa: E402,F401
                              task_branch, three_tasks)
from test_merge_train_breaker import FaithfulEnv, main_head, queue_all, session_queues, train  # noqa: E402


# ------------------------------------------------------------------------------------------------- helpers

def give_main_run(env, sha=None, conclusion="failure", status="completed", attempt=1):
    """A Tests run of main on ``sha`` (default: main's head now)."""
    env.fetch_main()
    sha = sha or git(env.cwd, "rev-parse", "origin/main")
    run = env.give_run(sha, "main", conclusion=conclusion, status=status)
    run["run_attempt"] = attempt
    return run


def lead_edits(env, n):
    """``n`` task-list-only commits on main (a lead's TASKS.md edits; queue lines and the train's own writes are the
    same kind: they get no run)."""
    for i in range(n):
        env.push_main({"TASKS.md": main_file(env, "TASKS.md") + f"| 07{i:02d} | lead {i} | open |\n"}, f"lead {i}")


def on_branch(r, task, files, msg):
    """One more commit on the task's branch, pushed (a report push, a fix)."""
    git(r, "checkout", "-q", f"task/{task}-x")
    git(r, "reset", "-q", "--hard", f"origin/task/{task}-x")
    sha = commit(r, files, msg)
    git(r, "push", "-q", "origin", f"task/{task}-x")
    git(r, "checkout", "-q", "--detach", "origin/main")
    return sha


def land(env, out):
    """Give the riding train a green run and step: it lands."""
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1], out
    return t


def red_lines(st):
    return [x for x in st["log"] if "main red in run" in x]


# ================================================================================================ M1

def test_held_m1_report_in_two_commits_both_land(repo):
    """The report comes in two task-list commits after the green one: both are on main after the train."""
    env = FakeEnv(repo)
    three_tasks(repo)
    green = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(green, "task/0603-x")
    on_branch(repo, "0603", {"tasks/0603-c.md": "## Report\n\npart one\n"}, "report 1")
    r2 = on_branch(repo, "0603", {"TASKS.md": TASKS.replace("| 0603 | C | open |", "| 0603 | C | done |")}, "report 2")
    out = []
    assert mt.queue("0603", "task/0603-x", no_version=True, env=env, log=out.append) == 0, out
    assert train(env)["waiting"][0]["sha"] == green
    assert mt.step(env, log=out.append) == 0, out
    assert env.is_ancestor(r2, train(env)["train"]["sha"])
    land(env, out)
    assert main_file(env, "tasks/0603-c.md") == "## Report\n\npart one"
    assert "| 0603 | C | done |" in main_file(env, "TASKS.md")


def test_held_m1_report_row_beats_a_lead_edit_of_the_same_row_first_and_second_passenger(repo):
    """The lead edits the very row the report sets to "done" (after both tasks forked): the task's own words win,
    for the first task of the train (main merged INTO it) and for a later passenger (it merged into the train)."""
    env = FakeEnv(repo)
    a = task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    c = task_branch(repo, "0603", {"fresing_render/c.py": "C = 1\n"})
    for t, sha in (("0601", a), ("0603", c)):
        env.give_run(sha, f"task/{t}-x")
    on_branch(repo, "0601", {"TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | done |")}, "report A")
    on_branch(repo, "0603", {"TASKS.md": TASKS.replace("| 0603 | C | open |", "| 0603 | C | done |")}, "report C")
    env.push_main({"TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | running |")
                   .replace("| 0603 | C | open |", "| 0603 | C | running (lead) |")}, "lead edits both rows")
    out = []
    assert mt.queue("0601", "task/0601-x", no_version=False, env=env, log=out.append) == 0, out
    assert mt.queue("0603", "task/0603-x", no_version=True, env=env, log=out.append) == 0, out
    assert mt.step(env, log=out.append) == 0, out
    assert train(env)["train"]["tasks"] == ["0601", "0603"], out
    land(env, out)
    rows = main_file(env, "TASKS.md")
    assert "| 0601 | A | done |" in rows and "| 0603 | C | done |" in rows and "running" not in rows, rows


def test_held_m1_a_report_with_a_code_file_is_no_green_proof(repo):
    """A 'report' commit that also touches a code file is not taken as proven by the green run below it: --queue
    refuses; queued before it, the train sends the task back with the file named."""
    env = FakeEnv(repo)
    three_tasks(repo)
    green = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(green, "task/0603-x")
    on_branch(repo, "0603", {"tasks/0603-c.md": "report\n", "fresing_render/c2.py": "C2 = 1\n"}, "report + code")
    out = []
    assert mt.queue("0603", "task/0603-x", no_version=True, env=env, log=out.append) == 1 and "No test run" in out[-1]
    assert train(env)["waiting"] == []
    # the same commit pushed AFTER --queue (queued on the green commit): sent back by name, never merged
    git(repo, "push", "-q", "-f", "origin", f"{green}:refs/heads/task/0603-x")
    assert mt.queue("0603", "task/0603-x", no_version=True, env=env, log=out.append) == 0, out
    on_branch(repo, "0603", {"tasks/0603-c.md": "report\n", "fresing_render/c2.py": "C2 = 1\n"}, "report + code")
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] is None and st["waiting"] == []
    assert any("task 0603 sent back" in x and "fresing_render/c2.py" in x for x in st["log"]), st["log"]


def test_held_m1_a_merge_of_main_that_brought_only_the_task_list_counts_as_a_report(repo):
    """A session 'updates to main' after its green run while main moved only by TASKS.md / queue lines: the merge's own
    change is task-list only, so the green commit below proves it; the train takes the merge."""
    env = FakeEnv(repo)
    three_tasks(repo)
    green = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(green, "task/0603-x")
    lead_edits(env, 2)
    git(repo, "checkout", "-q", "task/0603-x")
    git(repo, "reset", "-q", "--hard", "origin/task/0603-x")
    git(repo, "merge", "-q", "--no-edit", "origin/main")
    merged = git(repo, "rev-parse", "HEAD")
    git(repo, "push", "-q", "origin", "task/0603-x")
    git(repo, "checkout", "-q", "--detach", "origin/main")
    out = []
    assert mt.queue("0603", "task/0603-x", no_version=True, env=env, log=out.append) == 0, out
    assert train(env)["waiting"][0]["sha"] == green
    assert mt.step(env, log=out.append) == 0, out
    assert env.is_ancestor(merged, train(env)["train"]["sha"])


def test_held_m1_a_late_report_after_the_train_left_rides_the_next_train_after_a_red_one(repo, monkeypatch):
    """Queue, the train leaves, then a late report push: it does not land with that train, the task is not sent back
    for it; when the train goes red naming nobody, the task waits again and the NEXT train takes the late report."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601", "0602")
    out = []
    mt.step(env, log=out.append)
    t = train(env)["train"]
    assert t["tasks"] == ["0601", "0602"], out
    late = on_branch(repo, "0601", {"tasks/0601-late.md": "late words\n"}, "late report")
    assert not env.is_ancestor(late, t["sha"])
    env.give_run(t["sha"], t["branch"], conclusion="failure")["run_attempt"] = 2
    env.logs = "FAILED tests/test_nobody.py::t\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_own.py"})
    mt.step(env, log=out.append)
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0601", "0602"] and st["hold"] == 1, st
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"] and st["train"]["tasks"] == ["0601"], (st, out)
    assert not any("0601 sent back" in x for x in st["log"]), st["log"]
    assert env.is_ancestor(late, st["train"]["sha"])
    land(env, out)
    assert main_file(env, "tasks/0601-late.md") == "late words"


# ================================================================================================ M2

def test_fault_m2_six_task_list_commits_hide_a_red_main(repo):
    """main's run is red after its re-run; then six task-list-only commits land on main (the lead's edits; on a busy
    day queue lines, claims and the train's own writes do this within the hour). The walk back over task-list commits
    stops after 5 (``_proven_sha``'s ``range(5)``) and says 'none': a new train starts on a red main."""
    env = FakeEnv(repo)
    three_tasks(repo)
    run = give_main_run(env, attempt=2)
    lead_edits(env, 6)
    queue_all(env, "0603", no_version=("0603",))
    out = []
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] is None and st["main_red"] and st["main_red"]["run"] == str(run["id"]), (
        f"main's run {run['id']} is red 7 task-list commits down, yet: train {st['train']}, mark {st['main_red']}, "
        f"step said {out[-1]!r}")


def test_fault_m2_queue_lines_clear_the_red_mark_without_a_green_run(repo):
    """The mark is written; then four sessions queue (four task-list commits, as many a busy hour brings). The next step
    walks back five commits, finds no run, takes it as 'none' and clears the mark ("main green again (none, run –)")
    – main was never green; a train starts on the red main."""
    env = FakeEnv(repo)
    for t in ("0601", "0602", "0603", "0604", "0605"):
        task_branch(repo, t, {f"fresing_render/m{t}.py": "X = 1\n"})
    run = give_main_run(env, attempt=2)
    queue_all(env, "0601", no_version=("0601",))
    out = []
    assert mt.step(env, log=out.append) == 0 and "main red in run" in out[-1], out
    assert train(env)["main_red"]["run"] == str(run["id"])
    queue_all(env, "0602", "0603", "0604", "0605", no_version=("0602", "0603", "0604", "0605"))
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["main_red"] and st["train"] is None, (
        f"main's run {run['id']} is still red, nothing new on main but queue lines: mark {st['main_red']}, train "
        f"{st['train']}, log {st['log'][-2:]}")


def test_held_m2_a_new_red_run_after_a_green_one_gets_its_own_line(repo):
    """Red -> mark (line 1); green fix -> mark gone, a train starts and lands; later main goes red again in ANOTHER
    run -> a re-run, then a second line and a new mark with the new run's number. Never two lines for one run."""
    env = FakeEnv(repo)
    three_tasks(repo)
    r1 = give_main_run(env, attempt=2)
    queue_all(env, "0601")
    out = []
    mt.step(env, log=out.append)
    assert train(env)["main_red"]["run"] == str(r1["id"])
    env.push_main({"fresing_render/fix.py": "F = 1\n"}, "fix by the claim path")
    give_main_run(env, conclusion="success")
    mt.step(env, log=out.append)
    assert train(env)["main_red"] is None and train(env)["train"]["tasks"] == ["0601"], out
    land(env, out)
    env.push_main({"fresing_render/bad.py": "B = 1\n"}, "another code change")
    r2 = give_main_run(env, attempt=1)
    queue_all(env, "0603", no_version=("0603",))
    mt.step(env, log=out.append)
    assert env.reruns == [r2["id"]] and train(env)["train"] is None, out
    mt.step(env, log=out.append)                             # the re-run is red (the fake's attempt is 2 now)
    mt.step(env, log=out.append)
    st = train(env)
    reds = red_lines(st)
    assert len(reds) == 2 and str(r1["id"]) in reds[0] and str(r2["id"]) in reds[1], reds
    assert st["main_red"]["run"] == str(r2["id"]) and st["train"] is None


def test_held_m2_the_mark_survives_a_session_queueing_during_the_step(repo):
    """FaithfulEnv (no fetch before a push): a session queues while the step reads the red run's logs; the mark is
    written over THAT main, keeps the session's line, and a later queue keeps the mark."""
    env = FaithfulEnv(repo)
    three_tasks(repo)
    give_main_run(env, attempt=2)
    queue_all(env, "0601")
    c = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(c, "task/0603-x")
    real = env.failed_logs

    def logs_while_a_session_queues(run):
        session_queues(repo, "0603", env.runs)
        return real(run)
    env.failed_logs = logs_while_a_session_queues
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0601", "0603"] and st["main_red"], st
    env.failed_logs = real
    b = git(repo, "rev-parse", "origin/task/0602-x")
    env.give_run(b, "task/0602-x")
    session_queues(repo, "0602", env.runs, no_version=False)
    st = train(env)
    assert st["main_red"] and [e["task"] for e in st["waiting"]] == ["0601", "0603", "0602"]
    assert len(red_lines(st)) == 1
    assert "NO NEW TRAIN" in "\n".join(mt.describe_train(main_file(env, mt.TRAIN)))


def test_held_m2_a_riding_train_lands_while_main_is_red(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    code = git(repo, "rev-parse", "origin/main")
    queue_all(env, "0601")
    out = []
    mt.step(env, log=out.append)
    assert train(env)["train"], out
    give_main_run(env, sha=code, attempt=2)                   # main's own run turns red while the train rides
    land(env, out)
    assert env.reruns == []


def test_held_m2_a_code_commit_without_a_run_above_a_red_one_lets_the_train_go(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    give_main_run(env, attempt=2)
    env.push_main({"fresing_render/newer.py": "N = 1\n"}, "a newer code commit, its run not started yet")
    queue_all(env, "0601")
    out = []
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] and st["main_red"] is None and env.reruns == [], (st, out)


def test_held_m2_a_refused_re_run_still_stops_the_train_with_one_line(repo):
    """GitHub refuses the re-run (rerun_failed False): no train starts, one line; later steps add no line."""
    env = FakeEnv(repo)
    three_tasks(repo)
    run = give_main_run(env, attempt=1)
    asked = []
    env.rerun_failed = lambda r: asked.append(r["id"]) or False
    queue_all(env, "0601")
    out = []
    for _ in range(3):
        assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] is None and st["main_red"]["run"] == str(run["id"]) and len(red_lines(st)) == 1, (st, out)
    # observation (no failure): the re-run is asked again at every step while GitHub refuses it
    assert asked == [run["id"]] * 3


def test_held_m2_the_mark_with_nothing_waiting(repo):
    """A mark with an empty waiting list: still red -> no line, no write; green -> the mark goes, nothing starts."""
    env = FakeEnv(repo)
    three_tasks(repo)
    run = give_main_run(env, attempt=2)
    st = dict(mt.read_train(""), main_red={"run": str(run["id"]), "when": "15 Dec 00:30"})
    env.push_main({mt.TRAIN: mt.write_train(st)}, "a mark, nobody waits")
    before = main_head(env)
    out = []
    assert mt.step(env, log=out.append) == 0 and "No new train" in out[-1], out
    assert main_head(env) == before
    env.push_main({"fresing_render/fix.py": "F = 1\n"}, "fix")
    give_main_run(env, conclusion="success")
    assert mt.step(env, log=out.append) == 0 and "Nothing waits" in out[-1], out
    st = train(env)
    assert st["main_red"] is None and st["train"] is None and any("main green again" in x for x in st["log"])


def test_held_m2_the_mark_round_trips_beside_a_hold_and_a_riding_train():
    from test_merge_train import entry
    red = {"run": "49572291195", "when": "5 Dec 09:04"}
    st = dict(mt.read_train(""), hold=2, main_red=red, log=["- 15 Dec 01:00 main red in run 1 (x): no new train"])
    back = mt.read_train(mt.write_train(st))
    assert back["main_red"] == red and back["hold"] == 2 and back["train"] is None
    ride = {"version": "0.2.545", "branch": "train/0.2.545", "sha": "c" * 40, "tasks": ["0603"],
            "when": "15 Dec 01:10", "reruns": 0}
    st = dict(back, train=ride, riding=[entry("0603")])
    st = mt.train_enqueue(st, entry("0601"))
    back = mt.read_train(mt.write_train(st))
    assert back["main_red"] == red and back["train"] == ride and [e["task"] for e in back["riding"]] == ["0603"]
    assert [e["task"] for e in back["waiting"]] == ["0601"]


# ============================================================================================ passenger rule

def test_held_passenger_waits_then_gets_on_when_the_blocking_task_is_sent_back_red(repo, monkeypatch):
    env = FakeEnv(repo)
    task_branch(repo, "0601", {"fresing_render/b.py": "B = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 2\n", "changes/0602.md": "# B\n\n- b\n"})
    queue_all(env, "0601", "0602")
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and [e["task"] for e in st["waiting"]] == ["0602"], (st, out)
    env.give_run(st["train"]["sha"], st["train"]["branch"], conclusion="failure")["run_attempt"] = 2
    env.logs = "FAILED tests/test_b.py::t\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_b.py"})
    mt.step(env, log=out.append)                              # a train of one: 0601 goes back
    st = train(env)
    assert any("task 0601 sent back" in x for x in st["log"]) and [e["task"] for e in st["waiting"]] == ["0602"]
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"] and st["train"]["tasks"] == ["0602"], (st, out)
    assert not any("0602 sent back" in x for x in st["log"])


def test_held_two_passengers_edit_the_same_task_list_line_settled_no_wait(repo):
    """A conflict only in TASKS.md (both set the same next row): settled, both ride."""
    env = FakeEnv(repo)
    task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n",
                               "TASKS.md": TASKS.replace("| 0603 | C | open |", "| 0603 | C | open – can start (A) |")})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 1\n", "changes/0602.md": "# B\n\n- b\n",
                               "TASKS.md": TASKS.replace("| 0603 | C | open |", "| 0603 | C | open – can start (B) |")})
    queue_all(env, "0601", "0602")
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"]["tasks"] == ["0601", "0602"] and st["waiting"] == [], (st, out)
    assert not any("waits for the next train" in x for x in st["log"])


def test_fault_a_task_list_conflict_between_passengers_that_git_cannot_settle_waits_then_goes_back(repo):
    """Passenger A deletes a file under tasks/ (a prep folder cleaned up), passenger B's report edits it. The conflict
    is only in the task list – the spec: settled, never a wait. _settle_docs cannot settle a modify/delete, so B
    waits, and on the next train (A now on main) it is SENT BACK for 'a conflict with main in tasks/…'."""
    env = FakeEnv(repo)
    env.push_main({"tasks/0590_prep/DESIGN.md": "design\n"}, "a prep folder on main")
    env.fetch_main()
    git(repo, "checkout", "-q", "--detach", "origin/main")
    a = task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n",
                                   "tasks/0590_prep/DESIGN.md": None})
    b = task_branch(repo, "0602", {"fresing_render/b.py": "B = 1\n", "changes/0602.md": "# B\n\n- b\n",
                                   "tasks/0590_prep/DESIGN.md": "design\n\nreport of 0602 on it\n"})
    assert a and b
    queue_all(env, "0601", "0602")
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    first = (st["train"] or {}).get("tasks")
    if first == ["0601"]:
        land(env, out)
        mt.step(env, log=out.append)
        st = train(env)
    sent = [x for x in st["log"] if "0602 sent back" in x]
    assert first == ["0601", "0602"] and not sent, (
        f"a conflict only under tasks/: first train {first}, then {sent or st['log'][-3:]}")


def test_held_third_conflicts_with_second_only_waits_alone(repo):
    env = FakeEnv(repo)
    task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 1\n", "changes/0602.md": "# B\n\n- b\n"})
    task_branch(repo, "0603", {"fresing_render/b.py": "B = 3\n"})
    task_branch(repo, "0604", {"fresing_render/d.py": "D = 1\n"})
    queue_all(env, "0601", "0602", "0603", "0604", no_version=("0603", "0604"))
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"]["tasks"] == ["0601", "0602", "0604"] and [e["task"] for e in st["waiting"]] == ["0603"], st
    assert any("task 0603 waits for the next train" in x and "fresing_render/b.py" in x for x in st["log"])
    assert not any("sent back" in x for x in st["log"])


def test_held_conflict_with_main_and_a_passenger_goes_back_naming_main(repo):
    env = FakeEnv(repo)
    fork = git(repo, "rev-parse", "origin/main")
    task_branch(repo, "0601", {"fresing_render/b.py": "B = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 2\n", "fresing_render/x.py": "X = 2\n",
                               "changes/0602.md": "# B\n\n- b\n"}, base=fork)
    env.push_main({"fresing_render/x.py": "X = 1\n"}, "main changes x.py")
    queue_all(env, "0601", "0602")
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and st["waiting"] == [], (st, out)
    back = [x for x in st["log"] if "task 0602 sent back" in x]
    assert back and "a conflict with main in fresing_render/x.py" in back[0] and "merge main" in back[0], st["log"]


def test_held_a_main_conflict_the_counts_driver_settles_is_no_conflict_with_main(repo):
    """B conflicts with passenger A in code, and with main only in a count file the merge driver settles (main raised
    GROUPS 8 -> 9, B 8 -> 10): merging main would be clean, so B waits – not sent back for 'a conflict with main'."""
    env = FakeEnv(repo)
    fork = git(repo, "rev-parse", "origin/main")
    task_branch(repo, "0601", {"fresing_render/b.py": "B = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 2\n", "tools/ci_real_app.py": "GROUPS = 10\n",
                               "changes/0602.md": "# B\n\n- b\n"}, base=fork)
    env.push_main({"tools/ci_real_app.py": "GROUPS = 9\n"}, "main raises the count")
    queue_all(env, "0601", "0602")
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and [e["task"] for e in st["waiting"]] == ["0602"], (st["log"], out)


def test_held_a_dry_run_reports_the_wait_and_touches_nothing(repo):
    env = FakeEnv(repo)
    task_branch(repo, "0601", {"fresing_render/b.py": "B = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 2\n", "changes/0602.md": "# B\n\n- b\n"})
    queue_all(env, "0601", "0602")
    before, text = main_head(env), main_file(env, mt.TRAIN)
    out = []
    assert mt.step(env, dry=True, log=out.append) == 0, out
    assert any("dry: task 0602 would wait for the next train" in x for x in out), out
    assert main_head(env) == before and main_file(env, mt.TRAIN) == text
    assert "train/dry-" in git(repo, "ls-remote", "origin")
