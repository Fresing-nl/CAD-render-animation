"""Sunglasses."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    for s in (-1, 1):
        y = s*34
        d.oval("SMOKED LENS", "gloss", (25, 30, 5), (0, y, 8))
        d.pipe("WIRE RIM", "cab_nickel", [(25*cos(i*pi/16), y+30*sin(i*pi/16), 8) for i in range(32)], 2, loop=True)
        d.pipe("FOLDED TEMPLE", d.tint, [(0, 64*s, 9), (3, 69*s, 17), (8*s, -36*s, 20), (17*s, -58*s, 21)], 2.5)
    d.pipe("BRIDGE", "cab_nickel", [(0, -6, 9), (0, 0, 14), (0, 6, 9)], 2)


THING = Thing("Sunglasses", "dash centre outer console bunk", (68, 155, 32), draw)
