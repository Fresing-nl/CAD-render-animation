"""Refrigerated, short, for shops: two axles, side door with steps, tail lift, a flat cooling machine with two fans (task 0836d1)."""
from __future__ import annotations

from ..kit import Door
from ..spec import Design
from ..trailer_bodies import cooler, rear_doors, walls
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, FLOOR, TOP, DEEP = 6.55, 1.35, 9.75, 1.22, 3.70, .24
AX = (6.55, 7.86)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    s.chassis(FRONT - .02, REAR, FLOOR + .03, w=2.54, rail="chassis", pin=1.12, deep=.36)
    s.axles(AX, SINGLE, "steel")
    s.guards(AX, SINGLE, "each")
    s.legs(2.40, 1.02, up=sp["legs"] == "up")
    s.side_guard(4.25, AX[0] - .72, "panel", (.40, 1.05))
    s.side_guard(AX[-1] + .75, REAR - .35, "panel", (.40, 1.05))
    s.tanks(5.0, n=1)
    walls(s, FRONT, REAR, FLOOR + .03, TOP, 2.58, "panels", low=.16)
    s.zone = 1
    for y in (1, -1):                                                                             # the door in the side, on the kerb's side
        if y < 0:
            d0, d1, z0, z1 = 2.75, 3.65, FLOOR + .06, TOP - .42
            s.box("SIDE DOOR FRAME", "alu", (d0 - .07, d1 + .07), (y * 1.27, y * 1.300), (z0 - .06, z1 + .07), .010)
            s.box("SIDE DOOR", "body", (d0, d1), (y * 1.26, y * 1.304), (z0, z1), .012, node="door_side")
            s.tube("LOCK BAR", "galv", [(d1 - .12, y * 1.313, z0 + .02), (d1 - .12, y * 1.313, z1 - .02)], .014, 8, node="door_side")
            s.box("LOCK HANDLE", "galv", (d1 - .42, d1 - .10), (y * 1.313, y * 1.324), (z0 + .78, z0 + .82), .005, node="door_side")
            for z in (z0 + .2, (z0 + z1) / 2, z1 - .2):
                s.box("BOX HINGE", "steel", (d0 - .06, d0 + .08), (y * 1.29, y * 1.314), (z - .04, z + .04), .007)
            for k, z in enumerate((.42, .72, 1.00)):
                s.box("STEP", "alu", (d0 + .1, d1 - .1), (y * (1.24 - .05 * k), y * (1.00 - .05 * k)), (z - .018, z + .018), .006)
            for d in (d0 + .1, d1 - .1):
                s.side_plate("STEP SIDE", "alu", [(d - .008, .38), (d + .008, .38), (d + .008, 1.1), (d - .008, 1.1)], (-1.22, -.95), both=False)
    s.m.doors["door_side"] = Door((s.x(2.74), -1.318, 0.0), "z", 100.0)
    rear_doors(s, REAR - .02, 2.58, FLOOR + .03, TOP, frame="stainless", head=.14, hinges=3, bars=1, post=.11, leaf=.05)
    cooler(s, FRONT, (2.05, 3.60), 2.15, DEEP, "slim")
    s.zone = 0
    # the tail lift, folded up against the doors: a ribbed plate, its arms and rams below
    z0 = .98
    s.box("TAIL LIFT", "alu", (REAR + .03, REAR + .085), (-1.20, 1.20), (z0, z0 + 1.72), .012, node="tail_lift")
    for q in range(14 if s.near else 0):
        s.box("TAIL LIFT RIB", "alu", (REAR + .083, REAR + .092), (-1.14, 1.14), (z0 + .12 + q * .11, z0 + .145 + q * .11), .003, node="tail_lift")
    s.m.doors["tail_lift"] = Door((s.x(REAR + .05), 0.0, z0), "y", 90.0)                            # down it lies flat; before the doors open
    for y in (.52, -.52):
        s.tube("TAIL LIFT ARM", "chassis", [(REAR - .75, y, .66), (REAR - .20, y, .60), (REAR + .05, y, .96)], .045, 8)
        s.tube("TAIL LIFT RAM", "steel", [(REAR - .80, y * .8, .78), (REAR - .02, y * .8, .84)], .030, 8)
    s.tube("TAIL LIFT TUBE", "chassis", [(REAR - .75, -.75, .68), (REAR - .75, .75, .68)], .075, 12)
    s.markers((-.9, 1.7, 4.2, 6.9, 9.5), FLOOR - .08, 1.297, (.10, .014, .034))
    s.tape(-FRONT + .2, REAR - .2, FLOOR + .06, 1.2885)
    s.front_lamps(-FRONT, FLOOR + .12, 1.12, TOP - .07)
    s.head(-FRONT, 1.36)
    s.rear(REAR + .06, .56, "round", h=.15, arms=0)
    s.outline_high(REAR - .02, 1.12, TOP - .07)
    return s.done([(-FRONT, REAR, 1.29, FLOOR - .15, TOP), (-FRONT - DEEP, -FRONT, 1.07, 2.05, 3.6), (-FRONT, REAR - .1, .62, .86, FLOOR), (4.25, 5.83, 1.24, .4, 1.1), (REAR - .1, REAR + .06, 1.21, .49, .63)], sp)


def size(sp):
    return _size(FIRST, FRONT + DEEP + .02, REAR + .10, 2.58, TOP, conditioned=True)


DESIGN = Design("semi_reefer_town", "Refrigerated, for shops", "semi_reefer", size, make, weight=1.5, colour="RAL 6018", hitch=hitch(FIRST, 1.12),
                about="Short and lower, two axles: a door with steps in the side, a tail lift, a flat cooling machine with two fans.")
