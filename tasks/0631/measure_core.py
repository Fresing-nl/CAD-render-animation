"""Task 0631a: the costs of core/water.py on 0627's 260 m site (best of N, ms). Run from the repository:
    ~/venv/bin/python tasks/0631/measure_core.py
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from fresing_render.core import sea as S   # noqa: E402
from fresing_render.core import terrain as T   # noqa: E402
from fresing_render.core import water as W   # noqa: E402


def best(f, n=5):
    out = []
    for _ in range(n):
        a = time.perf_counter()
        f()
        out.append(time.perf_counter() - a)
    return round(min(out) * 1000.0, 2)


def site():
    t = T.Terrain.new(260, 260)
    t.add_stamp(T.Pad(rect=(-6.0, -4.0, 6.0, 4.0)))
    t.hills()
    t.dab("lower", -70.0, 60.0, 35.0, 3.0)            # a hollow for the lake
    return t


res = {}
t = site()
res["site_points"] = t.points
lk = W.Lake(seed=(-70.0, 60.0), level=float(t.height(-70.0, 60.0)) + 0.5)
res["add_lake_ms"] = best(lambda: (t.add_stamp(lk), t.remove_stamp(lk.id)), 3)
t.add_stamp(lk)
pond = W.Pond(outline=((40, 40), (60, 38), (64, 55), (45, 60)), level=float(t.height(50.0, 48.0)) - 0.3)
res["add_pond_ms"] = best(lambda: (t.add_stamp(pond), t.remove_stamp(pond.id)), 3)
t.add_stamp(pond)
pts = [(-120.0, -80.0), (-60.0, -40.0), (0.0, -60.0), (60.0, -30.0), (120.0, -50.0)]
r = W.fit_river(t, pts, width=6.0, depth=1.0)
res["fit_river_ms"] = best(lambda: W.fit_river(t, pts), 3)
res["add_river_ms"] = best(lambda: (t.add_stamp(r), t.remove_stamp(r.id)), 3)
t.add_stamp(r)
res["sync_all_ms"] = best(lambda: W.sync(t))
w = W.sync(t)
res["bodies"] = {b.id: {"wet_m2": float(b.wet.sum() * t.step ** 2), "warn": b.warnings} for b in w.bodies}


def _flood():
    low = t.h < lk.level
    seeds = np.zeros_like(low)
    i, j = t.window(*lk.seed, *lk.seed)
    seeds[i, j] = True
    return W.flood(low, seeds)


res["flood_whole_grid_ms (not used by sync)"] = best(_flood)
res["bank_height_ms"] = best(lambda: W.bank_height(t, w))
res["meshes_ms"] = {b.id: best(lambda: W.surface_mesh(t, b)) for b in w.bodies}
res["mesh_points"] = {b.id: int(W.surface_mesh(t, b)[0].shape[0]) for b in w.bodies}
c = {}
W.sync(t, c)
res["sync_cached_ms"] = best(lambda: W.sync(t, c))
res["dab_alone_ms"] = best(lambda: t.dab("raise", 100.0, 100.0, 8.0, 0.01))
res["dab_away_then_sync_ms"] = best(lambda: (t.dab("raise", 100.0, 100.0, 8.0, 0.01), W.sync(t, c)))
res["dab_in_lake_then_sync_ms"] = best(lambda: (t.dab("raise", -70.0, 60.0, 3.0, 0.001), W.sync(t, c)))
res["dab_in_pond_then_sync_ms"] = best(lambda: (t.dab("raise", 50.0, 48.0, 2.0, 0.001), W.sync(t, c)))
res["keep_first_ms"] = best(lambda: [setattr(st._keep, "seed", None) or st.keep(np.zeros(1), np.zeros(1)) for st in W._bodies(t)])
res["spill_level_ms"] = best(lambda: W.spill_level(t, -70.0, 60.0), 2)
res["shore_ms"] = best(lambda: W.shore(t, -2.0, S.Spec(hs=1.0, tp=5.5)), 2)
res["river_speed_ms"] = round(r.speed(), 3)
res["river_levels"] = [round(v, 2) for v in r.levels]
b = w.bodies[0]
spec = W.spec_of(b, lk, 4.0, 0.0, t.step)
res["lake_fetch_m"] = round(W.fetch(b, 0.0, t.step), 1)
res["lake_spec_bft4"] = {"hs": round(spec.hs, 3), "tp": round(spec.tp, 2)}
res["store_kb_with_water"] = round(len(T.store_text(t)) / 1e3, 1)
res = {k: v for k, v in res.items() if v is not None}
print(json.dumps(res, indent=1))
with open(os.path.join(os.path.dirname(__file__), "core_numbers.json"), "w") as f:
    json.dump(res, f, indent=1)
