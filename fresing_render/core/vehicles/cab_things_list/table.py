"""Dashboard writing table."""
from . import Thing


def draw(d):
    for s in (-1, 1):
        d.box("RUBBER FOOT", "rubber", (110, 17, 26), (0, s*132, 13), 4)
        d.box("EDGE RAIL", "cab_walnut", (124, 6, 13), (0, s*167, 36), 2)
    d.box("BIRCH CORE", "wood", (124, 336, 11), (0, 0, 30), 4)
    d.box("WRITING INSERT", d.tint, (106, 315, 2), (0, 0, 36))
    d.box("PENCIL STOP", "cab_nickel", (4, 328, 8), (57, 0, 39))


THING = Thing("Dashboard writing table", "dash", (130, 346, 45), draw)
