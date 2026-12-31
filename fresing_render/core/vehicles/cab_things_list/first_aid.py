"""First aid kit."""
from . import Thing


def draw(d):
    d.box("FIRST AID CASE", "mark_green", (81, 194, 129), (0, 0, 65), 13, 3)
    for s in (-1, 1):
        d.box("CROSS", "paper", (2, 62, 18), (s*41, 0, 64))
        d.box("CROSS STEM", "paper", (2, 18, 62), (s*41, 0, 64))
        d.box("CATCH", d.tint, (28, 27, 8), (0, s*65, 130), 3)


THING = Thing("First aid kit", "wall console bunk", (93, 206, 140), draw)
