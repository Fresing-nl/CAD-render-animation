"""M1 (0554 on current main): typing Hs / Tp / an ocean type with 25,000 extra part objects (one invented hull + 25k
small boxes above the water, sharing one mesh). bpy module, 4-core web machine. Also: does a typed Hs read any part?
Run: ~/venv/bin/python tasks/0666/proofs/C/m1_hs_typing_25k.py [N]"""
import os, sys, time
ROOT = os.environ.get("FR_ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, ROOT)                       # FR_ROOT=<an older version's files> times that version
import bpy, addon_utils
import fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
import test_sea_cutaway as C
from fresing_render.blender import surroundings, world

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
sc = bpy.context.scene
root = bpy.data.objects.new("Invented vessel", None); sc.collection.objects.link(root)
root["fr_root"] = True; root["fr_kind"] = "assembly"
hull = bpy.data.objects.new("Hull", C._hull()); sc.collection.objects.link(hull)
hull.parent = root; hull["fr_kind"] = "part"; hull["fr_uid"] = "hull"
me = bpy.data.meshes.new("bolt"); me.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0), (0, 0, 0.1)], [], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
col = bpy.data.collections.new("parts"); sc.collection.children.link(col)
for i in range(N):
    ob = bpy.data.objects.new(f"P{i}", me); col.objects.link(ob)
    ob.parent = root; ob["fr_kind"] = "part"; ob["fr_uid"] = f"p{i}"
    ob.location = (i % 50, (i // 50) % 10 - 5, C.D + 1 + (i // 500) * 0.2)
bpy.context.view_layer.update()
s = sc.fresing
s.background = "SEA"; s.water_level = C.WATER; s.sea_foam = True; s.sea_moving = True
t = time.perf_counter(); s.sea.type = "NORTH_SEA"; bpy.context.view_layer.update()
print(f"M1 {N} parts: first North Sea build {time.perf_counter() - t:.2f} s")
for label, fn in (("Hs 2.5", lambda: setattr(s.sea, "hs", 2.5)), ("Tp 8", lambda: setattr(s.sea, "tp", 8.0)),
                  ("Hs 3.0", lambda: setattr(s.sea, "hs", 3.0)),
                  ("type Baltic", lambda: setattr(s.sea, "type", [i.identifier for i in s.sea.bl_rna.properties["type"].enum_items][3]))):
    r0, st = surroundings.STATS["waterline reads"], dict(surroundings.STATS)
    t = time.perf_counter(); fn(); bpy.context.view_layer.update(); dt = time.perf_counter() - t
    print(f"M1 {label}: {dt:.2f} s; waterline reads +{surroundings.STATS['waterline reads'] - r0}; "
          f"in place +{surroundings.STATS['in place'] - st['in place']}, rebuilt +{surroundings.STATS['rebuilt'] - st['rebuilt']}")
