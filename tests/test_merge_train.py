"""Task 0584 (study prototype): tools/merge_train.py – the queue, the counts merge driver, the version written at
merge time, a batch and a red batch."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import merge_train as mt  # noqa: E402

SHA = "a" * 40


# ------------------------------------------------------------------------------------------------------------ queue

def entry(task, sha=SHA, run="1"):
    return dict(task=task, branch=f"task/{task}-x", sha=sha, run=run, when="10 Dec 04:00")


def test_queue_round_trip_keeps_order_and_replaces_a_task_in_its_place():
    t = mt.enqueue(mt.QUEUE_HEAD, entry("0584"))
    t = mt.enqueue(t, entry("0583"))
    t = mt.enqueue(t, entry("0584", sha="b" * 40, run="2"))
    q = mt.parse_queue(t)
    assert [e["task"] for e in q] == ["0584", "0583"]
    assert q[0]["sha"] == "b" * 40 and q[0]["run"] == "2"
    t = mt.dequeue(t, {"0584"}, notes=["0584 back: a conflict in tour.py"])
    assert [e["task"] for e in mt.parse_queue(t)] == ["0583"]
    assert "0584 back" in t


def test_queue_ignores_lines_that_are_not_entries():
    t = mt.QUEUE_HEAD + "task 12 · x · y\n" + mt.format_entry(entry("0585")) + "\n- a note\n"
    assert [e["task"] for e in mt.parse_queue(t)] == ["0585"]


# ----------------------------------------------------------------------------------------------------- merge driver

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


# --------------------------------------------------------------------------------------- version at merge time

def test_stamps_and_version_lines():
    assert mt.stamp_next('@line("a.b", "T", since="next")\nstop(changed="next", x=1)\n', "0.2.450") == \
        '@line("a.b", "T", since="0.2.450")\nstop(changed="0.2.450", x=1)\n'
    assert mt.set_version('x\n__version__ = "0.2.446"\n', "0.2.447") == 'x\n__version__ = "0.2.447"\n'
    assert mt.set_version('version = "0.2.446"\n', "0.2.447") == 'version = "0.2.447"\n'


def test_changelog_from_fragments():
    sec = mt.changelog_section("0.2.450", "10 Dec 2026", {"0584": "Merges without waiting\n\n- A queue.\n",
                                                          "0583": "Tests for 500 jobs\n\n- Split.\n"})
    assert sec.startswith("## 0.2.450 – 10 Dec 2026 – Tests for 500 jobs (task 0583); Merges without waiting (task 0584)")
    assert "- A queue." in sec and "- Split." in sec
    log = mt.add_changelog("# Changelog\n\nIntro.\n\n## 0.2.449 – x\n\n- old\n", sec)
    assert log.index("0.2.450") < log.index("0.2.449") and log.startswith("# Changelog\n\nIntro.\n")


# ------------------------------------------------------------------------------------------------------- batches

def _git(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, check=True).stdout.strip()


def _commit(cwd, files, msg):
    for k, v in files.items():
        p = cwd / k
        p.parent.mkdir(parents=True, exist_ok=True)
        if v is None:
            p.unlink()
        else:
            p.write_text(v)
    _git(cwd, "add", "-A")
    _git(cwd, "commit", "-q", "-m", msg)
    return _git(cwd, "rev-parse", "HEAD")


def test_a_batch_merges_counts_and_writes_the_version(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.com")
    _git(r, "config", "user.name", "t")
    base = {"tools/ci_check_pccheck.py": "MIN_LINES_FULL = 240\n",
            "fresing_render/__init__.py": '__version__ = "0.2.446"\n',
            "fresing_render/blender_manifest.toml": 'version = "0.2.446"\n',
            "fresing_render/checks.py": "lines = []\n",
            "fresing_render/tour.py": "STOPS = ['a']\n",
            "CHANGELOG.md": "# Changelog\n\n## 0.2.446 – old\n"}
    main = _commit(r, base, "base")
    _git(r, "checkout", "-q", "-b", "t1")
    a = _commit(r, {"tools/ci_check_pccheck.py": "MIN_LINES_FULL = 241\n",
                    "fresing_render/a.py": '@line("a", since="next")\n',
                    "changes/0601.md": "Feature A\n\n- A.\n"}, "task 0601")
    _git(r, "checkout", "-q", "main")
    _git(r, "checkout", "-q", "-b", "t2")
    b = _commit(r, {"tools/ci_check_pccheck.py": "MIN_LINES_FULL = 241\n",
                    "fresing_render/b.py": '@line("b", since="next")\n',
                    "changes/0602.md": "Feature B\n\n- B.\n"}, "task 0602")
    _git(r, "checkout", "-q", "main")
    _git(r, "checkout", "-q", "-b", "t3")
    c = _commit(r, {"fresing_render/tour.py": "STOPS = ['c']\n"}, "task 0603")
    _git(r, "checkout", "-q", "main")
    _git(r, "checkout", "-q", "-b", "t4")
    d = _commit(r, {"fresing_render/tour.py": "STOPS = ['d']\n"}, "task 0604")
    _git(r, "checkout", "-q", "main")
    res = mt.build(main, [entry("0601", a), entry("0602", b), entry("0603", c), entry("0604", d)],
                   "0.2.447", "10 Dec 2026", str(r))
    assert res["merged"] == ["0601", "0602", "0603"]
    assert "0604" in res["back"] and "tour.py" in res["back"]["0604"]
    show = lambda f: _git(r, "show", f"{res['head']}:{f}")
    assert show("tools/ci_check_pccheck.py") == "MIN_LINES_FULL = 242"
    assert show("fresing_render/__init__.py") == '__version__ = "0.2.447"'
    assert show("fresing_render/blender_manifest.toml") == 'version = "0.2.447"'
    assert show("fresing_render/a.py") == '@line("a", since="0.2.447")'
    log = show("CHANGELOG.md")
    assert "## 0.2.447 – 10 Dec 2026 – Feature A (task 0601); Feature B (task 0602)" in log
    assert not _git(r, "ls-tree", "--name-only", res["head"], "changes/")


def test_after_red_sends_back_the_named_task_or_splits():
    changed = {"1": {"fresing_render/blender/tour.py"}, "2": {"fresing_render/blender/lock.py"}, "3": {"x.py"}}
    assert mt.after_red(["1", "2", "3"], {"fresing_render/blender/lock.py", "tests/test_lock.py"}, changed) == \
        {"back": ["2"], "next": [["1", "3"]]}
    assert mt.after_red(["1", "2", "3", "4"], {"tests/test_other.py"}, changed) == \
        {"back": [], "next": [["1", "2"], ["3", "4"]]}
    assert mt.after_red(["2"], set(), changed) == {"back": ["2"], "next": []}


def test_the_same_raise_on_both_sides_counts_twice_only_when_asked():
    base = "MIN_LINES_FULL = 240\n"
    one = base.replace("240", "241")
    assert mt.merge_text(base, one, one) == one                         # git's view: one change
    assert mt.merge_text(base, one, one, add_same=True) == "MIN_LINES_FULL = 242\n"


# ------------------------------------------------------------------------------------- the claim taken by itself

class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_claim_when_free_waits_for_the_door_then_claims():
    c, answers = Clock(), iter([1, 1, 0])
    assert mt.claim_when_free("0601", lambda: next(answers), lambda: [], minutes=9, sleep=c.sleep, clock=c) == 0
    assert c.t == 120


def test_claim_when_free_gives_up_after_its_minutes_and_says_call_again():
    c = Clock()
    assert mt.claim_when_free("0601", lambda: 1, lambda: [], minutes=9, sleep=c.sleep, clock=c) == 2
    assert c.t <= 9 * 60


def test_claim_when_free_lets_the_older_queued_task_go_first():
    c, tried = Clock(), []
    q = [[entry("0600"), entry("0601")]] * 3 + [[entry("0601")]] * 10
    it = iter(q)
    got = mt.claim_when_free("0601", lambda: tried.append(c.t) or 0, lambda: next(it), sleep=c.sleep, clock=c)
    assert got == 0 and tried == [180]


def test_merge_lines_on_a_long_file():
    base = "".join(f"line {i}\n" for i in range(3000)) + "MIN = 10\n" + "".join(f"x{i}\n" for i in range(3000))
    a = base.replace("line 5\n", "line 5 changed\n").replace("MIN = 10", "MIN = 11")
    b = base.replace("x2999\n", "x2999\nnew line\n").replace("MIN = 10", "MIN = 11")
    got = mt.merge_lines(base, a, b, add_same=True)
    assert "line 5 changed\n" in got and "MIN = 12\n" in got and got.endswith("x2999\nnew line\n")
    assert mt.merge_lines(base, a, b) .count("MIN = 11") == 1
