"""Study 0532: the cost of one continuous lay cable inside a big project (0315's stress model, 0465's ship).

    ~/venv/bin/python tasks/0532/run_big.py <big.step> <lay_line.step> <out folder> <label> [one|two]

1. import the big model (Draft) – a project of N parts; measure a playback of 50 frames with no cable (the floor);
2. import the lay line as a second model (it lands at its own CAD place) and set it up (lay_set_up.set_up, route one or
   two): time to draw the cable, the sea end, the tracks;
3. Build "Lay" (10 s, 251 frames) and play it: ms per frame;
   RUN_BIG_PROFILE=1: also a control playback (one keyed empty, no cable) and profiles of the set-up, of Build and of the setting;
4. a live re-solve, three ways: a setting (the cable's layback), a pose (the cable joint moved 1 m, then the view
   updated – the live handler), and the cable's diameter; each timed, the pose one also profiled (top 25 by
   cumulative time) so we see what grows with the project.
Writes <out>/<label>_<route>.json and <label>_<route>_profile.txt.
"""
import cProfile
import io
import json
import os
import pstats
import resource
import sys
import time

import bpy
import addon_utils

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, paths  # noqa: E402
import lay_set_up as L  # noqa: E402

big, lay, out, label = sys.argv[1:5]
route = sys.argv[5] if len(sys.argv) > 5 else "one"
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = out
res = {"label": label, "route": route}


def peak_mb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 0)


t0 = time.perf_counter()
assert bpy.ops.fresing.import_step(filepath=big, quality="draft") == {"FINISHED"}
res["import_big_s"] = round(time.perf_counter() - t0, 1)
res["objects_big"] = len(sc.objects)
res["parts_big"] = sum(1 for o in sc.objects if o.type == "MESH")
sc.frame_start, sc.frame_end = 1, 50
res["play_without_ms"] = round(L.playback_ms(sc), 2)
PROFILE = os.environ.get("RUN_BIG_PROFILE") == "1"
if PROFILE:                 # control: one keyed empty, no cable – Blender's own cost of a frame change in this project
    e = bpy.data.objects.new("control empty", None)
    sc.collection.objects.link(e)
    for f in (1, 50):
        e.location.x = f * 0.01
        e.keyframe_insert("location", index=0, frame=f)
    res["play_control_ms"] = round(L.playback_ms(sc), 2)
    bpy.data.objects.remove(e)


def _profile(pr, name):
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(40)
    with open(os.path.join(out, f"{label}_{route}_{name}_profile.txt"), "w") as f:
        f.write(s.getvalue())


roots_before = set(o.name for o in sc.objects if o.parent is None)
t0 = time.perf_counter()
assert bpy.ops.fresing.import_step(filepath=lay, quality="draft") == {"FINISHED"}
res["import_lay_s"] = round(time.perf_counter() - t0, 1)
root = next(o for o in sc.objects if o.parent is None and o.name not in roots_before and o.get(build.PROP_NAME) == "LAY LINE")
shift = float(os.environ.get("RUN_BIG_SHIFT", "0") or 0)   # task 0532d: the lay line set aside (m along x) – the
if shift:                                                 # cut check (newer than the study) finds the big model's
    root.location.x += shift                              # columns in the cable's way where it lands at its CAD place
L.update()
prs0 = cProfile.Profile()
if PROFILE:
    prs0.enable()
made = L.set_up(sc, root=root, route=route)
if PROFILE:
    prs0.disable()
    _profile(prs0, "setup")
res["setup"] = {k: round(v, 3) for k, v in made["timings"].items()}
res["notes"] = made["notes"]
res["objects_all"] = len(sc.objects)
prb = cProfile.Profile()
if PROFILE:
    prb.enable()
b = L.build_lay(sc)
if PROFILE:
    prb.disable()
    _profile(prb, "build")
res["build_s"] = round(b["build_s"], 2)
res["warnings"] = b["warnings"]
res["frames"] = sc.frame_end - sc.frame_start + 1
res["play_with_ms"] = round(L.playback_ms(sc, frames=100), 2)
# live: take the Build off first (a change after Build re-solves from what Build read; the live case is posing)
from fresing_render.blender import animation  # noqa: E402
animation.clear_keys(sc)
sc.frame_set(1)
L.update()
it = paths.find(sc, made["cables"][-1])
prs = cProfile.Profile()
t0 = time.perf_counter()
if PROFILE:
    prs.enable()
it.sea_layback = 32.0
L.update()
if PROFILE:
    prs.disable()
    _profile(prs, "setting")
res["resolve_setting_s"] = round(time.perf_counter() - t0, 3)
j = joints.find(sc, made["joint"])
v0 = joints.get_value(j)
times = []
pr = cProfile.Profile()
for k in range(3):
    t0 = time.perf_counter()
    if k == 2:
        pr.enable()
    joints.set_value(j, v0 + 0.5 * (k + 1))
    L.update()
    paths.refresh(sc)
    if k == 2:
        pr.disable()
    times.append(round(time.perf_counter() - t0, 3))
res["resolve_pose_s"] = times
t0 = time.perf_counter()
paths.find(sc, made["cables"][0]).diameter = 0.125
L.update()
res["resolve_diameter_s"] = round(time.perf_counter() - t0, 3)
res["peak_mb"] = peak_mb()
s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(30)
with open(os.path.join(out, f"{label}_{route}_profile.txt"), "w") as f:
    f.write(s.getvalue())
with open(os.path.join(out, f"{label}_{route}.json"), "w") as f:
    json.dump(res, f, indent=1)
print(json.dumps(res, indent=1))
