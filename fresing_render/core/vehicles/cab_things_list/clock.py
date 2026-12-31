"""Travel clock."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    d.box("CLOCK FOOT", d.tint, (44, 71, 16), (0, 0, 8), 4)
    d.pipe("CASE", "cab_nickel", [(-16, 0, 48), (16, 0, 48)], 40, 24)
    d.pipe("DIAL", "cab_cream", [(-17, 0, 48), (-16, 0, 48)], 36, 24)
    for i in range(12):
        a = i*pi/6
        d.pipe("HOUR", "cab_ink", [(-18, r*cos(a), 48+r*sin(a)) for r in (28, 33)], 1)
    d.pipe("HANDS", "cab_ink", [(-19, 15, 58), (-19, 0, 48), (-19, -20, 64)], 1.5)
    d.pipe("HUB", "cab_claret", [(-19, 0, 48), (-22, 0, 48)], 3)


THING = Thing("Travel clock", "dash centre outer console bunk", (51, 91, 92), draw)
