"""Task 0536a: ``tools/units_inventory.py`` – the study's inventory as a tool that says what is left per units lane
(0536e–h tick it down). Plain Python, no Blender; ~5 s."""

from __future__ import annotations

import ast
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import units_inventory as UI  # noqa: E402


def test_it_runs_and_prints_every_lane(tmp_path, capsys):
    csv_path, md_path = tmp_path / "inv.csv", tmp_path / "inv.md"
    assert UI.main(["--csv", str(csv_path), "--md", str(md_path)]) == 0
    out = capsys.readouterr().out
    for lane in UI.LANES + UI.OTHER:
        assert lane in out
    assert "total" in out
    assert csv_path.read_text(encoding="utf-8").count("\n") > 1000
    assert "## Settings (properties) by kind" in md_path.read_text(encoding="utf-8")


def test_lanes_count_hand_written_units_and_helper_calls():
    helper: list = []
    rows, props = UI.run(helper)
    counts = UI.lanes(rows, props, helper)
    for lane in UI.LANES:
        assert counts[lane]["texts"] > 0, lane                       # every U4 task has work today
    assert sum(c["through units"] for c in counts.values()) >= 10   # the 0536a _mm() formatters
    assert not any(r["file"] == "core/units.py" for r in rows)       # the helper's own words are its job
    assert UI.lane_of("lifting") == "lifting (0536e)" and UI.lane_of("motion").endswith("(0536g)")
    assert UI.lane_of("welds") == "the rest (0536h)"


def test_a_text_through_the_helper_is_no_longer_counted():
    src = ('def a(v):\n    return f"{v * 1000:.1f} mm"\n\n'
           'def b(v):\n    return units.show(v, "size", unit="mm")\n')
    rows, props, helper = [], [], []
    UI.Finder("blender/lifting.py", rows, props, helper).visit(ast.parse(src))
    assert [r["unit"] for r in rows] == ["mm"] and len(helper) == 1
    assert UI.lane_of(helper[0]["area"]) == "lifting (0536e)"
