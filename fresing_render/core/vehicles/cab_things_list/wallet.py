"""Travel wallet."""
from . import Thing


def draw(d):
    d.box("LEATHER FOLD", "cab_walnut", (110, 22, 79), (0, 0, 40), 8)
    d.box("BANK CARD", d.tint, (89, 2, 50), (0, 0, 60), .8)
    for s in (-1, 1):
        d.box("TAB", "wood", (32, 4, 24), (36, 11*s, 39))
        d.pipe("PRESS STUD", "cab_nickel", [(31, 12*s, 39), (31, 15*s, 39)], 6)
        for k in range(12):
            d.box("STITCH", "cab_cream", (5, 1, 1), (-44+8*k, 11*s, 12), 0)


THING = Thing("Travel wallet", "pocket dash console bunk", (119, 41, 87), draw)
