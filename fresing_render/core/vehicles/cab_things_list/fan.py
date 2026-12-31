"""Desk fan."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    d.box("FAN FOOT", d.tint, (87, 100, 12), (0, 0, 6), 5)
    d.pipe("STEM", "cab_nickel", [(14, 0, 11), (23, 0, 73), (4, 0, 79)], 6)
    d.pipe("HUB", d.tint, [(-22, 0, 80), (20, 0, 80)], 13, 16)
    for r in (25, 38, 50, 56):
        d.lathe("GUARD", "steel", [(r, -24), (r+2, -24), (r+2, -22), (r, -22)], (0, 0, 80), "x", True)
    for k in range(10):
        a = k*pi/5
        d.pipe("WIRE", "cab_nickel", [(-23, 0, 80), (-23, 57*cos(a), 80+57*sin(a))], 1)
        if k%2 == 0:
            d.pipe("FAN BLADE", d.tint, [(-8, 0, 80), (-8, 48*cos(a), 80+48*sin(a))], 11, 12)


THING = Thing("Desk fan", "dash console", (102, 126, 142), draw, powered=True)
