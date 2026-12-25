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


def measure(kind="large", size=""):
    from fresing_render.core.vehicles import van_kit as K
    from mathutils.bvhtree import BVHTree
    R = REAL[kind]
    m = K.van(kind, size, "close")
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
    q = dense(F[:-1])
    q = q[q[:, 0] < -.46]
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


def steps(m):
    """How far pieces stand before or behind the smooth skin they are cut from: median of their outer faces -> rows [what, wanted, ours mm]."""
    f = m.skin.form
    away = lambda *n: np.concatenate([1000 * f.field(p.V[np.unique(p.T)]) for p in m.parts if p.name in n])      # noqa: E731
    outer = lambda *n: float(np.percentile(away(*n), 75))                                                      # noqa: E731
    mid = lambda *n: float(np.median(away(*n)))                                                               # noqa: E731
    deep = lambda *n: float(np.percentile(away(*n), 4))                                                        # noqa: E731
    W = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.name == "WING" and p.V[:, 1].max() > 0])
    W = np.stack([W[:, 0], W[:, 2], 1000 * f.field(W)], 1)[W[:, 1] > .7]
    at = lambda z0, z1, q: float(np.percentile(W[(np.abs(W[:, 0]) < .35) & (W[:, 1] > z0) & (W[:, 1] < z1), 2], q))                       # noqa: E731
    flare, hollow = at(.80, .915, 90) - at(1.13, 1.20, 60), at(1.13, 1.20, 60) - at(1.02, 1.075, 30)
    G = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.name == "SLIDE GUARD"])
    G = G[(G[:, 0] > -2.75) & (G[:, 0] < -1.6)]                                                              # between the flares
    strip = float(np.percentile(1000 * f.field(G), 80)) - at(1.13, 1.20, 60)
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


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", nargs="?", default="large")
    p.add_argument("--out", default="")
    a = p.parse_args(argv)
    m, rows, lines = measure(a.kind)
    s = steps(m)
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
