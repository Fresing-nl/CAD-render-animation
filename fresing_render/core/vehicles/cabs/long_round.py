"""Long distance, round nose (task 0883b). Our own face on the proportions of today's long-haul cabs with the longer nose the EU allows since 2020.

Every number below is read from makers' drawings and stands with its source and our difference in ``tasks/0883/REF-cabs.md``. The sizes – sleeper,
high, extra high – are other rows for the roof and the header over the screen; screen, doors, lamps and steps are the same parts.
"""
from __future__ import annotations

import numpy as np

from ..cab_kit import Body, Cab, CabSize, CabType, arc, cross, less, pressing, ribs, shield, sym
from ..kit import circle, cutter, rect, rounded, SIDE, TOP
from ..wheels import fender_liner

FACE = [(.24, 1.52), (.30, 1.575), (.42, 1.60), (.55, 1.605), (.80, 1.59), (1.0, 1.566), (1.12, 1.55), (1.3, 1.537), (1.5, 1.53), (1.7, 1.522), (1.9, 1.505), (2.0, 1.487), (2.08, 1.468),
        (2.125, 1.452), (2.16, 1.41), (2.20, 1.336), (2.24, 1.320), (2.5, 1.287), (2.8, 1.243), (3.03, 1.203)]
ROOFS = {                                                    # (the front over the screen, the roof, the header's upper edge, roof edge radius)
    "sleeper": ([(3.15, 1.175), (3.30, 1.13), (3.5, 1.05)], [(-.9, 3.355), (.0, 3.365), (.5, 3.345), (.85, 3.295), (1.05, 3.235), (1.2, 3.17)], 3.165),
    "high": ([(3.2, 1.17), (3.4, 1.105), (3.7, .98)], [(-.9, 3.685), (-.1, 3.69), (.2, 3.67), (.5, 3.605), (.75, 3.515), (.95, 3.42), (1.06, 3.355), (1.2, 3.25)], 3.33),
    "extra_high": ([(3.2, 1.17), (3.4, 1.105), (3.7, .98)], [(-.9, 3.855), (-.2, 3.86), (.1, 3.845), (.35, 3.785), (.55, 3.70), (.75, 3.60), (.95, 3.48), (1.06, 3.40), (1.2, 3.28)], 3.38),
}
SLOT = sym(rounded([(0, 1.375), (.62, 1.380), (.80, 1.425), (.875, 1.545), (.80, 1.575), (0, 1.570)], [0, .2, .05, .04, .05, 0], 6))
MOUTH = sym(rounded([(0, .555), (.60, .555), (.715, .640), (.800, 1.045), (.770, 1.092), (0, 1.098)], [0, .06, .10, .06, .04, 0], 6))
LAMP = rounded([(.872, .735), (1.04, .700), (1.170, .755), (1.196, 1.160), (1.140, 1.186), (.872, 1.020)], [.05, .12, .06, .04, .06, .05], 6)
VENT = rounded([(.79, .410), (1.12, .430), (1.160, .600), (.865, .612)], [.03, .04, .04, .06], 5)
AZ, UNDER, ARCH = .496, 1.105, .67
FOLDS = [([(-.86, 1.775), (0, 1.56), (1.12, 1.285)], .020, .035, .30), ([(-.86, 2.535), (0, 2.315), (1.12, 2.03)], .016, .035, .26)]


def body(size) -> Body:
    over, roof, _top = ROOFS[size]
    return Body(
        front=FACE + over, roof=roof,
        half=[(-.9, 1.232), (-.4, 1.24), (.2, 1.24), (.7, 1.228), (1.0, 1.208), (1.2, 1.195), (1.6, 1.18)],
        tuck=[(.24, .985), (.5, 1.0), (1.3, 1.0), (1.9, .992), (2.3, .978), (3.0, .958), (3.4, .942), (3.9, .915)],
        bow=[(.24, .045), (1.9, .048), (2.3, .054), (3.1, .052), (3.6, .06)],
        corner=[(.24, .26), (.8, .30), (1.9, .30), (2.1, .26), (2.25, .20), (3.03, .19), (3.5, .19)],
        back=[(1.1, -.845), (2.0, -.825), (3.08, -.79), (3.86, -.74)], rt=.14, rb=.032, crown=.045,
        rows=(2.04, 2.085, 2.12, 2.145, 2.17, 2.195, 2.22, 2.25))


def make(size="sleeper", level="close", split=False, open_doors=(), mirrors="glass"):
    c = Cab(level)
    c.swing = bool(split or open_doors)
    B = body(size)
    rib, more = ribs((-.92, -.60, -.28, .28, .60, .92), 1.34, B.top - .30, .13, .026, B.rear)
    dish, edge = shield(.96, .58, 1.055, 2.06, .012, B.nose)
    height, scores = pressing(lines=FOLDS, bumps=(rib, dish))
    s = c.shell(B, height=height, scores=scores + more + edge)
    s.under, top = UNDER, ROOFS[size][2]
    over = [(ARCH - .02, .20), (ARCH - .02, .50)] + arc(-.02, .50, ARCH, 4, 116, 30) + [(-.36, UNDER), (-1.5, UNDER)]
    s.arch(over, trim=.075, to=-.42)
    # ---- the screen in its black surround: lower edge, corners and sides as measured
    screen = sym(rounded([(0, 2.232), (.72, 2.238), (1.06, 2.262), (1.148, 2.275), (1.112, 2.985), (0, 2.985)], [0, .4, .3, .035, .05, 0], 6))
    s.pane("WINDSCREEN", screen, "front", .040)
    # ---- windows and the door
    glass = rounded([(.055, 2.315), (.60, 2.225), (1.052, 2.085), (1.060, 2.28), (.990, 2.68), (.925, 2.80), (.70, 2.895), (.055, 2.925)], [.05, .5, .05, .3, .2, .15, .3, .06], 6)
    s.pane("DOOR GLASS", glass, "side", .032)
    quarter = rounded([(-.060, 2.345), (-.060, 2.95), (-.42, 2.94), (-.685, 2.555), (-.62, 2.485)], [.035, .05, .10, .07, .06], 6)
    s.pane("QUARTER WINDOW", quarter, "side", .030)
    flare = cross(np.array(over + [(-1.5, -1), (ARCH - .02, -1)])).offset(.081)
    door = less(rounded([(0, 1.0), (0, 3.015), (.70, 2.985), (.945, 2.88), (1.022, 2.70), (1.090, 2.27), (1.108, 1.9), (1.105, .775), (.5, .775)], [0, .035, .25, .12, .2, .4, .3, .03, 0], 6), max(flare.to_polygons(), key=len))
    s.handle(.185, 1.735, rise=-.022)
    c.door(s, door, (1.09, 1.20))
    s.panel("LOCKER FLAP", rounded([(-.795, 1.275), (-.34, 1.245), (-.09, 1.29), (-.09, 1.455), (-.795, 1.455)], .025), "side")
    # ---- black round the screen: the header over it, the pillars, the shelf the wipers stand on and the mask under it
    head = sym(rounded([(0, 2.99), (1.5, 2.99), (1.5, top), (.9, top + .025), (0, top + .04)], [0, 0, 0, .3, 0], 6))
    if size != "sleeper":                                                              # the high roofs: a lit name board between two lamps in the band
        board = sym(rounded([(0, 3.075), (.70, 3.075), (.76, top - .045), (0, top - .015)], [0, .03, .03, 0], 4))
        s.sunk("NAME BOARD", board, "front", .012, "gloss", "smoke", deep=B.nose - .985, hole=False, r=.003)
        s.sunk("ROOF LAMP POCKET", rounded([(.83, 3.085), (1.00, 3.085), (.99, top - .06), (.85, top - .05)], .02, 4), "pair", .030, "gloss", "reflector", deep=B.nose - .955, hole=False, r=.003)
        for k in (1, -1):
            s.strip("ROOF LAMP", "chrome", [(k * .915, 3.10), (k * .915, top - .075)], [(-.026, -.008), (-.012, -.006), (-.012, .006), (-.026, .008)])
    s.panel("HEADER", head, mat="gloss", deep=B.nose - .985, r=.004)
    s.panel("PILLAR TRIM", rect(.9, 2.272, 1.5, 2.986, 0), "pair", "gloss", B.nose - 1.085, r=.002)
    mask = sym(rounded([(0, 1.905), (.56, 1.905), (.86, 2.005), (1.10, 2.075), (1.5, 2.135), (1.5, 2.268), (1.148, 2.268), (0, 2.225)], [0, .12, .3, .3, 0, 0, .02, 0], 6))
    s.panel("COWL", mask, mat="gloss", deep=B.nose - 1.115, r=.004)
    # ---- the face: a wide pressed grille under the bonnet's edge, the open mouth with its blades, lamps on the corners, the cheeks round them
    s.sunk("GRILLE", SLOT, "front", .055, "gloss", "dark")
    s.sunk("INTAKE", MOUTH, "front", .20, "gloss", "dark")
    s.headlamp("HEAD LAMP", LAMP, depth=.17, tilt=.03,
               modules=[("dipped.L", "dipped", .936, .855, .054, True, .070), ("main.L", "main", 1.070, .862, .054, True, .085)],
               lines=[("drl.L", "daytime", [(.905, 1.015), (.975, 1.062), (1.045, 1.106), (1.115, 1.146), (1.150, 1.150), (1.166, 1.115), (1.168, 1.03), (1.165, .95)], .011, .016),
                      ("turn_front.L", "indicator", [(.90, .755), (.97, .742), (1.04, .738), (1.10, .752), (1.148, .785)], .009, .020),
                      ("position.L", "front_position", [(.893, .955), (.95, .985), (1.02, 1.022)], .007, .020)],
               fins=[([(1.000, .76), (1.003, .87), (1.010, 1.00)], .07, .010), ([(1.128, .78), (1.132, .90), (1.136, 1.08)], .07, .010),
                     ([(.885, .925), (1.0, .955), (1.13, 1.0)], .06, .009), ([(.885, .785), (1.0, .778), (1.12, .80)], .05, .007)])
    s.sunk("AIR SLIT", VENT, "pair", .10, "gloss", "dark", way=(-1, -.2, 0))
    s.panel("LOWER LIP", [(-1.5, .1), (1.5, .1), (1.5, .345), (-1.5, .345)], mat="black", deep=B.nose - .60, r=.006, depth=.03)
    s.panel("CHEEK", rounded([(.835, .690), (1.5, .665), (1.5, 1.232), (1.16, 1.205), (.835, 1.05)], [.02, 0, 0, .1, .03], 5), "pair", deep=B.nose - 1.112, r=.004)
    s.panel("BUMPER", sym([(0, .1), (1.5, .1), (1.5, .670), (.80, .697), (0, .697)]), deep=B.nose - 1.112, r=.004)
    s.panel("BUMPER TOP", sym([(0, .60), (1.5, .60), (1.5, 1.30), (1.18, 1.215), (1.0, 1.165), (.80, 1.135), (0, 1.13)]), mat="gloss", deep=B.nose - 1.112, r=.004)
    s.panel("FRONT PANEL", sym([(0, 1.0), (1.5, 1.0), (1.5, 2.3), (0, 2.3)]), deep=B.nose - 1.112, r=.004)
    # ---- the way in: the lowest step under the door
    s.steps(rounded([(.70, .385), (1.075, .385), (1.075, .735), (.665, .735)], [.03, .03, .03, .05], 4), (.425,))
    s.cut("STEP HOUSING", s.s2(rect(.5, .1, 1.112, .770, 0)), "body", r=.004)
    s.cut("ROOF", cutter(rect(-1.5, 3.052, .983, 4.6, 0), SIDE, -1.7, 1.7), "body", r=.003)
    s.rest()
    # ---- in the mouths: frame, blades, the pressed grille behind them, the cooler behind that
    blade = [(-.060, -.026), (-.010, -.030), (.006, -.022), (.012, .006), (.006, .016), (-.050, .022)]
    s.mesh("GRILLE MESH", "gloss", SLOT, .022, (.044, .036), .009, .45)
    s.frame("GRILLE FRAME", "gloss", SLOT, [(-.030, -.004), (.004, -.004), (.008, .002), (.005, .014), (-.030, .014)])
    s.frame("GRILLE EDGE", "chrome", SLOT, [(-.004, .014), (.009, .014), (.010, .017), (.006, .021), (-.004, .021)])
    s.mesh("INTAKE MESH", "black", MOUTH, .085, (.086, .040), .008, .55)
    s.across("INTAKE SLAT", "gloss", MOUTH, (.665, .775, .885, .995), blade, .020)
    s.across("INTAKE TRIM", "chrome", MOUTH, (.665, .775, .885, .995), [(-.004, .0075), (.0125, .0075), (.0125, .0115), (-.004, .0115)], .020)
    s.frame("INTAKE FRAME", "gloss", MOUTH, [(-.05, -.004), (.008, -.004), (.014, .004), (.010, .022), (-.05, .022)])
    s.radiator(MOUTH, .16)
    s.across("VENT BLADE", "gloss", VENT, (.470, .535), [(-.05, -.006), (0, -.006), (0, .006), (-.05, .006)], .035, pair=True)
    s.badge(2.005, .15)
    s.plate(.455)
    s.strip("COWL LIP", "black", [(y, 2.232 + .026 * (abs(y) / 1.06) ** 3) for y in np.linspace(-1.04, 1.04, 21)], [(0, -.030), (.010, -.028), (.012, -.012), (.004, -.004), (0, -.004)])
    s.wipers(2.262, (.86, -.06), .74, .075)
    # ---- on the sides
    s.strip("BELT STRIP", "rubber", [(x, float(np.interp(x, (.06, .58, 1.03), (2.306, 2.218, 2.083)))) for x in np.linspace(.09, 1.02, 9)], [(0, -.007), (.006, -.006), (.007, .004), (0, .006)], "side")
    s.strip("ROOF GUTTER", "body", [(-.70, 3.052), (-.2, 3.046), (.3, 3.036), (.72, 3.010), (.90, 2.955)], [(0, -.006), (.010, -.005), (.012, .004), (0, .009)], "side")
    s.marker(-.60, 1.165)
    if mirrors == "camera":
        c.camera_wing(s, .92, 2.985)
    else:
        c.mirrors([((1.115, 1.405, 2.615), .43, .225, .15, 8, "gloss", ((-.46, .46),)), ((1.115, 1.405, 2.270), .22, .225, .14, 8, "gloss", ((-.44, .44),))],
                  [([(1.03, 1.14, 2.875), (1.10, 1.24, 2.885), (1.135, 1.36, 2.86), (1.135, 1.40, 2.80)], .021), ([(1.075, 1.17, 2.075), (1.12, 1.27, 2.085), (1.135, 1.37, 2.12), (1.135, 1.40, 2.18)], .021)],
                  [((.10, .07, .09), (1.02, 1.155, 2.87)), ((.12, .06, .07), (1.06, 1.19, 2.075)), ((.10, .12, .035), (1.12, 1.405, 2.392))])
    c.front_mirror(s, -.98, 3.03)
    # ---- roof, back, inside
    for y in (.50, .92):
        s.roof_marker(.62 if size == "sleeper" else .80, y)
    c.hatch(s, .12)
    c.antenna(s, .55, .84), c.antenna(s, .50, -.84, .16)
    c.deflectors(s, UNDER - .03, B.top - .20, .46)
    c.back_wall(s, tunnel=(.48, .30), intake=(-.93, 2.0, B.top - .12, .20, .34))
    c.inside(s, 1.62, 2.02, .92, seats=(.24, .64), wheel=.70, bunk=True, curtain=True, low=2.02, split_z=2.12, seat_z=1.50, upper=size != "sleeper", shelf=3.05)
    liner(c)
    c.usual_mounts(s, bumper=.50, grille=1.25, over=3.08)
    return c.done(s, UNDER, open_doors, logo=[(k, .50, 1.95, .60, .22, None) for k in (1, -1)])


def liner(c):
    """The wheel house: a dark shell over the wheel and the rubber flap behind it."""
    from ..kit import rbox
    for k in (1, -1):
        f = fender_liner(-.02, .50, ARCH - .015, .72, 1.20, -4, 184, 30 if c.near else 10)
        c.out.append(f if k > 0 else f.mirrored())
        c.out.append(rbox("MUD FLAP", "black", (.012, .40, .40), (-ARCH - .02, k * 1.0, .42), .004, 1))


CAB = CabType("long_round", "Long distance, round nose",
              (CabSize("sleeper", "Sleeper"), CabSize("high", "High roof"), CabSize("extra_high", "Extra high roof")), make, "RAL 5005", 1.02, AZ, .507)
