"""In town: a low, narrow cab with much glass, small wheels, lamps in one black band; 12 t, with a box or as a chassis for other bodies (task 0836c1).

Our own design. Cab over engine, 4 x 2, wheelbase 4.40 m, 245/70 R 17.5 tyres (sizes in ``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import rect, rounded
from ..truck_frame import Cab, Mount, Seam
from ..truck_kit import CabShape, Truck, less, sym, wheel_round

RX, END, ZF = -4.40, -7.02, .90
CAB = CabShape(
    back=-.50,
    front=[(.24, 1.20), (.36, 1.30), (.7, 1.335), (1.1, 1.335), (1.38, 1.315), (1.7, 1.22), (2.1, 1.055), (2.45, .90), (2.6, .78)],
    bow=[(.3, .17), (1.2, .17), (1.8, .15), (2.5, .12)],
    plan=[(-.5, 1.115), (-.4, 1.135), (.7, 1.14), (1.0, 1.12), (1.25, 1.06)],
    tuck=[(.24, .97), (.45, 1.0), (1.5, 1.0), (2.1, .965), (2.45, .93), (2.7, .88)],
    roof=[(-.5, 2.60), (-.2, 2.64), (.4, 2.63), (.7, 2.58), (.95, 2.49), (1.3, 2.36)],
    lean=[(1.5, 0), (2.5, .06)], rows=[.26, .33, .52, .82, 1.15, 1.48], rc=.17, rt=.12, ry=.10, crown=.05, power=2.7, mids=(-.18, .22))


def make(v):
    t = Truck({}, "near" if v.near else "light", v.split, CAB, az=.378, tyre_r=.390, tyre_w=.245, rim=.2223, open_doors=("door_fl",) if v.doors == "driver" else ())
    t.arch(.485, .86, -.50, trim=.05)
    screen = sym(rounded([(0, 1.43), (.98, 1.47), (1.01, 1.75), (.93, 2.33), (0, 2.37)], [0, .10, .2, .10, 0], 6))
    t.pane("WINDSCREEN", screen, "front", .045)
    glass = rounded([(-.06, 1.52), (.42, 1.50), (.52, 1.30), (1.04, 1.30), (.985, 1.66), (.76, 2.24), (.66, 2.30), (-.06, 2.30)], [.05, .06, .10, .06, .2, .12, .08, .06], 6)
    t.pane("DOOR GLASS", glass, "side", .035)
    kerb = rounded([(.60, .98), (.98, .98), (.98, 1.20), (.60, 1.20)], .05, 4)
    t.pane("KERB WINDOW", kerb, "side", .025, side=-1)
    door = less(rounded([(1.10, .74), (1.11, 1.32), (1.05, 1.68), (.81, 2.31), (.69, 2.375), (-.13, 2.375), (-.13, .95)], [.03, .3, .3, .13, .08, .06, .03], 6), wheel_round(t.az, .565))
    t.steps(rounded([(.56, .34), (1.07, .34), (1.07, .70), (.52, .70)], .03, 4), (.40,), y=.97, inner=.78, deep=.26)
    t.door(door, 1.06, 1.08)
    # ---- the front: one black band from lamp to lamp, the mark on it; a low mouth in the bumper
    lamp = rounded([(.66, .965), (1.30, .945), (1.30, 1.215), (.70, 1.195)], [.05, 0, 0, .05], 6)
    t.headlamps(lamp, [("dipped.L", "dipped", .818, 1.076, .060, True, .06), ("main.L", "main", .932, 1.080, .050, True, .07), ("turn_front.L", "indicator", 1.02, 1.085, .026, False, .05)],
                [("drl.L", "daytime", [(.70, .992), (.85, .985), (.99, .985), (1.06, .995)], .009, .015), ("position.L", "front_position", [(.72, 1.172), (.86, 1.180), (.98, 1.186)], .006, .015)], .12, deep=.45)
    band = sym(rounded([(0, .965), (1.4, .945), (1.4, 1.225), (0, 1.235)], 0))
    t.panel("BAND", t.f(band, .45), "gloss", r=.002)
    low = sym(rounded([(0, .50), (.60, .50), (.68, .72), (0, .73)], [0, .05, .05, 0], 5))
    t.opening("INTAKE", low, .10)
    fog = rounded([(.80, .50), (.98, .51), (.98, .61), (.80, .61)], .03, 4)
    t.headlamps(fog, [("fog.L", "front_fog", .885, .557, .038, False, .03)], (), .06, cover=None, deep=.4, name="FOG LAMP")
    t.panel("LOWER BUMPER", t.f([(-1.4, .1), (1.4, .1), (1.4, .45), (-1.4, .45)], .7), "black", r=.004)
    t.panel("BUMPER", t.f([(-1.4, .4), (1.4, .4), (1.4, .80), (-1.4, .80)], .30))
    t.panel("FRONT PANEL", t.f(sym(rounded([(0, 1.24), (.86, 1.24), (.95, 1.40), (0, 1.385)], [0, .03, .03, 0], 5)), .5))
    t.rest()
    t.across("INTAKE SLAT", "black", low, np.linspace(.545, .69, 4), [(-.035, -.010), (.0, -.012), (.006, 0), (.0, .012), (-.035, .010)], .012)
    t.badge(1.10, .15)
    t.plate(.41)
    t.wipers(1.45, (.66, .02), .56, .05)
    t.handle(.02, 1.36, "black", .17)
    t.mirrors((1.10, 1.27, 1.88), [(.36, .19, .12, .03), (.17, .19, .12, -.25)], "black", arms=((.23, -.1), (-.34, -.1)), r=.013, root=-.34)
    t.marker(-.30, .93)
    t.inside(1.08, 1.42, .86, seats=(.20, .56), wheel=.56, low=1.62, split_z=1.52)
    # ---- the wheel's inner cover
    t.track = .985
    t.liner(.525, .50, 1.10)
    return t.done(logo=[(s, .42, 1.12, .60, .18, None) for s in (1, -1)])


FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
SEAM = Seam(back=-.50, roof=2.69, front=1.34, width=2.29, frame=.90, side=-.62,
            mounts=dict(roof_front=Mount((.60, 0.0, 2.60), half=.85, deep=.12),
                        roof_rear=Mount((.0, 0.0, 2.64), half=.95, deep=.34),
                        bumper=Mount((1.33, 0.0, .60), FORE, 1.05, .32),
                        grille=Mount((1.33, 0.0, 1.10), FORE, 1.05, .23),
                        door=Mount((-.30, 1.13, 1.7), LEFT, .18, .6)))
MODULE = Cab("town", "Town and region, low cab", make, asks=("doors",), seam=lambda v: SEAM, sizes=("day",), tyre=(.37, .43),
             engine_room=.46, usual={"axles": "4x2", "body": "box", "tyre": "245/70R17.5", "rim": "steel", "height": "low", "left": ("battery", "side_guard"), "right": ("tank", "side_guard")},
             tonnes=-.80, colour="RAL 6018", often=4, waist=lambda v: .93, close=False)
