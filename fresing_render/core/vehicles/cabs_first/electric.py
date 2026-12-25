"""Electric, of tomorrow: a closed painted face with one thin line of light, the screen and the pillars one black visor, cameras for mirrors, batteries behind
smooth covers, lids on the wheels (task 0836c1).

Our own design. Cab over engine, 4 x 2 tractor, wheelbase 3.95 m (sizes in ``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import rbox, rect, rounded
from ..spec import Design, Size
from ..truck_kit import CabShape, Truck, less, sym, wheel_round

RX, END = -3.95, -4.84
CAB = CabShape(
    back=-1.005,
    front=[(.26, 1.22), (.42, 1.33), (.7, 1.385), (1.2, 1.40), (1.7, 1.37), (2.0, 1.31), (2.5, 1.12), (2.75, .98), (3.0, .74), (3.2, .4)],
    bow=[(.3, .27), (1.2, .27), (2.0, .25), (2.8, .20)],
    plan=[(-1.03, 1.215), (-.93, 1.245), (.6, 1.25), (.85, 1.23), (1.05, 1.18), (1.25, 1.08)],
    tuck=[(.26, .96), (.5, 1.0), (1.9, 1.0), (2.45, .965), (2.8, .92), (3.1, .85)],
    roof=[(-1.03, 2.90), (-.7, 2.955), (0, 2.96), (.4, 2.91), (.7, 2.82), (.9, 2.72), (1.2, 2.56)],
    lean=[(1.9, 0), (3.0, .09)], rows=[.28, .35, .58, .95, 1.4, 1.86], rc=.26, rt=.20, ry=.15, crown=.05, power=2.15, mids=(-.42, .16))


def make(sp, level="near", split=False):
    t = Truck(sp, level, split, CAB, open_doors=("door_fl",) if sp["doors"] == "driver" else ())
    t.arch(.60, 1.04, -1.005, trim=.03, mat="gloss", lift=.002)
    # ---- one black visor: the screen, and the pillars round the corner to the side windows
    screen = sym(rounded([(0, 1.66), (.70, 1.69), (1.10, 1.78), (1.10, 2.10), (1.035, 2.56), (.80, 2.69), (0, 2.73)], [0, .2, .02, .2, .06, .15, 0], 6))
    t.pane("WINDSCREEN", screen, "front", .06)
    glass = rounded([(-.04, 1.90), (.60, 1.86), (.95, 1.80), (.90, 2.20), (.74, 2.51), (-.04, 2.56)], [.06, .3, .04, .3, .10, .08], 6)
    t.pane("DOOR GLASS", glass, "side", .035)
    t.panel("PILLAR", t.s2(rounded([(1.012, 1.775), (1.6, 1.70), (1.6, 2.80), (.71, 2.615), (.81, 2.51), (.955, 2.22)], [.0, 0, 0, .04, .1, .2], 5)), "gloss", lift=-.002, r=.0015)
    door = less(rounded([(1.03, .74), (1.03, 1.80), (.965, 2.21), (.79, 2.58), (.71, 2.63), (-.10, 2.67), (-.10, .80)], [.05, .3, .3, .1, .06, .08, .03], 6), wheel_round(t.az, .665))
    t.steps(rounded([(.68, .38), (1.06, .38), (1.06, .70), (.66, .70)], .05, 5), (.42,), y=1.03, tread="alu")
    t.panel("SILL", t.s2(rect(.40, .1, 1.12, .725, 0)), "gloss", r=.003)
    t.door(door, 1.0, 1.17)
    t.panel("SLEEPER PANEL", t.s2(rounded([(-.90, 1.12), (-.15, 1.12), (-.15, 2.60), (-.83, 2.60)], .06, 5)), r=.002)
    # ---- the front: one line across, its outer parts light by day (R48 wants 0.60 m between them), two lamps upright in the black jaw
    t.panel("LIGHT LINE", t.f(rect(-1.5, 1.245, 1.5, 1.335, 0), .40), "gloss", r=.002)
    t.lines([("drl.L", "daytime", [(y, 1.29) for y in np.linspace(.33, .96, 11)], .009, -.003), ("turn_front.L", "indicator", [(y, 1.29) for y in np.linspace(.99, 1.12, 6)], .009, -.003)])
    t.strip("LIGHT LINE MIDDLE", "lens_glass", [(y, 1.29) for y in np.linspace(-.31, .31, 9)], [(-.004, -.009), (.008, -.007), (.010, 0), (.008, .007), (-.004, .009)])
    lamp = rounded([(.80, .62), (.97, .62), (.99, .98), (.82, .98)], .055, 6)
    t.headlamps(lamp, [("dipped.L", "dipped", .902, .875, .052, True, .05), ("main.L", "main", .890, .735, .052, True, .05)],
                [("position.L", "front_position", [(.845, .658), (.89, .655), (.935, .658)], .006, .012)], .12, deep=.55)
    low = sym(rounded([(0, .49), (.60, .49), (.70, .60), (0, .60)], [0, .03, .04, 0], 5))
    t.opening("INTAKE", low, .10)
    jaw = sym(rounded([(0, .1), (1.5, .1), (1.5, .55), (1.04, .62), (1.03, 1.03), (.77, 1.03), (.73, .68), (0, .66)], [0, 0, 0, .1, .05, .05, .06, 0], 6))
    t.panel("JAW", t.f(jaw, .42), "gloss", r=.003)
    t.panel("FRONT PANEL", t.f(sym(rounded([(0, 1.34), (1.02, 1.34), (1.02, 1.66), (0, 1.60)], [0, .03, .08, 0], 6)), .45), r=.002)
    t.rest()
    t.across("INTAKE SLAT", "dark", low, (.525, .565), [(-.035, -.006), (.0, -.007), (.004, 0), (.0, .007), (-.035, .006)], .012)
    t.badge(1.47, .16)
    t.plate(.40)
    t.wipers(1.69, (.60, -.12), .62, .055)
    t.handle(.04, 1.62, "gloss", .22)
    t.camera_wing(.66, 2.60, .27)
    t.marker(-.70, 1.075)
    for y in (.92,):
        t.roof_marker(.46, y)
    if sp["extra"] == "beacons":
        t.beacons(-.2, .80)
    # the socket behind its flap, on the driver's side
    t.pair([rbox("CHARGE FLAP", "gloss", (.20, .012, .26), (-.56, 1.247, 1.60), .03, 2)])
    t.inside(1.20, 1.66, .88, bunk=True, seats=(.18, .60), wheel=.60, bow=.26, low=1.70, split_z=1.80)
    # ---- the chassis: all behind covers
    t.front_axle("cover")
    t.liner(.64, .84, 1.18, flap=False)
    t.frame(END, .985, members=(-1.3, -2.4, -3.2))
    t.axle(RX, wheel="cover", prop=RX + .5)
    for s in (1, -1):
        t.box("BATTERY", "chassis", s, -2.10, 2.1, .62, h=.62, w=.62, y=.84, ribs=0)
    t.skirt(-.70, -3.24, .30, .90, y=1.225, cuts=(-1.54, -2.38), wheel=((RX, t.az, .66), (0, t.az, .66)))
    t.skirt(-1.03, -3.24, .905, 1.0, y=1.215, mat="gloss", foot=False)
    t.catwalk(-2.10, 1.6, 1.8)
    t.fairing(-.985, -1.30, 1.06, 2.66, y=1.225)
    t.hoses(-1.03, 1.62, -1.68)
    t.fifth(RX + .60)
    t.flap(END + .20)
    t.tail(.68)
    return t.done(boxes=[((4.0, .95, .28), (-2.85, 0, .84)), ((2.5, 2.44, .70), (-1.97, 0, .65)), ((1.0, 2.4, .10), (RX, 0, 1.06))],
                  logo=[(s, .45, 1.36, .66, .22, None) for s in (1, -1)])


def size(sp):
    return Size(END - .13, 1.40, 2.51, 3.01 + (.13 if sp["extra"] == "beacons" else 0))


DESIGN = Design("truck_electric", "Electric, closed face", "truck", size, make, colour="RAL 9016", only={"body": ("tractor",), "cab": ("sleeper",)},
                waist=lambda sp: 1.05, couplings=lambda sp: {"fifth_wheel": (RX + .60, 0.0, 1.16)})
