"""The dry-freight box: smooth, sheet between posts, or pressed ribs; two doors or a roller door; doors in the side (task 0883g)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._closed import CARGO, FLOOR, OPEN, REAR, SUB, W, Closed, base, bearing, front, height, loading, rear, roof, side_door, tape, wall
from .furniture import nose

USUAL = 2.50


def high(v):
    return v.height or USUAL


def make(v, w=W, over=None):
    """``w``: a van's is narrower (task 0887e). ``over`` = (from which height, how far) it reaches over the cab."""
    b = Closed(v, high(v), w)
    behind, beside = v.open in ("rear", "all"), v.open in ("side", "all")
    base(b)
    front(b, z1=over[0] if over else None)
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            hole = (side_door(b, .38, min(b.top - .22, FLOOR + 2.02), share=1.0 if beside else 0.0),) if v.side_door in (name, "both") else ()
            wall(b, {"smooth": "plain"}.get(v.look, v.look), hole, d0=0.0 if over else .07)
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top))]
    roof(b)
    if over:
        nose(b, *over)
        boxes.append(((-over[1], 0), (-b.h, b.h), (over[0], b.top)))
    fr = rear(b, v.rear, behind, hinges=5 if b.top > 2.8 else 4)
    tape(b, b.h - .009, .188, (b.L + .010, fr[0], FLOOR + .10) if not behind and v.rear == "double" else None)
    loading(b, v, .15, b.L - .2, behind or beside and v.side_door != "none")
    return b.finish(boxes, logo=-.0115 if v.look != "posts" else .002)


FIELDS = (Field("look", "Walls", (Option("smooth", "Smooth", 5), Option("posts", "Sheets between posts", 2), Option("ribbed", "Pressed ribs", 1))),
          Field("rear", "Rear", (Option("double", "Two doors", 4), Option("roller", "Roller door", 2))),
          Field("side_door", "Door in the side", (Option("none", "None", 5), Option("right", "On the right", 2), Option("left", "On the left", .5), Option("both", "On both sides", .3))),
          height(2.0, 3.0), OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO)


def check(v, lay):
    if v.open == "side" and v.side_door == "none":
        yield "This box has no door in its side", ("body_open", "body_side_door")


MODULE = Body("box", "Box", make, version=2, weight=5, fields=FIELDS, length=(3.8, 9.6, .05, 6.2), high=lambda v: SUB + high(v), width=lambda v: W, floor=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .45 + .22 * v.bed, asks=("bed",), usual=REAR, check=check)
