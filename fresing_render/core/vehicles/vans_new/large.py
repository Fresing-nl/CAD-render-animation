"""The large van of today (task 0887b): 5.99 – 7.39 m, two wheelbases, three roofs, closed, crew, glazed and as a chassis cab. Our own badge, grille and light."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from ..slots import Also, Slot, about, corners
from ..spec import Rule
from ..van_frame import OPEN, Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_people import _windows
from .. import van_full
from ..van_kit import (FRONT, SIDE, TOP, far_off, resample, Cut, Form, Part, Pressed, Sheet, Van, bar, bowl, circle, cross, curve, cutter, dress, fr_badge, grown, grown_cut, halves, join, lamp_box, lamp_over, less, m3,
                       number_plate, part, plate, poly_sd, prism, rbox, rect, revolve, round_lamp, rounded, smoothstep, soft_box, solid, sym, tagged, through, tube)
from ..van_people._seat import seats


@dataclass(frozen=True)
class Rows:
    """What changes from length to length and from roof to roof: numbers of the drawing, never a stretch."""
    wb: float = 3.640                        # wheelbase
    over: float = 1.253                      # from the rear axle to the rear doors
    high: int = 1                            # 0 the low roof, 1 the high one, 2 the extra-high one

    @property
    def tail(self):
        return -self.wb - self.over


ROOF = {1: ([(-.80, 2.232), (-1.051, 2.370), (-1.22, 2.430), (-1.40, 2.460), (-1.75, 2.473)], [(1.05, 2.473), (.45, 2.445), (.16, 2.412)]),
        0: ([(-.689, 2.124), (-.850, 2.186), (-.989, 2.222), (-1.150, 2.241), (-1.379, 2.250), (-1.80, 2.254)], [(1.05, 2.246), (.50, 2.218), (.16, 2.185)]),
        2: ([(-.80, 2.232), (-1.051, 2.385), (-1.30, 2.520), (-1.55, 2.612), (-1.85, 2.664), (-2.25, 2.681)], [(1.05, 2.681), (.45, 2.653), (.16, 2.620)])}
TOP_AT = {0: 2.254, 1: 2.473, 2: 2.681}
RIDE = .05                                                                                                    # the van half loaded stands this much higher than the sheet draws it


def form(q: Rows) -> Form:
    t = q.tail
    front, rear = ROOF[q.high]
    top = TOP_AT[q.high]
    nose = [(.80, .268, .03, .02), (.955, .292, .03, .015), (.979, .345, .05, .012), (.984, .45, .06), (.985, .58, .06), (.978, .69, .06), (.958, .79, .06), (.922, .905, .055), (.878, 1.010, .05, .02), (.842, 1.076, .05, .02),
            (.803, 1.116, .05), (.741, 1.164, .05), (.650, 1.218, .05), (.45, 1.312, .05), (.265, 1.396, .05, .008), (.158, 1.396, .05, .008), (-.10, 1.632, .06), (-.35, 1.861, .06), (-.575, 2.058, .06)]
    out = nose + [(x, z, .06) for x, z in front] + [(t + a, z, .06) for a, z in rear]
    drop = 0 if q.high else .225
    doors = [(t + .085 + (.04 if q.high == 2 else 0), 2.385 - drop + (.20 if q.high == 2 else 0), .07, .018), (t + .062, 2.20 - drop, .07)] + [(t + .032, 1.76, .075), (t + .018, 1.37, .08), (t + .004, 1.10, .08), (t, .75, .08), (t + .006, .45, .08), (t + .03, .32, .05, .015)]
    out += doors + [(t + .30, .285, .03), (-q.wb, .265, .03), (-1.5, .262, .03), (.2, .262, .03)]
    low = [(0, 0), (.30, .003), (.46, .012), (.56, .030), (.63, .060), (.72, .125), (.80, .195), (.88, .262), (.93, .312), (.96, .380), (1.0, .56)]
    foot = [(0, 0), (.30, .010), (.50, .038), (.60, .060), (.70, .090), (.783, .125), (.851, .165), (.897, .205), (.95, .30), (1.0, .42)]
    head = [(0, 0), (.21, .006), (.443, .031), (.60, .065), (.70, .099), (.784, .137), (.83, .165), (.88, .235), (.95, .36)]
    half = [(.24, .955), (.30, .972), (.38, .981), (.50, .986), (.65, .989), (.85, .992), (1.0, .993), (1.15, .992), (1.24, .988), (1.31, .976), (1.36, .967), (1.48, .957), (1.70, .930), (2.05, .889), (2.17, .871), (2.30, .849), (2.42, .824), (2.50, .806), (2.70, .770)]
    return Form(out, [(1.10, low), (1.40, foot), (2.05, head)], half, [(t + .02, .070), (t + .30, .046), (t + .62, .026), (t + 1.3, .004), (t + 1.6, 0)], (top - .25, .055))


# --------------------------------------------------------------------------------------------- outlines read from the drawing
ARCH = [(.441, .10), (.442, .271), (.439, .350), (.418, .461), (.395, .524), (.363, .587), (.319, .646), (.261, .698), (.187, .740), (.095, .767), (-.010, .777),
        (-.116, .767), (-.206, .739), (-.280, .698), (-.338, .646), (-.380, .587), (-.410, .524), (-.428, .462), (-.441, .351), (-.441, .10)]
WS = sym(np.concatenate([through([(0, 1.3985), (.45, 1.4005), (.70, 1.400), (.893, 1.397)], .05), through([(.908, 1.413), (.905, 1.47), (.895, 1.60), (.876, 1.79), (.861, 1.955)], .03),
                     through([(.855, 1.990), (.844, 2.017), (.824, 2.037), (.792, 2.0485)], .010), through([(.70, 2.0555), (.45, 2.0645), (.20, 2.0685), (0, 2.0695)], .05)]))
DOOR = np.concatenate([[(-1.462, .300), (-.562, .300), (-.555, .307)], through([(-.555, .420), (-.533, .530), (-.478, .650), (-.400, .755), (-.300, .838)], .02), [(-.278, .856)], [(-.272, 1.10), (-.274, 1.30)],
                       through([(-.273, 1.470), (-.292, 1.535), (-.310, 1.592), (-.342, 1.641)], .012), through([(-.440, 1.737), (-.536, 1.829), (-.684, 1.950), (-.760, 1.995), (-.839, 2.029), (-.923, 2.053), (-1.046, 2.074), (-1.211, 2.087), (-1.440, 2.094)], .02), [(-1.462, 2.094)]])
arc = lambda *pts: through(list(pts), .015)                                                                   # noqa: E731
FRAME = np.concatenate([[(-1.253, 1.329), (-.518, 1.308), (-.504, 1.322), (-.441, 1.664)], arc((-.447, 1.681), (-.663, 1.884), (-.740, 1.936), (-.819, 1.975), (-.920, 2.009), (-1.043, 2.030), (-1.325, 2.044)), [(-1.342, 2.040), (-1.350, 2.026), (-1.296, 1.360), (-1.284, 1.338)]])
PANE = np.concatenate([[(-1.277, 1.356), (-.779, 1.342), (-.833, 1.958), (-.842, 1.967)], arc((-.857, 1.973), (-.947, 2.001), (-1.05, 2.013), (-1.318, 2.026)), [(-1.333, 2.023), (-1.338, 2.008), (-1.284, 1.362)]])
QUARTER = np.concatenate([[(-.752, 1.340), (-.532, 1.332), (-.523, 1.341), (-.463, 1.668)], arc((-.470, 1.684), (-.665, 1.868), (-.735, 1.916), (-.800, 1.950)), [(-.812, 1.944)]])
LAMP = [(.596, .818), (.633, 1.046), (.802, 1.070), (.934, 1.100), (1.30, 1.15), (1.30, .82), (.90, .852)]
LAMP_SIDE = rounded([(1.30, 1.15), (.62, 1.074), (.435, 1.092), (.366, 1.082), (.352, 1.058), (.496, .913), (.566, .862), (.66, .835), (1.30, .74)], [0, .1, .03, .02, .025, .06, .04, .05, 0], 5)
LAMP_EYES = rounded([(.662, .894), (.866, .904), (.872, .990), (.669, .978)], .016, 4)
GRILLE = sym([(0, .772), (.533, .778), (.587, .822), (.622, 1.036), (.30, 1.031), (0, 1.030)])
SLOT = sym([(0, .621), (.570, .621), (.580, .628), (.551, .657), (.529, .667), (0, .670)])
INTAKE = sym([(0, .352), (.750, .355), (.732, .369), (.601, .543), (.585, .562), (.565, .572), (0, .578)])
VENT = [(.634, .574), (.752, .402), (.784, .369), (1.30, .362), (1.30, .590), (.660, .584)]
VENT_SIDE = rounded([(1.30, .345), (.612, .345), (.596, .352), (.640, .574), (.690, .586), (1.30, .580)], [0, .01, .015, .04, .03, 0], 4)
REAR_DOOR = {1: [(.003, .500), (.790, .500), (.814, .530), (.816, .80), (.822, 1.12), (.815, 1.40), (.795, 1.756), (.762, 2.021), (.724, 2.240), (.707, 2.310), (.676, 2.346), (.614, 2.360), (.503, 2.368), (.003, 2.377)],
             0: [(.003, .500), (.790, .500), (.814, .530), (.816, .80), (.822, 1.12), (.815, 1.40), (.795, 1.756), (.770, 1.960), (.752, 2.060), (.735, 2.110), (.700, 2.135), (.640, 2.146), (.503, 2.151), (.003, 2.156)]}
REAR_GLASS = rounded([(.085, 1.372), (.752, 1.372), (.735, 1.760), (.700, 1.998), (.085, 2.006)], [.05, .06, .3, .055, .05], 6)


_FOOT = curve([(0, 0), (.15, .002), (.30, .010), (.50, .038), (.60, .060), (.70, .090), (.783, .125), (.851, .168), (.897, .210), (.95, .29)])


def foot(y):
    """How far the screen's lower edge has gone back at y."""
    return _FOOT(np.abs(np.asarray(y, float)))


def low_fold(q: Rows):
    """The fold low in the side: along the bumper, over the front wheel, along the doors, over the rear wheel, to the rear corner (drawing, x and z)."""
    a = np.radians(np.linspace(38, 118, 20))
    front = through(np.concatenate([[(1.05, .652), (.80, .682), (.62, .702), (.535, .708), (.487, .724)], np.stack([.595 * np.cos(a), .356 + .595 * np.sin(a)], 1)]), .02)
    rear = np.array([(.529, .766), (.484, .780), (.409, .857), (.348, .897), (.269, .935), (.121, .977), (.064, .985), (-.053, .986), (-.158, .970), (-.286, .928), (-.382, .872), (-.469, .802), (-.514, .784)]) - [q.wb, 0]
    line = np.concatenate([front, through([(-.356, .842), (-.414, .797), (-.469, .752), (-.530, .739)], .02), through(rear, .03), [(q.tail - .30, .786)]])
    return np.concatenate([line, [(q.tail - .30, -.3), (1.05, -.3)]])


def opening(x):
    """A wheel's opening in the side."""
    return np.concatenate([[ARCH[0]], through(ARCH[1:-1], .03), [ARCH[-1]]]) + [x, 0]


LAMP_EDGE = [(.572, .80), (.609, 1.06), (.650, 1.06), (.612, .80)]
UPPER = [(1.3, .620), (1.3, 1.10), (.775, 1.10), (.775, .84), (.500, .912), (.222, .700), (.300, .637), (.956, .614)]          # the bumper's upper half seen from the side
LOWER = [(1.3, .1), (1.3, .614), (.956, .614), (.300, .637), (.20, .60), (.44, .1)]                                             # … and its lower one


def bonnet(s) -> Cut:
    """The bonnet: over the wings to its shut line, forward to the edge over grille and lamps."""
    yy = np.linspace(0, .885, 24)
    half = np.concatenate([np.stack([.200 - foot(yy) * 1.02, yy], 1), rounded([(.02, .902), (.30, .898), (.56, .885), (.80, .86), (1.3, .80), (1.3, 0)], [.015, .3, .2, 0, 0, 0], 5)])
    top = s.by("roof", np.concatenate([half, [(x, -y) for x, y in half[::-1]]]), s.B.top - .95)
    over = s.by("front", sym([(0, 1.040), (.30, 1.041), (.622, 1.047), (.70, 1.056), (.802, 1.072), (.934, 1.101), (1.3, 1.16), (1.3, 1.44), (0, 1.44)]), 1.2)
    return Cut(lambda off=0.0: top(off) ^ over(off))


def guards(wb, t, open_=False) -> list:
    """The strips along a side, each (name, its outline)."""
    lips = [grown(opening(x), .047) for x in (0, -wb)]                                                                                    # the strip ends before the lip round the wheel
    guard = lambda x0, x1, z0=.418, z1=.640: rounded(less(rect(x0, z0, x1, z1, 0, 1), *lips, r=.0005), .008, 2)                             # noqa: E731
    out = [("DOOR GUARD", rounded([(-1.452, .418), (-.565, .418), (-.543, .530), (-.497, .634), (-1.452, .645)], .006, 2)),
           ("WING GUARD", less([(-.545, .418), (-.523, .530), (-.478, .632), (-.30, .632), (-.30, .418)], lips[0], r=.0005))]
    if open_:
        return out + [("SIDE GUARD", guard(-3.0, -1.478, .418, .652))]
    out.append(("SLIDE GUARD", guard(-3.033, -1.478, .418, .652)))
    if -wb + .50 < -3.08:
        out.append(("SIDE GUARD", guard(-wb + .30, -3.054, .418, .660)))
    return out + [("SIDE GUARD", guard(t + .345, -wb - .30, .425, .680))]


def pressed(q: Rows, form="closed") -> Pressed:
    """The side's fields, folds and flares, the bonnet's two folds, the ribs of the roof."""
    t, p = q.tail, Pressed()
    p.waist(low_fold(q), [opening(0), opening(-q.wb)], .992, .026, .012, ahead=.30, ends=(t + .06, .80))
    door = -3.043
    p.field(rounded([(-1.600, 1.352), (-1.592, 2.050), (door + .050, 2.054), (door + .050, 1.352)], .055, 5), -.012, .014)
    p.field(rounded([(door - .050, 1.352), (door - .050, 2.054), (t + .345, 2.028), (t + .330, 1.374)], [.055, .055, .06, .06], 5), -.012, .014)
    p.crease([(.66, 1.060), (.50, 1.082), (.372, 1.096), (-.271, 1.124), (-1.086, 1.150), (-1.351, 1.155), (-2.271, 1.165), (t + .20, 1.183)], .0215, .064, "side", .09)
    if q.high:                                                                                             # two long folds in the side of the high roof
        p.crease([(-1.30, 2.250), (-1.60, 2.268), (-2.035, 2.283), (-2.952, 2.285), (t + 1.03, 2.273), (t + .44, 2.241)], .007, .030, "side", .25)
        p.crease([(-1.276, 2.350), (-1.587, 2.400), (-2.876, 2.411), (t + 1.19, 2.403), (t + .44, 2.363)], .006, .026, "side", .25)
    pocket = rounded([(-.80, .846), (.80, .846), (.80, 1.150), (-.80, 1.150)], .02, 3)                      # a field across the rear doors

    def press(P):
        on = P[:, 0] < t + .25
        h = np.zeros(len(P))
        h[on] = -.012 * smoothstep(-poly_sd(P[on][:, 1:], pocket) / .020)
        return h
    p.more(press, *[cutter(pocket, FRONT, t - .4, t + .25)(-d) for d in (0, .010, .020)])
    top = TOP_AT[q.high] - .118
    p.ribs((-.655, .655), t + .35, -2.4, .055, .012, top)
    p.ribs((-.36, -.12, .12, .36), t + .45, -1.75, .050, -.007, top)

    # the bonnet: over each lamp a sharp fold with a hollow outside it, a softer one further in that runs out before the grille
    p.crease([(.13, .728), (.24, .700), (.45, .655), (.66, .622), (.80, .605), (.95, .592)], .026, .080, side=-1, ends=.15)
    p.crease([(.17, .528), (.24, .506), (.45, .472), (.65, .448), (.80, .435)], .019, .050, side=-1, ends=.16)
    p.crease([(0, .716), (.52, .722), (.68, .738), (.89, .775), (1.0, .82)], .008, .030, "front", ends=.05)                            # the edge along the bumper
    # the front of the roof: a bead on each side down to the screen, beside it lies the ditch (a piece of its own)
    p.ribs((-.625, .625), -1.46, -.735, .062, .010, 2.06, soft=.020)
    return p


BACK, ROW, ROW_CAB = -1.59, .90, .80                                       # the wall behind the seats; metres a second row takes: in a van, on a chassis
FLOOR, HALF, BOXES, BOX, BOX_HIGH = .57, .91, (.69, .55), .46, .24        # load floor, half its width, to the wheel boxes (single, twin tyres), half their length, their height


def back_at(v):
    return round(BACK - {"crew": ROW, "chassis_crew": ROW_CAB}.get(v.form, 0), 4)


def make(v):
    open_, end = v.form in OPEN, None
    q = Rows(high=0) if open_ else Rows(v.wheelbase, -(v.rear + .073) - v.wheelbase, {"low": 0, "high": 1, "extra_high": 2}[v.roof])
    if open_:                                                              # one shape for every length: it ends behind the cab
        end = back_at(v)
    here = lambda x: end is None or x > end                                                                       # noqa: E731
    van = v
    v, glazed, split = Van(v), van.rear_doors != "doors", van.split
    v.full = v.full and van.form == "chassis" and van.power == "engine" and van.drive == "front"
    if v.full:
        v.openings = {"FRONT DOOR", "BONNET"}
    f = form(q)
    s = Sheet(v, f, pressed(q, van.form), end)
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                               # noqa: E731
    if v.full:
        # Open the bottom of the pressed shell between the sills. The cradle, crossmembers
        # and ribbed floor carry the cab, with space for the exhaust alongside the sump.
        s.gone(Cut(cutter(rect(-1.565, -.701, .787, .701, .085, 6), TOP, -1., .383)))
    # ---- the wheels' room
    for x in (0, -wb)[:1 if open_ else 2]:
        v.arch(s, opening(x), x, .356, .445, (.52, .93), trim=0)
    # ---- glass
    clear = less(grown(WS, -.034), [(-1, 1.39), (1, 1.39), (1, 1.448), (-1, 1.448)], [(-1, 2.022), (1, 2.022), (1, 2.2), (-1, 2.2)], r=.030)
    clear = less(clear, [(-.175, 2.10), (-.165, 2.0), (-.105, 1.952), (.105, 1.952), (.165, 2.0), (.175, 2.10)], r=.018)                     # the print's tongue in front of the sensors
    s.pane("WINDSCREEN", "front", WS, inner=clear, back=.008, gap=.008, deep=1.85, dots=((.006, .0024), (.013, .0017), (.019, .0011)))
    s.pane("DOOR GLASS", "side", PANE, band=.004, back=.013, gap=.004, deep=.45, edge="rubber")
    s.pane("QUARTER GLASS", "side", QUARTER, band=.012, back=.009, gap=.004, deep=.45)
    s.cut("DOOR WINDOW FRAME", s.by("side", FRAME, .45), "black", gap=.003, r=.002, depth=.012, lift=-.003)
    s.cut("MIRROR FOOT", s.by("side", rounded([(-.436, 1.338), (-.283, 1.345), (-.281, 1.472), (-.306, 1.538), (-.436, 1.662)], [.01, .02, .03, .02, .02], 4), .45), "black", gap=.003, r=.003, depth=.012, lift=.003)
    s.cut("PILLAR FOOT", s.by("side", rounded([(-.264, 1.345), (-.200, 1.351), (-.180, 1.370), (-.262, 1.463)], [.01, .02, .015, .02], 4), .45), "gloss", gap=.003, r=.002, depth=.010)
    # ---- the shelf in front of the screen
    y = np.linspace(-.905, .905, 41)
    cowl = np.concatenate([np.stack([.240 - foot(y) * 1.02, y], 1), np.stack([.146 - foot(y), y], 1)[::-1]])
    s.sunk("COWL", s.by("roof", cowl, f.top - 1.20), .062, "black", "black", (-.25, 0, -1), gap=.004, r=.004)
    if near:
        for k, x in enumerate((.222, .198, .174)):
            yy = np.linspace(-.80, .80, 31)
            P, N = s.line(np.stack([x - foot(yy), yy], 1), "roof")
            out.append(bar("COWL SLAT", "black", P - [0, 0, .034], [(-.012, -.006), (.004, -.004), (.004, .003), (-.012, .001)], N))
    # ---- the face
    s.cut("HEAD LAMP COVER", s.wrap(LAMP, LAMP_SIDE), "clear", gap=.005, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", s.wrap(LAMP, LAMP_SIDE), .135, "bezel", "bezel", (-1, -.30, 0), .86, cut=False)
    room = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004))
    eyes = cutter(LAMP_EYES, FRONT, 0, 1.3)(0)
    if near:
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .027, .045)
    s.sunk("GRILLE", s.by("front", GRILLE), .115, "black", "dark", gap=.004, r=.004)
    s.sunk("BUMPER SLOT", s.by("front", SLOT), .070, "black", "dark", gap=.002, r=.006)
    s.sunk("INTAKE", s.by("front", INTAKE), .115, "black", "dark", gap=.002, r=.006)
    s.sunk("BUMPER VENT", s.wrap(VENT, VENT_SIDE), .055, "black", "black", (-1, -.6, 0), .80, gap=.002, r=.006)
    s.cut("BONNET", bonnet(s), "body", gap=.0045, r=.004, depth=.022, lift=.002)
    s.cut("LAMP EDGE", s.by("pair", LAMP_EDGE), "gloss", gap=.001, r=.002, depth=.02, lift=-.002)
    s.cut("BUMPER", full(UPPER), "body", gap=.005, r=.005, depth=.030, lift=.007)
    s.cut("BUMPER LOWER", full(LOWER), "bumper_black", gap=.005, r=.007, depth=.030, lift=.018)
    # ---- the sides
    for nm, o in guards(wb, t, open_):
        s.cut(nm, s.by("side", o), "black", gap=.002, r=.005, depth=.018, lift=.006)
    slides = {"right": "right", "both": "side"}.get(van.side_door, "")                                   # where a sliding door is
    s.handle(-1.225, 1.152, "side", hinge=1)                                                            # x or y, z, seen from, its hinge's end
    if slides:
        s.handle(-1.655, 1.158, slides, hinge=-1)
    if not open_:
        s.handle(-.172, 1.152, "back", hinge=-1)
    if van.form == "chassis_crew":
        s.handle(-1.640, 1.158, "side", hinge=-1)
    side_windows(s, van, t)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0065, r=.0045, depth=.030)
    if open_:
        if van.form == "chassis_crew":
            s.panel("CREW DOOR", "side", rounded([(-1.474, .300), (-1.474, 2.098), (-2.300, 2.100), (-2.300, .300)], .03, 4), gap=.0065, r=.0045, depth=.030)
    else:
        behind(s, v, van, q, f, slides, glazed)
    # ---- the joints of the sheet itself
    if near:
        line = [(-1.465, 2.100), (-2.883, 2.112), (max(-4.004, t + .9), 2.096), (t + .50, 2.085), (t + .26, 2.070)]
        if q.high:
            c = np.array([(-1.462, .712), (-1.30, .722), (-1.10, .737), (-.90, .757), (-.735, .776)])
            c = through(c, .04)
            o = np.concatenate([c + [0, .0065], (c - [0, .0065])[::-1]])
            s.cut("ROOF DITCH", Cut(cutter(o, TOP, 2.0, 2.7), True), "body", gap=.0035, r=.0022, depth=.012, lift=-.005)
        s.cut("ROOF", full(line + [(-9, 2.070), (-9, 3.2), (-1.465, 3.2)]), "body", gap=.0028, r=.0022, depth=.012)
        if not open_:
            s.cut("CORNER POST", s.by("side", [(t + .254, .10), (t + .254, .744), (t + .259, 1.41), (t + .285, 2.07), (-9, 2.07), (-9, .10)], .30), "body", gap=.0025, r=.002, depth=.012)
        s.cut("WING", Cut(cutter(np.array([(-.272, .20), (-.272, 1.268), (-.150, 1.281), (-.112, 1.318), (-.122, 1.352), (-.155, 1.399), (.10, 1.44), (1.3, 1.44), (1.3, .20)]), SIDE, .55, 1.7), True), "body", gap=.004, r=.003, depth=.020)
    s.rest("BODY")
    face(s, v)
    dressed(s, v, q, van, slides)
    # ---- inside and below
    v.lining(s, 1.70, .60)
    wall = back_at(van) + .015
    v.room(s, .62, 1.375, -.33, (-.875, .50), (-.555, 1.36, .85), wall, single=False, behind=van.wall)
    inside(v, van, end)
    v.under(s, wb, .356 - RIDE, .872, .445, .985, tail=t, tank=van.power == "engine" and not open_)
    if open_:                                                                                     # its back wall, with a window
        o = section(s, end + .004)
        out.append(plate("CAB BACK", "body", o, FRONT, end - .002, end + .012))
        if near:
            out.append(plate("CAB BACK WINDOW", "gloss", rect(-.52, 1.46, .52, 1.88, .06, 4), FRONT, end - .005, end + .002, 0))
    m = v.done(s, RIDE, split, end, () if open_ else [(k, (-3.10 + t + .33) / 2, 1.70, 1.3, .5, None) for k in (1, -1)])
    return van_full.fit(m, van, False) if v.full else m


def section(s, x):
    """The outside at x as an outline (y, z)."""
    M = s.S.whole.rotate((0.0, -90.0, 0.0)).slice(x).to_polygons()                                 # (x, y, z) -> (-z, y, x)
    o = max((np.asarray(q)[:, ::-1] * [1, -1] for q in M), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
    o = resample(o, 72 if s.near else 20)
    return o if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1)) > 0 else o[::-1]


def side_windows(s, van, t):
    """The windows behind the front doors: in the second row's side, or all along."""
    z0, z1, r = 1.395, 2.010, .055
    rows = {"crew": [(-1.660, -2.935)], "half": [(-1.660, -2.935)], "glazed": [(-1.660, -2.935), (-3.150, t + .400)], "chassis_crew": [(-1.600, -2.215)]}.get(van.form, ())
    for x0, x1 in (pair for a, b in rows for pair in _windows.row(a, b)):
        n = len(s.out)
        s.pane("SIDE GLASS", "side", rounded([(x1, z0), (x0, z0), (x0, z1), (x1, z1 - (.02 if x1 < -3.2 else 0))], r, 5), band=.030, back=.006, gap=.006, dots=((.006, .0030), (.014, .0020)))
        new = s.out[n:]
        s.out[n:] = [q for p in new for q in (halves(p) if p.name == "SIDE GLASS" and p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p])]


def inside(v, van, end):
    """A second row's seats, the load floor and its wheel boxes: things stand on them."""
    out, back = v.out, back_at(van)
    if van.form in ("crew", "chassis_crew") and v.near:
        z = .60 if end is not None else FLOOR + van.floor_up - RIDE
        out += seats([back + .33], (-.5, 0, .5), z, van.high - .20 - z)
        out.append(rbox("FLOOR", "interior", (BACK - back + .06, 1.70, .02), ((BACK + back) / 2, 0, z - .012), 0, 0))
    if end is not None or not v.near:
        return
    z, high, w, y = FLOOR + van.floor_up - RIDE, BOX_HIGH - van.floor_up, HALF, BOXES[1 if van.twin else 0]
    c, d = -van.wheelbase + BOX - .01, -van.wheelbase - BOX + .01
    for x0, x1, half in ((back, c, w), (c, d, y), (d, van.rear + .13, w)):
        out.append(rbox("LOAD FLOOR", "wood", (x0 - x1, 2 * half, .02), ((x0 + x1) / 2, 0, z - .011), 0, 0))
    y += .012
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (c - d, .01, high), (-van.wheelbase, k * y, z + high / 2 - .02), 0, 0), rbox("WHEEL BOX", "grey", (c - d, w - y, .01), (-van.wheelbase, k * (w + y) / 2, z + high - .02), 0, 0)]
        out += [rbox("WHEEL BOX", "grey", (.01, w - y, high), (x, k * (w + y) / 2, z + high / 2 - .02), 0, 0) for x in (c, d)]


def behind(s, v, van, q, f, slides, glazed):
    """The side behind the front door and the rear: sliding doors or panels, fuel flap, rail, lamps, rear doors with the plate, bumper."""
    near, t = v.near, q.tail
    slide = rounded([(-1.470, .300), (-1.470, 2.096), (-3.043, 2.107), (-3.043, .300)], .03, 4)
    if slides:
        s.sunk("DOOR RAIL", s.by(slides, rounded([(-3.056, 1.296), (-3.056, 1.342), (t + .34, 1.362), (t + .34, 1.316)], .006, 2)), .046, "black", "black", (0, 1, 0), gap=.002, r=.004)
        s.panel("SLIDING DOOR", slides, slide, gap=.0065, r=.0045, depth=.030)
    s.panel("FUEL FLAP", "left", rect(-1.735, .925, -1.555, 1.090, .028, 5) if slides != "side" else rect(-3.245, 1.010, -3.080, 1.165, .028, 5), gap=.0045, r=.003, depth=.014)
    if near and slides != "side":                                                                        # no door there: the panel's fine joint
        s.panel("SIDE PANEL", "left" if slides else "side", slide, gap=.0030, r=.0025, depth=.012)
    lz0, lz1 = .757, 1.183
    lamp, lamp_side = [(.826, lz0 - .01), (1.3, lz0 - .01), (1.3, lz1), (.90, lz1), (.834, lz1 - .018)], rounded([(t - .5, lz0), (t + .250, lz0), (t + .250, lz1), (t - .5, lz1)], [0, .03, .03, 0], 4)
    rear_lamps(s, v, lamp, lamp_side, t)
    door = np.asarray(REAR_DOOR[min(q.high, 1)], float)
    if glazed:
        s.pane("REAR GLASS", "backs", REAR_GLASS + [0, 0], band=.045, back=.006, gap=.007, mat="pane", dots=((.006, .0032), (.015, .0022)))
    s.sunk("PLATE BOWL", s.by("back", rounded([(.085, .525), (.665, .525), (.665, .760), (.085, .760)], .03, 4)), .030, "body", "body", (1, 0, 0), .97, gap=.002, r=.006)
    s.panel("REAR DOOR", "backs", rounded(door, [.004, .03, .02, 0, 0, 0, 0, 0, 0, .02, .03, .03, 0, .004], 4), gap=.0065, r=.0045, depth=.030)
    s.cut("REAR BUMPER", Cut(cutter(np.array([(-1.3, .1), (1.3, .1), (1.3, .744), (.826, .744), (.826, .560), (.790, .506), (-.790, .506), (-.826, .560), (-.826, .744), (-1.3, .744)]), FRONT, f.rear - .4, t + .335)),
          "bumper_black", gap=.005, r=.006, depth=.024, lift=.012)


# --------------------------------------------------------------------------------------------- the face, the things on the sheet
def face(s, v):
    """The lamps' insides, the grille in three layers, the intake, the bumper's things. The pattern and the light's shape are our own."""
    out, near = v.out, v.near
    L, lamps = [], []
    at = lambda y, z, back: s.line([(y, z)], "front")[0][0] - [back, 0, 0]                                          # noqa: E731
    for nm, kind, y, z, r, back in (("dipped.L", "dipped", .817, .945, .033, .058), ("main.L", "main", .719, .936, .033, .066)):
        c = at(y, z, back)
        L += bowl("HEAD LAMP", nm, c, r, .8 * r, 1, True)
        lamps.append(round_lamp(nm, kind, c, r))
        if near:                                                                                 # the plate round each lens, a bright ring in it
            M = m3.CrossSection([rect(y - .052, z - .050, y + .052, z + .050, .012, 3)]) - cross(circle(y, z, r + .003, 32 if v.close else 18))
            L.append(solid("HEAD LAMP MASK", "bezel", prism(M, FRONT, c[0] - .012, c[0] + .008), 40))
            M = cross(circle(y, z, r + .0075, 32 if v.close else 18)) - cross(circle(y, z, r + .002, 32 if v.close else 18))
            L.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, c[0] - .012, c[0] + .015), 40))
    if near:
        P, N = s.ring(LAMP_EYES, "front", 60 if v.close else 24)
        L.append(bar("HEAD LAMP MASK", "chrome", P - N * .024, [(-.012, -.001), (.003, -.001), (.003, .004), (-.012, .004)], N, closed=True))

    def ribbon(nm, kind, yz, high, back, mat, fn="", tag="DAY LIGHT"):
        """A flat guide of light let into the trim, its ends closed."""
        P, N = s.line(yz if near else yz[::max(1, len(yz) - 1)], "front")
        b = high / 2 if near else max(high / 2, .010)
        if near:
            L.append(bar("HEAD LAMP MASK", "chrome", P - N * back, [(-.010, -b - .003), (.0015, -b - .003), (.0015, b + .003), (-.010, b + .003)], N))
        g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if near else "face")
        L.append(g), lamps.append(lamp_over(nm, kind, [g], function=fn))
    # our own light: a line under the upper edge that drops at its outer end; three short strokes under the lenses; under them the indicator
    ribbon("drl.L", "daytime", through([(.652, 1.001), (.76, 1.013), (.862, 1.026), (.889, 1.022), (.898, .998), (.896, .905)], .02), .012, .008, "white_lamp")
    for k, y in enumerate((.652, .734, .816)):
        ribbon(f"position_{k}.L", "front_position", [(y, .874 + .005 * k), (y + .030, .876 + .005 * k), (y + .060, .878 + .005 * k)], .008, .014, "white_lamp", tag="POSITION LAMP")
    ribbon("turn_front.L", "indicator", through([(.634, .846), (.74, .853), (.84, .861), (.895, .870)], .03), .020, .015, "lens_amber", "left", "INDICATOR")
    if near:                                                                                     # round the corner: three steps in the trim, an amber reflector between them
        for z0, z1 in ((1.052, 1.046), (1.030, 1.022), (.958, .940)):
            P, N = s.line([(x, np.interp(x, [.42, .66], [z0, z1])) for x in np.linspace(.455 if z0 > 1 else .52, .655, 8)], "side")
            L.append(bar("HEAD LAMP MASK", "gloss", P - N * .022, [(-.008, -.003), (.004, -.003), (.004, .003), (-.008, .003)], N))
        P, N = s.line([(.565, .992)], "side")
        L.append(dress(s.S, "HEAD LAMP REFLEX", "reflex_amber", P[0] - N[0] * .020, N[0], (.075, .034, .008), .004))
    v.pair(L, lamps)
    # the grille: a frame, two broad blades, upright fins behind them, the cooler
    blade = [(-.034, -.012), (-.006, -.020), (.004, -.012), (.006, .004), (-.002, .017), (-.034, .012)]
    s.across("GRILLE BLADE", "gloss", GRILLE, (.862, .952), blade, .012)
    if near:
        s.across("GRILLE LINE", "alu", GRILLE, (.8455, .9355), [(-.004, -.0028), (.0015, -.0028), (.0015, .0028), (-.004, .0028)], .0095, short=.004)
        P, N = s.ring(GRILLE, "front", 120 if v.close else 40)
        out.append(bar("GRILLE FRAME", "gloss", P, [(-.055, -.002), (.004, -.002), (.007, .003), (.006, .012), (-.003, .016), (-.055, .010)], N, closed=True))
    s.upright("GRILLE FIN", "black", grown(GRILLE, -.010), [k * .046 for k in range(-13, 14)], [(-.022, -.0035), (.0, -.002), (.0, .002), (-.022, .0035)], .046)
    s.across("GRILLE FIN", "black", GRILLE, (.817, .907, .995), [(-.016, -.004), (0, -.003), (0, .003), (-.016, .004)], .050)
    s.cooler(GRILLE, .095)
    P, N = s.line([(0, .908)], "front")
    n = np.array([1.0, 0, .10])
    out.extend(fr_badge(P[0] + [.006, 0, 0], n / np.linalg.norm(n), .132, v.close) if near else [replace(p, name="BADGE MARK") for p in fr_badge(P[0] + [.006, 0, 0], n / np.linalg.norm(n), .132, near)])
    if near:
        out.append(revolve("BADGE FOOT", "black", [(0, .052), (.050, .052), (.050, 0)], 20, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0] + [.004, 0, 0]))
    # the lower face
    slat = [(-.030, -.010), (-.002, -.013), (.004, -.004), (.002, .008), (-.030, .004)]
    s.across("INTAKE SLAT", "black", INTAKE, (.388, .428), slat, -.004)
    s.across("INTAKE SLAT", "black", SLOT, (.645,), [(-.02, -.004), (0, -.004), (0, .004), (-.02, .004)], .03)
    s.cooler(INTAKE, .09)
    o = sym([(0, .444), (.375, .444), (.400, .455), (.440, .560), (.425, .574), (0, .577)])
    x = float(s.front_x(0, .51)) + .016
    out.append(plate("PLATE PANEL", "bumper_black", o, FRONT, x - .055, x, .006))
    got = number_plate(np.array([x, 0, .508]), np.array([1.0, 0, 0]))
    out.extend(got)
    L, lamps = [], []
    y0, y1 = .665, .93
    for z in (.405, .455, .505, .548):
        ys = np.linspace(np.interp(z, [.38, .57], [.765, .640]), .925, 9)
        P, N = s.line([(y, z) for y in ys], "front")
        L.append(bar("VENT SLAT", "black", P - N * .010, [(-.030, -.005), (.002, -.007), (.004, .002), (-.030, .005)], N))
    del y0, y1
    P, N = s.line([(.858, .412)], "front")
    p = tagged(dress(s.S, "FOG LAMP", "lens_white", P[0] - N[0] * .022, N[0], (.098, .046, .012), .010), "fog.L", "face")
    L.append(p), lamps.append(lamp_over("fog.L", "front_fog", [p], (1, 0, 0)))
    if near:
        L.append(dress(s.S, "FOG LAMP RING", "gloss", P[0] - N[0] * .034, N[0], (.122, .066, .026), .012))
        for y, z in ((.455, .498), (.800, .600)):
            P, N = s.line([(y, z)], "front")
            u, w = np.cross([0, 0, 1.0], N[0]), N[0]
            u = u / np.linalg.norm(u)
            if y > .6:
                L.append(revolve("PARK SENSOR", "gloss", [(0, .004), (.0105, .003), (.0125, -.006)], 18, "x").moved(np.stack([w, u, np.cross(w, u)], 1), P[0] + w * .018))
    v.pair(L, lamps)
    # the lip under the bumper
    s.girdle("BUMPER LIP", "black", .300, (s.B.front - .75, 0), 62, [(-.03, -.030), (.020, -.026), (.034, -.010), (.030, .004), (.012, .012), (-.03, .012)])


def rear_lamps(s, v, lamp, side, t):
    """An upright lamp round each rear corner: five chambers behind one cover, in a black frame."""
    c = s.wrap(lamp, side, True)
    rows = ((.757, .803, "rear_fog", "rear_fog", "lens_red"), (.806, .866, "reversing", "reversing", "lens_white"), (.869, .935, "turn_rear", "indicator", "lens_white"), (.938, 1.070, "tail", "tail", "lens_red"), (1.073, 1.183, "stop", "stop", "lens_red"))
    lamps, lens = [], []
    for z0, z1, nm, kind, mat in rows:
        band = cutter(rect(t - 1, z0 + .0015, t + 1, z1 - .0015, 0, 1), SIDE, -1.7, 1.7)(0)
        a = grown_cut(c, -.011)
        p = s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0, a=a, b=band: a.one(min(off, 0)) ^ b, True), mat, gap=0, r=.0015, depth=.006, lift=.004)
        p.name = "TAIL LAMP LENS"
        lens.append((p, nm, kind))
    if v.near:
        s.cut("TAIL LAMP FRAME", c, "gloss", gap=.005, r=.002, depth=.014)
    s.sunk("TAIL LAMP BOWL", grown_cut(c, -.008), .060, "bezel", "bezel", (1, -.55, 0), .90, cut=False)
    for p, nm, kind in lens:
        v.out.remove(p)
        z0, z1 = next(r[:2] for r in rows if r[2] == nm)
        glow = []
        if v.near:                                                                               # behind the cover: a bright bowl for each chamber, in the tail's a bent guide of light
            m = (z0 + z1) / 2
            P, N = s.line([(.905, m)], "back")
            n = np.array([-1.0, .55, 0]) / math.hypot(1, .55)
            glow.append(tagged(dress(s.S, "TAIL LAMP REFLECTOR", "reflector", P[0] - n * .036, n, (.070, (z1 - z0) * .74, .012), .010), nm + ".L", "reflector"))
            if nm == "tail":
                g = [(.868, z1 - .018), (.868, z0 + .020), (.925, z0 + .020)]
                q = s.line(through(g, .012), "back")
                glow.append(tagged(tube("TAIL LAMP GUIDE", "white_lamp", q[0] - q[1] * .012, .0055, 8), nm + ".L", "source"))
        for q, k, fn in zip(halves(p), "LR", ("left", "right")):
            mine = [tagged(q, f"{nm}.{k}", "lens" if v.near else "face")]
            mine += glow if k == "L" else [tagged(g.mirrored(), f"{nm}.R") for g in glow]
            v.out += mine
            lamps.append(lamp_over(f"{nm}.{k}", kind, mine[:1], (-1, 0, 0), **({"function": fn} if kind == "indicator" else {})))
    v.lamps += lamps


def dressed(s, v, q, van, slides):
    """What sits on the sheet: handles, hinges, rail, mirrors, wipers, markers, step, plate, aerial, high stop lamp."""
    out, near, t, wb, open_ = v.out, v.near, q.tail, q.wb, van.form in OPEN
    dz = (-.225, 0, .195)[q.high]
    s.strip("BELT SEAL", "black", [(x, np.interp(x, [-1.30, -.45], [1.3465, 1.3225])) for x in np.linspace(-1.268, -.528, 12)], [(-.010, -.010), (.004, -.009), (.007, 0), (.004, .009), (-.010, .010)], "side")
    s.strip("WINDOW GUIDE", "black", [(-.765, 1.345), (-.794, 1.65), (-.824, 1.955)], [(-.012, -.013), (.001, -.012), (.003, 0), (.001, .012), (-.012, .013)], "side")
    # rail and hinges
    if slides:
        s.strip("DOOR RAIL BAR", "alu", [(x, np.interp(x, [t + .34, -3.056], [1.339, 1.319])) for x in np.linspace(t + .36, -3.09, 14)], [(-.040, -.012), (-.012, -.012), (-.012, .004), (-.040, .004)], slides)
    L = []
    for z in () if open_ else (.70, 1.72) if near else (1.72,):
        for edge in (.8145 if z < 1.2 else .799,):
            P, N = s.line([(edge - .052, z)], "back")
            Q, M = s.line([(edge + .030, z)], "back")
            m = np.array([(P[0][0] + Q[0][0]) / 2, edge + .003, z])
            nn = np.array([-1.0, .18, 0]) / math.hypot(1, .18)
            L += [dress(s.S, "REAR DOOR HINGE", "body", P[0] + N[0] * .003, N[0], (.086, .070, .012), .004),
                  *([dress(s.S, "HINGE PLATE", "body", Q[0] + M[0] * .004, M[0], (.038, .070, .012), .004)] if z > 1.2 else []),                      # (low down the step's black corner covers it)
                  tube("HINGE PIN", "black", [m + nn * .016 - [0, 0, .042], m + nn * .016 + [0, 0, .042]], .0085, 12)]
            if near:
                L += [revolve("HINGE BOLT", "alu", [(0, .006), (.007, .0055), (.0085, 0)], 10, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0] + np.array([-.008, -.018, h])) for h in (-.018, .018)]
            if van.rear_doors == "wide":                                                             # opens round to the side: a long arm over the corner
                a = s.line([(edge + .012, z), (edge + .040, z)], "back")
                b = s.line([(t + .16, z), (t + .30, z)], "side")
                L.append(bar("HINGE ARM", "body", np.concatenate([a[0] + a[1] * .016, b[0] + b[1] * .014]), [(-.004, -.026), (.004, -.026), (.004, .026), (-.004, .026)], np.concatenate([a[1], b[1]])))
    if L:
        v.pair(L)
    # mirrors: one tall housing with a wide-angle glass under the main one, on one flat arm
    L, lamps = [], []
    x = (-.512, -.330)
    core, _ = v.mirror_shell("MIRROR", "gloss", (x[0] + .003, x[1] - .008), (1.004, 1.209), (1.310, 1.612), .30)
    L.append(core)
    for z0, z1, r in ((1.443, 1.618, (.010, .012, .062, .030)), (1.302, 1.404, (.030, .055, .012, .010))):          # the band between them holds the indicator
        L.append(v.mirror_shell("MIRROR", "black", x, (1.000, 1.214), (z0, z1), .30, r)[0])
    from mathutils.bvhtree import BVHTree
    shell, _ = v.mirror_shell("MIRROR", "black", (x[0] + .004, x[1] - .004), (1.001, 1.213), (1.302, 1.618), .30)
    tree = BVHTree.FromPolygons(shell.V.tolist(), shell.T.tolist())
    hits = [h for h in (tree.ray_cast((1.0, y, 1.4235), (-1, 0, 0)) for y in np.linspace(1.085, 1.200, 9 if near else 3)) if h[0] is not None]
    band = bar("MIRROR INDICATOR", "lens_white", [tuple(h[0] + (0 if near else .010) * h[1] * (1 if h[1].x > 0 else -1)) for h in hits], [(-.010, -.0095), (.001, -.0095), (.0025, -.006), (.0025, .006), (.001, .0095), (-.010, .0095)], [tuple(h[1]) if h[1].x > 0 else tuple(-h[1]) for h in hits])
    _p, rim = v.mirror_shell("MIRROR", "black", x, (1.002, 1.212), (1.302, 1.618), .30)
    o = rim[:, 1:]
    for z0, z1 in ((1.398, 1.606), (1.313, 1.384)):
        g = less(grown(o, -.011), [(0, 0), (2, 0), (2, z0), (0, z0)], [(0, z1), (2, z1), (2, 3), (0, 3)], r=.014)
        r2 = np.concatenate([np.interp(g[:, 0], np.sort(o[:, 0]), rim[np.argsort(o[:, 0]), 0])[:, None], g], 1)
        L += v.glass_in(r2, .004, .004)
    lean = np.polyfit(o[:, 0], rim[:, 0], 1)
    tt = np.asarray(m3.triangulate([o]), int)
    V = np.stack([np.polyval(lean, o[:, 0]) + .006, o[:, 0], o[:, 1]], 1)
    n = np.cross(V[tt[:, 1]] - V[tt[:, 0]], V[tt[:, 2]] - V[tt[:, 0]])
    L.append(Part("MIRROR", "black", V, tt if n[:, 0].sum() < 0 else tt[:, ::-1], np.tile([-1.0, 0, 0], (len(V), 1))))
    P, N = s.line([(-.352, 1.424)], "side")
    P, N = P[0], N[0]
    L.append(bar("MIRROR ARM", "black", through([P - N * .01, P + N * .035 + [-.006, 0, 0], [-.408, 1.000, 1.432], [-.424, 1.050, 1.434]], .02), [(-.034, -.010), (-.028, -.015), (.028, -.015), (.034, -.010), (.034, .010), (.028, .015), (-.028, .015), (-.034, .010)],
                 np.array([0, 0, 1.0])))
    L.append(dress(s.S, "MIRROR FOOT", "black", P + N * .010, N, (.128, .150, .034), .014))
    band = tagged(band, "turn_mirror.L", "face")
    L.append(band)
    lamps.append(lamp_over("turn_mirror.L", "indicator", [band], (1, 0, 0), function="left"))
    v.pair(L, lamps)
    # markers and reflectors
    L, lamps = [], []
    for k, x in enumerate([-.75] if open_ else [-.75, -2.55] + ([-3.02 - .35] if wb > 4 else []) + [t + .42]):
        P, N = s.line([(x, .560)], "side")
        p = tagged(dress(s.S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .018, N[0], (.075, .032, .012), .003), f"side_{k + 1}.L", "face")
        L.append(p), lamps.append(lamp_over(f"side_{k + 1}.L", "side_marker", [p], (0, 1, 0)))
    if not open_:
        P, N = s.line([(.60, .455)], "back")
        p = tagged(dress(s.S, "REFLECTOR", "lens_red", P[0] + N[0] * .016, N[0], (.13, .038, .008), .002), "reflector.L", "face")
        L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    v.pair(L, lamps)
    if not open_:
        rear(s, v, t, dz)
    if near:
        wipers(s, v)
        z = float(s.line([(-1.42, 0)], "roof")[0][0][2])
        out.append(soft_box("AERIAL FOOT", "black", (.115, .052, .050), (-1.42, 0, z + .018), r=.024, taper=.55))
        out.append(tube("AERIAL", "black", [(-1.43, 0, z + .02), (-1.50, 0, z + .16), (-1.545, 0, z + .235)], [.008, .0045, .0035], 7))
        # the sensors behind the print, over the mirror
        P, N = s.line([(0, 2.000)], "front")
        out.append(dress(s.S, "SENSOR BOX", "dark", P[0] - N[0] * .045, N[0], (.24, .12, .050), .012))
        out.append(dress(s.S, "SENSOR BOX LENS", "gloss", P[0] - N[0] * .016, N[0], (.030, .030, .008), .004))
        for x in (0,) if open_ else (0, -wb):
            v.pair([rbox("MUD FLAP", "black", (.010, .235, .21), (x - .452, .868, .305), .004, 1)])


def rear(s, v, t, dz):
    """Step, plate with its lamp, high stop lamp, badge."""
    out, near = v.out, v.near
    # the rear: step, plate with its lamp, fog lamp, high stop lamp
    P, _N = s.line([(y, .362) for y in np.linspace(-.82, .82, 25 if near else 5)], "back")
    P = np.concatenate([P[:1] + [[.052, -.070, 0]], P[:1] + [[.012, -.045, 0]], P, P[-1:] + [[.012, .045, 0]], P[-1:] + [[.052, .070, 0]]])     # round to the line of the sides
    out.append(bar("REAR STEP", "bumper_black", P, [(-.05, -.052), (.066, -.046), (.086, -.030), (.088, .030), (.078, .046), (-.05, .046)], np.array([-1.0, 0, 0])))
    if near:
        P, _N = s.line([(y, .41) for y in np.linspace(-.62, .62, 32)], "back")
        out.append(join([rbox("STEP TREAD", "black", (.050, .012, .005), p + [-.050, 0, 0], .002, 0) for p in P]))
    # the plate stands flat on its holder in the recess; over it a visor as wide as the recess, in its lower side the lamp that shines on the plate
    P, N = s.line([(.375, .607)], "back")
    out.append(rbox("PLATE HOLDER", "black", (.010, .535, .124), P[0] - N[0] * .020, .003, 1))
    out.extend(number_plate(P[0] - N[0] * .014, np.array([-1.0, 0, 0])))
    P, N = s.line([(y, .733) for y in np.linspace(.090, .660, 9 if near else 2)], "back")
    out.append(bar("PLATE VISOR", "black", P, [(-.020, -.030), (.030, -.026), (.041, -.018), (.041, .008), (.030, .024), (-.004, .031), (-.020, .031)], np.array([-1.0, 0, 0])))
    for tag, y in (("L", .505), ("R", .245)):
        p, a = lamp_box("PLATE LAMP", f"plate.{tag}", "plate", (.014, .06, .006), s.line([(y, .733)], "back")[0][0] + [-.034, 0, -.028], (.36, 0, -.93), .002, "white_lamp")
        out.append(p), v.lamps.append(a)
    P, N = s.line([(0, 2.402 + dz)], "back")
    out.append(dress(s.S, "STOP LAMP HOUSING", "body", P[0] + N[0] * .004, N[0], (.42, .050, .030), .012))
    p = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .018, N[0], (.34, .022, .008), .003), "stop_high", "face")
    out.append(p), v.lamps.append(lamp_over("stop_high", "stop", [p], (-1, 0, 0)))
    if near:
        P, N = s.line([(-.50, 1.245)], "back")
        out.extend(fr_badge(P[0], N[0], .085, v.close))


def wipers(s, v):
    """Two wipers at rest: their feet in the shelf, blades lying on the glass along its lower edge, tips towards the kerb."""
    L = []
    for y, tip in ((.640, -.165), (-.095, -.835)):
        blade = through([(y - .045, 1.418), ((y + tip) / 2, 1.420), (tip, 1.427)], .06)
        b, bn = s.line(blade, "front")
        b = b - bn * .010
        L.append(bar("WIPER BLADE", "black", b + bn * .013, [(.008, -.006), (.008, .006), (.000, .008), (-.012, .0015), (-.012, -.0015), (.000, -.008)], bn))
        k = len(b) // 2
        f = np.array([.196 - foot(y), y, 1.342])
        L.append(revolve("WIPER FOOT", "black", [(0, .028), (.012, .027), (.017, .018), (.018, 0)], 18, "z").moved(t=f))
        c = b[k] + bn[k] * .022
        e = b[max(k - 5, 1)] + bn[max(k - 5, 1)] * .022
        L.append(bar("WIPER ARM", "black", through([f + [0, 0, .018], f + [-.016, -.055, .026], e, c], .03), [(-.004, -.008), (.003, -.007), (.0045, 0), (.003, .007), (-.004, .008)], [.7, 0, .7]))
    v.out += L


def distant(v):
    """The large van for further away than Traffic (from 70 m): at most 1,000 triangles without its wheels, 27 mm off Normal's outline (tasks/0885, the fifth level)."""
    return far_off(make, v)


def seam(v):
    open_, back = v.form in OPEN, back_at(v)
    end = v.rear if not open_ else back - .20
    flat = (-1.45, round(end + .30, 4), .72) if not open_ else (-1.45 if v.form == "chassis_crew" else -1.20, round(back + .05, 4), .72)
    return VanSeam(driver=(-0.975, 0.5, 1.045 + RIDE), wheel=(-0.555, 0.5, 1.36 + RIDE, 0.85, .20), beside=(-0.620, -0.180),
                   second=(back_at(v) + .23, (-.5, 0., .5), 1.045 + RIDE) if v.form in ("crew", "chassis_crew") else (), front=1.02, width=2.05, back=back, floor=(.58 if v.form == "platform" else .70) if open_ else FLOOR, half=HALF, half_top=.80, tail=round(end + .13, 4), side=(-1.470, -3.043), boxes=BOXES, arch=BOX,
                   top=flat, dip=.04 if v.form in ("chassis", "platform") else 0.0, mounts={"bumper": Mount((1.02, 0.0, .55), (1.0, 0.0, 0.0), .925, .25)})


ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew", "platform")


# --------------------------------------------------------------------------------------------- what of it can be changed for another part (task 0903c)
TAGS, SHUT = ("van", "now", "new", "large"), {"form": ALL}
up = lambda o, d=RIDE: [(round(float(a), 3), round(float(b) + d, 3)) for a, b in o]                                              # noqa: E731  (an outline of the drawing on the finished van)
SPOT = {"bumper": (.985, 0, .60), "foglamps": (.739, .858, .462), "headlamps": (.712, .768, 1.000), "grille": (.924, 0, .948), "mirrors": (-.40, .958, 1.52), "handles": (-1.225, .985, 1.202),
        "steps": (-1.82, .962, .370), "strips": (-1.82, .985, .590), "arches": (0, .996, .406), "railcover": (-3.80, .965, 1.379), "rearbumper": (-4.893, 0, .557), "taillamps": (-4.868, .885, 1.020), "plateholder": (-4.890, .375, .692)}
NOSE = ((0, 0), (.30, -.003), (.50, -.018), (.65, -.074), (.75, -.151), (.85, -.237), (.92, -.313), (.96, -.413), (.98, -.489), (1.0, -.66))    # how the front goes back towards its corners
BUMPER = [(0, .285), (.54, .285), (.80, .305), (.945, .330), (.990, .42), (.990, .955), (.968, .955), (.945, .888), (.900, .902), (.660, .868), (.606, .862), (.583, .840), (.533, .840), (0, .822)]


def _nose(at):
    """The front across from a slot's middle."""
    y, d = np.array(NOSE).T
    q = np.concatenate([-y[:0:-1], y])
    x = np.concatenate([d[:0:-1], d])
    return tuple((round(float(a - at[1]), 3), round(float(b - np.interp(at[1], y, d)), 3)) for a, b in zip(q, x) if at[1] == 0 or a > .5)


def _rear(i, wide):
    """At the rear end, wherever that is: ``wide`` = (y, metres it has gone back) from its middle on."""
    at = SPOT[i]
    return dict(at=at, look="rear", bow=tuple((round(s * y - at[1], 3), d) for s, y, d in sorted([(1, *p) for p in wide] + ([(-1, *p) for p in wide if p[0]] if at[1] == 0 else []), key=lambda p: p[0] * p[1])),
                sized=lambda v: {"at": (round(at[0] + v.rear + 4.966, 4), *at[1:])}, tags=TAGS, only=SHUT)


def arch_edge(d0, d1, low=.31):
    """The outline of a wheel arch's edge from the wheel's middle: from ``d0`` outside the opening to ``d1``."""
    c = (cross(grown(opening(0), d1)) - cross(grown(opening(0), d0))) ^ cross(rect(-1, low, 1, 1.2))
    return tuple(about(SPOT["arches"], up(max((c.simplify(.002)).to_polygons(), key=len)), "side"))


def strip_line(wb, rear, z0=.418, z1=.650):
    """The strips along both sides as one outline: doors, wing, before and behind the rear wheel (a hair joins what the wheel parts)."""
    c = cross(rect(rear + .073 + .345, z0, -.36, z1))
    for x in (0, -wb):
        c = c - cross(grown(opening(x), .047))
    c = c + (cross(rect(rear + .073 + .345, z1 - .01, -wb - .30, .672)) - cross(grown(opening(-wb), .047)))
    for a, b in ((-1.478, -1.452), (-3.054, -3.033)):                                              # the doors' joints
        c = c - cross(rect(a, z0 - .1, b, z1 + .1))
    c = c + cross(rect(-3.60, z0 + .002, -1.40, z0 + .010)) + cross(rect(-wb - .55, z0 + .002, -wb + .55, z0 + .010))
    return tuple(about(SPOT["strips"], up(max(c.simplify(.002).to_polygons(), key=len)), "side"))


SIDE_BOW = ((-2.75, -.054), (-2.5, -.040), (-2.3, -.014), (-1.7, 0), (-1.25, 0), (-1.2, -.007), (1.1, -.007), (1.27, .002), (1.42, .006))          # the side beside its middle; the last metre draws in towards the rear


def _strips(v):
    longer = round(v.rear + 4.966, 4)
    return {"outline": strip_line(v.wheelbase, v.rear), "bow": tuple((round(x + longer, 4) if x < -1.5 else x, y) for x, y in SIDE_BOW)}


def _steps(v):
    a, b = -.62, -v.wheelbase + .62
    x, w = round((a + b) / 2, 4), round((a - b) / 2, 4)
    return {"at": (x, *SPOT["steps"][1:]), "outline": corners(-w, -.075, w, .075)}


def _rail(v):
    x, _y, z = SPOT["railcover"]
    a, b = v.rear + .073 + .34, -3.056
    return {"outline": tuple(about((x, 0, z), up([(b, 1.294), (b, 1.344), (a, 1.364), (a, 1.314)]), "side"))}


def _handles(v):
    """The sliding door's, and a crew cab's second door's, beside the front doors' own."""
    y, z = SPOT["handles"][1], SPOT["handles"][2] + .006
    if v.form == "chassis_crew":
        return {"also": (Also((-1.640, y, z), True),)}
    side = {"right": "right", "both": True}.get(v.side_door) if v.form in ALL else None
    return {"also": (Also((-1.655, y, z), side),)} if side else {}


SLOTS = (
    Slot("bumper", SPOT["bumper"], tuple(about(SPOT["bumper"], [*BUMPER, *[(-y, z) for y, z in BUMPER[::-1] if y]])), drawn=("BUMPER", "INTAKE", "VENT SLAT", "PLATE PANEL", "PARK SENSOR", "NUMBER PLATE@front"), room=(.24, .10), corner=(.36, .80), tags=TAGS, bow=_nose(SPOT["bumper"]),
         lean=((-.30, -.018), (-.24, -.002), (-.15, 0), (0, -.006), (.10, -.018), (.20, -.033), (.26, -.045), (.355, -.08))),
    Slot("foglamps", SPOT["foglamps"], corners(-.066, -.044, .066, .044), drawn=("FOG LAMP",), pair=True, inside="bumper", room=(.10, .04), tags=TAGS, bow=((-.09, .080), (-.01, 0), (.062, -.069), (.10, -.16))),
    Slot("headlamps", SPOT["headlamps"], tuple(about(SPOT["headlamps"], up([(.590, .815), (.628, 1.048), (.802, 1.072), (.940, 1.103), (.972, 1.098), (.972, .858), (.90, .848)]))), drawn=("HEAD LAMP", "DAY LIGHT", "POSITION LAMP", "INDICATOR"), pair=True, room=(.20, .06),
         form="large_van", corner=(.25, .50), tags=TAGS, bow=_nose(SPOT["headlamps"]), lean=((-.14, .062), (-.05, .022), (0, 0), (.05, -.022), (.09, -.055), (.145, -.10))),
    Slot("grille", SPOT["grille"], tuple(about(SPOT["grille"], up(GRILLE))), drawn=("GRILLE", "BADGE@front"), room=(.16, .07), tags=TAGS, bow=_nose(SPOT["grille"]), lean=((-.126, .024), (-.048, 0), (.05, -.042), (.142, -.095))),
    Slot("mirrors", SPOT["mirrors"], corners(-.19, -.18, .13, .18), look="side", drawn=("MIRROR",), pair=True, open=False, room=(.05, .42), tags=TAGS, lean=((-.17, .020), (-.07, .005), (0, 0), (.08, -.009), (.18, -.022))),
    Slot("handles", SPOT["handles"], corners(-.17, -.095, .17, .095), look="side", drawn=("DOOR HANDLE@side", "DOOR LOCK@side"), pair=True, open=False, room=(.05, .09), tags=TAGS, sized=_handles, lean=((-.095, -.025), (-.03, 0), (.06, 0), (.095, -.004))),
    Slot("steps", SPOT["steps"], corners(-1.2, -.075, 1.2, .075), look="side", pair=True, open=False, room=(.35, .20), tags=TAGS, only=SHUT, sized=_steps, label="Side step", lean=((-.075, -.010), (0, 0), (.075, .010))),
    Slot("strips", SPOT["strips"], strip_line(3.640, -4.966), look="side", drawn=("DOOR GUARD", "WING GUARD", "SLIDE GUARD", "SIDE GUARD", "SIDE MARKER"), pair=True, room=(.08, .05), tags=TAGS, only=SHUT, sized=_strips,
         bow=SIDE_BOW),
    Slot("arches", SPOT["arches"], arch_edge(-.012, .046), look="side", pair=True, open=False, room=(.012, .07), tags=TAGS, only=SHUT, sized=lambda v: {"also": (Also((-v.wheelbase, .986, .406)),)}),
    Slot("railcover", SPOT["railcover"], corners(-.75, -.035, .744, .035), look="side", drawn=("DOOR RAIL",), pair="right", room=(.07, .05), tags=TAGS, only={"form": ALL, "side_door": ("right", "both")}, sized=_rail,
         bow=((-.75, -.036), (-.5, -.021), (-.3, -.012), (.3, .005), (.744, .007))),
    Slot("rearbumper", outline=tuple(about(SPOT["rearbumper"], sym([(0, .338), (.85, .338), (.957, .355), (.957, .794), (.822, .794), (.822, .612), (.790, .562), (0, .562)]))), drawn=("REAR BUMPER", "REAR STEP", "STEP TREAD", "REFLECTOR"), room=(.12, .34), corner=(.14, .36), must=("reflector_red",),
         **_rear("rearbumper", ((0, 0), (.8, -.019), (.88, -.034), (.92, -.080), (.94, -.27), (.97, -.36)))),
    Slot("taillamps", outline=corners(-.066, -.216, .062, .216), drawn=("TAIL LAMP",), pair=True, room=(.12, .06), form="large_van_rear", corner=(.14, .36), must=("tail", "stop", "indicator", "reversing", "rear_fog"), **_rear("taillamps", ((.80, 0), (.85, -.004), (.88, -.012), (.922, -.046), (.945, -.19), (.956, -.36)))),
    Slot("plateholder", outline=tuple(about(SPOT["plateholder"], [(.080, .572), (.672, .572), (.672, 1.225), (.080, 1.225)])), drawn=("NUMBER PLATE@rear", "PLATE HOLDER", "PLATE VISOR", "PLATE LAMP"), open=False, room=(.045, .08), **_rear("plateholder", ((.08, .002), (.70, -.013)))),
)
# lengths, wheelbases and what is sold with what: tasks/0887/REF-vans.md, type 3. The roofs as drawn, half loaded (empty the maker says 2.355, 2.590, 2.798). Roof loads and empty weights are estimates
MODULE = VanType("large", "Large van", make, seam=seam, fields=(*_windows.FIELDS, *van_full.LARGE), full=True, waist=lambda v: 1.15,
                 steps=(Step("l3", 3.640, 5.986, ("low", "high"), (*ALL, *BARE), 5.996), Step("l4", 4.490, 6.836, ("high", "extra_high"), (*ALL, *BARE), 6.846), Step("l5", 4.490, 7.391, ("high", "extra_high"), ("closed", "glazed"))),
                 roofs={"low": Roof(2.305, .30), "high": Roof(2.525, .15), "extra_high": Roof(2.733, 0.0)}, forms={"closed": 8, "crew": 2, "half": 1, "glazed": 1.5, "chassis": 3, "chassis_crew": 1, "platform": .5},
                 drives=("front", "rear", "twin", "four"), powers=("engine", "battery"), tyre=(.356, .235, .2032), twin=(.357, .205, .2032), track=(.870, .870), rims=("steel", "cover"),
                 gross={"front": 3.5, "rear": 3.5, "twin": 5.0, "four": 3.5, "battery": 4.25}, floors={"rear": .10, "twin": .12, "four": .05},
                 rules=(Rule({"power": "battery"}, {"drive": ("rear", "twin", "four")}, "With a battery it has front-wheel drive"), Rule({"form": "platform"}, {"drive": ("rear", "twin", "four")}, "A platform cab has front-wheel drive: its floor is low")),
                 usual={"length": "l3", "roof": "high", "rear_doors": "glass"}, colour="RAL 9006", often=3, offered=True, about="A large van of today, three lengths and three roofs", slots=SLOTS)
