"""Full detail · Recessed tray."""
import numpy as np
from ._roof import lining
from ._furniture import fitting


def make(v):
    def depth(x, y):
        rim = np.clip((abs(y)-.54)/.08, 0, 1)
        return .015+.04*rim
    return lining(v, depth)


MODULE = fitting("roof_tray", "Recessed tray", "in_roof", make, "cab_microfibre")
