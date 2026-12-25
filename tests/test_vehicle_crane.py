"""Make it a working crane (task 0883j): the truck that only stands there gives way to the app's own crane, at the same place."""
import math

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import joints, lifting, vehicle_crane as C, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F
from fresing_render.core.vehicles.cranes import _numbers as N, loader
from fresing_render.importer import packed


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(app):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def truck(**own):
    return V.change(V.new("truck", design="truck_site"), axles="8x4", body="flat", crane="loader", **own)


def test_every_size_has_a_working_crane():
    assert set(loader.WORKING) == set(N.ON_TRUCKS)
    for i in N.ON_TRUCKS:
        it = C.item({"crane_size": i})
        assert it.ok and it.kind == "knuckle_boom_crane" and packed.isfile(it.model)
    assert "no load chart" in C.WORDS[0] and "load chart" in C.WORDS[1]


def test_it_stands_where_the_truck_stood(scene):
    v = B.add(scene, truck(crane_size="s"), (12.0, -7.0, .4), math.radians(30))
    bpy.context.view_layer.update()
    lay = F.FRAME.layout(B.spec(v))
    x = lay.crane_x - loader.axis(lay.crane_v)
    want = np.array([12 + x * math.cos(math.radians(30)), -7 + x * math.sin(math.radians(30)), .4])
    cam = bpy.data.objects.new("mine", bpy.data.cameras.new("mine"))
    scene.collection.objects.link(cam)
    scene.camera, scene.world = cam, bpy.data.worlds.new("my sky")
    was = scene.render.engine, scene.unit_settings.length_unit, scene.render.resolution_x
    bpy.context.view_layer.objects.active = v
    assert bpy.ops.fresing.vehicle_working_crane() == {"FINISHED"}
    assert B.vehicles(scene) == []                                          # the truck went, all of it
    assert scene.camera == cam and scene.world.name == "my sky" and [o for o in scene.objects if o.type == "CAMERA"] == [cam]
    assert was == (scene.render.engine, scene.unit_settings.length_unit, scene.render.resolution_x)
    assert all(o.material_slots and o.material_slots[0].material for o in scene.objects if o.type == "MESH" and "fr_name" in o and not o.name.startswith("FR"))
    (c,) = lifting.plan(scene).cranes
    assert c.name.startswith("KB-20") and np.allclose(lifting.location_of(c), want, atol=1e-3)
    assert abs(math.degrees(math.remainder(lifting.heading_of(c) - math.radians(210), 2 * math.pi))) < .1       # its cab looks along its own -x
    assert len(lifting.own_joints(scene, c)) >= 4 and lifting.charts_of(c)
    assert all(math.isfinite(joints.get_value(j)) for j in lifting.own_joints(scene, c))


def test_only_a_truck_with_a_loader_crane(scene):
    v = B.add(scene, V.change(V.new("truck", design="truck_site"), body="flat"), (0, 0, 0))
    bpy.context.view_layer.objects.active = v
    assert C.picked(bpy.context) is None and not bpy.ops.fresing.vehicle_working_crane.poll()
    with pytest.raises(ValueError, match="Pick a truck"):
        C.swap(bpy.context, v)
    assert B.vehicles(scene) == [v] and len(lifting.plan(scene).cranes) == 0
    t = B.add(scene, V.change(V.new("truck", design="truck_site"), axles="6x4", body="flat", crane="timber"), (20, 0, 0))
    bpy.context.view_layer.objects.active = t
    assert C.picked(bpy.context) is None and "only for the picture" in C.why_not(t) and C.why_not(t)[0].isupper()
