"""Pennant string."""
from . import Thing


def draw(d):
    path = [(0, t*9, 92+.05*t*t) for t in range(-20, 21)]
    d.pipe("CORD", "cab_cream", path, 2)
    d.pipe("CENTRE LOOP", "cab_cream", [(0, 0, 92), (0, 0, 115)], 2)
    for i in range(-2, 3):
        y = i*71
        z = 92+i*i*3
        d.panel("PENNANT", d.tint if i%2 else "cab_honey", [(y-31, z), (y+31, z), (y, z-78)], -1, 1)
        d.pipe("PIN", "cab_cream", [(-2, y, z-18), (2, y, z-18)], 6)


THING = Thing("Pennant string", "header visor", (41, 388, 116), draw)
