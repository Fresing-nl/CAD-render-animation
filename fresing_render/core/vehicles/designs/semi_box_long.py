"""Box, 13.6 m: smooth sandwich walls, rounded aluminium corners, three axles, strip lamps (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import buffers, rear_doors, walls
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, TOP = 6.32, 1.60, 12.0, 1.27, 4.0
AX = (6.32, 7.63, 8.94)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    s.chassis(FRONT - .02, REAR, FLOOR, w=2.53, rail="chassis")
    s.axles(AX, SINGLE, "steel")
    s.guards(AX, SINGLE, "wide")
    s.legs(2.55, 1.06, up=sp["legs"] == "up")
    s.side_guard(3.10, AX[0] - .72)
    s.pallet_box(9.70, 11.0, (.46, 1.04))
    s.tanks(4.9)
    walls(s, FRONT, REAR, FLOOR, TOP, 2.55, "smooth", low=.16)
    s.zone = 1
    rear_doors(s, REAR, 2.55, FLOOR, TOP, frame="alu", head=.12, hinges=5)
    s.zone = 0
    s.markers((-1.1, 1.5, 4.2, 6.9, 9.4, 11.7), FLOOR - .11, 1.282, (.10, .014, .034))
    s.tape(-FRONT + .2, REAR - .2, FLOOR + .02, 1.2735, (REAR + .011, 1.25, FLOOR - .055, TOP - .06), TOP - .20)
    s.front_lamps(-FRONT, FLOOR + .10, 1.10, TOP - .16)
    s.head(-FRONT, 1.40)
    s.rear(REAR, .60, "strip")
    s.outline_high(REAR, 1.12, TOP - .06)
    buffers(s, REAR, 2.55, FLOOR - .14, .26)
    return s.done([(-FRONT, REAR, 1.275, FLOOR - .18, TOP), (-FRONT, REAR - .1, .62, .80, FLOOR), (9.7, 11.0, 1.18, .46, 1.04), (REAR - .1, REAR, 1.21, .53, .67)], sp)


def size(sp):
    return _size(FIRST, FRONT, REAR, 2.55, TOP)


DESIGN = Design("semi_box_long", "Box, smooth, three axles", "semi_box", size, make, weight=3, version=2, colour="RAL 3020", hitch=hitch(FIRST),
                about="Smooth sandwich walls with rounded aluminium corners, a pallet box under the floor.")
