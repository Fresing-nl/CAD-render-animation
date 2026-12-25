"""Curtain side, 13.6 m, today's look: smooth skirts, aluminium wheels, one strip lamp a side (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import curtain, rear_doors, tarp_roof, buffers
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, TOP = 6.32, 1.60, 12.0, 1.27, 4.0
AX = (6.32, 7.63, 8.94)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    s.chassis(FRONT, REAR, FLOOR)
    s.axles(AX, SINGLE, "alu")
    s.guards(AX, SINGLE, "wide")
    s.legs(2.55, 1.06, up=sp["legs"] == "up")
    s.side_guard(3.05, AX[0] - .72, "panel", (.38, 1.1))
    s.side_guard(AX[-1] + .75, REAR - .42, "panel", (.38, 1.1))
    s.tanks(5.2)
    s.zone = 1
    s.box("BOX FRONT", "body", (-FRONT + .005, -FRONT + .045), (-1.21, 1.21), (FLOOR - .10, TOP - .06), .004)
    s.box("CORNER POST", "alu", (-FRONT, -FRONT + .13), (1.17, 1.275), (FLOOR - .12, TOP - .01), .045, 3, both=True)
    s.box("CANT RAIL", "alu", (-FRONT + .01, REAR - .102), (1.19, 1.275), (TOP - .13, TOP), .030, 2, both=True)
    s.box("CANT RAIL", "alu", (-FRONT, -FRONT + .10), (-1.2, 1.2), (TOP - .13, TOP), .030, 2)
    tarp_roof(s, FRONT - .08, REAR - .1, TOP, 2.42)
    curtain(s, -FRONT + .13, REAR - .10, 1.250, FLOOR - .13, TOP - .12, .66)
    rear_doors(s, REAR, 2.55, FLOOR, TOP, bars=2, frame="alu", head=.14)
    s.zone = 0
    s.markers((-1.1, 1.5, 4.2, 6.9, 9.4, 11.7), FLOOR - .10, 1.281, (.10, .014, .034))
    s.tape(-FRONT + .2, REAR - .2, FLOOR - .055, 1.2775, (REAR + .011, 1.25, FLOOR - .055, TOP - .06), TOP - .16)
    s.front_lamps(-FRONT, FLOOR + .10, 1.12, TOP - .07)
    s.head(-FRONT + .02, 1.36)
    s.rear(REAR, .60, "strip")
    s.outline_high(REAR, 1.12, TOP - .065)
    buffers(s, REAR, 2.55, FLOOR - .14, .26)
    s.box("MUD GUARD REAR", "black", (REAR - .10, REAR - .02), (-1.2, 1.2), (FLOOR - .40, FLOOR - .13), .01)
    return s.done([(-FRONT, REAR, 1.275, FLOOR - .14, TOP), (-FRONT, REAR - .1, .62, .80, FLOOR), (3.05, AX[0] - .72, 1.24, .38, 1.12), (REAR - .1, REAR, 1.21, .53, .67)], sp)


def size(sp):
    return _size(FIRST, FRONT, REAR, 2.55, TOP)


DESIGN = Design("semi_curtain_long", "Curtain side, smooth", "semi_curtain", size, make, weight=3, version=2, colour="RAL 5017", hitch=hitch(FIRST),
                about="Today's motorway trailer: skirts along the sides, forged wheels, strip lamps.")
