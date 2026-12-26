"""Task 0474: the stress model (11k parts, pccheck/stress.py) made, imported at Normal, joints + the 10 s Stress
animation built, saved.   ~/venv/bin/python tasks/0474/prep_stress.py <work dir> [--small]"""
import json
import os
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)
import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

WORK = os.path.abspath(sys.argv[1])
SMALL = "--small" in sys.argv
os.makedirs(WORK, exist_ok=True)
if SMALL:
    os.environ["FRESING_PCCHECK_STRESS_SMALL"] = "1"
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, workspaces  # noqa: E402
from fresing_render.pccheck import stress  # noqa: E402

step = os.path.join(WORK, "stress_topside.step")
t0 = time.time()
if not os.path.isfile(step):
    print("make", stress.make_model(step), flush=True)
print("model", round(time.time() - t0, 1), flush=True)
bpy.ops.wm.read_homefile(use_empty=True)
workspaces.use_all(bpy.context.scene)
t0 = time.time()
print(bpy.ops.fresing.import_step(filepath=step, quality="normal"), round(time.time() - t0, 1), flush=True)
sc = bpy.context.scene
with open(os.path.splitext(step)[0] + ".joints.json", encoding="utf-8") as fh:
    n = stress.make_joints(sc, json.load(fh))
a = stress._animation(sc, 2.0 if SMALL else 10.0)
frames = animation.bake(sc, a)["frames"]
print("joints", n, "frames", frames, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "built.blend"))
print("saved", flush=True)
