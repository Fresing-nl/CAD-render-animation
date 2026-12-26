"""Task 0853: TASKS.md merged row by row (tools/task_list.py), in the train, ``--settle``, ``--land``, a plain git
merge and ``--queue``; and the step dump written again without hiding a difference (tools/shared_lists.py)."""

import copy
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402
import steps_dump_0585g as D  # noqa: E402
import task_list as tl  # noqa: E402

OPEN = {"0601": "open", "0602": "open", "0603": "open – after 0601", "0604": "running"}
DONE = {"0590": "0.2.590", "0591": "0.2.591"}


def tasks(rows=OPEN, done=DONE, above=(), text="Lanes: A.\n"):
    """A small TASKS.md; a row's value is its status / version. ``above``: Done rows put above the table's line."""
    row = lambda k: f"| {k} | **Task {k}** – words | {done[k]} |"
    return ("# Tasks\n\n" + text + "\n## Open and running\n\n| # | Task | Who | Status | File |\n| --- | --- | --- | --- | --- |\n"
            + "".join(f"| {k} | **Task {k}** | worker | {v} | tasks/{k}-x.md |\n" for k, v in rows.items())
            + "\n## Done\n\n| # | Task | Version |\n" + "".join(row(k) + "\n" for k in above) + "| --- | --- | --- |\n"
            + "".join(row(k) + "\n" for k in done if k not in above) + "\nDetails: `CHANGELOG.md`.\n")


def without(d, *keys, **more):
    return {**{k: v for k, v in d.items() if k not in keys}, **{k[1:]: v for k, v in more.items()}}


def top(d, **new):
    return {**{k[1:]: v for k, v in new.items()}, **d}


def merged(base, ours, theirs, side="theirs", clashes=None):
    text = tl.merge(base, ours, theirs, lambda *x: mt.merge_words_of(*x, side), side=side, clashes=clashes)
    assert tl.lost(base, ours, theirs, text) == [] and "\x01" not in text and "\r" not in text
    return text


def rows(text, name):
    return {k: tl.cells(r)[3 if name != "Done" else 2].strip() for k, r in tl.parse(text)[1][name].rows.items()}


# ------------------------------------------------------------------------------------------------ the row merge

def test_the_real_list_reads_and_writes_back_to_the_byte():
    text = open(os.path.join(ROOT, "TASKS.md"), encoding="utf-8", newline="").read()
    words, tables = tl.parse(text)
    assert tl.join(words, tables) == text
    assert len(tables["Open and running"].rows) > 100 and len(tables["Done"].rows) > 100


def test_two_tasks_that_each_move_their_row_to_the_top_of_done_keep_everybodys():
    """Train 0.2.646: one task had moved its own row inside Done, others had put rows at the same place – 15 went."""
    base = tasks(done=top(DONE, _0600="train"))
    ours = tasks(without(OPEN, "0601"), top(DONE, _0601="train", _0599="train", _0600="0.2.600"))
    theirs = tasks(without(OPEN, "0602"), {"0602": "train", "0591": "0.2.591", "0600": "train", "0590": "0.2.590"})
    got = merged(base, ours, theirs)
    assert rows(got, "Open and running") == without(OPEN, "0601", "0602")
    assert rows(got, "Done") == {"0602": "train", "0601": "train", "0599": "train", "0600": "0.2.600", **DONE}


def test_a_row_both_changed_takes_each_sides_cells_and_the_tasks_words_where_both_did():
    base = tasks()
    ours = tasks(without(OPEN, _0603="open – can start")).replace("**Task 0603** |", "**Task 0603, new title** |")
    theirs = tasks(without(OPEN, _0603="running (23 Dec)"))
    clashes = []
    got = merged(base, ours, theirs, clashes=clashes)
    assert "| 0603 | **Task 0603, new title** | worker | running (23 Dec) |" in got
    assert clashes == ["0603 under Open and running"]
    assert "| 0603 | **Task 0603, new title** | worker | open – can start |" in merged(base, ours, theirs, "ours")


@pytest.mark.parametrize("side", ["ours", "theirs"])
def test_a_landed_task_never_comes_back_to_the_open_list(side):
    base = tasks()
    landed = tasks(without(OPEN, "0601"), top(DONE, _0601="0.2.601"))
    other = tasks(without(OPEN, _0601="open – can start"))
    for two in ((landed, other), (other, landed)):
        got = merged(base, *two, side=side)
        assert "0601" not in rows(got, "Open and running") and rows(got, "Done")["0601"] == "0.2.601"


def test_a_version_never_turns_back_into_train():
    base = tasks()
    main = tasks(without(OPEN, "0601"), top(DONE, _0601="0.2.601 (22 Dec)"))
    old = tasks(without(OPEN, "0601"), top(DONE, _0601="train"))
    assert rows(merged(base, main, old), "Done")["0601"] == "0.2.601 (22 Dec)"
    assert rows(merged(base, old, main, "ours"), "Done")["0601"] == "0.2.601 (22 Dec)"


def test_a_row_taken_out_on_purpose_goes_and_one_the_other_side_changed_is_the_tasks():
    base, out = tasks(), tasks(without(OPEN, "0604"))
    assert "0604" not in rows(merged(base, base.replace("Lanes: A.", "Lanes: B."), out), "Open and running")
    changed = tasks(without(OPEN, _0604="waits"))
    assert "0604" not in rows(merged(base, changed, out), "Open and running")
    assert rows(merged(base, out, changed), "Open and running")["0604"] == "waits"


def test_windows_line_ends_rows_above_the_line_and_a_row_behind_a_blank_line():
    base = tasks()
    ours = tasks(done=top(DONE, _0600="train"), above=("0600",))
    theirs = tasks(without(OPEN, "0602"), top(DONE, _0602="train")).replace("\n", "\r\n")
    got = merged(base, ours, theirs)
    assert list(rows(got, "Done")) == ["0602", "0600", "0590", "0591"]
    assert "| # | Task | Version |\n| --- | --- | --- |\n| 0602 |" in got
    gap = base.replace("| 0591 |", "\n| 0591 |")
    assert "0591" in rows(gap, "Done")


def test_the_text_round_the_tables_is_merged_as_before():
    base = tasks(text="Lane A.\nLane B.\n")
    got = merged(base, tasks(text="Lane A: 0601.\nLane B.\n"), tasks(text="Lane A.\nLane B: 0602.\n"))
    assert "Lane A: 0601.\nLane B: 0602.\n" in got


def test_a_lost_row_and_a_row_with_old_words_are_named():
    base = tasks()
    ours, theirs = tasks(done=top(DONE, _0600="0.2.600")), tasks(without(OPEN, _0603="running"))
    assert tl.lost(base, ours, theirs, tasks()) == [
        "the row of 0603 under Open and running is not what the side that changed it has",
        "the row of 0600 under Done is lost"]
    assert tl.lost(base, ours, theirs, tasks(), by_hand=True) == ["the row of 0600 under Done is lost"]


def test_a_landed_task_has_one_row_under_done_with_the_version():
    text = tasks(without(OPEN, _0601="done", _0602="running"), top(DONE, _0601="merge train", _0588="train",
                                                                   _0589="train (no version)"), above=("0601",))
    log = "# Changelog\n\n## 0.2.588 – 1 Dec 2026 – A thing (0588) · Another (0587)\n"
    got = tl.landed(text, ["0601", "0602", "0609"], "0.2.610", log, {"0609": "**No row**"})
    assert set(rows(got, "Open and running")) == {"0603", "0604"}
    assert rows(got, "Done") == {"0602": "0.2.610", "0609": "0.2.610", "0601": "0.2.610", "0588": "0.2.588",
                                 "0589": "train (no version)", **DONE}
    assert "| 0602 | **Task 0602**; tasks/0602-x.md | 0.2.610 |" in got and "| 0609 | **No row** | 0.2.610 |" in got
    assert tl.landed(got, ["0601"], "0.2.700", log) == got                       # a number stays
    assert rows(tl.landed(got, ["0601"], "0.2.700", "## 0.2.700 – x (task 0601)\n"), "Done")["0601"] == "0.2.700"
    assert rows(tl.landed(text, ["0601"], "", log), "Done")["0601"] == "no version"
    assert tl.landed("# Tasks\n\n| # | T |\n| --- | --- |\n| 0601 | a |\n", ["0601"], "0.2.1") == \
        "# Tasks\n\n| # | T |\n| --- | --- |\n| 0601 | a |\n"


# ------------------------------------------------------------------------------------------------ in git

def git(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "t@t")
    git(tmp_path, "config", "user.name", "t")
    (tmp_path / "TASKS.md").write_text(tasks())
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "base")
    return tmp_path


def side(repo, name, text):
    git(repo, "checkout", "-q", "-B", name, "main")
    (repo / "TASKS.md").write_text(text)
    git(repo, "commit", "-qam", name)
    return git(repo, "rev-parse", "HEAD")


def two(repo):
    a = side(repo, "a", tasks(without(OPEN, "0601"), top(DONE, _0601="train")))
    b = side(repo, "b", tasks(without(OPEN, "0602", _0603="open – can start"), top(DONE, _0602="train")))
    return a, b


BOTH = {"0601": "train", "0602": "train", **DONE}


def test_the_trains_merge_and_a_clean_git_merge_that_doubled_a_row(repo):
    a, b = two(repo)
    git(repo, "checkout", "-q", "--detach", a)
    assert mt._merge(str(repo), b, "Train: task 0602") == []
    got = (repo / "TASKS.md").read_text()
    assert rows(got, "Done") == dict(sorted(BOTH.items())) or rows(got, "Done").keys() == BOTH.keys()
    assert set(rows(got, "Open and running")) == {"0603", "0604"} and git(repo, "status", "--porcelain") == ""


def test_the_train_stops_on_a_lost_row_and_names_it(repo, monkeypatch):
    a, b = two(repo)
    monkeypatch.setattr(tl, "merge", lambda b_, o, t, w, side="", clashes=None: t)       # as before 0853
    git(repo, "checkout", "-q", "--detach", a)
    left = mt._merge(str(repo), b, "Train: task 0602")
    assert left == ["TASKS.md: the row of 0601 under Done is lost"] and git(repo, "rev-parse", "HEAD") == a
    assert git(repo, "status", "--porcelain") == ""


def test_settle_in_a_workers_merge_and_a_row_a_person_dropped(repo, capsys):
    a, b = two(repo)
    r = subprocess.run(["git", "-C", str(repo), "merge", a], capture_output=True, text=True)
    assert r.returncode == 1                                             # no driver in this clone: git stops
    assert mt.settle(str(repo)) == 0
    assert rows((repo / "TASKS.md").read_text(), "Done").keys() == BOTH.keys()
    (repo / "TASKS.md").write_text(tasks(without(OPEN, "0601", "0602"), top(DONE, _0602="train")))
    git(repo, "add", "-A")
    assert mt.settle(str(repo)) == 1 and "the row of 0601 under Done is lost" in capsys.readouterr().out
    git(repo, "commit", "-qm", "merge by hand")                          # --queue and --land say it too
    head = git(repo, "rev-parse", "HEAD")
    assert sl.lost_by_hand(str(repo), head, a) == ["TASKS.md: the row of 0601 under Done is lost"]
    (repo / "TASKS.md").write_text(tasks(without(OPEN, "0601", "0602"), BOTH))
    git(repo, "commit", "-qam", "put back")
    assert sl.lost_by_hand(str(repo), git(repo, "rev-parse", "HEAD"), a) == []


def test_a_plain_git_merge_with_the_driver(repo):
    a, b = two(repo)
    (repo / ".git" / "info" / "attributes").write_text("TASKS.md merge=frcounts\n")
    mt.install_driver(str(repo))
    git(repo, "merge", "-q", "--no-edit", a)                             # nothing both changed: no stop
    assert rows((repo / "TASKS.md").read_text(), "Done").keys() == BOTH.keys()
    c = side(repo, "c", tasks(without(OPEN, _0604="done")))
    side(repo, "d", tasks(without(OPEN, _0604="waits")))
    r = subprocess.run(["git", "-C", str(repo), "merge", c], capture_output=True, text=True)
    assert r.returncode == 1 and git(repo, "diff", "--name-only", "--diff-filter=U") == "TASKS.md"
    assert mt.settle(str(repo)) == 0 and rows((repo / "TASKS.md").read_text(), "Open and running")["0604"] == "waits"


# ------------------------------------------------------------------------------------------------ the step dump

def step(kind="JOINT", box=("title", "gap", "gap", "end"), **settings):
    draw = [[f"L/box{i}", "label", [], {"text": t}] for i, t in enumerate(box)]
    return {"kind": kind, "settings": {"start": 0.0, **settings}, "label": "Step", "label_scene": "Step",
            "instant": False, "end": 2.0, "row": [["L", "label", [], {"text": "Step"}]], "box": draw}


def dump(steps=None, value=1.0, frames=(1, 50), warnings=(), h="aa"):
    key = [2, h, [1.0, value, "BEZIER", "AUTO"], [50.0, 2.0, "BEZIER", "AUTO"]]
    return D.text_of({"errors": {}, "kinds_seen": ["JOINT"], "folder": "/tmp/x", "sets": {"crane": {"Boom up": {
        "steps": steps or [step()], "build": {"warnings": list(warnings), "frames": list(frames),
                                              "keys": {"objects:Boom:location:0": key}}}}}})


DUMP = "tests/data/steps_0585g/dump.json.gz"


def check(b, o, t, m):
    return [x.removeprefix(DUMP + ": ") for x in sl.check_merge(DUMP, b, o, t, m)]


def test_both_tasks_rows_in_one_step_box_come_out_and_a_lost_one_is_named():
    b, o = dump(), dump([step(box=("title", "gap", "gap", "camera", "end"))])
    t = dump([step(box=("title", "time", "gap", "end"))])
    good = dump([step(box=("title", "time", "gap", "camera", "end"))])
    assert check(b, o, t, good) == []
    lost = check(b, o, t, dump([step(box=("title", "time", "gap", "end"))]))
    assert len(lost) == 1 and lost[0].startswith("crane / Boom up / step 1 (JOINT): step box lost the row") \
        and "camera" in lost[0]
    more = check(b, o, t, dump([step(box=("title", "time", "gap", "camera", "what", "end"))]))
    assert len(more) == 1 and "a row nobody's change explains" in more[0] and "what" in more[0]
    twice = [dump([step(box=("title", "gap", "gap", x, "gap", "end"))]) for x in "ot"]        # both add a gap as well
    assert check(b, *twice, dump([step(box=("title", "gap", "gap", "o", "gap", "t", "gap", "end"))])) == []


def test_what_neither_task_changed_must_come_out_as_before():
    b, o, t = dump(), dump([step(box=("title", "o"))]), dump([step(box=("title", "t"))])
    m = lambda **k: dump([step(box=("title", "o", "t"), **k)])
    assert check(b, o, t, m()) == []
    assert check(b, o, t, m(start=0.5)) == [
        "crane / Boom up / step 1 (JOINT): setting start came out as 0.5, not 0.0 as before the merge"]
    assert check(b, o, t, m(new_field=1)) == []                          # a field of the app the old dumps never had
    d = json.loads(m())
    d["sets"]["crane"]["Boom up"]["build"]["frames"] = [1, 60]
    assert check(b, o, t, json.dumps(d)) == ["crane / Boom up / Build: frames came out as [1, 60], not [1, 50] as "
                                             "before the merge"]
    d = json.loads(m())
    del d["sets"]["crane"]
    assert "crane / Boom up / Build is lost" in check(b, o, t, json.dumps(d))


def test_rounding_on_another_processor_is_no_change_a_moved_key_is():
    b, o, t = dump(), dump([step(box=("title", "o"))]), dump([step(box=("title", "t"))])
    s = [step(box=("title", "o", "t"))]
    assert check(b, o, t, dump(s, value=1.00002, h="bb")) == []
    assert check(b, o, t, dump(s, value=1.2, h="bb"))[0].startswith("crane / Boom up / Build: curve objects:Boom")
    new, old = json.loads(dump(value=1.00002, h="bb")), json.loads(dump())
    assert D.keep_rounding(new, old) == ["crane / Boom up: objects:Boom:location:0"] and new == old
    moved = copy.deepcopy(json.loads(dump(value=1.2, h="bb")))
    assert D.keep_rounding(moved, old) == [] and moved != old


def test_the_dump_is_written_the_same_way_every_time_and_shared_out(tmp_path):
    data = json.loads(dump())
    D.write(data, str(tmp_path / "a.json.gz"))
    D.write(data, str(tmp_path / "b.json.gz"))
    assert (tmp_path / "a.json.gz").read_bytes() == (tmp_path / "b.json.gz").read_bytes()
    assert D.read(str(tmp_path / "a.json.gz")) == data
    heaps = D.shares(D.SETS, 4)
    assert len(heaps) == 4 and sorted(x for h in heaps for x in h) == sorted(D.SETS)
    assert set(D.SECONDS) <= set(D.SETS)
