"""1047c. Real sea, operator, sampled floor, saved geometry and visibility."""
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import fresing_render
from fresing_render.blender import build, clash, life, surroundings


@pytest.fixture(scope="module")
def registered():
    owned = not hasattr(bpy.types.Scene, "fresing")
    if owned:
        fresing_render.register()
    yield
    if owned:
        fresing_render.unregister()


def test_underwater(tmp_path, registered):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 3, 43
    s = sc.fresing
    s.env_detail, s.sea_depth, s.background = "SIMPLE", 7., "SEA"
    surroundings.ensure(sc, s)
    level = surroundings.waterline(sc)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, level-3), scale=(.3, .3, 5))
    part = bpy.context.object
    part[build.PROP_KIND] = "part"
    # The dome which tints the whole view must not count as a solid object.
    bpy.ops.mesh.primitive_cube_add(scale=(500, 500, 500))
    bpy.context.object["fr_uw_role"] = "fog"
    sc.frame_set(9)
    w = life.read(sc)
    sea = w.extra["mackerel"]
    assert abs(sea.floor(0, 0)-level+7.) < .15
    assert sc.frame_current == 9
    s.life_omit = " ".join(set(life.life.kinds())-{"mackerel", "plaice"})
    assert bpy.ops.fresing.life() == {"FINISHED"}
    assert "mackerel" in s.life_kinds
    assert list(build.iter_parts(sc)) == [part]
    assert all(o.get(clash.NO_CLASH) for o in sc.objects if o.get("fr_life"))

    def pose(scene, frame):
        scene.frame_set(frame)
        return [(i.object.name, tuple(i.matrix_world.translation)) for i in
                bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.object.name.startswith("Life ")]
    a, b = pose(sc, 3), pose(sc, 29)
    assert a and a != b
    assert all(level-7.15 < pos[2] < level for _, pos in a+b)
    life.rebuild(sc)
    assert pose(sc, 29) == b
    path = str(tmp_path/"Fish.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert pose(sc, 29) == b
    life.client(sc, True)
    assert all(o.hide_render for o in sc.objects if o.get("fr_life"))
    life.client(sc, False)
    assert bpy.ops.fresing.life(remove=True) == {"FINISHED"}
    assert not any(o.get("fr_life") for o in sc.objects)


def test_swell_follows_scene_time_and_releases_sources(registered):
    from fresing_render.blender import life_mackerel as marine, ocean_floor
    from fresing_render.core.life import World
    from fresing_render.core.life_marine import Habitat
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.sea_floor = True
    top = bpy.data.collections.new(ocean_floor.SHAPES)
    plants = bpy.data.collections.new("plants")
    top.children.link(plants)
    sc.collection.children.link(top)
    mesh = bpy.data.meshes.new("strand")
    mesh["fr_floor_shape"] = "kelp/0"
    mesh.from_pydata([(0, 0, 0), (0, 0, .5), (0, 0, 1)], [(0, 1), (1, 2)], [])
    ob = bpy.data.objects.new("strand", mesh)
    plants.objects.link(ob)
    sea = Habitat(0., -5., flow=lambda x, y, d, t: (np.sin(t), t*0, t*0))
    w = World(49, 24, sea=True, extra={"mackerel": sea})
    assert marine.bend(sc, w)
    def points(frame):
        sc.frame_set(frame)
        obj = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return np.array([v.co[:] for v in obj.data.vertices])
    straight, bent = points(1), points(24)
    assert np.allclose(straight[:, 0], 0.)
    assert bent[0, 0] == 0 and bent[2, 0] > bent[1, 0] > 0
    assert np.allclose(straight, points(1))
    life.remove(sc)
    assert not ob.modifiers and not any(o.get("fr_life_swell") for o in sc.objects)
    assert np.allclose(straight, points(24))


def test_rope_growth_starts_on_the_strand(registered):
    from fresing_render.blender import ocean_floor
    from fresing_render.core import ocean_floor as floor, life_weed
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_end = 12
    s = sc.fresing
    s.env_detail, s.sea_depth, s.background = "SIMPLE", 6., "SEA"
    surroundings.ensure(sc, s)
    # Force one real 0805 rope. A random bed can have none.
    mesh = bpy.data.meshes.new("rope")
    ocean_floor._fill(mesh, floor.rope())
    mesh["fr_floor_shape"] = "left/" + str(list(floor.LEFT).index("rope"))
    shapes = bpy.data.collections.new("rope shapes")
    shapes.objects.link(bpy.data.objects.new("lost rope", mesh))
    inst = bpy.data.objects.new("floor things", None)
    sc.collection.objects.link(inst)
    inst[surroundings.TAG] = "stones"
    inst.instance_type = "COLLECTION"
    inst.instance_collection = shapes
    inst.location = (1., 2., surroundings.waterline(sc)-s.sea_depth)
    inst.rotation_euler.z = .77
    w = life.read(sc)
    sea = w.extra["mackerel"]
    assert len(sea.ropes) > 1
    tuft = next(life_weed.paths(w, 10, np.random.default_rng(42)))
    assert np.allclose(tuft.xyz, inst.matrix_world @ mesh.vertices[0].co)
