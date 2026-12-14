"""Prep 0579d: the cost of finding a step's screen on a big file (25,000 / 100,000 invented part objects sharing a few
meshes, bpy module, the web machine). ~/venv/bin/python tasks/0579d_prep/measure_lookup.py"""
import json
import os
import sys
import tempfile
import time

import bpy
import addon_utils

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import build, ops_import, screens  # noqa: E402

ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")
res = {}
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_decals_a.step"), quality="draft")
sc = bpy.context.scene
p = next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")
key = screens.add(p, 5, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO).key
meshes = [bpy.data.meshes.new(f"m{i}") for i in range(50)]
coll = bpy.data.collections.new("many")
sc.collection.children.link(coll)
made = 0
for target in (25000, 100000):
    while made < target:
        ob = bpy.data.objects.new(f"p{made}", meshes[made % 50])
        ob[build.PROP_KIND] = "part"
        coll.objects.link(ob)
        made += 1
    t = time.perf_counter()
    for _ in range(5):
        screens.all_screens()
    a = (time.perf_counter() - t) / 5 * 1000
    t = time.perf_counter()
    for _ in range(5):
        screens.find(key)
    f = (time.perf_counter() - t) / 5 * 1000
    res[f"{target} objects"] = {"all_screens_ms": round(a, 1), "find_ms": round(f, 2)}
    print(res)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "numbers_lookup.json"), "w"), indent=1)

# the step's own lookup (the Screens panel's cached rows)
from fresing_render.blender import screen_step  # noqa: E402
a = sc.fresing.animations.add()
b = a.blocks.add()
b.kind, b.scr_key = "SCREEN", key
screen_step.label(b)
t = time.perf_counter()
for _ in range(50):
    screen_step.label(b)
res["step label, 100000 objects (kept map)"] = {"ms": round((time.perf_counter() - t) / 50 * 1000, 3)}
print(res)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "numbers_lookup.json"), "w"), indent=1)
