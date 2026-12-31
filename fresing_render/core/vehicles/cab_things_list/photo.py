"""Framed island picture."""
from . import Thing


def draw(d):
    d.box("EASEL BASE", "cab_walnut", (52, 124, 9), (0, 0, 5), 3)
    d.box("FRAME", d.tint, (10, 144, 106), (0, 0, 60), 4)
    d.box("MOUNT", "paper", (1, 131, 95), (-5, 0, 60), 0)
    d.box("SKY", "cab_sky", (1, 120, 84), (-6, 0, 60), 0)
    d.pipe("SETTING SUN", "cab_honey", [(-7, 22, 75), (-8, 22, 75)], 15, 24)
    d.panel("ISLAND", "cab_ocean", [(-60, 35), (-21, 86), (4, 63), (17, 68), (60, 35)], -9, -8)
    d.box("SEA", "cab_ink", (1, 120, 23), (-9, 0, 30), 0)
    for j in range(4):
        d.box("SUN GLINT", "cab_cream", (1, 19-j*4, 1), (-10, 24, 38-4*j), 0)


THING = Thing("Framed island picture", "dash centre outer console bunk", (61, 153, 117), draw)
