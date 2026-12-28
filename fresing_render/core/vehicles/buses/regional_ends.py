"""Front and rear of the regional bus (task 0888c), measured after the makers' photos (``tasks/0888_page/c``); badge, face, lamps and sign are our own.

Drawn for the low floor, its roof ``TOP0`` high. A higher bus has the same bumper and lamps: all above ``FOLD`` stands as much higher as its roof does (``lifted``)."""
from __future__ import annotations

import math

import numpy as np

from ..bus_frame import BUDGET, Front, Rear
from ..bus_kit import (FRONT, Cut, End, Pressed, bar, both, bowl, circle, cross, cutter, dress, flat, fr_badge, grown, grown_cut, lamp_box, lamp_over, less, m3, number_plate, part, rbox, rect, revolve, round_lamp, rounded,
                       seen, shoulder, smoothstep, sticker, tagged, through, tube)
from ..bus_open import Opens
from ..kit import Door as Hinge, prism
from ..van_kit import solid
from ..bus_parts.louvre import RISE
from .city_ends import ahead, form, frame, lying, on, rubber, shelf, skirt_mat, under, under_floor

TOP0 = 3.00                                                                               # roof + fairing of the low floor (``regional.py``)
FOLD = (.70, .92)                                                                         # between these heights the painted face is made higher


def lifted(line, up, k=1):
    """The heights of an outline on a bus ``up`` metres higher (``k`` = where the height stands in a point)."""
    if abs(up) < 1e-6:
        return line
    out = []
    for p in line:
        q = list(p)
        q[k] = float(q[k] + up * smoothstep((q[k] - FOLD[0]) / (FOLD[1] - FOLD[0])))
        out.append(tuple(q))
    return out


# --------------------------------------------------------------------------------------------- the front: (y, z) from the front, (x, z) from the side, x = 0 where the sides begin
DEEP = .52
NOSE = [(.190, .283, .02, .02), (.075, .287, .07, .02), (.026, .330, .12, .02), (.006, .43, .13), (0, .56, .13), (.005, .70, .13), (.020, .88, .13), (.042, 1.06, .13), (.118, 1.70, .12), (.194, 2.36, .12),
        (.230, 2.64, .12), (.254, 2.755, .14), (.296, 2.850, .19, .035), (.370, 2.930, .25, .04), (.475, 2.982, .29, .04), (.600, 3.00, .30, .04)]
LOWER = [(0, 0), (.40, .006), (.80, .040), (1.0, .086), (1.15, .140), (1.275, .200)]
UPPER = [(0, 0), (.40, .005), (.80, .036), (1.0, .080), (1.14, .132), (1.275, .190)]
SCREEN = rounded([(-1.105, 1.175), (1.105, 1.175), (1.135, 1.80), (1.110, 2.362), (-1.110, 2.362), (-1.135, 1.80)], [.09, .09, .3, .05, .05, .3], 6)
SIGN = rect(-.945, 2.445, .945, 2.690, .02, 3)
FIELD = rounded([(-1.172, 1.010), (0, .955), (1.172, 1.010), (1.196, 1.80), (1.160, 2.540), (1.100, 2.785), (0, 2.805), (-1.100, 2.785), (-1.160, 2.540), (-1.196, 1.80)], [.05, 1.0, .05, .4, .3, .10, 1.0, .10, .3, .4], 7)  # all the black: one pane over screen and sign, a panel of it under the wipers
JOINT_Z = 1.085                                                                           # … the joint between the two
BREAST = [(0, .585), (.30, .588), (.60, .604), (.80, .628), (1.0, .655), (1.12, .672), (1.24, .685), (1.60, .685)]                         # between the painted face and the bumper; the lamps' upper edge lies on it
LAMP = rounded([(.690, .487), (.728, .612), (.80, .622), (1.0, .649), (1.12, .666), (1.24, .678), (1.60, .678), (1.60, .452), (1.02, .448), (.80, .462)], [.02, .03, 0, 0, 0, 0, 0, 0, .06, .05], 5)
LAMP_SIDE = rounded([(1.2, .690), (.150, .690), (.112, .640), (.150, .530), (.215, .440), (1.2, .440)], [0, .03, .04, .06, .04, 0], 5)
EYES = rounded([(.780, .490), (1.075, .490), (1.075, .600), (.800, .592)], .02, 4)
SLOT = rounded([(-.655, .505), (.655, .505), (.690, .568), (-.690, .568)], [.02, .02, .02, .02], 4)                                               # the dark line from lamp to lamp
MOUTH = rounded([(-.52, .318), (.52, .318), (.60, .345), (.545, .462), (-.545, .462), (-.60, .345)], [.03, .03, .03, .03, .03, .03], 4)
FOG = circle(1.020, .368, .056, 28)
HATCH = [(-.985, .656), (-.80, .631), (-.60, .607), (-.30, .591), (0, .588), (.30, .591), (.60, .607), (.80, .631), (.985, .656), (1.028, 1.02), (-1.028, 1.02)]              # the front flap: from the bumper up to the black


def front(v):
    e, up = End(v), v.roof_z + v.fairing - TOP0
    low_, h = v.skirt - .29, lambda o: lifted(o, up)                                                                                   # noqa: E731
    f = form([(q[0], q[1] + low_ * (1 - smoothstep((q[1] - .285) / .1)), *q[2:]) for q in h(NOSE)], DEEP, LOWER, UPPER, v)
    p = Pressed()
    p.crease(h([(-1.12, .905), (-.70, .845), (0, .822), (.70, .845), (1.12, .905)]), .011, .050, "front", ends=.30)                             # one fold across the painted face, rising to the corners
    s = e.sheet(f, p)
    near, out = e.near, e.out
    screen, board, field, z1 = h(SCREEN), h(SIGN), h(FIELD), JOINT_Z + up
    # ---- one pane over the screen and the sign, black round both; a black panel below it where the wipers stand
    for name, o in (("WINDSCREEN", screen), ("SIGN GLASS", board)):
        s.cut(name, s.by("front", o), "pane", gap=0, lip=False)
        s.holes.append(s.by("front", grown(o, .012))())
    black = ahead(field)
    s.cut("WINDSCREEN EDGE", both(black, seen([(-1, z1), (9, z1), (9, 9), (-1, 9)])), "frit", gap=.008, r=.0015, depth=.010)
    s.cut("FRONT FIELD", black, "gloss", gap=.007, r=.003, depth=.014)
    # ---- the lamps, and the dark line from one to the other
    lamp = s.wrap(LAMP, LAMP_SIDE)
    s.cut("HEAD LAMP COVER", lamp, "clear", gap=.006, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", lamp, .115, "bezel", "bezel", (-1, -.30, 0), .88, cut=False)
    if near:
        room, eyes = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004)), cutter(EYES, FRONT, 0, 1.3)(0)
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .026, .045)
    s.sunk("GRILLE SLOT", s.by("front", SLOT), .045, "black", "dark", gap=.003, r=.006)
    # ---- bumper and face
    s.sunk("BUMPER MOUTH", s.by("front", MOUTH), .050, "bumper_black", "bumper_black", gap=.003, r=.010)
    s.sunk("FOG LAMP BOWL", Cut(cutter(FOG, FRONT, -.6, 2.0), True), .035, "black", "black", gap=.002, r=.005)
    low = ahead(under(BREAST))
    mid = ahead([(-.705, -1), (.705, -1), (.705, .66), (-.705, .66)])
    if v.bumper == "strips":
        rubber(s, [(1.115, .397), (1.175, .399), (1.235, .402)])
    s.cut("BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.004)
    top = .950 + up
    e.flap(s, "front_flap", "FRONT PANEL", ahead(h(HATCH)), Hinge((float(s.front_x(0, top)) - .004, 0.0, top), "y", 80.0), gap=.005, r=.004, depth=.022, lift=.0015)          # over the washer's tank and the wipers' motor
    s.rest("ROOF FRONT PANEL")
    dressed(e, s, v, h)
    e.lining(s, 1.05 + up, v.skirt + .10)
    out += under_floor(v)
    if near:                                                                                  # behind the flap one sees a dark wall, not the seats
        out += [flat("FRONT WALL", "dark", [(.150, -1.16, .43), (.150, 1.16, .43), (.150, 1.16, .988 + up), (.150, -1.16, .988 + up)]), ledge(s, .988 + up)]
    out.append(shelf(s, 1.165 + up, "DASH", 1.10, .02))
    back(e, v, "ROOF FRONT")
    e.calm(f, ("WINDSCREEN", "SIGN GLASS", "WINDSCREEN EDGE", "FRONT FIELD"), 1.20 + up, 2.58 + up, 1.02, top=2.69 + up)
    return e.finish(BUDGET["front"], shares={"front_flap": v.open_front})


class Raised:
    """The same bus where its lower edge has come up behind the last axle (``bus_parts/louvre.RISE``)."""
    def __init__(self, v):
        self.half, self.roof_z, self.fairing, self.skirt = v.half, v.roof_z, v.fairing, v.skirt + RISE


def back(e, v, name):
    """The step down behind an end to the roof between the painted edges; the roof's line made the tiles' own."""
    t, r = v.roof_z + v.fairing, 1.050
    q = float(shoulder(v.half, t, inner=r)[-1, 1]) - .002
    e.out.append(part(name + " BACK", "body", np.array([(.004, r, v.roof_z - .03), (.004, -r, v.roof_z - .03), (.004, -r, q), (.004, 0, t), (.004, r, q)]), np.array([[0, 2, 1], [0, 3, 2], [0, 4, 3]]), 20))
    e.meet(v.half, t, name + " PANEL")


def ledge(s, z):
    """A dark sheet from the wall to the skin at height ``z``, seen from below."""
    y = np.linspace(-1.12, 1.12, 9)
    P = [(float(s.front_x(q, z)) - .030, q, z) for q in y] + [(.150, 1.16, z), (.150, -1.16, z)]
    return part("FRONT WALL", "dark", np.array(P), np.array([(0, k + 1, k) for k in range(1, 10)]), 20)


def eye(e, s, name, tag, kind, y, z, r, deep, mask=None):
    """A round lamp in a dark plate with a bright ring -> (parts, lamp)."""
    c = s.line([(y, z)], "front")[0][0] - [deep, 0, 0]
    L = bowl(name, tag, c, r, .8 * r, 1, True)
    if e.near and mask is not None:
        n = 32 if e.close else 18
        M = m3.CrossSection([mask]) - cross(circle(y, z, r + .003, n))
        L.append(solid(name + " MASK", "bezel", prism(M, FRONT, c[0] - .012, c[0] + .010), 40))
        M = cross(circle(y, z, r + .008, n)) - cross(circle(y, z, r + .002, n))
        L.append(solid(name + " MASK", "chrome", prism(M, FRONT, c[0] - .012, c[0] + .016), 40))
    return L, round_lamp(tag, kind, c, r)


def ribbon(e, s, nm, kind, yz, high, deep, mat, fn="", tag="DAY LIGHT"):
    """A flat guide of light let into the trim -> (parts, lamp)."""
    P, N = s.line(yz if e.near else yz[::max(1, len(yz) - 1)], "front")
    b = high / 2 if e.near else max(high / 2, .012)
    g = tagged(bar(tag, mat, P - N * deep, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if e.near else "face")
    return [g], lamp_over(nm, kind, [g], function=fn)


def board(e, s, a, b, size, mat="dark"):
    """The box of the sign behind its pane between the heights ``a`` and ``b`` in the middle (its lamps: ``sign_at``)."""
    p, q = s.line([(0, a), (0, b)], "front")[0]
    up = (q - p) / np.linalg.norm(q - p)
    n = np.array([up[2], 0, -up[0]])
    e.out.append(rbox("DESTINATION SIGN", mat, (.03, *size), (-.017, 0, 0), .004, 0).moved(np.stack([n, [0, 1.0, 0], up], 1), (p + q) / 2 - n * .055))


def dressed(e, s, v, h):
    """Lamps, sign, wipers, plate, badge, what else sits on the front."""
    out, near, L, lamps = e.out, e.near, [], []
    up = h([(0, 2.0)])[0][1] - 2.0

    def take(got):
        L.extend(got[0]), lamps.append(got[1])
    take(eye(e, s, "HEAD LAMP", "main.L", "main", .848, .541, .040, .046, rect(.790, .494, .900, .588, .016, 3)))
    take(eye(e, s, "HEAD LAMP", "dipped.L", "dipped", .978, .543, .040, .056, rect(.914, .494, 1.040, .592, .016, 3)))
    # our own light, as on the vans and the city bus: a line under the upper edge that drops at its outer end, three short strokes
    take(ribbon(e, s, "drl.L", "daytime", through([(.762, .600), (.85, .612), (1.0, .632), (1.090, .645), (1.118, .634), (1.124, .600), (1.118, .500)], .02), .010, .008, "white_lamp"))
    for k, y in enumerate((.822, .905, .988)):
        take(ribbon(e, s, f"position_{k}.L", "front_position", [(y, .475), (y + .032, .474), (y + .064, .474)], .008, .010, "white_lamp", tag="POSITION LAMP"))
    if near:
        side = s.S.on_many(np.array([(.300 - .022 * k, 3.0, .505 + .0195 * k) for k in range(8)]), np.tile([0, -1.0, 0], (8, 1)))
        g = tagged(bar("INDICATOR", "lens_amber", side[0] - side[1] * .012, [(-.006, -.018), (.004, -.018), (.006, 0), (.004, .018), (-.006, .018)], side[1]), "turn_front.L", "source")
        L.append(g), lamps.append(lamp_over("turn_front.L", "indicator", [g], (.7, .7, 0), function="left"))
    else:
        take(ribbon(e, s, "turn_front.L", "indicator", [(1.10, .50), (1.13, .62)], .03, .004, "lens_amber", "left", "INDICATOR"))
    c = s.line([(1.020, .368)], "front")[0][0] - [.028, 0, 0]
    L += bowl("FOG LAMP", "fog.L", c, .038, .030, 1, True)
    lamps.append(round_lamp("fog.L", "front_fog", c, .038))
    P, N = s.line(h([(.850, 2.872)]), "front")
    p = tagged(dress(s.S, "OUTLINE LAMP", "white_lamp", P[0] + N[0] * .010, N[0], (.085, .030, .020), .008), "outline_front.L", "face")
    L.append(p), lamps.append(lamp_over("outline_front.L", "outline_front", [p], (1, 0, 0)))
    e.pair(L, lamps)
    board(e, s, 2.455 + up, 2.680 + up, (1.92, .25))
    x = float(s.front_x(0, .39)) - .012
    out.append(rbox("PLATE PANEL", "bumper_black", (.05, .58, .135), (x - .028, 0, .390), .006, 1))
    out.extend(number_plate(np.array([x, 0, .390]), np.array([1.0, 0, 0])))
    s.across("GRILLE SLAT", "black", SLOT, (.524, .548), [(-.020, -.004), (0, -.006), (.003, 0), (0, .006), (-.020, .004)], .010)
    P, N = s.line(h([(0, .745)]), "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .008, N[0], .100, e.close)))
    if not near:
        return
    wipers(e, s, up)
    for k, what in enumerate(("chair", "pram")):
        P, N = s.line(h([(-1.030 + .150 * k, 1.245), (-1.030 + .150 * k, 1.300)]), "front")
        out.extend(sticker(what, P[0] + N[0] * .0015, N[0], .125, (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])))
    P, N = s.line(h([(0, 2.330)]), "front")
    out.append(dress(s.S, "CAMERA BOX", "black", P[0] - N[0] * .050, N[0], (.15, .10, .06), .012))
    P, N = s.line(h([(y, z) for z in (2.352, 2.02) for y in (1.02, .12)]), "front")
    q = P - [.075, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))
    out.append(tube("SUN BLIND ROD", "alu", [q[2], q[3]], .008, 8))


def wipers(e, s, up):
    """Two wipers at rest, both feet on the driver's side of their blades: the blades lie along the screen's lower edge, one behind the other."""
    for foot, a, b, z in (((.700, 1.040), .560, -.330, 1.236), ((-.260, 1.028), -.400, -1.020, 1.232)):
        y = np.linspace(a, b, 21)
        P, N = s.line(np.stack([y, z + up + .012 * np.sin(np.linspace(0, math.pi, 21))], 1), "front")
        e.out.append(bar("WIPER BLADE", "black", P + N * .004, [(-.002, -.0015), (-.002, .0015), (.010, .003), (.012, .009), (.020, .007), (.022, -.004), (.012, -.009), (.010, -.003)], N))
        F, M = s.line([(foot[0], foot[1] + up)], "front")
        F, M, k = F[0], M[0], 10
        c = P[k] + N[k] * .038
        e.out += [revolve("WIPER FOOT", "black", [(0, .050), (.016, .049), (.023, .040), (.025, .004), (.036, 0)], 20, "z").moved(frame(M), F),
                  bar("WIPER ARM", "black", through([F + M * .044, F + M * .052 + (c - F) * .12, F + (c - F) * .55 + M * .050, c], .05), [(-.005, -.014), (.004, -.011), (.006, 0), (.004, .011), (-.005, .014)], M),
                  bar("WIPER ARM", "black", [P[k - 3] + N[k - 3] * .024, c - N[k] * .002, P[k + 3] + N[k + 3] * .024], [(-.004, -.008), (.004, -.006), (.004, .006), (-.004, .008)], N[k])]


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .40
STERN = [(.150, .392, .02, .02), (.060, .402, .05, .02), (.014, .455, .08, .02), (.002, .56, .09), (0, .70, .09), (.006, .95, .085), (.020, 1.40, .08), (.046, 1.95, .08), (.080, 2.45, .08), (.102, 2.70, .09),
         (.136, 2.805, .14, .03), (.198, 2.898, .20, .035), (.288, 2.970, .27, .04), (.420, 3.00, .30, .04), (.50, 3.00, .30, .04)]
BLUNT = [(0, 0), (.60, .008), (1.0, .028), (1.15, .044), (1.275, .064)]
PANEL = rounded([(-1.100, 1.560), (1.100, 1.560), (1.128, 1.72), (1.105, 2.50), (1.030, 2.715), (-1.030, 2.715), (-1.105, 2.50), (-1.128, 1.72)], [.06, .06, .2, .3, .09, .09, .3, .2], 6)
WINDOW = rounded([(-.880, 1.800), (.880, 1.800), (.845, 2.300), (-.845, 2.300)], .070, 7)
FLAP = rounded([(-.800, .740), (.800, .740), (.965, 1.500), (-.965, 1.500)], .035, 4)
SLOTS = [rounded([(a, 1.268), (b, 1.268), (b + .022 * (b > 0) - .0 * (b < 0), 1.408), (a - .022 * (a < 0), 1.408)], .022, 4) for a, b in ((-.80, -.06), (.06, .80))]
HOUSE = rounded([(.900, .735), (.985, 1.395), (1.60, 1.420), (1.60, .700), (.940, .700)], [.04, .06, 0, 0, .03], 5)                              # the black house of the lamps round the corner
HOUSE_SIDE = rounded([(1.0, 1.430), (.205, 1.405), (.185, 1.370), (.250, 1.20), (.262, .760), (.290, .690), (1.0, .690)], [0, .02, .03, .08, .05, .02, 0], 4)
ROUNDS = ((.800, .988, "reversing", "reversing", "lens_white", .050), (.945, 1.010, "turn_rear", "indicator", "lens_amber", .062), (1.105, 1.036, "tail", "tail", "lens_red", .062), (1.268, 1.070, "stop", "stop", "lens_red", .062))    # (z, y, …, radius)
SEAT = rounded([(-.60, .452), (.60, .452), (.54, .640), (-.54, .640)], .030, 4)


def rear(v):
    e, up = End(v), v.roof_z + v.fairing - TOP0
    low_, h = v.skirt - .29, lambda o: lifted(o, up)                                                                                    # noqa: E731
    f = form([(q[0], q[1] + low_ * (1 - smoothstep((q[1] - .40) / .1)), *q[2:]) for q in h(STERN)], BACK, BLUNT, BLUNT, Raised(v))
    s = e.sheet(f, Pressed().crease(h([(-.80, 1.150), (0, 1.140), (.80, 1.150)]), .008, .045, "front", ends=.14))
    near, out = e.near, e.out
    window, panel, flap, slots = h(WINDOW), h(PANEL), h(FLAP), [h(o) for o in SLOTS]
    s.cut("REAR GLASS", s.by("front", window), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(window, .012))())
    s.cut("REAR GLASS EDGE", s.by("front", panel), "frit", gap=.010, r=.002, depth=.010)
    for o in slots:                                                                          # where the engine blows out
        on("motor_cover", s.sunk("REAR GRILLE", s.by("front", o), .050, "black", "dark", gap=.003, r=.005))
        n = len(out)
        s.across("REAR GRILLE SLAT", "black", o, [z + up for z in (1.288, 1.311, 1.334, 1.357, 1.380)], [(-.030, -.004), (0, -.012), (.003, -.009), (-.026, .003)], .005)
        on("motor_cover", out[n:])
    s.sunk("PLATE BOWL", s.by("front", SEAT), .038, "bumper_black", "bumper_black", gap=.003, r=.010)
    top, holes = 1.500 + up, [s.by("front", o) for o in slots]
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", flap), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=Cut(lambda off=0.0: holes[0](off) + holes[1](off)), gap=.008, r=.005, depth=.024, lift=.002)
    house = s.wrap(h(HOUSE), h(HOUSE_SIDE), )
    s.cut("TAIL LAMP HOUSE", house, "gloss", gap=.007, r=.003, depth=.016, lift=.001)
    low = ahead([(-3, -1), (3, -1), (3, .685), (-3, .685)])
    mid = ahead([(-.86, -1), (.86, -1), (.86, .80), (-.86, .80)])
    if v.bumper == "strips":
        rubber(s, [(.665, .528), (.95, .528), (1.235, .528)])
    s.cut("REAR BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR BUMPER CORNER", low, "body", gap=.005, r=.004, depth=.026)
    s.rest("ROOF REAR PANEL")
    # ---- the lamps: four round ones on the black, each with a ring of light of its own; two more high up
    L, lamps = [], []

    def disc(name, tag, kind, mat, y, z, r, fn="", out_=.014):
        P, N = s.line([(y, z)], "front")
        n = np.array([1.0, .10, 0]) / math.hypot(1, .10)
        M, k = lying(n), 32 if e.close else 16
        q = [tagged(revolve(name, mat, [(0, out_ + .004), (.55 * r, out_ + .003), (.90 * r, out_), (r, out_ - .005), (r, -.02)], k, "x").moved(M, P[0]), tag, "face")]
        if near:
            out_r = revolve(name + " RING", "chrome" if kind != "stop" else "bezel", [(r + .001, -.02), (r + .001, out_ - .001), (r + .006, out_ + .001), (r + .010, out_ - .004), (r + .011, -.02)], k, "x")
            L.append(out_r.moved(M, P[0]))
        if e.close:
            t = np.radians(np.arange(0, 331, 15) + 15)                                             # our own light: a ring open at its top
            ring = np.stack([np.full(len(t), out_ + .0025), -.66 * r * np.sin(t), .66 * r * np.cos(t)], 1) @ M.T + P[0]
            q.append(tagged(tube("REAR LAMP GUIDE", "white_lamp" if mat == "lens_white" else mat, ring, .0045, 6), tag, "source"))
        L.extend(q), lamps.append(lamp_over(tag, kind, q[:1], (1, 0, 0), function=fn))
    zu = lambda z: h([(0, z)])[0][1]                                                                                                    # noqa: E731
    for z, y, nm, kind, mat, r in ROUNDS:
        disc("REAR LAMP", nm + ".L", kind, mat, y, zu(z), r, "left" if kind == "indicator" else "")
    disc("REAR LAMP HIGH", "stop_high_2.L", "stop", "lens_red", .982, 2.585 + up, .040, "", .008)
    disc("REAR LAMP HIGH", "turn_high.L", "indicator", "lens_amber", .994, 2.487 + up, .040, "left", .008)
    for y, z, nm, kind, size, name in ((1.02, .600, "reflector.L", "reflector_red", (.105, .034, .008), "REFLECTOR"), (.90, 2.805 + up, "outline_rear.L", "outline_rear", (.085, .030, .020), "OUTLINE LAMP")):
        P, N = s.line([(y, z)], "front")
        q = tagged(dress(s.S, name, "lens_red", P[0] + N[0] * .011, N[0], size, .004), nm, "face")
        L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0)))
    e.pair(L, lamps)
    P, N = s.line([(-.72, .600)], "front")                                                    # one rear fog lamp, on the side of the middle of the road
    q = tagged(dress(s.S, "REAR FOG LAMP", "lens_red", P[0] + N[0] * .010, N[0], (.105, .040, .010), .004), "rear_fog", "face")
    out.append(q), e.lamps.append(lamp_over("rear_fog", "rear_fog", [q], (1, 0, 0)))
    P, N = s.line([(0, 2.668 + up)], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.40, .026, .010), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    x = float(s.front_x(0, .54)) - .030
    out.extend(number_plate(np.array([x, 0, .540]), np.array([1.0, 0, 0])))
    for k in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if k > 0 else "plate.R", "plate", (.014, .06, .006), (x + .018, k * .13, .628), (-.36, 0, -.93), .002, "white_lamp")
        out.append(q), e.lamps.append(a)
    P, N = s.line([(0, 1.005 + up)], "front")
    out.extend(on("motor_cover", fr_badge(P[0] + N[0] * .008, N[0], .100, e.close)))
    if near:
        for y in (-.62, .62):                                                                  # the flap's locks, its hinges above
            P, N = s.line([(y, .815 + .5 * up), (y, 1.506 + up)], "front")
            out.extend(on("motor_cover", [revolve("FLAP LOCK", "black", [(0, .003), (.014, .003), (.017, 0), (.017, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .002)]))
            out.append(dress(s.S, "FLAP HINGE", "black", P[1] + N[1] * .005, N[1], (.10, .028, .014), .005))
        P, N = s.line([(0, 2.765 + up)], "front")
        out.append(dress(s.S, "REAR CAMERA", "black", P[0] + N[0] * .022, N[0], (.11, .055, .055), .014))
        if v.power in ("diesel", "hybrid", "gas"):                                             # its end pipe, open, under the bumper on the left
            at = (.215, -.70, v.skirt + RISE - .060)
            out.append(revolve("EXHAUST PIPE", "castiron", [(.036, -.45), (.036, -.002), (.034, 0), (.031, -.002), (.031, -.14)], 20 if e.close else 10, "x").moved(t=at))
            out.append(revolve("EXHAUST PIPE", "black", [(.031, -.14), (0, -.14)], 20 if e.close else 10, "x").moved(t=at))
        w, x = 2 * v.half - .14, BACK - .15                                                     # inside: a wall before the motor, a ledge over it, the wall up to the window
        out += [rbox("REAR WALL", "interior", (.03, w, .845 + up), (-.245, 0, 1.1125 + up / 2), 0, 0), rbox("REAR WALL", "interior", (x + .26, w, .03), ((x - .26) / 2, 0, 1.535 + up), 0, 0),
                rbox("REAR WALL", "interior", (.03, w, .24), (x, 0, 1.670 + up), 0, 0)]
        out.append(shelf(s, 1.775 + up, "REAR SHELF", v.half - .10, 0.0))
    e.lining(s, 1.66 + up, v.skirt + .20)
    back(e, v, "ROOF REAR")
    e.calm(f, ("REAR GLASS", "REAR GLASS EDGE"), 1.62 + up, 2.62 + up, .98)
    return e.finish(BUDGET["rear"], True, {"motor_cover": v.open_motor})


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper")


def higher(v) -> float:
    """How much higher this one is than the low floor (of a ``Level`` or of what a piece is told)."""
    return (v.roof if hasattr(v, "roof") else v.roof_z) + v.fairing - TOP0


def sign_at(level):
    """Where the lamps of the destination lie: (the middle, where it looks, up), metres wide, from lamp to lamp."""
    return ((X_SIGN[0], 0.0, X_SIGN[1] + higher(level)), (X_SIGN[2], 0.0, X_SIGN[3]), (-X_SIGN[3], 0.0, X_SIGN[2])), 1.80, .0118


def line_at(level):
    return ((X_LINE[0], -.66, X_LINE[1] + higher(level)), (-X_LINE[2], 0.0, X_LINE[3]), (X_LINE[3], 0.0, X_LINE[2])), .46, .0125


def arm_at(level):
    """A mirror's arm is bolted on at the corner, beside the black round the sign."""
    return ARM[0], ARM[1], ARM[2] + higher(level)


def number_at(level):
    P, N, U = NUMBER
    return ((P[0], P[1], P[2] + higher(level)), N, U), .042


def rear_number_at(level):
    P, N, U = REAR_NUMBER
    return ((P[0], P[1], P[2] + higher(level)), N, U), .085


# measured on the shapes for the low floor (``tests/test_bus_joint.py`` holds them to it): x, z, and where it looks
X_SIGN = (.2462, 2.5601, .9902, .1394)
X_LINE = (-.3097, 2.4952, .9972, .0754)
ARM = (.1074, 1.215, 2.620)
NUMBER = ((.4356, -.86, 1.035), (0.9754, -0.1909, 0.1099), (-0.1079, 0.0211, 0.9939))
REAR_NUMBER = ((-.3516, -.86, 1.680), (-0.9972, -0.0584, 0.0468), (0.0467, 0.0027, 0.9989))
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.355, .220, -.96, .96, .720, 1.500 + higher(v))])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.170, .420, -.680, .680, .602, .950 + higher(v))])
MODULES = (Front("regional", "One large screen", front, asks=(*ASKS, "open_front"), fits=("regional",), not_for=("double",), deep=DEEP, weight=6, arm=arm_at, sign=sign_at, number=number_at, opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes),
           Rear("regional", "With a rear window, round lamps", rear, asks=(*ASKS, "power", "open_motor"), fits=("regional",), not_for=("double",), deep=BACK, gives=("rear_window",), weight=6, opens=(MOTOR,), moving=MOTOR.nodes,
                sign=line_at, number=rear_number_at))
