"""The two halves of a dumper that bends (task 0891f): in front the bonnet, the wings, the bumper and the cab's platform; behind the long frame with its hinge,
the rocking beams over the two axles, the cylinders' feet and the rear lamps. ``dumper_beds`` puts the body on it.

``Look`` = today's or one of the nineties. The numbers belong to a 25 t with tyres of 0.81 m; ``k`` = this one's size against that.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid
from . import earth_cabs
from ._kit import Bench, Body, Run, Shape
from .bodies import SIZES
from .earth_wheels import six
from .loader_bodies import grille, groove, ladder, louvres, rail
from .runs import ROWS

ASKS = (*SIZES, "n", "waist", "lifts", "top", "room")


@dataclass(frozen=True)
class Look:
    fall: float = .40                                                 # how much the bonnet falls to its nose
    nose: tuple = (1.1, .20)                                          # the radii where the top bends down, and at the foot of the face
    edge: float = .13                                                 # round along its sides
    lean: float = .16                                                 # the face leans back
    taper: float = .10                                                # how much narrower the nose is, share per metre
    wing: float = .10                                                 # the wings' corners
    badge: float = .15


NOW, OLD = Look(), Look(.22, (.10, .04), .035, .03, .0, .03, .13)


def tapered(ps, x0, a):
    """Pieces made narrower towards the front from ``x0`` on: ``a`` = share per metre. Their shine goes along."""
    out = []
    for p in X.flat(ps):
        f = 1 - a * np.maximum(p.V[:, 0] - x0, 0)
        d = np.where(p.V[:, 0] > x0, -a, 0.0)
        V, N = p.V.copy(), p.N.copy()
        N[:, 0] = N[:, 0] - N[:, 1] * p.V[:, 1] * d / f
        N[:, 1] = N[:, 1] / f
        V[:, 1] *= f
        out.append(replace(p, V=V, N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)))
    return out


def head_lamp(b, x, y, z, s, w, h, names=("dipped", "main")):
    """Two lamps beside each other behind a bezel, the turn lamp outside; it looks forward from the face at ``x``."""
    c = "L" if s > 0 else "R"
    o = rounded([(y - w / 2, z - h / 2), (y + w / 2, z - h / 2), (y + w / 2, z + h / 2), (y - w / 2, z + h / 2)], .03, pick(5, 1, 1))
    b.add(X.slab("HEAD LAMP CASE", "gloss", o if X.near() else [(y - w / 2, z - h / 2), (y + w / 2, z - h / 2), (y + w / 2, z + h / 2), (y - w / 2, z + h / 2)], FRONT, x - .05, x + .006, pick(.005, 0, 0), seg=1))
    for i, n in enumerate(names):
        yy = y + s * (-.5 + .62 * i + .04) * w * .52
        b.lamp("HEAD LAMP", f"{n}.{c}", n, (.014, w * .29, h * .62), (x + .010, yy, z), (1, 0, 0), .010, "lens_white")
    b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.014, w * .17, h * .62), (x + .010, y + s * w * .37, z), (1, 0, 0), .008, "lens_amber", function="left" if s > 0 else "right")


def aerial(b, v, look):
    """The cab's aerial at Normal, where the cab leaves its own out: the machine is as high there as at Close-up."""
    if X.near() and not K.close():
        f = earth_cabs.Cab(v, look)
        x, y = earth_cabs.roof_line(f)[0], f.c - f.w - look.over[2] + .10
        b.add(tube("AERIAL", "blackpaint", [(x + .09, y, v.top - .03), (x + .09, y, v.top + .03), (x + .02, y, v.top + .34)], [.014, .008, .003], 4))


def front(look):
    L = look

    @drawn
    def make(v):
        b, W, k, near = Bench(v), v.width, v.tyre_r / .81, X.near()
        R, zw = v.tyre_r, v.tyre_r * .985
        yi = W / 2 - v.tyre_w                                         # the tyre's inner side
        x1 = v.seat[0] + v.room[0] / 2                                # the cab's front
        x0 = x1 - v.room[0]
        half = v.room[1] / 2
        zf, zt, xn = v.floor, v.deck, v.nose
        n, g = pick(10, 5, 1), pick(6, 3, 1)
        # ---- the bonnet: it falls to the front, its face stands over the bumper
        xa = x1 + .035                                                # free of the cab, a rubber between
        xf, zb = xn - .10 * k, 1.06 * k
        P = [(xa, zb), (xf, zb), (xf - L.lean * k, zt - (L.fall + .18) * k), (xf - (L.lean + .20) * k, zt - L.fall * k), (xa, zt)]
        far, e = .4 * k, L.edge * k
        slope = (P[3][1] - P[4][1]) / (P[3][0] - P[4][0])
        P_ = [(xa - far, zb - far), (P[1][0] + (P[1][0] - P[2][0]) / (P[2][1] - P[1][1]) * far, zb - far), P[2], P[3], (xa - far, zt - slope * far)]
        yh = min(yi - .06, .80 * k)
        rr = [e, e, L.nose[0] * .28 * k, L.nose[0] * k * .55, e]
        M = X.cushion(P_, rr, SIDE, -yh, yh, e, n, g) ^ m3.Manifold.cube((4 * k, 2 * W, 3)).translate((xa, -W, zb))
        curve = X.Curve(P_, rr, SIDE, -yh, yh, e)
        gz0, gz1, gy = zb + .13 * k, zt - (L.fall + .20) * k, yh - .13 * k
        fx = lambda z: xf - L.lean * k * (z - zb) / (P[2][1] - zb)      # noqa: E731    the face at a height
        la, lz = (xa + .20 * k, xa + .92 * k), (zb + .40 * k, zb + .74 * k)
        if near:
            M = M - prism(cross(rounded([(-gy, gz0), (gy, gz0), (gy, gz1), (-gy, gz1)], .07 * k, pick(7, 3, 1))), FRONT, xf - (L.lean + .12) * k, xf + .3)
            for s in BOTH:
                y = s * yh
                M = M - prism(cross(rounded([(la[0], lz[0]), (la[1], lz[0]), (la[1], lz[1]), (la[0], lz[1])], .03, pick(4, 1, 1))), SIDE, *sorted((y - s * .026, y + s * .1)))
                if K.close():                                         # the gap where the bonnet opens: along the side, up in front of the cab
                    line = rounded([(xa + .09 * k, zb + .16 * k), (xf - .30 * k, zb + .16 * k), (xf - .34 * k, zb + .60 * k), (xa + .09 * k, zt - .17 * k)], .06, 5)
                    M = M - prism(groove(line), SIDE, *sorted((y - s * .010, y + s * .1)))
            if K.close():
                M = M - prism(cross([(xa + .080 * k, -2), (xa + .085 * k, -2), (xa + .085 * k, 2), (xa + .080 * k, 2)]), TOP, zt - .055, zt + .1)
        hood = [X.true(solid("BONNET", "body", M, 32), curve)]
        lean = math.atan2(L.lean * k, P[2][1] - zb)
        zm = (gz0 + gz1) / 2
        hood += grille(fx(zm) - .022, -gy, gy, gz0, gz1, 1, lean if near else 0, 12)
        if near:                                                      # a bar across the grille with the machine's own name, the intake on top
            q = K.against((fx(zm) + .012, 0, zm), (math.cos(lean), 0, math.sin(lean)))
            bar_ = [X.slab("GRILLE BAR", "blackpaint", rounded([(-gy + .004, -.075 * k), (gy - .004, -.075 * k), (gy - .004, .075 * k), (-gy + .004, .075 * k)], .02, pick(3, 1, 1)), K.FLAT, -.030, 0, pick(.004, 0, 0), seg=1)]
            hood += [K.laid(p, q) for p in bar_]
            for s in BOTH:
                hood += louvres("LOUVRE", *la, *lz, 7, s * yh, s)
        if K.close():
            t = f"FR {v.lifts:.0f}"
            for s in BOTH:
                w = K.against((xa + .52 * k, s * (yh + .0008), zt + slope * .52 * k - e - .13 * k), (0, s, 0))
                for p in X.bold(t, L.badge * k):
                    hood.append(p.moved(t=(-(p.V[:, 0].max() + p.V[:, 0].min()) / 2, 0, 0)).moved(*w))
                x, z = xf - .33 * k, zb + .30 * k
                hood += [X.slab("COVER LATCH", "blackpaint", rounded([(x - .026, z - .045), (x + .026, z - .045), (x + .026, z + .045), (x - .026, z + .045)], .012, 3), SIDE, *sorted((s * (yh - .004), s * (yh + .007))), .003)]
        b.add(*tapered(hood, xa, L.taper / k))
        if near:
            b.add(X.slab("CAB RUBBER", "seal", rounded([(-yh + .05, zb + .05), (yh - .05, zb + .05), (yh - .05, zt - .03), (-yh + .05, zt - .03)], .10, pick(5, 2, 1)), FRONT, x1 - .01, xa + .01, 0))
        # ---- the bumper right across, its corners turned back, the lamps in it
        zu, zo = v.under + .14 * k, 1.00 * k
        xb0, xb1, wb = xa + .78 * k, xn, W / 2 - .015
        o = [(xb0, -wb), (xb1 - .30 * k, -wb), (xb1, -wb * .62), (xb1, wb * .62), (xb1 - .30 * k, wb), (xb0, wb)]
        r_ = [.04, .20 * k, .30 * k, .30 * k, .20 * k, .04] if L is NOW else [.02] * 6
        cut_ = lambda q: q - prism(cross(rounded([(-.62 * k, zu - 1), (.62 * k, zu - 1), (.62 * k, zu + .20 * k), (-.62 * k, zu + .20 * k)], .05 * k, pick(5, 2, 1))), FRONT, xb1 - .32 * k, xb1 + .1)      # noqa: E731    the tow hook's place
        be = .045 * k if L is NOW else .012
        bm = X.cushion(o, r_, TOP, zu, zo, be, n, g)
        b.add(X.true(solid("BUMPER", "greypaint", cut_(bm) if near else bm, 32), X.Curve(o, r_, TOP, zu, zo, be)))
        for s in BOTH:
            head_lamp(b, xb1 + .001, s * wb * .47, (zu + zo) / 2 + .07 * k, s, .42 * k, .17 * k)
        if near:
            for s in BOTH:
                b.add(X.slab("TOW EYE", "castiron", rounded([(xb1 - .34 * k, zu + .02), (xb1 - .02, zu + .02), (xb1 - .02, zu + .17 * k), (xb1 - .34 * k, zu + .17 * k)], [.0, .07 * k, .07 * k, .0], pick(6, 2, 1)), SIDE, s * .34 * k - .022 * k, s * .34 * k + .022 * k, pick(.004, 0, 0), seg=1, holes=[K.circle(xb1 - .10 * k, zu + .095 * k, .035 * k, 18)] if K.close() else ()))
            b.add(rbox("RADIATOR GUARD", "dark", (.02, 1.2 * k, .22 * k), (xb1 - .30 * k, 0, zu + .10 * k), 0, 0))
        # ---- between bumper and cab: the engine's lower side, the front frame, the hinge behind
        yf = min(.42 * k, yi - .14)
        b.add(rbox("ENGINE", "dark", (xf - .3 * k - x0, 2 * yf - .10, zf - .10 - zu - .1 * k), ((xf - .3 * k + x0) / 2, 0, (zf - .10 + zu + .1 * k) / 2), 0, 0))
        zr0, zr1 = .72 * k, 1.18 * k
        xh = v.waist
        side = rounded([(xh + .22 * k, zr0 - .02 * k), (xb0 + .1 * k, zu + .04 * k), (xb0 + .1 * k, zr1 - .10 * k), (xh + .22 * k, zr1 + .10 * k)], .04 * k, pick(4, 1, 1))
        for s in BOTH:
            b.add(X.slab("FRONT FRAME", "chassis", side, SIDE, *sorted((s * (yf - .02), s * (yf + .012))), pick(.004, 0, 0), seg=1))
            if near:
                b.add(rbox("SPRING SEAT", "castiron", (.32 * k, .10 * k, .14 * k), (0, s * (yf + .05 * k), zw + .30 * k), 0, 0), X.turned("RUBBER SPRING", "rubber", [(0, 0), (.075 * k, 0), (.085 * k, .04 * k), (.075 * k, .08 * k), (0, .08 * k)], pick(20, 8, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (0, s * (yf + .05 * k), zw + .15 * k)))
        b.add(rbox("FRONT FRAME", "chassis", (.05, 2 * yf, zr1 - zr0 + .10 * k), (xh + .245 * k, 0, (zr0 + zr1) / 2 + .04 * k), 0, 0))
        up, lo = zr1 - .01 * k, zr0 + .09 * k
        for z in (up, lo):                                            # a fork above and below, the tail's eye between
            for q in BOTH:
                b.add(X.slab("HINGE PLATE", "chassis", hinge_plate(xh + .25 * k, xh, .30 * k, .115 * k), TOP, z + q * .080 * k - .016 * k, z + q * .080 * k + .016 * k, pick(.005, 0, 0), seg=1))
            b.add(tube("HINGE PIN", "castiron", [(xh, 0, z - .125 * k), (xh, 0, z + .125 * k)], .055 * k, pick(24, 10, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(xh, 0, .092 * k, 24), TOP, z + .097 * k, z + .115 * k, .004), *[X.screw((xh + .07 * k * math.cos(a), .07 * k * math.sin(a), z + .115 * k), (0, 0, 1), .014 * k) for a in np.radians(range(20, 380, 60))]))
        for s in BOTH if near else ():                                # the steering cylinders' feet
            b.add(*(rbox("CYLINDER FOOT", "chassis", (.17 * k, .13 * k, .03 * k), (xh + .33 * k, s * (yf + .07 * k), steer_z(k) + q * .055 * k), 0, 0) for q in BOTH))
        # ---- the wings: a deck over each wheel to stand on, open round the tyre
        yo, zd = W / 2 - .005, zf - .005
        wx0, wx1 = min(x0 + .02 * k, -R - .055 * k), 1.02 * k
        yy = half + .012
        low = zw + .28 * k
        o = [(wx0, low), (wx1, zw + .10 * k), (wx1 + .02 * k, zd), (wx0, zd)]
        rr = [.05, .05, L.wing * k * 1.4, L.wing * k * .8]
        arch = prism(cross(K.circle(0, zw, R + .072 * k, pick(72, 30, 10))), SIDE, -W, W)
        for s in BOTH:
            a, c = sorted((s * (yi - .035 * k if yi - .035 * k > yy else yy), s * yo))
            b.add(X.true(solid("WING", "body", X.cushion(o, rr, SIDE, a, c, .022, n, pick(4, 2, 1)) - arch, 32), X.Curve(o, rr, SIDE, a, c, .022)))
            if near:                                                  # what one walks on, and the edge that keeps the mud down
                b.add(rbox("STEP TREAD", "blackpaint", (wx1 - wx0 - .30 * k, (c - a) - .09, .008), ((wx0 + wx1) / 2 - .02 * k, (a + c) / 2, zd + .003), 0, 0))
                b.add(*few([X.turned("STEP TREAD", "greypaint", [(0, 0), (.016, 0), (.012, .005), (0, .005)], 8).moved(X.laying((0, 0, 1)) @ np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (x, y, zd + .006)) for x in np.linspace(wx0 + .20 * k, wx1 - .24 * k, 9) for y in np.linspace(a + .09, c - .09, 4)]))
                b.add(X.slab("MUD FLAP", "rubber", [(a + .03, low - .34 * k), (c - .03, low - .34 * k), (c - .03, low + .06), (a + .03, low + .06)], FRONT, wx0 + .002, wx0 + .014, 0))
        # ---- the way up on the left, the tank on the right, both between the wing and the bumper
        sx0, sx1 = wx1 + .06 * k, xb0 - .03 * k
        ys = W / 2 - .15
        b.add(*ladder(sx0, sx1, ys, v.under + .10, zd + .015, 1, pick(4, 4, 2)))
        b.add(*(rbox("STEP BRACKET", "chassis", (.05, ys - yf, .05), (x, (ys + yf) / 2, zd - .10 * k), 0, 0) for x in ((sx0 + .03, sx1 - .03) if near else ())))
        b.add(rbox("STEP", "blackpaint", (sx1 - sx0 + .04, ys + .10 - yy + .03, .024), ((sx0 + sx1) / 2, (yy - .03 + ys + .10) / 2, zd + .004), 0, 0))
        ya, yb = -(W / 2 - .03), -(yf + .05)
        o, rr = [(sx0 - .01, zu + .06 * k), (sx1 + .01, zu + .06 * k), (sx1 + .01, zd - .06), (sx0 - .01, zd - .06)], [.07 * k] * 4
        b.add(X.pressed("TANK", "blackpaint", o, rr, SIDE, ya, yb, .035, pick(7, 2, 1), pick(4, 1, 1)) if near else X.slab("TANK", "blackpaint", o, SIDE, ya, yb, 0))
        if near:
            b.add(rbox("STEP", "blackpaint", (sx1 - sx0 + .04, -yy - ya, .024), ((sx0 + sx1) / 2, (ya - yy) / 2, zd - .046), 0, 0))
            b.add(*few(X.turned("TANK CAP", "blackpaint", [(0, 0), (.06, 0), (.06, .028), (.05, .040), (0, .040)], 24).moved(np.array([[1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0]]), ((sx0 + sx1) / 2, ya + .001, zd - .26 * k)),
                       rbox("TANK STRAP", "steel", (.035, .004, zd - .20 * k - zu), (sx0 + .07 * k, ya - .001, (zu + zd) / 2 - .01), 0, 0), rbox("TANK STRAP", "steel", (.035, .004, zd - .20 * k - zu), (sx1 - .07 * k, ya - .001, (zu + zd) / 2 - .01), 0, 0)))
        # ---- rails round the decks
        h = .92
        if near:
            for s in BOTH:
                y = s * (yo - .035)
                b.add(*rail([(-.33 * k, y, zd - .01), (-.33 * k, y, zd + h), (.38 * k, y, zd + h), (.38 * k, y, zd - .01)], .018, .09))
                b.add(*rail([(-.33 * k, y, zd + h * .5), (.38 * k, y, zd + h * .5)], .012))
                b.add(*few([tube("RAIL FOOT", "blackpaint", [(x, y, zd - .002), (x, y, zd + .012)], .040, 16) for x in (-.33 * k, .38 * k)]))
            b.add(*rail([(sx0 - .02 * k, W / 2 - .045, zd - .06), (sx0 - .02 * k, W / 2 - .045, zd + .80), (sx0 - .20 * k, W / 2 - .045, zd + .80), (sx0 - .20 * k, W / 2 - .045, zd - .005)], .016, .07))
        # ---- under the cab: its floor plate on four rubber feet
        zp = zf - .05 * (v.top - zf)
        b.add(X.slab("PLATFORM", "chassis", rounded([(x0 + .02, -half + .02), (x1 - .04, -half + .02), (x1 - .04, half - .02), (x0 + .02, half - .02)], .04, pick(4, 1, 1)), TOP, zp - .055, zp + .012, pick(.005, 0, 0), seg=1)) if near else None
        b.add(rbox("CAB POST", "chassis", (.12 * k, 2 * yf, max(zp - .05 - zr1, .05) + .10 * k), (xh + .30 * k, 0, (zp - .05 + zr1) / 2 + .02 * k), 0, 0), rbox("CAB BEAM", "chassis", (x0 - xh + .1 * k, 1.2 * yf, .06), ((x0 + xh) / 2 + .20 * k, 0, zp - .085), 0, 0))
        for s in BOTH:                                                # brackets carry the wings
            b.add(*(rbox("WING ARM", "chassis", (.07 * k, yi - yf + .02, .07 * k), (x, s * (yi + yf) / 2, zd - .13 * k), 0, 0) for x in ((x0 + .10 * k, wx1 - .06 * k) if near else ())))
        # ---- behind the cab on the right: the air filter with its cap; the exhaust stands before it
        if near:
            at = (x0 + .40 * k, -half - .20 * k, zd)
            b.add(X.revolve("AIR CLEANER", "plastic", [(0, .94 * k), (.095 * k, .93 * k), (.120 * k, .90 * k), (.120 * k, .84 * k), (.085 * k, .82 * k), (.070 * k, .80 * k), (.070 * k, .62 * k), (.135 * k, .58 * k), (.140 * k, .56 * k), (.140 * k, .10 * k), (.10 * k, .06 * k), (.10 * k, 0), (0, 0)], pick(32, 12, 6), "z").moved(t=at))
        aerial(b, v, earth_cabs.DUMPER)
        b.boxes = [((xf - xa, 2 * yh, zt - .15 * k - zb), ((xf + xa) / 2, 0, (zt - .15 * k + zb) / 2)), ((xb1 - xb0, 2 * wb, zo - zu), ((xb0 + xb1) / 2, 0, (zo + zu) / 2)), ((sx1 - wx0, W - .02, zd - low), ((sx1 + wx0) / 2, 0, (zd + low) / 2))]
        return b.done()
    return make


def hinge_plate(x0, x, half, r):
    """A plate from the wide side at ``x0`` to the round end about the pin at ``x``."""
    s = 1 if x > x0 else -1
    q = np.linspace(-math.pi / 2, math.pi / 2, pick(16, 7, 3))
    o = np.concatenate([[(x0, -half), (x0, half)], np.stack([x + s * r * np.cos(q), r * np.sin(q)], 1)])
    return K._ccw(m3.CrossSection.hull_points(o).to_polygons()[0])


def steer_z(k):
    return .97 * k


@drawn
def tail(v):
    """The rear half's frame."""
    b, W, k, near = Bench(v), v.width, v.tyre_r / .81, X.near()
    R, zw = v.tyre_r, v.tyre_r * .985
    xh, (xt, _y, zt) = v.waist, v.arm
    pair = dict(v.n)["pair"]
    xm, xr = -v.wheelbase + pair, -v.wheelbase
    yf = RAIL * k
    zr0, zr1 = .72 * k, 1.18 * k
    up, lo = zr1 - .01 * k, zr0 + .09 * k
    # ---- the hinge: the eye between the front half's plates, then the big ring in which it turns lengthwise
    xo = xh - .30 * k
    for z in (up, lo):
        b.add(X.slab("HINGE EYE", "castiron", hinge_plate(xo + .02 * k, xh, .20 * k, .125 * k), TOP, z - .052 * k, z + .052 * k, pick(.010, .006, 0), seg=pick(2, 1, 1)))
    zc = (up + lo) / 2
    b.add(X.revolve("TURNING RING", "castiron", [(0, .05 * k), (.250 * k, .05 * k), (.265 * k, .035 * k), (.265 * k, -.04 * k), (.225 * k, -.05 * k), (.225 * k, -.10 * k), (.285 * k, -.11 * k), (.285 * k, -.18 * k), (0, -.18 * k)], pick(44, 16, 7), "x", 40).moved(t=(xo, 0, zc)))
    b.add(*few([X.screw((xo + .05 * k, .20 * k * math.cos(a), zc + .20 * k * math.sin(a)), (1, 0, 0), .018 * k, "castiron", washer=False) for a in np.radians(range(0, 360, 30)) if abs(math.sin(a)) < .8]))
    xs = xo - .16 * k                                                 # where the two rails begin
    for s in BOTH:
        b.add(*(rbox("CYLINDER FOOT", "chassis", (.17 * k, .13 * k, .03 * k), (xs - .13 * k, s * (yf + .125 * k), steer_z(k) + q * .055 * k), 0, 0) for q in BOTH if near))
    # ---- two long rails, plates across
    zb = zt + .07 * k                                                 # the rails' top: the body lies on it
    y0 = yf - .055 * k
    o = rounded([(xs, zr0), (xm + .9 * k, zr0 + .02 * k), (xm + .5 * k, zw + .19 * k), (xr - .20 * k, zw + .19 * k), (xt - .10 * k, zt - .14 * k), (xt - .10 * k, zt - .02 * k), (xt + .16 * k, zb), (xs - .35 * k, zb), (xs, zr1 + .02 * k)], [.03 * k, .5 * k, .4 * k, .1 * k, .08 * k, .05 * k, .05 * k, .3 * k, .03 * k], pick(6, 2, 1))
    for s in BOTH:
        b.add(X.slab("REAR FRAME", "chassis", o, SIDE, *sorted((s * y0, s * (yf + .055 * k))), pick(.008, .004, 0), seg=pick(2, 1, 1)))
    b.add(rbox("REAR FRAME", "chassis", (.06 * k, 2 * yf, zr1 - zr0), (xs - .02 * k, 0, (zr0 + zr1) / 2), 0, 0))
    for x, z in ((xm + 1.05 * k, 1.0 * k), ((xm + xr) / 2, zb - .16 * k), (xt + .30 * k, zb - .16 * k)):
        b.add(tube("CROSS TUBE", "chassis", [(x, -y0 - .01, z), (x, y0 + .01, z)], .085 * k, pick(24, 10, 5)))
    b.add(tube("SHAFT", "greypaint", [(xs - .02, 0, zr0 + .16 * k), (xm + R * .35, 0, zw)], .045 * k, pick(16, 8, 4)), tube("SHAFT", "greypaint", [(xm - R * .20, 0, zw + .02 * k), (xr + R * .35, 0, zw + .02 * k)], .045 * k, pick(16, 8, 4)))
    # ---- the rubber the body lies on, the hinge's plates behind
    if near:
        for s in BOTH:
            b.add(*(rbox("BODY PAD", "rubber", (.34 * k, .09 * k, .05 * k), (x, s * yf, zb + .024 * k), .006 if K.close() else 0, 1) for x in (xs - .75 * k, xm + .5 * k, (xm + xr) / 2)))
    for s in BOTH:
        b.add(X.slab("TIP EYE", "chassis", rounded([(xt - .13 * k, zt - .13 * k), (xt + .25 * k, zt - .20 * k), (xt + .25 * k, zt + .05 * k), (xt - .13 * k, zt + .13 * k)], [.12 * k, .02, .05, .12 * k], pick(7, 3, 1)), SIDE, *sorted((s * (yf - .075 * k), s * (yf + .075 * k))), pick(.006, 0, 0), seg=1))
    # ---- the rocking beams: one on each side, on its pin between the two axles, a rubber block on each axle
    xp = (xm + xr) / 2
    yb = yf + .118 * k
    beam = rounded([(xr - .17 * k, zw + .20 * k), (xr + .17 * k, zw + .20 * k), (xp - .20 * k, zw - .13 * k), (xp + .20 * k, zw - .13 * k), (xm - .17 * k, zw + .20 * k), (xm + .17 * k, zw + .20 * k), (xm + .17 * k, zw + .32 * k), (xp + .22 * k, zw + .17 * k), (xp - .22 * k, zw + .17 * k), (xr - .17 * k, zw + .32 * k)],
                   [.03, .12 * k, .14 * k, .14 * k, .12 * k, .03, .05, .20 * k, .20 * k, .05], pick(6, 2, 1))
    for s in BOTH:
        b.add(X.slab("ROCKING BEAM", "castiron", beam, SIDE, *sorted((s * (yb - .052 * k), s * (yb + .052 * k))), pick(.010, .005, 0), seg=pick(2, 1, 1)))
        if near:
            b.add(*(rbox("RUBBER SPRING", "rubber", (.22 * k, .10 * k, .10 * k), (x, s * yb, zw + .155 * k), .012 if K.close() else 0, 1) for x in (xm, xr)))
            b.add(*X.flat(X.pin("BEAM PIN", (xp, s * (yb - .02 * k), zw + .02 * k), .10 * k, .06 * k, s, 90, side=(s,))), rbox("REAR FRAME", "chassis", (.26 * k, .05 * k, .30 * k), (xp, s * (yf + .045 * k), zw + .12 * k), 0, 0))
        # the lifting cylinder's foot
        x, y, z = foot(v, k)
        for q in BOTH if near else ():
            b.add(X.slab("CYLINDER FOOT", "chassis", rounded([(x - .13 * k, z + .11 * k), (x - .13 * k, z - .12 * k), (x + .30 * k, z - .12 * k), (x + .30 * k, z + .15 * k)], [.11 * k, .11 * k, .03, .03], pick(6, 2, 1)), SIDE, s * y + q * .115 * k - .014 * k, s * y + q * .115 * k + .014 * k, pick(.004, 0, 0), seg=1))
        b.add(tube("CYLINDER PIN", "castiron", [(x, s * y - .145 * k, z), (x, s * y + .145 * k, z)], .042 * k, pick(20, 9, 5)), rbox("CYLINDER FOOT", "chassis", (.05 * k, y - yf + .15 * k, .24 * k), (x + .30 * k, s * (y + yf) / 2 + s * .05 * k, z + .01 * k), 0, 0))
        # rubber against the mud before the wheels behind and after them
        yo = W / 2 - .03
        if near:
            xq = xm + R + .10 * k
            b.add(rbox("FLAP ARM", "chassis", (.05 * k, yo - yf - .04, .05 * k), (xq, s * (yo + yf) / 2, zb - .10 * k), 0, 0), X.slab("MUD FLAP", "rubber", [(s * (W / 2 - v.tyre_w), zw - .30 * k), (s * yo, zw - .30 * k), (s * yo, zb - .06 * k), (s * (W / 2 - v.tyre_w), zb - .06 * k)], FRONT, xq + .025 * k, xq + .037 * k, 0))
        # the rear lamps on a plate beside the rail
        xl, zl, wl = xt + .07 * k, zt - .38 * k, .34 * k
        yl = s * min(yf + .26 * k, v.width / 2 - v.tyre_w - .03 - wl / 2)
        b.add(rbox("LAMP PLATE", "blackpaint", (.03, wl, .16 * k), (xl, yl, zl), .006 if K.close() else 0, 1), rbox("LAMP ARM", "chassis", (.05 * k, .06 * k, .30 * k), (xl + .035 * k, s * (yf + .08 * k), zl + .11 * k), 0, 0))
        c = "L" if s > 0 else "R"
        for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
            if near:
                b.lamp("REAR LAMP", f"{nm}.{c}", fn, (.014, wl * .27, .10 * k), (xl - .020, yl + s * (i - 1) * wl * .31, zl), (-1, 0, 0), .010, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
    b.add(rbox("TOW BEAM", "chassis", (.10 * k, 2 * yf, .16 * k), (xt + .09 * k, 0, zt - .22 * k), 0, 0))
    if K.close():                                                     # pipes along the rail to the cylinders and the brakes
        for i in range(3):
            y, z = yf + .070 * k, zb - .16 * k - .045 * i
            b.add(*X.pipe([(xs - .28 * k, y, z), (xm + .95 * k, y, z), (xm + .75 * k, y, z), (xp + .3 * k, y, z)], .012, .05))
        b.add(*X.clamp((xs - .6 * k, yf + .055 * k, zb - .16 * k - .045), (0, 1, 0), (1, 0, 0), 3, .045, .012))
    b.boxes = [((xs - xt, 2 * yf + .1, zb - zr0), ((xs + xt) / 2, 0, (zb + zr0) / 2))]
    return b.done()


RAIL = .37                                                            # the rear rails' middles from the machine's own, × k


def foot(v, k) -> tuple:
    """The lifting cylinder's lower pin (x, y, z) at zero."""
    x, _y, z = v.arm
    return x + 3.02 * k, min((RAIL + .264) * k, v.width / 2 - v.tyre_w - .154 * k), z - .33 * k


def fits(v) -> list:
    """Between its tyres there must be room for the frame and a cylinder on each side."""
    need = 2 * (v.tyre_w + .955 * v.tyre_r)
    return [] if v.width > need - 1e-6 else [(f"Between tyres of {100 * v.tyre_w:.0f} cm the frame and its two cylinders have no room: this dumper is at least {need:.2f} m wide", ("width",))]


MODULES = (
    Body("dumper", "Sloping bonnet", front(NOW), weight=5, asks=ASKS, base="dumper_tail"), Body("dumper_old", "Of the nineties, angular", front(OLD), weight=1, asks=ASKS, base="dumper_tail"),
    Shape("dumper_tail", "Dumper's rear frame", tail, asks=(*SIZES, "n", "waist")),
    Run("six_dumper", "Six, the last four in pairs", None, fits=fits, weight=5, asks=(*ROWS, "n"), wheels=six, steers=("bent",), angle={"bent": 45.0}, shapes={"wheel": "block_wheel", "axle": "earth_axle"}))
