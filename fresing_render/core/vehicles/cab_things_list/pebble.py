"""Pebble the moon bird."""
from math import cos, sin, pi

from . import Thing
from ._draw import finish


def draw(d):
    d.oval("PLUSH BODY", finish("cab_plush", "wear_blue"), (34, 38, 40), (0, 0, 43))
    d.oval("BELLY", "cab_cream", (12, 24, 23), (-23, 0, 35))
    for s in (-1, 1):
        d.oval("FOOT", "cab_honey", (19, 14, 9), (-11, s*19, 9))
        d.oval("GLASS EYE", "gloss", (6, 6, 7), (-29, 13*s, 58))
        d.oval("CATCHLIGHT", "paper", (1.5, 1.5, 1.5), (-34, s*13+1, 61))

        d.oval("WING", d.tint, (20, 9, 21), (0, s*34, 44))
    d.oval("BILL", "cab_honey", (12, 9, 6), (-28, 0, 48))
    d.oval("CREST", "cab_honey", (9, 8, 16), (0, 0, 87))
    for s in (-1, 1):
        d.pipe("WING PIPING", d.tint, [(20*cos(i*pi/10), 34*s, 44+21*sin(i*pi/10)) for i in range(20)], .73, 4, True)
        d.pipe("TOE SEAM", "wear_dark", [(-28,s*19,12), (-24,s*19,15), (-19,s*19,17)], .52, 4)
    d.pipe("BILL SEAM", "case_black", [(-36,-6,48), (-39.7,0,48), (-36,6,48)], .6, 4)


THING = Thing("Pebble the moon bird", "dash centre outer console bunk", (81, 92, 115), draw)
