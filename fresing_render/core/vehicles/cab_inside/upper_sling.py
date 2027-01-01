"""Full detail · Suspended bunk."""
from ..kit import Model, Door
from ._bed import pad
from .plain_bunk import guard, suspension
from ._furniture import fitting


def make(v):
    out = []
    pad(out, v, 0, 1.90, .60, .12, "lift")
    suspension(out, v.clearance, 1.90)
    guard(out, .638, 1.90, .12, "alu")
    return Model(out, doors={"lift": Door((.044, 0, .12), "y", 36)})


MODULE = fitting("upper_sling", "Suspended bunk", "in_bunk_high", make, "cab_herringbone")
