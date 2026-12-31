"""Phone cradle."""
from . import Thing


def draw(d):
    w = 108-29
    d.box("SUCTION FOOT", "rubber", (57, 64, 9), (0, 0, 5), 4)
    d.pipe("ADJUSTABLE ARM", "cab_nickel", [(8, 0, 7), (15, 0, 58), (0, 0, 72)], 7, 12)
    d.oval("BALL JOINT", "black", (12, 12, 12), (0, 0, 72))
    d.box("DEVICE CASE", d.tint, (13, w, 113), (-14, 0, 76), 6, 3)
    d.box("DISPLAY", "gloss", (1, w-7, 101), (-21, 0, 76), .4)
    for s in (-1, 1):
        d.box("CLAMP", "black", (26, 7, 27), (-12, s*w/2, 67), 3)
        d.box("GRIP LINER", "rubber", (6, 10, 20), (-23, s*(w/2-3), 67), 1)
    d.box("EARPIECE", "steel", (1, 14, 2), (-21, 0, 129), 0)
    d.pipe("ROUTE", "cab_sky", [(-22, -21, 41), (-22, -5, 54), (-22, -5, 85), (-22, 23, 100)], 1)
    d.pipe("POSITION", "cab_honey", [(-22, -5, 61), (-23, -5, 61)], 4, 12)
    d.lamp("cab_phone", [q for q in d.parts if q.name == "ROUTE"], (.22, .71, 1.))


THING = Thing("Phone cradle", "centre dash outer console", (80, 108, 136), draw, powered=True)
