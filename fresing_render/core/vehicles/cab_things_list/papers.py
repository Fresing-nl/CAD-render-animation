"""Waybills."""
from . import Thing


def draw(d):
    for j in range(4):
        d.box("DELIVERY NOTE", "paper", (100, 162, 1), (j, 2*j-4, 2+j), 0)
    for j in range(8):
        d.box("RULE", "grey", (1, 78+j*6, .2), (25-8*j, 18-j*3, 5.6), 0)
    d.box("HEADING", d.tint, (9, 56, .2), (42, 45, 5.6), 0)
    d.pipe("PAPER CLIP", "steel", [(22, 61, 6), (49, 61, 6), (50, 70, 6), (26, 70, 6), (26, 65, 6), (42, 65, 6)], .8)


THING = Thing("Waybills", "dash console bunk", (109, 175, 12), draw)
