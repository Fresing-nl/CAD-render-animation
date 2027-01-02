"""How far a van drawn from the maker's sheets lies from the real one (task 0887b): glass, outlines, steps in depth.

    ~/venv/bin/python tools/van_measure.py large --out tasks/0887/large_measures.json

The real numbers were read from the maker's four-view drawing (metres; x forward from the front axle, z up from the road, y to the left; the drawing shows
the van laden, ours stands ``RIDE`` higher and is let down for the comparison). Ours are measured on the finished mesh at Close-up, not taken from the recipe."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402

RIDE = .05
REAL = {"large": {
    # half of the windscreen from the front; its line in the middle and along the pillar from the side; its lower and upper edge from above (y, x)
    "screen": [(0, 2.064), (.30, 2.0625), (.603, 2.055), (.782, 2.045), (.799, 2.041), (.812, 2.035), (.826, 2.023), (.831, 2.015), (.839, 1.992), (.842, 1.972), (.882, 1.600), (.892, 1.486), (.896, 1.402), (.63, 1.406), (0, 1.402)],
    "middle": [(.154, 1.399), (-.575, 2.058)], "pillar": [(-.031, 1.401), (-.286, 1.653), (-.698, 2.023)],
    "low": [(0, .156), (.30, .145), (.50, .118), (.60, .095), (.70, .065), (.78, .027)], "up": [(0, -.583), (.21, -.589), (.44, -.611), (.60, -.639), (.70, -.660)],
    "door": [(-.517, 1.332), (-.447, 1.334), (-.447, 1.664), (-.561, 1.772), (-.682, 1.882), (-.773, 1.940), (-.854, 1.977), (-.947, 2.003), (-.997, 2.009), (-1.329, 2.026), (-1.337, 2.018), (-1.338, 2.003), (-1.277, 1.355)],
    "frame": [(-.438, 1.677), (-.663, 1.886), (-.740, 1.938), (-.819, 1.977), (-.920, 2.010), (-1.043, 2.030), (-1.330, 2.044), (-1.344, 2.038), (-1.350, 2.027), (-1.296, 1.360), (-1.284, 1.338), (-1.253, 1.329), (-.508, 1.308)],
    "half": [(1.0, .988), (1.2, .991), (1.7, .930), (2.0, .890), (2.2, .862), (2.3, .845)],
    "lamp": [(.591, .817), (.628, 1.046), (.802, 1.069), (.934, 1.098), (.949, 1.055), (.948, .979), (.940, .901), (.921, .870), (.881, .856)],
    "grille": [(0, .766), (.537, .773), (.591, .817), (.628, 1.046), (0, 1.037)],
    "arch": [(.439, .350), (.418, .461), (.363, .587), (.261, .698), (.095, .767), (-.016, .777), (-.126, .767), (-.287, .698), (-.382, .587), (-.428, .462), (-.443, .351)],
    "size": {"length with the step": 5.986, "wheelbase": 3.640, "width without mirrors": 2.040, "width with mirrors": 2.427, "height, laden": 2.488}}}


# task 0887c: what was read from the makers' drawings for the others (tasks/0887/REF-vans.md, metres, as above). ``foot``, ``top`` = the screen's middle line (x, z);
# ``low``, ``up`` = its corners (y, x, z); ``door`` = the corners of the door's window with its
# frame, read once more from the enlarged side view and set back by how much further from the drawing's eye the window lies than the sill; the electric van's
# is black to the door's edge: its frame begins 7 mm inside the gap that was read
READ = {
    "medium": {"foot": (.210, 1.295), "top": (-.570, 1.855), "low": (.800, 0.0, 1.290), "up": (.680, -.640, 1.825), "slope": (37, 40),
               "door": [(-1.270, 1.796), (-.795, 1.765), (-.597, 1.645), (-.398, 1.490), (-.221, 1.337), (-.107, 1.190), (-.140, 1.168), (-1.204, 1.223)],
               "size": {"Length": 4.904, "Wheelbase": 3.000, "Width without mirrors": 1.904, "Width with mirrors": 2.297, "Height": 1.990}, "ride": .017, "side": (-1.9,)},
    "electric": {"foot": (.330, 1.255), "top": (-.400, 1.795), "low": (.864, .195, 1.235), "up": (.709, -.535, 1.780), "slope": (36, 36),
                 "door": [(-1.470, 1.305), (-1.512, 1.804), (-.787, 1.797), (-.622, 1.548), (-.478, 1.279)],
                 "size": {"Length": 4.712, "Wheelbase": 2.989, "Width without mirrors": 1.985, "Width with mirrors": 2.212, "Height": 1.940}, "ride": .013, "side": (-1.9,)}}


def tree_of(parts):
    from mathutils.bvhtree import BVHTree
    n = np.cumsum([0] + [len(p.V) for p in parts[:-1]])
    return BVHTree.FromPolygons(np.concatenate([p.V for p in parts]).tolist(), np.concatenate([p.T + k for p, k in zip(parts, n)]).tolist())


def measure_read(kind, size=""):
    """The vans of task 0887c: fewer points were read for them, the same questions."""
    from fresing_render.core.vehicles import van_kit as K
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import van_sheet
    R, m = READ[kind], van_sheet.made(kind, size, "close")
    for p in m.parts:
        if not p.node.startswith("wheel"):
            p.V = p.V - [0, 0, R["ride"]]
    of = lambda *names: [p for p in m.parts if p.name in names]                                              # noqa: E731
    left = lambda ps: [K.halves(p)[0] if p.V[:, 1].min() < 0 < p.V[:, 1].max() else p for p in ps if p.V[:, 1].max() > 0]      # noqa: E731
    rows, lines = [], {}
    add = lambda what, real, ours, unit="mm": rows.append([what, round(real, 1), round(float(ours), 1), round(float(ours) - real, 1), unit])        # noqa: E731
    (xf, zf), (xt, zt), (yl, xl, zl), (yu, xu, zu) = R["foot"], R["top"], R["low"], R["up"]
    o = outline(of("WINDSCREEN", "WINDSCREEN EDGE"), [1, 2])
    half = [(yl, zl), (yu, zu)]
    lines["Windscreen, from the front (of the real one: its corners and its middle)"] = ([(0, zf), *half, (0, zt), *[(-y, z) for y, z in half[::-1]]], o.tolist())
    wide = lambda z: 2000 * np.abs(cross_at(o, z)).max()                                                      # noqa: E731
    at = lambda y, f: float(f(cross_at(o, y, 0)))                                                             # noqa: E731
    ys = np.abs(o[:, 0])
    add("Windscreen: width at its lower corners", 2000 * yl, 2000 * ys[o[:, 1] < zl + .10].max())
    add("Windscreen: width near its upper corners", 2000 * yu, wide(zu - .03))
    add("Windscreen: foot in the middle, height over the road", 1000 * zf, 1000 * at(.02, np.min))
    add("Windscreen: top in the middle, height over the road", 1000 * zt, 1000 * at(.02, np.max))
    add("Upper edge: how much higher in the middle than at the corners", 1000 * (zt - zu), 1000 * (at(.02, np.max) - at(yu - .03, np.max)))
    glass = tree_of(of("WINDSCREEN", "WINDSCREEN EDGE"))
    x = lambda y, z: float(glass.ray_cast((4, y, z), (-1, 0, 0))[0].x)                                         # noqa: E731
    tilt = lambda a, b: math.degrees(math.atan2(b[1] - a[1], a[0] - b[0]))                                    # noqa: E731
    z0, z1 = at(.02, np.min) + .012, at(.02, np.max) - .012
    add("Windscreen: slope in the middle", tilt((xf, zf), (xt, zt)), tilt((x(0, z0), z0), (x(0, z1), z1)), "°")
    zc0, zc1 = zl + .06, zu - .05
    yc = lambda z: np.abs(cross_at(o, z)).max() - .012                                                        # noqa: E731
    add("Windscreen: slope along the pillar, from the side", tilt((xl, zl), (xu, zu)), tilt((x(yc(zc0), zc0), zc0), (x(yc(zc1), zc1), zc1)), "°")
    mid = lambda z: xf + (xt - xf) * (z - zf) / (zt - zf)                                                       # the real screen's middle line and its pillar at a height   # noqa: E731
    post = lambda z: xl + (xu - xl) * (z - zl) / (zu - zl)                                                     # noqa: E731
    add("Windscreen: its middle near the foot, before the front axle", 1000 * mid(z0), 1000 * x(0, z0))
    add("Windscreen: its middle near the top, behind the front axle", -1000 * mid(z1), -1000 * x(0, z1))
    add("Bend: the pillar behind the middle, near the foot", 1000 * (mid(zc0) - post(zc0)), 1000 * (x(0, zc0) - x(yc(zc0), zc0)))
    add("Bend: the pillar behind the middle, near the top", 1000 * (mid(zc1) - post(zc1)), 1000 * (x(0, zc1) - x(yc(zc1), zc1)))
    D = np.array(R["door"], float)
    d = outline(left(of("DOOR GLASS", "DOOR GLASS EDGE", "DOOR WINDOW FRAME")), [0, 2])
    lines["Door window, from the side (of the real one: its corners)"] = (D.tolist(), d.tolist())
    e = 1000 * far(D, d)
    add("Door window: largest distance of a corner from our outline", 0, e.max())
    add("Door window: distance of the corners on average", 0, e.mean())
    zm = float(D[:, 1].mean())
    add("Door window: length half way up", 1000 * np.ptp(cross_at(D, zm)), 1000 * np.ptp(cross_at(d, zm)))
    add("Door window: height at 1.10 m behind the axle", 1000 * np.ptp(cross_at(D, -1.10, 0)), 1000 * np.ptp(cross_at(d, -1.10, 0)))
    V = np.concatenate([p.V for p in m.parts if "AERIAL" not in p.name])
    W = np.concatenate([p.V for p in m.parts if not any(w in p.name for w in ("MIRROR", "AERIAL", "DOOR HANDLE", "DOOR LOCK"))])
    B, r = R["size"], R["ride"]
    add("Length", 1000 * B["Length"], 1000 * np.ptp(W[:, 0]))
    add("Wheelbase", 1000 * B["Wheelbase"], 1000 * (m.axles[0].x - m.axles[1].x))
    add("Width without mirrors and handles", 1000 * B["Width without mirrors"], 2000 * np.abs(W[:, 1]).max())
    add("Width with mirrors", 1000 * B["Width with mirrors"], 2000 * np.abs(V[:, 1]).max())
    add("Height, empty, without aerial", 1000 * B["Height"], 1000 * (W[:, 2].max() + r))
    # how far pieces stand before or behind the smooth skin they are cut from
    f = m.skin.form
    away = lambda *n: np.concatenate([1000 * f.field(p.V[np.unique(p.T)]) for p in m.parts if p.name in n])      # noqa: E731
    deep = lambda *n: -float(np.percentile(away(*n), 4))                                                       # noqa: E731
    outer = lambda *n: float(np.percentile(away(*n), 75))                                                      # noqa: E731
    skin = tree_of([p for p in m.parts if p.name in ("WING", "BODY", "FRONT DOOR", "SLIDING DOOR", "SIDE PANEL")])
    y = lambda x, z: 1000 * float(skin.ray_cast((x, 3, z), (0, -1, 0))[0].y)                                  # noqa: E731
    row = lambda what, want, v: [what, want, round(float(v), 1)]                                               # noqa: E731
    back = R["side"][0]
    steps_ = [row("Windscreen behind the sheet round it", "3 – 15", outer("BODY") - outer("WINDSCREEN")), row("Door glass behind the door's frame", "5 – 20", outer("DOOR WINDOW FRAME") - outer("DOOR GLASS")),
              row("Shelf under the windscreen, below the sheet", "25 – 80", deep("COWL")), row("Flare over the front wheel before the door's sheet beside it", "15 – 45", y(0, .80 if kind == "medium" else .85) - y(back, .60)),
              row("Lamp: cover to the back of its bowl", "≥ 50", deep("HEAD LAMP")), row("Rail of the sliding door: depth", "30 – 60", deep("DOOR RAIL")), row("Rear lamp: cover to its bowl", "≥ 40", deep("TAIL LAMP BOWL")),
              row("Rear glass behind the tailgate", "3 – 12", outer("TAILGATE") - outer("REAR GLASS"))]
    if kind == "medium":
        steps_ += [row("Grille's floor behind its opening", "≥ 60", deep("GRILLE")), row("Air intake: depth", "≥ 60", deep("INTAKE"))]
    else:
        steps_ += [row("Slot beside the lower face: depth", "≥ 40", deep("AIR SLOT")), row("Dark room behind the lower face's pattern", "≥ 40", deep("FACE BACK"))]
    return m, rows, lines, steps_


def outline(parts, axes, close=0.0):
    """The outer border of some parts seen along an axis -> polygon; ``close`` = gaps up to twice this do not divide them."""
    from fresing_render.core.vehicles.kit import m3
    tris = []
    for p in parts:
        a = p.V[p.T][:, :, axes]
        u, w = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
        s = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
        a[s < 0] = a[s < 0][:, ::-1]
        tris += [t for t in a[np.abs(s) > 1e-9]]
    C = m3.CrossSection.batch_boolean([m3.CrossSection([t]) for t in tris], m3.OpType.Add)
    if close:
        C = C.offset(close, m3.JoinType.Miter).offset(-close, m3.JoinType.Miter)
    return max((np.asarray(q) for q in C.to_polygons()), key=lambda q: abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])))


def far(P, Q, closed=True):
    """Of each point of P the distance to the line Q."""
    A = np.asarray(Q, float)
    B = np.roll(A, -1, 0) if closed else A[1:]
    A = A if closed else A[:-1]
    d = B - A
    t = np.clip(np.einsum("pij,ij->pi", np.asarray(P, float)[:, None] - A[None], d) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    return np.linalg.norm(np.asarray(P, float)[:, None] - (A[None] + t[:, :, None] * d[None]), axis=2).min(1)


def dense(P, step=.01, closed=False):
    P = np.asarray(P, float)
    if closed:
        P = np.concatenate([P, P[:1]])
    return np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / step)), endpoint=False) for a, b in zip(P[:-1], P[1:])] + [P[-1:]])


def cross_at(P, v, axis=1, closed=True):
    """Where a line crosses a height (axis 1) or a side (axis 0) -> the other coordinate of every crossing."""
    P = np.asarray(P, float)
    Q = np.roll(P, -1, 0) if closed else P[1:]
    P = P if closed else P[:-1]
    on = (P[:, axis] - v) * (Q[:, axis] - v) <= 0
    on &= P[:, axis] != Q[:, axis]
    a, b = P[on], Q[on]
    return a[:, 1 - axis] + (b[:, 1 - axis] - a[:, 1 - axis]) * (v - a[:, axis]) / (b[:, axis] - a[:, axis])


def radius(P, at, reach=.09):
    """The corner's radius: length by turn of the line within ``reach`` of ``at``."""
    P = dense(P, .004)
    P = P[np.linalg.norm(P - at, axis=1) < reach]
    d = np.diff(P, axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    a = a - a[0]
    if abs(a[-1]) < .1:
        return 0.0
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))])[:-1]
    q = a / a[-1]
    i, j = np.argmax(q > .12), len(q) - 1 - np.argmax(q[::-1] < .88)
    return float((s[j] - s[i]) / abs(a[j] - a[i])) if j > i else 0.0


def measure(kind="large", size="", keep=""):
    if kind != "large":                                                                                      # each van its own file: tools/van_measure_city.py
        return own(kind).measure(size, keep)
    from fresing_render.core.vehicles import van_kit as K
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import van_sheet
    R = REAL[kind]
    m = van_sheet.made(kind, size, "close")
    for p in m.parts:
        if not p.node.startswith("wheel"):
            p.V = p.V - [0, 0, RIDE]
    of = lambda *names: [p for p in m.parts if p.name in names]                                              # noqa: E731
    left = lambda ps: [K.halves(p)[0] if p.V[:, 1].min() < 0 < p.V[:, 1].max() else p for p in ps if p.V[:, 1].max() > 0]      # noqa: E731
    rows, lines = [], {}
    add = lambda what, real, ours, unit="mm": rows.append([what, round(real, 1), round(ours, 1), round(ours - real, 1), unit])        # noqa: E731
    # ---- windscreen from the front
    S = np.array(R["screen"], float)
    o = outline(of("WINDSCREEN", "WINDSCREEN EDGE"), [1, 2])
    lines["Windscreen, from the front"] = (np.concatenate([S, (S * [-1, 1])[::-1]]).tolist(), o.tolist())
    wide = lambda P, z: 2000 * np.abs(cross_at(P, z)).max()                                                    # noqa: E731
    add("Windscreen: width near its lower edge", wide(S, 1.42), wide(o, 1.42))
    add("Windscreen: width half way", wide(S, 1.73), wide(o, 1.73))
    add("Windscreen: width near its upper edge", wide(S, 2.01), wide(o, 2.01))
    tall = lambda P, y: 1000 * float(np.ptp(cross_at(P, y, 0)))                                                # noqa: E731
    add("Windscreen: height in the middle", tall(S, .02), tall(o, .02))
    add("Windscreen: height beside the pillar", tall(S, .78), tall(o, .78))
    rise = lambda P, y0, y1, f: 1000 * float(f(cross_at(P, y0, 0)) - f(cross_at(P, y1, 0)))                    # noqa: E731
    add("Upper edge: how much higher in the middle than at 0.60 m", rise(S, .02, .60, np.max), rise(o, .02, .60, np.max))
    add("Upper edge: … than at 0.78 m", rise(S, .02, .78, np.max), rise(o, .02, .78, np.max))
    add("Lower edge: how much lower in the middle than at 0.60 m", -rise(S, .02, .60, np.min), -rise(o, .02, .60, np.min))
    half = o[o[:, 0] > .3]
    half = half[np.argsort(np.arctan2(half[:, 1] - 1.73, half[:, 0] - .5))]
    add("Upper corners: radius", 1000 * radius(S[2:11], (.822, 2.027)), 1000 * radius(half, (.822, 2.027)))
    # ---- windscreen from the side and from above
    tree = BVHTree.FromPolygons(*(lambda ps: (np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + n for p, n in zip(ps, np.cumsum([0] + [len(p.V) for p in ps[:-1]]))]).tolist()))(of("WINDSCREEN", "WINDSCREEN EDGE")))
    x = lambda y, z: float(tree.ray_cast((4, y, z), (-1, 0, 0))[0].x)                                          # noqa: E731
    tilt = lambda a, b: math.degrees(math.atan2(b[1] - a[1], a[0] - b[0]))                                    # noqa: E731
    z0, z1 = 1.44, 2.03
    add("Windscreen: slope in the middle", tilt(*R["middle"]), tilt((x(0, z0), z0), (x(0, z1), z1)), "°")
    a, b = R["pillar"][0], R["pillar"][-1]
    add("Windscreen: slope along the pillar, from the side", tilt(a, b), tilt((x(.878, z0), z0), (x(.818, 1.98), 1.98)), "°")
    lo, up = np.array(R["low"]), np.array(R["up"])
    add("Bend: lower edge gone back at 0.60 m", 1000 * (lo[0, 1] - np.interp(.6, *lo.T)), 1000 * (x(0, 1.42) - x(.6, 1.42)))
    add("Bend: lower edge gone back at 0.78 m", 1000 * (lo[0, 1] - np.interp(.78, *lo.T)), 1000 * (x(0, 1.42) - x(.78, 1.42)))
    add("Bend: upper edge gone back at 0.60 m", 1000 * (up[0, 1] - np.interp(.6, *up.T)), 1000 * (x(0, 2.044) - x(.6, 2.035)))
    # ---- door glass
    D = np.array(R["door"], float)
    o = outline(left(of("DOOR GLASS", "DOOR GLASS EDGE", "QUARTER GLASS", "QUARTER GLASS EDGE", "WINDOW GUIDE", "DOOR WINDOW FRAME", "DOOR GLASS RUBBER")), [0, 2])
    F = np.array(R["frame"], float)
    lines["Door window with its frame, from the side"] = (F.tolist(), o.tolist())
    q = dense(np.concatenate([F, F[:1]]))
    e = 1000 * far(q, o)
    add("Door window's frame: largest distance between the two outlines", 0, e.max())
    add("Door window's frame: distance on average", 0, e.mean())
    g = outline(left(of("DOOR GLASS", "DOOR GLASS EDGE")), [0, 2])
    w = outline(left(of("QUARTER GLASS", "QUARTER GLASS EDGE")), [0, 2])
    lines["The two panes in the door, from the side"] = (D.tolist(), g.tolist(), w.tolist())
    top = dense(D[3:11])
    e = 1000 * np.minimum(far(top, g), far(top, w))
    add("Door glass: largest distance along its upper and rear edge", 0, e.max())
    for nm, xx in (("front (0.60 m behind the axle)", -.60), ("middle (0.90 m)", -.90), ("rear (1.25 m)", -1.25)):
        add(f"Belt line under the glass, {nm}", 1000 * float(np.interp(-xx, [.517, 1.295], [1.332, 1.355])), 1000 * float(cross_at(w if xx > -.75 else g, xx, 0).min()))
    add("Post between glass and rear edge of the door, at 1.60 m height", 1000 * (1.464 - 1.300), 1000 * (1.464 + float(cross_at(g, 1.60).min())))
    side = BVHTree.FromPolygons(*(lambda ps: (np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + n for p, n in zip(ps, np.cumsum([0] + [len(p.V) for p in ps[:-1]]))]).tolist()))(
        [p for p in m.parts if "MIRROR" not in p.name and "AERIAL" not in p.name]))
    y = lambda x, z: float(side.ray_cast((x, 3, z), (0, -1, 0))[0].y)                                          # noqa: E731
    H = np.array(R["half"], float)
    lean = lambda a, b: math.degrees(math.atan2(a - b, .3))                                                    # noqa: E731
    add("Side leans in between 1.70 m and 2.00 m", lean(np.interp(1.7, *H.T), np.interp(2.0, *H.T)), lean(y(-2.4, 1.70) + .011, y(-2.4, 2.00) + .011), "°")
    for z, h in R["half"]:
        add(f"Half width at {z:.2f} m", 1000 * h, 1000 * (y(-2.4 if z > 1.35 else -1.0, z) + (.011 if 1.36 < z < 2.04 else 0)))
    # ---- other outlines
    for nm, key, parts, ax in (("Head lamp", "lamp", ("HEAD LAMP COVER",), [1, 2]), ("Grille opening", "grille", ("GRILLE", "GRILLE FRAME"), [1, 2])):
        P = np.array(R[key], float)
        o = outline(left(of(*parts)) if key == "lamp" else of(*parts), ax)
        full = P if key == "lamp" else np.concatenate([P, (P * [-1, 1])[::-1]])
        lines[nm + ", from the front"] = (full.tolist(), o.tolist())
        e = 1000 * far(dense(P[:-1] if key == "lamp" else P), o)
        add(nm + ": largest distance between the two outlines", 0, e.max())
        add(nm + ": distance on average", 0, e.mean())
    V = np.concatenate([p.V for p in m.parts if "AERIAL" not in p.name])
    W = np.concatenate([p.V for p in m.parts if "MIRROR" not in p.name and "AERIAL" not in p.name])
    T = np.concatenate([p.V for p in m.parts if p.name in ("BODY", "ROOF")])
    B = R["size"]
    add("Length with the step", 1000 * B["length with the step"], 1000 * np.ptp(W[:, 0]))
    add("Wheelbase", 1000 * B["wheelbase"], 1000 * (m.axles[0].x - m.axles[1].x))
    add("Width without mirrors", 1000 * B["width without mirrors"], 2000 * np.abs(W[:, 1]).max())
    add("Width with mirrors", 1000 * B["width with mirrors"], 2000 * np.abs(V[:, 1]).max())
    add("Height, laden, without aerial", 1000 * B["height, laden"], 1000 * T[:, 2].max())
    return m, rows, lines


def own(kind):
    import importlib
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    return importlib.import_module("van_measure_" + kind)


def steps(m):
    """How far pieces stand before or behind the smooth skin they are cut from: median of their outer faces -> rows [what, wanted, ours mm]."""
    f = m.skin.form
    away = lambda *n: np.concatenate([1000 * f.field(p.V[np.unique(p.T)]) for p in m.parts if p.name in n])      # noqa: E731
    outer = lambda *n: float(np.percentile(away(*n), 75))                                                      # noqa: E731
    mid = lambda *n: float(np.median(away(*n)))                                                               # noqa: E731
    deep = lambda *n: float(np.percentile(away(*n), 4))                                                        # noqa: E731
    side = np.concatenate([p.V[np.unique(p.T)] for p in m.parts
                           if p.name in ("WING", "BODY", "FRONT DOOR", "SLIDING DOOR", "BODY SIDE") and (p.V[:, 1].min() > 0 or p.V[:, 1].max() < 0 or p.name == "BODY")])
    y = lambda x0, x1, z0, z1, q: 1000 * float(np.percentile(np.abs(side[(side[:, 0] > x0) & (side[:, 0] < x1) & (side[:, 2] > z0) & (side[:, 2] < z1) & (np.abs(side[:, 1]) > .85), 1]), q))  # noqa: E731
    flare, hollow = y(-.35, .35, .72, .86, 98) - y(-2.6, -1.0, .80, .86, 50), y(-2.6, -1.0, 1.17, 1.24, 60) - y(-2.6, -1.0, 1.07, 1.10, 40)
    G = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.name == "SLIDE GUARD"])
    G = G[(G[:, 0] > -2.75) & (G[:, 0] < -1.6)]                                                              # between the flares
    D = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.name in ("SLIDING DOOR", "BODY")])                  # the sheet right above and below the strip
    D = D[(D[:, 0] > -2.75) & (D[:, 0] < -1.6) & (np.abs(D[:, 1]) > .8) & ((np.abs(D[:, 2] - .735) < .02) | (np.abs(D[:, 2] - .445) < .02))]
    strip = float(np.percentile(1000 * f.field(G), 80)) - float(np.percentile(1000 * f.field(D), 80))
    row = lambda what, want, v: [what, want, round(v, 1)]                                                      # noqa: E731
    return [
        row("Windscreen behind the roof's edge and the pillars", "5 – 15", outer("BODY") - outer("WINDSCREEN")), row("Door glass behind the door's frame", "8 – 20", outer("DOOR WINDOW FRAME") - outer("DOOR GLASS")),
        row("Fixed front pane behind the door's frame", "5 – 15", outer("DOOR WINDOW FRAME") - outer("QUARTER GLASS")), row("Shelf under the windscreen, below the sheet", "40 – 80", -deep("COWL")),
        row("Black lower bumper before the painted one", "8 – 20", mid("BUMPER LOWER") - mid("BUMPER")), row("Guard strips before the doors", "8 – 20", strip),
        row("Flares over the wheels before the side", "20 – 35", flare), row("Fold along the side: hollow under its edge", "10 – 25", hollow), row("Joint: painted edge down to the black behind it", "≥ 15", -deep("JOINT BACK")),
        row("Grille's blades behind its frame", "5 – 30", outer("GRILLE FRAME") - outer("GRILLE BLADE")), row("Grille's fins behind the blades", "20 – 60", outer("GRILLE BLADE") - outer("GRILLE FIN")),
        row("Grille's floor behind its frame", "40 – 130", -deep("GRILLE")), row("Lamp: cover to the back of its bowl", "≥ 50", -deep("HEAD LAMP")), row("Lamp: cover to the lenses", "15 – 60", outer("HEAD LAMP COVER") - outer("HEAD LAMP LENS")),
        row("Air intake: depth", "≥ 60", -deep("INTAKE")), row("Rail of the sliding door: depth", "30 – 60", -deep("DOOR RAIL")), row("Rear glass behind the doors", "3 – 12", outer("REAR DOOR") - outer("REAR GLASS")),
        row("Rear lamp: cover to its bowl", "≥ 40", -deep("TAIL LAMP BOWL")), row("Rear step behind the doors", "70 – 100", 1000 * (min(p.V[:, 0].min() for p in m.parts if p.name == "REAR DOOR") - min(p.V[:, 0].min() for p in m.parts if p.name == "REAR STEP")))]


# what hangs below the floor and is hardly seen: not part of the outline
UNDER = ("AERIAL", "FUEL TANK", "BATTERY", "ENGINE", "SUBFRAME", "CONTROL", "TIE", "DRIVE", "DIFF", "SILL RAIL", "CROSS", "DAMPER", "SPRING", "EXHAUST", "SILENCER", "FRONT AXLE", "REAR AXLE", "LEAF", "BRAKE", "KNUCKLE", "MUD", "STRUT",
         "UNDERSIDE", "HANDBRAKE", "PROP", "STABIL")


def shadow(m, across, low, size, px):
    """What of the picture (pixels of ``px`` metres) the vehicle covers, seen along the ground -> (with the holes in it filled, square metres of holes)."""
    from PIL import Image, ImageDraw
    image = Image.new("L", size)
    draw = ImageDraw.Draw(image)
    for p in m.parts:
        if not p.name.startswith(UNDER):
            q = (np.stack([p.V[:, 0] * across[0] + p.V[:, 1] * across[1], p.V[:, 2]], 1) - low) / px
            for t in q[p.T].reshape(-1, 6):
                draw.polygon(t.tolist(), fill=255)
    had = np.array(image) > 0
    ImageDraw.floodfill(image, (0, 0), 128)
    whole = np.array(image) != 128
    return whole, float((whole & ~had).sum()) * px * px


def outline_off(full, m, px=.004) -> dict:
    """How far the outline of ``m`` lies from ``full``'s, from four sides -> {side: (mm at the worst place, mm within which 99 % lies, cm² of holes)}."""
    from mathutils.kdtree import KDTree

    def rim(a):
        b = np.pad(a, 1)
        return np.argwhere(a & ~(b[:-2, 1:-1] & b[2:, 1:-1] & b[1:-1, :-2] & b[1:-1, 2:]))
    out = {}
    for side, (ax, ay) in {"side": (1, 0), "front": (0, 1), "front corner": (.707, -.707), "rear corner": (.94, .34)}.items():
        P = np.concatenate([p.V[:, 0] * ax + p.V[:, 1] * ay for p in full.parts])
        low, size = np.array([P.min() - .1, -.1]), (int((np.ptp(P) + .2) / px), int((max(p.V[:, 2].max() for p in full.parts) + .3) / px))
        got = [shadow(q, (ax, ay), low, size, px) for q in (full, m)]
        a, b = rim(got[0][0]), rim(got[1][0])
        d = []
        for x, y in ((a, b), (b, a)):
            tree = KDTree(len(y))
            for i, (r, c) in enumerate(y.tolist()):
                tree.insert((r, c, 0), i)
            tree.balance()
            d.append(np.array([tree.find((r, c, 0))[2] for r, c in x.tolist()]) * px * 1000)
        out[side] = (round(max(q.max() for q in d)), round(max(np.percentile(q, 99) for q in d)), round(got[1][1] * 1e4))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", nargs="?", default="large")
    p.add_argument("--size", default="")
    p.add_argument("--out", default="")
    p.add_argument("--keep", default="", help="the folder of made vans (tools/van_sheet.py), for --outlines and the vans with a file of their own")
    p.add_argument("--outlines", action="store_true", help="only Traffic's and the farthest shape's outline against Normal's")
    a = p.parse_args(argv)
    if a.outlines:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import van_sheet
        full = van_sheet.made(a.kind, a.size, "near", a.keep)
        for level in ("light", "distant"):
            for side, (worst, most, holes) in outline_off(full, van_sheet.made(a.kind, a.size, level, a.keep)).items():
                print(f"{level:8s} {side:13s} 99 % within {most:3d} mm, worst {worst:3d} mm, holes {holes} cm²", flush=True)
        return 0
    if a.kind in READ:
        m, rows, lines, s = measure_read(a.kind, a.size)
    else:
        m, rows, lines = measure(a.kind, a.size, a.keep)
        s = steps(m) if a.kind == "large" else own(a.kind).steps(m)
    for what, real, ours, d, unit in rows:
        print(f"{what:70s} {real:8.1f} {ours:8.1f} {d:+7.1f} {unit}{'   <-- more than allowed' if abs(d) > (2 if unit == '°' else 30) else ''}")
    for what, want, v in s:
        print(f"{what:70s} {want:>10s} {v:8.1f} mm")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"glass": rows, "steps": s, "lines": {k: [np.round(q, 4).tolist() for q in v] for k, v in lines.items()}}, f, ensure_ascii=False, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
