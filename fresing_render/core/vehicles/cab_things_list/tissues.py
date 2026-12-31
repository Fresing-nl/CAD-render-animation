"""Tissue box."""
import numpy as np

from . import Thing
from ._draw import folded, print_on


def draw(d):
    d.box("CARTON", "sign_white", (99, 191, 61), (0, 0, 31), 1.4)
    d.box("OPENING", "dark", (29, 136, .4), (0, 0, 61.6), .2)
    for i in range(2):
        folded(d, "TISSUE", "paper", 30, 7, lambda u,v: (
            (4+4*v)*np.sin(21*u+i)+i*4-2, (u-.5)*(112+31*v),
            61 + v*(39+11*np.sin(6*u+i)+5*np.cos(18*u)-8*i)), .24)
    d.box("PRINT BAND", d.tint, (.3, 188, 21), (-49.6, 0, 32), 0)
    print_on(d, "TISSUES", "paper", (-49.75, 0, 32), 64, 13)
    for y in (-63, 63):
        for j in range(3):
            d.pipe("PETAL", "cab_cream", [(-49.75, y+8*j, 30+j), (-49.9, y+8*j, 30+j)], 2+j, 12)


THING = Thing("Tissue box", "dash centre outer console bunk", (104, 199, 119), draw)
