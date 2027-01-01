"""Pocket torch."""
from . import Thing


def draw(d):
    d.lathe("TORCH BARREL", "blackpaint", [(0, -72), (13, -72), (14, 33), (20, 45), (20, 70), (0, 70)], (0, 0, 20), "x", sides=16)
    d.pipe("LENS RING", d.tint, [(70, 0, 20), (75, 0, 20)], 20, 16)
    d.pipe("TORCH LENS", "lens_glass", [(75, 0, 20), (76, 0, 20)], 16, 20)
    d.box("SLIDE SWITCH", "black", (20, 11, 6), (19, 0, 34), 2)
    for x in range(-65, -12, 6):
        d.pipe("GRIP RING", "rubber", [(x, 0, 20), (x+2, 0, 20)], 15, 12)
    d.lamp("cab_torch", [q for q in d.parts if q.name == "TORCH LENS"], (1., .96, .88), (1, 0, 0))
    d.pipe("EYELET", "steel", [(-72,0,20), (-77,0,20)], 7, 12)
    d.pipe("TETHER", "case_black", [(-76,0,20), (-77,9,17), (-75,15,12), (-63,16,6), (-32,15,6), (-20,8,12)], 1)
    d.pipe("POCKET CLASP", "steel", [(-63,-13,20), (-63,-17,20), (1,-17,20), (6,-14,20)], 1.6, 5)
    for i in (-1, 0, 1):
        d.box("THUMB RIDGE", d.tint, (1.6, 9, 2), (19+4*i, 0, 37))
    d.pipe("REFLECTOR", "reflector", [(75,0,20), (75.3,0,20)], 11, 16)


THING = Thing("Pocket torch", "pocket console bunk", (158, 43, 44), draw)
