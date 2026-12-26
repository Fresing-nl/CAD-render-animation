"""What workshop actions cost with N other objects in the scene (bpy module, one view-layer update after each, as the
UI's redraw does). Baseline = one plain empty moved + update (Blender's own floor).
    ~/venv/bin/python measure_big_scene.py [N]"""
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
lone = bpy.data.objects.new("lone", None)
sc.collection.objects.link(lone)
up = bpy.context.view_layer.update
up()


def timed(title, fn, reps=3):
    ts = []
    for k in range(reps):
        t0 = time.perf_counter()
        fn(k)
        up()
        ts.append(time.perf_counter() - t0)
    say("time", f"N={N} {title}: {min(ts):.3f} s (of {[round(t, 3) for t in ts]})")
    return min(ts)


timed("baseline: an empty moved", lambda k: setattr(lone, "location", (k, 0, 0)))
t0 = time.perf_counter()
MW.new_from(sc, W.example())
up()
say("time", f"N={N} make the example workshop (Full): {time.perf_counter() - t0:.3f} s")
mk = sc.fresing.maker
timed("corner B moved 0.5 m", lambda k: MW.move_corner(sc, "B", 26.5 + 0.5 * k, 0.0))
mk.pick = "room hall"
timed("room eaves typed", lambda k: setattr(mk, "room_eaves", 9.5 + k))
timed("room lamps none/highbay (lamp count changes)",
      lambda k: setattr(mk, "room_lamps", ("NONE", "HIGHBAY", "LINE")[k]))
timed("add a window (a new part = new object)",
      lambda k: MW.add_opening(sc, "wCD", 14.0 + 0.1 * k, "window"), reps=1)
timed("add a personnel door (0622a's door model)", lambda k: MW.add_opening(sc, "wAB", 14.0, "door"), reps=1)
timed("Detail Shell (parts go)", lambda k: setattr(mk, "detail", "SHELL"), reps=1)
timed("Detail Full (parts come back)", lambda k: setattr(mk, "detail", "FULL"), reps=1)
timed("Rebuild all", lambda k: MW.build(sc), reps=1)
# a corner move that makes a room appear: move E so wall B-E no longer closes...
timed("Place the machine (no model)", lambda k: MW.place_machine(sc, 10.0 + k, 5.0), reps=1)
t0 = time.perf_counter()
n = len(bpy.data.objects)
say("time", f"N={N} len(bpy.data.objects) = {n} in {time.perf_counter() - t0:.5f} s (the drag's live test)")
timed("Remove the workshop", lambda k: MW.remove(sc), reps=1)
