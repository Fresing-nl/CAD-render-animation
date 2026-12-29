"""Front and rear of the older city bus (task 0888d), measured after photos in ``tasks/0888/REF-buses.md`` part 5; badge, grille and lamps are our own.
A screen of two panes in black rubber, over it a box for the sign that stands forward, a dark grille between square lamps, a bumper that is a bar."""
from __future__ import annotations

import numpy as np

from ..bus_frame import BUDGET, Front, Rear
from ..bus_kit import End, Pressed, both, dress, fr_badge, grown, lamp_box, lamp_over, number_plate, part, rbox, rect, revolve, rounded, seen, tagged
from ..bus_open import Opens
from ..kit import Door as Hinge
from ._double import board, closed, small_lamp
from ._old import bumper, form, ring, round_one, slats, square
from .city_ends import ahead, lying, on, shelf, under_floor, wipers

DEEP = .52
NOSE = [(.50, .335, .010, .02), (.18, .338, .03, .02), (.070, .365, .05, .02), (.040, .44, .07, .02), (.030, .62, .08), (.030, .95, .08), (.034, 1.20, .08), (.046, 1.40, .08), (.066, 1.56, .08), (.150, 2.30, .08), (.160, 2.385, .07, .008),
        (.082, 2.440, .06, .008), (.066, 2.50, .06, .015), (.048, 2.86, .07, .02), (.066, 2.930, .09, .02), (.130, 2.978, .14, .025), (.26, 2.996, .22, .03), (.40, 3.00, .28, .03), (.54, 3.00, .30, .04), (.70, 3.00, .30, .04)]
PLAN = [(0, 0), (.30, .010), (.60, .038), (.90, .088), (1.10, .140), (1.20, .178), (1.275, .230)]
PANE = rounded([(.046, 1.455), (1.040, 1.455), (1.130, 1.72), (1.085, 2.350), (.046, 2.350)], [.05, .15, .3, .12, .05], 7)
CORNER = rounded([(.050, 1.500), (.245, 1.500), (.215, 2.345), (.050, 2.345)], [.06, .09, .10, .06], 6)                                    # a narrow pane round the corner, from the side
SIGN = rect(-.860, 2.560, .860, 2.835, .02, 3)
BOX = rounded([(-1.020, 2.505), (1.020, 2.505), (1.000, 2.885), (-1.000, 2.885)], .055, 6)
GRILLE = rounded([(-.600, .690), (.600, .690), (.600, 1.040), (-.600, 1.040)], .015, 3)
HATCH = rect(-1.030, .665, 1.030, 1.225, .02, 3)
LAMPS = rounded([(.635, .705), (1.010, .705), (1.010, 1.025), (.635, 1.025)], .02, 3)


def front(v):
    e = End(v)
    f = form(NOSE, DEEP, PLAN, PLAN, v)
    s = e.sheet(f, Pressed())
    near, out = e.near, e.out
    s.cut("WINDSCREEN", s.by("pair", PANE), "pane", gap=0, lip=False)
    s.holes.append(s.by("pair", grown(PANE, .010))())
    s.cut("CORNER WINDOW GLASS", seen(CORNER), "pane", gap=0, lip=False)
    s.holes.append(seen(grown(CORNER, .010))())
    s.cut("SIGN GLASS", s.by("front", SIGN), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(SIGN, .010))())
    s.cut("SIGN GLASS EDGE", s.by("front", BOX), "frit", gap=.006, r=.002, depth=.012)
    s.cut("SCREEN POST", ahead(rect(-.040, 1.44, .040, 2.37, 0, 1)), "black", gap=0, lip=False)
    # the flap: everything from the bumper to the line, the grille and the lamps go with it
    top = 1.225
    e.flap(s, "front_flap", "FRONT PANEL", both(ahead(HATCH), seen([(.10, .5), (9, .5), (9, 1.3), (.10, 1.3)])), Hinge((float(s.front_x(0, top)) - .004, 0.0, top), "y", 84.0), gap=.007, r=.004, depth=.022, lift=.002)
    s.cut("FRONT PANEL CORNER", seen([(-1, .30), (9, .30), (9, 1.225), (-1, 1.225)]), "body", gap=.006, r=.004, depth=.022)
    s.rest("ROOF FRONT PANEL")
    ring(e, s, PANE, "pair")
    ring(e, s, CORNER, "side", n=44)
    ring(e, s, BOX, "front", "SIGN FRAME", "black", [(-.004, -.010), (.010, -.010), (.012, .008), (-.004, .008)])
    dressed(e, s, v)
    e.lining(s, 1.20, v.skirt + .10)
    out.append(shelf(s, 1.400, "DASH", 1.15, .02))
    out.append(shelf(s, 2.480, "SIGN BOX", 1.12, .10))
    out += under_floor(v)
    closed(e, v, "ROOF FRONT PANEL", "ROOF FRONT BACK")
    return e.finish(BUDGET["front"], shares={"front_flap": v.open_front})


def dressed(e, s, v):
    out, near, L, lamps = e.out, e.near, [], []
    n = len(out)
    P, N = s.line([(0, .865)], "front")
    s.strip("FRONT GRILLE BACK", "black", [(y, .865) for y in np.linspace(-1.020, 1.020, 17)], [(-.002, -.180), (.010, -.176), (.010, .176), (-.002, .180)])
    slats(e, s, "FRONT GRILLE", "bezel", -.590, .590, [.720 + .036 * k for k in range(9)], ((.006, -.007), (.017, -.006), (.019, 0), (.017, .006), (.006, .007)))
    on("front_flap", out[n:])
    k = len(L)
    square(e, s, L, lamps, "dipped.L", "dipped", .905, .905, .170, .145, out=.016)
    square(e, s, L, lamps, "main.L", "main", .710, .905, .170, .145, out=.016)
    square(e, s, L, lamps, "position.L", "front_position", .905, .755, .170, .050, "white_lamp", out=.016, name="POSITION LAMP")
    square(e, s, L, lamps, "drl.L", "daytime", .710, .755, .170, .050, "white_lamp", out=.016, name="DAY LIGHT")
    on("front_flap", L[k:])
    square(e, s, L, lamps, "turn_front.L", "indicator", 1.140, 1.070, .070, .165, "lens_amber", "black", "left", .004, "INDICATOR")
    square(e, s, L, lamps, "fog.L", "front_fog", .800, .430, .190, .085, "white_lamp", "black", out=.004, name="FOG LAMP")
    small_lamp(s, L, lamps, "outline_front.L", "outline_front", "white_lamp", .98, 2.945, (.070, .030, .024), .006)
    e.pair(L, lamps)
    if near:
        board(e, s, 2.575, 2.820, 1.66)
    # the line under the screen: a bright strip with a black insert
    ys = [(y, 1.262) for y in np.linspace(-1.18, 1.18, 21)]
    s.strip("FRONT MOULDING", "alu", ys, [(-.004, -.016), (.009, -.016), (.013, 0), (.009, .016), (-.004, .016)])
    bumper(e, s, v, .555, .175)
    x = float(s.front_x(0, .555)) + .078
    out.append(rbox("PLATE PANEL", "bumper_black", (.02, .56, .135), (x, 0, .555), .004, 1))
    out.extend(number_plate(np.array([x + .013, 0, .555]), np.array([1.0, 0, 0])))
    P, N = s.line([(0, 1.150)], "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .008, N[0], .095, e.close)))
    if not near:
        return
    wipers(e, s, (((.46, 1.355), .100, .900, 1.540), ((-.62, 1.355), -.960, -.120, 1.540)))
    P, N = s.line([(y, z) for z in (2.330, 1.98) for y in (.98, .12)], "front")
    q = P - [.080, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))
    for y in (-.985, .985):                                            # the flap's locks
        P, N = s.line([(y, 1.180)], "front")
        out.append(on("front_flap", [revolve("FLAP LOCK", "chrome", [(0, .006), (.012, .006), (.015, .002), (.015, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .002)])[0])


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .32
STERN = [(.30, .335, .010, .02), (.14, .340, .03, .02), (.050, .375, .05, .02), (.018, .46, .08, .02), (.006, .62, .10), (0, .90, .10), (0, 1.40, .10), (.012, 1.80, .10), (.050, 2.50, .10), (.070, 2.76, .11, .02), (.096, 2.880, .13, .025), (.150, 2.955, .17, .03),
         (.230, 2.990, .22, .03), (.34, 3.00, .28, .03), (.50, 3.00, .30, .04)]
BLUNT = [(0, 0), (.60, .012), (1.0, .036), (1.15, .052), (1.275, .075)]
WINDOW = rounded([(-.960, 1.620), (.960, 1.620), (.940, 2.470), (-.940, 2.470)], .13, 8)
SIGN_REAR = rect(-.300, 2.600, .300, 2.790, .015, 3)
FLAP = rounded([(-.860, .700), (.860, .700), (.860, 1.420), (-.860, 1.420)], .03, 4)
GRILLE = rounded([(-.720, 1.120), (.720, 1.120), (.720, 1.360), (-.720, 1.360)], .02, 3)


def rear(v):
    e = End(v)
    f = form(STERN, BACK, BLUNT, BLUNT, v)
    s = e.sheet(f, Pressed())
    near, out = e.near, e.out
    s.cut("REAR GLASS", s.by("front", WINDOW), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(WINDOW, .010))())
    s.cut("SIGN GLASS", s.by("front", SIGN_REAR), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(SIGN_REAR, .010))())
    grille = s.by("front", GRILLE)
    on("motor_cover", s.sunk("REAR GRILLE", grille, .040, "black", "dark", gap=.004, r=.004))
    top = 1.420
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", FLAP), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=grille, gap=.008, r=.005, depth=.024, lift=.003)
    s.cut("REAR PANEL", seen([(-1, .30), (9, .30), (9, 1.500), (-1, 1.500)]), "body", gap=.006, r=.004, depth=.022)
    s.rest("ROOF REAR PANEL")
    ring(e, s, WINDOW)
    ring(e, s, SIGN_REAR, name="SIGN FRAME", section=[(-.004, -.012), (.010, -.012), (.012, .008), (-.004, .008)], n=40)
    L, lamps = [], []
    for k, (nm, kind, mat, fn) in enumerate((("reverse.L", "reversing", "lens_white", ""), ("tail.L", "tail", "lens_red", ""), ("stop.L", "stop", "lens_red", ""), ("turn_rear.L", "indicator", "lens_amber", "left"))):
        square(e, s, L, lamps, nm, kind, 1.030, .760 + .142 * k, .135, .118, mat, "black", fn, .006, "REAR LAMP")
    square(e, s, L, lamps, "reflector.L", "reflector_red", 1.050, .635, .100, .040, "lens_red", "", "", .002, "REFLECTOR")
    small_lamp(s, L, lamps, "outline_rear.L", "outline_rear", "lens_red", .98, 2.905, (.070, .030, .024), .006)
    round_one(e, s, L, lamps, "turn_high.L", "indicator", 1.060, 2.700, .038, "lens_amber", "left", "REAR LAMP HIGH")
    e.pair(L, lamps)
    P, N = s.line([(-.60, .445)], "front")
    q = tagged(dress(s.S, "REAR FOG LAMP", "lens_red", P[0] + N[0] * .006, N[0], (.150, .070, .024), .006), "rear_fog", "face")
    out.append(q), e.lamps.append(lamp_over("rear_fog", "rear_fog", [q], (1, 0, 0)))
    P, N = s.line([(0, 2.545)], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.34, .028, .014), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    if near:
        board(e, s, 2.610, 2.780, .56)
    bumper(e, s, v, .555, .175, .070, 41.0, (-1.05, 0.0))
    n = len(out)
    x = float(s.front_x(0, .860)) + .012
    out.append(rbox("PLATE PANEL", "bumper_black", (.02, .56, .135), (x - .006, 0, .860), .004, 1))
    out.extend(number_plate(np.array([x + .006, 0, .860]), np.array([1.0, 0, 0])))
    for k in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if k > 0 else "plate.R", "plate", (.030, .07, .022), (x + .014, k * .13, .950), (-.36, 0, -.93), .004, "white_lamp")
        out.append(q), e.lamps.append(a)
    s.across("REAR GRILLE SLAT", "body", GRILLE, [1.145 + .027 * k for k in range(8)], [(-.034, .012), (-.030, .016), (.001, -.008), (-.003, -.013)], .004)
    P, N = s.line([(-.58, .860)], "front")
    out.extend(fr_badge(P[0] + N[0] * .008, N[0], .095, e.close))
    if near:
        for y in (-.70, .70):
            P, N = s.line([(y, .760), (y, 1.420)], "front")
            out.append(revolve("FLAP LOCK", "chrome", [(0, .006), (.012, .006), (.015, .002), (.015, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .003))
    on("motor_cover", out[n:])
    if near:
        for y in (-.58, 0, .58):
            P, N = s.line([(y, 1.432)], "front")
            out.append(dress(s.S, "FLAP HINGE", "black", P[0] + N[0] * .006, N[0], (.10, .034, .016), .005))
        ys = [(y, 1.500) for y in np.linspace(-1.20, 1.20, 21)]
        s.strip("FRONT MOULDING", "alu", ys, [(-.004, -.015), (.008, -.015), (.012, 0), (.008, .015), (-.004, .015)])
        w = 2 * v.half - .14
        out.append(rbox("REAR WALL", "interior", (.03, w, 1.12), (.010, 0, 1.08), 0, 0))
        out.append(shelf(s, 1.600, "REAR SHELF", v.half - .10, 0.0))
    e.lining(s, 1.50, v.skirt + .10)
    closed(e, v, "ROOF REAR PANEL", "ROOF REAR BACK")
    return e.finish(BUDGET["rear"], True, {"motor_cover": v.open_motor})


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper")
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.285, -.020, -.84, .84, .720, 1.410)])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.110, .400, -.600, .600, .690, 1.200)])
SIGN_AT = LINE_AT = NUMBER_AT = REAR_NUMBER_AT = ()
MODULES = (Front("old_city", "Two panes in rubber", front, asks=(*ASKS, "open_front"), fits=("old_city",), deep=DEEP, weight=9, arm=(.02, 1.262, 2.52), sign=SIGN_AT, number=NUMBER_AT, opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes),
           Rear("old_city", "Window in rubber, square lamps", rear, asks=(*ASKS, "open_motor"), fits=("old_city",), deep=BACK, gives=("rear_window",), weight=9, opens=(MOTOR,), moving=MOTOR.nodes, sign=LINE_AT, number=REAR_NUMBER_AT))
