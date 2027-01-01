"""Full detail · Upright fridge."""
from ._cold import cabinet
from ._furniture import fitting


def make(v):
    return cabinet(v, .42, .47, .56, 1)


MODULE = fitting("cold_upright", "Upright fridge", "in_cold", make, "cab_brushed")
