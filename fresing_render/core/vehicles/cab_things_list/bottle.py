"""Water bottle."""
from . import Thing


def draw(d):
    d.lathe("FLASK", d.tint, [(0, 0), (31, 0), (36, 6), (36, 130), (32, 145), (18, 158), (17, 172), (0, 172)])
    d.lathe("SCREW CAP", "cab_nickel", [(0, 166), (21, 166), (21, 186), (18, 189), (0, 189)])
    for z in (18, 25, 32, 113, 120, 127):
        d.lathe("GRIP RIB", "bezel", [(35, z), (37, z), (37, z+3), (35, z+3)], loop=True)


THING = Thing("Water bottle", "console bunk", (82, 82, 195), draw)
