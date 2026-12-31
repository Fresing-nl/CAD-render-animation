"""Overnight bag."""
from . import Thing


def draw(d):
    d.box("CANVAS BAG", "cab_felt", (242, 364, 155), (0, 0, 78), 39, 4)
    d.pipe("ZIPPER", "cab_nickel", [(0, -175, 130), (0, -139, 155), (0, 139, 155), (0, 175, 130)], 3)
    for y in (-83, 83):
        d.pipe("WEBBING", d.tint, [(-122, y, 42), (-122, y, 120), (-92, y, 159), (-28, y, 181), (28, y, 181), (92, y, 159), (122, y, 120), (122, y, 42)], 8, 10)
    d.box("POCKET", d.tint, (16, 131, 90), (-120, 0, 75), 8)
    d.box("BADGE", "cab_cream", (2, 48, 23), (-129, 0, 92))


THING = Thing("Overnight bag", "bunk", (275, 379, 192), draw)
