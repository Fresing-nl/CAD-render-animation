"""How far a bus lies from the real one (task 0888b): its glass, doors, size, and the steps in depth.

    ~/venv/bin/python tools/bus_measure.py city --keep /tmp/made --out tasks/0888_page/b/city_measures.json

The real numbers were read from photos (``tasks/0888/REF-buses.md`` part 2: the photos were worked out as cameras; metres; x forward from the front axle, y left, z up).
Ours are measured on the finished mesh at Close-up, not taken from the recipe."""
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
from van_measure import cross_at, outline, radius  # noqa: E402

REAL = {"city": {
    # the windscreen and the black field with the sign from the front (half; the corners as read), the driver's window and the panes from the side
    "screen": [(0, 1.215), (1.175, 1.215), (1.175, 1.90), (1.140, 2.580), (0, 2.580)], "field": [(0, .965), (.60, 1.000), (.95, 1.060), (1.20, 1.125)],
    "sign": [(.7925, 2.670), (.7925, 2.940)], "driver": [(.99, 1.340), (1.50, 1.330), (1.95, 1.200), (2.40, 1.190), (2.40, 2.600), (.99, 2.600)],
    "size": {"length": 12.2, "wheelbase": 6.35, "width": 2.55, "height": 3.215}},
    # task 0888c: a low-entry regional bus of 13 m, one photo worked out as a camera (every known point within 2.4 pixels); heights a few cm uncertain
    "regional": {"field": [(1.24, 1.30), (1.17, 2.46), (1.20, 2.79)], "size": {"length": 13.0, "wheelbase": 6.95, "width": 2.55, "height": 3.0}},
    # the bus with a joint: its front, doors and glass are the city bus's; what is new is what lies between the halves
    "articulated": {"size": {"length": 18.1, "width": 2.55}},
        # the touring coach: from the front (half), the driver's window and the panes from the side
        "coach": {"screen": [(0, 1.280), (1.225, 1.280), (1.215, 2.200), (1.190, 3.130), (0, 3.130)], "driver": [(1.425, 1.390), (2.300, 1.390), (2.300, 2.310), (1.425, 2.310)],
                  "joints": [-.731, -2.313, -3.887, -5.476, -6.815], "size": {"length": 12.295, "wheelbase": 6.09, "width": 2.55, "height": 3.68}}}


def city(m, V):
    of = lambda *n: [p for p in m.parts if p.name in n]                                                       # noqa: E731
    side = lambda s, *n: [p for p in of(*n) if p.V[:, 1].min() * s > 0 or p.V[:, 1].max() * s < 0 and s < 0]  # noqa: E731
    R, rows, lines, L = REAL["city"], [], {}, m.layout
    add = lambda what, lo, hi, ours, unit="mm", at="", trust=30: rows.append([what, round(lo, 1), round(hi, 1), round(ours, 1), round(ours - min(max(ours, lo), hi), 1), unit, trust])   # noqa: E731
    # ---- the front
    S = np.array(R["screen"], float)
    o = outline(of("WINDSCREEN", "WINDSCREEN EDGE"), [1, 2])
    g = outline(of("WINDSCREEN"), [1, 2])
    k = outline(of("FRONT FIELD"), [1, 2])
    F = np.array(R["field"], float)
    sign = outline(of("SIGN GLASS"), [1, 2])
    lines["Windscreen with the black under it, and the sign's pane, from the front"] = ([np.concatenate([S[1:4], (S[1:4] * [-1, 1])[::-1]]).tolist(), np.concatenate([F, [(1.20, 1.215), (-1.20, 1.215)], (F * [-1, 1])[::-1]]).tolist(),
                                                                  [(-.7925, 2.67), (.7925, 2.67), (.7925, 2.94), (-.7925, 2.94)]], [g.tolist(), k.tolist(), sign.tolist()])
    wide = lambda P, z: 2000 * np.abs(cross_at(P, z)).max()                                                    # noqa: E731
    add("Windscreen: width near its upper edge", 2280, 2280, wide(g, 2.50))
    add("Windscreen: width half way", 2310, 2390, wide(g, 1.90))
    add("Windscreen: lower edge above the road", 1190, 1240, 1000 * cross_at(g, .01, 0).min())
    add("Windscreen: upper edge above the road", 2580, 2580, 1000 * cross_at(g, .01, 0).max())
    add("Windscreen: height in the middle", 1360, 1360, 1000 * np.ptp(cross_at(g, .01, 0)))
    add("Windscreen: height at the pillar", 1310, 1410, 1000 * np.ptp(cross_at(g, 1.05, 0)))
    add("Black panel under it: lower edge in the middle", 965, 965, 1000 * cross_at(k, .01, 0).min())
    add("Black panel under it: lower edge at the ends (1.10 m out)", 1100, 1150, 1000 * cross_at(k, 1.10, 0).min())
    x = lambda y, z: float(V.ray_cast((6, y, z), (-1, 0, 0))[0].x)                                             # noqa: E731
    tilt = lambda y, a, b: math.degrees(math.atan2(x(y, a) - x(y, b), b - a))                                 # noqa: E731
    add("Windscreen: lean", 2, 3, tilt(.55, 1.42, 2.35), "°", trust=2)
    add("Sign's pane: lean", 10, 10, tilt(.55, 2.66, 2.92), "°", trust=2)
    add("Bend seen from above: middle ahead of the pillar, upper edge", 120, 120, 1000 * (x(0, 2.50) - x(1.14, 2.50)))
    corner = lambda P, y, z: 1000 * radius(P[P[:, 0] > .3], (y, z), .14)                                       # noqa: E731
    add("Sign: the lit pane's width", 1560, 1610, 2000 * np.abs(sign[:, 0]).max()), add("Sign: height of the pane", 280, 280, 1000 * np.ptp(sign[:, 1]))
    add("Sign: lower edge above the road", 2670, 2670, 1000 * sign[:, 1].min()), add("Sign: upper edge above the road", 2940, 2940, 1000 * sign[:, 1].max())
    c = [p for p in of("CORNER GLASS") if p.V[:, 0].max() > 0][0]
    add("Black glass round the corner: from the front to its joint", 300, 300, 1000 * (x(0, 1.9) - c.V[:, 0].max() + (c.V[:, 0].max() - c.V[np.abs(c.V[:, 1]) > .2][:, 0].max())))
    # ---- the sides
    d = side(1, "DRIVER WINDOW GLASS")
    D = np.array(R["driver"], float)
    o = outline(d, [0, 2])
    lines["Driver's window, from the side (the front is on the right)"] = ([D.tolist()], [o.tolist()])
    x0, x1 = o[:, 0].max(), o[:, 0].min()
    add("Driver's window: length", 1400, 1400, 1000 * (x0 - x1), trust=50), add("Driver's window: upper edge", 2600, 2600, 1000 * o[:, 1].max())
    add("Driver's window: lower edge at the rear", 1340, 1340, 1000 * cross_at(o, x1 + .15, 0).min()), add("Driver's window: lower edge at the front", 1190, 1190, 1000 * cross_at(o, x0 - .15, 0).min())
    f = outline(side(1, "WINDOW FRAME"), [0, 2])
    add("Driver's window: the sliding pane's width", 345, 345, 1000 * np.ptp(f[:, 0]), trust=50), add("Driver's window: the sliding pane's height", 810, 810, 1000 * np.ptp(f[:, 1]), trust=50)
    q = np.concatenate([p.V[np.unique(p.T)] for p in side(1, "SIDE GLASS")])
    add("Side windows: lower edge", 1340, 1340, 1000 * q[:, 2].min()), add("Side windows: upper edge", 2480, 2575, 1000 * q[:, 2].max())
    e = np.concatenate([p.V for p in side(1, "SIDE GLASS EDGE")])
    add("Black band over them: up to", 2850, 2850, 1000 * e[:, 2].max())
    ends = sorted((float(p.V[:, 0].max()), float(p.V[:, 0].min())) for p in side(1, "SIDE GLASS EDGE"))
    add("Joint between two panes", 10, 15, 1000 * np.median([b[1] - a[0] for a, b in zip(ends, ends[1:])]), trust=10)
    long = [1000 * (a - b) for a, b in ends]
    add("Window bays: length on average", 1610, 2650, float(np.mean(long)), trust=50)
    k = np.concatenate([p.V[np.unique(p.T)] for p in side(1, "SIDE PANEL")])
    add("Line between skirt and side", 670, 700, 1000 * k[:, 2].min())
    # ---- doors: (from, to) behind the front axle
    for n, (a, b, what, u) in enumerate(((-2.35, -.93, "Front door", 80), (None, None, "Second door", 80))):
        t = "_1" if n == 0 else "_2"
        w = np.concatenate([p.V for p in m.parts if p.node in ("leaf_a" + t, "leaf_b" + t) and p.name == "DOOR EDGE"])
        real = 1420 if n == 0 else 1320
        add(f"{what}: width with its frame", real, real, 1000 * (np.ptp(w[:, 0]) + .096), trust=u)
        if n == 0:
            add("Front door: its front edge ahead of the axle", 2350, 2350, 1000 * (w[:, 0].max() + .048), trust=u)
        add(f"{what}: lower edge", 330, 330, 1000 * w[:, 2].min()), add(f"{what}: upper edge", 2520, 2520, 1000 * w[:, 2].max())
    # ---- the rear
    r = outline(of("REAR GLASS"), [1, 2])
    lines["Rear window in its dark panel, from behind"] = ([[(-1.05, 1.85), (1.05, 1.85), (1.05, 2.45), (-1.05, 2.45)]], [r.tolist(), outline(of("REAR GLASS EDGE", "REAR GLASS"), [1, 2]).tolist()])
    add("Rear window: width", 2000, 2200, 2000 * np.abs(r[:, 0]).max()), add("Rear window: height", 550, 650, 1000 * np.ptp(r[:, 1]))
    add("Rear window: lower edge above the road", 1850, 1850, 1000 * r[:, 1].min()), add("Rear window: corners, radius", 80, 80, corner(r, .99, 2.465))
    # ---- the whole bus
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "WIPER", "SIDE MARKER", "MARKER HOLDER", "DOOR SENSOR"))])
    B = R["size"]
    add("Length", 1000 * B["length"], 1000 * B["length"], 1000 * np.ptp(W[:, 0])), add("Wheelbase", 1000 * B["wheelbase"], 1000 * B["wheelbase"], 1000 * (m.axles[0].x - m.axles[1].x))
    add("Width without mirrors", 2550, 2550, 2000 * np.abs(W[:, 1]).max()), add("Height", 3190, 3240, 1000 * W[:, 2].max())
    return rows, lines


def regional(m, V):
    of = lambda *n: [p for p in m.parts if p.name in n]                                                       # noqa: E731
    left = lambda *n: [p for p in of(*n) if p.V[:, 1].min() > .5]                                              # noqa: E731
    rows, lines, B = [], {}, REAL["regional"]["size"]
    add = lambda what, lo, hi, ours, unit="mm", trust=30: rows.append([what, round(lo, 1), round(hi, 1), round(ours, 1), round(ours - min(max(ours, lo), hi), 1), unit, trust])   # noqa: E731
    o, k, sign = outline(of("WINDSCREEN EDGE"), [1, 2]), outline(of("FRONT FIELD"), [1, 2]), outline(of("SIGN GLASS"), [1, 2])
    glass = outline(of("WINDSCREEN"), [1, 2])
    half = [(0, 2.80), (1.02, 2.79), (1.17, 2.62), (1.17, 2.46), (1.24, 1.30), (1.13, 1.035), (.90, 1.00), (0, .97)]
    lines["All the black on the front, the screen and the sign in it, from the front"] = ([half + [(-y, z) for y, z in half[::-1]], [(-.95, 2.45), (.95, 2.45), (.95, 2.68), (-.95, 2.68)]], [o.tolist(), k.tolist(), glass.tolist(), sign.tolist()])
    add("Black field: upper edge in the middle", 2780, 2800, 1000 * cross_at(o, .01, 0).max()), add("Black field: lower edge in the middle", 970, 970, 1000 * cross_at(k, .01, 0).min())
    add("Black field: lower edge 0.90 – 1.10 m out", 1000, 1035, 1000 * cross_at(k, 1.0, 0).min())
    add("Black field: width at the sign", 2340, 2340, 2000 * np.abs(cross_at(o, 2.46)).max(), trust=50), add("Black field: width low in the screen", 2400, 2480, 2000 * np.abs(cross_at(o, 1.30)).max(), trust=50)
    add("Sign: the lit pane's width", 1900, 1900, 2000 * np.abs(sign[:, 0]).max()), add("Sign: lower edge above the road", 2450, 2450, 1000 * sign[:, 1].min()), add("Sign: upper edge above the road", 2680, 2680, 1000 * sign[:, 1].max())
    x = lambda y, z: float(V.ray_cast((6, y, z), (-1, 0, 0))[0].x)                                             # noqa: E731
    add("Front: lean of screen and face", 6.9, 6.9, math.degrees(math.atan2(x(.3, 1.2) - x(.3, 2.35), 1.15)), "°", 2)
    add("Bend seen from above: middle ahead of 1.10 m out", 110, 132, 1000 * (x(0, 1.9) - x(1.10, 1.9)))
    add("Nose ahead of the front axle", 2550, 2600, 1000 * x(0, .60), trust=50)
    d = outline(left("DRIVER WINDOW GLASS EDGE", "DRIVER WINDOW GLASS"), [0, 2])
    q = [outline([p], [0, 2]) for p in left("SIDE GLASS EDGE")]
    step = max(p[:, 0].max() for p in q if p[:, 1].min() > 1.35)
    real = [[(2.29, 1.48), (.76, 1.48), (.76, 2.75), (2.29, 2.75)], [(.76, 1.18), (-4.76, 1.18), (-4.76, 2.75), (.76, 2.75)], [(-4.76, 1.51), (-10.05, 1.51), (-10.05, 2.75), (-4.76, 2.75)]]
    lines["The glass from the side: it steps up behind the second door (the front is on the right)"] = (real, [d.tolist(), *(p.tolist() for p in q)])
    add("Driver's window: lower edge", 1470, 1490, 1000 * d[:, 1].min()), add("Glass between the axles: lower edge", 1160, 1210, 1000 * min(p[:, 1].min() for p in q))
    add("Glass behind the step: lower edge", 1480, 1540, 1000 * np.median([p[:, 1].min() for p in q if p[:, 0].max() < step + .01]))
    add("Glass: upper edge", 2740, 2760, 1000 * max(p[:, 1].max() for p in q)), add("The step: behind the front axle (it follows the second door)", 4760, 4760, -1000 * step, trust=400)
    a = np.concatenate([p.V for p in left("WHEEL ARCH PANEL")])
    a = a[(np.abs(a[:, 0]) < .60) & (a[:, 2] < 1.15)]
    add("Front wheel arch: top above the road", 1030, 1030, 1000 * a[np.abs(a[:, 0]) < .08][:, 2].min())
    s = np.concatenate([p.V for p in left("SIDE PANEL")])
    add("Side: lower edge between the axles", 270, 330, 1000 * s[(s[:, 0] < -1) & (s[:, 0] > -4)][:, 2].min()), add("Side: lower edge at the rear end", 390, 510, 1000 * s[s[:, 0] < s[:, 0].min() + .02][:, 2].min())
    r = outline(of("REAR GLASS"), [1, 2])
    add("Rear window: lies in a dark panel, lower edge", 1750, 1900, 1000 * r[:, 1].min(), trust=50)
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "WIPER", "SIDE MARKER", "ROOF COOLER", "ROOF GRILLE", "ROOF HATCH", "DOOR SENSOR"))])
    add("Length", 13000, 13100, 1000 * np.ptp(W[:, 0]), trust=50), add("Wheelbase", 6950, 7000, 1000 * (m.axles[0].x - m.axles[1].x)), add("Width without mirrors", 2550, 2550, 2000 * np.abs(W[:, 1]).max())
    add("Height of the roof without its units", 2950, 3070, 1000 * max(p.V[:, 2].max() for p in of("ROOF EDGE PANEL", "ROOF FRONT PANEL", "ROOF REAR PANEL")))
    return rows, lines


def articulated(m, V):
    """The joint: how it closes the bus, and what it does at its furthest (``bus_parts/bellows.bent``)."""
    from fresing_render.core.vehicles import bus_frame as F
    from fresing_render.core.vehicles.bus_parts import bellows as B
    from fresing_render.core.vehicles.bus_space import BELLOWS
    rows, c = [], m.layout.bodies[1].joint
    add = lambda what, lo, hi, ours, unit="mm", trust=30: rows.append([what, round(lo, 1), round(hi, 1), round(ours, 1), round(ours - min(max(ours, lo), hi), 1), unit, trust])   # noqa: E731
    cat = lambda *n: np.concatenate([p.V for p in m.parts if p.name in n])                                      # noqa: E731
    out, rib, edge = cat("BELLOWS"), cat("BELLOWS RIB"), cat("ROOF EDGE PANEL")
    near = edge[np.abs(edge[:, 0] - c) < 1.2]
    add("Folds lie this much inside the bus's side", 5, 25, 1000 * (1.275 - np.abs(rib[:, 1]).max()), trust=10), add("Top of the folds below the painted roof edge", 0, 40, 1000 * (near[np.abs(near[:, 1]) < 1.10][:, 2].max() - rib[np.abs(np.abs(rib[:, 1]) - 1.05) < .06][:, 2].max()), trust=10)
    add("Lower edge of the folds above the road", 300, 380, 1000 * rib[:, 2].min()), add("Length between the halves", 1300, 1600, 1000 * BELLOWS)
    add("Depth of a fold", 50, 90, 1000 * float(np.ptp(np.abs(np.concatenate([rib, out])[:, 1][np.abs(np.concatenate([rib, out])[:, 2] - .6) < .20]))))
    xs = np.unique(np.round(rib[rib[:, 1] > 1.2][:, 0], 3))
    add("Folds from end to end", 16, 22, 2.0 + int((np.diff(xs) > .03).sum()), "", 0)
    a = math.radians(F.BEND)
    P = B.bent([(BELLOWS / 2 - BELLOWS * k / 40, -1.265, 1.5) for k in range(41)], a, 0.0, m.layout.level.floor, BELLOWS)
    add("Bent to its end (54°): the inner side is still this long", 60, 400, 1000 * float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), trust=10)
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "WIPER", "SIDE MARKER", "MARKER HOLDER", "DOOR SENSOR"))])
    add("Length", 18000, 18200, 1000 * np.ptp(W[:, 0])), add("Width without mirrors", 2550, 2550, 2000 * np.abs(W[:, 1]).max()), add("Wheels: first to second axle", 5900, 5900, 1000 * (m.axles[0].x - m.axles[1].x)), add("Wheels: second to third axle", 5990, 6000, 1000 * (m.axles[1].x - m.axles[2].x))
    return rows, {}


def coach(m, V):
    of = lambda *n: [p for p in m.parts if p.name in n]                                                       # noqa: E731
    side = lambda s, *n: [p for p in of(*n) if p.V[:, 1].min() * s > 0 or p.V[:, 1].max() * s < 0 and s < 0]  # noqa: E731
    R, rows, lines = REAL["coach"], [], {}
    add = lambda what, lo, hi, ours, unit="mm", trust=30: rows.append([what, round(lo, 1), round(hi, 1), round(ours, 1), round(ours - min(max(ours, lo), hi), 1), unit, trust])   # noqa: E731
    S = np.array(R["screen"], float)
    g, o = outline(of("WINDSCREEN"), [1, 2]), outline(of("WINDSCREEN", "WINDSCREEN EDGE"), [1, 2])
    lines["Windscreen, from the front"] = ([np.concatenate([S[1:4], (S[1:4] * [-1, 1])[::-1]]).tolist()], [g.tolist(), o.tolist()])
    wide = lambda P, z: 2000 * np.abs(cross_at(P, z)).max()                                                    # noqa: E731
    add("Windscreen with its black edge: width near the upper edge", 2350, 2400, wide(o, 3.00)), add("Windscreen with its black edge: width half way", 2400, 2450, wide(o, 2.20))
    add("Windscreen with its black edge: width near the lower edge", 2400, 2500, wide(o, 1.42))
    add("Windscreen: lower edge above the road", 1260, 1300, 1000 * cross_at(o, .01, 0).min()), add("Windscreen: upper edge above the road", 3120, 3140, 1000 * cross_at(o, .01, 0).max())
    x = lambda y, z: float(V.ray_cast((6, y, z), (-1, 0, 0))[0].x)                                             # noqa: E731
    add("Windscreen: lean", 9, 12, math.degrees(math.atan2(x(.55, 1.55) - x(.55, 2.75), 1.20)), "°", trust=2)
    D = np.array(R["driver"], float)
    o = outline(side(1, "DRIVER WINDOW GLASS"), [0, 2])
    lines["Driver's window, from the side (the front is on the right)"] = ([D.tolist()], [o.tolist()])
    add("Driver's window: from the axle to its rear edge", 1425, 1425, 1000 * o[:, 0].min(), trust=50), add("Driver's window: from the axle to its front edge", 2300, 2300, 1000 * o[:, 0].max(), trust=50)
    add("Driver's window: lower edge", 1390, 1390, 1000 * o[:, 1].min()), add("Driver's window: upper edge", 2310, 2310, 1000 * o[:, 1].max())
    q = np.concatenate([p.V[np.unique(p.T)] for p in side(1, "SIDE GLASS")])
    add("Side windows: lower edge", 2130, 2130, 1000 * q[:, 2].min()), add("Side windows: upper edge", 3090, 3120, 1000 * q[:, 2].max())
    ends = sorted(((float(p.V[:, 0].max()), float(p.V[:, 0].min())) for p in side(1, "SIDE GLASS EDGE")), reverse=True)
    for k, (j, (a, b)) in enumerate(zip(R["joints"], ends), 1):
        add(f"Side windows: joint {k}, behind the front axle", -1000 * j, -1000 * j, -1000 * b, trust=80)
    long = [1000 * (a - b) for a, b in ends[1:5]]
    add("Window bays: length on average", 1520, 1590, float(np.mean(long)), trust=80)
    k = np.concatenate([p.V[np.unique(p.T)] for p in side(1, "LUGGAGE FLAP")])
    add("The line over flaps and wheels", 1450, 1450, 1000 * k[:, 2].max())
    k = np.concatenate([p.V[np.unique(p.T)] for p in side(1, "SIDE GLASS")])
    add("Side windows: rear end of the glass, behind the front axle", 8800, 9100, -1000 * k[:, 0].min())
    w = np.concatenate([p.V for p in m.parts if p.node in ("leaf_a_1", "leaf_b_1") and p.name == "DOOR EDGE"])
    add("Front door: width with its frame", 850, 900, 1000 * (np.ptp(w[:, 0]) + .096), trust=80)
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "WIPER", "SIDE MARKER", "MARKER HOLDER", "DOOR SENSOR"))])
    M = np.concatenate([p.V for p in m.parts if p.name.startswith("MIRROR")])
    B = R["size"]
    add("Length", 1000 * B["length"], 1000 * B["length"], 1000 * np.ptp(W[:, 0])), add("Wheelbase", 1000 * B["wheelbase"], 1000 * B["wheelbase"], 1000 * (m.axles[0].x - m.axles[1].x))
    add("Width without mirrors", 2550, 2550, 2000 * np.abs(W[:, 1]).max()), add("Height over the air conditioning", 3680, 3680, 1000 * W[:, 2].max())
    add("Mirrors: ahead of the front", 360, 360, 1000 * (M[:, 0].max() - W[:, 0].max()), trust=50)
    return rows, lines


def steps(m):
    """How deep things really are: rows [what, wanted, ours in mm]."""
    P = {}
    for p in m.parts:
        P.setdefault(p.name, []).append(p.V[np.unique(p.T)])
    y = lambda n, q=99: 1000 * float(np.percentile(np.abs(np.concatenate(P[n])[:, 1]), q))                    # noqa: E731
    x = lambda n, q=99.5: 1000 * float(np.percentile(np.concatenate([a for a in P[n] if a[:, 0].max() > 0])[:, 0], q))  # noqa: E731
    last = lambda n, q=.5: 1000 * float(np.percentile(np.concatenate([a for a in P[n] if a[:, 0].min() < -5])[:, 0], q))   # noqa: E731
    row = lambda what, want, v: [what, want, round(v, 1)]                                                      # noqa: E731
    half = 1275.0
    sign = max((1000 * float(np.median(a[:, 0])) for a in P.get("SIGN LAMPS", ())), default=0.0)                    # (the one in front, not the one at the side)
    if "GRILLE SLOT" in P:                                                                                          # the regional bus
        jb = np.concatenate(P["JOINT BACK"])
        return [row("Wheel housing: from the side inwards", "≥ 500", half - 1000 * float(np.abs(np.concatenate(P["WHEEL HOUSING"])[:, 1]).min())), row("Door leaves behind the side", "10 – 20", half - y("DOOR EDGE")),
                row("Joint between panels: down to the dark behind it", "≥ 15", half - 1000 * float(np.abs(jb[:, 1]).max())), row("Lamp: cover to the front of its lenses", "≥ 20", x("HEAD LAMP COVER") - x("HEAD LAMP LENS")),
                row("Lamp: cover to the back of its bowl", "≥ 80", x("HEAD LAMP COVER") - x("HEAD LAMP REFLECTOR", 1)), row("Dark line between the lamps: depth", "≥ 40", x("BUMPER") - x("GRILLE SLOT", 2)), row("Destination sign behind its glass", "20 – 90", x("SIGN GLASS", 50) - sign),
                row("Slats at the side: to the dark behind them", "≥ 50", half - 1000 * float(np.abs(np.concatenate(P["SIDE GRILLE"])[:, 1]).min())), row("Cooling opening at the rear: depth", "≥ 50", last("REAR GRILLE", 98) - last("ENGINE COVER PANEL"))]
    half, has, out = 1275.0, lambda *n: all(q in P for q in n), []                                             # noqa: E731
    out.append(row("Wheel housing: from the side inwards", "≥ 500", half - 1000 * float(np.abs(np.concatenate(P["WHEEL HOUSING"])[:, 1]).min())))
    if has("WHEEL ARCH"):
        out.append(row("Wheel arch before the side", "2 – 8", y("WHEEL ARCH") - half))
    out.append(row("Door leaves behind the side", "0 – 20", half - y("DOOR EDGE")))
    if has("JOINT BACK"):
        out.append(row("Joint between panels: down to the dark behind it", "≥ 15", half - 1000 * float(np.abs(np.concatenate(P["JOINT BACK"])[:, 1]).max())))
    out += [row("Lamp: cover to the front of its lenses", "≥ 20", x("HEAD LAMP COVER") - x("HEAD LAMP LENS")), row("Lamp: cover to the back of its bowl", "≥ 80", x("HEAD LAMP COVER") - x("HEAD LAMP REFLECTOR", 1)),
            row("Air opening in the bumper: depth", "≥ 50", x("BUMPER") - x("BUMPER MOUTH", 2))]
    if has("SIGN GLASS", "SIGN LAMPS"):
        out.append(row("Destination sign behind its glass", "20 – 90", x("SIGN GLASS", 50) - sign))
    return [*out, row("Cooling opening at the rear: depth", "≥ 50", last("REAR GRILLE", 98) - last("ENGINE COVER PANEL"))]


def main(argv=None):
    import bus_sheet
    from fresing_render.core.vehicles import bus_frame as F
    from mathutils.bvhtree import BVHTree
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", nargs="?", default="city")
    p.add_argument("--size", default="")
    p.add_argument("--out", default="")
    p.add_argument("--keep", default="", help="the folder of made shapes (tools/bus_sheet.py)")
    a = p.parse_args(argv)
    m = bus_sheet.made(a.kind, a.size, "close", a.keep)
    m.layout = F.FRAME.layout(bus_sheet.spec_of(a.kind, a.size))
    skin = [q for q in m.parts if q.name in ("WINDSCREEN", "WINDSCREEN EDGE", "SIGN GLASS", "SIGN GLASS EDGE", "FRONT FIELD", "CORNER GLASS", "FRONT PANEL", "FRONT BAND", "BUMPER")]
    n = np.cumsum([0] + [len(q.V) for q in skin[:-1]])
    tree = BVHTree.FromPolygons(np.concatenate([q.V for q in skin]).tolist(), np.concatenate([q.T + k for q, k in zip(skin, n)]).tolist())
    rows, lines = globals()[a.kind](m, tree)
    s, worst = steps(m), 0
    for what, lo, hi, ours, off, unit, trust in rows:
        worst += abs(off) > trust
        print(f"{what:62s} {lo:7.0f} … {hi:5.0f} {ours:8.1f} {off:+7.1f} {unit}{'   <-- more than ' + str(trust) if abs(off) > trust else ''}")
    for what, want, v in s:
        print(f"{what:62s} {want:>10s} {v:8.1f} mm")
    print(f"{len(rows)} numbers, {worst} further off than asked")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"glass": rows, "steps": s, "lines": {k: [[np.round(q, 4).tolist() for q in w] for w in v] for k, v in lines.items()}}, f, ensure_ascii=False, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
