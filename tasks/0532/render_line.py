"""Study 0532: pictures of the invented lay line as ONE cable (route A), Cycles on the processor, 2560 x 1440.

    ~/venv/bin/python tasks/0532/render_line.py <lay_line.step> <out folder> [samples] [only view names, comma]

The sea (Calm, simple), the cut-away under the water, light look Product; the line set up by lay_set_up.set_up, built,
shown at its middle frame. Views: overview (the tour's sea view of the cable), reel (the rope coming off the reel and
the tensioner behind), tensioner, stern (chute and the cable over the stern into the water), touchdown.
"""
import json
import os
import sys
import time

import bpy
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import paths, paths_sea, tour  # noqa: E402
import lay_set_up as L  # noqa: E402

step, out = sys.argv[1], sys.argv[2]
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 32
only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
s = sc.fresing
s.out_folder = out
assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
tour._look("PRODUCT")
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
s.water_level = 2.0
s.sea_depth, s.sea_clarity = 20.0, 25.0
L.update()
made = L.set_up(sc, route="one")
s.sea_cut_auto = True
s.sea_cutaway = True
L.update()
tour.add_lay_label(sc, paths.find(sc, made["cables"][0]))
b = L.build_lay(sc)
mid = (sc.frame_start + sc.frame_end) // 2
sc.frame_set(mid)
it = paths.find(sc, made["cables"][0])


def look_at(loc, target, lens):
    cam_data = bpy.data.cameras.new("study cam")
    cam = bpy.data.objects.new("study cam", cam_data)
    sc.collection.objects.link(cam)
    d = Vector(target) - Vector(loc)
    cam.matrix_world = Matrix.Translation(Vector(loc)) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam_data.lens = lens
    cam_data.clip_end = 1000.0
    return cam


views = {
    "overview": None,
    "reel": ((10.0, 9.0, 8.5), (16.0, 0.0, 5.0), 40.0),
    "tensioner": ((8.2, 4.6, 6.2), (11.0, 0.0, 4.5), 45.0),
    "stern": ((-6.0, 8.0, 6.0), (0.5, 0.0, 2.5), 32.0),
    "touchdown": ((-14.0, 26.0, -8.0), (-24.0, 0.0, -17.0), 35.0),
}
r = sc.render
r.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 2560, 1440, 100
r.image_settings.file_format = "PNG"
times = {}
for name, v in views.items():
    if only and name not in only:
        continue
    if v is None:
        cam = look_at((0, 0, 0), (1, 0, 0), 22.0)
        cam.matrix_world = paths_sea.view_matrix(sc, it)
    else:
        cam = look_at(*v)
    sc.camera = cam
    r.filepath = os.path.join(out, f"lay_{name}.png")
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    times[name] = round(time.perf_counter() - t0, 1)
    print("rendered", name, times[name], "s", flush=True)
with open(os.path.join(out, "render_times.json"), "w") as f:
    json.dump({"times_s": times, "samples": samples, "frame": mid, "build": b, "notes": made["notes"]}, f, indent=1)
