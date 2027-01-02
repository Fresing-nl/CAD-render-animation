"""PYTHONPATH=.:tools ~/venv/bin/python tasks/1050/b/tile.py OUT
Show a working tile in Cycles for the report. The temporary meshes are normally viewport-only.
"""
import sys
from pathlib import Path

import bpy
import building_picture as P

from fresing_render.blender import building_town as town
from fresing_render.core import building_rows as rows


def show(folder):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.frame_end = 1
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.max_bounces = 4, 3
    r.resolution_x, r.resolution_y, r.resolution_percentage = 880, 440, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (.48, .57, .72)
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.48, .65, .92, 1)
    light = bpy.data.lights.new("Sun", "SUN")
    light.angle, light.energy = .06, 3.8
    sun = bpy.data.objects.new("Sun", light)
    sun.rotation_euler = (.87, -.53, .05)
    sc.collection.objects.link(sun)
    P.ground(sc, 6, 2)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location.z = -20
    bs = rows.row(1055, "row", "nl_thirties", 10, varied=True, at=(0, 9))
    for b in bs:
        b.plot["front"] = 4.
    assert not town.make(sc, bs)
    coll, = town.towns(sc)
    town.work_tile(coll, "0,0")
    assert len(coll.objects) == 10
    for ob in coll.objects:
        assert ob.hide_render and ob.is_runtime_data
        ob.hide_render = False  # only in this disposable illustration
    from mathutils import Vector
    cam.location = (7, -13, 9)
    cam.data.lens = 28
    cam.rotation_euler = (Vector((21, 9, 3))-cam.location).to_track_quat("-Z", "Y").to_euler()
    P.render(sc, str(folder / "tile.jpg"))


if __name__ == "__main__":
    show(Path(sys.argv[1]).resolve())
