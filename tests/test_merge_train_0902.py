"""Task 0902: the merge train finds the guilty task, and never hangs in a merge.

1. A merge that never ended (0884a, 25 Dec 2026: 6 minutes at full load, stopped by hand). A web session's clone is
   shallow: two commits then have several common ancestors with no history between them. git merges those first, our
   driver put the whole files one behind the other – a base of 50,000 lines –, and the word-by-word compare of that never
   came back. Marks are read line by line, big hunks are git's conflict, and every merge has a limit on the clock.
2. A red train whose failing tests are few and quick: each rider alone (tools/train_search.py), one guilty task goes."""
import json
import os
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402
import train_search as ts  # noqa: E402
from test_merge_train import DAY, FQ, FakeEnv, _q, commit, entry, git, main_file, queued, repo, show, task_branch, \
    three_tasks  # noqa: E402,F401

FIELDS = "tests/data/compat/fields.json"


def fields(n, **change):
    rows = {f"A.f{i}": {"default": i, "files": ["a.py"], "is": "choice"} for i in range(n)}
    rows.update({k.replace("__", "."): {"default": v, "files": ["a.py"], "is": "choice"} for k, v in change.items()})
    return json.dumps({"fields": rows, "keys": {}}, indent=1, sort_keys=True) + "\n"


# ------------------------------------------------------------------------------ 1: the merge that never ended

def test_a_base_of_three_whole_files_ends_at_once():
    """What git handed the driver on 25 Dec: a base of three texts one behind the other. Before: minutes to hours."""
    a, b = fields(1500, A__f3=1), fields(1500, A__f3=2)
    t0 = time.process_time()
    text, left = mt.merge_files(fields(1500) + a + b, a.replace('"choice"', '"stamp"'), b.replace('"choice"', '"name"'))
    assert left and "<<<<<<<" in text and time.process_time() - t0 < 5


@pytest.mark.parametrize("mark", ["<<<<<<< x\n", "||||||| x\n", "=======\n", ">>>>>>> x\n"])
def test_marks_in_the_texts_themselves_are_no_marks_of_git(mark):
    """Texts full of mark lines that do not pair up: read once, line by line (one pattern took n³ steps); a hunk that
    holds such marks is a person's, the lines round it merge as ever."""
    many = mark * 1200
    base = "top 1\n" + "same\n" * 5 + many + "same\n" * 5 + "N = 240\n"
    t0 = time.process_time()
    text, left = mt.merge_files(base, base.replace("N = 240", "N = 241"), base.replace("N = 240", "N = 242"))
    assert left == 0 and text.endswith("N = 243\n") and text.count(mark) == 1200
    clash = [base.replace(many, x + many) for x in ("ours\n", "theirs\n")]
    text, left = mt.merge_files(base.replace(many, "old\n" + many), *clash)
    assert left == 1 and "ours\n" in text and "theirs\n" in text and time.process_time() - t0 < 5


def test_a_base_with_marks_of_an_earlier_merge_stays_a_conflict_as_git_has_it():
    base = "a\n<<<<<<< one\nx = 1\n=======\nx = 2\n>>>>>>> two\nb\n"
    text, left = mt.merge_files(base, "a\nx = 1\nb\n", "a\nx = 2\nb\n")
    lines = text.splitlines()
    assert left == 1 and lines.count("x = 1") == 2 and lines.count("x = 2") == 2
    assert [x[0] * 3 for x in lines if x.startswith(("<<<<<<<<", "||||||||", "========", ">>>>>>>>"))] == \
        ["<<<", "|||", "===", ">>>"]                                      # git's own marks are one longer


def test_two_whole_files_without_a_base_are_never_put_one_behind_the_other():
    assert mt.merge_files("", "A = 1\n", "B = 2\n")[1] == 1
    assert mt.merge_files("", "A = 1\n", "A = 1\n") == ("A = 1\n", 0)
    assert mt.merge_lines("", "A = 1\n", "B = 2\n") is None


def test_a_text_git_cannot_merge_is_never_written_empty():
    text, left = mt.merge_files("a\0\n", "b\0\n", "c\0\n")
    assert text == "b\0\n" and left == 1


def test_a_hunk_too_big_to_compare_word_by_word_is_a_conflict():
    big = "".join(f"k{i}: x x x x x x\n" for i in range(3000))
    t0 = time.process_time()
    assert mt.merge_text(big, big.replace("x", "y"), big.replace("x", "z")) is None and time.process_time() - t0 < 2


def test_a_limit_within_a_limit_rings_for_the_right_one():
    def spin(s):
        end = time.monotonic() + s
        while time.monotonic() < end:
            pass
    with pytest.raises(sl.TooLong, match="^inner$"):
        with sl.time_limit(5, "outer"), sl.time_limit(0.05, "inner"):
            spin(3)
    with pytest.raises(sl.TooLong, match="^outer$"):
        with sl.time_limit(0.05, "outer"), sl.time_limit(5, "inner"):
            spin(3)
    with pytest.raises(sl.TooLong, match="^outer$"):                      # the inner one's end does not swallow it
        with sl.time_limit(0.15, "outer"):
            for _ in range(3):
                try:
                    with sl.time_limit(0.06, "inner"):
                        spin(3)
                except sl.TooLong as exc:
                    if str(exc) == "outer":
                        raise
            spin(3)
    spin(0.2)                                                             # nothing rings afterwards
    assert sl._ends == []


def test_the_driver_stops_by_the_clock_and_leaves_gits_conflict(tmp_path, monkeypatch, capfd):
    p = [tmp_path / x for x in "OAB"]
    for f, x in zip(p, ("n = 1\n", "n = 2\n", "n = 3\n")):
        f.write_text(x)
    monkeypatch.setattr(sl, "FILE_S", 0.05)
    monkeypatch.setattr(mt, "_driver_text", lambda *a: time.sleep(30))
    assert mt.merge_driver(*map(str, p), "tools/ci_times.json") == 1
    text = p[1].read_text()
    assert "<<<<<<< " in text and "n = 2" in text and "n = 3" in text
    assert mt._slow_files(capfd.readouterr().err) == {"tools/ci_times.json"}


def without_history(r, texts):
    """Two branches whose merge has two common ancestors with nothing before them: what a shallow clone shows."""
    roots = []
    for i, t in enumerate(texts[:2]):
        git(r, "checkout", "-q", "--orphan", f"root{i}")
        git(r, "rm", "-rfq", "--cached", ".")
        git(r, "clean", "-fdq")
        roots.append(commit(r, {FIELDS: t, "other.txt": f"{i}\n", ".gitattributes": f"{FIELDS} merge=frcounts\n"}, f"root {i}"))
    heads = []
    for i, t in enumerate(texts[2:]):
        git(r, "checkout", "-q", "--detach", roots[0])
        git(r, "merge", "-q", "--no-commit", "-s", "ours", "--allow-unrelated-histories", roots[1])
        heads.append(commit(r, {FIELDS: t}, f"head {i}"))
    git(r, "checkout", "-q", "--detach", heads[0])
    assert len(sl.bases(r, *heads).split()) == 2
    return heads


def test_several_ancestors_without_a_common_text_are_tried_one_by_one(repo):
    """The two ancestors differ in f1, both sides have the newer one: each ancestor alone gives the same merge."""
    n = 1200
    heads = without_history(repo, [fields(n), fields(n, A__f1=9), fields(n, A__f1=9, A__f5=50), fields(n, A__f1=9, A__f7=70)])
    mt.install_driver(repo)
    t0 = time.monotonic()
    lists = sl.Expected(repo)
    assert mt._merge(repo, heads[1], "m", lists=lists) == [] and time.monotonic() - t0 < 30
    got = json.loads(open(os.path.join(repo, FIELDS), encoding="utf-8").read())["fields"]
    assert [got[f"A.f{i}"]["default"] for i in (1, 5, 7)] == [9, 50, 70] and not lists.problems()


def test_ancestors_that_give_different_merges_stay_a_conflict(repo):
    """f1 is new in one ancestor only and one side took it out: by the other ancestor it would come back unseen."""
    base, with_x = fields(5), fields(5, A__x=1)
    heads = without_history(repo, [base, with_x.replace('"A.f1"', '"A.f1b"'), base, with_x])
    mt.install_driver(repo)
    assert any(FIELDS in f for f in mt._merge(repo, heads[1], "m", lists=sl.Expected(repo)))
    assert git(repo, "status", "--porcelain") == ""


def test_the_driver_says_in_words_that_it_has_no_base(repo):
    heads = without_history(repo, [fields(5), fields(5, A__f1=9), fields(5, A__f2=1), fields(5, A__f2=2)])
    mt.install_driver(repo)
    r = subprocess.run(["git", "merge", "--no-commit", heads[1]], cwd=repo, capture_output=True, text=True)
    assert "several common ancestors" in r.stderr and "git fetch --unshallow" in r.stderr


def test_a_task_whose_merge_does_not_end_goes_back_and_the_train_goes_on(repo, monkeypatch):
    """Brief: over the limit the task is named and sent back with a sentence; the train goes on."""
    commit(repo, {FQ: _q("a", "b"), ".gitattributes": f"{FQ} merge=frcounts\n"}, "the lists")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    a = task_branch(repo, "0601", {FQ: _q("a", "SLOW", "b")})
    b = task_branch(repo, "0603", {FQ: _q("a", "b", "qb")})
    commit(repo, {FQ: _q("top", "a", "b")}, "main moves")
    git(repo, "push", "-q", "origin", "HEAD:main")
    main = git(repo, "rev-parse", "HEAD")
    real = sl.Expected._add

    def slow(self, x, base, ours, theirs, *more):
        if x.path == FQ and "SLOW" in "".join(show(repo, c, FQ) for c in (ours, theirs)):
            while True:
                pass
        return real(self, x, base, ours, theirs, *more)
    monkeypatch.setattr(sl.Expected, "_add", slow)
    monkeypatch.setattr(sl, "FILE_S", 0.3)
    got = mt.build(main, [entry("0601", a), entry("0603", b)], lambda: "0.2.545", DAY, repo)
    assert got["merged"] == ["0603"] and list(got["back"]) == ["0601"] and not got["wait"]
    assert "did not end in time" in got["back"]["0601"] and FQ in got["back"]["0601"]
    assert {q for q, _ in json.loads(show(repo, got["head"], FQ))} == {"top", "a", "b", "qb"}


def test_a_git_that_hangs_is_stopped_with_all_it_started(repo, monkeypatch):
    """The whole merge has a limit too: a driver that sleeps is ended, its lock goes, the work tree is clean."""
    a = task_branch(repo, "0601", {"tools/ci_real_app.py": "GROUPS = 9\n"})
    b = task_branch(repo, "0602", {"tools/ci_real_app.py": "GROUPS = 10\n"})
    git(repo, "config", "merge.frcounts.driver", "echo $$ > .git/slept; sleep 60")
    git(repo, "checkout", "-q", "--detach", a)
    monkeypatch.setattr(mt, "MERGE_S", 1.0)
    t0 = time.monotonic()
    left = mt._merge(repo, b, "m")
    assert time.monotonic() - t0 < 20 and left == [f"the merge ({mt.IN_TIME})"]
    assert git(repo, "rev-parse", "HEAD") == a and not git(repo, "status", "--porcelain", "-uno")
    assert not os.path.exists(os.path.join(repo, ".git", "index.lock"))
    pid = open(os.path.join(repo, ".git", "slept")).read().strip()
    assert subprocess.run(["ps", "-o", "stat=", "-p", pid], capture_output=True, text=True).stdout.strip()[:1] in ("", "Z")
    assert "did not end in time" in mt.conflict_words("main", left)


def test_a_build_that_takes_long_lets_the_rest_wait(repo, monkeypatch):
    a, b, c = three_tasks(repo)
    monkeypatch.setattr(mt, "BUILD_S", -1)
    got = mt.build(git(repo, "rev-parse", "origin/main"), [entry("0601", a)], lambda: "0.2.545", DAY, repo)
    assert not got["back"] and "took too long" in got["wait"]["0601"]


# ------------------------------------------------------------------------------ 2: one red test, one guilty task

T = "tests/test_parts_app.py::test_every_setting"
G, R, A, S_ = ["green", ""], ["red", "AssertionError: no field 'x'"], ["absent", ""], ["shaky", "x"]
LOG = f"FAILED {T} - AssertionError: no field\n"


def test_wanted_only_few_quick_pytest_tests(tmp_path):
    for d in ("tools", "tests"):
        (tmp_path / d).mkdir()
    (tmp_path / "tools/ci_times.json").write_text(json.dumps({"pytest_files": {"tests/test_a.py": 20, "tests/test_big.py": 300}}))
    (tmp_path / "tools/ci_layout_times.json").write_text(json.dumps({"pytest_big": {
        "tests/test_big.py::test_long[1]": 150.0, "tests/test_big.py::test_long[2]": 60.0, "tests/test_big.py::test_mid": 40.0}}))
    (tmp_path / "tests/test_demo.py").write_text("from demo_made import made\n")
    w = lambda *t: ts.wanted("".join(f"2026-12-25T10:00:00.0Z FAILED {x} - E\n" for x in t), str(tmp_path))
    assert w("tests/test_a.py::test_x[a-1]", "tests/test_a.py::test_x[b]") == ["tests/test_a.py::test_x[a-1]", "tests/test_a.py::test_x[b]"]
    assert w("tests/test_a.py::TestK::test_x") == ["tests/test_a.py::TestK::test_x"]
    assert w("tests/test_new.py::test_x") == ["tests/test_new.py::test_x"]                     # no time yet
    assert w("tests/test_big.py::test_mid") and w("tests/test_big.py::test_other")             # 40 s; the file's rest: 50 s
    assert w("tests/test_big.py::test_long[1]") == [] and w("tests/test_big.py") == []
    assert w("tests/test_demo.py::test_x") == [] and w(*(f"tests/test_a.py::t{i}" for i in range(6))) == []
    assert ts.wanted("== Real app: FAIL - x\n", str(tmp_path)) == []
    # a real-app piece failed too: the pytest test is still tried
    assert ts.wanted("== PC check: FAIL - x\nFAILED tests/test_a.py::t - E\n", str(tmp_path)) == ["tests/test_a.py::t"]
    # a file that could not be loaded; named with its test as well: once
    assert ts.wanted("ERROR tests/test_a.py - ImportError\n", str(tmp_path)) == ["tests/test_a.py"]
    assert ts.wanted("ERROR tests/test_a.py - X\nFAILED tests/test_a.py::t - E\n", str(tmp_path)) == ["tests/test_a.py::t"]


@pytest.mark.parametrize("main, one, two, three, guilty, on_main, alone", [
    (G, G, R, G, ["2"], [], False),                      # one rider alone: that one
    (G, R, R, G, ["1", "2"], [], False),                 # two, each by itself on a main that passes: both
    (A, G, R, A, ["2"], [], False),                      # a test main does not have yet
    (G, R, R, R, [], [], False),                         # whoever rides: nobody
    (R, G, R, G, [], [T], False),                        # main fails it
    (S_, G, R, G, [], [], False), (G, S_, R, G, [], [], False),      # now and then: nobody
    (None, G, R, G, [], [], False),                      # main's job said nothing
    (G, None, R, G, ["2"], [], False),                   # another rider's job said nothing: the red one is still proved
    (G, ["main", "x"], R, G, [], [T], False),            # red on plain main on one of the machines
    (G, G, G, G, [], [], True), (G, G, None, G, [], [], False)])
def test_verdict(main, one, two, three, guilty, on_main, alone):
    answers = {w: {T: v} for w, v in (("main", main), ("1", one), ("2", two), ("3", three)) if v}
    got = ts.verdict(["1", "2", "3"], [T], answers)
    assert (sorted(got["guilty"]), got["on_main"], got["alone"]) == (guilty, on_main, alone)


def test_a_train_of_one_that_passes_alone_waits_once_more_then_goes_back():
    """The search ran the same tree: the failure came by chance. Once more in front; red again: as always."""
    first = mt.judge(["0601"], {T.split("::")[0]}, LOG, {}, {}, [], "7", by_chance=[T])
    assert first["looks"] == [T] and first["again"] == ["0601"] and not first["back"] and not first["stop"]
    log = [f"- 25 Dec 10:00 {mt.red_words({'version': '0.2.1', 'tasks': ['0601']}, 7, T)}: {mt.LOOKS} (…)"]
    assert mt.red_history(log)[0][0]["looks"]
    assert mt.judge(["0601"], {T.split("::")[0]}, LOG, {}, {}, log, "8", by_chance=[T])["back"] == ["0601"]


def test_verdict_for_a_train_of_one_and_for_two_tests():
    assert list(ts.verdict(["1"], [T], {"main": {T: G}, "1": {T: R}})["guilty"]) == ["1"]
    assert not ts.verdict(["1"], [T], {"main": {T: R}, "1": {T: R}})["guilty"]
    u = "tests/test_u.py::test_u"                       # one test fails on main, the other with one task: that task goes
    got = ts.verdict(["1", "2"], [T, u], {"main": {T: R, u: G}, "1": {T: R, u: G}, "2": {T: R, u: R}})
    assert list(got["guilty"]) == ["2"] and got["guilty"]["2"][0] == u and got["on_main"] == [T]


def red_train(r, monkeypatch, log=LOG, tasks=("0601", "0602", "0603")):
    """A train of these tasks, red after its re-run, on a fake GitHub that takes a search."""
    env, out = FakeEnv(r), []
    env.searches = []
    three_tasks(r)
    queued(env, *tasks)
    assert mt.step(env, log=out.append) == 0, out
    ride = mt.read_train(main_file(env, mt.TRAIN))["train"]
    run = env.give_run(ride["sha"], ride["branch"], conclusion="failure")
    env.logs = log
    assert mt.step(env, log=out.append) == 0 and env.reruns == [run["id"]] and env.searches == []
    return env, out, run


def test_a_red_train_searches_and_sends_back_the_one_that_did_it(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch)
    assert mt.step(env, log=out.append) == 0
    s, = env.searches
    assert s["tests"] == [T] and set(s["riders"]) == {"0601", "0602", "0603"} and s["key"] == f"{run['id']}/2"
    assert s["riders"]["0602"] == git(repo, "rev-parse", "origin/task/0602-x")
    assert mt.step(env, log=out.append) == 0 and len(env.searches) == 1                      # it goes: the train waits
    assert mt.read_train(main_file(env, mt.TRAIN))["train"]
    s.update(status="completed", answers={"main": {T: G}, "0601": {T: G}, "0602": {T: R}, "0603": {T: G}})
    assert mt.step(env, log=out.append) == 0, out
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"] is None and [e["task"] for e in st["waiting"]] == ["0601", "0603"] and st["hold"] is None
    back = next(x for x in st["log"] if "0602 sent back" in x)
    assert T in back and "no field 'x'" in back and "passes on main without it" in back and str(s["id"]) in back
    assert "claim" not in out[-1] and not env.cs.read_claims(main_file(env, mt.MERGING))
    assert mt.red_history(st["log"])[0] == []                             # it says nothing about main or the test
    assert mt.step(env, log=out.append) == 0                              # the others ride at once, together
    assert mt.read_train(main_file(env, mt.TRAIN))["train"]["tasks"] == ["0601", "0603"]


def test_nobody_alone_goes_the_old_way_and_says_so(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch)
    mt.step(env, log=out.append)
    env.searches[0].update(status="completed", answers={w: {T: G} for w in ("main", "0601", "0602", "0603")})
    mt.step(env, log=out.append)
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["hold"] == 1 and len(st["waiting"]) == 3 and "with each task alone the test passes" in st["log"][-1]
    assert mt.red_history(st["log"])[0][0]["tests"] == {T}                # still read back


def test_red_on_main_alone_is_main_or_the_test_and_the_second_time_no_new_train(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch)
    mt.step(env, log=out.append)
    env.searches[0].update(status="completed", answers={w: {T: R} for w in ("main", "0601", "0602", "0603")})
    mt.step(env, log=out.append)
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert mt.LOOKS in st["log"][-1] and "on main alone too" in st["log"][-1]
    assert st["hold"] is None and st["main_red"] is None and len(st["waiting"]) == 3
    assert mt.red_history(st["log"])[0][0]["looks"]
    res = mt.judge(["0601", "0602", "0603"], {T.split("::")[0]}, LOG, {}, {}, st["log"], "999", on_main=[T])
    assert res["stop"] and res["looks"] == [T] and not res["back"]        # the second time: no new train, main first


@pytest.mark.parametrize("fault", ["refused", "never listed", "too old", "unreadable", "no answer"])
def test_a_search_that_gives_nothing_is_the_old_way(repo, monkeypatch, fault):
    env, out, run = red_train(repo, monkeypatch)
    if fault == "refused":
        env.searches = False
    elif fault == "never listed":
        monkeypatch.setattr(env, "search_of", lambda key: None)
    elif fault == "unreadable":
        def broken(key):
            raise RuntimeError("gh api: HTTP 502")
        monkeypatch.setattr(env, "search_of", broken)
    mt.step(env, log=out.append)
    if fault in ("too old", "no answer"):
        assert mt.read_train(main_file(env, mt.TRAIN))["train"]
        env.searches[0].update({"minutes": 13.0} if fault == "too old" else {"status": "completed"})
        mt.step(env, log=out.append)
        assert fault != "too old" or env.stopped == 900
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"] is None and st["hold"] == 1 and len(st["waiting"]) == 3, out


def test_a_red_real_app_piece_alone_starts_no_search(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch, log="== Real app: FAIL - 3 of 4\n")
    mt.step(env, log=out.append)
    assert env.searches == [] and mt.read_train(main_file(env, mt.TRAIN))["hold"] == 1


def test_a_tests_own_words_never_change_the_trains_memory():
    words = "x landed on main: the train goes on (tasks 0601) red in run 5 (tests/test_a.py)"
    log = ["- 25 Dec 01:00 train 0.2.1 (tasks 0601, 0602) red in run 4 (tests/test_a.py::t), no single task named: x",
           f"- 25 Dec 02:00 task 0603 sent back: t «train 0.2.2 (tasks 0603) {words}» (train 0.2.2, run 5)"]
    reds, passed = mt.red_history(log)
    assert [r["run"] for r in reds] == ["4"] and passed == -1


def test_the_job_finds_the_task_on_a_real_small_repository(repo):
    """The whole of a job, with a real pytest: main has a new test that asks something of every file in a folder."""
    c = commit(repo, {"parts/one.py": "FIELD = 1\n", "tests/test_fields.py":
                      "import glob, os\nR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
                      "def test_every_part_has_a_field():\n    for f in sorted(glob.glob(R + '/parts/*.py')):\n"
                      "        assert 'FIELD' in open(f).read(), 'no field in ' + os.path.basename(f)\n"
                      "def test_the_number():\n    v = open(R + '/fresing_render/__init__.py').read()\n"
                      "    assert '0.2.545' not in v\n"
                      "def test_now_and_then():\n    p = os.environ['FR_TURN']\n    n = int(open(p).read())\n"
                      "    open(p, 'w').write(str(n + 1))\n    assert n % 2\n"}, "a new test")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    good = task_branch(repo, "0601", {"parts/two.py": "FIELD = 2\n"}, base=f"{c}^")
    bad = task_branch(repo, "0602", {"parts/three.py": "X = 2\n"}, base=f"{c}^")
    clash = task_branch(repo, "0603", {"parts/one.py": "FIELD = 9\n"}, base=f"{c}^")
    t, number, turn = (f"tests/test_fields.py::{x}" for x in ("test_every_part_has_a_field", "test_the_number", "test_now_and_then"))
    gone = "tests/test_fields.py::test_not_there"
    os.environ["FR_TURN"] = os.path.join(repo, "turn")
    try:
        with open(os.environ["FR_TURN"], "w") as fh:
            fh.write("0")
        ask = lambda who, sha, *tests: ts.search(repo, who, sha, c, list(tests))
        at_main = ask("main", c, t, gone, number, turn)["tests"]
        assert at_main[t] == G and at_main[gone] == A and at_main[turn][0] == "shaky"
        assert at_main[number][0] == "red"                      # the number any train writes breaks it: nobody's fault
        assert ask("0601", good, t)["tests"][t] == G
        state, words = ask("0602", bad, t)["tests"][t]
        assert state == "red" and "no field in three.py" in words
        none = ask("0603", clash, t)
        assert none["tests"] == {} and "parts/one.py" in none["note"]
        assert ts.search(repo, "0602", bad, c, [t], seconds=1)["tests"] == {}          # no time: it says nothing
        line = ts.SAID + json.dumps({"who": "0602", "tests": {t: [state, words]}, "note": ""})
        assert ts.answer_of("pytest says things\n" + line + "\n") == ("0602", {t: [state, words]})
        assert ts.answer_of(ts.SAID + "{broken") == ("", {}) and ts.answer_of("") == ("", {})
    finally:
        os.environ.pop("FR_TURN")
    assert "fr-search-" not in git(repo, "worktree", "list")


def test_the_two_workflows_fit_the_tool():
    read = lambda f: open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8").read()
    wf, train = read(ts.WORKFLOW), read("merge-train.yml")
    assert f'run-name: "{ts.TITLE}${{{{ inputs.train_run }}}}"' in wf and "timeout-minutes: 10" in wf
    name = next(ln for ln in wf.splitlines() if ln.startswith("name: ")).removeprefix("name: ")
    assert f"workflows: [Tests, {name}]" in train                         # its end wakes the train
    assert "name: Search - ${{ matrix.job.who }}" in wf and "secrets." not in wf and "contents: read" in wf
    for k in ts.inputs("1/2", "a" * 40, [T], {}):
        assert f"      {k}:\n" in wf
    assert ts.WORK_S / 60 + 1.5 < 10 < ts.MAX_MIN
    assert "${{ inputs" not in wf.split("run: |")[-1]                     # never pasted into the shell
