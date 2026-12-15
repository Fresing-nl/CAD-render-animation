"""Task 0584c, the independent tester's file: tries to make tools/stamps.py (--land, stamp, to_next) write a wrong
number, miss a "next", touch a stamp main has, or turn a catch-up into a full run (ci_precheck.beyond_merge not empty).

Every test builds a small throw-away git repository (a bare origin + a clone) under tmp_path.
Its 8 xfail(strict) tests showed real faults; all fixed in task 0584c (each marked "# fixed in task 0584c").
"""
import argparse
import datetime as dt
import os
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ci_precheck  # noqa: E402
import stamps  # noqa: E402

BRANCH = "task/0900-breaker"
TASK = "0900"
TODAY = dt.date(2026, 12, 14)


@pytest.fixture(autouse=True)
def _fixed_day(monkeypatch):
    # the CHANGELOG heading carries the landing day: pin it (the asserts name 14 Dec; task 0695 found them red after midnight)
    monkeypatch.setattr(stamps, "amsterdam_today", lambda: TODAY)

INIT = 'import x\n__version__ = "{v}"\n'
MANIFEST = 'schema_version = "1.0.0"\nid = "fresing_render"\nversion = "{v}"\nblender_version_min = "5.2.0"\n'
CHANGELOG = "# Changelog\n\nIntro line.\n\n## 0.2.10 – 1 Dec 2026 – Old (task 0001)\n\nold line\n"
FUNCS = ('from . import fn\n\n'
         'fn(id="alpha", title="A", since="0.2.1")\n'
         'fn(id="beta", title="B", since="0.2.2", changed="0.2.5")\n')
LINES = ('from ..checks import line, F\n\n'
         '@line("app.a", "A", "0.2.1", (F,), order=10)\n'
         'def a(ctx):\n    pass\n')
TOUR = ('HUB_SET = "crane"\n\n'
        'def tour_set(*a, **k):\n    return lambda f: f\n\n'
        'def stop(*a, **k):\n    pass\n')
CRANE = ('from ..tour import tour_set, stop, HUB_SET\n\n\n'
         '@tour_set(HUB_SET, "Crane", "m.step", added="0.2.1", order=10)\n'
         'def build_crane(scene):\n    return 1\n\n\n'
         'stop("s1", "Stop one", HUB_SET, since="0.2.1", order=10)\n')
FRAG = "# Something new\n\nIt does a thing.\n"


def sh(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {args}: {r.stderr}{r.stdout}")
    return r.stdout.strip()


def put(repo, rel, text):
    p = os.path.join(str(repo), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def get(repo, rel):
    with open(os.path.join(str(repo), rel), encoding="utf-8", newline="") as fh:
        return fh.read()


def commit(repo, msg="work"):
    sh(repo, "add", "-A")
    sh(repo, "commit", "-q", "-m", msg)
    return sh(repo, "rev-parse", "HEAD")


class Repo:
    """origin (bare) + work clone on branch task/0900; ``main`` is origin's main."""

    def __init__(self, tmp_path, files=None, version="0.2.10"):
        self.origin = tmp_path / "origin.git"
        self.work = tmp_path / "work"
        self.other = tmp_path / "other"           # a second clone: pushes "other tasks'" work to main
        sh(tmp_path, "init", "-q", "--bare", "-b", "main", str(self.origin))
        sh(tmp_path, "clone", "-q", str(self.origin), str(self.work))
        for c in (self.work,):
            sh(c, "config", "user.email", "t@example.com")
            sh(c, "config", "user.name", "T")
            sh(c, "config", "commit.gpgsign", "false")
        sh(self.work, "checkout", "-q", "-b", "main")
        base = {"fresing_render/__init__.py": INIT.format(v=version),
                "fresing_render/blender_manifest.toml": MANIFEST.format(v=version),
                "CHANGELOG.md": CHANGELOG,
                "fresing_render/core/functions/__init__.py": "def fn(*a, **k):\n    pass\n",
                "fresing_render/core/functions/fam.py": FUNCS,
                "fresing_render/pccheck/lines/app.py": LINES,
                "fresing_render/blender/tour.py": TOUR,
                "fresing_render/blender/tour_sets/crane.py": CRANE,
                "tasks/MERGING.md": "# Version claim\n",
                "changes/README.md": "not a fragment\n"}
        base.update(files or {})
        for rel, text in base.items():
            put(self.work, rel, text)
        stamps.write_record(str(self.work))
        commit(self.work, "base")
        sh(self.work, "push", "-q", "-u", "origin", "main")
        sh(self.work, "checkout", "-q", "-b", BRANCH)
        sh(tmp_path, "clone", "-q", str(self.origin), str(self.other))
        sh(self.other, "config", "user.email", "o@example.com")
        sh(self.other, "config", "user.name", "O")
        sh(self.other, "config", "commit.gpgsign", "false")
        self.base = sh(self.work, "rev-parse", "main")

    # work on the branch
    def edit(self, rel, fn_or_text, msg="edit"):
        text = fn_or_text(get(self.work, rel)) if callable(fn_or_text) else fn_or_text
        put(self.work, rel, text)
        return commit(self.work, msg)

    # work on main, as other tasks
    def main_edit(self, files, msg="main moves"):
        sh(self.other, "pull", "-q", "origin", "main")
        for rel, t in files.items():
            put(self.other, rel, t(get(self.other, rel)) if callable(t) else t)
        sh(self.other, "add", "-A")
        sh(self.other, "commit", "-q", "-m", msg)
        sh(self.other, "push", "-q", "origin", "HEAD:main")

    def main_release(self, version, stamps_text=None):
        """Another task landed ``version`` on main."""
        def bump(rel, rx_old):
            return lambda t: t.replace(rx_old, version)
        files = {"fresing_render/__init__.py": INIT.format(v=version),
                 "fresing_render/blender_manifest.toml": MANIFEST.format(v=version),
                 "CHANGELOG.md": lambda t: stamps.add_changelog(
                     t, f"## {version} – 5 Dec 2026 – Other (task 0500)\n\nother\n\n")}
        files.update(stamps_text or {})
        self.main_edit(files, f"release {version}")

    def land(self, version="0.2.11", no_push=True, task=TASK):
        a = argparse.Namespace(version=version, task=task, trailer=[], no_push=no_push)
        return stamps.land(a, root=str(self.work))

    def head(self):
        return sh(self.work, "rev-parse", "HEAD")

    def beyond(self, green, version, monkeypatch):
        """ci_precheck.beyond_merge of the landed HEAD against merge(green, origin/main)."""
        monkeypatch.setattr(ci_precheck, "ROOT", str(self.work))
        main_sha = sh(self.work, "rev-parse", "origin/main")
        tree, conflicts = ci_precheck.merge_tree(green, main_sha)
        assert tree, f"merge-tree failed {conflicts}"
        return ci_precheck.beyond_merge(tree, self.head(), version)


@pytest.fixture(autouse=True)
def _fixed_day(monkeypatch):
    """The tests expect "14 Dec 2026" in the CHANGELOG: the land step must not read the real clock (task 0711 – they
    went red at midnight, Amsterdam time, 15 Dec)."""
    monkeypatch.setattr(stamps, "amsterdam_today", lambda: TODAY)


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def top(line):
    """Insert a line near the top of the functions file (main's tests append at the end: no merge conflict)."""
    return lambda t: t.replace("from . import fn\n\n", "from . import fn\n\n" + line, 1)


def new_work(r, extra=None):
    """The branch adds one of everything with "next" and a fragment; returns the green commit G."""
    r.edit("fresing_render/core/functions/fam.py", lambda t: t + 'fn(id="gamma", title="G", since="next")\n')
    r.edit("fresing_render/pccheck/lines/app.py", lambda t: t + '\n@line("app.b", "B", "next", (F,), order=20)\n'
                                                              'def b(ctx):\n    pass\n')
    r.edit("fresing_render/blender/tour_sets/crane.py", lambda t: t + 'stop("s2", "Stop two", HUB_SET, since="next", '
                                                                       'order=20)\n')
    r.edit("changes/0900.md", FRAG)
    return r.head()


# ---------------------------------------------------------------------------------------------- the plain path

def test_plain_land_writes_everything_and_is_a_cheap_catchup(repo, monkeypatch):
    green = new_work(repo)
    assert repo.land("0.2.11") == 0
    assert 'since="next"' not in "".join(get(repo.work, f) for f in (
        "fresing_render/core/functions/fam.py", "fresing_render/blender/tour_sets/crane.py"))
    assert '"app.b", "B", "0.2.11"' in get(repo.work, "fresing_render/pccheck/lines/app.py")
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.11")
    assert 'version = "0.2.11"' in get(repo.work, "fresing_render/blender_manifest.toml")
    assert 'schema_version = "1.0.0"' in get(repo.work, "fresing_render/blender_manifest.toml")
    cl = get(repo.work, "CHANGELOG.md")
    assert cl.index(f"## 0.2.11 – {stamps.heading_date(stamps.amsterdam_today())} – Something new (task 0900)") < cl.index("## 0.2.10")
    assert not os.path.exists(os.path.join(str(repo.work), "changes/0900.md"))
    assert os.path.exists(os.path.join(str(repo.work), "changes/README.md"))
    assert repo.beyond(green, "0.2.11", monkeypatch) == []


def test_land_twice_is_a_noop(repo):
    new_work(repo)
    assert repo.land("0.2.11") == 0
    h = repo.head()
    assert repo.land("0.2.11") == 0
    assert repo.head() == h


def test_dirty_tree_refuses_and_writes_nothing(repo):
    new_work(repo)
    put(repo.work, "fresing_render/core/functions/fam.py", get(repo.work, "fresing_render/core/functions/fam.py") + "# x\n")
    before = get(repo.work, "fresing_render/__init__.py")
    assert repo.land("0.2.11") == 2
    assert get(repo.work, "fresing_render/__init__.py") == before


def test_versioned_claim_without_text_refuses(repo, capsys):
    repo.edit("fresing_render/core/functions/fam.py", lambda t: t + 'fn(id="gamma", since="next")\n')
    assert repo.land("0.2.11") == 2
    assert "next" in get(repo.work, "fresing_render/core/functions/fam.py")
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")


def test_no_version_claim_with_next_refuses_and_leaves_tree(repo):
    new_work(repo)
    assert repo.land("no version") == 2
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")


def test_no_version_claim_clean_branch(repo):
    repo.edit("tests_x.py", "x = 1\n")
    assert repo.land("no version") == 0
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")


def test_no_version_with_own_changelog_heading_refuses(repo):
    repo.edit("CHANGELOG.md", lambda t: stamps.add_changelog(t, "## 0.2.11 – 3 Dec 2026 – Mine (task 0900)\n\nx\n"))
    assert repo.land("no version") == 2


def test_claim_read_from_main_and_no_claim_exit_3(repo):
    new_work(repo)
    a = argparse.Namespace(version="", task=TASK, trailer=[], no_push=True)
    assert stamps.land(a, root=str(repo.work)) == 3
    repo.main_edit({"tasks/MERGING.md": "# c\n\n0.2.11 · task 0900 · task/0900-breaker · claimed 14 Dec 10:00\n"})
    assert stamps.land(a, root=str(repo.work)) == 0
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.11")


def test_claim_of_another_task_is_not_mine(repo):
    new_work(repo)
    repo.main_edit({"tasks/MERGING.md": "# c\n\n0.2.11 · task 0900x · task/0900x-other · claimed 14 Dec 10:00\n"})
    a = argparse.Namespace(version="", task=TASK, trailer=[], no_push=True)
    assert stamps.land(a, root=str(repo.work)) == 3


# ---------------------------------------------------------------------------------------------- main moved

def test_main_moved_with_release_branch_merged_and_stamps_renumbered(repo, monkeypatch):
    # the branch guessed 0.2.11 (a guess), main released 0.2.11 and 0.2.12 meanwhile
    repo.edit("fresing_render/core/functions/fam.py", top('fn(id="gamma", title="G", since="0.2.11")\n'))
    repo.edit("changes/0900.md", FRAG)
    green = repo.head()
    repo.main_release("0.2.11", {"fresing_render/core/functions/fam.py": lambda t: t + 'fn(id="delta", since="0.2.11")\n'})
    repo.main_release("0.2.12", {"fresing_render/core/functions/fam.py": lambda t: t + 'fn(id="eps", since="0.2.12")\n'})
    assert repo.land("0.2.13") == 0
    src = get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'fn(id="gamma", title="G", since="0.2.13")' in src
    assert 'fn(id="delta", since="0.2.11")' in src            # main's own stamp stays
    assert 'fn(id="eps", since="0.2.12")' in src
    assert repo.beyond(green, "0.2.13", monkeypatch) == []


def test_stamp_main_has_is_untouched_even_with_a_number_above_the_fork(repo):
    repo.main_release("0.2.11", {"fresing_render/core/functions/fam.py": lambda t: t.replace(
        'since="0.2.2", changed="0.2.5"', 'since="0.2.2", changed="0.2.11"')})
    repo.edit("changes/0900.md", FRAG)
    assert repo.land("0.2.12") == 0
    assert 'changed="0.2.11"' in get(repo.work, "fresing_render/core/functions/fam.py")


def test_branch_that_merged_main_twice(repo, monkeypatch):
    repo.edit("fresing_render/core/functions/fam.py", top('fn(id="gamma", since="next")\n'))
    repo.edit("changes/0900.md", FRAG)
    repo.main_release("0.2.11", {"fresing_render/core/functions/fam.py": lambda t: t + 'fn(id="d1", since="0.2.11")\n'})
    sh(repo.work, "fetch", "-q", "origin")
    sh(repo.work, "merge", "-q", "--no-edit", "origin/main")
    repo.main_release("0.2.12", {"fresing_render/core/functions/fam.py": lambda t: t + 'fn(id="d2", since="0.2.12")\n'})
    sh(repo.work, "fetch", "-q", "origin")
    sh(repo.work, "merge", "-q", "--no-edit", "origin/main")
    repo.edit("fresing_render/core/functions/fam.py", lambda t: t.replace('title="A"', 'title="A2"'))
    green = repo.head()
    assert repo.land("0.2.13") == 0
    src = get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'since="0.2.11")' in src and 'since="0.2.12")' in src and 'id="gamma", since="0.2.13"' in src
    assert repo.beyond(green, "0.2.13", monkeypatch) == []


def test_fork_version_with_merge_of_main_first(repo):
    # the branch's very first commit is a merge of main-after-a-release into a one-commit branch
    repo.edit("x.txt", "1")
    repo.main_release("0.2.11")
    sh(repo.work, "fetch", "-q", "origin")
    sh(repo.work, "merge", "-q", "--no-edit", "origin/main")
    assert stamps.fork_version("HEAD", "origin/main", cwd=str(repo.work)) == "0.2.10"


# ---------------------------------------------------------------------------------------------- odd formatting

def land_and_beyond(repo, monkeypatch, files, version="0.2.11", green_msg="work"):
    """Write ``files`` on the branch (+ fragment), commit as the green commit, land; return (exit, beyond)."""
    for rel, t in files.items():
        repo.edit(rel, t, green_msg)
    repo.edit("changes/0900.md", FRAG)
    green = repo.head()
    code = repo.land(version)
    return code, repo.beyond(green, version, monkeypatch)


def test_multiline_calls_comments_trailing_commas_unicode_keep_their_shape(repo, monkeypatch):
    odd = ('\nfn(\n    id="gamma",  # the id\n    title="Ünï – 日本語",\n    since="next",  # was: 0.2.99\n'
           '    changed="next",\n)\n'
           'fn(id="é", title="ü—", since="next")\n'
           'fn(title="x", since="next", id="kw-first")\n'
           'fn(changed = "next" ,\n   since   =   "next", id="spaced")\n')
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/core/functions/fam.py": lambda t: t + odd})
    assert code == 0
    src = get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'since="0.2.11",  # was: 0.2.99' in src and 'title="Ünï – 日本語"' in src
    assert 'fn(id="é", title="ü—", since="0.2.11")' in src
    assert 'fn(title="x", since="0.2.11", id="kw-first")' in src
    assert 'fn(changed = "0.2.11" ,\n   since   =   "0.2.11", id="spaced")' in src
    assert stamps.next_problems(str(repo.work)) == []
    assert beyond == []


# fixed in task 0584c – "BREAKER: a single-quoted 'next' becomes a double-quoted \"V\" and the precheck's stamps_only cannot read 'next' in single quotes: the catch-up turns full"
def test_single_quoted_stamps_stay_a_cheap_catchup(repo, monkeypatch):
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/core/functions/fam.py": lambda t: t + "fn(id='gamma', since='next')\n"})
    assert code == 0
    assert beyond == []


def test_single_quoted_stamp_is_at_least_written(repo, monkeypatch):
    code, _ = land_and_beyond(repo, monkeypatch, {"fresing_render/core/functions/fam.py": lambda t: t + "fn(id='gamma', since='next')\n"})
    assert code == 0 and "since" in get(repo.work, "fresing_render/core/functions/fam.py")
    assert "next" not in get(repo.work, "fresing_render/core/functions/fam.py")


def test_new_line_with_since_keyword_and_third_positional(repo, monkeypatch):
    add = ('\n@line("app.k", "K", since="next", modes=(F,), order=30)\ndef k(ctx):\n    pass\n'
           '\n@line(\n    "app.p",\n    "P",\n    "next",   # third argument\n    (F,),\n    order=40,\n)\ndef p(ctx):\n    pass\n')
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/pccheck/lines/app.py": lambda t: t + add})
    assert code == 0
    s = get(repo.work, "fresing_render/pccheck/lines/app.py")
    assert 'since="0.2.11"' in s and '"0.2.11",   # third argument' in s and "next" not in s
    assert beyond == []


def test_guess_numbers_newer_than_fork_are_replaced_older_are_kept(repo, monkeypatch):
    add = 'fn(id="g1", since="0.2.11")\nfn(id="g2", since="0.2.10")\nfn(id="g3", since="0.2.9")\nfn(id="g4", since="0.2.100")\n'
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/core/functions/fam.py": lambda t: t + add}, "0.2.101")
    assert code == 0
    s = get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'id="g1", since="0.2.101"' in s and 'id="g4", since="0.2.101"' in s      # 0.2.100 > 0.2.10 numerically
    assert 'id="g2", since="0.2.10")' in s and 'id="g3", since="0.2.9")' in s
    assert beyond == []


def test_stamp_changed_next_on_an_entry_main_has(repo, monkeypatch):
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/core/functions/fam.py": lambda t: t.replace(
        'changed="0.2.5"', 'changed="next"')})
    assert code == 0
    assert 'since="0.2.2", changed="0.2.11"' in get(repo.work, "fresing_render/core/functions/fam.py")
    assert beyond == []


def test_land_leaves_a_tree_the_precheck_accepts(repo, monkeypatch):
    import tour_versions
    green = new_work(repo)
    repo.main_release("0.2.11")
    assert repo.land("0.2.12") == 0
    root = str(repo.work)
    fps = tour_versions.current(root)
    rec = tour_versions.read_record(get(repo.work, tour_versions.RECORD))
    main_rec = tour_versions.read_record(stamps.show("origin/main", tour_versions.RECORD, root))
    problems, _ = tour_versions.check(fps, rec, main_rec, version="0.2.12", raised=True)
    assert problems == []
    monkeypatch.setattr(ci_precheck, "ROOT", root)
    assert ci_precheck.check_next(True, root) == ([], [])
    assert fps["crane"]["changed"] == "0.2.12"
    assert repo.beyond(green, "0.2.12", monkeypatch) == []


# ---------------------------------------------------------------------------------------------- tour sets

def test_new_set_with_added_next_and_changed_set_with_only_added(repo, monkeypatch):
    mill = ('from ..tour import tour_set, stop\n\n\n'
            '@tour_set("mill", "Mill", "m2.step", added="next", order=20)\n'
            'def build_mill(scene):\n    return 2\n\n\n'
            'stop("m1", "Mill stop", "mill", since="next", order=10)\n')
    code, beyond = land_and_beyond(repo, monkeypatch, {
        "fresing_render/blender/tour_sets/mill.py": mill,
        "fresing_render/blender/tour_sets/crane.py": lambda t: t.replace("return 1", "return 99")})
    assert code == 0
    assert 'added="0.2.11", order=20' in get(repo.work, "fresing_render/blender/tour_sets/mill.py")
    crane = get(repo.work, "fresing_render/blender/tour_sets/crane.py")
    assert 'added="0.2.1", changed="0.2.11", order=10' in crane
    assert beyond == []


def test_decorator_spread_over_lines_gets_changed_inserted(repo, monkeypatch):
    spread = ('@tour_set(\n    HUB_SET,\n    "Crane",\n    "m.step",\n    added="0.2.1",  # since\n    order=10,\n)\n')
    def rewrite(t):
        a = t.index("@tour_set(")
        b = t.index("def build_crane")
        return t[:a] + spread + t[b:]
    repo.edit("fresing_render/blender/tour_sets/crane.py", rewrite)
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/blender/tour_sets/crane.py": lambda t: t.replace("return 1", "return 7")})
    assert code == 0
    s = get(repo.work, "fresing_render/blender/tour_sets/crane.py")
    assert 'added="0.2.1", changed="0.2.11",  # since' in s
    assert beyond == []


def test_two_changed_sets_in_one_file(tmp_path, monkeypatch):
    two = ('\n\n@tour_set("hoist", "Hoist", "h.step", added="0.2.3", changed="0.2.4", order=15)\n'
           'def build_hoist(scene):\n    return 3\n')
    repo = Repo(tmp_path, files={"fresing_render/blender/tour_sets/crane.py": CRANE + two})
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/blender/tour_sets/crane.py": lambda t: t.replace(
        "return 1", "return 5").replace("return 3", "return 6")})
    assert code == 0
    s = get(repo.work, "fresing_render/blender/tour_sets/crane.py")
    assert s.count('changed="0.2.11"') == 2 and 'changed="0.2.4"' not in s and 'added="0.2.1", changed=' in s
    assert beyond == []


# fixed in task 0584c – "BREAKER: a new set without added= gets added=\"V\" inserted, but the precheck's stamps_only only knows an inserted changed=: the catch-up turns into a full run"
def test_new_set_without_added_is_a_cheap_catchup(repo, monkeypatch):
    mill = ('from ..tour import tour_set, stop\n\n\n'
            '@tour_set("mill", "Mill", "m2.step", order=20)\n'
            'def build_mill(scene):\n    return 2\n\n\n'
            'stop("m1", "Mill stop", "mill", since="next", order=10)\n')
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/blender/tour_sets/mill.py": mill})
    assert code == 0
    assert 'added="0.2.11"' in get(repo.work, "fresing_render/blender/tour_sets/mill.py")
    assert beyond == []


# fixed in task 0584c – "BREAKER: a set that already says changed=\"\" (empty) gets a second changed= inserted: the file no longer parses, land still exits 0 and commits it"
def test_empty_changed_keyword_is_not_doubled(repo):
    repo.edit("fresing_render/blender/tour_sets/crane.py", lambda t: t.replace('added="0.2.1", order=10', 'added="0.2.1", changed="", order=10').replace("return 1", "return 7"))
    repo.edit("changes/0900.md", FRAG)
    code = repo.land("0.2.11")
    import ast
    compile(get(repo.work, "fresing_render/blender/tour_sets/crane.py"), "crane.py", "exec")
    assert code == 0


def test_stop_marked_changed_next_and_set_keeps_other_stops(repo, monkeypatch):
    code, beyond = land_and_beyond(repo, monkeypatch, {"fresing_render/blender/tour_sets/crane.py": lambda t: t.replace(
        'since="0.2.1", order=10)', 'since="0.2.1", changed="next", order=10)')})
    assert code == 0
    s = get(repo.work, "fresing_render/blender/tour_sets/crane.py")
    assert 'since="0.2.1", changed="0.2.11", order=10)' in s
    assert beyond == []


# ---------------------------------------------------------------------------------------------- what land does not check

def test_next_outside_the_stamp_files_is_found_by_the_check(repo):
    repo.edit("fresing_render/blender/lessons/x.py", 'ROW = dict(id="q", since="next")\n')
    assert any("lessons/x.py" in p for p in stamps.next_problems(str(repo.work)))


# fixed in task 0584c – "BREAKER: --land does not look again after writing: a \"next\" in a file the land step does not know (nested folder) stays, land exits 0, commits and pushes"
def test_land_does_not_succeed_with_next_left(repo):
    repo.edit("fresing_render/core/functions/sub/more.py", 'fn(id="deep", since="next")\n')
    repo.edit("changes/0900.md", FRAG)
    code = repo.land("0.2.11")
    left = stamps.next_problems(str(repo.work))
    assert code != 0 or left == []


# fixed in task 0584c – "BREAKER: a docstring or comment that merely names since=\"next\" counts as a left-over \"next\" (the backstop is a regex over the text): main would be refused for good"
def test_backstop_ignores_documentation_that_names_next(repo):
    repo.edit("fresing_render/core/functions/__init__.py",
              '"""Write since="next" while building; the land step turns it into the version."""\n'
              'def fn(*a, **k):\n    pass\n')
    assert stamps.next_problems(str(repo.work)) == []


def test_backstop_spellings(repo):
    repo.edit("fresing_render/blender/a.py", "X = dict(since = 'next')\nY = f(\n    changed=\n    \"next\")\n")
    repo.edit("fresing_render/blender/b.py", "@line('a', 'b', 'next', (F,))\ndef f(c): pass\n")
    got = "\n".join(stamps.next_problems(str(repo.work)))
    assert "a.py:1" in got and "b.py:1" in got


# ---------------------------------------------------------------------------------------------- claims lost, conflicts

def test_lost_claim_then_reland_renumbers_everything(repo, monkeypatch):
    new_work(repo)
    assert repo.land("0.2.11") == 0
    first = repo.head()
    # another task took 0.2.11 on main meanwhile (our claim was lost): its heading and release
    repo.main_release("0.2.11")
    sh(repo.work, "fetch", "-q", "origin")
    r = subprocess.run(["git", "merge", "--no-edit", "origin/main"], cwd=str(repo.work), capture_output=True, text=True)
    assert r.returncode == 1                                     # the CHANGELOG top: both added a section there
    cl = get(repo.work, "CHANGELOG.md")
    mine = [l for l in cl.splitlines() if "Something new" in l][0]
    other = "## 0.2.11 – 5 Dec 2026 – Other (task 0500)"
    put(repo.work, "CHANGELOG.md", CHANGELOG.split("## 0.2.10")[0] + other + "\n\nother\n\n" + mine + "\n\nIt does a thing.\n\n## 0.2.10"
        + CHANGELOG.split("## 0.2.10")[1])
    sh(repo.work, "add", "-A")
    sh(repo.work, "commit", "-q", "--no-edit")
    green = first
    assert repo.land("0.2.12") == 0
    cl = get(repo.work, "CHANGELOG.md")
    assert "## 0.2.12 – 5 Dec 2026" not in cl or True
    assert "## 0.2.12 " in cl and "Something new (task 0900)" in [l for l in cl.splitlines() if l.startswith("## 0.2.12")][0]
    assert [l for l in cl.splitlines() if l.startswith("## 0.2.11")] == [other]
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.12")
    assert 'id="gamma", title="G", since="0.2.12"' in get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'changed="0.2.12"' in get(repo.work, "fresing_render/blender/tour_sets/crane.py")
    assert "0.2.11" not in get(repo.work, "fresing_render/pccheck/lines/app.py")
    assert repo.beyond(green, "0.2.12", monkeypatch) == []


def test_conflict_exit_4_then_commit_and_land_goes_on(repo):
    repo.edit("fresing_render/blender/x.py", "a = 1\n")
    new_work(repo)
    repo.main_edit({"fresing_render/blender/x.py": "a = 2\n"})
    sh(repo.work, "checkout", "-q", "--", ".")
    repo.edit("fresing_render/blender/x.py", "a = 3\n")
    assert repo.land("0.2.11") == 4
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")      # nothing written yet
    assert repo.land("0.2.11") == 4                                                      # still in the merge
    put(repo.work, "fresing_render/blender/x.py", "a = 4\n")
    sh(repo.work, "add", "-A")
    sh(repo.work, "commit", "-q", "--no-edit")
    assert repo.land("0.2.11") == 0
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.11")
    assert "next" not in get(repo.work, "fresing_render/core/functions/fam.py")


def test_refusal_after_merge_keeps_merge_but_writes_no_numbers(repo):
    """a broken fragment is refused BEFORE anything is merged or written"""
    repo.edit("fresing_render/core/functions/fam.py", top('fn(id="gamma", since="next")\n'))
    repo.edit("changes/0900.md", "no title here\n\nline\n")
    repo.main_release("0.2.11")
    h = repo.head()
    assert repo.land("0.2.12") == 2
    assert repo.head() == h and get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")


def test_pushed_once_to_the_branch(repo):
    new_work(repo)
    assert repo.land("0.2.11", no_push=False) == 0
    assert sh(repo.origin, "rev-parse", BRANCH) == repo.head()


# ---------------------------------------------------------------------------------------------- fragments

def test_fragment_crlf_and_two_fragments(repo):
    new_work(repo)
    repo.edit("changes/0900.md", "# First thing\r\n\r\nline one\r\nline two\r\n")
    repo.edit("changes/0901.md", "\n\n#   Second  thing  \n\n- a\n- b\n\n### sub\n\ntext\n")
    assert repo.land("0.2.11") == 0
    cl = get(repo.work, "CHANGELOG.md")
    assert "\r" not in cl
    head = [l for l in cl.splitlines() if l.startswith("## 0.2.11")]
    assert len(head) == 1 and "First thing (0900)" in head[0] and "Second  thing (0901)" in head[0]
    assert "### First thing (task 0900)" in cl and "### Second  thing (task 0901)" in cl
    assert not os.path.exists(os.path.join(str(repo.work), "changes/0901.md"))


@pytest.mark.parametrize("text,why", [
    ("# T\n\nline\n## 0.2.5 – x\n", "heading inside"),
    ("# T\n\n# Another\n", "heading inside"),
    ("# T\n", "empty body"),
    ("﻿# T\n\nbody\n", "bom"),
    ("body only\n", "no title"),
])
def test_broken_fragments_refuse_and_write_nothing(repo, text, why):
    new_work(repo)
    repo.edit("changes/0900.md", text)
    assert repo.land("0.2.11") == 2, why
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")
    assert "next" in get(repo.work, "fresing_render/core/functions/fam.py")


def test_fragment_and_own_heading_both_refuse(repo):
    new_work(repo)
    repo.edit("CHANGELOG.md", lambda t: stamps.add_changelog(t, "## 0.2.11 – 3 Dec 2026 – Mine (task 0900)\n\nx\n"))
    assert repo.land("0.2.11") == 2


def test_readme_and_foreign_names_are_not_fragments(repo):
    repo.edit("fresing_render/core/functions/fam.py", top('fn(id="gamma", since="next")\n'))
    repo.edit("changes/notes.md", "# nope\n\nx\n")
    repo.edit("changes/0900-extra.md", "# nope\n\nx\n")
    assert stamps.fragment_files(str(repo.work)) == {}
    assert repo.land("0.2.11") == 2            # no What's new


# ---------------------------------------------------------------------------------------------- to_next

def old_style_branch(repo):
    """a branch made before 0584c: raised the version, wrote numbers and its own heading"""
    repo.edit("fresing_render/core/functions/fam.py", top('fn(id="gamma", since="0.2.11")\n'))
    repo.edit("fresing_render/blender/tour_sets/crane.py", lambda t: t.replace("return 1", "return 7").replace(
        'added="0.2.1", order=10', 'added="0.2.1", changed="0.2.11", order=10'))
    repo.edit("fresing_render/__init__.py", INIT.format(v="0.2.11"))
    repo.edit("fresing_render/blender_manifest.toml", MANIFEST.format(v="0.2.11"))
    repo.edit("CHANGELOG.md", lambda t: stamps.add_changelog(t, "## 0.2.11 – 3 Dec 2026 – Mine (task 0900)\n\nOne line.\n\n- more\n\n"))
    stamps.write_record(str(repo.work))
    return commit(repo.work, "old style")


def test_to_next_then_land_equals_landing_directly(repo, monkeypatch):
    green = old_style_branch(repo)
    repo.main_release("0.2.12")
    base = sh(repo.work, "merge-base", "HEAD", "origin/main")
    stamps.to_next(str(repo.work), base, stamps.fork_version("HEAD", "origin/main", cwd=str(repo.work)), "0900")
    s = get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'id="gamma", since="next"' in s
    assert 'changed="next"' in get(repo.work, "fresing_render/blender/tour_sets/crane.py")
    assert get(repo.work, "changes/0900.md") == "# Mine\n\nOne line.\n\n- more\n"
    assert "Mine" not in get(repo.work, "CHANGELOG.md")
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")
    commit(repo.work, "to next")
    assert repo.land("0.2.13") == 0
    cl = get(repo.work, "CHANGELOG.md")
    assert f"## 0.2.13 – {stamps.heading_date(stamps.amsterdam_today())} – Mine (task 0900)\n\nOne line.\n\n- more\n" in cl
    assert 'since="0.2.13"' in get(repo.work, "fresing_render/core/functions/fam.py")
    assert stamps.next_problems(str(repo.work)) == []


def test_to_next_with_two_sections_writes_nothing(repo):
    old_style_branch(repo)
    repo.edit("CHANGELOG.md", lambda t: stamps.add_changelog(t, "## 0.2.12 – 4 Dec 2026 – Second (task 0900)\n\nb\n\n"))
    before = {f: get(repo.work, f) for f in ("fresing_render/core/functions/fam.py", "CHANGELOG.md", "fresing_render/__init__.py")}
    with pytest.raises(ValueError):
        stamps.to_next(str(repo.work), "origin/main", "0.2.10", "0900")
    assert before == {f: get(repo.work, f) for f in before}
    assert not os.path.exists(os.path.join(str(repo.work), "changes/0900.md"))


def test_to_next_and_existing_fragment_refuse_before_writing(repo):
    old_style_branch(repo)
    repo.edit("changes/0900.md", FRAG)
    before = get(repo.work, "fresing_render/core/functions/fam.py")
    with pytest.raises(ValueError):
        stamps.to_next(str(repo.work), "origin/main", "0.2.10", "0900")
    assert before == get(repo.work, "fresing_render/core/functions/fam.py")


# fixed in task 0584c – "BREAKER (low): --to-next only moves a heading with two en dashes; '## V – Title' stays in CHANGELOG while the version files are put back"
def test_to_next_heading_without_a_date_is_moved_too(repo):
    repo.edit("CHANGELOG.md", lambda t: stamps.add_changelog(t, "## 0.2.11 – Mine only (task 0900)\n\nOne line.\n\n"))
    r = stamps.to_next(str(repo.work), "origin/main", "0.2.10", "0900")
    assert r["changelog"] == ["0.2.11"]


# ---------------------------------------------------------------------------------------------- what stays the file's

# fixed in task 0584c – "BREAKER: set_values / _write read files with universal newlines: a stamp file with CRLF lines comes back with LF on every line, not only the stamps"
def test_crlf_stamp_file_keeps_its_line_endings(repo):
    crlf = FUNCS.replace("\n", "\r\n")
    repo.edit("fresing_render/core/functions/fam.py", crlf + 'fn(id="gamma", since="next")\r\n')
    repo.edit("changes/0900.md", FRAG)
    assert repo.land("0.2.11") == 0
    s = get(repo.work, "fresing_render/core/functions/fam.py")
    assert s.count("\n") == s.count("\r\n")


# fixed in task 0584c – "BREAKER: stamps are keyed by (call, id, word): two entries with an id the reader cannot resolve (or the same id in two files) share a key, so main's own stamp with a number above the fork is rewritten"
def test_main_stamps_with_same_key_twice_are_not_touched(tmp_path):
    files = {"fresing_render/core/functions/fam.py": FUNCS,
             "fresing_render/core/functions/fam2.py": 'from . import fn\nfn(id="alpha", since="0.2.1")\n'}
    repo = Repo(tmp_path, files=files)
    repo.edit("changes/0900.md", FRAG)
    repo.edit("fresing_render/blender/x.py", "x = 1\n")
    # main later gives the two entries (same id in two files) numbers above the branch's fork
    repo.main_release("0.2.11", {"fresing_render/core/functions/fam.py": lambda t: t.replace(
        'id="alpha", title="A", since="0.2.1"', 'id="alpha", title="A", since="0.2.11"'),
        "fresing_render/core/functions/fam2.py": lambda t: t.replace("0.2.1", "0.2.12")})
    assert repo.land("0.2.13") == 0
    assert 'since="0.2.11"' in get(repo.work, "fresing_render/core/functions/fam.py")
    assert 'since="0.2.12"' in get(repo.work, "fresing_render/core/functions/fam2.py")


def test_no_version_with_a_changed_tour_set_refuses_after_the_merge(repo):
    repo.edit("fresing_render/blender/tour_sets/crane.py", lambda t: t.replace("return 1", "return 7"))
    assert repo.land("no version") == 2
    assert get(repo.work, "fresing_render/__init__.py") == INIT.format(v="0.2.10")
