"""Task 0792, the independent tester's file: attempts to get a WRONG merge through tools/shared_lists.py – written from
the brief (tasks/0792-train-settles-written-again-lists.md) by someone who did not write the code.

Small git repositories, no network, no Blender. The code of a small repository is ``fns/<id>.json`` (one function a
file, so git merges what does not touch the same function) and a small test tour read by the real
``tools/tour_versions.py``; ``tests/test_functions_split.py`` / ``tests/test_tour_split.py`` there write the dumps.
"""

import argparse
import datetime as dt
import json
import os
import random
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_precheck as pre  # noqa: E402
import merge_train as mt  # noqa: E402
import shared_lists as sl  # noqa: E402
import stamps  # noqa: E402

DAY = dt.date(2026, 12, 21)
Q, F = "tests/data/guide_questions.json", "tests/data/functions_dump.json"
T, W = "tests/data/tour_dump_0585d3.json", "docs/SEARCH-WORDS.md"
FIELDS, TIMES = "tests/data/compat/fields.json", "tools/ci_layout_times.json"

# ``"common": true`` = in every task workspace, as core/functions works its lists out
FN_WRITER = '''import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fns = [json.load(open(os.path.join(R, "fns", n))) for n in sorted(os.listdir(os.path.join(R, "fns")))]
ws = open(os.path.join(R, "ws.txt")).read().split()
tw = {w: sorted(f["id"] for f in fns if f.get("common") or w in f.get("ws", [])) for w in ws}
if "--write" in sys.argv:
    with open(os.path.join(R, "tests/data/functions_dump.json"), "w") as fh:
        json.dump({"task_workspaces": tw, "functions": fns}, fh, indent=0)
'''
TOUR_WRITER = f'''import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, {os.path.join(ROOT, "tools")!r})
import tour_versions as tv
if "--write" in sys.argv:
    p = tv.parse(tv.tour_files.sources(os.path.join(R, tv.TOUR)))
    d = {{"sets": [{{"id": k, "title": s["title"], "models": s["models"]}} for k, s in p["sets"].items()],
         "stops": [{{"number": i + 1, "id": x["id"], "set": x["set"]}} for i, x in
                   enumerate(tv.tour_files.read(tv.tour_files.sources(os.path.join(R, tv.TOUR)))["stops"])],
         "fingerprints": tv.current(R), "readers": {{}}}}
    with open(os.path.join(R, "tests/data/tour_dump_0585d3.json"), "w") as fh:
        json.dump(d, fh, indent=1)
'''
TOUR = '''def tour_set(*a, **k):
    return lambda f: f
def stop(*a, **k):
    pass
def _boom(b):
    return b.add(1)
'''


def tour_file(sid, body="b.add(1)", model="crane.step", stops=(), order=10):
    return (f'from ..tour import tour_set, stop, _boom\n\n@tour_set("{sid}", "{sid}", "{model}", added="0.2.1", '
            f'order={order})\ndef build_{sid}(b):\n    {body}\n\n'
            + "".join(f'\nstop("{s}", 1, "{sid}", "{s}", "See.", since="0.2.1", order={order + i})\n'
                      for i, s in enumerate(stops)))


def fn(i, title=None, **k):
    return json.dumps(dict({"id": i, "title": title or i}, **k)) + "\n"


def questions(rows):
    return "[\n" + ",\n".join(f" {json.dumps(list(r))}" for r in rows) + "\n]\n"


def words(*rows):
    return "Words\n\n| people type | it means |\n| --- | --- |\n" + "".join(f"| {r} |\n" for r in rows)


BASE_Q = [("hose", ["hoses"]), ("fade", ["fade"]), ("clash", ["clash"]), ("sea", ["sea"])]
S = "fresing_render/blender/tour_sets/"


def git(cwd, *a, check=True, env=None):
    r = subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stdout}{r.stderr}")
    return r.stdout.strip()


class Repo:
    """origin (bare) and a clone; ``commit`` writes the dumps again as a worker does (``dumps=False``: does not)."""

    def __init__(self, tmp, files=None):
        self.r = str(tmp / "r")
        git(tmp, "init", "-q", "--bare", "-b", "main", str(tmp / "o.git"))
        git(tmp, "clone", "-q", str(tmp / "o.git"), self.r)
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            git(self.r, "config", k, v)
        git(self.r, "checkout", "-q", "-b", "main")
        base = {stamps.INIT: '__version__ = "0.2.1"\n', stamps.MANIFEST: 'version = "0.2.1"\n',
                stamps.CHANGELOG: "# Changelog\n\n## 0.2.1 – 1 Dec 2026 – Old (task 0001)\n\n- old\n",
                "tests/test_functions_split.py": FN_WRITER, "tests/test_tour_split.py": TOUR_WRITER,
                "ws.txt": "sales\n", stamps.TOUR_PY: TOUR, S + "crane.py": tour_file("crane", stops=["joint"]),
                "fresing_render/data/crane.step": "v1\n", Q: questions(BASE_Q),
                "TASKS.md": "tasks\n", "other.py": "x = 1\n",
                ".gitattributes": "".join(f"{x.path} merge=frcounts\n" for x in sl.ROWS)}
        base.update({f"fns/{i}.json": fn(i) for i in "abcdef"})
        base.update(files or {})
        for k, v in base.items():
            self.put(k, v)
        stamps.write_record(self.r)
        self.commit({}, "main")
        git(self.r, "push", "-q", "origin", "main")

    def put(self, rel, text):
        p = os.path.join(self.r, rel)
        if text is None:
            os.remove(p)
            return
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)

    def get(self, rel, ref=None):
        if ref:
            return git(self.r, "show", f"{ref}:{rel}")
        with open(os.path.join(self.r, rel), encoding="utf-8") as fh:
            return fh.read()

    def commit(self, files, msg="work", dumps=True, env=None):
        for k, v in files.items():
            if v is not None or os.path.exists(os.path.join(self.r, k)):
                self.put(k, v)
        if dumps:
            self.write_dumps()
        git(self.r, "add", "-A")
        git(self.r, "commit", "-q", "--allow-empty", "-m", msg, env=env)
        return git(self.r, "rev-parse", "HEAD")

    def write_dumps(self):
        for n in ("functions", "tour"):
            subprocess.run([sys.executable, f"tests/test_{n}_split.py", "--write"], cwd=self.r, check=True)

    def branch(self, name, files, at="origin/main", **k):
        git(self.r, "checkout", "-q", "-B", name, at)
        return self.commit(files, name, **k)

    def main(self, files, **k):
        git(self.r, "checkout", "-q", "main")
        for rel, text in files.items():
            self.put(rel, text)
        stamps.write_record(self.r)                                     # main's own record is up to date, as a release's
        sha = self.commit(files, "main moves", **k)
        git(self.r, "push", "-q", "origin", "main")
        return sha

    def merge(self, ref, msg="merge", env=None):
        git(self.r, "merge", "--no-ff", "-m", msg, ref, check=False, env=env)

    def build(self, *tasks, version="0.2.2"):
        """tasks: (number, sha) -> build()'s answer on a detached origin/main."""
        main = git(self.r, "rev-parse", "origin/main")
        git(self.r, "checkout", "-q", "--detach", main)
        entries = [dict(task=t, branch=f"task/{t}-x", sha=s, run="1", no_version=True, when="21 Dec 01:00")
                   for t, s in tasks]
        return mt.build(main, entries, lambda: version, DAY, self.r)

    def land(self, **k):
        return stamps.land(argparse.Namespace(version="no version", task="0900", trailer=[], no_push=True, **k),
                           root=self.r)

    def clean(self):
        return (git(self.r, "status", "--porcelain", "--untracked-files=no") == ""
                and not os.path.exists(os.path.join(self.r, ".git", "MERGE_HEAD")))

    def questions(self, ref=None):
        return dict(json.loads(self.get(Q, ref)))

    def functions(self, ref=None):
        return {f["id"]: f["title"] for f in json.loads(self.get(F, ref))["functions"]}


@pytest.fixture(autouse=True)
def _no_blender(monkeypatch):
    monkeypatch.setattr(sl, "python_for", lambda blender: sys.executable)


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


# ================================================================ held: the train, any order, against an oracle

def _merge3(base, ours, theirs):
    """The oracle: record by record; None = a real conflict."""
    out = {}
    for k in {*base, *ours, *theirs}:
        b, o, t = base.get(k), ours.get(k), theirs.get(k)
        if o == t or t == b:
            v = o
        elif o == b:
            v = t
        else:
            return None
        if v is not None:
            out[k] = v
    return out


@pytest.mark.parametrize("seed", range(int(os.environ.get("BREAKER_SEED", 0)),
                                       int(os.environ.get("BREAKER_SEED", 0)) + int(os.environ.get("BREAKER_N", 6))))
def test_trains_of_two_to_four_tasks_hold_what_every_side_asks_for(repo, seed):
    """Random adds, changes and removals of functions (code + dump) and questions (rows), tasks forked from an older or
    the newest main, any order: what comes out is what the records say, a conflict keeps only that task out."""
    rnd = random.Random(seed)
    ids = list("abcdef") + ["n1", "n2", "n3"]

    def edit(fns, qs):
        fns, qs = dict(fns), dict(qs)
        for _ in range(rnd.randint(1, 3)):
            for d, names, new in ((fns, ids, lambda: rnd.choice("XYZ")),
                                  (qs, [q for q, _ in BASE_Q] + ["q1", "q2"], lambda: rnd.choice("XYZ"))):
                k = rnd.choice(names)
                if k in d and rnd.random() < .4 and len(d) > 2:
                    del d[k]
                else:
                    d[k] = new()
        return fns, qs

    def files(old, new):
        out = {f"fns/{k}.json": fn(k, new[0][k]) if k in new[0] else None for k in {*old[0], *new[0]}
               if old[0].get(k) != new[0].get(k)}
        order = list(new[1])
        rnd.shuffle(order)                                          # reordered, too
        return dict(out, **{Q: questions([(k, [new[1][k]]) for k in order])})

    state = ({i: i for i in "abcdef"}, {q: a[0] for q, a in BASE_Q})
    mains = [(git(repo.r, "rev-parse", "main"), state)]
    for _ in range(2):
        new = edit(*mains[-1][1])
        mains.append((repo.main(files(mains[-1][1], new)), new))
    tasks = []
    for n in range(rnd.randint(2, 4)):
        at, fork = rnd.choice(mains)
        new = edit(*fork)
        tasks.append((f"060{n + 1}", repo.branch(f"t{n}", files(fork, new), at=at), fork, new))
    now, want, out = mains[-1][1], [], []
    for t, _, fork, new in tasks:
        got = tuple(_merge3(fork[i], now[i], new[i]) for i in (0, 1))
        if None in got:
            alone = [_merge3(fork[i], mains[-1][1][i], new[i]) for i in (0, 1)]
            out.append((t, "back" if None in alone else "wait"))
        else:
            now = got
            want.append(t)
    got = repo.build(*[(t, sha) for t, sha, *_ in tasks])
    assert got["merged"] == want
    assert sorted([(t, "back") for t in got["back"]] + [(t, "wait") for t in got["wait"]]) == sorted(out)
    if want:
        assert repo.functions(got["head"]) == now[0]
        assert {k: v[0] for k, v in repo.questions(got["head"]).items()} == now[1]
        assert repo.clean()


def test_a_function_taken_out_by_the_second_task_stays_out_after_the_third(repo):
    one = repo.branch("t1", {"fns/n1.json": fn("n1")})
    two = repo.branch("t2", {"fns/c.json": None, "fns/n2.json": fn("n2")})
    three = repo.branch("t3", {"fns/n3.json": fn("n3")})
    for order in ((one, two, three), (three, one, two), (two, three, one)):
        got = repo.build(*[(f"060{i}", s) for i, s in enumerate(order)])
        assert len(got["merged"]) == 3 and set(repo.functions(got["head"])) == {*"abdef", "n1", "n2", "n3"}


def test_a_merge_that_drops_a_function_never_leaves_the_train(repo, monkeypatch):
    """The central case: the merged code lost n2, the dump written from it agrees."""
    one, two = repo.branch("t1", {"fns/n1.json": fn("n1")}), repo.branch("t2", {"fns/n2.json": fn("n2")})
    real = mt.recount

    def lossy(cwd, *a):
        p = os.path.join(cwd, "fns/n2.json")
        if os.path.exists(p):
            os.remove(p)
            git(cwd, "commit", "-qam", "lost", "--amend")
        return real(cwd, *a)
    monkeypatch.setattr(mt, "recount", lossy)
    with pytest.raises(mt.TrainError) as e:
        repo.build(("0601", one), ("0602", two))
    assert "function n2 is lost" in str(e.value) and e.value.tasks == ["0602"]


# ================================================================ hand-made merges: --settle and --land

def two_sides(repo, main, own):
    """main moves by ``main``, the branch 0900 did ``own`` before that; stands on the branch."""
    own_sha = repo.branch("task/0900-x", own)
    repo.main(main)
    git(repo.r, "checkout", "-q", "task/0900-x")
    return own_sha


def test_a_lost_function_is_seen_by_settle_and_by_land(repo, capsys):
    """Held: the code conflict settled by hand loses main's function; --settle names it, and --land does again."""
    two_sides(repo, {"fns/n1.json": fn("n1"), "other.py": "x = 2\n"}, {"fns/n2.json": fn("n2"), "other.py": "x = 3\n"})
    repo.merge("origin/main")
    repo.put("other.py", "x = 4\n")
    os.remove(os.path.join(repo.r, "fns/n1.json"))
    git(repo.r, "add", "-A")
    said = []
    assert mt.settle(repo.r, said.append) == 1 and "function n1 is lost" in said[-1]
    git(repo.r, "commit", "-qm", "merged by hand")
    assert repo.land() == 2 and "function n1 is lost" in capsys.readouterr().out
    assert repo.clean()


def test_a_question_lost_beside_a_settled_real_conflict_is_named(repo, capsys):
    """One question is a real conflict (main took it out, the branch changed it): the person settles it – and loses
    main's new question from the same file. Somebody has to say so."""
    q = dict(BASE_Q)
    two_sides(repo, {Q: questions([(k, v) for k, v in q.items() if k != "fade"] + [("from main", ["m"])])},
              {Q: questions([(k, ["fade2"] if k == "fade" else v) for k, v in q.items()])})
    mt.install_driver(repo.r)
    repo.merge("origin/main")
    assert Q in git(repo.r, "diff", "--name-only", "--diff-filter=U")
    repo.put(Q, questions([(k, ["fade2"] if k == "fade" else v) for k, v in q.items()]))        # "from main" forgotten
    git(repo.r, "add", Q)
    said = []
    code = mt.settle(repo.r, said.append)
    git(repo.r, "commit", "-qm", "merged by hand")
    landed = repo.land()
    assert (code, landed) != (0, 0), "neither --settle nor --land said that 'from main' is lost"
    assert "from main" in " ".join(said) + capsys.readouterr().out


def test_a_function_lost_beside_a_settled_real_conflict_is_named(repo, capsys):
    """The same with a written list: main took function a out, the branch changed it; settling that, n1 gets lost."""
    two_sides(repo, {"fns/a.json": None, "fns/n1.json": fn("n1")}, {"fns/a.json": fn("a", "Better")})
    repo.merge("origin/main")
    repo.put("fns/a.json", fn("a", "Better"))
    os.remove(os.path.join(repo.r, "fns/n1.json"))
    repo.write_dumps()
    git(repo.r, "add", "-A")
    said = []
    code = mt.settle(repo.r, said.append)
    git(repo.r, "commit", "-qm", "merged by hand", check=False)
    landed = repo.land()
    assert (code, landed) != (0, 0), "neither --settle nor --land said that function n1 is lost"
    assert "n1" in " ".join(said) + capsys.readouterr().out


def test_a_settled_real_conflict_can_be_landed(repo, capsys):
    """Both changed one question's places; the person takes one of the two answers. --land accepts the decision."""
    two = lambda a: questions([(k, a if k == "fade" else v) for k, v in BASE_Q])
    two_sides(repo, {Q: two(["main"])}, {Q: two(["mine"])})
    assert repo.land() == 4                                             # a real conflict: the person's
    repo.put(Q, two(["mine"]))
    git(repo.r, "add", Q)
    assert mt.settle(repo.r, lambda *_: None) == 0
    git(repo.r, "commit", "-qm", "settled by hand")
    assert repo.land() == 0, capsys.readouterr().out


def test_settle_keeps_a_hand_made_settlement(repo):
    """No driver in the clone: git stops in the questions, the person settles them (two wordings of one question: main's
    stays, the own one goes), stages the file and runs --settle for the dumps: the file stays the person's."""
    two_sides(repo, {Q: questions(BASE_Q + [("how do I fix a hose", ["hoses"])]), "fns/n1.json": fn("n1")},
              {Q: questions(BASE_Q + [("how to fix a hose", ["hoses"])]), "fns/n2.json": fn("n2")})
    repo.merge("origin/main")
    assert Q in git(repo.r, "diff", "--name-only", "--diff-filter=U")
    mine = questions(BASE_Q + [("how do I fix a hose", ["hoses"])])
    repo.put(Q, mine)
    git(repo.r, "add", Q)
    mt.settle(repo.r, lambda *_: None)
    assert repo.get(Q) == mine


def test_settle_twice_gives_the_same(repo):
    two_sides(repo, {Q: questions(BASE_Q + [("m", ["m"])]), "fns/n1.json": fn("n1")},
              {Q: questions(BASE_Q + [("o", ["o"])]), "fns/n2.json": fn("n2")})
    repo.merge("origin/main")
    assert mt.settle(repo.r, lambda *_: None) == 0
    first = git(repo.r, "write-tree")
    assert mt.settle(repo.r, lambda *_: None) == 0 and git(repo.r, "write-tree") == first
    assert {"m", "o"} <= set(repo.questions()) and {"n1", "n2"} <= set(repo.functions())
    git(repo.r, "commit", "-qm", "m")
    assert repo.land() == 0 and repo.clean()


def test_settle_with_nothing_to_settle_does_not_stage_a_persons_other_edits(repo):
    """``git add -u --`` without a path stages everything."""
    two_sides(repo, {"other.py": "x = 2\n"}, {"other.py": "x = 3\n"})
    repo.merge("origin/main")
    repo.put("other.py", "x = 4\n")
    git(repo.r, "add", "other.py")
    repo.put("TASKS.md", "half written\n")                              # not staged: not meant for this merge
    assert mt.settle(repo.r, lambda *_: None) == 0
    assert "TASKS.md" in git(repo.r, "diff", "--name-only")


def test_land_compares_a_hand_made_merge_with_a_commit_on_top(repo, capsys):
    """The person merged main by hand, lost main's question, committed – and committed a small thing after it."""
    two_sides(repo, {Q: questions(BASE_Q + [("m", ["m"])])}, {Q: questions(BASE_Q + [("o", ["o"])])})
    repo.merge("origin/main")
    repo.put(Q, questions(BASE_Q + [("o", ["o"])]))
    git(repo.r, "add", Q)
    git(repo.r, "commit", "-qm", "merged by hand")
    repo.commit({"other.py": "x = 5\n"}, "a small fix")
    assert repo.land() != 0, "landed without a word although main's question 'm' is lost: " + capsys.readouterr().out


def test_left_out_on_purpose_is_said_once_with_as_merged(repo, capsys):
    """By the author: two wordings of one question, the person keeps main's. --land and --queue name the other one,
    --as-merged goes on; a row taken out in a later commit needs no word."""
    two_sides(repo, {Q: questions(BASE_Q + [("how do I", ["x"])])}, {Q: questions(BASE_Q + [("how to", ["x"])])})
    repo.merge("origin/main")
    repo.put(Q, questions(BASE_Q + [("how do I", ["x"])]))
    git(repo.r, "add", Q)
    git(repo.r, "commit", "-qm", "merged by hand")
    assert repo.land() == 2 and "'how to' is lost" in capsys.readouterr().out
    assert sl.lost_by_hand(repo.r, "HEAD", "origin/main") == [f"{Q}: guide question 'how to' is lost"]
    assert repo.land(as_merged=True) == 0 and "on purpose" in capsys.readouterr().out
    repo.commit({Q: questions(BASE_Q)}, "the other one goes too")
    assert sl.lost_by_hand(repo.r, "HEAD", "origin/main") == [f"{Q}: guide question 'how to' is lost"]


def test_land_refuses_and_leaves_no_half_merge(repo, capsys):
    """Held: git merges cleanly, the list does not (both added one question with other places, far apart; no driver)."""
    git(repo.r, "rm", "-q", ".gitattributes")
    git(repo.r, "commit", "-qm", "no driver")
    git(repo.r, "push", "-q", "origin", "main")
    own = two_sides(repo, {Q: questions([("new", ["m"])] + BASE_Q)}, {Q: questions(BASE_Q + [("new", ["o"])])})
    assert repo.land() == 4 and "new" in capsys.readouterr().out
    assert repo.clean() and git(repo.r, "rev-parse", "HEAD") == own


# ================================================================ several merge bases (a task built on another task)

@pytest.mark.parametrize("late", ["main", "task"])
@pytest.mark.parametrize("way", ["land", "train", "driver"])
def test_a_question_main_took_out_does_not_come_back_with_two_merge_bases(repo, late, way):
    """Task 0602 is built on 0601 and merged main (m1, with the question "gone"). 0601 lands, then main takes "gone"
    out – and the question 0601 brought. git's own merge keeps both out: nothing on 0602 touched them."""
    when = lambda h: {"GIT_AUTHOR_DATE": f"2026-12-20T{h:02}:00:00Z", "GIT_COMMITTER_DATE": f"2026-12-20T{h:02}:00:00Z"}
    one = repo.branch("t1", {Q: questions(BASE_Q + [("by 0601", ["x"])]), "other.py": "x = 2\n"},
                      env=when(1 if late == "main" else 9))
    m1 = repo.main({Q: questions([("gone", ["g"])] + BASE_Q)}, env=when(5))
    mt.install_driver(repo.r)
    git(repo.r, "checkout", "-q", "-B", "task/0900-x", one)
    repo.merge(m1)
    two = repo.commit({"fns/n2.json": fn("n2"), Q: questions([("gone", ["g"])] + BASE_Q + [("by 0601", ["x"]),
                                                                                      ("by 0602", ["y"])])})
    git(repo.r, "checkout", "-q", "main")
    repo.merge(one)
    repo.main({Q: questions(BASE_Q)})
    assert len(git(repo.r, "merge-base", "--all", "main", two).split()) == 2
    git(repo.r, "checkout", "-q", "task/0900-x")
    ref = "HEAD"
    if way == "land":
        assert repo.land() == 0
    elif way == "train":
        got = repo.build(("0602", two))
        assert got["merged"] == ["0602"], got
        ref = got["head"]
    else:
        repo.merge("origin/main")
    assert set(repo.questions(ref)) == {q for q, _ in BASE_Q} | {"by 0602"}


# ================================================================ false alarms: values worked out from both sides' code

NEWS = {"changes/0601.md": "# News\n\n- something\n"}


def test_a_new_tour_set_on_a_model_main_made_better(repo):
    """The task adds a set on crane.step, main has a better crane.step meanwhile. A set's fingerprint holds its models'
    hashes, so the merged code gives a new set a fingerprint no side has – and nothing is wrong."""
    task = repo.branch("t", {S + "pond.py": tour_file("pond", stops=["pond1"], order=50), **NEWS})
    repo.main({"fresing_render/data/crane.step": "v2\n"})
    got = repo.build(("0601", task))                                     # today: TrainError, 0601 sent back
    assert got["merged"] == ["0601"] and "pond1" in repo.get(T, got["head"])


def test_a_helper_one_task_makes_a_sets_own_and_another_changes(repo):
    """_boom is used by the sets crane and pond (shared: in no fingerprint). Task 1 takes it out of pond: it is crane's
    own now. Task 2 makes _boom better. Merged: crane's fingerprint holds task 2's _boom."""
    repo.main({S + "crane.py": tour_file("crane", "_boom(b)", stops=["joint"]),
               S + "pond.py": tour_file("pond", "_boom(b)", order=50)})
    one = repo.branch("t1", {S + "pond.py": tour_file("pond", "b.add(3)", order=50), **NEWS})
    two = repo.branch("t2", {stamps.TOUR_PY: TOUR.replace("b.add(1)", "b.add(2)"),
                             S + "mill.py": tour_file("mill", order=70)})
    got = repo.build(("0601", one), ("0602", two))
    assert got["merged"] == ["0601", "0602"]


def test_the_dump_is_written_again_when_only_one_side_changed_it(repo):
    """As above, but task 2 changes only _boom: its dump is main's. The merged code's dump is a third one – the train
    has to write it, or its own test (tests/test_tour_split.py) turns the whole train red."""
    repo.main({S + "crane.py": tour_file("crane", "_boom(b)", stops=["joint"]),
               S + "pond.py": tour_file("pond", "_boom(b)", order=50)})
    one = repo.branch("t1", {S + "pond.py": tour_file("pond", "b.add(3)", order=50), **NEWS})
    two = repo.branch("t2", {stamps.TOUR_PY: TOUR.replace("b.add(1)", "b.add(2)")})
    got = repo.build(("0601", one), ("0602", two))
    git(repo.r, "checkout", "-q", "--detach", got["head"])
    fps = lambda: {k: v["fp"] for k, v in json.loads(repo.get(T))["fingerprints"].items()}
    had = fps()
    repo.write_dumps()
    assert fps() == had


def test_a_new_workspace_and_a_new_common_function(repo):
    """Task 1 adds a task workspace, task 2 a function that is in every task workspace (``common=True``): merged, the
    new workspace lists it too, which neither side's dump says."""
    one = repo.branch("t1", {"ws.txt": "sales\nwelding\n"})
    two = repo.branch("t2", {"fns/n2.json": fn("n2", common=True)})
    got = repo.build(("0601", one), ("0602", two))
    assert got["merged"] == ["0601", "0602"]


def test_a_stop_taken_out_while_a_better_model_changes_its_set(repo):
    """main takes the set pond out; the task made pond's model better (also used by crane): no code conflict, the dump's
    record 'code of tour set pond' was taken out here and changed there."""
    repo.main({S + "pond.py": tour_file("pond", stops=["pond1"], order=50)})
    task = repo.branch("t", {"fresing_render/data/crane.step": "v2\n", **NEWS})
    repo.main({S + "pond.py": None})
    got = repo.build(("0601", task))
    assert got["merged"] == ["0601"], got["back"]


def test_one_stop_id_brought_by_two_tasks_never_leaves_the_train(repo):
    """Two sets, two files, one stop id: git merges it cleanly."""
    one = repo.branch("t1", {S + "pond.py": tour_file("pond", stops=["twin"], order=50), **NEWS})
    two = repo.branch("t2", {S + "mill.py": tour_file("mill", stops=["twin"], order=70)})
    with pytest.raises(mt.TrainError) as e:
        repo.build(("0601", one), ("0602", two))
    assert "twin" in str(e.value)


# ================================================================ rows

def _times(value, hist):
    return json.dumps({"real_app": {"a": value}, "_history": {"real_app": {"a": hist}}})


def test_a_recorded_time_is_the_slowest_of_its_merged_history():
    """The recorder's rule: the planner's number = the slowest of the kept values. Ours recorded 9 s (20 falls out of the
    last three: 15), theirs 20 s again (the number stays 20). Merged: the history says 20, the number 15 – too low."""
    got = json.loads(sl.merge_times(_times(20, [20, 15, 10]), _times(15, [15, 10, 9]), _times(20, [15, 10, 20])))
    assert got["real_app"]["a"] == max(got["_history"]["real_app"]["a"])


def test_two_tasks_add_words_for_a_place_that_had_no_row():
    """merge_words keeps both sides' words; the check calls the same thing a conflict, so the driver gives up."""
    base = words("arrow | #labels")
    ours, theirs = words("arrow | #labels", "pond | #water"), words("arrow | #labels", "lake | #water")
    assert sl.merge_words(base, ours, theirs) == words("arrow | #labels", "pond, lake | #water")
    assert sl.settle_rows(W, base, ours, theirs) is not None


def test_a_row_of_words_both_sides_took_out_one_of_two_does_not_come_back():
    """Two rows mean #props: ours takes the first out, theirs the second. Rows are counted by place, so theirs' second
    row moves up into the first's place and comes back."""
    base = words("man | #props", "crate | #props", "arrow | #labels")
    got = sl.settle_rows(W, base, words("crate | #props", "arrow | #labels"), words("man | #props", "arrow | #labels"))
    assert got is None or not ("man" in got or "crate" in got), got


def test_a_saved_field_listed_twice_does_not_pass():
    """A hand-settled fields.json with one field in it twice: JSON readers take the last one without a word."""
    doc = lambda body: '{"fields": {' + body + '}, "keys": {}, "note": ""}'
    a, n = '"a": {"kind": "choice"}', '"n": {"kind": "choice"}'
    twice = doc(a + ', "n": {"kind": "derived"}, ' + n)
    assert sl.check_merge(FIELDS, doc(a), doc(a + ", " + n), doc(a), twice)


def test_words_changed_and_reordered_survive():
    base = words("a, b, c | #x", "d | #y")
    got = sl.settle_rows(W, base, words("d | #y", "c, b | #x"), words("a, b, c, e | #x", "d, f | #y", "g | #z"))
    assert sl.word_records(got) == sl.word_records(words("c, b, e | #x", "d, f | #y", "g | #z"))


def _tour(stops, sets=("s",)):
    return json.dumps({"sets": [{"id": s} for s in sets], "readers": {}, "fingerprints": {},
                       "stops": [{"number": i + 1, "id": s, "set": "s"} for i, s in enumerate(stops)]})


def test_a_lost_reordering_of_the_stops_is_seen():
    """Ours put stop c first (order=), theirs added d; the merged code has the old order: ours' change is lost."""
    said = sl.check_merge(T, _tour("abc"), _tour("cab"), _tour("abcd"), _tour("abcd"))
    assert said and sl.check_merge(T, _tour("abc"), _tour("cab"), _tour("abcd"), _tour("cabd")) == []


@pytest.mark.parametrize("path, text", [(Q, ""), (Q, "[]\n"), (Q, "[\n]\n"), (Q, '{"a": 1}'), (Q, "[\n [1, 2, 3]\n]\n"),
                                        (Q, '[\n [["x"], ["y"]]\n]\n'), (W, ""), (W, "| --- | --- |\n| a |\n"),
                                        (FIELDS, "[]"), (FIELDS, "{}"), (TIMES, "[1]"), (TIMES, "null"), (T, "{}"), (F, "3"),
                                        (Q, "<<<<<<< ours\n"), (TIMES, '{"a": {"b": null}}')])
def test_odd_texts_are_a_conflict_or_a_line_never_a_traceback(path, text):
    good = open(os.path.join(ROOT, path), encoding="utf-8").read()
    for three in ((good, text, good), (good, good, text), (text, good, good), (good, text, text + " ")):
        assert isinstance(sl.check_merge(path, *three, good), list)
        if sl.BY_PATH[path].merge:
            assert sl.settle_rows(path, *three) is None or isinstance(sl.settle_rows(path, *three), str)


def test_a_file_that_is_no_utf8_is_a_conflict_not_a_traceback(repo):
    task = repo.branch("t", {Q: questions(BASE_Q + [("t", ["t"])])})
    git(repo.r, "checkout", "-q", "main")
    with open(os.path.join(repo.r, Q), "wb") as fh:
        fh.write(questions(BASE_Q + [("m", ["m"])]).replace("m", "\xe9").encode("latin-1"))
    git(repo.r, "commit", "-qam", "latin-1")
    git(repo.r, "push", "-q", "origin", "main")
    assert repo.build(("0601", task))["merged"] == []


def test_a_command_that_prints_odd_bytes_is_no_traceback(repo):
    lists = sl.Expected(repo.r)
    lists.want[F] = {}
    repo.put("tests/test_functions_split.py", "import sys\nsys.stdout.buffer.write(b'\\xff\\xfe')\nsys.exit(3)\n")
    assert "could not be written again" in lists.write_again()[0]


# ================================================================ the precheck

@pytest.fixture
def judge(repo, monkeypatch):
    """catchup_decision on the small repository: G is proven, the lane plan is not asked."""
    import ci_groups
    monkeypatch.setattr(pre, "ROOT", repo.r)
    monkeypatch.setattr(pre, "proven_state", lambda c, api: ("proven", "run 1"))
    monkeypatch.setattr(ci_groups, "catchup_plan", lambda main, own, root: {"full": False, "why": [], "own": own})
    return lambda sha="HEAD": pre.catchup_decision("push", "refs/heads/task/0900-x", git(repo.r, "rev-parse", sha), "m")


def only_g(repo, monkeypatch, g):
    monkeypatch.setattr(pre, "proven_state", lambda c, api: ("proven", "run 1") if c == g else ("none", "no run"))


def test_precheck_a_settled_merge_is_a_catch_up_and_a_lossy_or_changed_one_is_not(repo, judge, monkeypatch):
    g = two_sides(repo, {Q: questions(BASE_Q + [("m", ["m"])]), "fns/n1.json": fn("n1")},
                  {Q: questions(BASE_Q + [("o", ["o"])]), "fns/n2.json": fn("n2")})
    only_g(repo, monkeypatch, g)
    assert repo.land() == 0
    plan, why, basis = judge()
    assert plan and basis == g, why
    assert "tests/test_functions_split.py" in plan["own"]
    good = git(repo.r, "rev-parse", "HEAD")
    for files in ({Q: questions(BASE_Q + [("o", ["o"])])},                       # main's question lost
                  {"fns/n1.json": None},                                        # main's function lost, dump written again
                  {"fns/n1.json": fn("n1", "Mine")},                            # changed
                  {"other.py": "x = 9\n"}):                                     # code beyond the merge
        git(repo.r, "checkout", "-q", "-B", "task/0900-x", good)
        repo.commit(files, "beyond")
        assert judge()[0] is None, files


def test_precheck_a_list_both_sides_deleted_is_no_loss(repo, judge, monkeypatch):
    repo.main({TIMES: json.dumps({"real_app": {"a": 1}}) + "\n"})
    g = two_sides(repo, {TIMES: None}, {TIMES: None, "fns/n2.json": fn("n2")})
    only_g(repo, monkeypatch, g)
    repo.merge("origin/main")
    plan, why, _ = judge()
    assert plan, why


def test_precheck_two_merge_bases_do_not_let_a_removed_question_back(repo, judge, monkeypatch):
    """--land's answer with two merge bases (the test above) is judged with the same one base: nobody notices."""
    one = repo.branch("t1", {Q: questions(BASE_Q + [("by 0601", ["x"])])})
    m1 = repo.main({Q: questions([("gone", ["g"])] + BASE_Q)})
    mt.install_driver(repo.r)
    git(repo.r, "checkout", "-q", "-B", "task/0900-x", one)
    repo.merge(m1)
    g = repo.commit({"fns/n2.json": fn("n2")})
    git(repo.r, "checkout", "-q", "main")
    repo.merge(one)
    repo.main({Q: questions(BASE_Q)})
    git(repo.r, "checkout", "-q", "task/0900-x")
    only_g(repo, monkeypatch, g)
    git(repo.r, "merge", "-q", "--no-edit", "origin/main")
    wrong = set(repo.questions()) - {q for q, _ in BASE_Q}
    assert not wrong
    assert judge()[0], judge()[1]                                       # git's right merge is a catch-up
    repo.commit({Q: questions([("gone", ["g"])] + BASE_Q + [("by 0601", ["x"])])}, "both back")
    assert judge()[0] is None                                           # and one that brought them back is not


# ================================================================ the job limit

def test_the_job_limit_is_one_line_not_a_flicker():
    bad = [bool(pre.layout_too_big(n)) for n in range(1, 700)]
    assert bad == sorted(bad) and True in bad and not bad[151]
    assert 170 <= bad.index(True) <= 190
