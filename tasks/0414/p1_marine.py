"""0414 point 1 (0215 row 21): the Web 3D panel's estimate (``web3d.marine_estimate``) is worked out again after every
click / selection / frame change; 0215 left ~12 ms on a 69-part synthetic scene and asked for a number on the small
demo itself. Opens the made small demo (tests/demo_made.py) and times the estimate after a selection change.

    cd <checkout of the tag> && PYTHONPATH=. ~/venv/bin/python <this file> <demo folder made by tests/demo_made.py>
"""
import glob
import os
import sys
import time

import bpy
import addon_utils

import fresing_render
from fresing_render.blender import build, web3d

folder = sys.argv[1]
blend = sorted(glob.glob(os.path.join(folder, "**", "*.blend"), recursive=True), key=os.path.getsize)[-1]
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
parts = list(build.iter_parts(sc))
print(f"[p1] {os.path.basename(blend)}: scene {sc.name}, {len(parts)} parts")
first = web3d.marine_estimate(sc)
print(f"[p1] estimate: {first}")
times = []
for k in range(8):
    parts[k % len(parts)].select_set(k % 2 == 0)              # a click / selection: the scene changed
    bpy.context.view_layer.update()
    t0 = time.perf_counter()
    web3d.marine_estimate(sc)
    times.append((time.perf_counter() - t0) * 1000)
print(f"[p1] after a selection change: median {sorted(times)[len(times) // 2]:.1f} ms, all {[round(t, 1) for t in times]}")
times = []
for f in range(2, 8):
    sc.frame_set(f)
    t0 = time.perf_counter()
    web3d.marine_estimate(sc)
    times.append((time.perf_counter() - t0) * 1000)
print(f"[p1] after a frame change: median {sorted(times)[len(times) // 2]:.1f} ms")
t0 = time.perf_counter()
web3d.marine_estimate(sc)
print(f"[p1] nothing changed: {(time.perf_counter() - t0) * 1000:.2f} ms")

if os.environ.get("P1_PROFILE"):
    import cProfile
    import pstats
    pr = cProfile.Profile()
    for k in range(5):
        parts[k].select_set(k % 2 == 1)
        bpy.context.view_layer.update()
        pr.enable()
        web3d.marine_estimate(sc)
        pr.disable()
    pstats.Stats(pr).sort_stats("cumulative").print_stats(14)
