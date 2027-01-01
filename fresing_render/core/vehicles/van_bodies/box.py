"""Box (task 0887e): the truck's (``bodies/box.py``) in a van's size, on wish with a nose over the cab."""
from __future__ import annotations

from ..bodies import box as B
from ..bodies._closed import CARGO, FLOOR, OPEN, SUB
from ._kit import truck_values
from ..spec import Option
from ._kit import BUFFER, WIDE, body, clear_roof, doors_out, high, one, over_cab, tall_enough

NOSE, LEAST = .90, .36                     # how far over the cab, and how high at least


def tall(v):
    return v.height or (tall_enough(v, 2.20, LEAST, -SUB) if v.over == "yes" else 2.20)


def wide(v):
    return v.width or 2.15


def make(v):
    return B.make(truck_values(v, B.MODULE, height=tall(v)), wide(v), (over_cab(v), NOSE) if v.over == "yes" else None)


def check(v, lay):
    yield from B.S.nothing_opens(truck_values(v, B.MODULE))
    if v.over == "yes":
        yield from clear_roof(lay, "A box over the cab", LEAST, SUB + tall(v), "body_over", "body_height")


MODULE = body("box", "Box", make, weight=3, length=(2.6, 5.0, .05, 4.1), gives=("floor", "closed"), floor_at=FLOOR, asks=("cab_roof", "frame_z"),
              fields=(*B.FIELDS[:3], one("over", "Over the cab", ("no", "No", 5), ("yes", "Yes, with a nose", 1)), high(1.80, 2.50), WIDE,
                      OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO),
              high=lambda v: SUB + tall(v), reach=lambda v: BUFFER, width=lambda v: wide(v) + doors_out(v), mass=lambda v: .20 + .12 * v.bed, least=lambda v: .4, standing=lambda v: v.open != "closed", check=check)
