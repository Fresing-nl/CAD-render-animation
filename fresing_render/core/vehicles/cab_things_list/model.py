"""Miniature cab-over lorry."""
from . import Thing


def draw(d):
    d.box("LADDER FRAME", "black", (34, 143, 9), (0, 0, 19), 2)
    d.box("BOX BODY", "cab_cream", (49, 96, 49), (0, 27, 47), 3)
    d.box("CAB", d.tint, (50, 44, 47), (0, -54, 45), 6, 3)
    d.box("WINDSCREEN", "gloss", (44, 2, 19), (0, -76, 52))
    d.box("GRILLE", "black", (29, 3, 12), (0, -76, 32))
    for s in (-1, 1):
        d.box("SIDE GLASS", "gloss", (2, 29, 19), (s*25, -56, 52))
        d.box("HEADLIGHT", "lens_white", (6, 2, 4), (s*19, -76, 27))
        d.box("SIDE STRIPE", d.tint, (1, 91, 7), (s*25, 27, 53), 0)
        for y in (-53, 33, 57):
            d.pipe("TYRE", "rubber", [(s*16, y, 12), (s*26, y, 12)], 12, 16)
            d.pipe("HUB", "chrome", [(s*26, y, 12), (s*27, y, 12)], 7, 12)


THING = Thing("Miniature cab-over lorry", "dash centre outer console bunk", (66, 168, 79), draw)
