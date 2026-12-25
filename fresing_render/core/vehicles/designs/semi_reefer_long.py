"""Refrigerated, 13.6 m, 2.60 m wide: thick smooth walls, the cooling machine on the front, stainless rear frame (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import buffers, cooler, rear_doors, walls
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, TOP, DEEP = 6.30, 1.60, 12.0, 1.28, 4.0, .43
AX = (6.30, 7.61, 8.92)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    s.chassis(FRONT - .02, REAR, FLOOR, w=2.56, rail="chassis")
    s.axles(AX, SINGLE, "alu")
    s.guards(AX, SINGLE, "wide")
    s.legs(2.50, 1.06, up=sp["legs"] == "up")
    s.side_guard(4.55, AX[0] - .72, "rails")
    s.pallet_box(9.70, 11.0, (.46, 1.04))
    s.tube("COOLER TANK", "alu", [(3.05, 0.95, .74), (4.40, .95, .74)], .27, 20)                 # the machine's fuel
    s.tanks(5.2)
    walls(s, FRONT, REAR, FLOOR, TOP, 2.60, "smooth", low=.16, trim="alu")
    s.zone = 1
    s.box("KICK STRIP", "stainless", (-FRONT + .1, REAR - .12), (1.29, 1.302), (FLOOR + .02, FLOOR + .28), .003, both=True)
    rear_doors(s, REAR, 2.60, FLOOR, TOP, frame="stainless", head=.16, hinges=4, post=.12, sill=.18, leaf=.06)
    cooler(s, FRONT, style="tall", deep=DEEP)
    s.zone = 0
    s.markers((-1.1, 1.5, 4.2, 6.9, 9.4, 11.7), FLOOR - .11, 1.307, (.10, .014, .034))
    s.tape(-FRONT + .2, REAR - .2, FLOOR + .32, 1.2985, (REAR + .011, 1.27, FLOOR - .10, TOP - .06), TOP - .20)
    s.front_lamps(-FRONT, FLOOR + .10, 1.12, TOP - .08)
    s.head(-FRONT, 1.42)
    s.rear(REAR, .60, "strip")
    s.outline_high(REAR, 1.12, TOP - .08)
    buffers(s, REAR, 2.60, FLOOR - .19, .24)
    return s.done([(-FRONT, REAR, 1.30, FLOOR - .18, TOP), (-FRONT - DEEP, -FRONT, 1.02, 1.95, 3.85), (-FRONT, REAR - .1, .62, .80, FLOOR), (9.7, 11.0, 1.18, .46, 1.04), (REAR - .1, REAR, 1.21, .53, .67)], sp)


def size(sp):
    return _size(FIRST, FRONT + DEEP + .02, REAR, 2.60, TOP, conditioned=True)


DESIGN = Design("semi_reefer_long", "Refrigerated, long distance", "semi_reefer", size, make, weight=3, version=2, colour="RAL 9016", hitch=hitch(FIRST),
                about="Thick smooth walls 2.60 m wide, a tall cooling machine, stainless rear, pallet box and fuel tank.")
