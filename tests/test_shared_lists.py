"""Task 0792: tools/shared_lists.py – the lists every task writes again (tour, PC-check and function dumps, guide
questions, search words, recorded times): both sides' rows kept, nothing lost, a real conflict still stops."""

import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402

Q = "tests/data/guide_questions.json"
F = "tests/data/functions_dump.json"


def questions(*rows):
    return "[\n" + ",\n".join(f" {json.dumps(list(r))}" for r in rows) + "\n]\n"


BASE = questions(("hose", ["hoses"]), ("fade", ["fade"]), ("clash", ["clash"]))


# ------------------------------------------------------------------------------------------------ the list itself

def test_every_listed_file_is_there_reads_and_merges_with_itself_to_the_byte():
    for x in sl.LISTS:
        text = sl._text(x.path, open(os.path.join(ROOT, x.path), "rb").read())
        assert len(x.records(text)) > 20, x.path
        assert sl.check_merge(x.path, text, text, text, text) == []
        assert (x.kind == "written") == bool(x.command) == (x.merge is None), x.path
        if x.merge:
            assert x.merge(text, text, text) == text, x.path           # the file's own way of writing is kept
        for t in x.tests + x.command[:1]:
            assert os.path.isfile(os.path.join(ROOT, t)), t
    attributes = open(os.path.join(ROOT, ".gitattributes"), encoding="utf-8").read()
    assert "TASKS.md merge=frcounts\n" in attributes                    # task 0853 (tools/task_list.py)
    assert all(f"{x.path} merge=frcounts\n" in attributes for x in sl.ROWS)
    assert not any(x.path in attributes for x in sl.WRITTEN)           # a plain git merge must still stop there


def test_history_is_the_recorders():
    import ci_status
    assert sl.HISTORY == ci_status.HISTORY


# ------------------------------------------------------------------------------------------------ rows

def test_questions_of_both_sides_are_kept_and_each_side_may_take_out_or_change_its_own():
    ours = questions(("hose", ["hoses"]), ("fade", ["fade", "steps"]), ("clash", ["clash"]), ("ours", ["a"]))
    theirs = questions(("hose", ["hoses"]), ("fade", ["fade"]), ("theirs", ["b"]), ("theirs 2", ["c"]))
    got = json.loads(sl.merge_questions(BASE, ours, theirs))
    assert got == [["hose", ["hoses"]], ["fade", ["fade", "steps"]], ["theirs", ["b"]], ["theirs 2", ["c"]],
                   ["ours", ["a"]]]                                    # "clash": taken out by theirs, untouched by ours
    assert sl.check_merge(Q, BASE, ours, theirs, sl.merge_questions(BASE, ours, theirs)) == []


@pytest.mark.parametrize("ours, theirs", [
    ([("hose", ["x"])], [("hose", ["y"])]),                            # one question, two answers
    ([("hose", ["hoses"]), ("new", ["x"])], [("hose", ["hoses"]), ("new", ["y"])]),
    ([], [("hose", ["y"])]),                                           # taken out here, changed there
])
def test_a_question_both_sides_changed_is_a_real_conflict(ours, theirs):
    base = questions(("hose", ["hoses"]), ("fade", ["fade"]))
    o, t = (questions(*r, ("fade", ["fade"])) for r in (ours, theirs))
    with pytest.raises(sl.Conflict):
        sl.merge_questions(base, o, t)
    assert sl.settle_rows(Q, base, o, t) is None
    assert sl.check_merge(Q, base, o, t, o)                            # and no hand-made answer passes unseen


def test_a_lost_question_is_named():
    ours, theirs = BASE.replace("\n]", ',\n ["ours", ["a"]]\n]'), BASE.replace("\n]", ',\n ["theirs", ["b"]]\n]')
    assert sl.check_merge(Q, BASE, ours, theirs, ours) == [f"{Q}: guide question 'theirs' is lost"]
    more = sl.merge_questions(BASE, ours, theirs).replace("\n]", ',\n ["nobody", ["b"]]\n]')
    assert "neither side has it" in sl.check_merge(Q, BASE, ours, theirs, more)[0]


def test_search_words_two_tasks_added_to_one_row_are_all_kept():
    page = lambda *rows: "Words\n\n| people type | it means |\n| --- | --- |\n" + "".join(f"| {r} |\n" for r in rows)
    base = page("arrow, pointer | #labels", "stl | #mesh")
    ours = page("arrow, pointer, line | #labels", "stl | #mesh", "ladder | #stairs")
    theirs = page("arrow, callout | #labels", "stl | #mesh", "pond, lake | #water")
    got = sl.merge_words(base, ours, theirs)
    assert got == page("arrow, line, callout | #labels", "stl | #mesh", "pond, lake | #water", "ladder | #stairs")
    assert sl.check_merge("docs/SEARCH-WORDS.md", base, ours, theirs, got) == []
    assert sl.check_merge("docs/SEARCH-WORDS.md", base, ours, theirs, ours)
    with pytest.raises(sl.Conflict):                                   # the row gone here, words added there
        sl.merge_words(base, page("stl | #mesh"), theirs)


def test_recorded_times_keep_both_runs_and_the_slower():
    base = json.dumps({"recorded_from": "run 1", "real_app": {"a": 10.0, "old": 3.0},
                       "_history": {"real_app": {"a": [8.0, 10.0], "old": [3.0]}}})
    ours = json.dumps({"recorded_from": "run 2", "real_app": {"a": 12.0, "old": 3.0, "o": 1.0},
                       "_history": {"real_app": {"a": [8.0, 10.0, 12.0], "old": [3.0], "o": [1.0]}}})
    theirs = json.dumps({"recorded_from": "run 3", "real_app": {"a": 11.0, "t": 2.0},
                         "_history": {"real_app": {"a": [8.0, 10.0, 11.0], "t": [2.0]}}})
    text = sl.merge_times(base, ours, theirs)
    got = json.loads(text)
    assert got["real_app"] == {"a": 12.0, "t": 2.0, "o": 1.0}
    assert got["_history"]["real_app"] == {"a": [10.0, 12.0, 11.0], "t": [2.0], "o": [1.0]}
    assert got["recorded_from"] == "run 2; run 3"
    assert sl.check_merge("tools/ci_layout_times.json", base, ours, theirs, text) == []
    # taken out by one (a test made shorter), recorded again by the other: gone, and the check says the same
    again = base.replace('"old": 3.0', '"old": 4.0')
    text = sl.merge_times(base, again, theirs)
    assert "old" not in json.loads(text)["real_app"]
    assert sl.check_merge("tools/ci_layout_times.json", base, again, theirs, text) == []


def test_saved_fields_both_sides_added_and_one_marked_twice():
    row = lambda kind, **k: dict({"kind": kind, "type": "INT"}, **k)
    doc = lambda **f: sl.json.dumps({"fields": f, "keys": {}, "note": "n"}, indent=1, sort_keys=True) + "\n"
    base = doc(a=row("choice"))
    ours, theirs = doc(a=row("choice"), o=row("choice")), doc(a=row("choice"), t=row("derived"))
    assert set(json.loads(sl.merge_fields(base, ours, theirs))["fields"]) == {"a", "o", "t"}
    with pytest.raises(sl.Conflict):
        sl.merge_fields(base, doc(a=row("choice"), n=row("choice")), doc(a=row("choice"), n=row("derived")))


def test_yes_is_not_one():
    """Python's True == 1: a default changed from 1 to True is a change."""
    assert sl.merge3(1, True, 1, sl._clash) is True
    assert sl.merge3({"d": 1}, {"d": 1}, {"d": True}, sl._clash) == {"d": True}


# ------------------------------------------------------------------------------------------------ written files

def tour(sets, stops, fps=None):
    return json.dumps({
        "sets": [{"id": s, "title": s, "added": "0.2.1", "changed": ""} for s in sets],
        "stops": [{"number": i + 1, "id": s, "set": st, "title": t, "since": "next"}
                  for i, (s, st, t) in enumerate(stops)],
        "fingerprints": {s: {"fp": (fps or {}).get(s, "0"), "stops": {x: {"fp": "1"} for x, st, _ in stops if st == s}}
                         for s in sets}, "readers": {}})


T = "tests/data/tour_dump_0585d3.json"


def test_a_lost_stop_a_lost_set_and_a_changed_title_are_named():
    base = tour(["crane"], [("a", "crane", "A")])
    ours = tour(["crane"], [("a", "crane", "A"), ("o", "crane", "O")], {"crane": "ours"})
    theirs = tour(["crane", "pond"], [("t", "pond", "T"), ("a", "crane", "Better A")])
    good = tour(["crane", "pond"], [("t", "pond", "T"), ("a", "crane", "Better A"), ("o", "crane", "O")],
                {"crane": "ours"})
    assert sl.check_merge(T, base, ours, theirs, good) == []           # numbers and version words are no content
    bad = tour(["crane", "pond"], [("t", "pond", "T"), ("a", "crane", "A")], {"crane": "ours"})
    said = " / ".join(sl.check_merge(T, base, ours, theirs, bad))
    assert "tour stop o is lost" in said and "tour stop a: title is not what" in said
    assert "tour set pond is lost" in " / ".join(sl.check_merge(T, base, ours, theirs, ours))
    # a set's fingerprint is worked out from its models and helpers too: a third value is right
    both = tour(["crane", "pond"], [("t", "pond", "T"), ("a", "crane", "Better A")], {"crane": "theirs"})
    third = good.replace('"ours"', '"third"')
    assert sl.check_merge(T, base, ours, both, third) == sl.check_merge(T, base, ours, theirs, third) == []


def test_a_stop_listed_twice_or_a_broken_file_never_passes():
    base = tour(["crane"], [("a", "crane", "A")])
    twice = tour(["crane"], [("a", "crane", "A"), ("a", "crane", "A")])
    assert "listed twice" in sl.check_merge(T, base, base, base, twice)[0]
    assert "cannot be read" in sl.check_merge(T, base, base, base, "<<<<<<< ours\n")[0]


def test_a_third_task_builds_on_what_the_first_two_have_to_hold():
    rec = lambda *names: {n: {"in": ["x"]} for n in names}
    want = sl.expected_records(rec("a", "b"), rec("a", "b", "o"), rec("a", "t"))
    assert set(want) == {"a", "o", "t"}
    want = sl.expected_records(rec("a", "b"), want, rec("a", "b", "u"))
    assert set(want) == {"a", "o", "t", "u"}
    # a workspace's list of functions: each task adds its own, one takes one out
    b, o, t, u = ({"w": {"ids": v}} for v in (["a", "b"], ["a", "b", "o"], ["a", "b", "t"], ["b", "u"]))
    want = sl.expected_records(b, sl.expected_records(b, o, t), u)
    assert sl.compare(want, {"w": {"ids": ["b", "u", "t", "o"]}}) == []
    assert "lost or gained" in sl.compare(want, {"w": {"ids": ["b", "u", "t"]}})[0]


# ------------------------------------------------------------------------------------------------ through git

WRITER = '''import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ids = [ln.strip() for ln in open(os.path.join(R, "code.txt")) if ln.strip() and not ln.startswith("#")]
if "--write" in sys.argv:
    if "BROKEN" in ids:
        sys.exit("cannot read the code")
    json.dump({"functions": [{"id": i} for i in ids]}, open(os.path.join(R, "tests/data/functions_dump.json"), "w"), indent=0)
'''


def git(cwd, *a):
    r = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
    return r


def put(r, files, msg):
    for f, text in files.items():
        p = r / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    if (r / "code.txt").exists():
        subprocess.run([sys.executable, str(r / "tests/test_functions_split.py"), "--write"], check=True)
    git(r, "add", "-A")
    git(r, "commit", "-qm", msg)
    return git(r, "rev-parse", "HEAD").stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    fill = "".join(f"# {i}\n" for i in range(8))
    put(r, {"tests/test_functions_split.py": WRITER, "code.txt": f"a\n{fill}b\n{fill}c\n", Q: BASE,
            ".gitattributes": f"{Q} merge=frcounts\n"}, "base")
    return r


def side(r, name, files):
    git(r, "checkout", "-q", "-B", name, "main")
    return put(r, files, name)


def test_a_worker_settles_its_own_merge_with_one_command(repo):
    code = (repo / "code.txt").read_text()
    side(repo, "theirs", {"code.txt": code.replace("a\n", "a\nt\n"), Q: BASE.replace("\n]", ',\n ["t", ["b"]]\n]')})
    side(repo, "ours", {"code.txt": code.replace("b\n", "b\no\n"), Q: BASE.replace("\n]", ',\n ["o", ["a"]]\n]')})
    said = []
    assert mt.settle(str(repo), said.append) == 1 and "No merge" in said[0]
    assert git(repo, "merge", "theirs").returncode == 1                # no driver in this clone, and the dump
    assert mt.settle(str(repo), said.append) == 0, said
    assert git(repo, "diff", "--name-only", "--diff-filter=U").stdout == ""
    assert [f["id"] for f in json.loads((repo / F).read_text())["functions"]] == ["a", "t", "b", "o", "c"]
    assert {"t", "o"} <= {q for q, _ in json.loads((repo / Q).read_text())}


def test_with_a_conflict_in_the_code_the_worker_goes_first(repo):
    code = (repo / "code.txt").read_text()
    side(repo, "theirs", {"code.txt": code.replace("a\n", "left\n")})
    side(repo, "ours", {"code.txt": code.replace("a\n", "right\n")})
    git(repo, "merge", "theirs")
    said = []
    assert mt.settle(str(repo), said.append) == 1 and "code.txt" in said[-1]
    (repo / "code.txt").write_text(code.replace("a\n", "left\nright\n"))
    git(repo, "add", "code.txt")
    assert mt.settle(str(repo), said.append) == 0, said
    assert "right" in (repo / F).read_text()


def test_the_driver_settles_rows_in_a_plain_git_merge(repo):
    side(repo, "theirs", {Q: BASE.replace("\n]", ',\n ["t", ["b"]]\n]')})
    side(repo, "ours", {Q: BASE.replace("\n]", ',\n ["o", ["a"]]\n]')})
    mt.install_driver(str(repo))
    m = git(repo, "merge", "--no-edit", "theirs")
    assert m.returncode == 0, m.stdout + m.stderr
    assert {"t", "o"} <= {q for q, _ in json.loads((repo / Q).read_text())}
    # one question, two answers: a conflict as before
    side(repo, "theirs", {Q: BASE.replace('["fade"]]', '["x"]]')})
    side(repo, "ours", {Q: BASE.replace('["fade"]]', '["y"]]')})
    assert git(repo, "merge", "--no-edit", "theirs").returncode == 1
    assert "<<<<<<<" in (repo / Q).read_text()


def _merge(repo, ours, theirs):
    git(repo, "checkout", "-q", "--detach", ours)
    lists = sl.Expected(str(repo))
    left = mt._merge(str(repo), theirs, "m", lists=lists, tasks=("0601", "0602"))
    return lists, left


def test_a_merge_git_calls_clean_and_that_drops_a_function_is_caught(repo):
    """The other side's stop is in its dump, not in the merged code: written again, the dump would agree with the loss."""
    code = (repo / "code.txt").read_text()
    t = side(repo, "theirs", {"code.txt": code.replace("a\n", "a\nt\n")})
    o = side(repo, "ours", {"code.txt": code.replace("b\n", "b\no\n")})
    lists, left = _merge(repo, o, t)
    assert left == [] and lists.write_again() == [] and lists.problems() == []
    (repo / "code.txt").write_text(code.replace("b\n", "b\no\n"))      # what a wrong merge would leave
    assert lists.write_again() == []
    assert lists.problems() == [(f"{F}: function t is lost", "0602")]
    (repo / "code.txt").write_text("BROKEN\n")
    assert "could not be written again" in lists.write_again()[0]


def test_a_real_conflict_leaves_the_tree_and_the_expectations_as_they_were(repo):
    code = (repo / "code.txt").read_text()
    t = side(repo, "theirs", {"code.txt": code.replace("a\n", "left\n"), Q: BASE.replace("\n]", ',\n ["t", ["b"]]\n]')})
    o = side(repo, "ours", {"code.txt": code.replace("a\n", "right\n"), Q: BASE.replace("\n]", ',\n ["o", ["a"]]\n]')})
    lists, left = _merge(repo, o, t)
    assert left == ["code.txt"] and lists.want == {} and lists.owner == {}
    assert git(repo, "status", "--porcelain").stdout == "" and git(repo, "rev-parse", "HEAD").stdout.strip() == o


def test_without_blender_its_files_conflict_as_git_says(repo, monkeypatch):
    monkeypatch.setattr(sl, "python_for", lambda blender: "" if blender else sys.executable)
    t = side(repo, "theirs", {T: tour(["crane"], [("t", "crane", "T")])})
    o = side(repo, "ours", {T: tour(["crane"], [("o", "crane", "O")])})
    lists, left = _merge(repo, o, t)
    assert left == [T] and git(repo, "rev-parse", "HEAD").stdout.strip() == o


def test_the_precheck_sees_a_list_that_lost_something(repo):
    t = side(repo, "theirs", {Q: BASE.replace("\n]", ',\n ["t", ["b"]]\n]')})
    o = side(repo, "ours", {Q: BASE.replace("\n]", ',\n ["o", ["a"]]\n]')})
    base = git(repo, "merge-base", o, t).stdout.strip()
    _merge(repo, o, t)
    good = git(repo, "rev-parse", "HEAD").stdout.strip()
    assert sl.check_commits(str(repo), base, o, t, good) == {Q: []}
    bad = put(repo, {Q: BASE.replace("\n]", ',\n ["t", ["b"]]\n]')}, "lost one")
    assert sl.check_commits(str(repo), base, o, t, bad) == {Q: [f"{Q}: guide question 'o' is lost"]}


def test_a_saved_key_two_tasks_use_in_more_files_keeps_both():
    """22 Dec 2026: 0797 and 0798 went back only because "fr_name" had been used in one more file on both sides."""
    path = "tests/data/compat/fields.json"
    doc = lambda kind="choice", **files: json.dumps(
        {"fields": {}, "keys": {k: {"files": v, "kind": kind} for k, v in files.items()}, "note": ""})
    got = sl.settle_rows(path, doc(a=["b.py", "x.py"]), doc(a=["b.py", "c.py", "x.py"]), doc(a=["a.py", "b.py"]))
    assert json.loads(got)["keys"]["a"] == {"files": ["a.py", "b.py", "c.py"], "kind": "choice"}
    # what the key is was changed beside a file: a person says
    assert sl.settle_rows(path, doc(a=["b.py"]), doc(a=["b.py", "c.py"]), doc("derived", a=["b.py"])) is None
    # taken out on one side, used in one more file on the other: a person says
    assert sl.settle_rows(path, doc(a=["b.py"]), doc(), doc(a=["b.py", "c.py"])) is None
