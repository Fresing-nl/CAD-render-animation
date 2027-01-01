"""Television."""
from . import Thing
from ._draw import screw, print_on


def draw(d):
    d.box("WALL SHOE", "black", (44, 105, 165), (-14, 0, 83), 6)
    d.box("TV BACK", "black", (24, 412, 244), (6, 0, 153), 10)
    d.box("TV BEZEL", "case_black", (6, 409, 242), (19, 0, 153), 2)
    d.box("TV GLASS", "gloss", (2, 398, 228), (23, 0, 155))
    for j in range(21):
        d.box("SPEAKER VENT", "black", (1, 1.4, 4), (22, (j-10)*5, 37), 0)
    d.box("STANDBY", "lens_red", (1, 4, 2), (22.4, -188, 37), 0)
    d.lamp("cab_standby", [q for q in d.parts if q.name == "STANDBY"], (1., .03, .01), (1, 0, 0))
    for y in (-201, 201):
        for z in (42, 263):
            screw(d, (22,y,z), (1,0,0))
    for i in range(22):
        d.box("COOLING SLOT", "dark", (.6, 3, 18), (-6.2, i*8-84, 252), 0)
    d.pipe("SWIVEL", "steel", [(-29,0,126), (-29,0,210)], 6, 12)
    d.box("PIVOT LEAF", d.tint, (23, 64, 47), (-16,0,181), 2)
    print_on(d, "24 V", "paper", (22, 146, 36), 28, 6, "x")


THING = Thing("Television", "wall", (84, 434, 281), draw, powered=True)
