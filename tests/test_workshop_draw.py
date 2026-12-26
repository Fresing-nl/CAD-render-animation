"""Task 0620a: the Workshop tab's drawing rules without Blender (core/workshop_draw.py) – the Draw walls chain, Pick, and
doors read from a door layer (owner's Q6)."""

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


# ---------------------------------------------------------------------------------------------- doors from a layer

def _hall():
    """0619's made-up test hall on its wall centre lines: 40.0 x 22.0 m, walls 0.30 m (the outer face at y = 0)."""
    ws = W.rectangle(40.0, 22.0, eaves=7.0, doors=False)
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x + 0.15, y + 0.15)
    for w in ws.walls:
        w.thickness = 0.30
    return ws


def _test_hall_door_layer():
    """The A-DOOR layer of maker_plan.write_test_hall, in metres: a line along the outer face 6–11 m, and the
    door's swing as an arc of radius 5 m from (6, 0), 0–90° in 7.5° chords."""
    rows = [("A-DOOR", 6.0, 0.0, 11.0, 0.0)]
    pts = [(6.0 + 5.0 * math.cos(math.radians(a * 7.5)), 5.0 * math.sin(math.radians(a * 7.5))) for a in range(13)]
    rows += [("A-DOOR",) + p + q for p, q in zip(pts[:-1], pts[1:])]
    rows += [("A-WALL", 0.0, 0.0, 40.3, 0.0), ("S-GRID", 6.7, 0.3, 6.7, 22.0)]
    return rows


def test_a_door_drawn_along_the_wall_on_its_own_layer():
    ws = _hall()
    found = D.doors_from_layer(ws, _test_hall_door_layer(), layer="A-DOOR")
    assert len(found.found) == 1, found
    wid, at, width, kind = found.found[0]
    w = ws.wall(wid)
    assert {w.a, w.b} == {"A", "B"}                       # the bottom wall
    ax = ws.nodes[w.a][0]
    assert math.isclose(width, 5.0, abs_tol=1e-6) and kind == "roller"
    assert math.isclose(abs(at - (8.5 - ax if w.a == "A" else ax - 8.5)), 0.0, abs_tol=1e-6)
    assert found.lines == 13 and found.unused == 11       # the arc's chords give no door of their own
    made = found.apply(ws)
    assert len(made) == 1 and ws.opening(made[0]).kind == "roller"
    assert found.words().startswith("1 door found")
    assert not [p for p in W.check(ws) if p.stops]


def test_a_door_leaf_drawn_open_across_the_wall():
    ws = _hall()
    # a 0.9 m leaf standing open from its hinge at x = 20 on the inside face (y = 0.30), its swing drawn towards +x
    rows = [("A-DOOR", 20.0, 0.30, 20.0, 1.20)]
    rows += [("A-DOOR", 20.0 + 0.9 * math.sin(math.radians(a)), 0.30 + 0.9 * math.cos(math.radians(a)),
              20.0 + 0.9 * math.sin(math.radians(a + 15)), 0.30 + 0.9 * math.cos(math.radians(a + 15)))
             for a in range(0, 90, 15)]
    found = D.doors_from_layer(ws, rows, layer="A-DOOR")
    assert len(found.found) == 1
    wid, at, width, kind = found.found[0]
    w = ws.wall(wid)
    s0 = abs(20.0 - ws.nodes[w.a][0])
    lo, hi = sorted((s0, s0 + (0.9 if w.a == "A" else -0.9)))
    assert kind == "door" and math.isclose(width, 0.9, abs_tol=1e-6)
    assert math.isclose(at, (lo + hi) / 2, abs_tol=1e-6)
    # the same leaf with the swing on the other side
    mirrored = [(r[0], 40.0 - r[1], r[2], 40.0 - r[3], r[4]) for r in rows]
    w2 = D.doors_from_layer(ws, mirrored, layer="A-DOOR").found[0]
    assert math.isclose(abs(w2[1] - at), 0.9, abs_tol=1e-6)              # 19.1–20.0 instead of 20.0–20.9


def test_two_lines_of_one_door_are_one_opening_and_odd_lines_are_left_out():
    ws = _hall()
    rows = [("D", 6.0, 0.0, 8.5, 0.0), ("D", 8.5, 0.0, 11.0, 0.0),       # a double door drawn as two leaves
            ("D", 30.0, 10.0, 31.0, 11.0),                                # a line in the middle of the room
            ("D", 15.0, 0.05, 15.2, 0.05),                                # too short: a handle
            ("D", float("nan"), 0, 1, 1), ("D", "x"), "junk"]
    found = D.doors_from_layer(ws, rows, layer="D")
    assert [(round(f[2], 6), f[3]) for f in found.found] == [(5.0, "roller")]
    assert found.lines == 4 and found.unused == 2


def test_doors_that_do_not_fit_are_refused_in_words():
    ws = _hall()
    ws.add_opening("wAB", 8.5 - 0.15, "door", width=1.0)                 # already a door where the layer has one
    found = D.doors_from_layer(ws, [("D", 8.0, 0.0, 9.0, 0.0), ("D", 20.0, 0.0, 22.0, 0.0)], layer="D")
    assert len(found.found) == 2
    made = found.apply(ws)
    assert len(made) == 1 and len(found.refused) == 1
    assert "overlap" in found.refused[0]
    assert "1 door found" in found.words() and "overlap" in found.words()


def test_no_lines_and_no_doors_say_so():
    ws = _hall()
    assert D.doors_from_layer(ws, [], layer="D").words() == "There are no lines on this layer."
    far = D.doors_from_layer(ws, [("D", 10.0, 10.0, 12.0, 10.0)], layer="D")
    assert not far.found and far.words().startswith("No doors found")
    assert D.door_kind(0.9) == "door" and D.door_kind(2.0) == "double" and D.door_kind(4.0) == "roller"
