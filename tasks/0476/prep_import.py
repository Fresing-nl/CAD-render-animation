"""Study 0476 (copied from 0468): import an invented ship (0465's ``ship_scene.py``) into an empty project at Normal and save it.

    BLENDER_USER_RESOURCES=~/fr_user blender -b --python tasks/0468/prep.py -- <ship.step> <out.blend>

The saved project is what the owner had after his import: the parts sorted, no joint yet. ``joint_click.py`` opens it
in the real app (window, simulated clicks).
"""
import importlib
import os
import sys
import time

import addon_utils
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
STEP, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__
workspaces = importlib.import_module(P + ".blender.workspaces")
build = importlib.import_module(P + ".blender.build")

bpy.ops.wm.read_homefile(app_template="fresing_render")
workspaces.use_all(bpy.context.scene)
t0 = time.time()
res = bpy.ops.fresing.import_step(filepath=STEP, quality="normal")
t1 = time.time()
parts = sum(1 for _ in build.iter_parts(bpy.context.scene))
print(f"PREP import {res} {t1 - t0:.1f} s, {parts} parts, {len(bpy.data.objects)} objects", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"PREP saved {OUT} in {time.time() - t1:.1f} s", flush=True)
