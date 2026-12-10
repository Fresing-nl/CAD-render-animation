"""PREP 0620 prototype (branch only): the Draw walls tool's rules without Blender (core/workshop_draw.py)."""

from __future__ import annotations

import math

from fresing_render.core import workshop as W
from fresing_render.core import workshop_draw as D
from fresing_render.core import workshop_trace as T

R = 0.25                     # snap radius, m (12 px at ~2 cm a pixel)


def _rect(ch, w=20.0, d=12.0, jitter=0.05):
    for p in ((0, 0), (w + jitter, 0.03), (w, d - jitter), (0.02, d)):
        assert ch.click(p, R) in ("added",)
    return ch.click((0.1, 0.05), R)


def test_a_rectangle_closes_into_one_room():
    ws = W.Workshop()
    ch = D.Chain(ws, thickness=0.3, side="centre")
    assert _rect(ch) == "closed"
    made, _ = ch.finish()
    assert len(made) == 4 and len(ws.rooms) == 1
    assert not [p for p in W.check(ws) if p.stops]


def test_square_snap_keeps_it_square():
    ws = W.Workshop()
    ch = D.Chain(ws)
    ch.click((0, 0), R)
    ch.click((20.0, 0.4), R)              # 1.1° off: snapped square to x
    assert abs(ch.clicks[-1].point[1]) < 1e-9


def test_inside_face_puts_the_centre_line_outward():
    ws = W.Workshop()
    ch = D.Chain(ws, thickness=0.4, side="inside")
    _rect(ch, jitter=0.0)
    ch.finish()
    xs = sorted(x for x, _y in ws.nodes.values())
    assert math.isclose(xs[0], -0.2, abs_tol=0.005) and math.isclose(xs[-1], 20.2, abs_tol=0.005)


def test_a_wall_across_makes_two_rooms_with_a_t_joint():
    ws = W.Workshop()
    ch = D.Chain(ws)
    _rect(ch, jitter=0.0)
    ch.finish()
    ch2 = D.Chain(ws, thickness=0.2)
    assert ch2.click((8.0, 0.1), R) == "added"            # on the bottom wall
    assert ch2.clicks[-1].kind == "wall"
    assert ch2.click((8.0, 11.9), R) == "ended"           # on the top wall: done
    made, _ = ch2.finish()
    assert len(made) == 1 and len(ws.rooms) == 2
    assert len(ws.walls) == 7                              # the two walls it met were split


def test_back_and_refusals():
    ws = W.Workshop()
    ch = D.Chain(ws)
    ch.click((0, 0), R)
    assert ch.click((0.05, 0.0), R).startswith("refused")
    ch.click((5, 0), R)
    assert ch.back() and len(ch.clicks) == 1
    try:
        D.Chain(W.Workshop()).finish()
    except W.WorkshopError as e:
        assert "two points" in str(e)
    else:
        raise AssertionError("a chain of one point made a wall")


def test_snaps_to_the_plans_lines():
    lines = T.lines_of(W.example())
    ws = W.Workshop()
    ch = D.Chain(ws, segments=lines)
    end = lines[0][1:3]
    ch.click((end[0] + 0.1, end[1] - 0.1), R)
    assert ch.clicks[0].kind in ("end", "crossing") and math.dist(ch.clicks[0].point, end) < 1e-6


def test_pick():
    ws = W.example()
    k, ident = D.pick(ws, ws.nodes[ws.walls[0].a], R)
    assert (k, ident) == ("corner", ws.walls[0].a)
    o = ws.openings[0]
    c = W.opening_spec(ws, o.id)["centre"]
    assert D.pick(ws, c, R) == ("opening", o.id)
    info = max(W.layout(ws), key=lambda i: i.area)
    xs = [p[0] for p in info.outline]
    ys = [p[1] for p in info.outline]
    mid = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    assert D.pick(ws, mid, R)[0] in ("room", "wall")
