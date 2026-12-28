"""Front and rear of the touring coach (task 0888b), measured after photos in ``tasks/0888/REF-buses.md`` part 2; badge, lower face and lamps are our own.
One tall pane that leans back and bends into the corners, a front in two parts under it. All heights over the belt line go up with the higher roof."""
from __future__ import annotations

import numpy as np

from ..bus_frame import BUDGET, Front, Rear
from ..bus_kit import FRONT, SIDE, Cut, End, Pressed, both, cutter, dress, fr_badge, grown, grown_cut, lamp_over, number_plate, lamp_box, part, rbox, rect, revolve, rounded, seen, shoulder, tagged, through
from ..bus_open import Opens
from ..kit import Door as Hinge
from .city_ends import ahead, eyes, form, light, lying, on, shelf, skirt_mat, tail_lamps, under, under_floor, wipers, rubber

DEEP, TOP = .50, 3.44                   # the painted edge of the lower roof; the higher one lifts what lies above the belt line
NOSE = [(.50, .296, .010, .02), (.30, .298, .04, .02), (.100, .308, .10, .02), (.036, .372, .13, .02), (.010, .50, .14), (0, .66, .14), (.002, .82, .14), (.012, 1.02, .14), (.032, 1.22, .14), (.062, 1.40, .14), (.205, 2.25, .13), (.338, 3.02, .09),
        (.355, 3.13, .09), (.380, 3.245, .13, .03), (.412, 3.340, .19, .035), (.455, 3.405, .26, .04), (.51, 3.434, .30, .04), (.70, 3.44, .30, .04)]
LOWER = [(0, 0), (.40, .014), (.80, .054), (1.0, .088), (1.15, .122), (1.275, .158)]
UPPER = [(0, 0), (.40, .013), (.80, .052), (1.0, .084), (1.15, .116), (1.275, .148)]
HIGH = [(0, 0), (.40, .004), (.80, .018), (1.0, .030), (1.15, .042), (1.275, .055)]        # … the least where the pane meets the roof: its corner lies in line with the sides
PANE = [(1.247, 1.278), (1.236, 1.60), (1.218, 2.25), (1.190, 3.096), (.70, 3.124), (0, 3.134)]                     # the glass with its black edge, right half, from below
CLEAR = [(1.180, 1.352), (1.170, 1.60), (1.150, 2.25), (1.118, 3.028), (.70, 3.055), (0, 3.064)]
SIGN = rect(-.62, 2.870, .62, 3.045, .02, 3)
BREAST = [(0, .955), (.30, .957), (.60, .966), (.90, .984), (1.10, 1.004), (1.22, 1.020), (1.60, 1.030)]       # the upper part of the front ends here
CHIN = [(0, .640), (.30, .642), (.60, .650), (.90, .668), (1.10, .686), (1.22, .692), (1.60, .692)]            # … the lower part, over the bumper
LAMP = rounded([(.800, .716), (.772, .842), (.850, .938), (1.60, .990), (1.60, .716)], [.02, .04, .06, 0, 0], 6)
LAMP_SIDE = rounded([(1.0, .995), (.290, .976), (.232, .930), (.262, .800), (.318, .716), (1.0, .700)], [0, .03, .05, .04, .03, 0], 4)
EYES = rounded([(.852, .762), (1.150, .772), (1.150, .902), (.868, .890)], .02, 4)
MOUTH = rounded([(-.60, .742), (.60, .742), (.690, .815), (.620, .892), (-.620, .892), (-.690, .815)], [.03, .03, .02, .03, .03, .02], 4)
CHEEK = rounded([(.86, .430), (1.140, .446), (1.115, .560), (.90, .545)], .025, 4)                             # the bowl of the fog lamp in the bumper
LIP = rounded([(-.62, .345), (.62, .345), (.70, .372), (.655, .452), (-.655, .452), (-.70, .372)], [.03, .03, .02, .03, .03, .02], 4)
HATCH = [(-.90, .90), (.90, .90), (.915, 1.262), (-.915, 1.262)]                                              # the front flap: the upper part between two joints


def lifted(points, v, k=1):
    """Heights over the belt line for this roof."""
    up = v.roof_z + v.fairing - TOP
    if abs(up) < 1e-6:
        return points
    s = lambda z: z + up * float(np.clip((z - 1.70) / .60, 0, 1))                                                                             # noqa: E731
    return [(*p[:k], s(p[k]), *p[k + 1:]) for p in map(tuple, np.asarray(points, float).tolist() if not isinstance(points, list) else points)]


def minus(a: Cut, b: Cut) -> Cut:
    """What lies in the first and not in the second."""
    return Cut(lambda off=0.0: a(off) - b(-off))


def loop(half, v, r):
    """A pane from its right half, from its lower corner past the upper one (the fourth point) to the middle."""
    q = lifted(half, v)
    n = [r[0], .4, .4, r[1], .8, .8][:len(q)]
    left = [((-y, z), k) for (y, z), k in zip(q, n) if y > 0]
    both_ = left + list(zip(q, n))[::-1]
    return rounded([p for p, _k in both_], [k for _p, k in both_], 7)


def front(v):
    e = End(v)
    f = form(lifted(NOSE, v), DEEP, LOWER, UPPER, v, high=(3.05 + v.roof_z + v.fairing - TOP, HIGH))
    p = Pressed()
    p.crease([(-1.235, .575), (-.9, .566), (0, .555), (.9, .566), (1.235, .575)], .010, .030, "front", ends=.17)
    p.crease([(-1.18, 1.135), (-.8, 1.108), (0, 1.092), (.8, 1.108), (1.18, 1.135)], .008, .05, "front", ends=.25)
    s = e.sheet(f, p)
    near, out, up = e.near, e.out, v.roof_z + v.fairing - TOP
    pane, clear = loop(PANE, v, (.060, .110)), loop(CLEAR, v, (.040, .095))
    s.cut("WINDSCREEN", s.by("front", clear), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(clear, .010))())
    s.cut("WINDSCREEN EDGE", ahead(pane), "frit", gap=.007, r=.002, depth=.010, lift=.002)
    # the corner between the pane and the first door: black like the glass, up to the roof
    s.cut("CORNER GLASS", seen([(-1, 1.278), (.46, 1.278), (.46, 3.150 + up), (-1, 3.150 + up)]), "gloss", gap=.007, r=.0025, depth=.012)
    lamp = s.wrap(LAMP, LAMP_SIDE)
    s.cut("HEAD LAMP COVER", lamp, "clear", gap=.007, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", lamp, .125, "bezel", "bezel", (-1, -.30, 0), .88, cut=False)
    if near:
        room, hole = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004)), cutter(EYES, FRONT, 0, 1.3)(0)
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - hole, True), .026, .045)
    s.sunk("FRONT MOUTH", s.by("front", MOUTH), .060, "black", "dark", gap=.003, r=.010)
    s.sunk("BUMPER MOUTH", s.by("front", LIP), .060, "black", "dark", gap=.003, r=.010)
    s.sunk("FOG LAMP BOWL", Cut(cutter(CHEEK, FRONT, -.6, 2.0), True), .040, "black", "black", gap=.002, r=.006)
    breast = minus(seen([(-1, .5), (9, .5), (9, 1.40), (-1, 1.40)]), ahead(under(BREAST)))
    top = 1.262
    e.flap(s, "front_flap", "FRONT PANEL", both(breast, ahead(HATCH)), Hinge((float(s.front_x(0, top)) - .004, 0.0, top), "y", 84.0), gap=.006, r=.004, depth=.022, lift=.002)
    s.cut("FRONT PANEL CORNER", both(breast, seen([(.006, -1), (9, -1), (9, 9), (.006, 9)])), "body", gap=.006, r=.004, depth=.022, lift=.002)
    low = ahead(under(CHIN))
    mid = ahead([(-.80, -1), (.80, -1), (.86, .640), (.86, .9), (-.86, .9), (-.86, .640)])
    s.cut("FRONT BAND", minus(ahead(under(BREAST)), low), "body", gap=.006, r=.004, depth=.024, lift=.003)
    s.cut("BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.005)
    s.cut("BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.005)
    if v.bumper == "strips":
        rubber(s, [(.16, .600), (.45, .602), (.80, .608), (1.05, .616), (1.235, .622)])
    s.rest("ROOF FRONT PANEL")
    dressed(e, s, v)
    e.lining(s, 1.20, v.skirt + .10)
    out.append(shelf(s, 1.375, "DASH", 1.17, .02))
    out += under_floor(v)
    closed(e, v, "ROOF FRONT PANEL", "ROOF FRONT BACK")
    e.calm(f, ("WINDSCREEN", "WINDSCREEN EDGE"), 1.42, 2.98 + up, top=3.08 + up)
    return e.finish(BUDGET["front"], shares={"front_flap": v.open_front})


def closed(e, v, name, back):
    """The step down behind an end to the roof between the painted edges; the roof's line exactly that of the tiles."""
    t, r = v.roof_z + v.fairing, 1.050
    q = float(shoulder(v.half, t, inner=r)[-1, 1]) - .002
    e.out.append(part(back, "body", np.array([(.004, r, v.roof_z - .03), (.004, -r, v.roof_z - .03), (.004, -r, q), (.004, 0, t), (.004, r, q)]), np.array([[0, 2, 1], [0, 3, 2], [0, 4, 3]]), 20))
    e.meet(v.half, t, name)


def dressed(e, s, v):
    out, near, L, lamps, up = e.out, e.near, [], [], v.roof_z + v.fairing - TOP
    eyes(e, s, L, lamps, (("dipped.L", "dipped", 1.075, .044, .070), ("main.L", "main", .935, .044, .054)), .834, .062)

    def ribbon(*q, **kw):
        light(e, s, L, lamps, *q, **kw)
    # our own light: a line along the upper edge that drops at its inner end, three short strokes under it
    ribbon("drl.L", "daytime", through([(.812, .748), (.800, .842), (.855, .912), (.98, .930), (1.10, .944), (1.175, .952)], .02), .011, .008, "white_lamp")
    for k, y in enumerate((.880, .980, 1.080)):
        ribbon(f"position_{k}.L", "front_position", [(y, .752 + .002 * k), (y + .034, .753 + .002 * k), (y + .069, .754 + .002 * k)], .010, .010, "white_lamp", tag="POSITION LAMP")
    ribbon("turn_front.L", "indicator", through([(.835, .730), (.95, .730), (1.07, .731), (1.17, .733)], .03), .010, .010, "lens_amber", "left", "INDICATOR")
    P, N = s.line([(1.005, .498)], "front")                            # a flat fog lamp that lies in its bowl
    q = tagged(dress(s.S, "FOG LAMP", "white_lamp", P[0] - N[0] * .014, N[0], (.165, .046, .016), .010), "fog.L", "face")
    L.append(q), lamps.append(lamp_over("fog.L", "front_fog", [q], (1, 0, 0)))
    P, N = s.line([(.92, 3.300 + up)], "front")
    q = tagged(dress(s.S, "OUTLINE LAMP", "white_lamp", P[0] + N[0] * .010, N[0], (.085, .030, .020), .008), "outline_front.L", "face")
    L.append(q), lamps.append(lamp_over("outline_front.L", "outline_front", [q], (1, 0, 0)))
    e.pair(L, lamps)
    # the sign behind the upper edge of the pane
    if near:
        a, b = s.line([(0, 2.880 + up), (0, 3.035 + up)], "front")[0]
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([t[2], 0, -t[0]])
        out.append(rbox("DESTINATION SIGN", "dark", (.03, 1.28, .19), (-.017, 0, 0), .004, 0).moved(np.stack([n, [0, 1.0, 0], t], 1), (a + b) / 2 - n * .060))
    x = float(s.front_x(0, .43)) - .010
    s.across("FRONT MOUTH BAR", "alu", MOUTH, (.786, .846), [(-.030, -.004), (-.002, -.013), (.004, -.008), (.004, .008), (-.002, .012), (-.030, .006)], .010)
    s.across("BUMPER SLAT", "black", LIP, (.385, .420), [(-.030, -.006), (0, -.008), (.003, .004), (-.030, .004)], .020)
    x = float(s.front_x(0, .545)) + .004
    out.append(rbox("PLATE PANEL", "bumper_black", (.03, .56, .135), (x - .006, 0, .548), .006, 1))
    out.extend(number_plate(np.array([x + .010, 0, .548]), np.array([1.0, 0, 0])))
    P, N = s.line([(0, 1.115)], "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .008, N[0], .110, e.close)))
    if not near:
        return
    wipers(e, s, (((.98, 1.312), .930, -.130, 1.390), ((-.12, 1.312), -.200, -1.080, 1.372)))
    P, N = s.line([(0, 2.80 + up)], "front")                           # a camera that looks at the road
    out.append(dress(s.S, "CAMERA BOX", "black", P[0] - N[0] * .050, N[0], (.14, .10, .06), .012))
    P, N = s.line([(y, z) for z in (3.03 + up, 2.62 + up) for y in (1.06, .10)], "front")
    q = P - [.105, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .40
STERN = [(.40, .296, .010, .02), (.20, .300, .04, .02), (.070, .322, .08, .02), (.018, .395, .10, .02), (.004, .52, .11), (0, .68, .11), (.006, .95, .11), (.018, 1.40, .11), (.036, 2.00, .11), (.062, 2.60, .12), (.100, 3.12, .11, .03),
         (.122, 3.255, .12, .03), (.165, 3.350, .17, .035), (.245, 3.415, .25, .04), (.35, 3.438, .30, .04), (.50, 3.44, .30, .04)]
BLUNT = [(0, 0), (.60, .012), (1.0, .040), (1.15, .058), (1.275, .080)]
WINDOW = [(.80, 2.350), (1.055, 2.385), (1.120, 2.70), (1.085, 3.300)]                    # the dark pane: right half, from below
VIEW = [(.76, 2.430), (.975, 2.465), (1.030, 2.72), (1.005, 3.200)]
FLAP = rounded([(-.905, .716), (.905, .716), (.935, 1.30), (.700, 1.790), (-.700, 1.790), (-.935, 1.30)], [.04, .04, .20, .16, .16, .20], 5)
VENT = rounded([(.470, .930), (.800, .930), (.822, 1.300), (.700, 1.565), (.500, 1.565), (.470, 1.480)], [.04, .06, .12, .06, .05, .03], 5)
TAIL = rounded([(1.012, .716), (1.045, 1.380), (1.090, 1.462), (1.60, 1.480), (1.60, .716)], [.03, .08, .05, 0, 0], 5)
TAIL_SIDE = rounded([(1.0, 1.485), (.190, 1.462), (.150, 1.420), (.245, 1.200), (.268, .760), (.290, .716), (1.0, .710)], [0, .03, .04, .08, .03, .02, 0], 4)
SEAT = rounded([(-.34, .760), (.34, .760), (.300, .960), (-.300, .960)], .035, 4)
ROWS = ((.722, .806, "reversing", "reversing", "lens_white"), (.809, .910, "turn_rear", "indicator", "lens_white"), (.913, 1.262, "tail", "tail", "lens_red"), (1.265, 1.480, "stop", "stop", "lens_red"))


def rear(v):
    e = End(v)
    up = v.roof_z + v.fairing - TOP
    f = form(lifted(STERN, v), BACK, BLUNT, BLUNT, v)
    s = e.sheet(f, Pressed().crease([(-1.10, 2.055), (-.70, 1.985), (0, 1.960), (.70, 1.985), (1.10, 2.055)], .010, .05, "front", ends=.22))
    near, out = e.near, e.out
    pane, view = loop(WINDOW, v, (.16, .10)), loop(VIEW, v, (.13, .07))
    s.cut("REAR GLASS", s.by("front", view), "tint_dark", gap=0, lip=False)
    s.holes.append(s.by("front", grown(view, .012))())
    s.cut("REAR GLASS EDGE", s.by("front", pane), "frit", gap=.010, r=.002, depth=.010)
    lamp = s.wrap(TAIL, TAIL_SIDE)
    tail_lamps(e, s, lamp, ROWS, (-.60, .600))
    vents = Cut(cutter(VENT, FRONT, -.6, 2.0), True)
    on("motor_cover", s.sunk("REAR GRILLE", vents, .045, "black", "dark", gap=.004, r=.006))
    seat = s.by("front", SEAT)
    on("motor_cover", s.sunk("PLATE BOWL", seat, .036, "bumper_black", "bumper_black", gap=.003, r=.010))
    top = 1.790
    holes = Cut(lambda off=0.0: vents(off) + seat(off))
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", FLAP), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=holes, gap=.008, r=.005, depth=.024, lift=.002)
    low = ahead([(-3, -1), (3, -1), (3, .700), (-3, .700)])
    mid = ahead([(-.92, -1), (.92, -1), (.92, .80), (-.92, .80)])
    if v.bumper == "strips":
        rubber(s, [(.30, .520), (.835, .520), (1.05, .520), (1.235, .520)])
    s.cut("REAR BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR PANEL", both(ahead([(-.965, .5), (.965, .5), (.985, 1.36), (.800, 2.22), (-.800, 2.22), (-.985, 1.36)]), seen([(-1, .5), (9, .5), (9, 2.22), (-1, 2.22)])), "body", gap=.006, r=.004, depth=.022, lift=.001)
    s.rest("ROOF REAR PANEL")
    # ---- things on it
    L, lamps = [], []
    for y, z, size, mat, nm, kind in ((1.03, .445, (.105, .034, .008), "lens_red", "reflector.L", "reflector_red"), (.94, 3.372 + up, (.085, .030, .020), "lens_red", "outline_rear.L", "outline_rear")):
        P, N = s.line([(y, z)], "front")
        q = tagged(dress(s.S, "REFLECTOR" if kind == "reflector_red" else "OUTLINE LAMP", mat, P[0] + N[0] * .010, N[0], size, .003), nm, "face")
        L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0)))
    e.pair(L, lamps)
    P, N = s.line([(0, 3.252 + up)], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.42, .024, .010), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    n = len(out)
    x = float(s.front_x(0, .845)) - .030
    out.extend(number_plate(np.array([x, 0, .845]), np.array([1.0, 0, 0])))
    for k in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if k > 0 else "plate.R", "plate", (.014, .06, .006), (x + .018, k * .13, .940), (-.36, 0, -.93), .002, "white_lamp")
        out.append(q), e.lamps.append(a)
    slats = [.965 + .046 * k for k in range(13)] if e.close else [.985 + .092 * k for k in range(7)]
    s.across("REAR GRILLE SLAT", "black", VENT, slats, [(-.032, .012), (-.028, .016), (.001, -.010), (-.003, -.015)], .006, pair=True)
    P, N = s.line([(0, 1.300)], "front")
    out.extend(fr_badge(P[0] + N[0] * .008, N[0], .105, e.close))
    if near:                                                           # a grip along the flap's upper edge, its locks
        P, N = s.line([(y, 1.718) for y in np.linspace(-.42, .42, 9)], "front")
        from ..bus_kit import bar
        out.append(bar("FLAP GRIP", "black", P, [(-.004, -.016), (.004, -.015), (.014, -.006), (.012, .010), (-.004, .016)], N))
        for y in (-.78, .78):
            P, N = s.line([(y, .800)], "front")
            out.append(revolve("FLAP LOCK", "black", [(0, .003), (.014, .003), (.017, 0), (.017, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .002))
    on("motor_cover", out[n:])
    if near:
        P, N = s.line([(0, 2.270)], "front")
        out.append(dress(s.S, "REAR CAMERA", "black", P[0] + N[0] * .022, N[0], (.10, .055, .055), .014))
        w = 2 * v.half - .14                                           # inside: a wall before the motor, a ledge under the window
        out += [rbox("REAR WALL", "interior", (.03, w, 2.33 + up - 1.36), (-.06, 0, (2.33 + up + 1.36) / 2), 0, 0)]
        out.append(shelf(s, 2.345 + up, "REAR SHELF", v.half - .10, -.06))
    e.lining(s, 2.0, v.skirt + .10)
    closed(e, v, "ROOF REAR PANEL", "ROOF REAR BACK")
    e.calm(f, ("REAR GLASS", "REAR GLASS EDGE"), 2.42 + up, 3.12 + up, .98)
    return e.finish(BUDGET["rear"], True, {"motor_cover": v.open_motor})


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper")
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.350, .060, -.66, .66, .740, 1.740)])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.110, .405, -.600, .600, .965, 1.225)])


def high_up(level) -> float:
    return level.roof + level.fairing - TOP


# where the sign's lamps lie, a mirror is bolted on: higher with the higher roof; the bus's number in paint stays
def SIGN_AT(level):
    return ((.1155, 0.0, 2.9475 + high_up(level)), (.985, 0.0, .1724), (-.1724, 0.0, .985)), 1.18, .0105


def ARM_AT(level):
    return .02, 1.275, 3.02 + high_up(level)


NUMBER_AT = (((.3905, -1.02, 1.130), (.9771, -.1922, .0909), (-.0926, 0.0, .9957)), .042)
REAR_NUMBER_AT = (((-.3579, -.58, 1.875), (-.9990, -.0316, .0325), (.0325, 0.0, .9995)), .085)
MODULES = (Front("coach", "Tall leaning screen", front, asks=(*ASKS, "open_front"), fits=("coach",), not_for=("double", "old"), deep=DEEP, weight=9, arm=ARM_AT, sign=SIGN_AT, number=NUMBER_AT, opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes),
           Rear("coach", "With a high window", rear, asks=(*ASKS, "open_motor"), fits=("coach",), not_for=("double", "old"), deep=BACK, gives=("rear_window",), weight=9, opens=(MOTOR,), moving=MOTOR.nodes, number=REAR_NUMBER_AT))
