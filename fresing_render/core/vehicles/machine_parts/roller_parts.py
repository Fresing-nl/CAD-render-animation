"""What all rollers have (task 0891g): steel drums, smooth or with pads, in halves that lie against each other; the bar that scrapes them; the smooth tyres.

A drum's half is a wheel to the frame of modules: drawn as the left one, its middle at 0, its outer end at + y, ``tyre_r`` = the drum's radius, ``tyre_w`` = half
the drum. So both halves turn on their own when a drum is split, and lie seamless when it is not.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, Part, rbox
from ._kit import Shape

WASKS = ("tyre_r", "tyre_w", "tyre", "driven")
PAD = .066                                                            # how high a pad is against the drum's radius


def aim(to) -> np.ndarray:
    """What is turned about y stands with its y along ``to``."""
    return K._turn(to) @ np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])


def wide(v) -> float:
    """Half a drum's width; a machine made wider than its class has wider drums."""
    n = dict(v.n)
    return round(v.tyre_w + (v.width - n["width"]) / 2, 4)


def ring(name, mat, prof, n, angle=30):
    return X.turned(name, mat, prof, n, angle)


def end(R, w, t, paint, feet, deep) -> list:
    """A drum's end: the disc set back in it, the rubber feet the frame hangs on, the plate they are bolted to, the bearing."""
    b = w / 2
    yd = b - deep
    n = pick(72, 26, 12)
    out = [ring("DRUM DISC", paint, [(0, yd - .02), (R - t, yd - .02), (R - t, yd + .012), (R - t - .012, yd), (.30 * R, yd), (.28 * R, yd + .016), (0, yd + .016)] if K.close() else [(0, yd - .02), (R - t, yd - .02), (R - t, yd), (0, yd)], n)]
    rp, yp = .50 * R, b - .012
    h = yp - .014 - yd                                                # what is left for the rubber
    plate_ = [(0, yp - .014), (rp * 1.24, yp - .014), (rp * 1.24, yp - .003), (rp * 1.24 - .003, yp), (0, yp)]
    out.append(ring("DRUM CARRIER", "blackpaint", plate_ if K.close() else [plate_[i] for i in (0, 1, 3, 4)], pick(60, 22, 12)))
    r = min(.115 * R, .42 * math.pi * rp / feet)
    foot = [(0, 0), (r, 0), (r, .008), (r * .86, h * .3), (r * .86, h * .7), (r, h - .008), (r, h), (0, h)]
    for i in range(feet):
        a = 2 * math.pi * (i + .5) / feet
        c = (rp * math.cos(a), yd, rp * math.sin(a))
        out.append(ring("RUBBER FOOT", "rubber", foot if K.close() else [foot[i] for i in (0, 1, 6, 7)], pick(20, 7, 6), 22).moved(t=c))
        out += few(X.screw((c[0], yp, c[2]), (0, 1, 0), .020 * (R / .75) ** .5))
    g = .20 * R
    out.append(ring("DRUM BEARING", "castiron", [(0, yp), (g, yp), (g, yp + .006), (g * .8, yp + .010), (0, yp + .010)], pick(36, 14, 10)))
    if K.close():
        for i in range(8):
            a = 2 * math.pi * i / 8
            out += X.screw((g * .9 * math.cos(a), yp + .004, g * .9 * math.sin(a)), (0, 1, 0), .014, "castiron", washer=False)
        for a in (.6, .6 + math.pi):                                  # two holes to fill water or oil in, closed with a plug
            out.append(ring("DRUM PLUG", "zinc", [(0, 0), (.026, 0), (.026, .012), (0, .012)], 6, 60).moved(t=(.80 * R * math.cos(a), yd, .80 * R * math.sin(a))))
    return out


def far(R, b, paint) -> list:
    """In traffic."""
    return [ring("DRUM", "steel", [(0, -b), (R, -b), (R, b), (0, b)], 16, 45), ring("DRUM DISC", paint, [(0, b - .01), (.9 * R, b - .01), (.9 * R, b + .004), (0, b + .004)], 10, 45)]


def smooth(paint="body", t=.032, feet=8, deep=.20, split=0.0):
    @drawn
    def make(v):
        R, w = v.tyre_r, v.tyre_w
        b, k = w / 2, min(1.0, R / .5)
        c = .010 * k
        e = max(t * k, .012)
        n = pick(96, 40, 16)
        q = -b + split / 2
        P = [(R - e, q), (R - c * bool(split), q), (R, q + c * bool(split)), (R, b - c), (R - c, b), (R - e, b)] if split and K.close() else [(R - e, q), (R, q), (R, b - c), (R - c, b), (R - e, b)] if X.near() else [(R - e, q), (R, q), (R, b), (R - e, b)]
        if not X.near():
            return far(R, b, paint)
        return [ring("DRUM", "steel", P, n, 25), end(R, w, e, paint, feet, min(deep, .42 * w))]
    return make


def pads(paint="body", rows=5, count=14):
    """A drum with pads (sheep's feet): the shell a pad's height smaller, the pads set off from row to row."""
    @drawn
    def make(v):
        R, w = v.tyre_r, v.tyre_w
        h = PAD * 2 * R
        r0, b = R - h, w / 2
        n = pick(84, 32, 14)
        out = [ring("DRUM", "steel", [(r0 - .035, -b), (r0, -b), (r0, b - .012), (r0 - .012, b), (r0 - .035, b)], n, 25), end(r0, w, .035, paint, 8, .20)]
        if not X.near():
            return far(R - .3 * h, b, paint)
        pitch, wide = 2 * math.pi * R / count, w / rows
        a, c = pitch * .245, wide * .43                               # half its foot, along and across
        rings = [(-.012, 1.0), (h * .84, .74), (h, .62)] if K.close() else [(-.012, 1.0), (h, .68)]
        V = np.array([(q * a * s, u * c * s, r0 + up) for up, s in rings for q, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float)
        m, i = len(rings), np.arange(4)
        j = (i + 1) % 4
        T = [t for k in range(m - 1) for t in (np.stack([4 * k + i, 4 * k + j, 4 * k + 4 + j], 1), np.stack([4 * k + i, 4 * k + 4 + j, 4 * k + 4 + i], 1))]
        T = np.concatenate([*T, [(4 * m - 4, 4 * m - 3, 4 * m - 2), (4 * m - 4, 4 * m - 2, 4 * m - 1)]])
        F = V[T]                                                      # every face flat: a cast pad
        N = np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0])
        N /= np.linalg.norm(N, axis=1)[:, None]
        one = Part("DRUM PAD", "worn", F.reshape(-1, 3), np.arange(3 * len(T)).reshape(-1, 3), np.repeat(N, 3, 0), "body")
        for k in range(rows):
            out.append(K._around(one.moved(t=(0, -b + (k + .5) * wide, 0)), count, (k % 2) * math.pi / count))
        return out
    return make


def scraper(R, half, x_way, up, mat="blackpaint", tooth=0, arms=(), beam=None) -> list:
    """The bar that keeps a drum clean, ``up`` degrees above its middle in front (``x_way`` 1) or behind: a folded strip with its rubber (or teeth between the pads), just free of the drum; ``beam`` = (x, z) it is held from by brackets at ``arms`` (y)."""
    a = math.radians(up)
    n = np.array([x_way * math.cos(a), math.sin(a)])
    u = np.array([-n[1], n[0]]) * (1 if x_way > 0 else -1)            # up along the drum
    p = n * (R + .005)
    q = lambda f, g: tuple(p + n * f + u * g)                         # noqa: E731
    out = [X.slab("SCRAPER", "rubber" if not tooth else "worn", K._ccw(np.array([q(.0, -.012), q(.075, .012), q(.075, .026), q(.0, .002)])), SIDE, -half, half, 0)]
    out.append(X.slab("SCRAPER BAR", mat, K._ccw(np.array([q(.045, .026), q(.13, .026), q(.13, -.030), q(.122, -.030), q(.122, .018), q(.045, .018)])), SIDE, -half, half, 0))
    if K.close():
        for y in np.linspace(-half + .08, half - .08, max(4, round(half * 9))):
            s = p + n * .062 + u * .026
            out += X.screw((s[0], y, s[1]), (u[0], 0, u[1]), .012)
    if beam is not None and X.near():
        c = p + n * .126
        for y in arms:
            d = np.array(beam) - c
            L = np.linalg.norm(d)
            g = np.array([-d[1], d[0]]) / L * .035
            out.append(X.slab("SCRAPER BRACKET", mat, K._ccw(np.array([c - g, c + g, np.array(beam) + g, np.array(beam) - g])), SIDE, y - .006, y + .006, 0))
    return out


def hub(x, z, y0, y1, r, s, mat="body") -> list:
    """The motor that turns a drum, in its housing on the frame's cheek: from ``y0`` (the cheek) out to ``y1``; ``s`` = +1 left, -1 right."""
    n = pick(40, 16, 7)
    d = y1 - y0
    p = [(0, -.004), (r * 1.25, -.004), (r * 1.25, .014), (r, .020), (r, d * .72), (r * .90, d * .86), (r * .62, d), (0, d)]
    if not K.close():
        p = [p[i] for i in (0, 1, 2, 4, 6, 7)]
    out = [ring("DRUM MOTOR", mat, p, n, 28).moved(t=(0, 0, 0))]
    out += [q for i in range(8) for q in X.screw((r * 1.13 * math.cos(i * math.pi / 4 + .2), .014, r * 1.13 * math.sin(i * math.pi / 4 + .2)), (0, 1, 0), min(.016, .24 * r))] if K.close() else []
    if s < 0:
        out = [p_.mirrored() for p_ in out]
    return [p_.moved(t=(x, s * y0, z)) for p_ in out]


# --------------------------------------------------------------------------------------------- smooth tyres
def slick(mat="body", old=False):
    @drawn
    def make(v):
        """A tyre without a pattern on a dished rim: its tread runs straight across."""
        R, w = v.tyre_r, v.tyre_w
        b, q = w / 2, .52 * R
        return tread(R, b, q) + dish(R, b, q, mat, 8 if not old else 10)
    return make


def tread(R, b, q) -> list:
    H = R - q
    half = [(q, .74), (q + .012, .84), (q + .05 * H + .02, .88), (q + .35 * H, .985), (q + .52 * H, 1.0), (q + .74 * H, .985), (R - .030, .955), (R - .010, .88), (R - .002, .78), (R, .55)]
    if not K.close():
        half = [half[i] for i in ((0, 3, 5, 7, 9) if X.near() else (0, 8))]
    P = [(r, v * b) for r, v in half]
    return [ring("TYRE", "rubber", [(r, -y) for r, y in P] + P[::-1], pick(64, 26, 9), 34)]


def dish(R, b, q, mat, nuts) -> list:
    n = pick(48, 20, 9)
    if not X.near():
        return [ring("RIM", mat, [(0, -.5 * b), (q, .7 * b), (0, .25 * b)], n, 45)]
    d = .10 * b
    P = [(q - .008, -.72 * b), (q + .020, -.86 * b), (q + .024, -.90 * b), (q - .012, -.88 * b), (q - .024, -.3 * b), (q * .80, d - .02), (.30 * q, d - .02), (.30 * q, d), (q * .72, d), (q * .86, .30 * b), (q - .024, .5 * b), (q - .014, .84 * b), (q + .024, .90 * b), (q + .020, .86 * b), (q - .008, .72 * b)]
    if not K.close():
        P = [P[i] for i in (0, 1, 5, 6, 7, 8, 10, 12, 14)]
    out = [ring("RIM", mat, P, n, 34)]
    h = .34 * q
    out.append(ring("HUB", "greypaint", [(0, d - .05), (h, d - .05), (h, d + .05), (h * .86, d + .066), (h * .55, d + .070), (h * .5, d + .10), (0, d + .10)] if K.close() else [(0, d - .05), (h, d - .05), (h, d + .06), (0, d + .09)], pick(36, 12, 9), 30))
    if K.close():
        for i in range(nuts):
            a = 2 * math.pi * i / nuts
            out += X.screw((.52 * q * math.cos(a), d, .52 * q * math.sin(a)), (0, 1, 0), .020, "zinc", washer=False)
        out.append(tube("VALVE", "brass", [(q - .05, .30 * b, 0), (q - .065, .55 * b, 0)], .005, 6))
    return out


MODULES = (
    Shape("drum_soil", "Smooth drum, half", smooth(), asks=WASKS), Shape("drum_pads", "Drum with pads, half", pads(), asks=WASKS), Shape("drum_road", "Smooth drum, half", smooth("blackpaint", .022, 6, .13), asks=WASKS),
    Shape("drum_split", "Drum in two halves", smooth("blackpaint", .022, 6, .13, .008), asks=WASKS), Shape("drum_hand", "Small smooth drum, half", smooth("body", .014, 4, .07), asks=WASKS), Shape("slick_tyre", "Wheel with a smooth tyre", slick(), asks=WASKS),
    Shape("slick_old", "Wheel with a smooth tyre, grey rim", slick("greypaint", True), asks=WASKS))
del BOTH, FRONT, rbox, rounded
