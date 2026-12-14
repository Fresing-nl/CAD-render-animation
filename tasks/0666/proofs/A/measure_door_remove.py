"""A door that opens taken out (Remove the opening / its kind changed to a window / Remove the workshop) with N other
objects: each joint removal updates the whole view layer (joints.remove -> joints._update), once per joint, per door."""
import sys
import time

from _common import MW, W, bpy, scene, say

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
sc = scene()
me = bpy.data.meshes.new("tri")
coll = bpy.data.collections.new("many")
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"o{i}", me))
sc.collection.children.link(coll)
bpy.context.view_layer.update()
MW.new_from(sc, W.example())
bpy.context.view_layer.update()
doors = sorted(MW._claims(MW.get(sc)))
say("info", f"the example's doors that open: {doors}")
for title, fn in (("remove one personnel door (o2)", lambda: MW.remove_opening(sc, "o2")),
                  ("a double door's kind -> window (o15)", lambda: MW.set_opening(sc, "o15", kind="window")),
                  ("Remove the workshop", lambda: MW.remove(sc))):
    t0 = time.perf_counter()
    fn()
    bpy.context.view_layer.update()
    say("time", f"N={N} {title}: {time.perf_counter() - t0:.3f} s")
