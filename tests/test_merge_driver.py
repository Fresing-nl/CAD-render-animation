"""Task 0584a: tools/merge_train.py – the counts merge driver, alone and through a real `git merge`."""
import glob
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import merge_train as mt  # noqa: E402


def test_two_raises_of_one_count_add_up():
    base = "MIN_LINES_FULL = 240          # raise it\n"
    got, left = mt.merge_files(base, base.replace("240", "241"), base.replace("240", "242"))
    assert left == 0 and "MIN_LINES_FULL = 243 " in got


def test_two_entries_added_at_the_end_of_one_dict_line_are_both_kept():
    base = 'MIN_CHECKS = {"a": 1,\n              "z": 9}\n'
    ours = 'MIN_CHECKS = {"a": 1,\n              "z": 9, "ours": 3}\n'
    theirs = 'MIN_CHECKS = {"a": 1,\n              "z": 9, "theirs": 4}\n'
    got, left = mt.merge_files(base, ours, theirs)
    assert left == 0 and '"z": 9, "ours": 3, "theirs": 4}' in got


def test_a_raise_and_a_new_entry_on_one_line():
    base = 'MIN = {"tour": 180, "x": 2}\n'
    got, left = mt.merge_files(base, base.replace("180", "181"), base.replace('"x": 2}', '"x": 2, "new": 5}'))
    assert left == 0 and got == 'MIN = {"tour": 181, "x": 2, "new": 5}\n'


def test_version_lines_take_the_higher():
    base = '__version__ = "0.2.440"\n'
    got, left = mt.merge_files(base, '__version__ = "0.2.441"\n', '__version__ = "0.2.446"\n')
    assert left == 0 and got == '__version__ = "0.2.446"\n'


def test_two_different_edits_of_one_word_stay_a_conflict():
    base = 'GROUPS = {"ui": ["ui1", "spool"]}\n'
    got, left = mt.merge_files(base, base.replace("spool", "left"), base.replace("spool", "layout"))
    assert left == 1 and "<<<<<<<" in got


def test_a_count_changed_to_text_is_a_conflict():
    base = "LIMIT = 150\n"
    got, left = mt.merge_files(base, "LIMIT = 151\n", "LIMIT = len(STOPS)\n")
    assert left == 1


def test_lines_far_apart_merge_as_git_does():
    base = "A = 1\n" + "x\n" * 10 + "B = 2\n"
    got, left = mt.merge_files(base, base.replace("A = 1", "A = 5"), base.replace("B = 2", "B = 7"))
    assert left == 0 and "A = 5" in got and "B = 7" in got


def test_driver_writes_into_ours(tmp_path):
    p = {k: tmp_path / k for k in "OAB"}
    p["O"].write_text("N = 1\n")
    p["A"].write_text("N = 2\n")
    p["B"].write_text("N = 3\n")
    assert mt.merge_driver(str(p["O"]), str(p["A"]), str(p["B"])) == 0
    assert p["A"].read_text() == "N = 4\n"


def test_the_same_raise_on_both_sides_counts_twice_only_when_asked():
    base = "MIN_LINES_FULL = 240\n"
    one = base.replace("240", "241")
    assert mt.merge_text(base, one, one) == one                         # git's view: one change
    assert mt.merge_text(base, one, one, add_same=True) == "MIN_LINES_FULL = 242\n"


def test_merge_lines_on_a_long_file():
    base = "".join(f"line {i}\n" for i in range(3000)) + "MIN = 10\n" + "".join(f"x{i}\n" for i in range(3000))
    a = base.replace("line 5\n", "line 5 changed\n").replace("MIN = 10", "MIN = 11")
    b = base.replace("x2999\n", "x2999\nnew line\n").replace("MIN = 10", "MIN = 11")
    got = mt.merge_lines(base, a, b, add_same=True)
    assert "line 5 changed\n" in got and "MIN = 12\n" in got and got.endswith("x2999\nnew line\n")
    assert mt.merge_lines(base, a, b) .count("MIN = 11") == 1


def test_the_driver_adds_equal_raises_only_in_the_count_files(tmp_path):
    p = {k: tmp_path / k for k in "OAB"}
    for k, v in (("O", "MIN_LINES_FULL = 240\n"), ("A", "MIN_LINES_FULL = 241\n"), ("B", "MIN_LINES_FULL = 241\n")):
        p[k].write_text(v)
    assert mt.merge_driver(str(p["O"]), str(p["A"]), str(p["B"]), "tools/ci_check_pccheck.py") == 0
    assert p["A"].read_text() == "MIN_LINES_FULL = 242\n"
    p["A"].write_text('since = "0.2.5"\n')           # a stamp both sides changed the same way is one change
    p["O"].write_text('since = "0.2.4"\n')
    p["B"].write_text('since = "0.2.5"\n')
    assert mt.merge_driver(str(p["O"]), str(p["A"]), str(p["B"]), "fresing_render/core/functions/scene.py") == 0
    assert p["A"].read_text() == 'since = "0.2.5"\n'


def test_the_driver_files_are_the_gitattributes_files():
    lines = open(os.path.join(ROOT, ".gitattributes"), encoding="utf-8").read().splitlines()
    named = {ln.split()[0] for ln in lines if ln.endswith("merge=frcounts")}
    assert named == set(mt.DRIVER_FILES)
    assert all(glob.glob(os.path.join(ROOT, f)) for f in mt.DRIVER_FILES)


COUNTS = "tools/ci_real_app.py"


def _git(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)


def _repo(tmp_path, install=True):
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@t")
    _git(r, "config", "user.name", "t")
    (r / ".gitattributes").write_text(f"{COUNTS} merge=frcounts\n")
    (r / "tools").mkdir()
    (r / COUNTS).write_text("MIN_LINES_FULL = 240\n" + "# filler\n" * 5 + "MIN_CHECKS = {\"a\": 1,\n              \"z\": 9}\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "base")
    if install:
        mt.install_driver(str(r))
    return r


def _branch(r, name, edit):
    _git(r, "checkout", "-q", "-b", name, "main")
    f = r / COUNTS
    f.write_text(edit(f.read_text()))
    _git(r, "commit", "-qam", name)


def test_a_real_git_merge_settles_the_counts(tmp_path):
    r = _repo(tmp_path)
    _branch(r, "one", lambda t: t.replace("240", "241").replace('"z": 9}', '"z": 9, "one": 1}'))
    _branch(r, "two", lambda t: t.replace("240", "241").replace('"z": 9}', '"z": 9, "two": 2}'))
    _git(r, "checkout", "-q", "one")
    m = _git(r, "merge", "--no-edit", "two")
    assert m.returncode == 0, m.stdout + m.stderr
    text = (r / COUNTS).read_text()
    assert "MIN_LINES_FULL = 242" in text and '"one": 1, "two": 2}' in text


def test_a_real_conflict_still_stops_the_merge(tmp_path):
    r = _repo(tmp_path)
    _branch(r, "one", lambda t: t.replace('"a"', '"left"'))
    _branch(r, "two", lambda t: t.replace('"a"', '"right"'))
    _git(r, "checkout", "-q", "one")
    assert _git(r, "merge", "--no-edit", "two").returncode != 0
    assert "<<<<<<<" in (r / COUNTS).read_text()


def test_without_the_driver_git_merges_as_before(tmp_path):
    r = _repo(tmp_path, install=False)
    _branch(r, "one", lambda t: t.replace("240", "241"))
    _branch(r, "two", lambda t: t.replace("240", "241").replace("MIN_CHECKS", "MIN_CHECKS_X"))
    _git(r, "checkout", "-q", "one")
    assert _git(r, "merge", "--no-edit", "two").returncode == 0
    assert "MIN_LINES_FULL = 241" in (r / COUNTS).read_text()      # the silent one-raise: why the driver exists


def test_install_driver_is_idempotent(tmp_path):
    r = _repo(tmp_path)
    mt.install_driver(str(r))
    out = _git(r, "config", "--get-all", "merge.frcounts.driver").stdout.strip().splitlines()
    assert len(out) == 1 and "--merge-driver %O %A %B" in out[0]


def test_recount_after_a_clean_merge_without_the_driver(tmp_path):
    r = _repo(tmp_path, install=False)
    _branch(r, "one", lambda t: t.replace("240", "241"))
    _branch(r, "two", lambda t: t.replace("240", "241").replace('"a": 1', '"a": 2'))
    _git(r, "checkout", "-q", "one")
    assert _git(r, "merge", "--no-edit", "two").returncode == 0
    assert mt.recount_merge(str(r)) == [COUNTS]
    assert "MIN_LINES_FULL = 242" in (r / COUNTS).read_text()
