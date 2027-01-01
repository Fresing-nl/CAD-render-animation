"""19. Reusable food tub with a retained lid."""
from . import Thing
from ._draw import binding, print_on


def draw(d):
    d.box("STORAGE TUB", "bag", (119, 164, 64), (0, 0, 33), 10, 3)
    binding(d, "LID SEAL", "case_green", 120, 165, 63, 12, 1.4)
    d.box("SNAP LID", d.tint, (124, 169, 5), (0, 0, 67), 2.3)
    binding(d, "STACKING EDGE", d.tint, 115, 160, 70, 13, 1.6)
    for y in (-83, 83):
        d.box("LOCKING TAB", "bag", (41, 4, 15), (0, y, 61), 1.6)
    d.box("LABEL", "sign_white", (39, 90, .2), (0, 0, 69.6), 0)
    print_on(d, "12 / 06", "black", (0, 0, 69.7), 64, 15, "top", "slanted")


THING = Thing("Food tub", "dash console bunk", (130, 176, 75), draw)
