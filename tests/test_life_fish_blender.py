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
