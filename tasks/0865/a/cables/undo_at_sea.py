"""0865a, real Blender (background): the second end's built film with the ship's motion switched on, undone, redone, built again,
Stop, undone – does Blender live, and are cable and wheels back where they were?
Run: BASE=<base.blend> blender -b --factory-startup --python undo_at_sea.py"""
import os, sys, glob
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R]
sys.path += glob.glob(os.path.expanduser("~/venv/lib/python3.13/site-packages"))
import numpy as np, bpy, addon_utils, fresing_render
addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import animation, joints, paths
from fresing_render.blender.lessons import second_end as L
bpy.ops.wm.open_mainfile(filepath=os.environ["BASE"])
S = lambda: bpy.context.scene
push = lambda m: bpy.ops.ed.undo_push(message=m)
def places():
    out = []
    for f in (1, 300, 511, 560, 651):
        S().frame_set(f); bpy.context.view_layer.update()
        out.append((np.array(paths.shape_now(S(), L.cable(S())), float), {j.name: joints.get_value(j) for j in S().fresing.joints}))
    S().frame_set(300); return out
def bad():
    return [(o.name, "gone data") for o in bpy.data.objects if o.data is not None and o.data.name not in getattr(bpy.data, "meshes" if o.type == "MESH" else "objects") and o.type == "MESH"]
def cmp(tag, a, b):
    d = max(float(np.linalg.norm(x[0] - y[0], axis=1).max()) if x[0].shape == y[0].shape else 99.0 for x, y in zip(a, b))
    w = max(abs(x[1][k] - y[1][k]) for x, y in zip(a, b) for k in x[1]); print(f"{tag}: line apart {d:.5f} m, joints {w:.5f}; dangling {bad()}", flush=True)
push("ready"); still = places(); push("looked")
v = S().fresing.vessel; v.strength = 100.0; v.enabled = True; bpy.context.view_layer.update()
if paths.needs_motion(S()): print("re-bake waits for the button")
push("ship moves"); sea = places(); cmp("at sea against still (must differ)", still, sea)
bpy.ops.ed.undo(); cmp("undone", still, places()); bpy.ops.ed.redo(); cmp("redone", sea, places())
animation.bake(S(), S().fresing.animations[0]); push("built"); cmp("built again", sea, places())
animation.clear_keys(S()); push("stop"); bpy.ops.ed.undo(); cmp("Stop undone", sea, places())
bpy.ops.ed.undo(); bpy.ops.ed.undo(); cmp("back to still", still, places())
bpy.ops.ed.redo(); cmp("forward once", sea, places()); print("DONE", flush=True)
