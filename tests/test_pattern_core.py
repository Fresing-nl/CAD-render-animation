"""Task 0798: where the copies of a pattern stand (core/pattern.py, no Blender)."""
import importlib.util
import math
import sys
from pathlib import Path

import pytest

P = Path(__file__).resolve().parents[1] / "fresing_render" / "core" / "pattern.py"
spec = importlib.util.spec_from_file_location("fr_pattern_core", P)
core = importlib.util.module_from_spec(spec)
sys.modules["fr_pattern_core"] = core
spec.loader.exec_module(core)

SIZE = (2.0, 1.0, 3.0)
FOOT = (10.0, 20.0, 0.5)


def put(slot, p):
    m = core.matrix(slot, FOOT)
    return tuple(sum(m[r][c] * v for c, v in enumerate((*p, 1.0))) for r in range(3))


def test_row_counts_the_original_and_starts_beside_it():
    got = core.slots({"layout": "ROW", "count": 4, "dist": 5.0}, FOOT, SIZE)
    assert [s.key for s in got] == ["1", "2", "3"]
    assert [round(s.pos[0], 9) for s in got] == [15.0, 20.0, 25.0]
    assert all(s.pos[1:] == FOOT[1:] for s in got)
    assert put(got[0], FOOT) == pytest.approx(got[0].pos)


@pytest.mark.parametrize("measure,value,step", [("MIDDLES", 5.0, 5.0), ("GAP", 1.5, 3.5), ("TOTAL", 12.0, 2.5),
                                                ("MIDDLES", -5.0, -5.0), ("GAP", -1.5, -3.5), ("TOTAL", -12.0, -2.5)])
def test_the_three_ways_to_say_how_far(measure, value, step):
    got = core.slots({"layout": "ROW", "count": 5, "dist": value, "measure": measure}, FOOT, SIZE)
    assert got[0].pos[0] - FOOT[0] == pytest.approx(step)
    if measure == "TOTAL":                       # outside of the first to outside of the last
        assert abs(got[-1].pos[0] - FOOT[0]) + SIZE[0] == pytest.approx(12.0)
    p = core.pitch(value, measure, 5, SIZE[0])
    assert core.value_of(p, measure, 5, SIZE[0]) == pytest.approx(value)


def test_direction_y_up_and_turned():
    assert core.slots({"count": 2, "axis": "Y", "dist": 3}, FOOT, SIZE)[0].pos == pytest.approx((10, 23, 0.5))
    assert core.slots({"count": 2, "axis": "Z", "dist": 3}, FOOT, SIZE)[0].pos == pytest.approx((10, 20, 3.5))
    a = core.slots({"count": 2, "axis": "X", "angle": math.radians(90), "dist": 3}, FOOT, SIZE)[0].pos
    assert a == pytest.approx((10, 23, 0.5))
    # the free space along Y is measured with the size along Y
    g = core.slots({"count": 2, "axis": "Y", "dist": 1, "measure": "GAP"}, FOOT, SIZE)[0].pos
    assert g == pytest.approx((10, 22, 0.5))


def test_grid():
    got = core.slots({"layout": "GRID", "count": 3, "count2": 2, "dist": 5, "dist2": 4}, FOOT, SIZE)
    assert len(got) == 5
    by = {s.key: s.pos for s in got}
    assert by["2,1"] == pytest.approx((20, 24, 0.5)) and "0,0" not in by


def test_circle_whole_part_and_turned():
    s = {"layout": "CIRCLE", "count": 4, "radius": 10.0}
    got = core.slots(s, FOOT, SIZE)
    assert got[1].pos == pytest.approx((30, 20, 0.5)) and got[1].turn == pytest.approx(math.pi)
    assert all(math.dist(g.pos, (20, 20, 0.5)) == pytest.approx(10) for g in got)
    assert all(g.turn == 0 for g in core.slots({**s, "turn_with": False}, FOOT, SIZE))
    half = core.slots({**s, "count": 3, "sweep": math.pi}, FOOT, SIZE)
    assert half[-1].pos == pytest.approx((30, 20, 0.5)) and len(half) == 2


def test_line_spread_by_distance_and_closed():
    line = ((0, 0, 0), (10, 0, 0), (10, 10, 0))
    got = core.slots({"layout": "LINE", "line": line, "count": 3, "measure": "TOTAL"}, FOOT, SIZE)
    assert [g.pos for g in got] == [pytest.approx((0, 0, 0)), pytest.approx((10, 0, 0)), pytest.approx((10, 10, 0))]
    assert got[1].turn == pytest.approx(math.pi / 2)          # at the corner: the piece that starts there
    got = core.slots({"layout": "LINE", "line": line, "dist": 6.0, "measure": "MIDDLES"}, FOOT, SIZE)
    assert len(got) == 4 and got[2].pos == pytest.approx((10, 2, 0))
    ring = (*line, (0, 10, 0), (0, 0, 0))
    got = core.slots({"layout": "LINE", "line": ring, "count": 4, "measure": "TOTAL"}, FOOT, SIZE)
    assert len({tuple(round(v, 6) for v in g.pos) for g in got}) == 4


def test_problems_in_words():
    assert "2 or more" in core.problem({"count": 1}, SIZE)
    assert "distance is 0" in core.problem({"count": 3, "dist": 0.0}, SIZE)
    assert "not longer" in core.problem({"count": 3, "dist": 1.0, "measure": "TOTAL"}, SIZE)
    assert "no line" in core.problem({"layout": "LINE"}, SIZE)
    assert "at most" in core.problem({"layout": "GRID", "count": 1000, "count2": 1000}, SIZE)
    assert "radius" in core.problem({"layout": "CIRCLE", "radius": 0.0}, SIZE)
    assert core.problem({"count": 5, "dist": 0.001, "measure": "GAP"}, SIZE) == ""


def test_overlap():
    assert core.overlap({"count": 3, "dist": 1.5}, SIZE) == pytest.approx(0.5)
    assert core.overlap({"count": 3, "dist": 2.0}, SIZE) == 0
    assert core.overlap({"layout": "GRID", "count": 3, "count2": 2, "dist": 5, "dist2": .4}, SIZE) == pytest.approx(.6)
    assert core.overlap({"layout": "CIRCLE", "count": 60, "radius": 3.0}, SIZE) > 0


def test_a_changed_pattern_keeps_its_copies():
    old = [s.key for s in core.slots({"layout": "GRID", "count": 2, "count2": 2}, FOOT, SIZE)]
    new = [s.key for s in core.slots({"layout": "GRID", "count": 4, "count2": 2}, FOOT, SIZE)]
    assert core.matched(old, new, True) == {k: k for k in old}
    assert core.matched(["1", "2", "3"], ["1,0", "0,1"], False) == {"1": "1,0", "2": "0,1"}


def test_click_in_the_preview_and_the_outline():
    s = core.Slot("1", (5.0, 0.0, 0.0), math.pi / 2)
    assert core.hit(s, SIZE, (5, 0, 10), (0, 0, -1)) == pytest.approx(7)
    assert core.hit(s, SIZE, (5.9, 0, 10), (0, 0, -1)) is None       # turned: 1 m wide along X
    assert core.hit(s, SIZE, (5, .9, 10), (0, 0, -1)) == pytest.approx(7)
    pts = core.box_lines(s, SIZE)
    assert len(pts) == 24 and max(p[2] for p in pts) == 3.0


def test_beside_the_line_is_to_its_left():
    s = {"layout": "LINE", "count": 3, "measure": "TOTAL", "line": ((0, 0, 0), (10, 0, 0)), "turn_with": False}
    a = core.slots(s, (0, 0, 0), (1, 1, 1))
    b = core.slots({**s, "offset": 2.0}, (0, 0, 0), (1, 1, 1))
    assert [tuple(round(q - p, 6) for p, q in zip(x.pos, y.pos)) for x, y in zip(a, b)] == [(0, 2, 0)] * 3
