"""Full detail · Buttoned ceiling."""
from ._roof import lining
from ._furniture import fitting


def make(v):
    return lining(v, lambda x, y: .029, buttons=True)


MODULE = fitting("roof_button", "Buttoned ceiling", "in_roof", make, "cab_suede")
