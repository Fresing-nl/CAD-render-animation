"""Task 0584d, the independent tester ("breaker"): tries to break tools/merge_train.py's train – crashes between two
pushes, main moving at each point, a session queueing while a step runs, report pushes, odd task numbers, the claim.

Tests named ``test_fault_*`` show a fault found (they fail on the branch as written); the others are what held.
Same small repositories as tests/test_merge_train.py, plus ``FaithfulEnv``: its push to main works like the real
``ci_status.push_claim`` – on top of the clone's origin/main as last fetched, WITHOUT fetching first (FakeEnv fetches,
which hides every race with a session that pushed meanwhile)."""

import datetime as dt
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ci_status as cs  # noqa: E402
import merge_train as mt  # noqa: E402
import stamps as S  # noqa: E402
from test_merge_train import (CRANE, DAY, FUNCS, TASKS, FakeEnv, commit, entry, git, main_file,  # noqa: E402,F401
                              repo, show, task_branch, three_tasks, write)


class FaithfulEnv(FakeEnv):
    """push_main as ci_status.push_claim does it: a worktree of the LOCAL origin/main, no fetch before or after (git
    push itself moves origin/main on success)."""

    def push_main(self, files, message):
        wt = self.cwd + "-fwt"
        git(self.cwd, "worktree", "add", "-q", "--detach", wt, "origin/main")
        try:
            for k, v in files.items():
                write(wt, k, v)
            git(wt, "add", *files)
            git(wt, "commit", "-qm", message, check=False)
            r = subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=wt, capture_output=True, text=True)
            return r.returncode == 0, r.stderr
        finally:
            git(self.cwd, "worktree", "remove", "--force", wt, check=False)


def origin_of(r):
    return git(r, "remote", "get-url", "origin")


def other_clone(r, name="other"):
    """A second machine (a session's checkout) on the same 'GitHub'."""
    o = os.path.join(os.path.dirname(r), name)
    if not os.path.exists(o):
        git(os.path.dirname(r), "clone", "-q", origin_of(r), o)
        git(o, "config", "user.email", "s@s")
        git(o, "config", "user.name", "s")
    git(o, "fetch", "-q", "origin")
    return o


def session_queues(r, task, runs, no_version=True):
    """A session on another machine runs --queue for ``task`` (its own FakeEnv, the same fake GitHub runs)."""
    o = other_clone(r)
    env2 = FakeEnv(o)
    env2.runs = runs
    out = []
    rc = mt.queue(task, f"task/{task}-x", no_version=no_version, env=env2, log=out.append)
    assert rc == 0, out
    return out


def queue_all(env, *tasks, no_version=()):
    for t in tasks:
        sha = git(env.cwd, "rev-parse", f"origin/task/{t}-x")
        env.give_run(sha, f"task/{t}-x")
        out = []
        assert mt.queue(t, f"task/{t}-x", no_version=t in no_version, env=env, log=out.append) == 0, out


def train(env):
    return mt.read_train(main_file(env, mt.TRAIN))


def main_head(env):
    return git(env.cwd, "ls-remote", origin_of(env.cwd), "refs/heads/main").split()[0]


def ago(minutes):
    return cs._hm(dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes))


def silent(*_):
    pass


def report_push(r, task, text="report\n"):
    git(r, "checkout", "-q", f"task/{task}-x")
    git(r, "reset", "-q", "--hard", f"origin/task/{task}-x")
    sha = commit(r, {f"tasks/{task}-report.md": text}, f"report {task}")
    git(r, "push", "-q", "origin", f"task/{task}-x")
    git(r, "checkout", "-q", "--detach", "origin/main")
    return sha


# =============================================================================================== faults found

def test_fault_red_train_drops_a_task_queued_while_the_step_ran(repo, monkeypatch):
    """_red() fetches main again (to read the tasks' changes) and then writes tasks/TRAIN.md from the state it read at
    the step's start: a line a session pushed in between is overwritten – the task is gone, no log line."""
    env = FaithfulEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601", "0602")
    mt.step(env, log=silent)
    t = train(env)["train"]
    assert t and t["tasks"] == ["0601", "0602"]
    env.give_run(t["sha"], t["branch"], conclusion="failure")["run_attempt"] = 2       # re-run spent: decide now
    env.logs = "FAILED tests/test_nobody.py::t\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_own.py"})
    c = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(c, "task/0603-x")
    real_logs = env.failed_logs

    def logs_while_a_session_queues(run):
        session_queues(repo, "0603", env.runs)            # lands on main after this step read TRAIN.md
        return real_logs(run)
    env.failed_logs = logs_while_a_session_queues
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    waiting = [e["task"] for e in st["waiting"]]
    assert "0603" in waiting, f"task 0603's queue line was overwritten by the red train's write: waiting={waiting}, " \
                              f"log={st['log']}"


def test_fault_train_lands_after_its_claim_was_taken_over(repo):
    """A train whose claim was taken over (ci_status.py --claim frees a claim after 45 quiet minutes – e.g. the train
    workflow was down) still fast-forwards main: the session now holds the SAME number (next after main and the
    releases), so 0.2.545 would be used twice. A session checks with --check before its fast-forward; the train
    does not look at tasks/MERGING.md at all once it rides."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    taken = "0.2.545 · task 0699 · task/0699-x · claimed 15 Dec 01:50"
    assert cs.next_version("0.2.544", env.released()) == "0.2.545"           # what the session's --claim takes
    env.push_main({cs.MERGING: cs.write_claim(main_file(env, cs.MERGING), taken,
                                             "took over from task 0601 (train/0.2.545, claimed 15 Dec 01:00)")},
                  "a session took the expired claim over")
    env.give_run(t["sha"], t["branch"])                                     # the train's run is green
    before = main_head(env)
    out = []
    mt.step(env, log=out.append)
    env.fetch_main()
    landed = env.is_ancestor(t["sha"], "origin/main")
    assert not landed, ("the train fast-forwarded main to 0.2.545 although task 0699 holds the claim for 0.2.545 "
                        f"(main {before[:7]} -> {main_head(env)[:7]}; {out[-1]})")


def test_fault_a_report_push_then_a_red_train_sends_the_innocent_task_back(repo, monkeypatch):
    """The usual flow: queue, then push the report (task list only, no run). The train takes the branch head R
    (_ready). A red train that names nobody puts the riders back with sha = R but the run of G; the next _ready sees
    'run N is not the run of its queued commit' and sends the task back – it did nothing wrong."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601", "0602")
    report_push(repo, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    assert t["tasks"] == ["0601", "0602"]
    env.give_run(t["sha"], t["branch"], conclusion="failure")["run_attempt"] = 2
    env.logs = "FAILED tests/test_nobody.py::t\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_own.py"})
    mt.step(env, log=silent)                       # red, nobody named: both wait again, the next takes half
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0601", "0602"] and st["hold"] == 1
    out = []
    mt.step(env, log=out.append)
    st = train(env)
    sent = [x for x in st["log"] if "task 0601 sent back" in x]
    assert not sent, f"0601 (innocent, only a report push) was sent back: {sent}"
    assert st["train"] and st["train"]["tasks"] == ["0601"]


def test_fault_a_broken_whats_new_blocks_the_train_for_ever(repo):
    """queue() only checks that changes/<task>.md exists. A fragment stamps.py cannot read makes build() raise
    ValueError; _start returns 1 and writes nothing – the task stays first, is never sent back, and every task behind
    it waits for ever (the step fails the same way every 15 minutes)."""
    env = FakeEnv(repo)
    task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n## a heading\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 1\n", "changes/0602.md": "# B\n\n- b\n"})
    a = git(repo, "rev-parse", "origin/task/0601-x")
    env.give_run(a, "task/0601-x")
    said = []
    assert mt.queue("0601", "task/0601-x", no_version=False, env=env, log=said.append) == 1     # fixed: refused
    assert "changes/0601.md cannot be read" in said[-1], said
    # a line written anyway (an older --queue, a hand edit): the train sends it back and goes on
    st = mt.train_enqueue(train(env), entry("0601", a, run=str(env.runs[a]["id"])))
    env.push_main({mt.TRAIN: mt.write_train(st)}, "an old line")
    queue_all(env, "0602")
    outs = []
    for _ in range(3):
        mt.step(env, log=outs.append)
    st = train(env)
    rode = st["train"] and "0602" in st["train"]["tasks"]
    told = any("0601" in x for x in st["log"])
    assert rode or told, (f"after 3 steps: train {st['train']}, waiting {[e['task'] for e in st['waiting']]}, "
                          f"log {st['log']}, step said {outs[-1]!r}")


def test_fault_queue_while_riding_drops_a_newer_green_commit(repo):
    """A session that pushed a fix (new green [full run]) after its task got on the train runs --queue again: it is
    told 'nothing to do' with exit 0 (the QUEUED-style success), and the newer commit is recorded nowhere – the train
    lands the old commit and the fix never reaches main, with no line saying so."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    assert train(env)["train"]["tasks"] == ["0601"]
    git(repo, "checkout", "-q", "task/0601-x")
    fix = commit(repo, {"fresing_render/a_fix.py": "FIX = 1\n"}, "a fix")
    git(repo, "push", "-q", "origin", "task/0601-x")
    git(repo, "checkout", "-q", "--detach", "origin/main")
    env.give_run(fix, "task/0601-x")
    out = []
    rc = mt.queue("0601", "task/0601-x", no_version=False, env=env, log=out.append)
    st = train(env)
    recorded = any(e["sha"] == fix for e in st["waiting"] + st["riding"])
    assert rc != 0 or recorded, f"exit {rc} ({out[-1]!r}) and the new commit {fix[:7]} is in no line"


def test_fault_same_row_in_tasks_md_main_wins_over_the_first_task(repo):
    """_settle_docs says an edit of the same TASKS.md row 'takes the incoming task's'. For the FIRST task of a train
    the merge is main INTO the task, so --theirs is main: the task's own row ('done') is lost to a lead's edit."""
    a = task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n",
                                   "TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | done |")})
    commit(repo, {"TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | running |")}, "lead")
    git(repo, "push", "-q", "origin", "HEAD:main")
    main = git(repo, "rev-parse", "HEAD")
    got = mt.build(main, [entry("0601", a)], lambda: "0.2.545", DAY, repo)
    rows = show(repo, got["head"], "TASKS.md")
    assert "| 0601 | A | done |" in rows, rows


def test_held_two_tasks_append_a_row_at_the_same_place_both_kept(repo):
    """Two tasks each add a row at the end of TASKS.md: both rows are kept (merge_lines keeps both insertions)."""
    a = task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n",
                                   "TASKS.md": TASKS + "| 0610 | from A | open |\n"})
    b = task_branch(repo, "0602", {"fresing_render/b.py": "B = 1\n", "changes/0602.md": "# B\n\n- b\n",
                                   "TASKS.md": TASKS + "| 0611 | from B | open |\n"})
    main = git(repo, "rev-parse", "origin/main")
    got = mt.build(main, [entry("0601", a), entry("0602", b)], lambda: "0.2.545", DAY, repo)
    assert got["merged"] == ["0601", "0602"]
    rows = show(repo, got["head"], "TASKS.md")
    assert "| 0610 | from A | open |" in rows and "| 0611 | from B | open |" in rows, rows


def test_fault_a_changed_tour_set_without_whats_new_gets_a_version_without_a_changelog_heading(repo):
    """A task queued --no-version (queue does not look at tour sets) that changed a test tour set: _versioned() says a
    version is needed, stamps.stamp writes the number but no CHANGELOG section (no fragment) – the precheck refuses a
    raised version without its heading, so the train is red for a fault the queue could have caught."""
    c = task_branch(repo, "0603", {"fresing_render/blender/tour_sets/crane.py": CRANE.replace("b.add(1)", "b.add(2)")})
    env = FakeEnv(repo)
    env.give_run(c, "task/0603-x")
    queued_rc = mt.queue("0603", "task/0603-x", no_version=True, env=env, log=silent)
    main = git(repo, "rev-parse", "origin/main")
    git(repo, "checkout", "-q", "--detach", main)
    assert queued_rc != 0                                      # fixed: the queue refuses it (as --land would)
    with pytest.raises(mt.TrainError) as exc:                  # and a line written anyway goes back, by name
        mt.build(main, [entry("0603", c, no_version=True)], lambda: "0.2.545", DAY, repo)
    assert exc.value.tasks == ["0603"]
    got = {"version": ""}
    if got["version"]:
        log = show(repo, got["head"], S.CHANGELOG)
        assert f"## {got['version']} " in log or queued_rc != 0, (
            f"queue said {queued_rc}; version {got['version']} written with no CHANGELOG heading:\n{log}")


def test_fault_a_stale_claim_stops_the_train_for_ever(repo):
    """A claim of the old path whose task merged but never unclaimed (0382, 30 Nov) is freed by the next --claim.
    With the train nobody runs --claim any more: the train only says 'waits: the version claim is held' at every
    step, for ever (until the lead's --unclaim --force)."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    git(repo, "checkout", "-q", "-B", "task/0699-x", "origin/main")       # task 0699: merged long ago
    done = commit(repo, {"fresing_render/z.py": "Z = 1\n"}, "0699")
    git(repo, "push", "-q", "origin", "task/0699-x", f"{done}:refs/heads/main")
    git(repo, "checkout", "-q", "--detach", done)
    env.push_main({cs.MERGING: cs.write_claim(main_file(env, cs.MERGING),
                                             f"0.2.540 · task 0699 · task/0699-x · claimed {ago(600)}")}, "stale")
    out = []
    mt.step(env, log=out.append)
    assert train(env)["train"] is not None, f"the train waits behind a 10-hour-old merged claim: {out[-1]}"


# ============================================================================================ what held

def test_held_crash_after_the_claim_push_before_the_branch_push_recovers(repo):
    """The claim and TRAIN.md were written but the train branch never reached GitHub (runner lost): after
    NO_RUN_MIN the next step sends the riders back to the front and frees the claim."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601", "0602")
    env.clock = ago(mt.NO_RUN_MIN + 5)
    env.push_branch = lambda sha, branch: (False, "runner lost")
    assert mt.step(env, log=silent) == 1
    st = train(env)
    assert st["train"] and cs.read_claim(main_file(env, cs.MERGING))
    assert not git(repo, "ls-remote", "origin", f"refs/heads/{st['train']['branch']}")
    env2 = FakeEnv(repo)
    env2.clock = ago(0)
    out = []
    assert mt.step(env2, log=out.append) == 0
    st = train(env2)
    assert st["train"] is None and [e["task"] for e in st["waiting"]] == ["0601", "0602"]
    assert cs.read_claim(main_file(env2, cs.MERGING)) is None
    assert any("stopped" in x for x in st["log"])


def test_held_crash_after_the_fast_forward_before_the_state_write(repo):
    """main has the train, TRAIN.md still says it rides and the claim is held: the next step lands again (main's
    tree changes only in the task list) and frees the claim; the version is not raised twice."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    real = env.push_main
    calls = []

    def fail_after_ff(files, message):
        if "landed" in message:
            calls.append(message)
            return False, "runner lost"
        return real(files, message)
    env.push_main = fail_after_ff
    mt.step(env, log=silent)
    assert calls and env.is_ancestor(t["sha"], env.fetch_main())
    landed_tree = git(repo, "rev-parse", "origin/main^{tree}")
    env.push_main = real
    out = []
    assert mt.step(env, log=out.append) == 0, out
    env.fetch_main()
    st = train(env)
    assert st["train"] is None and cs.read_claim(main_file(env, cs.MERGING)) is None
    changed = env.diff_files(landed_tree, "origin/main^{tree}")
    assert mt._doc_only(changed), changed
    assert '__version__ = "0.2.545"' in main_file(env, S.INIT)


def test_held_main_moves_between_the_read_and_the_fast_forward(repo):
    """A session queues just before the fast-forward: it is refused, nothing is lost, and the same step lands on main as
    it is then (task 0835j; before it the train waited for whatever woke the next step)."""
    env = FaithfulEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    c = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(c, "task/0603-x")
    real_ff = env.push_main_ff

    asked = []

    def ff_after_a_queue(sha):
        asked.append(sha)
        if len(asked) == 1:
            session_queues(repo, "0603", env.runs)
        return real_ff(sha)
    env.push_main_ff = ff_after_a_queue
    out = []
    assert mt.step(env, log=out.append) == 0 and "refused" in out[-2] and "landed" in out[-1], out
    assert len(asked) == 2 and env.is_ancestor(t["sha"], env.fetch_main())
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0603"] and st["train"] is None


def test_held_a_session_queues_during_the_build_and_the_train_leaves_all_the_same(repo):
    """Task 0835j: a queue line that beat the claim's push no longer ends the step red; both lines are kept."""
    env = FaithfulEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    c = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(c, "task/0603-x")
    real_build = mt.build

    built = []

    def build_while_a_session_queues(*a, **k):
        built.append(1)
        session_queues(repo, "0603", env.runs)
        return real_build(*a, **k)
    mt.build = build_while_a_session_queues
    try:
        assert mt.step(env, log=silent) == 0
    finally:
        mt.build = real_build
    env.fetch_main()
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and [e["task"] for e in st["waiting"]] == ["0603"] and built == [1]
    assert cs.read_claim(main_file(env, cs.MERGING))["branch"] == st["train"]["branch"]


def test_held_queue_written_during_a_land_is_kept(repo):
    env = FaithfulEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    c = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(c, "task/0603-x")
    real = env.push_main
    done = []

    def once_queue_then_push(files, message):
        if "landed" in message and not done:
            done.append(1)
            session_queues(repo, "0603", env.runs)
        return real(files, message)
    env.push_main = once_queue_then_push
    out = []
    assert mt.step(env, log=out.append) == 0 and "landed" in out[-1]
    st = train(env)
    assert [e["task"] for e in st["waiting"]] == ["0603"] and st["train"] is None
    assert cs.read_claim(main_file(env, cs.MERGING)) is None


def test_held_the_dry_step_never_touches_main_the_claim_or_a_riding_train(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    queue_all(env, "0602")
    before = main_head(env)
    out = []
    entries = [entry("0602", git(repo, "rev-parse", "origin/task/0602-x"), run=str(env.runs[
        git(repo, "rev-parse", "origin/task/0602-x")]["id"]))]
    assert mt.step(env, dry=True, entries=entries, log=out.append) == 0, out
    assert main_head(env) == before
    assert "0.2.546" in out[-1]                    # one higher than the train's held 0.2.545
    branches = git(repo, "ls-remote", "origin", "refs/heads/train/*")
    assert "train/dry-" in branches and "train/0.2.545" in branches


def test_held_round_trip_with_odd_task_numbers_and_branches():
    st = mt.read_train("")
    for t in ("0585d3", "0601", "0579b1", "0700"):
        st = mt.train_enqueue(st, dict(entry(t), branch=f"claude/fix-{t}.v2_x"))
    ride = {"version": "no version", "branch": "train/no-version-5-Dec-0905", "sha": "d" * 40,
            "tasks": ["0585d3", "0579b1"], "when": "5 Dec 09:05", "reruns": 0}
    st = dict(st, train=ride, riding=[entry("0585d3"), entry("0579b1")], hold=1)
    text = mt.write_train(st, ["5 Dec 09:06 task 0585d3 sent back: task 0601 · x · " + "e" * 40 + " · run 1 · queued "
                               "5 Dec 09:00"])
    back = mt.read_train(text)
    assert [e["task"] for e in back["waiting"]] == ["0585d3", "0601", "0579b1", "0700"]
    assert back["train"] == ride and back["hold"] == 1
    assert [e["task"] for e in back["riding"]] == ["0585d3", "0579b1"]
    assert len(back["log"]) == 1
    assert mt.read_train(mt.write_train(back)) == back
    assert cs.read_claims(mt._claim_line("", "0585d3", ride["branch"], "5 Dec 09:05"))[0]["task"] == "0585d3"


def test_held_branch_gone_and_force_pushed_are_sent_back_with_a_line(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601", "0602", "0603", no_version=("0603",))
    git(repo, "push", "-q", "origin", ":refs/heads/task/0601-x")
    git(repo, "checkout", "-q", "-B", "task/0602-x", "origin/main")
    commit(repo, {"fresing_render/other.py": "O = 1\n"}, "pushed over")
    git(repo, "push", "-q", "-f", "origin", "task/0602-x")
    git(repo, "checkout", "-q", "--detach", "origin/main")
    out = []
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"]["tasks"] == ["0603"] and st["train"]["version"] == "no version"
    assert any("0601" in x and "gone" in x for x in st["log"])
    assert any("0602" in x and "pushed over" in x for x in st["log"])
    assert cs.read_claim(main_file(env, cs.MERGING))["version"] == "no version"


def test_held_no_version_task_mixed_with_versioned_ones_one_version(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0603", "0601", no_version=("0603",))
    mt.step(env, log=silent)
    t = train(env)["train"]
    assert t["version"] == "0.2.545" and t["tasks"] == ["0603", "0601"]
    assert '__version__ = "0.2.545"' in show(repo, t["sha"], S.INIT)
    env.give_run(t["sha"], t["branch"])
    mt.step(env, log=silent)
    assert env.is_ancestor(t["sha"], env.fetch_main())


def test_held_known_flakes_get_two_re_runs_then_the_named_task_goes(repo, monkeypatch):
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601", "0602")
    mt.step(env, log=silent)
    t = train(env)["train"]
    run = env.give_run(t["sha"], t["branch"], conclusion="failure")
    env.logs = "FAILED tests/test_project_files.py::t\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_project_files.py"}
                        if "fresing_render/b.py" in files else {"tests/test_x.py"})
    mt.step(env, log=silent)
    mt.step(env, log=silent)
    assert env.reruns == [run["id"], run["id"]]
    mt.step(env, log=silent)
    st = train(env)
    assert st["train"] is None and [e["task"] for e in st["waiting"]] == ["0601"]
    assert any("0602 sent back" in x for x in st["log"])


def test_held_a_code_conflict_goes_back_a_docs_conflict_is_settled(repo):
    a = task_branch(repo, "0601", {"fresing_render/b.py": "B = 1\n", "changes/0601.md": "# A\n\n- a\n",
                                   "tasks/0601-a.md": "A report\n",
                                   "TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | done |")})
    b = task_branch(repo, "0602", {"fresing_render/b.py": "B = 2\n", "changes/0602.md": "# B\n\n- b\n"})
    c = task_branch(repo, "0603", {"tasks/0601-a.md": "C writes the same file\n", "fresing_render/c.py": "C = 1\n",
                                   "TASKS.md": TASKS.replace("| 0602 | B | open |", "| 0602 | B | done |")})
    main = git(repo, "rev-parse", "origin/main")
    got = mt.build(main, [entry("0601", a), entry("0602", b), entry("0603", c)], lambda: "0.2.545", DAY, repo)
    assert got["merged"] == ["0601", "0603"] and "0602" in got["wait"]      # 0584e: a passenger's conflict waits
    rows = show(repo, got["head"], "TASKS.md")
    assert "| 0601 | A | done |" in rows and "| 0602 | B | done |" in rows


def test_held_version_skips_a_release_and_a_held_claim_in_dry(repo):
    env = FakeEnv(repo)
    env.released = lambda: {"0.2.544", "0.2.545"}
    env.push_main({cs.MERGING: cs.write_claim(main_file(env, cs.MERGING),
                                             "0.2.546 · task 0699 · task/0699-x · claimed 15 Dec 00:55")}, "claim")
    env.fetch_main()
    assert mt._version_fn(env, git(repo, "rev-parse", "origin/main"))() == "0.2.547"


def test_held_red_train_of_one_goes_back_with_its_reason(repo, monkeypatch):
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"], conclusion="failure")["run_attempt"] = 2
    env.logs = ""
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_own.py"})
    mt.step(env, log=silent)
    st = train(env)
    assert st["train"] is None and st["waiting"] == []
    assert any("0601 sent back" in x and "no test named" in x for x in st["log"])
    assert cs.read_claim(main_file(env, cs.MERGING)) is None


def test_suspect_a_transient_api_error_sends_a_waiting_task_back(repo):
    """Env.run() turns any GitHub API error (a 502) into None, and _ready reads None as 'not the run of its queued
    commit': the task is sent back for good on a network blip (its session has ended its turn). Shown with a fake
    run() that fails once."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queue_all(env, "0601")
    real = env.run
    fails = [1]

    def flaky_run(run_id):
        if fails:
            fails.pop()
            return None                  # what Env.run returns on RuntimeError from gh
        return real(run_id)
    env.run = flaky_run
    mt.step(env, log=silent)
    st = train(env)
    assert st["train"] is not None or [e["task"] for e in st["waiting"]] == ["0601"], \
        f"sent back on one API error: {st['log']}"


def test_fault_the_workflows_push_trigger_never_fires(repo):
    """merge-train.yml says 'push: branches [main], paths [tasks/TRAIN.md] – a session queued, or the train wrote its
    state: next step'. But every commit that writes tasks/TRAIN.md (queue, claim, landed, red, sent back) carries
    '[skip ci]', and GitHub skips EVERY push-triggered workflow for such a head commit, not only Tests. So the push
    trigger is dead: a queued task waits for the 15-minute cron, and so does the next train after a landing."""
    wf = open(os.path.join(ROOT, ".github", "workflows", "merge-train.yml"), encoding="utf-8").read()
    relies_on_push = "paths: [\"tasks/TRAIN.md\"]" in wf
    env = FakeEnv(repo)
    msgs = []
    real = env.push_main

    def spy(files, message):
        if mt.TRAIN in files:
            msgs.append(message)
        return real(files, message)
    env.push_main = spy
    three_tasks(repo)
    queue_all(env, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    mt.step(env, log=silent)
    skipped = [m for m in msgs if "[skip ci]" in m]
    assert not (relies_on_push and skipped), f"push trigger on tasks/TRAIN.md, but these writes skip it: {skipped}"


def test_fault_a_guessed_number_below_main_is_not_restamped_unlike_land(repo):
    """build() calls stamps.stamp(since_v=<main's version>); stamps.py --land passes fork_version (where the branch
    left main), so a number the branch guessed or a claim it lost (0.2.541) is moved to the new version even after main
    passed it. In the train it stays 0.2.541 – the function shows as 'new in 0.2.541', a version it is not in."""
    def at(v):
        return {S.INIT: f'"""x"""\n__version__ = "{v}"\n', S.MANIFEST: f'id = "fresing_render"\nversion = "{v}"\n'}
    commit(repo, at("0.2.540"), "main at 0.2.540 (the fork point)")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    a = task_branch(repo, "0601", {"fresing_render/core/functions/motion.py": FUNCS +
                                   'fn(id="joints.a", order=20, title="A", family="motion", since="0.2.541")\n',
                                   "changes/0601.md": "# A\n\n- a\n"})
    commit(repo, at("0.2.544"), "main moves on to 0.2.544")
    git(repo, "push", "-q", "origin", "HEAD:main")
    main = git(repo, "rev-parse", "HEAD")
    assert S.fork_version(a, main, repo) == "0.2.540"
    got = mt.build(main, [entry("0601", a)], lambda: "0.2.545", DAY, repo)
    src = show(repo, got["head"], "fresing_render/core/functions/motion.py")
    assert 'since="0.2.545"' in src, src
