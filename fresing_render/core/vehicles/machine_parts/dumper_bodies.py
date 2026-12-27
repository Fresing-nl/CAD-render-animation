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
from . import dumper_forms as D, earth_cabs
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


OLD = Look(.22, (.10, .04), .035, .03, .0, .03, .13)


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


def old_front(look):
    """The angular one of the nineties: a box of a bonnet, wings to stand on, a bumper right across."""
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
        zs, ze = 1.30 * k, v.top - 1.0                                # the silencer behind the cab, its foot on the frame
        b.add(rbox("SILENCER", "dark", (.22 * k, .24 * k, ze - zs), (x0 - .20 * k, .52 * k, (ze + zs) / 2), pick(.03, 0, 0), 2), rbox("SILENCER ARM", "chassis", (.10 * k, .30 * k, .06 * k), (x0 - .20 * k, .42 * k, zs - .025 * k), 0, 0),
              rbox("SILENCER ARM", "chassis", (.10 * k, .05 * k, zs - 1.10 * k), (x0 - .20 * k, .40 * k, (zs + 1.10 * k) / 2), 0, 0))
        # ---- the bumper right across, its corners turned back, the lamps in it
        zu, zo = v.under + .14 * k, 1.00 * k
        xb0, xb1, wb = xa + .78 * k, xn, W / 2 - .015
        o = [(xb0, -wb), (xb1 - .30 * k, -wb), (xb1, -wb * .62), (xb1, wb * .62), (xb1 - .30 * k, wb), (xb0, wb)]
        r_ = [.02] * 6
        cut_ = lambda q: q - prism(cross(rounded([(-.62 * k, zu - 1), (.62 * k, zu - 1), (.62 * k, zu + .20 * k), (-.62 * k, zu + .20 * k)], .05 * k, pick(5, 2, 1))), FRONT, xb1 - .32 * k, xb1 + .1)      # noqa: E731    the tow hook's place
        be = .012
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
            b.add(X.slab("FRONT FRAME", "chassis", side if near else side[::1], SIDE, *sorted((s * (yf - .02), s * (yf + .012))), pick(.004, 0, 0), seg=1))
            if near:
                b.add(rbox("SPRING SEAT", "castiron", (.32 * k, .10 * k, .14 * k), (0, s * (yf + .05 * k), zw + .30 * k), 0, 0), X.turned("RUBBER SPRING", "rubber", [(0, 0), (.075 * k, 0), (.085 * k, .04 * k), (.075 * k, .08 * k), (0, .08 * k)], pick(20, 8, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (0, s * (yf + .05 * k), zw + .15 * k)))
        b.add(rbox("FRONT FRAME", "chassis", (.05, 2 * yf, (UP - LO + .22) * k), (xh + .245 * k, 0, (UP + LO) / 2 * k), 0, 0))
        up, lo = UP * k, LO * k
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
        b.add(rbox("CAB POST", "chassis", (.12 * k, 2 * yf, max(zp - .05 - zr1, .05) + .10 * k), (xh + .30 * k, 0, (zp - .05 + zr1) / 2 + .02 * k), 0, 0), rbox("CAB BEAM", "chassis", (x0 - xh - .01 * k, 1.2 * yf, .06), ((x0 + xh) / 2 + .245 * k, 0, zp - .085), 0, 0))
        for s in BOTH:                                                # brackets carry the wings
            b.add(*(rbox("WING ARM", "chassis", (.07 * k, yi - yf + .02, .07 * k), (x, s * (yi + yf) / 2, zd - .13 * k), 0, 0) for x in ((x0 + .10 * k, wx1 - .06 * k) if near else ())))
        # ---- behind the cab on the right: the air filter with its cap; the exhaust stands before it
        if near:
            at = (x0 + .40 * k, -half - .20 * k, zd)
            b.add(X.revolve("AIR CLEANER", "plastic", [(0, .94 * k), (.095 * k, .93 * k), (.120 * k, .90 * k), (.120 * k, .84 * k), (.085 * k, .82 * k), (.070 * k, .80 * k), (.070 * k, .62 * k), (.135 * k, .58 * k), (.140 * k, .56 * k), (.140 * k, .10 * k), (.10 * k, .06 * k), (.10 * k, 0), (0, 0)], pick(32, 12, 6), "z").moved(t=at))
        b.boxes = [((xf - xa, 2 * yh, zt - .15 * k - zb), ((xf + xa) / 2, 0, (zt - .15 * k + zb) / 2)), ((xb1 - xb0, 2 * wb, zo - zu), ((xb0 + xb1) / 2, 0, (zo + zu) / 2)), ((sx1 - wx0, W - .02, zd - low), ((sx1 + wx0) / 2, 0, (zd + low) / 2))]
        return b.done()
    return make


# ------------------------------------------------------------------------------------------------- today's front half
# Read off the 29-tonner's drawing (tasks/0891/REF-dumpers.md), metres; x from the front axle, z from the ground. ``Lines`` pulls them to another size.
CROWN = ((-1.2, 2.50), (1.08, 2.450), (1.19, 2.436), (1.57, 2.394), (1.80, 2.338), (2.01, 2.268), (2.30, 2.183), (2.50, 2.112), (2.60, 2.070), (2.66, 2.036))      # the bonnet's middle
SIDES = ((.70, 1.395, 0), (1.08, 1.375, .8), (1.74, 1.262, 1.2), (2.33, 1.02, .55), (2.625, .665, .16), (2.660, .40, .8))                       # its outline from above
BLACK = ((.70, .800), (1.18, .780), (1.90, .700), (2.40, .625), (2.80, .585))                                                                 # half the width of its black middle
SKIRT = ((.789, 1.462, 0), (.86, 1.460, .3), (1.62, 1.338, 1.2), (2.313, 1.178, .22), (2.762, .706, .10))                                       # the bumper that runs back under it
UNDER = ((.78, .690), (1.18, .712), (1.45, .708), (1.87, .790), (2.05, .862), (2.32, .928), (2.43, 1.005), (2.50, 1.052), (2.56, 1.050), (2.70, 1.110), (2.76, 1.170))      # and its lower edge
NOSE = ((1.36, .040), (1.46, .034), (1.55, .012), (1.75, .004), (1.90, -.020), (2.06, -.030))                                             # how far its face stands before or behind the outline
HEM = ((.80, .786), (2.30, .965), (2.55, 1.030), (2.70, 1.110), (2.76, 1.170))                                                                     # that edge at its sides
WING = ((-.93, 1.52), (-.86, 1.62), (-.74, 1.735), (-.50, 1.88), (-.25, 1.975), (.0, 2.02), (.35, 2.035), (1.10, 2.035))                        # the deck over the front wheel
STRIPE = ((1.10, 1.850), (1.14, 2.015), (2.006, 1.990), (2.105, 1.955), (2.176, 1.892), (2.226, 1.690), (1.60, 1.785))                              # the dark panels on its side
VENT = ((2.274, 1.395), (2.255, 1.375), (1.60, 1.412), (1.44, 1.500), (1.246, 1.760), (2.236, 1.640))
LAMPS = ((.735, 1.375), (1.030, 1.395), (1.060, 1.600), (.93, 1.565), (.765, 1.480))                                                             # the lamps' corner, seen from the front (y, z)


class Lines:
    """The drawing's places on this size."""
    def __init__(self, v):
        self.k = k = v.tyre_r / .81
        self.fx, self.fy = v.nose / 2.762, (v.width / 2) / 1.488
        g = k - 1
        self.zs = np.array([(0, 0), (.80, v.tyre_r * .985), (1.35, 1.35 * (1 + .56 * g)), (2.43, 2.43 * (1 + .50 * g)), (3.366, v.top)])

    def x(self, q):
        q = np.asarray(q, float)
        return np.where(q > 0, q * self.fx, q * self.k ** .4)

    def z(self, q):
        return np.interp(q, self.zs[:, 0], self.zs[:, 1])

    def y(self, q):
        return np.asarray(q, float) * self.fy

    def xz(self, pts):
        return [(float(self.x(a)), float(self.z(b))) for a, b in pts]

    def xy(self, pts):
        return [(float(self.x(a)), float(self.y(b)), *r) for a, b, *r in pts]


def front(v):
    """The front half: a bonnet that falls to its nose in one line, dark in its middle, over a bumper that runs back beneath it to the wheels; decks over them
    in an arch edged with rubber; the cooler and the pipes behind the cab."""
    b, W, near = Bench(v), v.width, X.near()
    q = Lines(v)
    k, zw, R = q.k, v.tyre_r * .985, v.tyre_r
    cx = v.seat[0] + v.room[0] / 2                                    # the cab's front, its back, half its width
    cr, half = cx - v.room[0], v.room[1] / 2
    x_ = lambda d: float(q.x(d))                                      # noqa: E731
    y_ = lambda d: float(q.y(d))                                      # noqa: E731
    z_ = lambda d: float(q.z(d))                                      # noqa: E731
    seam, low = x_(1.08), z_(1.365)
    # ---- the bonnet
    mid = D.rows(q.xz(CROWN))
    face = D.rows([(z_(z), d) for z, d in NOSE])
    fall = lambda y: .655 * (D.over(np.abs(y) - .80 * q.fy, .075))                 # noqa: E731    how it falls to its sides
    top = lambda x, y: mid(x) - fall(y) * (1 - .25 * D.step(x, x_(1.6), x_(2.6))) - .010 * (y / .6) ** 2 * (np.abs(y) < .6) - .010 * (np.abs(y) >= .6)      # noqa: E731
    hi = low + 1.0

    def pulled(V):
        x, y, z = V.T
        t = (z - low) / (hi - low)
        zz = low + t * (top(x, y) - low)
        return np.stack([x + face(zz) * D.step(x, x_(1.9), x_(2.6)), y * (1 - .018 * t * D.step(x, seam - .2, x_(1.5))), zz], 1)
    G = q.xy(SIDES)
    r = .085 * k
    skin = D.blown(G, r, low, hi, pulled, .09, pick(14, 4, 1), pick(5, 2, 1))
    if near and not K.close():
        skin = skin ^ m3.Manifold.cube((9, 2 * W, 9)).translate((seam, -W, 0))
    dark = D.blown([(a, w - .014, max(e - .014, 0)) for a, w, e in G[:-2]] + [(a - .014, w - .010, e) for a, w, e in G[-2:]], r, low, hi - .014, pulled, .17, pick(4, 1, 1)) if near else None      # the same, 14 mm inside
    past = m3.Manifold.cube((4 * k, 2 * W, 4)).translate((seam + .004, -W, 0))
    B = q.xy(BLACK)
    strip = lambda e: prism(cross([(a, -w - e) for a, w in B] + [(a, w + e) for a, w in B[::-1]]), X.TOP, 0, 4)      # noqa: E731
    skin = skin ^ past
    wide = y_(.500)
    rows_ = [(z_(1.725), z_(1.895)), (z_(1.400), z_(1.575))]           # the two openings of the grille
    body, middle = skin - strip(.0035 if near else 0), skin ^ strip(0)
    if near:
        xg = x_(2.40)
        for a, c in rows_:
            hole = D.cut(D.window([(-wide, a), (wide, a), (wide, c), (-wide, c)], .022), FRONT, xg, v.nose + 1)
            middle = middle - hole
            for s in BOTH:                                            # and beside them, small ones in the cheeks
                e = sorted((s * y_(.600), s * y_(.715)))
                w = D.cut(D.window([(e[0], a + .004), (e[1], a + .004), (e[1], c - .004), (e[0], c - .004)], .020), FRONT, xg, v.nose + 1)
                body = body - w
                b.add(D.piece("INTAKE", "dark", dark ^ w)) if K.close() else b.add(rbox("INTAKE", "dark", (.01, abs(e[1] - e[0]) + .02, c - a), (x_(2.560) - .03, (e[0] + e[1]) / 2, (a + c) / 2), 0, 0))
        b.add(rbox("GRILLE", "dark", (.012, 2 * wide + .04, rows_[0][1] - rows_[1][0] + .04), (x_(2.560), 0, (rows_[0][1] + rows_[1][0]) / 2), 0, 0))
        for a, c in rows_:                                            # lying bars
            n = pick(7, 3, 1)
            b.add(*(rbox("GRILLE BAR", "blackpaint", (.030, 2 * wide + .02, .010), (x_(2.560) + .019, 0, z), .003 if K.close() else 0, 1) for z in np.linspace(a + .022, c - .022, n)))
            b.add(*few([rbox("GRILLE BAR", "blackpaint", (.016, .012, c - a), (x_(2.560) + .012, y, (a + c) / 2), 0, 0) for y in np.linspace(-wide, wide, 7)[1:-1]]))
        b.add(*badge_front(f"FR {v.lifts:.0f}", x_(2.660), 0, z_(1.650), .085 * k))
    # ---- on its sides: the dark stripe that begins on the wing, the intake below it, the lamps in the corner
    stripe = np.array(D.window(q.xz(STRIPE), [.06, .06, .10, .12, .03, .03, .6]))
    vent = D.window(q.xz(VENT), [.02, .02, .30, .40, .02, .02])
    lamp_ = D.window([(y_(a), z_(c)) for a, c in LAMPS], [.03, .05, .06, .15, .05])
    if near:
        floor_ = shrunk(q, G, r, low, hi, pulled, .030)
        cuts = [(stripe, "PANEL", "gloss"), (vent, "VENT", "plastic")]
        for s in BOTH:
            for o, name, mat in cuts:
                w = D.cut(o, SIDE, s * .55, s * W)
                body = body - w
                p = dark ^ w ^ past
                if name == "VENT":                                    # its slats, laid as the panel runs
                    a, c = (x_(1.18), x_(2.13))
                    for zz in np.arange(z_(1.40), z_(1.77), .040 if K.close() else .125):
                        p = p - (D.cut([(a, zz), (c, zz - .02), (c, zz - .008), (a, zz + .012)], SIDE, s * .55, s * W) - floor_)
                b.add(D.piece(name, mat, p))
            o = lamp_ if s > 0 else lamp_ * [-1, 1]
            w = D.cut(o, FRONT, x_(2.265), v.nose + 1)
            body = body - w
            b.add(D.piece("HEAD LAMP CASE", "gloss", dark ^ w))
    b.add(D.piece("BONNET", "body", body), D.piece("BONNET MIDDLE", "blackpaint", middle))
    c_ = lambda s: "L" if s > 0 else "R"                              # noqa: E731
    for s in BOTH:                                                    # two round lamps, the turn lamp over them; they look forward and a little out
        for i, (yy, zz, rr, nm, fn, mm) in enumerate(((.822, 1.437, .052, "dipped", "dipped", "lens_white"), (.962, 1.450, .052, "main", "main", "lens_white"), (.965, 1.540, .026, "indicator_front", "indicator", "lens_amber"))):
            y, z = y_(yy), z_(zz)
            x = D.reach(dark if near else skin, y, z) + .012
            D.round_lamp(b, "HEAD LAMP" if i < 2 else "TURN LAMP", f"{nm}.{c_(s)}", fn, (x, s * y, z), (1.0, .42 * s, 0), rr, mm, **({"function": "left" if s > 0 else "right"} if i == 2 else {}))
    # ---- the bumper: one skin from corner to corner and back to the wheels
    S, z0, z1 = q.xy(SKIRT), z_(.690), z_(1.342)
    foot = D.rows(q.xz(UNDER))

    hem = D.rows(q.xz(HEM))

    def hung(V):
        x, y, z = V.T
        t = (z - z0) / (z1 - z0)
        a = foot(np.minimum(x, v.nose))
        a = a + (hem(x) - a) * D.step(np.abs(y), .70, 1.0)
        return np.stack([x - (.055 * (1 - t) ** 2 + .010 * t ** 3) * D.step(x, x_(2.0), x_(2.72)), y * (1 - .105 * (1 - t) ** 1.0 * D.step(x, x_(.85), x_(1.35))), a + (z1 - a) * t], 1)
    M = D.blown(S, .040 * k, z0, z1, hung, .12, pick(4, 2, 1), pick(4, 2, 1), .045 * k)
    gap = R + .062 * k
    ring = lambda rr: K.circle(0, zw, rr, pick(64, 26, 10))           # noqa: E731
    M = M - prism(cross(ring(gap)), SIDE, -W, W)
    if near:                                                          # the step in its middle, where the tow hook is
        mw = y_(.70)
        M = M - D.cut(D.window([(-mw * .62, z_(1.02)), (mw * .62, z_(1.02)), (mw * .62, z_(1.155)), (-mw * .62, z_(1.155))], .03), FRONT, v.nose - .20, v.nose + 1)
        if K.close():                                                 # joints: the middle part, and the corners
            for s in BOTH:
                M = M - (m3.Manifold.cube((9, .006, .9), True).translate((v.nose, s * mw, z1 - .2)) - shrunk_block(v, S, z0, z1, hung))
    b.add(D.piece("BUMPER", "body", M))
    b.add(D.piece("BONNET SEAL", "seal", D.blown([(x_(.95), y_(1.340), 0), *[(a - .045, w - .045, e) for a, w, e in G[2:]]], 0, z1 - .02, low + .02, None, .25, 1, 1, n=pick(4, 2, 1)) if near else m3.Manifold.cube((x_(2.2) - x_(.95), 2, low - z1 + .04)).translate((x_(.95), -1, z1 - .02))))
    if near:
        b.add(rbox("BUMPER", "blackpaint", (.05, 1.10 * k, .20 * k), (v.nose - .235, 0, z_(1.09)), 0, 0))
        for s in BOTH:
            xe, ze = v.nose - .155 * k, z_(1.035)
            b.add(X.slab("TOW EYE", "castiron", rounded([(xe - .20 * k, ze + .13 * k), (xe - .10 * k, ze - .075 * k), (xe + .085 * k, ze - .075 * k), (xe + .085 * k, ze + .13 * k)], [.02, .09 * k, .075 * k, .02], pick(6, 2, 1)), SIDE, s * .30 * k - .022 * k, s * .30 * k + .022 * k, pick(.004, 0, 0), seg=1, holes=[K.circle(xe, ze, .035 * k, 18)] if K.close() else ()))
    # ---- the wings: a deck over each wheel, the arch cut out of it, a rubber edge round that
    zl, xr = z_(1.352), x_(-.93)
    deck = D.rows(q.xz(WING))
    H = [(xr, y_(1.400), .16 * k), (x_(-.40), y_(1.425), .9), (x_(.40), y_(1.428), .9), (seam, y_(1.375), 0)]

    def laid(V):
        x, y, z = V.T
        t = (z - zl) / .6
        u = D.step(x, x_(.55), seam)
        a = deck(x) * (1 - u) + (top(np.full_like(x, seam), y)) * u
        return np.stack([x, y * (1 - .018 * t * u), zl + t * (a - zl)], 1)
    wing = D.blown(H[:-1] + [(seam + .3, y_(1.365), 0)], .070 * k, zl, zl + .6, laid, .08, pick(10, 5, 1), 1)
    wing = wing ^ m3.Manifold.cube((9, 2 * W, 9)).translate((seam - .004 - 9, -W, 0))
    wing = wing - prism(cross(ring(R + .165 * k)), SIDE, -W, W) - m3.Manifold.cube((9, 2 * half + .016, 9)).translate((cx + .02 - 9, -half - .008, 0))
    b.add(D.piece("WING", "body", wing))
    a0, a1 = math.asin(min(.99, (zl - zw) / (R + .22 * k))), math.pi - math.asin(min(.99, (zl - zw - .02) / (R + .22 * k)))
    a = np.linspace(a0, a1, pick(34, 12, 5))
    ro, ri = R + .285 * k, R + .160 * k
    band = np.concatenate([np.stack([ro * np.cos(a), zw + ro * np.sin(a)], 1), np.stack([ri * np.cos(a), zw + ri * np.sin(a)], 1)[::-1]])
    for s in BOTH:
        b.add(*few(X.slab("WING EDGE", "rubber", band, SIDE, *sorted((s * (y_(1.425) - .10), s * (W / 2 - .012))), pick(.022, 0, 0), seg=pick(2, 1, 1))))
        if near:                                                      # what one walks on beside the cab, the flap behind the wheel
            yy = sorted((s * (half + .05), s * y_(1.27)))
            P = [(x, float(deck(x)) + .004) for x in np.linspace(max(cr + .05, x_(-.62)), x_(.50), pick(14, 8, 2))]
            b.add(X.slab("STEP TREAD", "blackpaint", np.array([*P, *[(x, z - .010) for x, z in P[::-1]]]), SIDE, *yy, 0))
            for x, z in (P[1:-1] if K.close() else ()):
                b.add(rbox("STEP TREAD", "greypaint", (.022, yy[1] - yy[0] - .05, .005), (x, sum(yy) / 2, z + .002), 0, 0))
            b.add(X.slab("MUD FLAP", "rubber", [(s * y_(.90), z_(.62)), (s * y_(1.42), z_(.62)), (s * y_(1.42), zl + .10), (s * y_(.90), zl + .10)], FRONT, xr + .028, xr + .040, 0))
    # ---- the frame between the wheels and back to the hinge
    yi = W / 2 - v.tyre_w
    yf, xh, zr0, zr1 = min(.42 * k, yi - .14), v.waist, .72 * k, 1.18 * k
    side = rounded([(xh + .22 * k, LO * k - .13 * k), (xh + .45 * k, zr0), (x_(1.1), z_(.72)), (x_(1.1), zr1 + .05 * k), (xh + .22 * k, UP * k + .10 * k)], .04 * k if near else 0, pick(4, 1, 1))
    for s in BOTH:
        b.add(X.slab("FRONT FRAME", "body", side if near else side[::1], SIDE, *sorted((s * (yf - .02), s * (yf + .012))), pick(.004, 0, 0), seg=1))
        if near:
            b.add(rbox("SPRING SEAT", "castiron", (.32 * k, .10 * k, .14 * k), (0, s * (yf + .05 * k), zw + .30 * k), 0, 0))
    b.add(rbox("FRONT FRAME", "body", (.05, 2 * yf, (UP - LO + .22) * k), (xh + .245 * k, 0, (UP + LO) / 2 * k), 0, 0))
    up, lo = UP * k, LO * k
    for z in (up, lo):                                                # a fork above and below, the tail's eye between
        for e in BOTH:
            b.add(X.slab("HINGE PLATE", "body", hinge_plate(xh + .25 * k, xh, .30 * k, .115 * k), X.TOP, z + e * .080 * k - .016 * k, z + e * .080 * k + .016 * k, pick(.005, 0, 0), seg=1))
        b.add(tube("HINGE PIN", "castiron", [(xh, 0, z - .125 * k), (xh, 0, z + .125 * k)], .055 * k, pick(24, 10, 5)))
        b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(xh, 0, .092 * k, 24), X.TOP, z + .097 * k, z + .115 * k, .004), *[X.screw((xh + .07 * k * math.cos(a), .07 * k * math.sin(a), z + .115 * k), (0, 0, 1), .014 * k) for a in np.radians(range(20, 380, 60))]))
    for s in BOTH if near else ():                                    # the steering cylinders' feet
        b.add(*(rbox("CYLINDER FOOT", "body", (.17 * k, .13 * k, .03 * k), (xh + .33 * k, s * (yf + .07 * k), steer_z(k) + e * .055 * k), 0, 0) for e in BOTH))
    zp = v.floor - .012
    b.add(rbox("PLATFORM", "chassis", (cx - cr - .10, 2 * half - .10, .06), ((cx + cr) / 2, 0, zp - .024), 0, 0), rbox("ENGINE", "dark", (x_(1.9) - cr, 2 * yf - .10, zp - .06 - zr0 - .02), ((x_(1.9) + cr) / 2, 0, (zp - .06 + zr0 + .02) / 2), 0, 0))
    b.add(*(rbox("CAB POST", "chassis", (.14 * k, 2 * yf - .04, zp - .03 - zr1 + .06), (xh + .34 * k, 0, (zp - .03 + zr1 - .06) / 2), 0, 0),))
    cooler(b, v, q, cr, yf, zr1)
    way_up(b, v, q, cr)
    b.boxes = [((x_(2.45) - cr, 1.9 * y_(1.2), z_(2.0) - z_(1.0)), ((x_(2.45) + cr) / 2, 0, (z_(2.0) + z_(1.0)) / 2)), ((v.nose - x_(.95), 2 * y_(1.2), z1 - z_(.95)), ((v.nose + x_(.95)) / 2, 0, (z1 + z_(.95)) / 2)), ((x_(1.9) - x_(1.1), 1.4, .25), (x_(1.5), 0, z_(2.2)))]
    return b.done()


def shrunk(q, G, r, low, hi, pulled, d):
    """The bonnet's skin ``d`` inside itself."""
    return D.blown([(a, w - d, max(e - d, 0)) for a, w, e in G[:-2]] + [(a - d, w - d * .7, e) for a, w, e in G[-2:]], r, low - .1, hi - d, pulled, .20, 4)


def shrunk_block(v, S, z0, z1, hung):
    return D.blown([(a - (.008 if i >= len(S) - 2 else 0), w - .008, e) for i, (a, w, e) in enumerate(S)], .03, z0, z1 - .008, hung, .20, 2, 3)


def on_line(G, y, what):
    """Where the outline seen from above is ``y`` wide."""
    P = np.array([(a, w) for a, w, *_r in G])[::-1]
    return float(np.interp(y, P[:, 1], P[:, 0]))


def badge_front(text, x, y, z, high) -> list:
    if not X.near():
        return []
    p = X.bold(text, high)
    lo, hi = min(q.V[:, 0].min() for q in p), max(q.V[:, 0].max() for q in p)
    R, at = K.against((x + .0025, y, z - high / 2), (1, 0, 0))
    out = [q.moved(t=(-(lo + hi) / 2, 0, 0)).moved(R, at) for q in p]
    for q in out:
        q.mat = "white"
    return out


def cooler(b, v, q, cr, yf, zr1):
    """Behind the cab: the cooler under its sloping lid, the air filter, hoses down to the hinge."""
    k, near = q.k, X.near()
    x0, x1, zt = v.waist - .510 * k, cr - .09, q.z(2.712)
    zb = zr1 + .60 * k
    half = [(x0, .56 * k, .06), (v.waist - .10 * k, .80 * k, .10), (x1, .80 * k, .05)]
    lid = lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.where(V[:, 2] > zb + .2, (V[:, 0] - x1) * .12 - .05 * (V[:, 1] / .8) ** 2, 0)], 1)      # noqa: E731
    M = D.blown(half, .030, float(zt) - .13, float(zt), lid, .2, pick(4, 1, 1), 1, 0)
    b.add(D.piece("COOLER LID", "plastic", M))
    core = D.blown([(x0 + .05, .50 * k, .05), (v.waist - .10 * k, .72 * k, .08), (x1 - .02, .72 * k, .04)], .02, zb, float(zt) - .10, None, .15, 1)
    b.add(*([D.piece("COOLER", "greypaint", core)] if near else []))
    if near:
        for s in BOTH:                                                # what one sees at its sides: a door with slats, a box, a pipe
            y = s * .72 * k
            xa, xc = v.waist - .06 * k, x1 - .05
            b.add(X.slab("COOLER DOOR", "blackpaint", rounded([(xa, zb + .06), (xc, zb + .06), (xc, zt - .20), (xa, zt - .20)], .03, pick(4, 1, 1)), SIDE, *sorted((y - s * .004, y + s * .022)), pick(.006, 0, 0), seg=1))
            b.add(*few([rbox("COOLER SLAT", "dark", (xc - xa - .08, .004, .012), ((xa + xc) / 2, y + s * .023, z), 0, 0) for z in np.linspace(zb + .12, zt - .26, 11)]))
        x, y = x1 + .035, -(.60 * k)
        b.add(X.revolve("AIR CLEANER", "plastic", [(0, 0), (.085 * k, 0), (.085 * k, .27 * k), (.10 * k, .30 * k), (.10 * k, .99 * k), (.09 * k, 1.01 * k), (0, 1.02 * k)], pick(28, 10, 6), "z").moved(t=(x - .16 * k, y * -.55, float(zt) - .32 * k)))
        for i, y in enumerate((-.38, -.30, .30, .38)):                # thick hoses from its foot to the frame
            P = K.through([(x0 + .40 * k, y * k, zb + .02), (x0 + .38 * k, y * k, zb - .10 * k), (v.waist + .02 * k, y * k * .9, zr1 + .34 * k), (v.waist + .30 * k, y * k * .9, zr1 + .32 * k)], pick(.05, .15, .4))
            b.add(tube("HOSE", "hose", P, (.036 if i % 2 else .022) * k, pick(9, 5, 3)))
        for s in BOTH if K.close() else ():                            # the two wide ones of the cooler, which hang out to the back
            P = K.through([(v.waist + dx * k, s * .115 * k, dz * k) for dx, dz in ((-.42, 2.18), (-.58, 2.16), (-.655, 2.02), (-.645, 1.85), (-.54, 1.68), (-.36, 1.565), (-.05, 1.55), (.22, 1.62))], .05)
            b.add(tube("HOSE", "hose", P, .066 * k, 12))
    xm = (v.waist + .30 * k + x1) / 2
    b.add(*(rbox("COOLER FOOT", "chassis", (x1 - v.waist - .20 * k, .09 * k, zb - zr1 + .08), (xm - .03 * k, s * (yf - .055 * k), (zb + zr1) / 2), 0, 0) for s in BOTH))


def way_up(b, v, q, cr):
    """The steps behind the front wheel and the bent bar one holds, on both sides; the bars at the cab's corners."""
    if not X.near():
        return
    k = q.k
    x0, x1 = q.x(-.955), max(q.x(-1.235), v.waist + .035 * k)
    y0, y1 = max(q.y(.90), .94 * k), q.y(1.34)
    bar_ = lambda P, r=.017, bend=.08: b.add(*X.pipe(P, r, bend, "orange_plate", "HAND RAIL", False, 7))      # noqa: E731
    for s in BOTH:
        for i, z in enumerate((.62, .93, 1.25)):
            zz = float(q.z(z))
            b.add(X.slab("STEP", "blackpaint", rounded([(x1, s * y0), (x0, s * y0), (x0, s * y1), (x1, s * y1)], .02, pick(3, 1, 1)), X.TOP, zz - .030, zz, pick(.004, 0, 0), seg=1))
            b.add(*few([rbox("STEP", "greypaint", (x0 - x1 - .04, .008, .006), ((x0 + x1) / 2, s * y, zz + .002), 0, 0) for y in np.linspace(y0 + .04, y1 - .04, 9)]))
        for y in (y0 + .02, y1 - .02):
            b.add(rbox("STEP", "blackpaint", (.050, .012, float(q.z(1.25)) - float(q.z(.62)) + .02), ((x0 + x1) / 2, s * y, float(q.z(.935))), 0, 0))
        b.add(rbox("STEP ARM", "chassis", (.17 * k, y0 + .04 - .40 * k, .07 * k), ((x0 + x1) / 2 + .06 * k, s * (y0 + .04 + .40 * k) / 2, float(q.z(1.25)) - .045 * k), 0, 0))
        y = s * q.y(1.315)
        P = [(q.x(.145), y, q.z(2.02)), (q.x(.145), y, q.z(2.77)), (q.x(-.10), y, q.z(2.77)), (q.x(-.52), y, q.z(2.55)), (q.x(-.80), y, q.z(2.22)), (q.x(-.955), y, q.z(1.75)), (q.x(-.955), y, q.z(1.23))]
        bar_([tuple(float(c) for c in p) for p in P], .017, .16)


def hinge_plate(x0, x, half, r):
    """A plate from the wide side at ``x0`` to the round end about the pin at ``x``."""
    s = 1 if x > x0 else -1
    q = np.linspace(-math.pi / 2, math.pi / 2, pick(16, 7, 3))
    o = np.concatenate([[(x0, -half), (x0, half)], np.stack([x + s * r * np.cos(q), r * np.sin(q)], 1)])
    return K._ccw(m3.CrossSection.hull_points(o).to_polygons()[0])


UP, LO = 1.30, 1.09                                                   # the hinge's two eyes, x k over the ground


def steer_z(k):
    return 1.06 * k


@drawn
def tail(v):
    """The rear half's frame."""
    b, W, k, near = Bench(v), v.width, v.tyre_r / .81, X.near()
    R, zw = v.tyre_r, v.tyre_r * .985
    xh, (xt, _y, zt) = v.waist, v.arm
    pair = dict(v.n)["pair"]
    xm, xr = -v.wheelbase + pair, -v.wheelbase
    yf = RAIL * k
    zr0, zr1 = .738 * k, 1.36 * k
    up, lo = UP * k, LO * k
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
    zb = zt - .172 * k                                                # the rails' top: the body lies on it
    y0 = yf - .055 * k
    o = rounded([(xs, zr0 + .26 * k), (xs - .15 * k, zr0 + .03 * k), (xs - .55 * k, zr0), (xm + .9 * k, zr0 - .012 * k), (xm + .5 * k, zw + .19 * k), (xr - .20 * k, zw + .19 * k), (xt - .12 * k, zt - .26 * k), (xt - .12 * k, zt - .12 * k), (xt + .20 * k, zb), (xs - .22 * k, zb), (xs, zr1 + .02 * k)], [.03 * k, .12 * k, .5 * k, .5 * k, .4 * k, .1 * k, .08 * k, .05 * k, .05 * k, .2 * k, .03 * k], pick(6, 2, 1))
    for s in BOTH:
        b.add(X.slab("REAR FRAME", "body", o, SIDE, *sorted((s * y0, s * (yf + .055 * k))), pick(.008, .004, 0), seg=pick(2, 1, 1)))
    b.add(rbox("REAR FRAME", "body", (.06 * k, 2 * yf, zr1 - zr0 - .27 * k), (xs - .02 * k, 0, (zr0 + .27 * k + zr1) / 2), 0, 0))
    for x, z in ((xm + 1.05 * k, 1.0 * k), ((xm + xr) / 2, zb - .16 * k), (xt + .30 * k, zb - .16 * k)):
        b.add(tube("CROSS TUBE", "body", [(x, -y0 - .01, z), (x, y0 + .01, z)], .085 * k, pick(24, 10, 5)))
    b.add(tube("SHAFT", "greypaint", [(xs - .02, 0, zr0 + .32 * k), (xm + R * .35, 0, zw)], .045 * k, pick(16, 8, 4)), tube("SHAFT", "greypaint", [(xm - R * .20, 0, zw + .02 * k), (xr + R * .35, 0, zw + .02 * k)], .045 * k, pick(16, 8, 4)))
    # ---- the rubber the body lies on, the hinge's plates behind
    if near:
        for s in BOTH:
            b.add(*(rbox("BODY PAD", "rubber", (.34 * k, .09 * k, .05 * k), (x, s * yf, zb + .024 * k), .006 if K.close() else 0, 1) for x in (xs - .75 * k, xm + .5 * k, (xm + xr) / 2)))
    for s in BOTH:
        b.add(X.slab("TIP EYE", "body", rounded([(xt + .06 * k, zt - .24 * k), (xt + .28 * k, zt - .24 * k), (xt + .20 * k, zb - .01 * k), (xt + .075 * k, zt + .070 * k), (xt - .055 * k, zt + .070 * k)], [.03, .02, .05, .06 * k, .06 * k], pick(7, 3, 1)), SIDE, *sorted((s * (yf - .075 * k), s * (yf + .075 * k))), pick(.006, 0, 0), seg=1))
    # ---- the rocking beams: one on each side, on its pin between the two axles, a rubber block on each axle
    xp = (xm + xr) / 2
    yb = yf + .118 * k
    beam = rounded([(xr - .17 * k, zw + .20 * k), (xr + .17 * k, zw + .20 * k), (xp - .20 * k, zw - .13 * k), (xp + .20 * k, zw - .13 * k), (xm - .17 * k, zw + .20 * k), (xm + .17 * k, zw + .20 * k), (xm + .17 * k, zw + .32 * k), (xp + .22 * k, zw + .17 * k), (xp - .22 * k, zw + .17 * k), (xr - .17 * k, zw + .32 * k)],
                   [.03, .12 * k, .14 * k, .14 * k, .12 * k, .03, .05, .20 * k, .20 * k, .05], pick(6, 2, 1))
    for s in BOTH:
        b.add(X.slab("ROCKING BEAM", "body", beam, SIDE, *sorted((s * (yb - .052 * k), s * (yb + .052 * k))), pick(.010, .005, 0), seg=pick(2, 1, 1)))
        if near:
            b.add(*(rbox("RUBBER SPRING", "rubber", (.22 * k, .10 * k, .10 * k), (x, s * yb, zw + .155 * k), .012 if K.close() else 0, 1) for x in (xm, xr)))
            b.add(*X.flat(X.pin("BEAM PIN", (xp, s * (yb - .02 * k), zw + .02 * k), .10 * k, .06 * k, s, 90, side=(s,))), rbox("REAR FRAME", "body", (.26 * k, .05 * k, .30 * k), (xp, s * (yf + .045 * k), zw + .12 * k), 0, 0))
        # the lifting cylinder's foot
        x, y, z = foot(v, k)
        for q in BOTH if near else ():
            b.add(X.slab("CYLINDER FOOT", "chassis", rounded([(x - .13 * k, z + .11 * k), (x - .13 * k, z - .12 * k), (x + .30 * k, z - .12 * k), (x + .30 * k, z + .15 * k)], [.11 * k, .11 * k, .03, .03], pick(6, 2, 1)), SIDE, s * y + q * .115 * k - .014 * k, s * y + q * .115 * k + .014 * k, pick(.004, 0, 0), seg=1))
        b.add(tube("CYLINDER PIN", "castiron", [(x, s * y - .145 * k, z), (x, s * y + .145 * k, z)], .042 * k, pick(20, 9, 5)), rbox("CYLINDER FOOT", "chassis", (.05 * k, y - yf + .15 * k, .24 * k), (x + .30 * k, s * (y + yf) / 2 + s * .05 * k, z + .01 * k), 0, 0))
        # rubber against the mud before the wheels behind and after them
        yo = W / 2 - .03
        if near:
            xq = xm + R + .10 * k
            b.add(rbox("FLAP ARM", "chassis", (.05 * k, yo - yf - .04, .05 * k), (xq, s * (yo + yf) / 2, zb - .10 * k), 0, 0), X.slab("MUD FLAP", "rubber", [(s * .50 * k, .50 * k), (s * yo, .50 * k), (s * yo, zb + .30 * k), (s * (yo - .10 * k), zb + .30 * k), (s * (yo - .38 * k), zb), (s * .50 * k, zb - .02 * k)], FRONT, xq + .025 * k, xq + .037 * k, 0))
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
    return v.waist - .79 * k, .66 * k, 1.235 * k


def fits(v) -> list:
    """Between its tyres there must be room for the frame and a cylinder on each side."""
    need = 2 * (v.tyre_w + .955 * v.tyre_r)
    n, out = dict(v.n), []
    short, far, wide = round(.97 * n["wheelbase"], 2), round(1.08 * n["wheelbase"], 2), round(1.04 * n["width"], 2)
    if v.width < need - 1e-6:
        out.append((f"Between tyres of {100 * v.tyre_w:.0f} cm the frame and its two cylinders have no room: this dumper is at least {need:.2f} m wide", ("width",)))
    if v.width > max(wide, need) + 1e-6:
        out.append((f"On a wider one the tipping cylinders would lean into their feet: this dumper is at most {wide:.2f} m wide", ("width",)))
    if v.wheelbase < short - 1e-6:
        out.append((f"On a shorter wheelbase the body would sit on its own hinge: this one has at least {short:.2f} m", ("wheelbase",)))
    if v.wheelbase > far + 1e-6:
        out.append((f"On a longer wheelbase the body would not reach the end of its frame: this one has at most {far:.2f} m", ("wheelbase",)))
    return out


MODULES = (
    Body("dumper", "Sloping bonnet", drawn(front), weight=5, asks=ASKS, base="dumper_tail"), Body("dumper_old", "Of the nineties, angular", old_front(OLD), weight=1, asks=ASKS, base="dumper_tail"),
    Shape("dumper_tail", "Dumper's rear frame", tail, asks=(*SIZES, "n", "waist")),
    Run("six_dumper", "Six, the last four in pairs", None, fits=fits, weight=5, asks=(*ROWS, "n"), wheels=six, steers=("bent",), angle={"bent": 45.0}, shapes={"wheel": "haul_wheel", "axle": "earth_axle"}))
