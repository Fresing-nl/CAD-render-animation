"""Prep 0585f: the Settings window's pages and sections (``core/settings_pages.py``, ``blender/ui_settings.py``) and
preferences declared in their own module (``prefs.gather``). The proof of the move: every row every tab draws is the
same as on main before it (``tests/data/settings_rows_0585f.txt``, made by ``tools/settings_rows.py`` from main)."""

import os
import subprocess
import sys

import pytest

from fresing_render.core import settings_pages as SP

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _d(layout, context, p):
    pass


def test_problems_are_plain():
    pages = [SP.Page("a", "A", "X", 10), SP.Page("b", "B", "X", 10), SP.Page("a", "A2", "X", 30, gap="dots")]
    secs = [SP.Section("a", "one", 10, _d), SP.Section("a", "two", 10, _d), SP.Section("a", "one", 20, _d),
            SP.Section("nope", "x", 10, _d), SP.Section("b", "y", 10, "not a function"),
            SP.Section("b", "z", 20, _d, gap="wide")]
    text = " | ".join(SP.problems(pages, secs))
    for want in ("same order 10", "key 'a'", "gap 'dots'", "same order 10: give one a free number",
                 "key 'one'", "nobody declares: 'nope'", "not a function", "gap 'wide'"):
        assert want in text, want


def test_ordered_by_number_then_key():
    secs = [SP.Section("a", "b", 20, _d), SP.Section("a", "a", 20, _d), SP.Section("a", "c", 10, _d)]
    assert [s.key for s in SP.ordered(secs)] == ["c", "a", "b"]


def test_every_tab_draws_the_rows_of_main(tmp_path):
    pytest.importorskip("bpy")
    out = tmp_path / "rows.txt"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "settings_rows.py"), str(out), "--repo", ROOT],
                   check=True, cwd=ROOT, timeout=300)
    want = open(os.path.join(HERE, "data", "settings_rows_0585f.txt"), encoding="utf-8").read().splitlines()
    got = out.read_text(encoding="utf-8").splitlines()
    import difflib
    diff = list(difflib.unified_diff(want, got, "main", "now", lineterm="", n=1))
    assert not diff, "\n".join(diff[:60])


def test_declared_prefs_are_on_the_class():
    bpy = pytest.importorskip("bpy")  # noqa: F841
    import fresing_render
    fresing_render.register()
    try:
        from fresing_render.blender import prefs
        names = {p.identifier for p in prefs.FRESING_AP_prefs.bl_rna.properties}
        assert {"import_ask", "import_saved", "joint_arrow_slide", "joint_arrow_size"} <= names
        assert prefs.FROM["joint_arrow_slide"] == "joint_show" and prefs.FROM["import_ask"] == "import_settings"
        assert "import_ask" not in prefs.OWN
        assert prefs.gather() == prefs.FROM                      # the same again changes nothing
    finally:
        fresing_render.unregister()
