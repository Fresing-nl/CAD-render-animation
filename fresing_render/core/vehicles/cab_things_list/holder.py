"""Cup holder."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    d.lathe("RUBBER WELL", "black", [(0, 0), (46, 0), (47, 7), (44, 63), (40, 63), (38, 8), (0, 8)])
    d.lathe("CHROME BEAD", "chrome", [(40, 61), (45, 61), (45, 65), (40, 65)], loop=True)
    for a in (0, 2*pi/3, 4*pi/3):
        d.pipe("SPRING FINGER", d.tint, [(r*cos(a), r*sin(a), z) for r, z in ((40, 52), (33, 37), (38, 14))], 4)


THING = Thing("Cup holder", "dash centre outer console bunk", (99, 99, 68), draw)
