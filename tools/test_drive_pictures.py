"""The pictures of the Test drive window (task 0916a): every vehicle at its start and every ground from the air, rendered small with the
app's own look -> fresing_render/data/test_drive/<key>.png. A new vehicle: run it once with its key.

    ~/venv/bin/python tools/test_drive_pictures.py [key …] [--out folder] [--size 256] [--samples 48]"""

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("keys", nargs="*")
ap.add_argument("--out", default=os.path.join(HERE, "fresing_render", "data", "test_drive"))
ap.add_argument("--size", type=int, default=192)
ap.add_argument("--samples", type=int, default=48)
a = ap.parse_args()
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import ground_drag, test_drive as TD  # noqa: E402


def shoot(scene, eye, at, lens, path):
    cam = bpy.data.objects.new("Picture", bpy.data.cameras.new("Picture"))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_end = lens, 2000.0
    cam.matrix_world = Matrix.LocRotScale(Vector(eye), (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y"), None)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", a.samples, True
    r.resolution_x = r.resolution_y = a.size
    r.resolution_percentage = 100
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 100
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print("made", path, os.path.getsize(path))


os.makedirs(a.out, exist_ok=True)
for v in TD.vehicles():
    if a.keys and v.key not in a.keys:
        continue
    scene = TD.new(v.key, "yard")
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in ground_drag.members(scene, [TD.driven(scene)]).values() if o.type == "MESH"
           and o.visible_get() for c in o.bound_box]
    p = np.array([tuple(q) for q in pts])
    lo, hi = p.min(0), p.max(0)
    mid, far = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
    d = np.array([math.cos(math.radians(-38)), math.sin(math.radians(-38)), 0.38])
    shoot(scene, mid + d / np.linalg.norm(d) * far * 1.3, mid, 50.0, os.path.join(a.out, v.key + ".png"))
for key, (eye, at) in {"drive": ((-80.0, -128.0, 92.0), (2.0, 2.0, 0.0)), "yard": ((-46.0, -78.0, 50.0), (2.0, -4.0, 0.0))}.items():
    if a.keys and key not in a.keys:
        continue
    shoot(TD.new("trolley", key), eye, at, 33.0, os.path.join(a.out, key + ".png"))
