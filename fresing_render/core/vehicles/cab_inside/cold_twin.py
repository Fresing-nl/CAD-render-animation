"""Full detail · Two-door fridge."""
from ._cold import cabinet
from ._furniture import fitting


def make(v):
    return cabinet(v, .48, .52, .92, 2)


MODULE = fitting("cold_twin", "Two-door fridge", "in_cold", make, "cab_brushed")
