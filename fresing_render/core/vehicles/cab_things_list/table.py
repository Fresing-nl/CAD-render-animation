"""Dashboard writing table."""
from . import Thing
from ._draw import binding, finish, screw, stitch


def draw(d):
    for s in (-1, 1):
        d.box("RUBBER FOOT", "rubber", (110, 17, 26), (0, s*132, 13), 4)
        d.box("EDGE RAIL", d.tint, (124, 6, 13), (0, s*167, 36), 2)
    d.box("BIRCH CORE", finish("cab_ash", "wood"), (124, 336, 11), (0, 0, 30), 4)
    d.box("WRITING INSERT", finish("cab_grained", "bin_brown"), (106, 315, 2), (0, 0, 36))
    d.box("PENCIL STOP", "cab_nickel", (4, 328, 8), (57, 0, 39))
    binding(d, "BOUND SEAM", "cab_cream", 99, 302, 37, 6, .7)
    stitch(d, (-45, -144, 37), (-45, 144, 37))
    for y in (-142, 142):
        screw(d, (57, y, 43), (0, 0, 1))
        d.box("PAD TAB", "grey", (42, 22, 4), (-30, y, 4))


THING = Thing("Dashboard writing table", "dash", (130, 346, 45), draw)
