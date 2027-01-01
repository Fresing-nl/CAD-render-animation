"""The seven land recipes. Dimensions and guessed details in tasks/1043/n/REF.md."""

from itertools import combinations, pairwise, product

import numpy as np

from .pieces import LOOKS, B, Mesh, X, Y, Z, line, pitch, rotation


def eiffel(model):
    # Centre and breadth of a leg at each joint. Above the second deck the
    # four lattice boxes converge to a single open shaft.
    z = np.array([4, 16, 30, 43, 57, 72, 87, 101, 115, 133, 154, 180, 210, 239, 263, 276])
    centre = np.array([53, 46.6, 39.8, 34, 29, 24, 20, 16.9, 14, 10.8, 8, 6, 4.7, 3.8, 3.3, 3])
    width = np.array([16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5.3, 4.5, 4, 3.5, 3])
    for i, (sx, sy) in enumerate(product((-1, 1), repeat=2)):
        m = model.part(f"leg/{i}")
        m.tower(sx * 53, sy * 53, [(0, 19, 19), (3, 18, 18), (4, 16, 16)], "ashlar", 0.55)
        corners = [
            line(sx * centre + x * width / 2, sy * centre + y * width / 2, z)
            for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        for j, a in enumerate(corners):
            b = corners[j - 1]
            for sl, w in [(slice(0, 9), 1.25), (slice(8, None), 0.61)]:
                m.truss(a[sl], b[sl], w, "iron", True)
            if m.fine:
                mid = (a[1:] + a[:-1] + b[1:] + b[:-1]) * 0.25
                m.beam(mid, (a[1:] + b[1:]) / 2, 0.25, "iron")
                m.beam(mid, (a[:-1] + b[:-1]) / 2, 0.25, "iron")
    for j in range(4):
        m = model.part(f"arch/{j}")
        a = np.linspace(-1, 1, (14, 32, 64)[m.fine])
        p = line(42 * a, -(32 + 14 * a * a), 50 - 32 * a * a)
        m.truss(p, p + Z * 2, 0.53, "iron", True)
        upper = line(32 * a, -32, 55)
        m.beam(p, upper, 0.29, "iron")
        m.beam(p[1:], upper[:-1], 0.22, "iron")
        m.beam(p[:-1], upper[1:], 0.28, "iron")
        m.truss(line(34 * a, -34, 54), line(34 * a, -34, 57), 0.48, "iron", True)
        for low, high in [(8, 11), (11, 13), (13, 15)]:
            k = slice(low, high + 1)
            w = centre[k] + width[k] / 2
            m.truss(line(-w, -w, z[k]), line(w, -w, z[k]), 0.53, "iron", True)
        m.V = [v @ rotation(j * np.pi / 2).T for v in m.V]
    for j, (h, w) in enumerate([(57, 71), (115, 41), (276, 18)]):
        m = model.part(f"floor/{j}")
        for i in range(4):
            d = w * 0.14
            u = Mesh(j, m.fine)
            u.box((0, 0, h - 1.6), (w, d, 3.2), "iron")
            u.box((0, 0, h + 1.5), (w * 0.95, d * 0.84, 3), "glass")
            u.box((0, 0, h + 3.1), (w, d, 0.36), "iron")
            if m.fine:
                x = np.linspace(-w * 0.47, w * 0.47, int(w / 1.6))
                u.box(line(x, -d * 0.43, h + 1.5), (0.17, 0.18, 3), "iron")
                u.rail(line(x, -d * 0.5, h), "iron")
            m.repeat(u, [-rotation(i * np.pi / 2) @ Y * (w - d) / 2], [i * np.pi / 2])
    m = model.part("lantern")
    m.tower(0, 0, [(276, 12, 12), (283, 11, 11), (287, 7, 7), (299, 5, 5)], "iron")
    m.drum(0, 0, [(299, 2), (309, 1.1), (320, 0.8), (330, 0.3)], "white")
    for h in (290, 296, 300, 304):
        m.drum(0, 0, [(h, 4), (h + 0.8, 4)], "iron")


def khufu(model):
    count = (1, 200, 200)[model.fine]
    if count == 1:
        model.part("body").tower(0, 0, [(0, 230.33, 230.33), (138.5, 12.7, 12.7)], "stone", 0.3)
        return
    rng = np.random.default_rng(model.seed)
    levels = np.r_[0, np.cumsum(rng.uniform(0.52, 0.92, count))]
    levels *= 137.625 / levels[-1]
    for i, (lo, hi) in enumerate(pairwise(levels)):
        m = model.part(f"bed/{i * 200 // count:03}")
        r = 115.165 * (1 - lo / 146.6)
        m.box((0, 0, (lo + hi) / 2), (2 * r - 1.4, 2 * r - 1.4, hi - lo), "ochre")
        for j in range(4):
            edges = np.linspace(-r + 0.1, r - 0.1, max(4, round(2 * r / (1.85 if m.fine == 2 else 4.7))))
            edges[1:-1] += rng.uniform(-0.48, 0.48, len(edges) - 2)
            along = (edges[1:] + edges[:-1]) / 2
            depth = rng.uniform(0.72, 1.07, len(along))
            depth[0] *= 0.55
            centres = line(along, r - 0.86 + depth / 2, (lo + hi) / 2)
            rot = rotation(j * np.pi / 2)
            m.boxes(
                centres @ rot.T,
                ((np.diff(edges) - 0.045)[:, None] * X / 2) @ rot.T,
                (depth[:, None] * Y / 2) @ rot.T,
                Z * (hi - lo - 0.045) / 2,
                "stone",
                0.045 if i < 12 else 0,
            )
            # Each independent block has six faces (or a chamfered set).
            if i >= 12:
                tones = rng.choice(["stone", "ochre", "light"], len(along), p=[0.72, 0.23, 0.05])
                m.M[-1][:] = np.repeat([tuple(LOOKS).index(t) for t in tones], 6)
    m = model.part("crown")
    m.box(line(rng.uniform(-4, 4, 27), rng.uniform(-4, 4, 27), 138.05), (1.4, 1, 0.9), "ochre", 0.12)
    if m.fine == 2:
        for x in (-65, 24, 28, 32, 36):
            m.tower(x, -114, [(0, 4, 2.4), (1.48, 3.96, 0.21)], "light", 0.05)


def atomium(model):
    # Rotate the cube so its (1,1,1) diagonal becomes the lift axis.
    axes = np.array([[1, -1, 0], [1, 1, -2], [1, 1, 1]]) / np.sqrt([[2], [6], [3]])
    corners = np.array(list(product((-1, 1), repeat=3)))
    pts = corners @ axes.T * (42 / np.sqrt(3)) + 51 * Z
    pts = np.vstack((pts, 51 * Z))
    for i, p in enumerate(pts):
        m = model.part(f"sphere/{i}")
        m.dome(p, 9, 9, "mirror", -np.pi / 2)
        if m.fine:
            a = np.linspace(0, 2 * np.pi, 25)
            rows = []
            for j, t in enumerate(np.linspace(-1.32, 1.32, 9)):
                b = a + j * np.pi / 24
                row = line(np.cos(b) * np.cos(t), np.sin(b) * np.cos(t), np.sin(t)) * 9 + p
                B.cable(m, row, 0.042, "steel", 6, side=Z)
                if rows:
                    m.beam(rows[-1], row, 0.06, "steel")
                    m.beam(np.roll(rows[-1][:-1], -1, axis=0), row[:-1], 0.06, "steel")
                rows.append(row)
        if abs(p[2] - 37) < 0.1:
            m = model.part(f"foot/{i}")
            for s in (-1, 1):
                m.beam(p, p * [1, 1, 0] + s * 4 * X, 1.9, "white")
            m.box(p * [1, 1, 0] + 0.5 * Z, (11, 4, 1), "ashlar")
    for i, j in combinations(range(9), 2):
        if j != 8 and np.count_nonzero(corners[i] != corners[j]) != 1:
            continue
        m = model.part(f"tube/{i}/{j}")
        a, b = pts[[i, j]]
        v = (b - a) / np.linalg.norm(b - a)
        m.beam(a, b, 3, "zinc", round=True)
        for p, d in [(a, v), (b, -v)]:
            m.beam(p + 8.6 * d, p + 9.7 * d, 3.65, "mirror", round=True)
            if m.fine == 2:
                m.beam(p + 9.35 * d, p + 9.5 * d, 3.84, "steel", round=True)
    m = model.part("lift")
    m.drum(0, 0, [(0, 6), (4, 5.6), (30, 2.5)], "glass")
    a = np.arange(12) * np.pi / 6
    m.beam(line(6 * np.cos(a), 6 * np.sin(a), 0), line(2.5 * np.cos(a), 2.5 * np.sin(a), 30), 0.31, "white")
    for h in (2, 4, 20, 24, 28):
        r = 6.35 - h * 0.115
        m.drum(0, 0, [(h, r), (h + 0.4, r)], "zinc")


def pisa(model):
    m = model.part("drum")
    m.drum(0, 0, [(-0.55, 7.742), (0.6, 7.742), (1, 7.15), (11, 7.15), (11.3, 5.38), (48, 5.38)], "marble", 72)
    for j in range(8):
        base, h, n, r = (0, 11, 15, 7.12) if not j else (11 + 6.15 * (j - 1), 6.15, 30, 7.06)
        if j == 7:
            base, h, n, r = 47.9, 8.5, 12, 5.12
        m = model.part(f"gallery/{j}")
        if j == 7:
            m.drum(0, 0, [(base, 5.6), (base + 1.6, 5.6)], "marble")
            m.drum(0, 0, [(base + h - 1.25, 5.6), (base + h, 5.6)], "marble")
            for t in np.arange(7) * 2 * np.pi / 7:
                m.drum(3.9 * np.cos(t), 3.9 * np.sin(t), [(51, 0.85), (52, 0.53), (52.5, 0.4), (54, 0.13)], "copper")
        u = Mesh(j, m.fine)
        half = r * np.sin(np.pi / n)
        u.column(-half, 0, base, h - half - 0.52, 0.31 if j else 0.46, "marble")
        u.arch(0, 0, base + h - half - 0.52, half, 0.72, "marble", top=base + h - 0.25)
        a = np.arange(n) * 2 * np.pi / n
        m.repeat(u, line(r * np.cos(np.pi / n) * np.sin(a), -r * np.cos(np.pi / n) * np.cos(a), 0), a)
        m.drum(0, 0, [(base + h - 0.33, r + 0.4), (base + h - 0.16, r + 0.72), (base + h, r + 0.72)], "light", 72)
        if m.fine:
            for z in np.arange(base + 0.62, base + h - 1, 1.4):
                radius = 7.16 if not j else 5.4
                if j < 7:
                    m.drum(0, 0, [(z, radius), (z + 0.12, radius)], "ashlar", 64)
    for m in model.parts.values():
        m.V = [v @ pitch(-np.radians(3.97)).T for v in m.V]


def arc(model):
    # Split the piers at the smaller vault. Neither passage has a back wall.
    m = model.part("vault")
    m.arch(0, 0, 21.88, 7.31, 21.5, top=39)
    for side in (-1, 1):
        m = model.part(f"pier/{side}")
        x = side * 14.61
        m.box(line(x, [-7.485, 7.485], 19.5), (14.6, 6.53, 39))
        u = Mesh(1, m.fine)
        u.arch(0, 0, 14.46, 4.22, 14.6, top=39)
        m.repeat(u, [(x, 0, 0)], [np.pi / 2])
        for s in (-1, 1):
            m.box((x, s * 7.5, 1.5), (15, 6.94, 3), "light")
            m.box((x, s * 10.78, 5.25), (9, 0.48, 4.5), "light")
            m.box((x, s * 10.79, 7.5), (9.5, 0.62, 0.52), "light")
            m.box((x, s * 10.77, 30.5), (11, 0.43, 6), "light")
            m.box((x, s * 10.98, 30.5), (10, 0.25, 5), "ochre")
            if m.fine == 2:
                # Shallow ashlar beds across the plinth and the return.
                for h in np.arange(0.6, 21.8, 0.72):
                    face = 10.97 if h < 3 else 10.75
                    m.box((x, s * face, h), (14.6, 0.035, 0.038), "ochre")
                    m.box((x - side * 7.3, s * 7.485, h), (0.035, 6.53, 0.038), "ochre")
                    m.box(
                        line(x + np.arange(-6, 7, 2.4) + (int(h / 0.72) % 2) * 0.72, s * face, h + 0.36),
                        (0.03, 0.03, 0.69),
                        "ochre",
                    )
            if m.fine:
                m.box(line(x + np.linspace(-4.6, 4.6, 16), s * 11, 30.5), (0.49, 0.2, 4.5), "stone")
    m = model.part("attic")
    for z, w, d, h, mat in [
        (36, 44, 21.9, 0.85, "light"),
        (39, 44.82, 22.21, 1, "light"),
        (44, 43.2, 21, 9, "stone"),
        (48.9, 44, 21.8, 1.28, "light"),
    ]:
        m.box((0, 0, z), (w, d, h), mat)
    for s in (-1, 1):
        m.box(line(np.arange(-20, 21, 2.5), s * 10.54, 44), (2.12, 0.45, 5.7), "light")
        if m.fine:
            m.box(line(np.arange(-21, 21, 0.65), s * 10.89, 38.2), (0.42, 0.38, 0.54), "light")
            for j in range(5):
                m.arch(0, s * 10.8, 21.88, 7.31 + j * 0.24, 0.32, "light", band=0.16)


def brandenburg(model):
    for j, x in enumerate((-14, -8.7, -3.3, 3.3, 8.7, 14)):
        m = model.part(f"passage/{j}")
        for y in (-4.65, 4.65):
            m.column(x, y, 0, 14.7, 1.04, "stone", True)
        m.box((x, 0, 7.35), (1, 9.3, 14.7))
    m = model.part("attic")
    for z, w, d, h in [(16.2, 31, 12, 3), (18, 32.4, 13, 0.6), (19.75, 28, 10, 2.9), (21.35, 29, 11, 0.3)]:
        m.box((0, 0, z), (w, d, h), "stone")
    for s in (-1, 1):
        m.box(line(np.arange(-15, 16, 1.5), 6 * s, 16.2), (0.65, 0.36, 2.2), "light")
        m = model.part(f"hall/{s}")
        m.box((s * 23, 2, 4.4), (14, 7, 8.8))
        for x in np.linspace(16.5, 30, 6):
            m.column(x * s, -3, 0, 8.8, 0.54)
        m.tower(23.5 * s, 0, [(8.8, 15.5, 11), (9.5, 15.5, 11), (11.85, 0.2, 11)], "stone", 0.06)
    m = model.part("pedestal")
    m.box((0, 0, 20.15), (11, 12.5, 2.7), "stone")
    m.box((0, 0, 21.38), (12, 13, 0.44), "light")
    m.box((0, 0, 18.3), (33, 13.2, 0.31), "light")
    m = model.part("chariot")
    for x in (-2.4, -0.8, 0.8, 2.4):
        for dx in (-0.36, 0.36):
            m.beam((x + dx, -1, 21.5), (x + dx, -0.65, 23), 0.24, "copper", round=True)
            m.beam((x + dx, 1, 21.5), (x + dx, 0.65, 23), 0.26, "copper", round=True)
        m.beam((x, 1, 23), (x, -1, 23.2), 1, "copper", round=True)
        m.beam((x, -1, 23), (x, -1.7, 24.5), 0.67, "copper", round=True)
    m.beam((0, 0.5, 21.5), (0, 0.5, 26), 0.64, "copper")
    m.beam((-1, 0.5, 25.9), (1, 0.5, 25.9), 0.2, "copper")


def colosseum(model):
    # Equal angle bays. The surviving outer arc reveals the inner ring.
    a = np.arange(80) * np.pi / 40
    # The outer foundation continues under the lost wall. Keep its full
    # footprint without restoring the missing upper bays.
    m = model.part("foundation")
    edge = np.linspace(0, 2 * np.pi, (80, 160, 320)[m.fine] + 1)
    outside = line(94.5 * np.cos(edge), 78 * np.sin(edge), 0)
    inside = line(78 * np.cos(edge), 62 * np.sin(edge), 0)
    B.loft(m, np.stack([inside, outside, outside + 0.24 * Z, inside + 0.24 * Z], 1), "ashlar", caps=False)
    for ring, (rx, ry) in enumerate([(92, 75.6), (79, 63)]):
        for j in range(4 if not ring else 3):
            z = j * 11.7
            m = model.part(f"arcade/{ring}/{j}")
            t = a
            if not ring:
                t = t[(t < 3.45 - 0.16 * j) | (t > 5.99 + 0.08 * j)]
            elif j == 2:
                t = t[(t < 4.2) | (t > 4.78)]
            if not len(t):
                continue
            centres = line(rx * np.cos(t), ry * np.sin(t), z)
            angle = np.arctan2(ry * np.cos(t), -rx * np.sin(t))
            k = np.hypot(rx * np.sin(t), ry * np.cos(t)) * np.pi / 80
            # Stretch the same vaulted bay along the tangent only.
            u = Mesh(1, m.fine)
            if j < 3:
                u.box(line([-2.64, 2.64], 0, 3.48), (1.08, 3.4, 6.96))
                u.arch(0, 0, 6.96, 2.1, 3.4, top=10.4)
                u.box((0, 0, 11.05), (6.4, 3.75, 1.3), "light")
                if m.fine:
                    u.column(-3.08, -1.76, 0, 10.4, 0.46)
            else:
                u.box((0, 0, 6), (6.4, 3.5, 12), "stone")
                u.box((0, 0, 12.44), (6.4, 4.3, 0.92), "light")
                u.windows((0, -1.78, 5), 1.8, 3.2)
            m.repeat(u, centres, angle, stretch=k / 3.08)
    m = model.part("ruin")
    for t in (3.45, 5.99):
        r = 92
        step = -0.035 if t == 3.45 else 0.035
        for j in range(7):
            h = 9 + (j + 1) * 3.9
            p = (r * np.cos(t), (r - 16) * np.sin(t), h / 2)
            m.box(p, (4, 4, h), "brick", 0.2)
            t += step
    m = model.part("seats")
    for j in range((5, 14, 32)[m.fine]):
        n = (5, 14, 32)[m.fine]
        x, y = 43.5 + 34 * j / n, 27.5 + 34 * j / n
        h = 4 + 23 * j / n
        p = line(x * np.cos(a), y * np.sin(a), h)
        q = line((x + 34 / n) * np.cos(a), (y + 34 / n) * np.sin(a), h)
        B.loft(m, np.stack([p, p - h * Z, q - h * Z, q], 1)[list(range(80)) + [0]], "ochre", caps=False)
