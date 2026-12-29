"""Task 0584d: the merge train – tools/merge_train.py's waiting list, the batch, a red train and the step, on small git
repositories with a fake GitHub (no network). Started from the 19 tests of study 0584's branch: the driver's cases live
in tests/test_merge_driver.py (task 0584a), the claim loop's in tests/test_claim_queue.py (0584b); the queue, batch and
after_red tests are here, grown for the train."""

import datetime as dt
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_status as cs  # noqa: E402
import merge_train as mt  # noqa: E402
import stamps as S  # noqa: E402

DAY = dt.date(2026, 12, 15)
SHA = "a" * 40
FUNCS = '''from . import fn
fn(id="joints.rotate", order=10, title="Turn", family="motion", since="0.2.0")
'''
TOUR = '''HUB_SET = "crane"
def tour_set(*a, **k):
    return lambda f: f
def stop(*a, **k):
    pass
'''
CRANE = '''from ..tour import HUB_SET, tour_set, stop

@tour_set(HUB_SET, "Crane", "crane.step", added="0.2.47", order=10)
def build_crane(b):
    b.add(1)
'''
COUNTS = "GROUPS = 8\n"
TASKS = "| # | Title | Status |\n| --- | --- | --- |\n| 0601 | A | open |\n| 0602 | B | open |\n| 0603 | C | open |\n"


def git(cwd, *a, check=True):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr)
    return r.stdout.strip()


def write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if text is None:
        os.remove(p)
        return
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def show(root, ref, rel):
    return git(root, "show", f"{ref}:{rel}", check=False)


def commit(root, files, msg):
    for k, v in files.items():
        write(root, k, v)
    git(root, "add", "-A")
    git(root, "commit", "-qm", msg)
    return git(root, "rev-parse", "HEAD")


def entry(task, sha=SHA, run="1", branch=None, no_version=False):
    return dict(task=task, branch=branch or f"task/{task}-x", sha=sha, run=run, no_version=no_version,
                when="15 Dec 01:00")


# ----------------------------------------------------------------------------------------- the waiting list

def test_train_file_round_trip_keeps_order_riders_hold_and_log():
    st = mt.read_train("")
    st = mt.train_enqueue(st, entry("0601"))
    st = mt.train_enqueue(st, entry("0602", no_version=True))
    st = mt.train_enqueue(st, entry("0601", sha="b" * 40, run="2"))          # again: keeps its place
    text = mt.write_train(st)
    back = mt.read_train(text)
    assert [e["task"] for e in back["waiting"]] == ["0601", "0602"]
    assert back["waiting"][0]["sha"] == "b" * 40 and back["waiting"][0]["run"] == "2"
    assert back["waiting"][1]["no_version"] is True
    ride = {"version": "0.2.545", "branch": "train/0.2.545", "sha": "c" * 40, "tasks": ["0603", "0585d3"],
            "when": "15 Dec 01:10", "reruns": 1}
    st = dict(back, train=ride, riding=[entry("0603"), entry("0585d3")], hold=2)
    back = mt.read_train(mt.write_train(st, ["15 Dec 01:20 task 0604 sent back: why"]))
    assert back["train"] == ride
    assert [e["task"] for e in back["riding"]] == ["0603", "0585d3"]
    assert [e["task"] for e in back["waiting"]] == ["0601", "0602"]
    assert back["hold"] == 2 and back["log"] == ["- 15 Dec 01:20 task 0604 sent back: why"]


def test_old_claim_path_lines_are_not_train_lines():
    """The two files never mix: a tasks/QUEUE.md line (0584b) is no train line, and the other way round."""
    q = "task 0706 · claude/x · queued 14 Dec 20:00 · seen 15 Dec 00:16\n"
    assert mt.read_train(q)["waiting"] == []
    assert cs.read_queue(mt.format_wait(entry("0601")) + "\n") == []


# ----------------------------------------------------------------------------------------- a small repository

@pytest.fixture
def repo(tmp_path):
    """A bare 'GitHub' and a clone of it (the train's checkout), with what the train reads: version files, a count file
    the driver merges, the function list, the tour, the CHANGELOG, the claim and queue files, TASKS.md."""
    origin = str(tmp_path / "origin.git")
    git(str(tmp_path), "init", "-q", "--bare", "-b", "main", origin)
    r = str(tmp_path / "r")
    git(str(tmp_path), "clone", "-q", origin, r)
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    git(r, "checkout", "-q", "-b", "main")
    write(r, S.INIT, '"""x"""\n__version__ = "0.2.544"\n')
    write(r, S.MANIFEST, 'id = "fresing_render"\nversion = "0.2.544"\n')
    write(r, ".gitattributes", "tools/ci_real_app.py merge=frcounts\n")
    write(r, "tools/ci_real_app.py", COUNTS)
    write(r, "fresing_render/core/functions/motion.py", FUNCS)
    write(r, S.TOUR_PY, TOUR)
    write(r, "fresing_render/blender/tour_sets/crane.py", CRANE)
    write(r, S.CHANGELOG, "# Changelog\n\n## 0.2.544 – 14 Dec 2026 – Old (task 0001)\n\n- old\n")
    write(r, "TASKS.md", TASKS)
    write(r, cs.MERGING, "# Version claim\n\nEmpty = free.\n")
    write(r, cs.QUEUE, cs.QUEUE_HEAD)
    S.write_record(r)
    git(r, "add", "-A")
    git(r, "commit", "-qm", "main 0.2.544")
    git(r, "push", "-q", "origin", "main")
    git(r, "fetch", "-q", "origin")
    return r


def task_branch(r, task, files, base="origin/main"):
    git(r, "checkout", "-q", "-B", f"task/{task}-x", base)
    sha = commit(r, files, f"task {task}")
    git(r, "push", "-q", "-f", "origin", f"task/{task}-x")
    git(r, "checkout", "-q", "--detach", "origin/main")
    return sha


def three_tasks(r):
    a = task_branch(r, "0601", {"tools/ci_real_app.py": "GROUPS = 9\n",
                                "fresing_render/core/functions/motion.py": FUNCS +
                                'fn(id="joints.a", order=20, title="A", family="motion", since="next")\n',
                                "changes/0601.md": "# Feature A\n\n- A does a thing.\n",
                                "TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | done |")})
    b = task_branch(r, "0602", {"tools/ci_real_app.py": "GROUPS = 9\n", "fresing_render/b.py": "B = 1\n",
                                "changes/0602.md": "# Feature B\n\n- B does a thing.\n",
                                "TASKS.md": TASKS.replace("| 0602 | B | open |", "| 0602 | B | done |")})
    c = task_branch(r, "0603", {"fresing_render/c.py": "C = 1\n"})
    return a, b, c


def test_a_batch_merges_counts_tasks_rows_and_writes_one_version(repo):
    a, b, c = three_tasks(repo)
    d = task_branch(repo, "0604", {"fresing_render/b.py": "B = 2\n"})          # meets 0602 in its own file
    main = git(repo, "rev-parse", "origin/main")
    git(repo, "checkout", "-q", "--detach", main)
    got = mt.build(main, [entry("0601", a), entry("0602", b), entry("0604", d), entry("0603", c)],
                   lambda: "0.2.545", DAY, repo)
    assert got["merged"] == ["0601", "0602", "0603"] and got["version"] == "0.2.545"
    # 0604 meets 0602 (not on main yet), not main: it waits for the next train, it is not sent back (task 0584e)
    assert "0604" in got["wait"] and "fresing_render/b.py" in got["wait"]["0604"] and "0604" not in got["back"]
    h = got["head"]
    assert show(repo, h, "tools/ci_real_app.py") == "GROUPS = 10"               # two raises add up (driver)
    assert '__version__ = "0.2.545"' in show(repo, h, S.INIT)
    assert 'version = "0.2.545"' in show(repo, h, S.MANIFEST)
    assert 'since="0.2.545"' in show(repo, h, "fresing_render/core/functions/motion.py")
    log = show(repo, h, S.CHANGELOG)
    assert "## 0.2.545 – 15 Dec 2026 – Feature A (0601) · Feature B (0602)" in log
    assert "### Feature A (task 0601)" in log and "- B does a thing." in log
    assert not git(repo, "ls-tree", "--name-only", h, "changes/")
    rows = show(repo, h, "TASKS.md")                                            # both rows, neither lost
    assert "| 0601 | A | done |" in rows and "| 0602 | B | done |" in rows
    assert "<<<<<<<" not in rows
    assert S.next_problems(repo) == []


def _q(*names):
    return "[\n" + ",\n".join(f' ["{n}", ["x"]]' for n in names) + "\n]\n"


FQ, FD = "tests/data/guide_questions.json", "tests/data/functions_dump.json"
LISTER = """import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if "--write" in sys.argv:
    t = open(os.path.join(R, "fresing_render/core/functions/motion.py")).read()
    json.dump({"functions": [{"id": i} for i in re.findall(r'fn\\(id="([^"]+)"', t)]},
              open(os.path.join(R, "tests/data/functions_dump.json"), "w"), indent=0)
"""


def _listed(r, task, line, names, **more):
    """A task that adds a function, writes the dump again and adds a guide question (task 0792)."""
    git(r, "checkout", "-q", "-B", f"task/{task}-x", "origin/main")
    write(r, "fresing_render/core/functions/motion.py",
          line(open(os.path.join(r, "fresing_render/core/functions/motion.py"), encoding="utf-8").read()))
    subprocess.run([sys.executable, os.path.join(r, "tests/test_functions_split.py"), "--write"], check=True)
    sha = commit(r, {FQ: _q(*names), **more}, f"task {task}")
    git(r, "push", "-q", "-f", "origin", f"task/{task}-x")
    git(r, "checkout", "-q", "--detach", "origin/main")
    return sha


def test_a_train_settles_the_lists_every_task_writes_again(repo):
    commit(repo, {FQ: _q("a", "b"), "tests/test_functions_split.py": LISTER, FD: "{}",
                  ".gitattributes": f"tools/ci_real_app.py merge=frcounts\n{FQ} merge=frcounts\n",
                  "fresing_render/core/functions/motion.py": "\n".join(
                      f'fn(id="f{i}", order={i}, title="F", family="motion", since="0.2.1")\n\n\n' for i in range(4))},
           "the lists")
    subprocess.run([sys.executable, os.path.join(repo, "tests/test_functions_split.py"), "--write"], check=True)
    commit(repo, {}, "dump")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    a = _listed(repo, "0601", lambda t: 'fn(id="top", order=5, title="T", family="motion", since="next")\n' + t,
                ("a", "b", "qa"), **{"changes/0601.md": "# A\n\n- a\n"})
    b = _listed(repo, "0602", lambda t: t + 'fn(id="end", order=9, title="E", family="motion", since="next")\n',
                ("a", "b", "qb"), **{"changes/0602.md": "# B\n\n- b\n"})
    c = _listed(repo, "0603", lambda t: t.replace('"f1"', '"f1x"'), ("a", "qc"))          # renames, takes "b" out
    main = git(repo, "rev-parse", "origin/main")
    git(repo, "checkout", "-q", "--detach", main)
    got = mt.build(main, [entry("0601", a), entry("0602", b), entry("0603", c)], lambda: "0.2.545", DAY, repo)
    assert got["merged"] == ["0601", "0602", "0603"] and got["settled"], got
    ids = [f["id"] for f in json.loads(show(repo, got["head"], FD))["functions"]]
    assert ids == ["top", "f0", "f1x", "f2", "f3", "end"]
    assert {q for q, _ in json.loads(show(repo, got["head"], FQ))} == {"a", "qa", "qb", "qc"}


def test_a_task_whose_merged_list_loses_a_row_stops_the_train_by_name(repo, monkeypatch):
    commit(repo, {FQ: _q("a", "b"), ".gitattributes": f"{FQ} merge=frcounts\n"}, "the lists")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    a = task_branch(repo, "0601", {FQ: _q("a", "b", "qa")})
    b = task_branch(repo, "0603", {FQ: _q("a", "b", "qb")})
    main = git(repo, "rev-parse", "origin/main")
    git(repo, "checkout", "-q", "--detach", main)
    import shared_lists

    def losing(self):                             # something after the merges drops a question
        write(repo, FQ, _q("a", "b", "qb"))
        return []
    monkeypatch.setattr(shared_lists.Expected, "write_again", losing)
    with pytest.raises(mt.TrainError, match="'qa' is lost") as stop:
        mt.build(main, [entry("0601", a), entry("0603", b)], lambda: "0.2.545", DAY, repo)
    assert stop.value.tasks == ["0601"]


def test_the_workflow_installs_blender_only_for_a_step_that_builds():
    """Task 0792: ~40 wake-ups a day have nothing to do; only a waiting task (or a dry run) pays for the venv, and a
    step without it never starts a train; a missing venv never stops the train."""
    wf = open(os.path.join(ROOT, ".github", "workflows", "merge-train.yml"), encoding="utf-8").read()
    tests = open(os.path.join(ROOT, ".github", "workflows", "tests.yml"), encoding="utf-8").read()
    assert "tools/merge_train.py --waits" in wf and "args+=(--no-start)" in wf
    cache, install = wf.index("actions/cache/restore@"), wf.index("tools/requirements-dev.txt\n")
    for at in (cache, install):
        step = wf[wf.rindex("- name:", 0, at):at]
        assert "steps.builds.outputs.yes" in step and "continue-on-error: true" in step
    assert "actions/cache@" not in wf                                      # reads tests.yml's store, never writes it
    key = next(ln for ln in wf.splitlines() if ln.strip().startswith("key: venv-")).split("py${{")[0].strip()
    assert key in tests and "runs-on: ubuntu-24.04" in wf


def test_a_train_of_one_is_shaped_like_land_for_the_catch_up(repo):
    """G, then main merged into it, then the numbers: the same first-parent chain stamps.py --land makes."""
    a = task_branch(repo, "0601", {"fresing_render/a.py": "A = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    commit(repo, {"fresing_render/other.py": "X = 1\n"}, "main moves")
    git(repo, "push", "-q", "origin", "HEAD:main")
    main = git(repo, "rev-parse", "HEAD")
    got = mt.build(main, [entry("0601", a)], lambda: "0.2.545", DAY, repo)
    chain = git(repo, "rev-list", "--first-parent", got["head"], f"^{main}").split()
    assert len(chain) == 3
    assert git(repo, "rev-parse", f"{chain[1]}^1") == a and git(repo, "rev-parse", f"{chain[1]}^2") == main
    assert git(repo, "rev-parse", f"{chain[0]}^1") == chain[1]


def test_a_batch_without_whats_new_gets_no_version_and_a_full_run(repo):
    c = task_branch(repo, "0603", {"fresing_render/c.py": "C = 1\n"})
    main = git(repo, "rev-parse", "origin/main")
    asked = []
    got = mt.build(main, [entry("0603", c)], lambda: asked.append(1) or "0.2.545", DAY, repo)
    assert got["version"] == "" and not asked
    assert "[full run]" in got["message"]
    assert '__version__ = "0.2.544"' in show(repo, got["head"], S.INIT)


# ----------------------------------------------------------------------------------------- after a red train

def test_after_red_sends_back_the_named_task_or_takes_half():
    tests = {"1": {"tests/test_tour.py"}, "2": {"tests/test_lock.py", "realapp:clientview"}, "3": {"tests/test_x.py"},
             "4": {"*"}}
    changed = {"1": {"fresing_render/blender/tour.py"}, "2": {"fresing_render/blender/lock.py"}, "3": {"x.py"},
               "4": {"fresing_render/blender/props.py"}}
    assert mt.after_red(["1", "2", "3"], {"tests/test_lock.py"}, tests, changed) == \
        {"back": ["2"], "again": ["1", "3"], "hold": None}
    assert mt.after_red(["1", "2", "3"], {"realapp:clientview"}, tests, changed)["back"] == ["2"]
    # a traceback through a task's own file names it too
    assert mt.after_red(["1", "2", "3"], {"tests/test_other.py", "x.py"}, tests, changed)["back"] == ["3"]
    # nobody named, or a shared file (lane run would be full): the next train takes half
    assert mt.after_red(["1", "2", "3", "4"], {"tests/test_other.py"}, tests, changed) == \
        {"back": [], "again": ["1", "2", "3", "4"], "hold": 2}
    assert mt.after_red(["1", "4"], {"tests/test_other.py"}, tests, changed)["hold"] == 1
    # every task named: half too (not all four back)
    assert mt.after_red(["1", "2"], {"tests/test_tour.py", "tests/test_lock.py"}, tests, changed)["hold"] == 1
    assert mt.after_red(["2"], set(), tests, changed) == {"back": ["2"], "again": [], "hold": None}


def test_failing_names_reads_pytest_real_app_and_tracebacks():
    log = ("2026-12-14T10:00:00.0Z FAILED tests/test_lead_bars.py::test_add - AssertionError\n"
           "ERROR tests/test_sea.py::test_x - RuntimeError\n"
           "== Lifting drawing (task 0660): FAIL - 76 passes (51 s)\n"
           '  File "/home/runner/work/x/x/fresing_render/blender/lock.py", line 3, in f\n')
    assert mt.failing_names(log) == {"tests/test_lead_bars.py", "tests/test_sea.py", "realapp:Lifting drawing (task 0660)",
                                     "fresing_render/blender/lock.py"}


def test_only_known_flakes_get_a_second_re_run():
    assert mt.only_flaky({"tests/test_project_files.py", "realapp:switch"})
    assert not mt.only_flaky({"tests/test_project_files.py", "tests/test_sea.py"})
    assert not mt.only_flaky({"tests/test_lifting_path_app.py", "realapp:liftdrawing"})     # made steady (task 0745)
    assert not mt.only_flaky(set())
    assert not mt.only_flaky({"fresing_render/blender/lock.py"})


def test_tests_of_reads_a_lane_plan():
    plan = {"full": False, "pytest": [{"files": "tests/test_a.py tests/test_b.py"}], "demo": [],
            "realapp": [{"tests": "sea,vessel"}]}
    assert mt.tests_of({"fresing_render/core/sea.py"}, plan) == {"tests/test_a.py", "tests/test_b.py", "realapp:sea",
                                                                 "realapp:vessel"}
    assert mt.tests_of({"x"}, {"full": True}) == {"*"}


# ----------------------------------------------------------------------------------------- the step, end to end

class FakeEnv(mt.Env):
    """The real git work on the clone, a fake GitHub: runs by commit, what is proven, the logs, the re-runs."""

    def __init__(self, cwd):
        super().__init__(cwd)
        self.runs = {}            # sha -> run dict (head_branch, status, conclusion, run_attempt)
        self.logs = ""
        self.reruns = []
        self.clock = "15 Dec 01:00"
        self.next_id = 100

    def now(self):
        return self.clock

    def pause(self, seconds):
        self.paused = getattr(self, "paused", 0) + seconds

    def again(self):
        return getattr(self, "again_n", None)          # None = not in the workflow

    def start_step(self, again):
        self.started = getattr(self, "started", []) + [again]
        return True

    def today(self):
        return DAY

    def minutes_since(self, when):
        """By this fake's own clock (never the machine's: the tests must pass at any hour)."""
        import datetime as dt
        a, b = (dt.datetime.strptime(f"{x} 2026", "%d %b %H:%M %Y") for x in (when, self.clock))
        return (b - a).total_seconds() / 60

    def push_main(self, files, message):
        """As ci_status.push_claim: on the LOCAL origin/main, no fetch before (a stale read is refused by the push)."""
        wt = self.cwd + "-wt"
        git(self.cwd, "worktree", "add", "-q", "--detach", wt, "origin/main")
        try:
            for k, v in files.items():
                write(wt, k, v)
            git(wt, "add", *files)
            git(wt, "commit", "-qm", message, check=False)
            r = subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=wt, capture_output=True, text=True)
            return r.returncode == 0, r.stderr
        finally:
            git(self.cwd, "worktree", "remove", "--force", wt, check=False)

    def claim_expired(self, claim):
        """ci_status.claim_expired without GitHub: a claim whose branch's head main has is freed ('merged')."""
        head = self.fetch_branch(claim["branch"])
        if head and self.is_ancestor(head, "origin/main"):
            return f"merged: task {claim['task']} had merged ({claim['version']}, {claim['branch']}), claim freed"
        return ""

    def give_run(self, sha, branch, conclusion="success", status="completed"):
        self.next_id += 1
        self.runs[sha] = {"id": self.next_id, "head_sha": sha, "head_branch": branch, "status": status,
                          "conclusion": conclusion, "run_attempt": 1, "created_at": "2026-12-15T00:00:00Z"}
        return self.runs[sha]

    def run(self, run_id):
        return next((r for r in self.runs.values() if str(r["id"]) == str(run_id)), None)

    def run_of(self, sha, branch):
        r = self.runs.get(sha)
        return r if r and r["head_branch"] == branch else None

    def run_among(self, shas, branch):
        for sha in shas:
            run = self.run_of(sha, branch)
            if run:
                return sha, run
        return "", None

    def main_greens(self):
        return [s for s, r in reversed(self.runs.items()) if r["head_branch"] == "main" and r["conclusion"] == "success"]

    def proven_commit(self, sha):
        r = self.runs.get(sha)
        return bool(r) and r["status"] == "completed" and self.proven(r)[0]

    def proven(self, run):
        if run.get("lane"):
            return False, f"run {run['id']} was a lane run (only some tests): it proves nothing"
        return (run["conclusion"] == "success", f"run {run['id']}")

    def failed_logs(self, run):
        return self.logs

    def rerun_failed(self, run):
        self.reruns.append(run["id"])
        run["run_attempt"] += 1
        return True

    def released(self):
        return {"0.2.544"}

    # task 0902: never the real GitHub. ``searches``: False = it refuses to start one; else the runs, newest last
    searches = False

    def start_search(self, key, main_sha, tests, riders):
        if self.searches is False:
            return False
        self.searches.append({"key": key, "id": 900 + len(self.searches), "status": "in_progress", "minutes": 0.0,
                              "main": main_sha, "tests": tests, "riders": riders, "answers": {}})
        return True

    def search_of(self, key):
        return next((s for s in reversed(self.searches or []) if s["key"] == key), None)

    def search_answers(self, search_id):
        return next(s["answers"] for s in self.searches if s["id"] == search_id)

    def stop_search(self, search_id):
        self.stopped = search_id


def main_file(env, rel):
    git(env.cwd, "fetch", "-q", "origin")
    return show(env.cwd, "origin/main", rel)


def queued(env, *tasks):
    for t in tasks:
        sha = git(env.cwd, "rev-parse", f"origin/task/{t}-x")
        run = env.give_run(sha, f"task/{t}-x")
        assert mt.queue(t, f"task/{t}-x", no_version=t == "0603", env=env, log=lambda *_: None) == 0
        assert run


def test_queue_refuses_a_lane_run_and_a_missing_whats_new_then_queues(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    out = []
    sha = git(repo, "rev-parse", "origin/task/0601-x")
    env.give_run(sha, "task/0601-x")["lane"] = True
    assert mt.queue("0601", "task/0601-x", False, env=env, log=out.append) == 1 and "lane run" in out[-1]
    env.give_run(sha, "task/0601-x")
    c = git(repo, "rev-parse", "origin/task/0603-x")
    env.give_run(c, "task/0603-x")
    assert mt.queue("0603", "task/0603-x", False, env=env, log=out.append) == 1 and "changes/0603.md" in out[-1]
    assert mt.queue("0601", "task/0601-x", False, env=env, log=out.append) == 0 and "QUEUED" in out[-1]
    assert mt.queue("0603", "task/0603-x", True, env=env, log=out.append) == 0
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert [(e["task"], e["no_version"]) for e in st["waiting"]] == [("0601", False), ("0603", True)]


def test_also_brings_the_other_tasks_a_branch_holds(repo):
    """Task 0915: fifteen finished tasks on one branch; every one gets its row under Done and the version."""
    head, rest = TASKS.split("| 0601 | A |")[0], "\n## Done\n\n| # | Task | V |\n| --- | --- | --- |\n"
    row = lambda n, v="train": f"| {n} | x | {v} |\n"
    commit(repo, {"TASKS.md": TASKS + rest + row("0500", "0.2.500")}, "a Done table")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    env, out = FakeEnv(repo), []

    def ask(also, files, no=False):
        sha = task_branch(repo, "0610", dict({"changes/0610.md": "# Many together (with 0612, 0613)\n\n- One.\n"}, **files))
        env.give_run(sha, "task/0610-x")
        out.clear()
        return mt.queue("0610", "task/0610-x", no, env=env, log=out.append, also=also)
    done = {"TASKS.md": head + rest + row("0610") + row("0611") + row("0612") + row("0613") + row("0500", "0.2.500"),
            "changes/0611.md": "# Eleven\n\n- Eleven.\n"}
    assert ask(["0611"], {**done, "changes/0609.md": "# Nine\n\n- Nine.\n"}) == 1 and "changes/0609.md rides along" in out[-1]
    assert ask(["0611", "0614"], done) == 1 and "0614 needs one row" in out[-1] and "has no changes/0614.md" in out[-1]
    assert "0611" not in out[-1]
    assert ask(["0500", "0611"], done) == 1 and "0500 is on main already (0.2.500)" in out[-1]
    assert ask(["0611", "0611"], done) == 1 and "twice" in out[-1]
    assert ask(["0611"], {**done, "changes/0611.md": "no title\n"}) == 1 and "changes/0611.md cannot be read" in out[-1]
    assert ask(["0611"], done, no=True) == 1
    assert ask(["0611"], {**done, "TASKS.md": done["TASKS.md"].replace(
        "| --- | --- | --- |\n", "| --- | --- | --- |\n| 0611 | x | open |\n", 1)}) == 1 and "still has its row in the open" in out[-1]
    assert ask(["0611", "0612", "0613"], done) == 0 and "with 0611, 0612, 0613" in out[-1]
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert [e["task"] for e in st["waiting"]] == ["0610"]
    got = mt.build("origin/main", st["waiting"], lambda: "0.2.545", DAY, repo)
    text = show(repo, got["head"], "TASKS.md")
    assert all(f"| {n} | x | 0.2.545 |" in text for n in ("0610", "0611", "0612", "0613")) and "| 0500 | x | 0.2.500 |" in text
    assert "(0611)" in show(repo, got["head"], S.CHANGELOG).split("\n")[2]


def test_queue_names_what_a_hand_made_merge_of_main_lost(repo):
    """Task 0792: the train merges nothing when main is in the branch already, so the question is put here."""
    commit(repo, {FQ: _q("a", "b")}, "the list")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    task_branch(repo, "0603", {FQ: _q("a", "b", "mine")})
    commit(repo, {FQ: _q("a", "b", "mains")}, "main moves")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "checkout", "-q", "task/0603-x")
    git(repo, "merge", "origin/main", check=False)
    sha = commit(repo, {FQ: _q("a", "b", "mine")}, "merged by hand")
    git(repo, "push", "-q", "origin", "task/0603-x")
    env, out = FakeEnv(repo), []
    env.give_run(sha, "task/0603-x")
    ask = lambda **k: mt.queue("0603", "task/0603-x", True, env=env, log=out.append, **k)
    assert ask() == 1 and "'mains' is lost" in out[-1] and "--as-merged" in out[-1]
    assert ask(as_merged=True) == 0 and "'mains' is lost" in out[-2] and "QUEUED" in out[-1]


def test_the_trains_checkout_is_the_whole_repository():
    """Task 0792: with ``filter: blob:none`` git fetches file contents in the middle of a merge, together with files only
    the train's own merges hold, GitHub refuses, the merge does not start (22 Dec 2026). A full fetch afterwards
    (``--refetch``) takes only the branches that moved since the checkout – so it is whole from the start."""
    wf = open(os.path.join(ROOT, ".github", "workflows", "merge-train.yml"), encoding="utf-8").read()
    keys = [ln.split("#")[0].strip() for ln in wf.splitlines()]
    assert "fetch-depth: 0" in keys and not [k for k in keys if k.startswith(("filter:", "sparse-checkout"))]


def test_a_log_that_cannot_be_read_is_said():
    """Task 0792: "no test named in the logs" hid that the train could not read them."""
    assert mt.unnamed("== a job\nall fine\n") == "no test named in the logs"
    said = mt.unnamed("(log not available)")
    assert said == "its logs could not be read"


def gh_stand_in(tmp_path, monkeypatch, newer: bool):
    """A ``gh`` on PATH that answers a log with colour codes: a newer one only with --allow-escape-sequences, an older
    one does not know the flag (task 0823)."""
    refuse = ('if not flag:\n    sys.exit("the response contains terminal escape sequences; pass '
              '--allow-escape-sequences to output them")\n' if newer else
              'if flag:\n    sys.exit("unknown flag: --allow-escape-sequences")\n')
    p = tmp_path / "gh"
    p.write_text(f"#!{sys.executable}\nimport sys\nflag = '--allow-escape-sequences' in sys.argv\n{refuse}"
                 "print('2026-12-22T13:38:43.2760289Z \\x1b[31mFAILED\\x1b[0m tests/test_a.py::test_b - x')\n")
    p.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.skipif(os.name == "nt", reason="the stand-in is a script")
@pytest.mark.parametrize("newer", [True, False])
def test_a_log_is_read_by_an_older_and_a_newer_gh(tmp_path, monkeypatch, newer):
    import ci_status
    gh_stand_in(tmp_path, monkeypatch, newer)
    log = ci_status._log(1)
    assert log == "FAILED tests/test_a.py::test_b - x"
    assert mt.shown(mt.failing_names(log), log) == "tests/test_a.py::test_b"


def test_an_unreadable_log_is_named_from_the_annotations(monkeypatch, capsys):
    env = mt.Env()
    jobs = [{"id": 1, "name": "Linux - test suite 25", "conclusion": "failure"},
            {"id": 2, "name": "Linux - real app r3", "conclusion": "failure"},
            {"id": 3, "name": "Tests - verdict", "conclusion": "failure"}]
    fail = {"annotation_level": "failure"}
    notes = {1: [dict(fail, title="Failing test tests.test_user_guide", message="test_our_search::AssertionError: no"),
                 dict(fail, title="", message="Process completed with exit code 1.")],
             2: [dict(fail, title="Lifting drawing (task 0660)", message="76 passes")]}
    monkeypatch.setattr(env.cs, "_jobs", lambda *a, **k: jobs)
    monkeypatch.setattr(env.cs, "_log", lambda i: "(log not available: gh api x: escape sequences)")
    monkeypatch.setattr(env.cs, "gh", lambda path: notes[int(path.split("/")[-2])])
    text = env.failed_logs({"id": 9})
    assert mt.failing_names(text) == {"tests/test_user_guide.py", "realapp:Lifting drawing (task 0660)"}
    assert "escape" not in text and "escape" in capsys.readouterr().err
    assert "tests/test_user_guide.py::test_our_search" in mt.shown(mt.failing_names(text), text)
    # annotations that name nothing, or none to be had: said so, without gh's own words
    notes[1], notes[2] = [], []
    assert mt.shown(set(), env.failed_logs({"id": 9})) == "its logs could not be read"
    notes.clear()
    assert mt.shown(set(), env.failed_logs({"id": 9})) == "its logs could not be read"


def test_a_merge_git_gives_up_on_sends_nobody_back(repo, monkeypatch):
    env, out = FakeEnv(repo), []
    three_tasks(repo)
    queued(env, "0601", "0602")
    before = main_file(env, mt.TRAIN)
    plain = mt.git_in_time

    def refuses(*a, **k):
        if a[:2] == ("merge", "--no-ff"):
            return subprocess.CompletedProcess(a, 128, "", "fatal: could not fetch 2d4afd0f from promisor remote")
        return plain(*a, **k)
    monkeypatch.setattr(mt, "git_in_time", refuses)
    assert mt.step(env, log=out.append) == 1
    assert "could not fetch 2d4afd0f" in out[-1] and "keeps its place" in out[-1]
    assert main_file(env, mt.TRAIN) == before


def test_a_report_push_after_queueing_rides_along(repo):
    """The session pushes its report (task list only, no run) after it queued: the train takes the newer head."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queued(env, "0601")
    git(repo, "checkout", "-q", "task/0601-x")
    rep = commit(repo, {"tasks/0601-a.md": "report\n"}, "report")
    git(repo, "push", "-q", "origin", "task/0601-x")
    main = env.fetch_main()
    e = mt.read_train(main_file(env, mt.TRAIN))["waiting"][0]
    assert mt._ready(env, e, main) == (rep, "")
    commit(repo, {"fresing_render/a2.py": "x\n"}, "more code")
    git(repo, "push", "-q", "origin", "task/0601-x")
    sha, why = mt._ready(env, e, main)
    assert sha == "" and "moved on" in why


def test_the_step_waits_for_a_held_claim_and_for_the_claim_paths_queue(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    queued(env, "0601")
    env.push_main({cs.MERGING: cs.write_claim(main_file(env, cs.MERGING),
                                             "0.2.545 · task 0699 · task/0699-x · claimed 15 Dec 00:55")}, "claim")
    out = []
    assert mt.step(env, log=out.append) == 0 and "held by task 0699" in out[-1]
    env.push_main({cs.MERGING: cs.write_claim(main_file(env, cs.MERGING), "")}, "free")
    now = cs._hm(cs.amsterdam(dt.datetime.now(dt.timezone.utc)))
    env.push_main({cs.QUEUE: cs.enqueue(cs.QUEUE_HEAD, {"task": "0700", "branch": "claude/x", "when": now,
                                                       "seen": now})}, "queue")
    assert mt.step(env, log=out.append) == 0 and "claim path still wait" in out[-1]
    assert mt.read_train(main_file(env, mt.TRAIN))["train"] is None


def test_the_step_starts_a_train_lands_it_and_frees_the_claim(repo):
    env = FakeEnv(repo)
    a, b, c = three_tasks(repo)
    queued(env, "0601", "0602", "0603")
    out = []
    assert mt.step(env, log=out.append) == 0, out
    st = mt.read_train(main_file(env, mt.TRAIN))
    t = st["train"]
    assert t["version"] == "0.2.545" and t["tasks"] == ["0601", "0602", "0603"] and t["branch"] == "train/0.2.545"
    assert [e["task"] for e in st["riding"]] == ["0601", "0602", "0603"] and st["waiting"] == []
    claim = cs.read_claim(main_file(env, cs.MERGING))
    assert claim["version"] == "0.2.545" and claim["branch"] == "train/0.2.545" and claim["task"] == "0601"
    assert git(repo, "ls-remote", "origin", "refs/heads/train/0.2.545").split()[0] == t["sha"]
    # its run is going: nothing happens
    env.give_run(t["sha"], "train/0.2.545", conclusion=None, status="in_progress")
    assert mt.step(env, log=out.append) == 0 and "is going" in out[-1]
    # main moves by the task list only (a lead's edit): merged in and landed at once – no new run
    env.push_main({"TASKS.md": main_file(env, "TASKS.md") + "| 0700 | lead | open |\n"}, "lead edit")
    env.runs[t["sha"]].update(status="completed", conclusion="success")
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1], out
    env.fetch_main()
    assert env.is_ancestor(t["sha"], "origin/main")
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"] is None and st["riding"] == [] and "landed on main" in st["log"][-1]
    assert cs.read_claim(main_file(env, cs.MERGING)) is None
    assert "| 0700 | lead | open |" in main_file(env, "TASKS.md")
    assert '__version__ = "0.2.545"' in main_file(env, S.INIT)


def test_a_red_train_re_runs_then_sends_back_the_named_task(repo, monkeypatch):
    env = FakeEnv(repo)
    three_tasks(repo)
    queued(env, "0601", "0602", "0603")
    out = []
    mt.step(env, log=out.append)
    t = mt.read_train(main_file(env, mt.TRAIN))["train"]
    run = env.give_run(t["sha"], t["branch"], conclusion="failure")
    env.logs = "FAILED tests/test_b.py::test_b - AssertionError\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_b.py"} if "fresing_render/b.py" in files
                        else {"tests/test_other.py"})
    assert mt.step(env, log=out.append) == 0 and "re-run" in out[-1]
    assert env.reruns == [run["id"]]
    assert mt.read_train(main_file(env, mt.TRAIN))["train"]["reruns"] == 1
    # the re-run is red too: 0602 goes back, 0601 and 0603 wait again at the front, the claim is free
    assert mt.step(env, log=out.append) == 0
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"] is None and [e["task"] for e in st["waiting"]] == ["0601", "0603"]
    assert any("task 0602 sent back" in x and "tests/test_b.py" in x for x in st["log"])
    assert cs.read_claim(main_file(env, cs.MERGING)) is None
    # the next step builds 0601 + 0603 under the same version (nothing was released)
    assert mt.step(env, log=out.append) == 0
    t2 = mt.read_train(main_file(env, mt.TRAIN))["train"]
    assert t2["tasks"] == ["0601", "0603"] and t2["version"] == "0.2.545"


def test_a_red_train_that_names_nobody_halves_the_next(repo, monkeypatch):
    env = FakeEnv(repo)
    three_tasks(repo)
    queued(env, "0601", "0602", "0603")
    mt.step(env, log=lambda *_: None)
    t = mt.read_train(main_file(env, mt.TRAIN))["train"]
    env.give_run(t["sha"], t["branch"], conclusion="failure")["run_attempt"] = 2   # re-run already spent
    env.logs = "FAILED tests/test_nobody.py::t\n"
    monkeypatch.setattr(mt, "tests_of", lambda files, plan=None: {"tests/test_own.py"})
    mt.step(env, log=lambda *_: None)
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert [e["task"] for e in st["waiting"]] == ["0601", "0602", "0603"] and st["hold"] == 1
    mt.step(env, log=lambda *_: None)
    assert mt.read_train(main_file(env, mt.TRAIN))["train"]["tasks"] == ["0601"]


def test_a_task_that_conflicts_with_a_passenger_waits_then_meets_only_main(repo):
    """Task 0584e: 0602 conflicts with 0601, which is not on main yet – merging main would help nothing, so it is not
    sent back: it waits at the front. When 0601 has landed, the next train is 0602 alone against main: then it goes
    back, with the right words (merge main). It cannot loop: the first task of a train only meets main."""
    env = FakeEnv(repo)
    task_branch(repo, "0601", {"fresing_render/b.py": "B = 1\n", "changes/0601.md": "# A\n\n- a\n"})
    task_branch(repo, "0602", {"fresing_render/b.py": "B = 2\n", "changes/0602.md": "# B\n\n- b\n"})
    task_branch(repo, "0603", {"fresing_render/c.py": "C = 1\n"})
    queued(env, "0601", "0602")
    queued(env, "0603")
    out = []
    mt.step(env, log=out.append)
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"]["tasks"] == ["0601", "0603"] and [e["task"] for e in st["waiting"]] == ["0602"]
    assert not any("0602 sent back" in x for x in st["log"])
    assert any("task 0602 waits for the next train: a conflict with task(s) 0601 in fresing_render/b.py" in x
               and "not on main yet" in x for x in st["log"]), st["log"]
    assert "waiting for the next train: 0602" in out[-1]
    env.give_run(st["train"]["sha"], st["train"]["branch"])
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1], out
    mt.step(env, log=out.append)                                     # the next train: 0602 meets main alone
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"] is None and st["waiting"] == []
    assert any("task 0602 sent back: a conflict with main in fresing_render/b.py" in x and "merge main into your "
               "branch" in x for x in st["log"]), st["log"]


def test_the_dry_step_pushes_a_dry_branch_and_never_touches_main(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    queued(env, "0601", "0602")
    before = git(repo, "ls-remote", "origin", "refs/heads/main")
    out = []
    assert mt.step(env, dry=True, log=out.append) == 0, out
    assert git(repo, "ls-remote", "origin", "refs/heads/main") == before
    assert "train/dry-15-Dec-0100" in git(repo, "ls-remote", "origin")
    assert cs.read_claim(main_file(env, cs.MERGING)) is None


def test_main_moved_by_code_meanwhile_the_train_is_tested_again(repo):
    """Someone merged code past the claim (the fallback path misused): merged in, pushed again, its own run waited for."""
    env = FakeEnv(repo)
    three_tasks(repo)
    queued(env, "0601")
    mt.step(env, log=lambda *_: None)
    t = mt.read_train(main_file(env, mt.TRAIN))["train"]
    env.give_run(t["sha"], t["branch"])
    env.push_main({"fresing_render/z.py": "Z = 1\n"}, "code past the claim")
    out = []
    assert mt.step(env, log=out.append) == 0 and "merged in" in out[-1]
    t2 = mt.read_train(main_file(env, mt.TRAIN))["train"]
    assert t2["sha"] != t["sha"]
    assert git(repo, "ls-remote", "origin", "refs/heads/train/0.2.545").split()[0] == t2["sha"]
    assert mt.step(env, log=out.append) == 0 and "no run yet" in out[-1]
    env.give_run(t2["sha"], t["branch"])
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1]


def test_a_dry_branch_gets_its_task_number_from_the_queue(repo):
    """--step --dry --branches: a web session's branch name has no task number – the claim queue's line gives it."""
    env = FakeEnv(repo)
    q = "# q\n\ntask 0702 · claude/modest-brown-m0gprq · queued 14 Dec 20:47 · seen 15 Dec 02:55\n"
    env.push_main({"tasks/QUEUE.md": q}, "a session queued")
    env.fetch_main()
    assert mt.task_for_branch(env, "claude/modest-brown-m0gprq") == "0702"
    assert mt.task_for_branch(env, "task/0585d3-x") == "0585d3"
    assert mt.task_for_branch(env, "claude/cad-render-task-0715-on7vj9") == "0715"
    assert mt.task_for_branch(env, "claude/no-number") == "claude/no-number"


# ------------------------------------------------------------------- task 0584e: the lead review's fixes M1, M2

def test_m1_report_push_then_queue_the_landed_tree_holds_the_report(repo):
    """M1: the report goes to the task's own branch FIRST, then --queue; the train takes the branch's head at its start,
    so main gets the report and the "Done" row with the code. A report pushed after the train left stays behind –
    --queue's last line says so."""
    env = FakeEnv(repo)
    three_tasks(repo)
    green = git(repo, "rev-parse", "origin/task/0601-x")
    env.give_run(green, "task/0601-x")
    git(repo, "checkout", "-q", "task/0601-x")
    rep = commit(repo, {"tasks/0601-a.md": "## Report\n\nall done\n",
                        "TASKS.md": TASKS.replace("| 0601 | A | open |", "| 0601 | A | done – train |")}, "report")
    git(repo, "push", "-q", "origin", "task/0601-x")
    out = []
    assert mt.queue("0601", "task/0601-x", False, env=env, log=out.append) == 0, out
    assert "nothing pushed after this rides along" in out[-1] and "No report push" not in out[-1]
    e = mt.read_train(main_file(env, mt.TRAIN))["waiting"][0]
    assert e["sha"] == green                                    # the queued commit is the green one, its run counts
    assert mt.step(env, log=out.append) == 0
    t = mt.read_train(main_file(env, mt.TRAIN))["train"]
    assert env.is_ancestor(rep, t["sha"])
    commit(repo, {"tasks/0601-a.md": "## Report\n\nall done\n\nlate words\n"}, "late report")  # after the train left
    git(repo, "push", "-q", "origin", "task/0601-x")
    env.give_run(t["sha"], t["branch"])
    assert mt.step(env, log=out.append) == 0 and "landed on main" in out[-1], out
    assert main_file(env, "tasks/0601-a.md") == "## Report\n\nall done"
    assert "| 0601 | A | done – train |" in main_file(env, "TASKS.md")


def test_m1_queue_says_when_no_report_push_came_after_the_green_run(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    env.give_run(git(repo, "rev-parse", "origin/task/0601-x"), "task/0601-x")
    out = []
    assert mt.queue("0601", "task/0601-x", False, env=env, log=out.append) == 0
    assert "No report push after the green run" in out[-1] and "BEFORE --queue" in out[-1]


def _main_run(env, conclusion="failure", status="completed", attempt=1):
    env.fetch_main()
    sha = git(env.cwd, "rev-parse", "origin/main")
    run = env.give_run(sha, "main", conclusion=conclusion, status=status)
    run["run_attempt"] = attempt
    return run


def test_m2_a_red_main_is_re_run_once_then_no_new_train_until_it_is_green(repo):
    """M2: 15 Dec, main's run 49572291195 went red after a merge and nobody looked. Before a new train the step looks at
    main's newest run (walking back over task-list commits, which get none): red -> its failed jobs re-run once, the
    train waits; still red -> no new train, ONE line in the log (not one per step), --queued shows it; main green again
    -> the mark goes and the train starts."""
    env = FakeEnv(repo)
    three_tasks(repo)
    run = _main_run(env)                                       # main red, before the queue lines (task-list commits)
    queued(env, "0601", "0603")
    out = []
    assert mt.step(env, log=out.append) == 0 and "re-run once" in out[-1], out
    assert env.reruns == [run["id"]] and mt.read_train(main_file(env, mt.TRAIN))["train"] is None
    run["status"], run["conclusion"] = "in_progress", None      # the re-run goes: still waiting
    assert mt.step(env, log=out.append) == 0 and "being re-run" in out[-1]
    run["status"], run["conclusion"] = "completed", "failure"   # the re-run is red too
    env.logs = "FAILED tests/test_lead_bars.py::test_x - AssertionError\n"
    assert mt.step(env, log=out.append) == 0
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["train"] is None and st["main_red"]["run"] == str(run["id"])
    reds = [x for x in st["log"] if "main red in run" in x]
    assert len(reds) == 1 and "tests/test_lead_bars.py" in reds[0]
    assert env.reruns == [run["id"]]                            # re-run once only
    for _ in range(2):                                         # the 15-minute timer: no second line, no train
        assert mt.step(env, log=out.append) == 0 and "No new train" in out[-1]
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert len([x for x in st["log"] if "main red in run" in x]) == 1 and st["train"] is None
    shown = "\n".join(mt.describe_train(main_file(env, mt.TRAIN)))
    assert "NO NEW TRAIN" in shown and str(run["id"]) in shown
    # the fix comes to main (the claim path) and its run is green: the mark goes, the train starts
    env.push_main({"fresing_render/fix.py": "F = 1\n"}, "the fix, by the claim path")
    _main_run(env, conclusion="success")
    assert mt.step(env, log=out.append) == 0, out
    st = mt.read_train(main_file(env, mt.TRAIN))
    assert st["main_red"] is None and st["train"] and st["train"]["tasks"] == ["0601", "0603"]
    assert any("main green again" in x for x in st["log"])


def test_m2_a_going_or_missing_main_run_lets_the_train_start(repo):
    env = FakeEnv(repo)
    three_tasks(repo)
    _main_run(env, conclusion=None, status="in_progress")      # e.g. the reuse run after the last train landed
    queued(env, "0601")
    out = []
    assert mt.step(env, log=out.append) == 0 and mt.read_train(main_file(env, mt.TRAIN))["train"], out
    assert env.reruns == []


def test_m2_a_red_run_under_task_list_commits_still_counts(repo):
    """Queue lines and the lead's TASKS.md edits get no run: the step walks back to the commit that has one."""
    env = FakeEnv(repo)
    three_tasks(repo)
    run = _main_run(env, attempt=2)                            # red after its re-run
    env.push_main({"TASKS.md": main_file(env, "TASKS.md") + "| 0700 | lead | open |\n"}, "lead edit")
    queued(env, "0601")
    out = []
    assert mt.step(env, log=out.append) == 0 and "main red in run" in out[-1], out
    assert env.reruns == [] and mt.read_train(main_file(env, mt.TRAIN))["main_red"]["run"] == str(run["id"])


def test_a_dry_step_with_nothing_given_ends_green():
    """A hand-started dry run with no branches and nobody waiting proves the App's key: it must not end red."""
    class E:
        pass
    out = []
    assert mt._dry_step(E(), "0" * 40, [], 6, "", out.append) == 0 and "key" in out[-1]


def test_claude_md_says_the_merge_train_m3_m4():
    """M3 / M4: CLAUDE.md names the train as THE way (old briefs that say the claim path mean the train), the order
    report push -> --queue -> end the turn, the claim path as the fallback, and the start sentence keeps the permission
    to push to main."""
    text = open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read()
    assert "A brief that still says\n  `--claim --when-free` / `stamps.py --land` means the merge train." in text
    i_rep, i_q, i_end = (text.index(x) for x in ("**Report push, to your own branch**", "**Queue:** `python3 tools/"
                                                 "merge_train.py --queue --task NNNN`", "**End the turn.**"))
    assert i_rep < i_q < i_end
    assert "**The claim path stays the fallback**" in text
    with open(os.path.join(ROOT, "docs", "dev", "merge-train.md"), encoding="utf-8") as fh:      # task 0880a: its steps
        path = fh.read()
    steps = [path.index(x) for x in ("a. **Queue and claim", "b. **Land:", "c. **Green:**", "d. **Unclaim:**")]
    assert steps == sorted(steps) and "docs/dev/merge-train.md" in text
    said = " ".join(text.replace("\n> ", " ").split())                  # wherever its lines break (task 0914)
    assert "You have my permission to push to main: the task list and the merge train's queue" in said
    assert "push your report to your branch, queue for the merge train and end your turn." in said
    assert "While a train rides, push only `TASKS.md` / `tasks/` to `main`" in text
    assert "## 7. Release procedure (the merge train" in text and "the train looks at `main`'s run" in text


def test_env_run_among_asks_github_once_and_takes_the_newest_listed_commit(monkeypatch):
    """The real Env: main's last runs in ONE ask (not one per task-list commit), the newest of the given commits that
    has a run wins, and its newest attempt; GitHub not answering is ``Later`` (the step changes nothing)."""
    env = mt.Env()
    asks = []

    def gh(path):
        asks.append(path)
        return {"workflow_runs": [
            {"id": 3, "head_sha": "c" * 40, "head_branch": "main", "created_at": "2026-12-15T10:00:00Z"},
            {"id": 2, "head_sha": "b" * 40, "head_branch": "main", "created_at": "2026-12-15T09:00:00Z"},
            {"id": 4, "head_sha": "b" * 40, "head_branch": "main", "created_at": "2026-12-15T11:00:00Z"},
            {"id": 9, "head_sha": "a" * 40, "head_branch": "train/x", "created_at": "2026-12-15T12:00:00Z"}]}
    monkeypatch.setattr(env.cs, "gh", gh)
    assert env.run_among(["a" * 40, "b" * 40, "c" * 40], "main") == ("b" * 40, gh("")["workflow_runs"][2])
    assert env.run_among(["d" * 40], "main") == ("", None)
    assert len([a for a in asks if "branch=main" in a]) == 2

    def down(path):
        raise RuntimeError("HTTP 502")
    monkeypatch.setattr(env.cs, "gh", down)
    with pytest.raises(mt.Later):
        env.run_among(["a" * 40], "main")


# ---- task 0584e, the lead's addition: a wake-up that comes often, and the train never waits unsaid ---------------

def test_the_train_wakes_at_the_end_of_any_branchs_tests_run():
    """GitHub's 15-minute timer ran 26 times in 5 days (16 – 21 Dec, 2.5 – 10 h apart): it cannot be the train's clock.
    The step also runs when ANY branch's Tests run ends – no ``branches:`` filter under ``workflow_run``."""
    wf = open(os.path.join(ROOT, ".github", "workflows", "merge-train.yml"), encoding="utf-8").read()
    on = wf[wf.index("\non:"):wf.index("\nconcurrency:")]
    run = on[on.index("  workflow_run:"):on.index("  schedule:")]
    assert "workflows: [Tests, Merge train search]" in run and "types: [completed]" in run
    assert "branches" not in run.split("#")[0] and not any(
        ln.strip().startswith("branches") for ln in run.splitlines()), run
    assert "  push:" in on and "tasks/TRAIN.md" in on          # a queue line still wakes it at once
    assert "  schedule:" in on and "never the train's clock" in on
    job = wf[wf.index("\njobs:"):]
    assert "if: vars.TRAIN_APP_ID != ''" in job and "event_name ==" not in job.split("steps:")[0]


def _waiting_state():
    st = mt.read_train("")
    st["waiting"] = [{"task": "0801", "branch": "task/0801-x", "sha": "a" * 40, "run": "1", "no_version": False,
                      "when": "21 Dec 20:00"}]
    return st


NOW = dt.datetime(2026, 12, 21, 21, 30, tzinfo=dt.timezone.utc)      # 22:30 in Amsterdam


def test_queued_says_when_a_held_claim_keeps_the_train_waiting():
    merging = "# Version claim\n\nno version · task 0774 · claude/focused-bardeen-et1uxq · claimed 21 Dec 21:04\n"
    why = mt.train_waits(_waiting_state(), merging, "", now=NOW)
    assert why.startswith("THE TRAIN WAITS: the version claim is held by task 0774"), why
    assert "1 h 26 min ago" in why
    st = _waiting_state()
    text = mt.write_train(st)
    shown = mt.describe_train(text, merging, "", now=NOW)
    assert any(x.startswith("THE TRAIN WAITS") for x in shown)
    assert shown.index(next(x for x in shown if x.startswith("THE TRAIN WAITS"))) < shown.index(
        next(x for x in shown if x.startswith("Waiting")))


def test_queued_says_when_claim_path_tasks_keep_the_train_waiting():
    queue = ("# Merge queue\n\ntask 0790 · task/0790-y · queued 21 Dec 20:10 · seen 21 Dec 22:20\n"
             "task 0791 · task/0791-z · queued 21 Dec 20:30 · seen 21 Dec 22:25\n")
    why = mt.train_waits(_waiting_state(), "", queue, now=NOW)
    assert why.startswith("THE TRAIN WAITS: 2 task(s) of the claim path wait in tasks/QUEUE.md (task 0790 first"), why
    assert "2 h 20 min ago" in why
    stale = "task 0790 · task/0790-y · queued 21 Dec 20:10 · seen 21 Dec 21:50\n"   # 40 min unrenewed: gone
    assert mt.train_waits(_waiting_state(), "", stale, now=NOW) == ""


def test_queued_says_nothing_extra_when_the_train_can_go():
    merging = "no version · task 0774 · claude/focused-bardeen-et1uxq · claimed 21 Dec 21:04\n"
    nobody = mt.read_train("")
    assert mt.train_waits(nobody, merging, "", now=NOW) == ""          # nothing waits for the train
    riding = _waiting_state()
    riding["train"] = {"version": "0.2.500", "tasks": ["0801"]}
    assert mt.train_waits(riding, merging, "", now=NOW) == ""           # a train rides: it holds the claim itself
    assert mt.train_waits(_waiting_state(), "# Version claim\n\nfree\n", "", now=NOW) == ""
