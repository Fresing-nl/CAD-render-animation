"""T: make the PC check's invented stress assembly once (as tasks/0404 and 0405 measure_stress.py do) and keep it as
work/stress.blend (work/ is git-ignored). Not timed for the study.
taskset -c 0,1 ~/venv/bin/python tasks/0597/travel/make_stress.py"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

work = os.path.join(HERE, "work")
os.makedirs(work, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import ops_import, build  # noqa: E402
from fresing_render.pccheck import stress  # noqa: E402
ops_import._ROOT_OVERRIDE[:] = [os.path.join(work, "cache")]
step = os.path.join(work, "stress_topside.step")
out = {}
if not os.path.isfile(step):
    t0 = time.time()
    info = stress.make_model(step)
    out["make_s"] = round(time.time() - t0, 1)
    out["placed"] = info["placed"]
bpy.ops.wm.read_homefile(use_empty=True)
t0 = time.time()
assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
out["import_s"] = round(time.time() - t0, 1)
scene = bpy.context.scene
out["parts"] = len(list(build.iter_parts(scene)))
out["objects"] = len(scene.objects)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "stress.blend"))
json.dump(out, open(os.path.join(work, "stress_made.json"), "w"), indent=1)
print(out)
