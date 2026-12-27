"""The skin of today's backhoe loader (task 0891f, round 2): a hood that drops to the nose over a dark grille, step boxes between the wheels, broad black wings
that carry on under the cab. Drawn from a real 8 t machine's side and front view (``tasks/0891/REF-backhoe-loader.md``), good to 20 mm there; metres, front axle x = 0."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, prism, rbox, revolve, solid
from .loader_bodies import lamp, rail
from .loader_skins import groove

NOSE = [(-1.30, .93), (.555, .90), (.430, 1.395), (.385, 1.455), (-.26, 1.720), (-.88, 1.935), (-1.30, 2.040)]
WING = [(-1.500, 1.140), (-1.613, 1.357), (-1.745, 1.492), (-1.873, 1.568), (-2.061, 1.614), (-2.441, 1.625), (-2.760, 1.575), (-2.956, 1.503), (-2.990, 1.400)]
IN = [(-1.560, 1.140), (-1.660, 1.320), (-1.775, 1.440), (-1.890, 1.512), (-2.061, 1.556), (-2.430, 1.566), (-2.740, 1.520), (-2.925, 1.452), (-2.930, 1.390)]
WB, R2, DECK, K0 = 2.17, .73, 1.935, 2.35


def hood(b, v, k, xc, yh):
    """The hood with its nose; the drawing is laid between the cab's front and this machine's nose."""
    near, close = X.near(), K.close()
    kz = v.deck / DECK
    x = lambda q: np.interp(q, [-1.10, .555], [xc, v.nose])           # noqa: E731
    fx = lambda q: float(x(q)) if -1.10 <= q <= .555 else (xc + (q + 1.10) * k if q < 0 else v.nose + (q - .555) * k)      # noqa: E731
    P = np.array([(fx(a), z * kz) for a, z in NOSE])
    x1 = xc + .03
    e = .070 * k
    rr = [.01, .03, .05 * k, .13 * k, .55 * k, .9 * k, .01]
    n, g = pick(10, 5, 1), pick(7, 3, 1)
    M = X.cushion(P, rr, SIDE, -yh, yh, e, n, g) ^ prism(cross([(x1, P[0][1] + .047), (9, P[0][1] + .047), (9, 9), (x1, 9)]), SIDE, -9, 9)
    C = X.Curve(P, rr, SIDE, -yh, yh, e)
    gy, z0, z1 = yh - .085 * k, P[0][1] + .05, 1.345 * kz
    xg = fx(.40)
    if near:
        M = M - prism(cross(rounded([(-gy, z0 - .4), (gy, z0 - .4), (gy, z1), (-gy, z1)], [.01, .01, .05 * k, .05 * k], pick(6, 3, 1))), FRONT, xg, v.nose + .3)
        if close:                                                     # where the hood lifts off, the slits beside the engine
            for q in BOTH:
                o = [(fx(-1.2), 1.27 * kz), (fx(.10), 1.27 * kz), (fx(.30), 1.38 * kz), (fx(.60), 1.38 * kz)]
                o = np.concatenate([o, X.shifted(o, .006)[::-1]])
                M = M - prism(cross(o), SIDE, *sorted((q * (yh - .010), q * (yh + .1))))
                for i in range(6):
                    a = fx(-.62) + .062 * k * i
                    M = M - prism(cross(rounded([(a, 1.36 * kz), (a + .026 * k, 1.36 * kz), (a + .062 * k, 1.53 * kz), (a + .036 * k, 1.53 * kz)], .008, 3)), SIDE, *sorted((q * (yh - .012), q * (yh + .1))))
    b.add(X.true(solid("HOOD", "body", M if close else M.as_original().simplify(.0012), 32), C))
    if not near:
        b.add(rbox("GRILLE", "blackpaint", (.02, 2 * gy, z1 - z0), (fx(.50), 0, (z0 + z1) / 2), 0, 0))
        return P
    b.add(rbox("COOLER", "dark", (.006, 2 * gy, z1 - z0 + .02), (xg + .004, 0, (z0 + z1) / 2 - .02), 0, 0))
    lean = math.atan2(fx(.555) - fx(.430), .495 * kz)
    R = np.array([[math.cos(lean), 0, -math.sin(lean)], [0, 1.0, 0], [math.sin(lean), 0, math.cos(lean)]])
    at = np.array([fx(.430), 0, z1])
    G = []
    for y in np.linspace(-gy, gy, pick(23, 11, 4))[1:-1]:
        G.append(rbox("GRILLE", "blackpaint", (.016, .007 if close else .014, z1 - z0), (at[0] - .012, y, (z0 + z1) / 2), 0, 0))
    for z in np.linspace(z0, z1, 5)[1:-1]:
        G.append(rbox("GRILLE", "blackpaint", (.012, 2 * gy, .012), (at[0] - .026, 0, z), 0, 0))
    G.append(X.slab("GRILLE FRAME", "blackpaint", rounded([(-gy, z0), (gy, z0), (gy, z1), (-gy, z1)], .045 * k, pick(6, 3, 1)), FRONT, at[0] - .034, at[0] + .004, pick(.005, 0, 0), holes=[rounded([(-gy + .030, z0 + .03), (gy - .030, z0 + .03), (gy - .030, z1 - .030), (-gy + .030, z1 - .030)], .030 * k, pick(6, 3, 1))]))
    b.add(*(p.moved(R, at - R @ at) for p in G))
    return P


def steps(b, v, k, q, yf, xs):
    """Between the wheels on both sides: a black box one climbs up by, two rows of teeth to stand on."""
    near = X.near()
    x0, x1 = xs
    z0, z1 = max(.36 * k + .06, .49 * k), min(1.06 * k, v.rear_r * 1.49)
    yo = v.width / 2 - .055 * k
    lean = (.205 * k, .06 * k)
    P = [(x0 + lean[0], z0), (x1 - lean[1], z0), (x1, z1 - .06 * k), (x1 - .02, z1), (x0, z1)]
    M = X.cushion(P, np.array([.06, .06, .03, .03, .03]) * k, SIDE, *sorted((q * (yf + .05), q * yo)), .020, pick(6, 3, 1), pick(4, 2, 1))
    a, c = x0 + lean[0] + .045 * k, x1 - lean[1] - .045 * k
    if near and c - a > .15:                                          # hollow above the lower step
        M = M - prism(cross(rounded([(a, z0 + .055 * k), (c, z0 + .055 * k), (c + .02 * k, z1 - .16 * k), (a - .10 * k, z1 - .16 * k)], .035 * k, pick(6, 3, 1))), SIDE, *sorted((q * (yo - .15 * k), q * 9)))
    b.add(solid("TANK" if q > 0 else "BATTERY BOX", "blackpaint", M if near else prism(cross(P), SIDE, *sorted((q * (yf + .05), q * yo))), 32))
    if near and c - a > .15:
        for z, u0, u1 in ((z0 + .055 * k, a, c), (z1, x0 + .03, x1 - .05)):
            b.add(rbox("STEP", "zinc", (u1 - u0, .10 * k, .008), ((u0 + u1) / 2, q * (yo - .06 * k), z + .003), 0, 0))
            if K.close():
                for y in (yo - .100 * k, yo - .018 * k):
                    w = np.linspace(u0, u1, 2 * round((u1 - u0) / .030) + 1)
                    o = [(u0, z), *[(u, z + (.022 if i % 2 else .010)) for i, u in enumerate(w)], (u1, z)]
                    b.add(X.slab("STEP TREAD", "zinc", K._ccw(o), SIDE, *sorted((q * y, q * (y + .004))), 0))
        if K.close():
            b.add(*X.few(X.turned("TANK CAP", "blackpaint", [(0, 0), (.045, 0), (.045, .026), (.036, .036), (0, .036)], 20).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x1 - .11 * k, q * (yf + .13 * k), z1 - .004)) if q > 0 else rbox("LOCK", "blackpaint", (.05, .012, .03), ((x0 + x1) / 2 + .08 * k, q * (yo + .003), z1 - .10 * k), .004, 1)))


def wing(b, v, k, q, y0):
    """Over the rear wheel, falling to the outside, its edge turned down."""
    s = v.rear_r / R2
    f = lambda P: np.array([(-v.wheelbase + (x + WB) * s, z * s) for x, z in P])      # noqa: E731
    r = np.array([0, .2, .25, .3, .4, .4, .3, .12, 0]) * (s if X.near() else 0)
    a, c = rounded(f(WING), r, pick(5, 2, 1)), rounded(f(IN), r, pick(5, 2, 1))
    y1 = v.width / 2 + .002
    fall = .085 * k
    n = pick(7, 3, 1)
    e = .055 * k if X.near() else 0
    # from inside to outside: the outer skin comes down in a round, the inner one runs flat below it
    ys = [y0, y1 - e - .001] if e == 0 else [y0, *(y1 - e + e * np.sin(np.linspace(0, math.pi / 2, n + 1)))]
    d = [0, 0] if e == 0 else [0, *(e * (1 - np.cos(np.linspace(0, math.pi / 2, n + 1))))]
    top = lambda y: fall * ((y - y0) / (y1 - y0)) ** 1.6              # noqa: E731
    mid = f([(-2.23, .95)])[0]
    rings = []
    for y, h in zip(ys, d):
        u = a - mid
        L = np.linalg.norm(u, axis=1)[:, None]
        A = mid + u * (1 - h / L) - [0, top(y)]
        i = c - [0, min(top(y), .035 * k)]
        rings.append(np.concatenate([np.stack([A[:, 0], np.full(len(A), q * y), A[:, 1]], 1), np.stack([i[::-1, 0], np.full(len(i), q * y), i[::-1, 1]], 1)]))
    b.add(K.loft("REAR FENDER", "blackpaint", rings, angle=36))
    return a


def skin(b, v, yf):
    near, k, W = X.near(), v.width / K0, v.width
    ax, w = v.arm[0], v.arm_wide / 2
    s = math.hypot(v.face - ax, v.arm[2]) / 2.45
    yh = w - .190 * s
    xc, xb = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
    yc = v.room[1] / 2
    P = hood(b, v, k, xc, yh)
    xw = -v.wheelbase
    # ---- under the cab: a black tub between the wheels, as wide as the cab in front of them
    yt = W / 2 - v.rear_w - .045 - (.215 * v.rear_r if v.rear_r <= .68 else 0)      # (wheels this small may steer too)
    zt, zl = v.floor - .02, v.floor - .46 * k
    b.add(X.slab("TUB", "blackpaint", rounded([(xb + .08, zl + .12 * k), (xc - .04, zl), (xc, zt), (xb, zt)], .03, pick(4, 1, 1)), SIDE, -yt, yt, pick(.008, 0, 0), seg=1))
    xf = xw + v.rear_r + .055
    if xc - xf > .10:
        b.add(X.slab("TUB", "blackpaint", rounded([(xf + .02, zl + .10 * k), (xc - .06 * k, zl + .10 * k), (xc - .012, zt), (xf - .10 * k, zt)] if xf - .10 * k > xw + math.sqrt(max((v.rear_r + .04) ** 2 - (zt - v.rear_r) ** 2, 0)) else [(xf + .02, zl + .10 * k), (xc - .06 * k, zl + .10 * k), (xc - .012, zt), (xf, zt)], .03, pick(4, 1, 1)), SIDE, -yc + .006, yc - .006, pick(.008, 0, 0), seg=1))
    b.add(rbox("PLATFORM", "blackpaint", (xc - xb - .02, 2 * yc - .03, .075), ((xc + xb) / 2, 0, zt + .0125), .006, pick(1, 0, 0)))
    b.add(*(rbox("CAB FOOT", "castiron", (.10, .10, zl + .13 * k - v.under - .42 * k), (x, q * yf, (zl + .13 * k + v.under + .42 * k) / 2), 0, 0) for x in (xc - .16, xb + .22) for q in BOTH if zl - v.under - .29 * k > .02))
    # ---- step boxes
    x1 = -max(.72 * k, math.hypot(v.tyre_r, v.tyre_w / 2) + .06)
    x0 = xw + v.rear_r + .075 * k - .16 * k * 0
    for q in BOTH:
        if x1 - x0 > .16:
            steps(b, v, k, q, yf, (x0, x1))
        a = wing(b, v, k, q, yc - .05)
        # lamps behind on the wings
        nm = "LR"[q < 0]
        xl, z = float(a[-1][0]), float(a[-1][1]) - .085 * k
        y = q * (W / 2 - .13 * k)
        b.add(rbox("REAR LAMP CASE", "plastic", (.05, .21 * k, .10 * k), (xl + .015, y, z), .008 if near else 0, pick(2, 1, 0)))
        if near:
            for i, (what, kind, mat) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{what}.{nm}", kind, (.012, .056 * k, .078 * k), (xl - .012, y + q * (i - 1) * .064 * k, z), (-1, 0, 0), .005, mat, **({"function": "left" if q > 0 else "right"} if kind == "indicator" else {}))
            lamp(b, float(P[3][0]) - .10 * k, q * (yh - .085 * k), float(P[3][1]) + .105 * k, q, .125 * k)
            b.add(*few(*rail([(xc + .05, q * (yh - .01), P[5][1] - .10 * k), (xc + .05, q * (yh + .05), P[5][1] - .06 * k), (xc + .05, q * (yh + .05), P[5][1] + .17 * k), (xc + .25 * k, q * (yh + .05), P[5][1] + .13 * k), (xc + .25 * k, q * (yh + .05), P[5][1] - .14 * k), (xc + .25 * k, q * (yh - .01), P[5][1] - .18 * k)])))
    # ---- the exhaust's upright pipe beside the hood's top
    x, y, z = v.exhaust
    lo = P[5][1] - .12 * k
    b.add(revolve("EXHAUST CASE", "blackpaint", [(0, lo), (.058 * k, lo), (.058 * k, lo + .30 * k), (.034 * k, lo + .34 * k), (.034 * k, z + .10), (0, z + .10)], pick(28, 12, 6), "z").moved(t=(x, y, 0)))
    b.boxes.append(((v.nose - xc, 2 * yh, .6 * k), ((v.nose + xc) / 2, 0, P[4][1] - .32 * k)))


del TOP, groove, tube
