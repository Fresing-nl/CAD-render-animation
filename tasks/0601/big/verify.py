"""verify.py <project.blend>: opens it (not saved again); counts the parts each pose moves; builds "T" in memory."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app
import bpy
import numpy as np
app.start()
from fresing_render.blender import animation, build, joints, states
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
t_open = time.time() - t0
scene = bpy.context.scene
s = scene.fresing
parts = list(build.iter_parts(scene))


def places():
    bpy.context.view_layer.update()
    return np.array([np.array(p.matrix_world).ravel() for p in parts])


out = {"open_s": round(t_open, 1), "objects": len(bpy.data.objects), "parts": len(parts),
       "poses": [p.name for p in s.poses], "joints": [(j.name, j.kind) for j in s.joints],
       "animations": [(a.name, len(a.blocks)) for a in s.animations], "camera": scene.camera.name if scene.camera else None,
       "built_in_file": bool(animation.has_keys(scene)), "moved": {}}
states.apply_pose(scene, "A")
A = places()
for name in ("B", "C", "A"):
    t0 = time.time()
    states.apply_pose(scene, name)
    P = places()
    out["moved"][name] = {"parts_moved_vs_A": int((np.abs(P - A).max(axis=1) > 1e-5).sum()), "apply_s": round(time.time() - t0, 2)}
if "build" in sys.argv:
    t0 = time.time()
    res = animation.bake(scene, s.animations["T"])
    out["build_T_s"] = round(time.time() - t0, 2)
    out["build_T"] = {k: v for k, v in (res or {}).items() if isinstance(v, (int, float, str))}
    out["frames"] = [scene.frame_start, scene.frame_end]
out["rss_gb"] = app.rss_gb()
print("VERIFY", json.dumps(out), flush=True)
