"""Beaver tail for a mini digger (task 0887e): the truck's (``bodies/beavertail.py``) with a shorter slope and shorter ramps."""
from __future__ import annotations

from ..bodies import beavertail as B
from ..bodies._open import lugs, strong
from ..modular import Values
from ..truck_frame import Floor
from ._kit import Number, behind, body, one

TAIL, RAMP = 1.00, 1.45


def wide(v):
    return v.width or 2.10


def of(v):
    return Values(v._module, {**v._got, "width": wide(v)}, v.level, v.split)


MODULE = body("beaver", "Beaver tail with ramps", lambda v: B.make(of(v), TAIL, RAMP), weight=1, length=(3.4, 5.0, .05, 4.0), asks=("frame_z",), gives=("floor", "open", "ramps"),
              fields=(one("look", "Floor", ("wood", "Wood and steel", 2), ("steel", "Painted steel", 1)), Number("width", "Width", 2.00, 2.30, .05), one("ramps", "Ramps", ("up", "Up", 1), ("down", "Down", 0))),
              high=lambda v: B.LOW + RAMP + .03 if v.ramps == "up" else B.TOP + .60, width=wide, mass=lambda v: .25 + .11 * v.bed, least=lambda v: .6, standing=lambda v: v.ramps == "down",
              reach=lambda v: .14 if v.ramps == "up" else RAMP + .1, floor=lambda v: behind(.70, Floor(B.TOP, 0.0, -v.length + TAIL, wide(v) - .12, strong(v.length - TAIL, .7, .70), 1.0, lugs(v.length - TAIL, .36, B.TOP, 1.1))))
