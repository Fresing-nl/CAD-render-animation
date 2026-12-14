"""0667 anim – make an old project with 0.2.391 (the version before 0480f): the spindle unit, an exploded view (0480c,
Levels, shown at 100 % when saved, one piece moved by hand), a saved pose, a saved scene, an animation of a joint-free
Assembly sequence step + a Camera Orbit step, built. Saved as <out>/old391.blend.

Run (the old tree from ``git archive v0.2.391 fresing_render tests/data | tar -x -C <old>``):
  ~/venv/bin/python tasks/0667/anim/proofs/make_old_391.py <old tree> <out folder>
"""
import os
import sys

OLD, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, OLD)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
assert fresing_render.__file__.startswith(OLD), fresing_render.__file__
print("old app", fresing_render.bl_info.get("version") if hasattr(fresing_render, "bl_info") else "",
      open(os.path.join(OLD, "fresing_render", "blender_manifest.toml")).read().split("version = ")[1].split("\n")[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, ops_import, states, xviews  # noqa: E402
ops_import.use_cache_root(os.path.join(OUT, "cache"))
sc = bpy.context.scene
sc.fresing.out_folder = OUT
assert bpy.ops.fresing.import_step(filepath=os.path.join(OLD, "tests", "data", "test_sequence.step"),
                                   quality="draft") == {"FINISHED"}
unit = next(o for o in sc.objects if o.get("fr_name") == "SPINDLE.UNIT")
assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
v = xviews.active_view(sc)
v.name = "Old view"
st = xviews.state()
cover = next(o for o in sc.objects if o.get("fr_name", "").upper().startswith("COVER") or "COVER" in o.get("fr_name", ""))
print("view", v.name, v.kind, "pieces", len(xviews.plan(sc, v)), "hand piece", cover.get("fr_name"))
states.save_pose(sc, "Assembled")
assert bpy.ops.fresing.anim_add() == {"FINISHED"}
a = animation.active(sc)
a.name = "Old film"
for o in sc.objects:
    o.select_set(False)
unit.select_set(True)
bpy.context.view_layer.objects.active = unit
assert bpy.ops.fresing.block_add(kind="SEQUENCE") == {"FINISHED"}
assert bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}
res = animation.bake(sc, a)
print("old Build warnings", res["warnings"], "frames", sc.frame_start, sc.frame_end)
xviews.show(sc, 1.0)
bpy.context.view_layer.update()
places = {o.get("fr_uid"): tuple(round(x, 6) for x in o.matrix_world.translation) for o in sc.objects
          if o.get("fr_kind") in ("part", "assembly")}
import json  # noqa: E402
json.dump(places, open(os.path.join(OUT, "old391_places.json"), "w"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "old391.blend"))
print("saved", os.path.join(OUT, "old391.blend"))
