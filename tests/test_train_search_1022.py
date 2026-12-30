"""Task 1022: the search for the guilty task names it when one clear answer is there, and says so when it knows nothing.

30 Dec 2026, search 52788806016 for a red train of 1000e, 1000f and 0979: one case of 83 had failed; each job ran all 83
(6 minutes) two or three times, and at 8 minutes said "stopped" and nothing else – although 0979's job had seen the case
red and main's job had seen it green. ``LOGS`` is what those four jobs printed."""

SECS = 31      # until a run has recorded it (task 1022)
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
import train_search as ts  # noqa: E402
from test_merge_train import commit, git, main_file, repo, task_branch  # noqa: E402,F401
from test_merge_train_0902 import red_train  # noqa: E402

T = "tests/test_train_frame.py::test_a_sort_is_drawn_inside_its_size_and_its_limits"
CASE = T + "[diesel_fast]"
RED_OUT = ("=================================== FAILURES ===================================\n"
           "E   AssertionError: close\nE   assert (4.005 == 3.958 ± 0.03)\n"
           "=========================== short test summary info ============================\n"
           f"FAILED {CASE} - AssertionError: close\n1 failed, 82 passed in 354.16s (0:05:54)\n")
LOGS = {"1000f": (("green", 369.85),), "1000e": ((None, 480.0),), "0979": (("red", 354.16), (None, 126.0)),
        "main": (("green", 363.68), (None, 117.0))}
G, R = ["green", ""], ["red", "AssertionError: close"]


def test_only_the_case_that_failed_is_searched_for():
    log = f"2026-12-30T16:00:00.0Z FAILED {CASE} - AssertionError: close\n"
    assert ts.wanted(log) == [CASE]
    assert ts.recorded_seconds(CASE) <= ts.LONG_S
    odd = "tests/test_a.py::test_b[a b - c]"                              # a case's name may hold spaces, dashes, brackets
    more = "tests/test_a.py::TestK::test_b[x[1]-ö]"
    assert ts.wanted(f"FAILED {odd} - KeyError: 'x'\nFAILED {more} - ValueError: [2]\n") in ([odd, more], sorted([odd, more]))
    assert ts.wanted(f"FAILED {CASE}\n") == [CASE]                        # no words behind it
    assert all(ts.TEST_ID.match(x) for x in (CASE, odd, more)) and not ts.TEST_ID.match(CASE + "\nx")


def test_many_cases_of_one_test_are_a_few_of_them():
    """One fault often breaks every case of a test: it is still one small search, not none."""
    log = "".join(f"FAILED {T}[s{n:02}] - x\n" for n in range(40)) + "FAILED tests/test_a.py::test_b - y\n"
    got = ts.wanted(log)
    assert len(got) == ts.MOST and "tests/test_a.py::test_b" in got and T + "[s00]" in got
    assert ts.wanted("".join(f"FAILED tests/test_a.py::t{n}[a] - x\n" for n in range(6))) == []       # too many tests


def played(monkeypatch, who, tests, runs):
    """``search`` with pytest played from ``runs`` = [(state or None: the clock ended it, seconds)] -> (answer, printed)."""
    left, clock = list(runs), [0.0]

    def go(tree, test, end):
        state, secs = left.pop(0)
        clock[0] += secs
        if state is None or clock[0] > end:
            raise ts.NoTime
        return (state, ts.words_of(RED_OUT) if state == "red" else "")
    monkeypatch.setattr(ts, "go", go)
    monkeypatch.setattr(ts.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(ts, "_alone", lambda *a: "")
    monkeypatch.setattr(ts, "_empty_task", lambda *a: "")
    monkeypatch.setattr(mt, "git", lambda *a, **k: None)
    said = []
    monkeypatch.setattr(ts, "say", lambda got: said.append(ts.SAID + json.dumps(got)))
    got = ts.search("", who, "", "", tests)
    return got, "\n".join(said)


def test_the_jobs_of_search_52788806016_name_the_task(monkeypatch):
    """The same four jobs, no faster: what each had seen when the time ran out is in its answer now, and it is enough."""
    answers = {}
    for who, runs in LOGS.items():
        got, printed = played(monkeypatch, who, [CASE], runs)
        assert got["tests"] == ({} if who == "1000e" else {CASE: R if who == "0979" else G}), who
        assert "stopped after 8 min" in got["note"] or who == "1000f"
        if who != "1000e":                                      # the job killed before its end: the line after the try counts
            assert ts.answer_of(printed) == (who, got["tests"])
            answers[who] = got["tests"]
        else:
            assert f"nothing known of {CASE}" in got["note"]
    found = ts.verdict(["1000e", "1000f", "0979"], [CASE], answers)
    assert found["guilty"] == {"0979": (CASE, "AssertionError: close")} and found["unknown"] == ["1000e"]


def test_every_test_has_its_first_try_before_any_has_its_second(monkeypatch):
    a, b = CASE, "tests/test_a.py::test_b"
    got, _ = played(monkeypatch, "0979", [a, b], [("red", 200), ("red", 200), (None, 100)])
    assert got["tests"] == {a: R, b: R} and "every test tried" in got["note"]


@pytest.mark.parametrize("who, runs, state", [
    ("main", ["green", "green", "green"], "green"), ("main", ["green", "green", "red", "red"], "red"),
    ("main", ["green", "green", "red", "green"], "shaky"), ("main", ["green", "green", "red", None], "shaky"),
    ("main", ["green", "red"], "shaky"), ("main", ["red", "red"], "red"), ("main", ["red", None], "red"),
    ("0601", ["red", "red"], "main"), ("0601", ["red", "green", "red"], "red"), ("0601", ["red", "green", "green"], "shaky"),
    ("0601", ["red", "green", None], "red"), ("0601", ["green"], "green")])
def test_the_word_after_each_try(monkeypatch, who, runs, state):
    got, _ = played(monkeypatch, who, [CASE], [(s, 5) for s in runs])
    assert got["tests"][CASE][0] == state


def test_one_red_alone_and_main_green_is_enough_but_never_without_main():
    v = lambda **a: ts.verdict(["1", "2", "3"], [CASE], {k.lstrip("_"): {CASE: x} for k, x in a.items()})
    assert list(v(main=G, _2=R)["guilty"]) == ["2"] and v(main=G, _2=R)["unknown"] == ["1", "3"]
    assert not v(_2=R)["guilty"] and v(_2=R)["unknown"] == ["main", "1", "3"]
    assert not v(main=G, _1=R, _2=R)["guilty"]                            # everybody who answered: whoever rides
    nothing = v()
    assert nothing["unknown"] == ["main", "1", "2", "3"] and not nothing["alone"] and not nothing["cleared"]
    assert ts.verdict(["1"], [CASE], {"main": {CASE: G}, "1": {CASE: G}})["unknown"] == []


def test_a_search_that_knows_nothing_is_not_read_as_nobody(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch, log=f"FAILED {CASE} - AssertionError: close\n")
    mt.step(env, log=out.append)
    assert env.searches[0]["tests"] == [CASE]
    env.searches[0].update(status="completed", answers={"0601": {CASE: G}})
    mt.step(env, log=out.append)
    last = mt.read_train(main_file(env, mt.TRAIN))["log"][-1]
    assert "does not know: no answer from main, 0602, 0603" in last and "the test passes" not in last
    assert mt.red_history([last])[0][0]["tests"] == {T}                   # the train's memory names the test as before


def test_a_case_that_fails_on_main_alone_is_the_test_not_a_task(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch, log=f"FAILED {CASE} - AssertionError: close\n")
    mt.step(env, log=out.append)
    env.searches[0].update(status="completed", answers={w: {CASE: R} for w in ("main", "0601", "0602", "0603")})
    mt.step(env, log=out.append)
    last = mt.read_train(main_file(env, mt.TRAIN))["log"][-1]
    assert mt.LOOKS in last and "on main alone too" in last and "sent back" not in last


def test_a_real_pytest_runs_the_one_case(repo, capfd):
    c = commit(repo, {"parts/a b.txt": "1\n", "tests/test_c.py":
                      "import glob, os, pytest\nR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
                      "@pytest.mark.parametrize('f', sorted(os.listdir(R + '/parts')))\n"
                      "def test_c(f):\n    print('RAN', f)\n    assert open(R + '/parts/' + f).read() == '1\\n'\n"
                      "@pytest.mark.parametrize('n', ['x y', 'z'])\ndef test_d(n):\n    assert n != 'z' and not os.path.exists(R + '/parts/bad')\n"},
               "tests with cases")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    bad = task_branch(repo, "0602", {"parts/bad": "2\n"}, base=c)
    new, d = "tests/test_c.py::test_c[bad]", "tests/test_c.py::test_d[x y]"
    assert ts.search(repo, "main", c, c, [new, d])["tests"] == {new: ["absent", ""], d: G}
    got = ts.search(repo, "0602", bad, c, [new, d])
    assert {t: s for t, (s, _) in got["tests"].items()} == {new: "red", d: "red"} and not got["note"]
    printed = capfd.readouterr().out
    assert ts.answer_of(printed) == ("0602", got["tests"]) and "2 failed" not in printed


def test_a_test_nobody_has_is_not_known_and_an_empty_case_is_a_name():
    t = "tests/test_a.py::test_b[a]"
    got = ts.verdict(["0601", "0602"], [t], {w: {t: ["absent", ""]} for w in ("main", "0601", "0602")})
    assert got["unknown"] == ["main", "0601", "0602"] and not got["alone"] and got["cleared"] == []
    new = ts.verdict(["0601", "0602"], [t], {"main": {t: ["absent", ""]}, "0601": {t: ["absent", ""]}, "0602": {t: ["red", "x"]}})
    assert list(new["guilty"]) == ["0602"]            # a rider's own new test
    assert ts.FAILED.findall("FAILED tests/test_a.py::test_p[] - x\n") == ["tests/test_a.py::test_p[]"]
    assert ts.TEST_ID.match("tests/test_a.py::test_p[]")


def test_a_test_without_an_end_leaves_the_others_their_time(tmp_path, monkeypatch):
    """Found by an independent tester: one hanging test took the search's whole time, and what it had started lived on."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_h.py").write_text(
        "import subprocess, sys\ndef test_h():\n    subprocess.run([sys.executable, '-c', 'import time; time.sleep(43.5)'])\n")
    monkeypatch.setattr(ts, "TRY_S", 4.0)
    state, words = ts.go(str(tmp_path), "tests/test_h.py::test_h", time.monotonic() + 100)
    assert state == "red" and words == "it did not end in 4 s"
    for _ in range(75):                               # a killed program is gone a moment later, on a busy machine a longer one
        ps = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.splitlines()
        if not (still := [x for x in ps if x.endswith("-c import time; time.sleep(43.5)")]):
            break
        time.sleep(0.2)                               # 15 s in all: the program itself would run for 43.5
    assert not still
    monkeypatch.setattr(ts, "TRY_S", 100.0)
    with pytest.raises(ts.NoTime):                    # the job's own time ran out: nothing is known
        ts.go(str(tmp_path), "tests/test_h.py::test_h", time.monotonic() + 6)


def test_the_tests_travel_as_a_list(monkeypatch):
    asked = []
    monkeypatch.setattr(ts, "search", lambda root, who, sha, main, tests: asked.append(tests) or {"who": who, "tests": {}, "note": ""})
    sha = "a" * 40
    odd = ["tests/test_c.py::test_d[x y]", CASE]
    text = ts.inputs("1/2", sha, odd, {})["tests"]
    assert ts.main(["--who", "main", "--sha", sha, "--main", sha, "--tests", text]) == 0 and asked == [odd]
    assert ts.main(["--who", "main", "--sha", sha, "--main", sha, "--tests", "tests/test_a.py tests/test_b.py::t"]) == 0
    assert asked[-1] == ["tests/test_a.py", "tests/test_b.py::t"]
    for bad in ("[1", '["x.py"]', "", '["tests/test_a.py::t[a\\nb]"]'):
        with pytest.raises(SystemExit):
            ts.main(["--who", "main", "--sha", sha, "--main", sha, "--tests", bad])
