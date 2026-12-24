"""Task 0880a: the notes per area (docs/dev/, tasks/layout/) are found with tools/notes.py, CLAUDE.md is a map to them, and
a task sent back for a conflict in CLAUDE.md is told what to do. Made-up notes, so no other task's note can turn this red."""
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import notes  # noqa: E402

CABLES = """# Cables

Read this for: ropes.

## Modules

- **core/rope.py** (task 0001: a rope,
  on two lines)
- **core/air.py + jet.py** (the jet; asks rope.py for its middle line),
- **blender/air.py ops_air.py** – the nozzle in the scene

```bash
python3 tools/x.py   # stays with the note before it
```

## Learned the hard way

- **An Undo in the middle** stopped it (task 0002).
- Nothing in bold here: `undone` things, and a redo.
"""


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for d in ("docs/dev", "tasks/layout", "fresing_render/core"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "docs/dev/cables.md").write_text(CABLES, encoding="utf-8")
    (tmp_path / "docs/dev/sea.md").write_text("# Sea\n\n- **core/sea.py** (waves)\n", encoding="utf-8")
    (tmp_path / "tasks/layout/README.md").write_text("- **core/rope.py** the form, never a note\n", encoding="utf-8")
    (tmp_path / "tasks/layout/0900.md").write_text(
        "# 0900 – Knots\n\nArea: cables, sea\n\n- **core/knot.py** – a knot in a rope\n", encoding="utf-8")
    (tmp_path / "tasks/layout/0901.md").write_text("- **core/lost.py** – no area said\n", encoding="utf-8")
    (tmp_path / "fresing_render/core/bare.py").write_text('"""Bare: only a docstring."""\n', encoding="utf-8")
    monkeypatch.setattr(notes, "ROOT", str(tmp_path))
    return str(tmp_path)


def out(capsys, *args):
    code = notes.main(list(args))
    return code, capsys.readouterr().out


def test_a_module_gives_its_own_whole_note_and_who_names_it(repo, capsys):
    code, text = out(capsys, "core/rope.py")
    assert code == 0 and "[docs/dev/cables.md:7]\n- **core/rope.py** (task 0001: a rope,\n  on two lines)" in text
    assert "the nozzle" not in text and "the form" not in text
    assert "Also named in 1 other note(s)" in text and "core/air.py + jet.py" in text


def test_the_folder_tells_two_modules_of_one_name_apart(repo, capsys):
    assert "the jet;" in out(capsys, "core/air.py")[1]
    text = out(capsys, "blender/air.py")[1]
    assert "the nozzle in the scene" in text and "the jet;" not in text and "python3 tools/x.py" in text
    assert "the jet;" in out(capsys, "jet.py")[1]                 # a second name in one note
    assert "waves" in out(capsys, "blender/sea.py")[1]            # only the other folder has a note: better than nothing


def test_a_tasks_own_file_is_found_and_belongs_to_its_areas(repo, capsys):
    assert "a knot in a rope" in out(capsys, "knot.py")[1]
    for area in ("cables", "sea"):
        assert "a knot in a rope" in out(capsys, "--area", area)[1]
    assert "no area said" in out(capsys, "lost.py")[1]            # a forgotten Area: line loses nothing
    code, text = out(capsys)
    assert code == 0 and re.search(r"cables .*KB  0900", text) and "0901.md" in text.split("Without a line")[1]


def test_a_tasks_file_in_another_form_is_read_too(repo, capsys, tmp_path):
    """The files that landed on 24 Dec before this tool did: a list of files in a code block or set in, names in backticks."""
    (tmp_path / "tasks/layout/0902.md").write_text(
        "# 0902 – Wells\n\n```\ncore/well.py        the well – ``DEPTH``\n                    core/rope.py goes down it\n"
        "blender/well.py ops_well.py   the well in the scene\n```\nHand-over note: x.\n", encoding="utf-8")
    (tmp_path / "tasks/layout/0903.md").write_text(
        "# 0903\n\n    core/mill.py     a mill\n                     with sails\n    ui_mill.py       its panel\n", encoding="utf-8")
    (tmp_path / "tasks/layout/0904.md").write_text(
        "`core/kiln.py` + `bricks.py`,\n`tiles.py` – hot\n- `kiln.fire` = burns\n- `fresing_render/blender/oven.py`: asks\n"
        "  tools/bake.py for bread\n", encoding="utf-8")
    text = out(capsys, "core/well.py")[1]
    assert "[tasks/layout/0902.md:4]" in text and "goes down it" in text and "in the scene" not in text
    assert "in the scene" in out(capsys, "ops_well.py")[1] and "[tasks/layout/0902.md:4]" in out(capsys, "depth")[1]
    text = out(capsys, "mill.py")[1]
    assert "with sails" in text and "its panel" not in text and "its panel" in out(capsys, "blender/ui_mill.py")[1]
    for name in ("core/kiln.py", "bricks.py", "tiles.py"):
        assert "– hot" in out(capsys, name)[1].split("Also named")[0], name
    assert "for bread" in out(capsys, "blender/oven.py")[1]       # a wrapped line of a "- " note starts none


def test_words_and_a_module_without_a_note(repo, capsys):
    code, text = out(capsys, "undo")
    assert code == 0 and "An Undo in the middle" in text.split("\n")[1] and "`undone`" in text
    assert "`undone`" in out(capsys, "redo", "undo")[1] and "middle" not in out(capsys, "redo", "undo")[1]
    code, text = out(capsys, "core/bare.py")
    assert code == 0 and "No note starts with" in text and "Bare: only a docstring." in text
    assert out(capsys, "core/nowhere.py")[0] == 1 and out(capsys, "xyzzy")[0] == 1
    code, text = out(capsys, "--area", "moon")
    assert code == 1 and "cables, sea" in text


def test_much_text_is_named_not_printed():
    found = [("a.md", i, f"- **note {i}** " + "x" * 900) for i in range(5)]
    text = notes._show(found, 2000)
    assert "note 0" in text and "[a.md:4] note 4 … (not printed" in text and text.count("xxx" * 300) == 2


def test_claude_md_is_a_map_to_files_that_are_there():
    with open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8") as fh:
        text = fh.read()
    named = set(re.findall(r"docs/dev/([a-z-]+)\.md", text))
    assert {"cables", "joints", "github-runs", "merge-train", "new-function", "project-format"} <= named
    assert [n for n in named if not os.path.isfile(os.path.join(ROOT, "docs", "dev", n + ".md"))] == []
    s3 = text[text.index("\n## 3. "):text.index("\n## 4. ")]
    assert "tools/notes.py" in s3 and "tasks/layout/<task>.md" in s3
    # code and reports say "CLAUDE.md 8", "section 2" …: the numbers stay
    assert re.findall(r"(?m)^## (\d)\. ", text) == list("12345678")


def test_the_real_notes_answer_for_a_module_of_three_areas():
    for module, area in (("core/spool.py", "cables"), ("blender/form_window.py", "app"), ("core/gcode.py", "milling")):
        own, _ = notes.about(module)
        assert own and own[0][0] == f"docs/dev/{area}.md", module


def test_a_task_sent_back_for_claude_md_is_told_where_its_lines_go():
    import merge_train
    said = merge_train.claude_hint("a conflict with main in CLAUDE.md, fresing_render/b.py")
    assert "take main's version" in said and "tasks/layout/<task>.md" in said
    assert merge_train.claude_hint("a conflict with main in fresing_render/b.py") == ""


def test_a_long_claude_md_is_a_note_never_red():
    import ci_precheck
    assert ci_precheck.claude_note(ci_precheck.CLAUDE_KB * 1000) == []
    said = ci_precheck.claude_note(120_000)
    assert len(said) == 1 and "120 KB" in said[0] and "tasks/layout/" in said[0]
