"""Service body (task 0887e): lockers with roller shutters along both sides, on wish roofed over with doors at the rear."""
from __future__ import annotations

import numpy as np

from ..bodies import _closed as C
from ..bodies._closed import FLOOR, SUB
from ._kit import WIDE, Number, Shell, body, one, shelves_in, shutter

DEEP = .48


def tall(v):
    return v.height or 1.60


def wide(v):
    return v.width or 2.10


def bays(L):
    """Where the lockers' uprights stand."""
    n = max(2, round((L - .10) / 1.10))
    return [float(d) for d in np.linspace(.05, L - .05, n + 1)]


def make(v):
    b = Shell(v, SUB + tall(v), wide(v))
    L, h, t, open_ = b.L, b.h, b.top, v.open != "closed"
    b.floor("alu")
    at, y = bays(L), h - .012
    z0, z1 = FLOOR + .02, t - .075
    for d in (0, L - .012):                                               # its ends are the body's own skin
        b.box("LOCKER END", "body", (d, d + .012), (h - DEEP - .006, h - .02), (FLOOR - .02, t - .02), 0, both=True, seg=0)
    for d in at:                                                         # uprights, and the walls between two lockers
        b.box("LOCKER POST", "body", (max(0, d - .04), min(L, d + .04)), (h - .05, h), (FLOOR - .02, t - .02), .010, both=True)
        b.box("LOCKER WALL", "plate_white", (d - .004, d + .004), (h - DEEP, h - .05), (FLOOR, t - .04), 0, both=True, seg=0)
    b.box("LOCKER RAIL", "body", (0, L), (h - .06, h), (z1, t - .0), .018, both=True)
    b.box("LOCKER BACK", "plate_white" if v.middle == "roof" else "body", (.02, L - .02), (h - DEEP - .006, h - DEEP), (FLOOR, t - .02), 0, both=True, seg=0)
    for a, e in zip(at, at[1:]):
        shutter(b, "SHUTTER", a + .042, e - .042, z0, z1, y, open_)
        if open_:
            n = max(1, round((z1 - z0) / .42))
            shelves_in(b, a + .01, e - .01, h - DEEP + .002, h - .075, [z0 + .004 + (z1 - z0 - .06) * k / n for k in range(n)], True, 5)
    if v.middle == "roof":
        b.box("BODY ROOF", "body", (.0, L), (-h + .02, h - .02), (t - .018, t + .006), .008)
        b.box("BOX FRONT", "body", (0, .03), (-h + .05, h - .05), (FLOOR, t - .02), 0, seg=0)
        half, zt = h - DEEP - .02, t - .03
        for y0, y1, n in ((.004, half, "rear_door_l"),):
            b.box("BOX DOOR", "body", (L - .03, L + .004), (y0, y1), (FLOOR + .01, zt), .008, both=True, node=n, zone=2)
            if b.near:
                b.box("DOOR WINDOW", "smoke", (L + .003, L + .007), (y0 + .10, y1 - .10), (zt - .55, zt - .12), 0, both=True, node=n, seg=0)
                b.box("DOOR CATCH", "black", (L + .004, L + .030), (y0 + .03, y0 + .07), (FLOOR + .55, FLOOR + .75), .008, both=True, node=n)
        b.hinge("rear_door_l", (L + .006, half, 0), "z", -110, 1.0 if v.open == "all" else 0.0)
        for y in (.30, .72) if v.rack == "yes" else ():
            b.box("ROOF RAIL", "alu", (.10, L - .10), (y - .02, y + .02), (t + .05, t + .085), .008, both=True)
        for d in np.linspace(.18, L - .18, max(3, round(L / .8))) if v.rack == "yes" else ():
            b.box("ROOF BAR", "alu", (d - .018, d + .018), (-h + .08, h - .08), (t + .008, t + .05), .006)
    else:                                                                # an open gangway: a front wall, a flap at the rear
        b.box("GANGWAY FRONT", "body", (0, .04), (-h + .05, h - .05), (FLOOR, t - .02), 0, seg=0)
        half = h - DEEP - .012
        b.box("GANGWAY FLAP", "body", (L - .04, L), (-half, half), (FLOOR + .02, FLOOR + .42), .010, node="rear_flap", zone=2)
        b.hinge("rear_flap", (L, 0, FLOOR + .01), "y", 90.0, 1.0 if v.open == "all" else 0.0)
        b.box("LOCKER TOP", "body", (0, L), (h - DEEP - .006, h - .02), (t - .02, t), .008, both=True)
        if v.rack == "yes":
            for d in (at[0] + .06, at[-1] - .10):                           # a ladder frame over the gangway
                b.rod("LADDER FRAME", "body", [(d, -h + .16, t - .01), (d, -h + .16, t + .32), (d, h - .16, t + .32), (d, h - .16, t - .01)], .024, 10)
            for y in (-.35, .35):
                b.rod("LADDER FRAME", "body", [(at[0] + .06, y, t + .345), (at[-1] - .10, y, t + .345)], .020, 8)
    C.tape(b, h + .001, FLOOR - .045)
    m = b.finish(logo=False)
    return m


MODULE = body("service", "Service body", make, weight=1.2, length=(2.2, 4.0, .05, 3.2), gives=("floor", "closed"),
              fields=(one("middle", "Between the lockers", ("roof", "Roofed over, two doors", 3), ("open", "Open gangway", 2)), Number("height", "Height", 1.10, 2.10, .10), WIDE, one("rack", "Bars on top", ("yes", "Yes", 1), ("no", "No", 1)),
                      one("open", "Stands", ("closed", "Closed", 12), ("side", "Shutters up", 0), ("all", "Everything open", 0))),
              high=lambda v: SUB + tall(v) + (.10 if v.middle == "roof" else .38) * (v.rack == "yes") + .01, width=lambda v: wide(v) + (0 if v.open == "closed" else .05), mass=lambda v: .30 + .14 * v.bed, least=lambda v: .3,
              standing=lambda v: v.open != "closed", reach=lambda v: {"all": .62 if v.middle == "roof" else .44}.get(v.open, 0.0))
