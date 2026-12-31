"""Bud the seedling."""
from . import Thing


def draw(d):
    d.oval("PLUSH BODY", d.tint, (34, 38, 40), (0, 0, 43))
    d.oval("BELLY", "cab_cream", (12, 24, 23), (-23, 0, 35))
    for s in (-1, 1):
        d.oval("FOOT", "cab_honey", (19, 14, 9), (-11, s*19, 9))
        d.oval("GLASS EYE", "gloss", (6, 6, 7), (-29, 13*s, 58))
        d.oval("CATCHLIGHT", "paper", (1.5, 1.5, 1.5), (-34, s*13+1, 61))

        d.oval("LEAF", "mark_green", (10, 17, 9), (0, 16*s, 96))
    d.pipe("STEM", "mark_green", [(0, 0, 76), (0, 0, 100)], 4)
    d.pipe("SMILE", "cab_claret", [(-34, -6, 42), (-36, 0, 39), (-34, 6, 42)], 1.5)


THING = Thing("Bud the seedling", "dash centre outer console bunk", (81, 92, 115), draw)
