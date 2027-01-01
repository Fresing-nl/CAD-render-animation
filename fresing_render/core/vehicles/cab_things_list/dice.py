"""Hanging dice."""
from . import Thing
from ._draw import finish, binding


def draw(d):
    d.swing(148)
    for s in (-1, 1):
        y, z = 27*s, 52+18*s
        d.pipe("CORD", "cab_cream", [(0, 0, 148), (0, .7*y, z+51), (0, y, z+16)], 1.5)
        d.box("FELT DIE", finish("cab_plush", "wear_red"), (45, 45, 45), (0, y, z), 8, 2)
        for a in (-1, 1):
            for j in (-1, 0, 1):
                d.pipe("SPOT", "cab_cream", [(a*22, y+j*11, z+j*s*11), (a*23, y+j*11, z+j*s*11)], 3.6)
            for k in (-1, 1):
                d.pipe("SPOT", "cab_cream", [(k*9, y+a*22, z+k*9), (k*9, y+a*23, z+k*9)], 3.6)
        binding(d, "DIE SEAM", d.tint, 45, 45, z, 8, .65, (0, y))
        d.pipe("LANYARD EYE", "brass", [(0,y,z+22), (0,y,z+24)], 4, 9)
        for k in (-1, 1):
            d.pipe("TOP SPOT", "bag", [(k*9,y+k*9,z+22), (k*9,y+k*9,z+22.9)], 3.4)


THING = Thing("Hanging dice", "pillar header visor", (52, 145, 151), draw, swings=True)
