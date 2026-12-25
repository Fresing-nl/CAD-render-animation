"""Wind turbine parts on the road (task 0884n): the loads made from numbers, the user's own blade or tube, the carriers, what moves, the convoy."""
import math

import bpy  # noqa: F401  (Blender first)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import trailer_frame as F, wind_convoy as C, wind_loads as W

SPLIT_FROM = "test_trailer_frame"


def trailer(name, **choices):
    sp = V.new("semi_wind", design="semi_wind_" + name)
    return V.change(sp, **choices) if choices else sp


def lay(sp):
    return F.FRAME.layout(sp)


# ---- the loads
@pytest.mark.parametrize("long", [40, 62, 85, 115])
def test_a_blade_is_as_long_wide_and_heavy_as_it_says(long):
    b = W.Blade(long, *W.usual_blade(long))
    P = b.skin(b.places(60), 64)
    assert abs(P[..., 0].max() - long) < .02 * long and abs(P[0][:, 1:].max() - b.root / 2) < .01
    assert max(np.ptp(q[:, 2]) for q in P) == pytest.approx(b.chord, rel=.06)
    assert {40: 5, 62: 13, 85: 26, 115: 50}[long] < b.tonnes < {40: 8, 62: 19, 85: 34, 115: 70}[long]


def _mesh(what, n=40, k=60):
    """A closed skin of a load as points and triangles."""
    R = what.skin(what.places(k), n)
    rings, m = len(R), R.shape[1]
    T = [(i * m + a, i * m + (a + 1) % m, (i + 1) * m + a) for i in range(rings - 1) for a in range(m)] + [(i * m + (a + 1) % m, (i + 1) * m + (a + 1) % m, (i + 1) * m + a) for i in range(rings - 1) for a in range(m)]
    return R.reshape(-1, 3), np.array(T)


@pytest.mark.parametrize("turn", [0, 1, 2])
def test_the_users_own_blade_is_measured_however_it_lies(turn):
    b = W.Blade(62.0, 2.55, 3.65, 1.6)
    P, T = _mesh(b)
    q, _r = np.linalg.qr(np.random.default_rng(turn).normal(size=(3, 3)))
    got = W.find(P @ q.T + [100, -50, 7], T)
    assert got.what.kind == "blade" and got.what.long == pytest.approx(62, abs=.1) and got.what.root == pytest.approx(2.55, abs=.05) and got.what.chord == pytest.approx(3.65, abs=.15)
    sp = trailer("flat", load="wind_own_blade", **{k: v for k, v in W.choices(got.what).items() if k != "load"})
    assert V.problems(sp) == [] and lay(sp).size().front - lay(sp).size().rear > 62


def test_what_is_no_blade_is_refused_in_words():
    P = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
    T = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    with pytest.raises(ValueError, match="[a-z]{3,} [a-z]{2,}"):
        W.find(P, T)


# ---- the carriers
@pytest.mark.parametrize("name, lengths", [("flat", (40, 62, 85)), ("dollies", (40, 74, 100)), ("lifter", (62, 74))])
def test_the_carrier_follows_the_blade(name, lengths):
    last = 0
    for long in lengths:
        sp = trailer(name, load_length=float(long))
        assert V.problems(sp) == []
        size = lay(sp).size()
        assert size.front - size.rear > max(long, last + 5)
        last = size.front - size.rear


def test_the_flat_one_says_how_far_it_reaches():
    with pytest.raises(ValueError, match="hangs .* over its rest"):
        trailer("flat", load_length=115.0)


def test_the_lifter_tips_when_the_blade_is_too_heavy_for_its_lines():
    with pytest.raises(ValueError, match="tip backwards"):
        trailer("lifter", load_length=100.0, axles=9)


def test_what_rests_on_truck_and_axles_is_all_there_is():
    for name in ("flat", "dollies", "lifter", "tower", "nacelle", "hub", "base"):
        q = lay(trailer(name))
        assert 1 < q.pin_now < 31 and q.pin_now + q.axles_now == pytest.approx(q.empty + q.weight, abs=.15), name


def test_a_raised_blade_reaches_as_high_as_it_says():
    low, high = lay(trailer("lifter")).size(), lay(trailer("lifter", body_raise=60.0)).size()
    assert high.height == pytest.approx(3.3 + 74 * math.sin(math.radians(60)), abs=4) and high.rear > low.rear + 30


@pytest.mark.parametrize("name, want", [("lifter", {"lift", "turn", "lean"}), ("dollies", {"root_turn", "tip_turn", "root_up", "tip_up"}), ("tower", {"arm_f1", "arm_r3", "turn_f", "lift_r"})])
def test_what_moves_has_a_plain_name(name, want):
    q = lay(trailer(name))
    got = {m["node"]: m for m in q.moves()}
    assert all(m["name"] and m["name"][0].isupper() and "_" not in m["name"] for m in got.values())
    assert want <= set(got)
    slides = {s["choice"] for s in q.slides()}
    assert name != "lifter" or {"body_raise", "body_turn", "body_lean"} <= slides


def test_the_users_choice_of_raise_comes_back_from_its_text():
    sp = trailer("lifter", body_raise=35.0, body_turn=20.0)
    assert V.read(V.write(sp)) == sp and V.design_of(sp).size(sp).height > 30


# ---- a whole transport
@pytest.mark.parametrize("job", list(C.JOBS))
def test_a_transport_goes_and_nobody_stands_in_another(job):
    row = C.transport(job)
    assert all(V.problems(q.spec) == [] for q in row)
    at = [(q.x + s.rear, q.x + s.front) for q in row for s in [V.design_of(q.spec).size(q.spec)]]
    assert at[0][1] == pytest.approx(0, abs=.01)
    for (r, _f), (_r, f), q in zip(at, at[1:], row[1:]):              # (a trailer's neck lies over its truck)
        assert f < r - 20 if q.role != "trailer" else f < r + 4
    j = C.JOBS[job]
    assert [q.role for q in row] == ["escort"] * j.ahead + ["truck", "trailer"] + ["escort"] * j.behind


def test_a_day_brings_a_whole_turbine():
    row = C.day(C.Turbine(blade=74.0))
    names = [q.name for q in row if q.role == "truck"]
    assert names.count("Blade between two dollies") == 3 and names.count("Hub") == names.count("Machine house") == 1 and sum("tower" in n for n in names) == 4
    assert "12 trucks" in C.words(row)
    xs = [q.x for q in row]
    assert xs == sorted(xs, reverse=True)


def test_a_heavy_king_pin_gets_a_heavier_truck():
    sp, said = C.combination("blade")
    assert sp["axles"] == "8x4_tractor" and any("king" not in s and "t on the truck" in s for s in said)
    assert C.combination("blade_dollies")[0]["axles"] == "6x4"


def test_in_blender_the_parts_stand_where_the_whole_stands():
    import fresing_render
    from fresing_render.blender import vehicles as B, wind_convoy as BC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    scene = bpy.context.scene
    obs = BC.transport(scene, "blade_lifter", at=(10, 5, 0), heading=math.pi / 2, escorts=(1, 0))
    assert len(obs) == 3 and all(B.is_vehicle(o) for o in obs)
    bpy.context.view_layer.update()
    assert obs[0].matrix_world.translation.y > obs[1].matrix_world.translation.y > obs[2].matrix_world.translation.y
    sp = trailer("lifter", body_raise=40.0, body_turn=30.0, body_lean=2.0)
    whole, split = B.add(scene, sp), B.add(scene, sp, parts=True)
    bpy.context.view_layer.update()
    want, lo, hi = V.design_of(sp).size(sp), {}, {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        o = (i.parent if i.is_instance and i.parent else i.object).original
        while o.parent:
            o = o.parent
        if o in (whole, split) and i.object.type == "MESH" and "lamp" not in i.object.name and len(i.object.data.vertices):
            P = np.array([i.matrix_world @ v.co for v in i.object.data.vertices])
            lo[o.name], hi[o.name] = np.minimum(lo.get(o.name, 1e9), P.min(0)), np.maximum(hi.get(o.name, -1e9), P.max(0))
    for o in (whole, split):
        assert hi[o.name][2] == pytest.approx(want.height, abs=.03) and lo[o.name][0] == pytest.approx(want.rear, abs=.03)
    assert np.allclose(lo[whole.name], lo[split.name], atol=.03) and np.allclose(hi[whole.name], hi[split.name], atol=.03)
