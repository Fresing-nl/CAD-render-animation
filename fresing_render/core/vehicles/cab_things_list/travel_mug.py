"""05. Insulated commuter mug with a sliding lid."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.lathe("STEEL LINER", "steel", [(0, 1), (30, 1), (33, 5), (40, 125), (40, 155), (0, 155)])
    d.lathe("INSULATING GRIP", d.tint, [(33, 30), (37, 30), (41, 126), (39, 130), (33, 130)], loop=True, sides=18)
    for z in range(45, 99, 9):
        r = 36+z/24
        d.lathe("GRIP BEAD", "case_black", [(r-2, z), (r, z), (r, z+2), (r-2, z+2)], loop=True, sides=18)
    d.lathe("SNAP LID", "black", [(0, 150), (42, 150), (42, 166), (38, 169), (35, 169), (35, 163), (0, 163)])
    d.box("DRINK SLOT", "gloss", (7, 18, .4), (-25, 0, 163.2), .2)
    d.box("SLIDER", "case_red", (31, 23, 5), (4, 0, 165), 2)
    for x in (11, 14, 17):
        d.box("THUMB RIDGE", "case_red", (1.5, 15, 3), (x, 0, 168))
    print_on(d, "OPEN", "paper", (-1, 0, 167.5), 17, 5, "top")


THING = Thing("Travel mug", "console bunk", (88, 88, 175), draw)
