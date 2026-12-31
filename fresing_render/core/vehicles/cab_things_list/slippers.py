"""Pair of slippers."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    for s in (-1, 1):
        y = s*48
        d.oval("SLIPPER SOLE", "rubber", (103, 44, 9), (0, y, 9))
        d.oval("WOOL LINING", "cab_cream", (99, 42, 9), (0, y, 16))
        d.oval("SLIPPER TOE", "cab_felt", (55, 43, 30), (47, y, 39))
        d.pipe("FUR EDGE", d.tint, [(17, y+41*cos(t*pi/12), 22+45*sin(t*pi/12)) for t in range(13)], 6, 10)


THING = Thing("Pair of slippers", "bunk floor", (213, 192, 79), draw)
