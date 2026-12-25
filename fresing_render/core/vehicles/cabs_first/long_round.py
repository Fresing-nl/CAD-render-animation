"""Long distance, of today: a longer round nose, a low raked screen in one sweep, slim lamps in the corners, small mouths, closed sides (task 0836c1).

Our own design. Cab over engine, 4 x 2 tractor, wheelbase 3.80 m; the longer nose the EU allows since 2020 (sizes in ``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import rounded, rect
from ..spec import Design, Size
from ..truck_kit import CabShape, Truck, less, pressed, sym, wheel_round

RX, END = -3.80, -4.72
TOP = 3.74
CAB = CabShape(
    back=-.86,
    front=[(.28, 1.40), (.45, 1.50), (.75, 1.545), (1.1, 1.55), (1.5, 1.535), (1.85, 1.50), (2.1, 1.455), (2.6, 1.32), (3.0, 1.19), (3.3, 1.03), (3.6, .75)],
    bow=[(.3, .21), (1.1, .20), (1.9, .19), (2.6, .15), (3.1, .12)],
    plan=[(-.9, 1.215), (-.8, 1.24), (-.4, 1.25), (.7, 1.25), (1.0, 1.235), (1.2, 1.20), (1.4, 1.13)],
    tuck=[(.28, .97), (.5, 1.0), (2.0, 1.0), (2.7, .975), (3.2, .945), (3.5, .90), (3.8, .84)],
    roof=[(-.9, 3.64), (-.6, 3.69), (0, 3.69), (.4, 3.66), (.7, 3.59), (.9, 3.50), (1.1, 3.36), (1.4, 3.12)],
    lean=[(2.3, 0), (3.6, .10)], rows=[.30, .37, .60, .95, 1.45, 2.0], rc=.24, rt=.18, ry=.12, crown=.045, power=2.5, mids=(-.3, .25))


def make(sp, level="near", split=False):
    height, scores = pressed([(-.76, 1.98, -.14, 3.28, .10)], .010, .04)
    t = Truck(sp, level, split, CAB, height=height, scores=scores, open_doors=("door_fl",) if sp["doors"] == "driver" else ())
    t.arch(.61, 1.08, -.86, trim=.055)
    # ---- windows: the screen low and wide, the side window's sill falling forward
    screen = sym(rounded([(0, 1.86), (.80, 1.90), (1.09, 1.99), (1.115, 2.40), (1.03, 2.93), (.85, 3.03), (0, 3.07)], [0, .2, .10, .2, .10, .15, 0], 6))
    t.pane("WINDSCREEN", screen, "front", .055)
    glass = rounded([(-.01, 2.09), (.62, 2.01), (1.12, 1.80), (1.125, 1.98), (.92, 2.62), (.74, 2.82), (-.01, 2.86)], [.05, .3, .05, .2, .25, .12, .07], 6)
    t.pane("DOOR GLASS", glass, "side", .04)
    # ---- the door reaches down over the upper steps
    door = less(rounded([(1.20, .92), (1.215, 1.70), (1.20, 2.0), (.97, 2.67), (.78, 2.89), (-.07, 2.94), (-.07, 1.12), (.5, .92)], [.04, .2, .3, .3, .12, .06, .03, .03], 6), wheel_round(t.az, .705))
    well = rounded([(.70, .40), (1.20, .40), (1.20, .905), (.62, .905)], .04, 4)
    t.steps(well, (.42, .74), y=1.02)
    t.door(door, 1.17, 1.19)
    t.panel("LOCKER FLAP", t.s2(rounded([(-.80, 1.17), (-.12, 1.17), (-.12, 1.90), (-.80, 1.90)], .035)))
    # ---- the front
    mouth = sym(rounded([(0, 1.28), (.72, 1.30), (.90, 1.46), (0, 1.45)], [0, .05, .05, 0], 6))
    low = sym(rounded([(0, .57), (.60, .57), (.72, .80), (.70, 1.10), (0, 1.115)], [0, .06, .08, .06, 0], 6))
    slit = rounded([(.80, .56), (1.12, .60), (1.14, .70), (.82, .72)], .03, 4)
    lamp = rounded([(.80, .93), (1.02, .92), (1.34, 1.02), (1.34, 1.38), (1.10, 1.17), (.82, 1.09)], [.05, .1, 0, 0, .12, .05], 6)
    t.opening("GRILLE", mouth, .10)
    t.opening("INTAKE", low, .12)
    t.opening("AIR SLIT", slit, .08, pair=True, deep=.5)
    bowls = [("dipped.L", "dipped", .885, 1.005, .048, True, .06), ("main.L", "main", 1.005, 1.025, .048, True, .07), ("turn_front.L", "indicator", 1.10, 1.075, .026, False, .06)]
    t.headlamps(lamp, bowls, [("drl.L", "daytime", [(.84, 1.072), (.96, 1.09), (1.07, 1.125), (1.13, 1.17), (1.175, 1.235)], .009, .016),
                              ("position.L", "front_position", [(.86, .944), (.95, .938), (1.04, .948)], .006, .016)], .13, deep=.50)
    t.panel("LOWER BUMPER", t.f([(-1.5, .1), (1.5, .1), (1.5, .50), (-1.5, .50)], .8), "black", r=.004)
    t.panel("BUMPER", t.f([(-1.5, .4), (1.5, .4), (1.5, .90), (-1.5, .90)], .37), r=.0025)
    t.panel("FRONT PANEL", t.f(sym(rounded([(0, 1.17), (.80, 1.17), (1.06, 1.42), (1.06, 1.84), (.80, 1.845), (0, 1.80)], [0, .05, .1, .05, .1, 0], 6)), .5))
    t.panel("CORNER PANEL", t.f2(rect(1.0, .85, 1.5, 2.02, 0), .36))
    t.rest()
    # ---- in the mouths
    honey = [(-.035, -.010), (.0, -.012), (.006, 0), (.0, .012), (-.035, .010)]
    t.across("GRILLE SLAT", "gloss", mouth, (1.335, 1.375, 1.415), honey, .012)
    t.across("INTAKE SLAT", "black", low, np.linspace(.63, 1.06, 8), honey, .014)
    t.upright("INTAKE POST", "black", low, np.linspace(-.60, .60, 9), [(-.04, -.006), (-.004, -.006), (-.004, .006), (-.04, .006)], .016)
    t.rim_of("GRILLE FRAME", "chrome", mouth, [(-.02, -.004), (.004, -.004), (.006, 0), (.003, .007), (-.02, .008)])
    t.badge(1.62, .17)
    t.plate(.455)
    t.visor(3.13, .98, reach=.13, drop=.15, sag=.05)
    t.fairing(-.845, -1.30, 1.06, 3.40, y=1.225)
    t.wipers(1.885, (.62, -.10), .66, .055)
    # ---- outside
    t.handle(.10, 1.90, "gloss")
    t.mirrors((1.10, 1.385, 2.50), [(.50, .235, .15, -.02), (.21, .235, .15, -.42)], arms=((.23, -.14), (-.50, -.15)), root=-.02)
    t.marker(-.62, 1.13)
    for y in (.94,):
        t.roof_marker(.52, y)
    if sp["extra"] == "beacons":
        t.beacons(-.1, .82)
    t.inside(1.42, 1.86, 1.02, bunk=True, curtain=True, seats=(.28, .62), wheel=.74, low=1.86, split_z=2.0)
    # ---- the chassis, closed at the sides
    t.front_axle("alloy")
    t.liner(.655, .84, 1.20)
    t.frame(END, 1.02, members=(-1.3, -2.4, -3.1))
    t.axle(RX, wheel="alloy", prop=-.6)
    for s in (1, -1):
        t.tank(s, -1.96, 1.55, "alu", .62)
    t.skirt(-.90, -3.02, .34, 1.02, cuts=(-1.95,), wheel=((RX, t.az, .66),))
    t.catwalk(-1.75, 1.15)
    t.hoses(-.90, 1.75, -1.55)
    t.fifth(RX + .60)
    t.air_tanks(-2.6, -1.7)
    t.flap(END + .20)
    t.tail(.70)
    return t.done(boxes=[((3.9, .95, .30), (-2.77, 0, .88)), ((2.12, 2.42, .68), (-1.96, 0, .68)), ((1.0, 2.4, .10), (RX, 0, 1.06))], logo=[(s, .50, 1.55, .70, .26, None) for s in (1, -1)])


def size(sp):
    return Size(END - .13, 1.56, 2.52, TOP + (.13 if sp["extra"] == "beacons" else 0))


DESIGN = Design("truck_long_round", "Long distance, round nose", "truck", size, make, colour="RAL 5005", only={"body": ("tractor",), "cab": ("sleeper",)},
                waist=lambda sp: 1.17, couplings=lambda sp: {"fifth_wheel": (RX + .60, 0.0, 1.195)})
