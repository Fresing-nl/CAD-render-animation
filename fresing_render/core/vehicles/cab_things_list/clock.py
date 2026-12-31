"""Travel clock."""
from math import cos, pi, sin

from . import Thing
from ._draw import print_on


def draw(d):
    d.box("CLOCK FOOT", d.tint, (44, 71, 16), (0, 0, 8), 4)
    d.pipe("CASE", "cab_nickel", [(-16, 0, 48), (16, 0, 48)], 40, 24)
    d.pipe("DIAL", "cab_cream", [(-17, 0, 48), (-16, 0, 48)], 36, 24)
    for i in range(12):
        a = i*pi/6
        d.pipe("HOUR", "cab_ink", [(-17.45, r*cos(a), 48+r*sin(a)) for r in (28, 33)], .63)
    d.pipe("HANDS", "cab_ink", [(-19, 15, 58), (-19, 0, 48), (-19, -20, 64)], 1.5)
    d.pipe("HUB", "cab_claret", [(-19, 0, 48), (-22, 0, 48)], 3)
    for i in range(60):
        if i%5:
            a = i*pi/30
            d.pipe("MINUTE TICK", "black", [(-17.2, r*cos(a), 48+r*sin(a)) for r in (31, 33)], .29, 4)
    for word, y, z in (("12", 0, 71), ("3", -24, 48), ("6", 0, 25), ("9", 24, 48)):
        print_on(d, word, "cab_ink", (-17.1, y, z), 11, 7)
    d.pipe("SECOND HAND", "cap_red", [(-20, -8, 52), (-20, 25, 35)], .52)
    d.pipe("CRYSTAL", "clear", [(-23, 0, 48), (-22.4, 0, 48)], 36, 24)
    d.lathe("BEZEL", "steel", [(35, -23.5), (37, -23.5), (40, -17), (40, -15), (35, -15)], (0, 0, 48), "x", True)
    d.pipe("ALARM KEY", "black", [(0, 0, 86), (0, 0, 91)], 6)


THING = Thing("Travel clock", "dash centre outer console bunk", (51, 91, 92), draw)
