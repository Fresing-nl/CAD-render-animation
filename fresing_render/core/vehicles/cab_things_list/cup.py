"""Stackable glazed mug, rolled rim and a return handle."""
from . import Thing


def draw(d):
    d.lathe("MUG", d.tint, [(0, 0), (27, 0), (29, 4), (34, 79), (33, 82), (30, 82), (29, 77), (25, 7), (0, 7)])
    d.lathe("COFFEE", "cab_walnut", [(0, 68), (30, 68), (30, 71), (0, 71)])
    d.pipe("MUG HANDLE", d.tint, [(0, 31, 65), (0, 48, 65), (0, 55, 58), (0, 53, 35), (0, 43, 24), (0, 28, 22)], 4, 12)


THING = Thing("Coffee cup", "dash centre outer console bunk", (78, 124, 86), draw)
