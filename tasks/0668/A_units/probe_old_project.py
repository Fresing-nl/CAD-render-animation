"""Area A: the unit choice survives an unregister/register (as at a restart: read from fresing_units.json, not from
the add-on's preferences), and a project saved before 0.2.480 opens with an Imperial user (bpy module)."""
import os, sys, shutil, tempfile
sys.path.insert(0, "/home/user/CAD-render-animation")
d = tempfile.mkdtemp()
os.environ["FRESING_UNITS_FILE"] = os.path.join(d, "fresing_units.json")
for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
    os.environ[k] = os.path.join(d, k + ".json")
import bpy, fresing_render
fresing_render.register()
from fresing_render.core import units as U, units_store as S
from fresing_render.blender import units_choice as UC
st = UC.store()
print("use Imperial:", S.use(st, "Imperial") or "ok"); S.set_decimals(st, "distance", 2); UC.commit()
print("file written:", os.path.exists(os.environ["FRESING_UNITS_FILE"]))
fresing_render.unregister()
U._CURRENT[:] = []                                  # as a new process
fresing_render.register()
print("after re-register: current =", U.current().preset, "| distance decimals:", U.current().preset.decimals)
print("   label:", UC.store().label())
# an old project (0.2.195) opened by the Imperial user
src = "/home/user/CAD-render-animation/tests/data/old_project_0_2_195.blend"
p = os.path.join(d, "old.blend"); shutil.copy(src, p)
bpy.ops.wm.open_mainfile(filepath=p)
for sc in bpy.data.scenes:
    us = sc.unit_settings
    print(f"scene {sc.name!r}: {us.system} {us.length_unit} scale {us.scale_length} | fr_plan_length="
          f"{sc.get('fr_plan_length')!r} fr_output_units={'fr_output_units' in sc}")
print("is_dirty after open:", bpy.data.is_dirty)
oc = UC.output_choice(bpy.context.scene)
print("outputs of the old project (3D page, video labels):", U.system_of(oc.preset),
      "| a label 'Load {load} t' ->", __import__("fresing_render.core.callouts", fromlist=["x"]).fill("Load {load} t", {"load": 12.5}, choice=oc) if False else "")
from fresing_render.core import callouts as C
key = C.FIELDS["load"][0]
print("   label 'Load {load} t' with 12.5 t ->", repr(C.fill("Load {load} t", {key: 12.5}, choice=oc)))
fresing_render.unregister()
