"""Vacuum flask."""
from . import Thing


def draw(d):
    d.lathe("VACUUM FLASK", "cab_nickel", [(0, 0), (37, 0), (41, 10), (41, 192), (33, 209), (28, 217), (0, 217)])
    d.lathe("INSULATED CUP", d.tint, [(0, 206), (38, 206), (39, 269), (34, 274), (0, 274)])
    d.lathe("SLEEVE", "rubber", [(41, 45), (43, 45), (43, 151), (41, 151)], loop=True)
    for z in range(55, 144, 9):
        d.lathe("GRIP", d.tint, [(43, z), (44, z+1), (44, z+3), (43, z+4)], loop=True)


THING = Thing("Vacuum flask", "console", (93, 93, 278), draw)
