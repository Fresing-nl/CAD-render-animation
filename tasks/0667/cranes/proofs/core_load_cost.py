"""0667 cranes (0610): what working the core lift out of the project costs on a big model when the load is many
separate parts (box-selected parts, not one sub-assembly): ``lifting_multi._rest_box`` asks ``children_recursive`` per
top object (a search of the whole file each, CLAUDE.md "Things learned"). Propose, Check, the table job, the sheets
and ``ML.moment`` each work it out.
  ~/venv/bin/python tasks/0667/cranes/proofs/core_load_cost.py [scene parts] [load parts]"""
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import lifting as BL, lifting_multi as ML, workspaces  # noqa: E402
from fresing_render.pccheck import lift_drag as D  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 11000
k = int(sys.argv[2]) if len(sys.argv) > 2 else 1170
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
BL.forget()
c1 = D.place_crane(bpy.context, "AT-500", at=(0.0, -16.0, 0.0))
c2 = D.place_crane(bpy.context, "AT-500", at=(28.0, -16.0, 0.0))
root = D.make_beside(sc, placed=n, unique=159)
parts = [o for o in root.children][:k]
ld = BL.new_load(sc, parts, "Engine")
print(f"{len(sc.objects)} objects, load of {len(ld.parts)} parts")
it = ML.add(sc, ld, [c1, c2], "Engine in tandem")
from fresing_render.blender import lifting_rig as RG  # noqa: E402
tops = RG.top_objects(ld)
t0 = time.perf_counter()
box = ML._rest_box(ld)
t1 = time.perf_counter()
print(f"top objects {len(tops)}; _rest_box {t1 - t0:.2f} s ({len(box)} corners)")
t0 = time.perf_counter()
for o in tops[:50]:
    o.children_recursive
print(f"children_recursive: {(time.perf_counter() - t0) / 50 * 1000:.2f} ms a call")
t0 = time.perf_counter()
ML.core_load(sc, it)
print(f"core_load {time.perf_counter() - t0:.2f} s")
