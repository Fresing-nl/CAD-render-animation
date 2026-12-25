"""Curtain over aluminium drop boards, about fifteen years old: posts, rail guards, round lamps, spare wheel (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..spec import Design
from ..trailer_bodies import curtain, rear_doors, tarp_roof
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, TOP = 6.30, 1.60, 12.0, 1.27, 3.96
AX = (6.30, 7.61, 8.92)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    s.chassis(FRONT, REAR, FLOOR, rail="chassis", rail_h=.17)
    s.axles(AX, SINGLE, "steel")
    s.guards(AX, SINGLE, "each")
    s.legs(2.50, 1.06, up=sp["legs"] == "up", style="square")
    s.side_guard(3.10, AX[0] - .72)
    s.spare_wheel(4.0, SINGLE, .76)
    s.tool_box(9.75, 10.55, z=(.52, 1.02))
    s.tanks(5.3)
    s.zone = 1
    s.box("BOX FRONT", "body", (-FRONT + .005, -FRONT + .045), (-1.21, 1.21), (FLOOR - .10, TOP - .06), .004)
    for y in (-.62, 0, .62):
        s.box("FRONT RIB", "body", (-FRONT - .018, -FRONT + .01), (y - .035, y + .035), (FLOOR, TOP - .12), .008)
    s.box("CORNER POST", "alu", (-FRONT - .02, -FRONT + .10), (1.18, 1.275), (FLOOR - .15, TOP - .01), .010, both=True)
    s.box("CANT RAIL", "alu", (-FRONT + .01, REAR - .102), (1.20, 1.275), (TOP - .10, TOP), .010, both=True)
    s.box("CANT RAIL", "alu", (-FRONT, -FRONT + .08), (-1.2, 1.2), (TOP - .10, TOP), .010)
    tarp_roof(s, FRONT - .06, REAR - .1, TOP, 2.44)
    # the boards: five fields between posts, four planks high
    H, posts = .80, np.linspace(-FRONT + .09, REAR - .09, 6)
    for d in posts[1:-1]:
        s.box("BOARD POST", "alu", (d - .045, d + .045), (1.215, 1.27), (FLOOR - .14, FLOOR + H + .05), .008, both=True)
    for a, b in zip(posts[:-1], posts[1:]):
        for k in range(4 if s.near else 1):
            h = H / (4 if s.near else 1)
            s.box("DROP BOARD", "alu", (a + .055, b - .055), (1.235, 1.262), (FLOOR + .015 + k * h + .003, FLOOR + .015 + (k + 1) * h - .003), .006, both=True)
        for q in (.22, .78):
            s.box("BOARD HINGE", "steel", (a + (b - a) * q - .06, a + (b - a) * q + .06), (1.255, 1.279), (FLOOR - .05, FLOOR + .08), .006, both=True)
        s.box("BOARD LATCH", "steel", (b - .16, b - .07), (1.258, 1.277), (FLOOR + H - .15, FLOOR + H - .05), .005, both=True)
    curtain(s, -FRONT + .10, REAR - .10, 1.250, FLOOR + H + .02, TOP - .09, .80, billow=.020)
    rear_doors(s, REAR, 2.55, FLOOR, TOP, bars=2, frame="alu", head=.10, mat="alu")
    s.zone = 0
    s.markers((-1.1, 1.5, 4.2, 6.9, 9.4, 11.7), FLOOR - .10, 1.281, (.10, .014, .034))
    s.front_lamps(-FRONT, FLOOR + .10, 1.12, TOP - .06)
    s.head(-FRONT, 1.36)
    s.rear(REAR - .12, .60, "round")
    s.rubber_arms(REAR - .05, 1.02)
    s.outline_high(REAR, 1.12, TOP - .05)
    return s.done([(-FRONT, REAR, 1.275, FLOOR - .14, TOP), (-FRONT, REAR - .1, .62, .80, FLOOR), (REAR - .22, REAR - .12, 1.21, .53, .67)], sp)


def size(sp):
    return _size(FIRST, FRONT, REAR, 2.55, TOP)


DESIGN = Design("semi_curtain_boards", "Curtain side with drop boards", "semi_curtain", size, make, weight=1.5, colour="RAL 6005", hitch=hitch(FIRST),
                about="Older and plainer: aluminium boards under the curtain, open guard rails, round lamps, a spare wheel.")
