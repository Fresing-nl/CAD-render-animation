"""Task 0912: a train that cannot be written finds out who it is in the same step, sends that task back and goes on with
the others; the limit of a smaller train goes when it did its work.

On 26 Dec 2026 0854c's step dump stopped the train twice: nobody was named, six became three became one, and the limit of
one stayed for the next train although 0854c had gone – with 21 tasks waiting."""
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
from test_merge_train import FakeEnv, commit, git, main_file, repo, show, write  # noqa: E402,F401
from test_merge_train_breaker import queue_all, train  # noqa: E402

FD, CODE = "tests/data/functions_dump.json", "fresing_render/core/functions/motion.py"
# the function list's command, small: every fn(id=…), and one more when two files stand side by side
LISTER = """import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if "--write" in sys.argv:
    if os.path.exists(os.path.join(R, "broken.txt")):
        sys.exit("the command stops")
    ids = []
    for n in sorted(os.listdir(os.path.join(R, "fresing_render/core/functions"))):
        ids += re.findall(r'fn\\(id="([^"]+)"', open(os.path.join(R, "fresing_render/core/functions", n)).read())
    if all(os.path.exists(os.path.join(R, x)) for x in ("half1.txt", "half2.txt")):
        ids.append("only.together")
    json.dump({"functions": [{"id": i} for i in ids]}, open(os.path.join(R, "tests/data/functions_dump.json"), "w"), indent=0)
"""


@pytest.fixture
def lists(repo):
    commit(repo, {"tests/test_functions_split.py": LISTER, FD: "{}"}, "the lists")
    subprocess.run([sys.executable, os.path.join(repo, "tests/test_functions_split.py"), "--write"], check=True)
    commit(repo, {}, "dump")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    return repo


def task(r, name, dump=True, files=None):
    """A task with a function in a file of its own. ``dump`` False: its list does not say so – it is the guilty one;
    "old": it wrote its list, then changed the code once more."""
    git(r, "checkout", "-q", "-B", f"task/{name}-x", "origin/main")
    write(r, f"fresing_render/core/functions/t{name}.py", f'fn(id="f{name}", order=1, title="F", family="motion", since="next")\n')
    if dump:
        subprocess.run([sys.executable, os.path.join(r, "tests/test_functions_split.py"), "--write"], check=True)
    if dump == "old":
        write(r, f"fresing_render/core/functions/u{name}.py", f'fn(id="g{name}", order=1)\n')
    sha = commit(r, {f"changes/{name}.md": f"# T{name}\n\n- t\n", **(files or {})}, f"task {name}")
    git(r, "push", "-q", "-f", "origin", f"task/{name}-x")
    git(r, "checkout", "-q", "--detach", "origin/main")
    return sha


def go(r, *tasks, hold=None, log=()):
    """Queue the tasks, with a limit and log lines from before when given, and take one step."""
    env, out = FakeEnv(r), []
    queue_all(env, *tasks)
    if hold or log:
        assert mt._write_state(env, lambda st: (dict(st, hold=hold), list(log)), "a limit")[0]
    return env, out, mt.step(env, log=out.append)


def new_log(env):
    return "\n".join(train(env)["log"])


@pytest.mark.parametrize("bad, good", [(["0601"], ["0602", "0603"]), (["0603"], ["0601", "0602"]),
                                       (["0601", "0604"], ["0602", "0603"])])
def test_the_guilty_go_back_and_the_others_ride_in_the_same_step(lists, bad, good):
    names = sorted(bad + good)
    for n in names:
        task(lists, n, dump=n in good)
    env, out, code = go(lists, *names)
    st = train(env)
    assert code == 0 and st["train"] and st["train"]["tasks"] == good, out
    assert not st["waiting"] and st["hold"] is None
    for n in bad:
        line = next(x for x in st["log"] if f"task {n} sent back" in x)
        assert f"function f{n} is there" in line and "merge main into your branch, write the list again" in line
        assert "tests/test_functions_split.py --write" in line
    said = next(x for x in st["log"] if "the train (tasks " + ", ".join(names) in x)
    assert ("0601 alone is the cause; the other 2 ride" if bad == ["0601"] else "0603 alone is the cause; the other 2 ride"
            if bad == ["0603"] else "0601, 0604, each alone, are the cause; the other 2 ride") in said
    assert not any(f"task {n} sent back" in x for n in good for x in st["log"])


def test_two_that_are_guilty_only_together_make_a_smaller_train_that_says_why(lists):
    a, b = {"half1.txt": "1\n"}, {"half2.txt": "2\n"}
    task(lists, "0601", files=a), task(lists, "0602", files=b), task(lists, "0603"), task(lists, "0604")
    env, out, code = go(lists, "0601", "0602", "0603", "0604")
    st = train(env)
    assert code == 0 and not st["train"] and len(st["waiting"]) == 4 and st["hold"] == 2, out
    assert "each task alone can be written: the next train takes at most 2" in st["log"][-1]
    assert "(the last one could not be written)" in main_file(env, mt.TRAIN)
    assert any("(the last one could not be written)" in x for x in mt.describe_train(main_file(env, mt.TRAIN)))
    assert mt.step(env, log=out.append) == 0 and train(env)["hold"] == 1                    # both are in the first half
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and st["hold"] is None                           # and nobody was sent back
    assert "sent back" not in new_log(env)


UNWRITTEN = "26 Dec 00:17 the train (tasks 0601, 0602) could not be written «x at most 9», no single task is the cause: the " \
            "next train takes at most 1"
RED = "26 Dec 00:17 train 0.2.544 (tasks 0601, 0602) red in run 7 (tests/test_x.py::test_a), no single task named: the next " \
      "train takes at most 1"


@pytest.mark.parametrize("line, hold", [(UNWRITTEN, None), (RED, 1)])
def test_a_limit_goes_with_the_task_it_was_for_but_one_from_a_red_run_stays(lists, line, hold):
    """As on 26 Dec 00:21: a train of one, its list is the cause. (The limit of a red run looks for a failing test: that
    one is still on board somewhere.)"""
    task(lists, "0601", dump="old"), task(lists, "0602"), task(lists, "0603")
    env, out, code = go(lists, "0601", "0602", "0603", hold=1, log=[line])
    st = train(env)
    assert code == 0 and not st["train"] and [e["task"] for e in st["waiting"]] == ["0602", "0603"], out
    assert st["hold"] == hold and "task 0601 sent back" in st["log"][-1]
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"]["tasks"] == (["0602"] if hold else ["0602", "0603"])


def test_the_limit_goes_too_when_the_small_train_has_another_reason_to_send_back(lists):
    task(lists, "0601", files={CODE: "ours\n"}), task(lists, "0602"), task(lists, "0603")
    commit(lists, {CODE: "theirs\n"}, "main moves")
    subprocess.run([sys.executable, os.path.join(lists, "tests/test_functions_split.py"), "--write"], check=True)
    commit(lists, {}, "dump")
    git(lists, "push", "-q", "origin", "HEAD:main")
    env, out, code = go(lists, "0601", "0602", "0603", hold=1, log=[UNWRITTEN])
    assert code == 0 and train(env)["hold"] is None and "0601 sent back: a conflict with main" in new_log(env), out


def test_a_red_runs_limit_made_smaller_by_an_unwritten_train_is_still_the_red_runs(lists):
    a, b = {"half1.txt": "1\n"}, {"half2.txt": "2\n"}
    task(lists, "0601", files=a), task(lists, "0602", files=b), task(lists, "0603")
    env, out, code = go(lists, "0601", "0602", "0603", hold=2, log=[RED])
    st = train(env)
    assert code == 0 and st["hold"] == 1 and mt.RED_BEFORE in st["log"][-1] and not mt.limit_unwritten(st["log"]), out
    assert "(a red train named no task)" in main_file(env, mt.TRAIN)


def test_a_task_with_two_faulty_lists_hears_of_both():
    text = mt.back_words([(FD, "x"), ("tests/data/tour_dump_0585d3.json", "y")])
    assert "«x»" in text and "«y»" in text and "test_functions_split.py --write and" in text and "test_tour_split.py" in text


def test_where_a_limit_comes_from_is_read_from_the_last_line_that_sets_one():
    assert mt.limit_unwritten(["- " + RED, "- " + UNWRITTEN, "- 26 Dec 00:20 task 0601 sent back: at most 5 of them"])
    assert not mt.limit_unwritten(["- " + UNWRITTEN, "- " + RED]) and not mt.limit_unwritten([])
    assert mt.red_history(["- " + UNWRITTEN]) == ([], -1)


@pytest.mark.parametrize("how", ["stale", "command"])
def test_when_mains_own_lists_fail_nobody_goes_back_and_it_is_said_once(lists, how):
    task(lists, "0601"), task(lists, "0602")
    git(lists, "checkout", "-q", "--detach", "origin/main")
    commit(lists, {"broken.txt": "x\n"} if how == "command" else
           {"fresing_render/core/functions/late.py": 'fn(id="late", order=1)\n'}, "main without its list")
    git(lists, "push", "-q", "origin", "HEAD:main")
    env, out, code = go(lists, "0601", "0602")
    for _ in range(2):
        st = train(env)
        assert not st["train"] and len(st["waiting"]) == 2 and st["hold"] is None, out
        assert mt.MAIN_LISTS in st["log"][-1] and len(st["log"]) == 1
        mt.step(env, log=out.append)
    env.again_n = 0
    assert mt.step(env, log=out.append) == 0 and env.started == [1]                          # it tries again by itself


def test_not_found_in_time_is_todays_way(lists, monkeypatch):
    for n in ("0601", "0602", "0603", "0604"):
        task(lists, n, dump=n != "0604")
    real = mt._alone

    def slow(cwd, main, who, *a):
        if who:
            time.sleep(30)
        return real(cwd, main, who, *a)
    monkeypatch.setattr(mt, "_alone", slow)
    monkeypatch.setattr(mt, "WHO_S", 5.5)
    t0 = time.monotonic()
    env, out, code = go(lists, "0601", "0602", "0603", "0604")
    st = train(env)
    assert code == 0 and len(st["waiting"]) == 4 and st["hold"] == 2 and time.monotonic() - t0 < 28, out
    assert "who it is was not found in time: the next train takes at most 2" in st["log"][-1]


def test_a_search_that_breaks_or_an_old_step_is_no_worse_than_before(lists, monkeypatch):
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    monkeypatch.setattr(mt, "_alone", lambda *a: 1 / 0)
    env, out, code = go(lists, "0601", "0602", "0603")
    assert code == 0 and train(env)["hold"] == 1 and "no task named: the next train" in new_log(env), out
    monkeypatch.undo()
    monkeypatch.setattr(mt, "GO_ON_S", 0)                                 # late: the others are the next step's
    assert mt._write_state(env, lambda st: (dict(st, hold=None), []), "again")[0]
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert not st["train"] and st["hold"] is None and [e["task"] for e in st["waiting"]] == ["0601", "0603"]
    assert mt.step(env, log=out.append) == 0 and train(env)["train"]["tasks"] == ["0601", "0603"]


def test_a_dry_run_says_who(lists):
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602", "0603")
    before = main_file(env, mt.TRAIN)
    assert mt.step(env, dry=True, log=out.append) == 1
    assert any("dry: task 0602 would go back" in x for x in out) and main_file(env, mt.TRAIN) == before


# ------------------------------------------------------------------------------------------- the slow list, in part

def test_only_the_sets_the_lines_name_are_made_again():
    cmd, mine = sl.step_part(["crane / A film / step 5 (CAMERA): step box lost the row \"x / y\"", "steps of set mill is lost",
                              "lay / Boom / Build is lost"], "/tmp/o.gz")
    assert cmd == ("tools/steps_dump_0585g.py", "/tmp/o.gz", "--sets", "crane,lay,mill")
    assert mine("crane / A film / Build") and mine("steps of set crane") and not mine("the step dump") and not mine("cranes / a")
    assert sl.step_part(["crane / A / Build is lost", "the step dump: errors came out as 1"], "o") is None
    assert sl.step_part(["could not be written again (…)"], "o") is None and sl.step_part([], "o") is None
    assert sl.BY_PATH["tests/data/steps_0585g/dump.json.gz"].part is sl.step_part


def test_a_part_is_compared_with_that_part_and_the_file_stays_as_it_is(lists, monkeypatch):
    import dataclasses
    real = sl.BY_PATH[FD]
    code = "import json,sys; json.dump({'functions': [{'id': 'b1'}, {'id': 'b2'}, {'id': 'a'}]}, open(sys.argv[1], 'w'))"
    x = dataclasses.replace(real, part=lambda lines, out: (("-c", code, out), lambda name: name.startswith("function b")))
    monkeypatch.setitem(sl.BY_PATH, FD, x)
    write(lists, FD, '{"functions": [{"id": "b1"}, {"id": "z"}]}')
    got = sl.Expected(lists).alone({FD: ["function b1 is lost"]})
    assert got == {FD: [f"function b2 is {sl.ADDED}"]}                    # neither "a" nor "z": not asked for
    assert open(os.path.join(lists, FD)).read() == '{"functions": [{"id": "b1"}, {"id": "z"}]}'


def test_a_command_over_its_time_ends_with_what_it_started(tmp_path):
    child = f"import time, sys; open({str(tmp_path / 'pid')!r}, 'w').write(str(__import__('os').getpid())); time.sleep(60)"
    code = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {child!r}])"
    x = sl.BY_PATH[FD]

    def gone():
        for _ in range(50):
            try:
                with open(f"/proc/{(tmp_path / 'pid').read_text()}/stat") as fh:
                    if fh.read().rsplit(")", 1)[1].split()[0] == "Z":
                        return True
            except OSError:
                return True
            time.sleep(0.1)
        return False
    t0 = time.monotonic()
    (_, rc, said), = sl._side_by_side(str(tmp_path), [(x, ("-c", code))], seconds=2)
    assert rc and "stopped after" in said and gone()
    with pytest.raises(sl.TooLong), sl.time_limit(2, "round it"):
        sl._side_by_side(str(tmp_path), [(x, ("-c", code))])
    assert gone() and time.monotonic() - t0 < 20


def test_the_workflow_has_room_for_the_search_and_a_second_build():
    wf = open(os.path.join(ROOT, ".github", "workflows", "merge-train.yml"), encoding="utf-8").read()
    limit = int(wf.split("timeout-minutes: ")[1].split()[0])
    # the oldest step that builds again: its merges (one may just have begun), its lists' commands; before the step ~1 min,
    # 7 when Blender has to be installed (its own limit: 6)
    assert limit * 60 >= 7 * 60 + mt.GO_ON_S + mt.BUILD_S + mt.MERGE_S + 300 and limit * 60 >= 7 * 60 + mt.STEP_S
