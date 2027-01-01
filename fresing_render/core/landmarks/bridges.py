"""Five spans, from the waterline up. Approach viaducts are level approximations."""

import numpy as np

from .pieces import B, X, Y, Z, line, pitch


def deck(model, a, b, mat, name="deck", depth=2, hinge=None):
    """The road, edging and all attachments rotate together about a bridge pin."""
    _, w, z = model.site.deck
    m = model.part(name)
    x = (a + b) / 2
    m.box((x, 0, z - depth / 2), (b - a, w, depth), mat)
    m.box((x, 0, z - 0.07), (b - a, w - 0.4, 0.16), "asphalt")
    if m.fine:
        for s in (-1, 1):
            t = np.linspace(a + 0.12, b - 0.12, max(3, int((b - a) / (6 if m.fine == 1 else 2))))
            y = s * (w / 2 - 0.2)
            m.box((x, y, z + 0.08), (b - a, 0.4, 0.18), "light")
            m.rail(line(t, y, z + 0.16), mat)
            if model.ends[0]["surface"] == "rail":
                for gap in (-0.7175, 0.7175):
                    m.box((x, s * 2 + gap, z + 0.09), (b - a, 0.12, 0.19), "steel")
            else:
                m.box((x, s * (w / 2 - 2), z + 0.033), (b - a, 0.15, 0.035), "white")
                poles = line(np.arange(a + 12, b, 32), y, z)
                if m.fine == 2 and len(poles):
                    m.beam(poles, poles + 6 * Z, 0.15, mat, round=True)
                    m.box(poles + 6 * Z, (0.55, 0.55, 0.72), "lamp", 0.1)
        joints = np.arange(a + 4, b, 5)
        if len(joints):
            m.box(line(joints, 0, z - depth - 0.12), (0.42, w - 0.25, 0.36), mat)
    if hinge:
        pivot, limit = hinge
        p = np.array([pivot, 0, z - 0.5 * depth])
        m.beam(p - Y * w * 0.51, p + Y * w * 0.51, 1.3, mat, round=True)
        m.V = [(v - p) @ pitch(np.radians(limit * model.opening / 100)).T + p for v in m.V]


def approaches(model, start, mat, depth):
    length, w, z = model.site.deck
    for s in (-1, 1):
        m = model.part(f"approach/{s}")
        x = s * np.linspace(start, length / 2, int((length / 2 - start) / 65) + 2)
        for y in (-w * 0.38, w * 0.38):
            m.truss(line(x, y, z - depth), line(x, y, z - 1), 0.68, mat, True)
            m.box(line(x, y, (z - depth) / 2), (3.8, 3.8, z - depth + 1), "ashlar")


def suspended(m, a, b, za, zb, y, z, pull, mat, r, step):
    x, h = B.hanging(a, za, b, zb, 1, 0.08, pull, (28, 64, 128)[m.fine])
    B.cable(m, line(x, y, h), r, mat, side=Y)
    t = np.arange(a + step, b - step * 0.45, step)
    tops = np.interp(t, x, h)
    use = tops > z + 0.3
    t, tops = t[use], tops[use]
    if m.fine:
        B.clamps(m, t, tops, y, np.interp(t, x, np.gradient(h, x)), r, mat)
    for s in (-1, 1):
        B.hangers(m, t, y + s * r * 0.68, tops, np.full_like(t, z), 0.034 if m.fine == 2 else 0.11, mat)


def golden(model):
    deck(model, -1368.5, 1368.5, "orange", depth=1.1)
    approaches(model, 983, "orange", 8)
    pull = B.pull_for(1280, 144, 1, 0.08)
    for side in (-1, 1):
        x = 640 * side
        m = model.part(f"portal/{side}")
        m.box((x, 0, 6), (26, 48, 13), "ashlar", 0.6)
        for y in (-13, 13):
            m.tower(x, y, [(12, 13, 8), (75, 11, 6), (150, 8, 5), (226, 6, 4)], "orange")
            if m.fine:
                for dx in (-1.6, 0, 1.6):
                    m.beam((x + dx, y * 1.3, 13), (x + dx, y * 1.15, 226), 0.6, "orange")
            B.saddle(m, x, y, 226, (0.45, -0.45), 0.46, "orange")
        for z in (74, 108, 140, 170, 198, 224):
            m.box((x, 0, z), (6, 26, 4.7), "orange")
            for s in (-1, 1):
                m.beam((x, 6 * s, z), (x, 13 * s, z - 8), 2.6, "orange")
        for z in (12, 40):
            for s in (-1, 1):
                m.beam((x, 13 * s, z), (x, -13 * s, z + 29), 2.4, "orange")
        model.part(f"anchor/{side}").box((983 * side, 0, 40), (38, 37, 81), "ashlar")
        m = model.part(f"cable/{side}")
        y = 13 * side
        for a, b, za, zb in [(-983, -640, 81, 226), (-640, 640, 226, 226), (640, 983, 226, 81)]:
            suspended(m, a, b, za, zb, y, 75, pull, "orange", 0.46, 15.24)
        t = np.linspace(-983, 983, 165)
        m.truss(line(t, y, 67.48), line(t, y, 74), 0.92, "orange", True)


def erasmus(model):
    deck(model, -401, 175, "white", depth=2.5)
    deck(model, 175.05, 227.95, "white", "leaf", 2.5, (175.05, 76))
    deck(model, 228, 401, "white", "south", 2.5)
    m = model.part("swan")
    for s in (-1, 1):
        B.loft(
            m,
            [
                B.ring(x, s * y, h, r, d, cut=0.45)
                for x, y, h, r, d in [(80, 15, 6, 6, 3.8), (114, 1.9, 95, 3.25, 1.9), (119, 1.5, 139, 1.8, 1.45)]
            ],
            "white",
        )
        stay = model.part(f"backstay/{s}")
        stay.beam((119, s * 1.5, 137), (175, s * 15, 14), 0.94, "steel", round=True)
        stay.beam((116, s * 1.5, 129), (175, s * 14, 14), 0.62, "steel", round=True)
    for i, x in enumerate((-384, -295, -205, 80, 170, 233, 318, 395)):
        model.part(f"pier/{i}").tower(x, 0, [(-1, 15, 28), (8, 11, 24), (12.5, 14, 32)], "ashlar", 1.3)
    for side in (-1, 1):
        m = model.part(f"fan/{side}")
        z = np.linspace(67, 136, 20)
        a = line(np.interp(z, [6, 95, 139], [80, 114, 119]), side * np.interp(z, [6, 95, 139], [15, 1.9, 1.5]), z)
        b = line(np.linspace(44, -197, 20), side * 15, 15)
        m.beam(a, b, 0.24, "zinc", round=True)
        if m.fine:
            m.beam(b, b + 0.025 * (a - b), 0.52, "white", round=True)


def tower(model):
    length, _w, z = model.site.deck
    half = 30.48
    for side in (-1, 1):
        a, b = sorted((half * side, length / 2 * side))
        deck(model, a, b, "blue", f"side/{side}")
        a, b = sorted((0.04 * side, half * side))
        deck(model, a, b, "blue", f"leaf/{side}", 1.9, (side * half, -side * 86))
        x = 41 * side
        m = model.part(f"tower/{side}")
        m.tower(x, 0, [(-1, 21, 36), (7, 21, 36), (9, 18, 32)], "ashlar", 3)
        for s in (-1, 1):
            y = 10 * s
            m.tower(x, y, [(8, 16, 6), (44, 14, 5), (52, 15, 6)], "ashlar")
            for dx in (-6, 6):
                m.tower(x + dx, y, [(9, 3, 7), (48, 3, 6), (53, 4, 7)], "light")
                m.spire(x + dx, y, 53, 2.65, 11)
            for level in (16, 24, 32, 40, 47):
                m.box((x, y, level), (16, 7, 0.6), "light")
                # Seat each reveal on the tapered masonry behind it.
                centres = line(x + np.arange(-4, 5, 2), s * 12.98, level - 2.8)
                m.box(centres, (1.72, 1.22, 4), "ashlar")
                m.windows(centres + s * 0.61 * Y, 1.6, 3.8)
        m.box((x, 0, 37), (14, 19, 29), "ashlar")
        m.tower(x, 0, [(51, 15, 20), (61, 4, 9)], "slate")
        m.spire(x, 0, 60, 1.1, 4.92)
        m = model.part(f"chain/{side}")
        for s in (-1, 1):
            y = s * 8
            m.box((119 * side, y, 11), (8, 7, 23), "ashlar")
            m.spire(119 * side, y, 22.5, 3.5, 7)
            t = np.linspace(x, 119 * side, 25)
            h = 16 + 28 * ((t - 95 * side) / 54) ** 2
            m.truss(line(t, y, h), line(t, y, h + 2.6), 0.48, "blue", True)
            m.beam(line(t, y, h), line(t, y, z), 0.23, "blue")
            m.truss(line(t, y, z - 0.3), line(t, y, z + 2), 0.36, "blue", True)
    m = model.part("walks")
    for y in (-8, 8):
        t = np.linspace(-34, 34, 25)
        m.box((0, y, 44), (68, 3, 3.6), "glass")
        for dy in (-1.6, 1.6):
            m.truss(line(t, y + dy, 42), line(t, y + dy, 46), 0.33, "blue", True)
        m.box((0, y, 46.2), (68, 4, 0.46), "light")


def forth(model):
    deck(model, -1264, 1264, "red", depth=1.2)
    span = 1710 * 0.3048
    approaches(model, span + 220, "red", 7)
    for i, x in enumerate((-span, 0, span)):
        m = model.part(f"cantilever/{i}")
        for s in (-1, 1):
            for side in (-1, 1):
                foot = np.array([x + side * 24, s * 16, 8])
                m.drum(*foot[:2], [(-1, 6), (7, 5.5), (9, 5.6)], "ashlar")
                head = np.array([x + side * 19, 5 * s, 108])
                m.beam(foot, head, 3.7, "red", round=True)
                if m.fine == 2:
                    d = (head - foot) / np.linalg.norm(head - foot)
                    centres = foot + np.linspace(0.05, 0.95, 17)[:, None] * (head - foot)
                    m.beam(centres - 0.17 * d, centres + 0.17 * d, 3.85, "red", round=True)
                    for angle in np.linspace(-1, 1, 13):
                        normal = np.cos(angle) * Y * s + np.sin(angle) * X
                        normal = B.unit(normal - d * (normal @ d))
                        m.bolts(centres + 1.89 * normal, normal, 0.054, 0.084, "red")
                m.beam(foot, (x - side * 19, 5 * s, 108), 1.9, "red", round=True)
                t = np.linspace(0, 1, 9)
                lo = line(x + side * (24 + 196 * t), s * (16 - 12 * t), 9 + 29 * (2 * t - t * t))
                hi = line(x + side * (19 + 201 * t), s * (5 - t), 108 - 59 * t)
                m.truss(lo, hi, 3.25, "red", False, True)
                if s == 1:
                    m.beam(hi, hi - 2 * Y * hi[:, 1, None], 1.2, "red")
                if m.fine:
                    mid = (lo + hi) / 2
                    m.beam(mid[:-1], mid[1:], 0.66, "red")
                    m.beam(mid[:-1], hi[1:], 0.49, "red")
            m.beam((x - 19, 5 * s, 108), (x + 19, 5 * s, 108), 3.5, "red", round=True)
    for s in (-1, 1):
        m = model.part(f"link/{s}")
        t = s * np.linspace(220, span - 220, 10)
        for y in (-4, 4):
            m.truss(line(t, y, 38), line(t, y, 49 + 5 * np.sin(np.linspace(0, np.pi, len(t)))), 1.05, "red")
        t = np.linspace(-span - 220, span + 220, 140)
        m.truss(line(t, 4 * s, 39), line(t, 4 * s, 45), 0.56, "red", True)


def sydney(model):
    deck(model, -574.5, 574.5, "steel", depth=4)
    approaches(model, 266, "steel", 10)
    t = np.linspace(-1, 1, 29)
    for s in (-1, 1):
        m = model.part(f"arch/{s}")
        lo = line(t * 251.5, 21 * s, 116 - 105 * t * t)
        hi = line(t * 251.5, 21 * s, 132.5 - 64.5 * t * t)
        m.truss(lo, hi, 2.85, "steel")
        m.beam(lo[1:-1], line(t[1:-1] * 251.5, 21 * s, 51), 0.52, "steel")
        m.beam(hi[:-1], hi[1:] - 42 * s * Y, 0.91, "steel")
        m.beam(hi, hi - 42 * s * Y, 0.85, "steel")
        for side in (-1, 1):
            m = model.part(f"pylon/{s}/{side}")
            x = side * 271
            m.tower(x, 21 * s, [(-1, 29, 18), (47, 24, 15), (48, 25, 16), (83, 20, 13), (89, 18, 12)], "ashlar", 1)
            m.box((x, 21 * s, 87), (21, 14, 2), "stone")
            for h in (47, 58, 79, 84):
                m.box((x, 21 * s, h), (24 if h == 47 else 22, 15.2, 0.8), "stone")
            centres = line(x + np.arange(-6, 7, 3), s * 27.65, 74)
            m.box(centres, (2, 0.68, 7.4), "stone")
            m.windows(centres + 0.34 * s * Y, 1.85, 7, "ashlar")
            m.box((side * 251.5, 21 * s, 5), (18, 14, 12), "ashlar")
            m.beam((side * 251.5, 18 * s, 11), (side * 251.5, 24 * s, 11), 3, "steel", round=True)
