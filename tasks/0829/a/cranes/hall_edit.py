"""Lift and move made, then the hall is changed (front-left wall moved out 6 m / eaves lowered): where does the motion end now?"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)); sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import bpy, fresing_render
fresing_render.register()
from test_maker_cranes_page import _hall, _mods, _draw
from fresing_render.blender import workshop_crane as WC
MW, MC, K, P = _mods()
MC._machine_box = lambda _s: ((13.5, 8, 0), (16.5, 10, 2.5))
def end(sc, what):
    lm = sc.fresing.lead_motions[-1]; lm.position = 100.0; bpy.context.view_layer.update()
    h = WC.hook_point(sc, MC.roots(sc)["k1"]); print(f"  {what}: hook ends at x {h.x:.2f} y {h.y:.2f} z {h.z:.2f}; machine x 13.5..16.5, y 8..10, top 2.50; line {K.problem_line(sc,'k1')!r}, crash {MC.crash_line(sc,'k1')!r}, motions {len(sc.fresing.lead_motions)}")
    lm.position = 0.0
for what, f in (("the x = 0 wall 6 m further out", lambda sc: [MW.move_corner(sc, n, -6.0, y) for n, (x, y) in list(MW.get(sc).nodes.items()) if abs(x) < 1e-6]),
                ("eaves 8 -> 11 m", lambda sc: MW.set_room(sc, "r1", eaves=11.0)), ("eaves 8 -> 6 m", lambda sc: MW.set_room(sc, "r1", eaves=6.0))):
    sc = _hall(30.0, 18.0); MC.add(sc, "r1", capacity_t=10, girders=2); MC.lift_and_move(sc, "k1"); print(what); end(sc, "before")
    f(sc); end(sc, "after ")
    texts = [str(x) for x in _draw(sc) if any(w in str(x) for w in ("again", "Lift and move", "over the machine"))]; print("  page:", texts[:4])
