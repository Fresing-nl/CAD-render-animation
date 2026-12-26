"""Real Blender (background): vehicle set-up with the buttons, undo / redo at every step, save, reopen, Build again (as the queue does), model update of a driven car.
Run: blender -b --factory-startup --python v4_real_undo_reopen.py"""
import os, sys, tempfile, glob, math
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]; sys.path += glob.glob(os.path.expanduser("~/venv/lib/python3.13/site-packages"))
import numpy as np, bpy, addon_utils, fresing_render
addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import vehicle_rig as VR, joints, build, animation, workspaces, copy, remove, states
F = tempfile.mkdtemp() + "/car.blend"; bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.fresing.import_step(filepath=R + "/tests/data/test_car.step", quality="draft"); workspaces.switch(bpy.context.scene, "All functions")
S = lambda: bpy.context.scene; rig = lambda k=0: S().fresing.vehicle_rigs[k]
push = lambda m: bpy.ops.ed.undo_push(message=m)
def P(k=0): bpy.context.view_layer.update(); return {VR._uid(o): np.array(o.matrix_world) for o in VR.parts_below(rig(k).top)}
def off(a, b): return round(max(np.abs(a[k] - b[k]).max() for k in a) * 1000, 3)
def st(tag): n = len(S().fresing.vehicle_rigs); print(f"{tag}: vehicles {n}, joints {len(S().fresing.joints)}, orphans {len([o for o in bpy.data.objects if o.get(build.PROP_KIND) in build.JOINT_KINDS and not o.users_scene])}", [(r.name, VR.why_not(S(), r), round(r.forward, 3), VR.is_away(r)) for r in S().fresing.vehicle_rigs], flush=True)
push("start")
body = next(o for o in build.iter_parts(S()) if o.get(build.PROP_NAME) == "Body").name
bpy.ops.fresing.vehicle_body(names=body); push("body"); st("body"); bpy.ops.fresing.vehicle_make(); push("make"); st("made"); p0 = P()
bpy.ops.ed.undo(); st("undo make"); bpy.ops.ed.undo(); st("undo body"); bpy.ops.ed.redo(); bpy.ops.ed.redo(); st("redo both"); print("  places", off(p0, P()), "mm")
VR.set_up  # Forward by the slider, Ctrl+Z
joints.set_value(VR.joints_of(S(), rig())["steer"], .3); push("steer"); p1 = P(); rig().forward = 5.0; push("forward"); p2 = P(); st("driven")
bpy.ops.ed.undo(); st("undo forward"); print("  places", off(p1, P())); bpy.ops.ed.redo(); st("redo forward"); print("  places", off(p2, P()))
rig().forward = 8.0; push("f8"); bpy.ops.ed.undo(); rig().forward = 5.0; print("  8, undo, 5:", off(p2, P())); bpy.ops.fresing.vehicle_start(); push("start"); bpy.ops.ed.undo(); st("undo Back to start"); print("  places", off(p2, P()))
# animation
from fresing_render.blender.tour_sets.vehicles import animate_scene
animate_scene(S(), rig(), "Try"); print("build", bpy.ops.fresing.anim_build()); push("build"); fr = (1, 9, 21, 33, 50)
def film(): 
    out = []
    for f in fr: S().frame_set(f); out.append(P())
    return out
a = film(); S().frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=F); bpy.ops.wm.open_mainfile(filepath=F); st("reopened"); print("  film after reopen", [off(x, y) for x, y in zip(a, film())])
S().frame_set(33); animation.bake(S(), S().fresing.animations[0]); print("  built again, as the queue does", [off(x, y) for x, y in zip(a, film())])
animation.clear_keys(S()); st("Stop"); print("  places after Stop against driven", off(p2, P()), "forward", rig().forward)
bpy.ops.fresing.vehicle_start(); st("Back to start after reopen"); print("  top", np.round(rig().top.matrix_basis.translation, 4))
push("x"); rig().forward = 4; push("drive"); n = len(S().fresing.joints); copy.paste(S(), [rig().top]); push("copy"); st("copied"); bpy.ops.ed.undo(); st("undo copy"); bpy.ops.ed.redo(); st("redo copy"); rig(1).forward = 2; push("drive copy"); st("copy driven")
remove.remove(S(), [rig(0).top]); push("remove"); st("first removed"); bpy.ops.ed.undo(); st("undo remove"); q = P(); rig(0).forward = 6; push("d"); st("drives"); bpy.ops.ed.undo(); print("  places", off(q, P())); bpy.ops.fresing.vehicle_remove(); push("rem"); st("set-up removed"); bpy.ops.ed.undo(); st("undo")
print("DONE")
