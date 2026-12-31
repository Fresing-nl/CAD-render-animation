"""Warm light strip."""
from . import Thing


def draw(d):
    d.box("ALUMINIUM CHANNEL", "cab_nickel", (27, 367, 15), (0, 0, 24), 3)
    d.box("DIFFUSER", "lens_white", (18, 351, 9), (0, 0, 14), 3)
    leds = [d.box("LED", "cab_cream", (12, 7, 2), (0, k*14, 9), .5, 1) for k in range(-12, 13)]
    d.lamp("cab_strip", leds, aim=(0, 0, -1))


THING = Thing("Warm light strip", "roof header visor", (44, 377, 33), draw, powered=True)
