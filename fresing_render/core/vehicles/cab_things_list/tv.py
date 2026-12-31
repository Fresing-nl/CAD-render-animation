"""Television."""
from . import Thing


def draw(d):
    d.box("WALL SHOE", "black", (44, 105, 165), (-14, 0, 83), 6)
    d.box("TV BACK", "black", (24, 412, 244), (6, 0, 153), 10)
    d.box("TV BEZEL", d.tint, (6, 409, 242), (19, 0, 153), 2)
    d.box("TV GLASS", "gloss", (2, 398, 228), (23, 0, 155))
    for j in range(21):
        d.box("SPEAKER VENT", "black", (1, 2, 4), (22, (j-10)*5, 37), 0)
    d.box("STANDBY", "lens_red", (1, 4, 2), (23, -188, 37), 0)
    d.lamp("cab_standby", [q for q in d.parts if q.name == "STANDBY"], (1., .03, .01), (1, 0, 0))


THING = Thing("Television", "wall", (84, 434, 281), draw, powered=True)
