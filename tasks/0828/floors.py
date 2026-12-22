"""Study 0828: one picture of a sea floor with the public sea cable test model (test_sea.step) on it, and its render time.

    ~/venv/bin/python tasks/0828/floors.py <floor> <depth m> <clarity m> <close|wide> <width px> <samples> <out.png> [shuffle]

Runs on the prototype's branch only (claude/eloquent-lovelace-awxu5t).
floor: PLAIN, one of 0805's five, or GULF_10 / GULF_40 / BALTIC_10 / BALTIC_40 (the prototype's water, light and things)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
os.environ.setdefault("FRESING_NO_USAGE", "1")
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

kind, depth, clarity, view, wide, samples, out = sys.argv[1:8]
shuffle = int(sys.argv[8]) if len(sys.argv) > 8 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import cameras, ocean_floor, paths, paths_sea, render, workspaces, world  # noqa: E402
from fresing_render.pccheck import checks, runner  # noqa: E402,F401

ocean_floor.region(kind)
scene = bpy.context.scene
workspaces.use_all(scene)
bpy.ops.fresing.import_step("EXEC_DEFAULT", filepath=os.path.join(os.path.dirname(fresing_render.__file__), "data", "test_sea.step"))
s = scene.fresing
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
s.water_level, s.sea_depth, s.sea_clarity = 2.0, float(depth), float(clarity)
made = paths_sea.set_up_test_model(scene)
item = paths.find(scene, made["cable"])
item.sea_depth = float(depth)
item.sea_layback = {10.0: 15.0, 15.0: 20.0}.get(float(depth), 0.9 * float(depth))
s.sea_cut_auto = s.sea_cutaway = True
if kind != "PLAIN":
    s.sea_floor_kind, s.sea_floor_shuffle = kind, shuffle
    s.sea_floor = True
world.apply(scene, s)
bpy.context.view_layer.update()
T, tdp = paths_sea.tdp_world(scene, item)
u = np.array(item.sea_dir, float)
u[2] = 0
u /= np.linalg.norm(u)
side = np.array((-u[1], u[0], 0.0))
z = np.array((0, 0, 1.0))
print("horn", T, "touch-down", tdp, "along", u)
where = {"close": (tdp + u * 6.4 - side * 2.9 + z * 1.55, tdp + u * 2.4 + side * 0.9 - z * 0.1, 28.0),
         "wide": (tdp + u * 13.5 - side * 6.5 + z * 5.0, tdp + u * 1.5 + side * 1.0 + z * 0.0, 26.0)}[view]
cam = cameras.add_camera(scene, "ISO")
cam.matrix_world = Matrix.Translation(Vector(where[0])) @ Vector(where[1] - where[0]).to_track_quat("-Z", "Y").to_matrix().to_4x4()
cam.data.lens = where[2]
scene.camera = cam
r = scene.render
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", int(wide), int(int(wide) * 9 / 16), 100
scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", int(samples), True
scene.cycles.use_adaptive_sampling = False
r.image_settings.file_format, r.filepath = "PNG", os.path.abspath(out)
t = time.time()
bpy.ops.render.render(write_still=True)
print(f"RENDER {kind} {depth} m {view} {wide} px {samples} samples: {time.time() - t:.1f} s")
sys.stdout.flush()
os._exit(0)
