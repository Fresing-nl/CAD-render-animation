"""Coffee maker."""
from . import Thing
from ._draw import print_on, screw


def draw(d):
    d.box("CARAFE BASE", "bezel", (175, 136, 22), (-7, 0, 11), 9, 3)
    d.box("WATER RESERVOIR", "case_black", (60, 127, 210), (43, 0, 116), 17, 3)
    d.box("BREW HEAD", "black", (166, 133, 65), (-10, 0, 211), 14, 3)
    d.box("BRUSHED TRIM", "cab_nickel", (5, 107, 40), (-92, 0, 211), 2)
    d.lathe("FILTER", "bezel", [(0, 150), (32, 150), (50, 180), (0, 180)], (-40, 0, 0))
    d.lathe("THERMAL POT", "steel", [(0, 21), (40, 21), (49, 30), (49, 100), (38, 121), (0, 121)], (-39, 0, 0))
    d.lathe("POT LID", "black", [(0, 117), (41, 117), (42, 127), (12, 132), (10, 141), (0, 141)], (-39, 0, 0))
    d.pipe("POT GRIP", "bezel", [(-39, 38, 114), (-39, 65, 110), (-39, 70, 96), (-39, 69, 54), (-39, 44, 44)], 7, 12)
    for y in (-32, 0, 32):
        d.pipe("BREW KEY", d.tint, [(-94, y, 211), (-98, y, 211)], 10, 16)
    for k in range(6):
        d.box("WATER LEVEL", "cab_cream", (17, 1, 1), (40, -64, 54+17*k), 0)
    d.box("LIFT LID", "blackpaint", (155, 125, 3), (-10, 0, 244), 1.4)
    for y in (-37, 37):
        d.pipe("LID PIVOT", "steel", [(66, y-10, 242), (66, y+10, 242)], 3)
    for y, word in zip((-32, 0, 32), ("I", "II", "O")):
        print_on(d, word, "paper", (-98, y, 211), 10, 9)
    for y in (-49, 49):
        screw(d, (-94.5, y, 211))
    d.box("LEVEL WINDOW", "glass", (25, 2, 115), (40, -63, 98))
    d.pipe("SPOUT", "black", [(-72, 0, 120), (-88, 0, 127)], 5)
    d.lathe("POT COLLAR", "blackpaint", [(45, 99), (49, 99), (48, 104), (44, 104)], (-39, 0, 0), loop=True)


THING = Thing("Coffee maker", "console", (201, 165, 248), draw, powered=True)
