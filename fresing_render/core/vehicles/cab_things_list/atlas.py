"""Pocket road atlas."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.box("MAP PAGES", "paper", (158, 16, 99), (0, 0, 51), 2)
    for s in (-1, 1):
        d.box("ATLAS COVER", d.tint, (161, 1.4, 103), (0, s*9.4, 52))
        d.pipe("RIVER", "cab_sky", [(x, s*10.15, z) for x,z in ((-76, 80), (-40, 35), (7, 45), (29, 21), (65, 12))], .74)
        d.pipe("ROAD", "cab_honey", [(-65, s*10.4, 12), (0, s*10.4, 72), (75, s*10.4, 81)], .68)
    d.box("SPINE", "cab_ink", (5, 23, 104), (-79, 0, 52), 2)
    print_on(d, "ATLAS", "paper", (21, -10.1, 86), 80, 15, "-y")
    for i in (-6, -2, 1, 5):
        d.box("PAGE EDGES", "trim", (150, .3, .15), (1, i, 100.55), 0)
    for i in range(3):
        d.pipe("ROAD JUNCTION", "sign_white", [(-65+32*i, -10, 12+30*i), (-65+32*i, -11, 12+30*i)], 3, 10)


THING = Thing("Pocket road atlas", "pocket console bunk", (168, 42, 110), draw)
