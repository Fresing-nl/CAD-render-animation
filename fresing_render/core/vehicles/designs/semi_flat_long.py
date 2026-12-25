"""Flat bed, 13.6 m, with a headboard, stakes and a wooden floor (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..spec import Design
from ..trailer_bodies import headboard, lashing
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, HIGH = 6.30, 1.60, 12.0, 1.26, 1.25
AX = (6.30, 7.61, 8.92)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near", "body")
    s.chassis(FRONT, REAR, FLOOR, rail="body", rail_h=.17)
    s.axles(AX, SINGLE, "steel")
    s.guards(AX, SINGLE, "each")
    s.legs(2.50, 1.06, up=sp["legs"] == "up")
    s.side_guard(3.10, AX[0] - .72)
    s.tool_box(9.75, 10.75, z=(.50, 1.02))
    s.spare_wheel(4.1, SINGLE, .76)
    s.tanks(5.3)
    headboard(s, FRONT, FLOOR, HIGH, post="body")
    if s.near:                                                                                    # the floor's boards
        for y in np.linspace(-1.2, 1.2, 13)[1:-1]:
            s.box("FLOOR JOINT", "dark", (-FRONT + .06, REAR - .06), (y - .003, y + .003), (FLOOR, FLOOR + .0012), 0, 0)
    for d in (1.0, 3.2, 5.4, 7.6, 9.8, 11.6):                                                     # stakes in their pockets
        s.box("STAKE POCKET", "body", (d - .07, d + .07), (1.215, 1.279), (FLOOR - .17, FLOOR + .006), .006, both=True)
        s.box("STAKE", "steel", (d - .04, d + .04), (1.17, 1.245), (FLOOR - .02, FLOOR + 1.10), .010, both=True)
        s.box("STAKE HEAD", "black", (d - .044, d + .044), (1.166, 1.249), (FLOOR + 1.10, FLOOR + 1.12), .008, both=True)
    lashing(s, -FRONT, REAR, FLOOR, 1.272, 1.1)
    s.markers((-1.1, 1.6, 4.3, 6.9, 9.4, 11.8), FLOOR - .12, 1.281, (.10, .014, .034))
    s.front_lamps(-FRONT - .035, FLOOR + .06, 1.12)
    s.head(-FRONT - .03, FLOOR + .30)
    s.rear(REAR, .62, "round")
    s.rubber_arms(REAR - .05, 1.02)
    return s.done([(-FRONT, REAR, 1.275, FLOOR - .17, FLOOR), (-FRONT - .03, -FRONT + .04, 1.24, FLOOR, FLOOR + HIGH), (-FRONT, REAR - .1, .62, .80, FLOOR - .17), (REAR - .1, REAR, 1.21, .55, .69)], sp)


def size(sp):
    return _size(FIRST, FRONT + .04, REAR, 2.55, FLOOR + HIGH + .02)


DESIGN = Design("semi_flat_long", "Flat bed with stakes", "semi_flat", size, make, weight=2, colour="RAL 3003", hitch=hitch(FIRST),
                about="A long level wooden bed at 1.26 m, headboard, stakes and lashing rings: steel, timber, machines in crates.")
