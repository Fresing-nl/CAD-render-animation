"""Vacuum flask."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.lathe("VACUUM FLASK", "cab_nickel", [(0, 0), (37, 0), (41, 10), (41, 192), (33, 209), (28, 217), (0, 217)])
    d.lathe("INSULATED CUP", d.tint, [(0, 206), (38, 206), (39, 269), (34, 274), (0, 274)])
    d.lathe("SLEEVE", "rubber", [(41, 45), (43, 45), (43, 151), (41, 151)], loop=True)
    for z in range(55, 144, 9):
        d.lathe("GRIP", "grey", [(43, z), (44, z+1), (44, z+2), (43, z+4)], loop=True)
    d.lathe("TOP ROLL", "steel", [(0, 273), (34, 273), (33, 276), (0, 276)])
    d.lathe("STOPPER SEAL", "dark", [(36, 202), (39, 202), (39, 205), (36, 205)], loop=True)
    d.box("CAPACITY LABEL", "case_black", (3, 32, 22), (-40, 0, 174))
    print_on(d, "0.75 L", "paper", (-41.5, 0, 174), 27, 7)
    d.pipe("FOLDING HANDLE", "black", [(0, 37, 191), (0, 43, 182), (0, 43, 159), (0, 39, 155)], 2.4)


THING = Thing("Vacuum flask", "console", (93, 93, 278), draw)
