"""Task 0835j, the independent tester ("breaker"): tries to break "the merge train tries again by itself".

``test_fault_*`` = a fault found (fails on the code as first written), ``test_held_*`` = an attack that held. Two worlds:
the small git repositories of tests/test_merge_train.py, and ``Sim`` – the real ``step`` on a GitHub held in memory, fast
enough to play whole evenings of trains."""

import collections
import contextlib
import os
import random
import re
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ci_status as cs  # noqa: E402
import merge_train as mt  # noqa: E402
from test_merge_train import commit, git, main_file, repo, task_branch  # noqa: E402,F401
from test_merge_train_0835j import (DUMP, before_each_claim, failed_thrice, lead_pushes, picks, ready, real_env,  # noqa: E402
                                    red, stop)
from test_merge_train_breaker import FaithfulEnv, main_head, session_queues, silent, train  # noqa: E402


# ------------------------------------------------------------------------------------- whole evenings, in memory

class Sim(mt.Env):
    """The state files in memory; a train's run is worked out from who rides (a task's ``breaks`` / ``hangs``), what is
    broken on main (``broken`` / ``main_hangs``), ``flaky`` tests and ``stop_p`` (a piece on a slow machine)."""

    def __init__(self, tasks, k=6, broken=(), main_hangs=(), flaky=None, stop_p=0.0, seed=0):
        self.cwd, self.cs, self.k, self.tasks = "/nowhere", cs, k, tasks
        self.broken, self.main_hangs, self.flaky, self.stop_p = set(broken), set(main_hangs), flaky or {}, stop_p
        self.r, self.code, self.by_hand = random.Random(seed), 0, False
        self.runs, self.logs, self.branches, self.built_on = {}, {}, {}, {}
        self.trains, self.landed, self.out = [], [], []
        st = mt.read_train("")
        for t in tasks:
            st = mt.train_enqueue(st, dict(task=t, branch=f"task/{t}-x", sha=self.sha(t), run="1", no_version=False,
                                           when=self.now()))
        self.files = {mt.TRAIN: mt.write_train(st), mt.MERGING: "# claim\n", cs.QUEUE: cs.QUEUE_HEAD}

    sha = staticmethod(lambda t: format(int(t), "040x"))
    now = lambda self: "22 Dec 10:00"
    today = lambda self: None
    pause = lambda self, s: None
    again = lambda self: 0
    start_step = lambda self, n: True
    minutes_since = lambda self, w: 1
    fetch_main = lambda self: f"main{self.code}"
    main_text = lambda self, p: self.files[p]
    push_main = lambda self, f, m: (self.files.update(f) or True, "")
    fetch_branch = lambda self, b: self.branches.get(b, "") if b.startswith("train/") else self.sha(b[5:9])
    diff_files = lambda self, a, b: ([] if a == b else ["fresing_render/new.py"]) if b.startswith("main") else [b]
    merge_base = lambda self, a, b: self.built_on.get(b, "main0")
    is_ancestor = lambda self, a, b: a.startswith("main")
    run = lambda self, i: self.runs.get(str(i))
    run_of = lambda self, sha, b: next((r for r in self.runs.values() if r["head_sha"] == sha), None)
    proven = lambda self, run: (True, "")
    failed_logs = lambda self, run: self.logs[str(run["id"])]
    released = lambda self: set()
    push_branch = lambda self, sha, b: (self.branches.update({b: sha}) or True, "")
    push_main_ff = lambda self, sha: (True, "")
    claim_expired = lambda self, c: ""
    worktree = lambda self: contextlib.nullcontext("/nowhere")
    search_of = lambda self, key: None                 # task 0902: no search here, and never the real GitHub
    start_search = lambda self, *a: False

    def rerun_failed(self, run):
        run["run_attempt"] += 1
        self.play_run(run)
        return True

    def play_run(self, run):
        bad = self.broken | {x for t in run["tasks"] for x in self.tasks[t].get("breaks", ())}
        bad |= {x for x, p in self.flaky.items() if self.r.random() < p}
        hangs = self.main_hangs | {x for t in run["tasks"] for x in self.tasks[t].get("hangs", ())}
        lines, now = [f"FAILED {x} - y" for x in sorted(bad)], set()
        slow = {"Linux - test suite 9": ""} if self.r.random() < self.stop_p else {}
        for job, where in {**{f"Linux - test suite {h}": h for h in hangs}, **slow}.items():
            lines.append(mt.stop_line(job, "15", where.split(), job in run["stopped"]))
            now.add(job)
        run["stopped"] |= now
        run["conclusion"] = "failure" if lines else "success"
        self.logs[str(run["id"])] = "\n".join(lines)

    def build(self, main, entries, *_):
        n, on = len(self.trains) + 1, [e["task"] for e in entries]
        run = {"id": 1000 + n, "head_sha": format(10 ** 9 + n, "040x"), "head_branch": "train/x", "status": "completed",
               "run_attempt": 1, "tasks": on, "stopped": set()}
        self.trains.append(on)
        self.runs[str(run["id"])], self.built_on[run["head_sha"]] = run, main
        self.play_run(run)
        return {"merged": on, "back": {}, "wait": {}, "head": run["head_sha"], "version": f"0.2.{545 + len(self.landed)}"}

    def tests_of(self, files, plan=None):
        return {x for t in self.tasks if self.sha(t) in files for x in self.tasks[t].get("picks", [f"tests/own_{t}.py"])}

    def play(self, monkeypatch, on_stop=None, most=400):
        """-> 'done' (nobody waits) | 'stopped' (NO NEW TRAIN) | 'endless'. ``on_stop(sim)`` True: go on after a stop."""
        monkeypatch.setattr(mt, "build", self.build)
        monkeypatch.setattr(mt, "tests_of", self.tests_of)
        monkeypatch.setattr(mt, "_ready", lambda env, e, m: (e["sha"], ""))
        monkeypatch.setattr(mt, "_main_run", lambda env, m: ("none", None))
        monkeypatch.setattr(mt, "lost_files", lambda env, m, log: None)      # task 0914: no repository, no files here
        for _ in range(most):
            st = mt.read_train(self.files[mt.TRAIN])
            if not st["train"] and not st["waiting"]:
                return "done"
            if st["main_red"] and not (on_stop and on_stop(self)):
                assert "NO NEW TRAIN" in "\n".join(mt.describe_train(self.files[mt.TRAIN]))
                return "stopped"
            by_hand, self.by_hand = self.by_hand, False
            mt.step(self, k=self.k, log=self.out.append, by_hand=by_hand)
            m = re.search(r"landed on main: tasks ([\w, ]+) \(", self.out[-1])
            for t in m.group(1).split(", ") if m else ():
                self.landed.append(t)
                self.broken |= set(self.tasks[t].get("brings", ()))
        return "endless"

    @property
    def sent(self):
        return [t for ln in self.out for t in re.findall(r"task (\S+) sent back", ln)]


TEN = [f"{700 + i:04d}" for i in range(10)]


@pytest.mark.parametrize("k", [1, 6])
def test_fault_six_tests_broken_on_main_send_every_task_away(monkeypatch, k):
    """A log line names 5 failing tests (``shown``: ``[:5]``), the next train's list is not cut. With 6 the sixth has no
    witness, so ``judge`` calls it the tasks' own (``rest``) and sends them back; with 5 it stops after three trains."""
    five = Sim({t: {} for t in TEN}, k=k, broken=[f"tests/test_a.py::t{i}" for i in range(5)])
    assert five.play(monkeypatch) == "stopped" and five.sent == ["0700"]
    six = Sim({t: {} for t in TEN}, k=k, broken=[f"tests/test_a.py::t{i}" for i in range(6)])
    how = six.play(monkeypatch)
    assert (how, len(six.sent) <= 2) == ("stopped", True), f"{how} after {len(six.trains)} trains, sent away: {six.sent}"


@pytest.mark.parametrize("k", [1, 6])
def test_fault_after_unrelated_code_on_main_the_broken_test_sends_everyone_away(monkeypatch, k):
    """The stop is taken off by any new code on main (or a step by hand). That line counts as "a train passed" for ever
    (``any(i > first for i in passed)``, ``first`` = the OLDEST red): no later train can stop the line again, although
    trains with no task in common go on failing the same test and none ever landed."""
    pushes = []

    def one_unrelated_push(sim):
        pushes.append(1)
        sim.code += 1
        return len(pushes) == 1
    sim = Sim({t: {} for t in TEN}, k=k, broken=["tests/test_a.py::t"])
    how = sim.play(monkeypatch, on_stop=one_unrelated_push)
    assert (how, len(sim.sent) <= 4) == ("stopped", True), f"{how} after {len(sim.trains)} trains, sent away: {sim.sent}"


def test_fault_one_old_red_line_switches_the_stop_off(monkeypatch):
    """0700 fails test t by itself and goes back. 0701 lands – and brings a fault that breaks t on main for everybody.
    From then on every train fails t, none lands; the landing before all that still counts as "t can pass"."""
    tasks = {t: {} for t in TEN}
    tasks["0700"] = {"breaks": ["tests/test_a.py::t"]}
    tasks["0701"] = {"brings": ["tests/test_a.py::t"]}
    sim = Sim(tasks, k=1)
    how = sim.play(monkeypatch)
    assert sim.landed == ["0701"]
    assert (how, len(sim.sent) <= 4) == ("stopped", True), f"{how} after {len(sim.trains)} trains, sent away: {sim.sent}"


@pytest.mark.parametrize("k", [1, 6])
def test_fault_a_test_that_hangs_on_main_sends_every_task_away(monkeypatch, k):
    """The same for a piece stopped every time in the same test, whatever tasks ride: the witnesses of a stopped piece
    are only trains WITH a task in common, so nothing ever says "main or the test"."""
    sim = Sim({t: {} for t in TEN}, k=k, main_hangs=["tests/test_hang.py"])
    how = sim.play(monkeypatch)
    assert (how, len(sim.sent) <= 2) == ("stopped", True), f"{how} after {len(sim.trains)} trains, sent away: {sim.sent}"


def test_fault_two_pc_checks_that_lost_different_lines_are_one_test():
    """"line(s) not in the report" has no "<id>: ", so ``_items`` falls back to the whole PC check: two trains whose PC
    check broke off in different pieces count as the same failing test."""
    def failing(line):
        log = f"== PC check, Full: FAIL - 3/4 passed; 1 line(s) the code declares are not in the report: {line} (9 s)\n"
        return {"realapp:pccheck"}, log
    f, log = failing("scene.props")
    line = "- 22 Dec 22:03 " + mt.red_words({"version": "0.2.638", "tasks": ["0001"]}, 7, mt.shown(f, log)) + " – fix"
    f, log = failing("milling.air")
    got = mt.judge(["0002"], f, log, {"0002": set()}, {"0002": set()}, [line], run_id=9)
    assert got["looks"] == [], got


def test_fault_a_piece_stopped_in_two_places_blames_the_last(monkeypatch):
    """Stopped in test_x the first time and in test_y the second: a slow machine. Only the last attempt's log is read,
    the log says "stopped … twice in tests/test_y.py", and the task that owns test_y goes back for it."""
    at = lambda name: DUMP.replace("test_review_motions", name)
    job = {"id": 1, "name": "Linux - test suite 58", "conclusion": "cancelled", "run_attempt": 2}
    env = real_env(monkeypatch, [job], {1: at("test_y"), 7: at("test_x")}, earlier=[dict(job, id=7, run_attempt=1)])
    text = env.failed_logs({"id": 5, "run_attempt": 2})
    got = mt.judge(["0001", "0002"], set(), text, {"0001": {"tests/test_y.py"}, "0002": {"q"}},
                   {"0001": set(), "0002": set()}, [], run_id=5)
    assert got["back"] == [], mt.shown(set(), text)


# ------------------------------------------------------------------------------------------- on real git repositories

def test_fault_a_persons_step_that_could_not_reach_github_is_forgotten(repo, monkeypatch):
    """Run workflow takes "NO NEW TRAIN" off. GitHub does not answer that moment: the step starts the next one itself,
    with inputs[again]=1 – which the workflow takes for the train's own step, so the mark stays and nobody is told."""
    env, _ = failed_thrice(repo, monkeypatch)
    env.again_n, real, asked = 0, env.run, []

    def once_down(run_id):
        asked.append(run_id)
        if len(asked) == 1:
            raise mt.Later("HTTP 502")
        return real(run_id)
    monkeypatch.setattr(env, "run", once_down)
    out = []
    assert mt.step(env, log=out.append, by_hand=True) == 0 and env.started == [1], out
    env.again_n = 1
    mt.step(env, log=out.append)                              # what merge-train.yml runs for again=1: no --by-hand
    assert train(env)["main_red"] is None, out[-1]


def test_fault_the_stop_outlives_the_fix_when_the_train_branch_was_deleted(repo, monkeypatch):
    """The workflow's fresh clone does not have the red train's commit once its branch is gone (old train branches are
    what the owner tidies up): no merge base = "main has no new code since", for ever, whatever is fixed on main."""
    env, run = failed_thrice(repo, monkeypatch)
    git(repo, "push", "-q", "origin", ":refs/heads/" + run["head_branch"])
    lead_pushes(repo, {"fresing_render/mended.py": "M = 1\n"})
    fresh = repo + "-fresh"
    git(os.path.dirname(repo), "clone", "-q", "--no-local", git(repo, "remote", "get-url", "origin"), fresh)
    git(fresh, "config", "user.email", "t@t")
    git(fresh, "config", "user.name", "t")
    env2 = FaithfulEnv(fresh)
    env2.runs, env2.next_id, out = env.runs, env.next_id, []
    assert mt.step(env2, log=out.append) == 0
    assert train(env2)["main_red"] is None, out[-1]


def test_fault_a_train_that_could_not_be_pushed_stands_when_an_old_branch_has_its_number(repo, monkeypatch):
    """After a red train the next one has the same number, so ``train/<version>`` is there already. The claim is written,
    the branch's push fails: the step the train starts sees the OLD branch, says "no run yet" and ends – nothing wakes
    the next one (without the old branch it says "its branch is gone" at once and the tasks wait again)."""
    env = ready(repo, "0601")
    git(repo, "push", "-q", "origin", "origin/main:refs/heads/train/0.2.545")            # the red train's branch
    env.again_n, real = 0, env.push_branch
    monkeypatch.setattr(env, "push_branch", lambda sha, b: (False, "HTTP 500"))
    out = []
    mt.step(env, log=out.append)
    assert env.started == [1], out
    monkeypatch.setattr(env, "push_branch", real)
    env.again_n = 1
    mt.step(env, log=out.append)
    st = train(env)
    there = st["train"] and git(repo, "ls-remote", "origin", "refs/heads/train/0.2.545").split()[0] == st["train"]["sha"]
    assert there or not st["train"] or env.started == [1, 2], out[-1]


def test_fault_a_refused_train_branch_goes_round_for_ever(repo, monkeypatch):
    """GitHub refuses the train's branch every time (a rule, a permission): claim – "its branch is gone" – claim … Every
    write of tasks/TRAIN.md is a push that wakes the workflow with again=0, so ``WAKES`` never counts. (Older than
    0835j; no test jobs, but a commit on main every minute and the log's 30 lines filled.)"""
    env = ready(repo, "0601")
    env.again_n = 0
    monkeypatch.setattr(env, "push_branch", lambda sha, b: (False, "refused"))
    woken = 0
    for _ in range(2 * mt.WAKES + 4):
        before = main_head(env)
        mt.step(env, log=silent)
        woken += main_head(env) != before
        if main_head(env) == before:
            break
    assert woken <= 2 * mt.WAKES, f"{woken} steps in a row, each woken by the write of the one before"


# ------------------------------------------------------------------------------------------------- what held

def test_held_every_evening_ends(monkeypatch):
    """250 evenings by chance – tasks that break or hang tests, tests broken on main, flaky ones, slow machines, stops
    let go by a push or a person: every task ends landed or sent back, in at most 5 trains a task; none that breaks a
    test lands."""
    for seed in range(250):
        r, tasks = random.Random(seed), {}
        for t in TEN[:r.randint(1, 10)]:
            tasks[t] = d = {}
            if r.random() < .25:
                d["breaks"] = [f"tests/test_{r.choice('abc')}.py::t{r.randint(0, 2)}" for _ in range(r.choice([1, 2, 7]))]
            if r.random() < .1:
                d["hangs"] = [r.choice(["tests/test_a.py", "tests/test_h.py"])]
            if r.random() < .5:
                d["picks"] = [r.choice(["*", "tests/test_a.py", "tests/test_b.py"])]

        def go_on(sim):
            sim.by_hand = r.random() < .5
            sim.code += not sim.by_hand
            sim.broken = set() if r.random() < .5 else sim.broken
            return True
        sim = Sim(tasks, k=r.choice([1, 2, 6]), seed=seed, stop_p=r.choice([0, .1, .3]),
                  broken=["tests/test_a.py::t0"] if r.random() < .15 else [],
                  flaky={f"tests/test_{x}.py::f": r.choice([.1, .5]) for x in "abc" if r.random() < .3})
        assert sim.play(monkeypatch, on_stop=go_on) == "done", seed
        ends = collections.Counter(sim.landed + sim.sent)
        assert set(ends) == set(tasks) and max(ends.values()) == 1 and len(sim.trains) <= 5 * len(tasks), (seed, ends)
        assert not [t for t in sim.landed if tasks[t].get("breaks") or tasks[t].get("hangs")], seed


def test_held_a_log_of_5_mb_is_read_at_once():
    dump = ("....[gw1]Timeout (0:06:22.393312)!\nThread 0x01 (most recent call first):\n"
            '  File "/w/tests/test_a.py", line 3 in x\n')
    noise = "Fra:12 Mem:123.4M (Peak 200M) | Time:00:01.23 | Sample 12/64\n"
    n = 5_000_000
    t0 = time.process_time()
    for log in (noise * (n // len(noise)), dump + noise * (n // len(noise)), dump * 20000, dump + "x" * n,
                dump + '  File "/w/fresing_render/x.py", line 341 in run\n' * 100000, dump + ("=" * 79 + "\n") * 50000):
        mt.without_dump(log), mt.stood_in(log)
    assert time.process_time() - t0 < 25


def test_held_dumps_of_several_workers_around_a_real_failure():
    log = ("\n....Timeout (0:12:30.1)!\nThread 0x1 (most recent call first):\n"
           '  File "/w/tests/test_a.py", line 1 in t\nTimeout (0:12:30.1)!\nThread 0x2 (most recent call first):\n'
           '  File "/w/fresing_render/blender/lesson.py", line 2 in run\n  File "/w/tests/test_b.py", line 1 in t\n'
           "..F                                         [ 97%]\n"
           "=================================== FAILURES ===================================\n"
           '  File "/w/fresing_render/core/sea.py", line 9, in f\n'
           "=========================== short test summary info ============================\n"
           "FAILED tests/test_c.py::TestX::test_y[a, b (c)] - AssertionError\n1 failed, 9 passed in 700.00s (0:11:40)\n")
    failing = mt.failing_names(mt.without_dump(log))
    assert failing == {"tests/test_c.py", "fresing_render/core/sea.py"}
    assert mt.stood_in(log) == ["tests/test_a.py", "tests/test_b.py"]
    line = "- 22 Dec 22:03 " + mt.red_words({"version": "0.2.1", "tasks": ["0001", "0585d3"]}, 7, mt.shown(failing, log))
    assert mt.red_history([line + " – fix"])[0][0]["tests"] == {"tests/test_c.py::TestX::test_y"}


def test_held_every_real_app_title_is_known_by_its_key():
    import ci_real_app
    assert not [k for k, v in ci_real_app.TESTS.items() if v[0] and mt._realapp_key(v[0]) != k]


def test_held_three_other_pushes_during_the_claim_are_all_kept(repo, monkeypatch):
    """A lead's TASKS.md, a new task's queue line, and the newer commit of a task this very train sends back."""
    env = ready(repo, "0601", "0602")
    task_branch(repo, "0602", {"fresing_render/elsewhere.py": "E = 1\n"})        # pushed over: 0602 goes back
    fix = git(repo, "rev-parse", "origin/task/0602-x")

    def push(n):
        if n == 1:
            lead_pushes(repo, {"TASKS.md": "the lead's words\n"})
        elif n == 2:
            env.give_run(git(repo, "rev-parse", "origin/task/0603-x"), "task/0603-x")
            session_queues(repo, "0603", env.runs)
        else:
            env.give_run(fix, "task/0602-x")
            session_queues(repo, "0602", env.runs)
    before_each_claim(env, monkeypatch, push, 3)
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = train(env)
    assert st["train"]["tasks"] == ["0601"] and "task 0602 sent back" in "".join(st["log"])
    assert {e["task"]: e["sha"] for e in st["waiting"]}["0602"] == fix and len(st["waiting"]) == 2
    assert main_file(env, "TASKS.md") == "the lead's words"


def test_held_code_just_before_the_fast_forward_is_tested_first(repo, monkeypatch):
    env = ready(repo, "0601")
    mt.step(env, log=silent)
    t, real, asked = train(env)["train"], env.push_main_ff, []
    env.give_run(t["sha"], t["branch"])

    def ff(sha):
        asked.append(sha)
        if len(asked) == 1:
            lead_pushes(repo, {"fresing_render/late.py": "L = 1\n"})
        return real(sha)
    monkeypatch.setattr(env, "push_main_ff", ff)
    out = []
    assert mt.step(env, log=out.append) == 0 and "waiting for its run" in out[-1] and len(asked) == 1
    new = train(env)["train"]["sha"]
    assert new != t["sha"] and not env.is_ancestor(new, env.fetch_main())


def test_held_a_claim_lost_between_two_tries_to_land_is_not_landed(repo, monkeypatch):
    env = ready(repo, "0601")
    mt.step(env, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"])

    def ff(sha):
        lead_pushes(repo, {cs.MERGING: cs.write_claim("# Version claim\n", "0.2.545 · task 0699 · task/0699-x · claimed "
                                                      "22 Dec 10:00")})
        return False, "refused"
    monkeypatch.setattr(env, "push_main_ff", ff)
    out = []
    assert mt.step(env, log=out.append) == 0 and "not landed" in out[-1], out
    assert cs.read_claim(main_file(env, cs.MERGING))["task"] == "0699"
    assert [e["task"] for e in train(env)["waiting"]] == ["0601"] and not env.is_ancestor(t["sha"], env.fetch_main())


def test_held_a_crash_between_the_claim_and_the_train_branch(repo, monkeypatch):
    env = ready(repo, "0601")
    env.again_n, real = 0, env.push_branch
    monkeypatch.setattr(env, "push_branch", lambda *a: 1 / 0)
    assert mt.step(env, log=silent) == 1 and env.started == [1] and train(env)["train"]
    monkeypatch.setattr(env, "push_branch", real)
    env.again_n = 1
    for _ in range(2):                                            # put back, then on its way again
        assert mt.step(env, log=silent) == 0
    t = train(env)["train"]
    assert t["tasks"] == ["0601"] and git(repo, "ls-remote", "origin", "refs/heads/" + t["branch"]).split()[0] == t["sha"]


def test_held_a_landing_whose_answer_was_lost_lands_once(repo, monkeypatch):
    env = ready(repo, "0601")
    mt.step(env, log=silent)
    t, real, asked = train(env)["train"], env.push_main_ff, []
    env.give_run(t["sha"], t["branch"])
    monkeypatch.setattr(env, "push_main_ff",
                        lambda sha: asked.append(sha) or ((real(sha)[0] and False, "reset") if len(asked) == 1 else real(sha)))
    out = []
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1]
    st = train(env)
    assert st["train"] is None and sum("landed on main" in x for x in st["log"]) == 1
    assert cs.read_claim(main_file(env, cs.MERGING)) is None


def test_held_a_step_by_hand_leaves_a_riding_train_alone(repo, monkeypatch):
    env = ready(repo, "0601", "0602")
    picks(monkeypatch)
    mt.step(env, k=1, log=silent)
    t = train(env)["train"]
    env.give_run(t["sha"], t["branch"], conclusion=None, status="in_progress")
    text, out = main_file(env, mt.TRAIN), []
    assert mt.step(env, log=out.append, by_hand=True) == 0 and "is going" in out[-1]
    assert main_file(env, mt.TRAIN) == text
    red(env, stop())                                              # and a stopped piece is run again all the same
    assert mt.step(env, log=out.append, by_hand=True) == 0 and len(env.reruns) == 1
