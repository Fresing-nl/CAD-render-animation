"""Task 0626b: jib and gantry cranes with a place of their own in a workshop – ``core/workshop_stands.py`` and what moves,
splits, merges or removes the walls and buildings they stand in. Pure Python."""

from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from fresing_render.core import crane_lift
from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_crane_kinds as K
from fresing_render.core import workshop_draw as WD
from fresing_render.core import workshop_presets as PR
from fresing_render.core import workshop_runway as R
from fresing_render.core import workshop_site as WS
from fresing_render.core import workshop_stands as S


def hall(w=24.0, d=16.0, at=(0.0, 0.0), **room):
    ws = W.Workshop()
    n = [ws.add_node(at[0] + x, at[1] + y) for x, y in ((0, 0), (w, 0), (w, d), (0, d))]
    for a, b in zip(n, n[1:] + n[:1]):
        ws.add_wall(a, b)
    ws.sync_rooms()
    for k, v in room.items():
        setattr(ws.rooms[0], k, v)
    return ws


def put(ws, kind, place, typed=(), **own):
    e = S.fit(ws, S.new_entry(ws, kind, place, **own), typed)
    ws.cranes.append(e)
    return next(p for p in R.plan(ws) if p.id == e["id"])


def codes(p):
    return {x.code for x in p.problems}


def points(p, poses=3):
    """Every corner of the crane's real shapes, at the ends and the middle of every joint, in the world."""
    c = p.crane
    lim = C.sizes(c).limits
    parts = C.parts(c)
    rig = {r["key"]: r for r in C.rig(c)}
    on = {r["moves"]: r for r in C.rig(c)}

    def matrix(group, v):
        m = np.eye(4)
        chain, g = [], group
        while g in on:
            chain.append(on[g])
            g = on[g]["on"]
        for r in reversed(chain):
            t = np.eye(4)
            x = v[r["key"]]
            if r["kind"] == "ROTATE":
                ca, sa = math.cos(x), math.sin(x)
                t[:2, :2] = [[ca, -sa], [sa, ca]]
                o = np.array(r["origin"], float)
                t[:3, 3] = o - t[:3, :3] @ o
            else:
                t[:3, 3] = np.array(r["direction"], float) * x
            m = m @ t
        return m
    assert rig
    M = np.array(p.matrix, float)
    out = []
    for b in np.linspace(*lim["bridge"], poses * 2 + 1):
        for t in np.linspace(*lim["trolley"], poses):
            v = {"bridge": b, "trolley": t, "hoist": 0.0}
            for g, ps in parts.items():
                T = M @ matrix(g, v)
                for q in ps:
                    for mesh in q._m:
                        a = np.asarray(mesh.v, float)
                        out.append(a @ T[:3, :3].T + T[:3, 3])
    return np.vstack(out)


# ------------------------------------------------------------------------------------------------- each kind stands

def test_a_pillar_jib_stands_where_it_is_put():
    ws = hall()
    p = put(ws, "JIB_PILLAR", {"x": 8.0, "y": 8.0, "turn": 30.0})
    assert p.made and not p.problems and p.room == "r1" and p.carried == "floor"
    assert (p.matrix[0][3], p.matrix[1][3], p.matrix[2][3]) == (8.0, 8.0, 0.0)
    assert math.isclose(math.degrees(math.atan2(p.matrix[1][0], p.matrix[0][0])), 30.0)
    v = points(p)
    assert v[:, 0].min() > 0.15 and v[:, 0].max() < 23.85 and v[:, 1].min() > 0.15 and v[:, 2].max() < 6.0


def test_a_wall_jib_hangs_on_the_face_and_keeps_to_its_wall():
    ws = hall()
    pl = S.on_wall(ws, 9.0, 0.6, 2.0)
    assert pl == {"room": "r1", "wall": ws.walls[0].id, "at": 9.0}
    p = put(ws, "JIB_WALL", pl)
    assert p.made and not p.problems and p.carried == "walls" and p.crane.bracket_on == "walls"
    assert math.isclose(p.matrix[1][3], 0.15) and math.isclose(p.matrix[1][0], 1.0)            # the inner face, out of it
    v = points(p)
    assert v[:, 1].min() == pytest.approx(0.15, abs=2e-3) and v[:, 0].min() > 0.15
    ws.move_node(ws.walls[0].b, 24.0, 0.0)
    ws.nodes[ws.walls[0].a] = (0.0, -2.0)
    ws.nodes[ws.walls[0].b] = (24.0, -2.0)                                                     # the wall is moved out
    q = R.plan(ws)[0]
    assert math.isclose(q.matrix[1][3], -1.85) and math.isclose(q.matrix[0][3], 9.0)


def test_a_wall_jib_on_the_outside_and_on_a_wall_by_itself():
    ws = hall()
    pl = S.on_wall(ws, 9.0, -0.6, 2.0)
    assert pl["room"] == ""
    p = put(ws, "JIB_WALL", pl)
    assert p.made and math.isclose(p.matrix[1][3], -0.15) and math.isclose(p.matrix[1][0], -1.0) and p.room == ""
    ws = W.Workshop()
    ws.add_wall(ws.add_node(0, 0), ws.add_node(10, 0), height=6.0)
    for y, way in ((0.5, 1.0), (-0.5, -1.0)):
        p = put(ws, "JIB_WALL", S.on_wall(ws, 5.0, y, 2.0))
        assert p.made and math.isclose(p.matrix[1][0], way), (y, p.problems)


def test_a_wall_jib_on_a_column_follows_it():
    ws = hall(columns="walls", eaves=6.0)
    rf = W.room_frames(ws)["r1"]
    x, y, _t = min(rf.columns, key=lambda c: abs(c[0] - 12.0) + c[1])
    pl = S.on_wall(ws, x, y + 0.4, 1.0)
    assert pl["wall"] == "" and pl["turn"] == pytest.approx(90.0)
    p = put(ws, "JIB_WALL", pl)
    assert p.made and p.carried == "columns" and p.crane.bracket_on == "columns" and not p.problems
    assert p.matrix[0][3] == pytest.approx(x) and p.matrix[1][3] == pytest.approx(y + rf.section[0] / 2)
    ws.rooms[0].column_bay = 5.5                                                               # the columns stand elsewhere
    q = R.plan(ws)[0]
    near = min(W.room_frames(ws)["r1"].columns, key=lambda c: math.hypot(c[0] - x, c[1] - y))
    assert q.made and q.matrix[0][3] == pytest.approx(near[0])
    ws.rooms[0].columns = "none"
    q = R.plan(ws)[0]
    assert not q.made and codes(q) == {"crane_column_gone"} and not q.id in R._runways_in(ws, "r1")


def test_a_gantry_runs_between_its_two_rail_lines():
    ws = hall(30.0, 20.0, eaves=9.0)
    pl, own = S.gantry_place((4.0, 4.0), (24.0, 4.0), (9.0, 14.0))
    assert own == {"span": 10.0, "length": 20.0}
    p = put(ws, "GANTRY", pl, ("span", "length"), **own)
    assert p.made and not p.problems
    (a, b), (c, d) = p.rails
    assert np.allclose((a, b, c, d), ((4, 4), (24, 4), (4, 14), (24, 14)))
    pl, own = S.gantry_place((4.0, 14.0), (24.0, 14.0), (9.0, 4.0))                            # the other rail on its right
    ws.cranes.clear()
    p = put(ws, "GANTRY", pl, ("span", "length"), **own)
    assert np.allclose(sorted(map(tuple, (p.rails[0][0], p.rails[1][0]))), ((4, 4), (4, 14)))
    v = points(p)
    assert v[:, 0].min() > 3.9 and v[:, 0].max() < 24.1 and v[:, 2].max() < 9.0
    assert S.gantry_place((0, 0), (20, 0), (0, 1.0))[1]["span"] == C.SPAN[0]                    # never narrower than made


def test_a_gantry_in_a_yard_stands_on_the_yard():
    ws = hall()
    WS.add_yard(ws, [(30, 0), (60, 0), (60, 20), (30, 20)], plane=(1.25, 0.0, 0.0))
    pl, own = S.gantry_place((35.0, 4.0), (55.0, 4.0), (35.0, 14.0))
    p = put(ws, "GANTRY", pl, ("span", "length"), **own)
    assert p.made and p.room == "" and p.matrix[2][3] == pytest.approx(1.25) and not p.problems
    ws = hall(30.0, 20.0, roof="open")                                                         # a walled yard
    pl, own = S.gantry_place((4.0, 4.0), (24.0, 4.0), (9.0, 14.0))
    p = put(ws, "GANTRY", pl, ("span", "length"), **own)
    assert p.made and p.room == "r1" and not p.problems
    e = R.new_entry(ws, "r1", capacity_t=5.0)
    ws.cranes.append(e)
    over = R.plan(ws)[1]
    assert not over.made and "gantry crane" in over.problems[0].sentence()


@pytest.mark.parametrize("room", [{}, {"columns": "walls", "eaves": 7.0}, {"roof": "pitched", "columns": "walls"}])
@pytest.mark.parametrize("point", [(12.0, 0.5), (12.0, 15.5), (0.5, 8.0), (23.5, 8.0)])
def test_a_semi_gantry_hangs_on_its_wall_and_clears_everything(room, point):
    ws = hall(**room)
    pl = S.on_wall(ws, *point, 3.0, columns=False)
    p = put(ws, "SEMI_GANTRY", {"room": pl["room"], "wall": pl["wall"], "rail_z": None}, span=6.0)
    assert p.made and not p.problems, [x.sentence() for x in p.problems]
    v = points(p)
    assert v[:, 0].min() > 0.149 and v[:, 0].max() < 23.851 and v[:, 1].min() > 0.149 and v[:, 1].max() < 15.851
    ceiling = 6.0 if not room.get("eaves") else room["eaves"]
    if room.get("roof") != "pitched":
        assert v[:, 2].max() < ceiling - 0.15
    hall_rail = np.array(p.rails[1])
    d = min(abs(hall_rail[0][1] - 0.15), abs(hall_rail[0][1] - 15.85), abs(hall_rail[0][0] - 0.15), abs(hall_rail[0][0] - 23.85))
    assert d < 1.2                                                                             # beside that wall
    if room.get("columns") and point[0] == 12.0:                                               # its beam on the long wall's columns
        assert p.carried == "columns"
        for x, y, _t in W.room_frames(ws)["r1"].columns:
            assert not ((abs(v[:, 0] - x) < 0.08) & (abs(v[:, 1] - y) < 0.08) & (v[:, 2] < 0.5)).any()


def test_a_semi_gantrys_beam_goes_over_a_wall_in_two_pieces():
    ws = hall()
    ws.split_wall(ws.walls[0].id, 10.0)
    pl = S.on_wall(ws, 5.0, 0.5, 2.0)
    p = put(ws, "SEMI_GANTRY", {"room": "r1", "wall": pl["wall"], "rail_z": None}, span=6.0)
    assert p.made and p.crane.length == pytest.approx(24.0 - 2 * (0.15 + R.END_GAP)) and not p.problems


# ------------------------------------------------------------------------------------------------- what is in the way

def test_fit_takes_the_nicest_way_that_is_clear():
    ws = hall()
    near = put(ws, "JIB_PILLAR", {"x": 12.0, "y": 3.0, "turn": 0.0})                           # 3 m off a wall: turned away
    assert not near.problems and near.crane.reach == 4.0 and near.crane.slew_to == 90.0
    assert near.matrix[1][0] == pytest.approx(1.0)
    ws.cranes.clear()
    corner = put(ws, "JIB_WALL", S.on_wall(ws, 23.4, 0.4, 2.0))                                # beside a corner: half its turn
    assert corner.made and not corner.problems and corner.crane.slew_from >= -45.0
    ws.cranes.clear()
    in_corner = put(ws, "JIB_PILLAR", {"x": 1.5, "y": 1.5, "turn": 0.0})                       # away from both walls
    assert not in_corner.problems
    assert math.degrees(math.atan2(in_corner.matrix[1][0], in_corner.matrix[0][0])) == pytest.approx(45.0, abs=0.1)
    low = hall(eaves=3.6)
    p = put(low, "JIB_PILLAR", {"x": 12.0, "y": 8.0, "turn": 0.0})
    assert p.crane.height < 3.2 and not p.problems and points(p)[:, 2].max() < 3.6
    typed = S.new_entry(low, "JIB_PILLAR", {"x": 12.0, "y": 8.0, "turn": 0.0}, height=3.2)
    kept = S.fit(low, typed, ("height",))
    assert kept["cranes"][0]["height"] == 3.2 and codes(S.plan_one(low, kept, set(), S.Site(low))[0]) == {"crane_stand_high"}


def test_what_is_said():
    ws = hall()
    ws.cranes.append(S.new_entry(ws, "JIB_PILLAR", {"x": 2.0, "y": 8.0, "turn": 0.0}))
    p = R.plan(ws)[0]
    assert p.made and codes(p) == {"crane_stand_wall"} and "arm" in p.problems[0].sentence()
    ws.cranes.clear()
    ws.columns.append(W.Column("c1", 10.0, 8.0))
    ws.cranes.append(S.new_entry(ws, "JIB_PILLAR", {"x": 12.0, "y": 8.0, "turn": 0.0}))
    assert codes(R.plan(ws)[0]) == {"crane_stand_column"}
    ws.columns.clear()
    ws.mezzanines.append({"id": "m1", "x": 14.0, "y": 8.0, "length": 4.0, "depth": 3.0, "deck": 3.0, "turn": 0.0})
    assert codes(R.plan(ws)[0]) == {"crane_stand_deck"}
    ws.mezzanines[0]["deck"] = 5.0                                                             # the arm passes under it now
    ws.mezzanines[0].update(support="columns", x=19.0)
    assert not R.plan(ws)[0].problems
    ws.mezzanines.clear()
    ws.rooms[0].lamps, ws.rooms[0].lamp_drop = "highbay", 2.0
    got = R.plan(ws)[0]
    assert codes(got) == {"crane_lamps"} and got.lamp_drop < 2.0 and got.problems[0].where == ("room", "r1")
    ws.rooms[0].lamp_drop = got.lamp_drop
    assert not R.plan(ws)[0].problems


def test_a_door_in_the_way_is_said():
    ws = hall()
    w = ws.walls[0]
    o = ws.add_opening(w.id, 12.0, "double", width=3.0, height=3.4)
    ws.cranes.append(S.new_entry(ws, "JIB_WALL", {"room": "r1", "wall": w.id, "at": 12.0}))
    p = R.plan(ws)[0]
    assert "crane_stand_door" in codes(p), [x.sentence() for x in p.problems]
    e = ws.cranes[0]
    e["at"] = 5.5
    e["cranes"][0]["height"] = 4.2
    assert not R.plan(ws)[0].problems
    ws.cranes.clear()
    pl, own = S.gantry_place((4.0, 1.2), (20.0, 1.2), (4.0, 9.0))
    ws.cranes.append(S.new_entry(ws, "GANTRY", pl, height=4.0, **own))
    p = R.plan(ws)[0]
    assert "crane_stand_door" in codes(p) and "way of the double door" in " ".join(x.sentence() for x in p.problems)
    assert o.id


def test_cranes_that_reach_each_other_are_said_once():
    ws = hall(eaves=8.0)
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=5.0, girders=1))
    alone = copy.deepcopy(R.plan(ws)[0])
    p = put(ws, "JIB_PILLAR", {"x": 8.0, "y": 8.0, "turn": 0.0})
    both = R.plan(ws)
    assert both[0].matrix == alone.matrix and both[0].crane == alone.crane and not both[0].problems    # the overhead crane as it was
    assert not p.problems                                                                             # it stands under it
    ws.cranes[1]["cranes"][0]["height"] = 5.0
    got = R.plan(ws)[1]
    assert codes(got) == {"crane_cross"}, [x.sentence() for x in got.problems]
    ws.cranes[1]["cranes"][0]["height"] = 3.2
    q = put(ws, "JIB_PILLAR", {"x": 13.0, "y": 8.0, "turn": 0.0})
    assert codes(q) == {"crane_cross"} and not R.plan(ws)[1].problems


def test_an_entry_that_cannot_be_read_is_said_never_a_traceback():
    ws = hall()
    bad = [{"id": "k1", "kind": "JIB_PILLAR", "x": "a", "y": 1.0, "cranes": [{}]}, {"kind": "GANTRY"},
           {"id": "k2", "kind": "GANTRY", "x": 1.0, "y": 1.0, "cranes": []},
           {"id": "k3", "kind": "JIB_WALL", "wall": "w99", "at": 1.0, "cranes": [{}]},
           {"id": "k4", "kind": "JIB_WALL", "wall": 7, "at": 1.0, "cranes": [{}]},
           {"id": "k5", "kind": "SEMI_GANTRY", "room": "r9", "wall": "w1", "cranes": [{"span": "wide"}]},
           {"id": "k6", "kind": "JIB_PILLAR", "x": 1.0, "y": 1.0, "turn": None, "cranes": [{"reach": "far"}]},
           {"id": "k7", "kind": "JIB_PILLAR", "x": float("nan"), "y": 1.0, "cranes": [{}]}]
    ws.cranes.extend(bad)
    ps = R.plan(ws)
    assert len(ps) == len(bad) and not any(p.made for p in ps) and all(p.problems for p in ps)
    assert all(x.sentence() for x in R.check(ws))
    ws.cranes[:] = [{"id": "k1", "kind": "JIB_PILLAR", "x": 12.0, "y": 8.0, "cranes": [{"reach": "far", "height": 40.0}]}]
    p = R.plan(ws)[0]
    assert p.made and p.crane.reach == 4.0 and {"crane_setting", "crane_choice"} <= codes(p)


# --------------------------------------------------------------------------------- when the workshop itself changes

def _all_kinds():
    ws = hall(30.0, 20.0, eaves=9.0)
    put(ws, "JIB_PILLAR", {"x": 8.0, "y": 8.0, "turn": 20.0})
    put(ws, "JIB_WALL", S.on_wall(ws, 20.0, 0.4, 2.0))
    pl, own = S.gantry_place((4.0, 12.0), (24.0, 12.0), (4.0, 17.0))
    put(ws, "GANTRY", pl, ("span", "length"), **own)
    e = S.on_wall(ws, 29.6, 10.0, 2.0)
    put(ws, "SEMI_GANTRY", {"room": e["room"], "wall": e["wall"], "rail_z": None}, span=5.0)
    return ws


def _relative(ws, about):
    """Every crane's place as seen from the hall's first corner and wall."""
    a, b = np.array(ws.nodes[about[0]]), np.array(ws.nodes[about[1]])
    u = (b - a) / np.linalg.norm(b - a)
    R2 = np.array(((u[0], u[1]), (-u[1], u[0])))
    out = []
    for p in R.plan(ws):
        assert p.made, [x.sentence() for x in p.problems]
        m = np.array(p.matrix)
        out.append(np.concatenate((R2 @ (m[:2, 3] - a), R2 @ m[:2, 0])))
    return np.array(out)


def test_they_go_along_with_their_building_a_ready_made_hall_and_the_plan():
    ws = _all_kinds()
    ab = (ws.walls[0].a, ws.walls[0].b)
    was = _relative(ws, ab)
    b = WS.buildings(ws)[0]
    moved = copy.deepcopy(ws)
    WS.move_building(moved, WS.buildings(moved)[0], 50.0, -7.0, 35.0)
    assert np.allclose(_relative(moved, ab), was, atol=1e-6)
    assert np.allclose(_relative(PR.placed(ws, (3.0, 4.0), 70.0), ab), was, atol=1e-6)
    turned = copy.deepcopy(ws)
    c, s = math.cos(1.1), math.sin(1.1)
    WD.move_with(turned, lambda x, y: (5 + c * x - s * y, 2 + s * x + c * y))
    assert np.allclose(_relative(turned, ab), was, atol=1e-6)
    WS.remove_building(ws, b)
    ws.cranes = [e for e in ws.cranes if not e.get("room")]
    assert not ws.cranes
    out = hall()
    out.cranes.append(S.new_entry(out, "JIB_PILLAR", {"x": 40.0, "y": 8.0, "turn": 0.0}))
    WS.remove_building(out, WS.buildings(out)[0])
    assert len(out.cranes) == 1                                                                # one outside stays


def test_two_workshops_put_together_keep_each_crane_on_its_own_wall():
    a, b = _all_kinds(), _all_kinds()
    b = PR.placed(b, (60.0, 10.0), 0.0)
    both, _ren = PR.merge(a, b)
    ps = R.plan(both)
    assert len(ps) == 8 and len({p.id for p in ps}) == 8 and all(p.made for p in ps)
    for p, q in zip(ps[4:], R.plan(b)):
        assert np.allclose(p.matrix, q.matrix) and p.crane == q.crane


def test_a_wall_split_between_or_beside_a_crane_keeps_it_there():
    ws = _all_kinds()
    was = [p.matrix for p in R.plan(ws)]
    w = ws.cranes[1]["wall"]
    ws.split_wall(w, 10.0)
    assert ws.cranes[1]["wall"] != w and ws.cranes[1]["at"] == pytest.approx(10.0)
    assert np.allclose([p.matrix for p in R.plan(ws)], was)


def test_saved_and_read_again_it_is_the_same():
    ws = _all_kinds()
    again = W.from_data(copy.deepcopy(W.to_data(ws)))
    assert again.cranes == ws.cranes and [p.matrix for p in R.plan(again)] == [p.matrix for p in R.plan(ws)]


# ------------------------------------------------------------------------------------------------------ Lift and move

@pytest.mark.parametrize("kind", S.KINDS)
def test_the_way_over_a_machine_never_touches_it(kind):
    """The boxes ``crane_lift`` moves hold the crane's real shapes, and the way it finds keeps them off the machine."""
    across = 0.0 if kind == "GANTRY_CASTORS" else 0.8                                          # (between its narrow legs)
    c = C.fitted(C.Crane(**{"kind": kind, **S.START[kind], **({} if kind == "SEMI_GANTRY" else {"height": 4.5})}))
    s = C.sizes(c)
    lim = s.limits
    parts = C.parts(c)
    v = np.vstack([np.asarray(m.v, float) for g in ("bridge",) for q in parts[g] for m in q._m])
    if kind == "MONORAIL":                                                                     # (its track stands still)
        v = np.vstack([np.asarray(m.v, float) for q in parts["trolley"] for m in q._m if "endant" not in q.name])
        v = v[v[:, 2] > s.z_rope - 0.05]
    if kind == "LIGHT":                                                                        # (its wheels run in the tracks)
        v = v[v[:, 2] < s.z_gt]
    boxes = crane_lift._Way(c, None).at(0.0, 0.0, 0.02)
    inside = np.zeros(len(v), bool)
    for pts, z0, z1 in boxes:
        xs, ys = [x for x, _y in pts], [y for _x, y in pts]
        inside |= (v[:, 0] >= min(xs)) & (v[:, 0] <= max(xs)) & (v[:, 1] >= min(ys)) & (v[:, 1] <= max(ys)) & \
            (v[:, 2] >= z0 - 0.02) & (v[:, 2] <= z1 + 0.02)
    if kind.startswith("JIB"):                                                                 # (its post is part of the foot)
        inside |= np.hypot(v[:, 0] - s.axis, v[:, 1]) < 0.6
    assert inside.mean() > 0.97, v[~inside][:5]
    a = C.hook_point(c, lim["bridge"][0] * 0.5 if kind.startswith("JIB") else lim["bridge"][0], lim["trolley"][1] * across,
                     lim["hoist"][1])
    e = C.hook_point(c, lim["bridge"][1] * 0.5, lim["trolley"][1] * across, 0.0)
    box = [(e[0] - 0.4, e[1] - 0.4, 0.0), (e[0] + 0.4, e[1] + 0.4, 1.0)]
    got = crane_lift.ends(c, a, (e[0], e[1], 1.5), box)
    assert got.kind == "over" and crane_lift._Way(c, box).free(got.start, got.end)
    tall = [box[0], (box[1][0], box[1][1], s.hook_high + 1.0)]
    got = crane_lift.ends(c, a, (e[0], e[1], tall[1][2] + 0.5), tall)
    assert got is None or (got.kind == "low" and crane_lift._Way(c, tall).free(got.start, got.end))


def test_the_clash_check_reads_no_hook_block_inside_its_own_trolley():
    """A trolley is several solids that run into each other. The clash check turned the side of a beam that ends in
    another one inside out, and a hook block 45 mm beside that beam read as 57 mm inside it (10 t, two girders)."""
    pytest.importorskip("bpy")
    from fresing_render.core import clash_pairs

    def mesh(pieces):
        v, t, n = [], [], 0
        for q in pieces:
            for m in q._m:
                a = np.asarray(m.v, float)
                v.append(a)
                t.append(np.asarray(m.f if hasattr(m, "f") else m.t) + n)
                n += len(a)
        return np.vstack(v), np.vstack(t)
    for kind in ("BRIDGE", "GANTRY"):
        c = C.fitted(C.Crane(**{**(K.START[kind] if kind != "BRIDGE" else {}), "kind": kind, "span": 7.0,
                                "capacity_t": 10.0, "girders": 2}))
        parts = C.parts(c)
        v, t = mesh([q for q in parts["trolley"] if q.name == "Trolley frame"])
        for tris in (t, np.vstack((t[:400], t[400:, ::-1]))):                   # pieces drawn inside out are still turned
            assert clash_pairs.Mesh(v, tris).depths(mesh(parts["hook"])[0])[0].max() < 1e-4, kind


def test_a_generated_hall_keeps_its_own_cranes_when_it_is_lifted_out_and_put_back():
    from fresing_render.core import workshop_gen as G
    from fresing_render.core import workshop_halls as H
    ws, _h = H.put(W.Workshop(), G.make("machine", "S", 3).ws)
    ws, second = H.put(ws, PR.placed(G.make("machine", "S", 4).ws, (60.0, 0.0), 0.0))
    for i, b in enumerate(WS.buildings(ws)):
        pts = [ws.nodes[n] for n in ws.room(b.rooms[0]).nodes]
        wall = next(w for w in ws.walls if w.id in b.walls)
        x, y = (sum(p[k] for p in pts) / len(pts) for k in (0, 1))
        ws.cranes.append(S.new_entry(ws, "JIB_PILLAR", {"x": x, "y": y, "turn": 0.0}))
        ws.cranes.append(S.new_entry(ws, "JIB_WALL", {"room": b.rooms[0], "wall": wall.id, "at": 2.0}))
        ws.cranes.append(S.new_entry(ws, "SEMI_GANTRY", {"room": b.rooms[0], "wall": wall.id, "rail_z": None}))
    stands = lambda q: {p.id: p.matrix for p in R.plan(q) if p.made and p.crane.kind in S.KINDS}  # noqa: E731
    was = stands(ws)
    b = next(q for q in WS.buildings(ws) if q.id == second.id)
    sub, rest = H.pull(ws, H.hall_of(ws, second.id))
    assert len(stands(rest)) == len(stands(sub)) == len(was) // 2 == 3
    back, _h = H.put(rest, sub, keep=H.hall_of(ws, second.id).ids)
    got = sorted(np.round(np.array(m), 4).tolist() for m in stands(back).values())
    assert np.allclose(got, sorted(np.round(np.array(m), 4).tolist() for m in was.values()), atol=1e-3)
    H.remove(ws, b)
    assert len(stands(ws)) == 3 and len([c for c in ws.cranes if S.is_stand(c)]) == 3


def test_lift_and_move_counts_the_chain_hoist_under_the_arm():
    """Up to 1 t a jib has 0831a's chain hoist: its body and chain bag hang lower than the arm and go out with the hook."""
    from fresing_render.core import crane_lift as CL
    c = C.fitted(C.Crane(**{"kind": "JIB_PILLAR", **K.START["JIB_PILLAR"], "capacity_t": 1.0}))
    s = C.sizes(c)
    assert s.hoist is not None
    v = np.vstack([p.mesh.v for p in C.parts(c)["trolley"] if p.name not in ("Pendant", "Trolley frame")])
    for t in (0.0, 1.0):
        got = CL._Way(c, None).at(0.0, t)
        pts, z0, _z1 = min(got, key=lambda q: q[1])
        xs, ys = [a for a, _b in pts], [b for _a, b in pts]
        assert len(got) == 2 and min(xs) <= v[:, 0].min() + t + 1e-6 and max(xs) >= v[:, 0].max() + t - 1e-6
        assert min(ys) <= v[:, 1].min() + 1e-6 and max(ys) >= v[:, 1].max() - 1e-6 and z0 <= v[:, 2].min() + 1e-6 < s.z_low
    way = CL._Way(c, ((s.r_max - 0.2, -0.1, 0.0), (s.r_max + 0.2, 0.1, z0 + 0.05)))       # just into the bag
    assert way.hits(0.0, s.limits["trolley"][1], 0.0)
    assert S._part_words("JIB_PILLAR", "trolley") == "hoist"


@pytest.mark.parametrize("kind", ["JIB_PILLAR", "JIB_WALL"])
def test_a_jib_takes_the_hoist_its_load_needs(kind):
    """Up to 1 t a chain hoist, above it a wire rope hoist – by itself: the page has no choice for it (task 0831a's sizes)."""
    ws = hall()
    place = {"x": 12.0, "y": 8.0, "turn": 0.0} if kind == "JIB_PILLAR" else S.on_wall(ws, 12.0, 0.4, 2.0)
    for load, hoist in ((0.25, "CHAIN"), (1.0, "CHAIN"), (1.01, "ROPE"), (2.0, "ROPE"), (5.0, "ROPE")):
        ws.cranes[:] = [S.new_entry(ws, kind, place, capacity_t=load)]
        p = R.plan(ws)[0]
        assert p.made and p.crane.hoist == hoist and p.crane.capacity_t == pytest.approx(load), (load, p.crane.hoist)
        assert "crane_choice" not in codes(p), [q.sentence() for q in p.problems]
