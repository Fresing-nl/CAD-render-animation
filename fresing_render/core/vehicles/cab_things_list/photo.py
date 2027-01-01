"""Framed island picture."""
from . import Thing
from ._draw import screw, finish


def draw(d):
    d.box("EASEL BASE", finish("cab_oak", "wood"), (52, 124, 9), (0, 0, 5), 3)
    d.box("FRAME", d.tint, (10, 144, 106), (0, 0, 60), 4)
    d.box("MOUNT", "paper", (1, 131, 95), (-5, 0, 60), 0)
    d.box("SKY", "cab_sky", (1, 120, 84), (-6, 0, 60), 0)
    d.pipe("SETTING SUN", "cab_honey", [(-6.5, 22, 75), (-6.6, 22, 75)], 15, 24)
    d.panel("ISLAND", "cab_ocean", [(-60, 35), (-21, 86), (4, 63), (17, 68), (60, 35)], -6.7, -6.6)
    d.box("SEA", "cab_ink", ( .12, 120, 23), (-6.72, 0, 30), 0)
    for j in range(4):
        d.box("SUN GLINT", "cab_cream", (.1, 19-j*4, 1), (-6.84, 24, 38-4*j), 0)
    for y in (-68, 68):
        screw(d, (-5, y, 60))
        d.box("FRAME REBATE", "brass", (2, 1.7, 96), (-5, y, 60), .6)
    d.pipe("REAR PROP", "steel", [(2, 0, 74), (23, 0, 11), (23, 0, 8)], 1.8)
    d.box("GLAZING", "clear", (.7, 128, 93), (-7.15, 0, 60), .3)


THING = Thing("Framed island picture", "dash centre outer console bunk", (61, 153, 117), draw)
