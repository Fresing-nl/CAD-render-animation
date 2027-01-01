"""Full detail · Tunnel chest."""
from ._cold import box
from ._furniture import fitting


def make(v):
    return box(v, False)


MODULE = fitting("cold_chest", "Tunnel chest", "in_cold", make, "cab_stipple")
