"""Task 0537b: the user guide's source is docs/guide/ (one file per chapter, 4 Motion and 5 Scene one per section);
tools/guide_carry.py carries a branch's edits of the old docs/USER-GUIDE.md into it."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from fresing_render.core import guide_source as G  # noqa: E402


def test_the_old_file_is_gone_and_the_folder_is_there():
    assert not os.path.exists(os.path.join(ROOT, "docs", "USER-GUIDE.md")), \
        "docs/USER-GUIDE.md is back: its text belongs in docs/guide/ (run tools/guide_carry.py after merging main)"
    names = [os.path.relpath(p, G.root_dir(ROOT)) for p in G.files(ROOT)]
    assert names[0] == "README.md" and names[1] == "000-head.md"
    assert any(n.endswith(os.path.join("-motion", "000-motion.md")) for n in names)
    assert any(n.endswith(os.path.join("-scene", "000-scene.md")) for n in names)
    assert len(names) > 40


def test_every_file_is_one_piece_named_after_its_anchor():
    """Cutting the joined text again gives each file's own text back – no file holds two chapters (or two sections of
    4 Motion / 5 Scene), none starts in the middle of one – and a file is named after its anchor."""
    text = G.text(ROOT)
    pieces = G.split(text)
    keys = G.keys_of(ROOT)
    assert [k for k, _f, _t in pieces] == [G.NOTES_KEY] + [k for k in keys if k != G.NOTES_KEY]
    for key, folder, body in pieces:
        path = keys[key]
        if key == G.NOTES_KEY:
            assert G.notes_of(open(path, encoding="utf-8").read()) == body
            continue
        assert open(path, encoding="utf-8", newline="").read() == body, path
        name = os.path.basename(path)
        assert name.split("-", 1)[1] == ("head" if key == G.HEAD_KEY else key) + ".md", path
        if folder:
            assert os.path.basename(os.path.dirname(path)).split("-", 1)[1] == folder, path


def test_split_and_join_give_the_text_back(tmp_path):
    text = G.text(ROOT)
    G.write(str(tmp_path), text)
    assert G.text(str(tmp_path)) == text
    assert len(G.line_map(str(tmp_path))) == text.count("\n")


def test_every_anchor_of_the_function_list_is_in_the_guide():
    from fresing_render.core import functions as F
    anchors = set(F.read_repo(ROOT)["anchors"])
    missing = sorted({f.guide for f in F.FUNCTIONS.values() if f.guide and f.guide not in anchors})
    assert not missing


# ---- tools/guide_carry.py ------------------------------------------------------------------------------------------

GUIDE = """<!--
notes line 1
-->

# Guide

intro

<a id="one"></a>
## One

one text
line b

<a id="motion"></a>
## 4 Motion

motion intro

<a id="joints"></a>
### Joints

joint text

<a id="poses"></a>
### Poses

pose text

<a id="scene"></a>
## 5 Scene

scene intro

<a id="tips"></a>
## Tips

tip text
"""


def _git(d, *args):
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=d, check=False,
                          capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path):
    """A repository with the old guide at 'base', a branch that edits it, and main that split it."""
    d = str(tmp_path)
    _git(d, "init", "-q", "-b", "main")
    os.makedirs(os.path.join(d, "docs"))
    with open(os.path.join(d, "docs", "USER-GUIDE.md"), "w", encoding="utf-8") as fh:
        fh.write(GUIDE)
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "base")
    _git(d, "branch", "task")
    # main: the split, then an edit of its own
    os.remove(os.path.join(d, "docs", "USER-GUIDE.md"))
    G.write(d, GUIDE)
    tips = G.keys_of(d)["tips"]
    with open(tips, "a", encoding="utf-8") as fh:
        fh.write("a tip main added\n")
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "split")
    return d


def _branch_edits(d, text):
    _git(d, "checkout", "-q", "task")
    with open(os.path.join(d, "docs", "USER-GUIDE.md"), "w", encoding="utf-8") as fh:
        fh.write(text)
    _git(d, "commit", "-qam", "branch edit")
    r = _git(d, "merge", "main")
    assert r.returncode != 0 and "USER-GUIDE.md" in r.stdout + r.stderr      # modify/delete conflict


def test_carry_puts_the_branch_edits_into_their_files(repo):
    import guide_carry
    text = (GUIDE.replace("one text\n", "one text, better\n")
            .replace("joint text\n", "joint text\n\n<a id=\"stacks\"></a>\n### Stacks\n\nstack text\n")
            .replace("<a id=\"poses\"></a>\n### Poses\n\npose text\n\n", "")
            .replace("notes line 1\n", "notes line 1\nnotes line 2\n"))
    _branch_edits(repo, text)
    said = []
    assert guide_carry.carry(repo, say=said.append) == 0, said
    keys = G.keys_of(repo)
    assert "poses" not in keys                                             # taken out by the branch
    stacks = os.path.relpath(keys["stacks"], repo)
    assert stacks == os.path.join("docs", "guide", "020-motion", "015-stacks.md")   # between Joints and Poses
    want = text.replace("tip text\n", "tip text\na tip main added\n")
    assert G.text(repo) == want                                            # both sides' edits, in order
    assert not os.path.exists(os.path.join(repo, "docs", "USER-GUIDE.md"))
    st = _git(repo, "status", "--porcelain").stdout
    assert "UD" not in st and "DU" not in st and "??" not in st          # resolved and staged
    assert _git(repo, "commit", "-qm", "merge main").returncode == 0


def test_carry_stops_on_a_real_conflict(repo):
    import guide_carry
    _branch_edits(repo, GUIDE.replace("tip text\n", "tip text\nthe branch's own tip\n"))
    said = []
    assert guide_carry.carry(repo, say=said.append) == 1
    assert any("tips" in s and "markers" in s for s in said), said
    tips = open(G.keys_of(repo)["tips"], encoding="utf-8").read()
    assert "<<<<<<< main" in tips and ">>>>>>> your branch" in tips and "the branch's own tip" in tips
    assert os.path.exists(os.path.join(repo, "docs", "USER-GUIDE.md"))     # nothing settled for you


def test_carry_dry_run_changes_nothing(repo):
    import guide_carry
    _branch_edits(repo, GUIDE.replace("one text\n", "one text, better\n"))
    before = G.text(repo)
    said = []
    assert guide_carry.carry(repo, dry_run=True, say=said.append) == 0
    assert G.text(repo) == before and any("010-one.md" in s for s in said)


def test_a_branch_that_never_touched_the_guide_only_drops_the_old_file(repo):
    import guide_carry
    _git(repo, "checkout", "-q", "task")
    with open(os.path.join(repo, "x.txt"), "w") as fh:
        fh.write("x")
    _git(repo, "add", "x.txt")
    _git(repo, "commit", "-qm", "other work")
    assert _git(repo, "merge", "-q", "--no-edit", "main").returncode == 0        # git removes it by itself
    assert guide_carry.carry(repo, say=lambda s: None) == 0


def test_6_animation_is_a_folder_of_sections():
    """Task 0721: 6 Animation is cut into one file per section (no 800-line first block), each named after its anchor
    and starting with a heading, so a link and the search land on the exact section."""
    keys = G.keys_of(ROOT)
    folder = os.path.join(G.root_dir(ROOT), "110-animation")
    files = sorted(os.listdir(folder))
    assert files[0] == "000-animation.md" and len(files) >= 20
    assert not os.path.exists(os.path.join(G.root_dir(ROOT), "110-animation.md"))
    for name in files[1:]:
        key = name[4:-3]
        assert key in keys and os.path.dirname(keys[key]) == folder
        first = open(os.path.join(folder, name), encoding="utf-8").read().splitlines()[:2]
        assert first[0] == f'<a id="{key}"></a>' and first[1].startswith("### "), name
    biggest = max(os.path.getsize(os.path.join(folder, n)) for n in files)
    assert biggest < 20000, "a section of 6 Animation grew past 20 kB: cut it"


def test_make_the_video_names_the_smallest_size_in_the_menu():
    with open(G.keys_of(ROOT)["queue-time-test"], encoding="utf-8") as page:
        size = next(line for line in page if "**Size**" in line)
    assert "Very small (480 × 270)" in size
