"""Travel wallet."""
from . import Thing
from ._draw import stitch, finish


def draw(d):
    d.box("LEATHER FOLD", finish("cab_smooth", "box_brown"), (110, 22, 79), (0, 0, 40), 5)
    d.box("BANK CARD", d.tint, (89, .8, 50), (0, 0, 60), .35)
    d.box("INNER POCKET", "bin_brown", (102, 3, 72), (0, -11, 38), 1.3)
    for s in (-1, 1):
        d.box("TAB", "case_black", (32, 3, 22), (36, 13*s, 39))
        d.pipe("PRESS STUD", "brass", [(31, 14*s, 39), (31, 15*s, 39)], 5)
    for z in (7, 68):
        stitch(d, (-44, -12.6, z), (44, -12.6, z))
    stitch(d, (-46, -12.6, 8), (-46, -12.6, 67))


THING = Thing("Travel wallet", "pocket dash console bunk", (119, 41, 87), draw)
