"""A wheel loader's two halves (task 0891f): the hood over the engine, the cast weight behind, the rear frame with its hinge; the front frame that carries the arms.

``Look`` = today's loader or one of the nineties. The numbers belong to a 12 t with tyres of 0.67 m; ``k`` = this one's size against that.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import _service
from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, revolve, solid
from ._kit import Bench, Body, Shape
from . import _loader20 as large
from . import loader_skins as skins, loader_small
from .bodies import SIZES

MITER, ROUND = m3.JoinType.Miter, m3.JoinType.Round


@dataclass(frozen=True)
class Look:
    slope: float = .16                                                # how much the hood falls to the back
    nose: float = .34                                                 # how round its rear edge is
    lean: float = .10                                                 # its rear face leans in
    edge: float = .075                                                # round along its sides
    weight: str = "greypaint"
    fender: str = "blackpaint"
    full: bool = True                                                 # fenders all the way over the rear wheels
    low: float = .30                                                  # how far the hood reaches under the cab's floor


NOW, OLD = Look(), Look(.04, .07, .02, .035, "body", "body", False, .12)


def groove(o, w=.005):
    """The gap round a cover."""
    c = cross(o)
    return c.offset(w / 2, ROUND, 2.0, 24) - c.offset(-w / 2, ROUND, 2.0, 24)


def fender(name, mat, x, z, R, a0, a1, y0, y1, t=.010, lip=.045, flat=()) -> list:
    """A sheet bent round a wheel from the angle ``a0`` to ``a1`` (degrees, 0 = forward), its outer edge turned down; ``y1`` = its outer edge."""
    n = pick(26, 11, 4)
    line = K.arc(x, z, R, a0, a1, n)
    if len(flat):
        line = np.concatenate([line, np.asarray(flat, float)])
    out_ = X.shifted(line, -t)                                        # (its line runs from the front over the top: right of it is outside)
    a, b = sorted((y0, y1))
    s = 1 if y1 > y0 else -1
    ps = [X.slab(name, mat, np.concatenate([line, out_[::-1]]), SIDE, a, b, pick(.004, 0, 0), seg=1)]
    if X.near() and lip:
        inner = X.shifted(line, lip)
        ps.append(X.slab(name, mat, np.concatenate([inner, out_[::-1]]), SIDE, *sorted((y1, y1 - s * .012)), pick(.004, 0, 0), seg=1))
    return ps


def louvres(name, x0, x1, z0, z1, n, y, s, deep=.022) -> list:
    """Slats in a pocket on a side: it looks to ``s``."""
    out = [X.slab(name, "dark", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], SIDE, *sorted((y - s * deep, y - s * (deep - .002))), 0)]
    if K.close():
        h = (z1 - z0) / n
        for i in range(n):
            z = z0 + h * (i + .5)
            out.append(X.slab(name, "blackpaint", [(x0, z - h * .30), (x1, z - h * .30), (x1, z - h * .30 + .003), (x0, z - h * .30 + .003)], SIDE, *sorted((y - s * deep, y - s * .002)), 0).moved(t=(0, 0, 0)))
            out.append(X.slab(name, "blackpaint", [(x0, z - h * .28), (x1, z - h * .28), (x1, z + h * .20), (x0, z + h * .20)], SIDE, *sorted((y - s * .006, y - s * .003)), 0))
    return out


def grille(x, y0, y1, z0, z1, way=-1, lean=0.0, n=9) -> list:
    """The cooler's grille on the back: a mesh of bars before the dark, the fan's ring behind it."""
    out = [rbox("COOLER", "dark", (.004, y1 - y0, z1 - z0), (x - way * .045, (y0 + y1) / 2, (z0 + z1) / 2), 0, 0)]
    if not X.near():
        return out
    for z in np.linspace(z0, z1, pick(n * 2, 7, 3))[1:-1]:
        out.append(rbox("GRILLE", "blackpaint", (.010, y1 - y0, .007 if K.close() else .02), (x - way * .012, (y0 + y1) / 2, z), 0, 0))
    for y in np.linspace(y0, y1, pick(n + 2, 4, 2))[1:-1]:
        out.append(rbox("GRILLE", "blackpaint", (.008, .010, z1 - z0), (x - way * .021, y, (z0 + z1) / 2), 0, 0))
    R = np.array([[math.cos(lean), 0, -math.sin(lean)], [0, 1.0, 0], [math.sin(lean), 0, math.cos(lean)]])
    at = np.array([x, 0, (z0 + z1) / 2])
    return [p.moved(R, at - R @ at) for p in out] if lean else out


def ladder(x0, x1, y, z0, z1, s, n=3, mat="blackpaint", last=None) -> list:
    """Steps up to the cab: two cheeks and treads that hold a boot, the lowest on rubber (``mat``: today's are in the machine's colour, open between, the lowest in red)."""
    out = []
    lean, slim = .05, mat != "blackpaint"
    d = .055 if slim else .10
    for x in (x0, x1):
        o = [(y + s * d + s * lean, z0 - .02), (y + s * d, z1), (y - s * d, z1), (y - s * d + s * lean, z0 - .02)]
        if slim and last:                                             # its lowest part hangs on rubber
            q = lambda z: s * lean * (z1 - z) / (z1 - z0 + .02)       # noqa: E731
            zc = z0 + .26 * (z1 - z0)
            out.append(X.slab("STEP STRAP", "rubber", [(y + s * d * .8 + q(z0 - .02), z0 - .02), (y + s * d * .8 + q(zc), zc + .04), (y - s * d * .8 + q(zc), zc + .04), (y - s * d * .8 + q(z0 - .02), z0 - .02)], FRONT, x - .004, x + .004, 0))
            o = [(y + s * d + q(zc), zc), (y + s * d, z1), (y - s * d, z1), (y - s * d + q(zc), zc)]
        out.append(X.slab("STEP", mat, rounded(K._ccw(o), .02, pick(3, 1, 1)), FRONT, x - .006, x + .006, pick(.002, 0, 0), seg=1))
    for i, z in enumerate(np.linspace(z0, z1 - (.12 if not slim else .02), n)):
        yy = y + s * lean * (1 - (z - z0) / max(z1 - z0, .1))
        m = last if last and not i else mat
        w = .19 if not slim else .15
        out.append(rbox("STEP", m, (x1 - x0, w, .022 if not slim else .032), ((x0 + x1) / 2, yy, z), .004 if slim and K.close() else 0, 1 if slim and K.close() else 0))
        if K.close():
            out += [rbox("STEP TREAD", "greypaint" if not slim else m, (.020, w - .02, .010), (x, yy, z + (.014 if not slim else .019)), 0, 0) for x in np.linspace(x0 + .03, x1 - .03, 7)]
    return out


def rail(P, r=.016, bend=.05, mat="blackpaint") -> list:
    from ..machines import bent
    q = bent([tuple(p) for p in P], bend, pick(8, 8, 1)) if X.near() else P
    return [tube("HAND RAIL", mat, q, r, pick(10, 5, 3))]


def ears(name, mat, x0, x1, half, z, t, pin_x, r) -> list:
    """A hinge plate lying flat, its end round about the pin."""
    s = 1 if pin_x > x0 else -1
    o = np.concatenate([[(x0, -half), (x0, half)] if s < 0 else [(x0, half), (x0, -half)], np.stack([pin_x + s * r * 1.9 * np.cos(q := np.linspace(-math.pi / 2, math.pi / 2, pick(16, 7, 3))), r * 1.9 * np.sin(q)], 1)[:: 1 if s > 0 else -1]])
    return [X.slab(name, mat, K._ccw(cross(o).hull().to_polygons()[0]), TOP, z - t / 2, z + t / 2, pick(.006, 0, 0), seg=1)]


def chassis(b, v, k, cab, xw, zw, yf):
    """What one sees between a compact loader's wheels: two plates, the engine, the hinge with its pins."""
    z0, z1 = v.under + .10 * k, v.floor - .10 * k
    xf = v.waist - .30 * k
    side = rounded([(v.rear + .55 * k, z0 + .06 * k), (xf, z0), (xf, z1), (v.rear + .55 * k, z1)], .03, pick(4, 1, 1))
    for s in BOTH:
        b.add(X.slab("REAR FRAME", "chassis", side, SIDE, *sorted((s * (yf - .020), s * (yf + .006))), pick(.004, 0, 0), seg=1))
        b.add(rbox("CYLINDER FOOT", "chassis", (.12 * k, .10 * k, .035 * k), (xf - .10 * k, s * (yf + .055 * k), (z0 + z1) / 2 + .06 * k), 0, 0), rbox("CYLINDER FOOT", "chassis", (.12 * k, .10 * k, .035 * k), (xf - .10 * k, s * (yf + .055 * k), (z0 + z1) / 2 - .06 * k), 0, 0))
    b.add(rbox("ENGINE", "dark", (xf - v.rear - .75 * k, 2 * yf - .06, z1 - z0 - .10 * k), ((xf + v.rear + .55 * k) / 2, 0, (z1 + z0) / 2), 0, 0), rbox("REAR FRAME", "chassis", (.05, 2 * yf, z1 - z0), (xf + .01, 0, (z0 + z1) / 2), 0, 0))
    b.add(rbox("PLATFORM", "chassis", (cab[1] - cab[0] - .10, v.room[1] - .12, .05), ((cab[0] + cab[1]) / 2, 0, v.floor - .03), 0, 0))
    rp = .058 * k
    up, lo = min(min(zw + .24 * k, v.floor - .16 * k) - .02, v.floor - .22 * k), v.under + .18 * k
    for z in (up + .055 * k, up - .055 * k, lo + .055 * k, lo - .055 * k):
        b.add(*ears("HINGE PLATE", "chassis", xf, 0, yf * .72, z, .030 * k, v.waist, rp))
    for z in (up, lo):
        b.add(tube("HINGE PIN", "castiron", [(v.waist, 0, z - .115 * k), (v.waist, 0, z + .115 * k)], rp, pick(24, 10, 5)))


def rear(look):
    @drawn
    def make(v):
        b, W, wb, k = Bench(v), v.width, v.wheelbase, v.tyre_r / .67
        L = look
        R, w2 = v.rear_r, v.rear_w
        xw, zw = -wb, R * .985
        x1 = v.seat[0] - v.room[0] / 2 - .035                         # the cab's back
        cab = (x1 + .035, v.seat[0] + v.room[0] / 2)
        x0 = v.rear
        yh = min(W / 2 - w2 - .035, .70 * k)
        zb, zt = v.floor - L.low * k, v.deck
        rails = x1 - x0 > 1.2 * k                                     # a short hood is reached from the ground
        if L is NOW:                                                  # today's: ``loader_skins``
            small = v.lifts < 8                                       # a compact one: ``loader_small``
            if small:
                loader_small.skin(b, v, x1, cab[1])
                yf = min(.40 * k, W / 2 - w2 - .10)
                chassis(b, v, k, cab, xw, zw, yf)
                return b.done()
            f_ = skins.skin(b, v, x1)
            zb, yh, gy = float(f_.z(1.225)), .585 * f_.W, 0.0
            yw, xr, zc, zu = 1.19 * f_.W, float(f_.x(-4.64)), float(f_.z(1.5)), float(f_.z(.85))
            near = X.near()
        else:
            # ---- the hood
            P = [(x1, zb), (x1, zt), (x0 + .45 * k, zt - L.slope * k * .75), (x0 + L.lean * k, zt - (L.slope + .30) * k), (x0 + .02, zb)]
            n, g = pick(10, 5, 1), pick(6, 3, 1)
            e = L.edge * k
            far = 2.5 * e                                                 # drawn on past the cab and below, cut off there: two plain edges
            slope = (P[2][1] - P[1][1]) / (P[2][0] - P[1][0])
            d = (P[3][0] - P[4][0]) / (P[3][1] - P[4][1])
            P_ = [(x1 + far, zb - far), (x1 + far, zt + slope * far), P[2], P[3], (P[4][0] - d * far, zb - far)]
            rr = [1.2 * e, 1.2 * e, L.nose * k * 1.6, L.nose * k, 1.2 * e]
            M = X.cushion(P_, rr, SIDE, -yh, yh, e, n, g) ^ m3.Manifold.cube((x1 - x0 + 1, 2 * W, zt - zb + 1)).translate((x0 - 1, -W, zb))
            curve = X.Curve(P_, rr, SIDE, -yh, yh, e)
            near = X.near()
            gz0, gz1, gy = zb + .10 * k, zt - (L.slope + .24) * k, yh - .15 * k
            la = (x0 + .54 * k, x1 - .18 * k)
            lz = (zb + .14 * k, zb + .42 * k)
            if near:
                rear_face = lambda z: x0 + .02 + (z - zb) / (P[3][1] - zb) * (L.lean * k - .02)      # noqa: E731
                M = M - prism(cross(rounded([(-gy, gz0), (gy, gz0), (gy, gz1), (-gy, gz1)], .05 * k, pick(6, 3, 1))), FRONT, x0 - .2, x0 + .10 * k)
                for s in BOTH:
                    y = s * yh
                    for a, c in (la,):
                        M = M - prism(cross(rounded([(a, lz[0]), (c, lz[0]), (c, lz[1]), (a, lz[1])], .02, pick(4, 1, 1))), SIDE, *sorted((y - s * .024, y + s * .1)))
                    if K.close():                                         # the gaps round the big side cover, and where the hood opens
                        o = rounded([(x0 + .46 * k, zb + .06 * k), (x1 - .08 * k, zb + .06 * k), (x1 - .08 * k, zt - .13 * k), (x0 + .62 * k, zt - (L.slope + .11) * k), (x0 + .46 * k, zt - (L.slope + .24) * k)], .05, 5)
                        M = M - prism(groove(o), SIDE, *sorted((y - s * .010, y + s * .1)))
                if K.close():
                    M = M - prism(cross([(x1 - .070 * k, -2), (x1 - .070 * k + .005, -2), (x1 - .070 * k + .005, 2), (x1 - .070 * k, 2)]), TOP, zt - .010, zt + .1)
            b.add(X.true(solid("HOOD", "body", M, 32), curve))
            lean = math.atan2(L.lean * k - .02, P[3][1] - zb)
            b.add(*grille(x0 + .02 + (L.lean * k - .02) * ((gz0 + gz1) / 2 - zb) / (P[3][1] - zb) + .012, -gy, gy, gz0, gz1, -1, -lean if near else 0))
            for s in BOTH:
                if near:
                    for a, c in (la,):
                        b.add(*louvres("LOUVRE", a, c, *lz, 6, s * yh, s))
                if K.close():                                             # latches, hinges, a lifting eye on top
                    x, z = x0 + .52 * k, zb + .50 * k
                    b.add(X.slab("COVER LATCH", "blackpaint", rounded([(x - .022, z - .04), (x + .022, z - .04), (x + .022, z + .04), (x - .022, z + .04)], .010, 3), SIDE, *sorted((s * (yh - .004), s * (yh + .006))), .003))
                    xb, xf = x0 + .60 * k, x1 - (.36 * k + .05 if rails else .12 * k)              # behind the rail's foot, over the louvres, under the cover's edge
                    seam = lambda q: float(np.interp(q, [x0 + .46 * k, x0 + .62 * k, x1 - .08 * k], [zt - (L.slope + .24) * k, zt - (L.slope + .11) * k, zt - .13 * k]))      # noqa: E731
                    low = lz[1] + .035 * k
                    xb = next((q for q in np.linspace(xb, xf - .10, 12) if (seam(q) - .025 * k - low) * 3.2 >= min(xf - q, .15 * k * 3.2)), xb)
                    b.add(*X.badge(f"FR {v.lifts:.0f}", xb, xf, low, seam(xb) - .025 * k, s * yh, s, .15 * k))
            # ---- on the hood: the air filter's cap
            if near:
                at = (x1 - .30 * k, .22 * k, zt - .10 * k)
                b.add(revolve("AIR CLEANER", "plastic", [(0, .20 * k), (.075 * k, .195 * k), (.098 * k, .17 * k), (.098 * k, .12 * k), (.072 * k, .105 * k), (.060 * k, .09 * k), (.060 * k, 0), (0, 0)], pick(24, 12, 6), "z").moved(t=at))
            # ---- the cast weight behind
            zu = v.under + .06 * k
            yw = min(W / 2 - .10, 1.02 * k)
            xr = min(xw - R - .06, x0 + .85 * k)                          # behind the wheels
            o = [(x0 + .015, -yw * .80), (x0 + .015, yw * .80), (x0 + .17 * k, yw), (xr, yw), (xr, -yw), (x0 + .17 * k, -yw)]
            zc = zb - .012
            w0 = X.cushion(o, [.14 * k, .14 * k, .16 * k, .05, .05, .16 * k], TOP, zu, zc, (.05 * k, .022), pick(10, 8, 1), pick(6, 4, 1))
            cw = X.Curve(o, [.14 * k, .14 * k, .16 * k, .05, .05, .16 * k], TOP, zu, zc, (.05 * k, .022))
            if near:
                w0 = w0 - prism(cross(rounded([(-.13 * k, zu + .10 * k), (.13 * k, zu + .10 * k), (.13 * k, zu + .30 * k), (-.13 * k, zu + .30 * k)], .02, 3)), FRONT, x0 - .1, x0 + .16 * k)
            b.add(X.true(solid("COUNTERWEIGHT", L.weight, w0, 32), cw))
            if near:
                b.add(rbox("TOW POCKET", "dark", (.004, .26 * k, .20 * k), (x0 + .158 * k, 0, zu + .20 * k), 0, 0), tube("TOW PIN", "steel", [(x0 + .08 * k, 0, zu + .06 * k), (x0 + .08 * k, 0, zu + .34 * k)], .022 * k, pick(16, 7, 4)))
                b.add(*few(tube("TOW PIN", "steel", [(x0 + .08 * k, 0, zu + .34 * k), (x0 + .08 * k, 0, zc + .02), (x0 + .08 * k, .05 * k, zc + .05), (x0 + .08 * k, .10 * k, zc + .02)], .010, 6)))
            # ---- rear lamps, reflectors, the plate's place
            for s in BOTH:
                y = s * (gy + (yh - gy) * .52)
                z = gz0 + .16 * k
                xl = x0 + .02 + (L.lean * k - .02) * (z - zb) / (P[3][1] - zb)
                if near:
                    b.add(rbox("REAR LAMP", "blackpaint", (.030, .095, .25), (xl - .002, y, z), .010 if K.close() else 0, 1 if K.close() else 0))
                for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                    if near:
                        b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.012, .078, .068), (xl - .018, y, z - .080 + .080 * i), (-1, 0, 0), .006, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
                b.add(*few(X.slab("REFLECTOR", "lens_red", K.circle(s * (yw * .66), zu + .22 * k, .035, 20), FRONT, x0 + .008, x0 + .013, .002)))
        # ---- the frame: two long plates, the engine between them, the hinge in front
        yf = min(.40 * k, W / 2 - w2 - .10)
        zf = (v.under + .12 * k, min(zw + .24 * k, v.floor - .16 * k))
        xf = v.waist - .34 * k
        side = rounded([(x0 + .5 * k, zf[0] + .12 * k), (xf, zf[0]), (xf, zf[1]), (x0 + .5 * k, zf[1] - .02)], .03, pick(4, 1, 1))
        for s in BOTH:
            b.add(X.slab("REAR FRAME", "chassis", side, SIDE, *sorted((s * (yf - .022), s * (yf + .008))), pick(.004, 0, 0), seg=1))
            if near:
                b.add(rbox("AXLE PIVOT", "castiron", (.30 * k, .06, .24 * k), (xw, s * (yf + .03), zw + .16 * k), 0, 0))
        b.add(rbox("ENGINE", "dark", (x1 - x0 - .6 * k, 2 * yf - .06, zb + .1 - zf[0] - .1 * k), ((x1 + x0 + .5 * k) / 2, 0, (zb + .1 + zf[0] + .1 * k) / 2), 0, 0), rbox("REAR FRAME", "chassis", (.05, 2 * yf, zf[1] - zf[0]), (xf + .01, 0, (zf[0] + zf[1]) / 2), 0, 0))
        b.add(rbox("GEARBOX", "castiron", (cab[1] - x1 - .55 * k, .9 * yf, .5 * k), ((cab[1] + x1) / 2 - .25 * k, 0, (zf[0] + zf[1]) / 2), .05 if K.close() else 0, 1 if K.close() else 0))
        # the hinge: a pair of plates above and one below, the pins
        rp = .058 * k
        up, lo = min(zf[1] - .02, v.floor - .22 * k), zf[0] + .06 * k
        for z in (up + .055 * k, up - .055 * k, lo + .055 * k, lo - .055 * k):
            b.add(*ears("HINGE PLATE", "chassis", xf, 0, yf * .72, z, .030 * k, v.waist, rp))
        pin_half = (.083 if v.full and v.lifts == 20 else .115) * k
        for z, h in ((up, pin_half), (lo, pin_half)):
            b.add(tube("HINGE PIN", "castiron", [(v.waist, 0, z - h), (v.waist, 0, z + h)], rp, pick(24, 10, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(v.waist, 0, rp * 1.7, 24), TOP, z + .070 * k, z + .088 * k, .004), *[X.screw((v.waist + rp * 1.25 * math.cos(a), rp * 1.25 * math.sin(a), z + .088 * k), (0, 0, 1), .014 * k) for a in np.radians(range(20, 380, 60))]))
        # On the 20 t the steering pair sits under the bottom hinge.
        if v.lifts == 20:
            large.rear(b, v)
        for s in BOTH if v.lifts != 20 else ():
            b.add(rbox("CYLINDER FOOT", "chassis", (.12 * k, .10 * k, .035 * k), (xf - .10 * k, s * (yf + .055 * k), (up + lo) / 2 + .06 * k), 0, 0), rbox("CYLINDER FOOT", "chassis", (.12 * k, .10 * k, .035 * k), (xf - .10 * k, s * (yf + .055 * k), (up + lo) / 2 - .06 * k), 0, 0))
        # ---- under the cab: its platform on rubber feet, the boxes to both sides, the steps
        zp = v.floor - .05 * v_h(v)
        c, half = v.seat[1], v.room[1] / 2
        b.add(X.slab("PLATFORM", "chassis", rounded([(cab[0] + .02, c - half + .02), (cab[1] - .04, c - half + .02), (cab[1] - .04, c + half - .02), (cab[0] + .02, c + half - .02)], .04, pick(4, 1, 1)), TOP, zp - .055, zp + .012, pick(.005, 0, 0), seg=1))
        # Keep the forward isolators and their crossmember aft of the valve bank at both locks.
        beam_end = min(cab[1]-.05, v.waist+.04) if v.lifts == 20 and L is NOW else cab[1]-.05
        for x in (cab[0] + .16, beam_end - .17):
            for s in BOTH:
                if near:
                    b.add(X.turned("CAB FOOT", "rubber", [(0, 0), (.055 * k, 0), (.055 * k, .03), (.04 * k, .05), (.055 * k, .07), (0, .07)], pick(16, 8, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (x, s * yf * .9, zp - .125)))
        start = cab[0]+.05
        b.add(rbox("CAB BEAM", "chassis", (beam_end-start, 2*yf, .05), ((start+beam_end)/2, 0, zp-.15), 0, 0))
        b.add(*(rbox("CAB POST", "chassis", (.10 * k, 2 * yf, max(zp - .15 - zf[1], .02) + .04), (x, 0, (zp - .15 + zf[1]) / 2), 0, 0) for x in (cab[0] + .16, xf - .04)))
        xs0, xs1 = xw + R + .10 * k, v.waist - .22 * k               # free of the rear wheel and of the front one when it bends
        ys = min(W / 2 - .10, half + .12)
        zs = max(.42, v.under)
        if xs1 - xs0 > .20:
            if L is NOW:
                skins.steps(b, v, f_, xs0, xs1, ys, zs, zp, yf)
            else:
                b.add(*ladder(xs0, xs1, ys, zs + .02, zp, 1, max(2, round((zp - zs) / .34))))
                b.add(*(rbox("STEP BRACKET", "chassis", (.05, ys - yf + .02, .05), (x, (ys + yf) / 2, zp - .10), 0, 0) for x in (xs0 + .02, xs1 - .02)))
                for s in BOTH:                                            # tank and batteries
                    ya, yb = sorted((s * (yf + .03), s * (ys - .13 if s > 0 else ys)))
                    if yb - ya > .10:
                        b.add(X.pressed("TANK" if s < 0 else "BATTERY BOX", "chassis" if s > 0 else "blackpaint", [(xs0 + .01, zs + .16 * k), (xs1, zs + .16 * k), (xs1, zp - .075), (xs0 + .01, zp - .075)], .05, SIDE, ya, yb, .025, pick(5, 2, 1), pick(3, 1, 1)))
                        if s < 0:
                            b.add(*few(X.turned("TANK CAP", "blackpaint", [(0, 0), (.055, 0), (.055, .028), (.046, .040), (0, .040)], 20).moved(np.array([[1.0, 0, 0], [0, 0, 1], [0, -1.0, 0]]) @ np.array([[1.0, 0, 0], [0, 0, 1], [0, -1.0, 0]]), ((xs0 + xs1) / 2, ya + .001, zp - .24 * k))))
        # ---- the rear fenders
        a1 = 158 if L.full else 118
        yi = min(yh - .005, W / 2 - w2 - .04)
        for s in BOTH if L is not NOW else ():
            b.add(*fender("REAR FENDER", L.fender, xw, zw, R + .075 * k, 38, a1, s * yi, s * (W / 2 + .005), flat=() if L.full else [(x0 + .75 * k, zb - .02)]))
        if near and rails and L is not NOW:                                            # walkway plates beside the hood, a rail on both sides
            for s in BOTH:
                b.add(*rail([(x1 - .05, s * (yh - .02), zt - .30 * k), (x1 - .05, s * (yh + .08), zt - .24 * k), (x1 - .05, s * (yh + .08), zt + .30 * k), (x1 - .36 * k, s * (yh + .08), zt + .26 * k), (x1 - .36 * k, s * (yh + .08), zt - .26 * k), (x1 - .36 * k, s * (yh - .02), zt - .32 * k)]))
        b.boxes = b.boxes if L is NOW else [((x1 - x0, 2 * yh, zt - zb), ((x1 + x0) / 2, 0, (zt + zb) / 2)), ((xr - x0, 2 * yw, zc - zu), ((x0 + xr) / 2, 0, (zc + zu) / 2))]
        if L is NOW and v.full and v.lifts == 20 and v.drive == "diesel":
            _service.loader_frame(b, v, xf, yf, (up+lo)/2)
        return b.done()
    return make


def v_h(v):
    return v.top - v.floor


def front(look):
    @drawn
    def make(v):
        b, W, k = Bench(v), v.width, v.tyre_r / .67
        R, w1 = v.tyre_r, v.tyre_w
        (ax, _y, az), w = v.arm, v.arm_wide / 2
        zw = R * .985
        u = v.under + .06 * k
        s_ = v.tyre_r / .75
        y = w - .035 * s_ - .045                                      # just inside the arms
        t = .016 * k
        near = X.near()
        x0, x1 = v.waist + .16 * k, v.nose
        xc = x1 - (.56 if v.lifts == 20 else .30) * k                                             # open in front: the bucket's link comes down there
        # ---- the two tall plates with the arms' and the cylinders' eyes
        heavy = v.lifts == 20
        zc = az + large.LIFT_BASE[1] if heavy else az - .62 * (math.hypot(v.face - ax, az) / 2.45)
        o = [(x0, u + .06 * k), (x1 - .06 * k, u), (x1, u + .10 * k), (x1 - .02 * k, u + .28 * k), (ax + .40 * k, zw + .26 * k), (ax + .19 * k, az + .05 * k), (ax + .02 * k, az + .185 * k), (ax - .165 * k, az + .06 * k), (ax - .195 * k, v.floor - .02), (ax - .30 * k, min(v.floor - .20 * k, zw + .62 * k)), (x0 + .06 * k, zw + .30 * k), (x0, zw + .22 * k)]
        rr = np.array([.04, .05, .05, .20, .35, .14, .17, .14, .30, .20, .10, .04]) * k
        hole = rounded([(ax - .02 * k, zw + .47 * k), (ax + .16 * k, zw + .45 * k), (ax + .02 * k, az - .24 * k), (ax - .10 * k, az - .24 * k)], .05 * k, pick(5, 2, 1))
        for q in BOTH:
            b.add(X.slab("FRONT FRAME", "body", rounded(o, rr, pick(8, 3, 1)), SIDE, *sorted((q * (y - t), q * (y + t))), pick(.006, 0, 0), seg=1, holes=[hole] if near else ()))
            b.add(*(X.flat([X.boss("PIN EYE", (ax, q * (y + .004), az), t + .016, .115 * k), X.boss("PIN EYE", (ax if heavy else ax + .02 * s_, q * (y - .01), zc), t + .02, .10 * k)]) if near else ()))
        b.add(X.slab("FRONT FRAME", "body", [(x0, u + .06 * k), (xc - .06 * k, u + .01 * k), (xc, u + .02 * k), (xc, u + .05 * k), (x0, u + .10 * k)], SIDE, -y, y, pick(.004, 0, 0), seg=1), rbox("FRONT FRAME", "body", (.035, 2 * y, .18 * k), (xc - .05 * k, 0, u + .10 * k), 0, 0), rbox("FRONT FRAME", "body", (.035, 2 * y, max((zh := min(az - .36 * k, v.floor - .13 * k)) - zw - .1 * k, .1)), (x0 + .30 * k, 0, (zh + zw + .1 * k) / 2), 0, 0))
        if heavy:
            large.tower(b, v, y)
        else:
            b.add(tube("CROSS TUBE", "body", [(ax - .02 * s_, -y, az - .14 * k), (ax - .02 * s_, y, az - .14 * k)], .055 * k, pick(20, 9, 5)))
        # the tipping cylinder's foot between them
        for q in BOTH if not heavy else ():
            b.add(X.slab("CYLINDER FOOT", "body", rounded([(ax - .16 * k, az - .22 * k), (ax + .12 * k, az - .22 * k), (ax + .08 * k - .02 * s_, az + .12 * s_ + .085 * k), (ax - .08 * k - .02 * s_, az + .12 * s_ + .085 * k)], .06 * k, pick(6, 2, 1)), SIDE, *sorted((q * .095 * k, q * .125 * k)), pick(.004, 0, 0), seg=1))
        if near and not heavy:
            b.add(*X.flat(X.pin("CYLINDER PIN", (ax - .02 * s_, 0, az + .12 * s_), .145 * k, .038 * k, 1, 90)))
            for q in BOTH:
                b.add(*X.flat(X.pin("ARM PIN", (ax, 0, az), w + .075 * k, .052 * k, q, 100, side=(q,)) if q > 0 else ()))
                b.add(*few(X.bead(K.arc(ax, az, .118 * k, 180, 340, 14), q * (y + t), 1, q, .006)))
        # ---- the hinge
        up, lo = min(min(zw + .24 * k, v.floor - .16 * k) - .02, v.floor - .22 * k), v.under + .12 * k + .06 * k
        for z in (up, lo):
            b.add(*ears("HINGE PLATE", "body", x0 + .10 * k, 0, y * .80, z, .062 * k, v.waist, .058 * k))
        if heavy and v.full:
            mid, web = (up+lo)/2, x0+.05*k
            outline = [(-y,lo-.08*k),(y,lo-.08*k),(y,up+.08*k),(-y,up+.08*k)]
            b.add(X.slab("FRONT FRAME", "body", outline, FRONT, web-.0175,web+.0175,.004,
                         holes=[K.circle(0,mid,.066,32)]))
            b.add(tube("FRONT PROPELLER SHAFT", "steel", [(v.waist,0,mid),(-.21,0,zw)],.031,20),
                  tube("UNIVERSAL JOINT", "forged", [(v.waist,-.049,mid),(v.waist,.049,mid)],.037,20))
        else:
            b.add(rbox("FRONT FRAME", "body", (.035, 2 * y, up - lo + .16 * k), (x0 + .05 * k, 0, (up + lo) / 2), 0, 0))
        # ---- fenders on their arms, the lamps on posts beside them
        yi, yo = y + .16 * k, W / 2 + .005
        yi = min(max(W / 2 - w1 - .04, w + .10 * k), yo - .1)
        for q in BOTH:
            b.add(*fender("FRONT FENDER", look.fender, 0.0, zw, R + .075 * k, 55, 168, q * yi, q * yo))
            if near:
                b.add(rbox("FENDER ARM", "blackpaint", (.05 * k, yi - y + .10, .07 * k), (-(R + .070 * k) * .866, q * (yi + y) / 2, zw + (R + .070 * k) * .5), 0, 0))
                zt = zw + R + .075 * k
                xp, yp = .02, W / 2 - w1 * .72
                if heavy:
                    zt += .056 if K.close() else 0
                    if K.close():
                        b.add(rbox("POST FOOT", "blackpaint", (.105, .087, .108), (xp-.12, q*yp, zt-.065), .008, 1))
                        for dx in (-.034, .034):
                            b.add(*X.screw((xp-.12+dx, q*yp, zt-.011), (0,0,1), .012))
                b.add(*X.flat([tube("LAMP POST", "blackpaint", K.through([(xp - .12, q * yp, zt - .02), (xp - .12, q * yp, zt + .12 * k), (xp - .06, q * yp, zt + .21 * k)], pick(.02, .03, .5)), .020, pick(10, 5, 3))]))
                lamp(b, xp, q * yp, zt + .27 * k, q, .19 * k ** .5, heavy)
        b.boxes = [((x1 - x0, 2 * y, az - u), ((x1 + x0) / 2, 0, (az + u) / 2))]
        return b.done()
    return make


def lamp(b, x, y, z, s, w=.19, heavy=False):
    """A head lamp in its case with the turn lamp outside."""
    h = w * .78
    c = "L" if s > 0 else "R"
    b.add(X.pressed("HEAD LAMP CASE", "plastic", [(x - .11, z - h * .42), (x, z - h / 2 - .012), (x + .008, z + h / 2 + .012), (x - .09, z + h * .46)], [.03, .012, .012, .04], SIDE, y - w / 2 - .012, y + w / 2 + .012, .012, pick(5, 2, 1), pick(3, 1, 1)))
    m = Model([])
    with X.level("close" if K.close() else "light"):
        K.work_lamp(m, f"dipped.{c}", (x + (.035 if heavy else .016), y, z), (1, 0, 0), (w, h, .05), "dipped", bow=False)
    if heavy and K.close():
        # Fluted lens around the recessed cups, over the clear cover.
        for dz in (-1, 1):
            b.add(rbox("LENS RIM", "lens_white", (.003, w - .03, .009), (x+.035, y, z+dz*(h/2-.016)), .001, 1))
    b.out += m.parts
    b.lamps += m.lamps
    b.add(rbox("TURN LAMP CASE", "plastic", (.07, .05, h * .7), (x - .045, y + s * (w / 2 + .036), z), 0, 0))
    b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.012, .042, h * .6), (x - .008, y + s * (w / 2 + .036), z), (1, 0, 0), .004, "lens_amber", function="left" if s > 0 else "right")


MODULES = (
    Body("loader", "Loader's two halves", rear(NOW), weight=5, version=3, full=True, fields=_service.COVERS, asks=(*SIZES, "drive", "waist", "lifts", "top", "exhaust"), base="loader_front"), Shape("loader_front", "Loader's front half", front(NOW), full=True, version=3, asks=(*SIZES, "waist", "face", "lifts")),
    Body("loader_old", "Of the nineties", rear(OLD), weight=1, asks=(*SIZES, "waist", "lifts", "top"), base="loader_front_old"), Shape("loader_front_old", "Front half of the nineties", front(OLD), asks=(*SIZES, "waist", "face", "lifts")))

del MITER
