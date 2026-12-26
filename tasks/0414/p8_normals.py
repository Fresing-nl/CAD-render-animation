"""0414 point 8 (0096): the exact normals of the milled cut cost +33 ms on 0029's model (28,000 triangles: 81 -> 114 ms).
Today's number: the toolpath test model made and built as tests/test_toolmarks_done.py does, at the last frame,
``machining.refresh`` with the quick and the exact normals, and ``cut_normals.corner_normals`` alone.

    cd <checkout of the tag> && PYTHONPATH=. ~/venv/bin/python <this file> <scratch folder>
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.getcwd(), "tests"))
import test_toolmarks_done as T  # noqa: E402  (its fresh() registers the app)
from fresing_render.blender import machining  # noqa: E402
from fresing_render.core import cut_normals  # noqa: E402

import fresing_render  # noqa: E402
fresing_render.register()
folder = sys.argv[1] if len(sys.argv) > 1 else "/tmp/p8"
os.makedirs(folder, exist_ok=True)
OLD = sys.argv[2] if len(sys.argv) > 2 else ""    # optional: an older core/cut_normals.py to time on the same mesh
old = None
if OLD:
    import importlib.util
    spec = importlib.util.spec_from_file_location("cn_old", OLD)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
for detail in (("FAST",) if OLD else ("FAST", "NORMAL")):
    sc = T.build_toolpath(folder)
    if detail != "FAST":
        machining.settings(sc).detail = detail
        machining.update_if_needed(sc)
    sc.frame_set(sc.frame_end)
    me = machining.settings(sc).workpiece.data
    machining.refresh(sc, force=True)
    n = len(me.polygons)
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    v, t = v.reshape(-1, 3).astype(np.float64), t.reshape(-1, 3)
    times = {}
    for quick in (True, False):
        best = 1e9
        for _ in range(5):
            t0 = time.perf_counter()
            machining.refresh(sc, force=True, quick=quick)
            best = min(best, time.perf_counter() - t0)
        times["quick" if quick else "exact"] = best * 1000
    best = 1e9
    for _ in range(5):
        t0 = time.perf_counter()
        cut_normals.corner_normals(v, t)
        best = min(best, time.perf_counter() - t0)
    if old is not None:
        ob_ = 1e9
        for _ in range(5):
            t0 = time.perf_counter()
            old.corner_normals(v, t)
            ob_ = min(ob_, time.perf_counter() - t0)
        print(f"[p8] the older cut_normals.py on the same mesh: {ob_ * 1000:.0f} ms")
    print(f"[p8] detail {detail}: {len(t)} triangles; refresh quick {times['quick']:.0f} ms, exact {times['exact']:.0f} ms "
          f"(+{times['exact'] - times['quick']:.0f} ms); corner_normals alone {best * 1000:.0f} ms")
