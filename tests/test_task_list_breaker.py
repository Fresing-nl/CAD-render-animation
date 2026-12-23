"""Task 0853, the breaker's tests (written by an agent that did not write the code): try to make the merge train,
``--settle``, ``--land`` or the merge driver write a wrong TASKS.md without a word, or refuse a harmless merge; and the
step dump's check hide a real difference. Small git repositories, no network, no Blender."""

import collections
import json
import os
import random
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402
import task_list as tl  # noqa: E402
from test_merge_train import DAY, FakeEnv, commit, entry, git, main_file, queued, repo, show, task_branch  # noqa: E402,F401
from test_task_list import DONE, DUMP, OPEN, check, dump, rows, step, tasks, top, without  # noqa: E402

LIST = "Open and running"


def merge(b, o, t, side="theirs"):
    """The merged list as the train makes it, or None when ``lost`` stops it."""
    text = tl.merge(b, o, t, lambda *x: mt.merge_words_of(*x, side), side=side)
    return None if tl.lost(b, o, t, text) else text


def table(text, name):
    return {k: [c.strip() for c in tl.cells(r)[1:]] for k, r in tl.parse(text)[1][name].rows.items()}


@pytest.fixture
def lists(repo):  # noqa: F811
    """``repo`` with a TASKS.md that has an open list and a Done list, on 'GitHub' too."""
    commit(repo, {"TASKS.md": tasks()}, "the two lists")
    push_main(repo)
    return repo


def push_main(r):
    git(r, "push", "-q", "origin", "HEAD:main")
    git(r, "fetch", "-q", "origin")


def on_main(r, files, msg="lead"):
    git(r, "checkout", "-q", "--detach", "origin/main")
    commit(r, files, msg)
    push_main(r)


def train(r, *entries, version="0.2.545"):
    main = git(r, "rev-parse", "origin/main")
    git(r, "checkout", "-q", "--detach", main)
    return mt.build(main, list(entries), lambda: version, DAY, r)


def moved(task, base=None, version="train"):
    """The task's report push: its row from the open list to the top of Done."""
    words, t = tl.parse(base or tasks())
    t[LIST].rows.pop(task, None)
    t["Done"].rows = {task: f"| {task} | **Task {task}** – words | {version} |", **t["Done"].rows}
    return tl.join(words, t)


# ================================================================================ what came out wrong

def cp1252(r, name, text, base="origin/main"):
    git(r, "checkout", "-q", "-B", name, base)
    with open(os.path.join(r, "TASKS.md"), "wb") as fh:
        fh.write(text.encode("cp1252"))
    git(r, "commit", "-qam", name)
    return git(r, "rev-parse", "HEAD")


@pytest.mark.parametrize("which", ["task", "main"])
def test_a_list_saved_in_the_pcs_code_page_never_empties_the_other_sides(lists, which):
    """An editor that saves "–" as cp1252: ``blob`` hands over "\\0 not UTF-8", the merge takes it for a list with no
    rows – every row "taken out on purpose"."""
    bad = cp1252(lists, "bad", tasks(without(OPEN, _0603="running")))
    good = task_branch(lists, "0602", {"TASKS.md": moved("0602")})
    head, other = (good, bad) if which == "task" else (bad, good)
    git(lists, "checkout", "-q", "--detach", head)
    left = mt._merge(lists, other, "Train: x")
    assert left and "TASKS.md" in left[0], show(lists, "HEAD", "TASKS.md")


def test_a_list_that_is_not_utf8_sends_the_task_back_and_does_not_stop_the_train_with_an_error(lists):
    """main did not touch TASKS.md: git takes the task's file, ``landed_rows`` cannot read it."""
    git(lists, "checkout", "-q", "-B", "task/0601-x", "origin/main")
    commit(lists, {"fresing_render/a.py": "A = 1\n"}, "code")
    sha = cp1252(lists, "task/0601-x", moved("0601"), "task/0601-x")
    try:
        got = train(lists, entry("0601", sha))
    except mt.TrainError as exc:
        assert "TASKS.md" in str(exc)
    else:
        assert "TASKS.md" in got["back"]["0601"]


def test_a_task_that_landed_without_a_version_does_not_turn_back_into_train():
    """0602 was built on 0601's branch (its Done row says "train"); 0601 landed on a train without a version."""
    main = tasks(without(OPEN, "0601"), top(DONE, _0601="no version"))
    stacked = moved("0602", moved("0601"))
    assert rows(merge(tasks(), main, stacked), "Done")["0601"] == "no version"
    assert rows(merge(tasks(), stacked, main, "ours"), "Done")["0601"] == "no version"


def test_a_row_the_lead_adds_while_the_train_rides_does_not_leave_the_landed_task_open(lists):
    """``_land_once`` merges main in again but does not give the riders their one row again."""
    env = FakeEnv(lists)
    task_branch(lists, "0609", {"fresing_render/a.py": "A = 1\n", "changes/0609.md": "# A\n\n- a\n",
                                "TASKS.md": moved("0609")})
    queued(env, "0609")
    assert mt.step(env, log=lambda *_: None) == 0
    t = mt.read_train(main_file(env, mt.TRAIN))["train"]
    env.give_run(t["sha"], t["branch"])
    env.push_main({"TASKS.md": tasks({**OPEN, "0609": "running"})}, "the lead adds the task's row")
    out = []
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1], out
    text = main_file(env, "TASKS.md")
    assert rows(text, "Done")["0609"] == t["version"] and "0609" not in rows(text, LIST)


@pytest.mark.parametrize("cell", ["0.2.500, train", "train (after 0600)", "train 23 Dec"])
def test_no_landed_row_keeps_the_word_train(cell):
    """Done holds "0.2.601, 0.2.602" for tasks that landed twice: the second time the worker writes "0.2.500, train"."""
    got = rows(tl.landed(tasks(done=top(DONE, _0601=cell)), ["0601"], "0.2.610"), "Done")["0601"]
    assert "0.2.610" in got and "train" not in got


def test_a_title_with_a_bar_does_not_tear_the_landed_row_apart():
    """A task with no row takes its title from changes/<task>.md, which is no table cell."""
    got = tl.landed(tasks(), ["0609"], "0.2.610", "", {"0609": "**Hoses | cables**"})
    row = tl.cells(tl.parse(got)[1]["Done"].rows["0609"])
    assert len(row) == 3 and row[-1].strip() == "0.2.610"


NOTE = "| – | Order: **1** hoses · **2** cables | lead | info | – |\n"


def test_a_row_without_a_number_that_both_changed_does_not_stand_there_twice():
    """Its key is its own words (TASKS.md has such a row: "– | Owner's order of the big features …")."""
    base = tasks().replace("| 0601 |", NOTE + "| 0601 |", 1)
    got = merge(base, base.replace("**1** hoses", "**1** hoses (done)"), base.replace("**2** cables", "**2** cables (done)"))
    assert got is None or got.count("| – | Order:") == 1


def test_a_row_whose_first_cell_is_two_dashes_stays():
    """``LINE`` takes "| -- | words |" for the table's own line: the row is dropped, and ``lost`` cannot see it either."""
    ours = tasks().replace("| 0601 |", "| -- | **A note by the lead** | lead | info | – |\n| 0601 |", 1)
    got = merge(tasks(), ours, moved("0602"))
    assert got is None or "A note by the lead" in got


def test_the_order_only_main_changed_is_kept():
    """A train of one: the task is "ours", main "theirs" – the lead's new order of the open list is dropped silently."""
    sorted_by_lead = dict(reversed(list(OPEN.items())))
    got = merge(tasks(), tasks(without(OPEN, _0603="running")), tasks(sorted_by_lead), "ours")
    assert list(rows(got, LIST)) == list(sorted_by_lead)


def test_a_new_column_does_not_leave_a_row_with_too_few_cells():
    """The precheck then refuses the whole train ("5 cells, the table has 6") and names no task."""
    wide = "\n".join(ln + (" Prio |" if ln.startswith("| # | Task | Who") else " --- |" if ln == "| --- | --- | --- | --- | --- |"
                           else " high |" if ln.startswith("| 06") else "") for ln in tasks().split("\n"))
    got = merge(tasks(), wide, tasks(without(OPEN, _0603="running")))
    if got is not None:
        table_ = tl.parse(got)[1][LIST]
        assert {len(tl.cells(r)) for r in table_.rows.values()} == {len(tl.cells(table_.head))}


def test_a_renamed_section_does_not_bring_a_finished_task_back_or_a_row_twice():
    got = merge(tasks(), tasks().replace("## Open and running", "## Open"),
                moved("0602", tasks(without(OPEN, _0603="running"))))
    if got is not None:
        everywhere = [k for t in tl.parse(got)[1].values() for k in t.rows]
        assert [k for k, n in collections.Counter(everywhere).items() if n > 1] == []


def test_a_lane_line_only_main_changed_stays_when_both_changed_the_line_below():
    """The brief leaves the text round the tables "as today" – but this is how the rows went: git merge-file takes the
    task's whole block, and the lane lines all touch each other."""
    base = "- lane A: 0601 open\n- lane B: 0602 open\n- lane C: 0603 open\n"
    main = base.replace("0601 open", "0601 done").replace("0602 open", "0602 waits")
    got = merge(tasks(text=base), tasks(text=main), tasks(text=base.replace("0602 open", "0602 running")))
    assert got is None or "- lane A: 0601 done\n- lane B: 0602 running\n" in got


# -------------------------------------------------------------------------------- the step dump

def test_a_new_setting_is_asked_for_whichever_side_brought_it():
    b, new = dump(), dump([step(ease=1)])
    for o, t in ((new, b), (b, new)):
        assert check(b, o, t, new) == []
        assert check(b, o, t, dump()) and check(b, o, t, dump([step(ease=5)]))


def test_a_setting_a_task_took_out_does_not_come_back_unseen():
    b, out = dump([step(old=1)]), dump()
    for o, t in ((out, b), (b, out)):
        assert check(b, o, t, out) == [] and check(b, o, t, b)


def test_a_curve_whose_middle_moved_is_no_rounding():
    """Boom up and down again: 3 keys, 0° – 50° – 0°. Only the hash tells that the peak is 90° now – and ``--write`` puts
    the old hash back, so the file does not show it either."""
    curve = lambda h: json.dumps({**(d := json.loads(dump())), "sets": {"crane": {"Boom": {**d["sets"]["crane"]["Boom up"],
                      "build": {"warnings": [], "frames": [1, 50], "keys": {"objects:Boom:rotation_euler:0": [
                          3, h, [1.0, 0.0, "BEZIER", "AUTO"], [50.0, 0.0, "BEZIER", "AUTO"]]}}}}}})
    assert check(curve("50"), curve("50"), curve("50"), curve("90"))


def test_a_row_drawn_in_another_box_is_a_difference():
    """Two boxes side by side; the label moved from the first to the second. The paths' numbers are thrown away."""
    def two(where):
        s = step()
        s["box"] = [["L", "box", [], {}], ["L", "box", [], {}], [f"L/box{where}", "label", [], {"text": "Ease"}]]
        return dump([s])
    assert check(two(0), two(0), two(0), two(0)) == []
    assert check(two(0), two(0), two(0), two(1))


def test_a_step_put_in_front_beside_a_new_row_in_the_box_is_harmless():
    """One task adds a step at the start of a tour animation, the other a row to the JOINT box: a step is known by its
    place only, so the train sends the second one back."""
    old, new = step(box=("title", "end")), step(box=("title", "time", "end"))
    cam = step("CAMERA")
    assert check(dump([old]), dump([cam, old]), dump([new]), dump([cam, new])) == []


# ================================================================================ what held

def test_random_edits_by_two_sides_against_the_rules():
    """600 merges, both ways round: cells changed, rows moved to Done, added, taken out, sorted, Windows line ends."""
    def text_of(st, lanes, crlf):
        s = ("# Tasks\n\n" + "".join(f"- lane {k}: {v}\n\n" for k, v in lanes.items()) + f"## {LIST}\n\n"
             "| # | Task | Who | Status | File |\n| --- | --- | --- | --- | --- |\n"
             + "".join("| " + " | ".join([k, *c]) + " |\n" for k, c in st[0].items())
             + "\n## Done\n\n| # | Task | Version |\n| --- | --- | --- |\n"
             + "".join("| " + " | ".join([k, *c]) + " |\n" for k, c in st[1].items()) + "\nDetails.")
        return s.replace("\n", "\r\n") if crlf else s

    def edit(rnd, st, lanes, me):
        op, dn = ({k: list(v) for k, v in d.items()} for d in st)
        lanes, new = dict(lanes), iter(range(9))
        for _ in range(rnd.randint(1, 6)):
            r = rnd.random()
            if r < .35 and op:
                op[rnd.choice(list(op))][rnd.randrange(4)] = f"{me}{rnd.randint(0, 99)} a\\|b"
            elif r < .6 and op:
                k = rnd.choice(list(op))
                if k not in dn:
                    dn = {k: [op[k][0], "train" if me == "t" else f"0.2.{rnd.randint(600, 700)}"], **dn}
                del op[k]
            elif r < .7:
                op[f"0{7 + (me == 't')}{next(new):02}"] = [me, "w", "open", "f"]
            elif r < .8 and op:
                del op[rnd.choice(list(op))]
            elif r < .87 and dn:
                dn[rnd.choice(list(dn))][0] = f"{me} words"
            elif r < .92:
                lanes[rnd.choice(list(lanes))] = me
            elif r < .96:
                keys = rnd.sample(list(op), len(op))
                op = {k: op[k] for k in keys}
            elif dn:
                del dn[rnd.choice(list(dn))]
        return (op, dn), lanes

    def rule(i, b, w, r, own_done, other_done):
        if w == r or r == b:
            return w
        if w == b:
            return r
        if w is None or r is None:
            return None if i == 0 and (own_done if w is None else other_done) else w
        return [y if x == (b[n] if b else None) or i == 1 and n == 1 and x == "train" and y != (b[n] if b else None) else x
                for n, (x, y) in enumerate(zip(w, r))]

    base = ({f"06{i:02}": [f"T{i}", "w", "open", f"f{i}"] for i in range(7)},
            {f"05{i:02}": [f"D{i}", "train" if i == 0 else f"0.2.5{i}"] for i in range(5)})
    lanes = dict.fromkeys("ABCD", "-")
    for seed in range(600):
        rnd = random.Random(seed)
        (o, lo), (t, lt) = edit(rnd, base, lanes, "o"), edit(rnd, base, lanes, "t")
        texts = text_of(base, lanes, False), text_of(o, lo, rnd.random() < .2), text_of(t, lt, rnd.random() < .2)
        for side in ("theirs", "ours"):
            got = merge(*texts, side)
            assert got is not None and "\r" not in got and "\x01" not in got and got.endswith("Details."), seed
            own, other = (t, o) if side == "theirs" else (o, t)
            for i, name in enumerate((LIST, "Done")):
                want = {k: rule(i, base[i].get(k), own[i].get(k), other[i].get(k), k in own[1], k in other[1])
                        for k in {*base[i], *o[i], *t[i]}}
                assert table(got, name) == {k: v for k, v in want.items() if v is not None}, (seed, side, name)
            for k in lanes:
                line = [ln for ln in got.split("\n") if ln.startswith(f"- lane {k}: ")]
                assert len(line) == 1 and (len({lo[k], lt[k]}) == 1 or not {lo[k], lt[k]} & {"-"} or
                                           line[0][10:] == max(lo[k], lt[k])), (seed, side, k)


def test_real_trains_lose_no_row():
    """The newest merges of the train in this clone (a shallow one may have none)."""
    run = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.split()
    looked = 0
    for m in run("log", "--merges", "--grep=^Train", "--format=%H", "-n", "40", "HEAD"):
        if looked == 12:
            break
        a, b = run("rev-parse", f"{m}^1", f"{m}^2")
        o, t = (sl.blob(ROOT, c, "TASKS.md") for c in (a, b))
        fork = sl.bases(ROOT, a, b).split()
        base = sl.blob(ROOT, fork[0], "TASKS.md") if len(fork) == 1 else None
        if None in (base, o, t) or base in (o, t):
            continue
        looked += 1
        side = "ours" if "main into" in " ".join(run("log", "-1", "--format=%s", m)) else "theirs"
        got = merge(base, o, t, side)
        assert got is not None, m
        assert tl.join(*tl.parse(got)) == got, m
        have = {k for x in tl.parse(got)[1].values() for k in x.rows}
        kept = {k for x in (o, t) for d in tl.parse(x)[1].values() for k in d.rows if tl.number(d.rows[k])}
        gone = {k for x in tl.parse(base)[1].values() for k in x.rows} - \
            ({k for x in tl.parse(o)[1].values() for k in x.rows} & {k for x in tl.parse(t)[1].values() for k in x.rows})
        assert kept - have <= gone, m


def test_three_trains_one_after_another_and_a_branch_from_before_them_all(lists):
    """The real ``build``, landed each time; 0604's branch left main before the first train."""
    old = task_branch(lists, "0604", {"fresing_render/o.py": "O = 1\n",
                                      "TASKS.md": moved("0604", tasks(without(OPEN, _0601="open – can start")))})
    seen = {}
    for n, (x, y) in enumerate((("0601", "0610"), ("0602", "0611"), ("0603", "0612"))):
        now = show(lists, "origin/main", "TASKS.md") + "\n"
        a = task_branch(lists, x, {f"fresing_render/a{n}.py": "A = 1\n", f"changes/{x}.md": f"# {x}\n\n- a\n",
                                   "TASKS.md": moved(x, now)})
        b = task_branch(lists, y, {f"fresing_render/b{n}.py": "B = 1\n", "TASKS.md": moved(y, now).replace("\n", "\r\n")})
        version = f"0.2.{545 + n}"
        got = train(lists, entry(x, a), entry(y, b, no_version=True), version=version)
        assert got["merged"] == [x, y] and not got["back"] and not got["wait"], got
        git(lists, "push", "-q", "origin", f"{got['head']}:main")
        git(lists, "fetch", "-q", "origin")
        seen.update({x: version, y: version})
    got = train(lists, entry("0604", old, no_version=True))
    text = show(lists, got["head"], "TASKS.md")
    assert got["merged"] == ["0604"] and rows(text, LIST) == {}                 # 0601 does not come back
    assert rows(text, "Done") == {**seen, "0604": "no version", **DONE}
    assert "| # | Task | Version |\n| --- | --- | --- |\n| " in text and "\r" not in text


def test_two_riders_that_move_the_same_row(lists):
    """0602 also puts 0601's row under Done (they are a pair): one row, 0601's version, the later task's words."""
    a = task_branch(lists, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n",
                                    "TASKS.md": moved("0601")})
    b = task_branch(lists, "0602", {"fresing_render/b.py": "B = 1\n",
                                    "TASKS.md": moved("0601", moved("0602")).replace("**Task 0601** – words", "**Both**")})
    got = train(lists, entry("0601", a), entry("0602", b, no_version=True))
    text = show(lists, got["head"], "TASKS.md")
    assert rows(text, "Done") == {"0601": "0.2.545", "0602": "0.2.545", **DONE} and text.count("| 0601 |") == 1
    assert "**Both**" in text


def test_the_leads_edits_of_the_same_rows_while_the_train_rides(lists):
    env = FakeEnv(lists)
    task_branch(lists, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n",
                                "TASKS.md": moved("0601")})
    queued(env, "0601")
    assert mt.step(env, log=lambda *_: None) == 0
    t = mt.read_train(main_file(env, mt.TRAIN))["train"]
    env.give_run(t["sha"], t["branch"])
    env.push_main({"TASKS.md": tasks(without(OPEN, "0604", _0601="running – almost", _0602="running"))}, "lead")
    out = []
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1], out
    text = main_file(env, "TASKS.md")
    assert rows(text, LIST) == {"0602": "running", "0603": "open – after 0601"}
    assert rows(text, "Done") == {"0601": t["version"], **DONE}


def test_two_branches_that_merged_each_other_have_two_bases(lists):
    a0 = task_branch(lists, "0601", {"TASKS.md": moved("0601")})
    b0 = task_branch(lists, "0602", {"TASKS.md": tasks(without(OPEN, "0604", "0602"), top(DONE, _0602="train"))})
    ends = []
    for mine, its, extra in ((a0, b0, {"0603": "running"}), (b0, a0, {})):
        git(lists, "checkout", "-q", "--detach", mine)
        assert mt._merge(lists, its, "each other") == []
        text = show(lists, "HEAD", "TASKS.md") + "\n"
        assert set(rows(text, LIST)) == {"0603"} and rows(text, "Done") == {"0601": "train", "0602": "train", **DONE}
        ends.append(commit(lists, {"TASKS.md": text.replace("open – after 0601", extra.get("0603", "open – after 0601"))
                                   .replace("Lanes: A.", "Lanes: A." if extra else "Lanes: B.")}, "more"))
    assert len(sl.bases(lists, *ends).split()) == 2
    git(lists, "checkout", "-q", "--detach", ends[0])
    assert mt._merge(lists, ends[1], "again") == []
    text = show(lists, "HEAD", "TASKS.md")
    assert rows(text, LIST) == {"0603": "running"} and "Lanes: B." in text
    assert rows(text, "Done") == {"0601": "train", "0602": "train", **DONE}


def test_a_row_taken_out_an_empty_table_and_a_file_without_a_last_line_end():
    empty = tasks({})
    got = merge(tasks(), empty, moved("0602", tasks(without(OPEN, _0604="waits"))))
    assert rows(got, LIST) == {"0604": "waits"}
    got = merge(empty, tasks({"0701": "open"}), empty.replace("Lanes: A.", "Lanes: B."))
    assert rows(got, LIST) == {"0701": "open"} and "Lanes: B." in got
    bare = tasks().split("\nDetails")[0].rstrip("\n")
    got = merge(bare, tasks(done=top(DONE, _0601="train")).split("\nDetails")[0].rstrip("\n"), moved("0602", bare))
    assert rows(got, "Done") == {"0601": "train", "0602": "train", **DONE} and got.endswith("| 0.2.591 |")


def test_new_sections_on_both_sides_and_a_text_between():
    new = lambda n, k: f"## {n}\n\n| # | What |\n| --- | --- |\n| {k} | x |\n\n"
    got = merge(tasks(), tasks().replace("## Done", new("Waiting", "0701") + "## Done"),
                tasks().replace("## Done", new("Parked", "0702") + "A note.\n\n## Done"))
    t = tl.parse(got)[1]
    assert list(t) == [LIST, "Waiting", "Parked", "Done"] and "A note." in got
    assert list(t["Waiting"].rows) == ["0701"] and list(t["Parked"].rows) == ["0702"]


def test_escaped_bars_stay_in_their_cell():
    base = tasks().replace("**Task 0603**", r"**a \| b**")
    ours, theirs = base.replace("open – after 0601", r"x \| y"), base.replace("tasks/0603-x.md", r"tasks/0603-x.md \|")
    got = merge(base, ours, theirs)
    assert r"| 0603 | **a \| b** | worker | x \| y | tasks/0603-x.md \| |" in got


def test_the_driver_and_settle_leave_nothing_half_done(lists):
    """A plain ``git merge`` with the driver where both changed one cell: git stops, ``--settle`` takes the task's."""
    with open(os.path.join(lists, ".git", "info", "attributes"), "w") as fh:
        fh.write("TASKS.md merge=frcounts\n")
    mt.install_driver(lists)
    on_main(lists, {"TASKS.md": moved("0601", tasks(without(OPEN, _0603="open – can start")), "0.2.545").replace("\n", "\r\n")})
    git(lists, "checkout", "-q", "-B", "mine", "origin/main~1")
    commit(lists, {"TASKS.md": moved("0602", tasks(without(OPEN, _0603="after 0602")))}, "mine")
    git(lists, "merge", "origin/main", check=False)
    assert git(lists, "diff", "--name-only", "--diff-filter=U") == "TASKS.md"
    assert mt.settle(lists, log=lambda *_: None) == 0
    with open(os.path.join(lists, "TASKS.md"), encoding="utf-8", newline="") as fh:
        text = fh.read()
    assert rows(text, LIST) == {"0603": "after 0602", "0604": "running"} and "\r" not in text and "<<<" not in text
    assert rows(text, "Done") == {"0601": "0.2.545", "0602": "train", **DONE}


def test_a_step_dump_that_cannot_be_read_is_said():
    assert "cannot be read" in sl.check_merge(DUMP, dump(), dump(), dump([step(x=1)]), "{}")[0]
