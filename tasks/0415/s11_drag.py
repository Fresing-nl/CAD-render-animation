"""0415: 0326's drag step on a project form (Blender as a module, the app of FR_ROOT). python s11_drag.py <blend> <knob>
knob: none | app_hide_fasteners (the app's own Hide: tag = eye, 0381a = eye + disabled) | bounds (all parts as boxes)"""
import json, math, os, sys, time
sys.path.insert(0, os.environ["FR_ROOT"])
import bpy, addon_utils  # noqa
import fresing_render
src, knob = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import build, joints, logic
from fresing_render.pccheck import stress
bpy.ops.wm.open_mainfile(filepath=src)
vl = bpy.context.view_layer; vl.update(); scene = bpy.context.scene
parts = list(build.iter_parts(scene))
t0 = time.perf_counter()
if knob == "app_hide_fasteners":
    for o in parts:
        if str(o.get("fr_group", "")).startswith("Fasteners"):
            logic.set_visible_flags(o, True)
elif knob == "bounds":
    for o in parts:
        o.display_type = "BOUNDS"
vl.update()
sw = time.perf_counter() - t0
def step_ms(fn, n=40):
    t = []
    for k in range(n):
        t0 = time.perf_counter(); fn(k); vl.update(); t.append((time.perf_counter() - t0) * 1000)
    t.sort(); return round(sum(t[3:-3]) / (len(t) - 6), 2)
j = stress._joint(scene, ": Slew")
res = {"file": os.path.basename(src), "knob": knob, "root": os.environ["FR_ROOT"], "switch_s": round(sw, 2),
       "drag_ms": step_ms(lambda k: joints.set_value(j, math.radians(3 * (k + 1)))),
       "drag_ms_2": step_ms(lambda k: joints.set_value(j, math.radians(-3 * (k + 1))))}
print("0415 drag", json.dumps(res), flush=True)
