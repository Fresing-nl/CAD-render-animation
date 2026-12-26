"""Task 0623a: cranes on a runway in a workshop room – ``core/workshop_runway.py`` and ``core/workshop_crane.envelope``
(pure Python, no Blender). The rules are DESIGN §4 of ``tasks/0623_prep/DESIGN.md``; the clearance sweep holds every
made crane's moving shapes (``parts``) to the columns, the walls, the roof's underside and the lamps."""

from __future__ import annotations

import json
import math
import random
import time

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_runway as R


def _hall(w=30.0, d=18.0, eaves=8.0, roof="pitched", cols="walls", lamps="highbay", across=None, pitch=8.0):
    ws = W.rectangle(w, d, eaves=eaves, roof=roof, pitch=pitch)
    r = ws.rooms[0]
    r.columns, r.lamps, r.column_across = cols, lamps, across
    return ws


def _with(ws, room="r1", **choices):
    ws.cranes.append(R.new_entry(ws, room, **choices))
    return R.plan(ws)


def _codes(probs) -> set:
    return {p.code for p in probs}


# --------------------------------------------------------------------------------------------- the envelope (sizes)

def _measured(c: C.Crane):
    """Below, above and top of the bridge + trolley as drawn (the crane's frame, the rail head at z = rail_z)."""
    ps = C.parts(c)
    s = C.sizes(c)
    lo = np.full(3, 1e9)
    hi = np.full(3, -1e9)
    for g in ("bridge", "trolley"):
        for p in ps[g]:
            a, b = p.bounds()
            lo, hi = np.minimum(lo, a), np.maximum(hi, b)
    y_rail = c.span / 2.0
    return -y_rail - lo[1], hi[1] - y_rail, hi[2] - c.rail_z, s


SWEEP = [C.Crane(span=sp, length=30.0, rail_z=8.0, capacity_t=q, girders=g, control=ctl, runway=False)
         for sp in (5.0, 8.0, 12.0, 15.0, 20.0, 28.0, 35.0) for q in (1, 2, 3.2, 5, 8, 10, 16, 20, 32, 50)
         for g in (1, 2) for ctl in ("PENDANT", "RADIO")]          # 0617's 280 (its two supports: the controls here)


def test_the_envelope_holds_to_the_shapes():
    """``envelope(c)`` (worked out from the sizes) against the shapes' own bounds, over 0617's 280-crane sweep and 60
    cranes more with random walkways and spans: within 1 cm (it was exact to 1e-14 m when written)."""
    rng = random.Random(623)
    worst = 0.0
    more = [C.Crane(span=rng.uniform(5, 35), length=30.0, rail_z=8.0, capacity_t=rng.choice(
        (1, 2, 3.2, 5, 8, 10, 16, 20, 32, 40, 50)), girders=rng.choice((1, 2)), runway=False,
        walkway=rng.choice(("AUTO", "YES", "NO")), control=rng.choice(("PENDANT", "RADIO"))) for _ in range(60)]
    assert len(SWEEP) == 280
    for c in SWEEP + more:
        c = C.fitted(c)
        e = C.envelope(c)
        below, above, top, _s = _measured(c)
        worst = max(worst, abs(below - e.below), abs(above - e.above), abs(top - e.top))
        assert e.side == max(e.below, e.above)
    assert worst < 0.01, worst


# ------------------------------------------------------------------------------------------------ where it goes

def test_a_crane_follows_its_room():
    p = _with(_hall())[0]
    assert p.made and p.carried == "columns" and p.id == "k1"
    c = p.crane
    assert 16.0 < c.span < 17.0 and abs(c.length - 29.6) < 1e-3
    assert c.supports == "BRACKETS" and c.brackets and c.bracket_on == "columns"
    assert p.lamp_drop is not None and p.rail_fit == pytest.approx(c.rail_z)
    rf = W.room_frame(_hall(), "r1")
    # the span leaves SIDE_GAP between the bridge's ends and the columns' inner flanges
    face = rf.section[0] / 2.0
    rows = sorted({round(rf.uv(x, y)[1], 3) for x, y, _ in rf.columns})
    e = C.envelope(c)
    gap = (rows[-1] - rows[0] - 2 * face - c.span) / 2.0 - e.side
    assert gap == pytest.approx(R.SIDE_GAP, abs=2e-3)
    # the eaves 2 m higher: the rail goes up 2 m
    ws = _hall(eaves=10.0)
    q = _with(ws)[0]
    assert q.crane.rail_z - c.rail_z == pytest.approx(2.0, abs=0.05)
    # the hall 6 m longer: the runway too
    assert _with(_hall(w=36.0))[0].crane.length - c.length == pytest.approx(6.0, abs=1e-3)


def test_without_columns_on_brackets_on_the_walls():
    p = _with(_hall(cols="none"))[0]
    assert p.made and p.carried == "walls" and p.crane.bracket_on == "walls"
    assert len(p.crane.brackets) >= 2
    us = np.diff(sorted(p.crane.brackets))
    assert (us >= R.BRACKET_MIN - 1e-6).all()


def test_a_grid_runs_in_its_bay():
    ws = _hall(d=27.0, cols="grid", across=9.0, eaves=10.0)
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=10))
    ws.cranes[0]["bay"] = 2
    p = R.plan(ws)[0]
    assert p.made
    rf = W.room_frame(ws, "r1")
    vs = sorted({round(rf.uv(*xy)[1], 2) for xy in (p.rails[0][0], p.rails[1][0])})
    assert 9.0 < vs[0] < vs[1] < 18.0
    ws.cranes[0]["bay"] = 7                                # no such bay: the first, said
    p = R.plan(ws)[0]
    assert p.made and "crane_bay" in _codes(p.problems)


def test_the_rail_height_the_user_types():
    ws = _hall()
    ws.openings.clear()                                    # (doors: tests/test_crane_doors_0834.py)
    fit = _with(ws)[0].rail_fit
    ws.cranes[0]["rail_z"] = fit - 1.0
    p = R.plan(ws)[0]
    assert p.crane.rail_z == pytest.approx(fit - 1.0) and not p.problems[1:] and p.made
    ws.cranes[0]["rail_z"] = fit + 0.5                     # reaches the roof: made, and said
    p = R.plan(ws)[0]
    assert p.made and "crane_high" in _codes(p.problems)
    ws.cranes[0]["rail_z"] = 0.5                           # too low for it: fitted raises it, said (R9)
    p = R.plan(ws)[0]
    assert p.made and "crane_raised" in _codes(p.problems) and p.crane.rail_z > 0.5
    assert any("raised" in x.sentence() for x in W.check(ws))


def test_two_cranes_keep_out_of_each_others_way():
    ws = _hall(w=40.0)
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=10))
    ws.cranes[0]["cranes"].append({"capacity_t": 5, "girders": 1, "name": "Crane B"})
    a, b = R.plan(ws)
    assert (a.id, b.id) == ("k1", "k1.2") and a.made and b.made
    assert a.crane.runway and not b.crane.runway
    sa, sb = C.sizes(a.crane), C.sizes(b.crane)
    assert a.crane.keep_free == pytest.approx(2 * sb.park) and b.crane.keep_free == pytest.approx(2 * sa.park)
    a_far = sa.park + sa.limits["bridge"][1] + sa.ec_len / 2       # A at its far limit …
    b_far = sb.park + sb.limits["bridge"][1] + sb.ec_len / 2       # (B's from the far end)
    assert a_far <= a.crane.length - (sb.park + sb.ec_len / 2) + 1e-3   # … never passes where B is parked
    assert b_far <= b.crane.length - (sa.park + sa.ec_len / 2) + 1e-3
    assert np.allclose(np.array(b.matrix)[:2, :2], -np.array(a.matrix)[:2, :2])   # turned half a turn
    ws.cranes[0]["cranes"].append({"capacity_t": 3})               # a third: left out, said
    ps = R.plan(ws)
    assert len(ps) == 2 and "crane_many" in _codes(ps[0].problems)


def test_the_lamps_hang_above_the_crane():
    ws = _hall()
    p = _with(ws)[0]
    assert "crane_lamps" in _codes(p.problems)           # the size table's lamps hang lower
    ws.rooms[0].lamp_drop = p.lamp_drop
    p2 = R.plan(ws)[0]
    assert "crane_lamps" not in _codes(p2.problems)
    top = p2.crane.rail_z + C.envelope(p2.crane).top
    for x, y, z in W.lamp_points(ws, "r1"):
        assert z - top >= R.LAMP_CLEAR - 0.02


# ------------------------------------------------------------------------------------------------- in words

def test_where_a_crane_cannot_stand_there_is_no_model_and_a_sentence():
    # too narrow: a grid's bay of 4 m
    p = _with(_hall(cols="grid", across=4.0))[0]
    assert not p.made and "crane_fit" in _codes(p.problems)
    assert "does not fit between" in p.problems[-1].sentence() or any(
        "does not fit between" in x.sentence() for x in p.problems)
    # too short
    ws = _hall(w=20.0, d=5.0, cols="none")
    ws.rooms[0].ridge = "short"                           # the runway along the 5 m side
    p = _with(ws, capacity_t=50)[0]
    assert not p.made and "crane_short" in _codes(p.problems)
    # too low
    p = _with(_hall(eaves=3.2, cols="none"), capacity_t=50)[0]
    assert not p.made and "crane_low" in _codes(p.problems)
    # no roof
    p = _with(_hall(roof="open", cols="none"))[0]
    assert not p.made and "crane_roof" in _codes(p.problems)
    # its room is gone
    ws = _hall()
    ws.cranes.append(R.new_entry(ws, "nowhere"))
    p = R.plan(ws)[0]
    assert not p.made and "crane_room" in _codes(p.problems)


def test_a_room_that_is_not_a_rectangle_or_has_a_room_inside():
    ws = W.example()
    ws.nodes["E"] = (28.0, 22.0)                          # the hall's corner pulled: no rectangle where it sweeps
    p = _with(ws, "hall")[0]
    assert not p.made and "crane_shape" in _codes(p.problems)
    ws = _hall(w=30, d=18)                                # a room drawn inside the hall where the bridge goes
    ws.nodes.update({"P": (10.0, 6.0), "Q": (14.0, 6.0), "S": (14.0, 10.0), "T": (10.0, 10.0)})
    for a, b in ("PQ", "QS", "ST", "TP"):
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, 0.15))
    ws.sync_rooms()
    p = _with(ws, "r1")[0]
    assert not p.made and "crane_inside" in _codes(p.problems)


def test_a_free_column_in_the_way_is_said():
    ws = _hall(cols="none")
    ws.columns.append(W.Column("c9", 15.0, 9.0))
    p = _with(ws)[0]
    assert "crane_column" in _codes(p.problems)


def test_problems_use_the_users_units_and_never_a_traceback():
    ws = _hall(cols="grid", across=4.0)
    _with(ws)
    said = [p.sentence(lambda v, k: f"{v * 1000:.0f} mm") for p in W.check(ws)]
    assert any("mm" in s and "does not fit" in s for s in said), said
    for bad in ({"id": 5}, {"id": "k1", "room": "r1", "cranes": "ten"}, {"id": "k1", "room": "r1",
                 "cranes": [{"capacity_t": "lots", "girders": None}]}, {"id": "k1", "room": "r1", "on": "air"},
                {"id": "k1", "room": "r1", "rail_z": "high"}, {"id": "k1", "room": "r1", "bay": -3.5}, "a text",
                {"id": "k1", "room": "r1", "cranes": [{"capacity_t": float("nan")}]},
                {"id": "k1", "room": "r1", "cranes": [{"capacity_t": 1e300}]}, [1, 2]):
        ws2 = _hall()
        ws2.cranes = [bad]
        out = W.check(ws2)
        assert all(isinstance(p.sentence(), str) and "Traceback" not in p.sentence() for p in out)
        assert out, bad
    # a choice 0617 brings in range: made, and said in its words (R9)
    ws4 = _hall()
    p = _with(ws4, capacity_t=100)[0]
    assert p.made and p.crane.capacity_t == 50 and any(
        x.code == "crane_choice" and "capacity" in x.sentence() for x in p.problems)
    # a newer app's entry: keys this version does not know stay as they are, the crane still stands
    ws3 = _hall()
    e = R.new_entry(ws3, "r1")
    e["hall_cam"] = {"x": 1}
    e["cranes"][0]["anti_sway"] = True
    ws3.cranes.append(e)
    back = W.from_data(json.loads(json.dumps(W.to_data(ws3))))
    assert back.cranes[0]["hall_cam"] == {"x": 1} and back.cranes[0]["cranes"][0]["anti_sway"] is True
    assert R.plan(back)[0].made


def test_two_entries_with_one_id():
    ws = _hall()
    ws.cranes = [R.new_entry(ws, "r1"), R.new_entry(ws, "r1")]
    ps = R.plan(ws)
    assert ps[0].made and not ps[-1].made and "crane_broken" in _codes(ps[-1].problems)


# --------------------------------------------------------------------------------------- the clearance sweep

def _world(pieces, M, dx=0.0, dy=0.0):
    out = []
    for p in pieces:
        v = np.concatenate([m.v for m in p._m])
        if p.at is not None:
            v = v @ p.at[:3, :3].T + p.at[:3, 3]
        v = v + (dx, dy, 0.0)
        out.append(v @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(out)


def _clearance(ws, p):
    rf = W.room_frame(ws, p.room)
    c = p.crane
    s = C.sizes(c)
    M = np.array(p.matrix, dtype=float)
    ps = C.parts(c)
    col_h, col_b = rf.section[0], rf.section[1]
    worst = {"side": 9.0, "top": 9.0, "lamp": 9.0}
    lamps = W.lamp_points(ws, rf.id)
    b_lo, b_hi = s.limits["bridge"]
    for t in s.limits["trolley"]:                         # the bridge's whole travel: its box swept along u
        pts = np.concatenate([_world(ps["bridge"], M, b_lo), _world(ps["trolley"] + ps["hook"], M, b_lo, t)])
        u = pts[:, 0] * rf.ux + pts[:, 1] * rf.uy
        v = pts[:, 0] * rf.vx + pts[:, 1] * rf.vy
        swept = (b_hi - b_lo) * (M[0, 0] * rf.ux + M[1, 0] * rf.uy)      # how far along u the bridge travels
        lo_u, hi_u = min(u.min(), u.min() + swept), max(u.max(), u.max() + swept)
        lo_v, hi_v, hi_z = v.min(), v.max(), pts[:, 2].max()
        worst["side"] = min(worst["side"], lo_v - (rf.vmin + rf.wall_gap), rf.vmax - rf.wall_gap - hi_v)
        assert lo_u >= rf.umin + rf.wall_gap - 1e-6 and hi_u <= rf.umax - rf.wall_gap + 1e-6
        for x, y, top in rf.columns:
            cu, cv = rf.uv(x, y)
            if cu - col_b / 2 < hi_u and cu + col_b / 2 > lo_u and pts[:, 2].min() < top:
                worst["side"] = min(worst["side"], max(lo_v - (cv + col_h / 2), (cv - col_h / 2) - hi_v))
        under = min(rf.under(lo_v), rf.under(hi_v), rf.under(min(max(rf.vm, lo_v), hi_v)))
        worst["top"] = min(worst["top"], under - hi_z)
        for x, y, z in lamps:
            lu, lv = rf.uv(x, y)
            if lo_u - 0.2 < lu < hi_u + 0.2 and lo_v - 0.2 < lv < hi_v + 0.2:
                worst["lamp"] = min(worst["lamp"], z - hi_z)
    return worst


CASES = [(roof, cols, cap, g) for roof in ("pitched", "mono", "flat") for cols in ("walls", "grid", "none")
         for cap in (1, 5, 10, 32, 50) for g in (1, 2)]


@pytest.mark.parametrize("roof", ("pitched", "mono", "flat"))
def test_clear_of_columns_walls_roof_and_lamps(roof):
    eaves = {1: 5.0, 5: 6.0, 10: 8.0, 32: 10.0, 50: 12.0}
    made = 0
    for _roof, cols, cap, g in [x for x in CASES if x[0] == roof]:
        ws = _hall(d=24.0 if cols == "grid" else 18.0, eaves=eaves[cap], roof=roof, cols=cols,
                   across=12.0 if cols == "grid" else None)
        p = _with(ws, capacity_t=cap, girders=g)[0]
        if not p.made:
            assert p.problems and any(x.stops for x in p.problems), (cols, cap, g)
            continue
        made += 1
        ws.rooms[0].lamp_drop = p.lamp_drop                       # as ``add`` sets it (Q1)
        p = R.plan(ws)[0]
        worst = _clearance(ws, p)
        assert worst["side"] >= R.SIDE_GAP - 0.01, (cols, cap, g, worst)
        assert worst["top"] >= R.TOP_GAP - 0.01, (cols, cap, g, worst)
        assert worst["lamp"] >= 0.0, (cols, cap, g, worst)
    assert made >= 24


def test_the_runway_with_brackets_keeps_0617s_budget():
    for cols in ("walls", "none"):
        p = _with(_hall(cols=cols, w=60.0, eaves=10.0), capacity_t=20)[0]
        tris = sum(x.triangles for x in C.parts(p.crane)["runway"])
        assert tris / p.crane.length <= 400, (cols, tris / p.crane.length)


def test_plan_and_check_are_quick():
    ws = _hall(w=60.0, d=30.0, eaves=12.0, pitch=6.0)
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=20))
    ws.cranes[0]["cranes"].append({"capacity_t": 10})
    R.plan(ws)
    t0 = time.perf_counter()
    for _ in range(10):
        R.plan(ws)
        W.check(ws)
    assert (time.perf_counter() - t0) / 10 < 0.05
