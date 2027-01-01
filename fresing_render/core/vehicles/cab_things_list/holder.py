"""Cup holder."""
from math import cos, pi, sin

from . import Thing
from ._draw import screw


def draw(d):
    d.lathe("RUBBER WELL", "black", [(0, 0), (46, 0), (47, 7), (44, 63), (40, 63), (38, 8), (0, 8)])
    d.lathe("CHROME BEAD", "chrome", [(40, 61), (45, 61), (45, 63.5), (40, 63.5)], loop=True)
    for a in (0, 2*pi/3, 4*pi/3):
        d.pipe("SPRING FINGER", d.tint, [(r*cos(a), r*sin(a), z) for r, z in ((40, 52), (33, 37), (38, 14))], 4)
        screw(d, (38*cos(a), 38*sin(a), 51), (-cos(a), -sin(a), 0))
        d.pipe("FIN PAD", "grey", [(35*cos(a), 35*sin(a), 45), (33*cos(a), 33*sin(a), 33)], 4.5)
    for r in (12, 21, 29):
        d.lathe("DRAIN BEAD", "grey", [(r, 8), (r+1, 9), (r+2, 8)], loop=True)


THING = Thing("Cup holder", "dash centre outer console bunk", (99, 99, 68), draw)
