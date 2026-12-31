"""Lunch box."""
from . import Thing


def draw(d):
    d.box("LUNCH TIN", "cab_cream", (146, 208, 74), (0, 0, 37), 17, 3)
    d.box("SEAL", "black", (149, 210, 4), (0, 0, 72), 2)
    d.box("LID", d.tint, (151, 212, 14), (0, 0, 81), 6)
    for s in (-1, 1):
        d.box("LATCH", "cab_nickel", (49, 8, 25), (0, 105*s, 68), 3)
        d.box("THUMB GRIP", "black", (30, 4, 6), (0, 108*s, 62), 2)


THING = Thing("Lunch box", "console bunk", (156, 221, 92), draw)
