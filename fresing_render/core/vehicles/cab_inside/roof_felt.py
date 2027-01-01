"""Full detail · Felt shell."""
from ._roof import lining
from ._furniture import fitting


def make(v):
    return lining(v, lambda x, y: .016)


MODULE = fitting("roof_felt", "Felt shell", "in_roof", make, "cab_felt")
