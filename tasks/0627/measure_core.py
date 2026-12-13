"""Task 0627a: the costs of core/terrain.py on this machine (best of N, milliseconds). Run:
    ~/venv/bin/python tasks/0627/measure_core.py
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from fresing_render.core import terrain as T   # noqa: E402


def best(f, n=7):
    out = []
    for _ in range(n):
        a = time.perf_counter()
        f()
        out.append(time.perf_counter() - a)
    return min(out) * 1000.0


def site():
    t = T.Terrain.new(260, 260)
    t.add_stamp(T.Pad(rect=(-6.0, -4.0, 6.0, 4.0)))
    t.hills()
    for i, (x, y) in enumerate([(30, 40), (-50, 20), (60, -60), (-70, -50), (10, 80), (-90, 90), (80, 10)]):
        t.paint_dab(i + 1, x, y, 12.0)
    s = T.Stroke(lambda x, y, p: t.dab("raise", x, y, 8.0, 0.3), 8.0)
    for x in range(-100, 100, 7):
        s.to(float(x), 0.3 * x)
    return t


res = {"site_points": None}
res["make_260m_site"] = best(site, 3)
t = site()
res["site_points"] = t.points
for r in (3.0, 8.0, 25.0):
    res[f"dab_raise_r{r:g}"] = best(lambda: t.dab("raise", 40.0, 40.0, r, 0.01))
    res[f"dab_smooth_r{r:g}"] = best(lambda: t.dab("smooth", 40.0, 40.0, r, 0.5))
    res[f"dab_paint_r{r:g}"] = best(lambda: t.paint_dab(2, 40.0, 40.0, r))
rng = np.random.default_rng(1)
X = rng.uniform(-120, 120, 1_000_000)
Y = rng.uniform(-120, 120, 1_000_000)
res["height_1M"] = best(lambda: t.height(X, Y), 5)
res["height_fine_1M"] = best(lambda: t.height_fine(X, Y), 5)
res["ray_slanted"] = best(lambda: t.ray((-130.0, -120.0, 60.0), (1.0, 0.9, -0.4)))
res["ray_down"] = best(lambda: t.ray((40.0, 40.0, 200.0), (0.0, 0.0, -1.0)))
t.take_dirty()
t.dab("raise", 40.0, 40.0, 8.0, 0.01)
tiles = t.take_dirty()
res["dab_r8_tiles"] = len(tiles)
res["map_window_dab_r8"] = best(lambda: [T.map_window(t, t.tile_window(*k)) for k in tiles])
res["map_whole"] = best(lambda: T.map_picture(t), 3)
res["tile_arrays_one"] = best(lambda: t.tile_arrays(0, 0))
res["store_text"] = best(lambda: T.store_text(t), 3)
txt = T.store_text(t)
res["store_mb"] = len(txt) / 1e6
res["from_store"] = best(lambda: T.from_store(txt), 3)
res = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items()}
print(json.dumps(res, indent=1))
