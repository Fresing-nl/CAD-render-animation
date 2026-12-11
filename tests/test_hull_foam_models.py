"""Task 0578: the hull foam goes round each floating model – no white band across a wind park.

Before, the open sea's hull foam went round the convex hull of every part within 0.6 m of the water: a ship among
three turbines gave one outline round all of them (here 1.2 × 0.8 km). Now the waterline's points are grouped per model
and per touching group of parts; scenery, models marked Still and groups that stand on the seabed (a monopile: deeper
than 1.5 × its width) get no foam. An invented ship, workboat and piles – no real vessel or park.
"""
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from test_sea_cutaway import B, L, WATER, _apply, _env, addon, scene  # noqa: E402,F401
from fresing_render.blender import build, surroundings, vessel_motion  # noqa: E402

PILES = ((400.0, 0.0), (400.0, 800.0), (1200.0, 400.0))


def _model(name: str, parts: list, at=(0.0, 0.0, 0.0)):
    sc = bpy.context.scene
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    root["fr_kind"] = "assembly"
    root["fr_uid"] = name
    root.location = at
    for i, me in enumerate(parts):
        ob = bpy.data.objects.new(f"{name} part {i}", me)
        sc.collection.objects.link(ob)
        ob.parent = root
        ob["fr_kind"] = "part"
        ob["fr_uid"] = f"{name}/{i}"
    bpy.context.view_layer.update()
    return root


def _box(name, x0, x1, y0, y1, z0, z1):
    me = bpy.data.meshes.new(name)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    v = v + [(x, y, z1) for x, y, _ in v]
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
    me.update()
    return me


def _pile(name, x, y, r=4.0, z0=WATER - 30.0, z1=WATER + 20.0, n=24):
    me = bpy.data.meshes.new(name)
    ring = [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    v = [(a, b, z0) for a, b in ring] + [(a, b, z1) for a, b in ring]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k)
                                                              for k in range(n)]
    me.from_pydata(v, [], f)
    me.update()
    return me


def _sea(sc):
    s = sc.fresing
    s.env_detail = "SIMPLE"
    s.sea_foam = True
    s.sea_moving = True
    s.sea.type = "NORTH_SEA"
    _apply(sc)
    return s


def _foam_points():
    foam = _env("hull_foam")
    assert len(foam) == 1
    me = foam[0].data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def _rings(sc):
    s = sc.fresing
    root = surroundings.root_object()
    return surroundings._waterlines(sc, s, "SEA", root, float(_env("sea")[0].location.z))


def _ship_hull():
    """The fixture ship's waterline, worked out by hand: its five upright edges at the water (in the sea's frame)."""
    at = np.array(surroundings.root_object().location)[:2]
    return np.array([(0.0, -B / 2), (L - 8, -B / 2), (L, 0.0), (L - 8, B / 2), (0.0, B / 2)]) - at


def _same_outline(a, b):
    a = np.round(np.asarray(a), 2)
    b = np.round(np.asarray(b), 2)
    return len(a) == len(b) and {tuple(p) for p in a} == {tuple(p) for p in b}


def test_a_single_ship_keeps_its_strip_point_for_point(scene):
    _sea(scene)
    rings = _rings(scene)
    assert len(rings) == 1 and _same_outline(rings[0], _ship_hull())
    want = surroundings._hull_foam_arrays(rings[0], _env("hull_foam")[0]["fr_foam_w"],
                                          -float(surroundings.stern_side(scene.fresing, rings[0])))[0]
    assert np.array_equal(_foam_points(), np.asarray(want, np.float32))


def test_two_floating_models_and_three_piles_give_two_strips(scene):
    _model("Workboat", [_box("Workboat hull", 150.0, 165.0, -2.5, 2.5, WATER - 1.5, WATER + 2.0)])
    for i, (x, y) in enumerate(PILES):
        _model(f"Turbine {i + 1}", [_pile(f"Monopile {i + 1}", x, y),
                                    _box(f"Boat landing {i + 1}", x + 4.0, x + 4.6, y - 1.0, y + 1.0, WATER - 3, WATER + 3)])
    _sea(scene)
    rings = _rings(scene)
    assert len(rings) == 2, [np.ptp(r, axis=0) for r in rings]
    assert _same_outline(rings[0], _ship_hull()), "the ship is the main hull (wake, spray and bow read it)"
    assert np.allclose(np.ptp(rings[1], axis=0), (15.0, 5.0), atol=0.02)
    pts = _foam_points() + np.append(np.array(surroundings.root_object().location)[:2], 0.0)
    assert np.ptp(pts[:, 0]) < 200.0 and np.ptp(pts[:, 1]) < 60.0, "no strip out to the piles"
    for x, y in PILES:
        assert np.hypot(pts[:, 0] - x, pts[:, 1] - y).min() > 50.0, "no foam round a pile"
    # the main outline is still the ship's alone
    assert _same_outline(surroundings._waterline(scene, scene.fresing, "SEA", surroundings.root_object(),
                                                 float(_env("sea")[0].location.z)), _ship_hull())


def test_a_park_as_one_model_gets_no_band(scene):
    """The demo's way: the whole park one model (three piles km apart), not marked as scenery."""
    _model("Park", [_pile(f"Monopile {i + 1}", x, y) for i, (x, y) in enumerate(PILES)])
    _sea(scene)
    rings = _rings(scene)
    assert len(rings) == 1 and _same_outline(rings[0], _ship_hull())


def test_scenery_and_still_models_get_no_foam_even_when_they_float(scene):
    barge = _model("Barge", [_box("Barge hull", 200.0, 230.0, -6.0, 6.0, WATER - 2.0, WATER + 2.0)])
    raft = _model("Raft", [_box("Raft", 300.0, 310.0, -3.0, 3.0, WATER - 0.5, WATER + 0.5)])
    _sea(scene)
    assert len(_rings(scene)) == 3
    raft[build.PROP_SCENERY] = True
    vessel_motion.add_marks(scene, [barge], "STILL")
    _apply(scene)
    rings = _rings(scene)
    assert len(rings) == 1 and _same_outline(rings[0], _ship_hull())


def test_the_kept_outlines_follow_a_moved_model_not_hs_or_tp(scene):
    boat = _model("Workboat", [_box("Workboat hull", 150.0, 165.0, -2.5, 2.5, WATER - 1.5, WATER + 2.0)])
    s = _sea(scene)
    reads = surroundings.STATS["waterline reads"]
    first = _foam_points().copy()
    for key, value in (("hs", 2.5), ("tp", 8.0), ("hs", 3.0)):
        setattr(s.sea, key, value)
        bpy.context.view_layer.update()
        assert surroundings.STATS["waterline reads"] == reads, f"{key}: no part was read for the waterline"
    assert len(_rings(scene)) == 2
    boat.location.x += 20.0
    bpy.context.view_layer.update()
    s.sea.hs = 2.0
    assert surroundings.STATS["waterline reads"] == reads + 1
    pts = _foam_points()
    assert pts[:, 0].max() > first[:, 0].max() + 19.0, "the workboat's strip moved with it"


def test_a_too_long_outline_gets_no_foam():
    pts = np.array([(0.0, 0.0), (600.0, 0.0), (600.0, 20.0), (0.0, 20.0)])
    assert surroundings._floating_hulls([("Pier", pts, 3.0)]) == []
    assert len(surroundings._floating_hulls([("Barge", pts / 2, 3.0)])) == 1
