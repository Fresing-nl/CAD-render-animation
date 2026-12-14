"""0667 cable: the lay line's sea numbers (layback, top / bottom tension) against a hand catenary.

    ~/venv/bin/python tasks/0667/cable/proofs/lay_numbers.py
"""
import math, os, sys, tempfile
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import bpy, addon_utils
import fresing_render
from fresing_render.blender import paths, paths_sea, flex
from fresing_render.core import catenary as C

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_lay.step"), quality="draft") == {"FINISHED"}
bpy.context.view_layer.update()
made = paths.set_up_lay_line(sc, tracks=True)
item = paths.find(sc, made["cable"])
n = paths_sea.numbers(sc, item)
print({k: n[k] for k in n if not hasattr(n[k], "__len__") or isinstance(n[k], str)})
w = paths_sea.weight(item)                       # kg/m in water
d = paths_sea.depth(sc, item)
wl = paths_sea.waterline(sc)
print("wet weight kg/m", w, "dry?", getattr(item, "sea_weight", None), "depth", d, "waterline z", wl,
      "diameter", item.diameter, "bottom_z", paths_sea.bottom_z(sc, item))
print("C.wet_weight(0.12)", C.wet_weight(0.12), "dry", getattr(C, "dry_weight", lambda x: None)(0.12))
g = 9.81
T_bot, T_top = n["bottom"], n["top"]
for k in ("h", "hang_height", "height"):
    if k in n: print(k, n[k])
# hand: a uniform catenary of wet weight w (N/m) with horizontal tension H; top tension = H + w*h
wN = w * g / 1000.0                               # kN/m
h_from = (T_top - T_bot) / wN
print("hand: (top - bottom) / w = height of the hang-off over the cable on the seabed = %.3f m" % h_from)
# layback from H and that height
a = T_bot / wN
x = a * math.acosh(1 + h_from / a)
print("hand layback from H and h: %.3f m (app %.3f)" % (x, n["layback"]))
print("grips:", [(c.name, c.kind) for c in item.contacts if c.kind == "GRIP"], "back tension", item.back_tension)
from fresing_render.core import grip as G
print("tension_steps", G.tension_steps(T_top, item.back_tension / 1000.0 if item.back_tension > 100 else item.back_tension, 2))

# case 2: 40 m of water, layback 45 m, typed weight 30 kg/m
item.sea_depth = 40.0          # as typed in the panel (update= re-solves)
item = paths.find(sc, made["cable"]); item.sea_layback = 45.0
item = paths.find(sc, made["cable"]); item.sea_weight = 30.0
bpy.context.view_layer.update()
item = paths.find(sc, made["cable"])
n2 = paths_sea.numbers(sc, item)
print("case 2:", {k: n2[k] for k in ("layback", "bottom", "top", "height", "weight", "depth", "a")})
wN = n2["weight"] * g / 1000
print("hand top = H + w g h = %.3f (app %.3f); layback = a acosh(1+h/a) = %.3f" % (
    n2["bottom"] + wN * n2["height"], n2["top"], n2["a"] * math.acosh(1 + n2["height"] / n2["a"])))
# the part above water: dry weight = wet + seawater displaced
air = n["height"] - (d - 0.024)
dry = w + 1025 * math.pi / 4 * 0.12 ** 2
top_dry = T_bot + (w * g * (d - 0.024) + dry * g * air) / 1000
print("case 1 with the %.2f m above the water at the dry weight %.2f kg/m: top %.2f kN (app %.2f, %.1f %% low)" % (
    air, dry, top_dry, T_top, 100 * (top_dry - T_top) / top_dry))
