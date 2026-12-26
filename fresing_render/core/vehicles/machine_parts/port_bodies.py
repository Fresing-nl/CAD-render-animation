"""The chassis of port machines (task 0891e): the reach stacker's and the large truck's (empty handler, container forklift, handler for logs and pipes).

One skin from the tail over the rear wheels to behind the front ones, the covers' gaps cut into it; a box between the front tyres that carries the mast or
the cylinders; fenders, steps, railings, lamps. ``Look`` = today's (plain faces, large slats) or the nineties' (round hood, painted counterweight).
Places: ``Plan``; the class's own numbers: ``rear_half`` (middle to the rear tyre's middle), ``tail`` (behind the rear axle), ``hood`` (the hood's height at the back).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, revolve, solid
from ..port_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ._kit import Bench, Body
from .bodies import SIZES

BIG = m3.Manifold.cube


@dataclass(frozen=True)
class Look:
    corner: float = .16                                               # the tail's corners seen from above
    cut: float = .52                                                  # how far the tail's sides run in
    edge: float = .045                                                # round along the edges
    crown: float = .05                                                # round over the hood's upper edge
    lean: float = .55                                                 # how far the side's front edge leans back over its height
    slats: bool = True                                                # the large slats on the sides
    stripes: bool = True
    weight: str = "blackpaint"
    fender: str = "blackpaint"
    sill: str = "blackpaint"
    bend: float = .10                                                 # the front fenders' corners


NOW = Look()
OLD = Look(.62, .34, .06, .30, .22, False, False, "body", "body", "galv", .34)


# --------------------------------------------------------------------------------------------- pieces both have
def lamp(b, x, y, z, s, w=.20):
    """A head lamp in its case, the turn lamp outside."""
    h, c = w * .80, "L" if s > 0 else "R"
    b.add(X.pressed("HEAD LAMP CASE", "plastic", [(x - .13, z - h * .42), (x, z - h / 2 - .014), (x + .010, z + h / 2 + .014), (x - .10, z + h * .46)], [.03, .012, .012, .05], SIDE, y - w / 2 - .014, y + w / 2 + .014, .014, pick(5, 2, 1), pick(3, 1, 1)))
    m = Model([])
    with X.level("close" if K.close() else "light"):
        K.work_lamp(m, f"dipped.{c}", (x + .018, y, z), (1, 0, 0), (w, h, .05), "dipped", bow=False)
    b.out += m.parts
    b.lamps += m.lamps
    b.add(rbox("TURN LAMP CASE", "plastic", (.07, .055, h * .7), (x - .045, y + s * (w / 2 + .040), z), 0, 0))
    b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.012, .046, h * .6), (x - .008, y + s * (w / 2 + .040), z), (1, 0, 0), .004, "lens_amber", function="left" if s > 0 else "right")


def work(b, name, at, to, size=(.17, .13, .06), base=(0, 0, -1)):
    m = Model([])
    with X.level("near" if K.close() else "light"):
        K.work_lamp(m, name, at, to, size, base=base)
    b.out += m.parts
    b.lamps += m.lamps


def tail_lamps(b, x, y, z, s):
    b.add(rbox("REAR LAMP", "blackpaint", (.035, .32, .13), (x + .010, y, z), .010 if K.close() else 0, 1 if K.close() else 0))
    for i, (nm, fn, mat) in enumerate((("indicator_rear", "indicator", "lens_amber"), ("stop", "stop", "lens_red"), ("tail", "tail", "lens_red"))):
        if X.near():
            b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.012, .086, .10), (x - .010, y + s * (.10 - .10 * i), z), (-1, 0, 0), .006, mat, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def front_fenders(b, v, L, yi, zt):
    """Flat sheets over the front tyres, their ends turned down."""
    R, W = v.tyre_r, v.width / 2
    zw = R * .985
    xb, xf = -R - .16, min(R + .10, v.nose + .10)
    line = rounded([(xf, zw + R * .52), (xf - .16, zt), (xb + .22, zt), (xb - .02, zw + R * .10)], [0, L.bend, L.bend * 1.6, 0], pick(8, 4, 1))
    for s in BOTH:
        b.add(*X.fender("FENDER", L.fender, line, s * yi, s * (W + .02), .012, .07))
        if X.near():
            b.add(*(rbox("FENDER ARM", "blackpaint", (.09, W - yi - .20, .06), (x, s * ((W + yi) / 2 - .08), zt - .045), 0, 0) for x in (-R * .55, R * .30)))
        lamp(b, .26, s * (W - .30), zt + .155, s)
        b.add(*few(rbox("LAMP FOOT", "blackpaint", (.05, .10, .08), (.19, s * (W - .30), zt + .04), .004, 1)))


def axle_frame(b, x0, x1, half, z0, z1, mat="chassis"):
    """Two long frame beams between the axles with the gearbox between them."""
    for s in BOTH:
        b.add(X.slab("FRAME", mat, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], SIDE, *sorted((s * half, s * (half - .03))), pick(.006, 0, 0), seg=1))
        if X.near():
            b.add(*(rbox("FRAME", mat, (x1 - x0, .16, .025), ((x0 + x1) / 2, s * (half - .08), z), 0, 0) for z in (z0 + .0125, z1 - .0125)))
    if X.near():
        n = pick(4, 2, 1)
        b.add(*(rbox("FRAME TIE", mat, (.10, 2 * half - .06, (z1 - z0) * .7), (x, 0, (z0 + z1) / 2), 0, 0) for x in np.linspace(x0 + .4, x1 - .4, n)))
        zm, R = (z0 + z1) / 2, np.diag([1.0, 1.0, 1.0])
        b.add(X.turned("GEARBOX", "castiron", [(0, -.30), (.30, -.30), (.34, -.12), (.34, .12), (.26, .30), (0, .30)], pick(24, 10, 6)).moved(R, (x1 - .9, 0, zm)), tube("DRIVE SHAFT", "forged", [(x1 - .6, 0, zm), (x1 + .6, 0, zm)], .075, pick(16, 7, 4)))


def skirt_boxes(b, x0, x1, y, z0, z1, s, name, mat="blackpaint"):
    """A cupboard on the side: its door with a gap round it, hinges, a latch."""
    o = rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .03, pick(5, 2, 1))
    b.add(X.slab(name, mat, o, SIDE, *sorted((y - s * .004, y + s * .008)), pick(.003, 0, 0), seg=1))
    if K.close():
        for z in (z0 + (z1 - z0) * .2, z0 + (z1 - z0) * .8):
            b.add(*X.hinge((x0, y + s * .008, z), (0, 0, 1), (0, s, 0), .09, .009, .035, mat))
        b.add(X.slab("COVER LATCH", "plastic", rounded([(x1 - .10, (z0 + z1) / 2 - .05), (x1 - .05, (z0 + z1) / 2 - .05), (x1 - .05, (z0 + z1) / 2 + .05), (x1 - .10, (z0 + z1) / 2 + .05)], .010, 3), SIDE, *sorted((y + s * .008, y + s * .018)), .003))


def skin(v, L, xs, zs, half, hood, arch):
    """The large skin: the hood over the rear wheels (its outline from above) and the side between the wheels, one solid; ``xs`` = (tail, before the rear wheel,
    the side's front end), ``zs`` = (sill, over the rear wheel, hood)."""
    (x0, xa, x1), (z0, za, z1) = xs, zs
    n, g = pick(10, 4, 1), pick(6, 2, 1)
    cut = L.cut
    o = [(xa + .5, -half), (xa + .5, half), (x0 + cut, half), (x0, half - cut * 1.15), (x0, -half + cut * 1.15), (x0 + cut, -half)]
    rr = [0, 0, L.corner * 1.6, L.corner, L.corner, L.corner * 1.6]
    A = X.cushion(o, rr, TOP, za, z1, (L.edge * .5, L.crown), n, g)
    top = hood
    P = [(xa, z0), (x1, z0), (x1 - L.lean * .35, z0 + (top - z0) * .45), (x1 - L.lean, top), (xa, top)]
    B = prism(cross(rounded(P, [.03, .05, .4, .14, 0], pick(8, 3, 1))), SIDE, -half, half)
    if X.near():                                                      # the side's own edge along the top: round, by cutting its corner away
        r = L.crown
        for s in BOTH:
            q = [(s * (half - r), top + 1), (s * (half + 1), top + 1), (s * (half + 1), top - r)] + [(s * (half - r + r * math.cos(a)), top - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, g + 1)]
            B = B - prism(cross(K._ccw(np.array(q))), FRONT, xa - 1, x1 + 1)
    if abs(top - z1) > .002 or not X.near():
        return A + B
    return A + B


# --------------------------------------------------------------------------------------------- the reach stacker's
def reach(L):
    @drawn
    def make(v):
        b, W, wb, R = Bench(v), v.width / 2, v.wheelbase, v.tyre_r
        n = dict(v.n)
        half = n["rear_half"] + v.rear_w / 2 - .012
        x0 = v.rear
        xa = -wb + v.rear_r + .10                                     # before the rear wheel
        zs, za, zh, zd = .62, 2 * v.rear_r + .13, n["hood"], v.floor - .02
        x1 = -R - 1.05                                                # the side's front end, behind the steps
        near = X.near()
        (px, _y, pz) = v.arm
        # ---- the skin
        M = skin(v, L, (x0, xa, x1), (zs, za, zh), half, zh, None)
        yi = v.room[1] / 2 + .30                                      # the deck between: the cab stands in it
        xc = v.seat[0] - v.room[0] / 2 - .10
        M = M - BIG((x1 - xc + 1, 2 * yi, 3)).translate((xc, -yi, zd)) - BIG((x1 - xa + .8, 2 * half - .10, zd - zs - .10)).translate((xa - .4, -half + .05, zs - .05))
        louvre = [(xa + .30, zs + .16), (x1 - .55, zs + .16), (x1 - .55 - L.lean * .62, zd - .16), (xa + .30 - .0, zd - .16)]
        for s in BOTH if near else ():
            a, c = sorted((s * (half - .030), s * (half + .1)))
            if L.slats:
                M = M - prism(cross(rounded(louvre, .03, 3)), SIDE, *sorted((s * (half - .09), s * (half + .1))))
            if K.close():
                door = rounded([(xa + .14, zs + .06), (x1 - .34, zs + .06), (x1 - .40 - L.lean * .72, zd - .02), (xa + .14, zd - .02)], .05, 4) if L.slats else rounded([(xa + .30, zs + .14), (xa + 1.15, zs + .14), (xa + 1.15, zd - .30), (xa + .30, zd - .30)], .06, 5)
                M = M - prism(X.groove(door), SIDE, *sorted((s * (half - .012), s * (half + .1))))
                M = M - prism(cross([(xa - .04, zs), (xa - .034, zs), (xa - .034, zh + 1), (xa - .04, zh + 1)]), SIDE, *sorted((s * (half - .010), s * (half + .1))))
        if K.close():
            for q in ((x0 + L.cut + .10), xa - .55):
                M = M - prism(cross([(q, -half + .02), (q + .006, -half + .02), (q + .006, half - .02), (q, half - .02)]), TOP, zh - .010, zh + .1)
        b.add(solid("HOOD", "body", M, 34))
        for s in BOTH:
            if L.slats:
                q0, q1, z0_, z1_ = louvre[0][0], louvre[1][0], louvre[0][1], louvre[2][1]
                b.add(*slanted(q0, q1, z0_, z1_, L.lean * .62, s * half, s))
            b.add(rbox("SILL", L.sill, (x1 - xa - .06, .16, .20), ((x1 + xa) / 2, s * (half - .02), zs - .085), .02 if K.close() else 0, 2))
        # ---- the tail: the cast weight under the hood, behind the wheels
        o = [(-wb - v.rear_r - .075, -half + .02), (-wb - v.rear_r - .075, half - .02), (x0 + L.cut, half - .02), (x0 + .02, half - L.cut * 1.15), (x0 + .02, -half + L.cut * 1.15), (x0 + L.cut, -half + .02)]
        o = [(max(p[0], x0 + .02), p[1]) for p in o]
        if o[0][0] - o[2][0] < .05:                                   # a short tail: its corners begin behind the wheel
            o[2], o[5] = (o[0][0] - .06, o[2][1]), (o[0][0] - .06, o[5][1])
        w0 = X.cushion(o, [.02, .02, .10, .12, .12, .10], TOP, v.under + .22, za - .012, (.07, .02), pick(9, 4, 1), pick(5, 2, 1))
        if near:
            w0 = w0 - prism(cross(rounded([(-.16, .98), (.16, .98), (.16, 1.20), (-.16, 1.20)], .02, 3)), FRONT, x0 - .1, x0 + .20)
        b.add(solid("COUNTERWEIGHT", L.weight, w0, 32), rbox("TOW POCKET", "dark", (.004, .31, .21), (x0 + .199, 0, 1.09), 0, 0), tube("TOW PIN", "steel", [(x0 + .10, 0, .90), (x0 + .10, 0, 1.27)], .028, pick(16, 7, 4)))
        zg = (za + zh) / 2 - .02
        if near:
            b.add(*X.grille(x0 - .002, -half + L.cut * 1.15 + .42, half - L.cut * 1.15 - .42, za + .10, zh - .13, -1, 16))
        for s in BOTH:
            tail_lamps(b, x0 - .008, s * (half - L.cut * 1.15 - .20), zg, s)
        if L.stripes:                                                 # red and white over the corners
            for s in BOTH:
                hi, lo = zh - .07, za + .07
                w_ = K.plane((0, s * half, 0), (-s, 0, 0), (0, 0, 1.0))
                a, c = xa - .60, x0 + L.cut + .10
                b.add(*X.stripes("STRIPES", [(-s * a, lo), (-s * c, lo), (-s * c, hi), (-s * a, hi)], w_, .15, .9 * s))
        elif near:
            b.add(*X.written("45", .34, (x0 + L.cut + .75, half, (za + zh) / 2 - .02), (0, 1, 0), mat="white"), *X.written("45", .34, (x0 + L.cut + .75, -half, (za + zh) / 2 - .02), (0, -1, 0), mat="white"))
        # ---- between the front tyres: the box the cylinders stand on
        xf, hb = v.nose, v.arm_wide / 2
        zb = v.under + .42
        top = zd - .10
        P = [(x1 - .5, zb - .10), (-R * .9, zb - .10), (-R * .62, zb + .20), (R * .55, zb + .20), (xf, zb + .42), (xf + .03, top - .42), (xf - .16, top), (x1 - .5, top)]
        side = rounded(P, [.03, .2, .1, .1, .06, .06, .05, .02], pick(6, 3, 1))
        Q = K.grown(side, -.03) if near else side
        b.add(X.slab("FRONT FRAME", "body", Q, SIDE, -hb + .05, hb - .05, pick(.012, 0, 0), seg=pick(2, 1, 1)))
        for s in BOTH if near else ():                                # its side plates stand proud, the weld runs round
            b.add(X.slab("FRONT FRAME", "body", side, SIDE, *sorted((s * (hb - .05), s * (hb - .015))), pick(.005, 0, 0), seg=1))
        if near:
            zf = (zb + .42 + top - .42) / 2 + .10
            b.add(rbox("NAME PLATE", "greypaint", (.012, hb * .75, .30), (xf + .012, 0, zf - .02), .003, 1), *few(X.written(f"FR {v.lifts:.0f}", .17, (xf + .018, 0, zf - .02), (1, 0, 0), mat="white")))
            for s in BOTH:
                work(b, f"front_low_{'l' if s > 0 else 'r'}", (xf + .035, s * (hb - .22), top - .30), (1, 0, -.10))
                b.add(*few(rbox("TOW EYE", "castiron", (.16, .05, .16), (xf + .06, s * hb * .62, zb + .50), .02, 2)))
        # ---- the axle's seat, frame, tanks
        axle_frame(b, xa + .10, -R * .5, .62, zb - .34, zb + .34)
        # ---- the deck, a step lower than the hood
        b.add(rbox("DECK", "chassis", (-R * .9 - xc, 2 * hb, .05), ((xc - R * .9) / 2, 0, zd - .03), 0, 0))
        zt = 2 * R + .12
        front_fenders(b, v, L, hb + .02, zt)
        # ---- steps on both sides, the way along the cab, railings
        xs0, xs1 = x1 - .10, -R - .24
        for s in BOTH:
            if near:
                b.add(*X.tread("WALKWAY", x1 - .06 - L.lean * .0, xs1 + .03, *sorted((s * (hb + .01), s * (W - .40))), zd))
                b.add(rbox("DECK", "body", (.05, W - .42 - hb, .16), (xs1 + .06, s * (W - .42 + hb) / 2, zd - .08), 0, 0), rbox("DECK", "body", (.05, half - hb, .16), (x1 - .09, s * (half + hb) / 2, zd - .08), 0, 0))
            b.add(*X.ladder(xs0 + .06, xs1, s * (W - .32), .42, zd, s, 4, .30, .06))
            ry = s * (half - .06)
            lead = [(xs0 + .02, ry, zd + .02), (xs0 + .02, ry, zd + .98), (xs0 - .55, ry, zh + .95), (xa + .35, ry, zh + .95), (xa + .35, ry, zh)]
            b.add(*X.rail(lead, .020, .10, feet=(0, -1)))
            if near:
                b.add(*X.rail([(xs0 + .02, ry, zd + .52), (xs0 - .55, ry, zh + .48), (xa + .35, ry, zh + .48)], .017, .10), tube("HAND RAIL", "blackpaint", [(xs0 - .55, ry, zh - .01), (xs0 - .55, ry, zh + .94)], .018, pick(10, 5, 3)))
                b.add(*X.rail([(xs1 + .02, s * (W - .42), zt - .01), (xs1 + .02, s * (W - .42), zd + .92), (xs1 + .34, s * (W - .42), zd + .70), (xs1 + .34, s * (W - .42), zt)], .019, .10, feet=(0, -1)))
                b.add(*X.mirror((.10, s * (W - .16), zt), s, .22, -.62, (.24, .40)))
        # ---- the tower that carries the boom
        yt, t = n["boom_wide"] / 2 + .07, .055
        tz = zh - .02
        o = rounded([(px + .95, tz), (px + .60, tz + .30), (px + .235, pz - .02), (px + .16, pz + .20), (px - .16, pz + .20), (px - .235, pz - .02), (px - .42, tz)], [.02, .35, .12, .16, .16, .10, .02], pick(8, 3, 1))
        for s in BOTH:
            b.add(X.slab("TOWER", "body", o, SIDE, *sorted((s * yt, s * (yt + t))), pick(.006, 0, 0), seg=1))
            if near:
                b.add(*X.boss("PIN EYE", (px, s * (yt + t / 2), pz), t / 2 + .035, .19), *X.pin("BOOM PIN", (px, s * (yt + t / 2 + .02), pz), .10, .105, s, 120, side=(s,)))
                rib = [(s * (yt + t - .002), tz), (s * (yt + .50), tz), (s * (yt + t - .002), pz - .30)]
                b.add(*(X.prism_x("TOWER", "body", rib, px + e, px + e + .025) for e in (.42, -.25)))
        b.add(rbox("TOWER", "body", (.05, 2 * yt, (pz - tz) * .55), (px + .38, 0, tz + (pz - tz) * .275), 0, 0))
        # ---- the cylinders' feet
        fx, fz = n["foot_x"], n["foot_z"]
        yc = n["ram_y"]
        for s in BOTH:
            o = rounded([(fx - .34, top - .01), (fx - .17, fz + .02), (fx - .10, fz + .17), (fx + .10, fz + .17), (fx + .17, fz - .02), (fx + .26, top - .01)], [0, .08, .10, .10, .08, 0], pick(7, 3, 1))
            for e in BOTH:
                b.add(X.slab("CYLINDER FOOT", "body", o, SIDE, *sorted((s * yc + e * .165, s * yc + e * .205)), pick(.005, 0, 0), seg=1))
            b.add(*X.pin("CYLINDER PIN", (fx, s * yc, fz), .245, .075, s, 90, side=(s,)))
            b.add(rbox("CYLINDER FOOT", "body", (.72, .46, .06), (fx - .03, s * yc, top + .005), 0, 0))
        # ---- exhaust, air cleaner
        if near:
            ex, ey = px + .05, -(yt + .72)
            b.add(revolve("EXHAUST FOOT", "blackpaint", [(0, 0), (.15, 0), (.15, .02), (.085, .03), (.085, .42), (0, .42)], pick(28, 12, 5), "z").moved(t=(ex, ey, zh - .005)), tube("EXHAUST", "stainless", K.through([(ex, ey, zh + .30), (ex, ey, zh + .82), (ex - .05, ey, zh + .98), (ex - .20, ey, zh + 1.10)], pick(.03, .08, .3)), .062, pick(20, 8, 4)))
            b.add(revolve("AIR CLEANER", "plastic", [(0, .40), (.12, .39), (.17, .34), (.17, .24), (.12, .21), (.10, .18), (.10, 0), (0, 0)], pick(28, 12, 6), "z").moved(t=(ex + .02, -ey, zh - .005)))
        b.boxes = [((xa + .3 - x0, 2 * half, zh - .9), ((xa + .3 + x0) / 2, 0, (zh + .9) / 2)), ((x1 - xa, 2 * half, zh - zs), ((x1 + xa) / 2, 0, (zh + zs) / 2)), ((xf - x1, 2 * hb, top - zb), ((xf + x1) / 2, 0, (top + zb) / 2)), ((.6, 2 * yt, pz - zh), (px, 0, (pz + zh) / 2))]
        return b.done()
    return make


def slanted(x0, x1, z0, z1, lean, y, s, deep=.075):
    """The large slats of a side whose front edge leans back by ``lean``."""
    out = [X.slab("LOUVRE", "dark", [(x0, z0), (x1, z0), (x1 - lean, z1), (x0, z1)], SIDE, *sorted((y - s * .088, y - s * .084)), 0)]
    if not X.near():
        return out
    k = pick(11, 5, 3)
    h = (z1 - z0) / k
    for i in range(k):
        z = z0 + h * (i + .5)
        a, c = x0 + .004, x1 - lean * (z - z0) / (z1 - z0) - .012
        q = [(-deep, h * .52), (-deep * .84, h * .56), (-.004, -h * .16), (-.004, -h * .38), (-.020, -h * .38)]
        out.append(X.prism_x("LOUVRE", "blackpaint", K._ccw(np.array([(y + s * u, z + w) for u, w in q])), a, c))
    return out


FACTS = (*SIZES, "n", "lifts", "top")
MODULES = (Body("port_reach", "Of today, plain faces", reach(NOW), weight=5, asks=FACTS), Body("port_reach_old", "Of the nineties, round hood", reach(OLD), weight=1, asks=FACTS))
