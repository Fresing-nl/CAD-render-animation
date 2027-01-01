"""Full detail · Strapped cool box."""
from ._cold import box
from ._furniture import fitting


def make(v):
    return box(v, True)


MODULE = fitting("cold_portable", "Strapped cool box", "in_cold", make, "cab_pebble")
