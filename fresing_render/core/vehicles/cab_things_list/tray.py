"""Divided tray."""
from . import Thing


def draw(d):
    d.box("TRAY BED", "rubber", (119, 264, 6), (0, 0, 3), 2)
    for s in (-1, 1):
        d.box("END WALL", d.tint, (118, 5, 23), (0, s*130, 13), 2)
        d.box("TRAY RIM", d.tint, (5, 259, 23), (s*57, 0, 13), 2)
    d.box("DIVIDER", "grey", (112, 3, 18), (0, 46, 14))
    for j in range(8):
        d.box("ANTI SLIP RIB", "seat", (3, 156, 2), (-42+12*j, -40, 6), .8, 1)


THING = Thing("Divided tray", "dash console bunk", (124, 272, 29), draw)
