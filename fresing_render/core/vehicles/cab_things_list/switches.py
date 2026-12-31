"""Auxiliary switches."""
from . import Thing


def draw(d):
    d.box("SWITCH BOX", "bezel", (61, 170, 52), (-9, 0, 26), 5)
    for j in range(-3, 4):
        y = 22*j
        d.box("ROCKER", "grey", (7, 18, 36), (-39, y, 26), 3)
        d.box("ROCKER MARK", "cab_cream", (1, 3, 7), (-42, y, 34), .4, 1)
        d.box("WITNESS", d.tint, (1, 12, 3), (-42, y, 15), .4, 1)
    d.lamp("cab_switch", [q for q in d.parts if q.name == "WITNESS"])


THING = Thing("Auxiliary switches", "centre dash outer console", (85, 192, 57), draw, powered=True)
