"""Sewn shells in mm. Contact wrinkles are shaped in the unloaded panels."""

from math import cos, exp, pi, sin, sqrt, tau

import numpy as np

import make as m
from make import (
    V,
    X,
    Y,
    Z,
    angles,
    block,
    grid,
    loop,
    mesh,
    move,
    n,
    parts,
    rod,
    screw,
    stitches,
    tube,
)

GLOVE_LENGTH = 260
FLAT_WIDTH = 132.5
CUFF = -130
WEB = 42
LENGTHS = (64, 83, 88, 79)
SPREAD = (-8, -3, 3, 7)
BAG_LENGTH = 470
BAG_WIDTH = 230
BAG_HEIGHT = 216
TAPE = 25
LOAD_LINES = (-96, 96)


def bell(x):
    return exp(-x * x)


def signed(q, p):
    return np.sign(q) * abs(q) ** p


def gloves():
    for sign in (-1, 1):
        start = len(parts)
        glove(sign)
        move(start, (sign * 96, 0, 0), "Z", sign * 0.087)


def glove(sign):
    # Shared palm/back vertices branch into four finger panels at the webs.
    steps = n(6, 5, 4)
    cols = steps * 4
    vertices = []
    faces = []
    seams = []

    def add(p):
        vertices.append(p)
        return len(vertices) - 1

    def connect(a, b, reverse):
        for i in range(len(a) - 1):
            face = [a[i], a[i + 1], b[i + 1], b[i]]
            faces.append(face[::-1] if reverse else face)

    def wrist(u, y, side):
        w = np.interp(y, [CUFF, -113, -73, -39, 14, WEB], [FLAT_WIDTH / 2, 64, 49, 56, 62, 61])
        x = u * w + sign * (2 * sin(0.035 * y) + 4.5 * bell((y + 70) / 24))
        band = -72 + 2.6 * sin(0.052 * x + sign)
        v = y - band
        ridge = sin(x * 0.49 + 0.5 * sin(x * 0.13) + 0.061 * y + sign) + 0.38 * sin(x * 1.07 + 0.085 * y)
        wrinkle = ridge * (3.25 * bell((v - 12) / 23) + 1.9 * bell((v + 16) / 16)) - 3.2 * bell(v / 4)
        for i in (-1, 1):
            t = x + i * (35 + 0.27 * y) + 5 * sin(y * 0.039 + i)
            wrinkle += (2.3 * bell(t / 5) - 4.5 * bell((t + 6) / 4)) * bell((y + 24) / 41)
        wrinkle += 1.6 * sin(x * 0.14 + y * 0.063) * bell((y - 1) / 49) + 0.7 * sin(x * 0.29 - y * 0.17)
        edge = max(0, 1 - u * u) ** 0.38
        z = (
            13
            + side * (2 + edge * (10.7 + 1.6 * sin(y / 31)))
            + edge * wrinkle * (1.68 if side > 0 else -0.28)
        )
        z += (3.4 * sin(u * 3.5 + sign) + 3 * u**2) * bell((y + 130) / 23)
        if y >= WEB:
            k = (u + 1) * cols / 2
            z = 12 + side * (1.9 + 10.3 * abs(sin(pi * k / steps)) ** 0.62)
            x = u * 61
        return (x, y + 1.6 * sin(x * 0.082 + sign) * bell((y + 130) / 24), max(1, z))

    wrists = []
    edges = [[], []]
    for side in (1, -1):
        rows = []
        for y in np.linspace(CUFF, WEB, n(25, 19, 15)):
            row = [add(wrist(u, y, side)) for u in np.linspace(-1, 1, cols + 1)]
            if rows:
                connect(rows[-1], row, side < 0)
            rows.append(row)
        wrists.append(rows)
        if side == 1:
            for j in (0, -1):
                edges[j].extend(vertices[r[j]] for r in rows)
            seams.append([V(wrist(u, CUFF + 5, side)) + Z * 0.42 for u in np.linspace(-0.97, 0.97, 37)])

            tube([vertices[i] for i in rows[0]], 1.65, "worn", "Binding")
    cuff = [vertices[i] for i in wrists[0][0] + wrists[1][0][::-1]]
    tube(cuff, 1.3, "worn", "Lip", True)
    grid(
        "Suede facing",
        [
            cuff,
            [(x * 0.89, y + 6, 13 + (z - 13) * 0.57) for x, y, z in cuff],
            [(x * 0.65, y + 21, 13 + (z - 13) * 0.27) for x, y, z in cuff],
        ],
        "leather",
        cap=False,
    )
    for j in (0, -1):
        connect([r[j] for r in wrists[0]], [r[j] for r in wrists[1]], j == 0)
    for j in range(4):
        order = j if sign == -1 else 3 - j
        length = LENGTHS[order]
        cx = -45.75 + 30.5 * j
        skins = []
        for side, hand in zip((1, -1), wrists):
            rows = [hand[-1][j * steps : j * steps + steps + 1]]
            for a in list(np.linspace(0.07, 0.82, n(12, 9, 5))) + [0.88, 0.94, 0.98, 1]:

                def digit(t):
                    # Rounded fingertip seam, curved on the palm side
                    taper = 1 - 0.1 * a - 0.05 * sin(a * 6 + order) + 0.025 * sin(a * 21 + order)
                    cross = max(0.09, sqrt(max(0, 1 - max(0, (a - 0.81) / 0.19) ** 2)))
                    y = WEB + length * a
                    x = (
                        cx
                        - sign * SPREAD[order] * a
                        + 14.12 * t * taper * cross
                        + 2.3 * sin(a * 5 + order) * a
                    )
                    crease = 2.75 * sin(y * 0.57 + order + t) * bell((a - 0.43) / 0.125) + 1.3 * cos(
                        y * 0.36 + t
                    ) * bell((a - 0.77) / 0.11)
                    h = (8.5 - 3.75 * a + 1.6 * sin(order * 2 + sign + a * 9)) * max(
                        0, 1 - t * t
                    ) ** 0.52
                    crease -= 3 * bell((a - 0.49 - 0.041 * t) / 0.035) + 1.85 * bell(
                        (a - 0.71 + 0.034 * t) / 0.04
                    )
                    z = (
                        10
                        + (3.8 + order * 1.17) * sin(pi * a)
                        + 1.35 * sin(t * 4 + a * 7 + order)
                        + side * (1.2 + h + crease * (1 - abs(t))) * cross
                    )
                    return (x, y, z)

                row = [add(digit(t)) for t in np.linspace(-1, 1, steps + 1)]

                connect(rows[-1], row, side < 0)
                rows.append(row)
            skins.append(rows)
        for b in (0, -1):
            connect([r[b] for r in skins[0]], [r[b] for r in skins[1]], b == 0)
            path = [vertices[r[b]] for r in skins[0]]
            tube(path, 1.08, "worn", "Welt")
            seams.append([V(p) + Z * 0.75 for p in path])
        connect(skins[0][-1], skins[1][-1], False)
        tube([vertices[i] for i in skins[0][-1]], 0.68, "worn", "Tip")
    mesh("Gauntlet", vertices, faces, "hide", True, n(1, 1, 0), set(wrists[0][0] + wrists[1][0]))

    for path in edges:
        tube(path, 1, "worn", "Rolled edge")
    # Tapered separate thumb, tucked across one palm
    rows = []
    for t in np.linspace(0, 1, n(18, 11, 7)):
        if sign < 0:
            x = 25 + 73 * t
            y = -59 + 85 * t
            z = 12 + 4 * t
        else:
            x = -34 + 51 * t
            y = -59 + 90 * t
            z = 15 + 23 * sin(t * 1.65)
        w = min(9 + 82 * t, 25 - 11 * t) * sqrt(max(0.025, 1 - max(0, (t - 0.81) / 0.19) ** 2))
        rows.append(
            [
                (
                    x + w * cos(a),
                    y - 0.42 * w * cos(a),
                    z + w * 0.61 * sin(a) + 1.4 * sin(t * 18 + a * 2),
                )
                for a in angles(n(16, 12, 8))
            ]
        )
    grid("Inset thumb", rows, "hide", sub=n(1, 1, 0))
    seam = [V(row[len(row) // 4]) + Z * 0.55 for row in rows]
    tube(seam, 0.89, "worn", "Thumb piping")
    seams.append([v + X * 1.65 for v in seam])
    for j in (0, len(rows[0]) // 2):
        path = [row[j] for row in rows]
        tube(path, 1, "worn", "Thumb seam")
        seams.append([V(v) + Z * 0.8 for v in path])
    if sign < 0:
        for y in (-74, -69):
            path = [
                V(wrist(u, y + 2.6 * sin(0.052 * u * 49 + sign), 1)) + Z * 1.6
                for u in np.linspace(-0.97, 0.97, 43)
            ]
            tube(path, 0.79, "worn", "Elastic")
            seams.append([v + Z * 0.73 for v in path])
    for j in (-1, 1):
        path = [V(wrist(j * 0.86, y, 1)) + Z * 0.15 for y in np.linspace(-125, 40, 44)]
        seams.append(path)
    stitches(seams, 3.35, 0.57, "leather")


def cloth():
    # Project stretch, shear and sewing constraints on the open barrel.
    # Self-weight acts against a soft volume constraint from the contents.
    nx, nt = n(53, 39, 23), n(42, 36, 22)
    u, t = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-pi, pi, nt + 1), indexing="ij")
    x = u * BAG_LENGTH / 2
    y = BAG_WIDTH / 2 * signed(np.sin(t), 0.72)
    z = BAG_HEIGHT / 2 * (1 + signed(np.cos(t), 0.76))
    bulge = np.zeros_like(t)
    for a in (-1, 1):
        for b in (-1, 1):
            q = x - a * (96 + b * 0.34 * (z - 155)) + 9 * np.sin(z / 31 + a)
            bulge += (15 * np.exp(-((q / 17) ** 2)) - 13 * np.exp(-(((q + 16) / 11) ** 2))) * np.exp(
                -(((z - 121) / 71) ** 2)
            )
    bulge += 3.8 * np.sin(x * 0.041 + z * 0.035 + y * 0.03) + 1.6 * np.cos(x * 0.063 - z * 0.091)
    y += np.sin(t) * (bulge - 12 * (1 - u * u) * (z / 216) ** 2)
    # Pinch the rounded shoulder in beside loaded webbing.
    y -= (
        np.sin(t)
        * np.exp(-(((z - 169) / 57) ** 2))
        * sum(19 * np.exp(-(((x - a) / 20) ** 2)) for a in LOAD_LINES)
    )
    z += (
        np.maximum(0, np.cos(t)) * (bulge - 38 * (1 - u * u))
        + 5 * np.sin(x * 0.035 + t) * np.sin(t) ** 2
    )
    z = np.maximum(z, 2)
    target = np.stack((x, y, z), axis=-1)
    p = target.copy()
    # Leave a gap between the two cut edges, then sew them.
    p[:, 0, 1] -= 5
    p[:, -1, 1] += 5

    def enforce(a, b, L, strength):
        delta = b - a
        delta *= strength * (1 - L / np.maximum(np.linalg.norm(delta, axis=-1, keepdims=True), 0.00001))
        a += delta
        b -= delta

    for _ in range(32):
        p += (target - p) * 0.095
        p[:, :, 2] -= 0.16
        for i, j in ((1, 0), (0, 1), (1, 1)):
            a = np.s_[: nx - i, : nt + 1 - j]
            b = np.s_[i:, j:]
            length = np.linalg.norm(target[a] - target[b], axis=-1, keepdims=True)
            enforce(p[a], p[b], length * 1.009, 0.23)
        enforce(p[:, 0], p[:, -1], 0, 0.5)
        p[:, :, 2] = np.maximum(p[:, :, 2], 2)
        p[0] = target[0]
        p[-1] = target[-1]
    p[:, :, 1] *= (1.034 if m.level < 2 else 1) * BAG_WIDTH / np.ptp(p[:, :, 1])
    p[:, :, 2] *= (BAG_HEIGHT + 2) / np.ptp(p[:, :, 2])
    return p[:, :-1], nx, nt


def bag():
    p, nx, nt = cloth()

    def at(x, t, off=0):
        a = (x / BAG_LENGTH + 0.5) * (nx - 1)
        b = (t / tau + 0.5) * nt
        i = min(nx - 2, int(a))
        j = int(b) % nt
        r = V(p[i, j]).lerp(V(p[i + 1, j]), a - i)
        q = V(p[i, (j + 1) % nt]).lerp(V(p[i + 1, (j + 1) % nt]), a - i)
        return r.lerp(q, b - int(b)) + off * V((0, sin(t), cos(t)))

    # Reversed around each section for outward normals
    grid(
        "Barrel",
        p[:, ::-1].tolist(),
        "canvas",
        cap=False,
        sub=n(1, 1, 0),
        crease=set(range(nt)) | set(range((nx - 1) * nt, nx * nt)),
    )
    seams = []
    for s in (-1, 1):
        edge = p[0 if s < 0 else -1]
        rows = []
        for k in (1, 0.94, 0.8, 0.58, 0.34, 0.12):
            rows.append(
                [
                    (
                        x + s * (5 * sin(pi * k) + 6 * sin(3 * t) * k * (1 - k)),
                        y * k,
                        106 + (z - 106) * k,
                    )
                    for t, (x, y, z) in zip(angles(nt), edge[:: int(-s)])
                ]
            )
        grid("End panel", rows, "canvas", sub=n(1, 1, 0))
        tube(edge, 3.2, "leather", "Piping", True)
        seams.append(rows[1] + rows[1][:1])
        block("Tab", (s * 241, 0, 145), (6, 26, 72), "leather", 3)
        loop((s * 245, 0, 187), X, 18, 3, "brass")
        for z in (125, 163):
            screw((246 * s, 0, z), X * s, 4)
    # Bottom reinforcement
    grid(
        "Base",
        [
            [at(x, a, 2) for a in np.linspace(2.17, 4.11, 18)]
            for x in np.linspace(-232, 232, n(20, 15, 12))
        ],
        "leather",
        False,
        False,
        n(1, 0, 0),
    )
    xx = np.linspace(-234, 234, n(65, 34, 18))
    for s in (-1, 1):
        grid(
            "Zipper tape",
            [[at(x, s * a, 2.1) for a in (0.004, 0.06, 0.12)] for x in xx],
            "web",
            False,
            False,
        )
        seams.append([at(x, s * 0.092, 2.9) for x in xx])
        if not m.level:
            for x in np.arange(-230 + s * 0.9, 229, 4):
                a = at(x, s * 0.013, 3)
                rod(a, a + Y * s * 3, 1.13, "brass", "Tooth", 5)
        else:
            tube([at(x, s * 0.015, 3) for x in xx], 1.6, "brass")
    a = at(198, 0, 6)
    block("Runner", a, (24, 16, 7), "brass", 3)
    loop(a + Z * 5, Y, 5, 1.9, "brass")
    tube(
        [
            a + V((0, 0, 10)),
            a + V((-8, -30, 6)),
            a + V((1, -42, 6)),
            a + V((7, -29, 6)),
            a + V((0, 0, 10)),
        ],
        2.2,
        "brass",
        bezier=True,
    )
    # Continuous underbody straps. Follow the settled shell.
    for x in LOAD_LINES:
        rows = [
            [at(x + dx, t, 5) for dx in (-12.5, -10, 0, 10, 12.5)]
            for t in np.linspace(0.92, tau - 0.92, n(42, 28, 18))
        ]
        o = grid("Webbing", rows, "web", False, False, n(1, 0, 0))
        o.modifiers.new("Tape", "SOLIDIFY").thickness = 2
        for j in (0, -1):
            tube([r[j] for r in rows], 1.2, "web", "Selvedge")
        for j in (1, -2):
            seams.append([r[j] for r in rows])
    for s in (-1, 1):
        rows = []
        for a in np.linspace(0, pi, n(30, 22, 13)):
            row = []
            for dx in np.linspace(-TAPE / 2, TAPE / 2, 5):
                q = at(-96 + dx, s * 0.92, 5).lerp(at(96 + dx, s * 0.92, 5), a / pi)
                q.x = (-96 + dx) * cos(a)
                q.y += s * (7 * sin(2 * a) - 52 * sin(a)) + dx * sin(a) * 0.5
                if s > 0:
                    q.z += (53 + dx * 0.6) * sin(a) ** 0.81 - 19 * sin(a) ** 5 + 9 * sin(3 * a)
                    q.y -= 35 * sin(a) ** 2
                else:
                    q.z += (85 + dx) * sin(a) ** 0.72 - 29 * sin(a) ** 6 - 11 * sin(2 * a)
                    q.y -= 38 * sin(a) ** 2
                row.append(q)
            rows.append(row)
        o = grid("Loop", rows, "web", False, False, n(1, 0, 0))
        o.modifiers.new("Folded tape", "SOLIDIFY").thickness = 3
        for j in (0, -1):
            tube([r[j] for r in rows], 1.65, "web", "Binding")
        for j in (1, -2):
            seams.append([r[j] for r in rows])
        for x in LOAD_LINES:
            for h in (-1, 1):
                seams.append([at(x + h * 10, s * 0.95, 6), at(x - h * 10, s * 1.27, 6)])
    rows = [[at(x, t, 4) for x in np.linspace(-73, 73, 18)] for t in np.linspace(-2.01, -1.23, 10)]
    grid("Pocket", rows, "canvas", False, False, n(1, 0, 0))
    for j in (0, -1):
        tube([row[j] for row in rows], 1.6, "leather", "Binding")
    tube(rows[-1], 2, "leather", "Welt")
    seams.append(rows[-2])
    stitches(seams, 4.5, 0.5)
