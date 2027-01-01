"""The skin of today's wheel loader (task 0891f, round 2): the hood that falls to the back in one line and is narrower between its wheels, the dark deck on it, the
weight that wraps round its tail, the folded arches. Drawn from a real 20 t loader's side, top and rear view (``tasks/0891/REF-wheel-loader.md``), good to 20 mm there.

All numbers are that machine's in metres (front axle x = 0, ground z = 0, half widths); ``Fit`` lays them on another size by its own axle, tail, deck and tyres.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid

ROUND = m3.JoinType.Round
WB, R0, HALF, CAB, TAIL, DECK = 3.20, .815, 1.335, -2.60, -5.338, 2.50


class Fit:
    """Lays the drawn machine on this one."""
    def __init__(self, v, x1):
        r = v.rear_r / R0
        self.k, self.W = r, v.width / 2 / HALF
        self.X = ([TAIL, -4.257, -WB, CAB], [v.rear, -v.wheelbase - 1.057 * r, -v.wheelbase, x1])
        self.Z = ([0, .672, 1.63, DECK, 3.4], [0, .672 * r, 1.63 * r, v.deck, v.deck + .9 * r])

    def x(self, x):
        (a, b) = self.X
        x = np.asarray(x, float)
        return np.where(x < a[0], b[0] + (x - a[0]) * self.k, np.where(x > a[-1], b[-1] + (x - a[-1]) * self.k, np.interp(x, a, b)))

    def z(self, z):
        return np.interp(z, *self.Z)

    def P(self, pts):
        p = np.asarray(pts, float)
        return np.stack([self.x(p[:, 0]), self.z(p[:, 1])], 1)


class Skin:
    """A body through closed cross-sections of the same number of points at rising x: the solid, and which way its true surface looks."""
    def __init__(self, xs, rings):
        self.x, self.R = np.asarray(xs, float), np.asarray(rings, float)          # (k), (k, n, 2) = y, z
        k, n = self.R.shape[:2]
        V = np.concatenate([np.broadcast_to(self.x[:, None, None], (k, n, 1)), self.R], 2)
        a = np.roll(V, -1, 1) - np.roll(V, 1, 1)
        for q, w in ((0, 1), (-1, -2)):                               # the row's two ends lie at a cut: the wall there runs straight on
            a[:, q] = (V[:, w] - V[:, q]) * (1 if q == 0 else -1)
        N = np.cross(a, np.gradient(V, self.x, axis=0))
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
        out_ = V - V.mean(1, keepdims=True)
        self.N, self.V = N if (N * out_).sum() > 0 else -N, V

    def solid(self):
        p = K.loft("SKIN", "body", self.V)
        M = m3.Manifold(m3.Mesh(p.V.astype(np.float32), p.T.astype(np.uint32)))
        if M.status() != m3.Error.NoError or M.volume() < 0:
            from ..kit import weld
            V, T = weld(p.V, p.T, 1e-6)
            M = m3.Manifold(m3.Mesh(V.astype(np.float32), T.astype(np.uint32)))
        return M

    def at(self, Q):
        Q = np.asarray(Q, float)
        N, off = np.zeros((len(Q), 3)), np.zeros(len(Q))
        i = np.clip(np.searchsorted(self.x, Q[:, 0]) - 1, 0, len(self.x) - 2)
        t = np.clip((Q[:, 0] - self.x[i]) / (self.x[i + 1] - self.x[i]), 0, 1)[:, None, None]
        for s in range(0, len(Q), 1500):
            q = slice(s, s + 1500)
            A = self.R[i[q]] * (1 - t[q]) + self.R[i[q] + 1] * t[q]
            M = self.N[i[q]] * (1 - t[q]) + self.N[i[q] + 1] * t[q]
            B, MB = np.roll(A, -1, 1), np.roll(M, -1, 1)
            d = B - A
            u = np.clip(((Q[q, None, 1:] - A) * d).sum(2) / np.maximum((d * d).sum(2), 1e-12), 0, 1)
            g = np.linalg.norm(Q[q, None, 1:] - A - u[..., None] * d, axis=2)
            j, r = g.argmin(1), np.arange(len(g))
            n = M[r, j] * (1 - u[r, j])[:, None] + MB[r, j] * u[r, j][:, None]
            N[q], off[q] = n / np.linalg.norm(n, axis=1)[:, None], g[r, j]
        return N, off


def corner(p, r, n):
    """The middle one of three points made round with ``r``: always ``n`` + 1 points."""
    a, b, c = (np.asarray(q, float) for q in p)
    u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
    half = math.acos(float(np.clip(u @ w, -1, 1))) / 2
    r = min(r, .95 * min(np.linalg.norm(a - b), np.linalg.norm(c - b)) * math.tan(half))
    m = (u + w) / np.linalg.norm(u + w)
    o = b + m * r / math.sin(half)
    e = math.pi / 2 - half
    side = np.array([-m[1], m[0]]) * (1 if u @ np.array([-m[1], m[0]]) > 0 else -1)
    t = np.linspace(e, -e, n + 1)
    return o + r * (-m * np.cos(t)[:, None] + side * np.sin(t)[:, None])


def smooth(xs, pts):
    """A soft line through (x, value) points at ``xs``."""
    P = np.asarray(pts, float)
    m = np.gradient(P[:, 1], P[:, 0])
    i = np.clip(np.searchsorted(P[:, 0], xs) - 1, 0, len(P) - 2)
    h = P[i + 1, 0] - P[i, 0]
    t = np.clip((xs - P[i, 0]) / h, 0, 1)
    return (2 * t ** 3 - 3 * t ** 2 + 1) * P[i, 1] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * P[i + 1, 1] + (t ** 3 - t ** 2) * h * m[i + 1]


#         x, upper edge
TOP_ = [(-5.45, 1.98), (-5.14, 2.115), (-4.94, 2.205), (-4.575, 2.318), (-4.187, 2.392), (-3.646, 2.456), (-3.10, 2.476), (-2.55, 2.482)]
#         x, half width below the shoulder, half width on top
WIDE = [(-5.45, .60, .48), (-5.30, .665, .53), (-5.15, .725, .565), (-4.90, .765, .59), (-4.55, .772, .59), (-4.20, .752, .57), (-3.80, .675, .505), (-3.45, .61, .46), (-3.10, .585, .45), (-2.55, .585, .45)]
DEEP = [(-5.45, .02), (-4.94, .022), (-4.56, .058), (-4.10, .088), (-3.45, .105), (-2.55, .102)]          # how much the dark deck stands over the hood's edge
BACK = [(-5.052, 2.6), (-5.062, 2.16), (-5.125, 2.06), (-5.262, 1.20), (-5.27, .5)]                        # the tail's rear face
LIP = [(-4.257, 1.216), (-4.067, 1.752), (-3.948, 1.886), (-3.735, 2.005), (-2.885, 2.005), (-2.791, 1.977), (-2.270, 1.425)]
LIP_IN = [(-4.180, 1.216), (-3.969, 1.724), (-3.877, 1.812), (-3.712, 1.897), (-2.892, 1.897), (-2.838, 1.868), (-2.279, 1.300)]
VENT = [(-4.744, 1.385), (-4.710, 1.360), (-4.500, 1.360), (-4.430, 1.405), (-4.345, 1.700), (-4.330, 2.125), (-4.370, 2.170), (-4.640, 2.115), (-4.715, 2.060)]
HUMP = [(-4.09, 2.42), (-3.935, 2.692), (-3.872, 2.728), (-3.60, 2.752), (-3.127, 2.750), (-3.035, 2.690), (-2.93, 2.50), (-2.93, 2.42)]
WEIGHT = [(-5.336, .0), (-5.336, .30), (-5.265, 1.19), (-4.640, 1.19)]     # from above: x, half width


def hood(b, v, f, low):
    """The hood with its deck -> (its true surface, how far it reaches to the side at an x)."""
    near, close = X.near(), K.close()
    room = v.width / 2 - v.rear_w - .035                              # between the tyres
    a, e = f.x(-5.45), f.x(CAB)
    # rows at even steps of the drawn x, so that every size has the same form
    xr = np.linspace(-5.45, CAB, pick(64, 26, 7))
    xs = f.x(xr) + np.linspace(0, 1e-4, len(xr))
    z1 = f.z(smooth(xr, TOP_))
    yl, yt = smooth(xr, [(p[0], p[1]) for p in WIDE]) * f.W, smooth(xr, [(p[0], p[2]) for p in WIDE]) * f.W
    away = np.abs(xs + v.wheelbase) - v.rear_r - .06                  # as far as it must be narrower between the tyres it is so in one long bend
    less = min(1.0, room / max(yl[away <= 0].max(initial=.01), .01))
    t = np.clip(away / (.95 * f.k), 0, 1)
    yl = yl * (less + (1 - less) * t * t * (3 - 2 * t))
    yt = np.minimum(yt, yl - .10 * f.k)
    fall = (.30 - .06 * np.clip((xr + 5.0) / 2.2, 0, 1)) * f.k
    n1, n2 = pick(9, 4, 1), pick(7, 3, 1)
    rows = []
    for x, z, y, q, d in zip(xs, z1, yl, yt, fall):
        o = [(y, low), (y, z - d), (q, z), (-q, z), (-y, z - d), (-y, low)]
        rr = [0, .16 * f.k, .09 * f.k, .09 * f.k, .16 * f.k, 0]
        rows.append(np.concatenate([[o[0]], *(corner(o[i - 1:i + 2], rr[i], n) for i, n in ((1, n1), (2, n2), (3, n2), (4, n1))), [o[5]]]))
    S = Skin(xs, rows)
    M = S.solid()
    M = M ^ prism(cross(np.concatenate([f.P(BACK), [(e + 1, f.z(BACK[-1][1])), (e + 1, f.z(3.0))]])), SIDE, -3, 3)
    side = lambda x: float(np.interp(x, xs, yl))                      # noqa: E731
    vent = rounded(f.P(VENT), np.array([.03, .03, .05, .07, .3, .04, .05, .1, .06]) * f.k, pick(7, 3, 1))
    zg = f.z(1.36), f.z(2.00)
    yg = .47 * f.W
    lean = math.atan2(float(f.x(-5.125) - f.x(-5.262)), float(f.z(2.06) - f.z(1.20)))
    service = v.full and v.lifts == 20 and v.drive == "diesel"
    if service:
        from . import _service
        M = _service.loader_skin(b, f, M, yg, zg, a)
    elif near:
        for s in BOTH:
            y = side(f.x(-4.5))
            M = M - prism(cross(vent), SIDE, *sorted((s * (y - .040), s * (y + .3))))
            if close:                                                 # the gap round the engine's side door, the seam under the shoulder
                o = rounded(f.P([(-5.00, 1.30), (-3.86, 1.30), (-3.86, 1.98), (-3.62, 2.16), (-3.62, 2.28), (-4.55, 2.16), (-4.93, 2.02)]), np.array([.05, .05, .08, .08, .04, .5, .08]) * f.k, 7)
                for q in np.linspace(-4.95, -3.7, 6)[:-1]:            # follows the waist: cut piece by piece to an even depth
                    x0, x1 = f.x(q), f.x(q + .25)
                    y = min(side(x0), side(x1), side((x0 + x1) / 2))
                    piece = groove(o) ^ m3.CrossSection([[(x0, 0), (x1, 0), (x1, 9), (x0, 9)]])
                    if piece.area() > 1e-7:
                        M = M - prism(piece, SIDE, *sorted((s * (y - .007), s * (y + .3))))
        M = M - prism(cross(rounded([(-yg, zg[0]), (yg, zg[0]), (yg, zg[1]), (-yg, zg[1])], .07 * f.k, pick(6, 3, 1))), FRONT, a - 1, f.x(-5.02))
    b.add(X.true(solid("HOOD", "body", M, 32), S))
    # the cooler's grille in the tail
    xm = float(f.x(-5.19))
    guard = len(b.out)
    b.add(*mesh(xm + .012, -yg, yg, *zg, lean, f.k))
    if near:
        ring = rounded([(-yg - .035, zg[0] - .03), (yg + .035, zg[0] - .03), (yg + .035, zg[1] + .03), (-yg - .035, zg[1] + .03)], .09 * f.k, pick(7, 3, 1))
        hole = rounded([(-yg + .004, zg[0] + .004), (yg - .004, zg[0] + .004), (yg - .004, zg[1] - .004), (-yg + .004, zg[1] - .004)], .066 * f.k, pick(6, 3, 1))
        Q = np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1.0, 0], [-math.sin(lean), 0, math.cos(lean)]])
        at = np.array([xm, 0, f.z(1.63)])
        b.add(X.slab("GRILLE FRAME", "blackpaint", ring, FRONT, xm - .016, xm + .004, pick(.005, 0, 0), holes=[hole]).moved(Q, at - Q @ at))
        if v.lifts == 20 and close:
            for z in np.linspace(zg[0]+.072, zg[1]-.072, 6):
                b.add(rbox("GRILLE GUARD", "greypaint", (.029, 2*yg, .023), (xm-.029, 0, z), .005, 2).moved(Q, at-Q@at))
            for q in BOTH:
                for z in (zg[0]+.08, zg[1]-.08):
                    b.add(*X.screw((xm-.02+(z-at[2])*math.tan(lean),q*(yg+.011),z),(-1,0,0),.018))
    # the vents in both sides: a mesh in a pocket, one bar across
    if service:
        frame = [p for p in b.out[guard:] if p.name != "COOLER"]
        del b.out[guard:]
        _service.cooler(b, xm+.264, float(f.z(1.63)), .87, .55, frame,
                        (xm-.067,.498,float(f.z(1.63))), "z", -88., v.fan)
    for s in BOTH if near and not service else ():
        y = side(f.x(-4.5))
        c = cross(vent)
        b.add(X.slab("SIDE VENT", "dark", K.grown(vent, .004), SIDE, *sorted((s * (y - .044), s * (y - .034))), 0))
        lo, hi = vent[:, 1].min(), vent[:, 1].max()
        n = pick(22, 4 if v.lifts == 20 else 9, 3)
        for z in np.linspace(lo, hi, n + 2)[1:-1]:
            for q in (c ^ m3.CrossSection([[(-99, z - (hi - lo) / n * .24), (99, z - (hi - lo) / n * .24), (99, z + (hi - lo) / n * .24), (-99, z + (hi - lo) / n * .24)]])).to_polygons():
                b.add(X.slab("SIDE VENT", "blackpaint", q, SIDE, *sorted((s * (y - .034), s * (y - .018))), 0))
        if close:
            for x in np.linspace(vent[:, 0].min(), vent[:, 0].max(), 9)[1:-1]:
                for q in (c ^ m3.CrossSection([[(x - .004, 0), (x + .004, 0), (x + .004, 9), (x - .004, 9)]])).to_polygons():
                    b.add(X.slab("SIDE VENT", "blackpaint", q, SIDE, *sorted((s * (y - .036), s * (y - .022))), 0))
            x, z = f.x(-3.93), f.z(1.72)
            y = side(x)
            b.add(X.slab("COVER LATCH", "blackpaint", rounded([(x - .024, z - .045), (x + .024, z - .045), (x + .024, z + .045), (x - .024, z + .045)], .012, 3), SIDE, *sorted((s * (y - .004), s * (y + .010))), .003))
    # the dark deck over it, the hump over the engine's air and exhaust
    zd = z1 + smooth(xr, DEEP) * f.k
    keep = xr > -5.09
    rows = []
    for x, z, h, q in zip(xs[keep], z1[keep], zd[keep], yt[keep]):
        w = q - .012 * f.k
        o = [(w, z - .04), (w - .035 * f.k, h), (-w + .035 * f.k, h), (-w, z - .04)]
        r = min(.055 * f.k, (h - z + .04) * .48)
        rows.append(np.concatenate([[o[0]], corner(o[:3], r, pick(6, 3, 1)), corner(o[1:], r, pick(6, 3, 1)), [o[3]]]))
    D = Skin(xs[keep], rows)
    b.add(X.true(solid("HOOD DECK", "blackpaint", D.solid(), 32), D))
    if near:
        w = .335 * f.W
        o, r = f.P(HUMP), np.array([.05, .10, .10, .5, .10, .08, .03, .03]) * f.k
        M = X.cushion(o, r, SIDE, -w, w, .050 * f.k, pick(9, 4, 1), pick(6, 3, 1))
        b.add(X.true(solid("AIR HUMP", "blackpaint", M, 32), X.Curve(o, r, SIDE, -w, w, .050 * f.k)))
        for s in BOTH if close else ():                               # slits in its flanks
            for q in np.linspace(-3.80, -3.20, 9):
                p = rounded(f.P([(q, 2.60), (q + .030, 2.60), (q + .012, 2.71), (q - .018, 2.71)]), .008, 2)
                b.add(X.slab("AIR SLIT", "dark", p, SIDE, *sorted((s * (w - .003), s * (w + .0012))), 0))
    b.boxes.append(((e - f.x(-5.2), 2 * float(np.median(yl)), float(z1.mean()) - low), ((e + f.x(-5.2)) / 2, 0, (float(z1.mean()) + low) / 2)))
    return side


def groove(o, w=.006):
    c = cross(o)
    return c.offset(w / 2, ROUND, 2.0, 24) - c.offset(-w / 2, ROUND, 2.0, 24)


def mesh(x, y0, y1, z0, z1, lean, k) -> list:
    """The cooler's grille: narrow slats before the dark, three uprights, leaning with the tail."""
    out = [rbox("COOLER", "dark", (.004, y1 - y0, z1 - z0), (x + .060, (y0 + y1) / 2, (z0 + z1) / 2), 0, 0)]
    if X.near():
        n = pick(30, 10, 3)
        h = (z1 - z0) / n
        for z in z0 + h * (np.arange(n) + .5):
            s = rbox("GRILLE", "blackpaint", (.030, y1 - y0, .005 if K.close() else h * .4), (0, 0, 0), 0, 0)
            a = .5
            out.append(s.moved(np.array([[math.cos(a), 0, -math.sin(a)], [0, 1.0, 0], [math.sin(a), 0, math.cos(a)]]), (x + .020, (y0 + y1) / 2, z)))
        for y in np.linspace(y0, y1, 5)[1:-1]:
            out.append(rbox("GRILLE", "blackpaint", (.034, .014, z1 - z0), (x + .017, y, (z0 + z1) / 2), 0, 0))
    R = np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1.0, 0], [-math.sin(lean), 0, math.cos(lean)]])
    at = np.array([x, 0, (z0 + z1) / 2])
    return [p.moved(R, at - R @ at) for p in out]


def weight(b, v, f):
    """The cast weight round the tail in the machine's colour: high wings beside the grille with the lamps let in, low in the middle, cut away below."""
    near, close = X.near(), K.close()
    P = np.array([(f.x(x), y * f.W) for x, y in WEIGHT])
    o = np.concatenate([P[1:], (P[1:] * [1, -1])[::-1]])              # its tail bows: from one flank round to the other
    o = K._ccw(o)
    r = [.03 if q[0] > f.x(-4.7) else (.30 if abs(q[1]) > .9 * f.W else 4.0) * f.k for q in o]
    c = K._ccw(rounded(o, r, pick(10, 4, 1)))
    z0, z1 = f.z(.70), f.z(1.503)
    e = (.10 * f.k, .040 * f.k)
    M = X.cushion(c, 0, TOP, z0, z1, e, 1, pick(6, 3, 1))
    C = X.Curve(c, 0, TOP, z0, z1, e)
    under = f.P([(-5.50, .30), (-5.50, .98), (-5.336, 1.03), (-4.893, .825), (-4.60, .820), (-4.60, .30)])
    M = M - prism(cross(under), SIDE, -3, 3)
    ym = .70 * f.W
    M = M - prism(cross(rounded([(-ym, f.z(1.262)), (ym, f.z(1.262)), (ym + .10 * f.k, f.z(1.7)), (-ym - .10 * f.k, f.z(1.7))], [.05 * f.k, .05 * f.k, 0, 0], pick(6, 3, 1))), FRONT, f.x(-5.6), f.x(-4.6))
    yl, zl = (.80 * f.W, 1.07 * f.W), (f.z(1.21), f.z(1.41))
    xl = float(f.x(-5.155))
    if near:
        for s in BOTH:
            q = [(s * yl[0], zl[0]), (s * yl[1], zl[0]), (s * yl[1], zl[1]), (s * yl[0], zl[1])]
            M = M - prism(cross(K._ccw(rounded(q, .035 * f.k, pick(5, 3, 1)))), FRONT, f.x(-5.6), xl + .004)
        M = M - prism(cross(rounded([(-.13 * f.k, f.z(1.075)), (.13 * f.k, f.z(1.075)), (.13 * f.k, f.z(1.215)), (-.13 * f.k, f.z(1.215))], .02 * f.k, 3)), FRONT, f.x(-5.6), f.x(-5.20))
        if close:                                                     # the seam where the wings are bolted on
            for s in BOTH:
                M = M - (prism(cross([(s * 1.0 * f.W - .003, 0), (s * 1.0 * f.W + .003, 0), (s * 1.0 * f.W + .003, 3), (s * 1.0 * f.W - .003, 3)]), FRONT, f.x(-4.95), f.x(-4.60)) ^ m3.Manifold.cube((3, 6, .012)).translate((f.x(-4.95), -3, z1 - .008)))
    b.add(X.true(solid("COUNTERWEIGHT", "body", M.as_original().simplify(.0003 if close else .0045), 32), C))
    if near:
        x = float(f.x(-5.20))
        b.add(rbox("TOW POCKET", "dark", (.004, .27 * f.k, .16 * f.k), (x - .002, 0, f.z(1.145)), 0, 0), tube("TOW PIN", "steel", [(x - .055 * f.k, 0, f.z(1.05)), (x - .055 * f.k, 0, f.z(1.275))], .020 * f.k, pick(16, 7, 4)))
        b.add(*few(tube("TOW PIN", "steel", [(x - .055 * f.k, 0, f.z(1.27)), (x - .055 * f.k, 0, f.z(1.31)), (x - .055 * f.k, .05 * f.k, f.z(1.33)), (x - .055 * f.k, .10 * f.k, f.z(1.31))], .009, 6)))
    for s in BOTH:
        c_ = "L" if s > 0 else "R"
        ya, yb = s * (yl[0] + .012), s * (yl[1] - .012)
        h = zl[1] - zl[0]
        if near:
            b.add(X.slab("REAR LAMP", "plastic", K._ccw([(s * yl[0], zl[0]), (s * yl[1], zl[0]), (s * yl[1], zl[1]), (s * yl[0], zl[1])]), FRONT, xl - .003, xl + .012, 0))
            w = (yb - ya)
            for nm, fn, mm, a0, a1, g0, g1 in (("tail", "tail", "lens_red", .0, .48, .10, .90), ("stop", "stop", "lens_red", .52, .74, .10, .90), ("indicator_rear", "indicator", "lens_amber", .78, 1.0, .10, .90)):
                y0, y1 = ya + w * a0, ya + w * a1
                b.lamp("REAR LAMP", f"{nm}.{c_}", fn, (.022, abs(y1 - y0), h * (g1 - g0)), (xl - .014, (y0 + y1) / 2, zl[0] + h / 2), (-1, 0, 0), .006, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
        if near:
            b.add(*few(X.slab("REFLECTOR", "lens_red", K.circle(s * .60 * f.W, f.z(1.15), .034 * f.k, 20), FRONT, f.x(-5.336) + .012, f.x(-5.336) + .022, .002)))
        if close and v.lifts == 20:
            # Fitted to the actual curve of the ballast casting.
            for y in (.32,.48,.72):
                point = (s*y*f.W, f.z(1.115))
                hits = M.ray_cast((v.rear-.3, *point), (v.rear+.7, *point))
                if hits:
                    x = min(hits, key=lambda hit: hit.distance).position[0]
                    b.add(*X.screw((x, *point), (-1., 0., 0.), .03, "forged"))
    # the skirt before it, down to the axle
    y = min(.80 * f.W, v.width / 2 - .1)
    o = f.P([(-4.86, .835), (-4.555, .672), (-4.075, .678), (-4.075, 1.235), (-4.86, 1.235)])
    b.add(X.slab("SKIRT", "body", rounded(o, [.02, .05, .02, .02, .02], pick(4, 2, 1)), SIDE, -y, y, pick(.008, 0, 0), seg=1))
    b.boxes.append(((float(f.x(-4.64) - f.x(TAIL)), 2.38 * f.W, z1 - f.z(.85)), (float(f.x(-4.64) + f.x(TAIL)) / 2, 0, (z1 + f.z(.85)) / 2)))


def arches(b, v, f, side):
    """Over each rear wheel a sheet folded round it: yellow inside to the hood, black where it stands out over the tyre."""
    near = X.near()
    r = np.array([0, .10, .10, .08, .06, .06, 0]) * (f.k if near else 0)               # (its two ends stay ends)
    n = pick(6, 3, 1)
    own = lambda P: np.array([(-v.wheelbase + (x + WB) * f.k, f.z(z)) for x, z in P])      # noqa: E731 - by its wheel, wherever the cab stands
    a, c = rounded(own(LIP), r, n), rounded(own(LIP_IN), r, n)
    xw = -v.wheelbase
    low = min(np.hypot(c[:, 0] - xw, c[:, 1] - v.rear_r * .985)) - v.rear_r
    if low < .03:                                                     # never on the tyre
        c = np.stack([xw + (c[:, 0] - xw) * (1 + (.03 - low) / v.rear_r), c[:, 1] + (.03 - low)], 1)
        a = np.stack([xw + (a[:, 0] - xw) * (1 + (.03 - low) / v.rear_r), a[:, 1] + (.03 - low)], 1)
    t = .014
    strip = np.concatenate([a, X.shifted(a, -t if X.shifted(a, -t)[len(a) // 2, 1] < a[len(a) // 2, 1] else t)[::-1]])
    yo = v.width / 2 + .008
    yb = yo - max(.24 * f.k, v.rear_w * .42)
    for s in BOTH:
        yi = min(side(f.x(q)) for q in (-4.1, -3.7, -3.2, -2.8)) - .02
        if near:
            b.add(X.slab("REAR FENDER", "body", strip, SIDE, *sorted((s * yi, s * (yb + .02))), 0))
        b.add(X.slab("REAR FENDER", "blackpaint", strip + [0, .004], SIDE, *sorted((s * (yb if near else yi), s * yo)), pick(.004, 0, 0), seg=1))
        if near:
            face = np.concatenate([a + [0, .004], c[::-1]])
            b.add(X.slab("FENDER LIP", "blackpaint", face, SIDE, *sorted((s * (yo - .012), s * yo)), pick(.004, 0, 0), seg=1))
        else:
            continue
        # flaps of rubber hang from both its ends
        for p, way in ((a[0], -1), (a[-1], 1)):
            z1, z0 = p[1] + .06 * f.k, .47 * p[1] + .10
            q = [(p[0] + way * .002, z1), (p[0] + way * .016, z1), (p[0] + way * .030, z0), (p[0] + way * .016, z0)]
            b.add(X.slab("MUD FLAP", "rubber", K._ccw(q), SIDE, *sorted((s * (yo - .015), s * (yo - v.rear_w * .80))), 0))
        if K.close():                                                 # treads on the flat part, bolts along the black edge
            for x in np.linspace(f.x(-3.60), f.x(-3.02), 8):
                b.add(rbox("FENDER TREAD", "rubber", (.028, (yo - yb) * .66, .006), (x, s * (yo + yb) / 2, float(f.z(2.005)) + .006 + max(0, .03 - low if low < .03 else 0)), 0, 0))
            for q in np.linspace(.08, .92, 9):
                i = int(q * (len(a) - 1))
                p, d = a[i], a[min(i + 1, len(a) - 1)] - a[max(i - 1, 0)]
                m = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
                m = m if m[1] > 0 or abs(m[1]) < .2 and m[0] * (p[0] - xw) > 0 else -m
                b.add(*X.screw((p[0] + m[0] * .004, s * (yb + .035), p[1] + m[1] * .004 + .004), (m[0], 0, m[1]), .013, "blackpaint", washer=False))


def steps(b, v, f, x0, x1, y, z0, zp, yf):
    """Under the cab: the deck one steps on, in the machine's colour, open steps down from it on the left, the tanks further in."""
    from .loader_bodies import ladder
    near, W = X.near(), v.width / 2
    k = f.k
    yo = max(y, W - .16 * k)
    zd = zp - .075
    t = .15 * k
    for s in BOTH:
        a, c = sorted((s * (yf - .03), s * yo))
        if not near:                                                  # from far off: the deck, the box below it, one step
            b.add(rbox("STEP DECK", "body", (x1 - x0 + .03 * k, c - a, t), ((x0 + x1 - .03 * k) / 2, (a + c) / 2, zd - t / 2), 0, 0))
            a, c = sorted((s * (yf + .02), s * (yo - .24 * k)))
            if c - a > .08:
                b.add(rbox("TANK", "blackpaint", (x1 - x0, c - a, zd - t - .015 - z0 - .14 * k), ((x0 + x1) / 2, (a + c) / 2, (zd - t - .015 + z0 + .14 * k) / 2), 0, 0))
            for x in (x0 + .06 * k, x1 - .05 * k):
                b.add(rbox("STEP", "body", (.012, .11, zd - t - z0), (x, s * (yo - .05), (zd - t + z0) / 2), 0, 0))
            b.add(rbox("STEP", "orange_plate", (x1 - x0 - .11 * k, .15, .032), ((x0 + x1) / 2, s * (yo - .05), z0 + .02), 0, 0))
            continue
        b.add(X.pressed("STEP DECK", "body", [(x0 - .03 * k, a), (x1, a), (x1, c), (x0 - .03 * k, c)], .03 * k, TOP, zd - t, zd, .012, pick(5, 2, 1), pick(3, 1, 1)))
        if K.close():
            b.add(*(rbox("STEP TREAD", "body", (.018, (yo - yf) * .8, .008), (x, s * (yo + yf) / 2, zd + .003), 0, 0) for x in np.linspace(x0 + .04, x1 - .06, 8)))
        a, c = sorted((s * (yf + .02), s * (yo - .24 * k)))
        if c - a > .08:
            b.add(X.pressed("TANK" if s < 0 else "BATTERY BOX", "blackpaint", [(x0, z0 + .14 * k), (x1, z0 + .14 * k), (x1, zd - t - .015), (x0, zd - t - .015)], .06, SIDE, a, c, .03, pick(5, 2, 1), pick(3, 1, 1)))
        if near:
            b.add(*few(tube("GRAB RAIL", "body", K.through([(x1 - .02, s * (yo - .02), zd - t * .6), (x1 + .01, s * (yo + .02), zd + .10 * k), (x1 - .02, s * (yo + .01), zd + .24 * k), (x1 - .16 * k, s * (yo - .03), zd - .01)], .03), .011, 10)))
        b.add(*ladder(x0 + .06 * k, x1 - .05 * k, s * (yo - .05), z0 + .02, zd - t * .5, s, max(2, round((zd - z0) / .33)), "body", "orange_plate"))


def skin(b, v, x1):
    """Everything behind the cab that one sees of today's loader."""
    f = Fit(v, x1)
    low = float(f.z(1.225))
    side = hood(b, v, f, low)
    weight(b, v, f)
    arches(b, v, f, side)
    if X.near():
        for s in BOTH:                                                # rails up to the hood beside the cab
            x, y = float(f.x(-3.30)), side(f.x(-3.05)) + .10 * f.k
            q = [(x, s * y, f.z(2.00)), (x, s * y, f.z(2.93)), (x + .46 * f.k, s * y, f.z(2.93)), (x + .46 * f.k, s * y, f.z(2.00))]
            from ..machines import bent
            for line in (q, [(x, s * y, f.z(2.48)), (x + .46 * f.k, s * y, f.z(2.48))]):
                b.add(tube("HAND RAIL", "blackpaint", bent([tuple(map(float, p)) for p in line], .06, pick(8, 4, 1)) if len(line) > 2 else [tuple(map(float, p)) for p in line], .016, pick(10, 5, 3)))
    if K.close():
        for s in BOTH:
            y = side(f.x(-3.1))
            b.add(*X.badge(f"FR {v.lifts:.0f}", float(f.x(-3.74)), float(f.x(-3.32)), float(f.z(2.03)), float(f.z(2.20)), s * y, s, .15 * f.k))
    return f

