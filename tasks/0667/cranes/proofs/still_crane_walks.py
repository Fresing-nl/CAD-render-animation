"""0667 cranes (0660): with the crane standing STILL, every redraw 0.25 s apart (orbiting the view, a panel redraw)
passes over every object of the project again – the big-model rule's per-redraw walk is still there.

Run: ~/venv/bin/python tasks/0667/cranes/proofs/still_crane_walks.py [placed parts, default 11000]
"""
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import lifting as BL, lifting_path as LP, lifting_zones as LZ, workspaces  # noqa: E402
from fresing_render.pccheck import lift_drag as D  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 11000
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
BL.forget()
c = D.place_crane(bpy.context, "AT-500")
D.make_beside(sc, placed=n, unique=159)
LZ.DEFER[0] = True                     # as in the app (not a background Blender)
print(f"{len(sc.objects)} objects")
for ground in (False, True):
    BL.plan(sc).show_ground = ground
    LZ.forget()
    LP.bar_numbers(sc)
    LZ.drawing(sc)                    # warm: the first look works everything out
    time.sleep(0.4)
    w0 = LZ.COUNT["walk"]
    tb = td = 0.0
    for _ in range(8):                # 8 redraws of a still crane, 0.25 s apart (an orbit, a hover)
        time.sleep(0.25)
        t0 = time.perf_counter()
        LP.bar_numbers(sc)
        t1 = time.perf_counter()
        LZ.drawing(sc)
        t2 = time.perf_counter()
        tb += t1 - t0
        td += t2 - t1
    print(f"ground {'on ' if ground else 'off'}: 8 redraws of a still crane: {LZ.COUNT['walk'] - w0} passes over the "
          f"scene, bar {tb / 8 * 1000:.1f} ms, drawing {td / 8 * 1000:.1f} ms a redraw")
t0 = time.perf_counter()
LZ._walk(sc)
print(f"one pass: {(time.perf_counter() - t0) * 1000:.1f} ms")
