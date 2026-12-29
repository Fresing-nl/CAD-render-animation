"""What track machines run on (task 0907b): the goods bogie with a hydraulic motor on one axle, one axle in guides under a leaf spring, a bogie of four axles for the crane.
x forward, z from the rail, the pivot at x = 0."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Gear
from . import gear_goods
from ._look import LIMITS, drawn
from ._works import Works
from .gear_loco import spring

B = "chassis"


@drawn
def driven(v):
    """The goods bogie; between its axles a motor on its gear case, two hoses to the machine, a sand box over each wheel, a ladder's worth of pipes less."""
    m = gear_goods.bogie(v)
    if not v.near:
        return m
    s, X, r = Works(v, LIMITS["bogie"]), v.axles_x[0], v.wheel_r
    s.out, s.boxes = list(m.parts), list(m.boxes)
    n = v.pick(22, 12, 6)
    s.put(revolve("AXLE GEAR", "bogiegrey", [(0, -.17), (.15, -.17), (.19, -.14), (.19, .14), (.15, .17), (0, .17)], n, "y").moved(t=(X, -.18, r)),
          tube("AXLE MOTOR", "bogiegrey", [(X - .16, -.18, r + .03), (X - .52, -.18, r + .05)], .095, n), tube("AXLE MOTOR", "castiron", [(X - .50, -.18, r + .05), (X - .60, -.18, r + .05)], .070, n))
    for q in (-.05, .05):
        s.put(M.hose([(X - .56, -.18 + q, r + .13), (X - .60, -.16 + q, r + .26), (X - .50, -.10 + q, .86), (X - .42, -.10 + q, .93)], .016, ends=v.close))
    for k in (1, -1):                                              # sand before the driven wheels
        s.both(tube("SAND PIPE", "black", [(X + k * .56, .80, .80), (X + k * .57, .79, .40), (X + k * .53, .765, .09)], .017, v.pick(8, 5, 3), spline=2))
    return s.ready()


@drawn
def single(v):
    """One axle: guides that hang from the frame, a leaf spring over the box in its shackles, brake blocks, a motor on the axle."""
    s, r = Works(v, LIMITS["bogie"]), v.wheel_r
    g = (v.gauge - 1.435) / 2
    y, top, n = 1.0 + g, v.gear_high, v.pick(24, 12, 6)
    s.boxes += [((1.2, .2, .4), (0, k * y, .65)) for k in (1, -1)]
    guide = [(-.60, top), (.60, top), (.60, top - .10), (.32, top - .22), (.25, r - .12), (.17, r - .12), (.17, r + .24), (-.17, r + .24), (-.17, r - .12), (-.25, r - .12), (-.32, top - .22), (-.60, top - .10)]
    s.slab("AXLE GUIDE", B, guide, SIDE, y - .016, y + .016, both=True)
    s.slab("GUIDE TIE", B, rect(-.27, r - .15, .27, r - .115, .004, 1), SIDE, y - .03, y + .03, both=True)
    s.both(M.slab("AXLE BOX", "castiron", rounded([(-.16, r - .11), (.16, r - .11), (.155, r + .13), (-.155, r + .13)], .035, v.pick(4, 2, 1)), SIDE, y - .09, y + .10, v.pick(.012, 0, 0)))
    if not v.near:
        s.box("SPRING", "castiron", (-.55, .55), (y + .02, y + .11), (r + .17, r + .27), 0, 0, both=True)
        return s.ready()
    s.both(M.turned("AXLE COVER", "castiron", [(0, y + .135), (.055, y + .135), (.07, y + .125), (.105, y + .12), (.11, y + .10), (0, y + .10)], n).moved(t=(0, 0, r)))
    # ---- the leaf spring: leaves that get shorter downwards, its buckle, the links at both ends
    for i in range(v.pick(7, 4, 1)):
        k = v.pick(1, 2, 7)
        half, z = .58 - .070 * i * k, r + .235 - .014 * i * k
        x = np.linspace(-half, half, v.pick(15, 7, 3))
        bow = lambda q: .10 * (q / .58) ** 2                                                                          # noqa: E731
        lo = [(a, z + bow(a)) for a in x]
        s.both(M.slab("LEAF SPRING", "castiron", [*lo, *((a, h + .0125 * min(k, 1.6)) for a, h in lo[::-1])], SIDE, y + .025, y + .115, 0))
    s.both(M.slab("SPRING BUCKLE", "castiron", rect(-.055, r + .12, .055, r + .275, .01, 2), SIDE, y + .012, y + .128, v.pick(.004, 0, 0)))
    for k in (1, -1):
        s.both(tube("SPRING LINK", "castiron", [(k * .58, y + .07, r + .33), (k * .66, y + .07, top - .02)], .018, v.pick(10, 6, 4)), M.slab("SPRING SHOE", B, [(k * .60, top - .10), (k * .72, top - .10), (k * .74, top), (k * .58, top)][::k], SIDE, y - .02, y + .14, v.pick(.004, 0, 0)))
        c = .755 + g
        s.both(M.slab("BRAKE BLOCK", "castiron", gear_goods.brake_arc(0, r, k), SIDE, c - .042, c + .042, 0),
               M.slab("BLOCK HOLDER", B, rounded([(k * (r + .062), r - .13), (k * (r + .11), r - .10), (k * (r + .12), r + .06), (k * (r + .055), r + .11)], .015, 2), SIDE, c - .03, c + .03, 0),
               tube("BRAKE HANGER", B, [(k * (r + .085), c + .045, r - .02), (k * (r + .06), c + .045, top)], .014, v.pick(8, 5, 3)))
        s.put(tube("BRAKE BAR", B, [(k * (r + .09), -c - .06, r - .04), (k * (r + .09), c + .06, r - .04)], .026, v.pick(10, 6, 4)))
    s.put(revolve("AXLE GEAR", "bogiegrey", [(0, -.17), (.15, -.17), (.19, -.14), (.19, .14), (.15, .17), (0, .17)], n, "y").moved(t=(0, -.18, r)), tube("AXLE MOTOR", "bogiegrey", [(-.16, -.18, r + .03), (-.52, -.18, r + .05)], .095, n))
    s.box("GUIDE BEAM", B, (-.60, .60), (y - .06, y + .06), (top - .03, top), .004, 1, both=True)
    return s.ready()


@drawn
def four(v):
    """Four axles close together: one deep side frame with a window over every box, springs between them, the ring's seat in its middle."""
    s, r, xs, top = Works(v, LIMITS["bogie"]), v.wheel_r, v.axles_x, v.gear_high
    g = (v.gauge - 1.435) / 2
    y, e = 1.02 + g, xs[0] + .50
    s.boxes += [((2 * e, .2, .5), (0, k * y, .60)) for k in (1, -1)]
    web = [(-e, .46), (-e + .10, .40)]
    for x in xs[::-1]:
        web += [(x - .19, .40), (x - .16, r + .12), (x + .16, r + .12), (x + .19, .40)]
    web += [(e - .10, .40), (e, .46), (e, top - .16), (e - .30, top - .06), (-e + .30, top - .06), (-e, top - .16)]
    s.slab("BOGIE SIDE", B, web, SIDE, y - .035, y + .035, .004, both=True)
    for x in xs:
        s.both(M.slab("AXLE BOX", "castiron", rounded([(x - .135, r - .10), (x + .135, r - .10), (x + .13, r + .11), (x - .13, r + .11)], .03, v.pick(4, 2, 1)), SIDE, y - .09, y + .085, v.pick(.010, 0, 0)))
    if not v.near:
        s.box("BOGIE MIDDLE", B, (-.5, .5), (-y, y), (.5, top - .04), 0, 0)
        return s.ready()
    s.slab("SIDE FLANGE", B, rect(-e + .30, y - .09, e - .30, y + .09, 0), TOP, top - .06, top - .045, 0, both=True)
    s.slab("SIDE COVER", "body", rounded([(-e + .38, top - .30), (e - .38, top - .30), (e - .42, top - .08), (-e + .42, top - .08)], .02, 2), SIDE, y + .035, y + .042, both=True)
    for x in xs:
        s.both(M.turned("AXLE COVER", "castiron", [(0, y + .112), (.050, y + .112), (.062, y + .104), (.095, y + .100), (.10, y + .085), (0, y + .085)], v.pick(24, 12, 6)).moved(t=(x, 0, r)))
        c = .755 + g
        for k in (1, -1) if v.close else (1,):
            s.both(M.slab("BRAKE BLOCK", "castiron", gear_goods.brake_arc(x, r, k, -.012), SIDE, c - .042, c + .042, 0))
    for a, b in zip(xs[1:], xs[:-1]):
        s.both(*[spring("AXLE SPRING", ((a + b) / 2 + d, y), .085, .020, .43, .70, 4.6, "bogiegrey") for d in ((-.10, .10) if v.close else (0,))])
        s.both(tube("BRAKE ROD", B, [(a + .05, y - .22, .30), (b - .05, y - .22, .30)], .018, v.pick(8, 5, 3)))
    for x in (-e + .03, e - .03):
        s.box("BOGIE END", B, (x - .03, x + .03), (-y, y), (.52, top - .18), .004, 1)
    s.put(M.slab("BOGIE MIDDLE", B, [(-y, .52), (y, .52), (y, top - .10), (.6, top - .03), (-.6, top - .03), (-y, top - .10)], FRONT, -.55, .55, v.pick(.008, 0, 0)), revolve("PIVOT", "greased", [(0, top - .04), (.34, top - .04), (.34, top), (0, top)], v.pick(30, 16, 8), "z"))
    s.put(revolve("AXLE GEAR", "bogiegrey", [(0, -.17), (.15, -.17), (.19, -.14), (.19, .14), (.15, .17), (0, .17)], v.pick(22, 12, 6), "y").moved(t=(xs[0], -.18, r)))
    return s.ready()


ASKS = ("axles_x", "wheel_r", "gauge", "gear_high")
WORK = ("rail_work",)
MODULES = (
    Gear("works", "Driven bogie, two axles", driven, version=1, weight=6, kinds=WORK, axles=lambda v: (.9, -.9), wheel=lambda v: .46, driven=lambda v: (0,), half=lambda v: 1.625, high=.925, load=22.5, speed=100, mass=5.6, bend=80, asks=ASKS),
    Gear("works_axle", "One axle in guides, driven", single, version=1, weight=3, kinds=WORK, axles=lambda v: (0.0,), wheel=lambda v: .46, driven=lambda v: (0,), half=lambda v: .74, high=.98, load=22.5, speed=100, mass=2.4, bend=100, asks=ASKS),
    Gear("works_four", "Bogie, four axles, small wheels", four, version=1, weight=1, kinds=WORK, axles=lambda v: (1.725, .575, -.575, -1.725), wheel=lambda v: .40, driven=lambda v: (0, 3), half=lambda v: 2.25, high=.96, load=22.5, speed=100,
         mass=11.0, bend=80, asks=ASKS),
)
