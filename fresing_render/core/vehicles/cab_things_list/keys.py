"""Spare keys."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.lathe("KEY RING", "cab_nickel", [(16, 2), (18, 2), (18, 5), (16, 5)], (0, 21, 0), loop=True)
    for i in (-1, 1):
        d.box("KEY BOW", d.tint, (21, 22, 6), (i*13, 8, 5), 3)
        d.box("KEY BLADE", "steel", (10, 46, 4), (i*13, -24, 4))
        for j in range(4):
            d.box("KEY TOOTH", "steel", (7+j%2*4, 4, 3), (i*19, -41+6*j, 4), 0)
        d.box("MILLED GROOVE", "dark", (1.3, 40, .1), (i*12, -25, 6), 0)
        d.lathe("EYELET", "brass", [(2, 7), (3, 7), (3, 8.5), (2, 8.5)], (i*12, 12, 0), loop=True)
        d.pipe("EYE", "dark", [(i*12, 12, 8), (i*12, 12, 8.2)], 2)
    d.box("TAG", "cab_honey", (28, 25, 3), (0, 49, 5), 1)
    print_on(d, "08", "black", (0, 49, 6.5), 16, 11, "top")


THING = Thing("Spare keys", "dash centre outer console bunk", (85, 132, 15), draw)
