"""Beaver tail with ramps (task 0883h): the last metres slope down, two ramps lie to the ground – for the user's own machine."""
import math

import numpy as np

from ..kit import Door
from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Floor, Number, Option
from ._open import GUARDED, HALF, OVER_THE_REAR, SUB, Bed, bearers, grounded, headboard, lugs, mark, outriggers, strong, subframe

TOP = .27
TAIL, LOW = 1.70, .085                       # the slope's length, its rear edge above the frame
RAMP = 2.50


def floor_line(L, TAIL=TAIL):
    """The floor seen from the side: [(d, z)]."""
    return [(.05, TOP), (L - TAIL, TOP), (L, LOW)]


def make(v, TAIL=TAIL, RAMP=RAMP):
    """``TAIL``, ``RAMP``: shorter on a van (task 0887e)."""
    s, L, w = Bed(v), v.length, v.width or 2.55
    h, down = w / 2, v.ramps == "down"
    wood = v.look == "wood"
    subframe(s, .05, L - TAIL + .02)
    bearers(s, .18, L - TAIL, w - .11, SUB, TOP - .032)
    lane = [(-h + .055, -.42), (.42, h - .055)]
    k = L - TAIL
    if wood:
        for a, b in lane:                                                                 # wood where the tracks run, chequer plate between
            for q in range(5 if s.close else 2 if s.near else 1):
                n = 5 if s.close else 2 if s.near else 1
                y0, y1 = a + (b - a) * q / n, a + (b - a) * (q + 1) / n
                s.box("BEAVER BOARD", "wood", (.05, k), (y0 + .002, y1 - .002), (TOP - .031, TOP), .004 if s.close else 0)
        s.box("BEAVER PLATE", "galv", (.05, k), (-.415, .415), (TOP - .018, TOP - .004), 0)
    else:
        s.box("BEAVER PLATE", "body", (.05, k), (-h + .055, h - .055), (TOP - .018, TOP), 0)
    # the slope, with bars across for grip
    s.side_plate("BEAVER SLOPE", "galv" if wood else "body", [(k, TOP), (L, LOW), (L, LOW - .02), (k, TOP - .02)], (-h + .055, h - .055), both=False)
    a = math.atan2(TOP - LOW, TAIL)
    for q in np.arange(.10, TAIL - .05, .14 if s.near else .7):
        d, z = k + q, TOP - q * math.tan(a)
        for (y0, y1) in lane:
            s.side_plate("GRIP BAR", "steel", [(d - .012, z - .002), (d + .012, z - .004), (d + .008, z + .022), (d - .008, z + .024)], (y0 + .03, y1 - .03), both=False)
    if s.near and not wood:
        for d in np.arange(.4, k, .45):
            for (y0, y1) in lane:
                s.box("GRIP BAR", "steel", (d - .010, d + .010), (y0 + .03, y1 - .03), (TOP, TOP + .012), .003)
    s.side_plate("BEAVER RAIL", "body", [(0, TOP + .02), (k, TOP + .02), (L, LOW + .02), (L, LOW - .13), (L - .5, -.08), (k + .25, TOP - .20), (k, TOP - .20), (0, TOP - .20)], (h - .055, h - .010), bevel=.004 if s.close else 0)
    s.side_plate("BEAVER RAIL LIP", "body", [(0, TOP + .024), (k, TOP + .024), (L, LOW + .024), (L, LOW - .004), (k, TOP - .010), (0, TOP - .010)], (h - .011, h))
    s.box("BEAVER END", "body", (L - .06, L), (-h + .056, h - .056), (LOW - .13, LOW - .021), .008)
    for y in (.40, .80):
        s.side_plate("BEAVER BEAM", "chassis", [(k - .05, SUB - .02), (k - .05, TOP - .035), (L - .06, LOW - .025), (L - .06, LOW - .12)], (y - .012, y + .012))
    if s.near:                                                                            # rings sunk in pots along the lanes
        for d in np.arange(.75, k - .2, 1.10):
            for y in (.36,):
                s.box("LASHING POT", "dark", (d - .07, d + .07), (y - .05, y + .05), (TOP - .003, TOP + .0015), 0, both=True)
                s.tube("LASHING RING", "steel", [(d - .045, y, TOP + .004), (d - .040, y + .032, TOP + .010), (d + .040, y + .032, TOP + .010), (d + .045, y, TOP + .004)], .009, 6, both=True)
        for d in np.arange(.5, k, 1.0):
            s.box("LASHING PLATE", "galv", (d - .05, d + .05), (h - .012, h + .0), (TOP - .15, TOP - .05), .004, both=True)
            s.tube("LASHING RING", "steel", [(d - .032, h + .001, TOP - .08), (d - .036, h + .004, TOP - .15), (d, h + .005, TOP - .17), (d + .036, h + .004, TOP - .15), (d + .032, h + .001, TOP - .08)], .008, 6, both=True)
    mark(s, k, h - .006, TOP - .10)
    s.tape(.1, k, TOP + .006, h + .001)
    headboard(s, w, TOP, .55, mat="body", post="body")
    # the winch behind the front wall
    s.box("WINCH FRAME", "chassis", (.16, .56), (-.30, .30), (TOP, TOP + .03), .006)
    s.box("WINCH FRAME", "chassis", (.20, .50), (.19, .21), (TOP + .03, TOP + .30), .006, both=True)
    s.add(revolve("WINCH DRUM", "steel", [(0, -.19), (.13, -.19), (.13, -.175), (.075, -.17), (.075, .17), (.13, .175), (.13, .19), (0, .19)], 24).moved(t=(s.x(.35), 0, TOP + .17)))
    s.add(revolve("WINCH ROPE", "galv", [(0, -.165), (.095, -.165), (.095, .165), (0, .165)], 24).moved(t=(s.x(.35), 0, TOP + .17)))
    s.pin("WINCH MOTOR", .35, (.21, .40), TOP + .17, .065, "body")
    s.box("ROPE GUIDE", "steel", (.62, .66), (-.10, .10), (TOP + .001, TOP + .14), .008)
    # the ramps
    zone, s.zone = s.zone, 2
    hinge, g = (L + .045, LOW - .035), grounded(v)
    fall = math.degrees(math.asin(min(.95, (hinge[1] - g - (.03 if RAMP > 2 else .085)) / RAMP)))
    wide = .72
    for q in (1, -1):
        y, n = q * (h - .06 - wide / 2), f"ramp_{'l' if q > 0 else 'r'}"
        A = lambda *e, **kw: s.box(*e, node=n, **kw)                                         # noqa: E731
        d0, z0 = hinge[0], hinge[1]
        for u in (-wide / 2 + .03, wide / 2 - .03):
            s.side_plate("RAMP BEAM", "body", [(d0 - .035, z0 + .02), (d0 + .070, z0 + .02), (d0 + .070, z0 + RAMP * .8), (d0 + .02, z0 + RAMP), (d0 - .035, z0 + RAMP)], (y + u - .03, y + u + .03), both=False, node=n)
        for z in np.arange(z0 + .10, z0 + RAMP - .02, .115 if s.near else .5):                  # rungs with a sharp edge
            A("RAMP RUNG", "galv", (d0 - .048, d0 - .010), (y - wide / 2 + .061, y + wide / 2 - .061), (z - .022, z + .022), r=.007)
        A("RAMP TOE", "body", (d0 - .040, d0 + .012), (y - wide / 2, y + wide / 2), (z0 + RAMP - .03, z0 + RAMP + .03), r=.010)
        s.pin("RAMP PIN", d0, (y - wide / 2 - .04, y + wide / 2 + .04), z0, .028, node=n)
        for u in (-wide / 2 - .025, wide / 2 + .025):
            s.side_plate("RAMP EAR", "body", [(L - .04, LOW - .12), (L + .02, LOW - .12), (d0 + .05, z0 - .02), (d0 + .03, z0 + .05), (L - .04, LOW - .025)], (y + u - .010, y + u + .010), both=False)
        s.m.doors[n] = Door((s.x(d0), y, z0), "y", 90.0 + fall)
        # its cylinder: from under the slope to an ear on the ramp
        foot = (L - .75, .0)
        arm = _turned((d0 + .09, z0 + .42), (d0, z0), 90.0 + fall) if down else (d0 + .09, z0 + .42)
        ram(s, foot, arm, y)
    s.zone = zone
    if s.near:
        for q in (1, -1):
            for z in (.55, 1.35):                                                            # hatched boards on the ramps' backs
                s.box("RAMP BOARD", "reflex_amber", (hinge[0] + .071, hinge[0] + .076), (q * (h - .06 - wide / 2) - .14, q * (h - .06 - wide / 2) + .14), (hinge[1] + z, hinge[1] + z + .14), .001, node=f"ramp_{'l' if q > 0 else 'r'}")
    outriggers(s, L - .95, down, g)
    if w > 2.56:
        s.marker_boards(L + .02, h - .17, TOP - .45)
    share = {"ramp_l": 1.0, "ramp_r": 1.0} if down else None
    boxes = [(0, L, h, .02, TOP), (0, .08, h, TOP, TOP + .55)] + ([(L, L + .10, h - .06, LOW, LOW + RAMP)] if not down else [])
    return s.finish(boxes, share)


def _turned(p, c, deg):
    from ._open import tipped
    return tipped(p, c, deg)


def ram(s, foot, head, y):
    from ._open import ram as one
    long = math.hypot(foot[0] - head[0], foot[1] - head[1])
    one(s, foot, head, .038, 1, min(.62, .62 / long), y=y)


MODULE = Body("beavertail", "Beaver tail with ramps", make, weight=1.5, length=(5.6, 9.4, .05, 7.6), asks=("bed", "frame_z"), usual=GUARDED, needs=OVER_THE_REAR, gives=("floor", "open", "ramps"),
              fields=(Field("look", "Floor", (Option("wood", "Wood and steel", 3), Option("steel", "Painted steel", 1))), Number("width", "Width", 2.50, 3.00, .05),
                      Field("ramps", "Ramps", (Option("up", "Up", 1), Option("down", "Down", 0)))),
              high=lambda v: LOW + RAMP + .03 if v.ramps == "up" else TOP + .60, width=lambda v: v.width or 2.55, mass=lambda v: 1.1 + .24 * v.bed, least=lambda v: 5.0,
              standing=lambda v: v.ramps == "down", reach=lambda v: .14 if v.ramps == "up" else RAMP + .1,
              floor=lambda v: Floor(TOP, -.40, -v.length + TAIL, (v.width or 2.55) - .12, strong(v.length - TAIL, y=.70), 3.0, lugs(v.length - TAIL, .36, TOP, 1.1)))
