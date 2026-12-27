"""The body of a loader on steel tracks (task 0891f, round 2): a narrow hull between the tracks, a slanted nose between the arms, tool boxes beside the cab, the
engine behind under a hood that falls to both sides, its underside cut up to the back. Places: ``crawler_arms.geo``; metres from the drawing of a 22 t one."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import FRONT, SIDE, TOP, rbox, solid
from ._kit import Bench, Body
from ._skin import pressed, true
from .bodies import SIZES
from .crawler_arms import geo

NOSE = [(-.150, .560, .12), (-.110, 1.180, .10), (-.200, 1.330, .10), (-.520, 1.570, .20), (-.860, 1.740, .15), (-.930, 1.930, .04), (-1.370, 1.930, .02), (-1.370, .500, 0), (-.330, .500, .15)]
HULL = [(-1.300, .490, 0), (-1.300, 1.330, 0), (-3.340, 1.330, 0), (-3.340, .455, .06), (-3.260, .430, .05), (-3.050, .490, .1)]
ENGINE = [(-2.150, 1.320, 0), (-2.150, 2.080, .03), (-2.900, 2.250, .10), (-3.150, 2.460, .08), (-3.320, 2.430, .10), (-4.130, 2.320, .30), (-4.245, 2.265, .05), (-4.250, 2.030, .30), (-4.310, 1.300, .05), (-4.310, 1.020, .06), (-3.480, .545, .05), (-3.260, .440, .04), (-3.180, .600, .02), (-3.180, 1.320, 0)]
TOPS = [(-.630, .3, 0), (-.640, 1.060, .10), (-.850, 1.300, .06), (-.850, 2.170, .10), (-.520, 2.460, .16), (-.300, 2.520, .4), (.300, 2.520, .4), (.520, 2.460, .16), (.850, 2.170, .10), (.850, 1.300, .06), (.640, 1.060, .10), (.630, .3, 0)]
PLAN = [(-2.10, .850, 0), (-3.920, .850, .10), (-4.330, .660, .10), (-4.330, -.660, .10), (-3.920, -.850, .10), (-2.10, -.850, 0)]
VENT = [(-3.385, 2.090, .06), (-3.900, 2.050, .06), (-3.820, 1.560, .06), (-3.385, 1.560, .06)]
LEDGE = [(-1.335, 1.310, .02), (-1.335, 1.650, .03), (-3.180, 1.650, .03), (-3.340, 1.500, .06), (-3.340, 1.310, .02)]


@drawn
def body(v):
    b, g = Bench(v), geo(v)
    k = g.k
    n = pick(8, 3, 1)
    L = lambda P: rounded(g.M(P), np.asarray(P, float)[:, 2] * k, n)  # noqa: E731
    X_ = lambda x: g.S((x, 0))[0]                                     # noqa: E731
    # the nose between the arms, the hull between the tracks
    w = min(.330 * k, v.arm_wide / 2 - .090 * k)                      # clear of the cylinders, also on a machine made narrower
    b.add(pressed("NOSE", "body", g.M(NOSE), np.array(NOSE)[:, 2] * k, SIDE, -w, w, (.030 * k, .030 * k), n, pick(4, 1, 1)))
    b.add(X.slab("HULL", "body", L(HULL), SIDE, -.590 * k, .590 * k, pick(.010, 0, 0), seg=1))
    b.add(rbox("PLATFORM", "body", (1.0 * k, 1.17 * k, .335 * k), (X_(-1.80), 0, 1.4875 * k), 0, 0))
    if X.near():
        for z in (.86, 1.44):                                         # covers in the nose
            xx = float(np.interp(z, [.56, 1.18], [-.150, -.110])) if z < 1.2 else -.340
            if z < 1.2:
                b.add(pressed("NOSE COVER", "body", [(-.20 * k, .66 * k), (.20 * k, .66 * k), (.20 * k, 1.06 * k), (-.20 * k, 1.06 * k)], .05 * k, FRONT, X_(xx) - .02, X_(xx) + .014, (0, .006), pick(6, 2, 1), pick(2, 1, 1)))
        b.add(*few([X.screw((X_(-.115) + .012, y * k, z * k), (1, 0, 0), .020, "zinc", washer=False) for y in (-.17, .17) for z in (.69, 1.03)]))
    engine(b, v, g, L)
    boxes(b, v, g, L)
    rear(b, v, g)
    b.boxes = [((X_(-2.15) - X_(-4.25), 1.66 * k, 1.75 * k), ((X_(-2.15) + X_(-4.25)) / 2, 0, 1.40 * k)), ((X_(-.2) - X_(-2.15), 1.1 * k, 1.1 * k), ((X_(-.2) + X_(-2.15)) / 2, 0, 1.10 * k))]
    return b.done()


def engine(b, v, g, L):
    k = g.k
    S = np.array(ENGINE)
    hw = .85 * k
    C, R = g.M(S), S[:, 2] * k
    e = .022 * k
    M = X.cushion(C, R, SIDE, -hw, hw, e, pick(8, 6, 1), pick(4, 3, 1))
    T = np.array(TOPS)
    M = M ^ prism(cross(rounded(T[:, :2] * k, T[:, 2] * k, pick(9, 3, 1))), FRONT, g.S((-4.6, 0))[0], g.S((-1, 0))[0])
    P = np.array(PLAN)
    M = M ^ prism(cross(rounded(np.stack([g.M(np.stack([P[:, 0], 0 * P[:, 0]], 1))[:, 0], P[:, 1] * k], 1), P[:, 2] * k, pick(7, 2, 1))), TOP, 0, 4)
    away = []
    if X.near():
        for s in BOTH:                                                # the lines where its doors begin
            for x in (-2.905, -3.325, -4.02):
                a, c = sorted((s * (hw - .008), s * (hw + .1)))
                away.append(prism(cross([(g.S((x, 0))[0] - .004, 1.665 * k), (g.S((x, 0))[0] + .004, 1.665 * k), (g.S((x, 0))[0] + .004, 2.6), (g.S((x, 0))[0] - .004, 2.6)]), SIDE, a, c))
        for q in away:
            M = M - q
        x0, x1 = g.S((-4.05, 0))[0], g.S((-3.36, 0))[0]               # the hood's grille lies in an opening
        M = M - prism(cross(rounded([(x0, -.32 * k), (x1, -.32 * k), (x1, .32 * k), (x0, .32 * k)], .04 * k, pick(5, 1, 1))), TOP, 2.27 * k, 4)
    b.add(true(solid("ENGINE HOOD", "body", M, 32), X.Curve(C, R, SIDE, -hw, hw, e)))
    if not X.near():
        for s in BOTH:
            b.add(X.slab("SIDE VENT", "dark", L(VENT), SIDE, *sorted((s * (hw + .001), s * (hw + .004))), 0))
        return
    x0, x1 = g.S((-4.05, 0))[0], g.S((-3.36, 0))[0]
    b.add(rbox("COOLER", "dark", (x1 - x0, .64 * k, .004), ((x0 + x1) / 2, 0, 2.273 * k), 0, 0))
    N = pick(13, 6, 2)
    for x in np.linspace(x0, x1, N + 2)[1:-1]:
        d = (x1 - x0) / N
        z = float(np.interp((x - g.S((0, 0))[0]) / k, [-4.13, -3.32], [2.32, 2.43])) * k - .020
        b.add(X.slab("GRILLE", "blackpaint", [(x - d * .42, z - .020), (x - d * .42 + .004, z - .024), (x + d * .30, z + .006), (x + d * .30 - .004, z + .010)], SIDE, -.32 * k, .32 * k, 0))
    line = lambda x, down: (x, float(np.interp((x - g.S((0, 0))[0]) / k, [-4.13, -3.32], [2.32, 2.43])) * k - down)      # noqa: E731
    for y in (-.107, .107):                                           # two bars that hold the slats
        b.add(X.slab("GRILLE", "blackpaint", [line(x0, .034), line(x1, .034), line(x1, .006), line(x0, .006)], SIDE, y * k - .006, y * k + .006, 0))
    for s in BOTH:
        vent(b, L(VENT), s * hw, s, k)
        # the dark field with the machine's name
        o = L([(-2.340, 1.850, .02), (-2.340, 2.010, .02), (-2.850, 2.010, .02), (-2.810, 1.850, .02)])
        b.add(X.slab("NAME PLATE", "blackpaint", o, SIDE, *sorted((s * (hw - .002), s * (hw + .003))), 0))
        q = X.badge(f"FR L{v.klass.replace('_', '')}", *sorted((g.S((-2.80, 0))[0], g.S((-2.40, 0))[0])), 1.880 * k, 1.985 * k, s * (hw + .0042), s)
        for p in q:
            p.mat = "white"
        b.add(*q)
        for x, z in ((-2.990, 1.86), (-3.95, 1.75)):                  # locks
            x, z = g.S((x, z))
            b.add(X.slab("LATCH", "blackpaint", rounded([(x - .035, z - .035), (x + .035, z - .035), (x + .035, z + .035), (x - .035, z + .035)], .010, pick(3, 1, 1)), SIDE, *sorted((s * (hw - .002), s * (hw + .007))), pick(.002, 0, 0), seg=1))
        b.add(*few([X.hinge((g.S((-3.335, 0))[0], s * hw, z * k), (0, 0, 1), (0, s, 0), .11, .011, .034) for z in (1.75, 2.02)]))
    # the exhaust, cut off slantwise, and the air filter's cap in front of it
    x, z = g.S((-3.250, 2.440))
    b.add(tube("EXHAUST", "blackpaint", K.through([(x, .44 * k, z - .06), (x, .44 * k, z + .12 * k), (x - .10 * k, .44 * k, z + .245 * k)], pick(.02, .05, 1)), .058 * k, pick(28, 10, 5)), *few(tube("EXHAUST", "dark", [(x - .0985 * k, .44 * k, z + .2432 * k), (x - .1010 * k, .44 * k, z + .2462 * k)], .050 * k, 22)))
    b.add(X.turned("AIR INLET", "plastic", [(0, 0), (.075 * k, 0), (.075 * k, .045), (.115 * k, .060), (.115 * k, .150 * k), (.105 * k, .175 * k), (0, .180 * k)], pick(32, 12, 6)).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, -.42 * k, z - .02)))
    # a rail along the hood on each side
    for s in BOTH:
        P = [(-3.40, .600, 2.36), (-3.41, .615, 2.475), (-4.00, .615, 2.400), (-4.01, .600, 2.28)]
        b.add(tube("HAND RAIL", "blackpaint", K.through([(g.S((a, 0))[0], s * c * k, d * k) for a, c, d in P], pick(.03, .08, 1)), .015, pick(12, 6, 3)))


def vent(b, o, y, s, k):
    """An opening with a wire mesh in it: the frame, dark behind, bars both ways."""
    b.add(X.slab("SIDE VENT", "blackpaint", o, SIDE, *sorted((y - s * .004, y + s * .010)), pick(.004, 0, 0), seg=1, holes=[K.grown(o, -.026 * k)]), X.slab("SIDE VENT", "dark", K.grown(o, -.022 * k), SIDE, *sorted((y + s * .0006, y + s * .0014)), 0))
    c = cross(K.grown(o, -.024 * k))
    x0, z0, x1, z1 = c.bounds()
    step = pick(.030, .075, .3) * k
    for i in range(int((x1 - x0 + z1 - z0) / step)):
        for q in BOTH:                                                # slanted, crossing
            a = (x0 if q > 0 else x1) + q * (i * step - (z1 - z0))
            h = q * (z1 - z0)
            w = pick(.0035, .010, .02) * k
            f = c ^ cross(K._ccw(np.array([(a - w, z0), (a + w, z0), (a + h + w, z1), (a + h - w, z1)])))
            if f.area() > 1e-5:
                b.add(*[K.sheet("SIDE VENT", "blackpaint", p, SIDE, *sorted((y + s * .0014, y + s * (.004 if q > 0 else .0048))), 0) for p in f.decompose()])


def boxes(b, v, g, L):
    """Beside the cab on both sides: tool boxes one steps on, with doors, locks and a rough step."""
    k = g.k
    for s in BOTH:
        y0, y1 = .580 * k, .985 * k
        P = np.array(LEDGE)
        a, c = sorted((s * y0, s * y1))
        b.add(pressed("TOOL BOX", "body", g.M(P), P[:, 2] * k, SIDE, a, c, (0, .020 * k) if s > 0 else (.020 * k, 0), pick(5, 2, 1), pick(4, 1, 1)))
        if not X.near():
            continue
        for x0, x1 in ((-1.400, -1.745), (-1.790, -2.130), (-2.190, -3.140)):
            o = rounded(g.M([(x0, 1.350), (x1, 1.350), (x1, 1.605), (x0, 1.605)]), .025 * k, pick(4, 1, 1))
            b.add(X.slab("BOX DOOR", "body", o, SIDE, *sorted((s * (y1 - .002), s * (y1 + .007))), pick(.004, 0, 0), seg=1))
            x, z = g.S(((x0 + x1) / 2, 1.520))
            b.add(*few(X.slab("LATCH", "blackpaint", rounded([(x - .035, z - .030), (x + .035, z - .030), (x + .035, z + .030), (x - .035, z + .030)], .008, 3), SIDE, *sorted((s * (y1 + .005), s * (y1 + .012))), .002, seg=1)))
        # where one steps: a rough plate on top before the door
        x0, x1 = g.S((-1.37, 0))[0], g.S((-2.12, 0))[0]
        b.add(rbox("STEP", "blackpaint", (x0 - x1, .150 * k, .012), ((x0 + x1) / 2, s * .895 * k, 1.654 * k), 0, 0))
        if K.close():
            for i in range(18):
                for j in range(3):
                    b.add(X.slab("STEP TREAD", "greypaint", K.circle(0, 0, .009, 6), np.eye(3), 0, .004, 0).moved(t=(x1 + (x0 - x1) * (i + .5) / 18, s * (.845 + .05 * j) * k, 1.654 * k + .006)))
        x = g.S((-1.52, 0))[0]                                        # a step hung below the box
        for q in BOTH:
            b.add(rbox("STEP", "blackpaint", (.012, .05, .24 * k), (x + q * .17 * k, s * .94 * k, 1.205 * k), 0, 0))
        b.add(rbox("STEP", "blackpaint", (.35 * k, .10 * k, .022), (x, s * .94 * k, 1.090 * k), pick(.003, 0, 0), 1 if K.close() else 0))


def rear(b, v, g):
    """What one sees from behind: the cooler's grille in the slanted rear wall, lamps beside it, the drawbar below."""
    k = g.k
    P0, P1 = np.array(g.S((-4.310, 1.300))), np.array(g.S((-4.252, 2.030)))
    u = (P1 - P0) / np.hypot(*(P1 - P0))
    R = np.stack([[0, -1.0, 0], [u[0], 0, u[1]], np.cross([0, -1.0, 0], [u[0], 0, u[1]])], 1)
    at = np.array([P0[0], 0, P0[1]])
    long = float(np.hypot(*(P1 - P0)))
    w, z0, z1 = .455 * k, .030 * k, long - .045 * k
    if not X.near():
        b.add(X.slab("GRILLE", "dark", [(-w, z0), (w, z0), (w, z1), (-w, z1)], K.FLAT, 0, .004, 0).moved(R, at))
    else:
        o = rounded([(-w, z0), (w, z0), (w, z1), (-w, z1)], .05 * k, pick(6, 2, 1))
        lay = lambda p: p.moved(R, at)                                # noqa: E731
        b.add(lay(X.slab("GRILLE", "blackpaint", o, K.FLAT, -.004, .020, pick(.006, 0, 0), seg=pick(2, 1, 1), holes=[K.grown(o, -.035 * k)])), lay(X.slab("COOLER", "dark", K.grown(o, -.030 * k), K.FLAT, .0005, .0015, 0)))
        N = pick(13, 7, 2)
        for i in range(N):
            z = z0 + .045 * k + (z1 - z0 - .09 * k) * (i + .5) / N
            h = (z1 - z0 - .09 * k) / N
            q = X.slab("GRILLE", "blackpaint", [(.002, z - h * .10), (.018, z - h * .42), (.018, z - h * .30), (.002, z + h * .10)], np.stack([[0, 0, 1.0], [0, 1.0, 0], [1.0, 0, 0]], 1), -w + .034 * k, w - .034 * k, 0)
            b.add(lay(q))
        n = X.bold("FR", .10 * k)
        for p in n or []:
            p.mat = "blackpaint"
        if n:
            m = min(p.V[:, 0].min() for p in n) + max(p.V[:, 0].max() for p in n)
            b.add(*[p.moved(t=(-m / 2, .035 * k, .0008)).moved(*K.against((g.S((-4.251, 0))[0], 0, 2.085 * k), (-1, 0, 0))) for p in n])
    for s in BOTH:
        d = "L" if s > 0 else "R"
        x, y = g.S((-4.318, 0))[0], .555 * k
        z = 1.190 * k
        if X.near():
            b.add(X.slab("REAR LAMP", "blackpaint", rounded([(s * y - .10 * k, z - .055 * k), (s * y + .10 * k, z - .055 * k), (s * y + .10 * k, z + .055 * k), (s * y - .10 * k, z + .055 * k)], .015, pick(4, 1, 1)), FRONT, x - .014, x + .02, pick(.004, 0, 0), seg=1))
        for i, (nm, fn, mt) in enumerate((("tail", "tail", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
            b.lamp("REAR LAMP", f"{nm}.{d}", fn, (.010, .080 * k, .080 * k), (x - .016, s * y + s * (i - .5) * .090 * k, z), (-1.0, 0, 0), .006 * k, mt, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
    if X.near():                                                      # the drawbar: two plates and a pin
        x, z = g.S((-4.200, .990))
        for q in BOTH:
            b.add(X.slab("DRAWBAR", "greypaint", rounded([(x + .10 * k, z - .02), (x - .20 * k, z + .055 * k + q * .055 * k), (x - .20 * k, z + .080 * k + q * .055 * k), (x + .10 * k, z + .14 * k)], .01, pick(3, 1, 1)), SIDE, -.11 * k, .11 * k, 0))
        b.add(tube("DRAWBAR", "steel", [(x - .14 * k, 0, z - .06 * k), (x - .14 * k, 0, z + .20 * k)], .024 * k, pick(18, 8, 4)))


MODULES = (Body("crawler_body", "Engine behind", body, weight=1, asks=(*SIZES, "lifts", "top", "klass")),)
