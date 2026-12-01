"""Study 0468: does Blender's own scene update (a joint drag step) already use several cores? The same drag with
Blender limited to 1 thread and with all threads.

    BLENDER_USER_RESOURCES=~/fr_user blender -b <ship.blend> -t <threads> --python tasks/0468/drag_threads.py -- <sheet.json>
"""
import importlib
import json
import math
import sys
import time

import addon_utils
import bpy

sheet = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
stress = importlib.import_module(mod.__name__ + ".pccheck.stress")
joints = importlib.import_module(mod.__name__ + ".blender.joints")
sc = bpy.context.scene
stress.make_joints(sc, sheet)
bpy.context.view_layer.update()
j = next(j for j in sc.fresing.joints if j.name.endswith(": Slew"))
ts = []
for k in range(25):
    t0 = time.perf_counter()
    joints.set_value(j, math.radians(2 * (k + 1)))
    bpy.context.view_layer.update()
    ts.append(time.perf_counter() - t0)
ts = ts[5:]
print("DRAGTHREADS", json.dumps({"threads": bpy.context.scene.render.threads, "system threads": __import__("os").cpu_count(),
                                 "objects": len(bpy.data.objects), "drag ms mean": round(1000 * sum(ts) / len(ts), 1),
                                 "min": round(1000 * min(ts), 1)}), flush=True)
