"""Task 0907a: rail gear in numbers (``core/rail_gear.py``), its shapes on trucks and vans, and the whole way onto the track and off (``core/road_rail.py``).

    ~/venv/bin/python -m pytest -q tests/test_rail_gear.py
"""
from __future__ import annotations

import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import rail_drive as D  # noqa: E402
from fresing_render.core import rail_gear as G  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import road_rail as R  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import truck_frame, van_frame  # noqa: E402

T = G.Tyre
FIXED = ("RAIL GEAR", "HINGE P", "RAM P", "GEAR CARRIER", "BEAM BOLT")


def truck(way="tyres"):
    return G.Gear(G.size("truck_front", 1.6, 1), G.size("truck_rear", -6.4, -1), (T(0, .5063, 1.04, .315, steered=True), T(-4.5, .5063, 1.0825, .315, .7375)), way, droop=.03, name="The truck")


def own():
    return G.fit((T(0, .40, .90, .24, steered=True), T(-3.6, .40, .90, .24)), nose=.9, tail=-4.7, clear=.30, name="My machine")


def spec(kind):
    if kind == "van":
        return V.change(V.new("van"), at_front=["rail_front"], at_rear=["rail_rear"])
    sp = V.new("truck", design="truck_site")
    return V.change(sp, axles={"truck": "4x2", "truck6": "6x4"}[kind], cab="day", body="line_platform", front=["rail_front"], rear=["lamps", "underrun", "rail_rear"])


# --------------------------------------------------------------------------------------------- the numbers
@pytest.mark.parametrize("g", [truck(), truck("own"), truck("press"), own(), G.digger(), G.digger(True)], ids=["truck", "own drive", "pressed", "own vehicle", "excavator", "on tracks"])
def test_down_it_stands_on_the_rails(g):
    assert g.why_not() == ""
    s, (a, b) = g.on_track(), g.down()
    low = [s.height(*g.front.low(a)), s.height(*g.rear.low(b))]
    assert max(map(abs, low)) < 1e-6                                                # both rail axles touch the rail
    for i, t in enumerate(g.tyres):
        h = s.height(t.x, 0.0)
        assert abs(h) < 1e-6 if i in g.driving else h >= g.free + g.droop - 1e-6     # a tyre drives, or hangs free, its springs let out
    up = g.stand(*g.up)
    assert up.on == ("tyres", "tyres") and abs(up.z) < 1e-9 and abs(up.pitch) < 1e-9
    assert min(up.height(*g.front.low(g.front.up)), up.height(*g.rear.low(g.rear.up))) > .12          # raised, it clears the road


def test_lowering_never_jumps():
    g = truck()
    for front in (True, False):
        a = np.linspace(g.up[1 - front], g.down()[1 - front], 400)
        z = [g.stand(q, g.up[1]) if front else g.stand(g.down()[0], q) for q in a]
        assert np.abs(np.diff([s.z for s in z])).max() < .004 and np.abs(np.diff([s.pitch for s in z])).max() < .001


def test_the_rams_reach_and_push():
    for g in (truck(), own(), G.digger()):
        for e, a in zip((g.front, g.rear), g.down()):
            L = np.array([e.ram(q)[0] for q in np.linspace(e.up, a, 60)])
            assert (np.diff(L) > 0).all() and L[-1] < 2 * L[0] - .055                # it only gets longer, and never leaves its barrel


def test_words_when_it_cannot():
    wide = G.Gear(G.size("truck_front", 1.6, 1), G.size("truck_rear", -6.4, -1), (T(0, .5, 1.1, .3, steered=True), T(-4.5, .5, 1.1, .3)), name="The truck")
    assert "do not reach the rails" in wide.why_not()
    with pytest.raises(ValueError, match="two axles"):
        G.fit((T(0, .5, 1, .3),), 1, -1, .3)
    with pytest.raises(ValueError, match="no rail gear"):
        G.from_data({"front": 1})
    assert G.from_data({**truck().to_data(), "newer": 1}) == truck()


# --------------------------------------------------------------------------------------------- the shapes on the vehicles
@pytest.mark.parametrize("kind", ["truck", "truck6", "van"])
def test_the_gear_swings_past_everything_of_its_vehicle(kind):
    from mathutils.bvhtree import BVHTree
    from fresing_render.blender import road_rail as RR
    sp = spec(kind)
    assert V.problems(sp) == []
    g = RR.of_spec(sp)
    assert g is not None and g.why_not() == ""
    m = (van_frame if kind == "van" else truck_frame).make(sp, "near")
    rest = [p for p in m.parts if not p.node.startswith("rail_") and not p.name.startswith(FIXED)]
    V0, n = np.concatenate([p.V for p in rest]), np.cumsum([0] + [len(p.V) for p in rest])
    tree = BVHTree.FromPolygons(V0.tolist(), np.concatenate([np.asarray(p.T) + k for p, k in zip(rest, n)]).tolist())
    face = np.repeat([p.name for p in rest], [len(p.T) for p in rest])
    for tag, e, low in (("rail_f", g.front, g.down()[0]), ("rail_r", g.rear, g.down()[1])):
        mine = [p for p in m.parts if p.node in (tag, tag + "_axle")]
        assert mine and np.allclose(m.doors[tag].pivot, (e.hinge[0], 0, e.hinge[1]), atol=1e-4)
        P, k = np.concatenate([p.V for p in mine]), np.cumsum([0] + [len(p.V) for p in mine])
        F = np.concatenate([np.asarray(p.T) + q for p, q in zip(mine, k)]).tolist()
        for a in np.linspace(e.up, low, 14):
            M = RR._turned((np.zeros(1), np.zeros(1)), np.array([-e.way * (a - e.up)]))[0][:3, :3]
            h = np.array([e.hinge[0], 0, e.hinge[1]])
            got = BVHTree.FromPolygons(((P - h) @ M.T + h).tolist(), F).overlap(tree)
            assert not got, (tag, round(math.degrees(a)), sorted({face[j] for _i, j in got}))


def test_one_axle_at_a_time_can_be_chosen():
    from fresing_render.blender import road_rail as RR
    sp = V.new("van")
    for f, i in (("at_front", "rail_front"), ("at_rear", "rail_rear")):
        assert V.problems(V.change(sp, **{f: [i]})) == [] and RR.of_spec(V.change(sp, **{f: [i]})) is None


def test_a_tail_lift_and_rail_gear_exclude_each_other():
    sp = spec("truck")
    sp = V.change(sp, body="box", rear=["lamps", "rail_rear"])
    why = ""
    try:
        t = V.change(sp, rear=["lamps", "tail_lift", "rail_rear"])
        assert not {"tail_lift", "rail_rear"} <= set(t["rear"])
    except ValueError as e:
        why = str(e)
        assert "rail gear" in why or "tail lift" in why.lower(), why


# --------------------------------------------------------------------------------------------- onto the track and off
@pytest.fixture(scope="module")
def trip():
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (300, 0), (600, 120))),)))
    h = math.radians(65)
    mv = R.Move(truck(), N.Place("t1", 64.0, 1), start=(48., -24., h), goals=(D.Goal("t1", 120, wait=2), D.Goal("t1", 64.0 - 8.6)), leave=(72., 24., h), nose=2.0, tail=-6.6)
    return mv, R.work(w, mv, floors=R.crossing(w, "t1", 60, wide=14, long=90, heading=h, panel=9))


def test_the_trip_in_its_order(trip):
    mv, d = trip
    assert [q[0] for q in d.parts] == ["road_on", "lock_on", "front_down", "settle", "look", "rear_down", "lights_on", "ride", "lights_off", "rear_up", "look_off", "front_up", "lock_off", "road_off"]
    assert all(abs(a[2] - b[1]) < 1e-6 for a, b in zip(d.parts, d.parts[1:])) and [w for _t, w in d.lamps][0] == "road"
    assert R.from_text(R.to_text(mv)) == mv


def test_nothing_jumps_and_the_wheels_roll_as_it_goes(trip):
    mv, d = trip
    dt = .04
    t = np.arange(0, d.seconds, dt)
    p, g = d.at(t), mv.gear
    v = np.linalg.norm(np.diff(p.place[:, :3, 3], axis=0), axis=1) / dt
    assert v.max() < 25 / 3.6 + .1 and np.abs(np.diff(v)).max() / dt < 6.0
    assert np.abs(np.diff(p.steer)).max() < .06
    a, b = d.part("ride")
    on = (t > a) & (t < b)
    x = p.place[on, 0, 3]
    for roll, r in ((p.rail_f, g.front.r), (p.rail_r, g.rear.r), (p.rolls["2L"], g.tyres[1].r)):
        assert np.abs(np.diff(roll[on]) * r - np.diff(x)).max() < .002                # the same way and as fast as it goes
    assert np.ptp(p.rolls["1L"][on]) < 1e-6 and np.abs(p.steer[on]).max() < 1e-9      # the lifted front wheels stand still, straight
    up = t < d.part("front_down")[0]
    assert np.ptp(p.rail_f[up]) < 1e-9 and np.ptp(p.rail_r[up]) < 1e-9                # and so do the rail wheels in the air
    assert np.allclose(p.front[-1], g.front.up) and np.allclose(p.rear[-1], g.rear.up)


def test_on_the_track_its_wheels_stand_on_the_rails(trip):
    mv, d = trip
    a, b = d.part("ride")
    p = d.at(np.linspace(a + 1, b - 1, 30))
    for e, q in ((mv.gear.front, p.front), (mv.gear.rear, p.rear)):
        w = np.array([M @ (*np.insert(e.low(k), 1, 0.0), 1.0) for M, k in zip(p.place, q)])
        assert np.abs(w[:, 1]).max() < .002 and np.abs(w[:, 2]).max() < .002


def test_back_to_where_it_got_on(trip):
    mv, d = trip
    assert R.back_at(mv).m == pytest.approx(64.0 - 8.6)
    a, b = d.part("ride")
    assert np.abs(d.at([a]).place[0, :3, 3] - d.at([b]).place[0, :3, 3]).max() < .01


@pytest.mark.parametrize("kind", ["truck", "van"])
def test_what_differs_on_real_ones_is_a_choice(kind):
    """The arms' colour and the rail wheels, and on the platform its width, railing and lockers: each changes that and nothing about how it moves."""
    from fresing_render.core.vehicles import kit, modular as M, rail_parts as RP, truck_frame as TF, van_frame as VF
    F, facts = (TF, dict(bumper_z=.78, frame_z=1.02, drive="tyres")) if kind == "truck" else (VF, dict(bumper_z=.5))
    for i in ("rail_front", "rail_rear"):
        m, got = F.module("thing", i), {}
        for colour in RP.COLOURS:
            for web in ("holes", "solid"):
                with kit.at_level("near"):
                    q = m.make(M.Values(m, {**facts, "colour": colour, "web": web}, "near"))
                assert kit.triangles(q.parts) <= F.BUDGET["thing"][1]
                assert {p.mat for p in q.parts if p.name == "RAIL GEAR ARM"} == {RP.COLOURS[colour]}
                assert any(p.name == "RAIL WHEEL HOLE" for p in q.parts) == (web == "holes")
                got[colour, web] = {k: d.pivot for k, d in q.doors.items()}
        assert len({str(g) for g in got.values()}) == 1


def test_the_platform_has_its_choices_too():
    from fresing_render.core.vehicles import kit, modular as M, truck_frame as TF
    m = TF.module("body", "line_platform")
    for wide, y in (("narrow", .65), ("normal", .80), ("wide", 1.0)):
        for under in ("lockers", "open"):
            with kit.at_level("near"):
                q = m.make(M.Values(m, dict(length=5.4, bed=5.4, frame_z=1.02, wide=wide, under=under, rail="grey", pose="road"), "near"))
            floor = np.concatenate([p.V for p in q.parts if p.name == "PLATFORM FLOOR"])
            assert np.abs(floor[:, 1]).max() == pytest.approx(y, abs=.002)
            assert any(p.name == "LOCKER" for p in q.parts) == (under == "lockers")
            assert {p.mat for p in q.parts if p.name == "PLATFORM RAIL"} == {"galv"}
            assert kit.triangles(q.parts) <= TF.BUDGET["body"][1]
