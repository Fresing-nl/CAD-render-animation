"""Tissue box."""
from . import Thing


def draw(d):
    d.box("CARTON", d.tint, (99, 191, 61), (0, 0, 31), 3)
    d.box("OPENING", "black", (29, 136, 2), (0, 0, 62))
    for j in range(4):
        d.panel("TISSUE", "paper", [(-52, 62), (-64+j*9, 96+j*6), (-4, 109-j*4), (45+j*7, 101), (54, 62)], -6+j*4, -5+j*4)
    for i in range(3):
        d.pipe("PETAL", "cab_cream", [(-50, 38+i*12, 22), (-51, 38+i*12, 22)], 4+i*2, 12)


THING = Thing("Tissue box", "dash centre outer console bunk", (104, 199, 119), draw)
