"""What a drawn train vehicle really measures, beside the real one (task 0905b; ``tasks/0905/REF-looks.md`` says where each number comes from).

    ~/venv/bin/python tests/train_measure.py            the tables for the picture page: sizes, steps in depth"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402,F401  (brings mathutils)
import numpy as np  # noqa: E402

# what, the real size in mm, where it is from: O = published, S = standard, P = measured in photos (± 50), and how far ours may be from it
LOCO = [("Length over buffers", 18980, "O", 5), ("Height, pantographs down", 4248, "O", 60), ("Width over the handrails", 3012, "O", 30), ("Bogie middles apart", 9500, "O", 2), ("Axles in a bogie apart", 3000, "O", 2),
        ("Wheel", 1250, "O", 2), ("Wheels, back to back", 1360, "S", 2), ("Wheel rim, width", 135, "S", 6), ("Buffer middles apart", 1750, "S", 2), ("Buffer middles above the rail", 1055, "S", 10), ("Buffer head, width", 450, "S", 10),
        ("Buffer head, height", 340, "S", 10), ("Buffer, length", 620, "S", 15), ("Head lamps apart", (1000, 9999), "S", 0), ("Head lamps above the rail", (1500, 2000), "S", 0), ("Tail lamps above the rail", (1500, 2000), "S", 0), ("Contact head, width", 1950, "S", 10),
        ("Cab roof above the rail", 3860, "P", 20), ("Machine roof above the rail", 3550, "P", 20), ("Door, width", 660, "P", 30), ("Door, height", 1640, "P", 30), ("Door window, width", 430, "P", 30), ("Door window, height", 570, "P", 30),
        ("Handrails, length", 1730, "P", 30), ("Lower edge of the body above the rail", 1340, "P", 40), ("Lower edge of the frame above the rail", 950, "P", 20)]

WAGON = [("Length over buffers", 19740, "O", 5), ("Bogie middles apart", 14200, "O", 2), ("Axles in a bogie apart", 1800, "O", 2), ("Wheel", 920, "O", 2), ("Wheels, back to back", 1360, "S", 2), ("Containers stand on, above the rail", 1155, "O", 2),
         ("Frame between the buffer plates, length", (18400, 18600), "O", 0), ("Buffer middles above the rail", 1055, "S", 10), ("40 ft container, length", 12192, "S", 3), ("20 ft container, length", 6058, "S", 3), ("Container, width", 2438, "S", 2),
         ("Container, height", 2591, "S", 2), ("Pins for a 40 ft container, apart", 11985, "S", 10), ("Number on a container, height of a letter", (100, 9999), "S", 0)]


def loco(design="rail_electric"):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F
    sp = V.new(F.module("start", design.removeprefix("rail_")).kind, design=design)
    lay = F.FRAME.layout(sp)
    return lay, [(p, modular.placed(modular.model_of(p, "close", False, F.BUDGET), p)) for p in lay.pieces()]


def box(pieces, *names, x=None, y=None, z=None, whole=False):
    """The box round the points of the parts of these names, those inside x / y / z ranges, metres."""
    Q = [q.V for _p, m in pieces for q in m.parts if (q.name in names if whole else q.name.startswith(names))]
    assert Q, names
    Q = np.concatenate(Q)
    for i, r in enumerate((x, y, z)):
        Q = Q if r is None else Q[(Q[:, i] >= r[0]) & (Q[:, i] <= r[1])]
    assert len(Q), names
    return Q.min(0), Q.max(0)


def sizes(design="rail_electric") -> dict:
    """{what: millimetres} for ``LOCO``."""
    lay, ps = loco(design)
    b = lambda *n, **k: box(ps, *n, **k)                                                                    # noqa: E731
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    all_ = box(ps, "")
    left, front = (.3, 3), (lay.length / 2 - 1.2, lay.length)
    head, tread, rail = b("BUFFER HEAD", y=left, x=front), b("WHEEL TREAD", y=(0, 2), x=(4, 8)), b("DOOR RAIL", y=left, x=(5, 8))
    lamps, door, pane, contact = b("HEAD LAMP LENS", x=(7, 11), z=(1.85, 2.6)), b("CAB DOOR", y=left, x=(4, 9)), b("DOOR GLASS", y=left, x=(4, 9), whole=True), b("PANTO HORN")
    side = b("FRAME SIDE", x=(-6, 6))
    lamp = b("HEAD LAMP LENS", y=left, x=(7, 11), z=(1.85, 2.6))
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()}) if hasattr(lay.axle_list()[0], "x") else sorted({round(float(q[0]), 3) for q in lay.axle_list()})
    wheel = b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))
    return {"Length over buffers": span(all_, 0), "Height, pantographs down": all_[1][2] * 1000, "Width over the handrails": span(b("DOOR RAIL"), 1), "Bogie middles apart": (ax[-1] + ax[-2] - ax[0] - ax[1]) * 500,
            "Axles in a bogie apart": (ax[-1] - ax[-2]) * 1000, "Wheel": tyre(ps, wheel), "Wheels, back to back": wheel[0][1] * 2000, "Wheel rim, width": span(wheel, 1), "Buffer middles apart": (head[0][1] + head[1][1]) * 1000,
            "Buffer middles above the rail": (head[0][2] + head[1][2]) * 500, "Buffer head, width": span(head, 1), "Buffer head, height": span(head, 2), "Buffer, length": (head[1][0] - b("BUFFER FLANGE", y=left, x=front)[0][0]) * 1000,
            "Head lamps apart": (lamp[0][1] + lamp[1][1]) * 1000, "Head lamps above the rail": (lamps[0][2] + lamps[1][2]) * 500, "Tail lamps above the rail": sum(q[2] for q in b("HEAD LAMP GLASS", x=(7, 11))) * 500, "Contact head, width": span(contact, 1),
            "Cab roof above the rail": b("CAB SIDE")[1][2] * 1000, "Machine roof above the rail": b("ROOF HATCH")[1][2] * 1000, "Door, width": span(door, 0), "Door, height": span(door, 2), "Door window, width": span(pane, 0), "Door window, height": span(pane, 2),
            "Handrails, length": span(rail, 2), "Lower edge of the body above the rail": b("CAB SIDE")[0][2] * 1000, "Lower edge of the frame above the rail": side[0][2] * 1000}



def wagon_sizes(design="rail_container_60") -> dict:
    """{what: millimetres} for ``WAGON``."""
    lay, ps = loco(design)
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    wheel = box(ps, "WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))
    span = lambda q, i: (q[1][i] - q[0][i]) * 1000                                                           # noqa: E731
    c40, c20 = ([(p, m) for p, m in ps if p.module.id == n][:1] for n in ("c40", "c20"))
    big, small, head = box(c40, "CORNER CASTING"), box(c20, "CORNER CASTING"), box(ps, "BUFFER HEAD")
    digits, P = box(c40, "BOX NUMBER", y=(1.2, 1.3)), sorted({round(float(q.V[:, 0].mean()), 3) for p, m in ps if p.module.id == "containers" for q in m.parts if q.name == "CONTAINER PIN"})
    near = lambda x: min(P, key=lambda q: abs(q - x))                                                        # noqa: E731
    pins = near(big[1][0] - .1035) - near(big[0][0] + .1035)
    return {"Length over buffers": span(box(ps, ""), 0), "Bogie middles apart": (ax[-1] + ax[-2] - ax[0] - ax[1]) * 500, "Axles in a bogie apart": (ax[-1] - ax[-2]) * 1000, "Wheel": tyre(ps, wheel), "Wheels, back to back": wheel[0][1] * 2000,
            "Containers stand on, above the rail": big[0][2] * 1000, "Frame between the buffer plates, length": span(box(ps, "LONG BEAM", "END BEAM"), 0), "Buffer middles above the rail": (head[0][2] + head[1][2]) * 500, "40 ft container, length": span(big, 0),
            "20 ft container, length": span(small, 0), "Container, width": span(big, 1), "Container, height": span(big, 2), "Pins for a 40 ft container, apart": pins * 1000,
            "Number on a container, height of a letter": span(digits, 2)}


def tyre(ps, wheel):
    """The wheel where it rolls: across the tread 70 mm outside the back of the flange, the middle of the rail's head."""
    P = np.concatenate([q.V for _p, m in ps for q in m.parts if q.name.startswith("WHEEL TREAD")])
    c = (wheel[0] + wheel[1]) / 2
    P = P[(np.abs(P[:, 0] - c[0]) < .7) & (P[:, 1] > 0)]
    y, r = P[:, 1].round(4), np.linalg.norm(P[:, [0, 2]] - c[[0, 2]], axis=1)
    ys = np.unique(y)
    return float(np.interp(wheel[0][1] + .070, ys, [r[y == q].max() for q in ys])) * 2000


# steps in depth: what, from where one looks, the point, the piece in front, the piece behind it, at least so many millimetres
STEPS = [("Windscreen behind its black frame", "front", (.62, 2.545), "SCREEN MASK", "WINDSCREEN", 12), ("Cowl with the wiper bearings behind the frame", "front", (.62, 2.395), "SCREEN MASK", "COWL", 30),
         ("Grille blades behind their frame", "front", (.30, 2.02), "HATCH", "GRILLE BLADE", 15), ("Dark behind the grille", "front", (.30, 2.02), "HATCH", "GRILLE", 60), ("Lamp behind its cover", "front", (1.128, 1.965), "HEAD LAMP COVER", "HEAD LAMP REFLECTOR", 40),
         ("Steel beam behind the buffer boxes", "front", (.40, 1.0), "BUFFER BOX FRONT", "END BEAM", 100), ("Buffer head before the box", "front", (.875, 1.05), "BUFFER HEAD", "BUFFER BOX FRONT", 400),
         ("Door glass behind the side", "side", (6.72, 3.08), "CAB DOOR", "DOOR GLASS", 12), ("Bowl behind the door handle", "side", (6.95, 1.90), "CAB DOOR", "DOOR HANDLE BOWL", 15), ("Handrail before the side", "side", (6.295, 2.0), "DOOR RAIL", "CAB SIDE", 50),
         ("Step in the frame", "side", (6.74, 1.24), "FRAME SIDE", "POCKET", 120), ("Frame behind the side", "side", (3.0, 1.15), "BODY SIDE", "FRAME SIDE", 8),         ("Roof louvres in their frame", "side", (5.30, 3.35), "LOUVRE POST", "LOUVRE BLADE", 15), ("Bogie frame behind the side", "side", (4.75, .96), "FRAME SIDE", "BOGIE SIDE", 200), ("Wheel behind the bogie frame", "side", (5.70, .62), "BOGIE SIDE", "WHEEL", 100)]


def steps(design="rail_electric") -> list:
    """[(what, how far apart in mm, at least)]: rays from in front or from the left, the first hit on each of the two pieces nearest the point."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    _lay, ps = loco(design)
    out = []
    for what, way, at, first, second, least in STEPS:
        d, got = (0, 1) if way == "front" else (1, 0), []
        for name in (first, second):
            best = None
            for _p, m in ps:
                for q in m.parts:
                    if q.name != name:
                        continue
                    tree = BVHTree.FromPolygons(q.V.tolist(), q.T.tolist())
                    for r in np.arange(0, .26, .02):
                        for a in np.linspace(0, 6.283, 1 if r == 0 else 16, endpoint=False):
                            o = [0.0, 0.0, at[1] + r * np.sin(a)]
                            o[d[0]], o[d[1]] = 12.0, at[0] + r * np.cos(a)
                            hit = tree.ray_cast(Vector(o), Vector((-1, 0, 0) if way == "front" else (0, -1, 0)))
                            if hit[0] is not None and hit[0][d[0]] > 0 and (best is None or r < best[0] or r == best[0] and hit[0][d[0]] > best[1]):
                                best = (r, hit[0][d[0]])
                        if best and best[0] <= r:
                            break
            got.append(best and best[1])
        out.append((what, None if None in got else round((got[0] - got[1]) * 1000), least))
    return out


def table(got=None, rows=None):
    got, rows = got or sizes(), rows or LOCO
    out = []
    for n, real, src, most in rows:
        ours = round(float(got[n]))
        off = ours - real if not isinstance(real, tuple) else min(0, ours - real[0]) + max(0, ours - real[1])
        out.append((n, real, ours, off, src, abs(off) <= most))
    return out


if __name__ == "__main__":
    for n, real, ours, off, src, good in table():
        print(f"{n:44s} {real if isinstance(real, int) else ' - '.join(map(str, real)):>12} {ours:7,d} {off:+5d}  {src}{'' if good else '  !!'}")
    for n, real, ours, off, src, good in table(wagon_sizes(), WAGON):
        print(f"{n:44s} {real if isinstance(real, int) else ' - '.join(map(str, real)):>12} {ours:7,d} {off:+5d}  {src}{'' if good else '  !!'}")
    for what, mm, least in steps():
        print(f"{what:48s} {mm!s:>6}  (at least {least}){'' if mm is not None and mm >= least else '  !!'}")
