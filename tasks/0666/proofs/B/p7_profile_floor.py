"""0666 B – where the 3.5 s of Floor Used -> Clean go at 25,000 extra objects (cProfile, by cumulative and by own
time). bpy module.   ~/venv/bin/python tasks/0666/proofs/B/p7_profile_floor.py
"""
import cProfile, os, pstats, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_crane_a.step"), quality="draft")
me = bpy.data.meshes.new("tri")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("many")
for i in range(25000):
    coll.objects.link(bpy.data.objects.new(f"x{i}", me))
sc.collection.children.link(coll)
s = sc.fresing
s.env_detail = "DETAILED"
s.background = "WAREHOUSE"
bpy.context.view_layer.update()
pr = cProfile.Profile()
pr.enable()
s.env_floor = "CLEAN"
bpy.context.view_layer.update()
pr.disable()
st = pstats.Stats(pr)
st.sort_stats("cumulative").print_stats(30)
st.sort_stats("tottime").print_stats(12)
