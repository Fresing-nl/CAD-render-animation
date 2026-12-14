"""(1) The plan's typed X / Y / Turn / Scale fields (More page) move the plan but not the walls drawn over it (0620b's
open point, still on main): the walls leave the plan. (2) Those plan fields and Fade are update= properties: each set
re-evaluates the whole scene (0498's floor) – timed with N other objects against the workshop's get / set field."""
import sys
import tempfile
import time

from _common import MW, W, bpy, scene, say
from fresing_render.blender import maker_plan

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
sc = scene()
maker_plan.set_up_test(sc, tempfile.mkdtemp(), "DXF")
MW.from_layer(sc, "A-WALL")
p = maker_plan.state(sc)
a0 = MW.get(sc).nodes[sorted(MW.get(sc).nodes)[0]]
l0 = maker_plan.floor_lines(sc)[0]
p.x = p.x + 5.0
l1 = maker_plan.floor_lines(sc)[0]
a1 = MW.get(sc).nodes[sorted(MW.get(sc).nodes)[0]]
say("FOUND" if abs(l1[1] - l0[1]) > 4.9 and a1 == a0 else "fine",
    f"typed plan X +5 m: a plan line moved {l1[1] - l0[1]:.2f} m, the workshop corner moved {a1[0] - a0[0]:.2f} m")
p.turn = p.turn + 0.3
a2 = MW.get(sc).nodes[sorted(MW.get(sc).nodes)[0]]
say("FOUND" if a2 == a0 else "fine", f"typed plan Turn +17°: the workshop corner moved {a2[0] - a0[0]:.2f} m")

me = bpy.data.meshes.new("tri")
coll = bpy.data.collections.new("many")
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"o{i}", me))
sc.collection.children.link(coll)
up = bpy.context.view_layer.update
up()


def timed(title, fn):
    ts = []
    for k in range(4):
        t0 = time.perf_counter()
        fn(k)
        up()
        ts.append(time.perf_counter() - t0)
    say("time", f"N={N} {title}: {min(ts) * 1000:.0f} ms")


timed("plan Fade slider step (update=)", lambda k: setattr(p, "fade", 0.5 + 0.1 * k))
timed("plan X typed (update=)", lambda k: setattr(p, "x", p.x + 0.1))
sc.fresing.maker.pick = "room " + MW.get(sc).rooms[0].id
timed("workshop room eaves (get / set, a rebuild in place)", lambda k: setattr(sc.fresing.maker, "room_eaves", 7.0 + k))
