"""Pocket torch."""
from . import Thing


def draw(d):
    d.lathe("TORCH BARREL", d.tint, [(0, -72), (13, -72), (14, 33), (20, 45), (20, 70), (0, 70)], (0, 0, 20), "x")
    d.pipe("LENS RING", "steel", [(70, 0, 20), (75, 0, 20)], 20, 20)
    d.pipe("TORCH LENS", "lens_glass", [(75, 0, 20), (76, 0, 20)], 16, 20)
    d.box("SLIDE SWITCH", "black", (20, 11, 6), (19, 0, 34), 2)
    for x in range(-65, -12, 6):
        d.pipe("GRIP RING", "rubber", [(x, 0, 20), (x+2, 0, 20)], 15, 16)
    d.lamp("cab_torch", [q for q in d.parts if q.name == "TORCH LENS"], (1., .96, .88), (1, 0, 0))


THING = Thing("Pocket torch", "pocket console bunk", (158, 43, 44), draw)
