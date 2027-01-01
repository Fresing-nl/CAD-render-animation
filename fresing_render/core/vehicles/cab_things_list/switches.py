"""Auxiliary switches."""
from . import Thing
from ._draw import screw, print_on


def draw(d):
    d.box("SWITCH BOX", "bezel", (61, 170, 52), (-9, 0, 26), 5)
    for j in range(-3, 4):
        y = 22*j
        d.box("ROCKER", "grey", (6, 18, 36), (-38.7, y, 26), 3)
        d.box("ROCKER MARK", "cab_cream", (1, 3, 7), (-41.3, y, 34), .4, 1)
        d.box("WITNESS", d.tint, (1, 12, 3), (-41.3, y, 15), .4, 1)
        print_on(d, str(j+4), "sign_white", (-41.7, y, 24), 6, 8)
        d.box("SEPARATOR", "black", (5, 1, 39), (-39, y+10, 26), .4, 1)
    d.lamp("cab_switch", [q for q in d.parts if q.name == "WITNESS"])
    for y in (-80,80):
        for z in (6,46):
            screw(d, (-39.5,y,z))


THING = Thing("Auxiliary switches", "centre dash outer console", (85, 192, 57), draw, powered=True)
