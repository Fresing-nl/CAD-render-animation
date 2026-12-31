"""Task 1000d – measure what Blender shows and keep fittings out of the red strip."""
import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402
from test_vehicle_combos import addon, scene, drives, put, V, VC, CR  # noqa: E402,F401
from fresing_render.blender import measure, parts  # noqa: E402


def loaded(scene, wide=False):
    from fresing_render.blender import maker_terrain as MT, ops_maker_roads as OR
    bpy.data.objects.remove(scene.objects["floor"])
    scene.fresing.maker.tab = "OUTDOOR"
    MT.make(scene, 160, 160, .5)
    OR.draw(scene, "road", [(-74, 0), (74, 0)])
    OR.draw(scene, "road", [(0, -74), (0, 74)])
    junction = OR.place_roundabout(scene, (0, 0), 22)
    if wide:
        OR.change_junction(scene, junction, ring=10, splitters=False)
    a = put(scene, "truck", (-42, -1.7), body="tractor", permit="yes")
    b = put(scene, "semi_heavy", (-68, -1.7), design="semi_heavy_flat", load="block",
            load_length=7, load_width=3, load_height=3, weight=60, axles=8)
    VC.couple(scene, a, b)
    bpy.context.view_layer.update()
    return a, b


def select(*roots):
    bpy.ops.object.select_all(action="DESELECT")
    for root in roots:
        root.select_set(True)
    bpy.context.view_layer.objects.active = roots[0]
    bpy.context.view_layer.update()


def corners(obs, level="near"):
    """Read each library mesh independently of Blender's instance iterator."""
    points = []
    for ob in obs:
        for shape, placement in V.solid(ob, (level, "near")):
            v = np.empty(3 * len(shape.data.vertices), np.float32)
            shape.data.vertices.foreach_get("co", v)
            W = np.array(ob.matrix_world) @ placement
            points.append(v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])
    return np.ptp(np.concatenate(points), axis=0)


def test_size(scene):
    a, b = loaded(scene)
    select(a, b)
    ctx = bpy.context
    obs = measure.size_parts(ctx)
    # The tractor gained 13 moving pieces. Both ends of the shaft and
    # the suspension belong to the tractor, even when it turns.
    tractor = [o.get(V.PART) for o in obs if V.of(o) == a]
    assert len(obs) == 57 and len(tractor) == 39 and sum(V.of(o) == b for o in obs) == 18
    assert {"shaft_1", "shaft_1.end", "plate", "flange", "axle2.stay"} <= set(tractor)
    assert all(f"axle{i}.{part}.{side}" in tractor for i in (1, 2) for part in ("arm", "steady") for side in ("L", "R"))
    assert {"cab", "cab_links", "hatch", "mirror_l", "mirror_r"} <= set(tractor)
    assert measure.selection_size(ctx) == pytest.approx((20.22, 3.114, 4.288), abs=.005)
    assert measure.selection_size(ctx) == pytest.approx(corners(obs), abs=.005)
    assert "with load, straight" in measure.size_line(ctx)
    assert "20.22 × 3.11 × 4.29 m" in measure.size_line(ctx)
    VC.put(scene, VC.living(scene)[0], [.35])
    assert "with load, turned" in measure.size_line(ctx)
    assert measure.selection_size(ctx) == pytest.approx(corners(obs), abs=.005)
    body = next(o for o in obs if o.get(V.PART) == "body" and V.of(o) == b)
    body.hide_set(True)
    bpy.context.view_layer.update()
    assert "with load" not in measure.size_line(ctx)
    assert measure.selection_size(ctx) == pytest.approx(corners([o for o in obs if o != body]), abs=.005)
    select(a)
    assert "with load" not in measure.size_line(ctx)


def test_room(scene):
    a, b = loaded(scene, wide=True)
    body = next(o for o in b.children_recursive if o.get(V.PART) == "body")
    bars = []
    for x in (-7.3, -5.55, -3.75, -2):
        for y, z, axis, length in ((-1.51, 1.17, "Y", 3100), (1.51, 1.17, "Y", 3100), (1.52, 4.27, "Z", 3040)):
            W = body.matrix_world @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(-math.pi / 2, 4, axis)
            bars.append(parts.make(scene, "flat", dict(b=100, t=20, length=length), at=W, on=body))
    # One band rides via a second Fix it to, followed by ordinary children.
    parts.attach(scene, bars[-1], next(iter(parts.objects(bars[-2]).values())))
    item = drives(scene, a, [(-42, -1.7), (-31, -1.6), (-24, -1.8), (-18, -4), (-13, -10),
                             (-8, -15), (0, -18.5), (10, -16), (18, -10), (21, 0), (19, 10),
                             (13, 18), (6, 25), (2, 34), (1.7, 51)])[0]
    ob, words = CR.make(scene, item)
    assert not any(p.material_index == 2 for p in ob.data.polygons), words
    for bar in bars:
        parts.let_go(scene, bar)
    ob, words = CR.make(scene, item)
    assert "Flat bar" in words[-1] and any(p.material_index == 2 for p in ob.data.polygons)


def test_twenty_outfits(scene):
    rng = random.Random(1000)
    for i in range(20):
        x = (i % 5 - 2) * 40.0
        y = (i // 5 - 2) * 40.0
        a = put(scene, "truck", (x, y), body="tractor", seed=rng.randrange(10000))
        roots = [a]
        if i % 2:
            b = put(scene, "semi_heavy", (x - 25, y), design="semi_heavy_flat", load="block",
                    load_length=rng.randint(4, 8), load_width=rng.uniform(2, 3), load_height=rng.uniform(2, 4))
            coupling = VC.couple(scene, a, b)
            roots.append(b)
        level = rng.choice(("near", "light"))
        for root in roots:
            V.set_level(root, level.upper())
        select(*roots)
        for bend in (False, True):
            if bend:
                a.rotation_euler.z = rng.uniform(.05, 2.8)
                bpy.context.view_layer.update()
                if len(roots) == 2:
                    VC.put(scene, coupling, [rng.uniform(-.6, .6)])
            obs = measure.size_parts(bpy.context)
            assert measure.selection_size(bpy.context) == pytest.approx(corners(obs, level), abs=.005)
            assert ("turned" in measure.size_line(bpy.context)) == bend


def test_parked_vehicle_follows_the_camera(scene):
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    cam.data.lens = 35
    scene.camera = cam
    van = V.add(scene, V.SP.new("van"), heading=.38, lights=False)
    select(van)
    for distance, level in ((10, "near"), (60, "light"), (300, "far"), (10, "near")):
        cam.location.x = distance
        bpy.context.view_layer.update()
        assert measure.selection_size(bpy.context) == pytest.approx(corners([van], level), abs=.005)
