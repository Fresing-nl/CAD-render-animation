"""Task 0618: from a plan's lines to walls (``core/workshop_trace.py``) – walls from a layer, snapping, a wall's side.

The plan is study 0571's invented two-room workshop, drawn as an architect would (``tasks/0571/plan/workshop_plan.dxf``)
and read into plan lines by the study's reader: ``tests/data/workshop/plan_lines.json`` holds ``[layer, x0, y0, x1, y1]``
in metres – the shape 0619's reader hands over. Its truth: corners A (0, 0) B (26, 0) C (40, 0) D (40, 22) E (26, 22)
F (0, 22); six outer walls 0.30 thick and the wall B–E 0.20 thick; seven door gaps at floor level; at B and E the inner
wall meets the outer walls – a break in the lines there is no opening.
"""

from __future__ import annotations

import json
import math
import os
import random
import time

import numpy as np
import pytest

from fresing_render.core import workshop as W, workshop_trace as T

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = {"A": (0.0, 0.0), "B": (26.0, 0.0), "C": (40.0, 0.0), "D": (40.0, 22.0), "E": (26.0, 22.0), "F": (0.0, 22.0)}
WALLS = {("A", "B"): 0.30, ("B", "C"): 0.30, ("C", "D"): 0.30, ("D", "E"): 0.30, ("E", "F"): 0.30, ("F", "A"): 0.30,
         ("B", "E"): 0.20}
DOORS = [(9.0, 0.0, 5.0), (20.5, 0.0, 1.0), (33.0, 0.0, 4.0), (38.0, 0.0, 1.0), (3.0, 22.0, 1.0), (0.0, 11.0, 4.0),
         (26.0, 4.0, 2.0)]                        # where each door's middle is, and its width


@pytest.fixture(scope="module")
def plan():
    with open(os.path.join(HERE, "data", "workshop", "plan_lines.json")) as f:
        return [tuple(s) for s in json.load(f)["segments"]]


def named(traced, truth=TRUTH, tol=0.001) -> dict:
    """The traced corners by the truth's names: {traced index: name}; every corner within ``tol``."""
    out = {}
    for i, (x, y) in enumerate(traced.nodes):
        name = min(truth, key=lambda k: math.hypot(truth[k][0] - x, truth[k][1] - y))
        assert math.hypot(truth[name][0] - x, truth[name][1] - y) < tol, (x, y)
        out[i] = name
    assert len(set(out.values())) == len(out) == len(truth)
    return out


def doors_of(traced) -> list:
    out = []
    for wi, at, width in traced.openings:
        i, j, _t = traced.walls[wi]
        (ax, ay), (bx, by) = traced.nodes[i], traced.nodes[j]
        L = math.hypot(bx - ax, by - ay)
        out.append((round(ax + (bx - ax) * at / L, 3), round(ay + (by - ay) * at / L, 3), round(width, 3)))
    return sorted(out)


def moved(segments, angle=0.0, dx=0.0, dy=0.0):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(l, x0 * c - y0 * s + dx, x0 * s + y0 * c + dy, x1 * c - y1 * s + dx, x1 * s + y1 * c + dy)
            for l, x0, y0, x1, y1 in segments]


# ----------------------------------------------------------------------------------------------------------------------
# walls from a layer
# ----------------------------------------------------------------------------------------------------------------------

def test_the_study_plan_gives_seven_of_seven_walls_and_every_door(plan):
    assert len(plan) == 674 and sum(s[0] == "A-WALL" for s in plan) == 126
    t = time.perf_counter()
    traced = T.walls_from_layer(plan, "A-WALL")
    took = time.perf_counter() - t
    name = named(traced)
    got = {frozenset((name[i], name[j])): t_ for i, j, t_ in traced.walls}
    assert got == {frozenset(k): pytest.approx(v, abs=0.001) for k, v in WALLS.items()}      # 7 of 7, none extra
    assert doors_of(traced) == sorted(DOORS)                # every door gap; none at B and E where the walls join
    assert traced.lines == 126 and traced.unused == 62      # jambs, the sills' ends, the corners' diagonals
    assert traced.words() == "7 walls and 7 openings found. 62 other lines on the layer left out (door jambs and the like)."
    assert took < 0.5


def test_the_traced_walls_make_a_workshop(plan):
    ws = T.walls_from_layer(plan, "A-WALL").to_workshop(eaves=7.0, roof="pitched", name="From the plan")
    assert W.check(ws) == []
    rooms = sorted(round(i.area, 3) for i in W.layout(ws))
    assert rooms == [308.0, 572.0] and all(r.eaves == 7.0 and r.roof == "pitched" for r in ws.rooms)
    assert sorted((o.kind, o.width) for o in ws.openings) == [("door", 1.0)] * 3 + [("double", 2.0)] + [
        ("roller", 4.0), ("roller", 4.0), ("roller", 5.0)]
    assert all(o.height <= 6.5 and o.sill == 0.0 for o in ws.openings)
    parts = W.parts(ws, "full")
    assert sum(n.startswith("wall ") for n in parts) == 7 and sum(n.endswith(" leaf") for n in parts) == 7
    assert W.from_data(json.loads(json.dumps(W.to_data(ws)))) == ws
    # a low shed from the same lines: the doors are cut down to fit under the eaves
    low = T.walls_from_layer(plan, "A-WALL").to_workshop(eaves=2.4)
    assert W.check(low) == [] and max(o.height for o in low.openings) <= 1.9


def test_other_layers_and_no_layer(plan):
    assert T.walls_from_layer(plan, "A-DIMS").walls == [] and T.walls_from_layer(plan, "no such layer").lines == 0
    nothing = T.walls_from_layer([])
    assert nothing.walls == [] and nothing.words().startswith("No walls found on this layer: a wall is two parallel "
                                                              "lines 8 to 60 cm apart.")
    assert W.check(nothing.to_workshop()) == [] and W.parts(nothing.to_workshop()) == {}
    # lines that are no numbers or have no length are left out, not raised
    junk = [("A-WALL", 0, 0, float("nan"), 1), ("A-WALL", 1, 1, 1, 1), ("A-WALL", 0, 0, 0.01, 0)]
    assert T.walls_from_layer(junk).walls == []
    wall = [l for l in plan if l[0] == "A-WALL"]
    assert doors_of(T.walls_from_layer(wall + junk)) == sorted(DOORS)


@pytest.mark.parametrize("angle, dx, dy", [(0, 0, 0), (90, 0, 0), (30, 0, 0), (-73.3, 120.5, -45.25), (180, 5000, 5000),
                                           (12.34, -900, 2500)])
def test_a_plan_turned_and_moved_gives_the_same_walls(plan, angle, dx, dy):
    wall = moved([l for l in plan if l[0] == "A-WALL"], angle, dx, dy)
    random.Random(5).shuffle(wall)
    wall = [(l, x1, y1, x0, y0) if k % 3 == 0 else (l, x0, y0, x1, y1) for k, (l, x0, y0, x1, y1) in enumerate(wall)]
    traced = T.walls_from_layer(wall)
    truth = {k: tuple(moved([("", *p, *p)], angle, dx, dy)[0][1:3]) for k, p in TRUTH.items()}
    name = named(traced, truth, tol=0.002)
    assert {frozenset((name[i], name[j])): round(t, 3) for i, j, t in traced.walls} == {frozenset(k): v
                                                                                       for k, v in WALLS.items()}
    assert sorted(round(o[2], 3) for o in traced.openings) == sorted(d[2] for d in DOORS)


@pytest.mark.parametrize("make", [W.example, lambda: W.rectangle(30, 12, 6.0), lambda: W.rectangle(3, 4, 2.4)])
def test_a_workshop_drawn_as_a_plan_is_traced_back(make):
    ws = make()
    lines = T.lines_of(ws)
    assert all(l[0] == "A-WALL" and len(l) == 5 for l in lines)
    traced = T.walls_from_layer(lines)
    name = named(traced, {k: tuple(p) for k, p in ws.nodes.items()})
    assert {frozenset((name[i], name[j])): t for i, j, t in traced.walls} == {frozenset((w.a, w.b)): w.thickness
                                                                              for w in ws.walls}
    floor = sorted(o.width for o in ws.openings if o.sill == 0.0)
    assert sorted(o[2] for o in traced.openings) == pytest.approx(floor)
    back = traced.to_workshop(eaves=ws.rooms[0].eaves)
    assert sorted(round(i.area, 6) for i in W.layout(back)) == sorted(round(i.area, 6) for i in W.layout(ws))


def test_a_t_joint_drawn_with_one_face_running_through():
    # the outer wall's outer face runs through; its inner face stops for the wall that joins it – no opening there
    lines = [("W", 0, 0, 12, 0), ("W", 0, 0.3, 5.9, 0.3), ("W", 6.1, 0.3, 12, 0.3),          # the outer wall
             ("W", 5.9, 0.3, 5.9, 6), ("W", 6.1, 0.3, 6.1, 6)]                               # the wall joining it
    traced = T.walls_from_layer(lines)
    assert traced.openings == [] and sorted(round(t, 3) for _i, _j, t in traced.walls) == [0.2, 0.3, 0.3]
    assert (6.0, 0.15) in [(round(x, 6), round(y, 6)) for x, y in traced.nodes]              # split at the joint
    # the same with both faces broken there (some drawings do): still a joint, the gap is as wide as the wall
    lines[0:1] = [("W", 0, 0, 5.9, 0), ("W", 6.1, 0, 12, 0)]
    assert T.walls_from_layer(lines).openings == []
    # … but a real door beside the joint is found
    lines += [("W", 12, 0, 12, 0.3)]
    lines[0:2] = [("W", 0, 0, 2, 0), ("W", 3, 0, 5.9, 0), ("W", 6.1, 0, 12, 0)]
    lines[3:4] = [("W", 0, 0.3, 2, 0.3), ("W", 3, 0.3, 5.9, 0.3)]
    got = T.walls_from_layer(lines)
    assert [(round(at, 3), round(w, 3)) for _wi, at, w in got.openings] == [(2.5, 1.0)]


def _ws(nodes, walls, t=0.2) -> W.Workshop:
    ws = W.Workshop()
    ws.nodes.update(nodes)
    for a, b in walls:
        ws.walls.append(W.Wall("w" + a + b, a, b, t))
    ws.sync_rooms()
    return ws


def _same(ws, traced, tol=1e-3) -> bool:
    """The traced walls are the workshop's walls: each once, corner for corner."""
    want = sorted(tuple(sorted((ws.nodes[w.a], ws.nodes[w.b]))) for w in ws.walls)
    got = sorted(tuple(sorted((traced.nodes[i], traced.nodes[j]))) for i, j, _t in traced.walls)
    return len(want) == len(got) and all(math.dist(a[0], b[0]) < tol and math.dist(a[1], b[1]) < tol
                                         for a, b in zip(want, got))


def test_walls_that_cross_are_cut_at_the_crossing():
    # four rooms round one corner: both middle walls run through it
    nodes = {f"{i}{j}": (i * 6.0, j * 5.0) for i in range(3) for j in range(3)}
    walls = [(f"{i}{j}", f"{i + 1}{j}") for i in range(2) for j in range(3)] + \
            [(f"{i}{j}", f"{i}{j + 1}") for i in range(3) for j in range(2)]
    ws = _ws(nodes, walls)
    for angle in (0.0, 37.0):
        traced = T.walls_from_layer(moved(T.lines_of(ws), angle))
        assert len(traced.walls) == 12 and traced.openings == [] and traced.unused == 0
        back = traced.to_workshop()
        assert W.check(back) == [] and len(back.rooms) == 4
    assert _same(ws, T.walls_from_layer(T.lines_of(ws)))


def test_a_building_a_little_out_of_square_keeps_its_corners():
    # one wall 0.43 degrees out of parallel (0.15 m over 20 m): within ``angle``, yet it keeps its own direction
    ws = _ws({"A": (0, 0), "B": (20, 0), "C": (20, 10.15), "D": (0, 10)}, ("AB", "BC", "CD", "DA"))
    assert _same(ws, T.walls_from_layer(T.lines_of(ws)))
    # a plan drawn by hand: the two faces of one wall 0.6 degrees apart are still a wall (second pass)
    lines = [("W", 0, 0, 10, 0), ("W", 0, 0.3, 10, 0.3 + 10 * math.tan(math.radians(0.6)))]
    assert len(T.walls_from_layer(lines).walls) == 1 and T.walls_from_layer(lines, angle=0.3).walls == []
    # directions wrap: 179.8 degrees and 0.1 degrees are one direction
    lines = [("W", 0, 0, 10, -10 * math.tan(math.radians(0.2))), ("W", 0, 0.3, 10, 0.3 + 10 * math.tan(math.radians(0.1)))]
    assert len(T.walls_from_layer(lines).walls) == 1


def test_a_door_near_a_corner_and_a_gate_as_wide_as_the_largest_gap():
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.add_opening("wAB", 1.05, "door")                       # its jamb 0.45 m from the inside corner
    traced = T.walls_from_layer(T.lines_of(ws))
    assert _same(ws, traced) and [(round(at, 3), round(w, 3)) for _wi, at, w in traced.openings] == [(1.05, 1.0)]
    assert W.check(traced.to_workshop()) == []
    ws = W.rectangle(14, 9, 7.0, "flat", doors=False)
    ws.add_opening("wAB", 7.0, "gate")
    assert ws.openings[0].width == T.GAP == 6.0
    for angle in (0.0, 12.0, 33.3, 90.0, 137.0):              # whatever the plan's turn does to the last digit
        traced = T.walls_from_layer(moved(T.lines_of(ws), angle))
        assert len(traced.walls) == 4 and [round(w, 6) for _wi, _at, w in traced.openings] == [6.0], angle


def test_a_recess_and_an_alley_are_not_openings():
    # a T-shaped building: two of its walls lie on one line with the stem's 4 m between them
    t_shape = [(0, 0), (4, 0), (4, 6), (9, 6), (9, 10), (-5, 10), (-5, 6), (0, 6)]
    nodes = {chr(65 + k): p for k, p in enumerate(t_shape)}
    ws = _ws(nodes, [(chr(65 + k), chr(65 + (k + 1) % 8)) for k in range(8)], 0.3)
    traced = T.walls_from_layer(T.lines_of(ws))
    assert _same(ws, traced) and traced.openings == [] and len(traced.to_workshop().rooms) == 1
    # two buildings in line, an alley of 1.2 m between them
    nodes = {"A": (0, 0), "B": (20, 0), "C": (20, 5), "D": (0, 5), "E": (0, 6.4), "F": (20, 6.4), "G": (20, 12),
             "H": (0, 12)}
    ws = _ws(nodes, ("AB", "BC", "CD", "DA", "EF", "FG", "GH", "HE"))
    traced = T.walls_from_layer(T.lines_of(ws))
    assert _same(ws, traced) and traced.openings == [] and len(traced.to_workshop().rooms) == 2
    # … but a gap with a jamb on one side is an opening: a gate between a wall's end and a building's corner
    lines = [("W", 0, 0, 5, 0), ("W", 0, 0.2, 5, 0.2), ("W", 5, 0, 5, 0.2),               # a wall, its end square
             ("W", 8, 0, 14, 0), ("W", 8.2, 0.2, 14, 0.2), ("W", 8, 0, 8, -4), ("W", 8.2, 0.2, 8.2, -4)]   # a corner
    traced = T.walls_from_layer(lines)
    assert [(round(w, 3)) for _wi, _at, w in traced.openings] == [3.2]


def test_a_face_drawn_as_several_lines_is_one_face():
    # CAD plans often have a line broken in two (at a dimension point) or drawn twice
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.add_opening("wAB", 8.5, "door")                        # jambs at 8 and 9
    whole = T.lines_of(ws)
    want = T.walls_from_layer(whole)
    rng = np.random.default_rng(5)
    for _ in range(20):
        cut = []
        for layer, x0, y0, x1, y1 in whole:
            L = math.hypot(x1 - x0, y1 - y0)
            ts = [0.0] + sorted(rng.uniform(0.02, L - 0.02, int(rng.integers(0, 4))) / L) + [1.0] if L > 0.5 else [0, 1]
            cut += [(layer, x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)
                    for a, b in zip(ts, ts[1:])]
        cut += cut[:3]                                        # some lines twice
        got = T.walls_from_layer(cut)
        assert got.walls == want.walls and got.unused <= want.unused + 3     # the jambs, and a jamb drawn twice
        assert np.allclose(got.nodes, want.nodes, atol=1e-6) and np.allclose(got.openings, want.openings, atol=1e-6)


def test_rows_that_are_no_lines_are_left_out():
    lines = [("W", 0, 0, 10, 0), ("W", 0, 0.3, 10, 0.3), ("W", 1, 2), None, ("W", "a", 0, 1, 1), 5,
             ("W", float("nan"), 0, 1, 1)]
    traced = T.walls_from_layer(lines)
    assert traced.walls == [(0, 1, 0.3)] and traced.nodes == [(0.0, 0.15), (10.0, 0.15)]      # left to right
    assert T.walls_from_layer([]).walls == [] and T.Snapper(lines).snap((5, 0.01), 0.1).kind == "middle"


def test_what_is_not_a_wall():
    # two faces 0.7 m apart, a corridor 1.2 m wide: not walls
    assert T.walls_from_layer([("W", 0, 0, 10, 0), ("W", 0, 0.7, 10, 0.7), ("W", 0, 1.9, 10, 1.9)]).walls == []
    # two door jambs facing each other 0.3 apart (each 0.3 long): not a wall
    assert T.walls_from_layer([("W", 0, 0, 0, 0.3), ("W", 0.3, 0, 0.3, 0.3)]).walls == []
    # a lone line; lines that are not parallel
    assert T.walls_from_layer([("W", 0, 0, 10, 0)]).unused == 1
    assert T.walls_from_layer([("W", 0, 0, 10, 0), ("W", 0, 0.3, 10, 1.5)]).walls == []
    # pieces more than 6 m apart on one line are two walls; up to 6 m: one wall with an opening
    far = T.walls_from_layer([("W", 0, 0, 4, 0), ("W", 0, 0.2, 4, 0.2), ("W", 10.5, 0, 14, 0), ("W", 10.5, 0.2, 14, 0.2)])
    assert len(far.walls) == 2 and far.openings == []
    near = T.walls_from_layer([("W", 0, 0, 4, 0), ("W", 0, 0.2, 4, 0.2), ("W", 9.5, 0, 14, 0), ("W", 9.5, 0.2, 14, 0.2)])
    assert len(near.walls) == 1 and near.openings == [(0, 6.75, 5.5)]
    # two walls on one line with different thicknesses stay two walls
    two = T.centre_lines([("W", 0, 0, 5, 0), ("W", 0, 0.3, 5, 0.3), ("W", 5, 0.05, 9, 0.05), ("W", 5, 0.25, 9, 0.25)])[0]
    assert sorted(round(t, 3) for _a, _b, t in two) == [0.2, 0.3]


def test_a_curved_wall_on_a_plan_comes_out_as_straight_walls():
    # two arcs of radius 10 and 10.25 as chords of 7.5° (as the reader gives arcs): chords of 1.3 m pair up
    def arc(r):
        pts = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in [7.5 * k for k in range(13)]]
        return [("W", *p, *q) for p, q in zip(pts[:-1], pts[1:])]
    traced = T.walls_from_layer(arc(10.0) + arc(10.25))
    assert len(traced.walls) == 12 and all(t == pytest.approx(0.25, abs=0.002) for _i, _j, t in traced.walls)
    assert all(math.hypot(x, y) == pytest.approx(10.125, abs=0.002) for x, y in traced.nodes)      # the mean radius
    assert len(traced.nodes) == 13
    assert traced.openings == []
    # a tight curve (radius 2: chords of 0.26 m) is left out and counted
    tight = T.walls_from_layer(arc(2.0) + arc(2.25))
    assert tight.walls == [] and tight.unused == 24


def test_many_lines_are_still_quick(plan):
    """A site plan: the study's plan 40 times side by side (26,960 lines, 5,040 on the wall layer)."""
    big = [l for k in range(40) for l in moved(plan, 0, 60.0 * (k % 8), 40.0 * (k // 8))]
    t = time.perf_counter()
    traced = T.walls_from_layer(big, "A-WALL")
    took = time.perf_counter() - t
    assert len(traced.walls) == 7 * 40 and len(traced.openings) == 7 * 40
    assert took < 5.0, f"{took:.2f} s"
    snapper = T.Snapper(big)
    t = time.perf_counter()
    for k in range(50):
        snapper.snap((26.18 + k, 0.24), 0.2)
    assert (time.perf_counter() - t) / 50 < 0.02


# ----------------------------------------------------------------------------------------------------------------------
# snapping
# ----------------------------------------------------------------------------------------------------------------------

def test_a_click_snaps_to_what_is_near(plan):
    snap = T.Snapper(plan, layer="A-WALL").snap
    # 0.12 m off the inside corner at B (about 3 pixels in a whole-hall view): the end of the lines there
    s = snap((26.1 + 0.08, 0.15 + 0.09), 0.2)
    assert (s.kind, s.point) == ("end", (26.1, 0.15))
    # the middle of a piece of the back wall's outer face (x 31.5 … 34.5 at y = 22.15)
    s = snap((33.05, 22.2), 0.2)
    assert (s.kind, s.point) == ("middle", (33.0, 22.15))
    # along a line; too far from anything
    s = snap((15.0, -0.1), 0.2)
    assert (s.kind, s.point) == ("line", (15.0, -0.15))
    assert snap((13.0, 11.0), 0.2) == T.Snap("none", (13.0, 11.0))
    assert snap((26.18, 0.24), 0.2, kinds={"line"}).kind == "line" and snap((26.18, 0.24), 0.05).kind == "none"
    assert set(T.SNAP_WORDS) >= {"corner", "end", "crossing", "middle", "wall", "line", "square", "none"}


def test_a_crossing_and_the_workshops_own_corners_and_walls(plan):
    ws = W.example()
    snap = T.Snapper(plan, ws).snap
    assert snap((26.03, 0.04), 0.1) == T.Snap("corner", (26.0, 0.0), "B")           # a corner wins over everything
    s = snap((13.0, 0.06), 0.1)                                                     # a grid line crossing the wall
    assert s.kind == "crossing" and s.point == pytest.approx((13.0, 0.0))
    own = T.Snapper((), ws).snap
    assert own((10.0, 0.07), 0.1) == T.Snap("wall", (10.0, 0.0), "wAB")
    assert own((26.02, 7.0), 0.1) == T.Snap("wall", (26.0, 7.0), "wBE")
    assert own((10.0, 5.0), 0.1).kind == "none"
    # two plan lines that cross
    cross = T.Snapper([("X", 0, 0, 10, 10), ("X", 0, 10, 10, 0)]).snap
    assert cross((5.1, 5.3), 0.5) == T.Snap("crossing", (5.0, 5.0))
    assert cross((2.0, 2.2), 0.5).kind == "line" and cross((0.1, 0.1), 0.5).kind == "end"
    assert cross((5.1, 5.3), 0.5, kinds={"middle"}).kind == "middle"


def test_a_new_wall_snaps_to_a_right_angle(plan):
    ws = W.example()
    snap = T.Snapper((), ws).snap
    # from (5, 0) nearly straight up: square to x
    s = snap((5.2, 8.0), 0.3, last=(5.0, 0.0))
    assert s.kind == "square" and s.point == pytest.approx((5.0, 8.0))
    # … and where that direction meets the back wall: the point on the wall
    s = snap((5.2, 21.9), 0.3, last=(5.0, 0.0))
    assert s.kind == "square+wall" and s.point == pytest.approx((5.0, 22.0)) and s.ref == "wEF"
    # too far off a right angle: left as clicked
    assert snap((8.0, 8.0), 0.3, last=(5.0, 0.0)) == T.Snap("none", (8.0, 8.0))
    # square to the last wall, which runs at 30°
    d = (math.cos(math.radians(30)), math.sin(math.radians(30)))
    p, u = T.square((-4.9, 8.8), (0.0, 0.0), along=d)
    assert u == pytest.approx((-d[1], d[0])) and p == pytest.approx((-5.0355, 8.7218), abs=1e-3)
    assert p[0] * d[0] + p[1] * d[1] == pytest.approx(0.0, abs=1e-9)             # square to the last wall
    assert T.square((3.0, 3.1), (0.0, 0.0)) is None and T.square((0.0, 0.0), (0.0, 0.0)) is None
    assert T.square((7.0, 0.2), (0.0, 0.0))[0] == pytest.approx((7.0, 0.0))
    assert T.square((-0.2, -7.0), (0.0, 0.0), along=[(1.0, 1.0), d])[1] == pytest.approx((0.0, -1.0))
    # on a plan: the direction meets a plan line
    line = T.Snapper([("X", 9.0, -3.0, 9.0, 7.0)]).snap((8.9, 0.15), 0.3, last=(0.0, 0.0))
    assert line.kind == "square+line" and line.point == pytest.approx((9.0, 0.0))


# ----------------------------------------------------------------------------------------------------------------------
# the wall's side
# ----------------------------------------------------------------------------------------------------------------------

def test_a_curved_walls_joints_are_no_crossings_and_no_direction_is_fine():
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.wall("wAB").bulge = 0.4
    snapper = T.Snapper([], ws)
    pts = W._arc_points(ws.nodes["A"], ws.nodes["B"], 0.4)
    assert len(pts) > 6
    for p in pts[2:-2]:                                       # at the joints between its straight pieces
        assert snapper.snap(p, 0.03).kind == "wall"
    assert T.square((5.0, 0.1), (0.0, 0.0), along=[]) == ((5.0, 0.0), (1.0, 0.0))
    assert T.Snapper([]).snap((5.0, 0.1), 0.3, last=(0.0, 0.0), along=[]).kind == "square"


def test_the_clicked_line_is_the_walls_inside_centre_or_outside():
    room = [(0, 0), (10, 0), (10, 8), (0, 8)]
    assert T.centre_points(room, 0.3, "centre", closed=True) == room
    grown = T.centre_points(room, 0.3, "inside", closed=True)
    shrunk = T.centre_points(room, 0.3, "outside", closed=True)
    assert [tuple(round(v, 9) for v in p) for p in grown] == [(-0.15, -0.15), (10.15, -0.15), (10.15, 8.15), (-0.15, 8.15)]
    assert [tuple(round(v, 9) for v in p) for p in shrunk] == [(0.15, 0.15), (9.85, 0.15), (9.85, 7.85), (0.15, 7.85)]
    # clicked the other way round, or closed by clicking the first point again: the same walls
    back = T.centre_points(room[::-1] + [room[-1]], 0.3, "inside", closed=True)
    assert sorted(tuple(round(v, 9) for v in p) for p in back) == sorted(tuple(round(v, 9) for v in p) for p in grown)
    # an open run: the room is on the side the run turns to; a straight run: on its left unless told
    run = T.centre_points([(0, 0), (10, 0), (10, -5)], 0.3, "inside")
    assert [tuple(round(v, 9) for v in p) for p in run] == [(0.0, 0.15), (10.15, 0.15), (10.15, -5.0)]
    assert T.centre_points([(0, 0), (10, 0)], 0.3, "inside") == [(0.0, -0.15), (10.0, -0.15)]
    assert T.centre_points([(0, 0), (10, 0)], 0.3, "inside", inside="right") == [(0.0, 0.15), (10.0, 0.15)]
    assert T.centre_points([(0, 0), (10, 0)], 0.3, "outside") == [(0.0, 0.15), (10.0, 0.15)]
    assert T.centre_points([(1, 1)], 0.3, "inside") == [(1.0, 1.0)]
    with pytest.raises(W.WorkshopError, match="inside, centre or outside"):
        T.centre_points(room, 0.3, "middle")


def test_walls_drawn_along_their_inside_faces_build_the_room_that_was_clicked():
    # the user clicks the inside corners of a 10 x 8 m room on a plan; the walls are 0.3 thick
    ws = W.Workshop()
    ids = [ws.add_node(x, y) for x, y in T.centre_points([(0, 0), (10, 0), (10, 8), (0, 8)], 0.3, "inside", closed=True)]
    for a, b in zip(ids, ids[1:] + ids[:1]):
        ws.add_wall(a, b, 0.3)
    assert W.check(ws) == [] and len(ws.rooms) == 1
    inner = [(x, y) for pts, _uv, kind, _m in (f for p in W.parts(ws, "simple").values() if p.name.startswith("wall ")
                                               for f in p.faces()) if kind == "wall_in" for x, y, _z in pts]
    xs, ys = [p[0] for p in inner], [p[1] for p in inner]
    assert (min(xs), max(xs), min(ys), max(ys)) == pytest.approx((0.0, 10.0, 0.0, 8.0))
