"""Clip board."""
from . import Thing


def draw(d):
    d.box("BOARD", "wood", (230, 170, 7), (0, 0, 4), 3)
    d.box("SHEET", "paper", (210, 149, 2), (0, 0, 8))
    d.box("SPRING CLIP", "cab_nickel", (21, 73, 9), (96, 0, 12), 3)
    for j in range(12):
        d.box("FORM LINE", "grey", (1, 116, .2), (69-13*j, 0, 9.1), 0)
    d.pipe("BALLPOINT", d.tint, [(-63, -77, 12), (65, -77, 12)], 4, 10)


THING = Thing("Clip board", "console bunk", (239, 178, 22), draw)
