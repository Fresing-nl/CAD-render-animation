"""Task 0686: a ship project for the probes – import the STEP at Normal, the maker's joints from its sheet, saved.

    ~/venv/bin/python tasks/0686/prep_ship.py <ship.step> <out.blend>
"""
import json
import os
import sys
import time

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402

step, blend = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
bpy.ops.wm.read_homefile(use_empty=True)
fresing_render.register()
from fresing_render.blender import workspaces  # noqa: E402
from fresing_render.pccheck import stress  # noqa: E402

sc = bpy.context.scene
workspaces.use_all(sc)
t0 = time.time()
assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
t1 = time.time()
sheet = json.load(open(os.path.splitext(step)[0] + ".joints.json"))
n = stress.make_joints(sc, sheet)
bpy.context.view_layer.update()
t2 = time.time()
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(json.dumps({"import s": round(t1 - t0, 1), "joints": n, "joints s": round(t2 - t1, 1), "objects": len(sc.objects)}))
