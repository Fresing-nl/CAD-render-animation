"""0667 cable: the lay line made fresh at 40 m / layback 30, with and without the tensioners' grips.

    ~/venv/bin/python tasks/0667/cable/proofs/layback_fresh.py
"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy, addon_utils
import fresing_render
from fresing_render.blender import paths, paths_sea, flex
for tracks in (False, True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not tracks:
        fresing_render.register()
    flex.forget(); paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = tempfile.mkdtemp()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_lay.step"), quality="draft") == {"FINISHED"}
    made = paths.set_up_lay_line(sc, depth=40.0, layback=30.0, tracks=tracks)
    n = paths_sea.numbers(sc, paths.find(sc, made["cable"]))
    print("tracks=%s grips=%d: typed layback 30.00 at 40 m -> shown %.3f, top %.2f kN" % (
        tracks, len(made["grips"]), n["layback"], n["top"]))
