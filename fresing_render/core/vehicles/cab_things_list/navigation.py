"""27. Standalone navigation display on a swivel shoe."""
from . import Thing
from ._draw import print_on, screw


def draw(d):
    d.box("SWIVEL SHOE", "black", (47, 99, 7), (0, 0, 4), 3)
    for y in (-40, 40):
        screw(d, (15, y, 7.5), (0, 0, 1))
    d.pipe("SWIVEL NECK", "steel", [(4, 0, 7), (9, 0, 35), (1, 0, 52)], 6)
    d.oval("BALL", "black", (12, 12, 12), (4, 0, 52))
    d.box("RECEIVER", "case_black", (16, 175, 105), (-9, 0, 68), 7, 3)
    d.box("MAP", "cab_ink", (1, 164, 94), (-17, 0, 68), .5)
    for j in range(7):
        y = 21*j-66
        d.pipe("STREET", "grey", [(-17.7, y, 26), (-17.7, y+14, 95)], .75, 5)
    for z in (36, 55, 74):
        d.pipe("CROSS STREET", "grey", [(-17.7, -78, z), (-17.7, 78, z+14)], .6, 5)
    route = d.pipe("ROUTE", "cab_sky", [(-18, 8, 24), (-18, 16, 54), (-18, -38, 60), (-18, -31, 89)], 1.9)
    d.panel("ARROW", "cab_honey", [(2, 39), (10, 52), (19, 38), (11, 41)], -21, -20)
    d.box("SIGN", d.tint, (1, 156, 17), (-18, 0, 104), .4)
    print_on(d, "A 17   /   2 km", "paper", (-18.5, 0, 104), 114, 12)
    d.lamp("cab_nav", [route], (.16, .6, 1.))


THING = Thing("Navigation display", "centre dash outer console", (65, 182, 124), draw, powered=True)
