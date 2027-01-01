"""Full detail · Dropped speaker console."""
import numpy as np
from ._roof import lining
from ._furniture import fitting


def make(v):
    return lining(v, lambda x, y: .016+.05*np.clip((.65-abs(y))/.07, 0, 1), audio=True)


MODULE = fitting("roof_audio", "Dropped speaker console", "in_roof", make, "cab_grained")
