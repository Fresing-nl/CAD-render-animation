"""S1 (0403, current main): an ocean-type change rebuilds the water material from nothing (~1,840 nodes) instead of
setting its numbers in place (0554's _Replay). Prints why the replay was refused and the time.
Run: ~/venv/bin/python tasks/0666/proofs/C/s1_type_change_rebuilds_water.py      (FR_ROOT=<old files> for a version)"""
import os, sys, time
ROOT = os.environ.get("FR_ROOT") or os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path.insert(0, os.path.join(ROOT, "tests")); sys.path.insert(0, ROOT)
import bpy, addon_utils
import fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
import test_sea_cutaway as C
from fresing_render.blender import surroundings as SU

why = []
orig = SU._Mismatch.__init__
def spy(self, *a):
    why.append(a[0] if a else "?"); orig(self, *a)
SU._Mismatch.__init__ = spy

sc = bpy.context.scene
root = bpy.data.objects.new("Invented vessel", None); sc.collection.objects.link(root)
root["fr_root"] = True; root["fr_kind"] = "assembly"
hull = bpy.data.objects.new("Hull", C._hull()); sc.collection.objects.link(hull)
hull.parent = root; hull["fr_kind"] = "part"; hull["fr_uid"] = "hull"
bpy.context.view_layer.update()
s = sc.fresing
s.background = "SEA"; s.water_level = C.WATER; s.sea_foam = True; s.sea_moving = True
s.sea.type = "NORTH_SEA"; bpy.context.view_layer.update()
for tid in ("BALTIC", "ATLANTIC", "NORTH_SEA"):
    why.clear()
    t = time.perf_counter(); s.sea.type = tid; bpy.context.view_layer.update()
    print(f"S1 -> {tid}: {time.perf_counter() - t:.2f} s; replay refused: {sorted(set(why)) or 'no'}")
mat = next(m for m in bpy.data.materials if m.users and m.get(SU.ORDER_KEY) and "sea" in m.name.lower())
print("S1 water material:", mat.name, len(mat.node_tree.nodes), "nodes")
