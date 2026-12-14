"""Where the time goes when the workshop is made and removed with N other objects (cProfile, bpy module)."""
import cProfile
import pstats
import sys
import time

from _common import MW, W, bpy, scene, say

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
sc = scene()
me = bpy.data.meshes.new("tri")
me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("many")
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"o{i}", me))
sc.collection.children.link(coll)
bpy.context.view_layer.update()
for title, fn in (("make", lambda: MW.new_from(sc, W.example())), ("remove", lambda: MW.remove(sc))):
    pr = cProfile.Profile()
    t0 = time.perf_counter()
    pr.enable()
    fn()
    pr.disable()
    say("time", f"N={N} {title}: {time.perf_counter() - t0:.3f} s")
    st = pstats.Stats(pr)
    st.sort_stats("tottime").print_stats(6)
# one object removed alone, and batch_remove of 30 objects, for comparison
obs = [bpy.data.objects.new(f"x{i}", None) for i in range(31)]
for o in obs:
    sc.collection.objects.link(o)
t0 = time.perf_counter()
bpy.data.objects.remove(obs[0])
say("time", f"N={N} bpy.data.objects.remove of ONE object: {time.perf_counter() - t0:.3f} s")
t0 = time.perf_counter()
bpy.data.batch_remove(obs[1:])
say("time", f"N={N} bpy.data.batch_remove of 30 objects: {time.perf_counter() - t0:.3f} s")
