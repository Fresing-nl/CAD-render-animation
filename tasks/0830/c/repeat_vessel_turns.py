"""Task 0830c row 1: with Vessel motion on, Build makes the drum, sheaves and rollers of a cable turn too little.

    cd <a checkout>; ~/venv/bin/python <this>      (the lay line test model test_lay.step, 10 s at 12 m/min)"""
import math
import os
import sys

import bpy
import addon_utils

sys.path.insert(0, os.getcwd())
import fresing_render  # noqa: E402
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, joints, paths  # noqa: E402
sc = bpy.context.scene
sc.fresing.out_folder = "/tmp/repeat_vessel"
bpy.ops.fresing.import_step(filepath="fresing_render/data/test_lay.step", quality="draft")
paths.set_up_lay_line(sc)
f = sc.fresing
f.env_detail, f.background = "SIMPLE", "SEA"
wheels = [c.joint for it in f.cables for c in it.contacts if c.joint]
for strength in (0.0, 50.0, 100.0):
    animation.clear_keys(sc)
    f.vessel.enabled = strength > 0.0
    f.vessel.strength = strength or 100.0
    animation.bake(sc, f.animations[0])
    sc.frame_set(sc.frame_end)
    get = {j.name: j for j in f.joints}
    print("RESULT vessel motion", f"{strength:.0f} %", "paid out", round(joints.get_value(get[f.cables[0].joint]), 2), "m:",
          [(n, round(math.degrees(joints.get_value(get[n])))) for n in wheels])
