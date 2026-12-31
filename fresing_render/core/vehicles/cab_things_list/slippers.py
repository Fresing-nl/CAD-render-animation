"""Pair of slippers."""
from math import cos, pi, sin

import numpy as np

from . import Thing
from ._draw import stitch, finish, folded


def draw(d):
    for s in (-1, 1):
        y = s*48
        d.oval("SLIPPER SOLE", "case_black", (103, 44, 9), (0, y, 9))
        d.oval("WOOL LINING", "wear_light", (99, 42, 9), (0, y, 16))
        def toe(u, v):
            roll = np.sqrt(1-v**2*.99)
            return (10+87*v, y+42*np.cos(np.pi*u)*roll, 15+49*np.sin(np.pi*u)*roll)
        folded(d, "SLIPPER UPPER", finish("cab_suede", "bin_brown"), 19, 11, toe, 4)
        d.pipe("FUR EDGE", "paper", [(10, y+41*cos(t*pi/16), 16+48*sin(t*pi/16)) for t in range(17)], 4, 10)
        d.pipe("TOE SEAM", d.tint, [(10+87*v, y, 17+49*np.sqrt(1-v*v*.99)) for v in np.linspace(0,1,16)], 1)
        stitch(d, (-75, y, 24), (-14, y, 25))


THING = Thing("Pair of slippers", "bunk floor", (213, 192, 79), draw)
