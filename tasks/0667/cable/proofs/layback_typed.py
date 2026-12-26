"""0667 cable: is a typed layback the layback shown? (test lay line, sea on)

    ~/venv/bin/python tasks/0667/cable/proofs/layback_typed.py
"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy, addon_utils
import fresing_render
from fresing_render.blender import paths, paths_sea
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_lay.step"), quality="draft") == {"FINISHED"}
made = paths.set_up_lay_line(sc, tracks=("--tracks" in sys.argv))
name = made["cable"]
def show(tag):
    n = paths_sea.numbers(sc, paths.find(sc, name))
    it = paths.find(sc, name)
    print("%-34s typed layback %6.2f depth %5.1f weight %5.1f -> shown layback %7.3f top %6.2f" % (
        tag, it.sea_layback, paths_sea.depth(sc, it), paths_sea.weight(it), n["layback"], n["top"]))
show("start")
for d, L in ((20, 45), (40, 30), (40, 45), (50, 39), (20, 26)):
    paths.find(sc, name).sea_depth = float(d)
    paths.find(sc, name).sea_layback = float(L)
    show("depth %d then layback %d" % (d, L))
paths.find(sc, name).sea_weight = 30.0
show("then weight 30")
for i in range(3):
    paths.find(sc, name).sea_layback = 26.0 + (i + 1) * 1e-3
    show("layback typed again (%d)" % (i + 1))
n = paths_sea.numbers(sc, paths.find(sc, name))
print("height", n["height"], "hang_off", n["hang_off"], "angle", n["angle"])
