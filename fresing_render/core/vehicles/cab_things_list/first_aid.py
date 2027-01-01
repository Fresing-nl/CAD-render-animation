"""First aid kit."""
from . import Thing
from ._draw import print_on, screw


def draw(d):
    d.box("FIRST AID CASE", "mark_green", (81, 194, 129), (0, 0, 65), 9, 2)
    for s in (-1, 1):
        d.box("CROSS", "paper", (1, 62, 18), (s*41, 0, 64))
        d.box("CROSS STEM", "paper", (1.1, 18, 62), (s*41, 0, 64))
        d.box("CATCH", d.tint, (28, 27, 8), (0, s*65, 130), 3)
        d.pipe("LATCH AXLE", "steel", [(-15, s*65, 134), (15, s*65, 134)], 1.65)
        d.box("CASE JOINT", "dark", (1.6, 1, 104), (0, s*97, 65), .45)
        screw(d, (-40.5, s*84, 111))
    d.pipe("CARRY HANDLE", "black", [(0, -38, 129), (0, -35, 136), (0, 35, 136), (0, 38, 129)], 3)
    print_on(d, "FIRST AID", "sign_white", (-40.55, 0, 109), 95, 12)


THING = Thing("First aid kit", "wall console bunk", (93, 206, 140), draw)
