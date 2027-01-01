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
NOW_T = Look(.12, .36, .04, .05, .4)
OLD_T = Look(.50, .30, .05, .22, .22, False, False, "body", "body", "galv", .26)


# --------------------------------------------------------------------------------------------- pieces both have
def lamp(b, x, y, z, s, w=.20):
    """A head lamp in its case, the turn lamp outside."""
    h, c = w * .80, "L" if s > 0 else "R"
    b.add(X.pressed("HEAD LAMP CASE", "plastic", [(x - .13, z - h * .42), (x, z - h / 2 - .014), (x + .010, z + h / 2 + .014), (x - .10, z + h * .46)], [.03, .012, .012, .05], SIDE, y - w / 2 - .014, y + w / 2 + .014, .014, pick(5, 2, 1), pick(3, 1, 1)))
    m = Model([])
    with X.level("near" if K.close() else "light"):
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
            b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.012, .086, .10), (x - .010, y + s * (.10 - .10 * i), z), (-1, 0, 0), pick(.006, 0, 0), mat, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def front_fenders(b, v, L, yi, zt, xf=None):
    """Flat sheets over the front tyres, their ends turned down."""
    R, W = v.tyre_r, v.width / 2
    zw = R * .985
    xb, xf = -R - .16, xf or min(R + .10, v.nose + .10)
    line = rounded([(xf, zw + R * .52), (xf - .16, zt), (xb + .22, zt), (xb - .02, zw + R * .10)], [0, L.bend, L.bend * 1.6, 0], pick(8, 4, 1))
    for s in BOTH:
        b.add(*X.fender("FENDER", L.fender, line, s * yi, s * (W + .02), .012, .07))
        if X.near():
            b.add(*(rbox("FENDER ARM", "blackpaint", (.09, W - yi - .20, .06), (x, s * ((W + yi) / 2 - .08), zt - .030), 0, 0) for x in (-R * .55, R * .30)))
        lamp(b, .26, s * (W - .30), zt + .155, s)
        if X.near():
            b.add(rbox("LAMP FOOT", "blackpaint", (.05, .10, .09), (.19, s * (W - .30), zt + .045), 0, 0))


def axle_frame(b, x0, x1, half, z0, z1, mat="chassis", links=True):
    """Two long frame beams between the axles with the gearbox between them."""
    for s in BOTH:
        b.add(X.slab("FRAME", mat, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], SIDE, *sorted((s * half, s * (half - .03))), pick(.006, 0, 0), seg=1))
        if X.near():
            b.add(*(rbox("FRAME", mat, (x1 - x0, .16, .025), ((x0 + x1) / 2, s * (half - .08), z), 0, 0) for z in (z0 + .0125, z1 - .0125)))
    if X.near():
        n = pick(4, 2, 1)
        for x in np.linspace(x0 + .4, x1 - .4, n)[:n-int(links)]:
            if links and b.v.full and x > x1 - 2.4:
                # The engine output slopes down to the transmission between the rails.
                b.add(rbox("DROPPED TIE", mat, (.10, 2*half-.06, .105), (x, 0, z0+.09), .007, 2))
            else:
                b.add(rbox("FRAME TIE", mat, (.10, 2*half-.06, (z1-z0)*.7), (x, 0, (z0+z1)/2), 0, 0))
        if links:
            for side in BOTH:
                b.add(rbox("SHAFT BRIDGE", mat, (.10, 2*half-.06, .09), (x1-.4, 0, (z0+z1)/2+side*.17), 0, 0))
        if not links:
            return
        zm, R = (z0 + z1) / 2, np.diag([1.0, 1.0, 1.0])
        b.add(X.turned("GEARBOX", "castiron", [(0, -.30), (.30, -.30), (.34, -.12), (.34, .12), (.26, .30), (0, .30)], pick(24, 10, 6)).moved(R, (x1 - .9, 0, zm)), tube("DRIVE SHAFT", "forged", [(x1 - .6, 0, zm), (x1 + .6, 0, zm)], .075, pick(16, 7, 4)))


def rear_frame(b, v, x0, x1, wide):
    """The beams over the rear axle, close together: the steered tyres turn in beside them."""
    r = min(v.rear_r * .24, .14)
    z = v.rear_r * .985 + r * 1.10
    half = max(.28, min(.47, dict(v.n)["rear_half"] - v.rear_r * .90 - .10))
    axle_frame(b, x0, x1, half, z, z + .26, links=False)
    b.add(rbox("FRAME TIE", "chassis", (.06, 2 * wide, .46), (x1, 0, z + .04), 0, 0))


def skirt_boxes(b, x0, x1, y, z0, z1, s, name, mat="blackpaint"):
    """A cupboard on the side: its door with a gap round it, hinges, a latch."""
    o = rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .03, pick(5, 2, 1))
    b.add(X.slab(name, mat, o, SIDE, *sorted((y - s * .004, y + s * .008)), pick(.003, 0, 0), seg=1))
    if K.close():
        for z in (z0 + (z1 - z0) * .2, z0 + (z1 - z0) * .8):
            b.add(*X.hinge((x0, y + s * .008, z), (0, 0, 1), (0, s, 0), .09, .009, .035, mat))
        b.add(X.slab("COVER LATCH", "plastic", rounded([(x1 - .10, (z0 + z1) / 2 - .05), (x1 - .05, (z0 + z1) / 2 - .05), (x1 - .05, (z0 + z1) / 2 + .05), (x1 - .10, (z0 + z1) / 2 + .05)], .010, 3), SIDE, *sorted((y + s * .008, y + s * .018)), 0))


def skin(v, L, xs, zs, half, hood, arch):
    """The large skin: the hood over the rear wheels (its outline from above) and the side between the wheels, one solid; ``xs`` = (tail, before the rear wheel,
    the side's front end), ``zs`` = (sill, over the rear wheel, hood)."""
    (x0, xa, x1), (z0, za, z1) = xs, zs
    n, g = pick(18 if L.crown > .1 else 14, 10 if L.crown > .1 else 7, 1), pick(14 if L.crown > .1 else 8, 8 if L.crown > .1 else 6, 1)
    cut = L.cut
    o = [(xa + .5, -half), (xa + .5, half), (x0 + cut, half), (x0, half - cut * 1.15), (x0, -half + cut * 1.15), (x0 + cut, -half)]
    rr = [0, 0, L.corner * 1.6, L.corner, L.corner, L.corner * 1.6]
    A = X.cushion(o, rr, TOP, za, z1, (L.edge * .5, L.crown), n, g)
    top = hood
    P = [(xa, z0), (x1, z0), (x1 - L.lean * .35, z0 + (top - z0) * .45), (x1 - L.lean, top), (xa, top)]
    B = prism(cross(rounded(P, [.03, .05, .4, .05, 0], pick(16, 5, 1))), SIDE, -half, half)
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
        if v.full:
            M -= BIG((x1-xc+.5, 1.57, 2)).translate((xc, -.785, v.floor-.175))
            # Through-opening below the deck, and space to swing the door above it.
            M -= BIG((x1-xa-.68, 2*half+.2, 1.14)).translate((xa+.14, -half-.10, .72))
            M -= BIG((x1-xc+.5, 2*half+.2, 2)).translate((xc, -half-.1, zd))
        louvre = [(xa + .30, zs + .16), (x1 - .55, zs + .16), (x1 - .55 - L.lean * .62, zd - .16), (xa + .30 - .0, zd - .16)]
        for s in BOTH if near and not v.full else ():
            a, c = sorted((s * (half - .030), s * (half + .1)))
            if L.slats:
                M = M - prism(cross(rounded(louvre, .03, 3)), SIDE, *sorted((s * (half - .09), s * (half + .1))))
            if K.close():
                door = rounded([(xa + .14, zs + .06), (x1 - .34, zs + .06), (x1 - .40 - L.lean * .72, zd - .02), (xa + .14, zd - .02)], .05, 4) if L.slats else rounded([(xa + .30, zs + .14), (xa + 1.15, zs + .14), (xa + 1.15, zd - .30), (xa + .30, zd - .30)], .06, 5)
                M = M - prism(X.groove(door), SIDE, *sorted((s * (half - .012), s * (half + .1))))
                M = M - prism(cross([(xa - .04, zs), (xa - .034, zs), (xa - .034, zh + 1), (xa - .04, zh + 1)]), SIDE, *sorted((s * (half - .010), s * (half + .1))))
        if K.close():
            for q in ((x0 + L.cut + .10), xa - .55):
                yg = half - (.02 if L.crown < .1 else L.crown + .01)      # a wide bend: the seam ends before it
                M = M - prism(cross([(q, -yg), (q + .006, -yg), (q + .006, yg), (q, yg)]), TOP, zh - .010, zh + .1)
        M = cooler(b, M, x0, half - L.cut * 1.15 - .40, za + .12, zh - L.crown - .06)
        b.add(solid("HOOD", "body", M, 34))
        for s in BOTH:
            if L.slats and not v.full:
                q0, q1, z0_, z1_ = louvre[0][0], louvre[1][0], louvre[0][1], louvre[2][1]
                b.add(*slanted(q0, q1, z0_, z1_, L.lean * .62, s * half, s))
            elif K.close() and not v.full:
                skirt_boxes(b, xa + 1.42, x1 - .62, s * half, zs + .16, zs + .80, s, "TANK DOOR", "body")
                b.add(*X.louvres("LOUVRE", xa + 1.42, x1 - .72, zd - .62, zd - .24, 7, s * half, s), X.turned("FILLER CAP", "plastic", [(0, -.01), (.055, -.01), (.055, .035), (.045, .045), (0, .045)], 28).moved(np.diag([1.0, s, s]), (xa + .55, s * half, zd - .12)))
            b.add(rbox("SILL", L.sill, (x1 - xa - .06, .16, .20), ((x1 + xa) / 2, s * (half - .02), zs - .085), .02 if K.close() else 0, 4))
        # ---- the tail: the cast weight under the hood, behind the wheels
        o = [(-wb - v.rear_r - .075, -half + .02), (-wb - v.rear_r - .075, half - .02), (x0 + L.cut, half - .02), (x0 + .02, half - L.cut * 1.15), (x0 + .02, -half + L.cut * 1.15), (x0 + L.cut, -half + .02)]
        o = [(max(p[0], x0 + .02), p[1]) for p in o]
        if o[0][0] - o[2][0] < .05:                                   # a short tail: its corners begin behind the wheel
            o[2], o[5] = (o[0][0] - .06, o[2][1]), (o[0][0] - .06, o[5][1])
        w0 = X.cushion(o, [.02, .02, .10, .12, .12, .10], TOP, v.under + .22, za - .003, (.07, .02), pick(12, 5, 1), pick(8, 7, 1))
        if near:
            w0 = w0 - prism(cross(rounded([(-.16, .98), (.16, .98), (.16, 1.20), (-.16, 1.20)], .02, 3)), FRONT, x0 - .1, x0 + .20)
        b.add(solid("COUNTERWEIGHT", L.weight, w0, 32), rbox("TOW POCKET", "dark", (.004, .31, .21), (x0 + .199, 0, 1.09), 0, 0), tube("TOW PIN", "steel", [(x0 + .10, 0, .90), (x0 + .10, 0, 1.27)], .028, pick(16, 7, 4)))
        zg = (za + zh) / 2 - .02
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
        if v.full:
            web = prism(cross(Q), SIDE, -hb+.05, hb-.05)
            web -= BIG((3.0, .78, 1.24)).translate((-2.5, -.39, 0))
            b.add(solid("FRONT FRAME", "body", web, 32))
        else:
            b.add(X.slab("FRONT FRAME", "body", Q, SIDE, -hb + .05, hb - .05, pick(.012, 0, 0), seg=pick(4, 1, 1)))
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
        rear_frame(b, v, x0 + .15, xa + .22, .62)
        # ---- the deck, a step lower than the hood
        deck_top = v.floor - .153 if v.full else zd - .005
        b.add(rbox("DECK", "chassis", (-R * .9 - xc, 2 * hb, .05), ((xc - R * .9) / 2, 0, deck_top - .025), 0, 0))
        zt = 2 * R + .12
        front_fenders(b, v, L, hb - .012, zt)
        # ---- steps on both sides, the way along the cab, railings
        xs0, xs1 = x1 - .10, -R - .24
        for s in BOTH:
            if near:
                b.add(*X.tread("WALKWAY", x1 - .06 - L.lean * .0, xs1 + .03, *sorted((s * (hb + .01), s * (W - .40))), zd))
                b.add(rbox("DECK", "body", (.05, W - .42 - hb, .16), (xs1 + .06, s * (W - .42 + hb) / 2, zd - .08), 0, 0), rbox("DECK", "body", (.05, half - hb, .16), (x1 - .09, s * (half + hb) / 2, zd - .08), 0, 0))
            b.add(*X.ladder(xs0 + .06, xs1, s * (W - .32), .42, zd, s, 4, .30, .06))
            ry = s * (half - .06)
            lead = [(xs0 + .02, ry, zd - .01), (xs0 + .02, ry, zd + .98), (xs0 - .55, ry, zh + .95), (xa + .35, ry, zh + .95), (xa + .35, ry, zh)]
            b.add(*X.rail(lead, .020, .10, feet=(0, -1)))
            if near:
                b.add(*X.rail([(xs0 + .02, ry, zd + .52), (xs0 - .55, ry, zh + .48), (xa + .35, ry, zh + .48)], .017, .10), tube("HAND RAIL", "blackpaint", [(xs0 - .55, ry, (zd if v.full else zh) - .01), (xs0 - .55, ry, zh + .94)], .018, pick(10, 5, 3)))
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
        hp = max((pz - tz) * .55, pz - tz - .45)                      # as high as the hose block on it
        b.add(rbox("TOWER", "body", (.05, 2 * yt, hp), (px + .38, 0, tz + hp / 2), 0, 0))
        if near:                                                      # where the boom's hoses come out
            b.add(rbox("HOSE BLOCK", "castiron", (.090, .38, .080), (px + .448, 0, pz - .492), .006 if K.close() else 0, 1))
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


def cooler(b, M, x, y, z0, z1):
    """A pocket in the tail for the cooler's mesh; gives the skin with the pocket."""
    if not X.near():
        return M
    b.add(*X.grille(x + .055, -y, y, z0, z1, -1, 14))
    return M - prism(cross(rounded([(-y, z0), (y, z0), (y, z1), (-y, z1)], .04, pick(5, 2, 1))), FRONT, x - .3, x + .13)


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


# --------------------------------------------------------------------------------------------- the large truck's with a mast
def truck(L):
    @drawn
    def make(v):
        b, W, wb, R, Rr = Bench(v), v.width / 2, v.wheelbase, v.tyre_r, v.rear_r
        n = dict(v.n)
        old = L.fender == "body"
        half = n["rear_half"] + v.rear_w / 2 - .012
        x0, xa = v.rear, -wb + Rr + .08
        hb = v.arm_wide / 2
        zt = 2 * R + .09                                              # the front fenders, the walk along the hood
        zs, za, zh = .30 + .10 * (R > .7), 2 * Rr + .10, max(n["hood"], 2 * Rr + .34)
        near = X.near()
        g, m_ = pick(11 if old else 8, 13 if old else 5, 1), pick(12, 11, 1)
        c0, c1 = v.seat[0] - v.room[0] / 2, v.seat[0] + v.room[0] / 2  # the cab's back and front
        ch = v.room[1] / 2
        xe = -R - .10                                                 # the sides' front end, over the bottom
        # ---- the skin: over the rear wheels, then falling forwards
        cut = min(L.cut, -(x0 + wb) - .22 if old else L.cut)
        o = [(xa + .04, -half), (xa + .04, half), (x0 + cut, half), (x0, half - cut * 1.15), (x0, -half + cut * 1.15), (x0 + cut, -half)]
        M = X.cushion(o, [0, 0, L.corner * 1.6, L.corner, L.corner, L.corner * 1.6], TOP, za, zh, (L.edge * .5, L.crown), pick(14, 6 if old else 5, 1), g)
        xm = max(c1 + .15, xa + .50 if old else -99)                                                 # from here the upper edge falls
        if old:                                                       # two legs like fenders with a recess between them
            side = [(xa - .02, zs), (xa + .34, zs), (xa + .30, zt * .60), (xa + .62, zt - .02), (xe - .30, zt - .02), (xe - .16, zt * .62), (xe - .20, zs), (xe, zs), (xe + .10, zt + .015), (xm, zt + .015), (xm - .30, zh), (xa - .02, zh)]
            rr = [.02, .04, .16, .18, .18, .16, .04, .02, .05, .25, .20, 0]
        else:
            side = [(xa - .02, zs), (xe - .06, zs), (xe + .12, zt + .015), (-R * 1.75, zt + .02), (xm - .10, zh), (xa - .02, zh)]
            rr = [.03, .03, .03, .30, .30, 0]
        B = prism(cross(rounded(side, rr, pick(16, 7 if old else 5, 1))), SIDE, -half, half)
        if near and not old:                                          # a fold along the side
            q = [(xa + .06, zs + .10), (xe - .14, zs + .10), (xe - .08, zs + .34), (xa + .06, zs + .34)]
            for s in BOTH:
                B = B - prism(cross(rounded(q, .02, 3)), SIDE, *sorted((s * (half - .012), s * (half + .1))))
        if K.close():
            for s in BOTH:
                B = B - prism(cross([(xa + .02, zs), (xa + .026, zs), (xa + .026, zh + 1), (xa + .02, zh + 1)]), SIDE, *sorted((s * (half - .010), s * (half + .1))))
        # ---- between the sides the machinery: open below, the cab's seat above
        B = B - BIG((xe + .5 - xa - .10, 2 * half - .16, zt - zs - .06)).translate((xa + .10, -half + .08, zs - .06))
        ty, tr, tx = n.get("tilt_y", 0.0), n.get("tilt_r", 0.0), n.get("tilt_x", 0.0)          # a mast's long cylinders lie in channels beside the engine's hood
        if ty:
            for s in BOTH:
                M, B = (q - BIG((abs(tx) + .22, 2 * tr + .12, 3)).translate((tx - .22, s * ty - tr - .06, zt + .014)) for q in (M, B))
                if tx - .22 < xa + .40:                               # its floor, where the wheel is below
                    B = B + BIG((xa + .62 - tx, 2 * tr + .16, .05)).translate((tx - .22, s * ty - tr - .08, zt - .036))
        M = cooler(b, M + B, x0, half - cut * 1.15 - .36, za + .06, zh - L.crown * .9 - .05)
        b.add(solid("HOOD", "body", M, 34))
        if old:
            b.add(X.slab("SIDE PANEL", "body", [(xa + .2, zs + .06), (xe - .1, zs + .06), (xe - .1, zt), (xa + .2, zt)], SIDE, -half + .30, half - .30, 0))
            for s in BOTH:
                b.add(X.slab("STEP PLATE", "galv", rounded([(xa + .30, s * (half - .31)), (xe - .17, s * (half - .31)), (xe - .17, s * (half + .10)), (xe - .40, s * (half + .16)), (xa + .50, s * (half + .16)), (xa + .30, s * (half + .02))], .03, pick(4, 1, 1)), TOP, zs - .01, zs + .025, pick(.004, 0, 0), seg=1))
                if K.close():
                    skirt_boxes(b, xa + .42, xa + .92, s * (half - .30), zs + .20, zt - .28, s, "BATTERY DOOR", "body")
        else:
            for s in BOTH:
                b.add(rbox("SILL", L.sill, (xe - xa - .20, .15, .17), ((xe + xa) / 2, s * (half - .02), zs - .075), .02 if K.close() else 0, 4))
                long = xe - xa
                wide = long > 2.6                                     # a long side has a tank behind a door as well
                b.add(*few(X.louvres("LOUVRE", xe - .46, xe - .12, zt - .44, zt - .12, 7, s * half, s)))
                if K.close():
                    d0 = xa + .20
                    skirt_boxes(b, d0, d0 + (.95 if wide else .70), s * half, zs + .42, min(zt, zh) - .10, s, "BATTERY DOOR", "body")
                    if wide:
                        skirt_boxes(b, xe - 1.25, xe - .60, s * half, zs + .42, zt - .12, s, "TANK DOOR", "body")
                    b.add(X.turned("FILLER CAP", "plastic", [(0, -.01), (.05, -.01), (.05, .03), (.04, .04), (0, .04)], 28).moved(np.diag([1.0, s, s]), (xe - .30, s * half, zs + .52)))
                if near:
                    d1, e = xa + (1.15 if wide else .90), xe - (1.25 if wide else .50)          # between the doors, away from their locks
                    xt, high = ((d1 + e) / 2, .18) if e - d1 > .66 else (xa + (.62 if wide else .50), .135)
                    b.add(*X.written(f"FR {v.lifts:.0f}", high, (xt, s * (half + .008), zs + .60), (0, s, 0), mat="ink"))
        # ---- the weight behind the wheels
        xw = -wb - Rr - .06
        if xw - x0 > .10:
            big = v.lifts > 20
            o = [(xw, -half + .02), (xw, half - .02), (min(x0 + cut, xw - .03), half - .02), (x0 + .015, half - cut * 1.15), (x0 + .015, -half + cut * 1.15), (min(x0 + cut, xw - .03), -half + .02)]
            w0 = X.cushion(o, [.14, .14, .14, .22, .22, .14] if big else [.08, .08, .08, .10, .10, .08], TOP, .34, za - .003, (.10 if big else .06, .02), m_, pick(8, 7, 1))
        else:
            o = [(x0 + .015, .56), (x0 + .015, -.56), (xw + .30, -.56), (xw + .30, .56)]          # between the wheels, turned too
            w0 = X.cushion(K._ccw(np.array(o)), [.08] * 4, TOP, .34, za - .003, (.06, .02), m_, pick(8, 7, 1))
        if near:
            w0 = w0 - prism(cross(rounded([(-.14, .62), (.14, .62), (.14, .82), (-.14, .82)], .02, 3)), FRONT, x0 - .1, x0 + .16)
        b.add(solid("COUNTERWEIGHT", "body" if v.lifts > 20 else L.weight, w0, 32), rbox("TOW POCKET", "dark", (.004, .27, .19), (x0 + .159, 0, .72), 0, 0), tube("TOW PIN", "steel", [(x0 + .08, 0, .55), (x0 + .08, 0, .90)], .026, pick(16, 7, 4)))
        ym = half - cut * 1.15
        for s in BOTH:
            tail_lamps(b, x0 - .006, s * (ym - .16), (za + zh) / 2 - .02, s)
        if L.stripes:
            for s in BOTH:
                hi, lo = zh - .06, za + .03
                a, c = x0 + L.cut + .55, x0 + L.cut + .06
                b.add(*X.stripes("STRIPES", [(-s * a, lo), (-s * c, lo), (-s * c, hi), (-s * a, hi)], K.plane((0, s * half, 0), (-s, 0, 0), (0, 0, 1.0)), .11, .9 * s))
        behind_cab(b, v, x0, c0, half, cut, zh, ch)
        way_up(b, v, (c0, c1, ch), half, (xm - .10 if not old else xm, zh, -R * 1.75 if not old else xm + .02, zt + .02), ty + tr)
        # ---- the cab's seat, the engine's hood before it
        zf = v.floor - .012
        cw = min(ch - .03, ty - tr - .06) if ty and tx - tr - .25 < c1 + .12 else ch - .03
        if zf - zh > .06:
            o = [(c0 + .02, zh - .3), (c1 + (.02 if old else .12), zh - .3), (c1 - .02, zf - .10), (c1 - .02, zf), (c0 + .02, zf), (c0 + .02, zf - .10), (c0 + .20, zh)]
            b.add(X.slab("CAB SEAT", "body", rounded(o, [0, .02, .10, .02, .02, .06, .08], pick(6, 2, 1)), SIDE, -cw, cw, pick(.012, 0, 0), seg=pick(2, 1, 1)))
            if K.close():
                skirt_boxes(b, c0 + .38, c1 - .16, cw, zh + .06, zf - .06, 1, "CAB SEAT DOOR", "body")
        e0, e1 = c1 + .10, -.42 - R * .25
        ze0, ze1 = (min(zh + .16, zf + .02), zt + .40) if not old else (min(zh + .22, zf - .02), zt + .44)
        if e1 - e0 > .5:
            hw = min(hb + .10, .64, ty - tr - .05 if ty else .64)
            mat = "white" if old else "body"
            q = [(e0, zt - .05), (e1, zt - .05), (e1 - (.10 if old else .34), ze1 - (.02 if old else .12)), (e1 - (.16 if old else .70), ze1), (e0, ze0)]
            H = prism(cross(rounded(q, [0, .02, .06, .10, .03], pick(9, 3, 1))), SIDE, -hw, hw)
            if K.close():
                xm_ = (e0 + e1) / 2 - .1
                H = H - prism(cross([(xm_, -2), (xm_ + .006, -2), (xm_ + .006, 2), (xm_, 2)]), TOP, zt + .06, ze0 + .5) ^ (prism(cross(K.grown(np.array(rounded(q, .02, 2)), .02)) - cross(K.grown(np.array(rounded(q, .02, 2)), -.010)), SIDE, -hw - .1, hw + .1))
                for s in BOTH:
                    door = rounded([(e0 + .12, zt + .06), (xm_ - .10, zt + .06), (xm_ - .10, min(ze0, ze1) - .08), (e0 + .12, min(ze0, ze1) - .08)], .04, 5)
                    H = H - prism(X.groove(door), SIDE, *sorted((s * (hw - .010), s * (hw + .1))))
            b.add(solid("ENGINE HOOD", mat, H, 34))
            if near:
                for s in BOTH:
                    b.add(rbox("COVER LATCH", "plastic", (.12, .014, .035), (e0 + .42, s * (hw + .006), zt + .16), .004 if K.close() else 0, 1))
                    if min(ze0, ze1) - zt > .34:
                        b.add(*few(X.louvres("LOUVRE", min((e0 + e1) / 2 + .02, e1 - 1.10), e1 - (.22 if old else .74), zt + .10, min(ze0, ze1) - .12, 6, s * hw, s, .030)))
                b.add(revolve("AIR CLEANER", "plastic", [(0, .27), (.10, .265), (.145, .24), (.145, .13), (.10, .11), (.09, .09), (.09, -.05), (0, -.05)], pick(28, 12, 6), "z").moved(t=(e0 + .22, -hw + .22, ze0 - .02)))
        # ---- the front frame: what the mast turns on
        x1f = -.34 - .10 * (R > .7)
        P = [(xe + .10, .42), (x1f, .42), (x1f, zt - .10), (xe + .10, zt - .10)]
        b.add(X.slab("FRONT FRAME", "chassis", rounded(P, .05, pick(4, 1, 1)), SIDE, -hb + .02, hb - .02, pick(.010, 0, 0), seg=1))
        b.add(rbox("DECK", "chassis", (x1f - e0 + .1, 2 * hb, .05), ((x1f + e0 - .1) / 2, 0, zt - .045), 0, 0))
        axle_frame(b, xa + .22, xe + .16, min(.50, hb - .05), R - .24, R + .26)
        rear_frame(b, v, x0 + .10, xa + .28, .50)
        # ---- fenders, the walk, steps, railings, mirrors
        front_fenders(b, v, L, hb - .018, zt, R + .05)
        for s in BOTH:
            y0, y1 = sorted((s * max(ty + tr + .05, half - .42), s * (half - .03)))
            xw0 = min(xm + .55, xe - .45)
            if near and old:
                b.add(*X.tread("WALKWAY", xw0, xe + .02, y0, y1, zt + .012))
            b.add(*X.ladder(xe - .52, xe - .02, s * (W - .26), .34, zt, s, 3 if zt < 1.35 else 4, .28, .05))
            if near:
                ry = s * (W - .44)
                b.add(*X.rail([(xe + .02, ry, zt - .01), (xe + .02, ry, zt + .92), (xe + .30, ry, zt + .72), (xe + .30, ry, zt - .01)], .018, .10, feet=(0, -1)))
                ra = s * (half - .08)
                b.add(*X.rail([(xe - .56, ra, zt), (xe - .56, ra, zt + 1.0), (max(c1 + .02, xa + .1), ra, zh + .95), (max(c1 + .02, xa + .1), ra, zh - .02)], .018, .10, feet=(0, -1)))
                b.add(*X.mirror((.02, s * (W - .14), zt), s, .20, -.55, (.22, .36)))
        b.boxes = [((xa + .3 - x0, 2 * half, zh - .5), ((xa + .3 + x0) / 2, 0, (zh + .5) / 2)), ((xe - xa, 2 * half, zt - zs), ((xe + xa) / 2, 0, (zt + zs) / 2)), ((c1 - c0, 2 * ch, max(.1, zf - zt)), ((c0 + c1) / 2, 0, (zf + zt) / 2))]
        return b.done()
    return make


def behind_cab(b, v, x0, c0, half, cut, zh, ch):
    """The raised cover over a heavy truck's weight with its lifting eyes; the exhaust behind the cab."""
    from ..machines import bent
    big, top = v.lifts > 20, v.top
    if big:
        x1, y, k = c0 - .46, half - .10, cut + .02
        o = [(x1, -y), (x1, y), (x0 + k, y), (x0 + .08, y - cut * 1.05), (x0 + .08, -y + cut * 1.05), (x0 + k, -y)]
        b.add(X.slab("COVER SEAM", "dark", rounded([(x, w * .985) for x, w in o], .12, pick(4, 1, 1)), TOP, zh - .01, zh + .016, 0))
        b.add(X.pressed("REAR COVER", "body", o, [.10, .10, .26, .26, .26, .26], TOP, zh + .012, zh + .34, (.012, .15), pick(10, 5, 1), pick(10, 5, 1)))
        if X.near():
            for x, w in ((x1 - .30, 0.0), (x0 + .62, y - .46), (x0 + .62, -y + .46)):
                o = rounded([(x - .10, zh + .32), (x + .10, zh + .32), (x + .055, zh + .46), (x - .055, zh + .46)], [0, 0, .05, .05], pick(6, 2, 1))
                a = np.linspace(0, 2 * math.pi, pick(15, 7, 4))[:-1]
                b.add(X.slab("LIFTING EYE", "body", o, SIDE, w - .016, w + .016, pick(.004, 0, 0), holes=[np.stack([x + .026 * np.cos(a), zh + .405 + .026 * np.sin(a)], 1)], seg=1))
            for s in BOTH:
                b.add(rbox("COVER LATCH", "plastic", (.12, .014, .035), ((x0 + x1) / 2 + .2, s * (y + .004), zh + .10), .004 if K.close() else 0, 1))
    x, y = c0 - .22, -(ch + .10 if big else .45)
    n = pick(24, 10, 5)
    b.add(X.turned("EXHAUST FOOT", "blackpaint", [(0, 0), (.115, 0), (.115, .016), (.080, .022), (.080, top - zh - .45), (.062, top - zh - .43), (0, top - zh - .43)], n).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, y, zh)))
    b.add(tube("EXHAUST", "stainless", bent([(x, y, top - .45), (x, y, top + .26), (x - .17, y, top + .42)], .16, pick(20, 9, 1)) if X.near() else [(x, y, top - .45), (x, y, top + .36)], .052, n))


def way_up(b, v, cab, half, side, clear):
    """The platform beside the cab's door, the steps to it from the walk on the hood, their rails; ``side`` = (x, z, x, z): where the hood's edge falls."""
    c0, c1, ch = cab
    zp, y1 = v.floor - .05, half - .13
    if zp - side[1] < .12 or not X.near():
        return
    xa, y0 = c0 + .10, ch + .012
    top = lambda x: float(np.interp(x, side[::2], side[1::2]))        # noqa: E731
    b.add(*X.tread("PLATFORM", xa, c1 - .02, y0, y1, zp))
    for x in (xa + .05, c1 - .09):
        b.add(rbox("PLATFORM POST", "blackpaint", (.05, .05, zp - side[1] - .015), (x, y1 - .06, (zp + side[1]) / 2 - .012), 0, 0))
    w0 = min(max(y0, clear + .07), y1 - .27)
    k, x, z = 0, c1 - .02, zp
    while z - .27 > top(x + .30) + .10 and k < 7:
        k, x, z = k + 1, x + .27, z - .27
        b.add(*X.tread("STEP TREAD", x - .25, x - .01, w0 + .012, y1 - .012, z, t=.028))
    if k:
        xe, ze = x + .06, max(top(x + .06) - .01, z - .30)
        for y in (w0, y1 - .010):
            b.add(X.slab("STEP", "blackpaint", [(c1 - .03, zp), (c1 - .03, zp - .13), (xe - .12, ze), (xe, ze), (xe, z - .02), (c1 + .06, zp)], SIDE, y, y + .010, 0))
    r, h = .017, .95
    b.add(*X.rail([(c1 - .08, y1 - .02, zp - .01), (c1 - .08, y1 - .02, zp + h), (xa + .02, y1 - .02, zp + h), (xa + .02, y1 - .02, zp - .01)], r, .10))
    b.add(tube("HAND RAIL", "blackpaint", [(c1 - .08, y1 - .02, zp + h * .5), (xa + .02, y1 - .02, zp + h * .5)], r * .8, pick(10, 6, 3)))
    if y1 - y0 > .3:
        b.add(*X.rail([(xa + .02, y1 - .02, zp + h - .04), (xa + .02, y0 + .05, zp + h - .04), (xa + .02, y0 + .05, zp - .01)], r, .10))


LIMITS = (43000, 15900, 1600)            # from afar too it is a frame of many large pieces
BODY_ASKS = (*SIZES, "n", "lifts", "top")
MODULES = (Body("port_reach", "Of today, plain faces", reach(NOW), full=True, weight=5, budget=LIMITS, asks=BODY_ASKS), Body("port_reach_old", "Of the nineties, round hood", reach(OLD), weight=1, budget=LIMITS, asks=BODY_ASKS),
           Body("port_truck", "Large truck of today, plain faces", truck(NOW_T), weight=5, budget=LIMITS, asks=BODY_ASKS), Body("port_truck_old", "Large truck of the nineties, round hood", truck(OLD_T), weight=2, budget=LIMITS, asks=BODY_ASKS))
