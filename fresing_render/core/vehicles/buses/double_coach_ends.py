"""Front and rear of the double-deck coach (task 0888d), measured after photos in ``tasks/0888/REF-buses.md`` part 5; badge, lower face and lamps are our own.
Two panes over each other, black from side to side; under them a painted face in two parts. Behind, a window for the upper deck and the motor's flap."""
from __future__ import annotations

import numpy as np

from ..bus_frame import BUDGET, Front, Rear
from ..bus_kit import (FRONT, Cut, End, Pressed, bar, both, cutter, dress, fr_badge, grown, lamp_box, lamp_over, number_plate, part, rbox, revolve, rounded, seen, tagged, through)
from ..bus_open import Opens
from ..kit import Door as Hinge
from ._double import board, closed, small_lamp
from .city_ends import ahead, eyes, form, light, lying, on, rubber, shelf, skirt_mat, tail_lamps, under, under_floor, wipers
from .coach_ends import minus

DEEP = .50
NOSE = [(.50, .296, .010, .02), (.30, .298, .04, .02), (.100, .308, .10, .02), (.030, .375, .13, .02), (.006, .50, .14), (0, .66, .14), (.003, .82, .14), (.012, 1.00, .14), (.030, 1.22, .14), (.056, 1.45, .14), (.152, 2.36, .13),
        (.166, 2.48, .13), (.236, 3.05, .12), (.302, 3.52, .10), (.330, 3.68, .10), (.358, 3.79, .13, .03), (.400, 3.89, .19, .035), (.452, 3.96, .26, .04), (.51, 3.994, .30, .04), (.70, 4.00, .30, .04)]
LOWER = [(0, 0), (.40, .015), (.80, .060), (1.0, .096), (1.15, .134), (1.275, .172)]
UPPER = [(0, 0), (.40, .013), (.80, .054), (1.0, .088), (1.15, .122), (1.275, .156)]
HIGH = [(0, 0), (.40, .004), (.80, .020), (1.0, .034), (1.15, .047), (1.275, .062)]
SPLIT = 2.395                                                                                 # the joint between the two panes
SCREEN = rounded([(-1.165, 1.335), (1.165, 1.335), (1.168, 1.90), (1.150, 2.330), (-1.150, 2.330), (-1.168, 1.90)], [.09, .09, .3, .05, .05, .3], 6)
ABOVE = rounded([(-1.140, 2.500), (1.140, 2.500), (1.130, 3.10), (1.100, 3.640), (-1.100, 3.640), (-1.130, 3.10)], [.06, .06, .4, .08, .08, .4], 6)
DIP = [(0, 1.010), (.30, 1.014), (.60, 1.030), (.90, 1.060), (1.08, 1.098), (1.20, 1.150), (1.30, 1.180), (1.60, 1.180)]
BROW = [(0, 3.780), (.40, 3.778), (.75, 3.768), (.95, 3.752), (1.10, 3.726), (1.20, 3.702), (1.60, 3.700)]
CHIN = [(0, .640), (.30, .642), (.60, .650), (.90, .666), (1.10, .682), (1.22, .688), (1.60, .688)]
LAMP = rounded([(.690, .752), (.730, .880), (.900, .985), (1.60, 1.060), (1.60, .730), (1.05, .716)], [.03, .05, .10, 0, 0, .10], 6)
LAMP_SIDE = rounded([(1.0, 1.060), (.250, 1.040), (.190, .985), (.235, .830), (.305, .738), (1.0, .712)], [0, .03, .05, .05, .03, 0], 4)
EYES = rounded([(.785, .778), (1.120, .786), (1.120, .935), (.845, .915)], .02, 4)
CHEEK = rounded([(.90, .440), (1.120, .452), (1.095, .560), (.93, .548)], .025, 4)
MOUTH = rounded([(-.56, .345), (.56, .345), (.66, .372), (.600, .462), (-.600, .462), (-.66, .372)], [.03, .03, .02, .03, .03, .02], 4)
HATCH = [(-.665, .60), (.665, .60), (.700, .88), (.780, 1.30), (-.780, 1.30), (-.700, .88)]


def front(v):
    e = End(v)
    f = form(NOSE, DEEP, LOWER, UPPER, v, high=(3.60, HIGH))
    p = Pressed()
    p.crease([(-1.235, .585), (-.9, .575), (0, .565), (.9, .575), (1.235, .585)], .010, .028, "front", ends=.17)
    p.crease([(-.62, .868), (-.3, .846), (0, .838), (.3, .846), (.62, .868)], .012, .050, "front", ends=.20)
    s = e.sheet(f, p)
    near, out = e.near, e.out
    s.cut("WINDSCREEN", s.by("front", SCREEN), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(SCREEN, .012))())
    s.cut("UPPER SCREEN", s.by("front", ABOVE), "tint_dark", gap=0, lip=False)
    s.holes.append(s.by("front", grown(ABOVE, .012))())
    fore, face, field = seen([(.118, -1), (9, -1), (9, 9), (.118, 9)]), ahead(under(DIP)), ahead(under(BROW))
    s.cut("WINDSCREEN EDGE", minus(both(fore, seen([(-1, .9), (9, .9), (9, SPLIT), (-1, SPLIT)])), face), "frit", gap=.007, r=.0015, depth=.010)
    s.cut("UPPER SCREEN EDGE", both(both(fore, field), seen([(-1, SPLIT), (9, SPLIT), (9, 9), (-1, 9)])), "frit", gap=.007, r=.0015, depth=.010)
    for z0, z1 in ((.9, SPLIT), (SPLIT, 9)):
        s.cut("CORNER GLASS", minus(both(field, seen([(-1, z0), (.118, z0), (.118, z1), (-1, z1)])), face), "gloss", gap=.007, r=.0025, depth=.012)
    lamp = s.wrap(LAMP, LAMP_SIDE)
    s.cut("HEAD LAMP COVER", lamp, "clear", gap=.007, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", lamp, .125, "bezel", "bezel", (-1, -.30, 0), .88, cut=False)
    if near:
        room, hole = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004)), cutter(EYES, FRONT, 0, 1.3)(0)
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - hole, True), .026, .045)
    s.sunk("BUMPER MOUTH", s.by("front", MOUTH), .060, "black", "dark", gap=.003, r=.010)
    s.sunk("FOG LAMP BOWL", Cut(cutter(CHEEK, FRONT, -.6, 2.0), True), .040, "black", "black", gap=.002, r=.006)
    low = ahead(under(CHIN))
    top = 1.004
    e.flap(s, "front_flap", "FRONT PANEL", minus(both(face, ahead(HATCH)), low), Hinge((float(s.front_x(0, top)) - .004, 0.0, top), "y", 84.0), gap=.006, r=.004, depth=.022, lift=.002)
    s.cut("FRONT PANEL CORNER", minus(both(face, fore), low), "body", gap=.006, r=.004, depth=.022, lift=.002)
    mid = ahead([(-.78, -1), (.78, -1), (.86, .60), (.86, .9), (-.86, .9), (-.86, .60)])
    s.cut("BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.005)
    s.cut("BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.005)
    if v.bumper == "strips":
        rubber(s, [(.16, .612), (.45, .613), (.80, .618), (1.05, .626), (1.235, .632)])
    s.rest("ROOF FRONT PANEL")
    dressed(e, s, v)
    e.lining(s, 1.20, v.skirt + .10)
    out.append(shelf(s, 1.310, "DASH", 1.17, .02))
    out.append(shelf(s, v.upper_z + .010, "DECK FLOOR FRONT", 1.16, -.01))
    out.append(shelf(s, 2.480, "UPPER DASH", 1.15, .10))
    out += under_floor(v)
    closed(e, v, "ROOF FRONT PANEL", "ROOF FRONT BACK")
    e.calm(f, ("WINDSCREEN", "WINDSCREEN EDGE"), 1.36, 2.32)
    e.calm(f, ("UPPER SCREEN", "UPPER SCREEN EDGE"), 2.50, 3.60, top=3.70)
    return e.finish(BUDGET["front"], shares={"front_flap": v.open_front})


SIGN = 2.590, 2.780                                                                           # the lamps of the sign lie behind the foot of the upper pane


def dressed(e, s, v):
    out, near, L, lamps = e.out, e.near, [], []
    eyes(e, s, L, lamps, (("dipped.L", "dipped", 1.045, .046, .070), ("main.L", "main", .900, .046, .058)), .855, .064)

    def ribbon(*q, **kw):
        light(e, s, L, lamps, *q, **kw)
    ribbon("drl.L", "daytime", through([(.742, .780), (.768, .872), (.895, .952), (1.02, .974), (1.10, .984), (1.165, .990)], .02), .011, .008, "white_lamp")
    for k, y in enumerate((.850, .955, 1.060)):
        ribbon(f"position_{k}.L", "front_position", [(y, .768 + .002 * k), (y + .034, .769 + .002 * k), (y + .069, .770 + .002 * k)], .010, .010, "white_lamp", tag="POSITION LAMP")
    ribbon("turn_front.L", "indicator", through([(.780, .744), (.90, .740), (1.03, .738), (1.15, .744)], .03), .010, .010, "lens_amber", "left", "INDICATOR")
    P, N = s.line([(1.010, .500)], "front")
    q = tagged(dress(s.S, "FOG LAMP", "white_lamp", P[0] - N[0] * .014, N[0], (.150, .046, .016), .010), "fog.L", "face")
    L.append(q), lamps.append(lamp_over("fog.L", "front_fog", [q], (1, 0, 0)))
    small_lamp(s, L, lamps, "outline_front.L", "outline_front", "white_lamp", .90, 3.860, (.085, .030, .020), .008)
    e.pair(L, lamps)
    if near:
        board(e, s, SIGN[0], SIGN[1], 1.50)
    s.across("BUMPER SLAT", "black", MOUTH, (.385, .425), [(-.030, -.006), (0, -.008), (.003, .004), (-.030, .004)], .020)
    x = float(s.front_x(0, .545)) + .004
    out.append(rbox("PLATE PANEL", "bumper_black", (.03, .56, .135), (x - .006, 0, .548), .006, 1))
    out.extend(number_plate(np.array([x + .010, 0, .548]), np.array([1.0, 0, 0])))
    P, N = s.line([(0, .925)], "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .008, N[0], .100, e.close)))
    if not near:
        return
    wipers(e, s, (((.98, 1.215), .930, -.110, 1.385), ((-.14, 1.185), -.200, -1.060, 1.372), ((.62, 3.725), .960, .080, 3.590), ((-.44, 3.732), -.100, -.980, 3.590)))
    P, N = s.line([(0, 2.300)], "front")
    out.append(dress(s.S, "CAMERA BOX", "black", P[0] - N[0] * .050, N[0], (.14, .10, .06), .012))
    P, N = s.line([(y, z) for z in (2.315, 2.02) for y in (1.06, .10)], "front")
    q = P - [.090, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))
    P, _n = s.line([(y, 2.840) for y in np.linspace(-1.05, 1.05, 9)], "front")                   # a rail before the front row of the upper deck
    out.append(bar("GRAB BAR", "alu", P - [.130, 0, 0], [(.014 * np.cos(t), .014 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]], [0, 0, 1.0]))


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .40
STERN = [(.40, .296, .010, .02), (.20, .300, .04, .02), (.070, .322, .08, .02), (.018, .395, .10, .02), (.004, .52, .11), (0, .68, .11), (.004, .95, .11), (.014, 1.40, .11), (.028, 2.00, .11), (.046, 2.60, .11), (.074, 3.20, .11), (.106, 3.66, .11, .03),
         (.128, 3.80, .12, .03), (.170, 3.905, .17, .035), (.250, 3.974, .25, .04), (.35, 3.997, .30, .04), (.50, 4.00, .30, .04)]
BLUNT = [(0, 0), (.60, .012), (1.0, .040), (1.15, .058), (1.275, .080)]
WINDOW = rounded([(-.90, 2.905), (.90, 2.905), (1.090, 2.945), (1.120, 3.30), (1.085, 3.735), (-1.085, 3.735), (-1.120, 3.30), (-1.090, 2.945)], [.3, .3, .12, .3, .10, .10, .3, .12], 7)
VIEW = rounded([(-.86, 2.985), (.86, 2.985), (1.000, 3.015), (1.030, 3.30), (1.005, 3.650), (-1.005, 3.650), (-1.030, 3.30), (-1.000, 3.015)], [.3, .3, .09, .3, .07, .07, .3, .09], 7)
FLAP = rounded([(-.905, .716), (.905, .716), (.935, 1.30), (.760, 1.760), (-.760, 1.760), (-.935, 1.30)], [.04, .04, .20, .14, .14, .20], 5)
VENT = rounded([(-.62, 1.420), (.62, 1.420), (.560, 1.665), (-.560, 1.665)], .04, 5)
TAIL = rounded([(1.012, .716), (1.045, 1.340), (1.090, 1.422), (1.60, 1.440), (1.60, .716)], [.03, .08, .05, 0, 0], 5)
TAIL_SIDE = rounded([(1.0, 1.445), (.200, 1.422), (.160, 1.380), (.245, 1.170), (.268, .760), (.290, .716), (1.0, .710)], [0, .03, .04, .08, .03, .02, 0], 4)
SEAT = rounded([(-.34, .760), (.34, .760), (.300, .960), (-.300, .960)], .035, 4)
ROWS = ((.722, .806, "reversing", "reversing", "lens_white"), (.809, .910, "turn_rear", "indicator", "lens_white"), (.913, 1.232, "tail", "tail", "lens_red"), (1.235, 1.440, "stop", "stop", "lens_red"))


def rear(v):
    e = End(v)
    f = form(STERN, BACK, BLUNT, BLUNT, v)
    p = Pressed()
    p.crease([(-1.10, 2.690), (-.70, 2.640), (0, 2.620), (.70, 2.640), (1.10, 2.690)], .010, .05, "front", ends=.22)
    p.crease([(-1.10, 2.020), (-.70, 1.950), (0, 1.925), (.70, 1.950), (1.10, 2.020)], .010, .05, "front", ends=.22)
    s = e.sheet(f, p)
    near, out = e.near, e.out
    s.cut("REAR GLASS", s.by("front", VIEW), "tint_dark", gap=0, lip=False)
    s.holes.append(s.by("front", grown(VIEW, .012))())
    s.cut("REAR GLASS EDGE", s.by("front", WINDOW), "frit", gap=.010, r=.002, depth=.010)
    tail_lamps(e, s, s.wrap(TAIL, TAIL_SIDE), ROWS, (-.60, .600))
    vents, seat = s.by("front", VENT), s.by("front", SEAT)
    on("motor_cover", s.sunk("REAR GRILLE", vents, .045, "black", "dark", gap=.004, r=.006))
    on("motor_cover", s.sunk("PLATE BOWL", seat, .036, "bumper_black", "bumper_black", gap=.003, r=.010))
    top = 1.760
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", FLAP), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=Cut(lambda off=0.0: vents(off) + seat(off)), gap=.008, r=.005, depth=.024, lift=.002)
    low = ahead([(-3, -1), (3, -1), (3, .700), (-3, .700)])
    mid = ahead([(-.92, -1), (.92, -1), (.92, .80), (-.92, .80)])
    if v.bumper == "strips":
        rubber(s, [(.30, .520), (.835, .520), (1.05, .520), (1.235, .520)])
    s.cut("REAR BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR PANEL", seen([(-1, .5), (9, .5), (9, 2.270), (-1, 2.270)]), "body", gap=.006, r=.004, depth=.022)
    s.rest("ROOF REAR PANEL")
    L, lamps = [], []
    small_lamp(s, L, lamps, "reflector.L", "reflector_red", "lens_red", 1.03, .445, (.105, .034, .008), tag="REFLECTOR")
    small_lamp(s, L, lamps, "outline_rear.L", "outline_rear", "lens_red", .94, 3.880, (.085, .030, .020))
    small_lamp(s, L, lamps, "turn_high.L", "indicator", "lens_amber", 1.12, 2.500, (.030, .110, .010), .004, "REAR LAMP HIGH", .003, "left")
    e.pair(L, lamps)
    P, N = s.line([(0, 3.800)], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.42, .024, .010), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    n = len(out)
    x = float(s.front_x(0, .845)) - .030
    out.extend(number_plate(np.array([x, 0, .845]), np.array([1.0, 0, 0])))
    for k in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if k > 0 else "plate.R", "plate", (.014, .06, .006), (x + .018, k * .13, .940), (-.36, 0, -.93), .002, "white_lamp")
        out.append(q), e.lamps.append(a)
    s.across("REAR GRILLE SLAT", "black", VENT, [1.445 + .038 * k for k in range(6)], [(-.032, .012), (-.028, .016), (.001, -.010), (-.003, -.015)], .006)
    P, N = s.line([(0, 1.200)], "front")
    out.extend(fr_badge(P[0] + N[0] * .008, N[0], .105, e.close))
    if near:
        for y in (-.78, .78):
            P, N = s.line([(y, .800)], "front")
            out.append(revolve("FLAP LOCK", "black", [(0, .003), (.014, .003), (.017, 0), (.017, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .002))
    on("motor_cover", out[n:])
    if near:
        P, N = s.line([(0, 2.800)], "front")
        out.append(dress(s.S, "REAR CAMERA", "black", P[0] + N[0] * .022, N[0], (.10, .055, .055), .014))
        w = 2 * v.half - .14                                           # inside: a wall before the motor and behind the seats of both decks
        out += [rbox("REAR WALL", "interior", (.03, w, 2.86 - 1.36), (-.06, 0, (2.86 + 1.36) / 2), 0, 0), rbox("REAR WALL", "interior", (.03, w, 1.02), (-.30, 0, .85), 0, 0), rbox("REAR WALL", "interior", (.27, w, .03), (-.18, 0, 1.365), 0, 0)]
        out.append(shelf(s, 2.890, "REAR SHELF", v.half - .10, -.06))
    e.lining(s, 2.0, v.skirt + .10)
    closed(e, v, "ROOF REAR PANEL", "ROOF REAR BACK")
    e.calm(f, ("REAR GLASS", "REAR GLASS EDGE"), 2.98, 3.66, .98)
    return e.finish(BUDGET["rear"], True, {"motor_cover": v.open_motor})


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper", "upper_z")
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.350, .060, -.66, .66, .740, 1.710)])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.130, .400, -.600, .600, .700, .985)])
SIGN_AT = NUMBER_AT = REAR_NUMBER_AT = ()
MODULES = (Front("double_coach", "Two screens over each other", front, asks=(*ASKS, "open_front"), fits=("double",), not_for=("city",), deep=DEEP, weight=9, arm=(.02, 1.275, 2.43), sign=SIGN_AT, number=NUMBER_AT, opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes),
           Rear("double_coach", "With a window up high", rear, asks=(*ASKS, "open_motor"), fits=("double",), not_for=("city",), deep=BACK, gives=("rear_window",), weight=9, opens=(MOTOR,), moving=MOTOR.nodes, number=REAR_NUMBER_AT))
