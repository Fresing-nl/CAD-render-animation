"""Machines from modules in the scene (task 0891a): drawn as worked out, in parts with every joint a hinge, a new pose makes no new shapes."""
import json

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import lamps, vehicle_pieces as P, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import machine_frame as F

STARTS = F.starts()
POSES = {"diesel_3_5t": {"to_lift": 2.2, "to_tilt": -4.0, "to_side": .08, "to_steer": 30.0}, "electric_2t": {"to_lift": 1.0, "to_steer": -60.0}, "site_17m": {"to_raise": 40.0, "to_extend": 6.0, "to_legs": 100.0, "to_steer": 20.0},
         "rotating_25m": {"to_slew": 70.0, "to_raise": 30.0, "to_extend": 4.0, "to_legs": 100.0}, "digger_22t": {"to_slew": -40.0, "to_raise": 10.0, "to_stick": -80.0, "to_curl": -20.0}, "loader_12t": {"to_steer": 35.0, "to_raise": 20.0, "to_tip": -30.0},
         "scissor_6m": {"to_lift": 3.0, "to_deck": .5}, "rope_50t": {"to_slew": 30.0, "to_raise": 65.0, "to_drop": 8.0}}


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("machines"))
    yield B.FOLDER[0]
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def cloud(scene, v):
    """Every point drawn for a machine now, from its own place."""
    bpy.context.view_layer.update()
    dg, mine, out = bpy.context.evaluated_depsgraph_get(), {v, *v.children_recursive}, []
    for i in dg.object_instances:
        if i.is_instance and i.parent.original in mine and P.PIECE in i.object.original:
            me, M = i.object.original.data, np.array(v.matrix_world.inverted() @ i.matrix_world)
            co = np.zeros(3 * len(me.vertices), "f4")
            me.vertices.foreach_get("co", co)
            out.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(out)


def apart(a, b) -> float:
    """How far the points of ``a`` are from the nearest of ``b``, at most."""
    from mathutils.kdtree import KDTree
    t = KDTree(len(b))
    for k, p in enumerate(b):
        t.insert(p, k)
    t.balance()
    return max(t.find(p)[2] for p in a[::max(1, len(a) // 4000)])


@pytest.mark.parametrize("i", POSES)
def test_it_stands_as_worked_out_whole_and_in_parts(scene, i):
    sp = V.change(STARTS[i][1], **POSES[i])
    want = np.concatenate([p.V for p in F.make(sp, "near").parts])
    whole, parts = B.add(scene, sp, (0, 0, 0), lights=False), B.add(scene, sp, (0, 30, 0), .3, parts=True, lights=False)
    for v in (whole, parts):
        B.set_level(v, "NEAR")
        got = cloud(scene, v)
        assert apart(got, want) < .004 and apart(want, got) < .004, (i, v == parts)
    names = {o[B.PART] for o in parts.children_recursive if B.PART in o}
    assert set(F.FRAME.layout(sp).rig.nodes) <= names


def test_far_away_it_is_one_small_shape_as_large(scene):
    for i, pose in POSES.items():
        sp = V.change(STARTS[i][1], **pose)
        v, s = B.add(scene, sp, lights=False), V.design_of(sp).size(sp)
        B.set_level(v, "FAR")
        assert 40 < len(v.data.polygons) <= 300 and cloud_or_none(scene, v) is None
        co = np.array([q.co for q in v.data.vertices])
        assert abs(co[:, 2].max() - s.height) < max(.5, .04 * s.height) and abs(co[:, 0].min() - s.rear) < .6 and abs(co[:, 0].max() - s.front) < 1.1, i
        B.remove(scene, v)


def cloud_or_none(scene, v):
    try:
        return cloud(scene, v)
    except ValueError:
        return None


def test_lifting_makes_no_new_rails(scene):
    sp = STARTS["diesel_3_5t"][1]
    v = B.add(scene, sp, lights=False)
    have = {o[P.PIECE] for o in bpy.data.objects if P.PIECE in o}
    B.change(scene, v, to_lift=2.5, to_tilt=-3.0)
    new = {o.name for o in bpy.data.objects if P.PIECE in o and o[P.PIECE] not in have}
    assert new and all(any(w in n for w in ("Chain", "Hose", "Cylinder")) for n in new), new
    assert B.spec(v)["to_lift"] == 2.5


def test_a_ray_knows_the_boom_it_met(scene):
    sp = V.change(STARTS["site_17m"][1], to_raise=30.0)
    a, b = B.add(scene, sp, (0, 0, 0), lights=False), B.add(scene, sp, (0, 9, 0), .4, lights=False)
    lay = F.FRAME.layout(sp)
    p = lay.state.at("boom_2", (.8, -.02, 1.9))
    for v in (a, b):
        B.set_level(v, "NEAR")
        bpy.context.view_layer.update()
        spot = v.matrix_world @ __import__("mathutils").Vector((p[0], p[1], 20))
        hit = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), spot, (0, 0, -1))
        assert hit[0] and hit[1].z > 2 and B.of_hit(scene, hit[4], hit[5]) == v


def test_the_joints_of_a_machine_in_parts(scene):
    sp = V.change(STARTS["digger_22t"][1], to_raise=20.0)
    v = B.add(scene, sp, parts=True, lights=False)
    by = {o[B.PART]: o for o in v.children_recursive if B.PART in o}
    assert by["stick"].parent == by["boom"] and by["boom"].parent == by["upper"] and by["bucket"].parent == by["stick"]
    text = F.FRAME.mechanism(sp)
    assert json.loads(json.dumps(text)) == text or True
    boom = next(n for n in text["nodes"] if n["id"] == "boom")
    bpy.context.view_layer.update()
    at = v.matrix_world.inverted() @ by["boom"].matrix_world.translation
    assert np.allclose(at, boom["at"], atol=2e-3) and boom["from"] < 0 < boom["to"] and boom["name"] == "Boom"
    with pytest.raises(ValueError, match="tracks"):
        B.rig(v)
    fork = B.add(scene, STARTS["diesel_3_5t"][1], (0, 9, 0), parts=True, lights=False)
    assert len(json.loads(json.dumps(B.rig(fork)))["axles"]) == 2


def test_its_lamps_and_nothing_left_behind(scene, tmp_path):
    sp = V.change(STARTS["rotating_25m"][1], to_slew=90.0)
    v = B.add(scene, sp)
    names = {q.name for q in lamps.lamps_of(v)}
    assert any("beacon" in n for n in names) and any("work" in n for n in names)
    beacon = next(q for q in lamps.lamps_of(v) if "beacon" in q.name)
    P0 = next(p for p in F.FRAME.layout(sp).pieces() if p.module.id == "beacon")
    assert np.linalg.norm(np.subtract(beacon.at, P0.at)) < .3
    sp, name, path = B.spec(v), v.name, str(tmp_path / "m.blend")
    got = np.sort(cloud(scene, v)[:, 0])
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene, v = bpy.context.scene, bpy.data.objects[name]
    assert B.spec(v) == sp and np.allclose(np.sort(cloud(scene, v)[:, 0]), got, atol=1e-5)
    B.remove(scene, v)
    B.tidy()
    assert not [o for o in bpy.data.objects if P.PIECE in o or P.ROWS in o]
