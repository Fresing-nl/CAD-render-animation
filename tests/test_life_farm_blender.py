"""The real terrain and the Life operator must agree on what is ground and what is machinery."""
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render
from fresing_render.blender import build, clash, life, maker_terrain
from fresing_render.core import area_pieces, terrain


def test_pasture(tmp_path):
    own = not hasattr(bpy.types.Scene, "fresing")
    if own:
        fresing_render.register()
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.frame_end = 12
        t = terrain.Terrain.new(80, 80, 1.)
        t.add_stamp(area_pieces.Fence(points=((-30.,-30.), (30.,-30.), (30.,30.), (-30.,30.)), closed=True))
        maker_terrain.make(scene, made=t)
        bpy.ops.mesh.primitive_cube_add(location=(0,0,1))
        ob = bpy.context.object
        ob[build.PROP_KIND] = "part"
        scene.camera = None
        scene.frame_set(9)
        s = scene.fresing
        s.life_omit = "crow pigeon gull geese cormorant horse"
        assert not life.after_build(scene)
        assert bpy.ops.fresing.life() == {"FINISHED"}
        assert set(s.life_kinds.split()) == {"cow","sheep"}
        marker = bpy.data.objects.new("Farm dog", None)
        scene.collection.objects.link(marker)
        marker.location = (15, 1, 0)
        assert not life.after_build(scene)
        assert "dog" in s.life_kinds and scene.frame_current == 9
        assert list(build.iter_parts(scene)) == [ob]
        display = [o for o in scene.objects if o.get("fr_life") == "display"]
        assert len(display) == 3 and all(o.get(clash.NO_CLASH) for o in display)
        def snapshot():
            return sorted((i.object.name, tuple(i.matrix_world.translation)) for i in
                          bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.object.name.startswith("Life "))
        before = snapshot()
        assert before
        path = str(tmp_path/"farm.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        scene = bpy.context.scene
        assert before == snapshot()
        assert not life.after_build(scene)
        assert before == snapshot()
        life.client(scene, True)
        assert all(o.hide_render and o.hide_viewport for o in scene.objects if o.get("fr_life") == "display")
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if own:
            fresing_render.unregister()


def test_plough_step_name():
    own = not hasattr(bpy.types.Scene, "fresing")
    if own:
        fresing_render.register()
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.frame_end = 48
        maker_terrain.make(scene, made=terrain.Terrain.new(80, 80, 1.))
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))
        ob = bpy.context.object
        ob[build.PROP_KIND] = "part"
        ob[build.PROP_NAME] = "Plough:1"
        for f, x in [(1, 0.), (48, 4.)]:
            ob.location.x = x
            ob.keyframe_insert("location", frame=f)
        scene.frame_set(9)
        scene.fresing.life_omit = "crow pigeon geese cormorant"
        assert bpy.ops.fresing.life() == {"FINISHED"}
        assert "furrow" in scene.fresing.life_kinds.split()
        assert scene.frame_current == 9
        scene.fresing.life_omit += " gull"
        life.rebuild(scene)
        assert "furrow" not in scene.fresing.life_kinds.split()
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if own:
            fresing_render.unregister()
