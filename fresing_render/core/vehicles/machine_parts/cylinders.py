"""Hydraulic hoses for every machine (task 0908b).
Pressed ends, a smooth bend and a spiral against chafing."""
from __future__ import annotations


import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import drawn, pick, tube
from ..kit import Model
from ._kit import Shape


@drawn
def hose(v):
    n = pick(9 if v.r > .015 else 7, 5, 3)
    P = np.array(v.points)
    if X.near():
        P = X.straighter(X.K.through(P, .068)) if X.K.close() and len(P) > 2 else X.K.through(P, .12) if len(P) > 2 else P
    else:
        P = P[[k for k in range(len(P)) if k % 4 == 0 or k == len(P) - 1]]
    out = [tube("HOSE", "hose", P, v.r, n)]
    if v.r > .012:                                                    # a spiral against chafing over the bend
        out += X.sleeve(P, v.r, .24, .76)
    if X.K.close():
        for a, c in ((P[0], P[1]), (P[-1], P[-2])):
            d = (c - a) / np.linalg.norm(c - a)
            out += [tube("HOSE END", "zinc", [a, a + d * v.r * 3.6, a + d * v.r * 3.7], [v.r * 1.28, v.r * 1.28, v.r * 1.05], 8), tube("HOSE END", "zinc", [a - d * v.r * 1.3, a], v.r * 1.55, 6)]
    return Model(out)


MODULES = (Shape("hose", "Hose", hose, version=2, asks=("points", "r")),)
