"""Long distance, of today: a longer round nose, a low raked screen in one sweep, slim lamps in the corners, small mouths, closed sides (task 0836c1).

Our own design. Cab over engine, 4 x 2 tractor, wheelbase 3.80 m; the longer nose the EU allows since 2020 (sizes in ``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import Door, rounded, rect
from ..slots import Slot, about, arch, corners
from ..truck_frame import Cab, Mount, Seam
from ..truck_kit import CabShape, Truck, less, pressed, sym, wheel_round

CAB = CabShape(
    back=-.86,
    front=[(.28, 1.40), (.45, 1.50), (.75, 1.545), (1.1, 1.55), (1.5, 1.535), (1.85, 1.50), (2.1, 1.455), (2.6, 1.32), (3.0, 1.19), (3.3, 1.03), (3.6, .75)],
    bow=[(.3, .21), (1.1, .20), (1.9, .19), (2.6, .15), (3.1, .12)],
    plan=[(-.9, 1.215), (-.8, 1.24), (-.4, 1.25), (.7, 1.25), (1.0, 1.235), (1.2, 1.20), (1.4, 1.13)],
    tuck=[(.28, .97), (.5, 1.0), (2.0, 1.0), (2.7, .975), (3.2, .945), (3.5, .90), (3.8, .84)],
    roof=[(-.9, 3.64), (-.6, 3.69), (0, 3.69), (.4, 3.66), (.7, 3.59), (.9, 3.50), (1.1, 3.36), (1.4, 3.12)],
    lean=[(2.3, 0), (3.6, .10)], rows=[.30, .37, .60, .95, 1.45, 2.0], rc=.24, rt=.18, ry=.12, crown=.045, power=2.5, mids=(-.3, .25))


def make(v):
    height, scores = pressed([(-.76, 1.98, -.14, 3.28, .10)], .010, .04)
    t = Truck({}, "near" if v.near else "light", v.split, CAB, height=height, scores=scores, open_doors=("door_fl",) if v.doors == "driver" else ())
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
    t.wipers(1.885, (.62, -.10), .66, .055)
    # ---- outside
    t.handle(.10, 1.90, "gloss")
    t.mirrors((1.10, 1.385, 2.50), [(.50, .235, .15, -.02), (.21, .235, .15, -.42)], arms=((.23, -.14), (-.50, -.15)), root=-.02)
    t.marker(-.62, 1.13)
    for y in (.94,):
        t.roof_marker(.52, y)
    t.inside(1.42, 1.86, 1.02, bunk=True, curtain=True, seats=(.28, .62), wheel=.74, low=1.86, split_z=2.0)
    # ---- the wheel's inner cover
    t.track = 1.04
    t.liner(.655, .84, 1.20)
    return t.done(logo=[(s, .50, 1.55, .70, .26, None) for s in (1, -1)])


FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
SEAM = Seam(back=-.86, roof=3.74, front=1.56, width=2.52, frame=1.02, side=-.95,
            mounts=dict(roof_front=Mount((.55, 0.0, 3.63), half=.80, deep=.12),
                        roof_rear=Mount((-.25, 0.0, 3.68), half=1.0, deep=.32),
                        bumper=Mount((1.52, 0.0, .75), FORE, 1.05, .32),
                        grille=Mount((1.54, 0.0, 1.36), FORE, 1.05, .23),
                        door=Mount((-.62, 1.24, 2.2), LEFT, .2, .8)))
_T = ("truck", "now", "round_nose")
# measured from its own drawing (``slots.measured``, ``slots.surface``)
SLOTS = (
    Slot("bumper", (1.50, 0, .60), corners(-1.19, -.297, 1.19, .298), drawn=("BUMPER", "LOWER BUMPER", "NUMBER PLATE"), on="frame", room=(.09, .20), tags=_T,
         bow=((-1.19, -.235), (-1.1, -.16), (-.815, -.045), (-.407, -.001), (.407, -.001), (.815, -.045), (1.1, -.16), (1.19, -.235))),
    Slot("intake", (1.52, 0, .842), corners(-.717, -.271, .717, .270), drawn=("INTAKE",), on="frame", inside="bumper", room=(.20, .06), tags=_T, bow=((-.717, -.05), (-.478, -.02), (.478, -.02), (.717, -.05))),
    Slot("foglamps", (1.426, .967, .642), corners(-.163, -.076, .164, .076), drawn=("AIR SLIT",), pair=True, on="frame", inside="bumper", room=(.07, .06), tags=_T, bow=((-.163, 0), (0, -.066), (.164, -.17))),
    Slot("headlamps", (1.449, .996, 1.08), corners(-.189, -.155, .188, .156), drawn=("HEAD LAMP", "INDICATOR", "DAY LIGHT"), pair=True, room=(.35, .08), form="long_round", tags=_T, bow=((-.189, 0), (0, -.05), (.10, -.12), (.188, -.24))),
    Slot("hatch", (1.534, 0, 1.507), ((-.79, -.334), (.79, -.334), (.80, -.262), (1.056, -.262), (1.056, .335), (-1.056, .335), (-1.056, -.262), (-.80, -.262)), drawn=("FRONT PANEL", "BADGE"), room=(.10, .06), tags=_T,
         bow=((-1.056, -.15), (-.792, -.045), (-.528, -.016), (0, 0), (.528, -.016), (.792, -.045), (1.056, -.15)), lean=((-.334, 0), (0, -.013), (.335, -.046))),
    Slot("grille", (1.53, 0, 1.369), corners(-.83, -.095, .83, .095), drawn=("GRILLE",), inside="hatch", room=(.18, .06), tags=_T, bow=((-.83, -.062), (-.554, -.016), (.554, -.016), (.83, -.062))),
    Slot("visor", (1.186, 0, 3.04), corners(-.98, -.11, .98, .11), drawn=("SUN VISOR", "VISOR FOOT"), open=False, room=(.12, .28), bare=True, tags=_T, bow=((-1, -.081), (-.5, -.017), (0, 0), (.5, -.017), (1, -.08)), lean=((-.12, 0), (.12, -.104))),
    Slot("mirrors", (1.05, 1.229, 2.355), corners(-.15, -.42, .30, .42), look="side", drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.10, .42), tags=_T, lean=((-.405, 0), (0, -.012), (.405, -.038))),
    Slot("steps", (.914, 1.242, .652), about((.914, 1.242, .652), ((.70, .40), (1.20, .40), (1.20, .905), (.63, .905)), "side"), look="side", drawn=("STEP",), pair=True, on="frame", room=(.40, .05), tags=_T),
    Slot("arches", (0, 1.25, .50), arch(.605, .665, -.20, 107, -.86), look="side", drawn=("ARCH TRIM",), pair=True, open=False, room=(.08, .06), tags=_T),
    Slot("deflectors", (1.37, 1.125, 1.64), corners(-.055, -.28, .055, .28), pair=True, open=False, room=(.03, .10), tags=_T, bow=((-.055, 0), (0, -.033), (.027, -.072), (.055, -.142)), lean=((-.36, 0), (.36, -.045))),
    Slot("markers", (-.62, 1.25, 1.17), corners(-.08, -.03, .08, .03), look="side", drawn=("SIDE MARKER",), pair=True, open=False, room=(.03, .05), tags=_T),
)
MODULE = Cab("long_round", "Long distance, round nose", make, asks=("doors",), seam=lambda v: SEAM, sizes=("sleeper",), tyre=(.46, .54),
             usual={"axles": "4x2", "body": "tractor", "tyre": "315/70R22.5", "rim": "alloy", "left": (["tank", {"style": "alu"}], "skirts"), "right": (["tank", {"style": "alu"}], "battery", "skirts"), "behind": ("deflectors",)},
             tonnes=.35, colour="RAL 5005", often=5, waist=lambda v: 1.17, close=False, slots=SLOTS, hinges={"door_fl": Door((1.17, 1.19, 0), "z", -62)})
