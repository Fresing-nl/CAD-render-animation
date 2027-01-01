"""Water bottle."""
import numpy as np

from . import Thing
from ._draw import print_on


def draw(d):
    if d.crowded:
        d.lathe("BLOWN BOTTLE", "clear", [(0, 7), (31, 1), (37, 8), (37, 138), (16, 161), (15, 174), (0, 174)])
        d.lathe("WATER", "glass", [(0, 9), (33, 9), (33, 121), (0, 121)])
        d.lathe("FILM LABEL", "sign_white", [(0, 46), (37.5, 46), (37.5, 112), (0, 112)])
        d.lathe("PRINT BORDER", d.tint, [(0, 105), (38, 105), (38, 111), (0, 111)])
        d.lathe("CAP", "blue_cap", [(0, 165), (17, 165), (17, 185), (16, 187), (0, 187)])
        return
    d.lathe("BLOWN BOTTLE", "clear", [(0, 7), (19, 6), (27, 1), (33, 1), (37, 8),
            (37, 28), (35, 44), (35, 125), (37, 138), (32, 148), (16, 161), (15, 174),
            (14, 174), (15, 160), (31, 147), (36, 138), (34, 125), (34, 44), (36, 27),
            (36, 9), (33, 2), (27, 2), (20, 7), (0, 8)])
    d.lathe("WATER", "glass", [(0, 9), (33, 9), (33, 121), (0, 121)])
    for z in (14, 23, 31, 126, 134):
        d.lathe("MOULDING", "clear", [(35, z), (38, z+1), (38, z+2), (35, z+3)], loop=True, sides=18)
    d.lathe("FILM LABEL", "sign_white", [(35, 46), (35.3, 46), (35.3, 112), (35, 112)], loop=True, sides=18)
    for z in (47, 105):
        d.lathe("PRINT BORDER", d.tint, [(35, z), (35.5, z), (35.5, z+6), (35, z+6)], loop=True, sides=18)
    for word, z, h in (("SPRING", 89, 11), ("0.5 L", 67, 7)):
        print_on(d, word, "sign_blue", (-35.35, 0, z), 53, h)
        q = d.parts[-1]
        a = q.V[:, 1].copy()/.03535
        q.V[:, 1] = -q.V[:, 0]*np.sin(a)
        q.V[:, 0] *= np.cos(a)
        q.N[:, 0] = -np.cos(a)
        q.N[:, 1] = np.sin(a)
    d.lathe("BREAKAWAY BAND", "blue_cap", [(0, 165), (17, 165), (17, 169), (0, 169)])
    d.lathe("CAP", "blue_cap", [(0, 170), (17, 170), (17, 185), (16, 187), (0, 187)])
    for t in np.arange(24)*np.pi/12:
        d.pipe("KNURL", "blue_cap", [(17*np.cos(t), 17*np.sin(t), z) for z in (171, 185)], .54, 4)


THING = Thing("Water bottle", "console bunk", (82, 82, 195), draw)
