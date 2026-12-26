"""The small site dumper's two halves (task 0891f): behind the hood over the engine, the driver's platform, the rear frame; in front the short frame under the
tub. And its open place: a seat under a roll bar that folds.

The numbers belong to a 6 t with tyres of 0.53 m; ``k`` = this one's size against that.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, solid
from ..machines import bent
from ._kit import Bench, Body, Field, Mount, Option, Place, Run, Shape
from .bodies import SIZES
from .dumper_bodies import hinge_plate
from .earth_cabs import SITE, driver
from .earth_wheels import four
from .loader_bodies import fender, grille, ladder, louvres
from .runs import ROWS


def frame(b, k, xh, x1, z0, z1, yf, fork, name):
    """Two plates from the hinge to ``x1``, the plate behind the hinge, the hinge's half: a ``fork`` or the eye between."""
    s = 1 if x1 > xh else -1
    xa = xh + s * .20 * k
    for q in BOTH:
        b.add(X.slab(name, "chassis", rounded([(xa, z0), (x1, z0 + .02 * k), (x1, z1 - .02 * k), (xa, z1)], .03 * k, pick(4, 1, 1)), SIDE, *sorted((q * (yf - .014), q * (yf + .010))), pick(.004, 0, 0), seg=1))
    b.add(rbox(name, "chassis", (.03 * k, 2 * yf, z1 - z0), (xa + s * .012, 0, (z0 + z1) / 2), 0, 0), rbox(name, "chassis", (.03 * k, 2 * yf, (z1 - z0) * .8), (x1 - s * .03, 0, (z0 + z1) / 2), 0, 0))
    for z in (z1 - .045 * k, z0 + .055 * k):
        for q in BOTH if fork else (0,):
            t = .012 * k if fork else .026 * k
            b.add(X.slab("HINGE PLATE" if fork else "HINGE EYE", "chassis", hinge_plate(xa, xh, yf * .80, .070 * k), TOP, z + q * .045 * k - t, z + q * .045 * k + t, pick(.004, 0, 0), seg=1))
        if fork:
            b.add(tube("HINGE PIN", "castiron", [(xh, 0, z - .068 * k), (xh, 0, z + .068 * k)], .032 * k, pick(20, 9, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(xh, 0, .052 * k, 20), TOP, z + .058 * k, z + .070 * k, .003), X.screw((xh, 0, z + .070 * k), (0, 0, 1), .018 * k)))


def halves(v):
    """(its size, half the room between the tyres, half the frames' width)."""
    k = v.tyre_r / .53
    wi = v.width / 2 - v.tyre_w
    return k, wi, min(.24 * k, wi - .08 * k)


@drawn
def front(v):
    b = Bench(v)
    k, _wi, yf = halves(v)
    zt, x1 = v.arm[2] - .10 * k, v.arm[0] + .10 * k
    frame(b, k, v.waist, x1, v.under + .06 * k, zt, yf, False, "FRONT FRAME")
    b.add(rbox("AXLE SEAT", "castiron", (.24 * k, 2 * yf + .10 * k, .10 * k), (0, 0, v.tyre_r + .11 * k), 0, 0), X.slab("FRONT FRAME", "chassis", [(v.waist + .24 * k, -yf), (x1, -yf), (x1, yf), (v.waist + .24 * k, yf)], TOP, zt - .014, zt, 0))
    if X.near():
        b.add(*(rbox("CYLINDER FOOT", "chassis", (.09 * k, .11 * k, .018 * k), (v.waist + .30 * k, yf + .055 * k, .56 * k + q * .036 * k), 0, 0) for q in BOTH))
    return b.done()


def hood(b, k, xh, xr, zt, zb, yh, badge):
    """The cover over the engine from ``xh`` to its back ``xr``: its grille and lamps there, louvres and the badge on its sides."""
    e, near, n, g = .050 * k, X.near(), pick(10, 4, 1), pick(6, 2, 1)
    P = [(xh, zb), (xh, zt), (xr + .16 * k, zt - .10 * k), (xr + .02 * k, zt - .30 * k), (xr + .03 * k, zb)]
    far = .3 * k
    P_ = [(xh + far, zb - far), (xh + far, zt + far * .10 / max((xh - xr) / k - .16, .1)), P[2], P[3], (P[4][0] + .02 * k, zb - far)]
    rr = [e, e, .16 * k, .20 * k, e]
    M = X.cushion(P_, rr, SIDE, -yh, yh, e, n, g) ^ m3.Manifold.cube((5, 4, zt - zb + 2)).translate((xh - 5, -2, zb))
    gz0, gz1, gy, long = zb + .07 * k, zt - .38 * k, yh - .15 * k, xh - xr
    la, lz = (xr + .22 * k, xr + min(max(.50 * k, .33), long - .10 * k)), (zb + .10 * k, zb + max(.32 * k, .17))
    slats = near and la[1] - la[0] > .12
    if near:
        M = M - prism(cross(rounded([(-gy, gz0), (gy, gz0), (gy, gz1), (-gy, gz1)], .04 * k, pick(6, 2, 1))), FRONT, xr - .2, xr + .10 * k)
    for s in BOTH if slats else ():
        M = M - prism(cross(rounded([(la[0], lz[0]), (la[1], lz[0]), (la[1], lz[1]), (la[0], lz[1])], .015, pick(4, 1, 1))), SIDE, *sorted((s * yh - s * .024, s * yh + s * .1)))
        b.add(*louvres("LOUVRE", *la, *lz, 5, s * yh, s))
    if K.close():                                                     # the seam where it opens, its two hinges on top
        x, zm = xh - .032 * k - .004, (zb + zt) / 2
        M = M - ((M - M.translate((0, 0, -zm)).scale((1, 1 - .008 / yh, 1 - .016 / (zt - zb))).translate((0, 0, zm))) ^ m3.Manifold.cube((.005, 4, 4)).translate((x - .0025, -2, zb + .004)))
        z = zt - .10 * k * (xh - x) / (xh - xr - .16 * k)
        for s in BOTH:
            b.add(X.slab("HOOD HINGE", "blackpaint", rounded([(x - .045, s * yh * .55 - .03), (x + .018, s * yh * .55 - .03), (x + .018, s * yh * .55 + .03), (x - .045, s * yh * .55 + .03)], .008, 3), TOP, z - .006, z + .005, .002), tube("HOOD HINGE", "blackpaint", [(x, s * yh * .55 - .032, z + .006), (x, s * yh * .55 + .032, z + .006)], .007, 10))
    b.add(X.true(solid("HOOD", "body", M, 32), X.Curve(P_, rr, SIDE, -yh, yh, e)))
    b.add(*grille(xr + .045 * k, -gy, gy, gz0, gz1, -1, 0, 7))
    if K.close():
        for s in BOTH:
            b.add(*X.badge(badge, xh - min(long - .20 * k, .72 * k), xh - .06 * k, zt - .27 * k, zt - .12 * k, s * yh, s, .105 * k))
            b.add(X.slab("COVER LATCH", "blackpaint", rounded([(xh - .09 * k, zb + .10 * k), (xh - .05 * k, zb + .10 * k), (xh - .05 * k, zb + .17 * k), (xh - .09 * k, zb + .17 * k)], .008, 3), SIDE, *sorted((s * (yh - .003), s * (yh + .006))), .003))
    if near:
        for s in BOTH:
            y, h = s * (gy + (yh - gy) * .48), .052 * k
            for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.016, .070 * k, h), (xr + .030 * k, y, gz0 + .06 * k + i * (h + .008)), (-1, 0, 0), .006, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def weight(b, k, xr, xc, yw, zu, zc):
    """The cast weight under the hood, with its towing pin."""
    near, n, g = X.near(), pick(10, 4, 1), pick(6, 2, 1)
    if near:
        b.add(X.pressed("COUNTERWEIGHT", "greypaint", [(xr, -yw), (xc, -yw), (xc, yw), (xr, yw)], .07 * k, TOP, zu, zc, .028 * k, n, g))
        jaw = rounded([(xr + .02, -.09 * k), (xr + .02, .09 * k), (xr - .075 * k, .06 * k), (xr - .075 * k, -.06 * k)], .02, 2)
        b.add(*(X.slab("TOW JAW", "castiron", jaw, TOP, zu + z * k, zu + (z + .025) * k, pick(.004, 0, 0), seg=1) for z in (.10, .20)), tube("TOW PIN", "steel", [(xr - .038 * k, 0, zu + .07 * k), (xr - .038 * k, 0, zu + .29 * k)], .014 * k, pick(14, 7, 4)))
    else:
        b.add(X.slab("COUNTERWEIGHT", "greypaint", [(xr, -yw), (xc, -yw), (xc, yw), (xr, yw)], TOP, zu, zc, 0))


def posts(b, k, xp1, yl, zl, zp, zf):
    """Beside the shield: the head lamps on posts that are the hand rails too."""
    for s in BOTH if X.near() else ():
        y, c = s * yl, "L" if s > 0 else "R"
        b.add(tube("HAND RAIL", "blackpaint", bent([(xp1 - .05, y, zp - .02), (xp1 - .05, y, zl + .07), (xp1 - .22, y, zl + .07), (xp1 - .22, y, zf + .58), (xp1 - .05, y, zf + .52)], .06, pick(7, 6, 1)), .015, pick(10, 6, 3)))
        m = Model([])
        with X.level("close" if K.close() else "light"):
            K.work_lamp(m, f"dipped.{c}", (xp1 + .055, y - s * .02, zl), (1, 0, -.03), (.15, .11, .05), "dipped", bow=False)
        b.out += m.parts
        b.lamps += m.lamps
        b.add(rbox("LAMP ARM", "blackpaint", (.07, .03, .03), (xp1 - .015, y - s * .01, zl), 0, 0), rbox("TURN LAMP CASE", "plastic", (.05, .05, .09), (xp1 - .01, y + s * .035, zl - .10), 0, 0))
        b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.012, .042, .08), (xp1 + .018, y + s * .035, zl - .10), (1, 0, 0), .004, "lens_amber", function="left" if s > 0 else "right")


@drawn
def rear(v):
    b, W, near = Bench(v), v.width / 2, X.near()
    k, wi, yf = halves(v)
    R, xw, zw = v.rear_r, -v.wheelbase, v.rear_r * .985
    L, wide = v.room
    xp1, xp0 = v.seat[0] + L / 2, v.seat[0] - L / 2                   # the platform, front and back
    zf, xr, zu = v.floor, v.rear, v.under + .08 * k
    zr = min(.80 * k, zf - .10 * k)                                   # the frame's top
    n, g = pick(10, 4, 1), pick(6, 2, 1)
    frame(b, k, v.waist, xr + .14 * k, v.under + .06 * k, zr, yf, True, "REAR FRAME")
    if near:
        b.add(*(rbox("CYLINDER FOOT", "chassis", (.09 * k, .11 * k, .018 * k), (v.waist - .34 * k, yf + .055 * k, .56 * k + q * .036 * k), 0, 0) for q in BOTH))
    b.add(rbox("AXLE SEAT", "castiron", (.24 * k, 2 * yf + .10 * k, .10 * k), (xw, 0, R + .11 * k), 0, 0))
    # ---- the hood behind the seat, under it the cast weight: between the wheels when there is no room behind them
    xh, zt, zb, yh = xp0 - .02, v.deck, zf - .03 * k, min(W - .10 * k, .80 * k)
    hood(b, k, xh, xr, zt, zb, yh, f"FR {v.lifts:.0f}")
    yw = W - .08 * k if xr + .34 * k <= xw - R - .04 else min(wi - .03, .80 * k)
    weight(b, k, xr, xr + .34 * k, yw, zu, zb - .008)
    # ---- the platform: a box between the wheels, the plate one stands on, the wings over the rear wheels
    zp = zf - .012
    half = min(wide / 2, W - .02)
    inner = min(wi - .03, half)
    ends = max(xw + R + .07 * k, xp0 + .05)                           # free of the rear wheel from here on
    o = [(xh, -inner), (ends, -inner), (ends, -half), (xp1, -half), (xp1, half), (ends, half), (ends, inner), (xh, inner)] if half > inner + .02 else [(xh, -half), (xp1, -half), (xp1, half), (xh, half)]
    b.add(X.slab("PLATFORM", "chassis", rounded(o, .02, pick(4, 1, 1)) if near else o, TOP, zp - .022, zp, pick(.004, 0, 0), seg=1))
    if near:
        b.add(rbox("STEP TREAD", "rubber", (xp1 - ends - .05, 2 * half - .08, .006), ((xp1 + ends) / 2, 0, zp + .003), 0, 0))
    deep = max(zp - .02 - zr, .02) + .10 * k
    b.add(rbox("PLATFORM", "chassis", (xp1 - xh - .06, 1.8 * yf, deep), ((xp1 + xh) / 2, 0, zp - .02 - deep / 2), 0, 0))
    for s in BOTH:
        b.add(*fender("REAR FENDER", "blackpaint", xw, zw, R + .055 * k, 28, 152, s * min(inner - .006, yh - .01), s * (W - .005), t=.008, lip=.035 * k))
        # steps up between the wheels, a tank and a tool box behind them
        xs0, xs1 = ends + .02, xp1 - .04 * k
        if xs1 - xs0 > .16:
            b.add(*ladder(xs0, xs1, s * (half - .105), v.under + .10 * k, zp - .012, s, 2 if zf - v.under < .75 else 3))
            y0, y1 = yf + .13 * k, half - .22
            if y1 - y0 > .10 * k and near:
                b.add(X.pressed("TANK" if s < 0 else "TOOL BOX", "blackpaint", [(xs0, zu + .10 * k), (xs1, zu + .10 * k), (xs1, zp - .03), (xs0, zp - .03)], .035 * k, SIDE, *sorted((s * y0, s * y1)), .016, pick(5, 2, 1), pick(3, 1, 1)))
    # ---- in front of the feet: a shield, the lamps on posts beside it that are the hand rails too
    zd = zf + .42
    ys = min(half - .10, .46 * k + .06)
    if v.place != "site_cab":                                         # a cab has its own front
        b.add(X.pressed("SHIELD", "body", [(-ys, zp - .01), (ys, zp - .01), (ys - .03, zd), (-ys + .03, zd)], [.02, .02, .09, .09], FRONT, xp1 - .055, xp1 - .012, .014, n, g) if near else rbox("SHIELD", "body", (.04, 2 * ys, zd - zp), (xp1 - .035, 0, (zd + zp) / 2), 0, 0))
    posts(b, k, xp1, half - .06, max(dict(v.n)["tub"] + .16 * k, zf + .75), zp, zf)
    b.boxes = [((xh - xr, 2 * yh, zt - zb - .06), ((xh + xr) / 2, 0, (zt + zb) / 2 - .03)), ((xp1 - xh, 2 * half, .5 * k), ((xp1 + xh) / 2, 0, zp - .25 * k))]
    return b.done()


# ------------------------------------------------------------------------------------------------- the open place
def bar_at(v) -> tuple:
    """(x of the roll bar's posts, half their distance, its joint's height, its top)."""
    return v.seat[0] - v.room[0] / 2 + .06, min(.46, v.room[1] / 2 - .05), v.floor + 1.02, dict(v.n)["bar"]


@drawn
def open_place(v):
    b, near = Bench(v), X.near()
    x, y, zj, zt = bar_at(v)
    z0, r, small = v.floor, .034, v.room[1] < 1.05
    m = Model([])
    s = .36 if small else .42
    reach = v.room[0] - .06 - s - .055 - .015                         # from the seat's middle to the back of the shield
    foot = min(max((reach - .455) / .345, .30), 1.0)
    driver(m, x + s, 0.0, z0, not small, 0 if small else -1, .9 if small else 1.0, foot=foot, near_=max(.455 + .345 * foot - reach, 0.0))
    b.out += m.parts
    b.lamps += m.lamps
    b.add(X.pressed("SEAT BASE", "blackpaint", [(x + .02, z0), (x + .62, z0), (x + .58, z0 + .20), (x + .02, z0 + .20)], .03, SIDE, -.24, .24, .02, pick(5, 2, 1), pick(3, 1, 1)))
    # the lower posts, then the bow on its two joints
    for s in BOTH:
        b.add(tube("ROLL BAR", "blackpaint", [(x, s * y, z0 - .01), (x, s * y, zj)], r, pick(16, 7, 4)), rbox("ROLL BAR FOOT", "blackpaint", (.13, .13, .012), (x + .02, s * y, z0 + .005), 0, 0))
        if near:
            b.add(*(X.slab("BAR EAR", "blackpaint", rounded([(x - .045, zj - .10), (x + .045, zj - .10), (x + .045, zj + .05), (x - .045, zj + .05)], .035, pick(6, 2, 1)), SIDE, s * y + q * (r + .006) - .005, s * y + q * (r + .006) + .005, 0) for q in BOTH), tube("BAR PIN", "zinc", [(x, s * y - .060, zj), (x, s * y + .060, zj)], .012, pick(12, 6, 4)))
    up = zt - zj
    a = -math.pi / 2 - math.asin(min(max((zj - v.deck - .02) / up, 0), .5)) if v.bar == "folded" else 0.0      # folded, it lies on the hood
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])
    bow = [tube("ROLL BAR", "blackpaint", bent([(0, y, .0), (.02, y, up * .5), (.10, y, up), (.10, -y, up), (.02, -y, up * .5), (0, -y, 0)], .16, pick(8, 6, 1)), r, pick(16, 8, 4))]
    if near:
        bow.append(tube("ROLL BAR", "blackpaint", [(.06, -y + .01, up * .76), (.06, y - .01, up * .76)], .018, pick(12, 6, 4)))
    b.add(*(p.moved(R, (x, 0, zj)) for p in bow))
    b.boxes = [((.5, .5, .8), (x + .35, 0, z0 + .45))]
    return b.done()


def bar_mounts(v):
    x, y, _zj, zt = bar_at(v)
    return {} if v.bar == "folded" else {"roof_front": Mount((x + .10, 0.0, zt + .034), (0, 0, 1), y - .14)}


MODULES = (
    Body("site_dumper", "Hood behind the driver", rear, weight=5, asks=(*SIZES, "n", "waist", "lifts", "top", "place"), base="site_front"), Shape("site_front", "Site dumper's front half", front, asks=(*SIZES, "n", "waist")),
    Place("roll_bar", "Seat under a roll bar", open_place, weight=6, asks=("floor", "seat", "room", "n", "deck"), mounts=bar_mounts, roof=False, high=lambda v: bar_at(v)[3] if v.bar == "up" else bar_at(v)[2] + .16, fields=(Field("bar", "Roll bar", (Option("up", "Up", 5), Option("folded", "Folded", 1))),)),
    Run("four_site", "Four, tyres with bars", None, weight=5, asks=ROWS, wheels=four, steers=("bent",), angle={"bent": 30.0}, shapes={"wheel": "bar_wheel", "axle": "earth_axle"}))
