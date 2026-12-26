"""Real Blender: a driven car on a rough sea's deck + a ship with the detailed floor: save, then a second Blender in the background (as the render queue) bakes and reads: the same places, floor and quay? Run: blender -b --factory-startup --python r1_queue_real.py [-- read <file>]"""
import os, sys, glob, json, subprocess, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]; sys.path += glob.glob(os.path.expanduser("~/venv/lib/python3.13/site-packages"))
import numpy as np, bpy, addon_utils, fresing_render
addon_utils.enable("cycles", default_set=True); fresing_render.register()
from fresing_render.blender import vehicle_rig as VR, joints, build, animation, workspaces, world, surroundings as SU, queue
def read():
    sc = bpy.context.scene; out = {}
    for f in (1, 20, 45):
        sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        out[f] = {"parts": {o.name: [round(x, 5) for r in o.matrix_world for x in r] for o in build.iter_parts(sc)}, "floor": sorted((i.object.name, *[round(x, 3) for x in i.matrix_world.translation]) for i in dg.object_instances if i.is_instance and i.object.name.startswith("FR floor"))}
    return out
if "read" in sys.argv:
    F = sys.argv[sys.argv.index("read") + 1]; bpy.ops.wm.open_mainfile(filepath=F); sc = bpy.context.scene; animation.bake(sc, sc.fresing.animations[0]); world.apply(sc, sc.fresing); json.dump(read(), open(F + ".json", "w")); sys.exit()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.fresing.import_step(filepath=R + "/tests/data/test_car.step", quality="draft"); sc = bpy.context.scene; workspaces.switch(sc, "All functions"); s = sc.fresing
s.background = "SEA"; s.sea.type = "STORM"; s.sea_depth = 12; s.sea_cutaway = True; s.sea_floor = True; s.sea_floor_kind = "BOULDERS"; s.vessel.enabled = True; bpy.context.view_layer.update()
rig = VR.pick_body(sc, [next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "Body")]); rig = VR.set_up(sc, rig.top, rig=rig); joints.set_value(VR.joints_of(sc, rig)["steer"], .3); rig.forward = 3.0
from fresing_render.blender.tour_sets.vehicles import animate_scene
animate_scene(sc, rig, "Try"); animation.bake(sc, sc.fresing.animations[0]); A = read(); F = tempfile.mkdtemp() + "/q.blend"; sc.frame_set(33); bpy.ops.wm.save_as_mainfile(filepath=F, copy=True)
r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python", os.path.abspath(__file__), "--", "read", F], capture_output=True, text=True); B = json.load(open(F + ".json"))
for f in (1, 20, 45):
    a, b = A[f], B[str(f)]; print("frame", f, "parts worst mm", round(max(abs(x - y) for k in a["parts"] for x, y in zip(a["parts"][k], b["parts"][k])) * 1000, 3), "of", len(a["parts"]), "| floor things", len(a["floor"]), len(b["floor"]), "same" if [list(x) for x in a["floor"]] == b["floor"] else "DIFFERENT")
