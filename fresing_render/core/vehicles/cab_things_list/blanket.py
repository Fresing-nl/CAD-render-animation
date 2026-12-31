"""Folded blanket."""
from . import Thing


def draw(d):
    for i in range(3):
        d.box("FOLDED FLEECE", "cab_felt", (302+i*7, 428, 36), (i*2, 0, 18+33*i), 17, 4)
        for s in (-1, 1):
            d.box("BOUND EDGE", d.tint, (301, 7, 25), (0, s*212, 18+33*i), 3)
    for j in range(5):
        d.box("WOVEN STRIPE", "cab_cream", (5, 394, 1), (-118+j*12, 0, 102), 0)


THING = Thing("Folded blanket", "bunk", (326, 445, 110), draw)
