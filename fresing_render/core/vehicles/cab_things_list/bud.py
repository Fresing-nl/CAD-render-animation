"""Bud the seedling."""
from . import Thing
from ._draw import finish, stitch


def draw(d):
    d.oval("PLUSH BODY", finish("cab_plush", "wear_blue"), (34, 38, 40), (0, 0, 43))
    d.oval("BELLY", "cab_cream", (12, 24, 23), (-23, 0, 35))
    for s in (-1, 1):
        d.oval("FOOT", d.tint, (19, 14, 9), (-11, s*19, 9))
        d.oval("GLASS EYE", "gloss", (6, 6, 7), (-29, 13*s, 58))
        d.oval("CATCHLIGHT", "paper", (1.5, 1.5, 1.5), (-34, s*13+1, 61))

        d.oval("LEAF", "mark_green", (10, 17, 9), (0, 16*s, 96))
    d.pipe("STEM", "mark_green", [(0, 0, 76), (0, 0, 100)], 4)
    d.pipe("SMILE", "cab_claret", [(-34, -6, 42), (-36, 0, 39), (-34, 6, 42)], 1.5)
    d.pipe("BROW SEAM", "wear_dark", [(-33,0,49), (-30,0,61), (-22,0,73), (-12,0,80), (0,0,83)], .7, 5)
    for s in (-1, 1):
        d.pipe("LEAF VEIN", "leaf_green", [(-9,0,96), (-10, s*14, 96), (-6,s*29,96)], .8, 6)
        d.pipe("CHEEK", "wear_red", [(-30, 18*s, 48), (-31, 18*s, 48)], 3.8, 10)
        stitch(d, (-35.1, s*2, 35), (-34.5, s*9, 35), pitch=3)


THING = Thing("Bud the seedling", "dash centre outer console bunk", (81, 92, 115), draw)
