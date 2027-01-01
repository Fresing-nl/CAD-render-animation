"""Miniature cab-over lorry."""
from . import Thing
from ._draw import print_on


def draw(d):
    d.box("LADDER FRAME", "black", (34, 143, 9), (0, 0, 19), 2)
    d.box("BOX BODY", "sign_white", (49, 96, 49), (0, 27, 47), 3)
    d.box("CAB", d.tint, (50, 44, 47), (0, -54, 45), 6, 3)
    d.box("WINDSCREEN", "gloss", (44, 2, 19), (0, -76, 52))
    d.box("GRILLE", "black", (29, 3, 12), (0, -76, 32))
    for s in (-1, 1):
        d.box("SIDE GLASS", "gloss", (2, 29, 19), (s*25, -56, 52))
        d.box("HEADLIGHT", "lens_white", (6, 2, 4), (s*19, -76, 27))
        d.box("SIDE STRIPE", d.tint, (1, 91, 7), (s*25, 27, 53), 0)
        for y in (-53, 33, 57):
            d.pipe("TYRE", "rubber", [(s*16, y, 12), (s*26, y, 12)], 12, 14)
            d.pipe("HUB", "chrome", [(s*26, y, 12), (s*27, y, 12)], 7, 10)
        d.pipe("MIRROR ARM", "black", [(24*s,-68,60), (30*s,-68,60), (30*s,-68,47)], .88)
        d.box("MIRROR", "case_black", (3, 4, 10), (30*s,-68,54))
        d.box("DOOR HANDLE", "steel", (1.4, 7, 2), (25*s,-44,38), .45)
        d.box("RUNNING BOARD", "steel", (5, 24, 3), (25*s,-52,22))
        for k in range(5):
            d.box("BODY RAIL", "steel", (.6, 1, 44), (25*s, -16+22*k, 47), 0)
        for y in (-53,33,57):
            d.pipe("AXLE CAP", "dark", [(27*s,y,12), (28*s,y,12)], 3, 10)
            d.box("MUD FLAP", "dark", (9, 1.3, 14), (s*19, y+12, 12), .5)
    for j in range(3):
        d.box("GRILLE SLAT", "steel", (24, .7, .85), (0,-77.6,29+3*j), 0)
    d.box("BUMPER", "grey", (46,4,5), (0,-76,20))
    print_on(d, "CARGO", "sign_blue", (-24.6,27,37), 49, 9)


THING = Thing("Miniature cab-over lorry", "dash centre outer console bunk", (66, 168, 79), draw)
