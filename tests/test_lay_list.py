"""Task 0532e: the Lay line window's rules without Blender (core/lay_list.py)."""

import math

import numpy as np
import pytest

from fresing_render.core import lay_list as L

Y = (0.0, 1.0, 0.0)


def row(kind, name="", part=None):
    return L.Row(kind, name or kind, part=name or kind if part is None else part)


def test_a_new_station_goes_after_the_picked_row_a_start_on_top_the_sea_last():
    rows = []
    assert L.put(rows, -1, row(L.ROLLER, "A")) == 0
    assert L.put(rows, -1, row(L.SEA, part="")) == 1
    assert L.put(rows, 0, row(L.SPOOL, "COIL")) == 0
    assert L.put(rows, 1, row(L.ROLLER, "B")) == 2
    assert L.put(rows, 1, row(L.ROLLER, "C")) == 2
    assert L.put(rows, 4, row(L.ROLLER, "D")) == 4               # the sea picked: before it
    assert L.put(rows, 0, row(L.ROLLER, "E")) == 1               # the start picked: right after it
    assert [r.name for r in rows] == ["COIL", "E", "A", "C", "B", "D", "SEA"]
    assert L.put(rows, 3, row(L.SPOOL, "COIL 2")) == 0 and len(rows) == 7        # a second start takes its place
    assert L.put(rows, 3, row(L.END, "DECK")) == 6 and len(rows) == 7


def test_only_the_stations_between_start_and_end_move():
    rows = [row(L.SPOOL), row(L.SHEAVE), row(L.ROLLER), row(L.SEA)]
    assert L.move(rows, 1, 1) == 2 and [r.kind for r in rows][1:3] == [L.ROLLER, L.SHEAVE]
    assert L.move(rows, 2, 1) == 2 and L.move(rows, 1, -1) == 1 and L.move(rows, 0, 1) == 0
    assert not L.can_move(rows, -1, 1) and not L.can_move(rows, 3, 1)


@pytest.mark.parametrize("kinds, words, marks, wait", [
    ([], "empty", (), True),
    ([L.SHEAVE, L.CHUTE], "no start", (0,), True),
    ([L.SPOOL], "starts on", (), True),
    ([L.SPOOL, L.SEA], "hang from", (0, 1), True),
    ([L.SPOOL, L.SHEAVE, L.TENSIONER, L.SEA], "hang from", (2, 3), False),
])
def test_what_the_list_says_by_itself(kinds, words, marks, wait):
    f = L.list_fault([row(k, f"{k} {i}") for i, k in enumerate(kinds)])
    assert words in f.text and f.wait == wait and (not marks or f.rows == marks)


def test_the_same_part_twice_in_a_row_and_a_good_list():
    rows = [row(L.SPOOL), row(L.SHEAVE, "S"), row(L.CHUTE, "C"), row(L.CHUTE, "C")]
    f = L.list_fault(rows)
    assert f.rows == (2, 3) and "Remove row 4" in f.text and not f.wait
    assert L.list_fault(rows[:3]) is None
    assert L.list_fault([rows[0], rows[1], rows[2], rows[1]]) is None        # (not in a row: a second pass is allowed)


def test_the_shortest_line_picks_the_sides():
    """Over a roller in line, over the next, under a sheave that brings it up."""
    w = {"axis": Y, "radius": 0.2, "at": None, "only": None}
    pts = L.sides((0, 0, 0.2), [dict(w, centre=(2, 0, 0)), dict(w, centre=(4, 0, 0))], (6, 0, 0.2))
    assert all(p[2] == pytest.approx(0.2, abs=1e-6) for p in pts)
    up = L.sides((0, 0, 0), [dict(w, centre=(2, 0, 1.0)), dict(w, centre=(4, 0, 1.0), at=(4, 0, 1.2))], None)
    assert up[0][2] < 1.0                                        # (the straight way up passes below it: under it)


def test_a_chute_is_met_where_its_surface_begins():
    """A chute's surface faces up and aft: the rollers before it carry the cable on top, not on their underside (the
    first version aimed at the surface's middle, far below, and went under the rollers)."""
    chute = {"centre": (0, 0, -3), "axis": Y, "radius": 3.0, "at": None, "only": (-math.sin(0.8), 0, math.cos(0.8)),
             "half": 0.8}
    w = {"axis": Y, "radius": 0.2, "at": None, "only": None}
    pts = L.sides((9, 0, 0), [dict(w, centre=(6, 0, -0.2)), dict(w, centre=(4, 0, -0.2)), chute], None)
    assert pts[0][2] == pytest.approx(0, abs=0.01) and pts[1][2] == pytest.approx(0, abs=0.01)
    assert pts[2][2] > -0.3


def test_a_side_is_the_one_core_paths_has():
    from fresing_render.core import paths as P
    c, x = np.array([1.0, 2.0, 3.0]), np.array([1.0, 0.0, 0.0])
    for side in (1, -1):
        q = L.side_point(c, np.array(Y), 0.5, side, x)
        assert np.linalg.norm(q - c) == pytest.approx(0.5)
        assert P._side(q, c, np.array(Y), x) == side


def test_where_the_cable_comes_off_a_carousel():
    p, rho = L.carousel_leave((0, 0, 0), (0, 0, 1), 0.5, 1.0, 2.0, (5, 1.5, 2), Y, 0.06)
    assert rho == pytest.approx(1.5) and p[2] == pytest.approx(0.5)
    assert math.hypot(p[0], p[1]) == pytest.approx(1.5) and p[0] < 0        # on the turn, before it comes off
    assert L.carousel_leave((0, 0, 0), (0, 0, 1), 0.5, 1.0, 2.0, (5, 0.5, 2), Y, 0.06) is None      # inside the core
    assert L.carousel_leave((0, 0, 0), (0, 0, 1), 0.5, 1.0, 2.0, (5, 2.5, 2), Y, 0.06) is None      # outside the rim


def test_two_lay_lanes_are_not_one_line():
    up = (0, 0, 1)
    one = [[((0, 0, 0), up), ((1, 0, 0), up)], [((3, 0, 0), up), ((4, 0, 0), up)]]
    line = L.common_line(one, 0.06, (9, 0, 0))
    assert line is not None and line.dir[0] == pytest.approx(-1) and line.point[2] == pytest.approx(0.06)
    assert L.common_line([one[0], [((3, 2, 0), up), ((4, 2, 0), up)]], 0.06, (9, 0, 0)) is None
    assert L.on_line(line, (6, 0, -0.2), Y, 0.2, 1.0, 0.06)
    assert not L.on_line(line, (6, 0, -0.25), Y, 0.2, 1.0, 0.06)            # 5 cm below: it does not touch
    assert not L.on_line(line, (6, 0.8, -0.2), Y, 0.2, 1.0, 0.06)           # beside the line
    assert not L.on_line(line, (6, 0, -0.2), (1, 0, 0), 0.2, 1.0, 0.06)     # lies along it


def test_which_rows_a_place_on_the_route_lies_between():
    starts, owners = [0.0, 1.0, 5.0, 8.0, 12.0], [0, 1, 2, 2, 3]            # (row 2: a tensioner's two rollers)
    assert L.between(starts, owners, 3.0, 5) == (1, 2)
    assert L.between(starts, owners, 6.0, 5) == (2,)
    assert L.between(starts, owners, 9.0, 5) == (2, 3)
    assert L.between(starts, owners, 20.0, 5) == (3, 4) and L.between(starts, owners, 20.0, 4) == (3,)


def test_the_solvers_words_say_the_rows():
    text, rows = L.contact_words("the cable goes round contact 2 more than 350°; Contact 9", {2: (4, "SHEAVE")})
    assert text == "the cable goes round row 5 'SHEAVE' more than 350°; Contact 9" and rows == (4,)


def test_a_cut_says_what_to_add_and_where():
    rows = [row(L.SPOOL, "COIL"), row(L.SHEAVE, "SHEAVE"), row(L.CHUTE, "CHUTE")]
    t = L.cut_words(0.015, 4.4, "PAD", "TENSIONER", rows, (1, 2), True)
    assert "15 mm into 'PAD' (in 'TENSIONER'), 4.4 m after row 2 'SHEAVE', before row 3 'CHUTE'" in t
    assert "Add 'TENSIONER' between rows 2 and 3" in t
    assert "roller or sheave" in L.cut_words(0.015, 4.4, "HULL", "", rows, (2,), False)
    assert "Other side" in L.cut_words(0.015, 4.4, "HULL", "", rows, (1, 2), False, "CHUTE")


def test_the_reel_and_the_route():
    full = L.coil_length(1.0, 1.96, 0.48, 0.12)
    assert full == pytest.approx(4 * math.pi * (1.9 ** 2 - 1.06 ** 2) / 0.12)
    part = L.coil_length(1.0, 1.96, 0.48, 0.12, leave=1.54)
    assert part == pytest.approx(227.7, abs=0.1)                 # (as the app winds the test carousel)
    assert L.coil_length(1.0, 1.96, 0.36, 0.12, leave=1.9) == pytest.approx(0.75 * full)      # (3 layers: outwards)
    assert L.coil_length(1.0, 1.05, 0.48, 0.12) == 0.0 and L.coil_length(1.0, 2.0, 0.1, 0.12) == 0.0
    assert L.coil_length(0.3, 0.5, 1.0, 0.1, drum=True) == pytest.approx(10 * 2 * math.pi * (0.35 + 0.45))
    assert L.reel_words(119.5, 228.0) == ("Route 119.5 m  ·  on the reel 228 m", False)
    text, short = L.reel_words(300.0, 228.0)
    assert short and "72.0 m too short" in text
    assert L.reel_words(10.0, None) == ("Route 10.0 m", False)


def test_a_box_the_line_or_the_coils_top_misses_is_left_out():
    line = L.Line((0.0, 0.0, 2.0), (1.0, 0.0, 0.0))
    assert L.line_meets_box(line, (5, -1, 1), (6, 1, 3))
    assert L.line_meets_box(line, (-9, 0, 2), (-8, 1, 3))                 # touching, behind the line's point
    assert not L.line_meets_box(line, (5, -1, 2.1), (6, 1, 3))
    slant = L.Line((0.0, 0.0, 0.0), (0.6, 0.0, 0.8))
    assert L.line_meets_box(slant, (2.9, -1, 3.9), (3.1, 1, 4.1)) and not L.line_meets_box(slant, (2.9, -1, 4.2), (3.1, 1, 5))
    assert L.plane_meets_box((0, 0, 2), (0, 0, 1), (5, 5, 1), (6, 6, 3))
    assert not L.plane_meets_box((0, 0, 2), (0, 0, 1), (5, 5, 2.1), (6, 6, 3))
    assert not L.plane_meets_box((0, 0, 2), (0, 0, -1), (5, 5, 0), (6, 6, 1.9))
