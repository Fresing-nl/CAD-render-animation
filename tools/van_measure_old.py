"""How far the two older vans lie from the real ones (task 0887d): glass, outlines, sizes, steps in depth.

    ~/venv/bin/python tools/van_measure_old.py old --out tasks/0887_page/d/old_measures.json
    ~/venv/bin/python tools/van_measure_old.py large_old --size "l3 high" --out tasks/0887_page/d/large_old_measures.json

There is no four-view drawing of these two that may be read, so the real numbers come from photographs: the camera of each photo was worked out from 40 to 50
points whose places are known (wheels, sizes of the sheet), then points of the outlines were read through it. Two photos each say the same within 5 to 8 mm.
Metres; x forward from the front axle, y to the left, z up from the road. Ours are measured on the finished mesh at Close-up."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [p for p in (ROOT, os.path.join(ROOT, "tools")) if p not in sys.path]
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from fresing_render.core.vehicles.van_kit import through  # noqa: E402
from van_measure import cross_at, dense, far, outline  # noqa: E402

REAL = {
    "old": {
        "screen": [(0, 2.018), (.40, 2.0095), (.70, 1.9925), (.812, 1.980), (.848, 1.970), (.873, 1.950), (.886, 1.920), (.891, 1.885), (.902, 1.80), (.921, 1.60), (.9285, 1.41), (.923, 1.374), (.908, 1.346), (.880, 1.329), (.84, 1.3245), (.40, 1.3315), (0, 1.333)],
        "slope": [(.938, 1.333), (.523, 2.018)], "bend": .086, "corner": (.875, 1.955), "heights": (1.40, 1.65, 1.93), "beside": .80,
        "window": [(-.305, 1.42), (-.27, 1.394), (.610, 1.394), (.640, 1.41), (.612, 1.470), (.418, 1.86), (.38, 1.883), (-.27, 1.883), (-.305, 1.85)], "belt": [(-.30, 1.394), (.60, 1.394)], "belt at": (.45, 0, -.25), "post": (1.60, .4424),
        "door": [(-.380, .831), (0, .829), (.149, .797), (.231, .751), (.298, .684), (.341, .605), (.371, .516), (.400, .460), (.717, .468), (.732, .559), (.738, .80), (.736, 1.008), (.733, 1.330), (.710, 1.407), (.513, 1.832), (.470, 1.908), (.445, 1.917), (-.380, 1.923)],
        "arch": [(.374, .392), (.362, .490), (.327, .583), (.268, .662), (.190, .720), (.098, .756), (0, .767), (-.098, .756), (-.190, .720), (-.268, .662), (-.327, .583), (-.362, .490), (-.374, .392)],
        "grille": [(0, .7575), (.55, .757), (.890, .756), (.9165, .780), (.919, .960), (.893, .9875), (.55, .9985), (0, 1.003)], "lamp": (.803, .874, .104),
        "half": [(.62, 1.008), (1.0, 1.014), (1.60, .980), (1.915, .952)], "half at": -1.2,
        "size": {"Length, bumper to bumper": 4.840, "Wheelbase": 2.500, "Width without mirrors and bumpers": 2.040, "Height without aerial": 2.170}},
    "large_old": {
        "screen": [(0, 2.1015), (.30, 2.0995), (.60, 2.094), (.782, 2.0885), (.805, 2.082), (.818, 2.068), (.8245, 2.045), (.841, 1.95), (.862, 1.78), (.880, 1.60), (.886, 1.452), (.884, 1.434), (.872, 1.4215), (.85, 1.419), (.45, 1.424), (0, 1.4245)],
        "slope": [(.037, 1.423), (-.608, 2.101)], "bend": .1215, "corner": (.808, 2.075), "heights": (1.47, 1.75, 2.04), "beside": .77,
        "window": [(-.446, 1.336), (-.446, 1.762), (-.537, 1.853), (-.630, 1.937), (-.700, 1.987), (-.775, 2.025), (-.900, 2.056), (-1.070, 2.078), (-1.205, 2.084), (-1.250, 2.070), (-1.280, 2.035), (-1.290, 1.985), (-1.279, 1.786), (-1.257, 1.672), (-1.222, 1.560),
                   (-1.180, 1.489), (-1.120, 1.452), (-1.050, 1.434), (-.750, 1.385), (-.470, 1.337)], "belt": [(-1.05, 1.434), (-.75, 1.385), (-.47, 1.337)], "belt at": (-.55, -.75, -1.0), "post": (1.60, -.688),
        "door": [(-1.189, .335), (-.560, .335), (-.530, .470), (-.500, .575), (-.456, .690), (-.400, .780), (-.330, .848), (-.258, .896), (-.252, 1.10), (-.252, 1.30), (-.254, 1.560), (-.272, 1.622), (-.363, 1.744), (-.522, 1.908), (-.633, 2.003), (-.738, 2.063), (-.910, 2.103),
                 (-1.112, 2.128), (-1.330, 2.140), (-1.349, 2.10), (-1.350, 1.85), (-1.338, 1.45), (-1.320, 1.067), (-1.273, .769)],
        "arch": [(.386, .420), (.375, .600), (.352, .700), (.318, .757), (.233, .806), (.120, .834), (0, .841), (-.100, .830), (-.196, .797), (-.290, .735), (-.360, .635), (-.400, .520), (-.440, .380)],
        "grille": [(0, .776), (.500, .777), (.527, .782), (.646, .823), (.655, .944), (.670, 1.070), (.678, 1.108), (.655, 1.104), (.548, 1.082), (.300, 1.0745), (0, 1.073)],
        "cover": [(.655, .822), (.664, .944), (.680, 1.072), (.692, 1.130), (.753, 1.173), (.840, 1.212)],
        "half": [(1.07, .985), (1.35, .967), (1.80, .921), (2.15, .878), (2.30, .850)], "half at": -3.60,
        "size": {"Length with the step": 6.940, "Wheelbase": 4.325, "Width without mirrors": 1.993, "Height without aerial": 2.630}}}
NAMES = {"old": dict(grille=("GRILLE", "GRILLE FRAME", "HEAD LAMP PANEL"), front="grille and lamps in one band", body=("BODY", "ROOF", "GUTTER")), "large_old": dict(grille=("GRILLE", "GRILLE FRAME"), front="grille opening", body=("BODY", "ROOF", "ROOF MIDDLE"))}
BUMP = ("FRONT BUMPER", "REAR BUMPER", "BUMPER BOLT")


def bow(P, at, reach=.038):
    """The radius of the circle that fits a line best round ``at``."""
    P = P[np.linalg.norm(P - at, axis=1) < reach]
    a = np.linalg.lstsq(np.column_stack([2 * P, np.ones(len(P))]), (P * P).sum(1), rcond=None)[0]
    return float(math.sqrt(a[2] + a[0] ** 2 + a[1] ** 2))


def tree_of(parts):
    from mathutils.bvhtree import BVHTree
    V, T, n = [], [], 0
    for p in parts:
        V.append(p.V)
        T.append(p.T + n)
        n += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())


def measure(kind, size="", keep=""):
    """-> (the van, rows [what, real, ours, off by, unit], lines {name: (the real outline, ours, …)})."""
    import van_sheet
    from fresing_render.core.vehicles import van_kit as K
    R, N = REAL[kind], NAMES[kind]
    m = van_sheet.made(kind, size, "close", keep)
    of = lambda *names: [p for p in m.parts if p.name in names]                                              # noqa: E731
    left = lambda ps: [K.halves(p)[0] if p.V[:, 1].min() < 0 < p.V[:, 1].max() else p for p in ps if p.V[:, 1].max() > 0]      # noqa: E731
    rows, lines = [], {}
    add = lambda what, real, ours, unit="mm": rows.append([what, round(real, 1), round(ours, 1), round(ours - real, 1), unit])        # noqa: E731
    glass = of("WINDSCREEN", "WINDSCREEN EDGE")
    S = np.array(R["screen"], float)
    o = outline(glass, [1, 2])
    lines["Windscreen, from the front"] = (np.concatenate([S, (S * [-1, 1])[::-1]]).tolist(), o.tolist())
    wide = lambda P, z: 2000 * np.abs(cross_at(P, z)).max()                                                    # noqa: E731
    z0, zm, z1 = R["heights"]
    for nm, z in (("near its lower edge", z0), ("half way", zm), ("near its upper edge", z1)):
        add(f"Windscreen: width {nm}", wide(S, z), wide(o, z))
    tall = lambda P, y: 1000 * float(np.ptp(cross_at(P, y, 0)))                                                # noqa: E731
    add("Windscreen: height in the middle", tall(S, .02), tall(o, .02))
    add("Windscreen: height beside the pillar", tall(S, R["beside"]), tall(o, R["beside"]))
    rise = lambda P, y0, y1, f: 1000 * float(f(cross_at(P, y0, 0)) - f(cross_at(P, y1, 0)))                    # noqa: E731
    for y in (.60, .78):
        add(f"Upper edge: how much higher in the middle than at {y:.2f} m", rise(S, .02, y, np.max), rise(o, .02, y, np.max))
    add("Lower edge: how much higher in the middle than at 0.78 m", rise(S, .02, .78, np.min), rise(o, .02, .78, np.min))
    c = np.array(R["corner"])
    add("Upper corners: radius", 1000 * bow(through(S[2:9], .01), c), 1000 * bow(dense(o, .005, closed=True), c))
    e = 1000 * far(dense(S), o)
    add("Windscreen: largest distance between the two outlines", 0, e.max())
    # its slope and bend
    tree = tree_of(glass)
    x = lambda y, z: float(tree.ray_cast((4, y, z), (-1, 0, 0))[0].x)                                          # noqa: E731
    a, b = R["slope"]
    add("Windscreen: slope in the middle", math.degrees(math.atan2(b[1] - a[1], a[0] - b[0])), math.degrees(math.atan2(z1 - z0, x(0, z0) - x(0, z1))), "°")
    for y in (.60, .78):
        add(f"Bend: how far it has gone back at {y:.2f} m", 1000 * R["bend"] * y * y, 1000 * (x(0, zm) - x(y, zm)))
    # ---- the door's window
    W = np.array(R["window"], float)
    names = [p.name for p in m.parts if p.name.startswith(("DOOR GLASS", "QUARTER GLASS", "WINDOW GUIDE", "DOOR WINDOW FRAME", "DOOR WINDOW RUBBER"))]
    o = outline(left(of(*set(names))), [0, 2])
    lines["Door window, from the side"] = (W.tolist(), o.tolist())
    e = 1000 * far(dense(W, closed=True), o)
    add("Door window: largest distance between the two outlines", 0, e.max())
    add("Door window: distance on average", 0, e.mean())
    B = np.array(sorted(R["belt"]))
    for nm, xx in zip(("front", "middle", "rear"), R["belt at"]):
        add(f"Belt line under the glass, {nm}", 1000 * float(np.interp(xx, *B.T)), 1000 * float(cross_at(o, xx, 0).min()))
    z, xx = R["post"]
    g, q = outline(left(of("DOOR GLASS", "DOOR GLASS EDGE")), [0, 2]), outline(left(of("QUARTER GLASS", "QUARTER GLASS EDGE")), [0, 2])
    lines["The two panes in the door, from the side"] = (W.tolist(), g.tolist(), q.tolist())
    add("Post between the two panes, middle of it from the front axle", 1000 * xx, 500 * (float(cross_at(g, z).max()) + float(cross_at(q, z).min())))
    # ---- door, arch, face
    D = np.array(R["door"], float)
    o = outline(left(of("FRONT DOOR", "DOOR GUARD", "DOOR GLASS", "QUARTER GLASS", "DOOR WINDOW FRAME", "DOOR SAIL", "HANDLE BOWL")), [0, 2])
    lines["Front door, from the side"] = (D.tolist(), o.tolist())
    q = dense(D, closed=True)
    e = 1000 * far(q[q[:, 1] > (0 if kind == "old" else .84)], o)                                               # (below it the guard strip runs on over the joint)
    add("Front door: largest distance between the two outlines", 0, e.max())
    A = np.array(R["arch"], float)
    side = tree_of([p for p in m.parts if p.name in ("BODY", "WING", "FRONT DOOR", "FRONT BUMPER", "ARCH FLARE", "DOOR GUARD", "ARCH GUARD")])
    c = np.array([0, float(A[:, 1].min())])                                                                     # out from the wheel's middle until the sheet is met
    got = []
    for d in dense(A) - c:
        n = np.linalg.norm(d)
        u = d / n
        got.append(next((c + u * s for s in np.arange(n - .06, n + .06, .002) if side.ray_cast((c[0] + u[0] * s, 1.3, c[1] + u[1] * s), (0, -1, 0), .42)[0]), c + u * (n + .06)))
    lines["Front wheel's opening"] = ([*A.tolist(), [float(A[-1, 0]), .30], [float(A[0, 0]), .30]], [*np.array(got).tolist(), [float(got[-1][0]), .30], [float(got[0][0]), .30]])
    add("Front wheel's opening: largest distance between the two outlines", 0, 1000 * far(dense(A), np.array(got), False).max())
    P = np.array(R["grille"], float)
    o = outline(of(*N["grille"]), [1, 2])
    lines[N["front"].capitalize() + ", from the front"] = (np.concatenate([P, (P * [-1, 1])[::-1]]).tolist(), o.tolist())
    add(N["front"].capitalize() + ": largest distance between the two outlines", 0, 1000 * far(dense(P), o).max())
    if "lamp" in R:
        y, z, r = R["lamp"]
        o = outline(left(of("HEAD LAMP MASK RIM")), [1, 2])
        t = np.linspace(0, 2 * math.pi, 49)[:-1]
        lines["Head lamp's ring, from the front"] = (np.stack([y + r * np.cos(t), z + r * np.sin(t)], 1).tolist(), o.tolist())
        lo, hi = o.min(0), o.max(0)
        add("Head lamp: diameter over its ring", 2000 * r, 500 * float((hi - lo).sum()))
        add("Head lamp: its middle from the van's middle", 1000 * y, 500 * (lo[0] + hi[0]))
        add("Head lamp: its middle over the road", 1000 * z, 500 * (lo[1] + hi[1]))
    if "cover" in R:
        P = np.array(R["cover"], float)
        o = outline(left(of("HEAD LAMP COVER")), [1, 2])
        lines["Head lamp, from the front (its outer end from the side)"] = (P.tolist() + P[::-1].tolist(), o.tolist())
        add("Head lamp: largest distance between the two outlines", 0, 1000 * far(dense(P), o).max())
    # ---- sides and sizes
    body = tree_of([p for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL", "DOOR HANDLE")) and p.name not in BUMP and not p.node.startswith("wheel")])
    y = lambda z: float(body.ray_cast((R["half at"], 3, z), (0, -1, 0))[0].y)                                 # noqa: E731
    H = np.array(R["half"], float)
    for z, h in R["half"]:
        add(f"Half width at {z:.2f} m", 1000 * h, 1000 * y(z))
    a, b = (H[-2], H[-1]) if kind == "old" else (H[1], H[3])
    lean = lambda p, q: math.degrees(math.atan2(p - q, b[0] - a[0]))                                          # noqa: E731
    add(f"Side leans in between {a[0]:.2f} m and {b[0]:.2f} m", lean(a[1], b[1]), lean(y(a[0]), y(b[0])), "°")
    A = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL", "PLATE", "NUMBER"))])
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL", "DOOR HANDLE", "MUD", "REAR DOOR HINGE")) and p.name not in BUMP and not p.node.startswith("wheel")])
    T = np.concatenate([p.V for p in m.parts if p.name in N["body"]])
    for (nm, v), ours in zip(R["size"].items(), (np.ptp(A[:, 0]), m.axles[0].x - m.axles[1].x, 2 * np.abs(W[:, 1]).max(), T[:, 2].max())):
        add(nm, 1000 * v, 1000 * float(ours))
    return m, rows, lines


def steps(kind, m):
    """How far pieces stand before or behind the smooth skin they are cut from -> rows [what, wanted, ours mm] (task 0885's rule)."""
    f = m.skin.form
    away = lambda *n: np.concatenate([1000 * f.field(p.V[np.unique(p.T)]) for p in m.parts if p.name in n])      # noqa: E731
    outer = lambda *n: float(np.percentile(away(*n), 75))                                                      # noqa: E731
    deep = lambda *n: float(np.percentile(away(*n), 4))                                                        # noqa: E731
    row = lambda what, want, v: [what, want, round(v, 1)]                                                      # noqa: E731
    both = [row("Joint: painted edge down to the black behind it", "≥ 15", -deep("JOINT BACK")), row("Grille's floor behind the sheet", "≥ 25", -deep("GRILLE"))]
    if kind == "old":
        return [row("Windscreen's rubber bead before the pane", "8 – 25", outer("SCREEN BEAD") - outer("WINDSCREEN")), row("Door glass behind the door's frame", "5 – 20", outer("DOOR WINDOW FRAME") - outer("DOOR GLASS")),
                row("Rain gutter before the side", "10 – 30", outer("GUTTER")), row("Bumper before the face", "50 – 90", outer("FRONT BUMPER")), row("Sliding door's rail cover before the side", "4 – 15", outer("RAIL COVER")),
                row("Lamp: its ring before the sheet", "0 – 30", float(np.median(away("HEAD LAMP MASK RIM")))), row("Lamp: ring to the back of its bowl", "≥ 50", -deep("HEAD LAMP REFLECTOR", "HEAD LAMP BOWL")), *both]
    return [row("Windscreen behind the roof's edge and the pillars", "4 – 15", outer("BODY") - outer("WINDSCREEN")), row("Door glass behind the door's frame", "8 – 25", outer("DOOR WINDOW FRAME") - outer("DOOR GLASS")),
            row("Shelf under the windscreen, below the sheet", "≥ 25", -deep("COWL")), row("Guard strips before the doors", "4 – 20", outer("SLIDE GUARD") - float(np.median(away("SLIDING DOOR", "SIDE PANEL")))),
            row("Lamp: cover to the back of its bowl", "≥ 50", -deep("HEAD LAMP")), row("Lamp: cover to the lenses", "15 – 70", outer("HEAD LAMP COVER") - outer("HEAD LAMP LENS")), row("Air intake: depth", "≥ 60", -deep("INTAKE")),
            row("Rail of the sliding door: depth", "25 – 60", -deep("DOOR RAIL")), row("Rear glass behind the doors", "0 – 12", outer("REAR DOOR") - outer("REAR GLASS")),
            row("Rear step behind the doors", "50 – 100", 1000 * (min(p.V[:, 0].min() for p in m.parts if p.name == "REAR DOOR") - min(p.V[:, 0].min() for p in m.parts if p.name == "REAR STEP"))), *both]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=sorted(REAL))
    p.add_argument("--size", default="")
    p.add_argument("--out", default="")
    a = p.parse_args(argv)
    m, rows, lines = measure(a.kind, a.size or ("l3 high" if a.kind == "large_old" else ""))
    s = steps(a.kind, m)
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
