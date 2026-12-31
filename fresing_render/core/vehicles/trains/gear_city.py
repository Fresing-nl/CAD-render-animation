"""Bogies of metro trains and trams (task 0905d2): the metro's is ``gear_coach``'s with a beam for the third rail's shoe; the low ones lie flat between and beside small wheels – a side beam at
the axle's height, rubber springs in a V at every axle box, a magnet brake over each rail, on a tram the motors along the outside. x forward, z from the rail, its middle at x = 0.
Sizes and links: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rbox, revolve, rounded, tube
from ..train_frame import Field, Gear, Option
from ..trains_plain.gear import ASKS, NARROW, WIDE, YES, moved, two
from . import _gear_pit
from ._look import LIMITS, Look, drawn
from .gear_coach import corners, draw, driven
from .gear_loco import spring

B = "bogiegrey"
SHOES = Field("shoes", "Shoes for the third rail", (Option("yes", "Yes"), Option("no", "No, a wire above")))


def shoes(s, v, y, X, r, out=1.42):
    """A beam that insulates, between the axle boxes on each side; on it an arm with the shoe that slides on the third rail, its cable, a fuse box."""
    if getattr(v, "shoes", "no") != "yes" or not v.near:
        return
    n, o = v.pick(3, 1, 0), y + .20
    s.both(M.slab("SHOE BEAM", "castiron", rounded([(-X + .22, .235), (X - .22, .235), (X - .22, .355), (-X + .22, .355)], .02, n), SIDE, o - .035, o + .035, v.pick(.005, 0, 0), seg=1))
    for k in (1, -1):
        x = k * (X - .34)
        s.both(M.slab("SHOE BEAM HOLDER", B, rounded([(x - .05, .25), (x + .05, .25), (x + .05, r + .10), (x - .05, r + .10)], .01, 1), SIDE, y + .06, o - .03, .003, seg=1))
    s.both(M.slab("SHOE HOLDER", "castiron", rounded([(-.13, .215), (.13, .215), (.13, .375), (-.13, .375)], .02, n), SIDE, o + .035, o + .065, v.pick(.004, 0, 0), seg=1),
           M.slab("SHOE ARM", "castiron", rounded([(o + .06, .30), (o + .10, .325), (out - .08, .205), (out - .02, .150), (out - .06, .135), (o + .10, .255), (o + .06, .245)], .02, n), FRONT, -.050, .050, v.pick(.006, 0, 0), seg=1),
           M.slab("SHOE", "worn", rounded([(-.15, .150), (-.11, .118), (.11, .118), (.15, .150), (.15, .165), (-.15, .165)], .01, n), SIDE, out - .10, out + .01, v.pick(.004, 0, 0), seg=1),
           rbox("FUSE BOX", "blackpaint", (.22, .10, .13), (.42, o + .085, .30), .015, v.pick(2, 1, 0)))
    s.both(M.hose([(.05, o + .10, .28), (.14, o + .16, .30), (.24, o + .14, .33), (.32, o + .09, .31)], .013))


def damper(s, x, y, z0, z1, r=.034, both=True):
    """A shock absorber standing upright: its tube, the rod, an eye at each end."""
    m = z0 + (z1 - z0) * .60
    p = [tube("DAMPER", "greypaint", [(x, y, z0), (x, y, m)], r, 16), tube("DAMPER", "greypaint", [(x, y, m - .10), (x, y, m + .10)], r * 1.22, 16), tube("DAMPER ROD", "zinc", [(x, y, m), (x, y, z1)], r * .45, 9),
         *[revolve("DAMPER EYE", "castiron", [(0, -.030), (r * .95, -.030), (r * .95, .030), (0, .030)], 14, "y").moved(t=(x, y, z)) for z in (z0, z1)]]
    (s.both if both else s.put)(*p)


def label(s, x, y, z, wide=.10, tall=.055, mat="plate_white"):
    """A small plate on a side beam, with its lines."""
    s.both(rbox("BOGIE PLATE", mat, (wide, .004, tall), (x, y, z), .001, 0), *[rbox("BOGIE PLATE TEXT", "dark", (wide * w, .002, tall * .10), (x - wide * (.40 - w / 2), y + .0025, z + tall * d), 0, 0) for w, d in ((.7, .24), (.5, .0), (.62, -.24))])


def extras(s, v, y, X, r, top):
    """What a metro's bogie carries besides: a damper by the spring, a box with the sensors' cables, a sand pipe, small plates, a yellow lever that shuts the brake off."""
    if not v.close:
        return
    damper(s, .36, y + .135, r - .02, min(top + .02, r + .50))
    s.both(rbox("SENSOR BOX", "greypaint", (.24, .09, .17), (-.40, y + .125, r + .20), .012, 2), rbox("SENSOR BOX LID", "greypaint", (.20, .012, .13), (-.40, y + .174, r + .20), .004, 1))
    label(s, -.40, y + .183, r + .20, .09, .05)
    label(s, X - .30, y + .078, r + .07, .11, .05)
    for k in (1, -1):
        s.both(M.hose([(-.40 + k * .06, y + .13, r + .10), (-.40 + k * .16, y + .15, r - .02), (k * X * .62 - .1, y + .11, r + .03), (k * (X - .06), y + .13, r + .06)], .011))
    s.both(rbox("BRAKE LEVER", "tap_yellow", (.030, .016, .16), (.13, y + .115, r + .02), .006, 1), M.bolt((.13, y + .125, r + .08), (0, 1, 0), .014))
    f = X + r + .05
    if f < v.gear_half:
        s.both(tube("SAND PIPE", "rubber", [(f - .04, y - .10, r + .16), (f - .02, .80, r - .05), (f - .05, .7175, .07)], .020, 10, spline=4))


@drawn
def metro(v):
    if v.full:
        return _gear_pit.metro(v, v.shoes == "yes")

    def more(s, v, y, X, r, top):
        shoes(s, v, y, X, r)
        extras(s, v, y, X, r, top)
    return draw(v, more)


def city(s, v, q, tram, y, X, r, top, rail):
    """On the low bogies: half guards over the wheels, a damper, cables to the brakes, small plates, stops of rubber; on the old one hubs with six sides and a red mark."""
    if not v.near:
        return
    a = [np.radians(t) for t in np.linspace(35, 168, v.pick(15, 7, 3))]
    if tram:                                                                             # a guard over the outer half of each wheel
        g = [(X + (r + .035) * np.cos(t), r + (r + .035) * np.sin(t)) for t in a] + [(X + (r + .047) * np.cos(t), r + (r + .047) * np.sin(t)) for t in a[::-1]]
        q.append(M.slab("WHEEL GUARD", "blackpaint", g, SIDE, rail - .085, rail + .085, 0))
        if v.close:
            q.append(revolve("RUBBER STOP", "rubber", [(0, .095), (.030, .090), (.052, .030), (.060, .0), (0, 0)], 18, "z").moved(t=(X - .26, y, r + .12)))
    if not v.close:
        return
    damper(s, .27 if tram else .34, y + .10, r - .04, top)
    label(s, X * .52, y + .070, r - .02, .10, .05)
    label(s, -X * .60, y + .070, r - .02, .07, .05, "tap_yellow")
    for k in (1, -1):
        s.both(M.hose([(k * .10, y + .07, r + .05), (k * .22, y + .11, r + .10), (k * X * .62, y + .10, r + .015), (k * (X - .16), y + .10, r + .10), (k * (X - .06), y + .125, r + .04)], .010),
               M.hose([(k * .06, y - .05, r + .04), (k * .20, rail + .10, r + .06), (k * .30, rail + .05, .20)], .011))
    if not tram:                                                                         # the hub: six sides, bolts, a red mark
        o = y + .118
        q.append(M.slab("HUB", "castiron", [(X + .075 * np.cos(t), r + .075 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 7)[:-1]], SIDE, o, o + .045, .006, seg=1))
        q.append(rbox("HUB MARK", "tap_red", (.012, .003, .05), (X, o + .047, r + .045), 0, 0))


def low(tram, springs="rubber"):
    @drawn
    def make(v):
        if v.full:
            return _gear_pit.tram(v) if tram else _gear_pit.small(v, springs == "coil", getattr(v, "shoes", "no") == "yes")
        s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
        g = (v.gauge - 1.435) / 2
        inner = springs == "coil"                                                       # the old one: its frame between the wheels, they stand free outside
        y, rail, n, q = (.955 if not inner else .515) + g, .7175 + g, v.pick(4, 2, 1), []
        end = X + .24
        half = [(0, r - .13), (X * .55, r - .13), (X - .20, r - .02), (end, r - .02), (end, r + .11), (X - .12, r + .15), (X * .5, r + .06), (0, r + .06)]
        full = [*half[1:-1], *((-a, b) for a, b in half[1:-1][::-1])]
        if not v.near:
            s.both(M.slab("BOGIE SIDE", B, np.array(full), SIDE, y - .06, y + .06, 0))
            s.box("BOGIE MIDDLE", "chassis", (-.40, .40), (-y, y), (r - .12, r - .02), 0, 0)
            s.box("BOGIE SPRING", "black", (-.13, .13), (y - .13, y + .10), (r + .05, top), 0, 0, both=True)
            for k in (1, -1):
                s.boxes.append(((2 * end, .2, r), (0, k * y, .5 * r + .12)))
            return s.ready()
        o = rounded(full, .06, n)
        s.both(M.slab("BOGIE SIDE", B, o, SIDE, y - .060, y + .060, v.pick(.012, .006, 0)))
        if v.close:
            s.both(M.slab("BOGIE FLANGE", B, M.grown(o, .010), SIDE, y + .046, y + .068, .003, holes=[M.grown(o, -.020)], seg=1))
        # ---- at each axle: the box between two rubber springs in a V, its cover, a stop over it
        a = y + .075
        q.append(M.turned("AXLE COVER", "castiron", [(0, a + .045), (.045, a + .045), (.055, a + .038), (.060, a + .012), (.098, a + .010), (.108, a), (.112, a - .10), (0, a - .10)], v.pick(28, 14, 6)).moved(t=(X, 0, r)))
        if v.close:
            q += [p.moved(t=(X, 0, r)) for p in M.around([p.moved(t=(.078, a + .010, 0)) for p in M.bolt((0, 0, 0), (0, 1, 0), .012, washer=False)], 6)]
        if springs == "rubber":
            for k in (1, -1):
                for i in range(v.pick(4, 2, 1)):                                          # sheets of steel and rubber in turn, leaning to the axle
                    d = .115 + .026 * i
                    q.append(M.slab("RUBBER SPRING", ("rubber", "chassis")[i % 2], [(X + k * d, r - .09), (X + k * (d + .022), r - .09), (X + k * (d + .060), r + .12), (X + k * (d + .038), r + .12)][::k], SIDE, y - .075, y + .078, 0))
        else:
            q += spring("AXLE SPRING", (X, y), .078, .014, r + .115, r + .270, 3.0)
            q.append(revolve("SPRING POT", B, [(0, r + .290), (.060, r + .290), (.090, r + .278), (.094, r + .255), (0, r + .255)], v.pick(24, 12, 6), "z").moved(t=(X, y, 0)))
        # ---- before the wheel a guard and a sand pipe; between the wheels the magnet brake on its springs
        f = X + r + .045
        if f + .03 < v.gear_half:
            q.append(M.slab("RAIL GUARD", B, rounded([(f - .015, .09), (f + .020, .09), (f + .020, r + .06), (X + .20, r + .10), (X + .20, r + .02), (f - .015, r)], .012, 2), SIDE, rail + .10, rail + .16, .003, seg=1))
            q.append(tube("SAND PIPE", "galv", [(f - .03, y - .02, r + .10), (f - .02, rail + .06, r - .05), (f - .05, rail, .07)], .016, v.pick(8, 5, 4), spline=v.pick(3, 0, 0)))
        city(s, v, q, tram, y, X, r, top, rail)
        corners(s, q)
        m = X - r - .07
        if m > .2:
            s.both(M.slab("MAGNET BRAKE", "blackpaint", rounded([(-m, .105), (m, .105), (m, .165), (m - .06, .215), (-m + .06, .215), (-m, .165)], .012, 2), SIDE, rail - .045, rail + .045, .004, seg=1),
                   M.slab("MAGNET SHOE", "worn", [(-m + .02, .075), (m - .02, .075), (m, .105), (-m, .105)], SIDE, rail - .032, rail + .032, 0))
            for x in (-m * .62, m * .62):
                s.both(*[p.moved(t=(x, rail, 0)) for p in spring("MAGNET SPRING", (0, 0), .030, .006, .215, r + .02, 4.0)], rbox("MAGNET HANGER", B, (.08, abs(y - rail), .03), (x, (y + rail) / 2, r + .03), .004, 0))
        # ---- two low beams across, the springs under the car
        for k in (1, -1):
            x = k * min(.42, X * .45)
            s.put(M.slab("BOGIE MIDDLE", B, rounded([(x - .07, r - .16), (x + .07, r - .16), (x + .07, r - .03), (x - .07, r - .03)], .02, n), SIDE, -y + .05, y - .05, .005, seg=1))
        z = r + .06
        if top - z > .05:
            h = top - z
            for x in (.11, -.11) if tram else (0,):
                R = .098 if tram else .20
                s.both(revolve("LAYER SPRING", "rubber", [(0, z), (R, z), *[(R + (.012 if i % 2 else 0), z + h * (i + .5) / 8) for i in range(v.pick(8, 0, 0))], (R, top - .012), (0, top - .012)], v.pick(26, 12, 6), "z").moved(t=(x, y, 0)),
                       revolve("SPRING PLATE", "chassis", [(0, top - .014), (R + .02, top - .014), (R + .02, top), (0, top)], v.pick(26, 12, 6), "z").moved(t=(x, y, 0)))
        s.put(M.slab("PULL ROD", "castiron", rounded([(-.40, -.045), (.40, -.045), (.40, .045), (-.40, .045)], .04, n), TOP, r - .02, r + .02, .005, seg=1))
        # ---- its motors
        if driven(v):
            for k in (1, -1):
                if tram:                                                                 # along the outside, a gear case at the axle
                    at = (k * X * .56, k * (y + .015), r + .20)
                    s.put(M.turned("MOTOR", "chassis", [(0, -.24), (.105, -.24), (.122, -.22), (.122, .20), (.105, .22), (0, .22)], v.pick(26, 12, 6)).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), at))
                    if v.near:
                        for d in np.linspace(-.17, .15, v.pick(8, 4, 1)):
                            s.put(tube("MOTOR RIB", "chassis", [(at[0] + d, at[1] + .124 * np.cos(t), at[2] + .124 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, v.pick(21, 11, 6))[:-1]], .006, 4, closed=True))
                    s.put(M.slab("GEAR CASE", "castiron", rounded([(k * (X - .20), r + .08), (k * (X - .02), r + .05), (k * (X + .13), r + .14), (k * (X + .10), r + .29), (k * (X - .20), r + .32)][::k], .05, n), SIDE, k * (y + .015) - .10, k * (y + .015) + .10, .010, seg=1))
                else:
                    x = k * X * .50
                    s.put(M.turned("MOTOR", "chassis", [(0, -.34), (.17, -.34), (.19, -.31), (.19, .31), (.17, .34), (0, .34)], v.pick(26, 12, 6)).moved(t=(x, 0, r)),
                          M.slab("GEAR CASE", "chassis", rounded([(k * X * .38, .24), (k * X, .17), (k * (X + .17), .28), (k * (X + .17), r + .10), (k * X, r + .17), (k * X * .42, r + .17)][::k], .06, n), SIDE, -.40, -.18, .008, seg=1))
        d = .30 if not tram else y + .165                                                 # else discs on the axles; a low floor leaves no room there: outside the frame
        for yy in (d, -d) if not driven(v) else ():
            e = 1.0 if not tram else .5
            for x in (X, -X):
                s.put(M._revolved("AXLE DISC", "discrust", [(.08, yy - .03 * e), (r * .70, yy - .045 * e), (r * .70, yy + .045 * e), (.08, yy + .03 * e)], v.pick(36, 18, 8), 34).moved(t=(x, 0, r)))
        s.both(tube("BRAKE PIPE", "galv", [(-X * .9, y + .066, r + .10), (-X * .5, y + .066, r + .02), (X * .5, y + .066, r + .02), (X * .9, y + .066, r + .10)], .007, v.pick(8, 5, 3)))
        if not tram:
            shoes(s, v, y - .02, X, r, 1.30)
        return s.ready()
    return make


def one(id_, label, make, kinds, weight, base, wheel, half, high, load, speed, mass, bend, fields=(YES,), **kw):
    return Gear(id_, label, make, version=2, weight=weight, kinds=kinds, axles=two(base), wheel=lambda v: wheel, half=lambda v: half, high=high, load=load, speed=speed, mass=mass, bend=bend, driven=moved,
                fields=fields, asks=(*ASKS, "gear_half"), full=True, **kw)


TRACKS = dict(gauges=(*NARROW, *WIDE))
MODULES = (one("metro", "Bogie, metro", metro, ("rail_metro",), 5, 2.08, .42, 1.5, .88, 15, 100, 5.4, 60, (YES, SHOES)),
           one("metro_low", "Bogie, metro, small wheels", low(False), ("rail_metro",), 1, 2.05, .37, 1.45, .56, 13, 90, 4.6, 60, (YES, SHOES)),
           one("tram", "Bogie, tram", low(True), ("rail_tram",), 5, 1.85, .30, 1.25, .60, 12, 80, 3.6, 18, **TRACKS),
           one("old_tram", "Bogie, old tram", low(False, "coil"), ("rail_tram",), 1, 1.80, .33, 1.30, .66, 9, 70, 3.0, 15, **TRACKS))
