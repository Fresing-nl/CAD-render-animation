"""A deck hung from tall towers on straight ropes."""

import numpy as np

from .. import rail_bridge_shapes as B
from ..rail_work_mesh import tube
from ..rail_work_row import Kind

KIND = Kind("stayed", "Bridge on stay ropes", "The deck hangs on straight ropes from two tall towers. For the widest rivers and sounds, 150 m and more in one go.", "bridge",
            (("new", "New concrete"), ("weathered", "Weathered concrete")), 0.0, "", (0.0, 0.0), least=120.0, most=1000.0, years=(1985, 9999), countries=("dk", "se", "cn"),
            for_what=("water",))
PIER, WHOLE = "round", True
SIDE = 0.23                      # of its length lies before a tower


def beam(s, span):
    return float(np.clip(span / 95.0, 1.7, 3.6))


def carrying(s, u):
    a, b = B.soles(s, u)
    return np.stack([a - 0.55, b + 0.55], 1)


def supports(s):
    a = SIDE * s.length
    return [0.0, a, s.length - a, s.length]


def towers(s):
    """(how high over the rails they are)."""
    return 0.24 * (1 - 2 * SIDE) * s.length + 6.0


def build(m, s, at, under, ground):
    B.box_deck(m, s, np.array([0.0, s.length]), under)
    high = towers(s)
    Z = B.Z
    for i in (1, 2):
        u = float(at[i])
        o, t, left = B.place(s, u)
        e, w = (float(v[0]) for v in B.deck_edges(s, np.array([u])))
        c, half = 0.5 * (e + w), 0.5 * (e - w) + 0.95
        base = float(B._low(s, ground, u, w - 2.0, e + 2.0, 2.0).min()) - 2.0
        z = float(o[2])
        deep = float(np.clip(high / 26.0, 1.5, 3.6))        # along the bridge
        slim = float(np.clip(high / 42.0, 1.0, 2.2))
        for sg in (1.0, -1.0):                              # two legs that lean in over the deck
            ring = lambda y, a, b: np.array([(y - b, -a), (y + b, -a), (y + b, a), (y - b, a)])              # noqa: E731
            foot = half + 0.5 * slim + 0.03 * (z - base)
            at_ = o + left * c
            B._column(m, at_, t, left, [(ring(sg * foot, 0.62 * deep, 0.62 * slim), base), (ring(sg * (half + 0.5 * slim), 0.5 * deep, 0.5 * slim), z + 1.0),
                                        (ring(sg * (half + 0.5 * slim), 0.5 * deep, 0.5 * slim), z + 8.5), (ring(sg * max(0.72 * half, 0.6 * slim), 0.42 * deep, 0.42 * slim), z + high)], "concrete")
        for zc, hc in ((z - under - 0.9, 0.85), (z + 0.56 * high, 0.9), (z + high - 1.6, 1.0)):                 # beams between them
            f = np.interp(zc, [z + 8.5, z + high], [half + 0.5 * slim, max(0.72 * half, 0.6 * slim)])
            if zc > z + 7.6 or zc < z:
                B.block(m, o + left * c, t, left, 0.36 * deep, f, zc - hc, zc + hc, "concrete", 0.05)
        plinth = half + slim + 1.2
        g = float(B._low(s, ground, u, w, e, 1.0).max())
        B.block(m, o + left * c, t, left, 0.9 * deep, plinth + 0.03 * (z - base), base, g + 1.0, "concrete", 0.1)
        B._bearings(m, s, u, (z - under - 0.05, z - under), 0.3)
        # the stays: a fan to both sides
        main = 0.5 * (at[2] - at[1]) - 3.0
        side = at[1] - 4.0
        k = max(6, int(round(main / 11.0)))
        top = np.linspace(0.62, 0.965, k)
        for sg in (1.0, -1.0):
            for way, far in ((1.0, main if i == 1 else side), (-1.0, side if i == 1 else main)):
                x = np.linspace(0.13, 1.0, k) * far
                P = []
                for v in u + way * x:
                    q, _t, l_ = B.place(s, float(np.clip(v, 0.6, s.length - 0.6)))
                    e_, w_ = (float(r[0]) for r in B.deck_edges(s, np.array([float(np.clip(v, 0.6, s.length - 0.6))])))
                    P.append(q + l_ * ((e_ - 0.05) if sg > 0 else (w_ + 0.05)) + Z * -0.36)
                P = np.array(P)
                zt = z + high * top
                y = np.interp(zt, [z + 8.5, z + high], [half + 0.5 * slim, max(0.72 * half, 0.6 * slim)]) * sg
                T = np.array([o * [1, 1, 0] + left * (c + y_) + t * way * 0.38 * deep + Z * h for y_, h in zip(y, zt)])
                out = left * sg
                m.boxes(P + out * 0.22 + Z * -0.12, t * 0.55, out * 0.30, Z * 0.24, "concrete", 0.04)
                P = P + out * 0.22 + Z * 0.1
                m.bars(P, T, tube(0.085, 10), Z, "paint", smooth=True)
                d = (T - P) / np.linalg.norm(T - P, axis=1)[:, None]
                m.bars(P, P + d * 2.2, tube(0.13, 10), Z, "zinc", smooth=True)


piers = True
