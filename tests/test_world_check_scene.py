"""Task 1020a in Blender, beside ordinary CAD objects."""

import bpy
import pytest

import fresing_render
from fresing_render.blender import make_place, maker_site, world_check
from fresing_render.core import real_place, scatter, terrain, workshop
from fresing_render.core.world_check import Piece


def test_live_place_keeps_scene_and_follows_edits():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        with pytest.raises(ValueError):
            world_check.check(scene)
        make_place.make_now(scene, lambda: real_place.Place(44., -30., terrain.Terrain.new(100, 100),
                                                           scatter.Scatter(), workshop.rectangle(8, 8, doors=False)))
        bpy.ops.mesh.primitive_cube_add(location=(4, 4, 0))
        cube = bpy.context.object
        cube.select_set(True)
        tree = Piece("oak", "tree", (4, 4, 0), height=15)
        before = make_place.changes(scene), len(scene.objects), scene.fresing.maker.workshop
        assert [f.code for f in world_check.check(scene, pieces=[tree])] == ["roof"]
        assert before == (make_place.changes(scene), len(scene.objects), scene.fresing.maker.workshop)
        assert cube.select_get() and bpy.context.object == cube
        maker_site.move(scene, maker_site.buildings(scene)[0].id, 14., 0.)
        assert not world_check.check(scene, pieces=[tree])
    finally:
        fresing_render.unregister()
