"""Belfries, staged towers, bell walls and minarets. All heights include the final ornament."""

import math

from .church_windows import DARK, GOLD, IRON, STONE, WOOD, bay, disc
from .domes import bulb, sign
from .mesh import Mesh, outline

SIDES = ((1, 0), (0, 1), (-1, 0), (0, -1))


def clock(m, x, z, r, full):
    m.slab(disc(x, z, r), -0.12, 0, DARK)
    m.ring(disc(x, z, r * 1.08), disc(x, z, r), -0.14, 0, GOLD, out=True)
    if full:
        for i in range(12):
            a = i * math.pi / 6
            m.tube([(x + s * math.cos(a), -0.16, z + s * math.sin(a)) for s in (0.76 * r, 0.9 * r)], 0.027 * r, GOLD, 4)
    for a, l in ((2.5, 0.51), (0.93, 0.8)):
        m.tube([(x, -0.16, z), (x + l * r * math.cos(a), -0.16, z + l * r * math.sin(a))], 0.045 * r, GOLD, 5)


def belfry(m, w, z, top, wall, level, small=False):
    for dx, dy in SIDES:
        face = Mesh(m.tag)
        for j in range(2):
            q = Mesh(m.tag)
            bay(
                q,
                w / 2,
                z,
                top,
                (0.17 if small else 0.26) * w,
                z + 0.2 * (top - z),
                (0.48 if small else 0.69) * (top - z),
                "round",
                wall,
                level,
                "louvre",
            )
            face.add(q, (j * w / 2, 0, 0))
        m.add(face, ((dy - dx) * w / 2, -(dx + dy) * w / 2, 0), (dx, dy))


def tower(m, w, height, style, wall, roof, level, entry=False, head="round", symbol="cross"):
    a = w / 2
    end = height * {
        "battlement": 0.91,
        "onion": 0.68,
        "needle": 0.61,
        "lantern": 0.52,
        "helm": 0.76,
        "saddle": 0.84,
    }.get(style, 0.65)
    bell = end - min(end * 0.29, w * 0.96)
    m.box(-a, a, -a, a, 0, bell, wall, skip="f" if entry and level else "")
    if level:
        if entry:
            q = Mesh(m.tag)
            bay(q, w, 0, bell, min(2.35, w * 0.46), 0, min(bell * 0.53, 3.8), head, wall, level, "door")
            m.add(q, (-a, -a, 0))
        for z in (bell * 0.55, bell):
            m.box(-a - 0.12, a + 0.12, -a - 0.12, a + 0.12, z - 0.17, z, STONE)
        if entry:
            for s in (-1, 1):
                m.box(s * a - 0.09, s * a + 0.09, -a + 0.02, a + 0.08, 0, 0.4, STONE)
                m.box(
                    min(s * (a + 0.1), s * w * 0.31),
                    max(s * (a + 0.1), s * w * 0.31),
                    -a - 0.12,
                    -a + 0.04,
                    0,
                    0.4,
                    STONE,
                )
        if symbol and bell > w * 1.2 and style != "battlement":
            q = Mesh(m.tag)
            clock(q, 0, bell * 0.76, min(0.23 * w, 0.18 * bell), level == 2)
            m.add(q, (0, -a, 0))
        belfry(m, w * 0.90, bell, end, wall, level, style == "saddle")
        for s in (-1, 1):
            for t in (-1, 1):
                if style != "saddle":
                    m.box(
                        s * 0.86 * a - 0.08 * w,
                        s * 0.86 * a + 0.08 * w,
                        t * 0.86 * a - 0.08 * w,
                        t * 0.86 * a + 0.08 * w,
                        0,
                        bell - 0.17,
                        wall,
                    )
    else:
        m.box(-a * 0.9, a * 0.9, -a * 0.9, a * 0.9, bell, end, wall)
    m.box(-a, a, -a, a, end - 0.15, end, STONE)
    h = height - end
    if style == "battlement":
        if level:
            q = Mesh(m.tag)
            bay(
                q,
                w * 0.57,
                bell * 0.33,
                bell * 0.94,
                w * 0.32,
                bell * 0.42,
                bell * 0.44,
                "pointed",
                wall,
                level,
                overlay=True,
            )
            m.add(q, (-w * 0.285, -a, 0))
            for s in (-1, 1):
                for i in range(3):
                    r = w * (0.105 - 0.017 * i)
                    x = s * (a - w * 0.084)
                    m.box(x - r, x + r, -a - 1 + i * 0.25, -a + 0.14, i * end * 0.29, (i + 1) * end * 0.29, wall)
                    m.box(
                        x - r - 0.06,
                        x + r + 0.06,
                        -a - 1.08 + i * 0.25,
                        -a + 0.15,
                        (i + 1) * end * 0.29 - 0.12,
                        (i + 1) * end * 0.29,
                        STONE,
                    )
        for dx, dy in SIDES:
            q = Mesh(m.tag)
            q.box(-a, a, 0, 0.24, end, end + 0.25 * h, wall)
            for i in range(5):
                x = (i - 2) * w * 0.22
                q.box(x - w * 0.056, x + w * 0.056, 0, 0.24, end + 0.25 * h, end + 0.48 * h, wall)
            q.lathe([(0.085 * w, end), (0.07 * w, end + 0.45 * h), (0, height)], STONE, (a * 0.89, a * 0.11), 4, False)
            m.add(q, (dy * a, -dx * a, 0), (dx, dy))
        return
    tip = height - min(0.15 * h, 1.9) if symbol else height
    if style == "saddle":
        for dx in (-1, 1):
            m.face([(-a * dx, -dx * a, end), (a * dx, -dx * a, end), (0, -dx * a, tip)], wall)
            x = dx * (a + 0.14)
            m.slab(
                [(0, tip), (x, end - 0.1), (x, end + 0.06), (0, tip + 0.16)][::dx], -a - 0.12, a + 0.12, roof, back=True
            )
        if level:
            m.box(-a - 0.07, a + 0.07, -a - 0.07, a + 0.07, end - 0.35, end - 0.19, wall)
    elif style == "onion":
        m.lathe([(0.7 * a, end), (0.7 * a, end + h * 0.18)], wall, n=8, smooth=False)
        bulb(m, (0, 0), end + h * 0.18, a * 1.08, tip - end - h * 0.18, roof, level, True)
    else:
        start = end
        if style == "lantern":
            for j in range(2):
                r = a * (0.78 - 0.19 * j)
                top = start + 0.175 * h
                m.lathe([(r, start), (r, top - 0.14)], DARK, n=8, smooth=False)
                for i in range(8):
                    ang = math.tau * i / 8
                    m.lathe([(0.07 * a, start), (0.07 * a, top)], wall, (r * math.cos(ang), r * math.sin(ang)), 6)
                m.lathe([(r * 1.15, top - 0.17), (r * 1.15, top)], wall, n=8, smooth=False)
                start = top
            a *= 0.64
        if style == "broach":
            # Four corner slopes leave an octagonal seat.
            for dx, dy in SIDES:
                q = Mesh(m.tag)
                q.face(
                    [
                        (-a, 0, end),
                        (a, 0, end),
                        (0.38 * a, 0.10 * a, end + 0.09 * h),
                        (-0.38 * a, 0.10 * a, end + 0.09 * h),
                    ],
                    roof,
                )
                q.face([(a, 0, end), (0.9 * a, 0.62 * a, end + 0.09 * h), (0.38 * a, 0.10 * a, end + 0.09 * h)], roof)
                m.add(q, (dy * a, -dx * a, 0), (dx, dy))
            start += 0.09 * h
        count = 4 if style == "helm" else 8
        r = a * (0.90 if style == "broach" else 1) / math.cos(math.pi / count)
        m.lathe([(r, start), (0, tip)], roof, n=count, smooth=False)
        if level == 2:
            for i in range(count):
                ang = math.tau * (i + 0.5) / count
                m.tube([(r * math.cos(ang), r * math.sin(ang), start), (0, 0, tip)], 0.038, roof, 5)
    if symbol:
        sign(m, 0, 0, tip, height - tip, symbol)


def bell_wall(m, w, wall, level):
    # A continuous bed under the two lower arches bears on both gable slopes.
    m.box(-w * 0.47, w * 0.47, -0.22, 0.22, -w * 0.16, 0.055, wall)
    m.box(-w * 0.49, w * 0.49, -0.25, 0.25, 0, 0.095, STONE)
    for x, z in ((-w * 0.23, 0), (w * 0.23, 0), (0, w * 0.51)):
        q = Mesh(m.tag)
        inner = outline(w * 0.29, w * 0.43, "round")
        outer = outline(w * 0.29, w * 0.43, "round", -0.083 * w, foot=0)
        q.ring(outer, inner, -0.20, 0.20, wall, out=True, open_=(0,))
        for i in range(1, len(inner)):
            j = (i + 1) % len(inner)
            q.face([(u, 0.20, v) for u, v in (outer[j], outer[i], inner[i], inner[j])], wall)
        q.box(0, w * 0.29, -0.06, 0.06, w * 0.26, w * 0.29, WOOD)
        r = w * 0.09
        q.lathe(
            [(r, w * 0.09), (0.73 * r, w * 0.13), (0.55 * r, w * 0.23), (0, w * 0.28)],
            GOLD,
            (w * 0.145, 0),
            12 if level else 6,
        )
        q.lathe([(r * 0.2, w * 0.059), (r * 0.2, w * 0.11)], IRON, (w * 0.145, 0), 6)
        m.add(q, (x - w * 0.145, 0, z))
    m.box(-w * 0.4, w * 0.4, -0.23, 0.23, w * 0.49, w * 0.52, wall)
    sign(m, 0, 0, w * 1.01, w * 0.21, "cross")


def minaret(m, r, h, country, wall, roof, level):
    square = country == "moroccan"
    egypt = country == "egyptian"
    n = 4 if square else 8 if egypt else (8, 12, 24)[level]
    a = r * math.sqrt(2) if square else r
    m.box(-r, r, -r, r, 0, 0.32 * h, wall)
    if not square:
        m.lathe([(r * 1.414, h * 0.32), (a, h * 0.38)], wall, n=4, smooth=False)
    end = 0.74 if square or egypt else 0.79
    m.lathe([(a, h * (0.32 if square else 0.38)), (a, h * end)], wall, n=n, smooth=n > 8)
    if square and level:
        for u, v in SIDES:
            q = Mesh(m.tag)
            for i in range(2):
                bay(
                    q,
                    1.3 * r,
                    h * (0.34 + 0.16 * i),
                    h * (0.50 + 0.16 * i),
                    0.52 * r,
                    h * (0.36 + 0.16 * i),
                    h * 0.12,
                    "pointed",
                    wall,
                    level,
                    "louvre",
                    True,
                )
            q.box(-0.12 * r, 1.42 * r, -0.14, 0, 0.66 * h, 0.69 * h, roof)
            m.add(q, ((v - u * 0.65) * r, (-u - v * 0.65) * r, 0), (u, v))
    for t in (end,) if square else (0.54, end):
        m.lathe([(a, h * t - 0.62 * r), (1.34 * a, h * t - 0.17 * r), (1.34 * a, h * t)], STONE, n=n, smooth=False)
        if level == 2:
            m.lathe([(1.32 * a, h * t + 0.43 * r), (1.32 * a, h * t + 0.50 * r)], STONE, n=n)
            if square:
                for u, v in SIDES:
                    for j in range(-2, 3):
                        x, y = r * (1.28 * v + j * 0.58 * u), r * (-1.28 * u + j * 0.58 * v)
                        m.box(x - 0.11, x + 0.11, y - 0.11, y + 0.11, h * t, h * t + 0.47 * r, STONE)
                continue
            for i in range(2 * n):
                ang = i * math.pi / n
                m.lathe(
                    [(0.042 * r, h * t), (0.042 * r, h * t + 0.45 * r)],
                    STONE,
                    (1.23 * r * math.cos(ang), 1.23 * r * math.sin(ang)),
                    4,
                )
    if square or egypt:
        m.lathe([(0.54 * a, end * h), (0.54 * a, h * 0.88)], wall, n=n, smooth=False)
        bulb(m, (0, 0), h * 0.88, r * 0.64, h * 0.075, roof, level, egypt)
    else:
        m.lathe([(0.73 * r, end * h), (0.73 * r, 0.838 * h)], wall, n=n)
        m.lathe([(r, 0.838 * h), (0, h * 0.955)], roof, n=n)
    sign(m, 0, 0, h * 0.955, h * 0.045, "crescent")
