"""0865b: a lift with two cranes, its share bars made; then the load becomes heavier. Does anything say the bars are old?"""
import os, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
import numpy as np, bpy
import fresing_render; bpy.ops.wm.read_factory_settings(use_empty=True); fresing_render.register()
import test_lifting_multi_app as A
from fresing_render.core import lifting_multi as MM
from fresing_render.blender import lifting_multi_table as T, video_lift as VL
BL, RG, ML, LMA, joints = A._mods()
sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
ML.check(sc, it); T.refresh_if_stale(sc, it)
def show(t):
    b = T._BARS.get(it.uid)
    print(f"{t}: load mass {BL.load_mass(sc, ld)} x {ld.contingency:g} | bars old: {T.stale(sc, it)} | problems: {ML.problems(sc, it)}")
    c = T.curves(it)
    for k, a in (c[1].items() if c else ()): print("    ", k, "- most over the lift: share", round(float(np.nanmax(a[:, 0]))), "kg, use", round(float(np.nanmax(a[:, 1])), 3), ", colour", ["green", "amber", "RED"][int(np.nanmax(a[:, 3]))])
    ck = json_found()
    print("     stored check bands:", ck)
import json
def json_found(): d = json.loads(it.found or "{}"); return [(round(b[2]), b[3][:110]) for b in d.get("bands", [])][:3], d.get("problems")
show("proposed + checked")
ld.mass_t = 20.0; bpy.context.view_layer.update(); print("asked for a new table:", T.refresh_if_stale(sc, it))
show("load made heavier")

from fresing_render.blender import ui_lifting_multi as U
print("the panel's own look says:", U.look(sc, it))
try: ML.check(sc, it); show("Check pressed again")
except Exception as e: print("Check pressed again:", e)
from fresing_render.blender import lifting_multi_plan as MP
print("sheet refused:", repr(MP.refusal(sc, it)))
T._BARS.clear(); T.refresh_if_stale(sc, it); show("table made again")
