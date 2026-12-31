"""0818c: what a region's plants cost beside 0814's Dutch set, processor time in one run: 0628's test area (960 x 540, best of 2),
a forest of ~1,450 trees (best of 2), a camera move in the 3D view (median of 60).

    ~/venv/bin/python tasks/0818/measure_regions.py area|forest <region> [<region> …]   (the Dutch set first, by itself)"""
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
fresing_render.register()
from fresing_render.blender import cameras, maker_scatter as MS, maker_terrain as MT  # noqa: E402

what, regions = sys.argv[1], ["", *sys.argv[2:]]
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
if what == "area":
    assert bpy.ops.fresing.import_step(filepath=str(ROOT / "tests/data/test_crane_a.step"), quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    t = MT.set_up_test(sc)
    MS.set_up_test(sc)
else:
    t = MT.make(sc, 420.0, 420.0, 1.0)
    ly = MS.add_layer(sc, "broadleaf", place="wood")
    MS.paint(sc, ly.id, 0.0, 0.0, 280.0)
x0, y0, x1, y1 = t.rect
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
import numpy as np  # noqa: E402
off = 62.0 if what == "area" else 190.0
cam = cameras.add_camera(sc, "HIGH", 30.0, "measure", points=np.array([(cx - 30, cy - 30, 0.0), (cx + 30, cy + 30, 6.0)]))
at = Vector((cx - 5, cy - off, float(t.height(np.array([cx - 5.0]), np.array([cy - off]))[0]) + 9.0))
cam.matrix_world = Matrix.LocRotScale(at, Euler((np.radians(80.0), 0, np.radians(-10.0))), None)
sc.camera = cam
sc.render.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", 16
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
base = None
for region in regions:
    a = time.process_time()
    MS.set_region(sc, region)
    bpy.context.view_layer.update()
    made = time.process_time() - a
    move = []
    for k in range(60):
        cam.location.x += 0.05
        a = time.perf_counter()
        bpy.context.view_layer.update()
        move.append((time.perf_counter() - a) * 1000)
    cam.location.x -= 3.0
    n = sum(MS.count(sc, ly.id) for ly in MS.layers(sc) if ly.kind in ("broadleaf", "conifer"))
    best = []
    for _ in range(2):
        a = time.process_time()
        bpy.ops.render.render()
        best.append(time.process_time() - a)
    base = base or min(best)
    print(f"RESULT {what} {region or 'dutch':14} trees {n:5} render {min(best):6.1f} s {min(best) / base:.2f} x · made {made:5.1f} s · "
          f"move {statistics.median(move):.2f} ms", flush=True)
sys.stdout.flush()
os._exit(0)
