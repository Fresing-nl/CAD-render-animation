"""Front and rear of the city bus (task 0888b), measured after the makers' photos in ``tasks/0888/REF-buses.md`` part 2; badge, lower face, lamps and sign are our own."""
from __future__ import annotations

import math

import numpy as np

from ..bus_frame import BUDGET, Front, Rear
from ..bus_kit import (FRONT, SIDE, SKIRT, Cut, End, Form, Pressed, bar, both, bowl, circle, cross, cutter, dress, flat, fr_badge, grown, grown_cut, halves, lamp_box, lamp_over, less, m3, nose, number_plate, part, plate, rbox,
                       rect, revolve, round_lamp, rounded, seen, shoulder, sides, sticker, sym, tagged, through, tube)
from ..bus_open import Opens
from ..kit import Door as Hinge
from ..van_kit import solid
from ..kit import TOP as TOP_VIEW, prism

TOP = .22                                                                                 # as ``Level.fairing`` of the floors in ``_floors.py``
WIDE = 9.0

# --------------------------------------------------------------------------------------------- the front: (y, z) from the front, (x, z) from the side, x = 0 where the sides begin
DEEP = .45
NOSE = [(.22, .285, .05, .02), (.085, .292, .12, .02), (.030, .350, .14, .02), (.008, .47, .14), (0, .62, .14), (.001, .78, .14), (.008, .96, .14), (.022, 1.19, .14), (.050, 1.90, .13), (.080, 2.58, .13),
        (.104, 2.71, .14), (.146, 2.93, .17), (.200, 3.035, .22, .035), (.290, 3.133, .27, .04), (.42, 3.190, .30, .04), (.55, 3.20, .30, .04)]
LOWER = [(0, 0), (.40, .012), (.80, .048), (1.0, .078), (1.15, .108), (1.275, .140)]
UPPER = [(0, 0), (.40, .010), (.80, .042), (1.0, .072), (1.14, .100), (1.275, .130)]
SCREEN = rounded([(-1.172, 1.215), (1.172, 1.215), (1.180, 1.90), (1.140, 2.572), (-1.140, 2.572), (-1.180, 1.90)], [.10, .10, .3, .05, .05, .3], 6)
DIP = [(0, .972), (.30, .980), (.60, 1.010), (.90, 1.052), (1.08, 1.090), (1.22, 1.140), (1.30, 1.167), (1.60, 1.167)]              # the lower edge of the black field, half of it
ARCH = [(0, 3.078), (.40, 3.076), (.75, 3.064), (.95, 3.042), (1.08, 3.005), (1.17, 2.945), (1.225, 2.880), (1.27, 2.842), (1.60, 2.840)]     # … its upper edge
SIGN = rect(-.800, 2.664, .800, 2.942, .02, 3)
BREAST = [(0, .612), (.25, .614), (.50, .622), (.80, .646), (1.0, .670), (1.12, .682), (1.22, .685), (1.60, .685)]                             # between the painted face and the bumper
LAMP = rounded([(.640, .702), (.704, .925), (.790, .953), (1.60, 1.005), (1.60, .706), (1.05, .696)], [.02, .05, .10, 0, 0, .10], 6)
LAMP_SIDE = rounded([(1.0, 1.005), (.215, .985), (.160, .930), (.205, .790), (.270, .706), (1.0, .690)], [0, .03, .05, .04, .03, 0], 4)
EYES = rounded([(.735, .752), (1.040, .762), (1.040, .905), (.765, .890)], .02, 4)
MOUTH = rounded([(-.60, .345), (.60, .345), (.76, .372), (.655, .522), (-.655, .522), (-.76, .372)], [.04, .04, .03, .035, .035, .03], 4)
FOG = circle(1.030, .455, .062, 28)
HATCH = [(-.632, .630), (-.50, .622), (-.25, .614), (0, .612), (.25, .614), (.50, .622), (.632, .630), (.632, .70), (.697, .925), (.716, 1.40), (-.716, 1.40), (-.697, .925), (-.632, .70)]                         # the front flap: between the lamps


def skirt_mat(v, dark="bumper_black") -> str:
    """What the bumpers are painted with."""
    return {"dark": dark, "body": "body"}.get(v.bumper, SKIRT)


def under(line, low=-1.0):
    """What lies below a line of (y, z) given for one half."""
    a = through([(-line[1][0], line[1][1]), *line], .03)                                     # even, no corners
    a = a[a[:, 0] >= -1e-9]
    a[0, 0] = 0.0
    return np.concatenate([a, [(a[-1, 0], low)], [(-a[-1, 0], low)], (a * [-1, 1])[::-1][:-1]])


def ahead(outline):
    """An outline seen from the front, through all of the front's depth."""
    return Cut(cutter(np.asarray(outline, float), FRONT, -.6, 2.0))


def form(points, deep, lower, upper, v, stern=0.0, high=None):
    """``high`` = (height, how far it has gone back there): a third line above the upper one."""
    return Form(nose(deep, v.roof_z + v.fairing, points, v.skirt), [(.70, lower), (1.30, upper), *([high] if high else [])], sides(v.half, v.skirt), ((0, 0),), (v.roof_z + v.fairing - .75, .012), .03, 0.0)


def front(v):
    e = End(v)
    f = form(NOSE, DEEP, LOWER, UPPER, v)
    p = Pressed()
    p.crease([(-1.02, .846), (-.6, .834), (0, .822), (.6, .834), (1.02, .846)], .010, .045, "front", ends=.30)
    p.crease([(-1.235, .582), (-.9, .572), (0, .560), (.9, .572), (1.235, .582)], .009, .022, "front", ends=.17)                                             # one soft fold across the painted face
    s = e.sheet(f, p)
    near, out = e.near, e.out
    fore = seen([(.108, -1), (9, -1), (9, 9), (.108, 9)])                                                                             # ahead of the joint in the corner
    # ---- glass: the screen, the sign above it, the black field under it, the corners
    s.cut("WINDSCREEN", s.by("front", SCREEN), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(SCREEN, .015))())
    s.cut("WINDSCREEN EDGE", seen([(.108, 1.150), (9, 1.150), (9, 2.603), (.108, 2.603)]), "frit", gap=.004, r=.0015, depth=.008)
    s.cut("SIGN GLASS", s.by("front", SIGN), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(SIGN, .010))())
    field = ahead(under(ARCH))
    s.cut("SIGN GLASS EDGE", both(field, seen([(.108, 2.603), (9, 2.603), (9, 9), (.108, 9)])), "frit", gap=.004, r=.0015, depth=.008)
    face = ahead(under(DIP))
    s.cut("CORNER GLASS", Cut(lambda off=0.0: (field(off) ^ seen([(-1, -1), (.108, -1), (.108, 9), (-1, 9)])(off)) - face(-off)), "gloss", gap=.007, r=.0025, depth=.012)
    s.cut("FRONT FIELD", Cut(lambda off=0.0: (fore(off) ^ seen([(-1, -1), (9, -1), (9, 1.150), (-1, 1.150)])(off)) - face(-off)), "gloss", gap=.007, r=.003, depth=.014)
    # ---- the lamps
    lamp = s.wrap(LAMP, LAMP_SIDE)
    s.cut("HEAD LAMP COVER", lamp, "clear", gap=.007, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", lamp, .125, "bezel", "bezel", (-1, -.30, 0), .88, cut=False)
    if near:
        room, eyes = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004)), cutter(EYES, FRONT, 0, 1.3)(0)
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .026, .045)
    # ---- bumper and face: its middle is raised, dark and set back
    s.cut("BUMPER VALANCE", ahead(rounded([(-.77, -1), (.77, -1), (.77, .20), (.69, .334), (-.69, .334), (-.77, .20)], [0, 0, .05, .06, .06, .05], 5)), "bumper_black", gap=.004, r=.006, depth=.03, lift=-.022)
    s.sunk("BUMPER MOUTH", s.by("front", MOUTH), .070, "black", "dark", gap=.003, r=.010)
    s.sunk("FOG LAMP BOWL", Cut(cutter(FOG, FRONT, -.6, 2.0), True), .035, "black", "black", gap=.002, r=.006)
    low = ahead(under(BREAST))
    mid = ahead([(-.80, -1), (.80, -1), (.905, .60), (.905, .80), (-.905, .80), (-.905, .60)])
    s.cut("BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.004)
    s.cut("BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.004)
    if v.bumper == "strips":
        rubber(s, [(.16, .5655), (.45, .5675), (.80, .5705), (1.05, .576), (1.235, .582)])
    e.flap(s, "front_flap", "FRONT PANEL", both(face, ahead(HATCH)), Hinge((float(s.front_x(0, .985)) - .004, 0.0, .985), "y", 82.0), gap=.006, r=.004, depth=.022, lift=.002)
    s.cut("FRONT PANEL", face, "body", gap=.006, r=.004, depth=.022, lift=.002)
    s.rest("ROOF FRONT PANEL")
    dressed(e, s, v)
    e.lining(s, 1.10, v.skirt + .10)
    out.append(shelf(s, 1.205, "DASH", 1.17, .02))
    out += under_floor(v)
    # ---- the step down behind it to the roof between the painted edges
    t, r = v.roof_z + v.fairing, 1.050
    q = float(shoulder(v.half, t, inner=r)[-1, 1]) - .002
    out.append(part("ROOF FRONT BACK", "body", np.array([(.004, r, v.roof_z - .03), (.004, -r, v.roof_z - .03), (.004, -r, q), (.004, 0, t), (.004, r, q)]), np.array([[0, 2, 1], [0, 3, 2], [0, 4, 3]]), 20))
    e.meet(v.half, t, "ROOF FRONT PANEL")
    e.calm(f, ("WINDSCREEN", "WINDSCREEN EDGE", "FRONT FIELD"), 1.26, 2.54, top=2.70)
    e.calm(f, ("SIGN GLASS", "SIGN GLASS EDGE"), 2.66, 2.88, top=2.93)
    return e.finish(BUDGET["front"], shares={"front_flap": v.open_front})


def rubber(s, line):
    """A strip of rubber along a bumper, left and right."""
    s.strip("BUMPER STRIP", "black", line, [(-.004, -.021), (.010, -.019), (.016, -.010), (.016, .010), (.010, .019), (-.004, .021)], "pair", lift=.004)


def dressed(e, s, v):
    """Lamps, sign, wipers, plate, badge, what else sits on the front."""
    out, near, L, lamps = e.out, e.near, [], []
    eyes(e, s, L, lamps, (("dipped.L", "dipped", .955, .046, .062), ("main.L", "main", .820, .046, .050)), .830)

    def ribbon(*q, **kw):
        light(e, s, L, lamps, *q, **kw)
    # our own light, as on the vans: a line under the upper edge that drops at its outer end, three short strokes under it
    ribbon("drl.L", "daytime", through([(.715, .918), (.80, .929), (.95, .940), (1.075, .948), (1.105, .938), (1.113, .905), (1.106, .765)], .02), .011, .008, "white_lamp")
    for k, y in enumerate((.810, .910, 1.010)):
        ribbon(f"position_{k}.L", "front_position", [(y, .738 + .001 * k), (y + .034, .738 + .001 * k), (y + .069, .739 + .001 * k)], .010, .010, "white_lamp", tag="POSITION LAMP")
    ribbon("turn_front.L", "indicator", through([(.690, .716), (.80, .717), (.95, .718), (1.09, .722)], .03), .010, .010, "lens_amber", "left", "INDICATOR")
    # fog lamps in the bumper's corners, white marker lamps over the sign
    c = behind(s, 1.030, .455, .030)
    L += bowl("FOG LAMP", "fog.L", c, .040, .034, 1, True)
    lamps.append(round_lamp("fog.L", "front_fog", c, .040))
    P, N = s.line([(.84, 3.125)], "front")
    p = tagged(dress(s.S, "OUTLINE LAMP", "white_lamp", P[0] + N[0] * .012, N[0], (.085, .030, .020), .008), "outline_front.L", "face")
    L.append(p), lamps.append(lamp_over("outline_front.L", "outline_front", [p], (1, 0, 0)))
    e.pair(L, lamps)
    # the sign: a dark board behind its pane, lamps on it
    a, b = s.line([(0, 2.675), (0, 2.930)], "front")[0]
    up = (b - a) / np.linalg.norm(b - a)
    n = np.array([up[2], 0, -up[0]])
    m = (a + b) / 2 - n * .060
    M = np.stack([n, [0, 1.0, 0], up], 1)
    out.append(rbox("DESTINATION SIGN", "dark", (.03, 1.64, .29), (-.017, 0, 0), .004, 0).moved(M, m))
    # plate, badge, mouth
    x = float(s.front_x(0, .43)) - .012
    out.append(rbox("PLATE PANEL", "bumper_black", (.05, .60, .15), (x - .028, 0, .428), .006, 1))
    out.extend(number_plate(np.array([x, 0, .428]), np.array([1.0, 0, 0])))
    s.across("MOUTH SLAT", "black", MOUTH, (.375, .425, .475), [(-.030, -.008), (0, -.010), (.004, -.003), (.002, .007), (-.030, .004)], .020)
    P, N = s.line([(0, .885)], "front")
    out.extend(on("front_flap", fr_badge(P[0] + N[0] * .008, N[0], .105, e.close)))
    if not near:
        return
    wipers(e, s)
    # what may come in here: two small signs low in the screen, on the doors' side
    for k, what in enumerate(("chair", "pram")):
        P, N = s.line([(-1.045 + .155 * k, 2.44), (-1.045 + .155 * k, 2.50)], "front")
        out.extend(sticker(what, P[0] + N[0] * .0015, N[0], .135, (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])))
    # a camera that looks at the road, at the top of the screen; a sun blind behind the glass on the driver's side
    P, N = s.line([(0, 2.545)], "front")
    out.append(dress(s.S, "CAMERA BOX", "black", P[0] - N[0] * .050, N[0], (.16, .10, .06), .012))
    P, N = s.line([(y, z) for z in (2.565, 2.20) for y in (1.06, .10)], "front")
    q = P - [.075, 0, 0]
    out.append(part("SUN BLIND", "cloth", q[[0, 1, 3, 2]], np.array([[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]]), 20))
    out.append(tube("SUN BLIND ROD", "alu", [q[2], q[3]], .008, 8))


def behind(s, y, z, back):
    """A point ``back`` metres behind the front at (y, z)."""
    return s.line([(y, z)], "front")[0][0] - [back, 0, 0]


def eyes(e, s, L, lamps, rows, z, half=.066):
    """Round lamps in their black masks: ``rows`` = (name, kind, y, radius, metres behind the cover)."""
    for nm, kind, y, r, back in rows:
        c = behind(s, y, z, back)
        L += bowl("HEAD LAMP", nm, c, r, .8 * r, 1, True)
        lamps.append(round_lamp(nm, kind, c, r))
        if e.near:
            n = 32 if e.close else 18
            M = m3.CrossSection([rect(y - half, z - half, y + half, z + half, .02, 3)]) - cross(circle(y, z, r + .003, n))
            L.append(solid("HEAD LAMP MASK", "bezel", prism(M, FRONT, c[0] - .012, c[0] + .010), 40))
            M = cross(circle(y, z, r + .009, n)) - cross(circle(y, z, r + .002, n))
            L.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, c[0] - .012, c[0] + .016), 40))


def light(e, s, L, lamps, nm, kind, yz, high, back, mat, fn="", tag="DAY LIGHT"):
    """A flat guide of light let into the trim (as the vans have it)."""
    P, N = s.line(yz if e.near else yz[::max(1, len(yz) - 1)], "front")
    b = high / 2 if e.near else max(high / 2, .012)
    g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if e.near else "face")
    L.append(g), lamps.append(lamp_over(nm, kind, [g], function=fn))


def on(node, parts):
    """Parts that go with what opens."""
    for p in parts:
        p.node = node
    return parts


def under_floor(v):
    """The front is closed from below: no daylight falls through it onto the road."""
    z, m, L = v.skirt + .14, v.length * .45, v.length - .17
    return [flat("FRONT FLOOR", "dark", [(-.02, w, z), (-.02, -w, z), (m, -w, z), (m, w, z)] if k == 0 else [(m, w, z), (m, -w, z), (L, -.80, z), (L, .80, z)]) for k, w in ((0, 1.21), (1, 1.21))]


def shelf(s, z, name, wide, x0):
    """The dark ledge behind a pane, from side to side: its front follows the glass."""
    y = np.linspace(-wide, wide, 15 if s.near else 5)
    P, _n = s.line(np.stack([y, np.full(len(y), z)], 1), "front")
    e_, y = P[:, 0] - .055, y if len(P) == len(y) else P[:, 1]            # (a line may slip through between two triangles)
    M = m3.CrossSection([np.concatenate([np.stack([e_, y], 1), [(x0, wide), (x0, -wide)]])])
    return solid(name, "dark", prism(M, TOP_VIEW, z - .16, z), 40)


def wipers(e, s, rows=(((.905, 1.105), .860, -.060, 1.272), ((-.560, 1.080), -.100, -1.020, 1.272))):
    """Two long wipers at rest: feet low in the black field, blades along the screen's lower edge. ``rows`` = (its foot, the blade from y to y, its height)."""
    for foot, a, b, z in rows:
        y = np.linspace(a, b, 23)
        P, N = s.line(np.stack([y, z + .010 * np.sin(np.linspace(0, math.pi, 23))], 1), "front")
        e.out.append(bar("WIPER BLADE", "black", P + N * .004, [(-.002, -.0015), (-.002, .0015), (.010, .003), (.012, .009), (.020, .007), (.022, -.004), (.012, -.009), (.010, -.003)], N))
        F, M = s.line([foot], "front")
        F, M = F[0], M[0]
        k = 11
        c = P[k] + N[k] * .038
        e.out += [revolve("WIPER FOOT", "black", [(0, .050), (.016, .049), (.023, .040), (.025, .004), (.036, 0)], 20, "z").moved(frame(M), F),
                  bar("WIPER ARM", "black", through([F + M * .044, F + M * .052 + (c - F) * .12, F + (c - F) * .55 + M * .050, c], .05), [(-.005, -.014), (.004, -.011), (.006, 0), (.004, .011), (-.005, .014)], M),
                  bar("WIPER ARM", "black", [P[k - 3] + N[k - 3] * .024, c - N[k] * .002, P[k + 3] + N[k + 3] * .024], [(-.004, -.008), (.004, -.006), (.004, .006), (-.004, .008)], N[k])]


def frame(n):
    """Axes with z along ``n``."""
    n = np.asarray(n, float)
    u = np.cross([0, 0, 1.0], n)
    u = u / np.linalg.norm(u)
    return np.stack([np.cross(u, n), u, n], 1)


# --------------------------------------------------------------------------------------------- the rear, drawn as a front
BACK = .40
STERN = [(.16, .300, .05, .02), (.070, .312, .08, .02), (.018, .385, .09, .02), (.004, .52, .09), (0, .66, .09), (.004, .82, .085), (.014, 1.20, .08), (.026, 1.60, .08), (.046, 2.40, .08), (.062, 2.86, .09),
         (.088, 2.99, .13, .03), (.150, 3.09, .19, .035), (.255, 3.172, .27, .04), (.42, 3.20, .30, .04), (.50, 3.20, .30, .04)]
BLUNT = [(0, 0), (.60, .006), (1.0, .022), (1.15, .034), (1.275, .050)]
PANEL = rounded([(-1.105, 1.375), (1.105, 1.375), (1.135, 1.60), (1.120, 2.70), (1.060, 2.925), (-1.060, 2.925), (-1.120, 2.70), (-1.135, 1.60)], [.05, .05, .2, .3, .10, .10, .3, .2], 6)
WINDOW = rounded([(-1.025, 1.850), (1.025, 1.850), (1.010, 2.462), (-1.010, 2.462)], .070, 7)
FLAP = rounded([(-.925, .742), (.925, .742), (1.010, 1.345), (-1.010, 1.345)], .03, 4)
GRILLE = rounded([(-.56, 1.120), (.56, 1.120), (.60, 1.270), (-.60, 1.270)], .025, 4)
TAIL = rounded([(1.020, .696), (1.100, 1.352), (1.135, 1.380), (1.60, 1.392), (1.60, .692)], [.02, .05, .05, 0, 0], 5)
TAIL_SIDE = rounded([(1.0, 1.390), (.150, 1.372), (.120, 1.335), (.262, 1.180), (.285, .740), (.300, .700), (1.0, .690)], [0, .03, .03, .08, .03, .02, 0], 4)
SEAT = rounded([(-.78, .352), (.78, .352), (.62, .600), (-.62, .600)], [.03, .03, .05, .05], 4)


def rear(v):
    e = End(v)
    f = form(STERN, BACK, BLUNT, BLUNT, v)
    s = e.sheet(f, Pressed().crease([(-1.0, .992), (0, .985), (1.0, .992)], .008, .04, "front", ends=.16))
    near, out = e.near, e.out
    s.cut("REAR GLASS", s.by("front", WINDOW), "pane", gap=0, lip=False)
    s.holes.append(s.by("front", grown(WINDOW, .012))())
    s.cut("REAR GLASS EDGE", s.by("front", PANEL), "frit", gap=.010, r=.002, depth=.010)
    lamp = s.wrap(TAIL, TAIL_SIDE)
    tail_lamps(e, s, lamp)
    grille = s.by("front", GRILLE)
    on("motor_cover", s.sunk("REAR GRILLE", grille, .045, "black", "dark", gap=.004, r=.005))
    s.sunk("PLATE BOWL", s.by("front", SEAT), .040, "bumper_black", "bumper_black", gap=.003, r=.010)
    top = 1.352
    e.flap(s, "motor_cover", "ENGINE COVER PANEL", s.by("front", FLAP), Hinge((float(s.front_x(0, top)) + .004, 0.0, top), "y", 98.0), holes=grille, gap=.008, r=.005, depth=.024, lift=.002)
    low = ahead([(-3, -1), (3, -1), (3, .685), (-3, .685)])
    s.cut("REAR VALANCE", ahead(rounded([(-.87, -1), (.87, -1), (.87, .20), (.77, .338), (-.77, .338), (-.87, .20)], [0, 0, .05, .06, .06, .05], 5)), "bumper_black", gap=.004, r=.006, depth=.03, lift=-.022)
    mid = ahead([(-.90, -1), (.90, -1), (.90, .80), (-.90, .80)])
    if v.bumper == "strips":
        rubber(s, [(.835, .575), (1.05, .575), (1.235, .575)])
    s.cut("REAR BUMPER", both(low, mid), skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    s.cut("REAR BUMPER CORNER", low, skirt_mat(v), gap=.006, r=.005, depth=.026, lift=.006)
    edge = seen([(-1, 1.32), (.135, 1.32), (.135, 2.84), (-1, 2.84)])
    s.cut("CORNER GLASS", edge, "gloss", gap=.007, r=.0025, depth=.012)
    s.rest("ROOF REAR PANEL")
    # ---- things on it
    L, lamps = [], []
    for nm, kind, mat, y, z, fn in (("stop_high_2.L", "stop", "lens_red", 1.02, 2.800, ""), ("turn_high.L", "indicator", "lens_amber", 1.02, 2.715, "left")):
        P, N = s.line([(y, z)], "front")
        r = .036
        q = [tagged(revolve("REAR LAMP HIGH", mat, [(0, .010), (.6 * r, .009), (.92 * r, .005), (r, 0)], 24 if e.close else 12, "x").moved(lying(N[0]), P[0] + N[0] * .001), nm, "face")]
        L += q
        lamps.append(lamp_over(nm, kind, q, (1, 0, 0), function=fn))
    P, N = s.line([(1.02, .470)], "front")
    q = tagged(dress(s.S, "REFLECTOR", "lens_red", P[0] + N[0] * .012, N[0], (.105, .034, .008), .003), "reflector.L", "face")
    L.append(q), lamps.append(lamp_over("reflector.L", "reflector_red", [q], (1, 0, 0)))
    P, N = s.line([(.92, 3.030)], "front")
    q = tagged(dress(s.S, "OUTLINE LAMP", "lens_red", P[0] + N[0] * .010, N[0], (.085, .030, .020), .008), "outline_rear.L", "face")
    L.append(q), lamps.append(lamp_over("outline_rear.L", "outline_rear", [q], (1, 0, 0)))
    e.pair(L, lamps)
    P, N = s.line([(0, 2.880)], "front")
    q = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .004, N[0], (.42, .026, .010), .003), "stop_high", "face")
    out.append(q), e.lamps.append(lamp_over("stop_high", "stop", [q], (1, 0, 0)))
    x = float(s.front_x(0, .49)) - .032
    out.extend(number_plate(np.array([x, 0, .490]), np.array([1.0, 0, 0])))
    for k in (1, -1):
        q, a = lamp_box("PLATE LAMP", "plate.L" if k > 0 else "plate.R", "plate", (.014, .06, .006), (x + .018, k * .13, .582), (-.36, 0, -.93), .002, "white_lamp")
        out.append(q), e.lamps.append(a)
    n = len(out)
    s.across("REAR GRILLE SLAT", "black", GRILLE, (1.145, 1.170, 1.195, 1.220, 1.245), [(-.030, -.004), (0, -.013), (.003, -.010), (-.026, .003)], .006)
    P, N = s.line([(0, 1.035)], "front")
    out.extend(fr_badge(P[0] + N[0] * .008, N[0], .100, e.close))
    on("motor_cover", out[n:])
    if near:
        for y in (-.70, .70):                                                                    # the flap's locks, its hinges above
            P, N = s.line([(y, .825), (y, 1.352)], "front")
            out.append(on("motor_cover", [revolve("FLAP LOCK", "black", [(0, .003), (.014, .003), (.017, 0), (.017, -.01)], 20, "x").moved(lying(N[0]), P[0] + N[0] * .002)])[0])
            out.append(dress(s.S, "FLAP HINGE", "black", P[1] + N[1] * .005, N[1], (.10, .028, .014), .005))
        P, N = s.line([(0, 2.955)], "front")
        out.append(dress(s.S, "REAR CAMERA", "black", P[0] + N[0] * .024, N[0], (.11, .055, .060), .014))
        P, N = s.line([(y, 1.835) for y in np.linspace(-.93, .93, 5)], "front")
        e.lining(s, 1.60, v.skirt + .10)
        w = 2 * v.half - .14                                                                     # inside: a wall before the motor, a ledge over it, the wall up to the window
        out += [rbox("REAR WALL", "interior", (.03, w, .70), (-.245, 0, 1.03), 0, 0), rbox("REAR WALL", "interior", (BACK - .13 + .26, w, .03), ((BACK - .13 - .26) / 2, 0, 1.375), 0, 0),
                rbox("REAR WALL", "interior", (.03, w, .43), (BACK - .13, 0, 1.590), 0, 0)]
        out.append(shelf(s, 1.825, "REAR SHELF", v.half - .10, 0.0))
    else:
        e.lining(s, 1.60, v.skirt + .10)
    t, r = v.roof_z + v.fairing, 1.050
    q = float(shoulder(v.half, t, inner=r)[-1, 1]) - .002
    out.append(part("ROOF REAR BACK", "body", np.array([(.004, r, v.roof_z - .03), (.004, -r, v.roof_z - .03), (.004, -r, q), (.004, 0, t), (.004, r, q)]), np.array([[0, 2, 1], [0, 3, 2], [0, 4, 3]]), 20))
    e.meet(v.half, t, "ROOF REAR PANEL")
    e.calm(f, ("REAR GLASS", "REAR GLASS EDGE"), 1.45, 2.80, 1.02)
    return e.finish((BUDGET["rear"][0], 7000, BUDGET["rear"][2]), True, {"motor_cover": v.open_motor})      # (an articulated one is near its 60,000 at Normal; a coach has room)


def lying(n):
    """What ``revolve(…, "x")`` draws, looking along ``n``."""
    n = np.asarray(n, float)
    u = np.cross([0, 0, 1.0], n)
    u = u / np.linalg.norm(u)
    return np.stack([n, u, np.cross(n, u)], 1)


ROWS = ((.698, .776, "reversing", "reversing", "lens_white"), (.779, .862, "turn_rear", "indicator", "lens_white"), (.865, 1.196, "tail", "tail", "lens_red"), (1.199, 1.392, "stop", "stop", "lens_red"))


def tail_lamps(e, s, c, rows=ROWS, fog=(-.60, .660)):
    """An upright lamp round each rear corner: four chambers behind one cover. Its light is our own: a bent line with three strokes in it."""
    lens = []
    for z0, z1, nm, kind, mat in rows:
        n = {"tail": 6, "stop": 3}.get(nm, 1) if e.close else 1                                    # chambers, a dark line between them
        q = np.linspace(z0, z1, n + 1)
        slabs = m3.Manifold.batch_boolean([cutter(rect(-1, u + .0015, 2, w - .0015, 0, 1), SIDE, -1.7, 1.7)(0) for u, w in zip(q, q[1:])], m3.OpType.Add)
        band, a = slabs, grown_cut(c, -.011)
        p = s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0, a=a, b=band: a.one(min(off, 0)) ^ b, True), mat, gap=0, r=.0015, depth=.006, lift=.004)
        p.name = "TAIL LAMP LENS"
        lens.append((p, nm, kind, z0, z1))
    if e.near:
        s.cut("TAIL LAMP FRAME", c, "gloss", gap=.007, r=.002, depth=.014)
    s.sunk("TAIL LAMP BOWL", grown_cut(c, -.008), .060, "bezel", "bezel", (-1, -.55, 0), .90, cut=False)
    lamps = []
    for p, nm, kind, z0, z1 in lens:
        e.out.remove(p)
        glow = []
        if e.near:
            m = (z0 + z1) / 2
            P, N = s.line([(1.12, m)], "front")
            n = np.array([1.0, .45, 0]) / math.hypot(1, .45)
            glow.append(tagged(dress(s.S, "TAIL LAMP REFLECTOR", "reflector", P[0] - n * .036, n, (.085, (z1 - z0) * .74, .012), .010), nm + ".L", "reflector"))
            if nm == "tail":
                q = s.line(through([(1.092, z0 + .022), (1.116, z1 - .030), (1.180, z1 - .024)], .012), "front")
                glow.append(tagged(tube("TAIL LAMP GUIDE", "white_lamp", q[0] - q[1] * .012, .0065, 8), nm + ".L", "source"))
                for k in range(3):
                    q = s.line([(1.125, z0 + .045 + .055 * k), (1.175, z0 + .047 + .055 * k)], "front")
                    glow.append(tagged(tube("TAIL LAMP GUIDE", "white_lamp", q[0] - q[1] * .012, .0050, 8), nm + ".L", "source"))
        for q, k, fn in zip(halves(p), "LR", ("left", "right")):
            mine = [tagged(q, f"{nm}.{k}", "lens" if e.near else "face")] + (glow if k == "L" else [tagged(g.mirrored(), f"{nm}.R") for g in glow])
            e.out += mine
            lamps.append(lamp_over(f"{nm}.{k}", kind, mine[:1], (1, 0, 0), **({"function": fn} if kind == "indicator" else {})))
    # one rear fog lamp, on the side of the middle of the road, in the bumper
    P, N = s.line([fog], "front")
    q = tagged(dress(s.S, "REAR FOG LAMP", "lens_red", P[0] + N[0] * .008, N[0], (.105, .034, .010), .004), "rear_fog", "face")
    e.out.append(q), lamps.append(lamp_over("rear_fog", "rear_fog", [q], (1, 0, 0)))
    e.lamps += lamps


ASKS = ("length", "half", "skirt", "roof_z", "fairing", "bumper")
# where the lamps of the signs lie: (the middle, where it looks, up), metres wide, from lamp to lamp; the bus's number in paint: …, metres high
SIGN_AT = (((.2709, 0.0, 2.7912), (.9809, 0.0, .1945), (-.1945, 0.0, .9809)), 1.56, .0126)
LINE_AT = (((-.3431, -.62, 2.6801), (-.9995, 0.0, .0327), (.0327, 0.0, .9995)), .46, .0125)
NUMBER_AT = (((.3626, -.98, 1.111), (.9844, -.1696, .0476), (-.0483, 0.0, .9988)), .042)
REAR_NUMBER_AT = (((-.3634, -.75, 1.62), (-.9990, -.0364, .0269), (.0269, 0.0, .9996)), .09)
MOTOR = Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", lambda v: [(-.350, .220, -.96, .96, .720, 1.345)])
FLAP_ROOM = Opens("front", {"front_flap": "Front flap"}, "front_room", lambda v: [(.130, .400, -.600, .600, .690, .962)])
MODULES = (Front("city", "Curved screen", front, asks=(*ASKS, "open_front"), fits=("city",), not_for=("double",), deep=DEEP, weight=6, arm=(.240, 1.115, 2.755), opens=(FLAP_ROOM,), moving=FLAP_ROOM.nodes, sign=SIGN_AT, number=NUMBER_AT),
           Rear("city", "With a rear window", rear, asks=(*ASKS, "open_motor"), fits=("city",), not_for=("double",), deep=BACK, gives=("rear_window",), weight=6, opens=(MOTOR,), moving=MOTOR.nodes, sign=LINE_AT, number=REAR_NUMBER_AT))
