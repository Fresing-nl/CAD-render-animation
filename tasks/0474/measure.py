"""Task 0474: the clash check on a saved, built project: time, peak memory, rows (JSON), optionally a profile.

    ~/venv/bin/python tasks/0474/measure.py <built.blend> <out.json> [--profile] [--helpers N]
"""
import json
import os
import resource
import sys
import time

REPO = os.environ.get("REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)
import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

BLEND, OUT = sys.argv[1], sys.argv[2]
if "--helpers" in sys.argv:
    os.environ["FRESING_CLASH_HELPERS"] = sys.argv[sys.argv.index("--helpers") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import clash  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
t0 = time.perf_counter()
if "--profile" in sys.argv:
    import cProfile
    import pstats
    pr = cProfile.Profile()
    pr.enable()
    run = clash.check(sc, store=False)
    pr.disable()
    pstats.Stats(pr).sort_stats("cumulative").print_stats(45)
else:
    run = clash.check(sc, store=False)
secs = time.perf_counter() - t0
kids = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
rows = [(r.kind, r.a, r.b, r.frame_from, r.frame_to, round(r.t_deep, 6), round(r.depth, 9)) for r in run.rows]
mrows = [(r.kind, r.a, r.b, r.frame_from, round(r.depth, 9)) for r in run.model_rows]
res = {"seconds": round(secs, 1), "stats": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in run.stats.items()},
       "peak_mb_before": round(before), "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024),
       "helper_peak_mb": round(kids), "rows": rows, "model_rows": mrows}
with open(OUT, "w") as fh:
    json.dump(res, fh, indent=0)
print("MEASURE", json.dumps({k: v for k, v in res.items() if "rows" not in k}), len(rows), "rows", len(mrows), "model")
