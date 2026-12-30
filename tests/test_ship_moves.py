"""Task 0969: what moves on a ship keeps its own thing at every level, so keys and what hangs on it stay; a ramp that is down lies on the quay, or she says why it cannot."""
import json
import math

import bpy
import numpy as np
import pytest
from mathutils import Matrix

from fresing_render.blender import boats as BB
from fresing_render.core import boats as B
from fresing_render.core.boats import bake, ship_frame as F
from fresing_render.core.boats.ship_parts import car_hull as CH
from fresing_render.core.vehicles import kit
from test_ship_scene import app, parts, scene  # noqa: F401

SPLIT_FROM = "test_ship_scene"
DOWN = {"hull_ramp": "down", "hull_side_ramp": "down"}
FRAMES = (1, 7, 20)
SHIPS = [(d, {}) for d in sorted(F._TYPES)] + [("car_carrier", DOWN), ("car_carrier", {"length": 110, **DOWN}), ("car_carrier", {"length": 268}), ("heavy_transport", {"length": 217})]


def ship(design, **own):
    return B.new(F._TYPES[design].kind, design=design, **own)


def moves(sp, level) -> dict:
    """{(piece, part): its joint} as the scene gets them."""
    return {(i, n): q for i, p in enumerate(F.FRAME.layout(sp).pieces()) for n, q in bake.piece(p, level, 1.0, BB._folder())["meta"]["moves"].items()}


@pytest.mark.parametrize("design,own", SHIPS, ids=[f"{d}-{i}" for i, (d, _o) in enumerate(SHIPS)])
def test_every_ship_has_the_same_joints_at_every_level(scene, design, own):  # noqa: F811
    sp = ship(design, **own)
    near = moves(sp, "near")
    for level in ("close", "light"):
        if level == "close" and design in ("car_carrier", "heavy_transport") and own:
            continue                                                   # (once at Close-up is enough for the two large ones)
        got = moves(sp, level)
        assert set(got) == set(near), level
        for k, q in got.items():
            a = near[k]
            assert (q["how"], q["on"], q["lo"], q["hi"], q["free"]) == (a["how"], a["on"], a["lo"], a["hi"], a["free"]), (level, k)
            assert np.allclose((*q["at"], *q["axis"]), (*a["at"], *a["axis"]), atol=1e-6), (level, k)


@pytest.mark.parametrize("design,own,names", [("car_carrier", {}, ("ramp_1", "ramp_2", "ramp_3", "side_ramp")), ("car_carrier", DOWN, ("ramp_1", "ramp_2", "ramp_3", "side_ramp")),
                                              ("heavy_transport", {"length": 217}, ("crane_slew", "crane_boom", "crane_jib"))])
def test_at_light_the_moving_parts_are_drawn_in_plain_shape(design, own, names):
    lay = F.FRAME.layout(ship(design, **own))
    near, light = F.joined(lay, "near"), F.joined(lay, "light")
    assert kit.triangles(light.parts) <= F.WHOLE[2]
    for n in names:
        a, b = (np.concatenate([p.V for p in m.parts if p.node == n]) for m in (near, light))
        assert np.abs((a.min(0) + a.max(0)) / 2 - (b.min(0) + b.max(0)) / 2).max() < 1.3, n
        for p in (q for q in light.parts if q.node == n and q.name.startswith("CRANE")):       # a box, not a flat sheet
            P = p.V[p.T]
            assert np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6 > .2, p.name


def _places(scene, obs) -> dict:  # noqa: F811
    out = {}
    for f in FRAMES:
        scene.frame_set(f)
        for n, o in obs.items():
            out[n, f] = np.array(o.matrix_world)
    return out


@pytest.mark.parametrize("design,own,name,axis", [("car_carrier", {"length": 200, "hull_wires": "no", **DOWN}, "side_ramp", 0), ("heavy_transport", {"length": 217}, "crane_slew", 2)])
def test_the_two_of_the_review(scene, design, own, name, axis):  # noqa: F811
    """A keyed ramp and a keyed crane were gone at Light, and came back without their keys."""
    root = BB.add(scene, ship(design, **own), level="near", lights=False)
    ob = parts(root)[name]
    for f, a in ((1, 0.0), (20, math.radians(-15 if axis == 0 else 15))):
        ob.rotation_euler[axis] = a
        ob.keyframe_insert("rotation_euler", frame=f)
    load = bpy.data.objects.new("load", None)
    scene.collection.objects.link(load)
    load.parent, load.location = ob, (1, 2, 1)
    was = _places(scene, {"load": load})
    for level in ("light", "near"):
        BB.set_level(scene, root, level, lights=False)
        assert load.parent == ob and all(np.allclose(M, was[k], atol=1e-4) for k, M in _places(scene, {"load": load}).items()), level


def test_a_small_part_thinned_away_at_light_keeps_its_object(scene):  # noqa: F811
    """A radar of 40 triangles is not drawn on a large ship at Light: its object went, with its keys."""
    sp = ship("container_ship")
    lay = F.FRAME.layout(sp)
    drawn = {p.node for p in F.joined(lay, "light").parts}
    gone = [n for n in F.joined(lay, "light").moves if n not in drawn]
    root = BB.add(scene, sp, level="near", lights=False)
    before = {n: o for n, o in parts(root).items() if not n.startswith("many ")}
    BB.set_level(scene, root, "light", lights=False)
    assert gone and all(parts(root).get(n) == before[n] and not before[n].data.vertices for n in gone)
    BB.set_level(scene, root, "near", lights=False)
    assert all(before[n].data.vertices for n in gone)


def test_a_keyed_thing_on_a_part_that_goes_stays_at_every_frame(scene):  # noqa: F811
    root = BB.add(scene, ship("heavy_lift"), at=(5, 6, 0), heading=.4, level="light", lights=False)
    on = next(o for n, o in parts(root).items() if n.startswith("crane"))
    c = bpy.data.objects.new("keyed", None)
    scene.collection.objects.link(c)
    c.parent = on
    c.matrix_parent_inverse = Matrix.Translation((1, 2, 3))
    for f, x in ((1, 0.0), (20, 6.0)):
        c.location = (x, 0, 2)
        c.keyframe_insert("location", frame=f)
    was = _places(scene, {"c": c})
    BB.change(scene, root, lights=False, cranes=[])
    assert c.parent == root and all(np.allclose(M, was[k], atol=1e-3) for k, M in _places(scene, {"c": c}).items())
    BB.remove(scene, root)
    assert all(np.allclose(M, was[k], atol=1e-3) for k, M in _places(scene, {"c": c}).items())


# --------------------------------------------------------------------------------------------- the ramps
def _down(v) -> dict:
    """{ramp: (lowest point over the quay, the steepest of its leaves in degrees)} of a hull drawn with these numbers at Normal."""
    from fresing_render.core.boats import car_ramps as CR
    moves_, got, C, Q = {}, [], CH.corner(v), CH.slot(v)
    import manifold3d as m3
    with kit.at_level("near"):
        for f, R in ((CR.quarter, C), (CR.side, Q)):
            f(R, v, m3.Manifold.cube([1, 1, 1]), got, [], moves_, [])
    out = {}
    for i, nodes in (("ramp", ("ramp_1", "ramp_2", "ramp_3")), ("side_ramp", ("side_ramp",))):
        P = [p for p in got if p.node in nodes and not p.name.startswith("RAMP LEG")]
        steep = 0.0
        for n in nodes:
            V = np.concatenate([p.V for p in P if p.node == n and p.name == "RAMP PLATE"])
            s = V[:, :2] @ np.cross(moves_[n].axis, (0, 0, 1.0))[:2]
            steep = max(steep, abs(math.degrees(math.atan2(V[np.argmin(s)][2] - V[np.argmax(s)][2], np.ptp(s)))))
        side = v.beam / 2 + CR.GAP                                      # what lies over the quay
        V = np.concatenate([p.V[p.V[:, 1] < -side] for p in P])
        end = np.concatenate([p.V for p in P if p.name == "RAMP FLAP"])
        out[i] = V[:, 2].min() - v.quay, end[:, 2].min() - v.quay, steep
    return out


@pytest.mark.parametrize("length", (100, 128, 148, 200, 235, 270))
def test_a_ramp_that_is_down_lies_on_the_quay_or_she_says_why_not(length):
    usual = F.FRAME.layout(ship("car_carrier", length=length)).hull_put.v
    lo = round(usual.draught)
    count = {True: 0, False: 0}
    for cars in np.unique(np.clip([usual.cars_at, 5, *np.linspace(lo, 22, 9)], 5, 22).round(1)):
        for quay in (1, 2, 3.1, 4.5, 6, 8):
            sp = {**ship("car_carrier", length=length), "hull_cars_at": float(cars), "hull_quay": float(quay), **DOWN}
            lay = F.FRAME.layout(sp)
            why = [c for c in lay.clashes if "cannot lie on a quay" in c.text]
            v = lay.hull_put.v
            if any("above her bottom: under her top deck" in c.text for c in lay.clashes):
                assert cars > v.depth - 6.5
                continue
            for i, (low, end, steep) in _down(v).items():
                bad = [c for c in why if f"hull_{i}" in c.fields]
                here = (length, cars, quay, i, low, end, steep)
                assert steep <= 10.05, here
                count[not bad] += 1
                if bad:
                    assert f"{quay:.1f} m" in bad[0].text and ("degrees" in bad[0].text or "too high" in bad[0].text), here
                else:
                    assert -.01 < low < .06 and -.01 < end < .06, here
    assert min(count.values()) > 5


def test_a_car_deck_over_her_top_deck_is_refused():
    with pytest.raises(ValueError, match="is at most"):
        B.change(ship("car_carrier"), length=100, hull_cars_at=22)


def test_what_cannot_be_down_is_not_said_to_be_down():
    sp = ship("car_carrier", length=200, **DOWN)
    got, said = B.change_said(sp, hull_cars_at=18, hull_quay=2)
    assert (got["hull_ramp"], got["hull_side_ramp"]) == ("up", "up")
    assert len(said) == 2 and all("degrees" in t and "folded up" in t for t in said)
    got, said = B.change_said(sp, hull_quay=1)                          # the big one reaches it, the small one does not
    assert (got["hull_ramp"], got["hull_side_ramp"]) == ("down", "up") and len(said) == 1
    with pytest.raises(ValueError, match=r"cannot lie on a quay 2\.0 m high: it would be 12.8 degrees steep"):
        B.change(ship("car_carrier", length=200), hull_cars_at=18, hull_quay=2, **DOWN)


@pytest.mark.parametrize("length", (110, 200, 265))
def test_at_every_level_the_ramps_lie_on_the_quay(length):
    lay = F.FRAME.layout(ship("car_carrier", length=length, **DOWN))
    for level in ("near", "light"):
        m = F.joined(lay, level)
        for n in ("ramp_3", "side_ramp"):
            z = np.concatenate([p.V for p in m.parts if p.node == n])[:, 2].min() - lay.hull_put.v.quay
            assert -.02 < z < .1, (level, n, z)


def test_kept_shapes_of_before_are_not_used():
    """The two modules drew no joints at Light: their files on disk must not be read again."""
    assert F.module("hull", "carrier").version >= 2 and F.module("house", "bow_house").version >= 2
    assert json.dumps(B.new("carrier", design="car_carrier")["made"])


def test_keyed_side_ramp_follows_the_deck(scene):
    root = BB.add(scene, ship("car_carrier", length=200, hull_cars_at=13), level="light", lights=False)
    ramp = parts(root)["side_ramp"]
    for f in (1, 20):
        ramp.keyframe_insert("location", frame=f)
    scene.frame_set(1)
    z = ramp.matrix_world.translation.z
    BB.change(scene, root, hull_cars_at=14, lights=False)
    scene.frame_set(10)
    assert ramp.matrix_world.translation.z == pytest.approx(z + 1, abs=.001)
