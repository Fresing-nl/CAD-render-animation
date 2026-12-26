"""The classic van's glass and sizes beside the real ones (task 0887i).

    ~/venv/bin/python tools/van_measure_classic.py [out.json]

The real numbers: corners marked in photos of real vans – seven of the split windscreen, six of the curved one, all on Wikimedia Commons –; the cameras and the points worked
out together, the wheelbase of 2,400 mm as the scale (rest of the fit 2 – 6 pixels, 10 – 20 mm on the van). Length, width and height are the maker's.
Metres: x forward from the front axle, y to the left, z above the road."""
import json
import math
import os
import sys

import bpy                                                              # noqa: F401  (first: it brings mathutils)
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
RIDE = .012
# a pane's corners: lower and upper, inner / front and outer / rear
REAL = {
    "split": {
        "screen": {"in": ((.738, .023, 1.299), (.519, .018, 1.672)), "out": ((.571, .628, 1.292), (.374, .575, 1.669))},
        "side": {"Door window, front pane's post": ("QUARTER GLASS", -1, (.308, 1.285), (.169, 1.625)), "Door window, rear edge": ("DOOR GLASS", -1, (-.378, 1.272), (-.357, 1.634)),
                 "2nd window, front edge": (1, 1, (-.510, 1.27), (-.510, 1.63)), "2nd window, rear edge": (1, -1, (-.975, 1.27), (-.975, 1.63)), "3rd window, front edge": (2, 1, (-1.100, 1.27), (-1.100, 1.63)), "3rd window, rear edge": (2, -1, (-1.560, 1.27), (-1.560, 1.63)),
                 "4th window, front edge": (3, 1, (-1.690, 1.27), (-1.690, 1.63)), "4th window, rear edge": (3, -1, (-2.160, 1.27), (-2.160, 1.63)), "5th window, front edge": (4, 1, (-2.250, 1.27), (-2.250, 1.63)), "5th window, rear edge": (4, -1, (-2.690, 1.27), (-2.690, 1.63))},
        "rear": ((.561, 1.256), (.525, 1.600)), "size": (4280, 1750, 1940)},
    "curved": {
        "screen": {"in": ((None, 0, 1.230), (None, 0, 1.712)), "out": ((.666, .707, 1.251), (.515, .603, 1.661)), "half": ((1.310, .714), (1.420, .697), (1.530, .671), (1.628, .630))},
        "side": {"Door window, rear edge": ("DOOR GLASS", -1, (-.269, 1.304), (-.255, 1.676)),
                 "2nd window, front edge": (1, 1, (-.450, 1.31), (-.450, 1.69)), "2nd window, rear edge": (1, -1, (-1.520, 1.31), (-1.520, 1.69)), "3rd window, front edge": (2, 1, (-1.660, 1.31), (-1.660, 1.69)), "3rd window, rear edge": (2, -1, (-2.800, 1.31), (-2.800, 1.69))},
        "rear": ((.575, 1.374), (.564, 1.709)), "size": (4420, 1720, 1940)}}


def measure(face):
    """-> rows [what, real, ours, difference, unit]."""
    import van_measure as M
    import van_sheet
    from fresing_render.core.vehicles import van_kit as K
    m = van_sheet.made("classic", "glazed van_face=" + face, "near")
    R, rows = REAL[face], []
    for p in m.parts:
        p.V = p.V - [0, 0, RIDE]
    add = lambda what, real, ours, unit="mm": rows.append([what, round(float(real), 1), round(float(ours), 1), round(float(ours) - float(real), 1), unit])      # noqa: E731
    of = lambda n: [p for p in m.parts if p.name in (n, n + " EDGE", n + " RIM") and p.V[:, 1].max() > .02]      # noqa: E731
    left = lambda ps: [K.halves(p)[0] if p.V[:, 1].min() < -.05 else p for p in ps]                           # noqa: E731
    edge = lambda o, z, s: (max if s > 0 else min)(M.cross_at(o, z))                                           # noqa: E731
    on = lambda a, b, q: tuple(np.array(a) + q * (np.array(b) - np.array(a)))                                  # noqa: E731
    # ---- the windscreen from the front, its slope from the side
    W = left(of("WINDSCREEN")) if face == "split" else of("WINDSCREEN")
    o = M.outline(W, [1, 2])
    (a, b), (c, d) = R["screen"]["in"], R["screen"]["out"]
    if face == "split":
        for q, nm in ((.25, "near its lower edge"), (.75, "near its upper edge")):
            (y0, _z), (y1, z1) = on(a[1:], b[1:], q), on(c[1:], d[1:], q)
            add("Windscreen, each half: width " + nm, 1000 * (y1 - y0), 1000 * (edge(o, z1, 1) - edge(o, z1, -1)))
    else:                                                                                        # its sides are curved: the outline itself, read in the photo from the front
        for z_, h in R["screen"]["half"]:
            add(f"Windscreen: width at {1000 * z_:.0f} mm above the road", 2000 * h, 1000 * (edge(o, z_, 1) - edge(o, z_, -1)))
    y = .30 if face == "split" else .02
    z = M.cross_at(o, y, 0)
    lo, up = ((a[2] + c[2]) / 2, (b[2] + d[2]) / 2) if face == "split" else (a[2], b[2])
    add("Windscreen: lower edge above the road", 1000 * lo, 1000 * min(z)), add("Windscreen: upper edge above the road", 1000 * up, 1000 * max(z))
    V = np.concatenate([p.V for p in W if not p.name.endswith("RIM")])

    def slope(p, q):
        s = []
        for e in (p, q):
            z_ = e[2] + (.04 if e is p else -.04)
            f = (z_ - p[2]) / (q[2] - p[2])
            y_ = p[1] + f * (q[1] - p[1])
            n = np.argsort(np.hypot(V[:, 1] - y_, V[:, 2] - z_))[:6]
            s.append((V[n, 0].mean(), V[n, 2].mean()))
        return math.degrees(math.atan2(s[1][1] - s[0][1], s[0][0] - s[1][0]))
    if a[0] is not None:
        add("Windscreen: slope beside the middle", math.degrees(math.atan2(b[2] - a[2], a[0] - b[0])), slope((a[0], .07, a[2]), (b[0], .07, b[2])), "°")
    add("Windscreen: slope at its outer edge", math.degrees(math.atan2(d[2] - c[2], c[0] - d[0])), slope((c[0], c[1] - .04, c[2]), (d[0], d[1] - .04, d[2])), "°")
    # ---- the side windows
    G = sorted([p for p in m.parts if p.name == "SIDE GLASS RIM" and p.V[:, 1].mean() > 0], key=lambda p: -p.V[:, 0].mean())
    for nm, (part, s, p, q) in R["side"].items():
        got = M.outline(left(of(part)) if isinstance(part, str) else [G[part - 1]], [0, 2])
        x, z = on(p, q, .5)
        add(nm + ", behind the front axle", -1000 * x, -1000 * edge(got, z, s))
        if "rear" in nm:
            h = M.cross_at(got, np.mean([got[:, 0].min(), got[:, 0].max()]), 0)
            add(nm.split(",")[0] + ": height", 1000 * (q[1] - p[1]), 1000 * np.ptp(h))
    # ---- the rear one, the whole van
    o = M.outline(of("REAR GLASS"), [1, 2])
    (y0, z0), (y1, z1) = R["rear"]
    for q, nm in ((.25, "near its lower edge"), (.75, "near its upper edge")):
        y_, z_ = on((y0, z0), (y1, z1), q)
        add("Rear window: width " + nm, 2000 * y_, 2000 * edge(o, z_, 1))
    add("Rear window: height", 1000 * (z1 - z0), 1000 * np.ptp(M.cross_at(o, .30, 0)))
    P = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL", "TAIL PIPE", "NUMBER PLATE", "DOOR HANDLE", "WIPER"))])
    for nm, k, real, ours in zip(("Length", "Width without mirrors", "Height"), (0, 1, 2), R["size"], (np.ptp(P[:, 0]), np.ptp(P[:, 1]), P[:, 2].max() + RIDE)):
        add(nm + " (the maker's)", real, 1000 * ours)
    add("Wheelbase (the maker's)", 2400, 1000 * (m.axles[0].x - m.axles[1].x))
    return rows


if __name__ == "__main__":
    out = {f: measure(f) for f in REAL}
    for f, rows in out.items():
        print(f)
        for r in rows:
            print(f"  {r[0]:<58}{r[1]:>8}{r[2]:>8}{r[3]:>7} {r[4]}{'   <<<' if abs(r[3]) > (30 if r[4] == 'mm' else 2) else ''}")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as q:
            json.dump(out, q, indent=1)
