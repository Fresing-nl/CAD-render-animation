"""Task 0584c: the version written at merge time – tools/stamps.py on a small git repository."""

import datetime as dt
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import stamps as S  # noqa: E402
import ci_precheck as P  # noqa: E402
import tour_versions as TV  # noqa: E402

DAY = dt.date(2026, 12, 14)

FUNCS = '''from . import fn
fn(id="joints.rotate", order=10, title="Turn", family="motion", since="0.2.0", changed="0.2.224")
'''
LINES = '''from ..checks import line, F
@line("app.start", "App starts", "0.1.0", (F,), order=10)
def _a(ctx):
    pass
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

stop("joint", 1, HUB_SET, "Joint", "The boom turns.", since="0.2.47", order=10)
'''
CHANGELOG = "# Changelog\n\nHead text.\n\n## 0.2.10 – 1 Dec 2026 – Old (task 0001)\n\n- old line\n"


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as fh:
        return fh.read()


def set_version(root, v):
    write(root, S.INIT, f'"""x"""\n__version__ = "{v}"\n')
    write(root, S.MANIFEST, f'id = "fresing_render"\nversion = "{v}"\n')


@pytest.fixture
def repo(tmp_path):
    r = str(tmp_path / "r")
    os.makedirs(r)
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    set_version(r, "0.2.10")
    write(r, "fresing_render/core/functions/motion.py", FUNCS)
    write(r, "fresing_render/pccheck/lines/app.py", LINES)
    write(r, S.TOUR_PY, TOUR)
    write(r, "fresing_render/blender/tour_sets/crane.py", CRANE)
    write(r, S.CHANGELOG, CHANGELOG)
    S.write_record(r)
    git(r, "add", "-A")
    git(r, "commit", "-qm", "main 0.2.10")
    return r


def branch_work(r):
    """A branch: a new function, a new PC-check line, a new stop, the crane set changed, its What's new."""
    git(r, "checkout", "-qb", "task/0700-x")
    write(r, "fresing_render/core/functions/motion.py", FUNCS +
          'fn(id="joints.new", order=20, title="New", family="motion", since="next")\n')
    write(r, "fresing_render/pccheck/lines/app.py", LINES +
          '@line("app.new", "New line", "next", (F,), order=20)\ndef _b(ctx):\n    pass\n')
    write(r, "fresing_render/blender/tour_sets/crane.py", CRANE.replace("b.add(1)", "b.add(2)") +
          'stop("fresh", 1, HUB_SET, "Fresh", "New.", since="next", order=20)\n')
    write(r, "changes/0700.md", "# A new thing\n\n- **2 Structure**: it does a new thing.\n")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "work")


def main_moves(r, v="0.2.11"):
    git(r, "checkout", "-q", "main")
    set_version(r, v)
    write(r, S.CHANGELOG, read(r, S.CHANGELOG).replace("## 0.2.10", f"## {v} – 2 Dec 2026 – Other (task 0002)\n\n"
                                                         "- other\n\n## 0.2.10"))
    git(r, "commit", "-qam", f"main {v}")
    git(r, "checkout", "-q", "task/0700-x")
    git(r, "merge", "-q", "--no-edit", "main")


def land(r, v):
    return S.stamp(r, v, since_v=S.fork_version("HEAD", "main", cwd=r), main_ref="main", today=DAY, cwd=r)


def test_finds_every_kind_of_stamp():
    src = CRANE + LINES.replace("..checks", ".checks") + FUNCS
    st = S.find_stamps(src, "x.py", {"HUB_SET": "crane"})
    got = {(s.call, s.ident, s.word): s.value for s in st}
    assert got == {("tour_set", "crane", "added"): "0.2.47", ("stop", "joint", "since"): "0.2.47",
                   ("line", "app.start", "since"): "0.1.0", ("fn", "joints.rotate", "since"): "0.2.0",
                   ("fn", "joints.rotate", "changed"): "0.2.224"}


def test_the_repository_reads_cleanly():
    st = S.all_stamps(ROOT)
    keys = [(s.call, s.ident, s.word) for s in st]
    assert len(st) > 1000 and all(s.ident for s in st) and len(keys) == len(set(keys))


def test_land_writes_every_number(repo):
    branch_work(repo)
    main_moves(repo)
    assert len(S.next_problems(repo)) == 4                         # 3 stamps + the fragment
    out = land(repo, "0.2.12")
    assert S.version_of(read(repo, S.MANIFEST)) == "0.2.12" and '__version__ = "0.2.12"' in read(repo, S.INIT)
    assert 'since="0.2.12")' in read(repo, "fresing_render/core/functions/motion.py")
    assert '"app.new", "New line", "0.2.12"' in read(repo, "fresing_render/pccheck/lines/app.py")
    crane = read(repo, "fresing_render/blender/tour_sets/crane.py")
    assert 'added="0.2.47", changed="0.2.12", order=10)' in crane and 'since="0.2.12"' in crane
    assert 'since="0.2.47"' in crane                                # main's stamps stay
    assert out.sets == ["crane"] and out.changelog == "fragment" and out.stamps == 3
    cl = read(repo, S.CHANGELOG)
    assert cl.index("## 0.2.12 – 14 Dec 2026 – A new thing (task 0700)") < cl.index("## 0.2.11")
    assert not os.path.exists(os.path.join(repo, "changes/0700.md"))
    assert S.next_problems(repo) == []
    rec = TV.read_record(read(repo, TV.RECORD))
    assert rec["crane"]["changed"] == "0.2.12"
    problems, _ = TV.check(TV.current(repo), rec, TV.read_record(S.show("main", TV.RECORD, repo)),
                           version="0.2.12", raised=True)
    assert problems == []


def test_the_landed_push_is_stamps_only_for_the_catch_up(repo):
    """What the catch-up's precheck compares (beyond_merge): every code file differs from the merge by stamps only."""
    branch_work(repo)
    main_moves(repo)
    before = {f: read(repo, f) for f in ("fresing_render/core/functions/motion.py",
                                         "fresing_render/pccheck/lines/app.py",
                                         "fresing_render/blender/tour_sets/crane.py")}
    land(repo, "0.2.12")
    for f, old in before.items():
        assert P.stamps_only(old, read(repo, f), "0.2.12"), f
    assert P.is_doc_path("changes/0700.md")


def test_a_lost_claim_lands_again_with_the_new_number(repo):
    branch_work(repo)
    main_moves(repo)
    land(repo, "0.2.12")
    git(repo, "commit", "-qam", "land 0.2.12")
    main_moves(repo, "0.2.12")                                     # someone else got 0.2.12 meanwhile
    out = land(repo, "0.2.13")
    assert out.changelog == "renumbered" and out.stamps == 4      # the set's changed= too
    cl = read(repo, S.CHANGELOG)
    assert "## 0.2.13 – 14 Dec 2026 – A new thing (task 0700)" in cl and cl.count("## 0.2.12 ") == 1
    assert 'since="0.2.13")' in read(repo, "fresing_render/core/functions/motion.py")
    assert 'changed="0.2.13"' in read(repo, "fresing_render/blender/tour_sets/crane.py")


def test_a_branch_from_before_0584c_turns_its_guesses_into_next(repo):
    """The day 0584c lands: a branch that guessed 0.2.11 while main has passed it (0.2.11 is someone else's)."""
    git(repo, "checkout", "-qb", "task/0700-x")
    write(repo, "fresing_render/core/functions/motion.py", FUNCS +
          'fn(id="joints.new", order=20, title="New", family="motion", since="0.2.11")\n')
    git(repo, "commit", "-qam", "work with a guess")
    main_moves(repo, "0.2.11")
    got = S.to_next(repo, "main", S.fork_version("HEAD", "main", cwd=repo), "0700", cwd=repo)
    assert got["stamps"] == 1 and 'since="next"' in read(repo, "fresing_render/core/functions/motion.py")
    assert 'since="0.2.0"' in read(repo, "fresing_render/core/functions/motion.py")   # main's own stays


def test_to_next_moves_a_hand_written_changelog_section(repo):
    git(repo, "checkout", "-qb", "task/0700-x")
    set_version(repo, "0.2.11")
    write(repo, S.CHANGELOG, read(repo, S.CHANGELOG).replace("## 0.2.10", "## 0.2.11 – 3 Dec 2026 – Mine (task 0700)\n\n"
                                                             "- my line\n\n## 0.2.10"))
    git(repo, "commit", "-qam", "old way")
    got = S.to_next(repo, "main", S.fork_version("HEAD", "main", cwd=repo), "0700", cwd=repo)
    assert got["changelog"] == ["0.2.11"]
    assert read(repo, "changes/0700.md") == "# Mine\n\n- my line\n"
    assert "0.2.11" not in read(repo, S.CHANGELOG) and S.version_of(read(repo, S.MANIFEST)) == "0.2.10"


@pytest.mark.parametrize("text, err", [
    ("- no title\n", "starts with '# <title>'"),
    ("# Title\n\n", "at least one line"),
    ("# Title\n\n## 0.2.1 – x\n- a\n", "no '#' or '##' headings"),
])
def test_a_broken_fragment_says_what_to_fix(text, err):
    with pytest.raises(ValueError, match=err):
        S.read_fragment(text)


def test_several_fragments_make_one_section_for_the_train():
    sec = S.changelog_section("0.2.30", DAY, [("0700", "A", "- a"), ("0701", "B", "- b")])
    assert sec.startswith("## 0.2.30 – 14 Dec 2026 – A (0700) · B (0701)\n")
    assert "### A (task 0700)\n\n- a" in sec
    from fresing_render.core import updates
    parsed = updates.parse_changelog("# C\n\n" + sec)
    assert parsed[0]["version"] == "0.2.30" and "### B (task 0701)" in parsed[0]["text"]


def test_main_and_a_landed_push_refuse_next(repo):
    branch_work(repo)
    p, n = P.check_next(False, repo)
    assert p == [] and n
    p, _ = P.check_next(True, repo)
    assert len(p) == 4 and all("stamps.py --land" in x for x in p)


def test_the_function_list_and_tour_accept_next():
    from fresing_render.core import functions as F
    assert F.VERSION.match("next") and TV.VERSION.match("next")
    f = TV.fingerprints(CRANE.replace('since="0.2.47"', 'since="next"'), lambda m: "")
    problems, _ = TV.check(f, {}, None, version="0.2.10", raised=False)
    assert problems == [], problems



# ---------------------------------------------------------------------------------------------- task 0584c: --land itself

import argparse  # noqa: E402

CLAIM = "0.2.12 · task 0700 · task/0700-x · claimed 14 Dec 10:00\n"
MERGING_HEAD = "# Version claim\n\nOne line below = the task that is merging now.\n\n"


def args(**kw):
    a = dict(version="", task="", trailer=["Test-Trailer: yes"], no_push=False)
    a.update(kw)
    return argparse.Namespace(**a)


@pytest.fixture
def remote(repo, tmp_path):
    """``repo`` with a bare origin: main pushed, the task branch made and pushed (not merged with main's next move)."""
    origin = str(tmp_path / "origin.git")
    git(str(tmp_path), "init", "-q", "--bare", origin)
    git(repo, "remote", "add", "origin", origin)
    git(repo, "push", "-q", "origin", "main")
    branch_work(repo)
    git(repo, "push", "-q", "origin", "task/0700-x")
    return origin


def main_moves_on_origin(r, claim=CLAIM, v="0.2.11", extra=None):
    """Main gets another task's release and the claim line, pushed to origin; the task branch does NOT merge it."""
    git(r, "checkout", "-q", "main")
    set_version(r, v)
    write(r, S.CHANGELOG, read(r, S.CHANGELOG).replace("## 0.2.10", f"## {v} – 2 Dec 2026 – Other (task 0002)\n\n"
                                                         "- other\n\n## 0.2.10"))
    write(r, "tasks/MERGING.md", MERGING_HEAD + claim)
    for rel, text in (extra or {}).items():
        write(r, rel, text)
    git(r, "add", "-A")
    git(r, "commit", "-qm", f"main {v} + claim")
    git(r, "push", "-q", "origin", "main")
    git(r, "checkout", "-q", "task/0700-x")


def test_land_end_to_end_reads_the_claim_merges_writes_and_pushes(repo, remote, capsys):
    main_moves_on_origin(repo)
    assert S.land(args(), root=repo) == 0
    out = capsys.readouterr().out
    assert "Landed 0.2.12" in out and "ci_status.py --wait" in out
    head = git(repo, "rev-parse", "HEAD").strip()
    assert git(remote, "rev-parse", "task/0700-x").strip() == head                # pushed, once
    assert S.version_of(read(repo, S.MANIFEST)) == "0.2.12"
    assert 'since="0.2.12"' in read(repo, "fresing_render/core/functions/motion.py")
    assert "## 0.2.12 – " in read(repo, S.CHANGELOG) and "## 0.2.11 – 2 Dec 2026 – Other" in read(repo, S.CHANGELOG)
    assert S.next_problems(repo) == []
    msg = git(repo, "log", "-1", "--format=%B")
    assert msg.startswith("Version 0.2.12: the numbers at merge time") and "Test-Trailer: yes" in msg
    main_sha = git(repo, "rev-parse", "origin/main").strip()
    assert git(repo, "rev-parse", "HEAD~1^2").strip() == main_sha                  # the merge of main, then the land
    assert git(repo, "status", "--porcelain").strip() == ""
    # run again: nothing to write, still fine
    assert S.land(args(), root=repo) == 0 and "Nothing to write" in capsys.readouterr().out


def test_land_keeps_everybodys_task_rows_and_writes_the_number_in_its_own(repo, remote, capsys):
    """Task 0853: TASKS.md row by row, on the claim path as in the train."""
    text = ("# Tasks\n\n## Open and running\n\n| # | Task | Status |\n| --- | --- | --- |\n{}\n## Done\n\n"
            "| # | Task | Version |\n| --- | --- | --- |\n{}")
    write(repo, "TASKS.md", text.format("", "| 0700 | mine | train |\n| 0001 | old | 0.2.10 |\n"))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "report")
    main_moves_on_origin(repo, extra={"TASKS.md": text.format("| 0700 | mine | running |\n",
                                                             "| 0002 | other | 0.2.11 |\n| 0001 | old | 0.2.10 |\n")})
    assert S.land(args(), root=repo) == 0
    rows = [x for x in read(repo, "TASKS.md").splitlines() if x.startswith("| 0")]
    assert rows == ["| 0002 | other | 0.2.11 |", "| 0700 | mine | 0.2.12 |", "| 0001 | old | 0.2.10 |"]


def test_land_with_no_claim_exits_3_and_writes_nothing(repo, remote, capsys):
    main_moves_on_origin(repo, claim="")
    before = git(repo, "rev-parse", "HEAD").strip()
    assert S.land(args(), root=repo) == 3
    assert "holds no version claim" in capsys.readouterr().out
    assert git(repo, "rev-parse", "HEAD").strip() == before and git(repo, "status", "--porcelain").strip() == ""


def test_land_on_a_session_branch_needs_the_task_number(repo, remote, capsys):
    git(repo, "checkout", "-qb", "claude/some-session")
    main_moves_on_origin(repo)                               # the claim names task 0700 on task/0700-x
    git(repo, "checkout", "-q", "claude/some-session")
    assert S.land(args(no_push=True), root=repo) == 3 and "--task NNNN" in capsys.readouterr().out
    assert S.land(args(no_push=True, task="0700"), root=repo) == 0
    assert S.version_of(read(repo, S.MANIFEST)) == "0.2.12"


def test_a_conflict_stops_with_exit_4_and_the_second_run_lands(repo, remote, capsys):
    write(repo, "notes.txt", "branch\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "branch notes")
    main_moves_on_origin(repo, extra={"notes.txt": "main\n"})
    assert S.land(args(no_push=True), root=repo) == 4
    out = capsys.readouterr().out
    assert "notes.txt" in out and "--land again" in out
    assert S.version_of(read(repo, S.MANIFEST)) == "0.2.11" or "<<<<<<<" in read(repo, S.MANIFEST) \
        or S.version_of(read(repo, S.MANIFEST)) == "0.2.10"                       # no number written yet
    assert S.land(args(no_push=True), root=repo) == 4                             # still in the merge: same answer
    write(repo, "notes.txt", "both\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-q", "--no-edit")
    assert S.land(args(), root=repo) == 0
    assert S.version_of(read(repo, S.MANIFEST)) == "0.2.12" and S.next_problems(repo) == []
    assert git(remote, "rev-parse", "task/0700-x").strip() == git(repo, "rev-parse", "HEAD").strip()


Q = "tests/data/guide_questions.json"


def _questions(**rows):
    return "[\n" + ",\n".join(f' ["{k}", ["{v}"]]' for k, v in rows.items()) + "\n]\n"


def _question_on_the_branch(r, base, ours):
    """Task 0792: main had ``base`` before the branch left it, the branch made ``ours`` of it."""
    git(r, "checkout", "-q", "main")
    write(r, Q, base)
    git(r, "add", "-A")
    git(r, "commit", "-qm", "questions")
    git(r, "push", "-q", "origin", "main")
    git(r, "checkout", "-q", "task/0700-x")
    git(r, "merge", "-q", "--no-edit", "main")
    write(r, Q, ours)
    git(r, "commit", "-qam", "my question")


def test_land_settles_a_list_both_sides_added_to(repo, remote, capsys):
    _question_on_the_branch(repo, _questions(a="1", b="1"), _questions(a="1", b="1", ours="1"))
    main_moves_on_origin(repo, extra={Q: _questions(a="1", b="1", theirs="1")})
    assert S.land(args(), root=repo) == 0, capsys.readouterr().out
    text = read(repo, Q)
    assert '"ours"' in text and '"theirs"' in text and "<<<<" not in text
    assert git(repo, "status", "--porcelain").strip() == ""


@pytest.mark.parametrize("answer, code", [("mine", 0), ("", 2)])
def test_land_compares_a_merge_settled_by_hand(repo, remote, capsys, answer, code):
    """One question, two answers: a person settles it. Theirs or ours is fine; the row gone is not."""
    _question_on_the_branch(repo, _questions(a="1", b="1"), _questions(a="mine", b="1"))
    main_moves_on_origin(repo, extra={Q: _questions(a="yours", b="1")})
    assert S.land(args(no_push=True), root=repo) == 4
    assert Q in capsys.readouterr().out
    write(repo, Q, _questions(a=answer, b="1") if answer else _questions(b="1"))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--no-edit")
    before = git(repo, "rev-parse", "HEAD")
    assert S.land(args(no_push=True), root=repo) == code
    if code:
        assert "is lost" in capsys.readouterr().out and git(repo, "rev-parse", "HEAD") == before


def test_a_versioned_claim_without_whats_new_is_refused_before_anything_is_written(repo, remote, capsys):
    git(repo, "rm", "-q", "changes/0700.md")
    git(repo, "commit", "-qm", "no fragment")
    main_moves_on_origin(repo)
    before = git(repo, "rev-parse", "HEAD").strip()
    assert S.land(args(), root=repo) == 2
    assert "write changes/<task>.md" in capsys.readouterr().out
    assert git(repo, "rev-parse", "HEAD").strip() == before and git(repo, "status", "--porcelain").strip() == ""


def test_a_fragment_and_an_own_heading_together_are_refused(repo, remote, capsys):
    write(repo, S.CHANGELOG, read(repo, S.CHANGELOG).replace("## 0.2.10", "## 0.2.11 – 3 Dec 2026 – Mine (task 0700)"
                                                             "\n\n- mine\n\n## 0.2.10"))
    git(repo, "commit", "-qam", "old way too")
    main_moves_on_origin(repo)
    assert S.land(args(no_push=True), root=repo) == 2 and "keep one" in capsys.readouterr().out


def test_a_no_version_claim_refuses_next_and_lands_a_plain_merge(repo, remote, capsys):
    main_moves_on_origin(repo, claim="no version · task 0700 · task/0700-x · claimed 14 Dec 10:00\n")
    before = git(repo, "rev-parse", "HEAD").strip()
    assert S.land(args(), root=repo) == 2
    assert "'no version' claim" in capsys.readouterr().out
    assert git(repo, "rev-parse", "HEAD").strip() == before
    # a branch that only changed a tool: merges, no number anywhere, pushed
    git(repo, "checkout", "-q", "-B", "task/0700-x", "main~1")
    write(repo, "tools/x.py", "X = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "a tool")
    git(repo, "push", "-q", "-f", "origin", "task/0700-x")
    assert S.land(args(), root=repo) == 0
    assert S.version_of(read(repo, S.MANIFEST)) == "0.2.11"                      # main's, not raised
    assert git(remote, "rev-parse", "task/0700-x").strip() == git(repo, "rev-parse", "HEAD").strip()


def test_a_no_version_claim_refuses_a_changed_tour_set(repo, remote, capsys):
    git(repo, "checkout", "-q", "-B", "task/0700-x", "main")
    write(repo, "fresing_render/blender/tour_sets/crane.py", CRANE.replace("b.add(1)", "b.add(3)"))
    git(repo, "commit", "-qam", "set changed, no version")
    main_moves_on_origin(repo, claim="no version · task 0700 · task/0700-x · claimed 14 Dec 10:00\n")
    assert S.land(args(no_push=True), root=repo) == 2
    assert "crane" in capsys.readouterr().out
    assert git(repo, "status", "--porcelain").strip() == ""


def test_the_backstop_finds_next_outside_the_known_calls(repo):
    write(repo, "fresing_render/blender/elsewhere.py",
          'Thing(name="x", since="next")\nother(changed = \'next\')\n'
          'line(\n    "a.b",\n    "Title",\n    "next",\n)\n')
    left = S.next_problems(repo)
    assert sum("elsewhere.py" in x for x in left) == 3, left
    assert all("does not write it" in x for x in left if "elsewhere.py" in x)
    p, n = P.check_next(True, repo)
    assert sum("elsewhere.py" in x for x in p) == 3
    p, n = P.check_next(False, repo)
    assert p == [] and n


def test_a_broken_fragment_is_a_problem_on_a_branch_too(repo):
    write(repo, "changes/0701.md", "no title\n")
    p, _ = P.check_next(False, repo)
    assert any("changes/0701.md" in x and "title" in x for x in p)


def test_the_landed_push_is_a_catch_up_for_the_precheck(repo, remote, monkeypatch):
    """The precheck's own catch-up test on the land: merge-tree(G, main) vs the landed commit differs only by
    documents, version lines and stamps (beyond_merge = []), with a tour set that had no changed= (inserted)."""
    g = git(repo, "rev-parse", "HEAD").strip()
    assert "changed=" not in read(repo, "fresing_render/blender/tour_sets/crane.py").split("def build_crane")[0]
    main_moves_on_origin(repo)
    assert S.land(args(no_push=True), root=repo) == 0
    assert 'changed="0.2.12"' in read(repo, "fresing_render/blender/tour_sets/crane.py")
    monkeypatch.setattr(P, "ROOT", repo)
    tree, conflicts = P.merge_tree(g, git(repo, "rev-parse", "origin/main").strip())
    assert tree and conflicts == []
    assert P.beyond_merge(tree, git(repo, "rev-parse", "HEAD").strip(), "0.2.12") == []


def test_to_next_checks_the_changelog_before_it_writes(repo):
    git(repo, "checkout", "-qb", "task/0700-x")
    write(repo, "fresing_render/core/functions/motion.py", FUNCS +
          'fn(id="joints.new", order=20, title="New", family="motion", since="0.2.11")\n')
    write(repo, S.CHANGELOG, read(repo, S.CHANGELOG).replace(
        "## 0.2.10", "## 0.2.12 – 3 Dec 2026 – B (task 0700)\n\n- b\n\n## 0.2.11 – 3 Dec 2026 – A (task 0700)\n\n"
                     "- a\n\n## 0.2.10"))
    git(repo, "commit", "-qam", "two own sections")
    before = {f: read(repo, f) for f in ("fresing_render/core/functions/motion.py", S.CHANGELOG)}
    with pytest.raises(ValueError, match="more than one section"):
        S.to_next(repo, "main", S.fork_version("HEAD", "main", cwd=repo), "0700", cwd=repo)
    assert {f: read(repo, f) for f in before} == before                          # nothing written
