"""43. Bunk reading light on a flexible neck."""
import numpy as np

from . import Thing
from ._draw import screw


def draw(d):
    d.box("WALL PLATE", "case_black", (17, 138, 72), (-25, 25, 39), 7)
    for y in (-31, 81):
        screw(d, (-16.5, y, 48), (1, 0, 0))
    d.pipe("SWITCH", d.tint, [(-17, 44, 55), (-12, 44, 55)], 9)
    t = np.linspace(0, np.pi, 25)
    path = [(-24, -23, 55), (-24, -23, 144)]
    path.extend([(-24+24*(1-np.cos(a)), -23, 151+37*np.sin(a)) for a in t])
    d.pipe("FLEXIBLE NECK", "steel", path, 5.4, 10)
    for z in range(77, 146, 4):
        d.pipe("NECK RIB", "grey", [(-24,-23,z), (-24,-23,z+2)], 5.8)
    d.lathe("SHADE", "blackpaint", [(0, 107), (24, 107), (23, 130), (11, 150), (0, 153)], (24, -23, 0))
    lens = d.pipe("DIFFUSER", "lens_white", [(24,-23,106), (24,-23,108)], 21, 20)
    d.lamp("cab_reading", [lens], aim=(0, 0, -1))


THING = Thing("Reading lamp", "wall", (100, 198, 201), draw, powered=True)
