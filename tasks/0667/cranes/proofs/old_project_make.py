"""0667 cranes: make a lifting project with the app of 0.2.455 (before 0609 / 0610 / 0612 / 0660 / 0661): two AT-100s,
a 12 t box load with two lift points, a lead motion. Run with the old tree first on sys.path:
  git archive v0.2.455 fresing_render | tar -x -C <old>
  ~/venv/bin/python tasks/0667/cranes/proofs/old_project_make.py <old> <out.blend>"""
import os
import sys

sys.path.insert(0, sys.argv[1])
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

assert fresing_render.__file__.startswith(sys.argv[1]), fresing_render.__file__
fresing_render.register()
from fresing_render.blender import lifting, lifting_rig, workspaces  # noqa: E402

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
lib = os.path.join(sys.argv[1], "fresing_render", "data", "lifting", "AT-100")
c1 = lifting.place(bpy.context, lib, (-6.0, -10.0, 0.0), 0.0, "West")
c2 = lifting.place(bpy.context, lib, (6.0, -10.0, 0.0), 0.0, "East")
for c in (c1, c2):
    lifting.apply_pose(sc, c, "Set up")
ld = lifting.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
lifting._update()
for x in (-4.0, 4.0):
    lifting_rig.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
for p in ld.points:
    p.length = 5.0
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
print("saved", sys.argv[2], fresing_render.bl_info["version"] if hasattr(fresing_render, "bl_info") else "")
