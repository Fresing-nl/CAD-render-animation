"""Bogies of metro trains and trams (task 0905d2): the metro's is ``gear_coach``'s with a beam for the third rail's shoe; the low ones lie flat between and beside small wheels – a side beam at
the axle's height, rubber springs in a V at every axle box, a magnet brake over each rail, on a tram the motors along the outside. x forward, z from the rail, its middle at x = 0.
Sizes and links: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rbox, revolve, rounded, tube
from ..train_frame import Field, Gear, Option
from ..trains_plain.gear import ASKS, NARROW, WIDE, YES, moved, two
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
    s.both(M.slab("SHOE BEAM", "rail_wood", rounded([(-X + .22, .235), (X - .22, .235), (X - .22, .355), (-X + .22, .355)], .02, n), SIDE, o - .035, o + .035, v.pick(.005, 0, 0), seg=1))
    for k in (1, -1):
        x = k * (X - .34)
        s.both(M.slab("SHOE BEAM HOLDER", B, rounded([(x - .05, .25), (x + .05, .25), (x + .05, r + .10), (x - .05, r + .10)], .01, 1), SIDE, y + .06, o - .03, .003, seg=1))
    s.both(M.slab("SHOE HOLDER", "castiron", rounded([(-.13, .215), (.13, .215), (.13, .375), (-.13, .375)], .02, n), SIDE, o + .035, o + .065, v.pick(.004, 0, 0), seg=1),
           M.slab("SHOE ARM", "castiron", rounded([(o + .06, .30), (o + .10, .325), (out - .08, .205), (out - .02, .150), (out - .06, .135), (o + .10, .255), (o + .06, .245)], .02, n), FRONT, -.050, .050, v.pick(.006, 0, 0), seg=1),
           M.slab("SHOE", "worn", rounded([(-.15, .150), (-.11, .118), (.11, .118), (.15, .150), (.15, .165), (-.15, .165)], .01, n), SIDE, out - .10, out + .01, v.pick(.004, 0, 0), seg=1),
           rbox("FUSE BOX", "blackpaint", (.22, .10, .13), (.42, o + .085, .30), .015, v.pick(2, 1, 0)))
    s.both(M.hose([(.05, o + .10, .28), (.14, o + .16, .30), (.24, o + .14, .33), (.32, o + .09, .31)], .013))


@drawn
def metro(v):
    return draw(v, lambda s, v, y, X, r, top: shoes(s, v, y, X, r))


def low(tram, springs="rubber"):
    @drawn
    def make(v):
        s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
        g = (v.gauge - 1.435) / 2
        y, rail, n, q = .955 + g, .7175 + g, v.pick(4, 2, 1), []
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
        corners(s, q)
        m = X - r - .07
        if m > .2:
            s.both(M.slab("MAGNET BRAKE", "blackpaint", rounded([(-m, .105), (m, .105), (m, .165), (m - .06, .215), (-m + .06, .215), (-m, .165)], .012, 2), SIDE, rail - .045, rail + .045, .004, seg=1),
                   M.slab("MAGNET SHOE", "worn", [(-m + .02, .075), (m - .02, .075), (m, .105), (-m, .105)], SIDE, rail - .032, rail + .032, 0))
            for x in (-m * .62, m * .62):
                s.both(*[p.moved(t=(x, rail, 0)) for p in spring("MAGNET SPRING", (0, 0), .030, .006, .215, r + .02, 4.0)], rbox("MAGNET HANGER", B, (.08, y - rail, .03), (x, (y + rail) / 2, r + .03), .004, 0))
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
        for yy in (.30, -.30) if not driven(v) else ():                                   # else discs on the axles
            for x in (X, -X):
                s.put(M._revolved("AXLE DISC", "discrust", [(.08, yy - .03), (r * .70, yy - .045), (r * .70, yy + .045), (.08, yy + .03)], v.pick(36, 18, 8), 34).moved(t=(x, 0, r)))
        s.both(tube("BRAKE PIPE", "galv", [(-X * .9, y + .066, r + .10), (-X * .5, y + .066, r + .02), (X * .5, y + .066, r + .02), (X * .9, y + .066, r + .10)], .007, v.pick(8, 5, 3)))
        if not tram:
            shoes(s, v, y - .02, X, r, 1.30)
        return s.ready()
    return make


def one(id_, label, make, kinds, weight, base, wheel, half, high, load, speed, mass, bend, fields=(YES,), **kw):
    return Gear(id_, label, make, version=2, weight=weight, kinds=kinds, axles=two(base), wheel=lambda v: wheel, half=lambda v: half, high=high, load=load, speed=speed, mass=mass, bend=bend, driven=moved,
                fields=fields, asks=(*ASKS, "gear_half"), **kw)


TRACKS = dict(gauges=(*NARROW, *WIDE))
MODULES = (one("metro", "Bogie, metro", metro, ("rail_metro",), 5, 2.08, .42, 1.5, .88, 15, 100, 5.4, 60, (YES, SHOES)),
           one("metro_low", "Bogie, metro, small wheels", low(False), ("rail_metro",), 1, 2.05, .37, 1.45, .56, 13, 90, 4.6, 60, (YES, SHOES)),
           one("tram", "Bogie, tram", low(True), ("rail_tram",), 5, 1.85, .30, 1.25, .60, 12, 80, 3.6, 18, **TRACKS),
           one("old_tram", "Bogie, old tram", low(False, "coil"), ("rail_tram",), 1, 1.80, .33, 1.30, .66, 9, 70, 3.0, 15, **TRACKS))
