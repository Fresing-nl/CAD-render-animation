"""The lead reviewer's own short repeats of the workshop helper's worst findings (1, 2, 3, 4)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "site"))
from common import *
MPR, WP = mod("maker_presets"), __import__("fresing_render.core.workshop_presets", fromlist=["x"])
from fresing_render.core import workshop_steel as ST
def shape(ws): return dict(rooms=len(ws.rooms), yards=[[tuple(round(v, 1) for v in p) for p in y["points"]] if isinstance(y, dict) else y for y in (ws.yards or [])])
import copy
def yards(ws): return [y["points"] if isinstance(y, dict) else getattr(y, "points", y) for y in ws.yards]
def middle(r, ws): return tuple(round(float(np.mean([p[i] for p in ws.room_polygon(r)])), 1) for i in (0, 1)) if hasattr(ws, "room_polygon") else None
print("1 a workshop saved with a yard, then added beside itself")
sc = scene(); hills(sc); MS.add(sc, "hall", 0., 0.); MS.draw_yard(sc, [(16, -6), (30, -6), (30, 6), (16, 6)])
a = W.from_data(W.to_data(MW.get(sc))); b = copy.deepcopy(a)
moved = WP.placed(copy.deepcopy(b), to=(50.0, 0.0), about=(0.0, 0.0))
print("   placed 50 m further: hall corners x", sorted({round(n[0], 1) for n in moved.nodes.values()}), "| yard", yards(moved))
got = WP.merge(a, moved); m = got[0]; print("   merged: rooms", len(m.rooms), "(1 + 1) yards", len(m.yards), "(1 + 1) | problems said:", [p.sentence() for p in W.check(m)])
print("2 a hall added so that it shares a wall: middle of each door on the shared wall x = 15")
def door_at(ws, o):
    w = ws.wall(o.wall); p, q = ws.nodes[w.a], ws.nodes[w.b]; L = math.dist(p, q); return tuple(round(p[i] + (q[i] - p[i]) * o.at / L, 2) for i in (0, 1))
sc = scene(); MPR.use(sc, WP.builtin("ASSEMBLY", size=(30, 20, 9))); n = len(MW.get(sc).openings)
add = WP.builtin("ASSEMBLY", size=(24, 20, 9)); alone = WP.placed(copy.deepcopy(add), to=WP.beside(MW.get(sc), add), about=(0, 0))
MPR.use(sc, add, how="add", where="beside"); ws = MW.get(sc)
print("   as saved:", [(o.kind, door_at(alone, o)) for o in alone.openings if o.kind != "window"]); print("   stands  :", [(o.kind, door_at(ws, o)) for o in ws.openings[n:] if o.kind != "window"])
