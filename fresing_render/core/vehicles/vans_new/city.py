"""The small city van (task 0887b2): 4.50 and 4.85 m, two wheelbases, one roof, closed, crew and glazed, four rears. Our own badge, grille and light."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from ..slots import Also, Slot, about, corners
from ..van_frame import Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_kit import (FRONT, SIDE, TOP, far_off, Cut, Form, Part, Pressed, Sheet, Van, bar, bowl, circle, cross, curve, cutter, dress, fr_badge, grown, halves, lamp_box, lamp_over, less, m3,
                       number_plate, plate, poly_sd, prism, rbox, rect, resample, revolve, round_lamp, rounded, smoothstep, soft_box, solid, sym, tagged, through)
from ..van_people._seat import seats


@dataclass(frozen=True)
class Rows:
    """What changes with the length: numbers of the drawing, never a stretch."""
    wb: float = 2.755                        # wheelbase
    over: float = .855                       # from the rear axle to the rear bumper

    @property
    def tail(self):
        """x of the rear doors, low down."""
        return -self.wb - self.over + .100

    @property
    def slide(self):
        """x of the sliding door's rear edge: 0.695 m free on the short one, 0.836 m on the long one."""
        return -2.530 if self.wb < 2.9 else -2.671


RIDE = .062                                                                                                   # the van stands this much higher, empty, than the sheet draws it


def form(q: Rows) -> Form:
    """The outside, from the maker's side and top view and two photos (the camera of each worked out): within 20 mm of all four."""
    t = q.tail
    nose = [(.640, .165, .03), (.771, .193, .03, .015), (.864, .222, .03, .012), (.887, .262, .04, .012), (.891, .36, .05), (.891, .478, .05), (.887, .545, .05), (.875, .610, .05), (.845, .670, .05),
            (.805, .735, .05), (.771, .798, .05), (.734, .847, .08, .02), (.672, .891, .12, .02), (.620, .916, .15), (.569, .939, .16), (.465, .968, .16), (.361, .996, .16), (.206, 1.030, .15), (.102, 1.053, .12), (.030, 1.062, .08, .008),
            (-.010, 1.034, .04, .006), (-.050, 1.007, .04, .006), (-.075, 1.022, .04, .006), (-.136, 1.067, .05), (-.258, 1.155, .06), (-.465, 1.295, .06), (-.676, 1.429, .07), (-.892, 1.555, .08)]
    roof = [(-1.054, 1.630, .11), (-1.156, 1.667, .12), (-1.295, 1.705, .13), (-1.384, 1.721, .13), (-1.561, 1.737, .13), (-2.10, 1.744, .13), (t + .75, 1.722, .13), (t + .19, 1.688, .12), (t + .085, 1.675, .10, .015)]
    doors = [(t + .075, 1.642, .08, .015), (t + .062, 1.52, .08), (t + .036, 1.318, .09), (t + .010, 1.12, .09), (t, .95, .09), (t - .002, .80, .09, .015), (t - .003, .778, .09, .005), (t - .005, .767, .09, .004), (t - .0078, .756, .088, .004), (t - .0235, .699, .08, .004), (t - .0255, .690, .078, .004), (t - .0248, .680, .076, .004), (t - .020, .60, .055, .02), (t - .012, .50, .032, .02), (t - .014, .462, .026, .02), (t - .084, .441, .020, .009), (t - .094, .400, .026, .015),
             (t - .092, .340, .024, .015), (t - .074, .322, .024, .015), (t - .060, .272, .03, .012), (t - .025, .250, .03)]
    out = nose + roof + doors + [(t + .31, .192, .03), (-q.wb, .20, .03), (-1.4, .20, .03), (0, .185, .03)]
    a, b = next(i for i, q in enumerate(nose) if q[0] == .030), next(i for i, q in enumerate(nose) if q[0] == -.258)
    wing = nose[:a] + [(.030, 1.060, .08), (-.050, 1.066, .07), (-.120, 1.082, .06)] + nose[b:] + out[len(nose):]                      # beside the shelf the wing runs on to the pillar
    low = [(0, 0), (.2, .005), (.3, .016), (.4, .025), (.5, .041), (.55, .057), (.6, .083), (.65, .12), (.7, .165), (.75, .215), (.8, .272), (.85, .345), (.9, .51), (.93, .62)]
    lamp = [(0, 0), (.2, .012), (.3, .028), (.4, .050), (.5, .085), (.6, .13), (.7, .205), (.8, .33), (.85, .42), (.9, .53)]
    foot = [(0, 0), (.25, .004), (.373, .014), (.497, .036), (.622, .073), (.746, .119), (.85, .17), (.9, .20)]
    head = [(0, 0), (.139, .006), (.278, .020), (.417, .042), (.555, .071), (.694, .100), (.80, .13)]
    half = [(.15, .870), (.20, .882), (.27, .893), (.337, .902), (.50, .911), (.60, .914), (.76, .915), (.88, .901), (.94, .891), (1.0, .880), (1.04, .870), (1.10, .858), (1.20, .842), (1.30, .821), (1.44, .787), (1.50, .769), (1.55, .753), (1.645, .717), (1.70, .682), (1.80, .61)]
    return Form(out, [(.55, low), (.80, lamp), (1.06, foot), (1.53, head)], half, [(t - .10, .115), (t, .076), (t + .10, .044), (t + .25, .020), (t + .40, .008), (t + .60, .004), (t + 1.2, 0), (.20, 0), (.50, .012), (.90, .040)], (1.58, .075), stern=.11, wing=(wing, .69, .745, -.45, .35),
                waist=([(-1.7, 0), (-1.2, .006), (-.90, .018), (-.60, .040), (-.35, .054), (-.14, .054), (.20, .050), (.60, .040)], .82, 1.02))


# --------------------------------------------------------------------------------------------- outlines, metres, read from the maker's side view and the two photos
def _arch():
    a = np.radians(np.linspace(-3, 183, 40))
    c, d = np.cos(a), np.sin(a)
    return np.concatenate([[(.386, .08)], np.stack([.388 * np.sign(c) * np.abs(c) ** .93, .310 + .379 * np.sign(d) * np.abs(d) ** .95], 1), [(-.386, .08)]])


ARCH = _arch()
WS = sym(np.concatenate([[(0, 1.019), (.40, 1.019), (.68, 1.021)], through([(.700, 1.023), (.722, 1.030), (.737, 1.048), (.744, 1.075)], .012), through([(.7435, 1.149), (.735, 1.246), (.724, 1.344), (.711, 1.441), (.700, 1.500)], .03),
                         through([(.697, 1.514), (.688, 1.529), (.670, 1.538)], .010), through([(.555, 1.544), (.417, 1.549), (.278, 1.552), (.139, 1.554), (0, 1.555)], .05)]))
DOOR = np.concatenate([[(-1.576, .267), (-.500, .261), (-.492, .268)], through([(-.480, .386), (-.475, .529), (-.473, .690), (-.488, .880), (-.500, .982)], .03), [(-.518, 1.027), (-.553, 1.039)],
                       through([(-.572, 1.130), (-.584, 1.191), (-.602, 1.240), (-.645, 1.289), (-.798, 1.393), (-.956, 1.480), (-1.115, 1.555), (-1.262, 1.604), (-1.396, 1.630), (-1.634, 1.646)], .02), [(-1.600, 1.10), (-1.589, .895), (-1.579, .529)]])
FRAME = rounded(np.concatenate([[(-1.500, 1.571)], through([(-1.308, 1.559), (-1.155, 1.525), (-1.002, 1.463), (-.849, 1.380), (-.697, 1.283), (-.545, 1.181), (-.375, 1.064)], .03), [(-.338, 1.033), (-.375, 1.005), (-.565, 1.018), (-1.002, 1.040), (-1.330, 1.057)],
                                through([(-1.415, 1.078), (-1.465, 1.130), (-1.485, 1.200)], .012), [(-1.516, 1.367), (-1.553, 1.560)]]), .0, 1)
BAND = sym([(0, .708), (.455, .711), (.474, .806), (.20, .803), (0, .802)])                                  # the grille between the lamps
LAMP = [(.462, .711), (.527, .698), (.617, .680), (.660, .672), (.705, .671), (.790, .680), (1.30, .700), (1.30, .870), (.820, .863), (.784, .859), (.691, .844), (.576, .824), (.481, .811)]
LAMP_SIDE = rounded([(1.30, 1.0), (.62, .885), (.407, .868), (.322, .858), (.292, .842), (.420, .731), (.456, .712), (.500, .697), (1.30, .50)], [0, .1, .05, .02, .012, .03, .03, .05, 0], 5)
LAMP_EYES = rounded([(.572, .727), (.788, .735), (.796, .812), (.580, .800)], .014, 4)
PANEL = sym([(0, .632), (.440, .634), (.547, .646), (.655, .674), (.618, .684), (.527, .702), (.458, .7145), (0, .7115)])                    # under the grille
SLOT = sym([(0, .541), (.590, .541), (.602, .544), (.575, .566), (.540, .582), (.490, .590), (0, .592)])
FIELD = sym(np.concatenate([[(0, .250), (.30, .250), (.55, .254)], through([(.750, .261), (.790, .266), (.814, .283), (.824, .315), (.826, .370), (.824, .420), (.814, .452), (.789, .467), (.750, .469), (.660, .460)], .012), [(.598, .447), (.516, .433), (.390, .424), (0, .419)]]))     # the lower face
INTAKE = sym(np.concatenate([[(0, .266), (.500, .269)], through([(.555, .272), (.605, .286), (.640, .315), (.657, .355), (.662, .400), (.650, .426), (.622, .432)], .014), [(.516, .420), (.390, .412), (0, .408)]]))
_BONNET = curve([(0, 0), (.249, 0), (.373, .007), (.497, .030), (.622, .080), (.746, .167), (.82, .222)])
_FOOT = curve([(0, 0), (.25, .004), (.373, .014), (.497, .036), (.622, .073), (.746, .119), (.82, .150)])
JOINT = -.120                                                                                                 # the rear doors are unequal: the left one is the wider
EDGE = [(.702, .500), (.705, .700), (.705, .752), (.674, .800), (.672, .950), (.688, 1.090), (.688, 1.170), (.675, 1.290), (.655, 1.410), (.630, 1.512), (.611, 1.600)]


def bonnet_edge(y):
    """How far the bonnet's rear edge has gone back at y."""
    return _BONNET(np.abs(np.asarray(y, float)))


def foot(y):
    """How far the screen's lower edge has gone back at y."""
    return _FOOT(np.abs(np.asarray(y, float)))


def opening(x):
    """A wheel's opening in the side."""
    return ARCH + [x, 0]


def fields(q: Rows):
    """The two pressed fields of the closed side, as one that runs on over the door's joint; and where it is cut in two."""
    t, d = q.tail, q.slide
    return rounded([(-1.683, 1.107), (d, 1.121), (t + .510, 1.133), (t + .352, 1.240), (t + .350, 1.545), (t + .75, 1.572), (d, 1.581), (-1.90, 1.581), (-1.708, 1.572)], [.03, 0, .10, .10, .05, 0, 0, 0, .04], 6)


def pressed(q: Rows, form="closed", rear="doors") -> Pressed:
    """The folds in the side, the flares, the fields, the bonnet's two edges, the rear doors, the roof's ribs."""
    t, p, wb = q.tail, Pressed(), q.wb
    if form == "closed":
        p.field(fields(q), -.009, .019)
    elif form in ("crew", "half"):
        p.field(rounded([(q.slide - .045, 1.123), (t + .510, 1.133), (t + .352, 1.240), (t + .350, 1.545), (t + .75, 1.572), (q.slide - .045, 1.581)], [.03, .10, .10, .05, 0, .03], 6), -.009, .019)
    p.crease([(.33, .846), (-.10, .880), (-.45, .904), (-1.04, .945), (-1.41, .963), (-1.93, .980), (-2.58, .997), (t + .48, 1.004), (t + .10, 1.003)], .013, .050, "side", .12)

    # low in the doors: the sheet goes in softly and comes out again to a sharp edge above the sill; it runs out before both wheels
    a, b = -wb + .435, -.47
    ends = lambda x: smoothstep((x - a) / .34) * smoothstep((b - x) / .34)                                      # noqa: E731
    up, low = curve([(a, .498), (-1.78, .492), (-1.43, .480), (-1.05, .464), (-.80, .444), (-.62, .415), (b, .385)]), curve([(a, .350), (-1.77, .345), (-1.42, .338), (-.70, .325), (b, .316)])

    def hollow(P):
        x, z = P[:, 0], P[:, 2]
        on = (np.abs(P[:, 1]) > .7) & (z < .56) & (z > .1) & (x > a) & (x < b)
        h = np.zeros(len(P))
        x, z = x[on], z[on]
        u = np.clip((up(x) - z) / (up(x) - low(x)), 0, 1)
        h[on] = -ends(x) * (.022 * np.where(u < .5, smoothstep(u / .5), 2 * (1 - u)) + .007 * smoothstep((low(x) - z) / .016))
        return h
    x = np.linspace(a, b, 25)
    lines = []
    for z in (up(x), (up(x) + low(x)) / 2, low(x), low(x) - .016):
        lines.append(np.concatenate([np.stack([x, z], 1), [(b, 0), (a, 0)]]))
    lines += [rect(a - .5, .30, x1, .52, 0, 1) for x1 in (a + .34, b - .34)]
    # the flares: a band round each opening, a little out; its edge in the opening bends in
    arches = [opening(0), opening(-wb)]

    def flare(P):
        on = (np.abs(P[:, 1]) > .7) & (P[:, 2] < .86)
        h = np.zeros(len(P))
        if on.any():
            o = P[on][:, [0, 2]]
            e = np.maximum(np.min([poly_sd(o, w) for w in arches], axis=0), 0)
            h[on] = (.014 * (1 - smoothstep((e - .046) / .030)) - .007 * np.clip(1 - e / .012, 0, 1) ** 2) * smoothstep((o[:, 1] - .20) / .10)
        return h
    cuts = [cutter(o, SIDE, .70, 1.6)(0) for o in lines] + [cutter(o, SIDE, .70, 1.6)(d) for o in arches for d in (.006, .012, .046, .061, .076, .110)]
    cuts += [c.mirror([0, 1, 0]) for c in cuts]
    p.more(hollow).more(flare, *cuts)

    # the rear doors: two fields, a flat bed for the plate
    beds = [(rounded([(.014 + JOINT, 1.040), (.600, 1.046), (.642, 1.172), (.605, 1.510), (.560, 1.583), (.014 + JOINT, 1.597)], [.02, .10, .12, .10, .05, .02], 5), -.008),
            (rounded([(-.014 + JOINT, 1.040), (-.014 + JOINT, 1.597), (-.560, 1.583), (-.605, 1.510), (-.642, 1.172), (-.600, 1.046)], [.02, .02, .05, .10, .12, .10], 5), -.008)]
    if rear == "gate":
        beds = [(sym([(0, 1.040), (.540, 1.044), (.600, 1.075), (.642, 1.172), (.605, 1.510), (.560, 1.583), (0, 1.597)]), -.008)]
    if rear != "doors":
        beds = []
    y = -.282 if rear == "gate" else 0.0
    beds.append((rounded([(-.075 + y, .795), (.640 + y, .795), (.600 + y, .960), (-.045 + y, .960)], [.03, .03, .01, .01], 4), -.007))

    def press(P):
        on = P[:, 0] < t + .22
        h = np.zeros(len(P))
        for o, d in beds:
            h[on] += d * smoothstep(-poly_sd(P[on][:, 1:], o) / .010)
        return h
    flat = [cutter(rect(t - 1, z - .5, t + .16, z, 0, 1), SIDE, -.75, .75)(0) for z in (.760, .772, .686, .690, .695)]                      # the fold low in the doors
    p.more(press, *[cutter(o, FRONT, t - .4, t + .22)(-d) for o, _d in beds for d in (-.004, 0, .005, .010, .016)], *flat)
    p.ribs((-.47, -.16, .16, .47), t + .32, -1.62, .060, -.006, 1.60, rows=(0, .5, 1))

    # the bonnet: a long edge on each side, the middle a little lower; the front bumper's edge out of the slot, the soft one over it
    p.crease([(-.02, .545), (.20, .530), (.40, .512), (.68, .485)], .011, .060, "roof", .30)
    p.crease([(.56, .543), (.66, .541), (.76, .546), (.90, .545)], .011, .045, "front", .07)
    p.crease([(0, .620), (.465, .620), (.595, .626), (.706, .640), (.80, .664)], .006, .026, "front", .06)
    return p


BACK, ROW = -1.66, .78                                                     # the wall behind the seats; metres a second row takes
FLOOR, HALF, BOXES, BOX, BOX_HIGH = .586, .807, (.615, .50), .42, .20      # load floor (the sheet's sill), half its width, to the wheel boxes, half their length, their height


def back_at(v):
    return round(BACK - {"crew": ROW}.get(v.form, 0), 4)


def make(v):
    q = Rows(v.wheelbase, -v.rear - v.wheelbase)
    van = v
    v, glazed, split = Van(v), van.rear_doors != "doors", van.split
    if v.level == "near":
        v.begin, v.hold = 1.1e-5, {"BODY": .20, "FRONT DOOR": .35, "SLIDING DOOR": .35, "REAR DOOR": .15, "PARK SENSOR": 0, "FOG LAMP": 0, "FOG LAMP BOWL": 0, "AERIAL": 0, "SIDE GLASS EDGE": 1.5, "REAR GLASS EDGE": 1.5}
    elif v.level == "light":
        v.hold = {"REAR BUMPER": .3, "REAR BUMPER LOWER": .3}                                      # (their ledge is the van's outline from behind and from the corner)
    f = form(q)
    s = Sheet(v, f, pressed(q, van.form, van.rear_doors), grid=(.034, .0008, .035), light=.055)
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                               # noqa: E731
    for x in (0, -wb):
        v.arch(s, opening(x), x, .310, .389, (.47, .865), trim=0)
        s.holes.append(Cut(cutter(opening(x), SIDE, .50, 1.7), True)(.014))                                  # no joint's back in the opening
    # ---- glass
    clear = less(grown(WS, -.040), [(-1, 1), (1, 1), (1, 1.058), (-1, 1.058)], [(-1, 1.506), (1, 1.506), (1, 1.7), (-1, 1.7)], r=.028)
    clear = less(clear, [(-.150, 1.56), (-.142, 1.495), (-.095, 1.452), (.095, 1.452), (.142, 1.495), (.150, 1.56)], r=.016)                  # the print's tongue in front of the sensors
    s.brow = lambda y: -.042 - .80 * foot(y)
    s.pane("WINDSCREEN", "screen", WS, inner=clear, back=.007, gap=.007, deep=1.96, dots=((.006, .0024), (.013, .0017), (.019, .0011)))
    pane_ = less(grown(FRAME, -.021), [(-.722, .9), (0, .9), (0, 1.7), (-.752, 1.7)], r=.012)
    s.pane("DOOR GLASS", "side", pane_, band=.004, back=.012, gap=.004, deep=.45, edge="rubber")
    s.pane("QUARTER GLASS", "side", less(grown(FRAME, -.010), [(-2, .9), (-.560, .9), (-.592, 1.7), (-2, 1.7)], r=.008), band=.012, back=.008, gap=.004, deep=.45)
    s.cut("DOOR WINDOW FRAME", s.by("side", less(FRAME, [(-.556, .9), (0, .9), (0, 1.7), (-.588, 1.7)], r=.004), .45), "black", gap=.003, r=.002, depth=.012, lift=-.003)
    s.cut("QUARTER FRAME", s.by("side", less(FRAME, [(-2, .9), (-.556, .9), (-.588, 1.7), (-2, 1.7)], r=.004), .45), "black", gap=.003, r=.002, depth=.012, lift=-.003)
    # ---- the shelf in front of the screen
    y = np.linspace(-.735, .735, 41)
    cowl = np.concatenate([np.stack([.022 - bonnet_edge(y), y], 1), np.stack([-.066 - foot(y), y], 1)[::-1]])
    s.sunk("COWL", s.by("roof", cowl, f.top - .93), .045, "black", "black", (-.25, 0, -1), gap=.004, r=.004)
    # ---- the face
    s.cut("HEAD LAMP COVER", s.wrap(LAMP, LAMP_SIDE), "clear", gap=.004, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", s.wrap(LAMP, LAMP_SIDE), .115, "bezel", "bezel", (-1, -.35, 0), .86, cut=False)
    room = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004))
    eyes = cutter(LAMP_EYES, FRONT, 0, 1.3)(0)
    if near:
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .022, .040)
    s.sunk("GRILLE", s.by("front", BAND), .075, "black", "dark", gap=.003, r=.004)
    yy = np.linspace(0, .80, 24)
    rear_edge = np.concatenate([np.stack([.018 - bonnet_edge(yy), yy], 1), [(-.215, 1.2), (1.3, 1.2), (1.3, 0)]])
    top = s.by("roof", np.concatenate([rear_edge, [(x, -y) for x, y in rear_edge[::-1]]]), f.top - .62)
    line = full(np.concatenate([through([(-.155, 1.018), (-.100, .998), (-.050, .980), (.007, .968), (.167, .946), (.300, .919), (.374, .901), (.410, .880), (.432, .855)], .03), [(.50, .62), (1.4, .62), (1.4, 1.4), (-.155, 1.4)]]))
    over = s.by("front", sym([(0, .8315), (.035, .8285), (.062, .818), (.085, .8075), (.115, .8045), (.20, .806), (.474, .809), (.576, .827), (.691, .847), (.784, .862), (.83, .866), (1.3, .872), (1.3, 1.44), (0, 1.44)]), 1.3)
    s.cut("BONNET", Cut(lambda off=0.0: top(off) ^ line(off) ^ over(off)), "body", gap=.0040, r=.004, depth=.022, lift=.001)
    s.cut("GRILLE PANEL", s.by("front", PANEL), "bumper_black", gap=.003, r=.003, depth=.020)
    s.sunk("BUMPER SLOT", s.by("front", SLOT), .060, "black", "dark", gap=.002, r=.006)
    s.sunk("INTAKE", s.by("front", INTAKE), .085 if near else .010, "black", "dark", gap=.002, r=.005)
    s.sunk("FOG LAMP BOWL", s.by("pair", circle(.742, .362, .048, 32)), .045, "black", "black", (-1, -.55, 0), .92, gap=.002, r=.004)
    s.cut("INTAKE PANEL", s.by("front", FIELD), "bumper_black", gap=.004, r=.004, depth=.022, lift=-.003)
    if near:
        s.cut("TOW CAP", s.by("front", circle(.487, .487, .0255, 28)), "bumper_black", gap=.0025, r=.0015, depth=.008)
    s.cut("BUMPER LOWER", full([(1.4, .05), (1.4, .243), (.80, .243), (.30, .232), (.20, .05)]), "bumper_black", gap=.003, r=.005, depth=.026, lift=.002)
    s.cut("BUMPER", full([(1.4, .05), (1.4, 1.0), (.62, .86), (.475, .735), (.424, .732), (.215, .626), (.20, .60), (.34, .05)]), "bumper_black", gap=.005, r=.006, depth=.030, lift=.004)
    # ---- the sides
    slides = {"right": "right", "both": "side"}.get(van.side_door, "")                                   # where a sliding door is
    s.handle(-1.397, .857, "side", hinge=1)                                                            # x or y, z, seen from, its hinge's end
    if slides:
        s.handle(-1.769, .863, slides, hinge=-1, lock=False)
    side_windows(s, van, q)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0055, r=.0045, depth=.030)
    behind(s, v, van, q, f, slides, glazed)
    if near:
        s.cut("SILL", s.by("side", [(-wb + .30, .05), (-wb + .30, .2625), (-1.576, .2625), (-.50, .2565), (-.30, .2565), (-.30, .05)], .55), "body", gap=.004, r=.004, depth=.020)
        s.cut("WING", Cut(cutter(np.array([(-.60, .05), (-.60, 1.027), (-.565, 1.021), (-.375, 1.008), (-.358, 1.012), (-.352, 1.055), (-.285, 1.098), (-.255, 1.125), (1.3, 1.125), (1.3, .05)]), SIDE, .55, 1.7), True), "body", gap=.0030, r=.0025, depth=.020)
    s.rest("BODY")
    face(s, v)
    dressed(s, v, q, van, slides)
    # ---- inside and below
    v.lining(s, 1.42, .45)
    wall = back_at(van) + .012
    v.room(s, .38, 1.015, -.36, (-1.02, .37), (-.66, .985, .50), wall, single=True, behind=van.wall, low=.23)
    inside(v, van)
    v.under(s, wb, .326 - RIDE, .79, .425, .905, floor=.36, tail=t + .10, tank=van.power == "engine")
    return v.done(s, RIDE, split, None, [(k, (-1.70 + t + .37) / 2, 1.355, 1.15, .34, None) for k in (1, -1)])


def side_windows(s, van, q):
    """The windows behind the front doors: in the second row's side, or all along."""
    d, t = q.slide, q.tail
    door = rounded([(d + .028, 1.124), (-1.680, 1.106), (-1.706, 1.576), (d + .028, 1.586)], [.03, .045, .045, .03], 5)
    last = rounded([(t + .505, 1.140), (d - .036, 1.125), (d - .036, 1.585), (t + .415, 1.560), (t + .368, 1.263)], [.09, .03, .03, .05, .10], 6)
    for o in {"crew": [door], "half": [door], "glazed": [door, last]}.get(van.form, ()):
        n = len(s.out)
        s.pane("SIDE GLASS", "side", o, band=.030, back=.006, gap=.006, dots=((.006, .0030), (.014, .0020)))
        new = s.out[n:]
        s.out[n:] = [q for p in new for q in (halves(p) if p.name == "SIDE GLASS" and p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p])]


def inside(v, van):
    """A second row's seats, the load floor and its wheel boxes: things stand on them."""
    out, back = v.out, back_at(van)
    if not v.near:
        return
    z, high, w, y = FLOOR + van.floor_up - RIDE, BOX_HIGH - van.floor_up, HALF, BOXES[1 if van.twin else 0]
    if van.form == "crew":
        out += seats([back + .33], (-.42, 0, .42), .47, van.high - .20 - .47)
        out.append(rbox("FLOOR", "interior", (BACK - back + .06, 1.56, .02), ((BACK + back) / 2, 0, .46), 0, 0))
    c, d = -van.wheelbase + BOX - .01, -van.wheelbase - BOX + .01
    for x0, x1, half in ((back, c, w), (c, d, y), (d, van.rear + .34, w), (van.rear + .34, van.rear + .17, .74)):
        out.append(rbox("LOAD FLOOR", "wood", (x0 - x1, 2 * half, .02), ((x0 + x1) / 2, 0, z - .011), 0, 0))
    y += .012
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (c - d, .01, high), (-van.wheelbase, k * y, z + high / 2 - .02), 0, 0), rbox("WHEEL BOX", "grey", (c - d, w - y, .01), (-van.wheelbase, k * (w + y) / 2, z + high - .02), 0, 0)]
        out += [rbox("WHEEL BOX", "grey", (.01, w - y, high), (x, k * (w + y) / 2, z + high / 2 - .02), 0, 0) for x in (c, d)]


# the black corner post, seen from behind (its inner edge follows the door) and from the side
POST = [(.702, .772), (.671, .803), (.669, .950), (.685, 1.090), (.685, 1.170), (.672, 1.290), (.652, 1.410), (.627, 1.512), (.608, 1.600), (.5945, 1.6620), (1.3, 1.6620), (1.3, .772)]
LENS = [(.735, .788), (.690, .812), (.687, .950), (.7025, 1.085), (.7025, 1.172), (.6985, 1.222), (.7335, 1.222), (.7480, 1.170), (.7680, 1.010), (.7850, .860), (.7800, .826)]
CHAMBERS = ((.780, .858, "rear_fog", "rear_fog", "lens_red"), (.861, .934, "reversing", "reversing", "lens_white"), (.937, 1.010, "turn_rear", "indicator", "lens_white"), (1.013, 1.110, "tail", "tail", "lens_red"), (1.113, 1.230, "stop", "stop", "lens_red"))


def behind(s, v, van, q, f, slides, glazed):
    """The side behind the front door and the rear: sliding doors, fuel flap, rail, corner posts with the lamps, rear doors with the plate, bumper."""
    near, t, d, rear = v.near, q.tail, q.slide, van.rear_doors
    if slides:
        s.sunk("DOOR RAIL", s.by(slides, rounded([(d + .002, 1.046), (d + .002, 1.106), (t + .245, 1.110), (t + .226, 1.098), (t + .222, 1.064), (t + .240, 1.054)], [0, 0, .004, .012, .012, .004], 3)), .038, "black", "black", (0, -1 if slides == "side" else 1, 0), gap=.002, r=.003)
        a = np.array([(-1.5715, .267), (-1.5745, .529), (-1.5845, .895), (-1.5955, 1.10), (-1.6295, 1.6465)])                      # (over the front door's rear edge: one joint, no strip between)
        o = np.concatenate([a, through([(-1.90, 1.660), (-2.20, 1.664), (d + .125, 1.661)], .05), through([(d + .100, 1.659), (d + .045, 1.645), (d + .010, 1.610), (d + .003, 1.560)], .012), [(d - .002, 1.30), (d - .008, 1.10), (d - .010, .267)]])
        w = less(o, grown(opening(-q.wb), .000), r=.0005)
        s.panel("SLIDING DOOR", slides, w, gap=.0055, r=.0045, depth=.030)
    x = d - .165
    flap = [(x, 1.024), (x - .185, 1.028), (x - .220, 1.000), (x - .205, .905), (x - .173, .878), (x - .005, .873), (x + .030, .890), (x + .015, .976), (x + .027, 1.008)]
    s.panel("FUEL FLAP", "left", rounded(flap, [.02, .03, .02, .03, .02, .03, .02, .05, .02], 4), gap=.0035, r=.002, depth=.012)
    rear_lamps(s, v, t)
    # ---- the doors, or the gate
    left = [(JOINT, .473), (.655, .473), *EDGE, (.5995, 1.6370), (.450, 1.6415), (.287, 1.6455), (.10, 1.649), (JOINT, 1.650)]
    right = [(JOINT - 1e-4, 1.650), (-.287, 1.6455), (-.450, 1.6415), (-.5995, 1.6370), *[(-y, z) for y, z in EDGE[::-1]], (-.655, .473), (JOINT - 1e-4, .473)]
    radii = [.004, .045, .03, .02, .02, .04, .05, .05, .03, .2, .3, .3, .02, .012, .2, .2, .2, .004]
    gate = [(-.655, .473), *left[1:-1], (0, 1.650), *right[1:-2]]
    if glazed:
        a = rounded([(.058 + JOINT, 1.062), (.602, 1.067), (.626, 1.180), (.577, 1.572), (.058 + JOINT, 1.583)], [.03, .085, .3, .070, .03], 8)
        b = rounded([(-.058 + JOINT, 1.062), (-.058 + JOINT, 1.583), (-.577, 1.572), (-.626, 1.180), (-.602, 1.067)], [.03, .03, .070, .3, .085], 8)
        for o in (a, b) if rear != "gate" else (rounded(np.concatenate([a[a[:, 0] > .3], b[b[:, 0] < -.3]]), 0, 1),):
            s.pane("REAR GLASS", "back", o, band=.040, back=.006, gap=.006, mat="pane", dots=((.006, .0032), (.015, .0022)))
    s.cut("STOP LAMP", s.by("back", [(-.095, 1.598), (.095, 1.598), (.062, 1.630), (-.062, 1.630)]), "lens_red", gap=.003, r=.002, depth=.010, lift=.003) if near else None
    for o in ((left, right) if rear != "gate" else (gate,)):
        r = radii if o is left else radii[::-1] if o is right else 0.0
        s.panel("REAR DOOR", "back", rounded(o, r, 4) if near else o, gap=.0055, r=.0045, depth=.030)
    # ---- the bumper: up to the lamps, forward to the wheel
    for k in ("left", "right"):
        del k
    p = s.cut("REFLECTOR", s.by("backs", rounded([(.592, .334), (.806, .331), (.818, .345), (.592, .357)], .006, 2)), "lens_red", gap=.002, r=.002, depth=.010, lift=.002)
    if p is not None and len(p.T):
        s.out.remove(p)
        for one, n in zip(halves(p), "LR"):
            one = tagged(one, "reflector." + n, "face")
            s.out.append(one), v.lamps.append(lamp_over("reflector." + n, "reflector_red", [one], (-1, 0, 0)))
    if near:
        s.cut("TOW CAP", s.by("back", rect(-.525, .370, -.475, .424, .006, 2)), "bumper_black", gap=.0025, r=.0015, depth=.008)
    s.gone(s.by("back", [(-.60, .0), (.60, .0), (.54, .292), (-.54, .292)], .36))                          # between its corners the skirt is cut up
    s.cut("REAR BUMPER LOWER", Cut(cutter(np.array([(t - .6, .05), (t - .6, .326), (t + .02, .326), (-q.wb - .33, .306), (-q.wb - .20, .05)]), SIDE, -1.7, 1.7)), "bumper_black", gap=.003, r=.005, depth=.026, lift=-.002)
    s.cut("REAR BUMPER", Cut(cutter(np.array([(t - .6, .05), (t - .6, .7685), (t + .150, .7685), (t + .158, .738), (t + .182, .716), (-q.wb - .30, .566), (-q.wb - .20, .05)]), SIDE, -1.7, 1.7)), "bumper_black", gap=.005, r=.006, depth=.026, lift=.004)


def rear_lamps(s, v, t):
    """A black post up each rear corner; in it a slim lamp of five chambers behind one cover."""
    side = [(t - .5, .772), (t + .092, .772), (t + .088, .995), (t + .102, 1.312), (t + .126, 1.500), *through([(t + .133, 1.550), (t + .128, 1.595), (t + .108, 1.632), (t + .068, 1.655)], .015), (t - .5, 1.6620)]
    lens_, lamps, lens = rounded(LENS, .006, 2), [], []
    c = s.by("backs", lens_, .30)
    for z0, z1, nm, kind, mat in CHAMBERS:
        band = cutter(rect(t - 1, z0, t + 1, z1, 0, 1), SIDE, -1.7, 1.7)(0)
        p = s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0, b=band: c.one(min(off, 0)) ^ b, True), mat, gap=0, r=.0012, depth=.006, lift=.003)
        p.name = "TAIL LAMP LENS"
        lens.append((p, nm, kind))
    s.sunk("TAIL LAMP BOWL", c, .050, "bezel", "bezel", (1, -.40, 0), .92, cut=False)
    s.cut("CORNER TRIM", s.wrap(POST, side, True), "gloss", gap=.0045, r=.003, depth=.018, lift=.001)
    for p, nm, kind in lens:
        v.out.remove(p)
        z0, z1 = next(r[:2] for r in CHAMBERS if r[2] == nm)
        glow = []
        if v.near:                                                                               # behind the cover: a bright bowl for each chamber
            m = (max(z0, .80) + min(z1, 1.21)) / 2
            P, N = s.line([(np.interp(m, [.80, .95, 1.09, 1.21], [.735, .731, .728, .718]), m)], "back")
            n = np.array([-1.0, .40, 0]) / math.hypot(1, .40)
            glow.append(tagged(dress(s.S, "TAIL LAMP REFLECTOR", "reflector", P[0] - n * .024, n, (.036 if m > 1.1 else .066, (min(z1, 1.215) - max(z0, .79)) * .88, .008), .003), nm + ".L", "reflector"))
        for q, k, fn in zip(halves(p), "LR", ("left", "right")):
            mine = [tagged(q, f"{nm}.{k}", "lens" if v.near else "face")]
            mine += glow if k == "L" else [tagged(g.mirrored(), f"{nm}.R") for g in glow]
            v.out += mine
            lamps.append(lamp_over(f"{nm}.{k}", kind, mine[:1], (-1, 0, 0), **({"function": fn} if kind == "indicator" else {})))
    v.lamps += lamps


# --------------------------------------------------------------------------------------------- the face, the things on the sheet
def face(s, v):
    """The lamps' insides, the grille, the intake, the bumper's things. The pattern and the light's shape are our own, as on the large van."""
    out, near = v.out, v.near
    L, lamps = [], []
    at = lambda y, z, back: s.line([(y, z)], "front")[0][0] - [back, 0, 0]                                          # noqa: E731
    for nm, kind, y, z, r, back in (("dipped.L", "dipped", .737, .7735, .031, .072), ("main.L", "main", .634, .7660, .031, .058)):
        c = at(y, z, back)
        L += bowl("HEAD LAMP", nm, c, r, .8 * r, 1, True)
        lamps.append(round_lamp(nm, kind, c, r))
        if near:                                                                                 # the plate round each lens, a bright ring in it
            n = 32 if v.close else 18
            M = m3.CrossSection([rect(y - .050, z - .041, y + .050, z + .041, .012, 3)]) - cross(circle(y, z, r + .003, n))
            L.append(solid("HEAD LAMP MASK", "bezel", prism(M, FRONT, c[0] - .012, c[0] + .008), 40))
            M = cross(circle(y, z, r + .0075, n)) - cross(circle(y, z, r + .002, n))
            L.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, c[0] - .012, c[0] + .015), 40))
    if near:
        P, N = s.ring(LAMP_EYES, "front", 60 if v.close else 24)
        L.append(bar("HEAD LAMP MASK", "chrome", P - N * .019, [(-.012, -.001), (.003, -.001), (.003, .004), (-.012, .004)], N, closed=True))

    def ribbon(nm, kind, yz, high, back, mat, fn="", tag="DAY LIGHT"):
        """A flat guide of light let into the trim, its ends closed."""
        P, N = s.line(yz if near else yz[::max(1, len(yz) - 1)], "front")
        b = high / 2 if near else max(high / 2, .010)
        if near:
            L.append(bar("HEAD LAMP MASK", "chrome", P - N * back, [(-.010, -b - .003), (.0015, -b - .003), (.0015, b + .003), (-.010, b + .003)], N))
        g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if near else "face")
        L.append(g), lamps.append(lamp_over(nm, kind, [g], function=fn))
    # our own light: a line under the upper edge that drops at its outer end; three short strokes under the lenses; under them the indicator
    ribbon("drl.L", "daytime", through([(.505, .8025), (.580, .8145), (.690, .8335), (.780, .8465), (.812, .8465), (.8225, .8330), (.8225, .7750)], .02), .010, .008, "white_lamp")
    for k, y in enumerate((.568, .640, .712)):
        ribbon(f"position_{k}.L", "front_position", [(y, .7135 + .0015 * k), (y + .027, .7140 + .0015 * k), (y + .054, .7145 + .0015 * k)], .006, .012, "white_lamp", tag="POSITION LAMP")
    ribbon("turn_front.L", "indicator", through([(.530, .7120), (.590, .7000), (.660, .6915), (.720, .6910), (.795, .6990)], .03), .013, .013, "lens_amber", "left", "INDICATOR")
    if near:
        P, N = s.line([(.352, .826)], "side")
        L.append(dress(s.S, "HEAD LAMP REFLEX", "reflex_amber", P[0] - N[0] * .018, N[0], (.040, .020, .008), .004))
    v.pair(L, lamps)
    # the grille: a frame, one broad blade, upright fins behind it, the cooler
    blade = [(-.030, -.013), (-.006, -.020), (.004, -.012), (.006, .004), (-.002, .016), (-.030, .012)]
    s.across("GRILLE BLADE", "gloss", BAND, (.757,), blade, .010)
    if near:
        s.across("GRILLE LINE", "alu", BAND, (.7415,), [(-.004, -.0025), (.0015, -.0025), (.0015, .0025), (-.004, .0025)], .0075, short=.004)
        P, N = s.ring(BAND, "front", 120 if v.close else 40)
        out.append(bar("GRILLE FRAME", "gloss", P, [(-.045, -.002), (.003, -.002), (.005, .002), (.004, .008), (-.003, .011), (-.045, .008)], N, closed=True))
    s.upright("GRILLE FIN", "black", grown(BAND, -.008), [k * .040 for k in range(-11, 12)], [(-.018, -.003), (.0, -.002), (.0, .002), (-.018, .003)], .036)
    s.cooler(BAND, .066)
    P, _N = s.line([(0, .757)], "front")
    n = np.array([1.0, 0, .34]) / math.hypot(1, .34)
    at_ = P[0] + n * .008
    out.extend(fr_badge(at_, n, .112, v.close) if near else [replace(p, name="GRILLE MARK") for p in fr_badge(at_, n, .112, near)])
    if near:
        c, d = n[0], n[2]
        out.append(revolve("BADGE FOOT", "black", [(0, .046), (.056, .046), (.060, .040), (.060, 0)], 28, "x").moved([[c, 0, -d], [0, 1, 0], [d, 0, c]], at_ - n * .050))
    # the lower face: rows of short bars, each row half a step on
    slat = [(-.026, -.0045), (.000, -.0055), (.004, 0), (.000, .0045), (-.026, .0035)]
    rows = (.300, .336, .372)                                                               # (Traffic draws the first and the last)
    s.across("INTAKE SLAT", "black", INTAKE, rows, slat, .004)
    if near:
        for k, (z0, z1) in enumerate(zip((.270, *rows), (*rows, .412))):
            for y in np.arange(-.62 + .055 * (k % 2), .63, .110):
                if span_at(INTAKE, y, (z0 + z1) / 2):
                    zz = np.linspace(z0, z1, 3)
                    x = s.front_x(np.full(3, y), zz) - .006
                    out.append(bar("INTAKE SLAT", "black", np.stack([x, np.full(3, y), zz], 1), [(-.020, -.0035), (.000, -.0028), (.000, .0028), (-.020, .0035)], [1.0, 0, 0]))
        x = float(s.front_x(0, .345))
        out.append(rbox("RADAR COVER", "gloss", (.012, .105, .080), (x - .004, 0, .343), .006, 1))
    s.across("INTAKE SLAT", "black", SLOT, (.567,), [(-.018, -.0035), (0, -.0035), (0, .0035), (-.018, .0035)], .026)
    s.cooler(INTAKE, .075)
    x = float(s.front_x(0, .478)) + .012
    out.append(plate("PLATE PANEL", "bumper_black", rounded([(-.300, .418), (.300, .418), (.290, .536), (-.290, .536)], .012, 3), FRONT, x - .055, x, .005))
    out.extend(number_plate(np.array([x, 0, .478]), np.array([1.0, 0, 0])))
    L, lamps = [], []
    P, N = s.line([(.742, .362)], "front")
    n = N[0]
    u = np.cross([0, 0, 1.0], n) / np.linalg.norm(np.cross([0, 0, 1.0], n))
    disc = [(0, .004), (.022, .003), (.036, -.001), (.0405, -.006), (.0405, -.020)] if near else [(0, .002), (.0405, -.002), (.0405, -.012)]
    p = tagged(revolve("FOG LAMP", "lens_white", disc, 40 if v.close else 20 if near else 10, "x").moved(np.stack([n, u, np.cross(n, u)], 1), P[0] - n * .014), "fog.L", "face")
    L.append(p), lamps.append(lamp_over("fog.L", "front_fog", [p], (1, 0, 0)))
    if near:
        for y, z in ((.300, .474), (.721, .493)):
            L.append(sensor(s, y, z, "front", .006))
    v.pair(L, lamps)


def span_at(o, y, z):
    """Whether (y, z) lies well inside an outline."""
    return float(poly_sd(np.array([[y, z]]), np.asarray(o, float))[0]) < -.016


def sensor(s, y, z, look, up):
    """A parking sensor: a small round cap in the bumper."""
    P, N = s.line([(y, z)], look)
    u = np.cross([0, 0, 1.0], N[0])
    u = u / np.linalg.norm(u)
    return revolve("PARK SENSOR", "gloss", [(0, .003), (.0095, .0024), (.0115, -.006)], 18, "x").moved(np.stack([N[0], u, np.cross(N[0], u)], 1), P[0] + N[0] * up)


def dressed(s, v, q, van, slides):
    """What sits on the sheet: seals, rail, hinges, mirrors, wipers, plate, aerial, high stop lamp."""
    out, near, t, d = v.out, v.near, q.tail, q.slide
    s.strip("BELT SEAL", "black", [(x, np.interp(x, [-1.40, -.72], [1.0745, 1.0385])) for x in np.linspace(-1.400, -.735, 10)], [(-.010, -.009), (.004, -.008), (.007, 0), (.004, .008), (-.010, .009)], "side")
    if slides:
        s.strip("DOOR RAIL BAR", "alu", [(x, np.interp(x, [t + .25, d], [1.0895, 1.0855])) for x in np.linspace(t + .262, d - .030, 12)], [(-.034, -.010), (-.010, -.010), (-.010, .010), (-.034, .010)], slides)
    L = []
    for z in () if van.rear_doors == "gate" else (.582, 1.138) if near else (1.138,):
        e = float(np.interp(z, [p[1] for p in EDGE], [p[0] for p in EDGE]))
        P, N = s.line([(e - .021, z)], "back")
        Q, M = s.line([(e + .0125, z)], "back")
        m = np.array([(P[0][0] + Q[0][0]) / 2, e + .003, z])
        nn = np.array([-1.0, .35, 0]) / math.hypot(1, .35)
        L += [dress(s.S, "REAR DOOR HINGE", "body", P[0] + N[0] * .004, N[0], (.034, .052, .011), .004), dress(s.S, "HINGE PLATE", "body", Q[0] + M[0] * .005, M[0], (.018, .052, .011), .004),
              bar("HINGE PIN", "body", [m + nn * .011 - [0, 0, .031], m + nn * .011 + [0, 0, .031]], np.stack([.0070 * np.cos(np.arange(10) * math.pi / 5), .0070 * np.sin(np.arange(10) * math.pi / 5)], 1), nn)]
        if near:
            L += [revolve("HINGE BOLT", "alu", [(0, .005), (.0055, .0045), (.0065, 0)], 10, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0] + np.array([-.008, -.006, h])) for h in (-.014, .014)]
        if van.rear_doors == "wide":                                                             # opens round to the side: a long arm over the corner
            a, b = s.line([(e + .012, z), (e + .040, z)], "back"), s.line([(t + .16, z), (t + .27, z)], "side")
            L.append(bar("HINGE ARM", "body", np.concatenate([a[0] + a[1] * .016, b[0] + b[1] * .014]), [(-.004, -.024), (.004, -.024), (.004, .024), (-.004, .024)], np.concatenate([a[1], b[1]])))
    if L:
        v.pair(L)
    mirrors(s, v)
    rear(s, v, t, van)
    if near:
        wipers(s, v)
        x = t + .355
        z = float(s.line([(x + .05, 0)], "roof")[0][0][2])
        out.append(fin(x, z, v.close))
        P, N = s.line([(0, 1.490)], "screen")                                                       # the sensors behind the print, over the mirror
        out.append(dress(s.S, "SENSOR BOX", "dark", P[0] - N[0] * .045, N[0], (.20, .10, .050), .012))
        out.append(dress(s.S, "SENSOR BOX LENS", "gloss", P[0] - N[0] * .015, N[0], (.028, .028, .008), .004))
        P, N = s.line([(-.415, .758)], "side")                                                      # a small stud in the wing
        n = N[0]
        u = np.cross([0, 0, 1.0], n) / np.linalg.norm(np.cross([0, 0, 1.0], n))
        v.pair([revolve("WING STUD", "gloss", [(0, .0035), (.010, .0030), (.0145, .0012), (.0150, -.004)], 20, "x").moved(np.stack([n, u, np.cross(n, u)], 1), P[0])])


def fin(x, z, close):
    """The aerial: a fin on the roof, its foot at x (rear) … x + 0.2."""
    rows, n, V, T = 7 if close else 5, 20 if close else 12, [], []
    for k in range(rows):
        q = k / (rows - 1)
        a, b, w = x + .002 + .030 * q ** 2, x + .205 - .125 * q ** 1.6, .024 * (1 - q) ** .8 + .0045
        g = np.linspace(0, 2 * math.pi, n, endpoint=False)
        c = np.cos(g)
        V.append(np.stack([(a + b) / 2 + (b - a) / 2 * c, w * np.sin(g) * (1 - .35 * c), np.full(n, z - .012 + .072 * q)], 1))
    i, j = np.arange(n), (np.arange(n) + 1) % n
    for k in range(rows - 1):
        T += [np.stack([k * n + i, k * n + j, (k + 1) * n + j], 1), np.stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i], 1)]
    T.append(np.stack([np.full(n - 2, 0), np.arange(1, n - 1), np.arange(2, n)], 1) + (rows - 1) * n)
    from ..kit import part
    return part("AERIAL", "gloss", np.concatenate(V), np.concatenate(T), 50)


def mirrors(s, v):
    """One closed housing on a short foot in the window's corner; the indicator lies in its front."""
    near, L, lamps = v.near, [], []
    x, y = (-.765, -.605), (.876, 1.048)
    core, rim = v.mirror_shell("MIRROR", "black", x, y, None, .30, (.022, .020, .030, .055, .040), [(.876, 1.082), (1.044, 1.086), (1.048, 1.150), (1.010, 1.204), (.876, 1.224)])                # its top falls away outwards
    L.append(core)
    o = rim[:, 1:]
    L += v.glass_in(rim, .011, .006)
    lean = np.polyfit(o[:, 0], rim[:, 0], 1)
    tt = np.asarray(m3.triangulate([o]), int)
    V = np.stack([np.polyval(lean, o[:, 0]) + .010, o[:, 0], o[:, 1]], 1)
    n = np.cross(V[tt[:, 1]] - V[tt[:, 0]], V[tt[:, 2]] - V[tt[:, 0]])
    L.append(Part("MIRROR", "black", V, tt if n[:, 0].sum() < 0 else tt[:, ::-1], np.tile([-1.0, 0, 0], (len(V), 1))))
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(core.V.tolist(), core.T.tolist())
    hits = [h for h in (tree.ray_cast((1.0, float(a), 1.108), (-1, 0, 0)) for a in np.linspace(.930, 1.036, 9 if near else 3)) if h[0] is not None]
    band = bar("MIRROR INDICATOR", "lens_white", [tuple(h[0] + (.001 if near else .008) * h[1] * (1 if h[1].x > 0 else -1)) for h in hits], [(-.010, -.0070), (.001, -.0070), (.0022, -.004), (.0022, .004), (.001, .0070), (-.010, .0070)],
               [tuple(h[1]) if h[1].x > 0 else tuple(-h[1]) for h in hits])
    P, N = s.line([(-.640, 1.066)], "side")
    P, N = P[0], N[0]                                                                             # a flat arm that runs on under the housing, a piece of its own
    L.append(bar("MIRROR ARM", "black", through([P - N * .012, P + N * .020 + [-.002, 0, -.004], [-.668, .915, 1.0595], [-.690, .985, 1.0615]], .03), [(-.010, -.058), (-.017, -.046), (-.017, .036), (-.006, .046), (.010, .046), (.017, .034), (.017, -.050), (.010, -.058)],
                 np.array([0, 0, 1.0])))
    L.append(dress(s.S, "MIRROR FOOT", "black", P + N * .006 + [0, 0, 0], N, (.150, .062, .022), .010))
    band = tagged(band, "turn_mirror.L", "face")
    L.append(band)
    lamps.append(lamp_over("turn_mirror.L", "indicator", [band], (1, 0, 0), function="left"))
    v.pair(L, lamps)


def rear(s, v, t, van):
    """The bar over the plate with the two lamps that shine on it, plate, high stop lamp, badge, sensors."""
    out, near = v.out, v.near
    y0, y1 = (-.055, .588) if van.rear_doors != "gate" else (-.335, .335)
    mid = (y0 + y1) / 2
    P, _N = s.line([(y, .973) for y in np.linspace(y0 + .006, y1 - .006, 17 if near else 3)], "back")
    P = np.concatenate([P[:1] + [[.026, -.006, 0]], P, P[-1:] + [[.026, .006, 0]]])
    out.append(bar("PLATE VISOR", "bumper_black", P, [(-.022, -.026), (.016, -.030), (.024, -.022), (.019, .014), (.010, .026), (-.022, .028)], np.array([-1.0, 0, 0])))
    G = s.line([(mid + q, .856 + h) for q in (-.262, 0, .262) for h in (-.055, 0, .055)], "back")[0]
    n = np.array([-1.0, (G[8] - G[2])[0] / (G[8] - G[2])[1], 0])                                    # it lies along the door, which bends round there
    n = n / np.linalg.norm(n)
    c = np.array([(G[1] + G[7])[0] / 2, mid, .856])
    c = c + n * (np.max((G - c) @ n) + .001)
    R = np.stack([-n, np.cross([0, 0, 1.0], -n), [0, 0, 1.0]], 1)
    out.append(rbox("PLATE HOLDER", "black", (.012, .500, .100), (0, 0, 0), .002, 1).moved(R, c + n * -.004))
    out.extend(number_plate(c + n * .001, n))
    for tag, y in (("L", mid + .13), ("R", mid - .13)):
        p, a = lamp_box("PLATE LAMP", f"plate.{tag}", "plate", (.012, .055, .006), s.line([(y, .944)], "back")[0][0] + [-.012, 0, -.003], (.30, 0, -.95), .002, "white_lamp")
        out.append(p), v.lamps.append(a)
    mine = [p for p in out if p.name == "STOP LAMP"]
    if mine:
        p = mine[0]
        p.name = "HIGH STOP LAMP"
        tagged(p, "stop_high", "face")
    else:
        P, N = s.line([(0, 1.614)], "back")
        p = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .003, N[0], (.17, .028, .008), .003), "stop_high", "face")
        out.append(p)
    v.lamps.append(lamp_over("stop_high", "stop", [p], (-1, 0, 0)))
    if near:
        y, z = (-.255, .914) if van.rear_doors != "gate" else (.470, .914)
        P, N = s.line([(y, z)], "back")
        out.extend(fr_badge(P[0], N[0], .085, v.close))
        v.pair([sensor(s, a, .402, "back", .005) for a in (.250, .655)])


def wipers(s, v):
    """Two wipers at rest: their feet in the shelf, blades lying on the glass along its lower edge, tips towards the kerb."""
    L = []
    for y, tip in ((.555, -.090), (-.110, -.665)):
        blade = through([(y - .040, 1.046), ((y + tip) / 2, 1.049), (tip, 1.057)], .06)
        b, bn = s.line(blade, "screen")
        b = b - bn * .008
        L.append(bar("WIPER BLADE", "black", b + bn * .012, [(.008, -.006), (.008, .006), (.000, .008), (-.012, .0015), (-.012, -.0015), (.000, -.008)], bn))
        k = len(b) // 2
        f = np.array([-.046 - foot(y), y, .985])
        L.append(revolve("WIPER FOOT", "black", [(0, .028), (.012, .027), (.017, .018), (.018, 0)], 18, "z").moved(t=f))
        c = b[k] + bn[k] * .021
        e = b[max(k - 4, 1)] + bn[max(k - 4, 1)] * .021
        L.append(bar("WIPER ARM", "black", through([f + [0, 0, .018], f + [-.010, -.050, .030], e, c], .03), [(-.004, -.008), (.003, -.007), (.0045, 0), (.003, .007), (-.004, .008)], [.7, 0, .7]))
    v.out += L


def distant(v):
    """The small van for further away than Traffic (from 70 m): at most 1,000 triangles without its wheels."""
    return far_off(make, v, gap=.010)


def seam(v):
    back = back_at(v)
    d = Rows(v.wheelbase).slide
    return VanSeam(front=.90, width=1.86, back=back, floor=FLOOR, half=HALF, half_top=.66, tail=round(v.rear + .13, 4), side=(-1.625, round(d + .02, 4)), boxes=BOXES, arch=BOX,
                   top=(-1.55, round(v.rear + .33, 4), .58), mounts={"bumper": Mount((.90, 0.0, .55), (1.0, 0.0, 0.0), .83, .25)})


# --------------------------------------------------------------------------------------------- what of it can be changed for another part (task 0903a)
TAGS = ("van", "now", "new", "small")
up = lambda o, d=RIDE: [(round(float(a), 3), round(float(b) + d, 3)) for a, b in o]                                              # noqa: E731  (an outline of the drawing on the finished van)
SPOT = {"bumper": (.890, 0, .540), "foglamps": (.683, .742, .424), "headlamps": (.618, .660, .828), "grille": (.793, 0, .819), "mirrors": (-.63, .813, 1.150), "handles": (-1.397, .904, .919), "steps": (-1.38, .890, .310),
        "arches": (0, .915, .372), "railcover": (-2.905, .858, 1.140), "rearbumper": (-3.605, 0, .450), "taillamps": (-3.440, .735, 1.140), "plateholder": (-3.502, .278, .960)}
NOSE = ((0, 0), (.2, -.005), (.3, -.015), (.4, -.025), (.5, -.042), (.6, -.085), (.65, -.121), (.7, -.166), (.75, -.216), (.8, -.275), (.85, -.363), (.88, -.454), (.9, -.534))
BUMPER = [(0, .235), (.55, .235), (.80, .250), (.895, .280), (.915, .42), (.915, .690), (.872, .775), (.838, .735), (.705, .728), (.617, .738), (.527, .757), (.458, .771), (0, .768)]
TAIL = ((0, 0), (.4, -.018), (.6, -.040), (.75, -.062), (.8, -.071), (.85, -.176), (.88, -.334), (.9, -.633))


def _both(table):
    """The same to both sides of the middle."""
    return tuple((-y, d) for y, d in table[:0:-1]) + tuple(table)


def _rear(i):
    """At the rear end, wherever that is."""
    x, y, z = SPOT[i]
    return dict(at=SPOT[i], look="rear", tags=TAGS, sized=lambda v: {"at": (round(x + v.rear + 3.610, 4), 0.0 if i == "plateholder" and v.rear_doors == "gate" else y, z)})


def _arch_edge(d0=-.012, d1=.046, low=.31):
    """A wheel arch's edge from the wheel's middle: from ``d0`` outside the opening to ``d1``."""
    c = (cross(grown(ARCH, d1)) - cross(grown(ARCH, d0))) ^ cross(rect(-1, low, 1, 1.2))
    return tuple(about(SPOT["arches"], up(max(c.simplify(.002).to_polygons(), key=len)), "side"))


def _steps(v):
    a, b = -.52, -v.wheelbase + .52
    return {"at": (round((a + b) / 2, 4), *SPOT["steps"][1:]), "outline": corners(round((b - a) / 2, 4), -.045, round((a - b) / 2, 4), .045)}


def _rail(v):
    q = Rows(v.wheelbase, -v.rear - v.wheelbase)
    a, b = q.tail + .224, q.slide
    x = round((a + b) / 2, 4)
    return {"at": (x, *SPOT["railcover"][1:]), "outline": tuple(about((x, 0, SPOT["railcover"][2]), up([(b, 1.046), (b, 1.106), (a, 1.110), (a, 1.054)]), "side"))}


def _handles(v):
    side = {"right": "right", "both": True}.get(v.side_door)
    return {"also": (Also((-1.769, SPOT["handles"][1], .925), side),)} if side else {}


SLOTS = (
    Slot("bumper", SPOT["bumper"], tuple(about(SPOT["bumper"], [*BUMPER, *[(-y, z) for y, z in BUMPER[::-1] if y]])), drawn=("BUMPER", "INTAKE", "PLATE PANEL", "PARK SENSOR@front", "TOW CAP@front", "RADAR COVER", "GRILLE PANEL", "NUMBER PLATE@front"), room=(.24, .10),
         corner=(.36, .80), tags=TAGS, bow=_both(NOSE), lean=((-.30, -.075), (-.269, -.055), (-.218, -.005), (-.167, 0), (.036, -.002), (.087, -.007), (.138, -.020), (.189, -.045), (.24, -.075))),
    Slot("foglamps", SPOT["foglamps"], corners(-.050, -.050, .050, .050), drawn=("FOG LAMP",), pair=True, inside="bumper", room=(.10, .04), tags=TAGS, bow=((-.06, .059), (0, 0), (.06, -.070))),
    Slot("headlamps", SPOT["headlamps"], tuple(about(SPOT["headlamps"], up([(.462, .711), (.527, .698), (.617, .680), (.660, .672), (.705, .671), (.790, .680), (.846, .705), (.858, .785), (.846, .863), (.784, .859), (.691, .844), (.576, .824), (.481, .811)]))),
         drawn=("HEAD LAMP", "DAY LIGHT", "POSITION LAMP", "INDICATOR"), pair=True, room=(.20, .06), form="city_van", corner=(.25, .50), tags=TAGS,
         bow=((-.20, .102), (-.12, .071), (-.04, .029), (0, 0), (.04, -.035), (.08, -.078), (.12, -.131), (.16, -.194), (.20, -.269)), lean=((-.11, .088), (-.055, .042), (0, 0), (.055, -.035), (.11, -.077))),
    Slot("grille", SPOT["grille"], tuple(about(SPOT["grille"], up(BAND))), drawn=("GRILLE", "BADGE@front"), room=(.16, .07), tags=TAGS, bow=_both(((0, 0), (.16, -.008), (.24, -.016), (.32, -.030), (.40, -.048), (.48, -.074))), lean=((-.055, .032), (0, 0), (.055, -.033))),
    Slot("mirrors", SPOT["mirrors"], corners(-.20, -.10, .08, .15), look="side", drawn=("MIRROR",), pair=True, open=False, room=(.05, .30), tags=TAGS, bow=((-.2, .014), (0, 0), (.2, -.012)), lean=((-.10, .024), (-.05, .010), (0, 0), (.15, -.026))),
    Slot("handles", SPOT["handles"], corners(-.17, -.070, .17, .070), look="side", drawn=("DOOR HANDLE@side", "DOOR LOCK@side"), pair=True, open=False, room=(.05, .09), tags=TAGS, sized=_handles, lean=((-.09, .010), (0, 0), (.09, -.015))),
    Slot("steps", SPOT["steps"], corners(-.86, -.045, .86, .045), look="side", pair=True, open=False, room=(.35, .20), tags=TAGS, sized=_steps, label="Side step", lean=((-.03, -.007), (0, 0), (.06, .009))),
    Slot("arches", SPOT["arches"], _arch_edge(), look="side", pair=True, open=False, room=(.012, .07), tags=TAGS, sized=lambda v: {"also": (Also((-v.wheelbase, *SPOT["arches"][1:])),)}),
    Slot("railcover", SPOT["railcover"], corners(-.37, -.03, .37, .03), look="side", drawn=("DOOR RAIL",), pair="right", room=(.07, .05), tags=TAGS, only={"side_door": ("right", "both")}, sized=_rail,
         bow=((-.4, -.044), (-.3, -.023), (-.2, -.010), (0, 0), (.4, .005))),
    Slot("rearbumper", outline=tuple(about(SPOT["rearbumper"], sym([(0, .285), (.80, .285), (.895, .300), (.905, .830), (.712, .830), (.712, .560), (.668, .522), (0, .522)]))), drawn=("REAR BUMPER", "REFLECTOR", "PARK SENSOR@rear", "TOW CAP@rear"), room=(.16, .34),
         corner=(.12, .62), must=("reflector_red",), bow=_both(TAIL), lean=((-.165, -.140), (-.14, -.080), (-.10, -.030), (-.06, -.014), (-.02, 0), (.02, -.002), (.06, -.030), (.10, -.082), (.30, -.070), (.38, -.090)), **_rear("rearbumper")),
    Slot("taillamps", outline=tuple(about(SPOT["taillamps"], up(LENS))), drawn=("TAIL LAMP",), pair=True, room=(.12, .06), form="city_van_rear", must=("tail", "stop", "indicator", "reversing", "rear_fog"),
         bow=((-.06, .013), (-.02, .006), (0, 0), (.02, -.009), (.04, -.023), (.06, -.042)), lean=((-.31, .016), (-.155, .011), (0, 0), (.10, -.015), (.31, -.065)), **_rear("taillamps")),
    Slot("plateholder", outline=corners(-.360, -.112, .360, .112), drawn=("NUMBER PLATE@rear", "PLATE HOLDER", "PLATE VISOR", "PLATE LAMP"), open=False, room=(.045, .08), bow=((-.36, .009), (-.12, .006), (0, 0), (.12, -.010), (.36, -.037)), lean=(), **_rear("plateholder")),
)
# lengths, wheelbases and what is sold with what: tasks/0887/REF-vans.md, type 1. Roof loads and empty weights are estimates
MODULE = VanType("city", "Small city van", make, seam=seam, waist=lambda v: .95,
                 steps=(Step("l1", 2.755, 4.500), Step("l2", 2.970, 4.853)), roofs={"low": Roof(1.82, .10)}, forms={"closed": 7, "crew": 1.5, "glazed": 3}, rears=("doors", "glass", "gate", "wide"), drives=("front", "four"),
                 tyre=(.326, .205, .2150), track=(.79, .79), rims=("cover", "steel"), gross={"front": 2.25, "four": 2.30}, kerb=1.46, seats=2, usual={"length": "l1"}, often=3, about="A small van for town, two lengths", slots=SLOTS)
