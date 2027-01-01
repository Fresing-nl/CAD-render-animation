"""Task 0912, the independent tester ("breaker"): tries to make the search for the task that keeps a train from being
written send back the wrong one, stand still, loop, lose or double a task, or keep / lose a limit it should not.

Tests named ``test_fault_*`` show a fault found (they fail on the branch as written); the others are what held. The small
repositories of tests/test_merge_train_0912.py: ``task(…, dump=False)`` = a task whose own list does not say what its code
does (guilty alone); half1.txt + half2.txt = two that are guilty only together."""
import os
import random
import signal
import subprocess
import sys
import threading
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ci_status as cs  # noqa: E402
import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402
from test_merge_train import FakeEnv, commit, git, main_file, repo, show, write  # noqa: E402,F401
from test_merge_train_0912 import CODE, FD, RED, UNWRITTEN, go, lists, new_log, task  # noqa: E402,F401
from test_merge_train_breaker import other_clone, queue_all, report_push, session_queues, train  # noqa: E402

HALF1, HALF2 = {"half1.txt": "1\n"}, {"half2.txt": "2\n"}


def waiting(env):
    return [e["task"] for e in train(env)["waiting"]]


def back_of(env):
    """The tasks with a "sent back" line, in the log's order."""
    return [x.split(" task ")[1].split()[0] for x in train(env)["log"] if " sent back: " in x]


def during_the_search(monkeypatch, what, when="main"):
    """Run ``what()`` once, while the step looks for the guilty task (before main alone, or before rider ``when``)."""
    real, done = mt._alone, []

    def alone(cwd, main, who, *a):
        if not done and (who or "main") == when:
            done.append(1)
            what()
        return real(cwd, main, who, *a)
    monkeypatch.setattr(mt, "_alone", alone)
    return done


def machine_push(r, files, msg):
    """Another machine pushes to main."""
    o = other_clone(r, "lead")
    git(o, "checkout", "-q", "-B", "main", "origin/main")
    commit(o, files, msg)
    git(o, "push", "-q", "origin", "main")


def clean(r):
    """No work tree, lock or merge of the step is left in the train's checkout."""
    assert len(git(r, "worktree", "list").splitlines()) == 1
    assert not [f for _, _, fs in os.walk(os.path.join(r, ".git")) for f in fs if f.endswith(".lock")]
    assert git(r, "status", "--porcelain") == ""


def ring_when(pid_file):
    """The search's time is over as soon as a process has written its number there (no guess how fast this machine is)."""
    def wait():
        for _ in range(600):
            if pid_file.exists() and pid_file.read_text().strip():
                sl._ends[0] = (time.monotonic(), sl._ends[0][1])
                os.kill(os.getpid(), signal.SIGALRM)
                return
            time.sleep(0.05)
    threading.Thread(target=wait, daemon=True).start()


def ended(pid_file):
    """The process whose number stands there is gone (or only waits to be counted out)."""
    for _ in range(30):
        try:
            with open(f"/proc/{int(pid_file.read_text())}/stat") as fh:
                if fh.read().rsplit(")", 1)[1].split()[0] == "Z":
                    return True
        except OSError:
            return True
        time.sleep(0.1)
    return False


# =============================================================================================== races

def test_fault_the_guilty_task_queued_its_fix_while_the_step_searched(lists, monkeypatch):
    """The search takes minutes. The guilty task's session pushes the fix, waits for green and queues again meanwhile (its
    line keeps its place, with the new commit). ``_take_claim`` keeps such a line; the new write must too – else the fix
    is taken off the list and its session has ended its turn."""
    task(lists, "0601", dump=False), task(lists, "0602"), task(lists, "0603")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602", "0603")
    fixed = []

    def fix():
        o = other_clone(lists)
        git(o, "checkout", "-q", "-B", "task/0601-x", "origin/task/0601-x")
        subprocess.run([sys.executable, os.path.join(o, "tests/test_functions_split.py"), "--write"], check=True)
        fixed.append(commit(o, {}, "the list written again"))
        git(o, "push", "-q", "origin", "task/0601-x")
        env.give_run(fixed[0], "task/0601-x")
        session_queues(lists, "0601", env.runs, no_version=False)
    assert during_the_search(monkeypatch, fix, "0602") == []
    assert mt.step(env, log=out.append) == 0 and fixed
    st = train(env)
    everywhere = {e["task"]: e["sha"] for e in st["waiting"] + st["riding"]}
    assert everywhere.get("0601") == fixed[0], f"0601's new line is gone: {everywhere}, {st['log']}"


def test_main_moves_while_the_step_searches(lists, monkeypatch):
    """A session queues, the lead edits TASKS.md, code lands on main: nobody is lost, the others ride on main as it is."""
    for n in ("0601", "0602", "0603", "0604"):
        task(lists, n, dump=n != "0602")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602", "0603")
    sha = git(lists, "rev-parse", "origin/task/0604-x")
    env.give_run(sha, "task/0604-x")

    def busy():
        session_queues(lists, "0604", env.runs, no_version=False)
        machine_push(lists, {"TASKS.md": show(lists, "origin/main", "TASKS.md") + "\nA line.\n"}, "lead")
        machine_push(lists, {"fresing_render/new.py": "N = 1\n"}, "code")
    done = during_the_search(monkeypatch, busy, "0603")
    assert mt.step(env, log=out.append) == 0 and done, out
    st = train(env)
    assert st["train"]["tasks"] == ["0601", "0603", "0604"] and not st["waiting"] and back_of(env) == ["0602"]
    git(lists, "fetch", "-q", "origin")
    assert show(lists, st["train"]["sha"], "fresing_render/new.py") == "N = 1"
    clean(lists)


def test_a_session_takes_the_claim_while_the_step_searches(lists, monkeypatch):
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602", "0603")
    line = "0.2.545 · task 0699 · task/0699-x · claimed 15 Dec 01:00"

    def claim():
        git(lists, "fetch", "-q", "origin")
        machine_push(lists, {cs.MERGING: cs.write_claim(show(lists, "origin/main", cs.MERGING) + "\n", line, "")}, "claim")
    during_the_search(monkeypatch, claim)
    assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert not st["train"] and waiting(env) == ["0601", "0603"] and back_of(env) == ["0602"], out
    assert line in main_file(env, cs.MERGING) and st["hold"] is None


@pytest.mark.parametrize("fails, sent", [(4, []), (3, ["0602"])])
def test_a_write_that_fails_loses_nobody(lists, monkeypatch, fails, sent):
    """main refuses the send-back write: four times in a row = nothing changed and the step starts the next one."""
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602", "0603")
    real, n = env.push_main, []

    def refused(files, message):
        n.append(message)
        return (False, "refused") if len(n) <= fails else real(files, message)
    env.push_main, env.again_n = refused, 0
    code = mt.step(env, log=out.append)
    if sent:
        assert code == 0 and train(env)["train"]["tasks"] == ["0601", "0603"] and back_of(env) == sent
    else:
        assert code == 1 and env.started == [1] and waiting(env) == ["0601", "0602", "0603"] and not back_of(env)
        assert mt.step(env, log=out.append) == 0 and train(env)["train"]["tasks"] == ["0601", "0603"]
    clean(lists)


# =============================================================================================== who it is

def test_fault_all_riders_guilty_is_not_said_to_be_nobody(lists):
    """Main alone can be written, each of the two alone cannot, each for a row of its own: both are the cause. Today
    nobody is named, a limit of one is set and the log says "no single task is the cause"."""
    task(lists, "0601", dump="old"), task(lists, "0602", dump="old")
    env, out, code = go(lists, "0601", "0602")
    assert code == 0 and "no single task is the cause" not in new_log(env), new_log(env)
    assert back_of(env) == ["0601", "0602"]


def test_fault_a_command_that_stops_once_sends_an_innocent_task_back(lists, monkeypatch):
    """0601 is the cause. 0603's list is right, but its command stops once (Blender crashed, the machine was slow) while
    it is tried alone. 0902's rule: nobody goes back on one failure – and the train's fault was another one."""
    task(lists, "0601", dump="old"), task(lists, "0602"), task(lists, "0603")
    real, crashed = sl._side_by_side, []

    def once(cwd, asks, seconds=300):
        have = {n for n in ("0601", "0602", "0603") if os.path.exists(
            os.path.join(cwd, f"fresing_render/core/functions/t{n}.py"))}
        if have == {"0603"} and not crashed:
            crashed.append(1)
            return [(x, -11, "Segmentation fault") for x, _ in asks]
        return real(cwd, asks, seconds)
    monkeypatch.setattr(sl, "_side_by_side", once)
    env, out, code = go(lists, "0601", "0602", "0603")
    assert crashed and code == 0 and back_of(env) == ["0601"], train(env)["log"]


def test_all_guilty_come_off_the_list_and_leave_no_limit(lists):
    for n in ("0601", "0602", "0603"):
        task(lists, n, dump="old")
    env, out, _ = go(lists, "0601", "0602", "0603")
    for _ in range(6):
        if not waiting(env):
            break
        assert mt.step(env, log=out.append) == 0
    st = train(env)
    assert sorted(back_of(env)) == ["0601", "0602", "0603"] and not st["train"] and st["hold"] is None, out


def test_a_guilty_one_a_pair_a_conflict_with_main_and_one_with_a_rider(lists):
    """All in one batch of six: the guilty one and the conflict go back, the rest lands or waits; nobody else is blamed."""
    task(lists, "0601", files={CODE: "ours\n"})                                   # conflicts with main
    task(lists, "0602", dump=False, files={"shared.txt": "a\n"})
    task(lists, "0603", files={**HALF1, "other.txt": "x\n"}), task(lists, "0604", files={"other.txt": "y\n"})
    task(lists, "0605", files=HALF2), task(lists, "0606")
    git(lists, "checkout", "-q", "--detach", "origin/main")
    write(lists, CODE, "theirs\n")
    subprocess.run([sys.executable, os.path.join(lists, "tests/test_functions_split.py"), "--write"], check=True)
    commit(lists, {}, "main moves")
    git(lists, "push", "-q", "origin", "HEAD:main")
    env, out, _ = go(lists, "0601", "0602", "0603", "0604", "0605", "0606")
    assert "0602" in back_of(env) and not {"0603", "0604", "0605", "0606"} & set(back_of(env)), out
    landed = run_to_the_end(env, out)
    assert set(back_of(env)) - {"0604", "0605"} == {"0601", "0602"}               # 0604 meets 0603, 0605 its other half
    assert {"0603", "0606"} <= set(landed)


def test_the_report_push_of_a_rider_is_tried_too(lists):
    """The head that rides is the report push, not the queued commit."""
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602", "0603")
    for n in ("0601", "0602"):
        report_push(lists, n)
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"]["tasks"] == ["0601", "0603"] and back_of(env) == ["0602"], out


def test_a_task_from_before_mains_new_functions_is_not_blamed(lists):
    """The riders left main before another task's function landed: their own lists lack it, rightly."""
    task(lists, "0601"), task(lists, "0602"), task(lists, "0603", dump="old")
    write(lists, "fresing_render/core/functions/t0609.py", 'fn(id="f0609", order=1, since="0.2.1")\n')
    subprocess.run([sys.executable, os.path.join(lists, "tests/test_functions_split.py"), "--write"], check=True)
    commit(lists, {}, "0609 landed")
    git(lists, "push", "-q", "origin", "HEAD:main")
    env, out, code = go(lists, "0601", "0602", "0603")
    st = train(env)
    assert st["train"] and st["train"]["tasks"] == ["0601", "0602"] and back_of(env) == ["0603"], out
    assert '"f0609"' in show(lists, st["train"]["sha"], FD)


def test_without_blender_the_lists_that_need_none_are_searched_as_well(lists, monkeypatch):
    real = sl.python_for
    monkeypatch.setattr(sl, "python_for", lambda blender: "" if blender else real(False))
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    env, out, code = go(lists, "0601", "0602", "0603")
    assert code == 0 and train(env)["train"]["tasks"] == ["0601", "0603"] and back_of(env) == ["0602"], out


def test_without_blender_its_lists_are_compared_and_no_command_is_run(lists, monkeypatch):
    path = "tests/data/tour_dump_0585d3.json"
    monkeypatch.setattr(sl, "python_for", lambda blender: "" if blender else "/nowhere")
    write(lists, path, '{"sets": [{"id": "a"}], "stops": [], "fingerprints": {}}')
    ex = sl.Expected(lists)
    assert not ex.can_write and ex.alone({path: ["tour set a is lost"]}) == {path: []}
    ex.want[path] = {"tour set b": {}}
    assert any("tour set b is lost" in x for x in ex.alone({path: ["tour set a is lost"]})[path])


# =============================================================================================== the clock

def test_the_clock_rings_inside_git_and_leaves_nothing(lists, monkeypatch, tmp_path):
    """The search's time is over while git merges with a rider (a merge driver that sleeps): the group ends, no lock or
    work tree stays, the old way is taken, and the next step works."""
    flag, pid = tmp_path / "slow", tmp_path / "pid"
    commit(lists, {".gitattributes": "tools/ci_real_app.py merge=frcounts\nslow.txt merge=slow\n", "slow.txt": "0\n"}, "slow")
    git(lists, "push", "-q", "origin", "HEAD:main")
    git(lists, "config", "merge.slow.driver", f"sh -c 'test -e {flag} && echo $$ > {pid} && sleep 60; exit 0'")
    for n in ("0601", "0602", "0603", "0604"):
        task(lists, n, dump=n != "0604", files={"slow.txt": n} if n == "0601" else {})
    machine_push(lists, {"slow.txt": "main\n"}, "main changes it too")
    during_the_search(monkeypatch, lambda: (flag.write_text("x"), ring_when(pid)), "0601")
    env, out, code = go(lists, "0601", "0602", "0603", "0604")
    assert pid.exists(), out
    assert code == 0 and train(env)["hold"] == 2 and "was not found in time" in new_log(env) and not back_of(env)
    clean(lists)
    assert ended(pid)
    flag.unlink()
    assert mt.step(env, log=out.append) == 0 and train(env)["train"]["tasks"] == ["0601", "0602"]


def test_the_clock_rings_inside_a_command_and_what_is_known_counts(lists, monkeypatch, tmp_path):
    """Main, the innocent and the guilty one have answered when the time is over in the last rider's command."""
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    task(lists, "0604")
    real = sl._side_by_side

    def last_sleeps(cwd, asks, seconds=300):
        if os.path.exists(os.path.join(cwd, "fresing_render/core/functions/t0604.py")) and not os.path.exists(
                os.path.join(cwd, "fresing_render/core/functions/t0601.py")):
            ring_when(tmp_path / "pid")
            asks = [(x, ("-c", f"import os, time; open({str(tmp_path / 'pid')!r}, 'w').write(str(os.getpid())); "
                         "time.sleep(60)")) for x, _ in asks]
        return real(cwd, asks, seconds)
    monkeypatch.setattr(sl, "_side_by_side", last_sleeps)
    env, out, code = go(lists, "0601", "0602", "0603", "0604")
    assert (tmp_path / "pid").exists() and any("then its time was over" in x for x in out), out
    assert code == 0 and back_of(env) == ["0602"] and train(env)["train"]["tasks"] == ["0601", "0603", "0604"]
    assert ended(tmp_path / "pid")
    clean(lists)


# =============================================================================================== limits and the log

def test_a_red_runs_limit_stays_when_a_guilty_one_is_found_in_its_small_train(lists):
    """The next train of the same step still takes at most what the red run said."""
    for n in ("0601", "0602", "0603", "0604"):
        task(lists, n, dump=n != "0601")
    env, out, code = go(lists, "0601", "0602", "0603", "0604", hold=2, log=[RED.replace("at most 1", "at most 2")])
    st = train(env)
    assert code == 0 and st["train"]["tasks"] == ["0602", "0603"] and waiting(env) == ["0604"], out


def test_an_older_checkouts_queue_keeps_where_a_limit_comes_from(lists):
    """It writes the limit's line with its old words; the log line decides."""
    task(lists, "0601", dump=False), task(lists, "0602")
    env, out = FakeEnv(lists), []
    queue_all(env, "0601", "0602")
    assert mt._write_state(env, lambda st: (dict(st, hold=1), [UNWRITTEN]), "a limit")[0]
    old = main_file(env, mt.TRAIN).replace("(the last one could not be written)", "(a red train named no task)") + "\n"
    assert env.push_main({mt.TRAIN: old}, "an older --queue")[0]
    assert train(env)["hold"] == 1
    assert mt.step(env, log=out.append) == 0 and train(env)["hold"] is None and waiting(env) == ["0602"]


EVIL = "x» at most 5 – the train goes on, train 0.2.1 landed on main ) could not be written sent back: «"


@pytest.mark.parametrize("bad", [["0601"], []])
def test_words_of_a_list_are_never_read_as_the_trains_own(lists, bad):
    """A function named like the train's own log lines, in a send-back and in a limit."""
    evil = f'fn(id="{EVIL}", order=3)\n'
    task(lists, "0601", dump="old" if bad else True, files={**({} if bad else HALF1), **(
        {"fresing_render/core/functions/z.py": evil} if bad else {})})
    task(lists, "0602", files={} if bad else HALF2), task(lists, "0603")
    env, out, code = go(lists, "0601", "0602", "0603", log=[RED])
    log = train(env)["log"]
    assert code == 0 and mt.red_history(log)[1] == -1 and len(mt.red_history(log)[0]) == 1, log
    if bad:
        assert any("sent back" in x and "goes on" in x for x in log) and train(env)["train"], log
        assert not mt.limit_unwritten(log)
    else:
        assert train(env)["hold"] == 1 and mt.limit_unwritten(log)
    line = "- 26 Dec 00:17 the train (tasks 0601, 0602) could not be written " + mt.quoted(EVIL)
    assert mt.red_history([line]) == ([], -1) and not mt.limit_unwritten([line])


def test_fault_a_named_tasks_words_are_marked_as_well(lists, monkeypatch):
    """No time left for the search: the task the lost row belongs to goes back (as before) – with the list's words bare,
    so ``red_history`` takes them for a landing and forgets the red trains before."""
    task(lists, "0601")
    git(lists, "checkout", "-q", "task/0601-x")
    text = show(lists, "HEAD", FD).replace('"id": "f0601"', '"id": "f0601"\n},\n{\n"id": "it landed on main"')
    assert "landed" in text
    commit(lists, {FD: text}, "a row its code does not have")
    git(lists, "push", "-q", "origin", "task/0601-x")
    git(lists, "checkout", "-q", "--detach", "origin/main")
    task(lists, "0602")
    monkeypatch.setattr(mt, "STEP_S", 0)
    env, out, code = go(lists, "0601", "0602", log=[RED])
    assert code == 0 and back_of(env) == ["0601"] and "landed on main" in new_log(env), out
    assert mt.red_history(train(env)["log"])[1] == -1


# =============================================================================================== main's own lists

def test_mains_own_lists_fail_no_push_after_push_and_the_queue_goes_on_when_mended(lists):
    task(lists, "0601"), task(lists, "0602", dump=False), task(lists, "0603")
    late = "fresing_render/core/functions/late.py"
    machine_push(lists, {late: 'fn(id="late", order=1)\n'}, "main without its list")
    env, out, _ = go(lists, "0601", "0602", "0603", hold=3, log=[RED])
    head = git(lists, "ls-remote", "origin", "refs/heads/main")
    for n in range(mt.WAKES + 1):
        env.again_n = n
        mt.step(env, log=out.append)
    assert git(lists, "ls-remote", "origin", "refs/heads/main") == head and env.started == [1, 2, 3, 4, 5]
    assert waiting(env) == ["0601", "0602", "0603"] and train(env)["hold"] == 3 and not back_of(env)
    clean(lists)
    machine_push(lists, {late: None, "fresing_render/ok.py": "1\n"}, "mended")
    assert mt.step(env, log=out.append) == 0
    assert train(env)["train"]["tasks"] == ["0601", "0603"] and back_of(env) == ["0602"], out


def test_fault_the_line_about_mains_lists_says_what_is_wrong_with_main(lists):
    """main lacks the row "late"; the train failed on 0601's "g0601" too. The line that asks a person to mend main quotes
    the train's words, g0601 among them (which main does not have at all), not what main alone answered."""
    task(lists, "0601", dump="old"), task(lists, "0602")
    machine_push(lists, {"fresing_render/core/functions/late.py": 'fn(id="late", order=1, since="0.2.1")\n'}, "stale")
    env, out, _ = go(lists, "0601", "0602")
    line = train(env)["log"][-1]
    assert mt.MAIN_LISTS in line and not back_of(env)
    assert "function late " in line and "g0601" not in line, line


# =============================================================================================== whole trains

def run_to_the_end(env, out, most=40):
    """Every train that leaves is green; steps until nobody waits or rides -> the landed tasks, in order."""
    landed, again = [], 0
    for _ in range(most):
        st = train(env)
        places = [e["task"] for e in st["waiting"] + st["riding"]]
        assert len(places) == len(set(places)) and not set(places) & set(landed), (places, landed)
        if not places:
            break
        if st["train"]:
            env.give_run(st["train"]["sha"], st["train"]["branch"])
            tasks = st["train"]["tasks"]
            assert mt.step(env, log=out.append) == 0, out
            assert not train(env)["train"], out
            landed += tasks
            again = 0
            continue
        before = st
        assert mt.step(env, log=out.append) == 0, out
        again = again + 1 if train(env) == before else 0
        assert again < 2, ("the train stands still", out[-5:])
    else:
        raise AssertionError(("no end", out[-10:]))
    return landed


@pytest.mark.parametrize("seed", range(3))
def test_random_whole_trains_against_a_simple_oracle(lists, seed):
    """Guilty alone: named and never on main. Good: on main, never sent back. A pair: one lands, the other goes back.
    Everybody in exactly one place at every step."""
    rnd = random.Random(seed)
    kinds = rnd.sample(["bad", "bad", "good", "good", "good", "one", "two"], 7)[:rnd.randint(5, 7)]
    names = {f"06{i:02}": k for i, k in enumerate(kinds, 1)}
    for n, k in names.items():
        task(lists, n, dump="old" if k == "bad" else True, files={"one": HALF1, "two": HALF2}.get(k))
    env, out, _ = go(lists, *names)
    landed, back = run_to_the_end(env, out), back_of(env)
    assert sorted(landed + back) == sorted(names), (names, landed, back)
    for n, k in names.items():
        if k in ("good", "bad"):
            assert n in (landed if k == "good" else back), (names, landed, back)
    pair = [n for n, k in names.items() if k in ("one", "two")]
    assert len(set(pair) & set(back)) == (1 if len(pair) == 2 else 0)
    ids = show(lists, "origin/main", FD)
    assert all((f'"f{n}"' in ids) == (n in landed) for n in names) and '"only.together"' not in ids
    assert train(env)["hold"] is None
    clean(lists)
