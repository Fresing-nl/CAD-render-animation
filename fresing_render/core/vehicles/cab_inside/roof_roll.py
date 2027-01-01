"""Full detail · Raised centre and side rolls."""
import numpy as np
from ._roof import lining
from ._furniture import fitting


def make(v):
    return lining(v, lambda x, y: .014+.055*np.exp(-((abs(y)-.62)/.116)**2))


MODULE = fitting("roof_roll", "Raised centre and side rolls", "in_roof", make, "cab_vinyl")
