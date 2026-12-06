import os, sys, time, cProfile, pstats, tempfile
sys.path.insert(0, "/home/user/CAD-render-animation")
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import bpy, addon_utils
import fresing_render
from fresing_render.blender import import_settings as IS, ops_import, copy
tmp = tempfile.mkdtemp()
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
fresing_render.register(); ops_import.use_cache_root(os.path.join(tmp, "cache"))
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    bpy.ops.fresing.import_step(filepath="/home/user/CAD-render-animation/tests/data/test_crane_a.step", quality="draft")
    return bpy.context.scene
N = int(sys.argv[1])
sc = fresh()
me = bpy.data.meshes.new("filler"); me.from_pydata([(0,0,0),(1,0,0),(0,1,0)], [], [(0,1,2)])
for i in range(N):
    sc.collection.objects.link(bpy.data.objects.new(f"F{i}", me))
a = os.path.join(tmp, "big.blend"); bpy.ops.wm.save_as_mainfile(filepath=a)
sc = fresh()
pr = cProfile.Profile(); pr.enable()
t = time.perf_counter(); copy.read_project(a, again=True); print("READ", N, round(time.perf_counter() - t, 2))
pr.disable()
pstats.Stats(pr).sort_stats("tottime").print_stats(6)
