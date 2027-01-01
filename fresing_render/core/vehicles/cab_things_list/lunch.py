"""Lunch box."""
from . import Thing
from ._draw import binding, print_on


def draw(d):
    d.box("LUNCH TIN", "cab_cream", (146, 208, 74), (0, 0, 37), 11, 3)
    d.box("SEAL", "black", (149, 210, 4), (0, 0, 72), 2)
    d.box("LID", d.tint, (151, 212, 14), (0, 0, 81), 6)
    for s in (-1, 1):
        d.box("LATCH", "cab_nickel", (49, 8, 25), (0, 105*s, 68), 3)
        d.box("THUMB GRIP", "black", (30, 3, 6), (0, 108*s, 62), 2)
        d.pipe("HINGE PIN", "steel", [(-26, s*105, 78), (26, s*105, 78)], 1.9)
        for x in (-19, 19):
            d.pipe("HINGE EAR", "case_black", [(x-4, s*105, 78), (x+4, s*105, 78)], 3)
    binding(d, "PRESSING", "case_grey", 133, 190, 88, 14)
    d.box("VENT", "sign_white", (29, 48, 2), (39, 53, 89), 1)
    print_on(d, "VENT", "cab_ink", (39, 53, 90), 31, 9, "top")


THING = Thing("Lunch box", "console bunk", (156, 221, 92), draw)
