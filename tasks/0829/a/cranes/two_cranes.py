"""Overhead cranes in the Workshop maker: two on one runway in a short hall; Add crane pressed twice in one room.
The parked bridges' real shapes (core parts, placed by the app's own matrix) are compared, not the app's sums. No Blender."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)))
from fresing_render.core import workshop as W, workshop_crane as C, workshop_runway as R


def hall(l, w, eaves=7.0):
    return W.rectangle(l, w, eaves=eaves, name="Hall", doors=False)


def bridge_box(p, along):
    """The parked bridge + trolley: (low, high) along the runway, from the shapes."""
    v = np.concatenate([q.mesh.v for g in ("bridge", "trolley") for q in C.parts(p.crane)[g]])
    m = np.array(p.matrix)
    x = (v @ m[:3, :3].T + m[:3, 3])[:, :2] @ along
    return x.min(), x.max()


def runs(p):
    (a, b) = np.array(p.rails[0])
    return (b - a) / np.linalg.norm(b - a)


print("1. two cranes on ONE runway (second = same size, as the button makes it)")
for l, w, q, g in ((10, 7, 5, 1), (8, 7, 5, 1), (7.5, 7, 5, 1), (7, 6.8, 5, 1), (12, 9, 20, 2), (10, 9, 20, 2), (9, 8.9, 20, 2), (12, 11, 50, 2),
                   (11, 10.5, 50, 2)):
    ws = hall(float(l), float(w))
    room = ws.rooms[0].id
    e = R.new_entry(ws, room, capacity_t=q, girders=g)
    e["cranes"].append({"capacity_t": q, "girders": g, "name": "Overhead crane 2"})
    ws.cranes.append(e)
    a, b = R.plan(ws)
    if not a.made:
        print(f"  hall {l} x {w} m, 2 x {q} t: not made: {[q.sentence() for q in a.problems]}")
        continue
    d = runs(a)
    (a0, a1), (b0, b1) = bridge_box(a, d), bridge_box(b, d)
    over = min(a1, b1) - max(a0, b0)
    print(f"  hall {l} x {w} m, 2 x {q} t: bridge 1 at {a0:.2f}..{a1:.2f}, bridge 2 at {b0:.2f}..{b1:.2f}: "
          f"{'INSIDE EACH OTHER by %.2f m' % over if over > 0 else 'apart %.2f m' % -over}; travel of bridge 1 "
          f"{C.sizes(a.crane).limits['bridge'][1]:.2f} m; the app says {[q.sentence() for q in W.check(ws)] or 'Fits.'}")
print("2. Add crane pressed twice in the same 30 x 18 m room = two runways")
ws = hall(30.0, 18.0)
for _ in range(2):
    ws.cranes.append(R.new_entry(ws, ws.rooms[0].id, capacity_t=10, girders=2))
for p in R.plan(ws):
    print(f"  {p.id}: rails {[tuple(round(float(x), 2) for x in q) for r in p.rails for q in r]}, height "
          f"{p.crane.rail_z:.2f}, parked bridge {tuple(round(float(x), 2) for x in bridge_box(p, runs(p)))}")
print("  the app says", [q.sentence() for q in W.check(ws)] or "Fits.")
print("3. plate of the overhead crane:", {t: C.capacity_text(t) for t in (4.996, 9.999, 2.475, 6.3)})
