"""Task 0620b: the rules of the Workshop tab's tools in the maker's view, without Blender (core/workshop_draw.py,
the part added by 0620b): the walls' outlines drawn while a corner is dragged or the plan moves, where a dragged
corner lands (never on itself or its own walls), where Add opening puts a door on the wall under the mouse and why it
cannot, and the walls following the plan when it is moved, turned or scaled after they were drawn (DESIGN R4).

    ~/venv/bin/python -m pytest -q tests/test_workshop_tools.py
"""

from __future__ import annotations

import math

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_draw as D
from fresing_render.core import workshop_trace as T


def _box(w=20.0, d=10.0) -> W.Workshop:
    ws = W.Workshop(name="Box")
    a, b, c, e = (ws.add_node(x, y) for x, y in ((0, 0), (w, 0), (w, d), (0, d)))
    for p, q in ((a, b), (b, c), (c, e), (e, a)):
        ws.add_wall(p, q, 0.3, sync=False)
    ws.sync_rooms()
    return ws


def _data(ws):
    return W.to_data(ws)


# ------------------------------------------------------------------------------------------------------ outlines

def test_outlines_one_quad_per_straight_wall_and_pieces_of_a_curved_one():
    ws = _box()
    quads = D.outlines(ws)
    assert len(quads) == 4 and all(len(q) == 4 for q in quads)
    q = quads[0]                                        # the wall along x from (0, 0): 0.3 thick round its centre line
    ys = sorted(p[1] for p in q)
    assert ys[0] == pytest.approx(-0.15) and ys[-1] == pytest.approx(0.15)
    ws.walls[0].bulge = 0.4
    assert len(D.outlines(ws)) > 4                      # the curved wall in pieces


def test_outlines_with_a_moved_corner_leave_the_workshop_as_it_was():
    ws = _box()
    before = _data(ws)
    nid = ws.walls[0].b
    quads = D.outlines(ws, {nid: (25.0, 0.0)})
    assert max(p[0] for p in quads[0]) == pytest.approx(25.0)    # the wall along x now ends at 25 m
    assert _data(ws) == before


def test_outlines_skip_walls_they_cannot_draw():
    ws = _box()
    ws.nodes[ws.walls[0].a] = ("x", 0.0)                # a broken corner: its two walls are left out, no error
    assert len(D.outlines(ws)) == 2


# ---------------------------------------------------------------------------------------------- a dragged corner

def test_a_dragged_corner_never_catches_on_itself_or_its_walls():
    ws = _box()
    nid = ws.walls[1].a                                 # (20, 0)
    drag = D.CornerDrag(ws, nid)
    s = drag.at((20.05, 0.03), 0.2)
    assert s.kind not in ("corner", "wall")             # its own place and walls are gone from the snapper
    s = drag.at((0.1, 10.05), 0.2)                      # another corner catches
    assert s.kind == "corner" and s.point == pytest.approx((0.0, 10.0))


def test_a_dragged_corner_stays_square_to_its_first_neighbour_and_ctrl_lets_it_go():
    ws = _box()
    nid = ws.walls[1].a
    drag = D.CornerDrag(ws, nid)
    s = drag.at((24.0, 0.6), 0.2)                       # within a few degrees of the wall along x
    assert s.kind.startswith("square") and s.point[1] == pytest.approx(0.0, abs=1e-9)
    free = drag.at((24.0, 0.6), 0.2, snap=False)
    assert free.kind == "none" and free.point == (24.0, 0.6)


def test_a_dragged_corner_catches_on_the_plans_lines():
    ws = _box()
    plan = [("A-WALL", 30.0, -5.0, 30.0, 5.0)]
    drag = D.CornerDrag(ws, ws.walls[1].a, plan)
    s = drag.at((30.05, 5.08), 0.2)
    assert s.kind == "end" and s.point == pytest.approx((30.0, 5.0))
    assert drag.outline(s.point) and _data(ws) == _data(_box())


def test_a_corner_that_is_not_there_is_refused_in_words():
    with pytest.raises(W.WorkshopError, match="no corner"):
        D.CornerDrag(_box(), "nope")


# ----------------------------------------------------------------------------------------------------- an opening

def test_an_opening_lands_on_the_wall_under_the_mouse_on_whole_tenths():
    ws = _box()
    pl = D.opening_place(ws, (7.33, 0.1), 0.2, "door")
    assert pl is not None and pl.wall == ws.walls[0].id
    assert pl.at == pytest.approx(7.3) and pl.width == 1.0 and pl.height == pytest.approx(2.1) and pl.sill == 0.0
    assert pl.span[0] == pytest.approx((6.8, 0.0)) and pl.span[1] == pytest.approx((7.8, 0.0))
    assert not pl.why and D.refusal(ws, pl) == ""


def test_an_opening_catches_the_walls_middle_and_stays_clear_of_its_ends():
    ws = _box()
    assert D.opening_place(ws, (10.12, -0.1), 0.2, "roller").at == pytest.approx(10.0)
    pl = D.opening_place(ws, (0.4, 0.0), 0.2, "roller")      # 4 m wide near the corner: kept clear of the end wall
    assert pl.at == pytest.approx(2.0 + 0.15)
    pl = D.opening_place(ws, (19.9, 0.0), 0.2, "door")
    assert pl.at == pytest.approx(20.0 - 0.5 - 0.15)


def test_an_opening_off_every_wall_is_none_and_on_a_short_wall_is_refused():
    ws = _box()
    assert D.opening_place(ws, (10.0, 5.0), 0.2, "door") is None
    small = _box(3.0, 2.0)
    pl = D.opening_place(small, (1.0, 2.0), 0.2, "gate")       # a 6 m gate on a 3 m wall
    assert pl.why and "too short" in D.refusal(small, pl)
    assert "6.00 m wide" in D.refusal(small, pl)
    assert "6 m!" in D.refusal(small, pl, lambda v, k: f"{v:.0f} m!")


def test_an_opening_over_another_is_refused_with_the_workshops_own_words():
    ws = _box()
    ws.add_opening(ws.walls[0].id, 7.0, "roller")
    pl = D.opening_place(ws, (8.0, 0.0), 0.2, "door")
    why = D.refusal(ws, pl)
    assert "overlap" in why
    assert len(ws.openings) == 1                                # nothing was added by the check


def test_a_window_keeps_its_sill_and_a_low_wall_a_lower_door():
    ws = _box()
    pl = D.opening_place(ws, (5.0, 0.0), 0.2, "window")
    assert pl.sill == 1.0 and pl.height == pytest.approx(1.2)
    heights = {w.id: 2.2 for w in ws.walls}
    pl = D.opening_place(ws, (5.0, 0.0), 0.2, "roller", heights)
    assert pl.height == pytest.approx(1.7)                      # 0.5 m of wall left above it
    with pytest.raises(W.WorkshopError):
        D.opening_place(ws, (5.0, 0.0), 0.2, "hatch")


def test_an_opening_is_not_put_in_a_curved_wall():
    ws = _box()
    ws.walls[0].bulge = 0.3
    assert D.opening_place(ws, (10.0, 0.0), 0.2, "door") is None or \
        D.opening_place(ws, (10.0, 0.0), 0.2, "door").wall != ws.walls[0].id


# ----------------------------------------------------------------------------------------- the walls follow the plan

def test_the_walls_follow_a_moved_turned_and_scaled_plan():
    from fresing_render.core import plan as P
    ws = _box()
    o = ws.add_opening(ws.walls[0].id, 5.0, "door")
    ws.columns.append(W.Column("c1", 4.0, 4.0))
    was = P.Placement(0.01, 0.0, 0.0, 0.0)
    now = P.Placement(0.011, math.radians(30), 3.0, -2.0)
    D.move_with(ws, lambda x, y: now.to_floor(*was.from_floor(x, y)))
    ax, ay = ws.nodes[ws.walls[0].a]
    bx, by = ws.nodes[ws.walls[0].b]
    assert (ax, ay) == pytest.approx((3.0, -2.0))
    assert math.hypot(bx - ax, by - ay) == pytest.approx(22.0)           # scaled 1.1
    assert math.degrees(math.atan2(by - ay, bx - ax)) == pytest.approx(30.0)
    assert ws.opening(o.id).at == pytest.approx(5.5) and ws.opening(o.id).width == 1.0
    assert ws.walls[0].thickness == 0.3
    c = ws.columns[0]
    assert (c.x, c.y) == pytest.approx(now.to_floor(*was.from_floor(4.0, 4.0)))
    assert not [p for p in W.check(ws) if p.stops]


def test_the_walls_follow_nothing_when_the_plan_stands_still():
    ws = _box()
    before = _data(ws)
    D.move_with(ws, lambda x, y: (x, y))
    assert _data(ws) == before


def test_a_snap_without_catching():
    s = D.NO_SNAP.snap((1.0, 2.0), 5.0, last=(0.0, 0.0))
    assert s == T.Snap("none", (1.0, 2.0))


# ------------------------------------------------------------------------------- a chain ending on the plan's lines

def test_a_click_caught_on_the_plans_line_at_a_walls_face_ends_the_chain_on_that_wall():
    """The plan's lines of a wall are its faces: a click caught there (a grid line crossing the inner face) is on
    the wall – the chain ends with a T-joint (the real-app test found the chain going on, task 0620b)."""
    ws = _box()
    plan = [("A-WALL", -0.15, 0.15, 20.15, 0.15), ("A-WALL", -0.15, 9.85, 20.15, 9.85),
            ("S-GRID", 7.0, 0.15, 7.0, 9.85)]
    ch = D.Chain(W.from_data(W.to_data(ws)), plan, thickness=0.2)
    assert ch.click((7.02, 0.2), 0.3) == "added" and ch.clicks[0].kind == "wall"
    assert ch.clicks[0].point == pytest.approx((7.0, 0.0))     # on the wall's centre line
    assert ch.click((7.01, 9.8), 0.3) == "ended"
    made, _touched = ch.finish()
    assert len(made) == 1 and len(ch.ws.rooms) == 2 and len(ch.ws.walls) == 7


def test_a_click_caught_at_a_corners_face_joins_the_corner_and_ctrl_never_does():
    ws = _box()
    plan = [("A-WALL", -0.15, -0.15, 20.15, -0.15)]
    ch = D.Chain(W.from_data(W.to_data(ws)), plan)
    s = ch.hover((-0.1, -0.12), 0.3)
    assert s.kind == "corner" and s.point == pytest.approx((0.0, 0.0))
    ch.snapper = D.NO_SNAP
    assert ch.hover((-0.1, -0.12), 0.3).kind == "none"
