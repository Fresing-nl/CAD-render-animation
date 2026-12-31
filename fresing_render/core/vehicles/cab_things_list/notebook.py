"""Coil notebook."""
from . import Thing


def draw(d):
    d.box("NOTEBOOK", "paper", (110, 161, 17), (0, 0, 9), 3)
    d.box("COVER", d.tint, (112, 165, 2), (0, 0, 18))
    d.box("LABEL", "cab_cream", (29, 77, 1), (21, 0, 19), .4)
    for j in range(-5, 6):
        d.lathe("BINDING", "steel", [(10, -1), (12, -1), (12, 1), (10, 1)], (49, j*14, 12), "y", True)


THING = Thing("Coil notebook", "dash console bunk", (125, 177, 29), draw)
