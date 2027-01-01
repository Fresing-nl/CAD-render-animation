"""Crawler tracks of bulldozers, pavers, trench cutters and drill rigs (task 0891g): a chain of real links hung over carrier rollers, the frame between.

After 0908b's excavator tracks (its branch ``claude/awesome-euler-96bbmz``), with other shoes: one high rib that bites (bulldozer), three low ribs (rigs), rubber pads
(paver). The chain is the ``Run``; what stands still (``frames``) is drawn by the machine's body or a ``Shape`` of its own.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, tube
from ..kit import FRONT, SIDE, Model, rbox, rounded
from ._kit import Run

HALF = .052                                                           # half a link's height, for a wheel of 0.40 m


@dataclass(frozen=True)
class Look:
    shoe: str = "one"                                                 # one, three, pad
    pitch: float = .180
    carry: tuple = (.34, .66)                                         # the rollers that carry the chain, as a share of the way back
    up: float = .0                                                    # how far the chain is lifted over them
    frame: str = "chassis"
    tip: float = .118                                                 # from the pins out to the ribs' tips
    guard: bool = True                                                # plates that keep the chain on its rollers


DOZER = Look(frame="body")
RIG = Look("three", .200, (.30, .50, .70), tip=.092)
PAVER = Look("pad", .150, (.5,), tip=.112, frame="body")


def size(v) -> tuple:
    """(length between the wheels, wheel radius outside, shoe, middle of a track, scale)"""
    return v.wheelbase, v.tyre_r, v.tyre_w, (v.width - v.tyre_w) / 2, v.tyre_r / .40


def way(L, r, k, q) -> np.ndarray:
    """The line through the chain's pins, closed, in x – z; it hangs a little between its rollers."""
    R = r - q.tip * k
    up = r + R + q.up * k
    a = np.radians(np.linspace(-90, 88, 40))
    front = np.stack([R * np.cos(a), r + R * np.sin(a)], 1)
    a = np.radians(np.linspace(92, 270, 40))
    back = np.stack([-L + R * np.cos(a), r + R * np.sin(a)], 1)
    stops, run = [front[-1], *((-L * c, up) for c in q.carry), back[0]], []
    for (x0, z0), (x1, z1) in zip(stops, stops[1:]):
        t = np.linspace(0, 1, 24)[1:-1]
        run += [(x0 + (x1 - x0) * f, z0 + (z1 - z0) * f - .020 * k * 4 * f * (1 - f) * min(1.6, (abs(x1 - x0) / (1.3 * k)) ** 2)) for f in t] + [(x1, z1)]
    low = np.stack([np.linspace(-L, 0, 40)[1:-1], np.full(38, r - R)], 1)
    return np.concatenate([front, run, back[1:], low])


def pins(L, r, k, q) -> tuple:
    P = way(L, r, k, q)
    P = np.vstack([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = int(round(d[-1] / (q.pitch * k)))
    s = (np.arange(n) + .5) * d[-1] / n
    return np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], 1), d[-1] / n


def shoe(p, w, k, q) -> list:
    """One shoe over the link from a pin at 0 to the next at (``p``, 0), z outwards."""
    z0, z1 = .046 * k, .058 * k
    a, e, top, c = -.014 * k, p + .003 * k, q.tip * k, p / 2
    close = K.close()
    if q.shoe == "pad":
        out = [X.slab("TRACK SHOE", "castiron", [(a, z0), (e - .010 * k, z0), (e - .010 * k, z1), (a, z1)], SIDE, -w / 2, w / 2, 0),
               X.slab("TRACK PAD", "solid_rubber", [(.006 * k, z1), (p - .016 * k, z1), (p - .024 * k, top), (.014 * k, top)], SIDE, -w / 2 + .004, w / 2 - .004, pick(.005, 0, 0), seg=1)]
        return out
    if q.shoe == "one":                                               # one high rib at its front edge, its tip worn bright
        o = [(a, z0), (e, z0), (e, z1), (a + .046 * k, z1), (a + .034 * k, z1 + .010 * k), (a + .026 * k, top), (a + .008 * k, top), (a, z1)] if close else [(a, z0), (e, z0), (e, z1), (a + .040 * k, z1), (a + .024 * k, top), (a + .006 * k, top)]
    else:
        g = top - z1
        rib = lambda x: [(x + .015 * k, z1), (x + .008 * k, z1 + g), (x - .008 * k, z1 + g), (x - .015 * k, z1)]          # noqa: E731
        o = [(a, z0), (e, z0), *rib(e - .018 * k), *rib(c), *rib(a + .024 * k), (a, z1)] if close else [(a, z0), (e, z0), (e, z1), (c + .018 * k, z1), (c, z1 + g), (c - .018 * k, z1), (a + .030 * k, z1), (a + .012 * k, z1 + g)]
    out = [X.slab("TRACK SHOE", "castiron", o, SIDE, -w / 2, w / 2, 0)]
    if close:
        for x in (c - .012 * k, c + .052 * k) if q.shoe == "one" else (c - .034 * k, c + .040 * k):
            for y in (-.085 * k, .085 * k):
                out += X.screw((x, y, z1), (0, 0, 1), .0150 * k, "castiron", washer=False)
    return out


def link(p, k) -> list:
    out, h, n = [], HALF * k, pick(3, 1, 1)
    for q in BOTH:
        a = K.arc(0, 0, .034 * k, 90, 270, n)
        o = np.concatenate([a, [(.03 * k, -h), (p - .035 * k, -h), (p - .012 * k, -h * .8)], K.arc(p, 0, .031 * k, -90, 90, n), [(p - .012 * k, h * .85), (p - .03 * k, h * .92), (.03 * k, h * .92)]]) if K.close() else [(-.03 * k, -.03 * k), (.03 * k, -h), (p - .03 * k, -h), (p + .03 * k, -.02 * k), (p, h * .9), (0, h * .9)]
        out.append(X.slab("TRACK LINK", "chain", o, SIDE, *sorted((q * .070 * k, q * .106 * k)), 0))
    return out + [tube("TRACK BUSH", "worn", [(0, -.110 * k, 0), (0, .110 * k, 0)], .024 * k, pick(7, 4, 3))]


def chain(q):
    @drawn
    def make(v):
        L, r, w, y, k = size(v)
        if not X.near():
            P = way(L, r, k, q)
            d = [*range(0, 40, 8), *(40 + 23 * i + 22 for i in range(len(q.carry))), *range(len(P) - 78, len(P), 8)]
            o, c = P[d], np.array([-L / 2, r])
            u = o - [np.clip(o[:, 0], -L, 0).mean(), r]
            u = np.stack([o[:, 0] - np.clip(o[:, 0], -L, 0), o[:, 1] - r], 1)
            u /= np.maximum(np.linalg.norm(u, axis=1), 1e-6)[:, None]
            del c
            out = [X.slab("TRACK", "castiron", o + u * q.tip * k * .8, SIDE, y - w / 2, y + w / 2, 0, holes=[o - u * .05 * k])]
            return Model(out + [p.mirrored() for p in out])
        P, p = pins(L, r, k, q)
        one, out = [*shoe(p, w, k, q), *link(p, k)], []
        for a, b in zip(P, np.roll(P, -1, 0)):
            u = (b - a) / np.linalg.norm(b - a)
            R = np.array([[u[0], 0, u[1]], [0, -1.0, 0], [u[1], 0, -u[0]]])
            out += [m.moved(R, (a[0], y, a[1])) for m in one]
        m = Model(out + [m.mirrored() for m in out])
        m.boxes = [((L + 1.6 * r, w, 1.9 * r), (-L / 2, s * y, r)) for s in BOTH]
        return m
    return make


def roller(name, x, y, z, r, half, k, flange=1.28, mat="chain") -> list:
    f = r * flange
    if not K.close():
        return [X.turned(name, mat, [(0, -half), (f, -half), (f, -half + .026 * k), (r, -half + .03 * k), (r, half - .03 * k), (f, half - .026 * k), (f, half), (0, half)], 9).moved(t=(x, y, z))]
    q = [(0, -half), (.40 * r, -half), (.55 * r, -half + .010 * k), (f, -half + .012 * k), (f, -half + .026 * k), (r, -half + .032 * k), (r, -half + .078 * k), (.70 * r, -half + .085 * k)]
    return [X.turned(name, mat, q + [(a, -b) for a, b in q[::-1]], 12).moved(t=(x, y, z))]


def frames(v, q, step=()) -> list:
    """Both tracks' frames with sprocket, idler, rollers and guards. ``step`` = [(x0, x1), …] of the steps on their outside."""
    L, r, w, y, k = size(v)
    mat, dark = q.frame, "castiron"
    lo, half = q.tip * k + HALF * k + .150 * k, min(.165 * k, w * .42)
    hi = max(lo + .14 * k, 2 * r - (q.tip + HALF) * k - .15 * k)
    a, b = -L + .42 * k, -.36 * k
    if not X.near():
        one = [X.slab("TRACK FRAME", mat, [(-L - .1 * k, lo - .02), (.1 * k, lo - .02), (.1 * k, hi), (-L - .1 * k, hi)], SIDE, y - half, y + half, 0)]
        return one + [p.mirrored() for p in one]
    s = [(-half, lo), (half, lo), (half, hi - .5 * (hi - lo) * .6), (.05 * k, hi), (-.05 * k, hi), (-half, hi - .5 * (hi - lo) * .6)]
    one = [X.slab("TRACK FRAME", mat, rounded(np.array(s), .014 * k, pick(3, 1, 1)), FRONT, a, b, pick(.004, 0, 0), seg=1).moved(t=(0, y, 0))]
    # ---- the idler in its yoke
    ro, hub = r - q.tip * k - HALF * k, .115 * k
    prof = [(0, -.075 * k), (hub * .75, -.075 * k), (hub, -.066 * k), (hub * 1.06, -.040 * k), (ro - .050 * k, -.034 * k), (ro - .034 * k, -.068 * k), (ro, -.068 * k), (ro, -.046 * k), (ro + .020 * k, -.040 * k)] if K.close() else [(0, -.07 * k), (hub, -.07 * k), (hub, -.036 * k), (ro - .05 * k, -.036 * k), (ro, -.068 * k)]
    one.append(X.turned("IDLER", dark, prof + [(c, -d) for c, d in prof[::-1]], pick(28, 18, 8)).moved(t=(0, y, r)))
    for s_ in BOTH if K.close() else (1,):
        yo = y + s_ * .140 * k
        o = rounded([(b - .02, lo), (b + .06 * k, r - .30 * k), (-.03 * k, r - .30 * k), (.115 * k, r - .16 * k), (.140 * k, r - .06 * k), (.140 * k, r + .10 * k), (.10 * k, r + .15 * k), (b - .02, min(hi - .02 * k, r + .17 * k))], [0, .03 * k, .06 * k, .05 * k, .04 * k, .04 * k, .04 * k, 0], pick(4, 2, 1))
        one.append(X.slab("IDLER GUARD", mat, o, SIDE, *sorted((yo, yo + s_ * .016 * k)), pick(.003, 0, 0), seg=1))
        e = [(0, 0), (.072 * k, 0), (.072 * k, .014 * k), (.064 * k, .020 * k), (0, .020 * k)]
        one += few(X.turned("IDLER HUB", mat, e if s_ > 0 else [(c, -d) for c, d in e[::-1]], 20).moved(t=(0, yo + s_ * .016 * k, r)))
        for t in (30, 150, 270) if s_ > 0 and K.close() else ():
            one += X.screw((.048 * k * math.cos(math.radians(t)), yo + .036 * k, r + .048 * k * math.sin(math.radians(t))), (0, 1, 0), .014 * k, "zinc", washer=False)
    one.append(rbox("IDLER YOKE", mat, (.36 * k + .02, .27 * k, .13 * k), (b - .02 * k + .02, y, r + .02 * k), 0, 0))
    # ---- the rollers it stands on, the guard that keeps the chain in
    zr, n = q.tip * k + HALF * k + .073 * k, max(4, round((L - .78 * k) / (.42 * k)) + 1)
    X_ = np.linspace(-.47 * k, -L + .47 * k, n)
    for x in X_:
        one += roller("TRACK ROLLER", x, y, zr, .073 * k, .125 * k, k)
        for s_ in BOTH if K.close() else ():
            c = rounded([(x - .062 * k, lo + .002), (x - .062 * k, lo - .020 * k), (x - .036 * k, zr - .030 * k), (x + .036 * k, zr - .030 * k), (x + .062 * k, lo - .020 * k), (x + .062 * k, lo + .002)], [0, .008 * k, .028 * k, .028 * k, .008 * k, 0], 2)
            one.append(X.slab("ROLLER COLLAR", mat, c, SIDE, *sorted((y + s_ * .126 * k, y + s_ * .160 * k)), 0))
    if q.guard:
        yo = y + .176 * k
        o = rounded([(X_[0] + .06 * k, lo + .004), (X_[0] + .02 * k, zr - .055 * k), (X_[-1] - .02 * k, zr - .055 * k), (X_[-1] - .06 * k, lo + .004)], [0, .05 * k, .05 * k, 0], pick(4, 2, 1))
        holes = []
        if q is DOZER and v.full:
            for x in X_:
                holes.append(K.circle(x,zr,.042*k,24))
                one.append(tube("ROLLER HUB", "castiron", [(x,y+.12*k,zr),(x,yo+.015*k,zr)],.034*k,20))
                one += X.screw((x,yo+.015*k,zr),(0,1,0),.018*k)
        one.append(X.slab("CHAIN GUARD", mat, o, SIDE, yo, yo + .016 * k, pick(.003, 0, 0), seg=1, holes=holes))
        for x in X_:
            one.append(rbox("CHAIN GUARD", mat, (.07 * k, .05 * k, .035 * k), (x, y + .158 * k, lo - .012 * k), 0, 0))
            one += few(X.screw((x, yo + .016 * k, lo - .030 * k), (0, 1, 0), .018 * k, "castiron"))
    # ---- the rollers that carry it
    for f in q.carry:
        zc = r + (r - q.tip * k) + q.up * k - HALF * k - .055 * k
        one += roller("CARRIER ROLLER", -L * f, y, zc, .055 * k, .125 * k, k, 1.34)
        one.append(X.slab("ROLLER BRACKET", mat, rounded([(-L * f - .12 * k, hi - .05 * k), (-L * f - .05 * k, zc + .045 * k), (-L * f + .05 * k, zc + .045 * k), (-L * f + .12 * k, hi - .05 * k)], .03 * k, pick(3, 1, 1)), SIDE, y - .165 * k, y - .135 * k, 0))
        one.append(tube("ROLLER SHAFT", dark, [(-L * f, y - .16 * k, zc), (-L * f, y + .02 * k, zc)], .028 * k, pick(10, 5, 4)))
    # ---- the sprocket: its teeth between the chain's bushes, the case with the gears outside
    P, p = pins(L, r, k, q)
    R = r - q.tip * k
    on = [c for c in P if c[0] < -L - .02 * k]
    mid = min(on, key=lambda c: abs(c[1] - r))
    m = max(11, round(2 * math.pi * R / p))
    turn, step_ = math.atan2(mid[1] - r, mid[0] + L), 2 * math.pi / m
    o = []
    for i in range(m):
        for d, c in ((-.50, R - .026 * k), (-.30, R - .024 * k), (-.13, R + .020 * k), (0, R + .026 * k), (.13, R + .020 * k), (.30, R - .024 * k)) if K.close() else ((-.5, R - .026 * k), (0, R + .024 * k)):
            t = turn + (i + .5 + d) * step_
            o.append((c * math.cos(t) - L, r + c * math.sin(t)))
    one.append(X.slab("SPROCKET", "chain", o, SIDE, y - .030 * k, y + .030 * k, 0))
    case = [(0, .02), (.225, .02), (.225, .062), (.196, .068), (.190, .118), (.178, .132), (.146, .140), (.140, .172), (.130, .180), (0, .180)]
    one.append(X.turned("TRACK DRIVE", mat, [(c * k, d * k) for c, d in (case if K.close() else [case[i] for i in (0, 1, 2, 3, 5, 8, 9)])], pick(36, 14, 6)).moved(t=(-L, y, r)))
    for i in range(12):
        t = i * math.pi / 6
        one += few(X.screw((-L + .210 * k * math.cos(t), y + .062 * k, r + .210 * k * math.sin(t)), (0, 1, 0), .016 * k, "castiron", washer=False))
    one.append(X.turned("TRACK MOTOR", mat, [(0, -.30 * k), (.13 * k, -.30 * k), (.15 * k, -.28 * k), (.15 * k, -.034 * k), (0, -.034 * k)], pick(24, 10, 6)).moved(t=(-L, y, r)))
    if q is DOZER and v.full:
        rim = rounded([(-L-.204*k,r-.203*k),(-L+.14*k,r-.203*k),(a+.02,lo+.01),
                       (a+.02,hi-.02),(-L+.14*k,r+.203*k),(-L-.204*k,r+.203*k)],.055*k,6)
        one.append(X.slab("DRIVE PLATE", mat, rim, SIDE, y-.15*k,y-.11*k,.006,
                          holes=[K.circle(-L,r,.153*k,36)]))
        for i in range(8):
            t = math.pi*i/4
            one += X.screw((-L+.179*k*math.cos(t), y-.15*k,r+.179*k*math.sin(t)),(0,-1,0),.014*k)
    else:
        one.append(X.slab("DRIVE PLATE", mat, rounded([(a + .02, lo + .01), (-L - .05 * k, r - .20 * k), (-L - .16 * k, r), (-L - .05 * k, r + .20 * k), (a + .02, hi - .02)], [0, .08 * k, .12 * k, .08 * k, 0], pick(6, 2, 1)), SIDE, y - .150 * k, y - .110 * k, 0))
    for x0, x1 in step:
        one.append(rbox("STEP", mat, (x1 - x0, .102 * k, .012 * k), ((x0 + x1) / 2, y + half + .047 * k, (lo + hi) / 2), 0, 0))
        one += few(*(rbox("STEP", mat, (.012 * k, .098 * k, .050 * k), (x, y + half + .047 * k, (lo + hi) / 2), 0, 0) for x in (x0 + .006 * k, x1 - .006 * k)))
    return one + [p.mirrored() for p in one]


ASKS = ("wheelbase", "width", "tyre_r", "tyre_w")
MODULES = (
    Run("dozer_tracks", "Tracks, one high rib a shoe", chain(DOZER), weight=4, asks=ASKS, tracks=True, steers=("skid",)), Run("rig_tracks", "Tracks, three low ribs a shoe", chain(RIG), weight=4, asks=ASKS, tracks=True, steers=("skid",)),
    Run("paver_tracks", "Tracks with rubber pads", chain(PAVER), weight=4, asks=ASKS, tracks=True, steers=("skid",)))
