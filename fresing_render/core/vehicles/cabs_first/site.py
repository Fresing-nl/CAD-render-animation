"""For the building site: a high angular day cab, a three-piece steel bumper standing out, small lamps behind bars, square wheel arches, 6 x 4 on coarse tyres,
the exhaust upright behind the cab (task 0836c1).

Our own design. Cab over engine, 6 x 4, wheelbase 3.40 + 1.37 m, 315/80 R 22.5 tyres (sizes in ``tasks/0836-vehicles-build.md``).
"""
from __future__ import annotations

import numpy as np

from ..kit import rbox, rect, rounded, tube
from ..truck_frame import Cab, Mount, Seam
from ..truck_kit import CabShape, Truck, front_line, less, pressed, sym

CAB = CabShape(
    back=-.58,
    front=[(.44, 1.40), (.52, 1.505), (.60, 1.515), (1.02, 1.515), (1.08, 1.49), (1.14, 1.40), (1.95, 1.385), (2.3, 1.36), (2.75, 1.27), (2.95, 1.20), (3.1, 1.08)],
    bow=[(.44, .20), (1.02, .20), (1.14, .10), (3.1, .07)],
    plan=[(-.6, 1.225), (-.5, 1.245), (.9, 1.245), (1.2, 1.24), (1.5, 1.20)],
    tuck=[(.44, .99), (.6, 1.0), (2.0, 1.0), (2.7, .955), (3.0, .93), (3.1, .92)],
    roof=[(-.6, 2.99), (.2, 3.03), (.8, 3.03), (1.1, 2.98), (1.4, 2.92)],
    rows=[.46, .54, .70, 1.0, 1.09, 1.17, 1.5, 2.02], rc=.09, rt=.10, ry=.07, rb=.05, crown=.045, power=4.0, mids=(-.2, .35))


def make(v):
    height, scores = pressed([(-.46, 2.10, -.06, 2.66, .03), (-.50, 1.50, 1.02, 1.80, .03)], .010, .02)
    t = Truck({}, "near" if v.near else "light", v.split, CAB, az=.520, tyre_r=.538, tyre_w=.315, height=height, scores=scores, open_doors=("door_fl",) if v.doors == "driver" else ())
    arch = np.array([(.64, 0), (.64, .86), (.40, 1.17), (-.36, 1.17), (-.46, 1.14), (-.90, 1.14)])
    t.arch(.64, 1.14, -.58, trim=.085, points=arch, lift=.016, mat="grey")
    screen = sym(rounded([(0, 2.02), (1.11, 2.05), (1.09, 2.76), (0, 2.79)], [0, .05, .06, 0], 5))
    t.pane("WINDSCREEN", screen, "front", .045)
    glass = rounded([(.02, 2.06), (.52, 2.06), (.64, 1.92), (1.12, 1.92), (1.09, 2.36), (1.00, 2.74), (.02, 2.74)], [.04, .04, .04, .04, .1, .06, .05], 5)
    t.pane("DOOR GLASS", glass, "side", .035)
    t.pane("KERB WINDOW", rounded([(.70, 1.42), (1.06, 1.42), (1.06, 1.72), (.76, 1.72)], .035, 4), "side", .025, side=-1)
    door = less(rounded([(1.17, 1.33), (1.17, 2.0), (1.13, 2.40), (1.04, 2.82), (-.045, 2.82), (-.045, 1.30)], [.03, .2, .2, .07, .05, .03], 5), arch + [[.10, 0], [.10, .06], [.06, .10], [-.0, .10], [0, .10], [0, .10]])
    well = rounded([(.76, .60), (1.17, .60), (1.17, 1.29), (.56, 1.29), (.76, 1.04)], [.02, .02, .02, .02, .04], 3)
    t.steps(well, (.64, .97), y=1.05)
    t.door(door, 1.12, 1.19)
    # ---- the front: bars upright in one high field, the steel bumper in three pieces
    grille = sym(rounded([(0, 1.20), (.70, 1.20), (.86, 1.36), (.86, 1.80), (0, 1.80)], [0, .03, .04, .03, 0], 4))
    t.opening("GRILLE", grille, .11)
    low = sym(rounded([(0, .72), (.46, .72), (.46, .92), (0, .92)], [0, .02, .02, 0], 3))
    t.opening("INTAKE", low, .12)
    lamp = rounded([(.74, .70), (1.10, .70), (1.10, .95), (.74, .95)], .03, 4)
    bowls = [("dipped.L", "dipped", .83, .825, .068, True, .085), ("main.L", "main", .985, .825, .056, True, .085), ("turn_front.L", "indicator", 1.065, .765, .024, False, .06)]
    t.headlamps(lamp, bowls, [("drl.L", "daytime", [(.77, .735), (.86, .735), (.95, .735), (1.02, .735)], .009, .05), ("position.L", "front_position", [(.80, .925), (.90, .925), (1.0, .925)], .007, .05)],
                .15, deep=.7)
    t.panel("BUMPER MIDDLE", t.f(rect(-.62, .1, .62, 1.105, .0), .5), "grey", gap=.014, r=.008, depth=.03, lift=.004)
    t.panel("BUMPER", t.f([(-1.5, .1), (1.5, .1), (1.5, 1.105), (-1.5, 1.105)], .34), "grey", gap=.010, r=.008, depth=.03)
    t.panel("CORNER PANEL", t.f2(rect(1.03, 1.13, 1.5, 1.98, 0), .24), "black", r=.004, lift=.010, depth=.03)
    t.panel("FRONT PANEL", t.f(sym(rounded([(0, 1.14), (1.00, 1.14), (1.00, 1.97), (0, 1.97)], [0, .03, .03, 0], 4)), .5))
    t.rest()
    t.upright("GRILLE SLAT", "gloss", grille, np.linspace(-.80, .80, 21), [(-.05, -.007), (.0, -.008), (.006, 0), (.0, .008), (-.05, .007)], .012)
    t.across("GRILLE BAR", "body", grille, (1.50,), [(-.05, -.050), (.012, -.050), (.020, -.040), (.020, .040), (.012, .050), (-.05, .050)], .006)
    t.rim_of("GRILLE FRAME", "grey", grille, [(-.02, -.012), (.008, -.012), (.014, -.004), (.014, .006), (.006, .016), (-.02, .016)])
    t.across("INTAKE SLAT", "black", low, np.linspace(.76, .88, 4), [(-.035, -.006), (.0, -.006), (.0, .006), (-.035, .006)], .012)
    for z in (.755, .825, .895):                                        # bars over the lamps
        t.strip("LAMP GRID", "chassis", [(y, z) for y in np.linspace(.715, 1.125, 7)], [(.004, -.006), (.016, -.006), (.016, .006), (.004, .006)], pair=True)
    t.badge(1.885, .13)
    t.plate(.60, out=.012)
    # the step in the bumper, the skid plate under it, two towing eyes
    P, _N = front_line(t.S, [(0, .97)])
    t.out += [rbox("BUMPER STEP", "steel", (.10, .56, .02), P[0] + [.03, 0, .045], .004, 1), rbox("SKID PLATE", "steel", (.42, 1.10, .02), (1.24, 0, .47), .005, 1)]
    for y in (.52, -.52):
        t.out.append(tube("TOWING EYE", "castiron", [P[0] + [-.03, y, -.06], P[0] + [.05, y, -.06], P[0] + [.05, y, -.14], P[0] + [-.03, y, -.14]], .016, 8))
    t.visor(2.80, 1.08, "gloss", reach=.14, drop=.12, sag=.01, feet=(.30, 1.0), off=.045)
    t.wipers(2.05, (.80, .22, -.36), .48, .05)
    t.handle(.10, 1.93)
    t.rail(-.085, 1.50, 2.40, "grey", .016)
    t.rail(1.205, 1.50, 2.10, "grey", .014, .045)
    t.mirrors((1.22, 1.42, 2.42), [(.42, .20, .13, .03), (.20, .20, .13, -.32)], "black", arms=((.27, -.18), (-.44, -.18)), r=.018, root=-.15)
    t.marker(-.50, 1.24)
    t.roof_marker(1.0, 1.0)
    t.inside(1.48, 1.95, 1.02, seats=(.26, .62), wheel=.72, low=1.92)
    t.out.append(rbox("CAB FRAME", "chassis", (.08, 1.7, .10), (-.54, 0, 1.18), .01, 1))
    return t.done(logo=[(s, .48, 1.65, .72, .22, None) for s in (1, -1)])


FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
SEAM = Seam(back=-.58, roof=3.08, front=1.55, width=2.52, frame=1.064, side=-.93,
            mounts=dict(roof_front=Mount((.90, 0.0, 3.02), half=.85, deep=.12),
                        roof_rear=Mount((.20, 0.0, 3.05), half=1.0, deep=.40),
                        bumper=Mount((1.53, 0.0, .80), FORE, 1.05, .32),
                        grille=Mount((1.41, 0.0, 1.50), FORE, 1.05, .23),
                        door=Mount((-.42, 1.24, 1.95), LEFT, .18, .7)))
MODULE = Cab("site", "Building site", make, asks=("doors",), seam=lambda v: SEAM, sizes=("day",), tyre=(.49, .56),
             usual={"axles": "6x4", "body": "tipper", "tyre": "315/80R22.5", "tread": "site", "rim": "site", "springs": "steel", "left": ("battery", "toolbox"), "right": ("tank",), "behind": ("stack", "intake"), "roof": ("beacons",)},
             tonnes=.10, colour="RAL 1021", often=3, waist=lambda v: 1.45, close=False)
