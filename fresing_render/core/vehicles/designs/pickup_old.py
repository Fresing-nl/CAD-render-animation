"""A small square pickup of around 1990 (task 0836e2): single cab, 4.72 m long, wheelbase 2.85 m, square lamps with amber corners, a bed with rope hooks."""
from __future__ import annotations

from ..pickup_kit import *            # noqa: F401,F403
from ..pickup_kit import Body, Feet, Make, Pressed, full, opening, screen, swept
from ..spec import Design, Size

FEET = Feet(.322, .188, .1778, .690, 2.85, "steel_old", False, (False, True))
AF, AR = opening(0, .33, .398, .735, 2.35, lean=-.01), opening(-2.85, .33, .385, .735, 2.2)
SPLIT, TAIL = -1.665, -3.945


def cab():
    out = [(.52, .310, .02), (.640, .335, .025), (.672, .45, .02), (.676, .60, .02), (.668, .800, .02), (.655, .842, .020), (.600, .868, .03), (.35, .905, .04), (.0, .950, .04), (-.260, .980, .035, .008),
           (-.345, .990, .03, .008), (-.52, 1.145, .03), (-.70, 1.308, .03), (-.860, 1.452, .035), (-.930, 1.501, .04), (-1.06, 1.529, .05), (-1.25, 1.542, .05), (-1.42, 1.534, .045), (-1.505, 1.507, .035, .012), (-1.545, 1.399, .03), (-1.605, 1.034, .025),
           (-1.640, .985, .02, .01), (SPLIT + .008, .90, .02), (SPLIT + .008, .44, .02, .012), (-1.60, .365, .02, .01), (-.9, .360, .02), (-.36, .360, .02), (.3, .335, .02)]
    low = [(0, 0), (.4, .008), (.6, .022), (.70, .040), (.76, .070), (.80, .115), (.9, .30)]
    foot = [(0, 0), (.3, .006), (.5, .022), (.65, .055), (.75, .105), (.85, .19)]
    head = [(0, 0), (.4, .016), (.6, .050), (.7, .085), (.8, .15)]
    half = [(.30, .775), (.40, .800), (.55, .812), (.72, .820), (.86, .820), (.93, .812), (.985, .796), (1.034, .775), (1.222, .720), (1.399, .668), (1.542, .620)]
    return Body(out, [(.80, low), (1.06, foot), (1.53, head)], half, ((0, .011),), crown=[(-1.6, .06), (-1.0, .06), (-.5, .02), (-.25, .02), (.1, .03), (.6, .03)], over=.72, belt=.98)


def back():
    x = SPLIT - .010
    out = [(x, .46, .015, .006), (x, .80, .015), (x, 1.012, .020, .008), (-2.8, 1.012, .020), (TAIL + .012, 1.012, .020, .010), (TAIL, .97, .02), (TAIL, .75, .02), (TAIL, .58, .02), (TAIL + .03, .475, .02, .01), (-3.0, .455, .02)]
    half = [(.44, .800), (.55, .815), (.72, .823), (.90, .823), (.98, .823), (1.02, .823)]
    return Body(out, [(0, [(0, 0), (1, 0)])], half, ((0, .011),), crown=[(-3, 0)], over=.95, tail=[(0, ((0, 0), (.70, .002), (.78, .012), (1, .20)))], ahead=(9, 1))


def pressed(arches, x0, x1):
    p = Pressed()
    for o in arches:
        swept(p, o, .016, .045, .90)
    p.crease([(-1.9, .835), (.75, .815)] if x1 > 0 else [(-4.1, .835), (-1.5, .835)], .010, .030, "side", .02)
    p.crease([(-1.9, .620), (.75, .612)] if x1 > 0 else [(-4.1, .620), (-1.5, .620)], -.010, .026, "side", .02)
    if x1 > 0:
        p.crease([(.60, .47), (.20, .49), (-.20, .51)], -.008, .030, "roof")
    return p


SCREEN = screen((1.012, 1.005), (1.487, 1.474), .748, .634, (.025, .035))
CLEAR = screen((1.028, 1.021), (1.472, 1.459), .734, .622, (.02, .03))
DOOR = rounded([(-1.375, .420), (-.470, .420), (-.420, .62), (-.420, .965), (-.60, 1.142), (-.79, 1.321), (-.900, 1.421), (-.99, 1.456), (-1.335, 1.465), (-1.375, 1.421)], [.04, .05, .1, .03, .2, .2, .08, .1, .04, .05], 5)
PANE = rounded([(-1.300, 1.014), (-.635, 1.008), (-.80, 1.167), (-.945, 1.333), (-1.02, 1.401), (-1.285, 1.408), (-1.300, 1.366)], [.03, .02, .2, .1, .06, .04, .03], 5)
FRAME = rounded([(-1.318, .994), (-.590, .988), (-.785, 1.176), (-.932, 1.348), (-1.012, 1.421), (-1.300, 1.428), (-1.318, 1.377)], [.03, .02, .2, .1, .06, .05, .03], 5)
CORNER = rounded([(-1.500, 1.034), (-1.420, 1.025), (-1.420, 1.405), (-1.455, 1.405)], [.02, .015, .02, .02], 3)
LAMP = rounded([(.455, .668), (.455, .800), (.700, .800), (.700, .668)], .012, 3)
GRILLE = sym([(0, .652), (.440, .652), (.440, .812), (0, .812)])


def make(sp, level="near", split=False):
    m = Make(level, split, FEET)
    s = m.sheet(cab(), pressed([AF], SPLIT, .7))
    m.arch(AF, 0)
    s.pane("WINDSCREEN", "front", SCREEN, inner=CLEAR, back=.004, gap=.005, deep=2.2, edge="rubber")
    m.side_glass([("DOOR GLASS", PANE)], FRAME, "black")
    s.pane("CORNER GLASS", "side", CORNER, band=.008, back=.005, gap=.004, deep=.40, edge="rubber")
    s.pane("REAR GLASS", "back", screen((1.062, 1.062), (1.434, 1.428), .600, .560, (.05, .05)), band=.018, back=.005, gap=.005, deep=.6, edge="rubber")
    # the face: square lamps, amber corners, a black grille of thin slats
    far = [(1.3, .4), (1.3, 1.0), (-.2, 1.0), (-.2, .4)]
    m.lens("turn_front", "indicator", "lens_amber", [(.708, .668), (1.3, .668), (1.3, .800), (.708, .800)], [(1.3, .5), (1.3, .9), (.485, .9), (.485, .800), (.500, .668), (.500, .5)])
    m.headlamp(LAMP, far, [(.578, .734, .060)], trim="reflector", depth=.08, way=(-1, 0, 0))
    m.grille("GRILLE", GRILLE, bars=(.676, .706, .736, .766, .796), blade="black", depth=.07, back=.004, cooler=True, section=[(-.030, -.004), (0, -.005), (.002, 0), (0, .005), (-.030, .004)])
    if m.near:
        s.sunk("INTAKE", s.by("front", sym([(0, .365), (.40, .365), (.40, .410), (0, .410)])), .05, "black", "dark", gap=.002, r=.003)
    s.cut("VALANCE", full([(1.3, .20), (1.3, .640), (.44, .640), (.44, .20)]), "body", gap=.004, r=.003, depth=.02)
    m.bonnet(-.262, .98, .74, [(-.34, .752), (.2, .748), (.60, .742), (1.3, .742)], [(0, .826), (1.3, .826)], .72, .003)
    m.scuttle(-.262, .72, .98)
    m.flap(-1.270, .895, w=.15, h=.026, mat="black")
    s.panel("FRONT DOOR", "side", DOOR, deep=.42, gap=.006, r=.003, depth=.03)
    s.rest("BODY")
    m.badge(0, .736, .085)
    # rain gutters over the doors
    if m.near:
        q = [(-1.50, 1.023), (-1.440, 1.452), (-1.36, 1.489), (-1.0, 1.483), (-.90, 1.445), (-.78, 1.335), (-.60, 1.161), (-.44, 1.007)]
        s.strip("RAIN GUTTER", "body", through(q[1:], .05), [(-.006, -.007), (.010, -.007), (.012, -.002), (.010, .005), (-.006, .006)], "side")
        m.v.pair([rbox("SIDE INDICATOR", "lens_amber", (.055, .012, .030), (.445, .826, .735), .004, 1)])
    m.bumper(.735, .520, .820, .165, bend=.050, long=.24, thick=.10, corner=.07, inner=.05, front=True)
    if m.near:
        m.v.pair([rbox("BUMPER STRIP", "gloss", (.006, .34, .012), (.728, .30, .575), .002, 1)])
    m.out += number_plate(np.array([.738, 0, .490]), np.array([1.0, 0, 0]))
    m.mirror((-.560, -.460), (.880, 1.045), (1.005, 1.145), (-.530, 1.010), "black", 0, .10, (.02, .03, .03, .02), foot_size=(.09, .06, .04))
    m.wipers(1.028, ((.50, -.02), (-.04, -.54)), .010, .030)
    m.cabin(.40, -.46, .905, (-.72, .900, .50), (-1.14,), 1.47, SPLIT + .10, seat_y=.33)
    m.below(.39, .79, True, tail=SPLIT, exhaust=0)
    skin = s
    s = m.sheet(back(), pressed([AR], TAIL, SPLIT))
    m.arch(AR, -2.85)
    m.taillamp([(.700, .655), (1.3, .655), (1.3, .925), (.700, .925)], [(-9, .655), (-3.880, .655), (-3.880, .925), (-9, .925)],
               [("turn_rear", "indicator", "lens_amber", [(.705, .840), (1.3, .840), (1.3, .918), (.705, .918)]), ("stop", "stop", "lens_red", [(.705, .789), (1.3, .789), (1.3, .834), (.705, .834)]), ("tail", "tail", "lens_red", [(.705, .738), (1.3, .738), (1.3, .784), (.705, .784)]),
                ("reversing", "reversing", "lens_white", [(.705, .662), (1.3, .662), (1.3, .732), (.705, .732)])], "black", lift=.007)
    if m.near:
        s.sunk("TAILGATE PRESSING", s.by("back", rounded([(-.56, .600), (.56, .600), (.56, .885), (-.56, .885)], .025, 4)), .010, "body", "body", (1, 0, 0), .985, gap=.0, r=.004)
    s.panel("TAILGATE", "back", [(-.690, .545), (.690, .545), (.690, 1.5), (-.690, 1.5)], gap=.008, r=.003, depth=.03)
    m.bed(SPLIT - .035, TAIL + .045, .755, 1.012, .600, "body", .06, (.50, .20, .36), None, True)
    s.rest("BED SIDE")
    out = m.out
    out.append(rbox("TAILGATE HANDLE", "black", (.022, .15, .045), (TAIL - .008, 0, .955), .008, 1))
    m.badge(0, .800, .065, "back", .012)
    m.rear_plate(TAIL - .014, .505, .30, .040)
    P = [(x, .816, .985) for x in np.linspace(TAIL + .12, SPLIT - .14, 8)]
    if m.near:
        m.v.pair([rbox("ROPE HOOK", "body", (.075, .020, .014), (p[0], p[1] + .004, p[2]), .005, 1) for p in P] + [rbox("BED RAIL", "body", (SPLIT - TAIL - .02, .030, .026), ((SPLIT + TAIL) / 2, .814, 1.004), .010, 2)])
        m.v.pair([rbox("MUD FLAP", "black", (.008, .20, .26), (-2.85 - .43, .700, .350), .003, 1)])
        x = SPLIT - .10                                                                              # the ladder bar behind the cab, in the van's colour
        out.append(tube("LADDER BAR", "body", [(x, -.735, 1.01), (x, -.690, 1.490), (x, -.650, 1.535), (x, .650, 1.535), (x, .690, 1.490), (x, .735, 1.01)], .018, 10))
        out += [tube("LADDER BAR", "body", [(x, y, 1.03), (x, y, 1.530)], .012, 8) for y in (-.22, .22)] + [tube("LADDER BAR", "body", [(x, -.73, 1.045), (x, .73, 1.045)], .012, 8)]
    return m.done(skin, [((SPLIT - TAIL, 1.62, .55), ((SPLIT + TAIL) / 2, 0, .73))])


DESIGN = Design("pickup_old", "Small and square, 1990", "pickup", lambda sp: Size(TAIL - .03, .738, 1.65, 1.56), make, offered=False, colour="RAL 2003", only={"bed": ("open",)},
                about="A small single-cab pickup of around 1990: square lamps, steel wheels, rope hooks along the bed.")
