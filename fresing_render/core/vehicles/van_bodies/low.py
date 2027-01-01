"""Low box right behind the cab (task 0887e): its floor lies between the wheels, one step up from the road; a ramp or a lift at the rear."""
from __future__ import annotations

import math

import numpy as np

from ..bodies import _closed as C
from ..bodies._closed import CARGO, FLOOR, OPEN
from ..bodies.furniture import nose
from ..kit import Door
from ..parts import opened
from ..spec import Option
from ._kit import BUFFER, LOW_ASKS, NEEDS_LOW, Shell, body, clear_roof, doors_out, high, one, over_cab, slide_door, tall_enough

LEAST, REACH, RAMP = .36, .95, 1.90


def tall(v):
    return (v.height or (tall_enough(v, 2.20, LEAST, .05) if v.over == "yes" else 2.20)) - .05


def ramp(b, down):
    """A ramp of aluminium planks that stands inside the doors, or lies from the sill to the road. -> its share"""
    d, z = b.L + .02, FLOOR + .01
    n = b.v.pick(5, 3, 1)
    for k in range(n):
        a = -.55 + 1.10 * k / n
        b.box("RAMP PLANK", "alu", (d - .02, d + .015), (a + .004, a + 1.10 / n - .004), (z + .02, z + RAMP), .004, node="ramp")
    for y in (-.56, .56):
        b.box("RAMP EDGE", "alu", (d - .035, d + .020), (y - .012, y + .012), (z + .01, z + RAMP), .004, node="ramp")
    for q in np.arange(z + .10, z + RAMP - .05, .09 if b.v.close else .30) if b.near else ():
        b.box("RAMP GRIP", "alu", (d - .030, d - .020), (-.54, .54), (q - .008, q + .008), 0, node="ramp", seg=0)
    b.rod("RAMP HINGE", "steel", [(d, -.60, z), (d, .60, z)], .016, 8)
    fall = math.degrees(math.asin(min(.9, (b.v.frame_z - b.down + z - .03) / RAMP)))
    b.doors["ramp"] = Door((-d, 0.0, z), "y", 90.0 + fall)
    return {"ramp": 1.0 if down else 0.0}


def make(v):
    b = Shell(v, tall(v), 2.10, low=True)
    behind = v.open in ("rear", "all")
    over = (over_cab(v, b.down), REACH) if v.over == "yes" else None
    b.floor()
    C.front(b, z1=over[0] if over else None)
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            hole = (slide_door(b, .16, min(b.top - .22, FLOOR + 1.95), .85, share=1.0 if v.open in ("side", "all") else 0.0),) if v.side_door in (name, "both") else ()
            b.side(hole, d0=0.0 if over else .07)
    C.roof(b)
    boxes = [((0, b.L), (-b.h, b.h), (.07, b.top))]
    if over:
        nose(b, *over)
        boxes.append(((-REACH, 0), (-b.h, b.h), (over[0], b.top)))
    fr = C.rear(b, v.rear, behind, hinges=4)
    C.tape(b, b.h - .009, .30 + b.mid + b.arch, None if behind or v.rear != "double" else (b.L + .010, fr[0], FLOOR + .10, fr[2] - .07))
    if v.ramp == "yes" and behind:
        got = ramp(b, True)
        b.out = opened(b.out, {"ramp": b.doors["ramp"]}, got)
        b.shares["ramp"] = 0.0
    if behind and v.cargo != "none":
        C.loading(b, v, .15, b.axle - b.arch - .10, True)
    return b.finish(boxes, logo=-.0115)


def check(v, lay):
    if v.open == "side" and v.side_door == "none":
        yield "This box has no door in its side", ("body_open", "body_side_door")
    if v.over == "yes":
        yield from clear_roof(lay, "A box over the cab", LEAST, tall(v), "body_over", "body_height")


MODULE = body("low", "Low box", make, weight=2.5, length=(2.6, 4.8, .05, 4.1), gives=("floor", "closed", "low_floor"), floor_at=FLOOR - .20, asks=(*LOW_ASKS, "cab_roof"), needs=(("platform", "A low box " + NEEDS_LOW),),
              fields=(one("rear", "Rear", ("double", "Two doors", 4), ("roller", "Roller door", 1)),
                      one("side_door", "Sliding door in the side", ("none", "None", 3), ("right", "On the right", 2), ("left", "On the left", .3), ("both", "On both sides", .2)),
                      one("over", "Over the cab", ("no", "No", 3), ("yes", "Yes, with a nose", 2)), one("ramp", "Ramp", ("no", "None", 3), ("yes", "Inside the doors", 1)), high(1.80, 2.50),
                      OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO),
              high=tall, width=lambda v: 2.10 + .04 + doors_out(v), mass=lambda v: .15 + .10 * v.bed, least=lambda v: .4, standing=lambda v: v.open != "closed", check=check,
              reach=lambda v: RAMP + .05 if v.ramp == "yes" and v.open in ("rear", "all") else BUFFER)
