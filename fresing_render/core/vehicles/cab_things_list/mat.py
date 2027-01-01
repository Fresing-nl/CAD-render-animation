"""Ribbed shoe mat."""
from . import Thing
from ._draw import binding, screw


def draw(d):
    d.box("BOOT MAT", "rubber", (208, 221, 6), (0, 0, 3), 3)
    for j in range(16):
        x = j*12-90
        d.pipe("DRAIN RIB", "case_black", [(x, -98, 6), (x+7, 0, 6), (x, 98, 6)], 1.5, 6)
    for s in (-1, 1):
        d.box("MAT EDGE", d.tint, (196, 5, 9), (0, s*106, 6), 2)
    binding(d, "BOUND PERIMETER", "dark", 202, 213, 7, 9, 2)
    for y in (-76, 76):
        d.pipe("FIXING SOCKET", "black", [(-84,y,6), (-84,y,9)], 7, 12)
        screw(d, (-84, y, 9), (0, 0, 1), 4)
    for i in range(6):
        d.box("HEEL GROOVE", "black", (5, 71, 2), (36+i*9, 0, 9), .8)


THING = Thing("Ribbed shoe mat", "floor", (212, 229, 14), draw)
