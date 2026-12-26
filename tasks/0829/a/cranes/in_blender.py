"""The same with the real buttons (Blender as a module), and Lift and move when the hook cannot get over the machine."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import bpy, fresing_render
from mathutils import Vector
fresing_render.register()
from test_maker_cranes_page import _hall, _mods
from fresing_render.blender import build, workshop_crane as WC
MW, MC, K, P = _mods()

print("A. Add crane pressed twice")
sc = _hall(30.0, 18.0)
bpy.ops.fresing.ws_crane_add(); bpy.ops.fresing.ws_crane_add()
bpy.context.view_layer.update()
for cid, r in sorted(MC.roots(sc).items()):
    print("  ", cid, r.name, "at", tuple(round(x, 2) for x in r.matrix_world.translation), "hook",
          tuple(round(x, 2) for x in WC.hook_point(sc, r)), "line:", K.problem_line(sc, cid))
MW.state(sc).pick = "crane k1"
print("   Lift and move k1:", bpy.ops.fresing.ws_crane_lead(), "warning:", repr(MC.crash_line(sc, "k1")))

print("B. Second crane in a 7.5 x 7 m room")
sc = _hall(7.5, 7.0, 7.0)
bpy.ops.fresing.ws_crane_add(); bpy.ops.fresing.ws_crane_second()
bpy.context.view_layer.update()
for cid, r in sorted(MC.roots(sc).items()):
    print("  ", cid, "hook", tuple(round(x, 2) for x in WC.hook_point(sc, r)), "line:", K.problem_line(sc, cid))

print("C. Lift and move: machine box high / in a corner")
for what, size, at, eaves in (("tall machine 4 m high, eaves 6 m", (3, 2, 4), (15, 9), 6.0),
                       ("taller machine 5 m high, eaves 6 m", (3, 2, 5), (15, 9), 6.0),
                       ("machine 1 m from the side wall", (3, 1.6, 2), (15, 1.9), 8.0),
                       ("machine 2 m from the end wall", (3, 2, 2), (28, 9), 8.0),
                       ("machine outside the hall", (3, 2, 2), (15, 30), 8.0)):
    sc = _hall(30.0, 18.0, eaves)
    MC.add(sc, MW.get(sc).rooms[0].id, capacity_t=10, girders=2)
    orig = MC._machine_box
    x0, y0 = (min(n[i] for n in MW.get(sc).nodes.values()) for i in (0, 1))
    lo = (x0 + at[0] - size[0] / 2, y0 + at[1] - size[1] / 2, 0.0); hi = (lo[0] + size[0], lo[1] + size[1], size[2])
    MC._machine_box = lambda _s: (lo, hi)
    try:
        MW.state(sc).pick = "crane k1"
        pick, place, words = MC.lift_points(sc, "k1")
        lm, words = MC.lift_and_move(sc, "k1")
        lm.position = 100.0; bpy.context.view_layer.update()
        h = WC.hook_point(sc, MC.roots(sc)["k1"])
        off = ((h.x - place.x) ** 2 + (h.y - place.y) ** 2) ** .5
        print(f"   {what}: hook ends {off:.2f} m beside the machine's middle, seat {h.z:.2f} m, machine's top {hi[2]:.2f} m "
              f"({h.z - hi[2]:+.2f}); the app says: the hook {words} | line: {K.problem_line(sc, 'k1')} | crash: {MC.crash_line(sc,'k1')!r}")
    finally:
        MC._machine_box = orig
