"""Study 0465: a picture of a ship STEP (Draft import, Workbench), for the contact sheet.

    xvfb-run -a <blender> --background --python tasks/0465/picture.py -- <step> <out.png> [<label>]
"""
import math
import os
import sys

import addon_utils
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
STEP, OUT = argv[0], argv[1]
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
bpy.ops.wm.read_homefile(use_empty=True)
res = bpy.ops.fresing.import_step(filepath=STEP, quality="draft")
sc = bpy.context.scene
import importlib
build = importlib.import_module(mod.__name__ + ".blender.build")
obs = list(build.iter_parts(sc))
lo = Vector((1e9, 1e9, 1e9))
hi = -lo
for o in obs:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, p))
        hi = Vector(map(max, hi, p))
centre = (lo + hi) / 2
size = (hi - lo).length
cam_data = bpy.data.cameras.new("Sheet")
cam_data.lens = 35
cam = bpy.data.objects.new("Sheet", cam_data)
sc.collection.objects.link(cam)
VIEW = argv[2] if len(argv) > 2 else "iso"
d = {"iso": Vector((-0.75, -0.95, 0.55)), "side": Vector((0, -1, 0.02)), "top": Vector((0, -0.001, 1)),
     "front": Vector((1, -0.25, 0.15))}[VIEW].normalized()
cam.location = centre + d * size * (0.95 if VIEW == "iso" else 1.25)
cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
r = sc.render
r.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1200, 700, 100
r.film_transparent = False
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print("PICTURE", OUT, len(obs), "parts", len(sc.objects), "objects", len(bpy.data.meshes), "meshes")
