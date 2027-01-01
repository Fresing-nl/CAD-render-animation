"""Work gloves."""
from . import Thing
from ._draw import stitch, finish, print_on


def draw(d):
    for s in (-1, 1):
        y = s*58
        d.box("LEATHER PALM", finish("cab_suede", "box_sand"), (88, 82, 28), (-19, y, 15), 13, 2)
        d.box("KNIT CUFF", d.tint, (41, 79, 24), (-76, y, 13), 8, 1)
        for j in range(4):
            length = (64, 77, 70, 53)[j]
            d.box("FINGER", finish("cab_suede", "box_sand"), (length, 19, 21), (18+length/2, y+s*(j*20-30), 13), 8, 1)
        d.pipe("THUMB", finish("cab_suede", "box_sand"), [(-36, y-s*31, 14), (3, y-s*48, 14), (29, y-s*45, 17)], 9, 8)
        stitch(d, (-42, y-17, 28.9), (10, y-17, 28.9))
        stitch(d, (-42, y+17, 28.9), (10, y+17, 28.9))
        for j in range(8):
            d.box("KNIT RIB", "wear_dark", (21, 2, 1.2), (-76, y-28+8*j, 25), .5, 1)
        d.box("SIZE TAB", "bag", (16, 26, 1), (-60, y, 28.5), 0)
        print_on(d, "10", "black", (-60, y, 29), 17, 10, "top")
        d.box("KNUCKLE PAD", "case_grey", (19, 64, 4), (9, y, 29), 2)


THING = Thing("Work gloves", "console bunk floor", (202, 216, 36), draw)
