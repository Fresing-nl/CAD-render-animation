"""96. Two ballpoints held in elastic loops."""
from . import Thing


def draw(d):
    d.box("PEN PAD", "case_black", (147, 40, 3), (0, 0, 2), 1)
    for y, mat in ((-9, d.tint), (9, "case_red")):
        d.lathe("BALLPOINT", mat, [(0,-61), (5,-61), (5.5,48), (5,65), (0,65)], (0,y,9), "x", sides=12)
        d.lathe("POINT", "steel", [(0,-73), (.7,-73), (5,-61), (0,-61)], (0,y,9), "x", sides=10)
        d.pipe("CLICKER", "steel", [(64,y,9), (71,y,9)], 3, 10)
        d.pipe("CLIP", "steel", [(59,y,13),(57,y,17),(25,y,16),(22,y,14)], 1)
        for x in (-34, 6):
            d.lathe("ELASTIC", "wear_dark", [(5,x), (6.4,x), (6.4,x+7), (5,x+7)], (0,y,9), "x", True, 12)


THING = Thing("Pair of pens", "pocket console bunk", (153, 44, 20), draw)
