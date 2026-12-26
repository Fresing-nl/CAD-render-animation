"""Task 0480j: what unscrewing costs on the stress model's transformer (Blender as a Python module, no window).

    ~/venv/bin/python tasks/0480j/measure.py "<Fresing stress topside.step>"

Imports it at Draft (kept as .blend next to it), makes a realistic take-apart of the first "TRANSFORMER 66/33 kV 120
MVA", then times the plan with and without Unscrew fasteners and the slider (``show``) at several shares. Numbers only.
"""
import json
import os
import sys
import time

import bpy  # noqa: I001
import addon_utils

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402

path = sys.argv[-1]
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import xviews  # noqa: E402

blend = os.path.splitext(path)[0] + ".blend"
if os.path.exists(blend):
    bpy.ops.wm.open_mainfile(filepath=blend)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    bpy.context.scene.fresing.out_folder = os.path.dirname(os.path.abspath(path))
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    bpy.ops.wm.save_as_mainfile(filepath=blend)
sc = bpy.context.scene
mdl = xviews.model(sc)
tr = next(o for o in mdl.by_uid.values() if o.get("fr_name") == "TRANSFORMER 66/33 kV 120 MVA")
v = sc.fresing.exploded_views.add()
v.name, v.target, v.kind = "Measure", xviews.uid_of(tr), "REALISTIC"
xviews._S["quiet"] = True
sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
xviews._S["quiet"] = False
res = {"objects": len(sc.objects)}
t = time.perf_counter()
xviews.explode(sc, v)
res["explode_s"] = round(time.perf_counter() - t, 2)
res["pieces"] = len(xviews._S["plan"])
sp = xviews._S["spins"]
res["turning"] = len(sp)
res["turning_names"] = sorted({xviews.name_of(mdl.by_uid[u]) for u in sp})[:8]
res["capped"] = sum(1 for s in sp.values() if s[2].capped)
for mode in ("ON", "OFF"):
    v.unscrew_mode = mode
    xviews._THREADS.clear()
    t = time.perf_counter()
    xviews.spins_of(xviews._S["plan"], v, mdl.by_uid)
    res[f"spins_s_{mode}"] = round(time.perf_counter() - t, 4)
    xviews._S["plan"] = None
    times = []
    for s in (0.1, 0.3, 0.5, 0.7, 0.9):
        t = time.perf_counter()
        xviews.show(sc, s)
        times.append(time.perf_counter() - t)
    res[f"show_ms_{mode}"] = round(1000 * sum(times[1:]) / 4, 1)
print(json.dumps(res, indent=1))
