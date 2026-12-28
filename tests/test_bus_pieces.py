"""Buses in the scene (task 0888a): shared shapes, every level whole, the rear half that turns with its wheels and doors, lamps, opening a project again."""
import json
import math

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import lamps, vehicle_pieces as P, vehicle_rig, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F
from test_truck_pieces import met, pieces


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield B.FOLDER[0]
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def bus(t="city", **choices):
    sp = V.new("bus", design="bus_" + t)
    return V.change(sp, **choices) if choices else sp


def points(got):
    return np.concatenate([np.array([c.co for c in o.data.vertices]) @ m[:3, :3].T + m[:3, 3] for o, m in got])


def everything(ob):
    return [ob, *ob.children_recursive]


def test_twenty_equal_buses_and_a_longer_one_cost_almost_nothing(scene):
    B.add(scene, bus(length="l3"), (0, 0, 0))
    first, meshes = pieces(), len(bpy.data.meshes)
    for k in range(4):
        B.add(scene, bus(length="l3"), (0, 5 * k + 5, 0))
    assert pieces() == first and len(bpy.data.meshes) == meshes
    B.add(scene, bus(length="l4"), (0, 30, 0))
    new = pieces() - first
    assert len(new) <= 20 and not any("seat" in o[P.PIECE].split("/")[0] or o[P.PIECE].startswith("door") for o in new)


@pytest.mark.parametrize("t", ("city", "articulated", "double_coach"))
def test_each_level_shows_the_whole_bus(scene, t):
    v = B.add(scene, bus(t))
    size = V.design_of(B.spec(v)).size(B.spec(v))
    for level in ("NEAR", "LIGHT"):
        B.set_level(v, level)
        pts = points(met(scene, v))
        assert abs(pts[:, 0].min() - size.rear) < .08 and abs(pts[:, 0].max() - size.front) < .35 and pts[:, 2].min() > -.02 and pts[:, 2].max() < size.height + .01
    B.set_level(v, "FAR")
    assert met(scene, v) == [] and len(v.data.polygons) <= 300


def test_the_rear_half_turns_with_its_wheels_doors_and_lamps(scene):
    sp = bus("articulated", doors="four")
    whole, parts = B.add(scene, sp, (0, 0, 0)), B.add(scene, sp, (0, 0, 0), parts=True)
    of = {o[B.PART]: o for o in everything(parts) if B.PART in o}
    rear = of["body_2"]
    assert rear.parent == of["body"] and {of[n].parent for n in ("wheel_l3", "wheel_r3", "leaf_a_3", "leaf_b_4")} == {rear} and of["leaf_a_1"].parent != rear
    sizes = []
    for v in (whole, parts):
        B.set_level(v, "NEAR")
        p = points([x for ob in everything(v) for x in met(scene, ob)])
        sizes.append((p.min(0), p.max(0)))
    assert np.allclose(*[np.array(s) for s in sizes], atol=5e-3)
    a = math.radians(30)
    rear.rotation_euler.z = a
    bpy.context.view_layer.update()
    joint = np.array([-7.65, 0.0])
    axle = next(q for q in F.FRAME.layout(sp).axle_list() if q.wheels["L"] == "wheel_l3")
    x, y = np.array([axle.x, axle.y]) - joint
    want = joint + [x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)]
    assert np.allclose(np.array(of["wheel_l3"].matrix_world.translation)[:2], want, atol=.2)
    tail = next(q for q in lamps.lamps_of(rear) if q.name.startswith("tail"))
    assert tail.at is not None and not [q for q in lamps.lamps_of(of["body"]) if q.kind == "tail"]
    carried = {q.name for ob in everything(parts) if lamps.GLOW not in ob for q in lamps.lamps_of(ob)}
    assert carried == {q.name for q in lamps.lamps_of(whole)}


def test_it_drives_on_its_wheels(scene):
    for t, n in (("coach", 2), ("articulated", 2)):                    # one that bends: its front half, the rear one follows (``bus_frame.for_drive``)
        v = B.add(scene, bus(t), parts=True)
        text = json.loads(json.dumps(B.rig(v)))
        assert len(text["axles"]) == n and [a["steered"] for a in text["axles"]] == [True, False]
        got = vehicle_rig.set_up(scene, v, text)
        assert got is not None


def test_nothing_is_left_behind_and_a_project_opens_the_same(scene, tmp_path):
    a = B.add(scene, bus("articulated"), (1, 2, 0))
    B.set_level(a, "NEAR")
    B.change(scene, a, design="bus_double_coach")
    B.tidy()
    used = {k for o in bpy.data.objects if P.ROWS in o for k, *_ in json.loads(o[P.ROWS])}
    assert {o[P.PIECE] for o in pieces()} == used
    before, sp = sorted((o.name, m.round(4).tolist()) for o, m in met(scene, a)), B.spec(a)
    path, name = str(tmp_path / "p.blend"), a.name
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc, a = bpy.context.scene, bpy.data.objects[name]
    assert B.spec(a) == sp and sorted((o.name, m.round(4).tolist()) for o, m in met(sc, a)) == before
    B.remove(sc, a)
    B.tidy()
    assert not pieces()
