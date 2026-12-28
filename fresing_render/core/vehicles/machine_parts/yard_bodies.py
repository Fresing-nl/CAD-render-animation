"""Small loaders that bend in the middle, with one arm (task 0891f, round 2): the yard loader – a seat under a roof on two hoops, or a small cab – and the bigger one whose
arm slides out. Tail, housing under the seat, rear frame; the front frame with the two slanting plates the arm hangs between. Forms after photographs, sizes after makers'
tables (``tasks/0891/REF-yard-loader.md``). ``k`` = the wheel's radius against the yard loader's, 0.36 m."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, solid
from ._kit import Bench, Body, Mount, Place, Shape
from . import earth_cabs as C
from .bodies import SIZES
from .loader_bodies import ears, fender, groove, lamp
from .yard_arms import C as RAM_AT, FOOT, reach


@dataclass(frozen=True)
class Look:
    hood: bool = False                                                # a tall hood behind the cab, its grille wrapped round the back
    housing: str = "greypaint"
    pan: float = .50


YARD, TELE = Look(), Look(True, "blackpaint", .44)


def rear(look):
    @drawn
    def make(v):
        b, W, k = Bench(v), v.width, v.rear_r / .36
        near, close = X.near(), K.close()
        r, w2, xw, x0 = v.rear_r, v.rear_w, -v.wheelbase, v.rear
        zw = r * .985
        xh = v.seat[0] - v.room[0] / 2                                # the tail begins here
        z0, zt = v.under + .12 * k, v.deck
        yh, R = W / 2 - .02, r + .050 * k
        yi = W / 2 - w2 - .03
        wells = [prism(cross(K.circle(xw, zw, R, pick(72, 36, 12))), SIDE, *sorted((s * yi, s * 3))) for s in BOTH]
        rc = .19 * min(k, 1.25)
        cut = lambda o, a=-3, c=3: prism(cross(K._ccw(np.array(o, float))), SIDE, a, c)      # noqa: E731
        # ---- the tail: it is the weight too
        if look.hood:
            zb = z0 + .35 * k                                         # the band's upper edge
            xb = xh + .02
            band = X.cushion([(x0, -yh), (x0, yh), (xb, yh), (xb, -yh)], [rc * 1.2, rc * 1.2, 0, 0], TOP, z0, zb, .030 * k, pick(10, 6, 1), pick(5, 3, 1))
            band = band ^ cut([(xb + 1, z0 - 1), (xb + 1, zb + 1), (x0 - .1, zb + 1), (x0 - .1, zb - .05), (x0 + .03, zb - .05), (x0 + .05 * k, z0 + .16 * k), (x0 + .22 * k, z0 - .01)])
            ho = yh - .07 * k
            line = [(x0 + .015, zb - .10), (x0 + .02, zb + .22 * k), (x0 + .17 * k, zt - .02 * k), (xh + .02, zt + .02), (xh + .02, zb - .10)]
            hood = X.cushion(line, [0, .10 * k, .16 * k, 0, 0], SIDE, -ho, ho, .115 * k, pick(12, 7, 1), pick(8, 5, 1))
            hood = hood ^ X.cushion([(x0 - .02, -ho - .01), (x0 - .02, ho + .01), (xb, ho + .01), (xb, -ho - .01)], [.20 * k, .20 * k, 0, 0], TOP, zb - .2, zt + .5, 0, pick(12, 8, 1))
            for w in wells:
                band, hood = band - w, hood - w
            hood = hood ^ cut([(-99, zb - .05), (xh, zb - .05), (xh, 9), (-99, 9)])
            g = [(x0 - .1, zb + .045 * k), (x0 + .24 * k, zb + .045 * k), (x0 + .32 * k, zt - .13 * k), (x0 + .20 * k, zt - .07 * k), (x0 - .1, zt - .07 * k)]
            G = cross(rounded(g, [0, .04 * k, .06 * k, .02, 0], pick(5, 3, 1)))
            grille = hood ^ prism(G, SIDE, -3, 3)
            hood = hood - prism(G.offset(.004, m3.JoinType.Round, 2.0, 16), SIDE, -3, 3)
            x1w = xh - .07 * k
            win = cross(rounded([(x0 + .32 * k, zb + .06 * k), (x1w, zb + .06 * k), (x1w, zt - .125 * k), (x0 + .41 * k, zt - .135 * k)], .05 * k, pick(5, 2, 1)))
            sides = [prism(win, SIDE, *sorted((s * (ho - .04), s * (ho + .1)))) for s in BOTH]
            panel = m3.Manifold.batch_boolean([hood ^ q for q in sides], m3.OpType.Add)
            for q in sides if near else ():
                hood = hood - q
            if close:                                                 # slits all round the grille, the lid's seam
                for z in np.arange(zb + .085 * k, zt - .10 * k, .034 * k):
                    grille = grille - (prism(cross([(x0 - .2, z), (x0 + .20 * k, z), (x0 + .20 * k, z + .011 * k), (x0 - .2, z + .011 * k)]), SIDE, -3, 3) - X.cushion([(x0 + .022, -ho + .012), (x0 + .022, ho - .012), (xb, ho - .012), (xb, -ho + .012)], [.19 * k, .19 * k, 0, 0], TOP, z - .1, z + .1, 0, 8))
            b.add(solid("TAIL", "body", band, 32), solid("HOOD", "body", hood, 32), solid("GRILLE", "blackpaint", grille, 32), *([solid("SIDE VENT", "blackpaint", panel, 32)] if near else []),
                  rbox("ENGINE", "dark", (xh - x0 - .2 * k, 2 * ho - .16 * k, zt - zb - .12 * k), ((xh + x0 + .1 * k) / 2, 0, (zt + zb - .06 * k) / 2), 0, 0))
            zl, yl = zb - .15 * k, yh - rc * 1.2 - .10 * k
            xl = x0 + .03 + (.02 * k) * (zb - .05 - zl) / (zb - .05 - z0 - .16 * k)
        else:
            line = [(x0 + .10 * k, z0), (x0 + .012, z0 + .12 * k), (x0, z0 + .30 * k), (x0 + .035 * k, zt - .15 * k), (x0 + .20 * k, zt - .015 * k), (xh + .02, zt + .015), (xh + .02, z0)]
            tail = X.cushion([(x0, -yh), (x0, yh), (xh + .02, yh), (xh + .02, -yh)], [rc, rc, 0, 0], TOP, z0, zt + .02, (.012, .085 * k), pick(12, 7, 1), pick(8, 4, 1))
            tail = tail ^ cut(rounded(line, [.04 * k, .10 * k, .3 * k, .35 * k, .20 * k, 0, 0], pick(8, 4, 1)))
            for w in wells:
                tail = tail - w
            zs = z0 + .30 * k                                         # the seam between weight and hood
            if near:
                q = rounded([(-.23 * W, zs + .09 * k), (.23 * W, zs + .09 * k), (.21 * W, zt - .13 * k), (-.21 * W, zt - .13 * k)], .045 * k, pick(6, 3, 1))
                slot = rounded([(-.20 * W, zs - .15 * k), (.20 * W, zs - .15 * k), (.20 * W, zs - .055 * k), (-.20 * W, zs - .055 * k)], .02 * k, pick(4, 2, 1))
                for o in (q, slot):
                    tail = tail - prism(cross(o), FRONT, x0 - .1, x0 + .035)
                if close:
                    ring = X.cushion([(x0 + .012, -yh + .012), (x0 + .012, yh - .012), (xh + 1, yh - .012), (xh + 1, -yh + .012)], [rc, rc, 0, 0], TOP, zs - .1, zs + .1, 0, 12)
                    tail = tail - (prism(cross([(x0 - 1, zs - .004), (xh + 1, zs - .004), (xh + 1, zs + .004), (x0 - 1, zs + .004)]), SIDE, -3, 3) - ring)
                b.add(rbox("GRILLE", "blackpaint", (.006, .48 * W, zt - zs - .20 * k), (x0 + .033, 0, (zt + zs - .04 * k) / 2), 0, 0), rbox("GRILLE", "blackpaint", (.006, .42 * W, .11 * k), (x0 + .033, 0, zs - .10 * k), 0, 0))
                b.add(*few(*(rbox("GRILLE SLAT", "blackpaint", (.022, .46 * W, .007), (x0 + .024, 0, z), 0, 0) for z in np.arange(zs + .12 * k, zt - .15 * k, .026 * k))))
            b.add(solid("TAIL", "body", tail, 32))
            zl, yl, xl = zs - .10 * k, yh - rc - .035 * k, x0 + .012
        for s in BOTH:
            c_ = "L" if s > 0 else "R"
            if near:
                b.add(rbox("REAR LAMP", "blackpaint", (.026, .125 * k, .062 * k), (xl - .001, s * yl, zl), .008 if close else 0, 1 if close else 0))
            for nm, fn, mm, d in (("tail", "tail", "lens_red", -.038), ("stop", "stop", "lens_red", 0), ("indicator_rear", "indicator", "lens_amber", .038)):
                if near:
                    b.lamp("REAR LAMP", f"{nm}.{c_}", fn, (.010, .034 * k, .046 * k), (xl - .015, s * (yl + d * k), zl), (-1, 0, 0), .004, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
        b.add(rbox("TOW JAW", "castiron", (.14 * k, .09 * k, .025 * k), (x0 + .055 * k, 0, z0 + .035 * k), 0, 0), rbox("TOW JAW", "castiron", (.14 * k, .09 * k, .025 * k), (x0 + .055 * k, 0, z0 + .115 * k), 0, 0), tube("TOW PIN", "steel", [(x0 + .005 * k, 0, z0), (x0 + .005 * k, 0, z0 + .19 * k)], .012 * k, pick(12, 6, 4)))
        b.boxes.append(((xh - x0, 2 * yh - .06, zt - z0), ((xh + x0) / 2, 0, (zt + z0) / 2)))
        # ---- the housing under the seat, over the wheels
        xs = min(max(v.seat[0] + .16, xw + math.sqrt(max(R * R - (v.floor - .10 - zw) ** 2, 0)) + .03), v.waist - .36)                      # its front, the feet before it
        yc = min(v.room[1] / 2 - .012, W / 2 - .04)
        ztop = v.floor + look.pan - .165
        lowz = zw + .12 * k
        seatbox = X.cushion([(xh - .01, lowz), (xs, lowz), (xs, ztop - .09), (xs - .07, ztop), (xh - .01, ztop + .03)], [0, .02, .05, .06, 0], SIDE, -yc, yc, .030 * k, pick(8, 4, 1), pick(5, 3, 1)) ^ cut([(xh, 0), (99, 0), (99, 9), (xh, 9)])
        for w in wells:
            seatbox = seatbox - w
        if close and xs - xh > .4:                                    # the cover's seam in its side
            o = rounded([(xh + .07, lowz + .22 * k), (xs - .12, lowz + .22 * k), (xs - .12, ztop - .09), (xh + .07, ztop - .06)], .03, 4)
            if o[:, 1].max() - lowz - .22 * k > .06:
                for s in BOTH:
                    seatbox = seatbox - prism(groove(o, .006), SIDE, *sorted((s * (yc - .008), s * (yc + .1))))
        b.add(solid("HOUSING", look.housing, seatbox, 32))
        if close:
            zz = (max(lowz + .22 * k, zw + R + .03) + ztop - .09) / 2
            for s in BOTH:
                b.add(*(X.badge(f"FR {v.lifts:g}", x0 + .24 * k, x0 + .56 * k, zb - .20 * k, zb - .08 * k, s * yh, s, .12 * k) if look.hood else X.badge(f"FR {v.lifts:g}", x0 + rc + .04, xh - .06, zs + .10 * k, zs + .21 * k, s * yh, s, .10 * k)))
                b.add(X.slab("COVER LATCH", "blackpaint", rounded([(xs - .20, zz - .02), (xs - .15, zz - .02), (xs - .15, zz + .02), (xs - .20, zz + .02)], .008, 3), SIDE, *sorted((s * (yc - .004), s * (yc + .006))), .002))
        # ---- fenders
        for s in BOTH:
            b.add(*fender("REAR FENDER", "blackpaint", xw, zw, R, 22, 152, s * (min(yc, yh) - .02 if W / 2 - min(yc, yh) > .07 else yi), s * (W / 2 + .004), t=.012, lip=.030 * k))
        # ---- the frame from the tail to the hinge
        yf = min(.17 * k, W / 2 - w2 - .06)
        xf = v.waist - .13 * k
        zf = (v.under + .06 * k, min(zw + .12 * k, v.floor - .09))
        for s in BOTH:
            b.add(X.slab("REAR FRAME", "body", rounded([(xh - .05, zf[0]), (xf, zf[0]), (xf, zf[1]), (xh - .05, zf[1])], .02, pick(4, 1, 1)), SIDE, *sorted((s * (yf - .012), s * yf)), pick(.003, 0, 0), seg=1))
        b.add(rbox("REAR FRAME", "body", (.035 * k, 2 * yf, zf[1] - zf[0]), (xf, 0, sum(zf) / 2), 0, 0), rbox("ENGINE", "dark", (xf - xh - .25 * k, 2 * yf - .03, zf[1] - zf[0] + .05), ((xf + xh - .2 * k) / 2, 0, sum(zf) / 2 + .02), 0, 0))
        for z in (zf[1] - .035 * k, zf[0] + .035 * k):
            b.add(*ears("HINGE PLATE", "body", xf, 0, yf * .72, z + .026 * k, .022 * k, v.waist, .034 * k), *ears("HINGE PLATE", "body", xf, 0, yf * .72, z - .026 * k, .022 * k, v.waist, .034 * k))
            b.add(tube("HINGE PIN", "castiron", [(v.waist, 0, z - .055 * k), (v.waist, 0, z + .055 * k)], .034 * k, pick(20, 9, 5)))
        # ---- where the feet stand, the sill below it with its step
        xe = v.seat[0] + v.room[0] / 2
        half = v.room[1] / 2
        b.add(X.slab("PLATFORM", "blackpaint", rounded([(xs - .02, -half + .02), (xe - .02, -half + .02), (xe - .02, half - .02), (xs - .02, half - .02)], .04, pick(5, 2, 1)), TOP, v.floor - .045, v.floor - (.004 if look.hood else 0), pick(.005, 0, 0), seg=1))
        b.add(rbox("PLATFORM BEAM", "chassis", (.05, 2 * half - .12, .05), (xs + .06, 0, v.floor - .07), 0, 0), rbox("PLATFORM BEAM", "chassis", (.05, 2 * yf, max(v.floor - .045 - zf[1], .02)), (xf - .06, 0, (v.floor - .045 + zf[1]) / 2), 0, 0))
        xa, xb_ = xw + R + .045 * k, min(xe - .03, v.waist - .06)
        zs0 = max(v.under + .05, .28)
        if xb_ - xa > .16:
            ys = min(W / 2 - .05, half + .06)
            o = [(xa + .02, zs0), (xb_ - .10 * k, zs0), (xb_, zs0 + .10 * k), (xb_, v.floor - .05), (xa - .02, v.floor - .05)]
            for s in BOTH:
                if not near:
                    b.add(rbox("SILL", "body", (xb_ - xa, ys - yf - .055, v.floor - .05 - zs0), ((xa + xb_) / 2, s * (yf + ys - .015) / 2, (v.floor - .05 + zs0) / 2), 0, 0))
                    continue
                b.add(X.pressed("SILL", "body", o, [.03, .05, .05, .01, .01], SIDE, *sorted((s * (yf + .02), s * (ys - .035))), .018, pick(5, 2, 1), pick(3, 1, 1)))
                b.add(rbox("STEP", "blackpaint", (xb_ - xa - .10 * k, .09, .022), ((xa + xb_ - .06 * k) / 2, s * (ys - .01), zs0 + .04), .004 if close else 0, 1 if close else 0))
                b.add(*few(*(rbox("STEP TREAD", "greypaint", (.010, .075, .006), (x, s * (ys - .01), zs0 + .054), 0, 0) for x in np.linspace(xa + .05, xb_ - .12 * k, 6))))
        return b.done()
    return make


def front(look):
    @drawn
    def make(v):
        b, W, k = Bench(v), v.width, v.tyre_r / .36
        r, w1 = v.tyre_r, v.tyre_w
        near, close = X.near(), K.close()
        (ax, _y, az), L = v.arm, reach(v)[0]
        s_ = L / 1.5
        y, t = v.arm_wide / 2 + .036 * s_, .008 * s_
        zw, u = r * .985, v.under + .05 * k
        xb = v.waist + .10 * k
        xn = min(v.nose, r + .02)
        cx, cz = ax + RAM_AT[0] * L, az + RAM_AT[1] * L                # the tipping cylinder's pin
        fx, fz = ax + FOOT[0] * L, az + FOOT[1] * L                    # the lifting one's
        o = [(xb, u + .02 * k), (xn - .10 * k, u), (xn, u + .06 * k), (xn - .02 * k, zw + .02 * k), (r * .55, zw + .20 * k), (ax + .20 * s_, az - .30 * s_), (ax + .115 * s_, az + .02 * s_), (cx + .085 * s_, cz + .05 * s_), (cx - .01 * s_, cz + .085 * s_), (cx - .085 * s_, cz - .01 * s_),
             (min(fx - .10 * s_, ax - .20 * s_), fz + .02 * s_), (min(fx - .10 * s_, xb), fz - .16 * s_), (xb, zw + .16 * k)]
        rr = np.array([.02, .05, .04, .08, .16, .25, .08, .07, .06, .07, .25, .12, .06]) * k
        line = rounded(o, rr, pick(8, 3, 1))
        hole = rounded([(ax + .02 * s_, zw + .30 * k), (ax + .24 * s_, zw + .24 * k), (ax + .08 * s_, fz - .10 * s_), (ax - .02 * s_, fz - .10 * s_)], .035 * k, pick(6, 2, 1))
        for q in BOTH:
            b.add(X.slab("FRONT FRAME", "body", line, SIDE, *sorted((q * (y - t), q * (y + t))), pick(.004, 0, 0), seg=1, holes=[hole] if near and fz - .10 * s_ > zw + .42 * k else ()))
            if near:
                b.add(*X.flat([X.boss("PIN EYE", (ax, q * y, az), t + .010 * s_, .070 * s_), X.boss("PIN EYE", (fx, q * y, fz), t + .008 * s_, .055 * s_), X.boss("PIN EYE", (cx, q * y, cz), t + .008 * s_, .050 * s_)]))
                b.add(*X.flat(X.pin("ARM PIN", (ax, q * y, az), t + .020 * s_, .034 * s_, q, 60)))
        for x, z, rp in ((ax, az, .032), (fx, fz, .024), (cx, cz, .022)):
            b.add(tube("ARM PIN" if rp > .03 else "CYLINDER PIN", "castiron", [(x, -y - .012 * s_, z), (x, y + .012 * s_, z)], rp * s_, pick(20, 9, 5)))
        b.add(rbox("FRONT FRAME", "body", (xn - xb - .12 * k, 2 * y, .016 * k), ((xn + xb) / 2 - .02 * k, 0, u + .018 * k), 0, 0), rbox("FRONT FRAME", "body", (.018 * k, 2 * y, max(zw + .02 * k - u, .05)), (xb + .012 * k, 0, (zw + .04 * k + u) / 2), 0, 0))
        b.add(tube("CROSS TUBE", "body", [(xb + .05 * k, -y, zw + .10 * k), (xb + .05 * k, y, zw + .10 * k)], .030 * k, pick(18, 8, 5)))
        zf = (v.under + .06 * k, min(v.rear_r * .985 + .12 * k, v.floor - .09))
        for z in (zf[1] - .035 * k, zf[0] + .035 * k):
            b.add(*ears("HINGE PLATE", "body", xb + .010 * k, 0, min(y, .17 * k) * .72, z, .028 * k, v.waist, .034 * k))
        b.add(rbox("FRONT FRAME", "body", (.016 * k, 2 * y, zf[1] - zf[0]), (xb + .012 * k, 0, sum(zf) / 2), 0, 0))
        # ---- fenders on their brackets, the lamps on posts
        R = r + .050 * k
        yo = W / 2 + .004
        yi = max(W / 2 - w1 - .02, y + .03)
        for q in BOTH:
            b.add(*fender("FRONT FENDER", "blackpaint", 0.0, zw, R, 48, 158, q * yi, q * yo, t=.012, lip=.030 * k))
            if near:
                a = math.radians(140)
                b.add(rbox("FENDER ARM", "blackpaint", (.05 * k, yi - y + .06, .05 * k), (R * math.cos(a), q * (yi + y) / 2, zw + R * math.sin(a) - .035 * k), 0, 0))
                xl, zl, yl = ax + .24 * s_, max(az - .12 * s_, zw + R + .20 * k), min(y + .20 * k, W / 2 - .12)
                b.add(*X.flat([tube("LAMP POST", "blackpaint", K.through([(xl - .10 * k, q * y, zl - .20 * k), (xl - .10 * k, q * (y + .10 * k), zl - .19 * k), (xl - .06 * k, q * yl, zl - .03 * k)], pick(.02, .03, .5)), .015 * k ** .5, pick(10, 5, 3))]))
                lamp(b, xl, q * yl, zl, q, .125 * k ** .6)
        b.boxes = [((xn - xb, 2 * y, zw + .2 * k - u), ((xn + xb) / 2, 0, (zw + .2 * k + u) / 2)), ((.36 * s_, 2 * y, az - zw), (ax, 0, (az + zw) / 2))]
        return b.done()
    return make


# ------------------------------------------------------------------------------------------------- the driver's places
def hoop(v) -> dict:
    """The roof's hoop, seen from the side: its foot in front, its bends, its foot on the housing."""
    x1, xh = v.seat[0] + v.room[0] / 2 - .045, v.seat[0] - v.room[0] / 2
    zr = v.top - .075
    return {"x1": x1, "x0": xh + .10, "zr": zr, "lean": .20, "y": v.room[1] / 2 - .045, "zs": v.floor + YARD.pan - .165}


@drawn
def open_roof(v):
    """A seat between two hoops of square tube, a roof on them: nothing at the sides but a rail."""
    h = hoop(v)
    x1, x0, zr, y, zs = h["x1"], h["x0"], h["zr"], h["y"], h["zs"]
    xf, xr = x1 - h["lean"], x0 - .015
    m = Model([])
    mat = "greypaint"
    for s in BOTH:
        P = [(x1, s * y, v.floor), (x1, s * y, v.floor + .34), (xf, s * (y - .02), zr), (xr, s * (y - .02), zr - .03), (x0, s * y, zs + .02)]
        m.parts += X.pipe(P, .026, .11, mat, "ROOF POST", nuts=False, n=6) if X.near() else [tube("ROOF POST", mat, P, .028, 4)]
        if X.near():
            m.parts += X.pipe([(x1 - .008, s * y, v.floor + .30), (x1 - .16, s * (y + .010), v.floor + .33), (x1 - .30, s * (y + .010), v.floor + .06), (x1 - .30, s * y, v.floor)], .014, .07, mat, "GUARD RAIL", nuts=False)
            m.parts += X.pipe([(x0 + .004, s * y, zs + .50), (v.seat[0] - .02, s * (y + .008), zs + .47), (v.seat[0] + .04, s * (y + .008), zs + .40), (v.seat[0] + .04, s * y, zs)], .014, .07, mat, "GUARD RAIL", nuts=False)
        m.parts += few(rbox("POST FOOT", mat, (.12, .085, .012), (x1, s * y, v.floor + .006), .003, 1), rbox("POST FOOT", mat, (.12, .085, .012), (x0, s * y, zs + .022), .003, 1), *(X.screw((x + d, s * (y + e), z), (0, 0, 1), .012, washer=False) for x, z in ((x1, v.floor + .012), (x0, zs + .028)) for d in (-.045, .045) for e in (-.028, .028)))
    m.parts += [tube("ROOF BEAM", mat, [(x, -y + .02, z), (x, y - .02, z)], .020, pick(10, 6, 4)) for x, z in ((xf - .10, zr), (xr + .12, zr - .025))]
    if X.near():
        for z in (zs + .20, zs + .52, zs + .60):
            m.parts.append(tube("BACK RAIL", mat, [(x0 - .002, -y, z), (x0 - .002, y, z)], .012, pick(10, 6, 4)))
    top = X.cushion([(xf + .13, -v.room[1] / 2), (xf + .13, v.room[1] / 2), (xr - .07, v.room[1] / 2), (xr - .07, -v.room[1] / 2)], .085, TOP, v.top - .062, v.top, (.010, .022), pick(9, 4, 1), pick(5, 2, 1))
    if K.close():
        for d in np.linspace(-.24, .24, 4) * v.room[1]:
            top = top - prism(cross([(d - .012, v.top - .006), (d + .012, v.top - .006), (d + .016, v.top + .1), (d - .016, v.top + .1)]), FRONT, xr + .05, xf + .02)
    m.parts.append(solid("ROOF", "blackpaint", top, 32))
    if X.near():
        for s in BOTH:
            for x, to in ((xf + .115, 1), (xr - .055, -1)):
                K.work_lamp(m, f"work_{'front' if to > 0 else 'rear'}.{'L' if s > 0 else 'R'}", (x, s * (y - .06), v.top - .11), (to, 0, -.25), (.10, .07, .05), "work")
        C.driver(m, v.seat[0], 0.0, v.floor, True, high=YARD.pan, near_=.06, foot=.62)
        for s in BOTH:                                                # a mirror on each front post
            c = (xf + .10, s * (y + .11), zr - .22)
            m.parts += [tube("MIRROR ARM", "blackpaint", [(xf + .03, s * y, zr - .16), (c[0], c[1], c[2] + .10)], .008, 6), X.pressed("MIRROR", "plastic", [(c[1] - .06, c[2] - .10), (c[1] + .06, c[2] - .10), (c[1] + .06, c[2] + .10), (c[1] - .06, c[2] + .10)], .03, FRONT, c[0] - .03, c[0] + .01, .010, pick(5, 2, 1), pick(3, 1, 1)), rbox("MIRROR GLASS", "mirror", (.002, .10, .17), (c[0] - .031, c[1], c[2]), 0, 0)]
    else:
        m.parts += [rbox("SEAT", "vinyl", (.12, .46, .5), (v.seat[0] - .24, 0, v.floor + .80), 0, 0), *(rbox("MIRROR", "plastic", (.04, .12, .20), (xf + .09, s * (y + .11), zr - .22), 0, 0) for s in BOTH)]
    m.boxes = [((xf - xr + .2, v.room[1], .07), ((xf + xr) / 2 + .03, 0, v.top - .035))]
    return m


def roof_mounts(v) -> dict:
    h = hoop(v)
    xf, xr = h["x1"] - h["lean"], h["x0"]
    return {"roof_front": Mount((xf - .10, 0.0, v.top - .001), (0, 0, 1), v.room[1] / 2 - .10), "roof_rear": Mount((xr + .12, 0.0, v.top - .001), (0, 0, 1), v.room[1] / 2 - .10), "post_l": Mount((h["x0"], h["y"] + .024, h["zs"] + .72), (0, 1, 0), .04),
            "post_rear": Mount((h["x0"], h["y"] + .024, h["zs"] + .30), (0, 1, 0), .04)}


YARD_CAB = C.Look(front=((.02, -.02), (.0, .06), (.0, .36), (.115, .925)), back=((.965, .925), (1.0, .50), (1.0, .235), (.52, .205), (.40, -.02)), round_=(.04, .8, .8, .09, .09, .8, .05, .16, .03), panes=((2, 3),), left=(("door", .03, .52, .03), ("pane", .58, .955, .42)),
                  right=(("pane", .04, .52, .06), ("pane", .58, .955, .42)), rear=.44, posts=.046, over=(.10, .05, .025), high=.090, mirrors=.10, lamps=1, seat=.66, foot=.40, pan=YARD.pan, body=((1.3, .40), (.555, .40), (.555, -.3), (1.3, -.3)))
TELE_CAB = C.Look(front=((.02, -.02), (.0, .08), (.0, .32), (.135, .925)), back=((.93, .925), (1.0, .46), (1.0, .235), (.50, .205), (.40, -.02)), round_=(.05, .15, .15, .16, .16, .15, .06, .18, .03), panes=((2, 3),), left=(("door", .03, .52, .03), ("pane", .58, .945, .38)),
                  right=(("pane", .04, .52, .05), ("pane", .58, .945, .38)), rear=.36, posts=.054, over=(.14, .10, .02), high=.150, mirrors=.18, lamps=1, seat=.60, foot=.40, roof="blackpaint", dome=True)
YSIZE = (*SIZES, "waist", "lifts")
MODULES = (
    Body("yard", "Yard loader's two halves", rear(YARD), weight=4, asks=YSIZE, base="yard_front"), Shape("yard_front", "Front half with the arm's tower", front(YARD), asks=(*YSIZE, "face")),
    Body("tele", "Two halves, a tall hood behind", rear(TELE), weight=2, asks=YSIZE, base="tele_front"), Shape("tele_front", "Front half with the arm's tower", front(TELE), asks=(*YSIZE, "face")),
    Place("yard_roof", "Seat under a roof", open_roof, weight=5, asks=("floor", "top", "seat", "room", "lifts"), mounts=roof_mounts, gives=("roof",)), C._place("yard_cab", "Small cab, round it glass", YARD_CAB, 3), C._place("tele_cab", "Cab, black, round it glass", TELE_CAB, 4))

