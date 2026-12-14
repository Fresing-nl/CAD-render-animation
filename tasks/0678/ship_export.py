"""Task 0678: the invented 25k-part ship of PC check Stress (``pccheck/stress_ship.py --size 25k``) imported at Normal
and exported as a 3D page with the export's defaults; times, sizes, peak memory.

    ~/venv/bin/python tasks/0678/ship_export.py <ship.step> <out folder> [draft|normal]
"""
import json
import os
import resource
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, web3d, workspaces  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402

STEP, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
Q = sys.argv[3] if len(sys.argv) > 3 else "normal"
os.makedirs(OUT, exist_ok=True)


def peak_mb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
workspaces.use_all(bpy.context.scene)
rep = {"step": STEP, "quality": Q}
t0 = time.time()
res = bpy.ops.fresing.import_step(filepath=STEP, quality=Q)
rep["import_s"] = round(time.time() - t0, 1)
scene = bpy.context.scene
parts = list(build.iter_parts(scene))
rep["parts"] = len(parts)
rep["peak_after_import_mb"] = peak_mb()
w = scene.fresing.web3d
rep["defaults"] = {k: getattr(w, k) for k in ("texture_size", "hide_names", "light", "env_mode") if hasattr(w, k)}
t1 = time.time()
out = web3d.export(scene, os.path.join(OUT, f"ship_{Q}.glb"), size=int(w.texture_size), light=w.light,
                   animation=False, page=True)
rep["export_s"] = round(time.time() - t1, 1)
rep["peak_mb"] = peak_mb()
rep["result"] = {k: v for k, v in out.items() if isinstance(v, (int, float, str, bool))}
print(json.dumps(rep, indent=1))
json.dump(rep, open(os.path.join(OUT, f"ship_{Q}.json"), "w"), indent=1)
