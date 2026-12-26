"""Box of pressed steel sheet, short, two axles with twin wheels: a town and shunting trailer of years ago (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import buffers, rear_doors, walls
from ..trailer_parts import TWIN, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, TOP = 6.60, 1.30, 9.90, 1.30, 3.80
AX = (6.60, 7.91)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    s.chassis(FRONT - .02, REAR, FLOOR, w=2.48, rail="chassis", deep=.38)
    s.axles(AX, TWIN, "deep")
    s.guards(AX, TWIN, "each", top=1.13)
    s.legs(2.35, 1.10, up=sp["legs"] == "up", style="wheel")
    s.side_guard(2.95, AX[0] - .70, "three", (.40, 1.0))
    s.tanks(4.7, n=1)
    walls(s, FRONT, REAR, FLOOR, TOP, 2.50, "ribbed", trim="body")
    s.zone = 1
    rear_doors(s, REAR, 2.50, FLOOR, TOP, frame="body", bars=1, head=.12, hinges=3, post=.10)
    s.zone = 0
    s.markers((-.9, 1.6, 4.3, 7.0, 9.6), FLOOR - .04, 1.257, (.09, .014, .05))
    s.front_lamps(-FRONT, FLOOR + .10, 1.08, TOP - .06)
    s.head(-FRONT, 1.42)
    s.rear(REAR - .06, .62, "old", w=2.40, h=.12, arms=.55, triangles=True)
    s.outline_high(REAR, 1.10, TOP - .06)
    buffers(s, REAR, 2.50, FLOOR - .14, .22)
    return s.done([(-FRONT, REAR, 1.25, FLOOR - .16, TOP), (-FRONT, REAR - .1, .62, .86, FLOOR), (REAR - .16, REAR - .06, 1.20, .56, .68)], sp)


def size(sp):
    return _size(FIRST, FRONT, REAR, 2.50, TOP)


DESIGN = Design("semi_box_ribbed", "Box, ribbed steel, two axles", "semi_box", size, make, weight=1, colour="RAL 1015", hitch=hitch(FIRST),
                about="Older and shorter: walls of pressed steel, twin wheels, legs on small rollers.")
