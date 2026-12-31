"""Piped cushion."""

import numpy as np

from . import Thing
from ._draw import binding, finish, stitch


def draw(d):
    d.box("PILLOW CORE", finish("cab_basket", "cloth"), (300, 360, 121), (0, 0, 62), 53, 5)
    for q in d.parts:
        x, y, z = q.V.T
        z += .009*np.sin(x*18+1.6)*np.cos(y*12)*np.maximum(0, z/.123)
    for z, mat, r in ((60, d.tint, 3), (66, "cab_cream", .8)):
        binding(d, "PIPING", mat, 300, 360, z, 53, r)
    for y in (-60, 60):
        d.oval("COVERED BUTTON", d.tint, (10, 10, 4), (0, y, 123))
        stitch(d, (0, y-4, 127), (0, y+4, 127))


THING = Thing("Piped cushion", "bunk", (317, 375, 135), draw)
