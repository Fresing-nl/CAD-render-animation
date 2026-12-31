"""Scalloped fringe."""
from math import cos, pi, sin

from . import Thing
from ._draw import finish, stitch


def draw(d):
    d.box("PELMET RAIL", "cab_nickel", (16, 472, 8), (0, 0, 86), 2)
    d.box("VELVET", finish("cab_velour", "wear_red"), (3, 469, 39), (0, 0, 65), 2)
    for j in range(5):
        y = (j-2)*93
        arc = [(0, y+46*cos(i*pi/12), 50-26*sin(i*pi/12)) for i in range(13)]
        d.panel("SCALLOP", d.tint, [(b, c) for a, b, c in arc], -1.5, 1.5)
        d.pipe("GOLD BRAID", "cab_honey", arc, 1.9)
        for a, b, c in arc[1:-1:2]:
            d.pipe("TASSEL", "cab_cream", [(a,b,c), (a,b,c-19)], 2, 6)
            d.lathe("KNOT", "brass", [(0, -4), (2.6,-4), (2.6,-1), (0,-1)], (a,b,c), sides=8)
            for s in (-1, 1):
                d.pipe("TASSEL THREAD", "cab_honey", [(a,b,c-3), (a+1,b+3*s,c-18)], .7, 4)
    stitch(d, (-1.6, -225, 76), (-1.6, 225, 76), pitch=6)


THING = Thing("Scalloped fringe", "header visor", (37, 480, 91), draw)
