"""The middle of a backhoe loader (task 0891f): a frame from the shovel's towers to the digging arm, a narrow hood between the shovel's arms, wide wings
over the rear wheels, steps in front of them. Today's, and one of the nineties."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded
from ..kit import FRONT, SIDE, cross, prism, rbox, solid
from . import backhoe_skins
from ._kit import Bench, Body, Run
from .bodies import SIZES
from .loader_bodies import fender, grille, ladder, lamp, rail
from .runs import ROWS, four


@dataclass(frozen=True)
class Look:
    slope: float = .13                                                # how far the hood falls to the front
    lean: float = .06                                                 # its nose leans back
    nose: float = .16                                                 # the radius over the nose
    edge: float = .075                                                # and of its long edges
    hood: str = "body"
    mask: str = "blackpaint"                                          # what stands round the grille
    fender: str = "blackpaint"
    name: bool = True


NOW = Look()
OLD = Look(slope=.03, lean=.0, nose=.05, edge=.030, mask="body", fender="body")


def body(look):
    @drawn
    def make(v):
        b, L, W, k = Bench(v), look, v.width, v.width / 2.35
        near = X.near()
        (ax, _y, az), w = v.arm, v.arm_wide / 2
        s = math.hypot(v.face - ax, az) / 2.45
        yh = w - .190 * s                                             # the hood stands inside the rockers
        xc, xb = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
        x1, x0 = xc + .03, v.nose
        zb, zt = v.tyre_r + .30 * k, v.deck
        n, g = pick(9, 6, 1), pick(6, 3, 1)
        yf, u = min(.27 * k, yh - .02), v.under
        if L is NOW:
            backhoe_skins.skin(b, v, yf)
            zf = zt - L.slope * k
        else:
            # ---- the hood: one skin, cut off square at the cab and below
            e, far = L.edge * k, .25
            zf = zt - L.slope * k
            P = [(x1 - far, zb - far), (x0, zb - far), (x0 - L.lean * k, zf), (x1 - far, zt + L.slope * k * far / (x0 - x1))]
            rr = [.05, .05, L.nose * k, .05]
            M = X.cushion(P, rr, SIDE, -yh, yh, e, n, g) ^ prism(cross([(x1, zb), (x0 + 1, zb), (x0 + 1, zt + 1), (x1, zt + 1)]), SIDE, -W, W)
            curve = X.Curve(P, rr, SIDE, -yh, yh, e)
            gz = (zb + .05 * k, zf - .16 * k)
            gy = yh - .075 * k
            if near:
                M = M - prism(cross(rounded([(-gy, gz[0]), (gy, gz[0]), (gy, gz[1]), (-gy, gz[1])], .04 * k, pick(6, 3, 1))), FRONT, x0 - .10 * k, x0 + .2)
                for q in BOTH:
                    for z in (.28, .38, .48) if K.close() else ():        # the hood's slits
                        xs = x1 + .10 * k
                        M = M - prism(cross(rounded([(xs, zt - z * k), (xs + .34 * k, zt - z * k - .015), (xs + .34 * k, zt - z * k + .030), (xs, zt - z * k + .045)], .014, 4)), SIDE, *sorted((q * (yh - .012), q * (yh + .1))))
                if K.close():                                             # where it opens
                    for q in BOTH:
                        zl = zt - .60 * k
                        M = M - prism(cross([(x1 - 1, zl), (x0 - .12 * k, zl), (x0 - .12 * k, zl + .005), (x1 - 1, zl + .005)]), SIDE, *sorted((q * (yh - .010), q * (yh + .1))))
            b.add(X.true(solid("HOOD", L.hood, M, 32), curve))
            b.add(*grille(x0 - .035 * k - L.lean * k * .4, -gy + .004, gy - .004, gz[0] + .004, gz[1] - .004, 1, math.atan2(L.lean * k, zf - zb), 8))
            for q in BOTH:
                if near:                                                  # dark behind the slits
                    b.add(*few(rbox("HOOD SLIT", "dark", (.36 * k, .002, .30 * k), (x1 + .27 * k, q * (yh - .011), zt - .36 * k), 0, 0)))
                    lamp(b, x0 - .015 * k, q * (yh - .09 * k), zf - .075 * k, q, .13 * k)
                    if L.name:
                        wall = K.against((x0 - .42 * k, q * (yh + .0008), zf - .20 * k), (0, q, 0))
                        t = X.bold(f"FR {v.klass}", .11 * k)
                        lo, hi = min(p.V[:, 0].min() for p in t), max(p.V[:, 0].max() for p in t)
                        b.add(*[p.moved(t=(-(lo + hi) / 2, 0, 0)).moved(*wall) for p in t])
        # ---- the frame
        yf, u = min(.27 * k, yh - .02), v.under
        for q in BOTH:
            b.add(X.slab("FRAME RAIL", "body" if L is NOW else "chassis", [(v.rear, u + .14 * k), (xb + .30, u + .10 * k), (ax + .10, u + .10 * k), (x0 - .30 * k, zb - .20 * k), (x0 - .02, zb - .20 * k), (x0 - .02, zb + .01), (ax + .10, zb + .01), (xb + .30, u + .44 * k), (v.rear, u + .44 * k)], SIDE, *sorted((q * yf, q * (yf - .07 * k))), 0))
        b.add(rbox("GEARBOX", "castiron", (.62 * k, 2 * yf - .10 * k, .34 * k), (ax - .28 * k, 0, u + .24 * k), .03, pick(2, 0, 0)), rbox("ENGINE", "chassis", (x0 - x1 - .30 * k, 2 * yh - .12 * k, .10 * k), ((x0 + x1) / 2 - .05, 0, zb - .02), 0, 0))
        b.add(rbox("FRAME CROSS", "chassis", (.05, 2 * yf, .30 * k), (v.rear + .025, 0, u + .29 * k), 0, 0), rbox("FRONT BUMPER", "blackpaint", (.05, 2 * yf + .04, .22 * k), (x0 - .01, 0, zb - .10 * k), .006, pick(1, 0, 0)))
        for q in BOTH:                                                # the plate that carries the digging arm's frame
            b.add(X.slab("HOE PLATE", "chassis", rounded([(v.rear + .45 * k, u + .16 * k), (v.rear - .02, u + .16 * k), (v.rear - .02, u + .92 * k), (v.rear + .10 * k, u + .92 * k)], .02, pick(3, 1, 1)), SIDE, *sorted((q * (yf + .002), q * (yf + .022))), 0))
        # ---- the towers of the shovel's arms: a plate on both sides of each arm, a foot between them
        zl = az - .41 * s
        o = rounded([(ax - .20 * k, zb - .16 * k), (ax + .24 * k, zb - .16 * k), (ax + .16 * s, zl + .06 * s), (ax + .115 * s, az + .02 * s), (ax + .06 * s, az + .15 * s), (ax - .09 * s, az + .15 * s), (ax - .13 * s, az), (ax - .20 * k, zl)], np.array([.03, .05, .3, .10, .06, .06, .2, .2]) * (k if near else 0), pick(7, 3, 1))
        for q in BOTH:
            for y in (yh + .008, w + .062 * s) if near else (w + .062 * s,):
                b.add(X.slab("ARM TOWER", "body", o, SIDE, *sorted((q * y, q * (y + .018 * k))), pick(.004, 0, 0), seg=1))
            b.add(rbox("ARM TOWER", "body", (.40 * k, w + .062 * s - yh, .05 * k), (ax + .0 * k, q * (w + .062 * s + yh) / 2, zb - .13 * k), 0, 0), rbox("ARM TOWER", "body", (.30 * k, yh + .02 - yf, .10 * k), (ax, q * (yh + .02 + yf) / 2, zb - .10 * k), 0, 0))
            if near:
                b.add(*X.flat([*X.pin("ARM PIN", (ax, q * (w + .02 * s), az), .075 * s, .034 * s, q, 100, side=(q,)), *X.pin("CYLINDER PIN", (ax - .03 * s, q * (w + .02 * s), zl), .070 * s, .028 * s, q, -60, side=(q,)), *X.pin("CYLINDER PIN", (ax - .02 * s, q * (yh + .058 * s), az + .10 * s), .052 * s, .024 * s, 0)]))
        if L is NOW:
            b.boxes.append(((xc - v.rear, 2 * yf, .5 * k), ((xc + v.rear) / 2, 0, u + .3 * k)))
            return b.done()
        # ---- beside the frame, under the cab: tank and batteries, the steps in front of the rear wheels
        xw = -v.wheelbase + v.rear_r + .05
        xs = (xw, min(xc + .02, ax - .22 * k))
        ys = W / 2 - .10 * k
        zp = v.floor - .03
        for q in BOTH:
            if xs[1] - xs[0] > .16 and not near:
                b.add(rbox("TANK", "blackpaint", (xs[1] - xs[0], ys - yf - .02, zp - u - .16 * k), ((xs[0] + xs[1]) / 2, q * (ys + yf) / 2, (zp + u + .16 * k) / 2), 0, 0))
            elif xs[1] - xs[0] > .16:
                b.add(*ladder(*xs, q * (ys - .06), v.under + .16 * k, zp, q, 2))
                b.add(rbox("STEP ARM", "blackpaint", (xs[1] - xs[0] - .02, ys - .04 - yf, .03), ((xs[0] + xs[1]) / 2, q * (ys - .04 + yf) / 2, zp - .035), 0, 0))
                b.add(X.pressed("TANK" if q > 0 else "BATTERY BOX", "blackpaint", [(xs[0] + .01, u + .12 * k), (xs[1] - .01, u + .12 * k), (xs[1] - .01, zp - .06), (xs[0] + .01, zp - .06)], .04, SIDE, *sorted((q * (yf + .02), q * (ys - .19))), .022, pick(5, 2, 1), pick(3, 1, 1)))
        yc = v.room[1] / 2
        b.add(rbox("PLATFORM", "blackpaint", (xc - xb + .04, 2 * yc - .02, .05), ((xc + xb) / 2, 0, zp), .006, pick(1, 0, 0)))
        b.add(*(rbox("CAB FOOT", "castiron", (.10, .10, zp - .02 - u - .42 * k), (x, q * yf, (zp - .02 + u + .42 * k) / 2), 0, 0) for x in (xc - .16, xb + .16) for q in BOTH if zp - .02 - u - .42 * k > .02))
        # ---- wings over the rear wheels, small ones in front
        zw = v.rear_r * .985
        for q in BOTH:
            b.add(*fender("REAR FENDER", L.fender, -v.wheelbase, zw, v.rear_r + .075 * k, 24, 158, q * (yc + .004), q * (W / 2 + .004)))
        # ---- lamps behind on the wings, reflectors
        for q in BOTH:
            nm, xl, y, z = "LR"[q < 0], -v.wheelbase - (v.rear_r + .075 * k) * .90, q * (W / 2 - .12 * k), zw + v.rear_r * .52
            b.add(rbox("REAR LAMP CASE", "plastic", (.05, .20 * k, .10 * k), (xl - .02, y, z), .006, pick(1, 0, 0)))
            if near:
                for i, (what, kind, mat) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                    b.lamp("REAR LAMP", f"{what}.{nm}", kind, (.012, .052 * k, .078 * k), (xl - .047, y + q * (i - 1) * .060 * k, z), (-1, 0, 0), .005, mat, **({"function": "left" if q > 0 else "right"} if kind == "indicator" else {}))
        if near:                                                      # rails to climb up by
            for q in BOTH:
                b.add(*few(*rail([(x1 + .02, q * (yh - .01), zt - .12 * k), (x1 + .02, q * (yh + .05), zt - .08 * k), (x1 + .02, q * (yh + .05), zt + .16 * k), (x1 + .22 * k, q * (yh + .05), zt + .14 * k), (x1 + .22 * k, q * (yh + .05), zt - .10 * k), (x1 + .22 * k, q * (yh - .01), zt - .14 * k)], .011, .04)))
        b.boxes = [((x0 - x1, 2 * yh, zt - zb), ((x0 + x1) / 2, 0, (zt + zb) / 2)), ((xc - v.rear, 2 * yf, .5 * k), ((xc + v.rear) / 2, 0, u + .3 * k))]
        return b.done()
    return make


MODULES = (Body("backhoe", "Hood between the arms", body(NOW), weight=5, version=2, asks=(*SIZES, "face", "exhaust", "klass")), Body("backhoe_old", "Of the nineties", body(OLD), weight=1, asks=(*SIZES, "face", "klass")),
           Run("four_hoe", "Four wheels, small ones in front", None, weight=5, asks=ROWS, wheels=four, steers=("front",), angle={"front": 32.0}, shapes={"wheel": "bar_wheel", "axle": "earth_axle"}),
           Run("four_hoe_all", "Four wheels, all steered", None, weight=2, asks=ROWS, wheels=four, steers=("all",), fits=lambda v: [("These large rear wheels have no room to steer under the cab", ("run", "size"))] if v.rear_r > .68 else [], angle={"all": 12.0}, shapes={"wheel": "bar_wheel", "axle": "earth_axle"}))
