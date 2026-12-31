"""Coffee maker."""
from . import Thing


def draw(d):
    d.box("CARAFE BASE", "bezel", (175, 136, 22), (-7, 0, 11), 9, 3)
    d.box("WATER RESERVOIR", d.tint, (60, 127, 210), (43, 0, 116), 17, 3)
    d.box("BREW HEAD", "black", (166, 133, 65), (-10, 0, 211), 14, 3)
    d.box("BRUSHED TRIM", "cab_nickel", (5, 107, 40), (-92, 0, 211), 2)
    d.lathe("FILTER", "bezel", [(0, 150), (32, 150), (50, 180), (0, 180)], (-40, 0, 0))
    d.lathe("THERMAL POT", "steel", [(0, 21), (40, 21), (49, 30), (49, 100), (38, 121), (0, 121)], (-39, 0, 0))
    d.lathe("POT LID", "black", [(0, 117), (41, 117), (42, 127), (12, 132), (10, 141), (0, 141)], (-39, 0, 0))
    d.pipe("POT GRIP", "bezel", [(-39, 38, 114), (-39, 65, 110), (-39, 70, 96), (-39, 69, 54), (-39, 44, 44)], 7, 12)
    for y in (-32, 0, 32):
        d.pipe("BREW KEY", d.tint, [(-94, y, 211), (-98, y, 211)], 10, 16)
    for k in range(6):
        d.box("WATER LEVEL", "cab_cream", (17, 1, 3), (40, -64, 54+17*k), 0)


THING = Thing("Coffee maker", "console", (201, 165, 248), draw, powered=True)
