"""Front and rear of the double-deck city bus (task 0888d), measured after photos in ``tasks/0888/REF-buses.md`` part 7; badge, lower face, lamps and sign are our own.
A painted frame round one tall black field: the driver's screen, the sign, the screen of the upper deck. Drawn 4.30 m high; ``lifted`` moves it to 4.00 m."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Front, Rear
from ..bus_kit import FRONT, Cut, End, Pressed, bar, both, circle, cutter, dress, fr_badge, grown, lamp_box, lamp_over, number_plate, part, rbox, rect, revolve, rounded, seen, sticker, tagged, through
from ..bus_open import Opens
from ..kit import Door as Hinge
from ._double import QUICK, board, closed, lifted, rim, small_lamp
from .city_ends import ahead, behind, eyes, form, light, lying, on, rubber, shelf, skirt_mat, tail_lamps, under, under_floor, wipers
from .coach_ends import minus
from ..parts import bowl, round_lamp

DRAWN = (0.0, 1.70, 2.34, 3.10, 4.00, 4.30)


def knots(level_roof):
    """How the heights go with the floor chosen: the deck, the upper panes, the roof."""
    return DRAWN, DRAWN if level_roof > 4.15 else (0.0, 1.70, 2.20, 2.90, 3.70, 4.00)


FRONT_MOST, REAR_MOST = (50000, 7000, 700), (25000, 7600, 700)                                 # triangles (close, near, light): two decks and an articulated one share what a bus may have
DEEP = .50
NOSE = [(.30, .285, .05, .02), (.085, .292, .12, .02), (.030, .350, .14, .02), (.008, .47, .14), (0, .62, .14), (.002, .80, .14), (.012, 1.00, .14), (.034, 1.25, .14), (.092, 1.90, .14), (.134, 2.36, .14), (.158, 2.60, .14), (.206, 3.00, .15),
        (.250, 3.45, .15), (.278, 3.75, .15, .03), (.298, 3.92, .17, .035), (.318, 4.05, .21, .035), (.345, 4.165, .25, .04), (.384, 4.250, .28, .04), (.43, 4.292, .30, .04), (.52, 4.30, .30, .04), (.70, 4.30, .30, .04)]
LOWER = [(0, 0), (.40, .014), (.80, .058), (1.0, .096), (1.15, .138), (1.275, .180)]
UPPER = [(0, 0), (.40, .012), (.80, .050), (1.0, .084), (1.15, .122), (1.275, .160)]
HIGH = [(0, 0), (.40, .006), (.80, .024), (1.0, .034), (1.15, .046), (1.275, .058)]
FIELD = [(0, .895), (.35, .899), (.62, .910), (.86, .934), (1.02, .985), (1.13, 1.110), (1.178, 1.350), (1.190, 1.90), (1.176, 2.60), (1.150, 3.30), (1.110, 3.72), (1.040, 3.925), (.90, 4.025), (.60, 4.062), (0, 4.070)]
SCREEN = rounded([(-.42, 1.046), (.42, 1.046), (1.075, 1.212), (1.125, 1.500), (1.132, 2.00), (1.120, 2.350), (-1.120, 2.350), (-1.132, 2.00), (-1.125, 1.500), (-1.075, 1.212)], [.6, .6, .13, .3, .3, .06, .06, .3, .3, .13], 6)
SIGN = rect(-.850, 2.490, .850, 2.762, .02, 3)
ABOVE = rounded([(-1.090, 3.085), (1.090, 3.085), (1.080, 3.40), (1.040, 3.780), (.900, 3.920), (-.900, 3.920), (-1.040, 3.780), (-1.080, 3.40)], [.07, .07, .4, .16, .14, .14, .16, .4], 6)
SPLIT, BROW = 2.430, 3.030                                                                   # the joints of the field: over the driver's screen, under the upper one
BREAST = [(0, .600), (.25, .602), (.50, .610), (.80, .634), (1.0, .660), (1.12, .676), (1.22, .682), (1.60, .682)]
LAMP = rounded([(.655, .725), (.780, .905), (1.000, 1.045), (1.60, 1.260), (1.60, .860), (1.05, .712)], [.03, .08, .08, 0, 0, .10], 6)
LAMP_SIDE = rounded([(1.0, 1.260), (.250, 1.200), (.200, 1.130), (.245, .900), (.300, .760), (1.0, .690)], [0, .03, .05, .05, .04, 0], 4)
EYES = rounded([(.790, .758), (1.105, .790), (1.105, .950), (.875, .905)], .02, 4)
MOUTH = rounded([(-.58, .345), (.58, .345), (.70, .372), (.62, .515), (-.62, .515), (-.70, .372)], [.04, .04, .03, .035, .035, .03], 4)
FOG = circle(1.010, .455, .060, 28)
HATCH = [(-.640, .55), (.640, .55), (.690, .80), (.780, 1.30), (-.780, 1.30), (-.690, .80)]


def field(k, r=1):
    a = np.array(lifted(FIELD, k))
    a = np.concatenate([a, (a * [-1, 1])[::-1][1:-1]])
    return through(a, .03, closed=True) if r else a


def front(v):
    e = End(v)
    e.quick = QUICK
    k = knots(v.roof_z)
    up = lambda q: np.array(lifted(q, k))                                                     # noqa: E731
    z = lambda q: float(np.interp(q, *k))                                                     # noqa: E731
    f = form(lifted(NOSE, k), DEEP, LOWER, UPPER, v, high=(z(3.90), HIGH))
    p = Pressed()
    p.crease([(-1.235, .592), (-.9, .580), (0, .566), (.9, .580), (1.235, .592)], .009, .022, "front", ends=.17)
    p.crease([(-.58, .752), (-.3, .730), (0, .722), (.3, .730), (.58, .752)], .012, .050, "front", ends=.20)
    s = e.sheet(f, p)
    near, out = e.near, e.out
    screen, above, sign = up(SCREEN), up(ABOVE), up(SIGN)
    for name, o, mat in (("WINDSCREEN", screen, "pane"), ("SIGN GLASS", sign, "pane"), ("UPPER SCREEN", above, "tint")):
        s.cut(name, s.by("front", o), mat, gap=0, lip=False)
        s.holes.append(s.by("front", grown(o, .010))())
    black = ahead(field(k))
    a, b = z(SPLIT), z(BROW)
    for name, z0, z1 in (("WINDSCREEN EDGE", -1, a), ("SIGN GLASS EDGE", a, b), ("UPPER SCREEN EDGE", b, 9)):
        s.cut(name, both(black, seen([(-.3, z0), (9, z0), (9, z1), (-.3, z1)])), "frit", gap=.006, **rim(e, .0015, .010))
    lamp = s.wrap(LAMP, LAMP_SIDE)
    s.cut("HEAD LAMP COVER", lamp, "clear", gap=.007, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", lamp, .125, "bezel", "bezel", (-1, -.30, 0), .88, cut=False)
    if near:
        room, hole = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004)), cutter(EYES, FRONT, 0, 1.3)(0)
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - hole, True), .026, .045)
    e.fine = ("BUMPER", "BUMPER CORNER")
    s.sunk("BUMPER MOUTH", s.by("front", MOUTH), .070, "black", "dark", gap=.003, r=.010)
    s.sunk("FOG LAMP BOWL", Cut(cutter(FOG, FRONT, -.6, 2.0), True), .035, "black", "black", gap=.002, r=.006)
    low = ahead(under(BREAST))
    mid = ahead([(-.80, -1), (.80, -1), (.890, .60), (.890, .80), (-.890, .80), (-.890, .60)])
    s.cut("BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.004)
    s.cut("BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.004)
    if v.bumper == "strips":
        rubber(s, [(.16, .558), (.45, .560), (.80, .564), (1.05, .572), (1.235, .580)])
    top = .890
    e.flap(s, "front_flap", "FRONT PANEL", both(ahead(HATCH), seen([(-1, .5), (9, .5), (9, 1.2), (-1, 1.2)])), Hinge((float(s.front_x(0, top)) - .004, 0.0, top), "y", 82.0), gap=.006, r=.004, depth=.022, lift=.002)
    s.cut("FRONT PANEL CORNER", ahead([(-3, .5), (3, .5), (3, z(2.36)), (-3, z(2.36))]), "body", gap=.006, r=.004, depth=.022)                                           # the painted frame, its joint over the first door
    s.rest("ROOF FRONT PANEL")
    dressed(e, s, v, k)
    e.lining(s, 1.10, v.skirt + .10)
    out.append(shelf(s, 1.030, "DASH", 1.12, .02))
    out.append(shelf(s, v.upper_z + .010, "DECK FLOOR FRONT", 1.12, -.01))
    out.append(shelf(s, z(3.060), "UPPER DASH", 1.12, .12))
    out += under_floor(v)
    closed(e, v, "ROOF FRONT PANEL", "ROOF FRONT BACK")
    e.calm(f, ("WINDSCREEN", "WINDSCREEN EDGE"), 1.20, z(2.35), .98)
    e.calm(f, ("SIGN GLASS", "SIGN GLASS EDGE"), z(2.45), z(3.01), .98)
    e.calm(f, ("UPPER SCREEN", "UPPER SCREEN EDGE"), z(3.06), z(3.72), .98, top=z(3.80))
    return e.finish(FRONT_MOST, shares={"front_flap": v.open_front})


def dressed(e, s, v, k):
    out, near, L, lamps = e.out, e.near, [], []
    z = lambda q: float(np.interp(q, *k))                                                     # noqa: E731
    eyes(e, s, L, lamps, (("dipped.L", "dipped", 1.035, .044, .072), ("main.L", "main", .900, .042, .058)), .850, .060)

    def ribbon(*q, **kw):
        light(e, s, L, lamps, *q, **kw)
    ribbon("drl.L", "daytime", through([(.700, .748), (.790, .878), (.900, .952), (1.02, 1.020), (1.13, 1.085), (1.175, 1.110)], .02), .012, .008, "white_lamp")
    for n, (y, h) in enumerate(((.905, .962), (1.005, 1.012), (1.105, 1.060))):
        ribbon(f"position_{n}.L", "front_position", [(y, h - .046), (y + .032, h - .030), (y + .064, h - .012)], .010, .010, "white_lamp", tag="POSITION LAMP")
    ribbon("turn_front.L", "indicator", through([(.720, .735), (.86, .733), (1.00, .738), (1.12, .762)], .03), .010, .010, "lens_amber", "left", "INDICATOR")
    c = behind(s, 1.010, .455, .030)
    L += bowl("FOG LAMP", "fog.L", c, .038, .032, 1, True)
    lamps.append(round_lamp("fog.L", "front_fog", c, .038))
    small_lamp(s, L, lamps, "outline_front.L", "outline_front", "white_lamp", .86, z(4.155), (.085, .030, .020), .008)
    e.pair(L, lamps)
    if near:
        board(e, s, z(2.500), z(2.752), 1.66)
    x = float(s.front_x(0, .43)) - .012
    out.append(rbox("PLATE PANEL", "bumper_black", (.05, .60, .15), (x - .028, 0, .428), .006, 1))
    out.extend(number_plate(np.array([x, 0, .428]), np.array([1.0, 0, 0])))
    s.across("MOUTH SLAT", "black", MOUTH, (.375, .425, .475), [(-.030, -.008), (0, -.010), (.004, -.003), (.002, .007), (-.030, .004)], .020)
    P, N = s.line([(0, .812)], "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .008, N[0], .100, e.close)))
    if not near:
        return
    wipers(e, s, (((.80, .985), .760, -.110, 1.185), ((-.080, .975), -.170, -.960, 1.200)))
    for n, what in enumerate(("chair", "pram")):
        P, N = s.line([(-.985 + .155 * n, z(2.18)), (-.985 + .155 * n, z(2.24))], "front")
        out.extend(sticker(what, P[0] + N[0] * .0015, N[0], .135, (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])))
    P, N = s.line([(0, z(2.312))], "front")
    out.append(dress(s.S, "CAMERA BOX", "black", P[0] - N[0] * .050, N[0], (.16, .10, .06), .012))
    P, N = s.line([(y, z(q)) for q in (2.330, 2.02) for y in (1.02, .10)], "front")
    q = P - [.085, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))
    P, _n = s.line([(y, z(3.34)) for y in np.linspace(-1.02, 1.02, 9)], "front")                  # the rail before the front row of the upper deck
    out.append(bar("GRAB BAR", "yellow_hose", P - [.130, 0, 0], [(.015 * np.cos(t), .015 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]], [0, 0, 1.0]))


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .40
STERN = [(.16, .300, .05, .02), (.070, .312, .08, .02), (.018, .385, .09, .02), (.004, .52, .09), (0, .66, .09), (.004, .90, .10), (.014, 1.30, .11), (.030, 1.80, .12), (.054, 2.40, .12), (.088, 3.00, .13), (.128, 3.50, .15), (.156, 3.80, .17),
         (.170, 3.97, .19, .03), (.193, 4.095, .22, .035), (.230, 4.198, .26, .04), (.282, 4.268, .29, .04), (.34, 4.297, .30, .04), (.45, 4.30, .30, .04)]
BLUNT = [(0, 0), (.60, .008), (1.0, .028), (1.15, .044), (1.275, .064)]
PANEL = [(0, 1.560), (.60, 1.562), (.905, 1.585), (.985, 1.700), (1.020, 2.00), (1.075, 2.60), (1.100, 3.30), (1.085, 3.72), (1.020, 3.880), (.80, 3.935), (0, 3.945)]
UP = rounded([(-1.030, 3.180), (1.030, 3.180), (1.025, 3.55), (.985, 3.850), (-.985, 3.850), (-1.025, 3.55)], [.07, .07, .3, .10, .10, .3], 7)
DOWN = rounded([(-.830, 1.720), (.830, 1.720), (.940, 1.830), (.965, 2.160), (-.965, 2.160), (-.940, 1.830)], [.10, .10, .12, .06, .06, .12], 6)
SIGN_REAR = rect(-.62, 2.790, .62, 3.040, .02, 3)
LOUVRE = rounded([(-.930, 2.300), (.930, 2.300), (.965, 2.640), (-.965, 2.640)], .03, 4)
FLAP = rounded([(-.900, .720), (.900, .720), (.955, 1.460), (-.955, 1.460)], .04, 4)
GRILLE = rounded([(-.56, 1.220), (.56, 1.220), (.60, 1.385), (-.60, 1.385)], .025, 4)
TAIL = rounded([(1.010, .690), (1.050, 1.360), (1.110, 1.480), (1.60, 1.520), (1.60, .686)], [.02, .10, .05, 0, 0], 5)
TAIL_SIDE = rounded([(1.0, 1.520), (.180, 1.480), (.140, 1.430), (.262, 1.200), (.290, .760), (.300, .700), (1.0, .690)], [0, .03, .04, .08, .03, .02, 0], 4)
SEAT = rounded([(-.78, .352), (.78, .352), (.62, .600), (-.62, .600)], [.03, .03, .05, .05], 4)
ROWS = ((.698, .776, "reversing", "reversing", "lens_white"), (.779, .872, "turn_rear", "indicator", "lens_white"), (.875, 1.246, "tail", "tail", "lens_red"), (1.249, 1.520, "stop", "stop", "lens_red"))


def rear(v):
    e = End(v)
    e.quick = QUICK
    k = knots(v.roof_z)
    up = lambda q: np.array(lifted(q, k))                                                     # noqa: E731
    z = lambda q: float(np.interp(q, *k))                                                     # noqa: E731
    f = form(lifted(STERN, k), BACK, BLUNT, BLUNT, v)
    s = e.sheet(f, Pressed().crease([(-.95, 1.050), (0, 1.040), (.95, 1.050)], .008, .04, "front", ends=.16))
    near, out = e.near, e.out
    for name, o in (("REAR GLASS", up(UP)), ("SIGN GLASS", up(SIGN_REAR)), ("REAR GLASS LOWER", up(DOWN))):
        s.cut(name, s.by("front", o), "pane" if name == "SIGN GLASS" else "tint", gap=0, lip=False)
        s.holes.append(s.by("front", grown(o, .012))())
    louvre = s.by("front", up(LOUVRE))
    s.sunk("REAR GRILLE", louvre, .040, "black", "dark", gap=.003, r=.004)
    a = np.array(lifted(PANEL, k))
    s.cut("REAR GLASS EDGE", ahead(through(np.concatenate([a, (a * [-1, 1])[::-1][1:-1]]), .03, closed=True)), "frit", gap=.010, **rim(e, .002, .010))
    tail_lamps(e, s, s.wrap(TAIL, TAIL_SIDE), ROWS, (-.60, .655))
    grille = s.by("front", GRILLE)
    on("motor_cover", s.sunk("REAR GRILLE", grille, .045, "black", "dark", gap=.004, r=.005))
    s.sunk("PLATE BOWL", s.by("front", SEAT), .040, "bumper_black", "bumper_black", gap=.003, r=.010)
    top = 1.460
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", FLAP), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=grille, gap=.008, r=.005, depth=.024, lift=.002)
    low = ahead([(-3, -1), (3, -1), (3, .685), (-3, .685)])
    mid = ahead([(-.90, -1), (.90, -1), (.90, .80), (-.90, .80)])
    if v.bumper == "strips":
        rubber(s, [(.835, .575), (1.05, .575), (1.235, .575)])
    e.fine = ("REAR BUMPER", "REAR BUMPER CORNER")
    s.cut("REAR BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR PANEL", seen([(-1, .5), (9, .5), (9, z(2.36)), (-1, z(2.36))]), "body", gap=.006, r=.004, depth=.022)
    s.rest("ROOF REAR PANEL")
    L, lamps = [], []
    for nm, kind, mat, y, h, fn in (("stop_high_2.L", "stop", "lens_red", .960, 2.985, ""), ("turn_high.L", "indicator", "lens_amber", .960, 2.880, "left")):
        P, N = s.line([(y, z(h))], "front")
        r = .036
        q = [tagged(revolve("REAR LAMP HIGH", mat, [(0, .010), (.6 * r, .009), (.92 * r, .005), (r, 0)], 24 if e.close else 12, "x").moved(lying(N[0]), P[0] + N[0] * .001), nm, "face")]
        L += q
        lamps.append(lamp_over(nm, kind, q, (1, 0, 0), function=fn))
    small_lamp(s, L, lamps, "reflector.L", "reflector_red", "lens_red", 1.02, .470, (.105, .034, .008), tag="REFLECTOR", out=.012)
    small_lamp(s, L, lamps, "outline_rear.L", "outline_rear", "lens_red", .92, z(4.130), (.085, .030, .020), .008)
    e.pair(L, lamps)
    P, N = s.line([(0, z(3.900))], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.42, .026, .010), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    if near:
        board(e, s, z(2.800), z(3.030), 1.20)
    x = float(s.front_x(0, .49)) - .032
    out.extend(number_plate(np.array([x, 0, .490]), np.array([1.0, 0, 0])))
    for n in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if n > 0 else "plate.R", "plate", (.014, .06, .006), (x + .018, n * .13, .582), (-.36, 0, -.93), .002, "white_lamp")
        out.append(q), e.lamps.append(a)
    s.across("REAR GRILLE SLAT", "black", up(LOUVRE), [z(2.330 + .040 * n) for n in range(8)], [(-.030, .010), (-.026, .014), (.001, -.008), (-.003, -.013)], .006)
    n = len(out)
    s.across("REAR GRILLE SLAT", "black", GRILLE, (1.248, 1.276, 1.304, 1.332, 1.360), [(-.030, -.004), (0, -.013), (.003, -.010), (-.026, .003)], .006)
    P, N = s.line([(0, 1.130)], "front")
    out.extend(fr_badge(P[0] + N[0] * .008, N[0], .100, e.close))
    on("motor_cover", out[n:])
    if near:
        for y in (-.70, .70):
            P, N = s.line([(y, .805), (y, 1.460)], "front")
            out.append(on("motor_cover", [revolve("FLAP LOCK", "black", [(0, .003), (.014, .003), (.017, 0), (.017, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .002)])[0])
            out.append(dress(s.S, "FLAP HINGE", "black", P[1] + N[1] * .005, N[1], (.10, .028, .014), .005))
        P, N = s.line([(0, z(4.010))], "front")
        out.append(dress(s.S, "REAR CAMERA", "black", P[0] + N[0] * .024, N[0], (.11, .055, .060), .014))
        w = 2 * v.half - .14
        out += [rbox("REAR WALL", "interior", (.03, w, .80), (-.245, 0, 1.08), 0, 0), rbox("REAR WALL", "interior", (BACK - .13 + .26, w, .03), ((BACK - .13 - .26) / 2, 0, 1.475), 0, 0),
                rbox("REAR WALL", "interior", (.03, w, .22), (BACK - .13, 0, 1.580), 0, 0), rbox("REAR WALL", "interior", (.03, w, z(3.14) - z(2.20)), (BACK - .20, 0, (z(3.14) + z(2.20)) / 2), 0, 0)]
        out.append(shelf(s, 1.700, "REAR SHELF", v.half - .10, 0.0)), out.append(shelf(s, v.upper_z + .010, "DECK FLOOR REAR", v.half - .10, -.01)), out.append(shelf(s, z(3.150), "REAR SHELF", v.half - .10, .10))
    e.lining(s, 1.60, v.skirt + .10)
    closed(e, v, "ROOF REAR PANEL", "ROOF REAR BACK")
    e.calm(f, ("REAR GLASS", "REAR GLASS EDGE", "REAR GLASS LOWER"), 1.72, z(3.80), .96)
    return e.finish(REAR_MOST, True, {"motor_cover": v.open_motor})


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper", "upper_z")
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.350, .220, -.92, .92, .700, 1.450)])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.130, .400, -.600, .600, .640, .870)])


def SIGN_AT(level):
    """Where the lamps of the sign lie, on the board behind its pane: higher with the higher bus."""
    if level.roof > 4.1:
        return ((0.2822, 0.0, 2.6197), (0.9936, 0.0, 0.1129), (-0.1129, 0.0, 0.9936)), 1.66, .0126
    return ((0.2822, 0.0, 2.4566), (0.9926, 0.0, 0.1213), (-0.1213, 0.0, 0.9926)), 1.66, .0112


def LINE_AT(level):
    if level.roof > 4.1:
        return ((-0.2613, 0.0, 2.9114), (-0.9979, 0.0, 0.0642), (0.0642, 0.0, 0.9979)), 1.20, .0107
    return ((-0.2612, 0.0, 2.7257), (-0.9976, 0.0, 0.0696), (0.0696, 0.0, 0.9976)), 1.20, .0095


NUMBER_AT = (((0.4244, -0.8603, 1.0401), (0.9855, -0.16, 0.0559), (-0.0569, 0.0, 0.9984)), .042)
REAR_NUMBER_AT = (((-.3660, -.7001, 1.6451), (-.9986, -.0377, .0346), (.0346, 0.0, .9994)), .070)

MODULES = (Front("double_city", "Painted frame round two screens", front, asks=(*ASKS, "open_front"), fits=("double",), not_for=("coach",), deep=DEEP, weight=9, arm=(.205, 1.200, 2.36), sign=SIGN_AT, number=NUMBER_AT, opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes),
           Rear("double_city", "Two windows and a sign", rear, asks=(*ASKS, "open_motor"), fits=("double",), not_for=("coach",), deep=BACK, gives=("rear_window",), weight=9, opens=(MOTOR,), moving=MOTOR.nodes, sign=LINE_AT, number=REAR_NUMBER_AT))
