"""Prep 0532d probe 2 (n6): the lay line in the open sea with the cut-away placed by the cable; three cameras; how
much of the hanging cable and the touch-down each sees today and with the fitted box (cutaway_fit.py); what a box
change costs (the sea built again), Simple and Detailed.   ~/venv/bin/python tasks/0532d_prep/probe_cutaway.py"""
import os, sys, json, time, tempfile
import numpy as np
import bpy, addon_utils
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import fresing_render
from fresing_render.blender import paths, paths_sea, surroundings
import cutaway_fit as CF
OUT = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
s = sc.fresing
s.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
s.background, s.env_detail, s.sea_state = "SEA", os.environ.get("DETAIL", "SIMPLE"), "CALM"
s.water_level, s.sea_depth, s.sea_clarity = 2.0, 20.0, 15.0
bpy.context.view_layer.update()
made = paths.set_up_lay_line(sc, sea=True)
it = paths.find(sc, made["cable"])
s.sea_cut_auto = True
s.sea_cutaway = True
t = time.perf_counter(); surroundings.ensure(sc, s); OUT["first_ensure_s"] = round(time.perf_counter() - t, 2)
wl = paths_sea.waterline(sc)
box = surroundings.sea_cut_box(sc)
OUT["waterline"], OUT["box_today"] = wl, box
sc.frame_set(sc.frame_start)
line = paths.shape_now(sc, it)
T, tdp = paths_sea.tdp_world(sc, it)
u = np.array(it.sea_dir, float); u[2] = 0; u /= np.linalg.norm(u)
side = np.cross([0, 0, 1.0], u)
under = line[line[:, 2] < wl]
# what must be seen: the hanging cable and 5 m of the laid cable beyond the touch-down
after = tdp + u * np.linspace(0.0, 5.0, 6)[:, None]
need = np.vstack([under, after])
mid = 0.5 * (T + tdp)
cams = {"view_matrix (tour, PC check)": np.array(paths_sea.view_matrix(sc, it).translation),
        "side 40 m, 15 m up": mid + side * 40.0 + np.array([0, 0, 15.0 - mid[2]]),
        "aft-side 25/25 m, 8 m up": tdp + u * 25.0 + side * 25.0 + np.array([0, 0, 8.0 - tdp[2]]),
        "other side 30 m, 20 m up": mid - side * 30.0 + np.array([0, 0, 20.0 - mid[2]]),
        "almost at the water: 60 m, 2 m up": mid + side * 60.0 + np.array([0, 0, wl + 2.0 - mid[2]])}
OUT["cams"] = {}
for k, c in cams.items():
    one = CF.fit(box, [c], need, wl)
    OUT["cams"][k] = {"at": [round(float(x), 1) for x in c],
                      "today": round(float(CF.seen(box, c, need, wl).mean()), 3),
                      "tdp_today": bool(CF.seen(box, c, [tdp], wl)[0]),
                      "fitted": round(float(CF.seen(one, c, need, wl).mean()), 3),
                      "box": {k2: (round(v, 1) if isinstance(v, float) else [round(x, 2) for x in v]) for k2, v in one.items()}}
allfit = CF.fit(box, list(cams.values())[:4], need, wl)
OUT["box_for_four"] = allfit
# what a changed box costs: the box the cable asks for is moved by 1 m, the sea is built again
times = []
for k in range(3):
    v = list(it[paths_sea.BOX]); v[0] += 0.5 * (1 if k % 2 == 0 else -1); it[paths_sea.BOX] = v
    t = time.perf_counter(); surroundings.ensure(sc, s); times.append(round(time.perf_counter() - t, 3))
OUT["box_change_ensure_s"] = times
t = time.perf_counter(); surroundings.ensure(sc, s); OUT["unchanged_ensure_s"] = round(time.perf_counter() - t, 4)
OUT["detail"] = s.env_detail
print("RESULT " + json.dumps(OUT))
