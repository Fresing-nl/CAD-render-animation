"""A driven vehicle through pose, saved scene, Build, model update, save + reopen, copy of the copy; two vehicles."""
from common import *
import tempfile
from fresing_render.blender import place as PL
sc = fresh(); rig = car(sc)
js = lambda: VR.joints_of(sc, sc.fresing.vehicle_rigs[0])
R = lambda: sc.fresing.vehicle_rigs[0]
def state(): return round(R().forward, 4), VR.is_away(R()), [round(x, 3) for x in R().top.matrix_basis.translation], round(joints.get_value(js()["1L.roll"]), 3), round(joints.get_value(js()["steer"]), 3)
joints.set_value(js()["steer"], .3); R().forward = 4.0; print("driven", state())
bpy.ops.fresing.pose_save(name="Away") if hasattr(bpy.ops.fresing, "pose_save") else states.save_pose(sc, "Away")
A = places(sc, R())
VR.back_to_start(sc, R()); print("back", state())
states.apply_pose(sc, "Away"); up(); print("pose Away used", state(), "off", round(off(A, places(sc, R())), 5))
VR.at_rest(sc, R()); up(); print("wheels straight/at rest after pose:", state(), "roll values", {k: round(joints.get_value(j), 3) for k, j in js().items() if k.endswith("roll")})
# reset pose
R().forward = 0; VR.back_to_start(sc, R())
