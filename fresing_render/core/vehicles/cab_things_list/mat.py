"""Ribbed shoe mat."""
from . import Thing


def draw(d):
    d.box("BOOT MAT", "rubber", (208, 221, 6), (0, 0, 3), 3)
    for j in range(16):
        x = j*12-90
        d.pipe("DRAIN RIB", "grey", [(x, -98, 6), (x+7, 0, 6), (x, 98, 6)], 2.2, 6)
    for s in (-1, 1):
        d.box("MAT EDGE", d.tint, (196, 5, 9), (0, s*106, 6), 2)


THING = Thing("Ribbed shoe mat", "floor", (212, 229, 14), draw)
