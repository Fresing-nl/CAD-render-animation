"""Overnight bag."""
from . import Thing
from ._draw import finish, stitch, print_on


def draw(d):
    d.box("CANVAS BAG", finish("cab_twill", "cloth"), (242, 364, 155), (0, 0, 78), 39, 4)
    d.pipe("ZIPPER", "cab_nickel", [(0, -175, 130), (0, -139, 155), (0, 139, 155), (0, 175, 130)], 1.8)
    for y in (-83, 83):
        d.pipe("WEBBING", d.tint, [(-122, y, 42), (-122, y, 120), (-92, y, 159), (-28, y, 181), (28, y, 181), (92, y, 159), (122, y, 120), (122, y, 42)], 5, 10)
    d.box("POCKET", d.tint, (16, 131, 90), (-120, 0, 75), 8)
    d.box("BADGE", "cab_cream", (2, 48, 23), (-129, 0, 92))
    d.box("ZIP PULL", "steel", (10, 28, 2), (-5, -127, 157))
    d.box("PULL SLOT", "dark", (4, 12, .5), (-5, -128, 158))
    for y in (-83, 83):
        d.box("WEBBING ANCHOR", "case_black", (3, 27, 74), (-122, y, 81))
        for k in (-9, 9):
            stitch(d, (-123.6, y+k, 49), (-123.6, y+k, 114))
        d.pipe("RING", "steel", [(-124, y-11, 104), (-124, y-11, 121),
               (-124, y+11, 121), (-124, y+11, 104)], 2, 8, True)
    stitch(d, (-128.2, -54, 60), (-128.2, 54, 60))
    print_on(d, "CAB  07", "cab_ink", (-130, 0, 92), 39, 10)


THING = Thing("Overnight bag", "bunk", (275, 379, 192), draw)
