"""Clip board."""
from . import Thing
from ._draw import print_on, screw


def draw(d):
    d.box("BOARD", "wood", (230, 170, 7), (0, 0, 4), 1.2)
    d.box("SHEET", "paper", (210, 149, 2), (0, 0, 8))
    d.box("SPRING CLIP", "cab_nickel", (21, 73, 9), (96, 0, 12), 3)
    for j in range(12):
        d.box("FORM LINE", "grey", (.38, 116, .2), (69-13*j, 0, 9.1), 0)
    d.pipe("BALLPOINT", d.tint, [(-63, -77, 12), (65, -77, 12)], 4, 10)
    d.pipe("SPRING HINGE", "steel", [(96, -40, 16), (96, 40, 16)], 2.4)
    for y in (-27, 27):
        screw(d, (101, y, 16.5), (0, 0, 1))
    for y in (-58, -37, 46, 58):
        d.box("FORM COLUMN", "grey", (130, .4, .18), (-9, y, 9.12), 0)
    print_on(d, "CHECK LIST", d.tint, (76, 0, 9), 82, 9, "top")
    d.lathe("NIB", "steel", [(0, -75), (.5, -75), (4, -62), (0, -62)], (0,-77,12), "x")
    d.pipe("PEN CLIP", "steel", [(64, -77, 15), (62, -77, 18), (33, -77, 17)], 1)


THING = Thing("Clip board", "console bunk", (239, 178, 22), draw)
