"""How far a machine drawn after a real one lies from it (task 0891b): panes, outlines, steps in depth.

    ~/venv/bin/python tools/machine_measure.py forklift_diesel --out tasks/0891_page/b/forklift_measures.json

The real numbers were read from the maker's side and top view on its data sheet, scaled by the sheet's own wheelbase, height and width (metres; x forward from
the front axle, z up, y to the left). Ours are measured on the finished mesh at Close-up, not taken from the recipe."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402

SX, SZ, SY = 2.030 / 800, 2.414 / 938, 1.446 / 546                                    # metres for a step on the sheet: along, up, across
_side = lambda P: [((1000 - x) * SX, (995 - y) * SZ) for x, y in P]                    # noqa: E731
_top = lambda P: [((801 - x) * 2.030 / 800, (396 - y) * SY) for x, y in P]             # noqa: E731
REAL = {"forklift_diesel": {
    "guard": _side([(1026, 640), (1042, 545), (1075, 430), (1120, 283), (1165, 172), (1196, 122), (1238, 98), (1400, 85), (1500, 80), (1585, 100), (1642, 152), (1700, 292), (1770, 450), (1783, 478)]),
    "opening": _side([(1064, 645), (1085, 560), (1122, 425), (1160, 292), (1200, 185), (1222, 142), (1262, 117), (1400, 105), (1510, 103), (1533, 122), (1552, 280), (1580, 505)]),
    "rear": _side([(1800, 490), (1870, 512), (1930, 530), (1963, 546), (1965, 565), (1962, 618), (1995, 655), (1996, 700), (1993, 760), (1986, 845), (1960, 876), (1936, 893)]),
    "arch": _side([(1645, 893), (1636, 815), (1660, 755), (1702, 716), (1770, 697), (1840, 691), (1900, 702), (1940, 730), (1957, 790)]),
    "plan": _top([(1000, 130), (1300, 130), (1440, 128), (1560, 128), (1650, 133), (1700, 160), (1745, 215), (1775, 280), (1792, 350), (1796, 396)]),
    "post": ((1042, 545), (1165, 172)),
    "sheet": {"Length to the fork face": 3051, "Wheelbase": 2030, "Width over the front tyres": 1446, "Width over the body": 1410, "Height of the guard": 2414, "Mast lowered": 2425, "Mast raised (3.1 m lift)": 4023, "Front track": 1221, "Rear track": 1123,
              "Fork: length": 1200, "Fork: width": 120, "Fork: thickness": 50, "Clearance under the mast": 158, "Tyre: diameter": 735}}}


def outline(parts, axes):
    """The outer border of some parts seen along an axis -> polygon."""
    from fresing_render.core.vehicles.kit import m3
    tris = []
    for p in parts:
        a = p.V[p.T][:, :, axes]
        u, w = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
        s = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
        a[s < 0] = a[s < 0][:, ::-1]
        tris += [t for t in a[np.abs(s) > 1e-9]]
    C = m3.CrossSection.batch_boolean([m3.CrossSection([t]) for t in tris], m3.OpType.Add)
    return sorted((np.asarray(q) for q in C.to_polygons()), key=lambda q: -abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])))


def far(P, Q):
    """Of each point of P the distance to the closed line Q."""
    A = np.asarray(Q, float)
    d = np.roll(A, -1, 0) - A
    t = np.clip(np.einsum("pij,ij->pi", np.asarray(P, float)[:, None] - A[None], d) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    return np.linalg.norm(np.asarray(P, float)[:, None] - (A[None] + t[:, :, None] * d[None]), axis=2).min(1)


def dense(P, step=.01):
    P = np.asarray(P, float)
    return np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / step)), endpoint=False) for a, b in zip(P[:-1], P[1:])] + [P[-1:]])


def at_height(P, z, closed=True):
    """Where a line crosses a height -> its x at every crossing."""
    P = np.asarray(P, float)
    Q = np.roll(P, -1, 0) if closed else P[1:]
    P = P if closed else P[:-1]
    on = (P[:, 1] - z) * (Q[:, 1] - z) <= 0
    on &= P[:, 1] != Q[:, 1]
    a, b = P[on], Q[on]
    return a[:, 0] + (b[:, 0] - a[:, 0]) * (z - a[:, 1]) / (b[:, 1] - a[:, 1])


def forklift():
    from fresing_render.core.vehicles import machine_kit as K
    R = REAL["forklift_diesel"]
    m, up = K.machine("forklift_diesel", "close"), K.machine("forklift_diesel", "close", lift=1.0)
    of = lambda *names: [p for p in m.parts if p.name in names]                          # noqa: E731
    left = lambda ps: [p for p in ps if p.V[:, 1].min() > 0]                             # noqa: E731
    rows, lines, sizes = [], {}, []
    add = lambda what, real, ours, unit="mm": rows.append([what, round(float(real), 1), round(float(ours), 1), round(float(ours - real), 1), unit])          # noqa: E731
    span = lambda ps, ax: (min(p.V[:, ax].min() for p in ps), max(p.V[:, ax].max() for p in ps))                                       # noqa: E731
    # ---- the sheet's own sizes
    S = R["sheet"]
    body, fork = of("COUNTERWEIGHT", "SIDE COVER", "SILL", "FIN BODY", "TOP COVER"), of("FORK", "FORK TIP")
    shank = at_height(outline(left(of("FORK")), [0, 2])[0], .35)
    face = shank.max()
    tyres = [p for p in m.parts if p.name in ("TYRE", "TYRE BLOCK")]
    ours = {"Length to the fork face": face - span(body, 0)[0], "Wheelbase": m.axles[0].x - m.axles[1].x, "Width over the front tyres": np.ptp(span([p for p in tyres if p.node.startswith("wheel_f")], 1)),
            "Width over the body": np.ptp(span(body, 1)), "Height of the guard": span(of("GUARD", "GUARD BEAM", "ROOF BOX"), 2)[1], "Mast lowered": span(of("MAST RAIL", "INNER RAIL"), 2)[1],
            "Mast raised (3.1 m lift)": span([p for p in up.parts if p.name == "INNER RAIL"], 2)[1], "Front track": 2 * m.axles[0].y, "Rear track": 2 * m.axles[1].y, "Fork: length": span(fork, 0)[1] - face,
            "Fork: width": np.ptp(span(left(of("FORK")), 1)), "Fork: thickness": np.ptp(shank), "Clearance under the mast": span(of("MAST RAIL", "MAST TIE"), 2)[0], "Tyre: diameter": 2 * m.axles[0].r}
    for k, v in S.items():
        sizes.append([k, v, round(1000 * float(ours[k])), round(1000 * float(ours[k]) - v), "mm"])
    # ---- the guard, the door and its panes from the side
    G = outline([p for p in left(of("GUARD"))], [0, 2])
    lines["The guard with the door's opening, from the side"] = [R["guard"] + R["opening"][::-1], G[0].tolist()]
    e = 1000 * far(dense(R["guard"]), G[0])
    add("Guard, outer line: largest distance", 0, e.max()), add("Guard, outer line: distance on average", 0, e.mean())
    e = 1000 * far(dense(R["opening"][1:-1]), G[0])
    add("Door opening: largest distance", 0, e.max()), add("Door opening: distance on average", 0, e.mean())
    slope = lambda a, b: math.degrees(math.atan2(b[1] - a[1], a[0] - b[0]))              # noqa: E731
    front = lambda P, z, c=True: float(at_height(P, z, c).max())                         # noqa: E731
    g, o_ = np.array(R["guard"]), np.array(R["opening"])
    for a, b, nm in ((1.20, 1.60, "lower half"), (1.60, 2.05, "upper half")):
        add(f"Front post and windscreen: slope, {nm}", slope((front(g[:8], a, False), a), (front(g[:8], b, False), b)), slope((front(G[0], a), a), (front(G[0], b), b)), "°")
    for z in (1.30, 1.70, 2.05):
        add(f"Front post: width seen from the side at {z:.2f} m", 1000 * (front(g[:8], z, False) - front(o_[:7], z, False)), 1000 * (front(G[0], z) - np.sort(at_height(G[0], z))[-2]))
    opening = lambda P, z: 1000 * abs(np.ptp(at_height(P, z, False)))                    # noqa: E731
    for z in (1.40, 1.80, 2.15):
        x = np.sort(at_height(G[0], z))
        add(f"Door opening: width at {z:.2f} m", opening(o_, z), 1000 * (x[-2] - x[-3]))
    add("Door opening: its upper edge, height in the middle", 1000 * np.interp(1.0, -o_[:, 0][5:10], o_[:, 1][5:10]), 1000 * _under(G[0], -1.0))
    # ---- windscreen and rear window
    W = outline(of("WINDSCREEN GLASS", "WINDSCREEN SEAL"), [1, 2])[0]
    wide = lambda z: 1000 * np.ptp(at_height(W, z))                                      # noqa: E731
    add("Windscreen: width near its lower edge", 2000 * (396 - 165) * SY, wide(1.12)), add("Windscreen: width near its upper edge", 2000 * (396 - 190) * SY, wide(2.10))
    # ---- the counterweight
    C = outline([p for p in body if p.name != "SILL"], [0, 2])[0]
    lines["Cover and counterweight, from the side"] = [R["rear"], C.tolist()]
    e = 1000 * far(dense(R["rear"]), C)
    add("Counterweight, line of its back: largest distance", 0, e.max()), add("Counterweight, line of its back: distance on average", 0, e.mean())
    skin = [replace(p, T=p.T[(p.V[p.T][:, :, 1] > .365).all(1)]) for p in of("COUNTERWEIGHT")]
    A = outline(skin, [0, 2])[0]
    lines["The wheel arch, from the side"] = [R["arch"], A.tolist()]
    e = 1000 * far(dense(R["arch"]), A)
    add("Wheel arch: largest distance", 0, e.max()), add("Wheel arch: distance on average", 0, e.mean())
    P = outline([p for p in body if p.name != "SILL"], [0, 1])[0]
    lines["Counterweight, from above"] = [R["plan"][2:] + [(x, -y) for x, y in R["plan"][:1:-1]], P.tolist()]
    e = 1000 * far(dense(R["plan"][2:]), P)
    add("Counterweight from above: largest distance", 0, e.max()), add("Counterweight from above: distance on average", 0, e.mean())
    return {"sizes": sizes, "glass": rows, "lines": lines, "steps": depth(m)}


def _under(P, x):
    """The lowest edge above the opening at x."""
    z = np.sort(at_height(np.asarray(P)[:, ::-1], x))
    return z[z > 1.9].min()


def depth(m):
    """Steps in depth: how far one piece stands before or behind its neighbour (mm)."""
    from mathutils.bvhtree import BVHTree

    def hit(at, way, *names, but=()):
        ps = [p for p in m.parts if (not names or p.name in names) and p.name not in but]
        n = np.cumsum([0] + [len(p.V) for p in ps[:-1]])
        t = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + k for p, k in zip(ps, n)]).tolist())
        q = t.ray_cast(at, way)
        return float(q[3]) if q[0] is not None else float("nan")
    S, B = ((0, -1, 0), 3.0), (1, 0, 0)
    y = lambda x, z, *n: 1000 * hit((x, S[1], z), S[0], *n)                              # noqa: E731
    b = lambda y_, z, *n: 1000 * hit((-4, y_, z), B, *n)                                 # noqa: E731
    f = lambda y_, z, *n: 1000 * hit((3, y_, z), (-1, 0, 0), *n)                         # noqa: E731
    c = [p for p in m.parts if p.name == "REAR LAMP" and p.V[:, 1].min() > 0]
    c, w = next(p.V.mean(0) for p in c if p.mat == "black"), np.array([.812, -.584, 0])
    t = np.array([.584, .812, 0])
    at = lambda q, *n: 1000 * hit(tuple(q - w * .5), tuple(w), *n)                        # noqa: E731
    lamp = min(at(c + [0, 0, z], "REAR LAMP") for z in (-.02, 0, .02, .05)) - np.mean([at(c + s * .060 * t, "COUNTERWEIGHT") for s in (-1, 1)])
    fender = [p.V[:, 1].max() for n_ in ("FENDER", "TYRE") for p in m.parts if p.name == n_ and p.node in ("body", "wheel_fl")]
    return [["Gap between side cover and counterweight: how deep it is dark", "15 or more", max(y(x, .75) - y(-1.40, .75, "SIDE COVER") for x in np.linspace(-1.575, -1.535, 41))],
            ["Door pane behind the door's frame", "5–15", y(-.90, 1.70, "DOOR PANE GLASS") - y(-.93, 1.465, "CAB DOOR")],
            ["Door behind the guard's post", "2–6", y(-1.38, 1.80, "CAB DOOR") - y(-1.46, 1.80, "GUARD")],
            ["Radiator behind the fins", "50 or more", b(.030, .99, "RADIATOR") - b(.0, .99, "FIN BODY")],
            ["Pocket for the tow pin, deep", "80 or more", b(.06, .60, "COUNTERWEIGHT") - b(.20, .60, "COUNTERWEIGHT")],
            ["Tail lamp's glass behind the casting (− = stands out)", "flush, ± 5", lamp],
            ["Vents in the side cover, deep", "15 or more", y(-1.40, .947, "VENT") - y(-1.40, .930, "SIDE COVER")],
            ["Inner mast rail before the outer one", "30–60", f(.358, 1.5, "MAST RAIL") - f(.358, 1.5, "INNER RAIL")],
            ["Forks before the carriage's bars", "40–60", f(.12, .13, "CARRIAGE BAR") - f(.30, .13, "FORK")],
            ["Fender beyond the tyre, outwards", "0–30", 1000 * (max(fender[:2]) - max(fender[2:]))]]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=list(REAL))
    p.add_argument("--out", default="")
    a = p.parse_args(argv)
    d = {"forklift_diesel": forklift}[a.kind]()
    for k in ("sizes", "glass"):
        for w, r, o, x, u in d[k]:
            print(f"{w:75} {r:8} {o:8} {x:+7} {u}")
    for w, want, v in d["steps"]:
        print(f"{w:75} {want:>12} {v:7.1f}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({**d, "lines": {k: [[[round(float(c), 4) for c in p_] for p_ in q] for q in v] for k, v in d["lines"].items()}, "steps": [[w, t, None if math.isnan(v) else round(v)] for w, t, v in d["steps"]]}, f, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
