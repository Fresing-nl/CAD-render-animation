"""The frame, axles, wheels and what hangs on them (task 0883e): every axle set at every level, what touches what, what the rig gets, tanks by litres."""
import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import build, joints, vehicle_rig, vehicles as B
from fresing_render.core import vehicle_rig as VR, vehicles as V
from fresing_render.core.vehicles import modular, truck_frame as F, truck_rig
from fresing_render.core.vehicles.chassis import _steel as S, axle, behind_cab, on_frame, rails

SETS = [m.id for m in F.modules("axles")]
MINE = ("rails", "axle", "wheel")


def truck(**k):
    k = {"axles": "4x2", "body": "flat", **k}
    return V.new("truck", design="truck_town", **k)


def shapes(sp, level="close", kinds=MINE):
    """[(piece, model on the truck)]"""
    lay = V.design_of(sp).frame.layout(sp)
    return [(p, modular.placed(modular.model_of(p, level, True, F.BUDGET), p)) for p in lay.pieces() if p.kind in kinds]


def cloud(models, *names, node=None):
    P = [q.V for m in models for q in m.parts if any(q.name.startswith(n) for n in names) and (node is None or q.node == node)]
    return np.concatenate(P) if P else np.zeros((0, 3))


@pytest.mark.parametrize("axles", SETS)
def test_every_axle_set_stands_as_it_should(axles):
    try:
        sp = truck(axles=axles)
    except ValueError:                                                  # a small cab carries no four axles
        sp = V.new("truck", design="truck_site", axles=axles, body="flat")
    lay = V.design_of(sp).frame.layout(sp)
    got = shapes(sp)
    ax = [m for p, m in got if p.kind == "axle"]
    assert len(ax) == len(lay.xs)
    for k, ((x, steered, driven, _twin, lifts), m) in enumerate(zip(lay.xs, ax)):
        names, nodes = {q.name for q in m.parts}, {q.node for q in m.parts}
        n = f"axle{k + 1}."
        assert n + "beam" in nodes and (n + "knuckle.L" in nodes) == steered == (n + "track_rod" in nodes)
        assert ("AXLE HOUSING" in names) == driven and "BRAKE CYLINDER" in names and "BRAKE CALIPER" in names
        assert n + "damper_high.L" in nodes or "BOGIE PIN" in names or sp["springs"] == "steel"
        P = np.concatenate([q.V for q in m.parts])
        assert P[:, 2].min() > .14 and abs(P[:, 1]).max() < 1.28, axles                              # clear of the road, inside the truck
        for w in (q for p, q in got if p.kind == "wheel" and abs(p.at[0] - x) < .01):                 # the tyre runs free of guard and springs
            T = cloud([w], "TYRE", "TREAD")
            r = np.hypot(T[:, 0] - x, T[:, 2] - lay.wheel_z(k)).max()
            G = cloud([m], "MUDGUARD", "MUD FLAP")
            G = G[(G[:, 1] > T[:, 1].min()) & (G[:, 1] < T[:, 1].max())] if len(G) else G
            if len(G):
                assert np.hypot(G[:, 0] - x, G[:, 2] - lay.wheel_z(k)).min() > r + .005
    R = cloud([next(m for p, m in got if p.kind == "rails")], "CHASSIS RAIL")
    assert R[:, 2].max() == pytest.approx(lay.frame_z, abs=.002) and R[:, 0].min() == pytest.approx(lay.end, abs=.02)


@pytest.mark.parametrize("wheelbase", (3.8, 5.0, 6.4))
def test_the_frame_follows_its_length(wheelbase):
    sp = truck(axles="4x2", wheelbase=wheelbase)
    lay = V.design_of(sp).frame.layout(sp)
    m = next(m for p, m in shapes(sp) if p.kind == "rails")
    v = next(p.v for p in lay.pieces() if p.kind == "rails")
    X = [x for x, _sort in rails.members(v)]                                                          # (before the first one the engine holds the frame together)
    assert max(-np.diff([*X, lay.end])) < 1.25 and {q.name for q in m.parts} >= {"CROSS MEMBER", "CROSS TUBE", "END MEMBER"}
    assert sum(len(q.T) for q in m.parts if q.name == "CHASSIS RAIL") > 5000                          # real holes in the webs


def test_a_lifted_axle_hangs_above_the_road():
    down, up = (truck(axles="6x2_pusher", lift_axle=q) for q in ("down", "up"))
    low = []
    for sp in (down, up):
        i = next(k for k, a in enumerate(V.design_of(sp).frame.layout(sp).xs) if a[4])
        ws = [m for p, m in shapes(sp, "near") if p.kind == "wheel"]
        low.append(cloud(ws[2 * i:2 * i + 2], "TYRE")[:, 2].min())
    assert abs(low[0]) < .01 and .06 < low[1] < .12
    assert "lift_axle" not in {f.id for f in V.fields(truck(axles="6x4"))}


def test_wheels_differ_by_their_choices():
    def names(**k):
        return {q.name for p, m in shapes(truck(**k)) if p.kind == "wheel" for q in m.parts}
    assert "NUT POINTER" in names(hubs="pointers") and "HUB CAP" in names(hubs="caps") and "WHEEL COVER" in names(rim="cover")
    looks = {}
    for tread in ("road", "winter", "site"):
        m = next(m for p, m in shapes(truck(tread=tread)) if p.kind == "wheel")
        looks[tread] = sum(len(q.T) for q in m.parts if q.name in ("TYRE", "TREAD"))
    assert len(set(looks.values())) == 3
    F_ = V.design("truck_town").frame.fields(truck())
    assert len(next(f for f in F_ if f.id == "rim").ids()) == 6


def test_a_tank_is_as_long_as_its_litres():
    v = lambda style, n: modular.values(F.module("thing", "tank"), {"style": style, "litres": n}, {}).at("close", False)              # noqa: E731
    for style in ("alu", "drum", "box", "plastic"):
        for n in (200, 600, 1000):
            m = on_frame.tank(v(style, n))
            P = cloud([m], "FUEL TANK")
            y, z = P[:, 1] - P[:, 1].mean(), P[:, 2]
            L = np.ptp(P[:, 0])
            hull = next(q for q in m.parts if q.name == "FUEL TANK")
            ring = hull.V[np.abs(hull.V[:, 0] - hull.V[:, 0].max()) < .03]
            a = np.arctan2(ring[:, 2] - z.mean(), ring[:, 1] - P[:, 1].mean())
            o = ring[np.argsort(a)][:, 1:]
            area = abs(np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1])) / 2
            assert area * L * 1000 == pytest.approx(n, rel=.10), (style, n)
            assert len(y)


def test_nothing_floats():
    """Every thing at the frame's side reaches the rail it hangs on (its outside is 0.425 m from the middle)."""
    for i in ("tank", "battery", "traction", "adblue", "toolbox", "silencer", "spare", "air_tanks", "gas", "chocks"):
        m = F.module("thing", i)
        own = {f.id: f.hi if i != "tank" else modular.first(f) for f in m.fields if f.sort == "number"}
        fact = {"tyre_r": .5, "tyre_w": .315, "rim_r": .2858, "length": own.get("length", 1.0)}
        got = m.make(modular.values(m, own, fact).at("close", False))
        P = np.concatenate([q.V for q in got.parts])
        at_rail = P[(np.abs(P[:, 1] - .427) < .02) & (P[:, 2] > -.27)]
        assert len(at_rail) and P[:, 1].max() < 1.27 and P[:, 2].max() < .13, i
        inside = P[(P[:, 1] < .42) & (P[:, 2] > -.275)]
        assert not len(inside), i                                                                     # nothing goes through the rail


def test_the_levels_keep_the_pieces():
    """Normal has the large pieces Close-up has, each in the same place."""
    sp = truck(axles="6x4")
    c, n = ({p.at[0]: m for p, m in shapes(sp, lv, ("axle",))} for lv in ("close", "near"))
    for x in c:
        for name in ("AIR SPRING FOOT", "MUDGUARD", "SPRING BEAM", "AXLE HOUSING", "BRAKE CYLINDER", "BRAKE CALIPER", "PROPSHAFT", "STABILISER"):
            P, Q = cloud([c[x]], name), cloud([n[x]], name)
            if len(P):
                assert len(Q) and np.abs(np.r_[P.min(0) - Q.min(0), P.max(0) - Q.max(0)]).max() < .06, name


def test_what_the_rig_needs():
    sp = truck(axles="6x2_steered")
    nodes = {q.node for _p, m in shapes(sp) for q in m.parts}
    got = truck_rig.suspension(sp, {n: n for n in nodes})
    assert len(got) == 3 and got[2]["beam"]["track_rod"] == ["axle3.track_rod"] and got[2]["R"]["knuckle"] == ["axle3.knuckle.R"]
    assert got[0]["L"]["points"]["kingpin"][1] == -got[0]["R"]["points"]["kingpin"][1] > .7
    assert truck_rig.suspension(V.new("van"), {}) == []
    assert S.plain() is True and axle.MODULE.id == "axle" and behind_cab.MODULES


# --------------------------------------------------------------------------------------------- in the scene
@pytest.fixture(scope="module")
def shelf(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


def test_axles_tilt_steer_and_spring_on_the_rig(shelf):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    v = B.add(scene, truck(axles="6x2_steered"), (0, 0, 0), 0.0, parts=True)
    text = B.rig(v)
    assert VR.problems(text) == [] and not [n for n in VR.check(text) if n.bad]
    assert [a["suspension"] for a in text["axles"]] == ["RIGID"] * 3
    rig = vehicle_rig.set_up(scene, v, text, name=v.name)
    by = {o[B.PART]: o for o in B._own_objects(v)}
    own = {o[build.PROP_UID] for o in by.values()}
    assert {u for a in text["axles"] for u in a["beam"]["parts"]} <= own

    def middle(n):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        o = by[n].evaluated_get(dg)
        return np.array(o.matrix_world)
    rest = {n: middle(n) for n in ("axle1.beam", "axle1.knuckle.L", "axle1.track_rod", "axle2.beam", "axle1.damper_high.L", "wheel_fl")}
    joints.set_value(vehicle_rig.joint(scene, rig, "steer"), .3)
    now = {n: middle(n) for n in rest}
    assert not np.allclose(now["axle1.knuckle.L"], rest["axle1.knuckle.L"], atol=.05) and np.allclose(now["axle1.beam"], rest["axle1.beam"], atol=1e-4)
    assert not np.allclose(now["axle1.track_rod"], rest["axle1.track_rod"], atol=.02)
    joints.set_value(vehicle_rig.joint(scene, rig, "steer"), 0.0)
    joints.set_value(vehicle_rig.joint(scene, rig, "2L.travel"), .05)
    now = {n: middle(n) for n in rest}
    assert not np.allclose(now["axle2.beam"], rest["axle2.beam"], atol=.005) and np.allclose(now["axle1.beam"], rest["axle1.beam"], atol=1e-4)


def test_the_side_guard_fills_only_what_is_free():
    """It stands before and behind a tank, never in front of it; small things may hang behind it."""
    sp = V.change(V.new("truck", design="truck_long_round"), body="flat")
    sp = V.change(sp, body_length=7.2, left=["tank", "side_guard"], right=["chocks", "side_guard"])
    lay = V.design_of(sp).frame.layout(sp)
    got = {"left": [], "right": []}
    for p in lay.puts:
        if p.field in got:
            got[p.field].append((p.thing.id, p.at[0], p.at[0] - p.length))
    tank = next(q for q in got["left"] if q[0] == "tank")
    guards = [q for q in got["left"] if q[0] == "side_guard"]
    assert guards, "a side guard where the side is free"
    assert all(b >= tank[1] - 1e-6 or a <= tank[2] + 1e-6 for _n, a, b in guards)
    right = [q for q in got["right"] if q[0] == "side_guard"]
    assert sum(a - b for _n, a, b in right) > sum(a - b for _n, a, b in guards) + .5


@pytest.mark.parametrize("axles, springs", [("4x2", "air"), ("4x2", "steel"), ("6x4", "air"), ("6x4", "steel"), ("6x2", "air"), ("6x2_pusher", "air"), ("6x6", "steel")])
def test_no_rod_of_an_axle_ends_in_the_air(axles, springs):
    """Each eye of a rod lies in something small it is fixed to: a bracket, a hanger, a member (not only in the box round a whole beam)."""
    sp = V.change(V.new("truck", design="truck_site"), axles=axles, springs=springs)
    ps = [q for p, m in shapes(sp, "close", ("rails", "axle")) for q in m.parts]
    eyes = [q for q in ps if q.name.endswith(" EYE") and q.name.split()[0] in ("TORQUE", "RADIUS", "PANHARD", "SUSPENSION", "V-STAY") or q.name == "STABILISER LINK EYE"]
    assert eyes
    held = [(q.V.min(0) - .012, q.V.max(0) + .012, q.name) for q in ps if not any(w in q.name for w in ("ROD EYE", "ARM EYE", "LINK", "SHAFT", "HOSE", "CABLE", "PIPE")) and q.name.split()[0] not in ("TORQUE", "RADIUS", "PANHARD", "SUSPENSION", "MUDGUARD", "MUD") and q.name not in ("V-STAY", "V-STAY EYE", "V-STAY EYE PIN")]
    for e in eyes:
        lo, hi = e.V.min(0), e.V.max(0)
        assert any((a < hi).all() and (z > lo).all() and (np.sort(z - a)[1] < .30 or min(z - a) < .12 and n not in ("CHASSIS RAIL", "FRONT AXLE")) for a, z, n in held), (e.name, e.V.mean(0).round(3))


def test_the_page_shows_every_picture_and_the_measured_steps():
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import chassis_sheet as C
    named = [n for _t, _k, names in C.GROUPS for n in names.split()]
    assert sorted(named) == sorted(C.PICTURES), "every picture stands in one group"
    assert {m.id for m in F.modules("axles")} == {n[4:] for n in named if n.startswith("set_")}
    for piece, _where, _real, _source, ours in C.depth():                 # a step is a step: at least 3 mm
        assert ours >= 3, piece
