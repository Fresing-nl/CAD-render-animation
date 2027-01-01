"""Curtain side (task 0887e): the truck's (``bodies/curtain.py``) in a van's size, on wish with a sleeping box on the cab's roof."""
from __future__ import annotations

import math

import numpy as np

from ..bodies import curtain as C
from ..bodies._closed import CARGO, FLOOR, OPEN, SUB
from ..kit import rect
from ._kit import truck_values
from ..spec import Option
from ._kit import BUFFER, Number, body, clear_roof, high, one, over_cab, tall_enough

LONG, TALL, POD_W = 1.35, .78, 1.86        # the sleeping box
WIDE = Number("width", "Width", 2.00, 2.30, .05)


def tall(v):
    return v.height or (tall_enough(v, 2.30, .55, .05 - SUB) if v.sleeper == "yes" else 2.30)


def wide(v):
    return v.width or 2.20


def pod(b, z0, z1):
    """The sleeping box: rounded from the front, a small window in each side, a hatch in its roof, on two runners."""
    h, r = POD_W / 2, min(.52, z1 - z0 - .12)
    n = b.v.pick(14, 8, 4)
    arc = [(-LONG + r - r * math.cos(a) + .10 * (1 - a / (math.pi / 2)) * 0, z1 - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, n)]
    outline = [(-.02, z0 + .03), (-LONG + .16, z0 + .03), (-LONG, z0 + .13), *arc, (-.02, z1)]
    pane = rect(-.78, z0 + .30, -.32, z0 + .54, .05, 4)
    b.across("SLEEPER", "body", outline, -h + .05, h - .05, bevel=.0)
    ends = [(d, z) for d, z in outline]
    mid = np.mean(ends, axis=0)
    inner = [tuple(mid + (np.array(p) - mid) * .94) for p in ends]                   # its sides, a step in from the edge
    b.across("SLEEPER SIDE", "body", inner, h - .052, h - .022, both=True, holes=(pane,) if b.near else ())
    if b.near:
        b.across("SLEEPER WINDOW", "smoke", pane, h - .046, h - .040, both=True)
        b.across("WINDOW RUBBER", "black", rect(-.80, z0 + .28, -.30, z0 + .56, .06, 4), h - .024, h - .014, both=True, holes=(pane,))
        b.box("SLEEPER HATCH", "plate_white", (-.75, -.35), (-.22, .22), (z1 - .01, z1 + .035), .02)
        b.box("SLEEPER RUNNER", "black", (-LONG + .30, -.06), (.62, .68), (z0 - .045, z0 + .035), .008, both=True)
        b.box("SLEEPER JOINT", "black", (-.024, .004), (-h + .10, h - .10), (z0 + .06, z1 - .04), 0, seg=0)


def make(v):
    want = truck_values(v, C.MODULE, height=tall(v), roof="fixed")
    if v.sleeper == "no":
        return C.make(want, wide(v), .40)
    z0 = over_cab(v)
    z1 = min(z0 + TALL, SUB + tall(v) - .05)
    return C.make(want, wide(v), .40, lambda b: (pod(b, z0, z1), [((-LONG, 0), (-POD_W / 2, POD_W / 2), (z0, z1))])[1])


def check(v, lay):
    if v.sleeper == "yes":
        yield from clear_roof(lay, "A sleeping box", .55, SUB + tall(v) - .05, "body_sleeper", "body_height")


MODULE = body("curtain", "Curtain side", make, weight=2, length=(3.0, 5.0, .05, 4.4), gives=("floor", "closed"), floor_at=FLOOR, asks=("cab_roof", "frame_z"),
              fields=(C.FIELDS[0], one("sleeper", "Sleeping box on the cab", ("no", "No", 2), ("yes", "Yes", 3)), high(1.90, 2.60), WIDE,
                      OPEN(Option("left", "Left side open", 0), Option("both", "Both sides open", 0), Option("all", "Everything open", 0)), CARGO),
              high=lambda v: SUB + tall(v), reach=lambda v: BUFFER, width=lambda v: wide(v) + (.34 if v.open in ("rear", "all") else .16 if v.open in ("left", "both") else .06), mass=lambda v: .20 + .10 * v.bed + (.08 if v.sleeper == "yes" else 0), least=lambda v: .4, standing=lambda v: v.open != "closed", check=check)
