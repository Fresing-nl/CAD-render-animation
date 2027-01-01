"""Pine air freshener."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.swing(133)
    d.pipe("ELASTIC", "black", [(0, -6, 78), (0, 0, 133), (0, 6, 78)], 1)
    d.panel("SCENTED CARD", "mark_green", [(-7, 6), (7, 6), (7, 17), (32, 17), (17, 37), (25, 37), (11, 57), (18, 57), (0, 88), (-18, 57), (-11, 57), (-25, 37), (-17, 37), (-32, 17), (-7, 17)], -1, 1)
    d.box("SCENT LABEL", d.tint, (3.2, 36, 9), (0, 0, 27))
    d.pipe("GROMMET", "brass", [(-1.6,0,78), (1.6,0,78)], 3.3, 10)
    d.pipe("EYE", "dark", [(-1.7,0,78), (1.7,0,78)], 2, 10)
    print_on(d, "PINE", "paper", (-1.6,0,27), 25, 6)
    for s in (-1,1):
        for z in (36, 45, 54):
            d.pipe("NEEDLES", "leaf_green", [(-1,0,z+7), (-1,s*(69-z)*.43,z)], .7, 5)


THING = Thing("Pine air freshener", "pillar header visor", (22, 100, 136), draw, swings=True)
