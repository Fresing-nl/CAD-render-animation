"""Waybills."""
from . import Thing
from ._draw import folded, print_on


def draw(d):
    for j in range(5):
        folded(d, "DELIVERY NOTE", "plate_white", 14, 10, lambda u,v: (
            (u-.5)*99+1-j*.4, (v-.5)*161+j-2,
            2+j*.24+(1-u)**7*v**5*(3+j)), .15)
    d.box("HEADING", d.tint, (13, 76, .2), (36, 26, 3.18), 0)
    print_on(d, "DISPATCH", "paper", (36, 26, 3.28), 57, 9, "top")
    print_on(d, "4318", "cab_ink", (36, -44, 3.12), 28, 8, "top")
    for i in range(9):
        d.box("FORM RULE", "grey", (.34, 128, .15), (22-6*i, 0, 3.15), 0)
    for y in (-64, -40, 35, 64):
        d.box("FORM COLUMN", "grey", (48, .3, .15), (-2, y, 3.16), 0)
    for j in range(16):
        d.box("BAR CODE", "cab_ink", (8, .45+.45*(j%3), .13), (-37, -61+j*2, 3.13), 0)
    d.pipe("PAPER CLIP", "steel", [(32, 68, 3.3), (49, 68, 3.3), (51, 70, 3.3),
           (50, 76, 3.3), (27, 76, 3.3), (25, 74, 3.3), (26, 71, 3.3), (41, 71, 3.3)], .52)


THING = Thing("Waybills", "dash console bunk", (109, 175, 12), draw)
