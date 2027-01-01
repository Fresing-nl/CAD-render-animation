"""The skin of a compact wheel loader (task 0891f, round 2): hood and weight in one round tail, round arches cut into it, the side running on under the cab.
Drawn from a real 5 t loader's side and top view (``tasks/0891/REF-wheel-loader.md``), good to 20 mm there; its numbers as in ``loader_skins``."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, revolve, solid
from .loader_skins import Skin, corner, groove, smooth

WB, R0, HALF = 2.05, .512, .8675
TOP_ = [(-3.40, 1.28), (-3.26, 1.345), (-3.10, 1.425), (-2.95, 1.482), (-2.79, 1.535), (-2.62, 1.578), (-2.45, 1.600), (-2.28, 1.608)]
#        x, half width at the shoulder, half width of the top
WIDE = [(-3.40, .36, .24), (-3.32, .50, .33), (-3.24, .595, .40), (-3.12, .668, .45), (-2.95, .720, .49), (-2.70, .752, .515), (-2.40, .760, .52), (-2.28, .760, .52)]
BACK = [(-3.02, 2.2), (-3.075, 1.46), (-3.115, 1.36), (-3.165, 1.02), (-3.240, 1.005), (-3.254, .97), (-3.232, .80), (-3.170, .70), (-3.105, .625), (-3.06, .610), (-2.60, .548), (-2.20, .50)]


class Fit:
    def __init__(self, v, front):
        r = v.rear_r / R0
        self.k, self.W = r, v.width / 2 / HALF
        xw = -v.wheelbase
        self.X = ([-3.254, -2.62, -WB, -1.50, -.95], [v.rear, xw - .57 * r, xw, xw + .55 * r, front])
        self.Z = ([0, 1.02, 1.60, 2.48], [0, 1.02 * r, v.deck, v.top])

    def x(self, x):
        a, b = self.X
        x = np.asarray(x, float)
        return np.where(x < a[0], b[0] + (x - a[0]) * self.k, np.where(x > a[-1], b[-1] + (x - a[-1]) * self.k, np.interp(x, a, b)))

    def z(self, z):
        return np.interp(z, *self.Z)

    def P(self, pts):
        p = np.asarray(pts, float)
        return np.stack([self.x(p[:, 0]), self.z(p[:, 1])], 1)


def body(b, v, f, x1):
    near, close = X.near(), K.close()
    xr = np.linspace(-3.40, -2.28, pick(44, 18, 6))
    xs = f.x(xr) + np.linspace(0, 1e-4, len(xr))
    xs = xs + (x1 - xs[-1]) * np.clip((xr + 2.62) / .34, 0, 1)        # up to this machine's cab
    zt = f.z(smooth(xr, TOP_))
    yl, yt = smooth(xr, [(p[0], p[1]) for p in WIDE]) * f.W, smooth(xr, [(p[0], p[2]) for p in WIDE]) * f.W
    low = float(f.z(.50))
    rows = []
    for x, z, y, q in zip(xs, zt, yl, yt):
        d = .20 * f.k
        o = [(y * .955, low), (y, f.z(.98)), (y * .985, z - d), (q, z), (-q, z), (-y * .985, z - d), (-y, f.z(.98)), (-y * .955, low)]
        rr = [0, .5, .16 * f.k, .11 * f.k, .11 * f.k, .16 * f.k, .5, 0]
        n = pick(8, 4, 1)
        rows.append(np.concatenate([[o[0]], *(corner(o[i - 1:i + 2], rr[i], n if i not in (1, 6) else 2) for i in range(1, 7)), [o[7]]]))
    S = Skin(xs, rows)
    M = S.solid() ^ prism(cross(np.concatenate([f.P(BACK), [(x1 + 1, f.z(.50)), (x1 + 1, f.z(2.2))]])), SIDE, -3, 3)
    xw, zw, R = -v.wheelbase, v.rear_r * .985, v.rear_r + .062 * f.k
    yi = v.width / 2 - v.rear_w - .03
    well = lambda s: K.circle(xw, zw, R, pick(96, 48, 12))            # noqa: E731
    for s in BOTH:
        M = M - prism(cross(well(s)), SIDE, *sorted((s * yi, s * 3)))
    side = lambda x: float(np.interp(x, xs, yl))                      # noqa: E731
    # the seams: hood over tail, the cover's gap
    if close:
        for s in BOTH:
            for q in np.linspace(-3.20, -2.28, 9)[:-1]:
                a, c = float(f.x(q)), float(f.x(q + .115))
                y = min(side(a), side(c))
                M = M - prism(cross([(a, f.z(1.008)), (c, f.z(1.008)), (c, f.z(1.017)), (a, f.z(1.017))]), SIDE, *sorted((s * (y - .010), s * (y + .3))))
            o = rounded(f.P([(-3.02, .665), (-2.66, .665), (-2.66, .80), (-2.60, .955), (-3.02, .955)]), .05 * f.k, 6)
            y = side(f.x(-2.85))
            M = M - prism(groove(o, .007), SIDE, *sorted((s * (y - .018), s * (y + .3))))
    # the grille lies in the tail: three dark bands round it
    ys = .405 * f.W
    back = np.array(f.P(BACK))
    xz = lambda z: float(np.interp(-z, -back[:, 1], back[:, 0]))      # noqa: E731
    zg = [(float(f.z(a)), float(f.z(c))) for a, c in ((1.055, 1.125), (1.150, 1.220), (1.245, 1.315))]
    if near:
        for a, c in zg:
            M = M - prism(cross(K._ccw([(xz(a) - .3, a), (xz(a) + .05, a), (xz(c) + .05, c), (xz(c) - .3, c)])), SIDE, -ys, ys)
        for s in BOTH:                                                # round lamps in the tail's lower half
            M = M - prism(cross(K.circle(s * .47 * f.W, f.z(.885), .062 * f.k, pick(28, 14, 6))), FRONT, f.x(-3.6), f.x(-3.175))
    b.add(X.true(solid("HOOD", "body", M, 32), S))
    for a, c in zg:
        o = K._ccw([(xz(a) - .012, a + .006), (xz(a) + .03, a + .006), (xz(c) + .03, c - .006), (xz(c) - .012, c - .006)])
        b.add(X.slab("GRILLE", "blackpaint", o, SIDE, -ys + .006, ys - .006, pick(.005, 0, 0), seg=1))
        if close:
            for z in np.linspace(a, c, 6)[1:-1]:
                b.add(rbox("GRILLE SLIT", "dark", (.002, 2 * ys - .06, .004), (xz(z) - .0125, 0, z), 0, 0))
    # the dark lid of the hood, from the exhaust down to the tail
    keep = (xr > -3.09) & (xr < -2.40)
    rows = []
    e = .018 * f.k
    for x, z, q in zip(xs[keep], zt[keep], yt[keep]):
        w = q * .86
        o = [(w, z - .05), (w - .012, z + e), (-w + .012, z + e), (-w, z - .05)]
        rows.append(np.concatenate([[o[0]], corner(o[:3], .02, pick(4, 2, 1)), corner(o[1:], .02, pick(4, 2, 1)), [o[3]]]))
    D = Skin(xs[keep], rows)
    b.add(X.true(solid("HOOD LID", "blackpaint", D.solid(), 32), D))
    if close:
        for x in np.linspace(f.x(-2.90), f.x(-2.50), 8):
            z = float(np.interp(x, xs, zt)) + e
            b.add(rbox("LID SLIT", "dark", (.010, .42 * f.W, .002), (x, 0, z), 0, 0))
    b.boxes.append(((x1 - v.rear, 1.46 * f.W, f.z(1.5) - low - .1), ((x1 + v.rear) / 2, 0, (f.z(1.5) + low + .1) / 2)))
    # lamps, the tow pin, the plate's place
    for s in BOTH:
        c_ = "L" if s > 0 else "R"
        y, z, x = s * .47 * f.W, float(f.z(.885)), float(f.x(-3.175))
        if near:
            b.add(X.slab("REAR LAMP", "plastic", K.circle(y, z, .060 * f.k, 24), FRONT, x - .010, x + .004, 0))
        for nm, fn, mm, dy, dz, h in (("tail", "tail", "lens_red", -.018, 0, .066), ("stop", "stop", "lens_red", .012, 0, .070), ("indicator_rear", "indicator", "lens_amber", .038, 0, .050)):
            if near:
                b.lamp("REAR LAMP", f"{nm}.{c_}", fn, (.024, .024 * f.k, h * f.k), (x - .022, y + s * dy * f.k, z + dz), (-1, 0, 0), .006, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
        b.add(*few(X.slab("REFLECTOR", "lens_red", K.circle(s * .30 * f.W, f.z(.90), .026 * f.k, 18), FRONT, f.x(-3.243) - .006, f.x(-3.243) + .012, .002)))
    if near:
        x = float(f.x(-3.25))
        b.add(rbox("TOW JAW", "castiron", (.05, .10 * f.k, .035), (x - .012, 0, f.z(.905)), .008, 1), rbox("TOW JAW", "castiron", (.05, .10 * f.k, .035), (x - .012, 0, f.z(.80)), .008, 1), tube("TOW PIN", "steel", [(x - .022, 0, f.z(.76)), (x - .022, 0, f.z(.955))], .014, pick(12, 6, 4)))
    if close:
        for s in BOTH:
            b.add(*X.badge(f"FR {v.lifts:.0f}", float(f.x(-3.02)), float(f.x(-2.72)), float(f.z(1.045)), float(f.z(1.145)), s * side(f.x(-2.87)), s, .09))
    return side


def skin(b, v, x1, front):
    f = Fit(v, front)
    near = X.near()
    side = body(b, v, f, x1)
    xw, zw = -v.wheelbase, v.rear_r * .985
    R = v.rear_r + .040 * f.k
    yo = v.width / 2 - .012
    yi = v.width / 2 - v.rear_w - .02
    a0, a1 = -4, 186
    line = K.arc(xw, zw, R, a0, a1, pick(40, 16, 6))
    out_ = K.arc(xw, zw, R + .034 * f.k, a0, a1, pick(40, 16, 6))
    y0 = side(f.x(-2.7)) - .05
    for s in BOTH:                                                    # the black arch round the wheel, its inside
        b.add(X.slab("REAR FENDER", "blackpaint", np.concatenate([out_, line[::-1]]), SIDE, *sorted((s * y0, s * yo)), pick(.006, 0, 0), seg=pick(2, 1, 0) or 1))
        thin = K.arc(xw, zw, R + .014, a0, a1, pick(40, 16, 6))
        b.add(X.slab("REAR FENDER", "blackpaint", np.concatenate([thin, line[::-1]]), SIDE, *sorted((s * yi, s * (y0 + .01))), 0))
    # the side runs on under the cab: black louvres in it, the sill with its step
    zf = v.floor - .035
    ys = min(side(f.x(-2.4)), v.room[1] / 2 + .012)
    A = R + .034 * f.k
    belly = cross(rounded([(xw + .1, f.z(.56)), (f.x(-1.10), f.z(.56)), (f.x(-1.02), f.z(.70)), (f.x(-.98), zf), (xw + .1, zf)], [0, .05, .12, .03, 0], pick(5, 2, 1)))
    M = prism(belly - cross(K.circle(xw, zw, A - .01, pick(96, 48, 12))), SIDE, -ys, ys)
    b.add(solid("SILL", "body", M, 32))
    if near:
        for s in BOTH:
            q = rounded(f.P([(-1.50, .615), (-1.24, .615), (-1.33, .73), (-1.50, .73)]), .012, 3)
            b.add(X.slab("STEP HOLE", "dark", q, SIDE, *sorted((s * (ys - .002), s * (ys + .0015))), 0))
            xs0, xs1 = xw + A + .02, float(f.x(-1.06))
            b.add(X.slab("STEP", "blackpaint", [(xs0, f.z(.500)), (xs1, f.z(.500)), (xs1, f.z(.555)), (xs0, f.z(.555))], SIDE, *sorted((s * (ys - .20), s * (yo - .04))), .006, seg=1))
            if K.close():
                b.add(*(rbox("STEP TREAD", "greypaint", (.012, .13, .008), (x, s * (yo - .12), float(f.z(.555)) + .003), 0, 0) for x in np.linspace(xs0 + .04, xs1 - .04, 9)))
            yc = v.room[1] / 2
            for o in ([(-2.205, 1.510), (-2.03, 1.500), (-1.92, 1.455), (-1.865, 1.330), (-2.165, 1.330)], [(-2.150, 1.292), (-1.830, 1.292), (-1.785, 1.165), (-1.80, 1.135), (-2.03, 1.135), (-2.11, 1.180)]):
                q = f.P(o)
                q = q[q[:, 1] > v.floor + .02] if (q[:, 1] < v.floor + .02).any() else q
                if len(q) > 2:
                    p = rounded(q, .022, 4)
                    b.add(X.slab("SIDE VENT", "blackpaint", p, SIDE, *sorted((s * (yc - .003), s * (yc + .006))), pick(.003, 0, 0), seg=1))
                    if K.close():
                        lo, hi = p[:, 1].min(), p[:, 1].max()
                        for z in np.arange(lo + .018, hi - .010, .020):
                            for c in (cross(p).offset(-.014, m3.JoinType.Round) ^ m3.CrossSection([[(-99, z), (99, z), (99, z + .008), (-99, z + .008)]])).to_polygons():
                                b.add(X.slab("SIDE VENT", "dark", c, SIDE, *sorted((s * (yc + .005), s * (yc + .0068))), 0))
    if v.exhaust:                                                     # the pipe's thick black foot on the hood
        x, y, z = v.exhaust
        lo = float(f.z(1.58))
        b.add(revolve("EXHAUST CASE", "blackpaint", [(0, lo - .02), (.062, lo - .02), (.062, z + .20), (.052, z + .215), (0, z + .215)], pick(28, 12, 6), "z").moved(t=(x, y, 0)))
    return f


del TOP
