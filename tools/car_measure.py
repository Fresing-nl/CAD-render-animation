"""How far the eight cars lie from the real ones (task 0836e3): glass, screen, outline.

    ~/venv/bin/python tools/car_measure.py --out tasks/0836_page/e3/measures.json [--car small,old]

The real numbers (``tasks/0836/cars_real.json``) were read from photos (``tasks/0836/REF-cars.md``): the side from a side photo with its scale from the wheelbase, the
screen through the solved camera of a front corner photo; such a reading is good to about 15 mm. Metres; x forward from the front axle, y left, z up from the road.
Ours are measured on the finished mesh, not taken from the recipe."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402

from van_measure import cross_at, dense, far, outline  # noqa: E402

with open(os.path.join(ROOT, "tasks", "0836", "cars_real.json"), encoding="utf-8") as f:
    REAL = json.load(f)


JOINT = .005                                                             # the open joint beside a pane: a photo shows where the paint ends


def grown(o, by):
    from fresing_render.core.vehicles.kit import m3
    return max((np.asarray(q) for q in m3.CrossSection([o]).offset(by, m3.JoinType.Round).to_polygons()), key=len)


def measure(name, level="near"):
    """-> {"rows": [[what, real, ours, off by, unit]], "lines": {name: (real, ours)}}"""
    from mathutils.bvhtree import BVHTree

    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import van_kit as K
    R = REAL[name]
    sp = V.new("car", design="car_" + name, seed=1)
    m = V.design_of(sp).make(sp, level)
    of = lambda *names: [p for p in m.parts if p.name.startswith(names)]                                         # noqa: E731
    left = lambda ps: [K.halves(p)[0] if p.V[:, 1].min() < 0 < p.V[:, 1].max() else p for p in ps if p.V[:, 1].max() > 0]      # noqa: E731
    rows, lines = [], {}
    add = lambda what, real, ours, unit="mm": rows.append([what, round(float(real), 1), round(float(ours), 1), round(float(ours - real), 1), unit])        # noqa: E731
    # ---- the windscreen from the front
    S = np.array(R["screen"], float)
    o = grown(outline(of("WINDSCREEN"), [1, 2]), JOINT)
    lines["Windscreen, from the front"] = (np.concatenate([S, (S * [-1, 1])[::-1]]).tolist(), o.tolist())
    low, top = S[:, 1].min(), S[:, 1].max()
    wide = lambda P, z: 2000 * np.abs(cross_at(P, z)).max()                                                    # noqa: E731
    tall = lambda P, y: 1000 * float(np.ptp(cross_at(P, y, 0)))                                                # noqa: E731
    full = np.concatenate([S, (S * [-1, 1])[::-1]])
    for what, z in (("near its lower edge", low + .06), ("half way", (low + top) / 2), ("near its upper edge", top - .05)):
        add("Windscreen: width " + what, wide(full, z), wide(o, z))
    add("Windscreen: height in the middle", tall(full, .02), tall(o, .02))
    y = S[:, 0].max() * .72
    add("Windscreen: height towards the pillar", tall(full, y), tall(o, y))
    rise = lambda P, f: 1000 * float(f(cross_at(P, .02, 0)) - f(cross_at(P, y, 0)))                              # noqa: E731
    add("Upper edge: how much higher in the middle than towards the pillar", rise(full, np.max), rise(o, np.max))
    add("Lower edge: how much higher in the middle than towards the pillar", rise(full, np.min), rise(o, np.min))
    ps = of("WINDSCREEN")
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + n for p, n in zip(ps, np.cumsum([0] + [len(p.V) for p in ps[:-1]]))]).tolist())
    L = np.array(R["line"], float)
    front = L[int(np.argmax(L[:, 0])):int(np.argmax(L[:, 1])) + 1]
    line = lambda z: float(np.interp(z, front[:, 1], front[:, 0]))                                             # noqa: E731
    cast = lambda z: float(tree.ray_cast((4, .10, z), (-1, 0, 0))[0].x)                                         # noqa: E731
    z0, z1 = low + .07, top - .07
    tilt = lambda g: math.degrees(math.atan2(z1 - z0, g(z0) - g(z1)))                                          # noqa: E731
    add("Windscreen: slope in the middle", tilt(line), tilt(cast), "°")
    # ---- the side windows with their frame
    G = np.array(R["glass"], float)
    o = outline(left(of("DOOR GLASS", "DOOR WINDOW FRAME", "BELT SEAL")), [0, 2])
    o = grown(o, JOINT)
    lines["Side windows with their black frame, from the side"] = (G.tolist(), o.tolist())
    a, b = G[:, 0].max(), G[:, 0].min()
    add("Side windows: length", 1000 * (a - b), 1000 * np.ptp(o[:, 0]))
    for what, t in (("in the front door", .30), ("in the middle", .52), ("in the rear part", .78)):
        x = a + (b - a) * t
        add(f"Side windows: height {what}", tall(G, x), tall(o, x))
    under = lambda P, t: float(cross_at(P, a + (b - a) * t, 0).min())                                          # noqa: E731
    slope = lambda P: math.degrees(math.atan2(under(P, .75) - under(P, .2), .55 * (a - b)))                    # noqa: E731
    add("Belt line: how much it rises to the rear", slope(G), slope(o), "°")
    d = 1000 * far(dense(G, .02, True), o)
    add("Side windows: outline, middle of all distances", 0, np.median(d))
    add("Side windows: outline, the farthest place", 0, d.max())
    # ---- the car's outline from the side
    skin = [p for p in m.parts if p.mat in ("body", "gloss", "bumper_black", "pane", "smoke", "frit", "lens_glass", "clear") and not p.node.startswith("wheel") and not p.name.startswith(("MIRROR", "DOOR HANDLE", "HANDLE", "AERIAL", "ROOF RAIL", "ROOF FIN", "SHARK"))]
    o = outline(skin, [0, 2])
    up = L[L[:, 1] > .45]
    lines["The car from the side"] = (L.tolist(), o.tolist())
    d = 1000 * far(dense(up, .03), o)
    add("Outline from the side: middle of all distances", 0, np.median(d))
    add("Outline from the side: 95 of 100 places are nearer than", 0, np.percentile(d, 95))
    skin = np.concatenate([p.V for p in m.parts if not p.node.startswith("wheel") and not p.name.startswith(("MIRROR", "AERIAL", "ROOF RAIL", "SHARK", "ROOF FIN", "TAXI", "SIGN", "NUMBER PLATE", "PLATE HOLDER"))])
    paint = np.concatenate([p.V for p in m.parts if p.mat == "body" and "MIRROR" not in p.name and "HANDLE" not in p.name])
    ears = np.concatenate([p.V for p in m.parts if p.name.startswith("MIRROR")])
    size = [round(1000 * float(q)) for q in (np.ptp(skin[:, 0]), np.ptp(paint[:, 1]), np.ptp(ears[:, 1]), skin[:, 2].max(), m.axles[0].x - m.axles[1].x)]
    from fresing_render.core.vehicles.kit import triangles
    tris = {"near": triangles(m.parts), **{q: triangles(V.design_of(sp).make(sp, q).parts) for q in ("close", "light")}}
    return {"rows": rows, "size": size, "triangles": tris, "lines": {k: [np.round(a, 3).tolist() for a in v] for k, v in lines.items()}}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="")
    p.add_argument("--car", default=",".join(REAL))
    a = p.parse_args(argv)
    got = {}
    for n in a.car.split(","):
        got[n] = measure(n)
        off = [r for r in got[n]["rows"] if abs(r[3]) > (2 if r[4] == "°" else 30)]
        print(n, "off:", off or "nothing", flush=True)
        if len(a.car) < 20:
            print(*got[n]["rows"], sep="\n")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(got, f, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
