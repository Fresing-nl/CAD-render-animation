"""A pickup of today for work (task 0836e2): a single cab on the wheelbase of 3.27 m, a bed of 2.33 m, tool box, headboard, steel wheels, bare black bumpers."""
from __future__ import annotations

from ..pickup_kit import *            # noqa: F401,F403
from ..pickup_kit import Body, Feet, Make, Pressed, full, opening, screen, swept
from ..spec import Design, Size

FEET = Feet(.354, .215, .2032, .800, 3.27, "steel", False, (False, True))
AF, AR = opening(0, .35, .432, .840, 2.15), opening(-3.27, .35, .432, .850, 2.15)
SPLIT, TAIL = -1.935, -4.36


def cab():
    out = [(.60, .335, .03), (.77, .350, .04), (.858, .42, .035), (.872, .56, .035), (.874, .80, .035), (.866, .985, .035), (.846, 1.055, .04), (.785, 1.098, .05), (.60, 1.135, .06), (.30, 1.185, .06), (.0, 1.228, .06), (-.235, 1.256, .05, .008),
           (-.325, 1.268, .05, .008), (-.55, 1.402, .05), (-.80, 1.545, .05), (-1.00, 1.652, .05), (-1.12, 1.700, .06), (-1.32, 1.728, .07), (-1.55, 1.732, .07), (-1.76, 1.718, .06), (-1.862, 1.685, .045, .015), (-1.885, 1.61, .04), (-1.915, 1.30, .035),
           (SPLIT + .008, .95, .03), (SPLIT + .008, .52, .03, .015), (-1.86, .430, .03, .01), (-1.0, .425, .03), (-.4, .425, .03), (.3, .375, .03)]
    low = [(0, 0), (.4, .006), (.6, .022), (.74, .060), (.82, .110), (.89, .19), (1, .40)]
    foot = [(0, 0), (.3, .012), (.5, .045), (.65, .095), (.75, .150), (.85, .235), (1, .42)]
    head = [(0, 0), (.4, .035), (.6, .095), (.75, .180), (.9, .30)]
    half = [(.30, .850), (.45, .890), (.60, .905), (.80, .912), (1.0, .913), (1.10, .908), (1.22, .892), (1.29, .875), (1.35, .850), (1.52, .782), (1.65, .722), (1.74, .672)]
    return Body(out, [(1.02, low), (1.34, foot), (1.72, head)], half, crown=[(-1.9, .05), (-1.2, .05), (-.6, .02), (-.25, .02), (.1, .04), (.6, .05)])


def back():
    x = SPLIT - .010
    out = [(x, .53, .02, .006), (x, 1.0, .02), (x, 1.312, .030, .008), (-3.2, 1.318, .030, .02), (-4.31, 1.322, .030, .012), (TAIL + .008, 1.28, .035, .015), (TAIL, 1.0, .045), (TAIL + .008, .70, .045), (-4.31, .560, .03, .01), (-3.2, .540, .03)]
    half = [(.50, .870), (.70, .902), (.95, .913), (1.15, .911), (1.25, .902), (1.33, .886)]
    return Body(out, [(0, [(0, 0), (1, 0)])], half, crown=[(-3, .010)], over=1.05, tail=[(0, ((0, 0), (.6, .004), (.78, .014), (.87, .042), (1, .12)))], ahead=(9, 1))


SHOULDER = [(-4.4, 1.150), (-3.0, 1.150), (-1.6, 1.140), (-.6, 1.120), (.30, 1.080)]


def pressed(arches, x0, x1):
    p = Pressed()
    for o in arches:
        swept(p, o, .026, .12, 1.10)
    p.crease([q for q in SHOULDER if x0 - .9 < q[0] < x1 + .9], .012, .050, "side", .15)
    p.crease([(-4.3, .66), (-3.0, .66)] if x1 < -1 else [(-1.90, .66), (-.55, .66)], -.012, .055, "side", .10)
    if x1 > 0:
        p.crease([(.66, .52), (.20, .56), (-.18, .60)], -.012, .045, "roof")
    return p


SCREEN = screen((1.288, 1.282), (1.690, 1.672), .830, .690, (.03, .05))
CLEAR = screen((1.318, 1.312), (1.652, 1.638), .800, .664, (.03, .045))
DOOR = rounded([(-1.775, .475), (-.660, .475), (-.625, .75), (-.612, 1.215), (-.90, 1.462), (-1.08, 1.588), (-1.24, 1.650), (-1.715, 1.668), (-1.775, 1.60)], [.05, .09, .2, .06, .4, .4, .3, .05, .2], 5)
PANE = rounded([(-1.640, 1.262), (-.760, 1.252), (-.93, 1.405), (-1.12, 1.545), (-1.28, 1.604), (-1.615, 1.612), (-1.640, 1.55)], [.03, .025, .3, .3, .25, .04, .1], 5)
FRAME = rounded([(-1.672, 1.234), (-.705, 1.224), (-.905, 1.405), (-1.10, 1.562), (-1.27, 1.628), (-1.640, 1.636), (-1.672, 1.56)], [.03, .03, .3, .3, .25, .05, .1], 5)
LAMP = rounded([(.520, .820), (.520, 1.020), (1.3, 1.045), (1.3, .800)], [.015, .03, 0, 0], 4)
LAMP_SIDE = rounded([(1.3, 1.30), (.60, 1.050), (.545, 1.020), (.585, .840), (.64, .80), (1.3, .78)], [0, .03, .03, .04, .03, 0], 4)
BAND = sym([(0, .820), (.512, .820), (.512, 1.020), (0, 1.020)])
INTAKE = sym([(0, .440), (.50, .440), (.545, .485), (.500, .575), (0, .575)])


def make(sp, level="near", split=False):
    m = Make(level, split, FEET)
    s = m.sheet(cab(), pressed([AF], SPLIT, .9))
    m.arch(AF, 0)
    m.windscreen(SCREEN, CLEAR)
    m.side_glass([("DOOR GLASS", PANE)], FRAME, "black")
    s.pane("REAR GLASS", "back", screen((1.335, 1.335), (1.640, 1.628), .720, .640, (.04, .04)), band=.030, back=.006, gap=.006, deep=.5)
    # the face: one band of five slats between two upright lamps, a bare black bumper under it
    m.headlamp(LAMP, LAMP_SIDE, [(.735, .945, .050), (.610, .945, .050)], day=[([(.550, .848), (.62, .848), (.70, .848), (.78, .846)], .013)], turn=([(.826, .885), (.826, .94), (.826, .995)], .022))
    m.grille("GRILLE", BAND, bars=(.850, .885, .920, .955, .990), blade="black", depth=.08, back=.008)
    m.grille("INTAKE", INTAKE, bars=(.485, .530), blade="black", depth=.08)
    for a in (.70,):
        s.sunk("BUMPER VENT", s.by("pair", rounded([(a - .055, .495), (a + .055, .495), (a + .055, .585), (a - .055, .585)], .02, 4)), .04, "black", "black", gap=.002, r=.004)
    s.cut("BUMPER", full([(1.3, .20), (1.3, .775), (.62, .775), (.455, .66), (.42, .20)]), "bumper_black", gap=.005, r=.006, depth=.030, lift=.014)
    m.bonnet(-.235, 1.25, .80, [(-.40, .815), (.0, .815), (.45, .80), (.66, .775), (1.3, .74)], [(0, 1.036), (.55, 1.036), (.70, 1.055), (1.3, 1.10)], .85)
    m.scuttle(-.238, .80, 1.25)
    m.flap(-1.580, 1.120, mat="black")
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.006, r=.004, depth=.03)
    s.rest("BODY")
    m.belt([(x, np.interp(x, [-1.64, -.72], [1.240, 1.231])) for x in np.linspace(-1.62, -.74, 10)])
    m.badge(0, .920, .100)
    m.plate(.690, out=.024)
    m.mirror((-.800, -.640), (.945, 1.120), (1.235, 1.455), (-.705, 1.262), "black", 0, r=(.03, .04, .04, .03))
    m.wipers(1.306)
    m.cabin(.46, -.50, 1.135, (-.76, 1.120, .45), (-1.30,), 1.67, SPLIT + .06)
    m.below(.45, .88, True, tail=SPLIT, exhaust=0)
    m.aerial(-1.22, .45, False)
    skin = s
    s = m.sheet(back(), pressed([AR], TAIL, SPLIT))
    m.arch(AR, -3.27)
    m.taillamp([(.800, .960), (1.3, .960), (1.3, 1.270), (.800, 1.270)], [(-9, .960), (-4.225, .960), (-4.225, 1.270), (-9, 1.270)],
               [("turn_rear", "indicator", "lens_amber", [(.81, 1.196), (1.3, 1.196), (1.3, 1.262), (.81, 1.262)]), ("reversing", "reversing", "lens_white", [(.81, 1.132), (1.3, 1.132), (1.3, 1.190), (.81, 1.190)]),
                ("stop", "stop", "lens_red", [(.81, 1.050), (1.3, 1.050), (1.3, 1.126), (.81, 1.126)]), ("tail", "tail", "lens_red", [(.81, .968), (1.3, .968), (1.3, 1.044), (.81, 1.044)])])
    if m.near:
        s.sunk("TAILGATE HANDLE", s.by("back", rounded([(-.13, 1.185), (.13, 1.185), (.13, 1.255), (-.13, 1.255)], .012, 4)), .025, "black", "black", (1, 0, 0), .95, gap=.002, r=.004)
        s.sunk("TAILGATE PRESSING", s.by("back", rounded([(-.62, .80), (.62, .80), (.62, 1.06), (-.62, 1.06)], .03, 4)), .010, "body", "body", (1, 0, 0), .985, gap=.0, r=.004)
    s.panel("TAILGATE", "back", rounded([(-.785, .700), (.785, .700), (.785, 1.5), (-.785, 1.5)], [.02, .02, 0, 0], 4), gap=.007, r=.004, depth=.03)
    m.bed(SPLIT - .05, TAIL + .07, .800, 1.316, .790)
    s.rest("BED SIDE")
    m.badge(0, 1.125, .080, "back")
    m.bumper(TAIL - .100, .600, .895, .150, bend=.010, long=.30)
    m.out.append(rbox("REAR STEP", "black", (.12, .62, .012), (TAIL - .025, 0, .680), .004, 1))
    m.rear_plate(TAIL - .103, .600)
    m.high_stop(1.285)
    if m.near:
        load(m)
    return m.done(skin, [((SPLIT - TAIL, 1.80, .78), ((SPLIT + TAIL) / 2, 0, .93))])


def load(m):
    """The headboard that guards the rear window, and a tool box of tread plate across the bed."""
    out, x = m.out, SPLIT - .085
    out.append(tube("HEADBOARD", "black", [(x, -.74, 1.32), (x, -.70, 1.68), (x, -.64, 1.735), (x, .64, 1.735), (x, .70, 1.68), (x, .74, 1.32)], .022, 12))
    out += [tube("HEADBOARD", "black", [(x, -.73, z), (x, .73, z)], .014, 8) for z in (1.42, 1.64)]
    out += [tube("HEADBOARD", "black", [(x, y, 1.42), (x, y, 1.64)], .008, 6) for y in np.linspace(-.60, .60, 9)]
    m.v.pair([rbox("HEADBOARD FOOT", "black", (.16, .07, .012), (x - .03, .775, 1.332), .004, 1), tube("HEADBOARD", "black", [(x, .725, 1.50), (x - .16, .765, 1.335)], .013, 8)])
    a, b, z0, z1 = x - .06, x - .60, 1.10, 1.545
    c = (a + b) / 2
    out += [rbox("TOOL BOX", "alu", (a - b, 1.50, 1.335 - z0), (c, 0, (z0 + 1.335) / 2), .012, 2), rbox("TOOL BOX", "alu", (a - b, 1.70, z1 - .065 - 1.340), (c, 0, (1.340 + z1 - .065) / 2), .014, 2),
            rbox("TOOL BOX LID", "alu", (a - b + .03, 1.74, .055), (c, 0, z1 - .030), .012, 2), rbox("TOOL BOX SEAL", "black", (a - b - .01, 1.68, .012), (c, 0, z1 - .062), .003, 0)]
    m.v.pair([rbox("TOOL BOX LOCK", "black", (.016, .12, .075), (b - .008, .48, z1 - .085), .006, 1), rbox("TOOL BOX LOCK", "steel", (.022, .05, .035), (b - .014, .48, z1 - .085), .006, 1)])
    out += [rbox("TOOL BOX RIB", "alu", (a - b - .06, .030, .006), (c, y, z1 - .001), .002, 1) for y in np.linspace(-.72, .72, 7)]


DESIGN = Design("pickup_work", "Single cab, for work", "pickup", lambda sp: Size(TAIL - .105, .890, 1.89, 1.77), make, offered=False, colour="RAL 9010", only={"bed": ("box",)},
                about="A pickup of today with two seats, a long bed, a tool box and steel wheels.")
