"""Pebble the moon bird."""
from . import Thing


def draw(d):
    d.oval("PLUSH BODY", d.tint, (34, 38, 40), (0, 0, 43))
    d.oval("BELLY", "cab_cream", (12, 24, 23), (-23, 0, 35))
    for s in (-1, 1):
        d.oval("FOOT", "cab_honey", (19, 14, 9), (-11, s*19, 9))
        d.oval("GLASS EYE", "gloss", (6, 6, 7), (-29, 13*s, 58))
        d.oval("CATCHLIGHT", "paper", (1.5, 1.5, 1.5), (-34, s*13+1, 61))

        d.oval("WING", "cab_sky", (20, 9, 21), (0, s*34, 44))
    d.oval("BILL", "cab_honey", (12, 9, 6), (-28, 0, 48))
    d.oval("CREST", "cab_honey", (9, 8, 16), (0, 0, 87))


THING = Thing("Pebble the moon bird", "dash centre outer console bunk", (81, 92, 115), draw)
