"""0666 B – where the 2 s of a door's swing change (and a leaf look change) go at 25,000 extra objects (cProfile,
top 25 by cumulative time). bpy module.

    ~/venv/bin/python tasks/0666/proofs/B/p5_profile_swing.py [swing|look|weather]
"""
import cProfile, os, pstats, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_doors as MD, maker_workshop as MW, maker_looks as ML, workspaces  # noqa

what = sys.argv[1] if len(sys.argv) > 1 else "swing"
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
me = bpy.data.meshes.new("tri")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("many")
for i in range(25000):
    coll.objects.link(bpy.data.objects.new(f"x{i}", me))
sc.collection.children.link(coll)
MW.new_from(sc, W.example())
bpy.context.view_layer.update()
fn = {"swing": lambda: MD.set_choices(sc, "o2", swing=120.0),
      "look": lambda: MW.set_opening(sc, "o2", material="door_steel RAL 5010"),
      "weather": lambda: ML.set_weather(sc, "old")}[what]
pr = cProfile.Profile()
pr.enable()
fn()
bpy.context.view_layer.update()
pr.disable()
pstats.Stats(pr).sort_stats("cumulative").print_stats(28)
