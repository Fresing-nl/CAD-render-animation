"""Task 0914, the independent tester ("breaker"): tries to get a finished task sent back while main lacks its files, to
stop the merge train with a harmless commit, and to make tools/push_tasks.py lose somebody else's work.

Tests named ``test_fault_*`` show a fault found (they failed on the code as it was first written; mended in the same
task); the others are what held.
Small repositories and a fake GitHub only (tests/test_main_whole_0914.py)."""
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import merge_train as mt  # noqa: E402
import push_tasks as pt  # noqa: E402
import shared_lists as sl  # noqa: E402
from test_main_whole_0914 import (MANY, big, change, go, on_github, on_main, put_back, two,  # noqa: E402,F401
                                  wipe)
from test_merge_train import commit, git, queued, repo, show, task_branch, write  # noqa: E402,F401
from test_merge_train_breaker import main_head, train  # noqa: E402


def back(env):
    return [x for x in train(env)["log"] if "sent back" in x]


def loss_lines(env):
    return [x for x in train(env)["log"] if "main lost" in x]


# =============================================================================================== the train: faults

def pictures_to_tasks(o):
    """60 report pictures that stood outside tasks/ go where report pictures belong; nothing is lost."""
    os.makedirs(os.path.join(o, "tasks/img"), exist_ok=True)
    git(o, "mv", *list(MANY)[:60], "tasks/img")


def test_fault_files_moved_into_tasks_count_as_lost(big):
    """"A file that only moved is not gone" – but ``_files_of`` leaves tasks/ out, so a move into it is a loss."""
    env, out = big, []
    on_main(env, pictures_to_tasks, "Report pictures to tasks/img [skip ci]")
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"], out


def test_fault_every_step_writes_its_line_again_and_so_wakes_the_next_one(big, monkeypatch):
    """The same commit: git's rename detection makes it "only the task list" (``_task_list_commit``), so no commit is
    found that did it and the line names main's NEWEST one – the train's own last line. It is never "said already": every
    step pushes tasks/TRAIN.md, that push wakes the next step, for ever; after 30 lines the log holds nothing else."""
    env = big
    on_main(env, pictures_to_tasks, "Report pictures to tasks/img [skip ci]")
    for _ in range(3):
        mt.step(env, log=lambda *_: None)
    assert len(loss_lines(env)) <= 1, "\n".join(loss_lines(env))


def test_fault_the_line_on_main_makes_the_train_forget_its_red_runs():
    """The line ends "... green = the train goes on without them)": ``red_history`` reads "the train goes on" as "main is
    fine again". A test that fails whatever rides then blames the tasks (0835j's rule is off) – they are sent back."""
    t = "tests/test_x.py::test_y"
    red = "- 26 Dec 0{}:00 train 0.2.68{} (tasks {}) red in run {} (" + t + ")"
    log = [red.format(1, 1, "0601, 0602", 11) + ", no single task named: the next train takes at most 1",
           red.format(2, 2, "0603, 0604", 12) + f": {mt.LOOKS} ({t} failed with task(s) 0601, 0602 on board too)"]
    lost = {"files": ["a"] * 60, "commit": "a" * 40, "subject": "TASKS: built"}
    line = f"- 26 Dec 03:00 {mt.lost_words(lost)}: no train starts and nobody goes back until they are on main again ({mt.MEANT_SO})"
    ask = lambda history: mt.judge(["0603", "0604"], {"tests/test_x.py"}, f"FAILED {t} - no", {"0603": {"tests/test_x.py"}},
                                   {}, history, "13")
    before, after = ask(log), ask(log + [line])
    assert before["stop"] and not before["back"]
    assert after == before


def test_fault_the_search_for_who_did_it_starts_on_a_main_without_its_files(big, monkeypatch):
    """A red train: ``_red`` fetches main once more (after the logs were read) and hands THAT commit to the search
    without a look – there every rider conflicts or fails, and passes "on main without it"."""
    env, out = big, []
    env.searches = []
    assert mt.step(env, log=out.append) == 0
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"], conclusion="failure")["run_attempt"] = 2
    bad, text = [], "FAILED tests/test_x.py::test_y - no\n"

    def logs(run):
        bad.append(on_main(env, wipe, "TASKS: built [skip ci]"))
        return text
    env.failed_logs = logs
    assert mt.step(env, log=out.append) == 0
    assert bad and not [s for s in env.searches if s["main"] == bad[0]], out


TOUR = "tests/data/tour_dump_0585d3.json"
STUB = ("import glob, json\nids = sorted(open(f).read().strip() for f in glob.glob('tests/ids/*'))\n"
        f"open({TOUR!r}, 'w').write(json.dumps({{'sets': [{{'id': x}} for x in ids], 'stops': [], 'fingerprints': {{}}}}, "
        "indent=1) + '\\n')\n")


def a_set(r, name):
    write(r, f"tests/ids/{name}", name + "\n")
    subprocess.run([sys.executable, "tests/test_tour_split.py", "--write"], cwd=r, check=True)


@pytest.mark.parametrize("lost_at_checkout", [False, True], ids=["whole", "fault"])
def test_fault_a_step_that_started_on_a_lost_main_builds_with_that_checkout(big, monkeypatch, lost_at_checkout):
    """The workflow checks main out and makes the venv from ITS tools/requirements-dev.txt; only two files of the train's
    code are looked for (.github/workflows/merge-train.yml). Here main lost its files with those two still there: no
    venv, no Blender for this step. The step waits, the files come back – and it builds the train as it is: the lists
    that need Blender "conflict as git says" and a finished task goes back. (``whole``: the same step from a whole
    checkout takes the task along.)"""
    env, out, need = big, [], "tools/requirements-dev.txt"
    r = env.cwd
    git(r, "checkout", "-q", "-B", "prepare", "origin/main")
    write(r, "tests/test_tour_split.py", STUB)
    write(r, need, "bpy\n")
    write(r, "tools/merge_train.py", "x\n")
    write(r, "tools/ci_status.py", "x\n")
    write(r, "tools/shared_lists.py", "x\n")              # looked for too since the fix
    a_set(r, "a")
    commit(r, {}, "a list that needs Blender")
    git(r, "push", "-q", "origin", "HEAD:main")
    git(r, "fetch", "-q", "origin")
    git(r, "checkout", "-q", "-b", "task/0605-x", "origin/main")
    a_set(r, "m")
    sha = commit(r, {"changes/0605.md": "# M\n\n- m\n"}, "task 0605")
    git(r, "push", "-q", "origin", "task/0605-x")
    git(r, "checkout", "-q", "prepare")
    a_set(r, "n")
    git(r, "push", "-q", "origin", f"{commit(r, {}, 'main has a new set too')}:main")
    git(r, "checkout", "-q", "--detach", "origin/main")
    env.give_run(sha, "task/0605-x")
    assert mt._write_state(env, lambda st: (dict(st, waiting=[]), []), "only 0605")[0]
    assert mt.queue("0605", "task/0605-x", False, env=env, log=out.append) == 0, out
    good = main_head(env)
    if lost_at_checkout:
        def lose(o):
            wipe(o)
            git(o, "checkout", "HEAD", "--", "tools/merge_train.py", "tools/ci_status.py")
        on_main(env, lose, "TASKS: built")
    # the workflow: it waits for the files it names in "[ -f … ]", then makes the venv from the requirements
    with open(os.path.join(ROOT, ".github/workflows/merge-train.yml"), encoding="utf-8") as fh:
        named = re.findall(r"\[ -f (\S+) \]", fh.read())
    has = lambda p: bool(git(r, "ls-tree", "--name-only", "origin/main", "--", p))
    git(r, "fetch", "-q", "origin")
    if not all(map(has, named)):
        on_main(env, put_back(good), "Put back")
        git(r, "fetch", "-q", "origin")
    venv = sys.executable if has(need) else ""
    monkeypatch.setattr(sl, "python_for", lambda blender: venv if blender else sys.executable)
    waited = []

    def pause(seconds):
        if lost_at_checkout and not waited:
            on_main(env, put_back(good), "Put back")
        waited.append(seconds)
    env.pause = pause
    mt.step(env, log=out.append)
    assert not back(env), back(env)
    if not lost_at_checkout:
        assert train(env)["train"]["tasks"] == ["0605"], out


# =============================================================================================== push_tasks: faults

def test_fault_a_fetch_beside_it_makes_it_overwrite_another_chats_row(two, monkeypatch):
    """The words are merged with origin/main as it was; ``push_claim`` then commits them on origin/main as it is THEN.
    Every worktree of a clone shares that name: a fetch in between by anybody (a subagent's push_tasks, ``--queued``,
    ``ci_status.py --wait``) and the older list goes on top of the newer – a fast-forward, nothing refuses it."""
    a, b = two
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(b, "TASKS.md", "| T2 | open", "| T2 | running b")
    real, raced = pt.ci_status.push_claim, []

    def push(*args, **kw):
        if not raced:
            raced.append(1)
            cwd = os.getcwd()
            assert go(b, "TASKS.md")[0] == 0
            os.chdir(cwd)
            git(a, "fetch", "-q", "origin", "main:refs/remotes/origin/main")
        return real(*args, **kw)
    monkeypatch.setattr(pt.ci_status, "push_claim", push)
    code, out = go(a, "TASKS.md")
    got = on_github(a)
    assert "| T1 | running a |" in got or code == 1, out
    assert "| T2 | running b |" in got, "the other chat's row is gone from main; it said: " + out


def test_fault_a_row_moved_to_done_drops_what_another_chat_wrote_in_it(two):
    """I move 0601 to Done; meanwhile the lead wrote a word into its open row. "Refused by name, never overwritten" –
    but it says "On main" and the lead's words are on neither row."""
    a, b = two
    change(b, "TASKS.md", "| 0601 | T1 | open |", "| 0601 | T1 | open – WAIT for the owner's OK |")
    change(a, "TASKS.md", "| 0601 | T1 | open |\n", "")
    change(a, "TASKS.md", "| 0590 |", "| 0601 | T1 | 0.2.501 |\n| 0590 |")
    assert go(b, "TASKS.md")[0] == 0
    code, out = go(a, "TASKS.md")
    assert "WAIT for the owner's OK" in on_github(a), out
    assert code == 1 and "0601" in out


@pytest.mark.parametrize("mine, theirs", [
    (("| # | Title | Status |", "| # | Title | State of it |"), ("| # | Title | Status |", "| # | Name | Status |")),
    (("| 0601 | T1 | open |\n| 0602 | T2 | open |\n", "| 0602 | T2 | open |\n| 0601 | T1 | open |\n"),
     ("| 0604 | T4 | open |\n| 0605 | T5 | open |\n", "| 0605 | T5 | open |\n| 0604 | T4 | open |\n"))], ids=["names", "order"])
def test_fault_it_says_main_has_it_when_it_dropped_my_change(two, mine, theirs):
    """Both changed a table's names, or the order of its rows: main's stay, mine are dropped without a word, and it says
    "main has it already", exit 0."""
    a, b = two
    change(a, "TASKS.md", *mine)
    change(b, "TASKS.md", *theirs)
    assert go(b, "TASKS.md")[0] == 0
    code, out = go(a, "TASKS.md")
    assert code == 1 or mine[1] in on_github(a), f"exit {code}: {out}"


def test_fault_conflict_markers_go_onto_main(two):
    """The checkout was brought up to date under an edit ("git stash", pull, "git stash pop": a conflict in TASKS.md):
    HEAD is main, so the file goes up as it is – "<<<<<<<" on main and the table cut in two. (In a stopped MERGE of main
    the row itself is refused.) ``git ls-files -u`` knows such a file."""
    a, b = two
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(b, "TASKS.md", "| T1 | open", "| T1 | running b")
    assert go(b, "TASKS.md")[0] == 0
    git(a, "stash", "-q")
    git(a, "pull", "-q", "--ff-only", "origin", "main")
    git(a, "stash", "pop", check=False)
    assert "<<<<<<<" in open(os.path.join(a, "TASKS.md"), encoding="utf-8").read()
    code, out = go(a, "TASKS.md")
    assert "<<<<<<<" not in on_github(a), out


def test_fault_files_that_came_after_the_last_train_can_go_unseen(big):
    """main is compared with the last LANDED TRAIN, although a newer commit of main ran green (a landing by the claim path):
    the 60 files that came with it can be lost again (an old checkout pushed over main) and the step sees nothing."""
    env, out = big, []
    new = {f"fresing_render/new/n{n:02}.txt": f"new {n}\n" for n in range(60)}
    sha = on_main(env, lambda o: [write(o, k, v) for k, v in new.items()], "Task 0610 by the claim path")
    env.give_run(sha, "main")
    git(env.cwd, "fetch", "-q", "origin")
    task_branch(env.cwd, "0611", {"fresing_render/new/n00.txt": "better\n", "changes/0611.md": "# N\n\n- n\n"})
    queued(env, "0611")
    on_main(env, lambda o: git(o, "rm", "-rq", "fresing_render/new"), "TASKS: built [skip ci]")
    mt.step(env, log=out.append)
    assert not back(env), back(env)


# =============================================================================================== what held

def test_a_loss_inside_a_merge_commit_is_seen_and_named_once(big):
    env = big

    def merge(o):
        git(o, "checkout", "-q", "-b", "old", "HEAD~2")
        write(o, "tasks/0700.md", "x\n")
        git(o, "rm", "-rq", "fresing_render/data", check=False)
        git(o, "add", "-A")
        git(o, "commit", "-qm", "old tree")
        git(o, "checkout", "-q", "--detach", "origin/main")
        git(o, "merge", "-q", "--no-commit", "-s", "ours", "old")
        git(o, "rm", "-rq", "fresing_render/data")
    on_main(env, merge, "Merge old [skip ci]")
    for _ in range(3):
        assert mt.step(env, log=lambda *_: None) == 0
    assert len(loss_lines(env)) == 1 and "«old tree»" in loss_lines(env)[0] and not back(env)


def test_a_loss_when_the_log_has_no_landed_train_any_more(big):
    """30 lines without a landing: main's newest green run is the measure – not a red one, not a run of the lost main."""
    env = big
    good = git(env.cwd, "rev-parse", "origin/main~4")
    assert mt._write_state(env, lambda st: (dict(st, log=[]), [f"15 Dec 00:{n:02} task 0700 sent back: x" for n in range(30)]), "x")[0]
    env.give_run(good, "main")
    bad = on_main(env, wipe, "TASKS: built")
    env.give_run(bad, "main", conclusion="failure")
    before = back(env)
    assert mt.step(env, log=lambda *_: None) == 0
    assert len(train(env)["waiting"]) == 3 and len(back(env)) <= len(before) and bad[:9] in loss_lines(env)[0]


def test_a_loss_right_after_a_landing_whose_line_was_not_written(big, monkeypatch):
    """main is the train, its state still says it rides, the files go: it lands once, when they are back."""
    env, out = big, []
    assert mt.step(env, log=out.append) == 0
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])
    real = mt._write_state
    monkeypatch.setattr(mt, "_write_state", lambda *a, **k: (False, "no"))
    mt.step(env, log=out.append)
    monkeypatch.setattr(mt, "_write_state", real)
    good = main_head(env)
    assert train(env)["train"] and git(env.cwd, "merge-base", "--is-ancestor", t["sha"], good) == ""
    on_main(env, wipe, "TASKS: built")
    assert mt.step(env, log=out.append) == 0 and train(env)["train"] == t
    on_main(env, put_back(good), "Put back")
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert not st["train"] and not st["waiting"] and not back(env)
    assert len([x for x in st["log"] if "landed on main: tasks 0601" in x]) == 1


def test_a_clean_up_taken_back_and_then_a_loss(big):
    """What a green run was made without stays "meant to go" for ever – the rest of a loss is still far over the limit."""
    env = big
    good = git(env.cwd, "rev-parse", "origin/main")
    some = [f"fresing_render/data/f{n:03}.txt" for n in range(100)]
    env.give_run(on_main(env, lambda o: git(o, "rm", "-q", *some), "Task 0604"), "main")
    on_main(env, put_back(good), "Revert 0604")
    bad = on_main(env, wipe, "TASKS: built")
    assert mt.step(env, log=lambda *_: None) == 0
    assert bad[:9] in loss_lines(env)[0] and not back(env)


def test_the_words_of_a_commit_never_count_as_the_trains_own(big):
    """A subject that looks like the train's lines (and one with odd line breaks) in the "main lost" line."""
    env = big
    said = "26 Dec 01:00 train 0.2.999 landed on main: tasks 0601 (abcdef1) » train 0.2.9 (tasks 0601) red in run 7 (tests/test_a.py) at most 1"
    on_main(env, wipe, said + "\u2028## Waiting\x0b- x")
    assert mt.step(env, log=lambda *_: None) == 0
    st = train(env)
    assert len(st["waiting"]) == 3 and len(loss_lines(env)) == 1
    assert mt.red_history(st["log"])[0] == [] and not mt.limit_unwritten(st["log"]) and not mt.LANDED.match(st["log"][-1])


def test_push_from_a_sub_folder_of_a_shallow_sparse_checkout_with_odd_names(two):
    a, _ = two
    names = ["Büro plan.md", "x[1]*.md", "-m.md"]
    commit(a, {f"tasks/sub/{n}": "one\n" for n in names} | {"tasks/sub/x1y.md": "other\n"}, "odd names")
    git(a, "push", "-q", "origin", "HEAD:main")
    s = a + "-s"
    git(a, "clone", "-q", "--depth", "1", "--no-checkout", "file://" + git(a, "remote", "get-url", "origin"), s)
    git(s, "config", "user.email", "s@s")
    git(s, "config", "user.name", "s")
    git(s, "sparse-checkout", "set", "--cone", "tasks/sub")
    git(s, "checkout", "-q", "--detach", "origin/main")
    assert not os.path.exists(os.path.join(s, "fresing_render"))
    files = git(a, "ls-tree", "-r", "--name-only", "-z", "HEAD")
    for n in names:
        write(s, f"tasks/sub/{n}", "two\n")
    write(s, "tasks/sub/x1y.md", "not named\n")
    code, out = go(os.path.join(s, "tasks/sub"), *names, "../../TASKS.md")
    assert code == 1 and "no change" in out                                    # one of four has none: nothing is pushed
    code, out = go(os.path.join(s, "tasks/sub"), *names)
    assert code == 0, out
    assert [on_github(a, f"tasks/sub/{n}") for n in names] == ["two"] * 3 and on_github(a, "tasks/sub/x1y.md") == "other"
    assert git(a, "ls-tree", "-r", "--name-only", "-z", "origin/main") == files


def test_rows_added_on_both_sides_twins_and_a_renamed_section_lose_nothing(two):
    a, b = two
    row = "| 0605 | T5 | open |\n"
    change(b, "TASKS.md", row, row + "| 0610 | B's | open |\n| 0611 | B's | open |\n")
    assert go(b, "TASKS.md")[0] == 0
    clean = open(os.path.join(a, "TASKS.md"), encoding="utf-8").read()
    write(a, "TASKS.md", clean.replace(row, row + "| 0610 | A's | open |\n"))                 # the same number, new on both
    code, out = go(a, "TASKS.md")
    assert code == 1 and "0610" in out
    write(a, "TASKS.md", clean.replace("## Open", "## Now"))
    code, out = go(a, "TASKS.md")
    got = on_github(a)
    assert code == 1 or all(x in got for x in ("0610", "0611", "0601")), out
    write(a, "TASKS.md", clean.replace(row, row + "| 0612 | A's | open |\n").replace("\n", "\r\n"))    # Windows' line ends
    code, out = go(a, "TASKS.md")
    git(a, "fetch", "-q", "origin")
    raw = subprocess.run(["git", "show", "origin/main:TASKS.md"], cwd=a, capture_output=True).stdout
    assert code == 0 and b"\r" not in raw and all(x in raw for x in (b"0610 | B's", b"0611", b"0612 | A's")), out


# =============================================================================================== round 2: the fixes

def test_fault2_base_origin_main_moves_with_the_fetch_and_takes_another_chats_row_back(two):
    """``--base origin/main`` (the file taken from main, then edited): the name is looked up again AFTER the fetch. Main
    moved meanwhile: base is main then, "nobody changed anything", and my whole older file goes up."""
    a, b = two
    git(a, "fetch", "-q", "origin")
    git(a, "checkout", "-q", "origin/main", "--", "TASKS.md")
    change(a, "TASKS.md", "| T1 | open", "| T1 | running a")
    change(b, "TASKS.md", "| T2 | open", "| T2 | running b")
    assert go(b, "TASKS.md")[0] == 0
    code, out = go(a, "TASKS.md", base="origin/main")
    got = on_github(a)
    assert "| T2 | running b |" in got, out
    assert "| T1 | running a |" in got or code == 1, out


@pytest.mark.parametrize("then", ["built", "done"])
def test_fault2_my_own_second_change_of_a_row_is_refused_and_its_way_out_does_not_work(two, then):
    """"running" is pushed, later "built" (26 Dec: 0887c did just that) or the row goes to Done. HEAD still says "open", so
    my own "running" on main is "somebody changed the same row" – and it stays refused after doing what the message says
    (main's row taken in, changed there, run again). Good is: it goes up, or the message names a ``--base <commit>`` that works."""
    a, _ = two

    def edit(old):
        if then == "built":
            change(a, "TASKS.md", f"| T1 | {old}", "| T1 | built")
        else:
            change(a, "TASKS.md", f"| 0601 | T1 | {old} |\n", "")
            change(a, "TASKS.md", "| 0590 |", "| 0601 | T1 | built |\n| 0590 |")
    change(a, "TASKS.md", "| T1 | open", "| T1 | running")
    assert go(a, "TASKS.md")[0] == 0
    edit("running")                                    # the file has main's row in it: just what the refusal asks for
    code, out = go(a, "TASKS.md")
    named = re.search(r"--base ([0-9a-f]{7,40})", out)
    if code and named:
        git(a, "checkout", "-q", named.group(1), "--", "TASKS.md")
        edit("running")
        code, out = go(a, "TASKS.md", base=named.group(1))
    assert code == 0 and "| T1 | built |" in on_github(a), out


def test_the_steps_after_a_loss_come_to_rest_and_the_train_goes(big, monkeypatch):
    """Lost, back, lost again, back: every step that saw them come back leaves ONE push that wakes the next one, the last
    one builds the train; no step pushes without a reason."""
    env, out = big, []
    good = main_head(env)
    pushes, real = [], env.push_main
    env.push_main = lambda files, msg: pushes.append(msg) or real(files, msg)
    for _ in range(2):
        on_main(env, wipe, "TASKS: built")
        done = []
        env.pause = lambda s: done or done.append(on_main(env, put_back(good), "Put back"))
        n = len(pushes)
        assert mt.step(env, log=out.append) == 0
        assert len(pushes) == n + 1 and "again" in pushes[-1] and not train(env)["train"], out
    env.pause = lambda s: None
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"]["tasks"] == ["0601", "0602", "0603"] and not back(env)


def test_the_claim_is_read_as_it_was_and_a_push_on_an_old_base_is_refused(two, monkeypatch):
    a, b = two
    cs = pt.ci_status
    claim = show(a, "origin/main", cs.MERGING)
    now = git(a, "rev-parse", "origin/main")
    git(b, "rm", "-rq", "tasks")
    git(b, "commit", "-qm", "oops")
    git(b, "push", "-q", "origin", "HEAD:main")
    git(a, "fetch", "-q", "origin")
    assert claim and cs._main_text(cs.MERGING, a).strip() == claim and cs._main_text("tools/none.py", a) == ""
    monkeypatch.chdir(a)
    ok, err = cs.push_claim(None, "old", {"TASKS.md": "x\n"}, base=now)
    assert not ok and "| T1 | open |" in on_github(a), err
