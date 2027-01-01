"""Folded hi-vis vest."""
from . import Thing
from ._draw import stitch, print_on


def draw(d):
    d.box("FOLDED VEST", "cab_saffron", (202, 219, 40), (0, 0, 21), 17)
    for y in (-68, 68):
        d.box("REFLECTIVE TAPE", "reflector", (180, 34, 1.2), (0, y, 41))
    d.pipe("ZIP", "dark", [(-92, 0, 40), (91, 0, 40)], 2)
    d.box("ZIP PULL", d.tint, (19, 9, 4), (75, 0, 43))
    for x in (-65, -45):
        d.box("WAIST BAND", "reflector", (12, 202, 1), (x, 0, 42.2))
    for y in (-86, -50, 50, 86):
        stitch(d, (-31, y, 41), (79, y, 41), "sign_yellow")
    d.box("ZIP SLOT", "black", (9, 4, .4), (75, 0, 45))
    d.box("SIZE TAB", "plate_white", (14, 33, .6), (78, 28, 41.3))
    print_on(d, "XL", "black", (78, 28, 41.6), 15, 9, "top")
    for i in range(16):
        d.box("ZIP TEETH", "steel", (1.2, 5, 1), (-27+6*i, 0, 42), .4, 1)


THING = Thing("Folded hi-vis vest", "console bunk", (210, 225, 57), draw)
