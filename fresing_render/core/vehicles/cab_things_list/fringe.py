"""Scalloped fringe."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    d.box("PELMET RAIL", "cab_nickel", (16, 472, 8), (0, 0, 86), 2)
    d.box("VELVET", d.tint, (6, 469, 39), (0, 0, 65), 2)
    for j in range(5):
        y = (j-2)*93
        arc = [(0, y+46*cos(i*pi/12), 50-26*sin(i*pi/12)) for i in range(13)]
        d.panel("SCALLOP", d.tint, [(b, c) for a, b, c in arc], -3, 3)
        d.pipe("GOLD BRAID", "cab_honey", arc, 3)
        for a, b, c in arc[1:-1:2]:
            d.pipe("TASSEL", "cab_cream", [(a,b,c), (a,b,c-19)], 2, 6)


THING = Thing("Scalloped fringe", "header visor", (37, 480, 91), draw)
