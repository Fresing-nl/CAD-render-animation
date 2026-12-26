"""The small city van against the real one (task 0887b2): what ``tools/van_measure.py city`` runs.

The real numbers were read from the maker's drawing (side and top) and two photos whose camera was worked out (links: ``tasks/0887/REF-vans.md``, type 1), in the
drawing's coordinates: metres, x forward from the front axle, y left, z up. Numbers only: the drawing and the photos are not in the repository."""
from __future__ import annotations

import math

import numpy as np

REAL = {
    # half of the windscreen from the front; its line in the middle and along the pillar from the side
    "screen": [(0, 1.555), (.278, 1.552), (.417, 1.549), (.555, 1.544), (.659, 1.538), (.680, 1.532), (.692, 1.518), (.694, 1.503), (.711, 1.441), (.724, 1.344), (.735, 1.246), (.742, 1.149), (.746, 1.058), (.735, 1.034), (.700, 1.020), (0, 1.019)],
    "middle": [(-.136, 1.067), (-.258, 1.155), (-.465, 1.295), (-.676, 1.429), (-.892, 1.555)], "pillar": [(-.235, 1.052), (-.368, 1.149), (-.508, 1.246), (-.653, 1.344), (-.805, 1.441), (-.963, 1.538)],
    "door": [(-1.548, 1.541), (-1.512, 1.575), (-1.308, 1.559), (-1.155, 1.525), (-1.002, 1.463), (-.849, 1.380), (-.697, 1.283), (-.545, 1.181), (-.363, 1.056), (-.345, 1.033), (-.393, 1.006), (-.565, 1.018), (-1.002, 1.040), (-1.358, 1.059), (-1.444, 1.101), (-1.480, 1.173), (-1.516, 1.367)],
    "bonnet": [(0, .020), (.249, .020), (.373, .013), (.497, -.010), (.622, -.060), (.746, -.147)],                   # its rear edge from above (y, x)
    "lamp": [(.470, .711), (.527, .699), (.617, .680), (.652, .673), (.697, .671), (.790, .688), (.828, .702), (.840, .728), (.846, .763), (.850, .812), (.843, .845), (.820, .859), (.784, .858), (.691, .844), (.576, .823), (.478, .811)],
    "grille": [(0, .709), (.456, .709), (.478, .812), (0, .802)],
    "half": [(.60, .914), (.76, .915), (.94, .891), (1.20, .842), (1.44, .787), (1.55, .753)],
    "arch": [(.386, .310), (.366, .440), (.300, .556), (.190, .645), (0, .690), (-.190, .645), (-.300, .556), (-.366, .440), (-.386, .310)],
    "doors": [(.688, 1.10), (.688, 1.17), (.675, 1.28), (.655, 1.41), (.630, 1.51), (.672, .80), (.675, .95)],
    "size": {"length": 4.500, "wheelbase": 2.755, "width without mirrors": 1.855, "width with mirrors": 2.100, "height, empty": 1.819, "load floor over the ground": .586}}


def measure(size="", keep=""):
    from mathutils.bvhtree import BVHTree
    import van_measure as M
    import van_sheet
    from fresing_render.core.vehicles import van_kit as K
    from fresing_render.core.vehicles.vans_new.city import RIDE
    R = REAL
    m = van_sheet.made("city", size, "close", keep)
    for p in m.parts:
        p.V = p.V - [0, 0, RIDE]
    of = lambda *names: [p for p in m.parts if p.name in names]                                              # noqa: E731
    left = lambda ps: [K.halves(p)[0] if p.V[:, 1].min() < 0 < p.V[:, 1].max() else p for p in ps if p.V[:, 1].max() > 0]      # noqa: E731
    tree = lambda ps: BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + n for p, n in zip(ps, np.cumsum([0] + [len(p.V) for p in ps[:-1]]))]).tolist())     # noqa: E731
    rows, lines = [], {}
    add = lambda what, real, ours, unit="mm": rows.append([what, round(float(real), 1), round(float(ours), 1), round(float(ours) - float(real), 1), unit])        # noqa: E731
    # ---- windscreen from the front
    S = np.array(R["screen"], float)
    o = M.outline(of("WINDSCREEN", "WINDSCREEN EDGE"), [1, 2])
    full = np.concatenate([S, (S * [-1, 1])[::-1]])
    lines["Windscreen, from the front"] = (full.tolist(), o.tolist())
    wide = lambda P, z: 2000 * np.abs(M.cross_at(P, z)).max()                                                  # noqa: E731
    for nm, z in (("near its lower edge", 1.06), ("half way", 1.295), ("near its upper edge", 1.50)):
        add("Windscreen: width " + nm, wide(S, z), wide(o, z))
    tall = lambda P, y: 1000 * float(np.ptp(M.cross_at(P, y, 0)))                                              # noqa: E731
    add("Windscreen: height in the middle", tall(S, .02), tall(o, .02))
    add("Windscreen: height beside the pillar", tall(S, .66), tall(o, .66))
    rise = lambda P, y0, y1, f: 1000 * float(f(M.cross_at(P, y0, 0)) - f(M.cross_at(P, y1, 0)))                # noqa: E731
    add("Upper edge: how much higher in the middle than at 0.55 m", rise(S, .02, .55, np.max), rise(o, .02, .55, np.max))
    half = o[o[:, 0] > .3]
    half = half[np.argsort(np.arctan2(half[:, 1] - 1.29, half[:, 0] - .5))]
    add("Upper corners: radius", 35, 1000 * M.radius(half, (.688, 1.530), .05))
    e = 1000 * M.far(M.dense(full, closed=True), o)
    add("Windscreen: largest distance between the two outlines", 0, e.max())
    add("Windscreen: distance on average", 0, e.mean())
    # ---- from the side: slopes
    t = tree(of("WINDSCREEN", "WINDSCREEN EDGE"))
    x = lambda y, z: float(t.ray_cast((4, y, z), (-1, 0, 0))[0].x)                                             # noqa: E731
    tilt = lambda P: math.degrees(math.atan2(P[-1][1] - P[0][1], P[0][0] - P[-1][0]))                         # noqa: E731
    mid, pil = np.array(R["middle"]), np.array(R["pillar"])
    add("Windscreen: slope in the middle", tilt(mid), tilt([(x(0, z), z) for z in (1.067, 1.535)]), "°")
    add("Windscreen: slope along the pillar, from the side", tilt(pil[1:5]), tilt([(x(float(np.interp(z, [1.149, 1.246, 1.344, 1.441], [.742, .735, .724, .711])) - .008, z), z) for z in (1.149, 1.441)]), "°")
    z = np.linspace(1.08, 1.53, 10)
    add("Windscreen: bend from bottom to top, middle", 1000 * np.ptp(_bow(mid[:, 1], mid[:, 0])), 1000 * np.ptp(_bow(z, np.array([x(0, q) for q in z]))))
    # ---- the door's window
    F = np.array(R["door"], float)
    win = left(of("DOOR GLASS", "DOOR GLASS EDGE", "QUARTER GLASS", "QUARTER GLASS EDGE", "DOOR WINDOW FRAME", "QUARTER FRAME", "DOOR GLASS RUBBER"))
    o = M.outline(win, [0, 2], .006)
    lines["Door window with its frame, from the side"] = (F.tolist(), o.tolist())
    e = 1000 * M.far(M.dense(F, closed=True), o)
    add("Door window: largest distance between the two outlines", 0, e.max())
    add("Door window: distance on average", 0, e.mean())
    for nm, xx in (("front (0.50 m behind the axle)", -.50), ("middle (0.90 m)", -.90), ("rear (1.30 m)", -1.30)):
        add(f"Belt line under the glass, {nm}", 1000 * M.cross_at(F, xx, 0).min(), 1000 * M.cross_at(o, xx, 0).min())
    add("Door window: upper edge at 1.10 m", 1000 * M.cross_at(F, -1.10, 0).max(), 1000 * M.cross_at(o, -1.10, 0).max())
    add("Post between the window and the door's rear edge, at 1.35 m height", 1000 * (1.618 - 1.513), 1000 * (float(np.abs(_edge(left(of("FRONT DOOR")), 1.35)) - np.abs(M.cross_at(o, 1.35)).max())))
    body = tree([p for p in m.parts if "MIRROR" not in p.name and "AERIAL" not in p.name])
    y = lambda x, z: float(body.ray_cast((x, 3, z), (0, -1, 0))[0].y)                                         # noqa: E731
    H = np.array(R["half"], float)
    lean = lambda a, b, d: math.degrees(math.atan2(a - b, d))                                                  # noqa: E731
    add("Side leans in between 1.20 m and 1.44 m", lean(np.interp(1.2, *H.T), np.interp(1.44, *H.T), .24), lean(y(-2.2, 1.20), y(-2.2, 1.44), .24), "°")
    for zz, h in R["half"]:
        add(f"Half width at {zz:.2f} m", 1000 * h, 1000 * (y(-2.2, zz) + (.009 if 1.13 < zz < 1.57 else 0)))          # (beside the pressed field)
    # ---- other outlines
    for nm, key, parts in (("Head lamp", "lamp", ("HEAD LAMP COVER",)), ("Grille opening", "grille", ("GRILLE",))):
        P = np.array(R[key], float)
        o = M.outline(left(of(*parts)) if key == "lamp" else of(*parts), [1, 2])
        if key == "lamp":
            o = o[o[:, 0] > 0]
        q = P if key == "lamp" else np.concatenate([P, (P * [-1, 1])[::-1]])
        lines[nm + ", from the front"] = (q.tolist(), o.tolist())
        e = 1000 * M.far(M.dense(P, closed=key == "lamp"), o)
        add(nm + ": largest distance between the two outlines", 0, e.max())
        add(nm + ": distance on average", 0, e.mean())
    b = np.array(R["bonnet"])
    ours = np.array([_cut(of("BONNET"), 1, q + 1e-6)[:, 0].min() for q in b[:, 0]])
    add("Bonnet: rear edge from above, largest distance", 0, 1000 * np.abs(ours - b[:, 1]).max())
    lines["Bonnet's rear edge, from above"] = ([(q, w) for q, w in b], [(q, w) for q, w in zip(b[:, 0], ours)])
    A = np.array(R["arch"])
    W = left(of("WING"))
    V = np.concatenate([p.V for p in W])
    V = V[(np.hypot(V[:, 0], V[:, 2] - .31) < .46) & (V[:, 1] > .8) & (V[:, 2] > .30)]
    ours = np.array([np.hypot(*(V[np.abs(np.arctan2(V[:, 2] - .31, V[:, 0]) - w) < .06][:, [0, 2]] - [0, .31]).T).min() for w in (math.pi / 2, 2.2, 2.6)])
    real = np.array([np.interp(w, np.arctan2(A[:, 1] - .31, A[:, 0]), np.hypot(A[:, 0], A[:, 1] - .31)) for w in (math.pi / 2, 2.2, 2.6)])
    add("Wheel arch: largest distance", 0, 1000 * np.abs(ours - real).max())
    D = left(of("REAR DOOR"))
    P = np.concatenate([p.V for p in D])
    add("Rear doors: largest distance of their outer edge", 0, 1000 * max(abs(P[np.abs(P[:, 2] - zz) < .015, 1].max() - h) for h, zz in R["doors"]))
    V = np.concatenate([p.V for p in m.parts if "AERIAL" not in p.name])
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL", "DOOR HANDLE", "DOOR LOCK", "NUMBER PLATE"))])
    T = np.concatenate([p.V for p in m.parts if p.name in ("BODY", "ROOF")])
    B = dict(R["size"], **({"length": 4.853, "wheelbase": 2.970} if "l2" in size.split() else {}))
    add("Length, without number plates", 1000 * B["length"], 1000 * np.ptp(W[:, 0]))
    add("Wheelbase", 1000 * B["wheelbase"], 1000 * (m.axles[0].x - m.axles[1].x))
    add("Width without mirrors and door handles", 1000 * B["width without mirrors"], 2000 * np.abs(W[:, 1]).max())
    add("Width with mirrors", 1000 * B["width with mirrors"], 2000 * np.abs(V[:, 1]).max())
    add("Height, empty, without aerial", 1000 * B["height, empty"], 1000 * (T[:, 2].max() + RIDE))
    return m, rows, lines


def _bow(z, x):
    """A line's distance from the straight one between its ends."""
    a = math.hypot(z[-1] - z[0], x[-1] - x[0])
    return ((x - x[0]) * (z[-1] - z[0]) - (z - z[0]) * (x[-1] - x[0])) / a


def _cut(parts, axis, at):
    """Where the triangles of some parts pass through a plane -> points."""
    out = [np.zeros((0, 3))]
    for p in parts:
        E = np.concatenate([p.T[:, [0, 1]], p.T[:, [1, 2]], p.T[:, [2, 0]]])
        a, b = p.V[E[:, 0]], p.V[E[:, 1]]
        u, w = a[:, axis] - at, b[:, axis] - at
        on = u * w < 0
        out.append(a[on] + (b[on] - a[on]) * (u[on] / (u[on] - w[on]))[:, None])
    return np.concatenate(out)


def _edge(parts, z):
    """x of the rearmost point at a height."""
    return _cut(parts, 2, z)[:, 0].min()


def steps(m):
    """How far pieces stand before or behind the smooth skin they are cut from -> rows [what, wanted, ours mm]."""
    from fresing_render.core.vehicles.vans_new.city import Rows, form, opening
    from mathutils.bvhtree import BVHTree
    f = m.skin.form if m.skin else form(Rows())                                                             # (a kept van has no skin with it)
    away = lambda *n: np.concatenate([1000 * f.field(p.V[np.unique(p.T)]) for p in m.parts if p.name in n])      # noqa: E731
    outer = lambda *n: float(np.percentile(away(*n), 75))                                                      # noqa: E731
    mid = lambda *n: float(np.median(away(*n)))                                                               # noqa: E731
    deep = lambda *n: float(np.percentile(away(*n), 4))                                                        # noqa: E731
    ps = [p for p in m.parts if p.name in ("WING", "BODY", "FRONT DOOR")]
    side = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + n for p, n in zip(ps, np.cumsum([0] + [len(p.V) for p in ps[:-1]]))]).tolist())
    out = lambda x, z: 1000 * float(f.field(np.array([side.ray_cast((x, 3, z), (0, -1, 0))[0][:]]))[0])          # noqa: E731  (a point of the side: how far before the smooth skin)
    row_ = lambda z: float(np.mean([out(x, z) for x in (-1.0, -1.2, -1.5)]))                                   # noqa: E731
    ring = np.array(opening(0))
    o = ring[(ring[:, 1] > .55) & (ring[:, 0] < .1)]
    away_ = lambda d: [(p + (p - [0, .31]) / np.linalg.norm(p - [0, .31]) * d) for p in o]                      # noqa: E731
    flare = float(np.median([out(*p) for p in away_(.025)]) - np.median([out(*p) for p in away_(.09)]))
    fold = row_(.68) - min(row_(z) for z in np.arange(.36, .48, .01))
    crease = row_(.70) - min(row_(z) for z in np.arange(.90, 1.0, .01))
    row = lambda what, want, v: [what, want, round(float(v), 1)]                                               # noqa: E731
    low_x = lambda n: min(p.V[:, 0].min() for p in m.parts if p.name == n)                                     # noqa: E731
    return [
        row("Windscreen behind the roof's edge and the pillars", "5 – 15", outer("BODY") - outer("WINDSCREEN")), row("Door glass behind the door's frame", "5 – 20", outer("DOOR WINDOW FRAME") - outer("DOOR GLASS")),
        row("Fixed front pane behind the door's frame", "3 – 15", outer("DOOR WINDOW FRAME") - outer("QUARTER GLASS")), row("Shelf under the windscreen, below the sheet", "40 – 80", -deep("COWL")),
        row("Black bumper before the wing", "2 – 12", mid("BUMPER") - mid("WING")), row("Panel round the air intake behind the bumper", "3 – 15", mid("BUMPER") - mid("INTAKE PANEL")),
        row("Flares over the wheels before the side", "10 – 20", flare), row("Hollow low in the doors", "15 – 30", fold), row("Fold along the side under the windows", "8 – 20", crease), row("Joint: painted edge down to the black behind it", "≥ 15", -deep("JOINT BACK")),
        row("Grille's blade behind its frame", "2 – 30", outer("GRILLE FRAME") - outer("GRILLE BLADE")), row("Grille's fins behind the blade", "15 – 60", outer("GRILLE BLADE") - outer("GRILLE FIN")),
        row("Grille's floor behind its frame", "40 – 130", -deep("GRILLE")), row("Lamp: cover to the back of its bowl", "≥ 50", -deep("HEAD LAMP")), row("Lamp: cover to the lenses", "15 – 60", outer("HEAD LAMP COVER") - outer("HEAD LAMP LENS")),
        row("Air intake: depth", "≥ 60", -deep("INTAKE")), row("Rail of the sliding door: depth", "30 – 60", -deep("DOOR RAIL")), row("Rear lamp: cover to its bowl", "≥ 30", -deep("TAIL LAMP BOWL")),
        row("Rear bumper behind the doors", "60 – 100", 1000 * (low_x("REAR DOOR") - low_x("REAR BUMPER")))]
