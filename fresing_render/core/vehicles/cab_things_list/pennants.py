"""Pennant string."""
from . import Thing
from ._draw import finish


def draw(d):
    path = [(0, t*9, 92+.05*t*t) for t in range(-20, 21)]
    d.pipe("CORD", "cab_cream", path, 2)
    d.pipe("CENTRE LOOP", "cab_cream", [(0, 0, 92), (0, 0, 115)], 2)
    for i in range(-2, 3):
        y = i*71
        z = 92+i*i*3
        d.panel("PENNANT", d.tint if i%2 else finish("cab_velour", "wear_red"), [(y-31, z), (y+31, z), (y, z-78)], -.65, .65)
        d.pipe("PIN", "cab_cream", [(-2, y, z-18), (2, y, z-18)], 6)
        for s in (-1, 1):
            d.pipe("SEWN BORDER", "cab_cream", [(-.6,y+s*29,z-2), (-.6,y,z-74)], .8, 5)
            d.pipe("CORD LOOP", "case_black", [(0,y+s*21,z-5), (0,y+s*21,92+.05*((y+s*21)/9)**2+1)], 1.5, 6)
        d.pipe("CENTRE STUD", "brass", [(-2,y,z-18), (-3,y,z-18)], 2.2)


THING = Thing("Pennant string", "header visor", (41, 388, 116), draw)
