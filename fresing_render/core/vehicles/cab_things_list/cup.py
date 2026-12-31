"""Stackable glazed mug, rolled rim and a return handle."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.lathe("GLAZED CUP", "plate_white", [(0, 3), (22, 3), (23, 1), (26, 1), (27, 4), (34, 77),
            (34, 81), (33, 82), (31.7, 82), (30.8, 80), (30.5, 76), (24, 10), (21, 7), (0, 7)])
    d.lathe("COFFEE", "porcelain", [(0, 67), (29.6, 67), (30, 71), (28, 70), (0, 70)])
    d.lathe("RIM GLAZE", d.tint, [(33.7, 76), (34.2, 77), (34.2, 80), (33.7, 80)], loop=True)
    d.pipe("PULLED HANDLE", "plate_white", [(0, 30, 65), (0, 39, 67), (0, 48, 67),
           (0, 54, 63), (0, 56, 55), (0, 54, 44), (0, 48, 34), (0, 37, 26), (0, 26, 23)], 4.7, 12)
    d.box("GLAZE BADGE", d.tint, (3, 34, 17), (-30.1, 0, 43), 1.4)
    print_on(d, "0700", "paper", (-31.6, 0, 43), 26, 9)


THING = Thing("Coffee cup", "dash centre outer console bunk", (78, 124, 86), draw)
