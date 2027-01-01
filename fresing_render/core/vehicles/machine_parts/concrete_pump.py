"""A concrete pump on a trailer (task 0891g): the hopper behind with its grille, the agitator and the S-pipe that swings from one cylinder to the other in it; the two
pumping cylinders with the water box; the diesel under a hood with a flap on each side; four feet wound down; the delivery pipe with its clamps.

x = 0 is the middle of the axles; the pipe ends at ``rear``. ``hop`` = the hopper's size, ``pipe`` = the delivery pipe's radius.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, prism, rbox, solid
from ..machines import bent
from . import power_kit as P
from ._kit import Bench, Body, Drive, Extra, Field, Legs, Move, Node, Option, Put, Ram, Rig, Shape
from .site_shell import letters, mesh

ASKS = ("rear", "nose", "under", "floor", "deck", "width", "tyre_r", "tyre_w", "n")
T = .036
FOOT = .26
OPEN = 78.0
MOVES = (Move("hood_left", "Hood open, left side", 0.0, OPEN, "°", 2.0), Move("hood_right", "Hood open, right side", 0.0, OPEN, "°", 2.0), Move("grille", "Hopper's grille open", 0.0, 100.0, "°", 5.0),
         Move("agitator", "Agitator turned", -180.0, 180.0, "°", 5.0), Move("s_pipe", "S-pipe, from one cylinder (-1) to the other (1)", -1.0, 1.0, "", .1, 1.0))
FEET = (Move("feet_down", "Feet wound down", 0.0, FOOT, "m", .01),)


class At:
    """Where all of it is."""

    def __init__(self, v):
        n = dict(v.n)
        k = self.k = n["hop"]
        self.k, self.pipe, self.w = k, n["pipe"], v.width / 2
        self.x0 = v.rear + .60 * k + .02                              # the hopper's rear wall, below
        self.x1 = self.x0 + .74 * k                                   # its front wall, below
        self.zp = v.under + .33 * k                                   # the middle of the outlet
        self.zc = self.zp + .02 * k                                   # of the cylinders
        self.yc = .150 * k                                            # half their distance
        self.rc = .105 * k
        self.top = v.under + .86 * k                                  # the hopper's rim
        self.out = (self.x0 - .17 * k, self.x1 + .20 * k, .66 * k)    # the rim: x from, x to, half its width
        self.half = .52 * k                                           # half its width below
        self.box = (self.x1 + .62 * k, self.x1 + .62 * k + .26 * k)   # the water box
        self.hood = (n["hood"], v.nose - .03)                         # the hood: x from, x to
        self.agit = (self.x0 + .40 * k, 0.0, self.zp + .33 * k)
        self.mouth = self.zp                                          # the S-pipe turns about its outlet's line
        self.arm = math.hypot(self.yc, self.zc - self.zp)


def flap_at(v) -> tuple:
    """The hood's opening on each side: x from, x to, z from, z to."""
    a = At(v)
    return a.hood[0] + .16, a.hood[1] - .20, v.floor + .10, v.deck - .155


@drawn
def body(v):
    b, a = Bench(v), At(v)
    x0, x1, w, zf, z1, zu = *a.hood, a.w, v.floor, v.deck, v.under
    n = dict(v.n)
    # ---- the deck all stands on
    b.add(X.slab("DECK", "blackpaint", rounded([(a.box[0] - .1, zu), (v.nose, zu), (v.nose, zf), (a.box[0] - .1, zf)], .004, 1), SIDE, -w, w, pick(.003, 0, 0), seg=1))
    if not X.near():
        b.add(X.slab("HOOD", "body", [(-w, zf), (w, zf), (w, z1 - .1), (w - .1, z1), (-w + .1, z1), (-w, z1 - .1)], FRONT, x0, x1, 0), rbox("GRILLE", "dark", (.004, 1.4 * w, .5 * (z1 - zf)), (x1 + .001, 0, (z1 + zf) / 2), 0, 0))
        xe, re = x0 + .55 * (x1 - x0), n["stack"]
        b.add(P.box("FUNNEL", "steel", xe - re, xe + re, -.34 * w - re, -.34 * w + re, z1, v.top - .01, 0))
        b.boxes = [((x1 - x0, 2 * w, z1 - zu), ((x0 + x1) / 2, 0, (z1 + zu) / 2))]
        return b.done()
    # ---- the hood: a house with rounded edges, open on both sides, its roof fallen to the sides
    pts, rr = [(-w, zf), (w, zf), (w, z1 - .10), (w * .66, z1), (-w * .66, z1), (-w, z1 - .10)], [.004, .004, .07, .16, .16, .07]
    M = X.cushion(pts, rr, FRONT, x0, x1, .022, pick(8, 4, 1), pick(5, 2, 1))
    c = X.Curve(pts, rr, FRONT, x0, x1, .022)
    M = M - prism(cross(K.grown(K._ccw(rounded(pts, rr, pick(6, 2, 1))), -T)), FRONT, x0 + T, x1 - T)
    fa, fb, za, zb = flap_at(v)
    for s in BOTH:
        M = M - prism(cross(P.rect(fa, fb, za, zb, .02, pick(5, 2, 1))), SIDE, *sorted((s * (w - .25), s * (w + .1))))
    gw, g0, g1 = w - .15, zf + .10, z1 - .19
    M = M - prism(cross(P.rect(-gw, gw, g0, g1, .03, pick(5, 2, 1))), FRONT, x1 - .2, x1 + .1)
    b.add(*mesh(x1, 0, gw, g0, g1, 1, 0.0, round((g1 - g0) / .05)))
    if K.close():
        for x in (fa - .07, fb + .07):
            M = M - (prism(cross([(x, -w - 1), (x + .005, -w - 1), (x + .005, w + 1), (x, w + 1)]), TOP, zf, z1 + .1) - prism(cross(K.grown(K._ccw(rounded(pts, rr, 8)), -.005)), FRONT, x0 - 1, x1 + 1))
    b.add(X.true(solid("HOOD", "body", M, 32), c))
    # ---- on it: the exhaust with its flap, the air's hat, an eye to lift it by
    xe, ye, re = x0 + .55 * (x1 - x0), -.34 * w, n["stack"]
    top = v.top
    b.add(P.drum("EXHAUST FOOT", "blackpaint", re * 1.9, -.002, .014, (xe, ye, z1), (0, 0, 1), .003, pick(28, 10, 6)), P.drum("SILENCER", "steel", re * 1.45, .05, .05 + .42 * (top - z1), (xe, ye, z1), (0, 0, 1), .014, pick(30, 11, 6)),
          tube("EXHAUST", "steel", K.through([(xe, ye, z1), (xe, ye, top - .16), (xe - .03, ye, top - .07), (xe - .09, ye, top - .025)], pick(.02, .06, .2)), re, pick(20, 8, 5)))
    b.add(P.drum("AIR INTAKE", "blackpaint", re * 1.2, 0, .13, (xe + .30, ye, z1 - .003), (0, 0, 1), .003, pick(20, 8, 5)), P.spun("AIR INTAKE", "blackpaint", [(0, .10), (re * 2.6, .10), (re * 2.7, .13), (re * 2.0, .20), (0, .215)], (xe + .30, ye, z1), (0, 0, 1), pick(32, 14, 6), 16))
    b.add(*P.eye((x0 + x1) / 2 - .1, 0, z1 + .070, .085, .022, .028, mat="signal"), P.box("LIFTING PLATE", "blackpaint", (x0 + x1) / 2 - .18, (x0 + x1) / 2 - .02, -.09, .09, z1 - .002, z1 + .008, .001))
    # ---- in its rear wall the panel, on the left a box for tools, on the right the tank for water
    zp = z1 - .42
    b.add(P.box("PANEL BOX", "blackpaint", x0 - .10, x0 + .002, -.04, w - .10, zp - .17, zp + .17, .005), *P.panel((x0 - .101, (w - .14) / 2, zp), (-1, 0, 0), w - .19, .28, 3))
    b.add(*few(*P.sign("warn", .10, (x0 - .001, -w * .55, zp + .05), (-1, 0, 0))))
    # ---- behind the hood: the water box over the pistons' rods, the hydraulic cylinders into the hood, the concrete cylinders to the hopper
    bx0, bx1 = a.box
    hb = a.rc + .085 * a.k
    b.add(X.slab("WATER BOX", "greypaint", rounded([(-a.yc - a.rc - .06, zf - .002), (a.yc + a.rc + .06, zf - .002), (a.yc + a.rc + .06, a.zc + hb), (-a.yc - a.rc - .06, a.zc + hb)], [.004, .004, .02, .02], pick(5, 2, 1)), FRONT, bx0, bx1, pick(.004, 0, 0)))
    b.add(X.slab("WATER BOX LID", "body", P.rect(bx0 + .02, bx1 - .02, -a.yc - a.rc - .02, a.yc + a.rc + .02, .02, pick(5, 2, 1)), TOP, a.zc + hb - .001, a.zc + hb + .016, pick(.004, 0, 0)), *P.handle_flat((bx0 + bx1) / 2, 0, a.zc + hb + .016))
    n_ = pick(36, 14, 7)
    for s in BOTH:
        y = s * a.yc
        b.add(tube("CONCRETE CYLINDER", "zinc", [(a.x1 + .01, y, a.zc), (bx0 + .002, y, a.zc)], a.rc, n_))
        for x, d in ((a.x1 + .012, 1), (bx0, -1)):
            b.add(P.drum("CYLINDER FLANGE", "castiron", a.rc + .028, 0, .022, (x, y, a.zc), (d, 0, 0), .003, n_))
        b.add(tube("HYDRAULIC CYLINDER", "chassis", [(bx1 - .002, y, a.zc), (x0 + .06, y, a.zc)], a.rc * .62, pick(28, 11, 6)), P.drum("CYLINDER FLANGE", "castiron", a.rc * .95, 0, .030, (bx1 - .002, y, a.zc), (1, 0, 0), .004, n_))
        b.add(*few(*[X.screw((bx1 + .028, y + a.rc * .80 * math.cos(q), a.zc + a.rc * .80 * math.sin(q)), (1, 0, 0), .014) for q in np.arange(8) * math.pi / 4]))
        ym = a.yc + a.rc + .045                                       # tie rods beside them
        for z in (a.zc - a.rc * .7, a.zc + a.rc * .7):
            b.add(tube("TIE ROD", "zinc", [(a.x1 + .005, s * ym, z), (bx0 + .01, s * ym, z)], .012, pick(10, 5, 4)))
    if K.close():                                                     # hoses over the cylinders into the hood
        for i, y in enumerate((-.05, 0.0, .05)):
            b.add(*few(K.hose([(bx1 + .16, y * 1.4, a.zc + .02), (bx1 + .15, y, a.zc + .13), (x0 - .06 if x0 - bx1 > .2 else x0 - .02, y, a.zc + .20 + .01 * i), (x0 + .03, y, a.zc + .20 + .01 * i)], .014, ends=False)))
    # ---- a tank for water on the right, a box for tools and the flushing balls on the left; steps to look into the hopper
    ya, yb = a.yc + a.rc + .085, w - .02
    xa, xb = bx0 - .06, x0 - .13
    if xb - xa > .25 and yb - ya > .16:
        b.add(X.pressed("WATER TANK", "plastic", [(xa, zf - .002), (xb, zf - .002), (xb, zf + .46 * a.k), (xa, zf + .46 * a.k)], .05, SIDE, -yb, -ya, .03, pick(6, 2, 1), pick(4, 1, 1)), P.drum("WATER CAP", "blackpaint", .055, 0, .030, ((xa + xb) / 2, -(ya + yb) / 2, zf + .46 * a.k - .002), (0, 0, 1), .005, pick(28, 10, 6)))
        for x in (xa + .12, xb - .12) if K.close() else ():
            b.add(tube("TANK STRAP", "zinc", bent([(x, -yb - .004, zf), (x, -yb - .004, zf + .46 * a.k + .004), (x, -ya + .004, zf + .46 * a.k + .004), (x, -ya + .004, zf)], .05, 5), .006, 6))
        h = .30 * a.k
        b.add(P.box("TOOL BOX", "body", xa, xb, ya, yb, zf - .002, zf + h, .008), P.box("TOOL BOX LID", "body", xa - .006, xb + .006, ya, yb + .008, zf + h + .003, zf + h + .028, .008), P.box("TOOL BOX", "seal", xa + .01, xb - .01, ya + .01, yb - .01, zf + h - .002, zf + h + .004, 0))
        b.add(*few(*[p for x in (xa + .12, xb - .12) for p in (P.box("LATCH", "zinc", x - .018, x + .018, yb - .001, yb + .012, zf + h - .045, zf + h + .016, .003), *P.hinge(x, ya, zf + h + .002, -1, .05, .006))]))
    for s in BOTH:
        b.add(rbox("SIDE REFLECTOR", "reflex_amber", (.09, .006, .036), ((fa + fb) / 2, s * (w + .002), zf - .03), 0, 0))
        b.add(*few(*P.sign("warn", .085, (fa - .085, s * (w + .0005), zb - .10), (0, s, 0))))
    b.boxes = [((x1 - x0, 2 * w, z1 - zu), ((x0 + x1) / 2, 0, (z1 + zu) / 2)), ((a.out[1] - a.out[0], 2 * a.out[2], a.top - zu), ((a.out[0] + a.out[1]) / 2, 0, (a.top + zu) / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- the hopper
def profile(a, grow=0.0) -> list:
    """The hopper from the side: a trough below, its walls leaning out."""
    g = grow
    x0, x1, z0, zt = a.x0, a.x1, a.zp - .235 * a.k, a.top
    return [(x0 + g, z0 + g), (x1 - g, z0 + g), (x1 - g, a.zp + .24 * a.k), (a.out[1] - g, zt - .13 * a.k), (a.out[1] - g, zt), (a.out[0] + g, zt), (a.out[0] + g, zt - .13 * a.k), (x0 + g, a.zp + .24 * a.k)]


@drawn
def hopper(v):
    """Welded of sheet: ends that lean out, a rolled rim, ribs; the agitator's bearings, its motor; the outlet with a flange."""
    b, a = Bench(v), At(v)
    k, w, zt = a.k, a.half, a.top
    m = "body"
    if not X.near():
        b.add(X.slab("HOPPER", m, profile(a), SIDE, -a.out[2], a.out[2], 0))
        b.add(tube("DELIVERY PIPE", "chassis", [(a.x0, 0, a.zp), (v.rear, 0, a.zp)], a.pipe, 6))
        return b.done()
    t = .008
    n = pick(8, 5, 1)
    rr = [.15 * k, .09 * k, .03, .02, .001, .001, .02, .03]
    # its width grows with the height: two planes cut the block
    zl = a.zp + .24 * k
    side = lambda g: [(-w + g, a.zp - .3 * k), (w - g, a.zp - .3 * k), (w - g, zl), (a.out[2] - g, zt - .13 * k), (a.out[2] - g, zt + .01), (-a.out[2] + g, zt + .01), (-a.out[2] + g, zt - .13 * k), (-w + g, zl)]      # noqa: E731
    outer = prism(cross(rounded(profile(a), rr, n)), SIDE, -1.2, 1.2) ^ prism(cross(rounded(side(0), [0, 0, .03, .02, 0, 0, .02, .03], n)), FRONT, a.out[0] - 1, a.out[1] + 1)
    inner = prism(cross(rounded([(x, z + (.05 if z > zt - .01 else 0)) for x, z in profile(a, t)], rr, n)), SIDE, -1.2, 1.2) ^ prism(cross(rounded([(y, z + (.05 if z > zt - .01 else 0)) for y, z in side(t)], [0, 0, .03, .02, 0, 0, .02, .03], n)), FRONT, a.out[0] - 1, a.out[1] + 1)
    ro = a.pipe * 1.35
    hole = [prism(cross(K.circle(0, a.zp, ro, pick(36, 14, 7))), FRONT, a.x0 - .1, a.x0 + .06)]
    hole += [prism(cross(K.circle(s * a.yc, a.zc, a.rc * .97, pick(36, 14, 7))), FRONT, a.x1 - .06, a.x1 + .1) for s in BOTH]
    M = outer - inner
    for h in hole:
        M = M - h
    b.add(solid("HOPPER", m, M, 32))
    # ---- the rim: a folded edge round it; stiffening ribs on the leaning walls; the splash rubber behind
    X0, X1, Y = a.out
    rim = cross(P.rect(X0 - .030, X1 + .030, -Y - .030, Y + .030, .02, pick(4, 2, 1))) - cross(P.rect(X0 + t, X1 - t, -Y + t, Y - t, .008, 1))
    b.add(solid("HOPPER RIM", m, prism(rim, TOP, zt - .022, zt), 32))
    for y in (-.62 * w, .62 * w, 0) if K.close() else ():
        for s, xw, xo in ((-1, a.x0, X0), (1, a.x1, X1)):
            if y or s > 0:
                b.add(X.slab("HOPPER RIB", m, [(xw + s * .001, zl - .16 * k), (xw + s * .035, zl - .10 * k), (xo + s * .028, zt - .14 * k), (xo + s * .028, zt - .023), (xo, zt - .023), (xo, zt - .13 * k), (xw + s * .001, zl)], SIDE, y - .005, y + .005, 0))
    g = np.array([[p[0], p[1], zt - .01] for p in bent([(X1 - .20 * k, -Y - .034, 0), (X0 - .034, -Y - .034, 0), (X0 - .034, Y + .034, 0), (X1 - .20 * k, Y + .034, 0)], .10, pick(6, 2, 1))])
    b.add(X.bar("SPLASH RUBBER", "rubber", g, [(-.05, -.004), (.13 * k, -.004), (.13 * k, .004), (-.05, .004)], np.stack([np.zeros(len(g)), np.zeros(len(g)), np.ones(len(g))], 1), angle=40))
    # ---- the agitator's bearings, its hydraulic motor on the left
    ax, _y, az = a.agit
    for s in BOTH:
        yw = w if az < zl else w + (a.out[2] - w) * (az - zl) / (zt - .13 * k - zl)
        b.add(P.drum("AGITATOR BEARING", "castiron", .072 * k, -.012, .045, (ax, s * yw, az), (0, s, 0), .006, pick(28, 10, 6)), *few(*[X.screw((ax + .055 * k * math.cos(q), s * (yw + .045), az + .055 * k * math.sin(q)), (0, s, 0), .012) for q in np.arange(6) * math.pi / 3]))
        if s > 0:
            b.add(P.drum("AGITATOR MOTOR", "castiron", .050 * k, .044, .20 * k, (ax, yw, az), (0, 1, 0), .008, pick(26, 9, 5)), rbox("AGITATOR MOTOR", "castiron", (.07, .05, .10), (ax, yw + .15 * k, az + .03), .006, pick(2, 1, 1)))
            b.add(*few(K.hose([(ax + .02, yw + .15 * k, az + .075), (ax + .06, yw + .15 * k, az + .17), (ax + .30 * k, yw + .10, az + .06), (a.x1 + .22 * k, w + .02, a.zc + .10), (a.box[0] + .04, a.yc + a.rc + .03, a.zc + .05)], .012, ends=False)))
    # ---- the legs it stands on over the chassis; a door below to let the rest out
    for s in BOTH:
        for x in (a.x0 + .10 * k, a.x1 - .13 * k):
            b.add(P.box("HOPPER FOOT", "blackpaint", x - .035, x + .035, *sorted((s * (min(.42, .36 * v.width) - .03), s * (min(.42, .36 * v.width) + .03))), v.under - .001, a.zp - .235 * k + .06 * k, 0))
    b.add(P.drum("CLEAN-OUT DOOR", "castiron", .085 * k, 0, .022, ((a.x0 + a.x1) / 2, 0, a.zp - .235 * k + .002), (0, 0, -1), .004, pick(28, 10, 6)))
    b.add(rbox("VIBRATOR", "greypaint", (.12, .08, .08), (a.x1 + .05, w * .62, zl - .20 * k), .012, pick(3, 1, 1)))
    # ---- the outlet and the pipe: a bearing, a cone, a clamp, a bend, a clamp, a piece of pipe with its lid
    n = pick(36, 14, 7)
    p = a.pipe
    x = a.x0
    b.add(P.spun("OUTLET", "castiron", [(ro - .004, .02), (ro + .055, .0), (ro + .055, -.030), (ro + .020, -.036), (ro + .012, -.075), (ro - .004, -.075)], (x + .004, 0, a.zp), (1, 0, 0), n))
    b.add(*few(*[X.screw((x - .026, (ro + .038) * math.cos(q), a.zp + (ro + .038) * math.sin(q)), (-1, 0, 0), .016) for q in np.arange(8) * math.pi / 4 + .39]))
    xk = x - .075
    b.add(P.spun("DELIVERY PIPE", m, [(ro - .008, 0), (ro - .002, 0), (ro - .002, -.05), (p, -.24 * k), (p, v.rear + .040 - xk), (p - .006, v.rear + .040 - xk), (p - .006, -.24 * k), (ro - .008, -.05)], (xk, 0, a.zp), (1, 0, 0), n))
    b.add(*P.pipe_clamp((xk - .012, 0, a.zp), (1, 0, 0), ro + .002), *P.pipe_clamp((v.rear + .078, 0, a.zp), (1, 0, 0), p + .002), P.spun("PIPE LID", "gasred", [(0, 0), (p + .004, 0), (p + .004, .040), (0, .040)], (v.rear + .018, 0, a.zp), (1, 0, 0), n))
    return b.done()


def filled(a) -> tuple:
    """(what is in the hopper: half its length and width, how high it stands)."""
    zl, zc = a.zp + .24 * a.k, a.agit[2] + .10 * a.k
    q = (zc - zl) / (a.top - .13 * a.k - zl)
    y, x0, x1 = a.half + (a.out[2] - a.half) * q - .008, a.x0 + (a.out[0] - a.x0) * q + .008, a.x1 + (a.out[1] - a.x1) * q - .008
    return (x1 - x0) / 2, y, ((x0 + x1) / 2, 0.0, zc)


@drawn
def fill(v):
    """Fresh concrete, its top at 0, not quite level."""
    x, y, k = v.long, v.wide, v.wide / .55
    out = [X.slab("CONCRETE", "concrete", P.rect(-x, x, -y, y, .01, 1), TOP, -.011, 0, 0)]
    for i in range(9) if K.close() else ():
        a = i * 2.4
        out.append(P.spun("CONCRETE", "concrete", [(0, -.004), (.11 + .02 * (i % 3), -.004), (.06, .012 + .003 * (i % 4)), (0, .017)], ((.06 + .018 * i) * k * math.cos(a), (.10 + .035 * i) * k * math.sin(a), 0), (0, 0, 1), 18, 60))
    return Model(X.flat(out))


@drawn
def grille(v):
    """The grille over the hopper from its hinge in front at 0, reaching back ``long``: a frame, bars both ways, a grip."""
    L, h = v.long, v.wide / 2
    if not X.near():
        return Model([P.box("GRILLE", "greypaint", -L, 0, s * h - .02, s * h + .02, 0, .03, 0) for s in BOTH])
    out = []
    for s in BOTH:
        out += [P.box("GRILLE FRAME", "galv", -L, -.012, s * h - .004, s * h + .004, 0, .045, 0), P.box("GRILLE FRAME", "galv", (-L if s < 0 else -.020) - .0, (-L if s < 0 else -.020) + .008, -h, h, 0, .045, 0)]
        out += [P.box("GRILLE HINGE", "galv", -.030, .012, s * .62 * h - .035, s * .62 * h + .035, .004, .012, 0), tube("GRILLE HINGE", "zinc", [(0, s * .62 * h - .045, .008), (0, s * .62 * h + .045, .008)], .011, pick(10, 6, 4))]
    for y in np.linspace(-h, h, pick(13, 9, 1) + 1)[1:-1]:
        out.append(P.box("GRILLE BAR", "galv", -L + .004, -.016, y - .003, y + .003, .006, .040, 0))
    for x in np.linspace(-L, -.016, pick(7, 4, 1) + 1)[1:-1]:
        out.append(tube("GRILLE ROD", "galv", [(x, -h + .002, .034), (x, h - .002, .034)], .005, pick(6, 4, 3)))
    out.append(tube("GRILLE GRIP", "blackpaint", bent([(-L + .004, -.10, .04), (-L - .004, -.10, .095), (-L - .004, .10, .095), (-L + .004, .10, .04)], .02, pick(5, 1, 1)), .008, pick(10, 5, 4)))
    return Model(X.flat(out))


@drawn
def agitator(v):
    """A shaft across with paddles set round it, half of them pushing each way."""
    k, h = v.high, v.wide / 2
    if not X.near():
        return Model([])
    out = [tube("AGITATOR SHAFT", "worn", [(0, -h, 0), (0, h, 0)], .030 * k, pick(18, 8, 5))]
    ys = np.linspace(-h + .10 * k, h - .10 * k, 6)
    for i, y in enumerate(ys):
        a = math.pi / 3 * i * (1 if i % 2 else -1) + i * .4
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])
        tw = math.radians(32 if y < 0 else -32)
        A = np.array([[math.cos(tw), -math.sin(tw), 0], [math.sin(tw), math.cos(tw), 0], [0, 0, 1.0]])
        for s in BOTH:
            out.append(P.box("PADDLE ARM", "worn", -.012 * k, .012 * k, -.016 * k, .016 * k, *sorted((0, s * .20 * k)), 0).moved(R, (0, y, 0)))
            out.append(X.slab("PADDLE", "worn", rounded(np.array([(-.075, .13), (.075, .13), (.065, .23), (-.065, .23)]) * [k, s * k], .02 * k, pick(4, 1, 1)), SIDE, -.005, .005, 0).moved(A).moved(R, (0, y, 0)))
    return Model(X.flat(out))


@drawn
def s_pipe(v):
    """The pipe in the hopper: round its outlet's line behind (x = 0), bent over to the mouth before the cylinders at ``long`` with its wear ring."""
    if not X.near():
        return Model([])
    L, d, r, R = v.long, v.wide, v.r, v.bore
    k = pick(14, 6, 2)
    t = np.linspace(0, 1, k + 1)
    line = np.stack([t * L, d * (t * t * (3 - 2 * t)), v.high * t], 1)
    rad = r + (R - r) * t
    n = pick(28, 12, 6)
    out = [P.reducing("S-PIPE", "castiron", line, rad, n)]
    out += [P.spun("WEAR RING", "worn", [(R * .84, 0), (R * 1.22, 0), (R * 1.22, .022), (R * .84, .022)], tuple(line[-1]), (1, 0, 0), n), P.spun("S-PIPE", "castiron", [(r * .84, 0), (r * 1.25, 0), (r * 1.25, .05), (r * .84, .05)], (0, 0, 0), (1, 0, 0), n)]
    return Model(X.flat(out))


# --------------------------------------------------------------------------------------------- the hood's flaps, the engine
@drawn
def flap(v):
    """A flap of the hood that opens upwards from its hinge's line at 0: louvres, two latches, the pump's name."""
    s, L, H = v.side, v.long, v.high
    x0, x1 = -L / 2 + .004, L / 2 - .004
    o = [(x0, -H + .004), (x1, -H + .004), (x1, -.004), (x0, -.004)]
    if not X.near():
        return Model([X.slab("HOOD FLAP", "body", o, SIDE, *sorted((0, -s * .034)), 0)])
    e = .008
    M = X.cushion(o, .018, SIDE, *sorted((0, -s * .034)), (e, 0) if s < 0 else (0, e), pick(6, 2, 1), pick(4, 1, 1))
    c = X.Curve(o, .018, SIDE, *sorted((0, -s * .034)), (e, 0) if s < 0 else (0, e))
    xa, xb = L * .06, L * .5 - .11
    za, zb = -H * .80, -H * .16
    M = M - prism(cross(P.rect(xa, xb, za, zb, .02, pick(4, 2, 1))), SIDE, -.2, .2)
    out = P.slats("LOUVRE", xa - .001, xb + .001, za - .001, zb + .001, round(H * .64 / .055), 0, s, .034)
    if K.close():
        for z in (-H * .30, -H * .90):
            M = M - prism(cross(P.rect(-L * .5 + .09, L * .02, z, z + .007, .002, 1)), SIDE, *sorted((-s * .0025, s * .1)))
    out.append(X.true(solid("HOOD FLAP", "body", M, 32), c))
    I = cross(P.rect(x0 + .035, x1 - .035, -H + .04, -.04, .015)) - cross(P.rect(xa - .014, xb + .014, za - .014, zb + .014, .02))
    out.append(solid("HOOD LINING", "seal", prism(I, SIDE, *sorted((-s * .042, -s * .032))), 40))
    out += letters(f"FR {v.part}", min(.17, .22 * H), (-L * .23, s * .0008, -H * .55), (0, s, 0))
    for x in (-L * .36, L * .36):
        out += [tube("HOOD HINGE", "blackpaint", [(x - .05, s * .004, .0), (x + .05, s * .004, .0)], .010, pick(10, 6, 4)), P.box("HOOD HINGE", "blackpaint", x - .045, x + .045, *sorted((0, s * .005)), -.045, -.004, 0)]
        out += P.handle(x, 0, -H + .075, s, .10, .060)
    y = -s * .075
    out += [X.slab("SPRING EYE", "zinc", P.rect(v.sizes[0] - .02, v.sizes[0] + .02, v.sizes[1] - .018, v.sizes[1] + .02, .008, pick(3, 1, 1)), SIDE, *sorted((y + s * .012, y + s * .017)), 0), P.box("SPRING EYE", "zinc", v.sizes[0] - .02, v.sizes[0] + .02, *sorted((y + s * .012, -s * .030)), v.sizes[1] + .016, v.sizes[1] + .020, 0)]
    return Model(X.flat(out))


@drawn
def diesel(v):
    a, n = At(v), dict(v.n)
    s, cyl = n["eng"], int(n["cyl"])
    L = P.engine_long(s, cyl)
    xe = a.hood[1] - .16 - .19 * s - .12 - L
    return Model(X.flat(P.engine(xe, 0, v.floor + .09 + .30 * s, s, cyl)) if X.near() else [])


@drawn
def beside(v):
    """The pumps on the engine's end, the cooler, the oil's tank with its filter, the battery."""
    if not X.near():
        return Model([])
    a, n = At(v), dict(v.n)
    s, cyl, zf = n["eng"], int(n["cyl"]), v.floor
    L = P.engine_long(s, cyl)
    xc = a.hood[1] - .16
    xe = xc - .19 * s - .12 - L
    zc = zf + .09 + .30 * s
    out = []
    x = xe - .09 * s
    for i, (r, d) in enumerate(((.17, .20), (.12, .18), (.085, .14))):
        out += [P.drum("HYDRAULIC PUMP", ("castiron", "greypaint", "castiron")[i], r * s, -d * s, .002, (x, 0, zc), (1, 0, 0), .010, pick(28, 10, 6))]
        if K.close():
            for q in BOTH:
                out += X.screw((x - d * s * .1, q * r * s * .8, zc + r * s * .4), (1, 0, 0), .014, washer=False)
        x -= d * s
    x0 = a.hood[0] + .08
    out += P.cooler(xc, 0, zf + .03, min(zc + .70 * s, v.deck - .20), min(a.w - .10, .46 * s + .10), .09)
    # ---- the oil's tank: a welded box across behind the pumps on the right, its filter on top, a glass to see the level
    xt = min(x - .05, xe - .10)
    yt = -(a.yc + a.rc * .62 + .05)
    if xt - x0 > .16:
        zt = min(zf + .62, v.deck - .30)
        out += [P.box("OIL TANK", "greypaint", x0, xt, -a.w + .09, yt, zf - .001, zt, .012), P.drum("OIL FILTER", "blackpaint", .062, 0, .085, ((x0 + xt) / 2, (yt - a.w + .09) / 2, zt - .002), (0, 0, 1), .008, pick(26, 9, 5)), *few(P.box("LEVEL GLASS", "reflex_amber", xt - .002, xt + .004, yt - .10, yt - .08, zf + .30, zf + .45, 0))]
        out += P.battery((x0 + xt) / 2, -yt + .13, zf, 1.0) if a.w + yt > .26 and xt - x0 > .30 else []
    yr = .24 * s
    for q in BOTH:
        out.append(P.box("ENGINE BED", "blackpaint", xe - .30 * s, xc - .01, q * yr - .03, q * yr + .03, zf - .002, zf + .06, 0))
        for x_ in (xe + .82 * L, xe + .08):
            out += [P.drum("RUBBER MOUNT", "rubber", .030, .058, .088, (x_, q * yr, zf), (0, 0, 1), .004, pick(16, 6, 4)), X.slab("ENGINE FOOT", "blackpaint", [(q * (yr + .03), zf + .086), (q * (yr + .03), zf + .098), (q * .13 * s, zc - .02 * s), (q * .13 * s, zc - .12 * s), (q * (yr - .03), zf + .086)], FRONT, x_ - .035, x_ + .035, 0)]
    zt = min(zc + .62 * s, v.deck - .16 - .10 * s)
    out += [P.drum("AIR FILTER", "plastic", .10 * s, 0, .36 * s, (xe - .42 * s, -.18 * s, zt), (1, 0, 0), .012, pick(28, 10, 6)), P.box("FILTER BRACKET", "blackpaint", xe - .28 * s, xe - .20 * s, -.22 * s, -.14 * s, zc + .16 * s, zt - .09 * s, 0),
            tube("AIR PIPE", "hose", K.through([(xe - .07 * s, -.18 * s, zt), (xe + .06 * s, -.16 * s, zt), (xe + .26 * L, .10 * s, zc + .49 * s), (xe + .42 * L + .11 * s, .19 * s, zc + .43 * s)], pick(.02, .055, .3)), .036 * s, pick(14, 6, 4)), P.box("FILTER BRACKET", "blackpaint", xe - .30 * s, xe + .04 * s, -.20 * s, -.12 * s, zc + .10 * s, zc + .17 * s, 0)]
    return Model(X.flat(out))


def rig(v, base) -> Rig:
    a = At(v)
    fa, fb, za, zb = flap_at(v)
    xm, w = (fa + fb) / 2, a.w
    hi = (.30 * (fb - fa), -.36 * (zb - za))
    nodes, puts, rams = [], [], []
    H = zb - za
    for s, t in ((1, "left"), (-1, "right")):
        nodes.append(Node(f"hood_{t}", f"Hood's flap, {t}", base, (xm, s * w, zb), "x", lambda p, at, k=s, m="hood_" + t: k * p[m]))
        puts.append(Put("pump_flap", {"long": round(fb - fa, 3), "high": round(H, 3), "side": s, "part": int(dict(v.n)["mark"]), "sizes": (round(hi[0], 3), round(hi[1], 3))}, f"hood_{t}", (xm, s * w, zb)))
        ys = s * (w - .075)
        # the spring stands on the hood's lower edge inside, its head goes up with the flap
        rams.append(Ram(f"spring_{t}", f"Gas spring, {t}", (base, (xm + hi[0], ys, zb - .98 * H + .06)), (f"hood_{t}", (xm + hi[0], ys, zb + hi[1])), .011, (1.0, 0.0, 0.0)))
    X0, X1, Y = a.out
    nodes += [Node("grille", "Hopper's grille", base, (X1 + .010, 0.0, a.top + .002), "y", lambda p, at: -p["grille"]), Node("agitator", "Agitator", base, a.agit, "y", lambda p, at: p["agitator"]),
              Node("s_pipe", "S-pipe", base, (a.x0 + .02, 0.0, a.zp), "x", lambda p, at, q=math.degrees(math.atan2(a.yc, a.zc - a.zp + 1e-6)): -q * (1 - p["s_pipe"]))]
    yw = a.half + (Y - a.half) * max(0.0, (a.agit[2] - a.zp - .24 * a.k) / (.86 * a.k - .33 * a.k - .13 * a.k - .24 * a.k)) - .008
    puts += [Put("pump_grille", {"long": round(X1 - X0 + .010, 3), "wide": round(2 * Y + .03, 3)}, "grille", (X1 + .010, 0.0, a.top + .002)), Put("pump_agitator", {"wide": round(2 * yw - .01, 3), "high": a.k}, "agitator", a.agit),
             Put("s_pipe", {"long": round(a.x1 - a.x0 - .05, 3), "wide": round(a.yc, 3), "high": round(a.zc - a.zp, 3), "r": round(a.pipe * 1.25, 4), "bore": round(a.rc * .98, 4)}, "s_pipe", (a.x0 + .02, 0.0, a.zp)),
             Put("pump_hopper", {**{k: getattr(v, k) for k in ("rear", "nose", "under", "floor", "deck", "width", "n")}}, base, kind="weight"), Put("pump_rest", {k: getattr(v, k) for k in ASKS}, base, kind="weight")]
    if v.fill == "full":
        x, y, at = filled(a)
        puts.append(Put("pump_fill", {"long": round(x, 3), "wide": round(y, 3)}, base, at, "thing"))
    return Rig(MOVES, nodes, puts, rams, marks=[("body", (a.hood[0] + .55 * (a.hood[1] - a.hood[0]), 0, v.top)), ("hood_left", (xm, w, za)), ("hood_right", (xm, -w, za)), ("grille", (X0, 0.0, a.top + .03))])


# --------------------------------------------------------------------------------------------- the feet
def feet(v, base) -> Rig:
    y = v.width / 2 + .052
    nodes, puts, marks = [], [], []
    zb = v.under - .02
    for e, (x0, x1) in zip(("front", "rear"), v.legs):
        x = (x0 + x1) / 2
        for s, t in ((1, "left"), (-1, "right")):
            i = f"foot_{e[0]}{t[0]}"
            nodes.append(Node(i, f"Foot, {e} {t}", base, (x, s * y, FOOT), "slide", lambda p, at: -p["feet_down"], (0.0, 0.0, 1.0)))
            puts += [Put("pump_sleeve", {"high": round(zb - FOOT, 3), "long": round(y - min(.42, .36 * v.width), 3)}, base, (x, s * y, zb), "leg", (1, s)), Put("pump_foot", {"high": round(zb - FOOT, 3)}, i, (x, s * y, FOOT), "leg", (1, s))]
            marks.append((i, (x, s * (y + .10), FOOT)))
    return Rig(FEET, nodes, puts, marks=marks)


@drawn
def sleeve(v):
    """The left foot's square sleeve, upright, with its console to the chassis; the crank's box on top."""
    r, up, dn = .042, .40, min(.10, v.high - .05)
    o = P.rect(-r, r, -r, r, .008, pick(3, 1, 1))
    out = [solid("FOOT SLEEVE", "chassis", prism(cross(o) - cross(P.rect(-r + .006, r - .006, -r + .006, r - .006, .004, 1)), TOP, -dn, up), 32) if X.near() else P.box("FOOT SLEEVE", "chassis", -r, r, -r, r, -dn, up, 0)]
    out.append(P.box("FOOT BRACKET", "chassis", -.055, .055, -v.long, -r + .002, -.095, -.010, pick(.004, 0, 0)))
    if X.near():
        out += [P.box("CRANK HEAD", "castiron", -r - .006, r + .006, -r - .006, r + .006, up - .006, up + .05, pick(.010, 0, 0)), P.drum("CRANK", "zinc", .012, 0, .035, (0, r + .004, up + .022), (0, 1, 0), .001, pick(12, 6, 4)), tube("CRANK", "zinc", bent([(0, r + .036, up + .022), (.15, r + .036, up + .022), (.15, r + .12, up + .022)], .02, pick(6, 5, 1)), .008, pick(10, 5, 4)), P.drum("CRANK GRIP", "plastic", .016, r + .05, r + .15, (.15, 0, up + .022), (0, 1, 0), .004, pick(14, 6, 4))]
        out += few(P.box("REFLECTOR STRIP", "reflex_amber", -.028, .028, r - .001, r + .002, .10, .26, 0))
    return Model(X.flat(out))


@drawn
def foot(v):
    r = .0345
    return Model([P.box("STABILISER FOOT", "zinc", -r, r, -r, r, .03, v.high + .24, pick(.005, 0, 0)), P.spun("STABILISER FOOT", "castiron", [(0, 0), (.115, 0), (.115, .008), (.065, .020), (.045, .040), (0, .044)], (0, 0, 0), (0, 0, 1), pick(32, 11, 6))])


FILL = (Field("fill", "Concrete in the hopper", (Option("none", "Empty", 2), Option("full", "Filled", 2))),)
MODULES = (
    Body("pump_body", "Hood, cylinders, water box", body, asks=ASKS + ("top",)), Drive("pump_diesel", "Diesel", diesel, asks=ASKS),
    Extra("pump_parts", "Hopper and hood flaps", None, asks=ASKS + ("top",), rig=rig, moves=MOVES, fields=FILL), Legs("pump_feet", "Four feet on cranks", None, asks=("legs", "leg_z", "width", "under"), rig=feet, moves=FEET),
    Shape("pump_hopper", "Hopper and outlet", hopper, asks=("rear", "nose", "under", "floor", "deck", "width", "n")), Shape("pump_grille", "Hopper's grille", grille, asks=("long", "wide")), Shape("pump_agitator", "Agitator", agitator, asks=("wide", "high")),
    Shape("pump_fill", "Concrete", fill, asks=("long", "wide")), Shape("s_pipe", "S-pipe", s_pipe, asks=("long", "wide", "high", "r", "bore")), Shape("pump_flap", "Hood's flap", flap, asks=("long", "high", "side", "part", "sizes")), Shape("pump_rest", "Pumps, cooler, tank", beside, asks=ASKS),
    Shape("pump_sleeve", "Foot's sleeve", sleeve, asks=("high", "long")), Shape("pump_foot", "Foot", foot, asks=("high",)))
