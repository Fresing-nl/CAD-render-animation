"""Refrigerated body: thick insulated walls, stainless rear frame, its cooling unit over the cab or under the floor (task 0883g).

With the unit over the cab its ``open`` space is checked against the cab's height; else the unit hangs on the frame (``chassis/cooling.py``).
"""
from __future__ import annotations

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Option
from ._closed import CARGO, FLOOR, OPEN, REAR, SUB, Closed, base, bearing, front, height, loading, rear, roof, side_door, tape, wall

USUAL, WIDE, UNIT = 2.65, 2.60, (1.82, .64, .66)         # the unit: wide, deep, high (REF-bodies-closed.md)


def high(v):
    return v.height or USUAL


def unit(b, d1, z1, wide=UNIT[0], deep=UNIT[1], tall=UNIT[2]):
    """The cooling unit on the front wall, of no make: a round-edged shell over a dark frame, louvres, two fans' grilles, a service flap."""
    h, z0, a = wide / 2, z1 - tall, d1 - deep
    b.zone = 0
    if not b.near:
        b.box("COOLER", "plate_white", (a + .03, d1), (-h, h), (z0, z1), 0, seg=0)
        b.box("COOLER GRILLE", "black", (a + .025, a + .04), (-h + .12, h - .12), (z0 + .235, z1 - .115), 0, seg=0)
        b.zone = 1
        return
    b.box("COOLER FRAME", "chassis", (a + .10, d1), (-h + .06, h - .06), (z0 - .03, z1 - .06), .010)
    b.box("COOLER", "plate_white", (a + .05, d1 - .02), (-h, h), (z0 + .16, z1), .075, seg=b.v.pick(4, 3, 1))
    b.box("COOLER", "plate_white", (a + .02, d1 - .10), (-h + .03, h - .03), (z0, z0 + .150), .045, seg=b.v.pick(3, 2, 1))
    b.box("COOLER GRILLE", "black", (a + .036, a + .09), (-h + .12, h - .12), (z0 + .235, z1 - .115), .02)
    if b.near:
        for z in np.arange(z0 + .260, z1 - .135, .036 if b.v.close else .072):
            b.across("COOLER SLAT", "dark", [(a + .040, z), (a + .014, z - .018), (a + .014, z - .026), (a + .040, z - .012)], -h + .135, h - .135)
        for y in (-.30, .30):
            b.box("COOLER SLAT", "plate_white", (a + .010, a + .045), (y - .018, y + .018), (z0 + .215, z1 - .095), .008)
        for d in np.arange(a + .16, d1 - .12, .055 if b.v.close else .11):
            b.box("COOLER SLAT", "black", (d, d + .028), (h - .010, h + .004), (z0 + .27, z1 - .14), .004, both=True)
        b.box("COOLER CATCH", "black", (a + .012, a + .030), (.52, .60), (z0 + .055, z0 + .095), .006, both=True)
        b.box("COOLER SEAM", "dark", (a + .018, a + .040), (-.004, .004), (z0 + .012, z0 + .140), 0, seg=0)
    b.zone = 1


def make(v, w=WIDE, size=UNIT, door=None):
    """``w``, ``size``: a van's body and its cooling unit are smaller (task 0887e)."""
    b = Closed(v, high(v), w)
    behind, beside = v.open in ("rear", "all"), v.open in ("side", "all")
    metal = "stainless" if v.look == "steel" else "alu"
    base(b, floor="alu", sill=metal)
    front(b, wall=.075, trim="body", r=.035)
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            hole = (side_door(b, b.L * .42 if door is None else door, min(b.top - .24, FLOOR + 2.02), share=1.0 if beside else 0.0),) if v.side_door in (name, "both") else ()
            wall(b, "plain", hole, thick=.062)
            if b.near and v.look == "steel":                                 # a bump rail and a scuff plate along the foot
                for a, e in gaps(.12, b.L - .10, hole):
                    b.across("SCUFF PLATE", "stainless", rect(a, .216, e, .46, .01, 1), b.h - .013, b.h - .009, both=True)
                    b.box("BUMP RAIL", "stainless", (a, e), (b.h - .012, b.h + .004), (.47, .51), .006, both=True)
    roof(b, trim="body", wall=.075)
    fr = rear(b, v.rear, behind, "stainless", post=.085, head=.18, **({"leaf": .078, "metal": "stainless", "hinges": 5} if v.rear == "double" else {}))
    if b.near:
        b.box("DOOR STAY", "stainless", (b.L + .024, b.L + .032), (-fr[0], fr[0]), (.03, .12), .004)       # the scuff plate on the sill
    tape(b, b.h - .0085, .190, (b.L + .010, fr[0], FLOOR + .10) if not behind and v.rear == "double" else None)
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top))]
    if v.unit == "front":
        unit(b, .006, b.top - .06, *size)
        boxes.append(((-size[1], 0), (-size[0] / 2, size[0] / 2), (b.top - .06 - size[2], b.top - .06)))
    if b.near and (behind or beside):                                        # the evaporator under the roof
        b.box("EVAPORATOR", "plate_white", (.08, .62), (-.80, .80), (b.top - .34, b.top - .09), .03)
        b.box("EVAPORATOR FAN", "dark", (.61, .626), (-.70, .70), (b.top - .30, b.top - .14), .01)
    loading(b, v, .70, b.L - .2, behind or beside and v.side_door != "none", inside=2.42)
    return b.finish(boxes, logo=-.0115)


def gaps(a, e, holes):
    at = a
    for h0, h1, *_ in sorted(holes):
        yield at, h0 - .06
        at = h1 + .06
    yield at, e


def check(v, lay):
    if v.open == "side" and v.side_door == "none":
        yield "This body has no door in its side", ("body_open", "body_side_door")
    if v.unit == "front":
        room, need = lay.frame_z + SUB + high(v) - .06 - lay.top, UNIT[2] + .06
        if room < need - 1e-6:
            yield f"A cooling unit over the cab needs {need:.2f} m above the cab; {max(0, room):.2f} m are free", ("body_unit", "roof", "body_height", "cab")
    elif "cooler" not in lay.tags and lay.many("left")[1] and lay.many("right")[1]:
        yield "The cooling unit has no place: put it over the cab, or on a side of the frame", ("body_unit", "right", "left")


def usual(own):
    return REAR if own.get("unit") != "under" else {**REAR, "right": ("cooler", "side_guard")}


FIELDS = (Field("unit", "Cooling unit", (Option("front", "Over the cab", 5), Option("under", "Under the floor", 2))),
          Field("look", "Finish", (Option("smooth", "Smooth", 3), Option("steel", "Stainless rails", 2))),
          Field("rear", "Rear", (Option("double", "Two doors", 4), Option("roller", "Roller door", 1))),
          Field("side_door", "Door in the side", (Option("none", "None", 4), Option("right", "On the right", 2), Option("left", "On the left", .3), Option("both", "On both sides", .2))),
          height(2.2, 3.0), OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO)
MODULE = Body("reefer", "Refrigerated body", make, weight=4, fields=FIELDS, length=(4.2, 9.6, .05, 7.2), high=lambda v: SUB + high(v), width=lambda v: WIDE, floor=FLOOR, bearing=bearing, conditioned=True,
              gives=("floor", "closed", "cold"), mass=lambda v: 1.1 + .27 * v.bed, asks=("bed",), usual=usual, check=check)
