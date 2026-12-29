"""Front and rear of the older coach (task 0888d), measured after photos in ``tasks/0888/REF-buses.md`` part 7; badge, grille and lamps are our own.
One flat screen in two halves with a rubber bar between them, a square face with round lamps beside a black grille, a wide window behind."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Front, Rear
from ..bus_kit import Cut, End, Pressed, both, dress, fr_badge, grown, lamp_box, lamp_over, number_plate, part, rbox, rect, revolve, rounded, seen, tagged
from ..bus_open import Opens
from ..kit import Door as Hinge
from ._double import QUICK, board, closed, small_lamp
from ._old import beam, bumper, form, ring, slats, square
from .city_ends import ahead, lying, on, shelf, under_floor, wipers

FRONT_MOST, REAR_MOST = (50000, 11000, 700), (25000, 8500, 700)                                 # triangles (close, near, light): two decks and an articulated one share what a bus may have
DEEP = .50
# back of the bumper's line, read along the bar in the middle; from above the face is flat in the middle and goes round 0.25 m at its ends
NOSE = [(.50, .335, .010, .02), (.16, .338, .03, .02), (.060, .365, .05, .02), (.030, .44, .07, .02), (.020, .62, .09), (.018, .95, .09), (.018, 1.25, .09), (.024, 1.42, .09), (.091, 2.000, .09), (.194, 2.900, .08), (.209, 3.030, .08), (.222, 3.130, .10, .02),
        (.244, 3.220, .15, .025), (.280, 3.290, .22, .03), (.324, 3.325, .28, .035), (.39, 3.340, .30, .04), (.70, 3.340, .30, .04)]
PLAN = [(0, 0), (.30, .002), (.60, .008), (.80, .022), (.95, .060), (1.05, .105), (1.13, .160), (1.20, .225), (1.275, .310)]
HIGH = [(0, 0), (.30, .002), (.60, .008), (.80, .022), (.95, .058), (1.05, .098), (1.13, .145), (1.20, .195), (1.275, .255)]
PANE = rounded([(.030, 1.440), (1.200, 1.440), (1.208, 1.800), (1.115, 3.100), (.030, 3.100)], [.02, .10, .5, .10, .02], 7)
WHOLE = rounded([(-1.200, 1.440), (1.200, 1.440), (1.208, 1.800), (1.115, 3.100), (-1.115, 3.100), (-1.208, 1.800)], [.10, .10, .5, .10, .10, .5], 7)
HATCH = rect(-1.060, .625, 1.060, 1.245, .02, 3)


def front(v):
    e = End(v)
    e.quick = QUICK
    f = form(NOSE, DEEP, PLAN, PLAN, v, high=(3.000, HIGH))
    p = Pressed()
    p.crease([(-1.16, 1.330), (0, 1.322), (1.16, 1.330)], .007, .05, "front", ends=.2)
    s = e.sheet(f, p)
    near, out = e.near, e.out
    s.cut("WINDSCREEN", s.by("pair", PANE), "pane", gap=0, lip=False)
    s.holes.append(s.by("pair", grown(PANE, .010))())
    s.cut("SCREEN POST", ahead(rect(-.032, 1.432, .032, 3.108, 0, 1)), "black", gap=0, lip=False)
    top = 1.245
    e.flap(s, "front_flap", "FRONT PANEL", both(ahead(HATCH), seen([(.10, .5), (9, .5), (9, 1.3), (.10, 1.3)])), Hinge((float(s.front_x(0, top)) - .004, 0.0, top), "y", 84.0), gap=.007, r=.004, depth=.022, lift=.002)
    s.cut("FRONT PANEL CORNER", seen([(-1, .30), (9, .30), (9, 1.245), (-1, 1.245)]), "body", gap=.006, r=.004, depth=.022)
    s.rest("ROOF FRONT PANEL")
    ring(e, s, WHOLE, n=180)
    if near:
        s.strip("SCREEN POST", "black", [(0, z) for z in np.linspace(1.46, 3.090, 9)], [(-.010, -.040), (.004, -.038), (.012, -.016), (.012, .016), (.004, .038), (-.010, .040)], "front")
    dressed(e, s, v)
    e.lining(s, 1.30, v.skirt + .10)
    out.append(shelf(s, 1.400, "DASH", 1.15, .02))
    out += under_floor(v)
    closed(e, v, "ROOF FRONT PANEL", "ROOF FRONT BACK")
    return e.finish(FRONT_MOST, shares={"front_flap": v.open_front})


def dressed(e, s, v):
    out, near, L, lamps = e.out, e.near, [], []
    n = len(out)
    s.strip("FRONT GRILLE BACK", "black", [(y, .915) for y in np.linspace(-1.045, 1.045, 17)], [(-.002, -.135), (.010, -.131), (.010, .131), (-.002, .135)], "front")
    slats(e, s, "FRONT GRILLE", "bezel", -.560, .560, [.815 + .0335 * k for k in range(7)], ((.006, -.008), (.018, -.006), (.020, 0), (.018, .006), (.006, .008)))
    on("front_flap", out[n:])
    k = len(L)
    for nm, kind, y in (("dipped.L", "dipped", .814), ("main.L", "main", .658)):                                       # round ones in the black
        beam(e, s, L, lamps, nm, kind, y, .915, .134, 0, mat="chrome")
        L[-1].V = L[-1].V + s.line([(y, .915)], "front")[1][0] * .012
        if near:
            P, N = s.line([(y, .915)], "front")
            L.append(revolve("HEAD LAMP RIM", "chrome", [(.064, .004), (.066, .016), (.074, .016), (.079, .004)], 36 if e.close else 18, "x").moved(lying(N[0]), P[0] + N[0] * .010))
    square(e, s, L, lamps, "turn_front.L", "indicator", .970, .915, .125, .165, "lens_amber", "black", "left", .014, "INDICATOR")
    on("front_flap", L[k:])
    square(e, s, L, lamps, "position.L", "front_position", 1.140, .915, .060, .165, "white_lamp", "black", "", .004, "POSITION LAMP")
    square(e, s, L, lamps, "fog.L", "front_fog", .820, .395, .180, .070, "white_lamp", "black", out=.004, name="FOG LAMP")
    square(e, s, L, lamps, "drl.L", "daytime", .580, .395, .190, .040, "white_lamp", "black", out=.004, name="DAY LIGHT")
    small_lamp(s, L, lamps, "outline_front.L", "outline_front", "white_lamp", .98, 3.195, (.070, .030, .024), .006)
    e.pair(L, lamps)
    if near:
        for y in (-.13, 0, .13):                                       # three lamps over the screen, as many of them had
            P, N = s.line([(y, 3.215)], "front")
            out.append(dress(s.S, "ROOF MARKER", "lens_amber", P[0] + N[0] * .008, N[0], (.085, .036, .026), .008))
        board(e, s, 2.940, 3.070, 1.00, .045)
    bumper(e, s, v, .555, .180, .070, 48.5, (-1.05, 0.0), "bumper_black")
    x = float(s.front_x(0, .555)) + .073
    out.append(rbox("PLATE PANEL", "bumper_black", (.02, .56, .135), (x, 0, .555), .004, 1))
    out.extend(number_plate(np.array([x + .013, 0, .555]), np.array([1.0, 0, 0])))
    s.strip("FRONT MOULDING", "alu", [(y, 1.120) for y in np.linspace(-1.04, 1.04, 17)], [(-.002, -.010), (.008, -.010), (.011, 0), (.008, .010), (-.002, .010)], "front")
    on("front_flap", out[-1:])
    P, N = s.line([(0, .915)], "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .026, N[0], .110, e.close)))
    if not near:
        return
    wipers(e, s, (((.12, 1.335), .190, 1.010, 1.530), ((-.86, 1.335), -.930, -.110, 1.530)))
    P, N = s.line([(y, z) for z in (3.075, 2.63) for y in (1.02, .10)], "front")
    q = P - [.080, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .34
STERN = [(.32, .335, .010, .02), (.14, .340, .03, .02), (.050, .375, .06, .02), (.016, .46, .09, .02), (.004, .62, .12), (0, .90, .13), (.008, 1.45, .14), (.026, 1.900, .14), (.070, 2.700, .14), (.092, 3.020, .14, .02), (.114, 3.160, .17, .03), (.152, 3.262, .21, .03),
         (.212, 3.320, .27, .035), (.29, 3.340, .30, .04), (.42, 3.340, .30, .04)]
BLUNT = [(0, 0), (.60, .012), (1.0, .040), (1.15, .062), (1.275, .095)]
WINDOW = rounded([(-1.030, 2.050), (1.030, 2.050), (1.000, 2.960), (-1.000, 2.960)], .13, 8)
FLAP = rounded([(-.980, .690), (.980, .690), (.980, 1.560), (-.980, 1.560)], .04, 4)
GRILLE = rounded([(-.860, 1.290), (.860, 1.290), (.860, 1.490), (-.860, 1.490)], .02, 3)
SEAT = rounded([(-.330, .790), (.330, .790), (.330, .985), (-.330, .985)], .02, 3)


def rear(v):
    e = End(v)
    e.quick = QUICK
    f = form(STERN, BACK, BLUNT, BLUNT, v)
    s = e.sheet(f, Pressed())
    near, out = e.near, e.out
    s.cut("REAR GLASS", s.by("front", WINDOW), "tint", gap=0, lip=False)
    s.holes.append(s.by("front", grown(WINDOW, .010))())
    grille, seat = s.by("front", GRILLE), s.by("front", SEAT)
    on("motor_cover", s.sunk("REAR GRILLE", grille, .040, "black", "dark", gap=.004, r=.004))
    on("motor_cover", s.sunk("PLATE BOWL", seat, .030, "body", "body", gap=.003, r=.008))
    top = 1.560
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", FLAP), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=Cut(lambda off=0.0: grille(off) + seat(off)), gap=.008, r=.005, depth=.024, lift=.003)
    s.cut("REAR PANEL", seen([(-1, .30), (9, .30), (9, 1.640), (-1, 1.640)]), "body", gap=.006, r=.004, depth=.022)
    s.rest("ROOF REAR PANEL")
    ring(e, s, WINDOW)
    for z in (1.700, 1.768, 1.836, 1.904) if near else ():              # the ribs of the sides run on round the rear
        s.strip("SIDE RIB", "body", [(y, z) for y in np.linspace(-1.165, 1.165, 25)], [(-.003, -.017), (.0045, -.011), (.0065, 0), (.0045, .011), (-.003, .017)], "front")
    L, lamps = [], []
    for q, (nm, kind, mat, fn) in enumerate((("reverse.L", "reversing", "lens_white", ""), ("tail.L", "tail", "lens_red", ""), ("stop.L", "stop", "lens_red", ""), ("turn_rear.L", "indicator", "lens_amber", "left"))):
        square(e, s, L, lamps, nm, kind, .850, .800 + .112 * q, .200, .092, mat, "black", fn, .006, "REAR LAMP")
    on("motor_cover", L[:])
    square(e, s, L, lamps, "reflector.L", "reflector_red", 1.050, .420, .100, .040, "lens_red", "", "", .002, "REFLECTOR")
    small_lamp(s, L, lamps, "outline_rear.L", "outline_rear", "lens_red", .98, 3.160, (.070, .030, .024), .006)
    e.pair(L, lamps)
    P, N = s.line([(-.60, .405)], "front")
    q = tagged(dress(s.S, "REAR FOG LAMP", "lens_red", P[0] + N[0] * .006, N[0], (.150, .060, .024), .006), "rear_fog", "face")
    out.append(q), e.lamps.append(lamp_over("rear_fog", "rear_fog", [q], (1, 0, 0)))
    P, N = s.line([(0, 3.045)], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.34, .028, .014), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    bumper(e, s, v, .550, .180, .065, 49.0, (-1.05, 0.0), "bumper_black")
    n = len(out)
    x = float(s.front_x(0, .885)) - .022
    out.extend(number_plate(np.array([x, 0, .885]), np.array([1.0, 0, 0])))
    for k in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if k > 0 else "plate.R", "plate", (.014, .06, .006), (x + .012, k * .13, .970), (-.36, 0, -.93), .002, "white_lamp")
        out.append(q), e.lamps.append(a)
    s.across("REAR GRILLE SLAT", "body", GRILLE, [1.312 + .027 * k for k in range(7)], [(-.034, .012), (-.030, .016), (.001, -.008), (-.003, -.013)], .004)
    P, N = s.line([(0, 1.130)], "front")
    out.extend(fr_badge(P[0] + N[0] * .008, N[0], .105, e.close))
    if near:
        for y in (-.88, .88):
            P, N = s.line([(y, .735)], "front")
            out.append(revolve("FLAP LOCK", "chrome", [(0, .006), (.012, .006), (.015, .002), (.015, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .003))
    on("motor_cover", out[n:])
    if near:
        s.strip("FRONT MOULDING", "black", [(y, 1.640) for y in np.linspace(-1.16, 1.16, 21)], [(-.004, -.014), (.008, -.014), (.012, 0), (.008, .014), (-.004, .014)], "front")
        w = 2 * v.half - .14
        out.append(rbox("REAR WALL", "interior", (.03, w, 1.597), (-.010, 0, 1.305), 0, 0))
        out.append(shelf(s, 2.030, "REAR SHELF", v.half - .10, -.02))
    e.lining(s, 1.700, v.skirt + .10)
    closed(e, v, "ROOF REAR PANEL", "ROOF REAR BACK")
    return e.finish(REAR_MOST, True, {"motor_cover": v.open_motor})


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper")
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.300, .020, -.94, .94, .710, 1.550)])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.130, .400, -.600, .600, .660, 1.220)])
SIGN_AT = ((0.2531, 0.0, 3.0003), (0.9933, 0.0, 0.1155), (-0.1155, 0.0, 0.9933)), 1.00, .0060
NUMBER_AT = (((0.4101, -0.9306, 1.5602), (0.9453, -0.3086, 0.1058), (-0.111, 0.0, 0.9938)), .070)                         # white letters: at the foot of the panes
REAR_NUMBER_AT = (((-0.2804, -0.8001, 2.1501), (-0.996, -0.0715, 0.0529), (0.0531, 0.0, 0.9986)), .070)

MODULES = (Front("old_coach", "Two halves in rubber", front, asks=(*ASKS, "open_front"), fits=("old_coach",), deep=DEEP, weight=9, arm=(.075, 1.215, 3.000), sign=SIGN_AT, number=NUMBER_AT, opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes),
           Rear("old_coach", "Wide window in rubber", rear, asks=(*ASKS, "open_motor"), fits=("old_coach",), deep=BACK, gives=("rear_window",), weight=9, opens=(MOTOR,), moving=MOTOR.nodes, number=REAR_NUMBER_AT))
