"""Flat bed with drop sides (task 0887e): the truck's (``bodies/drop_side.py``) in a van's width. Sizes: ``tasks/0887/REF-vans.md``."""
from __future__ import annotations

from ..bodies import drop_side as D
from ..bodies._open import flat_floor
from ..modular import Values
from ..spec import Option
from ..truck_frame import Field
from ._kit import SIDES, WIDE, body, one


def of(v):
    """The truck's choices from a van's."""
    return Values(v._module, {**v._got, "side_height": v.side_height or .40, "width": wide(v)}, v.level, v.split)


def wide(v):
    return v.width or 2.10


CARGO = Field("cargo", "On it", (Option("empty", "Empty", 2), Option("sand", "Sand", 1), Option("gravel", "Gravel", 1), Option("pallets", "Pallets", 1), Option("pipes", "Steel pipes", 1)))
MODULE = body("flat", "Flat bed", lambda v: D.make(of(v), wide(v)), weight=4, length=(2.0, 4.8, .05, 3.5), gives=("floor", "open"),
              fields=(one("look", "Look", ("alu", "Aluminium", 4), ("paint", "Painted", 2), ("wood", "Wood", 1)), SIDES, WIDE, one("stakes", "Stakes", ("low", "As high as the sides", 5), ("tall", "Tall, for long loads", 1)),
                      one("sides", "Sides", ("closed", "Up", 1), ("left", "Left side down", 0), ("open", "All down", 0)), CARGO),
              high=lambda v: D.high(of(v)), width=lambda v: wide(v) + (0 if v.sides == "closed" else .20), mass=lambda v: .12 + .07 * v.bed, least=lambda v: .5,
              standing=lambda v: v.sides != "closed", reach=lambda v: .12 if v.sides == "open" else 0.0, floor=lambda v: flat_floor(D.TOP, .6, wide(v) / 2)(v))
