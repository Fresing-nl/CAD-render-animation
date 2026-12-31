"""Warm light strip."""
from . import Thing
from ._draw import screw


def draw(d):
    d.box("ALUMINIUM CHANNEL", "cab_nickel", (27, 367, 15), (0, 0, 24), 3)
    d.box("DIFFUSER", "lens_white", (18, 351, 9), (0, 0, 14), 3)
    leds = [d.box("LED", "cab_cream", (9, 5, 1.8), (0, k*14, 9), .5, 1) for k in range(-12, 13)]
    d.lamp("cab_strip", leds, aim=(0, 0, -1))
    for y in (-178,178):
        d.box("END CAP", d.tint, (30, 12, 20), (0,y,21), 2)
        screw(d, (0,y,11), (0,0,-1))
    for y in (-131, 131):
        d.box("SPRING CLIP", "steel", (31, 9, 13), (0,y,25), 2)
    d.box("CLEAR COVER", "clear", (18, 343, 1), (0,0,7.5), .5)


THING = Thing("Warm light strip", "roof header visor", (44, 377, 33), draw, powered=True)
