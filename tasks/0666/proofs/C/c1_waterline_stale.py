"""C1 (0554 / 0578): the kept waterline is keyed on model ROOTS, joints, frame and object count only.
A part moved inside a model (a free move, a sub-assembly) or a part hidden (Hide sets hide_render) leaves
the hull foam where it was – also after a later full rebuild of the sea.
Run: ~/venv/bin/python tasks/0666/proofs/C/c1_waterline_stale.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../tests"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))
import numpy as np
import bpy, addon_utils
import fresing_render
from fresing_render.blender import surroundings, world

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
import test_hull_foam_models as T
import test_sea_cutaway as C


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented vessel", None); sc.collection.objects.link(root)
    root["fr_root"] = True; root["fr_kind"] = "assembly"
    ob = bpy.data.objects.new("Hull", C._hull()); sc.collection.objects.link(ob)
    ob.parent = root; ob["fr_kind"] = "part"; ob["fr_uid"] = "hull"
    bpy.context.view_layer.update()
    sc.fresing.background = "SEA"; sc.fresing.water_level = C.WATER
    return sc


def foam_xmax():
    return max(float(r[:, 0].max()) for r in T._rings(bpy.context.scene))   # kept outlines (what the foam is built on)


# --- case 1: a part inside a model moved (not the root) ---
sc = fresh()
boat = T._model("Workboat", [T._box("Workboat hull", 150.0, 165.0, -2.5, 2.5, C.WATER - 1.5, C.WATER + 2.0)])
s = T._sea(sc)
reads0 = surroundings.STATS["waterline reads"]
x0 = foam_xmax()
part = boat.children[0]
part.location.x += 40.0                      # the hull PART moved 40 m (free move / sub-assembly)
bpy.context.view_layer.update()
s.sea.hs = 2.0                                # in-place path
x1 = foam_xmax()
world.apply(sc, s); bpy.context.view_layer.update()   # a full apply
x2 = foam_xmax()
fresh_rings = surroundings._measure_waterlines(sc, s, "SEA", surroundings.root_object(),
                                               float(T._env("sea")[0].location.z))
print("case 1 part moved +40 m: foam x max before %.1f, after Hs typed %.1f, after world.apply %.1f; "
      "waterline reads +%d; a fresh measure's x max %.1f" % (x0, x1, x2, surroundings.STATS["waterline reads"] - reads0,
      max(float(r[:, 0].max()) for r in fresh_rings)))

# --- case 2: the workboat hidden by the app (hide_render) ---
sc = fresh()
boat = T._model("Workboat", [T._box("Workboat hull", 150.0, 165.0, -2.5, 2.5, C.WATER - 1.5, C.WATER + 2.0)])
s = T._sea(sc)
n0 = len(T._rings(sc))
for ob in [boat] + list(boat.children):
    ob.hide_render = True; ob.hide_viewport = True
bpy.context.view_layer.update()
s.sea.hs = 2.0
n1 = len(T._rings(sc))
fresh_n = len(surroundings._measure_waterlines(sc, s, "SEA", surroundings.root_object(),
                                               float(T._env("sea")[0].location.z)))
print("case 2 workboat hidden: outlines before %d, kept after Hs typed %d, a fresh measure %d" % (n0, n1, fresh_n))
