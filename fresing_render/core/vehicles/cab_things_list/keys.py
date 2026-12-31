"""Spare keys."""
from . import Thing


def draw(d):
    d.lathe("KEY RING", "cab_nickel", [(16, 2), (18, 2), (18, 5), (16, 5)], (0, 21, 0), loop=True)
    for i in (-1, 1):
        d.box("KEY BOW", d.tint, (21, 22, 6), (i*13, 8, 5), 3)
        d.box("KEY BLADE", "steel", (10, 46, 4), (i*13, -24, 4))
        for j in range(4):
            d.box("KEY TOOTH", "steel", (7+j%2*4, 4, 3), (i*19, -41+6*j, 4), 0)
    d.box("TAG", "cab_honey", (28, 25, 6), (0, 49, 5), 3)


THING = Thing("Spare keys", "dash centre outer console bunk", (85, 132, 15), draw)
