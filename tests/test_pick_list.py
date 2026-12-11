"""Prep 0553c: the "Pick from list" rows and box (core/pick_list.py, no Blender)."""

from fresing_render.core import pick_list as pl

CHAIN = ["CRANE", "TROLLEY.ASM", "WHEEL SET", "WHEEL"]


def test_rows_levels_then_behind():
    r = pl.rows(CHAIN, [("BOOM", "CRANE"), ("RAIL", "")], picked_depth=1)
    kinds = [x.kind for x in r]
    assert kinds == ["head", "level", "level", "level", "level", "head", "behind", "behind"]
    assert r[1].note == pl.TOP_TEXT and r[1].depth == 0
    assert [x.depth for x in r[1:5]] == [0, 1, 2, 3]
    assert [x.picked for x in r[1:5]] == [False, True, False, False]
    assert r[6].note == "in CRANE" and r[7].note == ""
    assert r[6].index == 0 and r[7].index == 1


def test_no_behind_no_heading_and_cap():
    assert [x.kind for x in pl.rows(CHAIN, [])].count("head") == 1
    many = [(f"P{i}", "A") for i in range(20)]
    assert sum(1 for x in pl.rows(CHAIN, many) if x.kind == "behind") == pl.MAX_BEHIND


def test_part_alone_has_no_top_note():
    r = pl.rows(["LOOSE PART"], [])
    assert r[1].note == "" and r[1].kind == "level"


def test_long_names_are_cut():
    r = pl.rows(["X" * 80], [])
    assert len(r[1].text) == pl.NAME_CHARS and r[1].text.endswith("…")


def test_layout_next_to_pointer_and_row_at():
    r = pl.rows(CHAIN, [("BOOM", "CRANE")])
    b = pl.layout(r, (400, 500), (1600, 1000))
    assert b.x > 400 and b.y + b.h <= 1000 and b.y >= 0
    # the top level row is level with the pointer
    top_row = 1
    assert b.tops[top_row] - b.heights[top_row] < 500 <= b.tops[top_row]
    assert pl.row_at(b, r, b.x + 20, 500) == top_row
    for i, (t, hh) in enumerate(zip(b.tops, b.heights)):
        got = pl.row_at(b, r, b.x + 30, t - hh / 2)
        assert got == (i if r[i].pickable else -1)
    assert pl.row_at(b, r, b.x - 5, 500) == -1


def test_layout_flips_left_and_stays_in_the_region():
    r = pl.rows(CHAIN, [(f"P{i}", "A") for i in range(8)])
    b = pl.layout(r, (1590, 10), (1600, 1000), s=1.25)
    assert b.x + b.w <= 1600 and b.x < 1590
    assert b.y >= 0 and b.y + b.h <= 1000


def test_step_skips_headings():
    r = pl.rows(CHAIN, [("BOOM", "CRANE")])
    assert pl.step(r, -1, True) == 1
    assert pl.step(r, 4, True) == 6           # over the heading
    assert pl.step(r, 6, True) == 6           # stops at the end
    assert pl.step(r, 1, False) == 1
    assert pl.step(r, -1, False) == 6


def test_unique_behind():
    hits = [(1.0, "FRONT"), (1.2, "FRONT"), (2.0, "B"), (2.1, "B"), (1.5, "A"), (3.0, "C")]
    assert pl.unique_behind(hits, "FRONT") == ["A", "B", "C"]
    assert pl.unique_behind(hits, "FRONT", limit=2) == ["A", "B"]
