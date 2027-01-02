"""Drums, fitted metal skins, finials and roofs borne on timber brackets."""

import math

from .church_windows import GOLD, IRON, STONE, WOOD, pane
from .looks import choice
from .mesh import Mesh


def sign(m, x, y, z, h, kind):
    r = h * 0.035
    metal = IRON if kind == "cross" else GOLD
    m.lathe([(r * 2, z), (r, z + 0.18 * h), (r, z + (0.62 if kind == "crescent" else 1) * h)], metal, (x, y), 6)
    if kind == "crescent":
        path = [
            (x + h * 0.24 * math.cos(a), y, z + h * (0.76 + 0.24 * math.sin(a)))
            for a in (math.radians(42 + 276 * i / 16) for i in range(17))
        ]
        m.tube(path, [max(0.002, h * 0.056 * math.sin(math.pi * i / 16)) for i in range(17)], GOLD, 6)
    elif kind == "vane":
        m.box(x - 0.45 * h, x + 0.5 * h, y - r, y + r, z + 0.6 * h, z + 0.65 * h, GOLD)
        q = Mesh(m.tag)
        q.slab([(-0.48 * h, 0.45 * h), (-0.21 * h, 0.6 * h), (-0.48 * h, 0.8 * h)], -r, r, GOLD, back=True)
        q.slab([(0.29 * h, 0.47 * h), (0.64 * h, 0.62 * h), (0.29 * h, 0.77 * h)], -r, r, GOLD, back=True)
        m.add(q, (x, y, z))
    elif kind == "cross":
        m.box(x - 0.29 * h, x + 0.29 * h, y - r, y + r, z + 0.62 * h, z + 0.7 * h, metal)


def bulb(m, at, z, r, h, roof, level, onion=False):
    if onion:
        profile = [
            (0.68, 0),
            (0.71, 0.09),
            (0.9, 0.19),
            (1, 0.34),
            (0.98, 0.44),
            (0.87, 0.56),
            (0.52, 0.71),
            (0.19, 0.85),
            (0.08, 1),
        ]
    else:
        profile = [(math.cos(a), math.sin(a)) for a in (i * math.pi / 16 for i in range(9))]
    rows = [(r * s, z + h * t) for s, t in profile]
    n = (8, 8, 32)[level]
    m.lathe(rows if level == 2 else rows[::2], roof, at, n)
    if level == 2:
        for i in range(12):
            a = math.tau * i / 12
            m.tube(
                [(at[0] + s * math.cos(a), at[1] + s * math.sin(a), b) for s, b in rows], min(0.052, r * 0.018), roof, 5
            )


def dome(m, at, z, r, h, wall, roof, level, family):
    onion = family == "russian"
    neck = r * (0.67 if onion else 0.96)
    spring = z + h * (0.49 if onion else 0.36)
    drum = 8 if family == "greek" else 12
    m.lathe([(neck, z), (neck, spring)], wall, at, drum, False)
    if level:
        m.lathe([(neck, spring - 0.19), (neck * 1.07, spring - 0.1), (neck * 1.07, spring)], STONE, at, drum, False)
        for i in range(drum):
            a = math.tau * i / drum
            u, v = math.cos(a), math.sin(a)
            q = Mesh(m.tag)
            w = neck * 0.19
            pane(
                q,
                [
                    (-w, h * 0.07),
                    (w, h * 0.07),
                    (w, (spring - z) * 0.69),
                    (0, (spring - z) * 0.85),
                    (-w, (spring - z) * 0.69),
                ],
                -0.01,
                i,
            )
            if level == 2:
                for x in (-w, w):
                    q.box(x - 0.035, x + 0.035, -0.065, 0, h * 0.07, (spring - z) * 0.71, STONE)
            dist = neck * math.cos(math.pi / drum)
            m.add(q, (at[0] + u * dist, at[1] + v * dist, z), (-v, u))
    t = 0.09 * h
    bulb(m, at, spring, r, z + h - spring - t, GOLD if onion else roof, level, onion)
    if level == 2:
        sign(m, *at, z + h - t, t, "cross" if family in ("greek", "russian") else "crescent")


def swept(m, x, y, z, w, d, h, roof, level):
    """Eaves curl upwards in both directions. Each ring lands on the bracket line below."""
    n = (2, 2, 10)[level]

    def ring(scale, rise, lift):
        a, b = w * scale / 2, d * scale / 2
        corners = [(-a, -b), (a, -b), (a, b), (-a, b)]
        for p, q in zip(corners, corners[1:] + corners[:1]):
            for j in range(n):
                t = j / n
                yield (
                    x + p[0] * (1 - t) + q[0] * t,
                    y + p[1] * (1 - t) + q[1] * t,
                    z + h * (rise + lift * (2 * t - 1) ** 4),
                )

    old = list(ring(0.70, -0.06, 0))
    for scale, rise, lift in [(1, -0.02, 0.16), (1, 0.05, 0.16), (0.72, 0.22, 0.05), (0.39, 0.66, 0.01), (0.22, 1, 0)]:
        new = list(ring(scale, rise, lift))
        for i in range(4 * n):
            m.face([old[i - 1], old[i], new[i], new[i - 1]], WOOD if rise <= 0 else roof)
        old = new
    m.face(old, roof)
    m.box(x - w * 0.13, x + w * 0.13, y - 0.12, y + 0.12, z + h, z + h + 0.19, roof)
    if level == 2:
        for s in (-1, 1):
            for i in range(-2, 3):
                a = x + w * i * 0.16
                b = y + s * d * 0.32
                m.box(a - 0.18, a + 0.18, b - 0.24, b + 0.24, z - 0.55, z, WOOD)
                if level == 2:
                    m.box(a - 0.33, a + 0.33, b - 0.36, b + 0.36, z - 0.39, z - 0.23, choice("beam", "timber red"))
                    m.box(a - 0.44, a + 0.44, b - 0.44, b + 0.44, z - 0.23, z - 0.12, STONE)
