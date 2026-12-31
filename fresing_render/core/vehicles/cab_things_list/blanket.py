"""Folded blanket."""
from . import Thing
from ._draw import stitch, finish


def draw(d):
    for i in range(3):
        d.box("FOLDED FLEECE", finish("cab_herringbone", "wear_light"), (302+i*7, 428, 36), (i*2, 0, 18+33*i), 17, 3)
        for s in (-1, 1):
            d.box("BOUND EDGE", d.tint, (301, 7, 25), (0, s*212, 18+33*i), 3)
    for j in range(5):
        d.box("WOVEN STRIPE", "cab_cream", (3, 394, .5), (-118+j*12, 0, 102.2), 0)
    for y in (-207, 207):
        stitch(d, (-138, y, 100.6), (138, y, 100.6), pitch=7)
    for z in (34, 67):
        d.pipe("TURNED FOLD", "wear_light", [(-143, -201, z), (-148, -133, z+1),
               (-150, -10, z-1), (-148, 129, z), (-143, 201, z)], 5, 9)
    for i in range(13):
        d.pipe("TUCKED FRINGE", "cab_cream", [(-141, i*28-171, 13), (-152, i*28-169, 10),
               (-157, i*28-165, 5)], 1.4, 5)


THING = Thing("Folded blanket", "bunk", (326, 445, 110), draw)
