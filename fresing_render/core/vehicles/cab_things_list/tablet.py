"""Tablet holder."""
from . import Thing
from ._draw import print_on, screw


def draw(d):
    w = 213-29
    d.box("SUCTION FOOT", "rubber", (57, 64, 9), (0, 0, 5), 4)
    d.pipe("ADJUSTABLE ARM", "cab_nickel", [(8, 0, 7), (15, 0, 58), (0, 0, 72)], 7, 12)
    d.oval("BALL JOINT", "black", (12, 12, 12), (0, 0, 72))
    d.box("DEVICE CASE", d.tint, (10, w, 113), (-15.5, 0, 76), 6, 3)
    d.box("DISPLAY", "gloss", (1, w-7, 101), (-21, 0, 76), .4)
    for s in (-1, 1):
        d.box("CLAMP", "black", (26, 7, 27), (-12, s*w/2, 67), 3)
        d.box("GRIP LINER", "rubber", (6, 10, 20), (-23, s*(w/2-3), 67), 1)
    d.box("EARPIECE", "steel", (1, 14, 2), (-21, 0, 129), 0)
    d.pipe("ROUTE", "cab_sky", [(-22, -21, 41), (-22, -5, 54), (-22, -5, 85), (-22, 23, 100)], 1)
    d.pipe("POSITION", "cab_honey", [(-22, -5, 61), (-23, -5, 61)], 4, 12)
    d.lamp("cab_tablet", [q for q in d.parts if q.name == "ROUTE"], (.22, .71, 1.))
    d.pipe("CAMERA", "grey", [(-21, -16, 129), (-21.7, -16, 129)], 2.2, 12)
    d.pipe("LENS", "gloss", [(-21.7, -16, 129), (-21.9, -16, 129)], 1.4)
    d.box("CHARGE PLUG", "black", (7, 12, 9), (-14, 0, 16))
    d.pipe("CHARGE LEAD", "case_black", [(-14,0,14), (-14,0,7), (-14,4,5),
           (-12,25,5), (-6,31,6), (0,32,14), (0,27,17), (0,0,16)], 1.45)
    d.box("INSTRUCTION", "sign_green", (.2, w-15, 15), (-21.60, 0, 116), 0)
    print_on(d, "850 m", "case_black", (-21.76, 0, 116), 34, 9)
    for s in (-1, 1):
        screw(d, (-25, s*w/2, 67))
    for k in range(-2,3):
        y = (w-22)*k/5
        d.pipe("SIDE STREET", "grey", [(-21.62, y-7, 31), (-21.62, y+10, 104)], .45, 5)
    d.box("SIDEBAR", "cab_ink", (.36, 47, 76), (-22.2, 64, 69), 0)
    for i, t in enumerate(("08.15", "26 km", "EXIT 4")):
        print_on(d, t, "sign_white", (-22.4, 64, 94-i*20), 37, 9)


THING = Thing("Tablet holder", "dash console", (80, 213, 140), draw, powered=True)
