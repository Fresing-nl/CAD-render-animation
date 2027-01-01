"""80. Bound hand towel folded in thirds."""
from . import Thing
from ._draw import finish, stitch, print_on


def draw(d):
    for i in range(3):
        d.box("TERRY CLOTH", finish("cab_loop", "wear_light"), (223, 287, 19), (2*i, 0, 10+18*i), 9, 3)
    for y in (-122, 122):
        for j in (-5, 5):
            d.box("WOVEN BORDER", d.tint, (205, 5, .6), (4, y+j, 55.65), .25, 1)
        stitch(d, (-96,y,55.55), (104,y,55.55), pitch=6)
    d.box("CARE LABEL", "bag", (33, 55, .4), (-72, 81, 55.7), 0)
    print_on(d, "60 C", "black", (-72,81,56), 37, 12, "top")


THING = Thing("Folded hand towel", "bunk console", (238, 300, 60), draw)
