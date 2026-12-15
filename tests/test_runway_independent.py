"""Independent tests of task 0623a's runway rules (core/workshop_runway.py, core/workshop_crane.py's envelope and
brackets, core/workshop.py's room_frame / check) – written from the brief and tasks/0623_prep/DESIGN.md §3, §4 by a
tester who did not write the code. Pure Python, no Blender."""

from __future__ import annotations

import copy
import json
import math

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_runway as R

EPS = 2e-3          # m: what rounding may take off a clearance


# ---------------------------------------------------------------------------------------------------------- helpers

def hall(width=30.0, depth=18.0, eaves=8.0, roof="pitched", columns=None, lamps=None, ridge=None, pitch=None,
         turn_deg=0.0, at=(0.0, 0.0)):
    ws = W.rectangle(width, depth, eaves=eaves, roof=roof, doors=False)
    r = ws.room("r1")
    if columns is not None:
        r.columns = columns
    if lamps is not None:
        r.lamps = lamps
    if ridge is not None:
        r.ridge = ridge
    if pitch is not None:
        r.pitch = pitch
    if turn_deg or at != (0.0, 0.0):
        a = math.radians(turn_deg)
        for k, (x, y) in list(ws.nodes.items()):
            ws.nodes[k] = (at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a))
    return ws


def with_crane(ws, room="r1", **choices):
    ws.cranes.append(R.new_entry(ws, room, **choices))
    return ws.cranes[-1]


def placed(ws, cid=None):
    out = R.plan(ws)
    if cid is None:
        return out
    return next(p for p in out if p.id == cid)


def stopping(probs):
    return [p for p in probs if p.stops]


def words(probs):
    return [p.sentence() for p in probs]


MOVING = ("bridge", "trolley", "hook", "rope", "pendant")


def _limits(c):
    return {j["key"]: j["limits"] for j in C.rig(c)}


def moving_boxes(p, bridge=0.0, trolley=0.0):
    """World AABBs of the moving pieces of placed crane ``p`` at these joint values (hook at its highest), each as
    its 8 corners in world (x, y, z)."""
    M = np.asarray(p.matrix, dtype=float)
    out = []
    for g, pieces in C.parts(p.crane).items():
        if g not in MOVING:
            continue
        dx, dy = bridge, (trolley if g in ("trolley", "hook", "rope") else 0.0)
        for pc in pieces:
            lo, hi = pc.bounds()
            corners = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1])
                                for z in (lo[2], hi[2])])
            corners[:, 0] += dx
            corners[:, 1] += dy
            w = corners @ M.T
            out.append((g, pc.name, w[:, :3]))
    return out


def poses(p):
    L = _limits(p.crane)
    b0, b1 = L["bridge"]
    t0, t1 = L["trolley"]
    for b in (b0, (b0 + b1) / 2, b1):
        for t in (t0, 0.0, t1):
            yield b, t


def clearances(ws, p, rid=None):
    """(side to walls, side to columns, ends to end walls, top to roof underside) – the smallest over the crane's
    moving parts at its bridge and trolley limits (and halfway). Room frame from ``room_frame``."""
    rf = W.room_frame(ws, rid or p.room)
    side_wall = side_col = end_wall = top = math.inf
    dep, fl = rf.section[0], rf.section[1]
    cols = [(rf.uv(x, y), top_) for x, y, top_ in rf.columns]
    for b, t in poses(p):
        for g, name, pts in moving_boxes(p, b, t):
            uv = np.array([rf.uv(x, y) for x, y, _z in pts])
            u0, u1 = uv[:, 0].min(), uv[:, 0].max()
            v0, v1 = uv[:, 1].min(), uv[:, 1].max()
            z1 = pts[:, 2].max()
            z0 = pts[:, 2].min()
            side_wall = min(side_wall, v0 - (rf.vmin + rf.wall_gap), (rf.vmax - rf.wall_gap) - v1)
            end_wall = min(end_wall, u0 - (rf.umin + rf.wall_gap), (rf.umax - rf.wall_gap) - u1)
            for v in (v0, v1):
                top = min(top, rf.under(v) - z1)
            for (cu, cv), ctop in cols:
                if z0 > ctop:
                    continue
                du = max(cu - fl / 2 - u1, u0 - (cu + fl / 2), 0.0)
                dv = max(cv - dep / 2 - v1, v0 - (cv + dep / 2), 0.0)
                d = math.hypot(du, dv) if (du > 0 and dv > 0) else max(du, dv)
                side_col = min(side_col, d)
    return side_wall, side_col, end_wall, top


def crane_top(p):
    zt = -math.inf
    for b, t in poses(p):
        for g, name, pts in moving_boxes(p, b, t):
            zt = max(zt, pts[:, 2].max())
    return zt


def free_column_clear(ws, p):
    """The smallest distance of the moving parts from the workshop's free columns (ws.columns)."""
    best = math.inf
    for col in ws.columns:
        for b, t in poses(p):
            for g, name, pts in moving_boxes(p, b, t):
                x0, x1 = pts[:, 0].min(), pts[:, 0].max()
                y0, y1 = pts[:, 1].min(), pts[:, 1].max()
                dx = max(col.x - 0.15 - x1, x0 - (col.x + 0.15), 0.0)
                dy = max(col.y - 0.15 - y1, y0 - (col.y + 0.15), 0.0)
                best = min(best, max(dx, dy) if not (dx > 0 and dy > 0) else math.hypot(dx, dy))
    return best


# ---------------------------------------------------------------------------------------------------------- §4.1–4.4

def _rows_faces(rf):
    vs = sorted({round(rf.uv(x, y)[1], 4) for x, y, _t in rf.columns})
    return vs


def test_span_from_column_faces_and_side_gap():
    ws = hall(30, 18, 8.0)
    with_crane(ws)
    p = placed(ws, "k1")
    rf = W.room_frame(ws, "r1")
    assert p.made, words(p.problems)
    assert p.carried == "columns"
    vs = _rows_faces(rf)
    faces = (vs[-1] - rf.section[0] / 2) - (vs[0] + rf.section[0] / 2)
    env = C.envelope(p.crane)
    assert p.crane.span == pytest.approx(faces - 2 * (env.side + R.SIDE_GAP), abs=0.01)
    assert p.crane.span == pytest.approx(16.56, abs=0.05)          # DESIGN §4.2's measured number


def test_span_from_wall_faces_without_columns():
    ws = hall(30, 18, 8.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    rf = W.room_frame(ws, "r1")
    assert p.made and p.carried == "walls"
    faces = (rf.vmax - rf.vmin) - 2 * rf.wall_gap
    env = C.envelope(p.crane)
    assert p.crane.span == pytest.approx(faces - 2 * (env.side + R.SIDE_GAP), abs=0.01)
    assert p.crane.span == pytest.approx(17.02, abs=0.05)


@pytest.mark.parametrize("width", [12.0, 30.0, 47.3])
def test_runway_length_end_wall_to_end_wall(width):
    ws = hall(width, 15.0, 8.0)
    with_crane(ws)
    p = placed(ws, "k1")
    rf = W.room_frame(ws, "r1")
    assert p.made, words(p.problems)
    assert p.crane.length == pytest.approx((rf.umax - rf.umin) - 2 * rf.wall_gap - 2 * R.END_GAP, abs=1e-3)
    (a, b), _ = p.rails
    assert math.dist(a, b) == pytest.approx(p.crane.length, abs=1e-3)


@pytest.mark.parametrize("roof", ["pitched", "mono", "flat"])
@pytest.mark.parametrize("lamps", ["highbay", "none"])
def test_rail_as_high_as_fits(roof, lamps):
    ws = hall(30, 18, 8.0, roof=roof, lamps=lamps)
    with_crane(ws)
    p = placed(ws, "k1")
    assert p.made, words(p.problems)
    rf = W.room_frame(ws, "r1")
    vs = [rf.uv(x, y)[1] for x, y in p.area]
    ceiling = min(rf.under(min(vs)), rf.under(max(vs)))
    env = C.envelope(p.crane)
    room = R.TOP_GAP + (R.LAMP_ZONE if lamps != "none" else 0.0)
    assert p.crane.rail_z + env.top + room == pytest.approx(ceiling, abs=0.01)
    # and the real shapes keep it too
    _sw, _sc, _ew, top = clearances(ws, p)
    assert top >= R.TOP_GAP - EPS


def test_user_rail_height_kept_when_it_fits():
    ws = hall(30, 18, 8.0)
    e = with_crane(ws)
    e["rail_z"] = 4.5
    p = placed(ws, "k1")
    assert p.made
    assert p.crane.rail_z == pytest.approx(4.5, abs=1e-6)
    assert not stopping(p.problems)


def test_user_rail_too_high_said_in_words():
    ws = hall(30, 18, 8.0)
    e = with_crane(ws)
    e["rail_z"] = 7.5
    p = placed(ws, "k1")
    said = words(p.problems)
    assert said, "a rail typed so high the crane reaches the roof must be said"
    assert all("{" not in s for s in said)
    if p.made:              # if a model is made anyway, it must not be made into the roof silently
        _sw, _sc, _ew, top = clearances(ws, p)
        assert top >= 0.0 or said


def test_user_rail_too_low_said_in_words():
    ws = hall(30, 18, 8.0)
    e = with_crane(ws)
    e["rail_z"] = 1.0                      # below 0617's lowest rail (2.5 m): fitted() raises it without a word
    p = placed(ws, "k1")
    assert words(p.problems), "a rail height the model does not take must be said (R9)"
    # the check of the whole workshop says it too
    assert any(pr.code.startswith("crane") for pr in W.check(ws))


def test_hook_low_changed_by_fitted_is_said():
    """R9: 0617's fitted() changes a choice without a word – the user's hook_low 3.0 m on a 2.5 m rail."""
    ws = hall(30, 18, 8.0)
    e = with_crane(ws, hook_low=3.0)
    e["rail_z"] = 2.5
    p = placed(ws, "k1")
    assert p.made
    if abs(p.crane.hook_low - 3.0) > 1e-6:
        assert words(p.problems), f"hook_low 3.0 became {p.crane.hook_low:.3f} without a word"


# -------------------------------------------------------------------------------------------------- grid, on, bays

def _grid_hall():
    ws = hall(30, 30, 12.0, columns="grid", roof="flat")
    ws.room("r1").column_across = 12.0          # rows at 0.3, 15, 29.7: two bays of ~14.7 m
    return ws


def test_grid_bay_runs_between_two_neighbouring_rows():
    ws = _grid_hall()
    rf = W.room_frame(ws, "r1")
    vs = _rows_faces(rf)
    assert len(vs) >= 3, vs
    for bay in (0, 1, len(vs) - 1):
        ws.cranes.clear()
        e = with_crane(ws)
        e["bay"] = bay
        p = placed(ws, "k1")
        assert p.made, (bay, words(p.problems))
        av = sorted(rf.uv(x, y)[1] for x, y in p.area)
        inside = [v for v in vs if av[0] - 1e-6 < v < av[-1] + 1e-6]
        assert not inside, f"bay {bay}: a column row at v={inside} stands inside the swept width {av[0]}…{av[-1]}"
        _sw, side_col, _ew, top = clearances(ws, p)
        assert side_col >= R.SIDE_GAP - EPS, (bay, side_col)
        assert top >= R.TOP_GAP - EPS


def test_grid_bay_beyond_the_rows_said():
    ws = _grid_hall()
    e = with_crane(ws)
    e["bay"] = 40
    p = placed(ws, "k1")
    said = words(p.problems)
    if p.made:
        _sw, side_col, _ew, _t = clearances(ws, p)
        assert side_col >= R.SIDE_GAP - EPS
    else:
        assert said


def test_on_walls_in_a_room_with_columns_misses_the_columns():
    ws = hall(30, 18, 8.0)                       # columns along the walls (furnish)
    e = with_crane(ws)
    e["on"] = "walls"
    p = placed(ws, "k1")
    if not p.made:
        assert stopping(p.problems)
        return
    _sw, side_col, _ew, _t = clearances(ws, p)
    assert side_col >= R.SIDE_GAP - EPS, f"on walls: the bridge comes {side_col:.3f} m to the room's columns"


def test_on_columns_in_a_room_without_columns():
    ws = hall(30, 18, 8.0, columns="none")
    e = with_crane(ws)
    e["on"] = "columns"
    p = placed(ws, "k1")
    assert p.made or stopping(p.problems)
    if p.made:
        assert p.carried in ("walls", "columns")
        if p.carried == "columns":
            pytest.fail("carried by columns in a room with no columns")


@pytest.mark.parametrize("bad", ["sideways", None, 3, ["walls"]])
def test_on_unknown_choice(bad):
    ws = hall(30, 18, 8.0)
    e = with_crane(ws)
    e["on"] = bad
    p = placed(ws, "k1")             # never raises
    assert p.made or words(p.problems)


# ---------------------------------------------------------------------------------------------- two (and three) cranes

def _two(width=40.0):
    ws = hall(width, 18.0, 8.0)
    e = with_crane(ws, name="A")
    e["cranes"].append({"name": "B", "capacity_t": 5})
    return ws


def test_second_crane_at_the_far_end_turned_and_keep_free():
    ws = _two()
    a, b = placed(ws, "k1"), placed(ws, "k1.2")
    assert a.made and b.made, words(a.problems + b.problems)
    Ma, Mb = np.asarray(a.matrix), np.asarray(b.matrix)
    # B is turned half a turn about z
    assert Mb[0, 0] == pytest.approx(-Ma[0, 0], abs=1e-6)
    assert Mb[1, 1] == pytest.approx(-Ma[1, 1], abs=1e-6)
    assert b.crane.runway is False and a.crane.runway is True
    assert a.crane.keep_free > 0 and b.crane.keep_free > 0
    # A at the end of its travel does not reach B parked, and the other way round
    La, Lb = _limits(a.crane)["bridge"], _limits(b.crane)["bridge"]

    def xrange_(p, bv):
        xs = np.concatenate([pts[:, 0] for g, n, pts in moving_boxes(p, bv, 0.0) if g in ("bridge",)])
        return xs.min(), xs.max()
    a_far = xrange_(a, La[1])
    b_park = xrange_(b, 0.0)
    assert a_far[1] <= b_park[0] + 1e-3, (a_far, b_park)
    b_far = xrange_(b, Lb[1])
    a_park = xrange_(a, 0.0)
    assert b_far[0] >= a_park[1] - 1e-3, (b_far, a_park)
    # the design's 40 m numbers
    assert La[1] == pytest.approx(31.41, abs=0.3)


def test_second_crane_alone_keeps_own_name_and_colours():
    ws = _two()
    ws.cranes[0]["cranes"][1]["colour"] = "RAL 3000"
    a, b = placed(ws, "k1"), placed(ws, "k1.2")
    assert b.crane.name == "B" and b.crane.colour == "RAL 3000" and a.crane.colour != "RAL 3000"
    # both rails the same: B rides the same runway
    assert a.crane.span == pytest.approx(b.crane.span, abs=1e-6)
    assert a.crane.rail_z == pytest.approx(b.crane.rail_z, abs=1e-6)


def test_two_cranes_too_short_a_runway_said():
    ws = _two(width=10.0)
    out = placed(ws)
    assert all(p.made or stopping(p.problems) for p in out)
    a = next(p for p in out if p.id == "k1")
    b = next(p for p in out if p.id == "k1.2")
    if a.made and b.made:
        La = _limits(a.crane)["bridge"]
        assert La[1] >= 0.0 and La[1] >= La[0]


def test_a_third_crane_on_a_runway_is_said():
    ws = _two()
    ws.cranes[0]["cranes"].append({"name": "C"})
    out = placed(ws)
    made = [p for p in out if p.made]
    assert len(made) <= R.MOST
    third = [p for p in out if p.index == 2]
    said = words(R.check(ws))
    assert (not third or not third[0].made) and said, (said, [p.id for p in out])


def test_new_entry_ids_free():
    ws = hall()
    e1 = R.new_entry(ws, "r1")
    ws.cranes.append(e1)
    e2 = R.new_entry(ws, "r1")
    assert e1["id"] != e2["id"]
    ws.cranes.append(e2)
    ws.cranes.remove(e1)
    e3 = R.new_entry(ws, "r1")
    assert e3["id"] not in (e2["id"],)


def test_new_entry_leaves_out_not_own():
    ws = hall()
    e = R.new_entry(ws, "r1", span=5.0, rail_z=3.0, capacity_t=5, bogus=1)
    c = e["cranes"][0]
    assert "span" not in c and "rail_z" not in c and "bogus" not in c
    assert c.get("capacity_t") == 5


# ------------------------------------------------------------------------------------------------------- no model

def _no_model(ws, cid="k1"):
    p = placed(ws, cid)
    assert not p.made, f"a model was planned: {words(p.problems)}"
    s = stopping(p.problems)
    assert s, "no model and no sentence that says why"
    for t in words(s):
        assert t and "{" not in t and "}" not in t
    return words(s)


def test_room_gone():
    ws = hall()
    e = with_crane(ws)
    e["room"] = "r99"
    _no_model(ws)


def test_room_gone_after_a_wall_removed():
    ws = hall()
    with_crane(ws)
    ws.remove_wall("wAB")
    _no_model(ws)


def test_open_roof():
    ws = hall(roof="open")
    with_crane(ws)
    said = _no_model(ws)
    assert any("hall" in s.lower() or "roof" in s.lower() for s in said)


def test_too_narrow():
    ws = hall(30, 5.5, 8.0)
    with_crane(ws)
    _no_model(ws)


def test_too_short():
    ws = hall(6.0, 5.9, 8.0, ridge="short")
    with_crane(ws)
    p = placed(ws, "k1")
    if p.made:
        L = _limits(p.crane)["bridge"]
        assert L[1] >= 0.0
        _sw, _sc, ew, _t = clearances(ws, p)
        assert ew >= 0.0


def test_too_short_runway_for_its_own_bridge():
    ws = hall(4.0, 20.0, 8.0, ridge="short", columns="none")   # u across the 4 m: a 20 m span on a 3.6 m runway?
    with_crane(ws)
    p = placed(ws, "k1")
    if p.made:
        _sw, _sc, ew, _t = clearances(ws, p)
        assert ew >= -EPS, f"the bridge reaches {ew:.3f} m past the end walls"


def test_too_low():
    ws = hall(30, 18, 3.4, roof="flat", columns="none")
    with_crane(ws)
    _no_model(ws)


def test_too_low_for_50t():
    ws = hall(30, 18, 6.0, roof="flat", columns="none")
    with_crane(ws, capacity_t=50)
    p = placed(ws, "k1")
    if p.made:
        _sw, _sc, _ew, top = clearances(ws, p)
        assert top >= R.TOP_GAP - EPS, top
        assert p.crane.hook_low < p.crane.rail_z


def _l_shaped():
    ws = W.Workshop(name="L")
    pts = {"A": (0, 0), "B": (30, 0), "C": (30, 10), "D": (12, 10), "E": (12, 18), "F": (0, 18)}
    for k, v in pts.items():
        ws.nodes[k] = v
    for a, b in ("AB", "BC", "CD", "DE", "EF", "FA"):
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, 0.3))
    ws.rooms.append(W.Room("r1", tuple("ABCDEF"), "L hall", 8.0, "flat"))
    W.furnish(ws, "r1")
    ws.sync_rooms()
    return ws


def test_l_shaped_room_not_a_rectangle():
    ws = _l_shaped()
    with_crane(ws)
    p = placed(ws, "k1")
    if p.made:
        # the swept area must lie inside the outline
        rf = W.room_frame(ws, "r1")
        for x, y in p.area:
            assert W._point_in(rf.outline, x, y), (x, y)
    else:
        assert stopping(p.problems)


def test_room_standing_inside_the_swept_area():
    ws = hall(30, 18, 8.0, columns="none")
    for k, v in {"P": (10, 6), "Q": (14, 6), "S": (14, 10), "T": (10, 10)}.items():
        ws.nodes[k] = v
    for a, b in ("PQ", "QS", "ST", "TP"):
        ws.add_wall(a, b, 0.2, sync=False)
    ws.sync_rooms()
    hall_id = next(r.id for r in ws.rooms if r.name == "Workshop")
    with_crane(ws, room=hall_id)
    _no_model(ws)


def test_wall_standing_into_the_swept_area():
    ws = hall(30, 18, 8.0, columns="none")
    ws.nodes["P"] = (15.0, 0.0)
    ws.nodes["Q"] = (15.0, 6.0)
    # split wAB at 15 so P is on it
    ws.walls = [w for w in ws.walls if w.id != "wAB"]
    ws.walls.append(W.Wall("wAP", "A", "P", 0.3))
    ws.walls.append(W.Wall("wPB", "P", "B", 0.3))
    ws.walls.append(W.Wall("wPQ", "P", "Q", 0.2))
    ws.sync_rooms()
    rid = ws.rooms[0].id
    with_crane(ws, room=rid)
    _no_model(ws)


def test_free_column_standing_in_the_swept_area():
    """A column the user put in the middle of the hall (ws.columns) – the bridge runs through it."""
    ws = hall(30, 18, 8.0, columns="none")
    ws.columns.append(W.Column("c1", 15.0, 9.0))
    with_crane(ws)
    p = placed(ws, "k1")
    if p.made:
        d = free_column_clear(ws, p)
        assert d >= R.SIDE_GAP - EPS or stopping(p.problems), \
            f"a crane is planned through a free column ({d:.3f} m) with no sentence: {words(p.problems)}"


def test_no_model_keeps_the_entry():
    ws = hall()
    e = with_crane(ws)
    e["room"] = "nope"
    before = copy.deepcopy(ws.cranes)
    R.plan(ws)
    R.check(ws)
    W.check(ws)
    assert ws.cranes == before


# -------------------------------------------------------------------------------------------- turned rooms, ridges

@pytest.mark.parametrize("turn", [0.0, 30.0, 90.0, 137.0, -60.0])
def test_turned_room(turn):
    ws = hall(30, 18, 8.0, turn_deg=turn, at=(100.0, -50.0))
    with_crane(ws)
    p = placed(ws, "k1")
    assert p.made, words(p.problems)
    rf = W.room_frame(ws, "r1")
    (a, b), (c, d) = p.rails
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    assert abs(ux * rf.ux + uy * rf.uy) == pytest.approx(1.0, abs=1e-6), "rails must run along u"
    assert p.crane.span == pytest.approx(16.56, abs=0.05)
    assert p.crane.length == pytest.approx(29.6, abs=0.01)
    for x, y in p.area:
        assert W._point_in(rf.outline, x, y)
    sw, sc, ew, top = clearances(ws, p)
    assert sw >= R.SIDE_GAP - EPS and sc >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS and ew >= -EPS, \
        (sw, sc, ew, top)
    # the model's matrix: rails and frame agree
    M = np.asarray(p.matrix)
    x_axis = M[:3, 0]
    assert abs(x_axis[0] * rf.ux + x_axis[1] * rf.uy) == pytest.approx(1.0, abs=1e-6)


def test_ridge_short():
    ws = hall(30, 18, 8.0, ridge="short", columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    rf = W.room_frame(ws, "r1")
    if p.made:
        (a, b), _ = p.rails
        ux = (b[0] - a[0]) / math.dist(a, b)
        assert abs(ux * rf.ux + (b[1] - a[1]) / math.dist(a, b) * rf.uy) == pytest.approx(1.0, abs=1e-6)
        sw, sc, ew, top = clearances(ws, p)
        assert sw >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS and ew >= -EPS, (sw, ew, top)
    else:
        assert stopping(p.problems)


@pytest.mark.parametrize("ridge", [0.0, 180.0, 90.0, 270.0, 45.0])
def test_mono_both_ways(ridge):
    ws = hall(30, 18, 8.0, roof="mono", ridge=ridge, pitch=8.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    if not p.made:
        assert stopping(p.problems)
        return
    rf = W.room_frame(ws, "r1")
    for x, y in p.area:
        assert W._point_in(rf.outline, x, y), f"ridge {ridge}: swept corner {x:.2f}, {y:.2f} outside the room"
    sw, sc, ew, top = clearances(ws, p)
    assert sw >= R.SIDE_GAP - EPS and top >= R.TOP_GAP - EPS and ew >= -EPS, (ridge, sw, ew, top)


def test_pitched_ridge_at_an_angle_in_an_upright_room():
    ws = hall(30, 30, 10.0, roof="pitched", ridge=45.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    if p.made:
        rf = W.room_frame(ws, "r1")
        for x, y in p.area:
            assert W._point_in(rf.outline, x, y), (x, y)
        sw, sc, ew, top = clearances(ws, p)
        assert top >= R.TOP_GAP - EPS, top
    else:
        assert stopping(p.problems)


# ------------------------------------------------------------------------------------------------- the two-room example

@pytest.mark.parametrize("rid", ["hall", "shop"])
def test_example_rooms(rid):
    ws = W.example()
    with_crane(ws, room=rid)
    p = placed(ws, "k1")
    assert p.made, words(p.problems)
    sw, sc, ew, top = clearances(ws, p)
    assert sw >= R.SIDE_GAP - EPS, sw
    assert sc >= R.SIDE_GAP - EPS, sc
    assert ew >= -EPS, ew
    assert top >= R.TOP_GAP - EPS, top
    assert p.carried == ("columns" if rid == "hall" else "walls")


def test_example_both_rooms_at_once_and_check_is_clean():
    ws = W.example()
    with_crane(ws, room="hall")
    with_crane(ws, room="shop", capacity_t=5, girders=1)
    out = placed(ws)
    assert [p.made for p in out] == [True, True]
    assert out[0].id != out[1].id
    codes = [p.code for p in W.check(ws) if p.stops]
    assert not [c for c in codes if c.startswith("crane")], codes


# -------------------------------------------------------------------------------------------------------- lamps

@pytest.mark.parametrize("roof", ["pitched", "flat", "mono"])
def test_lamp_drop_keeps_lamps_above(roof):
    ws = hall(30, 18, 8.0, roof=roof, lamps="highbay")
    with_crane(ws)
    p = placed(ws, "k1")
    assert p.made and p.lamp_drop is not None
    ws.room("r1").lamp_drop = p.lamp_drop
    p2 = placed(ws, "k1")
    assert not [pr for pr in p2.problems if pr.code == "crane_lamps"], words(p2.problems)
    top = crane_top(p2)
    # the lamps' own shapes, from the workshop's parts
    lamp_parts = [pt for name, pt in W.parts(ws, detail="full").items() if name.startswith("lamps")]
    assert lamp_parts
    low = math.inf
    xs = [x for x, y in p2.area]
    ys = [y for x, y in p2.area]
    for pt in lamp_parts:
        pts = np.asarray(pt.arrays()["co"], dtype=float).reshape(-1, 3)
        inside = (pts[:, 0] >= min(xs)) & (pts[:, 0] <= max(xs)) & (pts[:, 1] >= min(ys)) & (pts[:, 1] <= max(ys))
        if inside.any():
            low = min(low, pts[inside, 2].min())
    for x, y, z in W.lamp_points(ws, "r1"):
        if min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys):
            low = min(low, z)
    assert low - top >= R.LAMP_CLEAR - EPS, f"lamps {low - top:.3f} m above the crane's top"


def test_lamp_drop_set_low_later_is_said():
    ws = hall(30, 18, 8.0, lamps="highbay")
    with_crane(ws)
    ws.room("r1").lamp_drop = 2.5
    p = placed(ws, "k1")
    assert any(pr.code == "crane_lamps" for pr in p.problems)
    s = [pr.sentence() for pr in p.problems if pr.code == "crane_lamps"][0]
    assert "{" not in s and "m" in s


# ------------------------------------------------------------------------------------------- hand-edited entries

BAD = [
    "a text",
    None,
    42,
    [],
    {},
    {"id": "k1"},
    {"id": "k1", "room": "r1"},
    {"id": "k1", "room": "r1", "cranes": "many"},
    {"id": "k1", "room": "r1", "cranes": [None]},
    {"id": "k1", "room": "r1", "cranes": ["x"]},
    {"id": "k1", "room": "r1", "cranes": [{"capacity_t": "lots"}]},
    {"id": "k1", "room": "r1", "cranes": [{"capacity_t": float("nan")}]},
    {"id": "k1", "room": "r1", "cranes": [{"capacity_t": float("inf"), "girders": -7}]},
    {"id": "k1", "room": "r1", "cranes": [{"capacity_t": 1e300, "hook_low": -1e300}]},
    {"id": "k1", "room": "r1", "rail_z": float("nan"), "cranes": [{}]},
    {"id": "k1", "room": "r1", "rail_z": "high", "cranes": [{}]},
    {"id": "k1", "room": "r1", "rail_z": 1e9, "cranes": [{}]},
    {"id": "k1", "room": "r1", "rail_z": -5, "cranes": [{}]},
    {"id": "k1", "room": "r1", "bay": "two", "cranes": [{}]},
    {"id": "k1", "room": "r1", "bay": float("nan"), "cranes": [{}]},
    {"id": "k1", "room": "r1", "bay": -3, "cranes": [{}]},
    {"id": "k1", "room": "r1", "bay": 1e12, "cranes": [{}]},
    {"id": "k1", "room": ["r1"], "cranes": [{}]},
    {"id": 5, "room": "r1", "cranes": [{}]},
    {"id": "k{1}", "room": "r1", "cranes": [{"name": "Crane {big}"}]},
    {"id": "k1", "room": "r1", "cranes": [{"name": None, "colour": 7, "control": "TELEPATHY", "walkway": True}]},
    {"id": "k1", "room": "r1", "cranes": [{"remote": "no", "pendant_at": "x"}]},
    {"id": "k1", "room": "r1", "cranes": [{}] * 5},
    {"id": "k1", "room": "r1", "cranes": [{"girders": 1.6, "capacity_t": 0}]},
]


@pytest.mark.parametrize("entry", BAD, ids=[f"bad{i}" for i in range(len(BAD))])
def test_broken_entries_never_raise(entry):
    ws = hall()
    ws.cranes.append(copy.deepcopy(entry))
    out = R.plan(ws)
    probs = R.check(ws)
    allp = W.check(ws)
    for p in out:
        for pr in p.problems:
            pr.sentence()
    for pr in probs + allp:
        s = pr.sentence()
        assert isinstance(s, str) and s
    # a model that is made is made from fitted numbers
    for p in out:
        if p.made:
            assert not C.problems(p.crane), C.problems(p.crane)
            for v in (p.crane.span, p.crane.length, p.crane.rail_z, p.crane.capacity_t):
                assert math.isfinite(v)
    # the workshop still reads back
    W.from_data(json.loads(json.dumps(W.to_data(ws), allow_nan=True)))


@pytest.mark.parametrize("entry", BAD, ids=[f"bad{i}" for i in range(len(BAD))])
def test_broken_entries_are_said(entry):
    ws = hall()
    ws.cranes.append(copy.deepcopy(entry))
    out = R.plan(ws)
    probs = R.check(ws)
    # something that cannot be a crane gives no model AND a sentence; never a silent drop
    if not out or not any(p.made for p in out):
        assert probs, f"entry {entry!r}: no model and no sentence"


def test_two_runways_same_id():
    ws = hall()
    with_crane(ws)
    ws.cranes.append(copy.deepcopy(ws.cranes[0]))
    out = R.plan(ws)
    ids = [p.id for p in out if p.made]
    assert len(ids) == len(set(ids)), f"two models with the same id {ids}"


def test_unknown_keys_kept_through_to_data_from_data():
    ws = hall()
    e = with_crane(ws)
    e["future_key"] = {"x": 1}
    e["cranes"][0]["future_crane_key"] = [1, 2]
    d = json.loads(json.dumps(W.to_data(ws)))
    ws2 = W.from_data(d)
    assert ws2.cranes[0]["future_key"] == {"x": 1}
    assert ws2.cranes[0]["cranes"][0]["future_crane_key"] == [1, 2]
    R.plan(ws2)
    d2 = W.to_data(ws2)
    assert d2["cranes"][0]["future_key"] == {"x": 1}
    assert d2["cranes"][0]["cranes"][0]["future_crane_key"] == [1, 2]
    p = placed(ws2, "k1")
    assert p.made


def test_cranes_not_a_list():
    ws = hall()
    ws.cranes = {"k1": {}}               # a newer / broken file
    R.plan(ws)
    W.check(ws)
    R.check(ws)


def test_room_frame_of_a_missing_room():
    ws = hall()
    assert W.room_frame(ws, "nope") is None


def test_broken_workshop_with_a_crane():
    ws = hall()
    with_crane(ws)
    ws.rooms[0].eaves = float("nan")
    R.plan(ws)
    assert W.check(ws)
    ws.rooms[0].eaves = "high"
    R.plan(ws)
    assert W.check(ws)
    ws.nodes["A"] = ("x", None)
    R.plan(ws)
    assert W.check(ws)


def test_sentences_use_the_given_units():
    ws = hall(30, 5.5, 8.0)
    with_crane(ws)
    probs = R.check(ws)
    assert probs
    seen = []

    def show(v, kind):
        seen.append(kind)
        return f"<{v:.3f}>"
    for pr in probs:
        pr.sentence(show)
    for pr in probs:
        assert " m" not in pr.text.replace("{", "").split("}")[0] or pr.values  # numbers go through show


# ----------------------------------------------------------------------------------------------- envelope vs parts

def _sweep():
    out = []
    for span in (5.0, 9.3, 16.56, 24.0, 35.0):
        for cap in (1.0, 5.0, 10.0, 32.0, 50.0):
            for g in (1, 2):
                for walkway in ("AUTO", "YES", "NO"):
                    for control in ("PENDANT", "RADIO"):
                        out.append(dict(span=span, capacity_t=cap, girders=g, walkway=walkway, control=control))
    return out


SWEEP = _sweep()


@pytest.mark.parametrize("kw", SWEEP[::3], ids=lambda kw: "-".join(str(v) for v in kw.values()))
def test_envelope_matches_the_shapes(kw):
    c = C.fitted(C.Crane(rail_z=12.0, length=30.0, **kw))
    env = C.envelope(c)
    P = C.parts(c)
    lo_y, hi_y, hi_z = math.inf, -math.inf, -math.inf
    for g in ("bridge", "trolley", "hook", "rope", "pendant"):
        for pc in P.get(g, []):
            lo, hi = pc.bounds()
            if g == "pendant":
                hi_z = max(hi_z, hi[2])
                continue
            lo_y, hi_y, hi_z = min(lo_y, lo[1]), max(hi_y, hi[1]), max(hi_z, hi[2])
    L = _limits(c)["trolley"]
    # the trolley moves, but stays inside the bridge's reach
    below = -c.span / 2 - lo_y
    above = hi_y - c.span / 2
    top = hi_z - c.rail_z
    assert env.below == pytest.approx(below, abs=0.01), (env, below)
    assert env.above == pytest.approx(above, abs=0.01), (env, above)
    assert env.top == pytest.approx(top, abs=0.01), (env, top)
    assert L[0] < L[1]


@pytest.mark.parametrize("kw", SWEEP[::7], ids=lambda kw: "-".join(str(v) for v in kw.values()))
def test_envelope_holds_with_the_trolley_at_its_limits(kw):
    c = C.fitted(C.Crane(rail_z=12.0, length=30.0, **kw))
    env = C.envelope(c)
    P = C.parts(c)
    L = _limits(c)["trolley"]
    for t in L:
        for g in ("trolley", "hook", "rope"):
            for pc in P.get(g, []):
                lo, hi = pc.bounds()
                assert lo[1] + t >= -c.span / 2 - env.below - 0.01
                assert hi[1] + t <= c.span / 2 + env.above + 0.01


# ---------------------------------------------------------------------------------------------- the clearance sweep

HALLS = []
for roof in ("pitched", "mono", "flat"):
    for cols in ("walls", "grid", "none"):
        for cap in (1.0, 5.0, 10.0, 32.0, 50.0):
            for g in (1, 2):
                HALLS.append((roof, cols, cap, g))


@pytest.mark.parametrize("roof,cols,cap,g", HALLS, ids=lambda *a: None)
def test_clearances_sweep(roof, cols, cap, g):
    ws = hall(30, 22, 11.0, roof=roof, columns=cols, lamps="highbay")
    with_crane(ws, capacity_t=cap, girders=g)
    p = placed(ws, "k1")
    if not p.made:
        assert stopping(p.problems)
        return
    sw, sc, ew, top = clearances(ws, p)
    assert sw >= R.SIDE_GAP - EPS, ("side to walls", sw)
    assert sc >= R.SIDE_GAP - EPS, ("side to columns", sc)
    assert ew >= -EPS, ("ends", ew)
    assert top >= R.TOP_GAP - EPS, ("top", top)
    # with the lamps at the drop it asks for, the lamps hang above the crane
    ws.room("r1").lamp_drop = p.lamp_drop
    ztop = crane_top(p)
    for x, y, z in W.lamp_points(ws, "r1"):
        xs = [a for a, b in p.area]
        ys = [b for a, b in p.area]
        rf = W.room_frame(ws, "r1")
        if W._point_in([tuple(q) for q in p.area], x, y):
            assert z - ztop >= R.LAMP_CLEAR - EPS, (x, y, z, ztop)


def test_rail_fit_reported():
    ws = hall()
    e = with_crane(ws)
    e["rail_z"] = 4.0
    p = placed(ws, "k1")
    assert p.rail_fit is not None and p.rail_fit > 4.0


def test_brackets_at_every_column_of_the_row():
    ws = hall(30, 18, 8.0)
    with_crane(ws)
    p = placed(ws, "k1")
    rf = W.room_frame(ws, "r1")
    us = sorted({round(rf.uv(x, y)[0], 3) for x, y, _t in rf.columns})
    M = np.asarray(p.matrix)
    x0 = M[0, 3] * rf.ux + M[1, 3] * rf.uy
    br = sorted(round(x0 + b, 3) for b in p.crane.brackets)
    assert p.crane.supports == "BRACKETS"
    assert len(br) == len(us), (br, us)
    for a, b in zip(br, us):
        assert a == pytest.approx(b, abs=0.02)
    assert p.crane.bracket_on == "columns"


def test_brackets_on_walls_every_bay():
    ws = hall(30, 18, 8.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    assert p.crane.supports == "BRACKETS" and p.crane.bracket_on == "walls"
    b = sorted(p.crane.brackets)
    assert len(b) >= 2
    assert b[0] >= -1e-6 and b[-1] <= p.crane.length + 1e-6
    gaps = np.diff(b)
    assert gaps.max() <= 8.0 and gaps.min() >= R.BRACKET_MIN - 1e-6, gaps
    # bracket_out: from the rail's centre to the wall's face
    rf = W.room_frame(ws, "r1")
    faces = (rf.vmax - rf.vmin) - 2 * rf.wall_gap
    assert p.crane.bracket_out == pytest.approx((faces - p.crane.span) / 2, abs=0.01)


def test_brackets_crane_from_data_round_trip():
    c = C.Crane(supports="BRACKETS", brackets=(0.5, 6.0, 12.0), bracket_out=0.4, bracket_on="walls", keep_free=3.0)
    d = json.loads(json.dumps(c.to_data()))
    c2 = C.Crane.from_data(d)
    assert c2.brackets == (0.5, 6.0, 12.0) and c2.bracket_out == 0.4 and c2.bracket_on == "walls"
    assert c2.keep_free == 3.0
    bad = dict(d, brackets=["x", float("nan"), 1e300, 3.0], bracket_out="far", keep_free=-1e9, bracket_on=5)
    c3 = C.Crane.from_data(bad)
    assert all(math.isfinite(b) for b in c3.brackets)
    assert math.isfinite(c3.bracket_out) and math.isfinite(c3.keep_free)
    C.parts(c3)                     # never raises


def test_keep_free_larger_than_the_runway():
    c = C.fitted(C.Crane(length=12.0, keep_free=50.0))
    L = _limits(c)["bridge"]
    assert L[0] <= L[1], L
    C.parts(c)


# ---------------------------------------------------------------------------------------- beyond the crane's ranges

@pytest.mark.parametrize("depth", [5.4, 5.6])
def test_narrow_rectangle_is_not_called_not_a_rectangle(depth):
    ws = hall(30, depth, 8.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    assert not p.made
    codes = [pr.code for pr in p.problems]
    assert "crane_shape" not in codes, \
        f"a {depth} m wide rectangle is told it is not a rectangle: {words(p.problems)}"


def test_hall_longer_than_a_runway_can_be_is_said():
    ws = hall(600, 18, 8.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    rf = W.room_frame(ws, "r1")
    want = (rf.umax - rf.umin) - 2 * rf.wall_gap - 2 * R.END_GAP
    if p.crane.length < want - 0.01:
        assert [pr for pr in p.problems if pr.code != "crane_lamps"], \
            f"runway {p.crane.length:.1f} m in a hall that wants {want:.1f} m – no sentence"
    assert max(p.crane.brackets) <= p.crane.length + 1e-6, \
        f"brackets up to {max(p.crane.brackets):.1f} m on a {p.crane.length:.1f} m runway"


def test_hall_wider_than_the_largest_span_is_said():
    ws = hall(60, 40, 12.0, columns="none")
    with_crane(ws)
    p = placed(ws, "k1")
    sw, _sc, _ew, _t = clearances(ws, p)
    if sw > R.SIDE_GAP + 0.05:
        assert [pr for pr in p.problems if pr.code != "crane_lamps"], \
            f"span held at {p.crane.span:.2f} m, {sw:.2f} m from each wall – no sentence"


@pytest.mark.parametrize("eaves", [30.0, 60.0])
def test_very_high_hall(eaves):
    ws = hall(30, 18, eaves, columns="none", roof="flat")
    with_crane(ws)
    p = placed(ws, "k1")
    assert p.made or stopping(p.problems)
    if p.made:
        sw, _sc, _ew, top = clearances(ws, p)
        assert top >= R.TOP_GAP - EPS
        assert p.crane.rail_z <= C.RAIL_Z[1] + 1e-6
