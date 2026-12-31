"""Piped cushion."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    d.oval("BOLSTER", "cab_felt", (155, 184, 65), (0, 0, 65))
    d.pipe("PIPING", d.tint, [(155*cos(t*pi/20), 184*sin(t*pi/20), 65) for t in range(40)], 3, loop=True)
    for y in (-60, 60):
        d.oval("COVERED BUTTON", d.tint, (9, 9, 4), (0, y, 126))


THING = Thing("Piped cushion", "bunk", (317, 375, 135), draw)
