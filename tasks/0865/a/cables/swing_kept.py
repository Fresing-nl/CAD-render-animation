"""0865a: 0803a's swing against poses and saved scenes made while the film stands at a swinging frame, a film built twice,
and an animated Travel in a second animation. Run: ~/venv/bin/python swing_kept.py"""
import os, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
import numpy as np, bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import fresing_render; fresing_render.register()
import test_swing_breakers as B
from fresing_render.blender import animation, joints, states
sc = bpy.context.scene; root, trolley, hook = B.rig(sc); a = B.film(sc, ("Travel", 0.0, 1.0, 4.0))
P = lambda: np.array(hook.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world, float)
animation.bake(sc, a); track = []
for f in range(1, sc.frame_end + 1): sc.frame_set(f); track.append(P())
track = np.array(track); lean = np.degrees(np.arccos(np.clip(track[:, 2, 2], -1, 1))); f = int(lean.argmax()) + 1
print(f"leans most {lean.max():.2f} deg at frame {f}")
sc.frame_set(f); states.save_pose(sc, "swinging"); states.save_shot(sc, "shot"); T, H = (joints.get_value(joints.find(sc, n)) for n in ("Travel", "Hoist"))
print("pose holds places:", len(sc.fresing.poses["swinging"].places), "values", {v.joint: round(v.value, 3) for v in sc.fresing.poses["swinging"].joints}, "joints", T, H)
animation.bake(sc, a); again = []
for g in range(1, sc.frame_end + 1): sc.frame_set(g); again.append(P())
print("built twice, apart m:", np.abs(np.array(again) - track).max())
animation.clear_keys(sc); states.apply_pose(sc, "swinging"); bpy.context.view_layer.update()
print("pose used after Stop: hook lean deg", round(float(np.degrees(np.arccos(min(1, P()[2, 2])))), 4), "at", P()[:3, 3].round(4), "expected x", round(T, 4), "z", 9 - H)
