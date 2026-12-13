"""Prep 0532d probe 3 – 0550 row 22 repeated: "a brought winch's cable arrow and label sit at the crane's base". Two
models in one project, the cable drawn on the SECOND (the lay line beside a crane moved 9 m): where does the cable's
joint sit, and where does its arrow go?   ~/venv/bin/python tasks/0532d_prep/probe_row22.py"""
import os, sys, json, tempfile
import numpy as np
import bpy, addon_utils
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render
from fresing_render.blender import paths, build, joints
OUT = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_crane_a.step", quality="draft") == {"FINISHED"}
crane = build.model_roots(sc)[0]
crane.location.x += 9.0                                    # the first model moved, as in row 22
bpy.context.view_layer.update()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
bpy.context.view_layer.update()
roots = build.model_roots(sc)
OUT["roots"] = [r.name for r in roots]
made = paths.set_up_lay_line(sc, sea=False)
it = paths.find(sc, made["cable"])
j = joints.find(sc, it.joint)
mo = j.motion
base = mo.parent
while base is not None and base.parent is not None and not base.get(build.PROP_NAME, "").startswith("TEST"):
    base = base.parent
r = build.model_root_of(it.part)
OUT["cable_part"] = it.part.name
OUT["cable_part_parent"] = it.part.parent.name if it.part.parent else None
OUT["cable_part_root"] = r.name if r is not None else None
OUT["joint_parent_chain"] = []
p = mo
while p is not None:
    OUT["joint_parent_chain"].append(p.name)
    p = p.parent
OUT["joint_at"] = [round(v, 2) for v in mo.matrix_world.translation]
OUT["crane_root_at"] = [round(v, 2) for v in crane.matrix_world.translation]
line = paths.shape_now(sc, it)
OUT["cable_start"] = [round(float(v), 2) for v in line[0]] if len(line) else None
OUT["joint_to_cable_start_m"] = round(float(np.linalg.norm(np.array(mo.matrix_world.translation) - line[0])), 2) if len(line) else None
print("RESULT " + json.dumps(OUT))
