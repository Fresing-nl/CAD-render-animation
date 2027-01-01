"""79. Bound toiletry bag with a zip and carrying loop."""
from . import Thing
from ._draw import binding, finish, stitch


def draw(d):
    d.box("TOILETRY BAG", finish("cab_twill", "case_blue"), (109, 218, 132), (0, -6, 67), 25, 4)
    for z in (28, 104):
        binding(d, "BOUND SEAM", d.tint, 109, 218, z, 25, 1.5, (0,-6))
    d.pipe("ZIPPER", "dark", [(0,-113,95),(0,-107,124),(0,-90,133),
           (0,78,133),(0,96,124),(0,102,98)], 2.5)
    d.box("ZIP PULL", "steel", (12, 25, 3), (-4, 59, 136))
    d.box("PULL SLOT", "black", (5, 13, .6), (-4, 61, 137.5))
    d.pipe("CARRY LOOP", d.tint, [(0,99,36), (0,117,43), (0,119,89), (0,98,97)], 3)
    d.box("FRONT POCKET", "case_black", (6, 152, 49), (-54, -6, 61), 2.5)
    stitch(d, (-57,-77,79), (-57,65,79))


THING = Thing("Wash bag", "bunk console", (120, 248, 145), draw)
