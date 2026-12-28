"""The body of the loader with the large cab (task 0891f, round 2): the engine behind the cab under a dark lid, on both sides the slot an arm lies in, one door
across the back between two rows of lamps, a heavy bumper that rises to the back so that the machine can climb. Places: ``roomy_arms.geo``; the tables are read
from the same drawing (metres: x from the front of the track, z from the ground, y from the middle)."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import FRONT, SIDE, TOP, rbox, solid
from ._kit import Bench, Body
from ._skin import pressed, true
from .bodies import SIZES
from .roomy_arms import G, H, Y, geo
from .skid_bodies import tilt
from .skid_runs import belt_line

SIDE_ = [(-1.600, .300, 0), (-1.548, 1.562, .02), (-1.900, 1.512, .3), (-2.110, 1.452, .4), (-2.232, 1.402, .3), (-2.330, 1.386, .08), (-2.395, .578, 0), (-2.395, .300, 0)]      # behind the cab
TAIL = (-2.485, -2.315, .584, 1.372)                                  # the door across the back: x behind, x in front, z below, z above
BUMPER = [(-2.573, .470, .03), (-2.550, .580, .02), (-1.960, .580, .01), (-2.110, .380, .06), (-2.112, .262, .03), (-2.000, .252, .01), (-2.000, .187, .02), (-2.080, .187, .05), (-2.434, .408, .10), (-2.573, .455, .03)]
SLOT, OUT, WIDE = .468, .644, .705                                    # from the middle: the hood's side to an arm, the plate outside the arm, the bumper
IN = .440                                                             # the tub between the tracks


def sill(v, k) -> list:
    """Under the door, front to back: along the track's upper run, or over the wheels."""
    return [(-.246, .675), (-1.317, .953), (-1.565, .953)] if v.run.startswith("skid_track") else [(-.246, .880), (-1.317, .953), (-1.565, .953)]


def turning(v, room) -> "m3.CrossSection":
    """What the tracks or wheels take up from the side, with ``room`` round them."""
    r = v.tyre_r
    if v.run.startswith("skid_track"):
        return cross(belt_line(v.wheelbase, r, .046 + room, pick(110, 50, 16)))
    z = r * .985
    return cross(K.circle(0, z, r + room, pick(110, 50, 16))) + cross(K.circle(-v.wheelbase, z, r + room, pick(110, 50, 16)))


def along(a, b, r) -> np.ndarray:
    """The room a cylinder between two pins takes up from the side, ``r`` round it."""
    a, b = np.array(a), np.array(b)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    return np.array([a - d * r - n * r, b + d * r - n * r, b + d * r + n * r, a - d * r + n * r])


def profile(g, P, n=None):
    P = np.asarray(P, float)
    return rounded(g.M(P), P[:, 2] * g.k, n or pick(8, 3, 1))


def tub(b, v, g):
    """Between the tracks: the sides, nose, floor; under the cab's sides a ledge over each track."""
    k, q = g.k, g.y / Y
    yi = IN * q
    X_ = lambda x: g.S((x, 0))[0]                                     # noqa: E731
    u, zf = v.under, v.floor
    s = g.M(sill(v, k))
    xn, xb = X_(-.268), X_(-1.60)
    lo = rounded([(xn - .12 * k, u), (xn, u + .13 * k), (xn, s[0][1] - .010 * k), *(s - [0, .010 * k])[1:2], (xb, s[1][1] - .010 * k), (xb, u)], [.03, .06, .02, .05, 0, 0], pick(6, 3, 1))
    for e in BOTH:
        b.add(X.slab("BODY SIDE", "body", lo, SIDE, *sorted((e * (yi - .012), e * yi)), pick(.004, 0, 0), seg=1))
    w = 2 * yi - .01
    b.add(rbox("BELLY", "chassis", (xn - .12 * k - xb, w, .012), ((xn - .12 * k + xb) / 2, 0, u + .008), 0, 0), rbox("CAB FLOOR", "chassis", (xn - .03 - xb, w, .010), ((xn - .03 + xb) / 2, 0, zf - .006), 0, 0),
          rbox("BULKHEAD", "chassis", (.012, w, s[1][1] - u - .02), (X_(-1.50), 0, (s[1][1] + u) / 2 - .01), 0, 0))
    t = .010
    b.add(X.slab("FRONT PLATE", "body", rounded([(xn - .125 * k, u + .003), (xn - .004, u + .130 * k), (xn - .004, s[0][1] - .012 * k), (xn - .004 - t, s[0][1] - .012 * k), (xn - .004 - t, u + .134 * k), (xn - .130 * k, u + .012)],
                                                [0, .055, 0, 0, .05, 0], pick(6, 3, 1)), SIDE, -yi + .011, yi - .011, 0))
    # the ledge: a bent plate along the sill, its outer edge turned down
    if K.light():
        return
    yo = .586 * q
    c = np.array([(X_(-.262), s[0][1] - .014 * k), s[1] - [0, .014 * k], (xb, s[1][1] - .014 * k)])
    for e in BOTH:
        for z0, y0, y1 in ((.010, yi - .010, yo), (.060 * k, yo - .010, yo)):
            o = np.concatenate([c, (c - [0, z0])[::-1]])
            b.add(K.sheet("LEDGE", "body", cross(o) - turning(v, .012), SIDE, *sorted((e * y0, e * y1)), 0))
    # tie-down eyes, the step under the door's front, a mat
    for y in (-yi + .10 * k, yi - .10 * k):
        q_ = K._around(X.slab("TIE EYE", "castiron", rounded([(-.034, -.034), (.034, -.034), (.034, .034), (-.034, .034)], .033, pick(7, 4, 1)), FRONT, -.007, .007, 0, holes=[K.circle(0, 0, .016, pick(16, 8, 5))]), 1)
        b.add(X.whole([q_]).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (xn + .020, y, u + .20 * k)))
    b.add(X.slab("FLOOR MAT", "rubber", rounded([(xn - .08, -yi + .05), (X_(-1.45), -yi + .05), (X_(-1.45), yi - .05), (xn - .08, yi - .05)], .03, pick(4, 1, 1)), TOP, zf - .001, zf + .010, 0))


def case(b, v, g):
    """The chain's case in each side, that the hubs come out of."""
    if not X.near() or v.run.startswith("skid_track"):
        return
    r, wb, q = v.tyre_r, v.wheelbase, g.y / Y
    z = r * .985
    h = min(.150 * r / .41, z - v.under - .012)
    yo, yi = v.width / 2 - 1.16 * v.tyre_w - .002, .432 * q
    if yo < yi + .01:
        return
    for s in BOTH:
        b.add(pressed("CHAIN CASE", "body", [(h * 1.05, z - h), (h * 1.05, z + h), (-wb - h * 1.05, z + h), (-wb - h * 1.05, z - h)], h * .93, SIDE, *sorted((s * yi, s * yo)), .012, pick(9, 4, 1), pick(3, 1, 1)))
        if K.close():
            b.add(X.slab("COVER", "blackpaint", K.circle(-wb / 2, z, .055, 30), SIDE, *sorted((s * (yo - .004), s * (yo + .008))), .003))
            for x in np.linspace(-.12, -wb + .12, 9):
                for e in BOTH:
                    b.add(*X.screw((x, s * yo, z + e * (h - .026)), (0, s, 0), .011, "blackpaint", washer=False))


def engine(b, v, g):
    """The engine's room behind the cab with its lid, on both sides the slot for the arm and the plate outside that."""
    k, q = g.k, g.y / Y
    yl, yr = SLOT * q, OUT * q
    P = np.array(SIDE_)
    C, R = g.M(P), P[:, 2] * k
    away = prism(turning(v, .052), SIDE, IN * q, 2) + prism(turning(v, .052), SIDE, -2, -IN * q)
    low = m3.Manifold.cube((4, 4, 2)).translate((-3.5, -2, -2 + .52 * k))
    e = (.0, .055 * k)
    M = X.cushion(C, R, SIDE, -yl, yl, e, pick(8, 6, 1), pick(7, 5, 1))
    # nothing of it in front of the wheels' middle: that is the tub's
    p = true(solid("ENGINE HOOD", "body", M - away - low, 32), X.Curve(C, R, SIDE, -yl, yl, e))
    b.add(p)
    if K.light():
        b.add(*(rbox("SIDE PLATE", "body", (.62 * k, .02, .60 * k), (g.S((-2.08, 0))[0], e_ * (yr - .01), .98 * k), 0, 0) for e_ in BOTH))
        return
    ring = K._ccw(rounded(C, R, 24))
    ring = ring[(ring[:, 1] > C[1:6, 1].min() - .002) & (ring[:, 0] < C[0, 0] - 1e-4)]
    ring = ring[np.argsort(ring[:, 0])]
    top = lambda x: float(np.interp(x, ring[:, 0], ring[:, 1]))       # noqa: E731
    X_ = lambda x: g.S((x, 0))[0]                                     # noqa: E731
    # the lid: dark, over the hood's middle, with the cooler's grille
    xa, xb, ya, yb = X_(-2.270), X_(-1.590), -yl + .110 * k, yl - .110 * k
    xs = np.linspace(xa, xb, pick(26, 9, 2))
    slab_ = prism(cross([(x, top(x) - .01) for x in xs] + [(x, top(x) + .014) for x in xs[::-1]]), SIDE, ya, yb) ^ prism(cross(rounded([(xa, ya), (xb, ya), (xb, yb), (xa, yb)], .05 * k, pick(6, 3, 1))), TOP, 0, 3)
    ga, gb, gy0, gy1 = X_(-2.180), X_(-1.780), ya + .08 * k, yb - .16 * k
    b.add(solid("HOOD LID", "blackpaint", slab_ - prism(cross(rounded([(ga, gy0), (gb, gy0), (gb, gy1), (ga, gy1)], .035 * k, pick(5, 2, 1))), TOP, 0, 3), 32))
    N, mid = pick(15, 7, 2), (gy0 + gy1) / 2
    xs = np.linspace(ga - .01, gb + .01, 7)
    b.add(X.slab("COOLER", "dark", [(x, top(x) + .001) for x in xs] + [(x, top(x) + .003) for x in xs[::-1]], SIDE, gy0 - .005, gy1 + .005, 0))
    for x in np.linspace(ga, gb, N + 2)[1:-1]:
        z, d = top(x), (gb - ga) / N
        b.add(X.slab("GRILLE", "blackpaint", [(x - d * .32, z + .003), (x - d * .32 + .004, z + .003), (x + d * .30, z + .0125), (x + d * .30 - .004, z + .0125)], SIDE, gy0, gy1, 0))
    a = (top(gb) - top(ga)) / (gb - ga)
    b.add(rbox("GRILLE", "blackpaint", (gb - ga, .012, .006), ((ga + gb) / 2, mid, (top(ga) + top(gb)) / 2 + .010), 0, 0).moved(*tilt((ga + gb) / 2, (top(ga) + top(gb)) / 2 + .010, math.atan(a))))
    x, y = X_(-2.090), yb - .075 * k                                  # the exhaust: a black pipe with a bend
    z = top(x)
    b.add(tube("EXHAUST", "blackpaint", K.through([(x, y, z), (x, y, z + .150 * k), (x - .055 * k, y, z + .215 * k)], pick(.012, .03, 1)), .032 * k, pick(24, 9, 4)), *few(tube("EXHAUST", "dark", [(x - .0545 * k, y, z + .2142 * k), (x - .058 * k, y, z + .2180 * k)], .027 * k, 18)))
    b.add(X.turned("HEAT SHIELD", "blackpaint", [(.034 * k, 0), (.058 * k, 0), (.058 * k, .012), (.034 * k, .018)], pick(28, 9, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, y, z + .012)))
    if K.close():
        x, y = X_(-1.680), yb - .075 * k
        b.add(X.turned("FILLER CAP", "plastic", [(0, 0), (.044, 0), (.044, .016), (.038, .022), (0, .022)], 28).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, y, top(x) + .012)))
    # the sides to the arms: plate, the slot's floor, the outer plate with its upper edge falling to the front
    o = profile(g, [(-2.395, .575, 0), (-1.640, .575, .02), (-1.560, .850, .08), (-1.700, .985, .12), (-1.980, 1.100, .20), (-2.140, 1.330, .16), (-2.330, 1.372, .08), (-2.385, 1.300, .02)])
    c = cross(o) - turning(v, .052)
    t = .012 * k
    ring = c.offset(-.003, m3.JoinType.Round, 2.0, 24) - c.offset(-.014 * k, m3.JoinType.Round, 2.0, 24)
    T = (turning(v, .052) - turning(v, .040)) ^ cross(g.M([(-2.40, .575), (-1.45, .575), (-1.45, 1.2), (-2.40, 1.2)])) - cross(g.M(along(G, H, .062)))      # the bent sheet over the wheel, from the tub to that plate
    x0, x1 = X_(-2.36), X_(-2.05)
    for e_ in BOTH:
        Y_ = lambda *w: sorted(e_ * a for a in w)                     # noqa: E731
        b.add(K.sheet("SIDE PLATE", "body", c, SIDE, *Y_(yr - t, yr), pick(.0045, 0, 0), seg=pick(2, 1, 1)))
        b.add(*[K.sheet("SIDE PLATE", "body", a, SIDE, *Y_(yr - .034 * k, yr - t + .002), 0) for a in ring.simplify(.0008).decompose()])
        vent(b, g.M([(-1.970, .800), (-2.270, .640), (-2.270, 1.080), (-1.970, 1.030)]), e_ * yr, e_, k)
        b.add(*[K.sheet("WHEEL ROOM", "body", a, SIDE, *Y_(IN * q - .004, yr - .004), 0) for a in T.simplify(.0008).decompose()])
        b.add(rbox("SLOT FLOOR", "body", (x1 - x0, yr - yl - .01, .010), ((x0 + x1) / 2, e_ * (yl + yr) / 2, .585 * k), 0, 0))
        b.add(*few([K.bolt((x, e_ * yr, z), (0, e_, 0), .010, "blackpaint") for x, z in g.M([(-2.345, .66), (-2.345, 1.17), (-1.70, .905)])]))


def vent(b, P, y, s, k):
    """An opening in a side at ``y`` (looking to ``s``): a frame, dark behind it, slats that lean out."""
    o = rounded(P, .030 * k, pick(6, 2, 1))
    b.add(X.slab("SIDE VENT", "blackpaint", o, SIDE, *sorted((y - s * .004, y + s * .008)), pick(.003, 0, 0), seg=1, holes=[K.grown(o, -.016 * k)]), X.slab("SIDE VENT", "dark", K.grown(o, -.014 * k), SIDE, *sorted((y + s * .0006, y + s * .0014)), 0))
    c = cross(K.grown(o, -.015 * k))
    x0, z0, x1, z1 = c.bounds()
    N = pick(8, 4, 2)
    for i in range(N):
        z = z0 + (z1 - z0) * (i + .5) / N
        h = (z1 - z0) / N
        q = c ^ cross([(x0, z - h * .28), (x1, z - h * .28), (x1, z + h * .22), (x0, z + h * .22)])
        if q.area() > 1e-5:
            b.add(K.sheet("SIDE VENT", "blackpaint", q, SIDE, *sorted((y + s * .001, y + s * .006)), pick(.0015, 0, 0), seg=1))


def tail(b, v, g):
    """The door across the back: round at its ends, a grille of flat bars in it, a dark band with the badge above, upright lamps let in at both ends."""
    k, q = g.k, g.y / Y
    X_ = lambda x: g.S((x, 0))[0]                                     # noqa: E731
    x0, x1, z0, z1, hw = X_(TAIL[0]), X_(TAIL[1]), TAIL[2] * k, TAIL[3] * k, .640 * q
    lean = math.radians(4.4)
    lay = lambda p: p.moved(*tilt(x0, z0, -lean))                     # noqa: E731    it leans forward to the top
    r = .110 * k
    plan = [(x0, -hw), (x0, hw), (x1 + .10 * k, hw), (x1 + .10 * k, -hw)]
    e = (0, .040 * k)
    M = X.cushion(plan, [r, r, 0, 0], TOP, z0, z1, e, pick(10, 7, 1), pick(7, 5, 1))
    C = X.Curve(plan, [r, r, 0, 0], TOP, z0, z1, e)
    a, za, zb = .360 * q, .700 * k, 1.130 * k
    gr = rounded([(-a - .03 * k, za), (a + .03 * k, za), (a, zb), (-a, zb)], .030 * k, pick(6, 3, 1))
    yl, wl, la, lb = hw - .062 * k, .044 * k, .830 * k, 1.170 * k
    cut = m3.Manifold.cube((1, 3, 2)).translate((x1, -1.5, 0))
    M = M - cut
    if X.near():
        M = M - prism(cross(gr), FRONT, x0 - .1, x0 + .060 * k)
        for s in BOTH:
            M = M - prism(cross(rounded([(s * yl - wl, la), (s * yl + 3 * wl, la), (s * yl + 3 * wl, lb), (s * yl - wl, lb)], .022 * k, pick(5, 1, 1))), FRONT, x0 - .1, x0 + .085 * k)
    b.add(lay(true(solid("REAR DOOR", "body", M, 32), C)))
    if not X.near():
        b.add(lay(X.slab("GRILLE", "dark", gr, FRONT, x0 - .003, x0 + .002, 0)))
    else:
        b.add(lay(X.slab("COOLER", "dark", gr, FRONT, x0 + .056 * k, x0 + .060 * k, 0)))
        N = pick(7, 5, 2)
        h = (zb - za) / N
        for i in range(N):
            z = za + h * (i + .5)
            wy = float(np.interp(z, [za, zb], [a + .03 * k, a])) + .001
            b.add(lay(X.slab("GRILLE", "body", rounded([(x0 + .010 * k, z - h * .30), (x0 + .040 * k, z - h * .12), (x0 + .040 * k, z + h * .34), (x0 + .010 * k, z + h * .16)], .004, pick(2, 1, 1)), SIDE, -wy, wy, 0)))
        o = rounded([(-.430 * q, 1.185 * k), (.430 * q, 1.185 * k), (.400 * q, 1.300 * k), (-.400 * q, 1.300 * k)], .020 * k, pick(5, 2, 1))
        b.add(lay(X.slab("NAME PLATE", "blackpaint", o, FRONT, x0 - .004, x0 + .004, pick(.0025, 0, 0), seg=1)))
        n = X.bold("FR", .066 * k)
        if n:
            w = K.against((x0 - .0048, 0, 1.210 * k), (-1, 0, 0))
            m_ = min(p.V[:, 0].min() for p in n) + max(p.V[:, 0].max() for p in n)
            for p in n:
                p.mat = "white"
            b.add(*[lay(p.moved(t=(-m_ / 2, 0, 0)).moved(*w)) for p in n])
        z = .640 * k
        b.add(lay(pressed("LATCH", "blackpaint", [(-.085 * k, z - .030 * k), (.085 * k, z - .030 * k), (.085 * k, z + .030 * k), (-.085 * k, z + .030 * k)], .014 * k, FRONT, x0 - .007, x0 + .010, (.005, 0), pick(5, 2, 1), pick(3, 1, 1))))
        b.add(lay(rbox("DOOR SEAL", "seal", (.018 * k, 2 * hw - .02, z1 - z0 - .06 * k), (x1 + .006 * k, 0, (z0 + z1) / 2 - .02 * k), 0, 0)))
    R, t = tilt(x0, z0, -lean)
    for s in BOTH:
        d = "L" if s > 0 else "R"
        # a dark case that goes round the corner; the glasses stand in it one above the other
        o = rounded([(x0 + .012 * k, s * (yl - wl + .004)), (x0 + .012 * k, s * (yl + .1 * wl)), (x0 + .080 * k, s * (hw - .004)), (x0 + .083 * k, s * (hw - .004)), (x0 + .083 * k, s * (yl - wl + .004))], [.006, .05 * k, .01, 0, 0], pick(6, 2, 1))
        b.add(lay(X.slab("REAR LAMP", "blackpaint", o, TOP, la + .003, lb - .003, 0)))
        h = (lb - la - .02 * k) / 3
        for i, (nm, fn, m) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
            at = np.array([x0 + .008 * k, s * (yl - .42 * wl), la + .01 * k + h * (i + .5)])
            b.lamp("REAR LAMP", f"{nm}.{d}", fn, (.012, 1.02 * wl, h * .84), tuple(np.asarray(R) @ at + t), tuple(np.asarray(R) @ (-1.0, 0, 0)), .006 * k, m, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def bumper(b, v, g):
    k, q = g.k, g.y / Y
    P = np.array(BUMPER)
    C = g.M(P)
    hw = WIDE * q
    x0, x1 = C[:, 0].min(), g.S((-1.90, 0))[0]
    r = .170 * k
    M = X.cushion([(x0, -hw), (x0, hw), (x1, hw), (x1, -hw)], [r, r, 0, 0], TOP, .10 * k, .580 * k, (0, .016 * k), pick(12, 8, 1), pick(4, 3, 1)) ^ prism(cross(rounded(C, P[:, 2] * k, pick(6, 2, 1))), SIDE, -hw - .1, hw + .1)
    M = M - prism(turning(v, .050), SIDE, IN * q, 2) - prism(turning(v, .050), SIDE, -2, -IN * q)
    if X.near():
        for s in BOTH:                                                # the eyes to tie it down with: a deep hole with a collar
            x, z = g.S((-2.270, .470))
            M = M - prism(cross(K.circle(x, z, .034 * k, pick(28, 10, 6))), SIDE, *sorted((s * (hw - .12 * k), s * (hw + .1))))
            b.add(X.turned("TIE EYE", "blackpaint", [(.026 * k, -.10 * k), (.0345 * k, -.10 * k), (.0345 * k, .004), (.026 * k, .004)], pick(28, 10, 6)).moved(np.diag([1.0, s, s * 1.0]), (x, s * hw, z)))
        M = M - prism(cross(rounded([(-.10 * k, .425 * k), (.10 * k, .425 * k), (.10 * k, .520 * k), (-.10 * k, .520 * k)], .015, pick(4, 1, 1))), FRONT, x0 - .1, x0 + .10 * k)
    C_ = X.Curve([(x0, -hw), (x0, hw), (x1, hw), (x1, -hw)], [r, r, 0, 0], TOP, .10 * k, .580 * k, (0, .016 * k))
    b.add(true(solid("BUMPER", "body", M, 32), C_))
    if X.near():
        b.add(tube("TOW PIN", "steel", [(x0 + .040 * k, 0, .415 * k), (x0 + .040 * k, 0, .560 * k)], .013 * k, pick(14, 7, 4)), rbox("TOW PIN HOLE", "dark", (.004, .198 * k, .093 * k), (x0 + .098 * k, 0, .4725 * k), 0, 0))


@drawn
def body(v):
    b, g = Bench(v), geo(v)
    k, q = g.k, g.y / Y
    tub(b, v, g)
    case(b, v, g)
    engine(b, v, g)
    tail(b, v, g)
    bumper(b, v, g)
    X_ = lambda x: g.S((x, 0))[0]                                     # noqa: E731
    b.boxes = [((X_(-1.55) - X_(-2.50), 1.24 * q, 1.0 * k), ((X_(-1.55) + X_(-2.50)) / 2, 0, .92 * k)), ((X_(-.27) - X_(-1.55), 2 * IN * q, .45 * k), ((X_(-.27) + X_(-1.55)) / 2, 0, .48 * k))]
    return b.done()


MODULES = (Body("roomy", "Rounded, a slot for each arm", body, weight=1, asks=(*SIZES, "lifts", "top", "run")),)
