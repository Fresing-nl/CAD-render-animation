"""Sunglasses."""
from math import cos, pi, sin

from . import Thing
from ._draw import screw


def draw(d):
    for s in (-1, 1):
        y = s*34
        d.oval("SMOKED LENS", "gloss", (25, 30, 2.7), (0, y, 8))
        d.pipe("WIRE RIM", "cab_nickel", [(25*cos(i*pi/16), y+30*sin(i*pi/16), 8) for i in range(32)], 1.1, loop=True)
        d.pipe("FOLDED TEMPLE", d.tint, [(0, 64*s, 9), (3, 69*s, 17), (8*s, -36*s, 20), (17*s, -58*s, 21)], 1.4)

        d.box("HINGE", "brass", (6, 4, 8), (1,65*s,12), 1.4)
        screw(d, (1,65*s,16), (0,0,1), 1.6)
        d.oval("NOSE PAD", "clear", (6, 2, 3.5), (-5,s*7,12))
        d.pipe("TEMPLE SLEEVE", "case_black", [(8*s,-36*s,20), (17*s,-58*s,21)], 2.7, 8)
    d.pipe("BRIDGE", "cab_nickel", [(0,-6,9), (0,0,14), (0,6,9)], 1.4)
    for q in d.parts:
        q.V[:, 2] -= .0033


THING = Thing("Sunglasses", "dash centre outer console bunk", (68, 155, 32), draw)
