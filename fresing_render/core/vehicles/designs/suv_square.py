"""An old square off-roader (task 0836e2): 4.68 m long with its spare wheel, wheelbase 2.79 m, flat sheets, round lamps, wide black arches, a rack on the roof."""
from __future__ import annotations

from ..pickup_kit import *            # noqa: F401,F403
from ..pickup_kit import Body, Feet, Make, Pressed, full, screen
from ..spec import Design, Size

FEET = Feet(.400, .235, .2032, .745, 2.794, "steel_old", True)


def square(x, w=.43, top=.905, low=.10, slant=.13):
    return np.concatenate([[(x + w, low)], rounded([(x + w, .60), (x + w - slant, top), (x - w + slant, top), (x - w, .60)], [.06, .08, .08, .06], 5), [(x - w, low)]])


AF, AR = square(0), square(-2.794)
TAIL = -3.690


def shape():
    out = [(.44, .560, .012), (.505, .575, .012), (.516, .65, .015), (.522, .80, .015), (.522, 1.00, .015), (.512, 1.085, .02), (.470, 1.140, .03), (.38, 1.168, .03), (.1, 1.205, .03), (-.2, 1.236, .03), (-.480, 1.258, .03, .006),
           (-.625, 1.262, .02, .005), (-.690, 1.303, .02, .005), (-.78, 1.498, .02), (-.868, 1.693, .02), (-.930, 1.832, .025), (-.965, 1.883, .035), (-1.05, 1.923, .04), (-1.35, 1.962, .045), (-1.80, 1.990, .05), (-2.6, 2.003, .05), (-3.35, 2.003, .05), (-3.58, 1.995, .045),
           (-3.640, 1.954, .035), (-3.652, 1.82, .02), (-3.670, 1.40, .015), (-3.690, 1.10, .015), (-3.690, .80, .015), (-3.690, .665, .015, .01), (-3.64, .640, .012), (-3.3, .600, .012), (-2.0, .560, .012), (-1.0, .555, .012), (0, .555, .012)]
    face = [(0, 0), (.6, .002), (.74, .010), (.79, .030), (.9, .12)]
    foot = [(0, 0), (.5, .003), (.70, .012), (.78, .030), (.9, .10)]
    half = [(.55, .772), (.70, .780), (1.00, .782), (1.15, .780), (1.24, .772), (1.30, .762), (1.57, .735), (1.82, .710), (1.98, .692)]
    return Body(out, [(.9, face), (1.45, foot)], half, crown=[(-3.7, .05), (-1.2, .05), (-.8, .01), (-.5, .01), (.4, .02)], over=.95, tail=[(0, ((0, 0), (.62, .002), (.72, .012), (.78, .035), (.9, .12)))], ahead=(-1.1, .4), aft=.35)


def pressed():
    p = Pressed()
    p.crease([(-3.72, 1.150), (.55, 1.150)], .012, .022, "side", .02)
    p.crease([(-3.72, 1.262), (-.66, 1.262)], .008, .020, "side", .02)
    p.crease([(.50, .40), (-.55, .44)], -.020, .035, "roof")
    return p


SCREEN = screen((1.341, 1.341), (1.804, 1.804), .660, .628, (.03, .03))
CLEAR = screen((1.357, 1.357), (1.788, 1.788), .645, .613, (.03, .03))
DOOR_F = rounded([(-1.600, .610), (-.715, .610), (-.715, 1.303), (-.932, 1.815), (-1.600, 1.815)], [.03, .03, .05, .05, .03], 4)
DOOR_R = rounded([(-2.085, .610), (-1.620, .610), (-1.620, 1.815), (-2.410, 1.815), (-2.410, .985)], [.04, .03, .03, .03, .05], 4)
PANES = [("DOOR GLASS", rounded([(-1.530, 1.335), (-.820, 1.335), (-.968, 1.754), (-1.530, 1.754)], .025, 4)), ("DOOR GLASS", rounded([(-2.340, 1.335), (-1.700, 1.335), (-1.700, 1.754), (-2.340, 1.754)], .025, 4)),
         ("SIDE GLASS", rounded([(-3.030, 1.335), (-2.510, 1.335), (-2.510, 1.754), (-3.030, 1.754)], .025, 4)), ("SIDE GLASS", rounded([(-3.560, 1.335), (-3.060, 1.335), (-3.060, 1.754), (-3.560, 1.754)], .025, 4))]
LAMP = (.600, .930)
GRILLE = sym([(0, .760), (.420, .760), (.420, 1.055), (0, 1.055)])


def make(sp, level="near", split=False):
    m = Make(level, split, FEET)
    near, out = m.near, m.out
    s = m.sheet(shape(), pressed())
    m.arch(AF, 0, .085, "bumper_black", .055), m.arch(AR, -2.794, .085, "bumper_black", .055)
    s.pane("WINDSCREEN", "front", SCREEN, inner=CLEAR, back=.004, gap=.006, deep=1.7, edge="rubber")
    for nm, o in PANES:                                                                              # each window in its own rubber, sheet between them
        s.pane(nm, "side", o, band=.014, back=.006, gap=.006, deep=.45, edge="rubber")
    s.pane("REAR GLASS", "back", rounded([(-.42, 1.335), (.42, 1.335), (.42, 1.754), (-.42, 1.754)], .04, 4), band=.014, back=.006, gap=.006, deep=.45, edge="rubber")
    for sg in (1, -1):
        s.pane("REAR GLASS", "back", rounded([(sg * .50 - .0, 1.335), (sg * .61, 1.335), (sg * .60, 1.737), (sg * .50, 1.737)][::sg], .02, 3), band=.010, back=.006, gap=.006, deep=.45, edge="rubber")
    # ---- the face: flat, round lamps on a black panel, upright slats between
    far = [(1.3, .4), (1.3, 1.4), (-.2, 1.4), (-.2, .4)]
    n = 32 if near else 14
    m.headlamp(circle(*LAMP, .100, n), far, [(*LAMP, .082)], trim="chrome", depth=.10, way=(-1, 0, 0), eye_box=circle(*LAMP, .086, n))
    m.lens("turn_front", "indicator", "lens_amber", circle(.700, .775, .036, 18), None, lift=.012)
    m.lens("position", "front_position", "lens_white", circle(.590, .775, .036, 18), None, lift=.012)
    s.cut("LAMP PANEL", s.by("pair", rounded([(.445, .720), (.752, .720), (.752, 1.060), (.445, 1.060)], .025, 4)), "black", gap=.003, r=.003, depth=.012, lift=.002)
    m.grille("GRILLE", GRILLE, uprights=[k * .052 for k in range(-7, 8)], fin="gloss", depth=.09, back=-.026, frame="bumper_black")
    s.cut("BONNET", Cut(lambda off=0.0: s.by("roof", [(-.490, -.690), (.9, -.690), (.9, .690), (-.490, .690)], .92)(off) ^ s.by("front", [(-1.2, 1.095), (1.2, 1.095), (1.2, 1.4), (-1.2, 1.4)], 1.4)(off)), "body", gap=.007, r=.004, depth=.02, lift=.002)
    s.cut("SCUTTLE", s.by("roof", [(-.625, -.66), (-.505, -.66), (-.505, .66), (-.625, .66)], .75), "black", gap=.004, r=.003, depth=.015, lift=-.006)
    # ---- the sides
    for x in (-1.500, -2.310):
        out += _pairs([rbox("DOOR HANDLE", "black", (.15, .030, .028), (x, .800, 1.055), .008, 2), rbox("DOOR HANDLE", "black", (.19, .012, .055), (x, .786, 1.055), .006, 1)])
    s.panel("FRONT DOOR", "side", DOOR_F, deep=.45, gap=.009, r=.004, depth=.03)
    s.panel("REAR DOOR", "side", DOOR_R, deep=.45, gap=.009, r=.004, depth=.03)
    # ---- the rear: flat, a door in the middle with the spare wheel on it, small round lamps
    for nm, k, mat, z in (("stop", "stop", "lens_red", .820), ("turn_rear", "indicator", "lens_amber", .925), ("tail", "tail", "lens_red", 1.030)):
        m.lens(nm, k, mat, circle(.690, z, .038, 18), None, True, lift=.014, part_="TAIL LAMP LENS")
    m.lens("reversing", "reversing", "lens_white", circle(.690, .715, .034, 18), None, True, lift=.014, part_="TAIL LAMP LENS")
    s.panel("REAR DOOR", "back", rounded([(-.475, .690), (.475, .690), (.475, 1.834), (-.475, 1.834)], .035, 4), deep=.40, gap=.009, r=.004, depth=.03)
    s.cut("ROOF", full([(9, 1.841), (-9, 1.841), (-9, 2.4), (9, 2.4)]), "plate_white", gap=.004, r=.003, depth=.015)
    s.rest("BODY")
    if near:
        s.strip("RAIN GUTTER", "plate_white", [(x, 1.841) for x in np.linspace(-3.62, -.98, 24)], [(-.006, -.008), (.018, -.008), (.021, 0), (.018, .008), (-.006, .008)], "side")
        L = []
        for x in (-.712, -1.612):
            L += [rbox("DOOR HINGE", "black", (.075, .022, .050), (x + .006, .792, z), .006, 1) for z in (.76, 1.12)]
            L += [tube("DOOR HINGE", "black", [(x + .006, .806, z - .035), (x + .006, .806, z + .035)], .010, 8) for z in (.76, 1.12)]
        L += [rbox("TOW EYE", "bumper_black", (.10, .020, .05), (.640, .42, .56), .010, 1)]
        L += [rbox("MUD FLAP", "black", (.010, .24, .28), (x - .52, .745, .46), .004, 1) for x in (0, -2.794)]
        L += [bar("STEP", "black", [(-2.28, .840, .470), (-.56, .840, .470)], [(-.045, -.02), (.045, -.02), (.050, 0), (.045, .02), (-.045, .02)], np.array([0, 1.0, 0]))]
        L += [rbox("STEP BRACKET", "black", (.05, .20, .03), (x, .75, .47), .008, 1) for x in (-.75, -1.45, -2.1)]
        L += [rbox("DOOR HINGE", "black", (.030, .070, .050), (TAIL - .004, .478, z), .006, 1) for z in (.84, 1.20)]
        m.v.pair(L)
    m.bumper(.640, .575, .800, .125, "bumper_black", .0, .10, .055, .03, .04, front=True, soft=.012)
    m.v.pair([rbox("BUMPER HORN", "chassis", (.14, .08, .10), (.52, .42, .575), .01, 1)])
    m.bumper(TAIL - .070, .600, .790, .110, "bumper_black", .0, .09, .055, .03, .03, soft=.012)
    m.badge(0, 1.076, .055, out=.004)
    m.out += number_plate(np.array([.650, 0, .580]), np.array([1.0, 0, 0]))
    m.rear_plate(TAIL - .078, .600)
    # ---- the spare wheel on the door
    R = np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])
    f = FEET
    spare = m.wheel()
    for p in spare:
        p.name = "SPARE " + p.name
    out += [p.moved(R, (TAIL - .155, .0, 1.075)) for p in spare]
    out.append(rbox("SPARE WHEEL CARRIER", "black", (.06, .30, .30), (TAIL - .020, 0, 1.075), .01, 1))
    m.mirror((-.830, -.755), (.880, 1.040), (1.335, 1.585), (-.780, 1.294), "black", 0, .05, (.03, .03, .03, .03), foot_size=(.07, .06, .03))
    m.wipers(1.370, ((.48, .02), (-.08, -.54)), .010, .030)
    m.cabin(.62, -.80, 1.215, (-1.02, 1.215, .55), (-1.42, -2.22), 1.92, seat_y=.38)
    m.below(.55, .76, True, exhaust=0)
    if near:
        rack(m)
    return m.done(s, far=[revolve("SPARE", "rubber", [(0, -.11), (f.r, -.11), (f.r, .11), (0, .11)], 12, "x").moved(t=(TAIL - .13, 0, 1.075))])


def _pairs(parts):
    return parts + [p.mirrored() for p in parts]


def rack(m):
    """A low rack of black tubes on the gutters."""
    x0, x1, y, z = -3.45, -1.25, .640, 2.100
    loop = rounded([(x0, -y), (x1, -y), (x1, y), (x0, y)], .09, 5)
    out = m.out
    for h, r in ((z, .014), (z + .085, .013)):
        P = np.column_stack([loop, np.full(len(loop), h)])
        out.append(tube("ROOF RACK", "black", np.concatenate([P, P[:1]]), r, 8))
    out += [tube("ROOF RACK", "black", [(x, -y, z), (x, y, z)], .010, 8) for x in np.linspace(x0 + .15, x1 - .15, 11)]
    L = [tube("ROOF RACK", "black", [(x, y, z), (x, y, z + .085)], .008, 6) for x in np.linspace(x0 + .25, x1 - .25, 5)]
    L += [bar("ROOF RACK FOOT", "black", [(x, y, z), (x, .690, 1.985), (x, .722, 1.845)], [(-.016, -.004), (.016, -.004), (.016, .004), (-.016, .004)], np.array([1.0, 0, 0])) for x in (-3.2, -2.35, -1.5)]
    m.v.pair(L)


DESIGN = Design("suv_square", "Old and square, for the rough", "suv", lambda sp: Size(TAIL - .275, .690, 1.79, 2.18), make, offered=False, colour="RAL 6003", only={"extra": ("rack",)},
                about="A square off-roader of earlier days: flat sheets, round lamps, a spare wheel on the rear door and a rack on the roof.")
