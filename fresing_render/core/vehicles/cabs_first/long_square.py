"""Long distance, ten to twenty years old: a tall flat front, louvres pressed in the painted face, square lamps in a grey bumper, a big visor, a deflector on
the roof, bare tanks (task 0836c1).

Our own design. Cab over engine, 4 x 2 tractor, wheelbase 3.60 m (sizes in ``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import rect, rounded
from ..spec import Design, Size
from ..truck_kit import CabShape, Truck, less, pressed, sym, wheel_round

RX, END = -3.60, -4.55
CAB = CabShape(
    back=-.88,
    front=[(.28, 1.32), (.36, 1.365), (.98, 1.372), (1.06, 1.335), (1.9, 1.315), (2.4, 1.275), (2.95, 1.19), (3.1, 1.13), (3.3, 1.0)],
    bow=[(.3, .13), (1.0, .12), (2.0, .10), (3.1, .08)],
    plan=[(-.9, 1.23), (-.8, 1.245), (.8, 1.245), (1.1, 1.235), (1.35, 1.20)],
    tuck=[(.28, .99), (.5, 1.0), (2.0, 1.0), (2.9, .965), (3.2, .945), (3.4, .925)],
    roof=[(-.9, 3.22), (0, 3.25), (.7, 3.24), (1.0, 3.19), (1.2, 3.12), (1.4, 3.06)],
    rows=[.30, .36, .62, .97, 1.07, 1.45, 2.0], rc=.12, rt=.12, ry=.08, crown=.05, power=3.6, mids=(-.3, .25))


def make(sp, level="near", split=False):
    height, scores = pressed([(-.78, 2.02, -.14, 2.18, .03), (-.80, 1.30, 1.02, 1.36, .02)], .009, .025)
    t = Truck(sp, level, split, CAB, height=height, scores=scores, open_doors=("door_fl",) if sp["doors"] == "driver" else ())
    t.arch(.62, 1.10, -.88, trim=.07)
    screen = sym(rounded([(0, 1.99), (1.10, 2.02), (1.09, 2.86), (0, 2.90)], [0, .07, .08, 0], 6))
    t.pane("WINDSCREEN", screen, "front", .045)
    glass = rounded([(-.01, 2.04), (.60, 2.04), (.72, 1.94), (1.03, 1.94), (.985, 2.40), (.90, 2.84), (-.01, 2.84)], [.05, .05, .05, .05, .2, .08, .06], 6)
    t.pane("DOOR GLASS", glass, "side", .035)
    t.pane("SLEEPER WINDOW", rect(-.66, 2.30, -.26, 2.74, .07), "side", .03)
    door = less(rounded([(1.09, 1.30), (1.09, 2.0), (1.05, 2.42), (.95, 2.91), (-.08, 2.91), (-.08, 1.22)], [.03, .3, .3, .09, .06, .03], 6), wheel_round(t.az, .72))
    well = rounded([(.72, .40), (1.10, .40), (1.10, 1.26), (.56, 1.26), (.72, .98)], [.03, .03, .03, .03, .1], 4)
    t.steps(well, (.42, .72, 1.00), y=1.04)
    t.door(door, 1.05, 1.19)
    t.panel("LOCKER FLAP", t.s2(rect(-.80, 1.22, -.16, 1.80, .03)))
    # ---- the front: a painted face with four wide louvres over a deep grey bumper
    zs = (1.24, 1.38, 1.52, 1.66)
    slots = [sym(rounded([(0, z), (.90 + .012 * k, z), (.94 + .012 * k, z + .072), (0, z + .072)], [0, .02, .03, 0], 4)) for k, z in enumerate(zs)]
    for o in slots:
        t.opening("GRILLE", o, .08)
    low = sym(rounded([(0, .54), (.56, .54), (.56, .74), (0, .74)], [0, .03, .03, 0], 4))
    t.opening("INTAKE", low, .10)
    lamp = rounded([(.68, .60), (1.15, .60), (1.15, .86), (.68, .86)], .035, 5)
    fog = rounded([(.70, .43), (.98, .43), (.98, .54), (.70, .54)], .02, 4)
    bowls = [("dipped.L", "dipped", .785, .735, .078, False, .055), ("main.L", "main", .945, .735, .062, False, .055), ("turn_front.L", "indicator", 1.075, .735, .045, False, .05)]
    t.headlamps(lamp, bowls, [("drl.L", "daytime", [(.71, .628), (.85, .628), (1.0, .628)], .009, .014), ("position.L", "front_position", [(1.03, .628), (1.075, .628), (1.12, .628)], .007, .014)],
                .10, bezel="reflector", deep=.6)
    t.headlamps(fog, [("fog.L", "front_fog", .84, .485, .042, False, .03)], (), .06, cover=None, deep=.5, name="FOG LAMP")
    t.panel("BUMPER", t.f([(-1.5, .1), (1.5, .1), (1.5, 1.015), (-1.5, 1.015)], .29), "grey", gap=.012, r=.006, depth=.03)
    t.panel("CORNER PANEL", t.f2(rect(1.065, 1.03, 1.5, 1.96, 0), .22), "black", r=.004, lift=.012, depth=.03)
    t.panel("FRONT PANEL", t.f(sym(rounded([(0, 1.05), (1.04, 1.05), (1.04, 1.93), (0, 1.93)], [0, .04, .04, 0], 5)), .5))
    t.rest()
    lip = [(-.05, .012), (.0, .014), (.012, .004), (.010, -.004), (-.05, -.004)]
    for z, o in zip(zs, slots):
        t.across("GRILLE SLAT", "body", o, (z + .012,), lip, .004)
        t.across("GRILLE SLAT", "black", o, (z + .046,), [(-.05, -.004), (-.012, -.004), (-.012, .004), (-.05, .004)], .010)
    t.across("INTAKE SLAT", "black", low, np.linspace(.585, .695, 3), [(-.035, -.009), (.0, -.010), (.006, 0), (.0, .010), (-.035, .009)], .010)
    t.strip("CHROME STRIP", "chrome", [(y, 1.80) for y in np.linspace(-.50, .50, 9)], [(0, -.012), (.008, -.010), (.010, 0), (.008, .010), (0, .012)])
    t.badge(1.86, .115)
    t.plate(.435)
    t.visor(2.92, 1.10, reach=.20, drop=.11, sag=.012, feet=(.30, 1.0), off=.05)
    t.wipers(2.02, (.80, .22, -.36), .50, .05)
    t.handle(.10, 1.72)
    t.rail(-.115, 1.42, 2.25)
    t.mirrors((1.16, 1.42, 2.44), [(.44, .20, .13, .02), (.20, .20, .13, -.34)], "black", arms=((.27, -.18), (-.46, -.18)), root=-.22)
    t.marker(-.60, 1.16)
    for y in (.98,):
        t.roof_marker(1.02, y)
    t.horns(.80, (.62, -.62))
    t.deflector(-.86, .42, 3.8)
    if sp["extra"] == "beacons":
        t.beacons(.62, .98)
    t.inside(1.42, 1.94, .98, bunk=True, curtain=True, seats=(.24, .62), wheel=.68)
    # ---- the chassis, open: drum tank left, box tank and batteries right
    t.front_axle("steel")
    t.liner(.66, .86, 1.20)
    t.frame(END, 1.04, members=(-1.3, -2.3, -2.95))
    t.axle(RX, wheel="steel", prop=-.6)
    t.tank(1, -1.98, 1.45, "round", .66, .315, y=.86)
    t.tank(-1, -2.20, 1.05, "alu", .67)
    t.box("BATTERY BOX", "black", -1, -1.32, .56, .70, h=.46)
    t.box("BATTERY BOX", "black", 1, -1.06, .26, .72, h=.40, ribs=2)
    t.catwalk(-1.75, 1.05)
    t.hoses(-.92, 1.72, -1.60)
    t.fifth(RX + .55)
    t.air_tanks(-2.7, -1.9)
    t.flap(END + .18)
    t.tail(.72)
    return t.done(boxes=[((3.7, .95, .30), (-2.7, 0, .90)), ((1.6, 2.30, .60), (-1.95, 0, .68)), ((1.0, 2.4, .10), (RX, 0, 1.06)), ((1.1, 2.0, .40), (-.30, 0, 3.45))],
                  logo=[(s, .48, 1.56, .72, .22, None) for s in (1, -1)])


def size(sp):
    return Size(END - .13, 1.38, 2.50, 3.86)


DESIGN = Design("truck_long_square", "Long distance, square front", "truck", size, make, colour="RAL 3020", only={"body": ("tractor",), "cab": ("sleeper",)},
                waist=lambda sp: 1.33, couplings=lambda sp: {"fifth_wheel": (RX + .55, 0.0, 1.215)})
