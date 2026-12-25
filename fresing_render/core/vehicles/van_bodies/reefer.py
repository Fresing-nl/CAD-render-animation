"""Refrigerated box (task 0887e): the truck's (``bodies/reefer.py``) with thick walls in a van's size, its cooling unit over the cab."""
from __future__ import annotations

from ..bodies import reefer as R
from ..bodies._closed import CARGO, FLOOR, OPEN, SUB
from ..modular import Values
from ..spec import Option
from ._kit import BUFFER, WIDE, body, clear_roof, doors_out, high, tall_enough

UNIT = (1.30, .46, .46)                    # wide, deep, high


def tall(v):
    return v.height or tall_enough(v, 2.25, UNIT[2], .06 - SUB)


def wide(v):
    return v.width or 2.15


def make(v):
    return R.make(Values(v._module, {**v._got, "height": tall(v), "unit": "front"}, v.level, v.split), wide(v), UNIT, .38)                # (the side door in front: further back the step would hang in the wheel)


def check(v, lay):
    if v.open == "side" and v.side_door == "none":
        yield "This body has no door in its side", ("body_open", "body_side_door")
    yield from clear_roof(lay, "Its cooling unit", UNIT[2], SUB + tall(v) - .06, "body_height", "body")


MODULE = body("reefer", "Refrigerated box", make, weight=2, length=(2.6, 4.6, .05, 3.7), gives=("floor", "closed", "cold"), conditioned=True, floor=FLOOR, asks=("cab_roof", "frame_z"), fields=(*R.FIELDS[1:4], high(2.20, 2.60), WIDE,
              OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO),
              high=lambda v: SUB + tall(v), reach=lambda v: BUFFER, width=lambda v: wide(v) + doors_out(v), mass=lambda v: .30 + .15 * v.bed, least=lambda v: .3, standing=lambda v: v.open != "closed", check=check)
