"""Full detail · Straight pelmet."""
from ._curtain import pelmet
from ._furniture import fitting


def make(v):
    return pelmet(v, False)


MODULE = fitting("curtain_band", "Straight pelmet", "in_curtains", make, "cab_plush")
