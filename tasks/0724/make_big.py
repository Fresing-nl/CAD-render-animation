"""Task 0724: the 25,000-part invented ship (the PC check's own maker) as a project with joints and an animation.
    blender --background --app-template fresing_render --python make_big.py -- <folder> [size]"""
import importlib
import json
import os
import sys
import time

import addon_utils
import bpy

a = sys.argv[sys.argv.index("--") + 1:]
folder, size = a[0], (a[1] if len(a) > 1 else "25k")
os.makedirs(folder, exist_ok=True)
P = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
S = importlib.import_module(P + ".pccheck.stress")
step = os.path.join(folder, "ship.step")
t = time.time()
if not os.path.isfile(step):
    S.make_model(step, size=size)
print("STEP", round(time.time() - t), flush=True)
importlib.import_module(P + ".blender.workspaces").use_all(bpy.context.scene)
print(bpy.ops.fresing.import_step(filepath=step, quality="draft"))
sc = bpy.context.scene
print("parts", sum(1 for o in sc.objects if o.get("fr_name")), round(time.time() - t), flush=True)
sheet = json.load(open(os.path.join(folder, "ship.joints.json"), encoding="utf-8"))
print("joints", S.make_joints(sc, sheet))
S._animation(sc, 4.0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "Big ship.blend"))
print("BIG DONE", round(time.time() - t), flush=True)
