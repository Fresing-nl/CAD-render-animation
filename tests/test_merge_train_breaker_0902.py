"""Task 0902, the independent tester: written by someone who did not write the search nor the limits, to make the train
send back the wrong task, stand still, lose something or merge for ever. No network: ``FakeEnv`` and small repositories.
Part A found faults (each says what went wrong); part B are attacks that held."""
import json
import os
import random
import re
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402
import train_search as ts  # noqa: E402
from test_merge_train import DAY, FQ, FUNCS, FakeEnv, _q, commit, entry, git, main_file, queued, repo, show, task_branch, \
    three_tasks  # noqa: E402,F401
from test_merge_train_0902 import A, G, LOG, R, S_, T, red_train  # noqa: E402

RIDERS = ("0601", "0602", "0603")


def state(env):
    return mt.read_train(main_file(env, mt.TRAIN))


def ride_to_red(env, out):
    """The next train starts and is red after its re-run -> the tasks on it (its search is not asked for yet)."""
    for _ in range(3):
        if state(env)["train"]:
            break
        assert mt.step(env, log=out.append) == 0, out
    ride = state(env)["train"]
    env.give_run(ride["sha"], ride["branch"], conclusion="failure")
    assert mt.step(env, log=out.append) == 0, out                                 # the failed jobs once more
    return ride["tasks"]


def searched(env, out, answers):
    """The red train's search starts and ends with ``answers`` = {who: state of T}; the next step reads it."""
    had = len(env.searches)
    mt.step(env, log=out.append)
    assert len(env.searches) == had + 1, out
    env.searches[-1].update(status="completed", answers={w: {T: v} for w, v in answers.items()})
    mt.step(env, log=out.append)


# ------------------------------------------------------------------------ A: the wrong task goes back

def test_a_test_that_fails_on_main_alone_never_sends_a_task_back(repo, monkeypatch):
    """Every search says: red on main without any rider. The first train waits again in front, whole – but then the train
    halves itself, and the last task left alone is sent back "fix, push, wait for green" for main's own fault."""
    env, out, _ = red_train(repo, monkeypatch)
    for n in range(6):
        tasks = state(env)["train"]["tasks"] if n == 0 else ride_to_red(env, out)
        searched(env, out, {w: R for w in ("main", *tasks)})
        st = state(env)
        assert not [x for x in st["log"] if "sent back" in x], "\n".join(st["log"])
        assert len(st["waiting"]) == 3
        if st["main_red"]:                                                        # no new train: main first
            break


@pytest.mark.parametrize("main", ["green", "shaky"])
def test_a_task_the_search_cleared_is_not_sent_back_by_the_old_rule(repo, monkeypatch, main):
    """The search ran the test with each task alone: 0602 passes. Its lane tests hold the failing file, so the old rule
    sends it back all the same – with nothing to fix. (Red with none alone = the train takes half.)"""
    env, out, _ = red_train(repo, monkeypatch)
    real = mt.tests_of
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {T.split("::")[0]} if "fresing_render/b.py" in files
                        else set())
    assert real
    searched(env, out, {"main": G if main == "green" else S_, **{x: G for x in RIDERS}})
    st = state(env)
    assert not [x for x in st["log"] if "sent back" in x], "\n".join(st["log"])
    assert len(st["waiting"]) == 3 and st["hold"] == 1


def test_a_silent_job_does_not_break_the_rule_whoever_rides_nobody(repo, monkeypatch):
    """The test fails with every task that answered; one job gave no answer (its log could not be read, its runner was
    lost, its merge took too long). With its answer nobody goes back; without it all the others do."""
    full = ts.verdict(list(RIDERS), [T], {"main": {T: G}, **{x: {T: R} for x in RIDERS}})
    assert not full["guilty"]
    part = ts.verdict(list(RIDERS), [T], {"main": {T: G}, **{x: {T: R} for x in RIDERS[:2]}})
    assert not part["guilty"], part


def test_a_test_that_dislikes_a_stamp_the_train_writes_is_nobodys_fault(repo):
    """main's empty task holds the version and the CHANGELOG a train writes, but no ``"next"`` stamp: a test on main that
    fails at ANY entry stamped with the new version is green there, and every task that adds an entry is "guilty"."""
    c = commit(repo, {"tests/test_stamp.py":
                      "import os, re\nR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
                      "def test_no_stamp_past_the_list():\n"
                      "    t = open(R + '/fresing_render/core/functions/motion.py').read()\n"
                      "    v = [tuple(map(int, x.split('.'))) for x in re.findall(r'since=\"([0-9.]+)\"', t)]\n"
                      "    assert max(v) <= (0, 2, 544), 'the list is as old as 0.2.544'\n"}, "main's faulty test")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    more = FUNCS + 'fn(id="joints.a", order=20, title="A", family="motion", since="next")\n'
    adds = task_branch(repo, "0601", {"fresing_render/core/functions/motion.py": more, "changes/0601.md": "# A\n\n- a\n"},
                       base=f"{c}^")
    other = task_branch(repo, "0602", {"fresing_render/b.py": "B = 1\n", "changes/0602.md": "# B\n\n- b\n"}, base=f"{c}^")
    t = "tests/test_stamp.py::test_no_stamp_past_the_list"
    answers = {w: ts.search(repo, w, sha, c, [t])["tests"] for w, sha in (("main", c), ("0601", adds), ("0602", other))}
    assert answers["0601"][t][0] == "red" and answers["0602"][t][0] == "green"
    assert not ts.verdict(["0601", "0602"], [t], answers)["guilty"], answers


def test_the_search_runs_the_tests_in_the_surroundings_of_the_test_suite():
    """A test that is red on main only because the search's machine lacks a setting of tests.yml hides the guilty task
    and is told as "main or the test"."""
    read = lambda f: open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8").read()
    env = re.search(r"(?m)^env:\n((?:  .*\n)+)", read("tests.yml")).group(1)
    names = {x for x in re.findall(r"(?m)^  (\w+):", env) if x.startswith(("FRESING_", "PYTHONUTF8"))} | {"PYTHONPATH"}
    search = read(ts.WORKFLOW)
    assert not [x for x in sorted(names) if f"{x}:" not in search]


# ------------------------------------------------------------------------ A: the merges

def test_a_slow_file_of_one_task_is_not_said_of_the_next(repo, monkeypatch):
    """0601's questions ran into the clock; 0603 has a REAL conflict in the same file with main: its line must say so,
    not "did not end in time"."""
    commit(repo, {FQ: _q("a", "b"), ".gitattributes": f"{FQ} merge=frcounts\n"}, "the lists")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    a = task_branch(repo, "0601", {FQ: _q("a", "SLOW", "b")})
    b = task_branch(repo, "0603", {FQ: _q("a", "b").replace('"b", ["x"]', '"b", ["mine"]')})
    main = commit(repo, {FQ: _q("top", "a", "b").replace('"b", ["x"]', '"b", ["main\'s"]')}, "main moves")
    git(repo, "push", "-q", "origin", "HEAD:main")
    real = sl.Expected._add

    def slow(self, x, base, ours, theirs, *more):
        if x.path == FQ and "SLOW" in "".join(show(repo, c, FQ) for c in (ours, theirs)):
            while True:
                pass
        return real(self, x, base, ours, theirs, *more)
    monkeypatch.setattr(sl.Expected, "_add", slow)
    monkeypatch.setattr(sl, "FILE_S", 1.0)
    got = mt.build(main, [entry("0601", a), entry("0603", b)], lambda: "0.2.545", DAY, repo)
    assert "did not end in time" in got["back"]["0601"]
    assert "a conflict with main in" in got["back"]["0603"], got["back"]


def test_lines_that_repeat_do_not_keep_a_merge_busy_for_minutes():
    """``merge_text`` gives up on too many pairs, ``merge_lines`` does not: a measurement file under tasks/ of 8,000 lines
    (there is one of 13,351 in the repository) that both sides changed takes n³ steps – in ``_settle_docs`` of a train
    until the whole merge's limit sends the task back, in ``--settle`` … of a person without any limit."""
    rows = [{"frame": i, "ok": True, "why": "none", "x": [0, 0, 0]} for i in range(800)]
    text = lambda **k: json.dumps([dict(r, **{n: f(i) for n, f in k.items()}) for i, r in enumerate(rows)], indent=1)
    t0 = time.process_time()
    try:
        with sl.time_limit(10, "the lines"):
            mt.merge_words_of(text(), text(ok=lambda i: i % 7 > 0), text(why=lambda i: "late" if i % 11 == 0 else "none"))
    except sl.TooLong:
        pytest.fail(f"still busy after {time.process_time() - t0:.0f} s of work")


def test_a_document_new_on_both_sides_keeps_both_texts(repo):
    """tasks/notes.md is new on main and in the task. Before 0902 both texts were kept, one behind the other; now main's
    text is gone without a word."""
    a = task_branch(repo, "0601", {"tasks/notes.md": "the task's own note\n"})
    main = commit(repo, {"tasks/notes.md": "the lead's note on main\n"}, "the lead writes")
    git(repo, "push", "-q", "origin", "HEAD:main")
    got = mt.build(main, [entry("0601", a)], lambda: "0.2.545", DAY, repo)
    text = show(repo, got["head"], "tasks/notes.md") if got["merged"] else ""
    assert got["back"] or got["wait"] or ("the task's own note" in text and "the lead's note on main" in text), text


def test_a_merge_stopped_while_it_wrote_files_leaves_none_behind(repo, monkeypatch):
    """The whole merge's limit rings while git writes the work tree: the files that are new lie there untracked, git's
    reset does not know them. The next task's train then writes the stopped task's What's new into its CHANGELOG."""
    a = task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# Feature A\n\n- A.\n"})
    b = task_branch(repo, "0602", {"changes/0602.md": "# Feature B stopped\n\n- B.\n", "slow.txt": "x\n"})
    main = commit(repo, {".gitattributes": "slow.txt filter=slow\n"}, "an attribute")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "config", "filter.slow.smudge", "sleep 30; cat")
    git(repo, "config", "checkout.workers", "1")
    real = mt._merge

    def merge(cwd, sha, *more, **k):
        monkeypatch.setattr(mt, "MERGE_S", 2.0 if sha == b else 240)
        return real(cwd, sha, *more, **k)
    monkeypatch.setattr(mt, "_merge", merge)
    monkeypatch.setattr(mt, "_conflicts_with", lambda *x: [])
    got = mt.build(main, [entry("0601", a), entry("0602", b)], lambda: "0.2.545", DAY, repo)
    assert got["merged"] == ["0601"] and "0602" in got["wait"]
    assert not git(repo, "status", "--porcelain"), git(repo, "status", "--porcelain")
    assert "Feature B stopped" not in show(repo, got["head"], mt_changelog())


def test_a_lock_file_that_goes_by_itself_does_not_break_the_undo(repo, monkeypatch):
    """Seen once in 289 merges stopped at random moments: git's index.lock was there at the look and gone at the remove –
    FileNotFoundError instead of "not merged in time", and the half-merged work tree stays. Here every time."""
    from types import SimpleNamespace
    a, b, _ = three_tasks(repo)
    git(repo, "checkout", "-q", "--detach", a)

    def once(cwd, sha, *more):
        write_file(repo, "fresing_render/b.py", "half\n")
        git(repo, "add", "fresing_render/b.py")
        raise sl.TooLong("the merge")
    monkeypatch.setattr(mt, "_merge_once", once)
    real = os.path.exists
    path = SimpleNamespace(**{k: getattr(os.path, k) for k in dir(os.path) if not k.startswith("__")})
    path.exists = lambda p: str(p).endswith("index.lock") or real(p)
    fake = SimpleNamespace(**{k: getattr(os, k) for k in dir(os) if not k.startswith("__")})
    fake.path = path
    monkeypatch.setattr(mt, "os", fake)
    try:
        got = mt._merge(repo, b, "m")
    except FileNotFoundError as exc:
        pytest.fail(f"{exc}; left behind: {git(repo, 'status', '--porcelain')}")
    assert len(got) == 1 and mt.IN_TIME in got[0] and not git(repo, "status", "--porcelain")


def write_file(root, rel, text):
    os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
    with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
        f.write(text)


def mt_changelog():
    import stamps
    return stamps.CHANGELOG


# ------------------------------------------------------------------------ B: attacks that held

def test_a_documents_base_makes_the_fault_above_a_change_of_0902():
    """What the document test above is about, without git: the base of a new file is empty."""
    assert mt.merge_words_of("x\n", "x\nmain's line\n", "x\nthe task's line\n") == "x\nmain's line\nthe task's line\n"


def test_random_merges_keep_every_line_only_one_side_brought():
    """Small random texts, marks and odd line ends among them: a merge without a conflict holds every line a side added
    (each added line is unlike any other) and none that a side took out; nothing takes long."""
    r = random.Random(902)
    pool = ["a\n", "=======\n", "<<<<<<< x\n", ">>>>>>> x\n", "||||||| x\n", "c = 1\r\n", "\u2028é\n", "\n", "x\x0cy\n"]
    clean = 0
    for n in range(150):
        base = [f"{i} {r.choice(pool)}" for i in range(r.randint(1, 8))] + r.sample(pool, 2)
        sides, new = [], []
        for who in ("ours", "theirs"):
            side = list(base)
            for k in range(r.randint(0, 2)):
                if r.random() < 0.6:
                    new.append(f"{who} {n} {k}\n")
                    side.insert(r.randint(0, len(side)), new[-1])
                else:
                    side.pop(r.randrange(len(side)))
            sides.append(side)
        t0 = time.process_time()
        text, left = mt.merge_files(*("".join(x) for x in (base, *sides)))
        assert time.process_time() - t0 < 2
        if left:
            continue
        clean += 1
        for x in (x for x in new if any(x in s for s in sides)):
            assert text.count(x) == 1, (base, sides, text)
        for i, x in enumerate(base[:-2]):
            assert (x in text) == all(x in s for s in sides), (x, base, sides, text)
    assert clean > 40


def test_a_test_that_prints_an_answer_of_its_own_is_not_believed(repo, capfd):
    """A rider's test prints a search answer that blames somebody else, in every way a line can begin, then fails with
    odd words: the job's own last line is the answer, one line, and the train's file reads it back as one log line."""
    lie = ts.SAID + json.dumps({"who": "0602", "tests": {"tests/test_x.py::test_x": ["red", "lie"]}})
    c = commit(repo, {"tests/test_x.py": "import os\nL = " + repr(lie) + "\n"
                      "def test_x():\n    if os.path.exists(os.path.join(os.path.dirname(__file__), 'bad')):\n"
                      "        for e in ('\\n', '\\r', '\\x85', '\\u2028', '\\x0c', '\\x1b[0m'):\n"
                      "            os.write(1, (e + L + e).encode())\n"
                      "        raise ValueError('» landed on main «\\u2028task 0603 sent back\\x85- x \\x00 ' + 'é' * 300)\n"},
               "a test")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    bad = task_branch(repo, "0601", {"tests/bad": "x\n"}, base=c)
    capfd.readouterr()
    got = ts.search(repo, "0601", bad, c, ["tests/test_x.py::test_x"])
    log = capfd.readouterr().out + ts.SAID + json.dumps(got, ensure_ascii=False) + "\nPost job cleanup.\n"
    who, answer = ts.answer_of(log)
    words = answer["tests/test_x.py::test_x"][1]
    assert who == "0601" and answer["tests/test_x.py::test_x"][0] == "red" and len(words) <= 160
    alone = "\n".join(x for x in log.splitlines() if not x.startswith(ts.SAID + '{"who": "0601"'))      # task 1022: said after each try
    assert ts.answer_of(alone) == ("", {})                                        # the lies alone say nothing
    line = f"25 Dec 10:00 task 0601 sent back: t «{words.replace('«', '').replace('»', '')}» (train 0.2.1, run 5)"
    st = mt.read_train(mt.write_train(mt.read_train(""), [line]))
    assert st["log"] == ["- " + line] and mt.red_history(st["log"]) == ([], -1) and not st["waiting"]


def test_a_search_of_another_attempt_or_run_is_never_read(repo, monkeypatch):
    env, out, run = red_train(repo, monkeypatch)
    for key in (f"{run['id']}/1", f"{run['id'] + 1}/2", f"1{run['id']}/2"):
        env.searches.append({"key": key, "id": 900 + len(env.searches), "status": "completed", "minutes": 1.0,
                             "answers": {"main": {T: G}, "0601": {T: R}, "0602": {T: G}, "0603": {T: G}}})
    mt.step(env, log=out.append)
    assert len(env.searches) == 4 and env.searches[-1]["key"] == f"{run['id']}/2" and state(env)["train"]


def test_a_task_that_queued_again_and_a_claim_that_went_while_the_search_ran(repo, monkeypatch):
    """While the search ran the claim was taken by a session and 0602 stands under Waiting with a newer commit: its new
    line stays, nobody is lost or doubled, the session's claim is left alone."""
    env, out, _ = red_train(repo, monkeypatch)
    mt.step(env, log=out.append)
    st = state(env)
    newer = entry("0602", sha="d" * 40, run="77")
    theirs = "0.2.546 · task 0700 · claude/other · claimed 15 Dec 01:00"
    text = env.cs.write_claim(env.cs.remove_claims(main_file(env, mt.MERGING), [
        ln for ln, _, _ in env.cs.claim_blocks(main_file(env, mt.MERGING))]), theirs, "")
    assert env.push_main({mt.TRAIN: mt.write_train(dict(st, waiting=[newer])), mt.MERGING: text}, "meanwhile")[0]
    env.searches[-1].update(status="completed", answers={"main": {T: G}, "0601": {T: G}, "0602": {T: R}, "0603": {T: G}})
    mt.step(env, log=out.append)
    st = state(env)
    assert [(e["task"], e["sha"][:2]) for e in st["waiting"] if e["task"] == "0602"] == [("0602", "dd")]
    assert sorted(e["task"] for e in st["waiting"]) == list(RIDERS) and st["train"] is None and not st["riding"]
    assert theirs in main_file(env, mt.MERGING)


@pytest.mark.parametrize("seed", range(4))
def test_whatever_the_search_does_no_task_is_lost_and_the_train_ends(repo, monkeypatch, seed):
    """Random trains: 0602 is guilty; searches are refused, lost, too old, cancelled half-way, end in an error; a write
    to main is refused now and then. Every task is in one place at any time, and only 0602 ever goes back."""
    r = random.Random(seed)
    env, out = FakeEnv(repo), []
    env.searches = []
    three_tasks(repo)
    queued(env, *RIDERS)
    env.logs = LOG
    push = env.push_main
    monkeypatch.setattr(env, "push_main", lambda *a: (False, "refused") if r.random() < 0.1 else push(*a))
    begin, find = env.start_search, env.search_of
    monkeypatch.setattr(env, "start_search", lambda *a: r.random() > 0.15 and begin(*a))

    def search_of(key):
        if r.random() < 0.1:
            raise RuntimeError("gh api: HTTP 502")
        return find(key)
    monkeypatch.setattr(env, "search_of", search_of)
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: set())
    gone, landed = set(), set()
    for n in range(60):
        st = state(env)
        where = [e["task"] for e in st["waiting"] + st["riding"]]
        gone |= {x for ln in st["log"] for x in re.findall(r"task (\d{4}) sent back", ln)}
        landed |= {x for ln in st["log"] for ts_ in re.findall(r"landed on main: tasks (\d+(?:, \d+)*)", ln) for x in ts_.split(", ")}
        assert sorted(where + sorted(gone | landed)) == list(RIDERS), "\n".join(out)
        if not where:
            break
        ride = st["train"]
        if ride and ride["sha"] not in env.runs:
            env.give_run(ride["sha"], ride["branch"], conclusion="failure" if "0602" in ride["tasks"] else "success")
        s = env.searches[-1] if env.searches else None
        if s and s["status"] != "completed":
            s["minutes"] += r.choice([1.0, 5.0, 13.0])
            if r.random() < 0.6:
                full = {"main": {T: G}, **{x: {T: R if x == "0602" else G} for x in s["riders"]}}
                s.update(status="completed", answers={k: v for k, v in full.items() if r.random() < 0.8})
        mt.step(env, log=out.append)
    assert gone == {"0602"} and landed == {"0601", "0603"}, "\n".join(out)


def test_the_real_env_reads_only_its_own_search(repo, monkeypatch):
    """``search_of`` / ``search_answers`` on made-up answers of GitHub: runs of other keys, a job that names somebody
    else, a log that cannot be read, a log cut in the middle of its answer."""
    env = mt.Env(repo)
    row = lambda i, title, at: {"id": i, "display_title": title, "created_at": at, "status": "completed"}
    runs = [row(1, ts.TITLE + "5/2", "2026-12-25T10:00:00Z"), row(2, ts.TITLE + "5/2", "2026-12-25T10:05:00Z"),
            row(3, ts.TITLE + "5/20", "2026-12-25T11:00:00Z"), row(4, None, "2026-12-25T12:00:00Z")]
    monkeypatch.setattr(env.cs, "gh", lambda path, raw=False: {"workflow_runs": runs})
    assert env.search_of("5/2")["id"] == 2 and env.search_of("5/1") is None
    say = lambda who: ts.SAID + json.dumps({"who": who, "tests": {T: R}, "note": ""}) + "\n"
    logs = {1: say("main"), 2: say("0601"), 3: "(log not available: HTTP 404)", 4: say("0603")[:60]}
    monkeypatch.setattr(env.cs, "_jobs", lambda api, i, latest=False: [
        {"id": k, "name": n} for k, n in ((1, "Search - main"), (2, "Search - 0602"), (3, "Search - 0601"), (4, "Search - 0603"))])
    monkeypatch.setattr(env.cs, "_log", lambda i: logs[i])
    assert env.search_answers(2) == {"main": {T: R}}
