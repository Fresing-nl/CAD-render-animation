"""Task 0831b: the small workshop cranes in a workshop – ``core/workshop_small.py``: light crane, single track and gantry on
castors find their place, size and height in small rooms. Pure Python."""

from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_crane_light as L
from fresing_render.core import workshop_runway as R
from fresing_render.core import workshop_small as SM
from fresing_render.core import workshop_stands as S

SMALL = [(6.0, 3.5, 2.6), (7.0, 6.0, 3.0), (10.0, 6.0, 4.0)]


def plot(points, **room):
    ws = W.Workshop()
    n = [ws.add_node(*p) for p in points]
    for a, b in zip(n, n[1:] + n[:1]):
        ws.add_wall(a, b)
    ws.sync_rooms()
    for k, v in room.items():
        setattr(ws.rooms[0], k, v)
    return ws


def box(w, d, **room):
    return plot(((0, 0), (w, 0), (w, d), (0, d)), **room)


def hung(ws, kind="LIGHT", **own):
    e = SM.in_room(ws, ws.rooms[0].id, kind)
    e["cranes"][0].update(own)
    ws.cranes.append(e)
    return e, plan(ws, e)


def plan(ws, e):
    return next(p for p in R.plan(ws) if p.id == e["id"])


def codes(p):
    return {x.code for x in p.problems}


def hook(p):
    return C.sizes(C.fitted(p.crane)).hook_high


def points(p):
    """Every corner of the crane's real shapes at both ends of every joint (the hook up), in the world – without the pendant
    and the hand chain, which hang free."""
    c = C.fitted(p.crane)
    lim, parts, on = C.sizes(c).limits, C.parts(c), {r["moves"]: r for r in C.rig(c)}
    M = np.array(p.matrix, float)
    out = []
    for end in (0, 1):
        for g, ps in parts.items():
            T, chain = np.array(M), g
            shift = np.zeros(3)
            while chain in on:
                r = on[chain]
                v = 0.0 if r["key"] == "hoist" else lim[r["key"]][end]
                shift += np.array(r["direction"], float) * v
                chain = r["on"]
            for q in ps:
                for mesh in q._m:
                    a = np.asarray(mesh.v, float) + shift
                    out.append(a @ T[:3, :3].T + T[:3, 3])
    return np.vstack(out)


def stands_in(ws, p, room=None):
    """The crane's shapes lie inside the room's inner faces and under its roof."""
    rf = W.room_frames(ws)[room or p.room]
    v = points(p)
    g = rf.wall_gap
    uv = np.array([rf.uv(x, y) for x, y in v[:, :2]])
    assert uv[:, 0].min() > rf.umin + g and uv[:, 0].max() < rf.umax - g
    assert uv[:, 1].min() > rf.vmin + g and uv[:, 1].max() < rf.vmax - g
    assert v[:, 2].min() > rf.level - 1e-6
    roof = np.array([rf.under(a) for a in uv[:, 1]])
    assert (v[:, 2] <= roof + rf.level + 1e-6).all()


# ------------------------------------------------------------------------------------------------- hung in its room

@pytest.mark.parametrize("w,d,h", SMALL)
@pytest.mark.parametrize("roof", ("pitched", "flat"))
@pytest.mark.parametrize("kind", ("LIGHT", "MONORAIL"))
@pytest.mark.parametrize("steel", ("none", "rafters"))
def test_a_small_room_gets_a_hung_crane(w, d, h, roof, kind, steel):
    ws = W.rectangle(w, d, h, roof)
    ws.rooms[0].steel = steel if roof == "pitched" else "none"
    e, p = hung(ws, kind)
    assert p.made and not p.problems and p.carried == "roof" and p.room == ws.rooms[0].id
    assert hook(p) >= 1.5 and L.HANG[0] <= p.crane.hang <= L.HANG[1]
    assert set(e) == {"id", "kind", "room", "cranes"} and not set(e["cranes"][0]) & set(SM.ROOM_SIZES)       # choices only
    assert p.crane.length > w * 0.9 and (kind == "MONORAIL" or p.crane.span > d * 0.4)
    stands_in(ws, p)


def test_it_follows_its_room_and_keeps_the_choices():
    ws = W.rectangle(7.0, 6.0, 3.0)
    e, p = hung(ws, colour="#112233", hoist="HAND", name="Mine")
    was = copy.deepcopy(e)
    for n, (x, y) in ws.nodes.items():
        ws.nodes[n] = (x * 1.3, y * 0.7)
    ws.rooms[0].eaves = 2.6
    q = plan(ws, e)
    assert q.made and e == was and q.crane.length > p.crane.length and q.crane.span < p.crane.span
    assert q.crane.height < p.crane.height and (q.crane.colour, q.crane.hoist, q.crane.name) == ("#112233", "HAND", "Mine")
    stands_in(ws, q)


def test_a_typed_size_is_kept_and_limited_to_the_room():
    ws = W.rectangle(10.0, 6.0, 4.0)
    e, _p = hung(ws, span=3.0, length=5.0, height=2.5)
    p = plan(ws, e)
    assert (p.crane.span, p.crane.length) == (3.0, 5.0) and p.crane.height == pytest.approx(2.5) and not p.problems
    assert p.crane.hang > 0.5                                                                  # its rods reach the roof
    stands_in(ws, p)
    e["cranes"][0].update(span=9.0, length=20.0, height=7.0)
    p = plan(ws, e)
    assert p.made and p.crane.span < 5.5 and p.crane.length < 10.0 and p.crane.height < 4.0
    assert [x.code for x in p.problems] == ["crane_choice", "crane_choice", "crane_high"]
    assert e["cranes"][0]["span"] == 9.0
    stands_in(ws, p)
    ws = W.rectangle(20.0, 14.0, 8.0)
    e, _p = hung(ws, height=2.5)
    p = plan(ws, e)
    assert p.made and "crane_raised" in codes(p) and p.crane.hang == pytest.approx(L.HANG[1], abs=1e-3)


def test_a_drag_moves_it_as_far_as_its_room_lets_it():
    ws = W.rectangle(10.0, 6.0, 4.0)
    e, _p = hung(ws, span=2.0, length=4.0)
    for at in ((2.0, 0.0), (-50.0, 3.0), (50.0, -50.0), (0.0, 50.0)):
        e["x"], e["y"] = at
        p = plan(ws, e)
        assert p.made
        stands_in(ws, p)
    e["x"], e["y"] = SM.middle_of(p)
    assert plan(ws, e).matrix[1][3] == pytest.approx(p.matrix[1][3], abs=1e-6)
    ws = W.rectangle(10.0, 6.0, 4.0)
    e, a = hung(ws, "MONORAIL")
    x, y = SM.middle_of(a)
    e["x"], e["y"] = x, y + 1.0
    assert plan(ws, e).matrix[1][3] == pytest.approx(a.matrix[1][3] + 1.0, abs=1e-6)


def test_across_the_room():
    ws = W.rectangle(10.0, 6.0, 4.0)
    e, a = hung(ws)
    e["along"] = "cross"
    b = plan(ws, e)
    assert b.made and abs(b.matrix[1][0]) == pytest.approx(1.0) and b.crane.span > a.crane.span
    stands_in(ws, b)


def test_an_l_shaped_room_and_a_turned_one():
    ws = plot(((0, 0), (9, 0), (9, 4), (4, 4), (4, 8), (0, 8)), eaves=3.0, roof="flat")
    _e, p = hung(ws)
    v = points(p)
    assert p.made and not ((v[:, 0] > 3.95) & (v[:, 1] > 3.95)).any() and hook(p) > 1.5
    a = math.radians(27.0)
    ws = plot([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in
               ((0, 0), (7, 0), (7, 4), (0, 4))], eaves=3.0, roof="flat")
    _e, p = hung(ws)
    assert p.made
    stands_in(ws, p)


def test_columns_a_door_and_the_lamps_stay_clear():
    ws = box(8.0, 5.0, eaves=2.8, roof="flat", lamps="line")
    ws.add_column(4.0, 1.0) if hasattr(ws, "add_column") else None
    o = ws.add_opening(ws.walls[0].id, 2.0, "sectional", width=2.5, height=2.2)
    _e, p = hung(ws)
    assert p.made and not codes(p) & {"crane_stand_column", "crane_stand_wall"}, [x.sentence() for x in p.problems]
    assert o is not None and hook(p) > 1.4
    ws = W.rectangle(7.0, 3.5, 3.0)                        # one row of lamps in the middle: the single track beside it
    _e, p = hung(ws, "MONORAIL")
    assert p.made and not p.problems and p.lamp_drop is None
    ws.cranes[0]["x"], ws.cranes[0]["y"] = [(a + b) / 2 for a, b in zip(ws.nodes[ws.walls[0].a], ws.nodes[ws.walls[2].a])]
    assert "crane_stand_lamp" in codes(R.plan(ws)[0])


def test_the_line_names_what_helps_and_it_does():
    ws = W.rectangle(6.0, 3.5, 2.6, "flat")
    e, p = hung(ws, capacity_t=0.5, hoist="CHAIN", height=2.0)
    ws.rooms[0].eaves = 2.35
    e["cranes"][0].pop("height")
    p = plan(ws, e)
    x = next(x for x in p.problems if x.code == "crane_hook_low")
    assert p.made and hook(p) < 1.5 and not x.stops and "raise the eaves to {eaves}" in x.text.lower()
    ws.rooms[0].eaves = x.values["eaves"][0]
    assert hook(plan(ws, e)) >= 1.5 and not plan(ws, e).problems
    ws.rooms[0].eaves = 2.35
    if "hand chain hoist" in x.text:
        e["cranes"][0]["hoist"] = "HAND"
        assert hook(plan(ws, e)) >= 1.5
    ws.rooms[0].eaves = 3.0
    e["cranes"][0].update(height=1.9, hoist="CHAIN")
    x = next(x for x in plan(ws, e).problems if x.code == "crane_hook_low")
    e["cranes"][0]["height"] = x.values["up"][0]
    assert not plan(ws, e).problems


def test_no_place_no_crane_and_a_plain_sentence():
    ws = W.rectangle(7.0, 6.0, 3.0)
    e, _p = hung(ws)
    ws.rooms[0].eaves = 1.9
    p = plan(ws, e)
    assert not p.made and codes(p) == {"crane_low"}
    ws.rooms[0].eaves = p.problems[0].values["eaves"][0]
    assert plan(ws, e).made
    ws.rooms[0].roof = "open"
    p = plan(ws, e)
    assert not p.made and codes(p) == {"crane_roof"} and "own frame" in p.problems[0].text
    e["room"] = "nope"
    assert codes(plan(ws, e)) == {"crane_room"}
    ws = W.rectangle(1.3, 1.1, 2.6)
    with pytest.raises(W.WorkshopError):
        SM.in_room(ws, ws.rooms[0].id)
    ws = W.rectangle(30.0, 20.0, 14.0)
    with pytest.raises(W.WorkshopError, match="own frame"):
        SM.in_room(ws, ws.rooms[0].id)


def test_beside_another_crane():
    ws = W.rectangle(10.0, 6.0, 4.0)
    hung(ws, span=3.0, length=4.0)
    ws.cranes[0]["x"], ws.cranes[0]["y"] = -50.0, 0.0
    e, p = hung(ws)
    assert p.made and "crane_cross" not in codes(p)
    stands_in(ws, p)
    ws = W.rectangle(6.0, 3.5, 2.6)
    hung(ws)
    with pytest.raises(W.WorkshopError, match="leave no place"):
        SM.in_room(ws, ws.rooms[0].id)
    e2 = copy.deepcopy(ws.cranes[0])
    e2["id"] = "k9"
    ws.cranes.append(e2)
    assert "crane_cross" in codes(R.plan(ws)[1])


# ------------------------------------------------------------------------------------- on its own frame, on castors

def put(ws, kind, at, typed=(), turn=None, **own):
    site = S.Site(ws)
    t = SM.turn_at(site, *at) if turn is None else turn
    e = S.fit(ws, S.new_entry(ws, kind, {"x": at[0], "y": at[1], "turn": t}, **own), typed)
    ws.cranes.append(e)
    return e, plan(ws, e)


@pytest.mark.parametrize("w,d,h", SMALL)
def test_a_frame_put_down_in_a_small_room(w, d, h):
    ws = W.rectangle(w, d, h)
    e, p = put(ws, "LIGHT", (w / 2, d / 2), supports="COLUMNS")
    assert p.made and p.crane.supports == "COLUMNS" and not p.problems, [x.sentence() for x in p.problems]
    assert hook(p) >= 1.5 and {"x", "y", "turn"} <= set(e) and "room" not in e
    stands_in(ws, p)


@pytest.mark.parametrize("kind,own", (("MONORAIL", {"supports": "COLUMNS"}), ("GANTRY_CASTORS", {})))
def test_the_other_two_put_down(kind, own):
    ws = W.rectangle(10.0, 6.0, 4.0)
    x = sum(q[0] for q in ws.nodes.values()) / 4
    y = sum(q[1] for q in ws.nodes.values()) / 4
    _e, p = put(ws, kind, (x, y), **own)
    assert p.made and not p.problems, [x.sentence() for x in p.problems]
    assert SM.middle_of(p) == pytest.approx((x, y), abs=1.5)
    stands_in(ws, p)


def test_on_open_ground_and_in_a_yard():
    ws = W.Workshop()
    for kind, own in (("LIGHT", {"supports": "COLUMNS"}), ("MONORAIL", {"supports": "COLUMNS"}), ("GANTRY_CASTORS", {})):
        e, p = put(ws, kind, (30.0, 5.0), **own)
        assert p.made and p.room == "" and SM.middle_of(p) == pytest.approx((30.0, 5.0), abs=1e-6)
        ws.cranes.clear()
    ws = box(9.0, 7.0, roof="open")
    e = SM.in_room(ws, ws.rooms[0].id)
    ws.cranes.append(e)
    p = plan(ws, e)
    assert p.made and p.crane.supports == "COLUMNS" and not p.problems, [x.sentence() for x in p.problems]


def test_hung_to_frame_and_back():
    ws = W.rectangle(10.0, 6.0, 4.0)
    for kind in ("LIGHT", "MONORAIL"):
        ws.cranes.clear()
        e, a = hung(ws, kind, colour="#112233")
        f = SM.on_supports(ws, e, "COLUMNS")
        ws.cranes[:] = [f]
        p = plan(ws, f)
        assert p.made and p.crane.supports == "COLUMNS" and f["id"] == e["id"] and p.crane.colour == "#112233"
        assert not p.problems, [x.sentence() for x in p.problems]
        stands_in(ws, p)
        b = SM.on_supports(ws, f, "HALL")
        b.pop("along", None)                             # (its frame may have been turned to clear the columns)
        assert b == e and SM.fills(b)
    ws.rooms[0].roof = "open"
    with pytest.raises(W.WorkshopError, match="no roof"):
        SM.on_supports(ws, f, "HALL")


def test_moved_with_its_building_and_in_the_wall():
    ws = box(8.0, 6.0, eaves=4.0)
    e, p = put(ws, "GANTRY_CASTORS", (4.0, 3.0))
    S.move(e, lambda x, y: (x + 10.0, y), 90.0)
    assert e["x"] == 14.0 and S.middle(e) == (14.0, 3.0)
    e["x"], e["y"] = 0.3, 3.0
    q = plan(ws, e)
    assert q.made and "crane_stand_wall" in codes(q)
    h, _p = hung(ws)
    assert not S.has_place(h)
    was = dict(h)
    S.move(h, lambda x, y: (x + 1, y), 90.0)
    assert h == was


def test_a_hand_edited_entry_never_stops_the_plan():
    ws = W.rectangle(10.0, 6.0, 4.0)
    rid = ws.rooms[0].id
    bad = [{"kind": k, **extra} for k in SM.KINDS for extra in (
        {}, {"room": 3}, {"room": rid, "cranes": []}, {"room": rid, "cranes": [{}]},
        {"room": rid, "x": "a", "y": None, "cranes": [{"span": "wide", "hoist": 5, "supports": "AIR", "height": -3}]},
        {"room": rid, "x": 1e12, "y": 0, "turn": "x", "cranes": [{"span": 1e9, "length": -1, "aside": math.inf}]},
        {"x": 0.0, "y": 0.0, "turn": math.nan, "cranes": [{"supports": "COLUMNS", "capacity_t": 1e30}]},
        {"x": 0.0, "y": 0.0, "cranes": [{"supports": "COLUMNS", "capacity_t": 0, "hook_low": 99}]})]
    for i, e in enumerate(bad):
        e["id"] = f"k{i}"
        ws.cranes = [e]
        for p in R.plan(ws):
            assert isinstance(p.made, bool) and [x.sentence() for x in p.problems] is not None
        assert W.check(ws) is not None
