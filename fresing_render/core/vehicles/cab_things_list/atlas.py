"""Pocket road atlas."""
from . import Thing


def draw(d):
    d.box("MAP PAGES", "paper", (158, 16, 99), (0, 0, 51), 2)
    for s in (-1, 1):
        d.box("ATLAS COVER", d.tint, (161, 2, 103), (0, s*9, 52))
        d.pipe("RIVER", "cab_sky", [(x, s*11, z) for x,z in ((-76, 80), (-40, 35), (7, 45), (29, 21), (65, 12))], 2)
        d.pipe("ROAD", "cab_honey", [(-65, s*12, 12), (0, s*12, 72), (75, s*12, 81)], 1.4)
    d.box("SPINE", "cab_ink", (5, 23, 104), (-79, 0, 52), 2)


THING = Thing("Pocket road atlas", "pocket console bunk", (168, 42, 110), draw)
