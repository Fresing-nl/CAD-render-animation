"""Blender Python, film.py WORK fish|animals|pile|cable [all]. Metres, generic geometry only."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.blender import life
from fresing_render.core import life as L
from fresing_render.core.life_marine import Habitat

work, shot = Path(sys.argv[1]).resolve(), sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 8
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 2
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
sc.render.fps, sc.frame_end = 24, 240
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 94
sc.world = bpy.data.worlds.new("Water")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.017, .085, .092, 1.)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = .34


def aim(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat('-Z', 'Y').to_euler()


def camera(eye, target, lens):
    bpy.ops.object.camera_add(location=eye)
    sc.camera = bpy.context.object
    sc.camera.data.lens = lens
    aim(sc.camera, target)


def sun():
    bpy.ops.object.light_add(type="SUN", location=(2, -3, 5))
    ob = bpy.context.object
    ob.data.energy, ob.data.angle = 4., .35
    ob.data.color = (.76, .94, 1)
    aim(ob, (0, 0, 0))
    bpy.ops.object.light_add(type="SUN", location=(-1, 1, 3))
    ob = bpy.context.object
    ob.data.energy, ob.data.angle = 1.8, .26
    ob.data.color = (.48, .9, 1)
    aim(ob, (0, 0, 0))


def render(name, frame=1):
    sc.frame_set(frame)
    sc.render.filepath = str(work/(name+".jpg"))
    bpy.ops.render.render(write_still=True)


def plate(rows):
    camera((0, -1.65, 0), (0, 0, 0), 41)
    for key, x, z, scale, roll in rows:
        kind = L.kinds()[key]
        track = L.Track(np.array([[x, 0, z]]), np.array([[roll, 0, .07]]), np.array([4]), scale)
        life.draw(sc, [L.Batch(kind, False, [track])])
    render(shot)


sun()
if shot == "fish":
    plate([("mackerel", -.31, .245, 1.45, .05), ("pouting", .31, .21, 1.52, .03),
           ("cod", -.31, -.012, 1., 0), ("sprat", .31, -.008, 1.95, .04),
           ("wrasse", -.31, -.248, 1.27, .02), ("plaice", .31, -.235, 1.19, 1.48)])
