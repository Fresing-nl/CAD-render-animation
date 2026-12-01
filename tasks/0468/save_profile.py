"""Study 0468: where a Save's time goes on the big ship (Python handlers vs Blender's own writing).

    BLENDER_USER_RESOURCES=~/fr_user blender -b <ship.blend> --python tasks/0468/save_profile.py -- <out dir>
"""
import cProfile
import io
import json
import os
import pstats
import sys
import time

import addon_utils
import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
res = {"objects": len(bpy.data.objects)}
HT = {}
for lst_name in ("save_pre", "save_post", "save_post_fail"):
    lst = getattr(bpy.app.handlers, lst_name, None)
    if lst is None:
        continue
    for i, fn in enumerate(list(lst)):
        name = f"{lst_name}:{getattr(fn, '__module__', '?')}.{getattr(fn, '__name__', '?')}"

        def w(*a, _fn=fn, _name=name):
            t0 = time.perf_counter()
            try:
                return _fn(*a)
            finally:
                HT[_name] = HT.get(_name, 0.0) + time.perf_counter() - t0
        lst[i] = bpy.app.handlers.persistent(w)
for k, kw in (("copy, compressed as set", {"copy": True}), ("copy, not compressed", {"copy": True, "compress": False})):
    path = os.path.join(OUT, "save_test.blend")
    HT.clear()
    pr = cProfile.Profile()
    t0 = time.perf_counter()
    pr.enable()
    bpy.ops.wm.save_as_mainfile(filepath=path, **kw)
    pr.disable()
    t = time.perf_counter() - t0
    py = pstats.Stats(pr).total_tt
    res[k] = {"s": round(t, 2), "python s": round(py, 2), "handlers s": {a: round(b, 3) for a, b in HT.items() if b > 0.005},
              "MB": round(os.path.getsize(path) / 1e6, 1)}
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(25)
    with open(os.path.join(OUT, f"save_{len(res)}.prof.txt"), "w") as fh:
        fh.write(s.getvalue())
res["use_file_compression"] = bpy.context.preferences.filepaths.use_file_compression
print("SAVEPROF", json.dumps(res), flush=True)
with open(os.path.join(OUT, "save_profile.json"), "w") as fh:
    json.dump(res, fh, indent=1)
