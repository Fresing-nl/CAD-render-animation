"""Prep 0628: the costs of core/scatter.py on this machine (best of N, ms). Run:
    ~/venv/bin/python tasks/0628_prep/measure_core.py
Writes tasks/0628_prep/data/core.json.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from fresing_render.core import scatter as S   # noqa: E402
from fresing_render.core import terrain as T   # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "data", "core.json")


def best(f, n=5):
    out = []
    for _ in range(n):
        a = time.perf_counter()
        f()
        out.append(time.perf_counter() - a)
    return round(min(out) * 1000.0, 3)


def site(size=260.0):
    """0627's measure site + four layers painted in long strokes (forest belts, bushes, rocks) on top."""
    t = T.Terrain.new(size, size)
    t.add_stamp(T.Pad(rect=(-6.0, -4.0, 6.0, 4.0)))
    t.hills()
    for i, (x, y) in enumerate([(30, 40), (-50, 20), (60, -60), (-70, -50), (10, 80), (-90, 90), (80, 10)]):
        t.paint_dab(i + 1, x, y, 12.0)
    sc = S.Scatter()
    for lid, kind in (("trees", "broadleaf"), ("pines", "conifer"), ("bushes", "bush"), ("rocks", "boulder"),
                      ("stones", "stones")):
        sc.add(t, S.Layer(lid, kind))
    h = size / 2 - 10
    for lid, r, paths in (("trees", 18.0, [[(-h, h), (h, h)], [(-h, -h), (-h, h)]]),
                          ("pines", 16.0, [[(h, -h), (h, h)]]),
                          ("bushes", 8.0, [[(-60, -12), (-30, -4), (-28, 20)], [(-22, 62), (8, 88), (36, 64)]]),
                          ("rocks", 9.0, [[(-62, 58), (-48, 68)], [(20, -80), (60, -40)]]),
                          ("stones", 6.0, [[(-40, -60), (40, -60)]])):
        for path in paths:
            st = T.Stroke(lambda x, y, p, n="s_" + lid, r=r: t.channel_dab(n, x, y, r, 1.0), r)
            for (x0, y0), (x1, y1) in zip(path, path[1:]):
                for k in range(41):
                    st.to(x0 + (x1 - x0) * k / 40, y0 + (y1 - y0) * k / 40)
    t.take_dirty()
    return t, sc


res = {"machine": "web machine, 4 cores, no graphics card; NumPy; best of 5"}
t, sc = site()
res["site_points"] = t.points
res["update_all_ms"] = best(lambda: sc.update(t), 3)
sc.update(t)
res["counts"] = {ly.id: sc.count(ly.id) for ly in sc.layers}
res["layer_points_join_ms"] = {ly.id: best(lambda: sc.layer_points(ly.id)) for ly in sc.layers}
for r in (3.0, 8.0, 25.0):
    def dab():
        t.channel_dab("s_bushes", 40.0, 40.0, r, 1.0)
        sc.update(t, t.take_dirty())
    res[f"paint_dab_and_update_r{r:g}_ms"] = best(dab)
    def shape():
        t.dab("raise", 40.0, 40.0, r, 0.01)
        sc.update(t, t.take_dirty())
    res[f"raise_dab_and_update_r{r:g}_ms"] = best(shape)
t.take_dirty()
t.channel_dab("s_bushes", 40.0, 40.0, 8.0, 1.0)
res["dab_r8_tiles"] = len(t.take_dirty())
res["one_tile_all_layers_ms"] = best(lambda: sc.update(t, [(1, 1)]))

# big counts: a forest everywhere, bushes everywhere – how many points, how long
t2, sc2 = site()
for ly in sc2.layers:
    t2.channels[ly.channel][:] = 1.0
t2.touch()
t2.take_dirty()
res["full_paint_update_all_ms"] = best(lambda: sc2.update(t2), 2)
sc2.update(t2)
res["full_paint_counts"] = {ly.id: sc2.count(ly.id) for ly in sc2.layers}

# the store: exact paint keeps the plants; paint rounded to bytes (0627a's store) moves some. Every layer painted
# everywhere (so plants stand on the ground slots' soft edges) and soft channels (a dab's falloff, not on the grid)
t3, sc3 = site()
X, Y = t3.grid(t3.whole())
for ly in sc3.layers:
    t3.channels[ly.channel][:] = (0.5 + 0.45 * np.cos(X / 23.0) * np.cos(Y / 17.0)).astype(np.float32)
t3.touch()
sc3.update(t3)
meta, arr = t3.to_data()                                   # before snapping: 0627a's live channels
n = t3.points
arr["paint"] = (T._shares_to_bytes(arr["paint"].reshape(8, n)).reshape(arr["paint"].shape) / 255.0).astype(np.float32)
for k in meta["channels"]:
    arr["c_" + k] = T.snap_channel(arr["c_" + k])
old = T.Terrain.from_data(meta, arr)
live = {ly.id: sc3.layer_points(ly.id) for ly in sc3.layers}
s_o = S.Scatter.from_data(sc3.to_data())
s_o.update(old)
diff = {}
for ly in sc3.layers:
    a = set(zip(live[ly.id]["x"].round(6), live[ly.id]["y"].round(6)))
    b = set(zip(s_o.layer_points(ly.id)["x"].round(6), s_o.layer_points(ly.id)["y"].round(6)))
    diff[ly.id] = {"of": len(a), "came_or_went": len(a ^ b)}
res["after_reopen_with_0627a_store"] = diff
txt = T.store_text(t3)
res["store_mb"] = round(len(txt) / 1e6, 3)
for ly in sc3.layers:                                     # live channels on the grid, as the channel brush keeps them
    t3.channels[ly.channel][:] = T.snap_channel(t3.channels[ly.channel])
t3.touch()
sc3.update(t3)
u = T.from_store(txt)
s_u = S.Scatter.from_data(sc3.to_data())
s_u.update(u)
res["after_reopen_changed_exact_store"] = {ly.id: int(sc3.count(ly.id) != s_u.count(ly.id) or not all(
    np.array_equal(sc3.layer_points(ly.id)[k], s_u.layer_points(ly.id)[k]) for k in ("x", "y"))) for ly in sc3.layers}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, "w"), indent=1)
print(json.dumps(res, indent=1))
