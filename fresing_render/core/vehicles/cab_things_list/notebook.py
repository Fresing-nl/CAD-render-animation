"""Coil notebook."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.box("NOTEBOOK", "paper", (110, 161, 17), (0, 0, 9), .6)
    d.box("COVER", d.tint, (112, 165, 1), (0, 0, 18))
    d.box("LABEL", "cab_cream", (29, 77, 1), (21, 0, 19), .4)
    for j in range(-5, 6):
        d.lathe("BINDING", "steel", [(10, -.45), (11, -.45), (11, .45), (10, .45)], (49, j*14, 12), "y", True)
    print_on(d, "LOG  04", "cab_ink", (21, 0, 19.5), 57, 12, "top")
    d.box("ELASTIC", "black", (8, 166, 1), (-38, 0, 19), .4)
    for z in (4, 7, 11, 13, 15):
        d.box("PAGE GROUP", "trim", (.1, 153, .24), (-55, 0, z), 0)


THING = Thing("Coil notebook", "dash console bunk", (125, 177, 29), draw)
