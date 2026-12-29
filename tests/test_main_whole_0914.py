"""Task 0914: main lost 10,368 files for 19 seconds (26 Dec 2026, a task-list push from a worktree that held only part of
the files) and the merge train sent six finished tasks back. The train looks at main before it judges anybody
(tools/merge_train.py ``lost_files``), and a row of the task list has its own command (tools/push_tasks.py)."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import merge_train as mt  # noqa: E402
import push_tasks as pt  # noqa: E402
from test_merge_train import commit, git, main_file, queued, repo, show, task_branch, three_tasks, write  # noqa: E402,F401
from test_merge_train_breaker import FaithfulEnv, other_clone, train  # noqa: E402

MANY = {f"fresing_render/data/f{n:03}.txt": f"file {n}\n" for n in range(200)}
LANDED = "15 Dec 00:30 train 0.2.544 landed on main: tasks 0600 ({})"


@pytest.fixture
def big(repo):
    """main with 200 files more, landed by a train (its line in the log), and three finished tasks that wait. They all
    change files main has – what "conflicts" with a main that lost them."""
    write(repo, "fresing_render/b.py", "B = 0\n")
    sha = commit(repo, MANY, "train")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    env = FaithfulEnv(repo)
    assert mt._write_state(env, lambda st: (st, [LANDED.format(sha[:7])]), "landed")[0]
    three_tasks(repo)
    task_branch(repo, "0603", {"fresing_render/c.py": "C = 1\n", "fresing_render/data/f199.txt": "changed\n"})
    queued(env, "0601", "0602", "0603")
    git(repo, "checkout", "-q", "--detach", "origin/main")
    return env


def on_main(env, change, msg):
    """Somebody else's push to main from a clone of their own; ``change(clone)`` edits and commits nothing."""
    o = other_clone(env.cwd)
    git(o, "checkout", "-q", "--detach", "origin/main")
    change(o)
    git(o, "add", "-A")
    git(o, "commit", "-qm", msg)
    git(o, "push", "-q", "origin", "HEAD:main")
    return git(o, "rev-parse", "HEAD")


def wipe(o):
    """What "git commit -a" does in a worktree that holds a few files: every other one is taken out."""
    git(o, "rm", "-rq", ".")
    git(o, "checkout", "HEAD", "--", "TASKS.md", "tasks", "fresing_render/__init__.py", "CHANGELOG.md", "fresing_render/blender",
        "fresing_render/blender_manifest.toml")
    write(o, "TASKS.md", show(o, "HEAD", "TASKS.md") + "\nbuilt\n")


def put_back(good):
    return lambda o: git(o, "checkout", good, "--", ".")


def test_the_morning_of_26_december(big):
    env, out = big, []
    good, bad = git(env.cwd, "rev-parse", "origin/main"), on_main(env, wipe, "TASKS: built [skip ci]")
    before = train(env)["waiting"]
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["waiting"] == before and len(before) == 3 and not st["train"]
    said = [x for x in st["log"] if "main lost" in x]
    assert len(said) == 1 and bad[:9] in said[0] and "«TASKS: built [skip ci]»" in said[0]
    assert not any("sent back" in x for x in st["log"])
    assert mt.step(env, log=out.append) == 0                      # the next step says it no second time
    assert len([x for x in train(env)["log"] if "main lost" in x]) == 1
    on_main(env, put_back(good), "Put back [skip ci]")
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] and st["train"]["tasks"] == ["0601", "0602", "0603"], out
    assert not any("sent back" in x for x in st["log"])


def test_without_the_look_at_main_they_were_sent_back(big, monkeypatch):
    """The fault itself: this repository plays the morning as it was."""
    env = big
    on_main(env, wipe, "TASKS: built [skip ci]")
    monkeypatch.setattr(mt, "LOST_FROM", 10**9)
    assert mt.step(env, log=lambda *_: None) == 0
    assert len([x for x in train(env)["log"] if "sent back: a conflict with main" in x]) == 3


def test_files_that_come_back_while_the_step_waits(big):
    """They were gone for 19 s: the step pushes nothing into the hands of whoever puts them back; its line wakes the next
    one, which starts from a whole checkout."""
    env, out, seen = big, [], []
    good, bad = git(env.cwd, "rev-parse", "origin/main"), on_main(env, wipe, "TASKS: built")

    def pause(seconds):
        if not seen:
            assert git(env.cwd, "ls-remote", "origin", "refs/heads/main").split()[0] == bad     # nothing pushed yet
            on_main(env, put_back(good), "Put back")
        seen.append(seconds)
    env.pause = pause
    assert mt.step(env, log=out.append) == 0 and seen == [mt.LOST_WAITS[0]] and not train(env)["train"]
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"]["tasks"] == ["0601", "0602", "0603"], out
    assert any("main is whole again" in x and bad[:9] in x for x in st["log"]) and not any("sent back" in x for x in st["log"])


def test_the_waiting_list_and_the_claim_survive_when_they_are_lost_too(big):
    env = big
    before = train(env)["waiting"]
    git(env.cwd, "fetch", "-q", "origin")
    claim = env.main_text(mt.MERGING)
    on_main(env, lambda o: git(o, "rm", "-rq", "fresing_render", "tasks"), "oops")
    env.fetch_main()
    assert mt.read_train(env.main_text(mt.TRAIN))["waiting"] == before and env.main_text(mt.MERGING) == claim
    assert mt.step(env, log=lambda *_: None) == 0
    assert train(env)["waiting"] == before                        # its one line brought the file back whole


def test_a_riding_green_train_waits_and_lands_when_the_files_are_back(big):
    env, out = big, []
    assert mt.step(env, log=out.append) == 0
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    good = git(env.cwd, "rev-parse", "origin/main")
    on_main(env, wipe, "TASKS: built")
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] == t and "0601" in env.main_text(mt.MERGING)
    on_main(env, put_back(good), "Put back")
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"] is None and any("landed on main: tasks 0601, 0602, 0603" in x for x in st["log"]), out
    assert main_file(env, "fresing_render/data/f000.txt") and main_file(env, "fresing_render/b.py") == "B = 1"


def test_main_loses_its_files_while_the_step_works(big, monkeypatch):
    """The check holds for the commit that is merged: a main fetched later is looked at again before it is used."""
    env, out, real = big, [], mt.build
    bad = []

    def build(*a, **k):
        got = real(*a, **k)
        if not bad:
            bad.append(on_main(env, wipe, "TASKS: built"))
        return got
    monkeypatch.setattr(mt, "build", build)
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert not st["train"] and len(st["waiting"]) == 3 and any(bad[0][:9] in x for x in st["log"]), out


def clean_up(o):
    git(o, "rm", "-q", *list(MANY)[:-1])                          # the last one is 0603's


def test_a_real_clean_up_by_the_train_goes_through(big):
    env, out = big, []
    r = env.cwd
    git(r, "checkout", "-q", "-B", "task/0604-x", "origin/main")
    clean_up(r)
    sha = commit(r, {"changes/0604.md": "# Clean-up\n\n- gone\n"}, "task 0604")
    git(r, "push", "-q", "origin", "task/0604-x")
    git(r, "checkout", "-q", "--detach", "origin/main")
    env.give_run(sha, "task/0604-x")
    assert mt.queue("0604", "task/0604-x", False, env=env, log=out.append) == 0, out
    for _ in range(2):
        assert mt.step(env, log=out.append) == 0
        t = train(env)["train"]
        if t:
            env.give_run(t["sha"], t["branch"])
    assert any("landed on main" in x and "0604" in x for x in train(env)["log"]), out
    task_branch(r, "0605", {"fresing_render/e.py": "E = 1\n", "changes/0605.md": "# E\n\n- e\n"})
    queued(env, "0605")
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"]["tasks"] == ["0605"] and not any("main lost" in x for x in out)


@pytest.mark.parametrize("where", ["its branch", "main"])
def test_a_real_clean_up_by_the_claim_path_goes_through(big, where):
    """A fast-forward of a green branch: proven by the branch's run at once, later by main's own."""
    env, out = big, []
    sha = on_main(env, clean_up, "Task 0604: 200 files less")
    env.give_run(sha, "main" if where == "main" else "task/0604-x")
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"]["tasks"] == ["0601", "0602", "0603"] and not any("main lost" in x for x in out)


def test_a_clean_up_nobody_tested_stops_the_train_until_main_ran_green(big):
    env, out = big, []
    on_main(env, clean_up, "less [skip ci]")
    assert mt.step(env, log=out.append) == 0 and not train(env)["train"]
    env.fetch_main()
    env.give_run(git(env.cwd, "rev-parse", "origin/main"), "main")      # Actions → Tests → Run workflow
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"]["tasks"] == ["0601", "0602", "0603"], out


def test_a_moved_folder_and_a_few_files_less_stop_nothing(big):
    env, out = big, []

    def move(o):
        git(o, "mv", "fresing_render/data", "fresing_render/moved")
        git(o, "rm", "-qf", *[f"fresing_render/moved/f{n:03}.txt" for n in range(mt.LOST_FROM - 1)])
    on_main(env, move, "moved [skip ci]")
    assert mt.step(env, log=out.append) == 0 and train(env)["train"], out


def test_a_loss_beside_a_clean_up_that_was_tested_is_still_seen(big):
    """The proof holds for the files the tested commit lacked, not for what went after it."""
    env = big
    some = [f"fresing_render/data/f{n:03}.txt" for n in range(60)]
    sha = on_main(env, lambda o: git(o, "rm", "-q", *some), "Task 0604: 60 less")
    env.give_run(sha, "main")
    env.fetch_main()
    log = train(env)["log"]
    assert mt.lost_files(env, sha, log) is None
    bad = on_main(env, wipe, "TASKS: built")
    env.fetch_main()
    got = mt.lost_files(env, bad, log)
    assert got["commit"] == bad and not set(some) & set(got["files"]) and len(got["files"]) >= 140


def test_queued_says_it_first_and_only_then(big):
    env = big
    env.fetch_main()
    assert mt.main_lost_line(env) == ""
    bad = on_main(env, wipe, "TASKS: built")
    env.fetch_main()
    lines = mt.describe_train(env.main_text(mt.TRAIN), lost=mt.main_lost_line(env))
    assert lines[0].startswith("NO TRAIN: main lost 2") and bad[:9] in lines[0] and "Waiting (3):" in lines


def test_github_not_reached_sends_nobody_back(big):
    env, out = big, []
    on_main(env, wipe, "TASKS: built")

    def down():
        raise mt.Later("no answer")
    env.main_greens = down
    before = train(env)
    assert mt.step(env, log=out.append) == 0 and train(env) == before


def test_a_dry_run_says_it_and_builds_nothing(big):
    env, out = big, []
    on_main(env, wipe, "TASKS: built")
    before = train(env)
    assert mt.step(env, dry=True, log=out.append) == 1 and "main lost" in out[-1] and train(env) == before


# --------------------------------------------------------------------------------------- tools/push_tasks.py

LIST = ("# Tasks\n\n## Open\n\n| # | Title | Status |\n| --- | --- | --- |\n"
        + "".join(f"| 060{n} | T{n} | open |\n" for n in range(1, 6)) + "\n## Done\n\n| # | Title | Version |\n| --- | --- | --- |\n"
        "| 0590 | Old | 0.2.500 |\n")


@pytest.fixture
def two(repo, monkeypatch):
    """Two chats' checkouts of a main with a real list."""
    commit(repo, {"TASKS.md": LIST, "tasks/0601-x.md": "# 0601\n\none\n\ntwo\n\nthree\n"}, "list")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    return repo, other_clone(repo)


def change(r, path, old, new):
    text = open(os.path.join(r, path), encoding="utf-8").read()
    assert old in text
    write(r, path, text.replace(old, new))


def go(r, *files, base="HEAD", monkeypatch=None, pause=lambda s: None, msg="TASKS"):
    out, was = [], os.getcwd()
    os.chdir(r)
    try:
        return pt.push(list(files), msg, base, log=out.append, pause=pause), "\n".join(out)
    finally:
        os.chdir(was)


def on_github(r, path="TASKS.md"):
    git(r, "fetch", "-q", "origin")
    return show(r, "origin/main", path)


def test_a_partial_worktree_takes_no_file_out(two):
    a, _ = two
    files = git(a, "ls-tree", "-r", "--name-only", "origin/main")
    part = a + "-part"
    git(a, "worktree", "add", "-q", "--no-checkout", "--detach", part, "origin/main")
    git(part, "checkout", "HEAD", "--", "TASKS.md")
    change(part, "TASKS.md", "| T1 | open", "| T1 | running")
    assert git(part, "status", "--porcelain").count("D ") > 5              # what "git commit -a" would take out
    code, out = go(part, "TASKS.md")
    assert code == 0, out
    git(a, "fetch", "-q", "origin")
    assert git(a, "ls-tree", "-r", "--name-only", "origin/main") == files
    assert git(a, "diff", "--name-only", "origin/main^", "origin/main") == "TASKS.md"
    assert "| 0601 | T1 | running |" in on_github(a)


def test_two_chats_two_rows_at_the_same_moment(two, monkeypatch):
    a, b = two
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(b, "TASKS.md", "| T2 | open", "| T2 | running b")
    real, raced = pt.ci_status.push_claim, []

    def push(*args, **kw):
        if not raced:                             # b is quicker, between a's look at main and its push
            raced.append(1)
            cwd = os.getcwd()
            assert go(b, "TASKS.md")[0] == 0
            os.chdir(cwd)
        return real(*args, **kw)
    monkeypatch.setattr(pt.ci_status, "push_claim", push)
    code, out = go(a, "TASKS.md")
    assert code == 0 and raced, out
    got = on_github(a)
    assert "| T1 | running a |" in got and "| T2 | running b |" in got


def test_the_same_row_is_refused_by_name(two):
    a, b = two
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(b, "TASKS.md", "| T1 | open", "| T1 | running b")
    assert go(b, "TASKS.md")[0] == 0
    code, out = go(a, "TASKS.md")
    assert code == 1 and "0601" in out and "running b" in out and "running b" in on_github(a)


def test_my_own_second_change_goes_and_takes_nothing_else_back(two):
    """"running", later "built": what stands on main is this checkout's own last push."""
    a, b = two
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(a, "TASKS.md", "| T3 | open", "| T3 | running a")
    assert go(a, "TASKS.md")[0] == 0
    change(b, "TASKS.md", "| T2 | open", "| T2 | running b")
    assert go(b, "TASKS.md")[0] == 0
    change(a, "TASKS.md", "| T1 | running a", "| T1 | built")
    code, out = go(a, "TASKS.md")
    got = on_github(a)
    assert code == 0 and all(x in got for x in ("| T1 | built |", "| T2 | running b |", "| T3 | running a |")), out
    git(a, "checkout", "--", "TASKS.md")                                  # set back: T3 is "open" here, nobody meant that
    change(a, "TASKS.md", "| T1 | open", "| T1 | ready")
    code, out = go(a, "TASKS.md")
    assert code == 1 and "--base" in out and "| T3 | running a |" in on_github(a)
    change(b, "TASKS.md", "| T4 | open", "| T4 | running b")
    assert go(b, "TASKS.md")[0] == 0
    change(b, "TASKS.md", "| T4 | running b", "| T4 | built b")
    write(a, "TASKS.md", on_github(a).replace("| T4 | running b", "| T4 | the lead's words") + "\n")
    assert go(a, "TASKS.md", base="origin/main")[0] == 0
    code, out = go(b, "TASKS.md")                                         # my last push, but somebody changed it since
    assert code == 1 and "the lead's words" in out and "the lead's words" in on_github(a)


def test_a_row_that_moved_to_done_is_refused_not_dropped(two):
    a, b = two
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(b, "TASKS.md", "| 0601 | T1 | open |\n", "")
    change(b, "TASKS.md", "| 0590 |", "| 0601 | T1 | 0.2.501 |\n| 0590 |")
    assert go(b, "TASKS.md")[0] == 0
    code, out = go(a, "TASKS.md")
    assert code == 1 and "0601" in out


def test_other_cells_of_one_row_and_a_new_row_stand_together(two):
    a, b = two
    change(a, "TASKS.md", "| 0601 | T1 | open |", "| 0601 | T1 | running |\n| 0609 | New | open |")
    change(b, "TASKS.md", "| 0601 | T1 |", "| 0601 | T1 better |")
    assert go(b, "TASKS.md")[0] == 0 and go(a, "TASKS.md")[0] == 0
    got = on_github(a)
    assert "| 0601 | T1 better | running |" in got and "| 0609 | New | open |" in got


def test_only_what_changed_since_the_last_commit_goes(two):
    """The branch's own report row (Done, "train") must not reach main before the train lands it."""
    a, _ = two
    change(a, "TASKS.md", "| 0590 |", "| 0601 | T1 | train |\n| 0590 |")
    git(a, "commit", "-qam", "report")
    assert go(a, "TASKS.md")[0] == 1                                       # nothing uncommitted: it says so
    change(a, "TASKS.md", "| T2 | open", "| T2 | running")
    assert go(a, "TASKS.md")[0] == 0
    got = on_github(a)
    assert "| T2 | running |" in got and "train" not in got
    change(a, "tasks/0601-x.md", "two", "2")
    git(a, "commit", "-qam", "brief")
    assert go(a, "tasks/0601-x.md", base="HEAD^")[0] == 0 and "\n2\n" in on_github(a, "tasks/0601-x.md")


def test_other_files_line_by_line_new_ones_and_pictures(two):
    a, b = two
    change(a, "tasks/0601-x.md", "one", "1")
    change(b, "tasks/0601-x.md", "three", "3")
    write(a, "tasks/0609_prep/DESIGN.md", "new\n")
    with open(os.path.join(a, "tasks/0609_prep/p.png"), "wb") as fh:
        fh.write(b"\x89PNG\r\n\x00\xff")
    assert go(b, "tasks/0601-x.md")[0] == 0
    code, out = go(a, "tasks/0601-x.md", "tasks/0609_prep/DESIGN.md", "tasks/0609_prep/p.png")
    assert code == 0, out
    assert on_github(a, "tasks/0601-x.md") == "# 0601\n\n1\n\ntwo\n\n3"
    git(a, "add", "tasks/0609_prep/p.png")                                 # byte for byte
    assert git(a, "rev-parse", "origin/main:tasks/0609_prep/p.png") == git(a, "rev-parse", ":tasks/0609_prep/p.png")
    change(b, "tasks/0601-x.md", "one", "eins")
    code, out = go(b, "tasks/0601-x.md")
    assert code == 1 and "tasks/0601-x.md" in out and "same lines" in out


@pytest.mark.parametrize("path", ["CLAUDE.md", "tools/x.py", "tasks/../CLAUDE.md", "tasks/TRAIN.md", "tasks/MERGING.md",
                                  "tasks/QUEUE.md", "tasks", "tasks/nothing.md", "../out.md", "tasks/link.md"])
def test_every_other_path_is_refused(two, path):
    a, _ = two
    for p in ("CLAUDE.md", "tools/x.py", mt.TRAIN):
        write(a, p, "x\n")
    write(a, "../out.md", "x\n")
    os.symlink("../CLAUDE.md", os.path.join(a, "tasks/link.md"))
    head = git(a, "ls-remote", "origin", "refs/heads/main")
    change(a, "TASKS.md", "| T1 | open", "| T1 | running")
    code, out = go(a, "TASKS.md", path)
    assert code == 1 and "Not pushed" in out and git(a, "ls-remote", "origin", "refs/heads/main") == head


def test_push_claim_never_pushes_a_commit_with_other_files(two, monkeypatch):
    """Whatever stands in the way of a clean commit (here a hook that stages a removal) – it is looked at before the push."""
    a, _ = two
    hook = os.path.join(a, ".git", "hooks", "pre-commit")
    write(a, ".git/hooks/pre-commit", "#!/bin/sh\ngit rm -q --cached CHANGELOG.md\n")
    os.chmod(hook, 0o755)
    change(a, "TASKS.md", "| T1 | open", "| T1 | running")
    code, out = go(a, "TASKS.md")
    assert code == 1 and "CHANGELOG.md" in out and "| T1 | open |" in on_github(a)
