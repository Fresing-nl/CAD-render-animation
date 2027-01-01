"""Things for quays, ports and yards (task 1015d) in a Blender scene: one mesh used many times, changing, taking one out, what 2,000 of them cost."""
from __future__ import annotations

SECS = 48      # until a run has recorded it (task 1022)

import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import steady  # noqa: E402

from fresing_render.blender import yard_looks as L, yard_things as YT  # noqa: E402
from fresing_render.core import yard_things as Y  # noqa: E402

IDS = ["bollard", "cone", "reel", "ibc", "container", "crab_pots", "oil_stain", "pallet_stack"]


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def some(n, seed=1):
    r = np.random.default_rng(seed)
    return [(Y.ask(IDS[i % len(IDS)], number=int(i % 3), wear=round(float(r.random()), 2)), (float(r.uniform(-300, 300)), float(r.uniform(-300, 300)), 0.0), float(r.uniform(0, 360))) for i in range(n)]


def drawn(scene):
    """[(place, faces)] of what a picture would show, the instances too."""
    dg = bpy.context.evaluated_depsgraph_get()
    return sorted((tuple(round(x, 2) for x in q.matrix_world.translation), len(q.object.data.polygons)) for q in dg.object_instances
                  if q.object.type == "MESH" and q.object.data and len(q.object.data.polygons))


def faces(a, level=Y.NEAR):
    return len(Y.draw(a, level).sizes)


def test_two_of_the_same_share_one_mesh(scene):
    a = YT.add(scene, Y.ask("bollard", colour="red"), (1, 2, 0), 30)
    b = YT.add(scene, Y.ask("bollard", colour="blue", wear=.9), (3, 2, 0))
    assert a.data is b.data and YT.asked(a)["colour"] == "red" and tuple(a[L.COLOUR]) != tuple(b[L.COLOUR])
    assert math.degrees(a.rotation_euler.z) == pytest.approx(30, abs=.01)
    assert len(YT.things(scene)) == 2


def test_the_levels(scene):
    a = Y.ask("ibc")
    ob = YT.add(scene, a)
    many = YT.add_many(scene, [(a, (9, 0, 0), 0)])
    for lv, level in (("NEAR", Y.NEAR), ("FAR", Y.FAR), ("CLOSE", Y.CLOSE), ("AUTO", Y.NEAR)):
        YT.set_level(ob, lv), YT.set_level(many, lv)
        assert [n for _p, n in drawn(scene)] == [faces(a, level)] * 2, lv
    with pytest.raises(ValueError):
        YT.set_level(ob, "BEST")


def test_far_away_it_is_drawn_far(scene):
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.rotation_euler = (math.pi / 2, 0, 0)                          # looks along +y
    a = Y.ask("bollard", kind="tee")
    YT.add(scene, a, (0, 5, 0)), YT.add(scene, a, (0, 900, 0))
    YT.add_many(scene, [(a, (1, 5, 0), 0), (a, (1, 900, 0), 0)])
    assert {p: n for p, n in drawn(scene)} == {(x, y, 0): faces(a, Y.NEAR if y < 100 else Y.FAR) for x in (0, 1) for y in (5, 900)}


def test_change(scene):
    ob = YT.add(scene, Y.ask("generator"))
    me = ob.data
    YT.change(ob, colour="green", wear=1.0)
    assert ob.data is me                                              # paint is no new shape
    a = YT.change(ob, on="wheels", size=(4.0, 1.6, 2.0))
    assert a["on"] == "wheels" and a["colour"] == "green" and YT.asked(ob) == a and [n for _p, n in drawn(scene)] == [faces(a)]
    with pytest.raises(ValueError):
        YT.change(ob, on="rails")
    assert YT.asked(ob) == a


def test_every_row_of_many_is_its_own_shape(scene):
    rows = some(24)
    ob = YT.add_many(scene, rows)
    YT.set_level(ob, "NEAR")
    assert drawn(scene) == sorted((tuple(round(x, 2) for x in at), faces(a)) for a, at, _h in rows)
    assert [q[0] for q in YT.rows(ob)] == [r[0] for r in rows]


def test_change_and_take_one_out_of_many(scene):
    rows = some(9)
    ob = YT.add_many(scene, rows)
    ob.location, ob.rotation_euler.z = (5, 6, 0), math.radians(90)
    bpy.context.view_layer.update()
    before = drawn(scene)
    a = YT.change(ob, 2, colour="red")
    assert a["colour"] == "red" and YT.asked(ob, 2) == a and drawn(scene) == before
    one = YT.take_out(scene, ob, 4)
    assert YT.asked(one) == rows[4][0] and len(YT.rows(ob)) == 8
    assert np.allclose(sorted(p for p, _n in drawn(scene)), sorted(p for p, _n in before), atol=.02)
    for _ in range(8):
        YT.take_out(scene, ob, 0) if len(YT.rows(ob)) > 1 else None
    YT.remove(ob)
    assert len(YT.things(scene)) == 8 and not [o for o in bpy.data.objects if o.name.startswith("FRy")]


def test_a_click_finds_its_row(scene):
    ob = YT.add_many(scene, [(Y.ask("container"), (10.0 * i, 0.0, 0.0), 0.0) for i in range(4)])
    hit, _p, _n, _i, _o, m = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (20.2, 0, 9), (0, 0, -1))
    assert hit and YT.row_at(ob, m) == 2


def test_a_saved_project_brings_them_back(scene, tmp_path):
    YT.add(scene, Y.ask("anchor")), YT.add_many(scene, some(16))
    want, path = drawn(scene), str(tmp_path / "yard.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    now = bpy.context.scene
    assert drawn(now) == want
    n = len(bpy.data.meshes)
    YT.add(now, Y.ask("anchor"))
    assert len(bpy.data.meshes) == n                                  # the shape that came with the file is used again


def test_it_is_a_prop_like_the_others(scene):
    """What the app does with every prop does not stumble over one it does not draw itself."""
    from fresing_render.blender import surroundings as sur
    ob = YT.add(scene, Y.ask("cone"))
    assert ob[sur.PROP_TAG] == "YARD" and ob.name in bpy.data.collections[sur.PROPS_COLLECTION].objects


def test_many_are_cheap(scene):
    """2,000 things: one object, no mesh of their own, set down in less than 1.5 s of processor time."""
    YT.add_many(scene, some(24))                                      # the shapes themselves
    meshes = len(bpy.data.meshes)
    rows = some(2000)
    mark = steady.start(time.thread_time)
    YT.add_many(scene, rows)
    took = steady.since(mark)
    print(f"2,000 things set down in {took:.2f} s of processor time")
    assert took < 1.5 and len(bpy.data.meshes) == meshes + 1


@pytest.mark.parametrize("word", sorted(Y.LOOKS))
def test_every_look_makes_a_material(scene, word):
    m = L.material(word)
    assert m is L.material(word)
    assert [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs[0].is_linked]
