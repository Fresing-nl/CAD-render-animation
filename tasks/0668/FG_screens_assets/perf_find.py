"""0668 F: cost of screens.find(key) (called by the Shape modal at every mouse event and by its draw handler at every
redraw) on a file with many part objects. bpy module.
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/perf_find.py"""
import os, sys, time, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy, addon_utils
import fresing_render
from fresing_render.blender import build, ops_import, screens
ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests/data/test_decals_a.step"), quality="draft") == {"FINISHED"}
sc = bpy.context.scene
panel = next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")
it = screens.add(panel, 5, (0.2, 0.15, 0.01), (0, 0, 1))
key = it.key
for N in (0, 25000):
    if N:
        me = bpy.data.meshes.new("dummy")
        coll = sc.collection
        for i in range(N):
            o = bpy.data.objects.new(f"P{i}", me)
            o[build.PROP_KIND] = "part"
            coll.objects.link(o)
    t = time.perf_counter()
    for _ in range(10):
        screens.find(key)
    dt = (time.perf_counter() - t) / 10
    t = time.perf_counter()
    for _ in range(5):
        screens.objects_of(screens.find(key)[1])
    dt2 = (time.perf_counter() - t) / 5
    print(f"objects={len(bpy.data.objects)}: find(key) {dt*1000:.1f} ms, objects_of {dt2*1000:.1f} ms")
