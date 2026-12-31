"""Desk fan."""
from math import cos, pi, sin

from . import Thing
from ._draw import screw


def draw(d):
    d.box("FAN FOOT", d.tint, (87, 100, 12), (0, 0, 6), 5)
    d.pipe("STEM", "cab_nickel", [(14, 0, 11), (23, 0, 73), (4, 0, 79)], 6)
    d.pipe("HUB", d.tint, [(-22, 0, 80), (20, 0, 80)], 13, 16)
    for r in (25, 38, 50, 56):
        d.lathe("GUARD", "steel", [(r, -24), (r+1.3, -24), (r+1.3, -22), (r, -22)], (0, 0, 80), "x", True)
    for k in range(10):
        a = k*pi/5
        d.pipe("WIRE", "cab_nickel", [(-23, 0, 80), (-23, 57*cos(a), 80+57*sin(a))], 1)
        if k%2 == 0:
            path = [(r*cos(a+b), 80+r*sin(a+b)) for r,b in
                    ((7,0), (23,-.27), (41,-.23), (49,-.08), (51,.20), (41,.43), (22,.42), (10,.25))]
            d.panel("SWEPT BLADE", d.tint, path, -9, -6.5)
        d.pipe("REAR GUARD", "steel", [(21, 12*cos(a), 80+12*sin(a)), (15, 55*cos(a), 80+55*sin(a)),
               (-23, 57*cos(a), 80+57*sin(a))], .93, 6)
    d.lathe("REAR RIM", "case_black", [(54,13), (56,13), (56,16), (54,16)], (0,0,80), "x", True)
    d.pipe("CENTRE BADGE", "case_black", [(-23,0,80), (-26,0,80)], 15, 20)
    screw(d, (-26,0,80), r=3)
    for j in range(3):
        d.box("SPEED BUTTON", "cap_red" if j==0 else "case_black", (13, 14, 5), (-26, (j-1)*18, 14))


THING = Thing("Desk fan", "dash console", (102, 126, 142), draw, powered=True)
