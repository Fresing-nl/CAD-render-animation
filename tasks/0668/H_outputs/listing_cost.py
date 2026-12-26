"""0668 H: task 0551c – the model list every save writes (save_pre) costs a pass over every object.
Run: ~/venv/bin/python tasks/0668/H_outputs/listing_cost.py 25000"""
import os, sys, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import bpy
from fresing_render.blender import models_listing as ML

n = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = bpy.data.meshes.new("m"); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
root = bpy.data.objects.new("ROOT", None); root["fr_root"] = 1; root["fr_kind"] = "assembly"
sc.collection.objects.link(root)
subs = []
for i in range(100):
    a = bpy.data.objects.new(f"SUB{i}", None); a["fr_kind"] = "assembly"; a.parent = root
    sc.collection.objects.link(a); subs.append(a)
for i in range(n):
    o = bpy.data.objects.new(f"P{i}", me); o["fr_kind"] = "part"; o.parent = subs[i % 100]
    sc.collection.objects.link(o)
for k in range(3):
    t = time.perf_counter(); ML.write(); w = time.perf_counter() - t
    print(f"{n} parts: models_listing.write() {w*1000:.0f} ms (run {k+1})")
