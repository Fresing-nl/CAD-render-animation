"""The electric van (task 0887c): a closed face, a short nose, wheels far out; 4.71 and 4.96 m, one roof, closed, crew and glazed. Our own badge, light and pattern."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import van_more as M
from ..van_frame import Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_kit import (FRONT, SIDE, far_off, Cut, Form, Pressed, Sheet, Van, bar, cross, curve, cutter, dress, fr_badge, grown, less, number_plate, part, plate, prism, rbox, rect, replace, revolve, rounded, solid, sym, tagged, through,
                       lamp_over)


@dataclass(frozen=True)
class Rows:
    """What changes from length to length: numbers of the drawing, never a stretch."""
    wb: float = 2.989                        # wheelbase
    over: float = .903                       # from the rear axle to the rear bumper's end

    @property
    def tail(self):
        return -self.wb - self.over


RIDE = .013                                                                                                   # the empty van stands this much higher than the sheet draws it


def form(q: Rows) -> Form:
    t = q.tail
    out = [(.480, .172, .03, .02), (.655, .195, .04, .02), (.775, .240, .05, .014), (.812, .300, .06, .010), (.820, .390, .07), (.820, .500, .07), (.816, .600, .07), (.806, .660, .065, .010), (.776, .700, .06, .012), (.746, .735, .06, .012), (.735, .790, .06),
           (.724, .870, .06), (.711, .960, .06), (.694, 1.030, .06), (.660, 1.092, .055, .016), (.606, 1.143, .055, .016), (.549, 1.182, .055), (.447, 1.226, .05, .010), (.380, 1.246, .05, .008), (.328, 1.258, .05, .008), (.180, 1.367, .055), (-.030, 1.523, .055),
           (-.230, 1.671, .055), (-.400, 1.794, .055, .016), (-.530, 1.851, .055, .020), (-.780, 1.895, .06), (-1.188, 1.918, .06), (-1.70, 1.9265, .065), (t + 1.75, 1.927, .065), (t + 1.20, 1.918, .065), (t + .80, 1.900, .065), (t + .50, 1.878, .06), (t + .345, 1.862, .055, .012),
           (t + .320, 1.825, .055, .012), (t + .303, 1.740, .07), (t + .235, 1.560, .08), (t + .150, 1.364, .085), (t + .112, 1.270, .09), (t + .088, 1.190, .09), (t + .076, 1.105, .09), (t + .070, .950, .09), (t + .073, .800, .09),
           (t + .098, .728, .09, .012), (t + .102, .690, .09, .012), (t + .062, .590, .09, .014), (t + .012, .545, .09, .010), (t + .001, .500, .10, .010), (t, .420, .10), (t + .030, .340, .09, .02), (t + .20, .285, .04), (-q.wb, .240, .03), (-1.5, .235, .03), (.20, .200, .03)]
    bump = [(0, 0), (.25, .002), (.40, .018), (.60, .062), (.75, .122), (.84, .185), (.90, .255), (.95, .37), (.99, .55)]
    lamp = [(0, 0), (.20, .004), (.35, .019), (.50, .044), (.60, .072), (.70, .113), (.80, .175), (.87, .250), (.91, .335), (.95, .50)]
    foot = [(0, 0), (.20, .004), (.35, .015), (.50, .036), (.60, .056), (.70, .083), (.80, .117), (.864, .146), (.93, .22)]
    head = [(0, 0), (.20, .008), (.35, .026), (.50, .055), (.60, .086), (.70, .131), (.80, .20)]
    half = [(.18, .925), (.30, .955), (.45, .976), (.65, .989), (.85, .9925), (1.00, .990), (1.12, .981), (1.22, .967), (1.32, .949), (1.42, .928), (1.52, .904), (1.62, .879), (1.72, .851), (1.82, .820), (1.95, .775)]
    narrow = [(t, .080), (t + .12, .062), (t + .34, .040), (t + .64, .019), (t + .95, .005), (t + 1.35, 0), (-.70, 0), (-.30, .003), (.0, .012), (.25, .026), (.45, .046), (.65, .080)]
    return Form(out, [(.62, bump), (1.02, lamp), (1.24, foot), (1.80, head)], half, narrow, (1.75, .070), stern=.105)


# --------------------------------------------------------------------------------------------- outlines read from the drawing
ARCH = [(.440, .10), (.440, .300), (.430, .425), (.400, .540), (.350, .640), (.275, .722), (.185, .778), (.095, .806), (0, .814), (-.095, .806), (-.185, .778), (-.275, .722), (-.350, .640), (-.400, .540), (-.430, .425), (-.440, .300), (-.440, .10)]
WS = sym(np.concatenate([through([(0, 1.262), (.40, 1.2605), (.68, 1.252), (.815, 1.2435)], .05), through([(.850, 1.250), (.860, 1.268), (.852, 1.305)], .010), through([(.806, 1.455), (.764, 1.595), (.733, 1.705)], .03),
                         through([(.720, 1.744), (.703, 1.766), (.674, 1.778)], .010), through([(.55, 1.7845), (.40, 1.790), (.20, 1.794), (0, 1.795)], .05)]))
DOOR = np.concatenate([[(-1.470, .302), (-.522, .302)], through([(-.516, .315), (-.505, .400), (-.478, .530), (-.449, .640), (-.436, .740), (-.432, .860)], .02), [(-.432, 1.02), (-.432, 1.15)],
                       through([(-.436, 1.215), (-.456, 1.285), (-.530, 1.415), (-.620, 1.580), (-.690, 1.712), (-.735, 1.775)], .02), through([(-.775, 1.798), (-.86, 1.806), (-1.10, 1.811), (-1.519, 1.814)], .03), [(-1.500, 1.60), (-1.474, 1.300), (-1.470, 1.20)]])
FRAME = np.concatenate([[(-1.4655, 1.294), (-1.10, 1.292), (-.70, 1.284), (-.446, 1.273)], through([(-.462, 1.305), (-.530, 1.430), (-.620, 1.594), (-.686, 1.716), (-.730, 1.768)], .02), [(-.775, 1.786), (-1.10, 1.797), (-1.5085, 1.800), (-1.492, 1.60)]])
PANE = rounded([(-1.322, 1.347), (-.622, 1.332), (-.655, 1.450), (-.790, 1.690), (-.835, 1.738), (-1.392, 1.752), (-1.360, 1.560)], [.016, .020, .3, .3, .040, .022, .5], 6)
FORE = np.concatenate([[(-.424, 1.2725), (-.10, 1.258), (.30, 1.236), (.30, 1.30)], [(-.425, 1.768), (-.500, 1.788), (-.570, 1.797), (-.700, 1.798), (-.725, 1.783)], through([(-.680, 1.725), (-.610, 1.590), (-.520, 1.425), (-.446, 1.292)], .02)])
QUARTER = rounded([(-.392, 1.318), (-.052, 1.302), (-.060, 1.325), (-.505, 1.690), (-.608, 1.700), (-.480, 1.470)], [.020, .012, .010, .024, .014, .3], 5)
LAMP = rounded([(.330, 1.0735), (.352, 1.1045), (.600, 1.116), (.840, 1.118), (.910, 1.125), (.950, 1.165), (1.30, 1.175), (1.30, .900), (.830, .935), (.690, .944), (.560, .974)], [.006, .010, .2, .1, .02, .01, 0, 0, .06, .05, .12], 5)
LAMP_SIDE = rounded([(1.30, 1.130), (.600, 1.112), (.300, 1.121), (-.080, 1.150), (-.076, 1.139), (.120, 1.117), (.320, 1.068), (.455, .996), (.535, .950), (.620, .938), (1.30, .900)], [0, .1, .2, .002, .003, .3, .12, .06, .04, .05, 0], 5)
STRIP = sym([(0, 1.066), (.322, 1.0685), (.322, 1.0985), (0, 1.098)])
FACE = sym(np.concatenate([[(0, .272), (.55, .280)], through([(.700, .292), (.765, .315), (.796, .365), (.803, .440), (.800, .520), (.786, .575), (.748, .606), (.690, .618)], .02), [(.40, .630), (0, .634)]]))
SLOT = rounded([(.826, .390), (.866, .372), (.874, .560), (.832, .585)], [.018, .018, .018, .018], 4)
PLATE_BOWL = sym(np.concatenate([[(0, .600), (.462, .602)], through([(.492, .608), (.520, .632), (.556, .690), (.578, .742)], .015), [(.584, .764), (.560, .768), (0, .772)]]))
REAR_GLASS = sym(np.concatenate([[(0, 1.352), (.745, 1.352)], through([(.768, 1.357), (.775, 1.374), (.768, 1.410)], .008), through([(.735, 1.530), (.695, 1.660)], .03), through([(.676, 1.706), (.655, 1.724), (.625, 1.732)], .010), [(.35, 1.746), (0, 1.752)]]))
REAR_GLASS_2 = rounded([(.080, 1.355), (.745, 1.355), (.722, 1.500), (.672, 1.690), (.080, 1.715)], [.05, .05, .3, .060, .05], 6)
_FOOT = curve([(0, 0), (.20, .004), (.35, .015), (.50, .036), (.60, .056), (.70, .083), (.80, .117), (.864, .146), (.93, .22)])
_SHELF = curve([(0, 0), (.20, .005), (.30, .013), (.50, .043), (.60, .073), (.70, .114), (.80, .175), (.87, .262), (.93, .36)])


def foot(y):
    """How far the screen's lower edge has gone back at y."""
    return _FOOT(np.abs(np.asarray(y, float)))


def opening(x):
    """A wheel's opening in the side."""
    return np.concatenate([[ARCH[0]], through(ARCH[1:-1], .03), [ARCH[-1]]]) + [x, 0]


SPLIT = -2.536                                                               # where the sliding door ends


def low_fold(q: Rows):
    """Where the side stands furthest in: in a flat arc over each wheel, low along the doors (drawing, x and z)."""
    a = np.radians(np.linspace(30, 150, 24))
    hump = lambda x: np.stack([x + .56 * np.cos(a), .360 + .56 * np.sin(a)], 1)                                     # noqa: E731
    front, rear = hump(0), hump(-q.wb)
    line = np.concatenate([[(1.05, .62), (.62, .62)], front, through([(-.555, .565), (-.62, .490), (-.76, .458)], .03), [(-1.3, .452), (-q.wb + .82, .452)], through([(-q.wb + .68, .478), (-q.wb + .565, .565)], .03), rear, [(q.tail - .3, .62)]])
    return np.concatenate([line, [(q.tail - .30, -.3), (1.05, -.3)]])


def pressed(q: Rows) -> Pressed:
    """The side's fields and its long fold, the flares, the bonnet's edge, the ribs of the roof."""
    t, p = q.tail, Pressed()
    p.waist(low_fold(q), [opening(0), opening(-q.wb)], 1.00, .018, .006, wide=.080, flare=.012, lip=(.030, .006), below=-.012, hollow=.004, ahead=.25, ends=(t + .24, .60))
    p.crease([(.10, 1.158), (-.45, 1.170), (-1.47, 1.206), (SPLIT, 1.232), (t + .62, 1.250)], .0085, .050, "side", .16)                       # under the windows, all along
    p.field(rounded([(-1.555, 1.340), (-1.585, 1.788), (SPLIT + .050, 1.794), (SPLIT + .042, 1.345)], .040, 5), -.0085, .016)
    p.field(rounded([(SPLIT - .020, 1.350), (SPLIT + .008, 1.792), (t + .900, 1.790), (t + .790, 1.700), (t + .680, 1.400), (t + .715, 1.355)], [.040, .040, .12, .3, .05, .03], 6), -.0100, .018)
    for z, a, b in ((1.748, .455, .740), (1.594, .390, .670), (1.440, .325, .600)):                                                            # three steps in the corner behind the field
        p.field(rounded([(t + a, z - .046), (t + a + .020, z), (t + b, z), (t + b - .020, z - .046)], .012, 3), -.0050, .010)
    p.ribs((-.42, -.14, .14, .42), t + .62, -1.20, .090, .0050, 1.80, soft=.026)
    p.crease([(0, .650), (.45, .646), (.62, .640), (.80, .626)], .006, .045, "front", ends=.05)                                                # the edge over the bumper's face
    return p


BACK, ROW = -1.48, .87                                                      # the wall behind the seats; metres a second row takes
FLOOR, HALF, BOXES, BOX, BOX_HIGH = .633, .86, (.615, .50), .45, .23        # load floor, half its width, to the wheel boxes, half their length, their height


def back_at(v):
    return round(BACK - {"crew": ROW}.get(v.form, 0), 4)


full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                                   # noqa: E731


def make(v):
    q = Rows(v.wheelbase, -(v.rear) - v.wheelbase)
    van = v
    v, split = Van(v), van.split
    f = form(q)
    s = Sheet(v, f, pressed(q), None)
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    for x in (0, -wb):
        v.arch(s, opening(x), x, .343, .440, (.50, .925), trim=0)
    # ---- glass: the screen, the door's window and the fixed one before it in one black band
    clear = less(grown(WS, -.034), [(-1, 1.2), (1, 1.2), (1, 1.318), (-1, 1.318)], [(-1, 1.742), (1, 1.742), (1, 2.2), (-1, 2.2)], r=.03)
    clear = less(clear, [(-.150, 1.90), (-.140, 1.72), (-.085, 1.672), (.085, 1.672), (.140, 1.72), (.150, 1.90)], r=.018)                    # the print's tongue in front of the sensors
    s.pane("WINDSCREEN", "front", WS, inner=clear, back=.006, gap=.006, deep=1.55, dots=((.006, .0024), (.013, .0017), (.019, .0011)))
    s.pane("QUARTER GLASS", "side", QUARTER, band=.004, back=.004, gap=.003, deep=.45, edge="rubber")
    s.cut("PILLAR COVER", s.by("side", FORE, .55), "gloss", gap=.004, r=.003, depth=.014, lift=-.001)
    s.pane("DOOR GLASS", "side", PANE, band=.004, back=.008, gap=.004, deep=.45, edge="rubber")
    s.cut("DOOR WINDOW FRAME", s.by("side", FRAME, .45), "gloss", gap=.003, r=.002, depth=.012, lift=-.001)
    # ---- the shelf in front of the screen
    y = np.linspace(-.868, .868, 41)
    cowl = np.concatenate([np.stack([.518 - _SHELF(np.abs(y)), y], 1), np.stack([.322 - foot(y), y], 1)[::-1]])
    s.sunk("COWL", s.by("roof", cowl, f.top - 1.05), .030, "black", "black", (-.25, 0, -1), gap=.004, r=.004)
    # ---- the face
    s.cut("HEAD LAMP COVER", s.wrap(LAMP, LAMP_SIDE), "clear", gap=.0045, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", s.wrap(LAMP, LAMP_SIDE), .100, "bezel", "bezel", (-1, -.35, 0), .86, cut=False)
    room = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.003))
    eyes = cutter(grown(EYE, .004), FRONT, 0, 1.3)(0)
    if near:
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .020, .036)
    s.sunk("LIGHT STRIP", s.by("front", STRIP), .018, "gloss", "gloss", gap=.0025, r=.002)
    s.sunk("AIR SLOT", s.by("pair", SLOT), .060, "black", "black", (-1, -.5, 0), .90, gap=.003, r=.006)
    s.sunk("FACE BACK", s.by("front", FACE), .055, "black", "black", gap=.004, r=.004)
    lattice(s, v)
    # the bonnet: its joint runs down in a wide bow and up again under the lamps to the pillars
    bow = through([(0, .728), (.25, .731), (.42, .748), (.55, .795), (.65, .862), (.725, .935)], .03)
    face_ = s.by("front", sym(np.concatenate([bow, [(.80, 1.00), (1.05, 1.13), (1.30, 1.16), (1.30, 1.6), (0, 1.6)]])), 1.4)
    beside = full(np.concatenate([through([(.178, 1.262), (.215, 1.180), (.290, 1.075), (.330, 1.03)], .02), [(.30, .60), (1.3, .60), (1.3, 1.7), (.178, 1.7)]]))
    s.cut("BONNET", Cut(lambda off=0.0: face_(off) ^ beside(off)), "body", gap=.004, r=.004, depth=.022, lift=.0015)
    s.cut("BUMPER LOWER", full([(1.3, .02), (1.3, .262), (.76, .262), (.60, .242), (.42, .236), (.42, .02)]), "black", gap=.004, r=.004, depth=.020, lift=.004)
    s.cut("BUMPER", full(np.concatenate([[(1.3, .05), (1.3, .955), (.52, .955)], through([(.46, .957), (.385, .945), (.315, .890), (.250, .800)], .02), [(.185, .700), (.185, .05)]])), "body", gap=.004, r=.004, depth=.026, lift=.001)
    # ---- the sides
    slides = {"right": "right", "both": "side"}.get(van.side_door, "")
    grip = dict(w=.238, high=.094, deep=.028, mat="body")
    s.handle(-1.303, 1.076, "side", hinge=1, **grip)
    if slides:
        s.handle(-1.660, 1.083, slides, hinge=-1, **grip)
    side_windows(s, van, t)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0045, r=.0040, depth=.030)
    s.cut("SILL COVER", Cut(cutter(np.array([(-.450, .02), (-.450, .272), (-.505, .294), (-wb + .505, .290), (-wb + .450, .272), (-wb + .450, .02)]), SIDE, .60, 1.7), True), "black", gap=.004, r=.006, depth=.024, lift=.004)
    behind(s, v, van, q, f, slides)
    if near:
        s.cut("ROOF", full([(-.560, 1.822), (-1.523, 1.830), (SPLIT, 1.830), (t + .80, 1.826), (t + .575, 1.822), (-9, 1.822), (-9, 3.2), (-.560, 3.2)]), "body", gap=.0025, r=.002, depth=.012)
        s.cut("WING", Cut(cutter(np.array([(-.432, .20), (-.432, 1.273), (.178, 1.244), (.60, 1.10), (.60, .20)]), SIDE, .50, 1.7), True), "body", gap=.004, r=.003, depth=.020)
    s.rest("BODY")
    face(s, v)
    dressed(s, v, q, van, slides)
    # ---- inside and below
    v.lining(s, 1.46, .60)
    wall = back_at(van) + .015
    v.room(s, .53, 1.150, -.36, (-.900, .42), (-.560, 1.130, .62), wall, single=False, behind=van.wall)
    if van.form == "crew" and near:
        M.second_row(out, BACK, back_at(van), FLOOR + van.floor_up - RIDE, van.high - .02, .78)
    if near:
        M.load_floor(out, back_at(van), (-wb + BOX - .01, -wb - BOX + .01), van.rear + .20, FLOOR + van.floor_up - RIDE, BOX_HIGH - van.floor_up, HALF, BOXES[0])
        out.append(rbox("BATTERY", "chassis", (1.78, 1.34, .135), (-wb / 2, 0, .245), .02, 1))
    v.under(s, wb, .343 - RIDE, .80, .440, .955, tail=t + .10, tank=False)
    M.lower_seats(out, .53, .86)
    M.clear_arch(out, -.455, .47, .92)
    return v.done(s, RIDE, split, None, [(k, (SPLIT + t + .70) / 2, 1.560, .85, .34, None) for k in (1, -1)])


EYE = rounded([(.560, .990), (.815, .972), (.822, 1.052), (.545, 1.056)], .014, 4)


def lattice(s, v):
    """The bumper's face: painted, with our pattern of leaning slots that runs up towards the corners; the radar's window in the middle."""
    rows, holes = (.312, .352, .392, .432, .472, .512, .552), []
    if v.near:
        for i, z in enumerate(rows):
            for k in range(0, 17):
                y = (k + (.5 if i % 2 else 0)) * .0475
                rim = .398 + .150 * np.clip((y - .24) / .50, 0, 1) ** 1.25                                    # up to here: low in the middle, under the plate
                if z > rim or y > .765 or (y < .125 and z < .41) or (y > .72 and z < .33):
                    continue
                w, h = (.0165, .0115)
                holes.append(rounded([(y - w - .006, z - h), (y + w - .006, z - h), (y + w + .006, z + h), (y - w + .006, z + h)], .0055, 2 if not v.close else 3))
    plan = s.by("front", grown(FACE, -.0045))
    if holes:
        C = cross(holes[0])
        for h in holes[1:]:
            C = C + cross(h)
        C = C + C.mirror([1, 0]) + cross(sym([(0, .300), (.085, .300), (.104, .314), (.104, .380), (.085, .394), (0, .394)]))
        cut = prism(C, FRONT, .2, 1.4)
        s.inset("FACE PANEL", "body", Cut(lambda off=0.0: plan(off) - cut), .0015, .016)
    else:
        s.inset("FACE PANEL", "body", plan, .0015, .012)


def side_windows(s, van, t):
    """The windows behind the front doors: in the second row's side, or all along."""
    a = np.array([(SPLIT + .046, 1.340), (-1.560, 1.336), (-1.592, 1.784), (SPLIT + .052, 1.792)])
    b = np.array([(t + .720, 1.358), (SPLIT - .026, 1.346), (SPLIT + .004, 1.790), (t + .910, 1.786), (t + .800, 1.690)])
    if van.form in ("crew", "glazed"):
        M.side_glass(s, rounded(a, .040, 5))
    if van.form == "glazed":
        M.side_glass(s, rounded(b, [.035, .040, .040, .10, .3], 5))


def behind(s, v, van, q, f, slides):
    """The side behind the front door and the rear: sliding doors or panels, rail, charging flap, lamps in one black band, tailgate or two doors, bumper."""
    near, t = v.near, q.tail
    door = np.concatenate([[(-1.480, .302), (-1.480, 1.20), (-1.484, 1.300), (-1.510, 1.60), (-1.529, 1.816), (SPLIT + .024, 1.818), (SPLIT + .018, 1.335)],
                           through([(SPLIT + .008, 1.270), (SPLIT, 1.200), (SPLIT, 1.10)], .02), through([(SPLIT, .660), (SPLIT + .010, .560), (SPLIT + .045, .430), (SPLIT + .062, .302)], .02)])
    if slides:
        s.sunk("DOOR RAIL", s.by(slides, rounded([(SPLIT - .008, 1.206), (SPLIT - .008, 1.232), (t + .545, 1.248), (t + .560, 1.222)], .004, 2)), .040, "black", "black", (0, 1, 0), gap=.002, r=.003)
        s.panel("SLIDING DOOR", slides, door, gap=.0045, r=.0040, depth=.030)
        if near:
            s.panel("RAIL COVER", slides, [(SPLIT - .006, 1.250), (SPLIT + .010, 1.320), (t + .325, 1.306), (t + .296, 1.262)], gap=.0025, r=.002, depth=.012)
    if near and slides != "side":
        s.panel("SIDE PANEL", "left" if slides else "side", door, gap=.0030, r=.0025, depth=.012)
    s.panel("CHARGE FLAP", "right", rounded([(t + .335, .955), (t + .590, .955), (t + .588, .820), (t + .557, .735), (t + .472, .690), (t + .367, .745), (t + .327, .840)], [.03, .03, .08, .06, .05, .06, .06], 5), gap=.0035, r=.003, depth=.014)
    # the lamps at the ends of one black band round the rear
    z0, z1 = 1.108, 1.236
    lamp = [(.585, z0), (1.30, z0), (1.30, z1 + .002), (.585, z1)]
    side = rounded([(t - .5, z0), (t + .440, z0 + .002), (t + .520, 1.150), (t + .575, 1.212), (t + .560, 1.234), (t - .5, z1)], [0, .03, .1, .012, .012, 0], 4)
    M.chambers(s, v, s.wrap(lamp, side, True), ((1.111, 1.139, "reversing", "reversing", "lens_white"), (1.142, 1.170, "turn_rear", "indicator", "lens_white"), (1.173, 1.203, "tail", "tail", "lens_red"), (1.206, 1.236, "stop", "stop", "lens_red")),
               look=("back", .720), guide=("tail", [(.610, 1.188), (.84, 1.188)]), bowl=.050)
    two, glazed = van.rear_doors != "gate", van.rear_doors != "doors"
    band = sym(np.concatenate([[(0, 1.164), (.405, 1.164)], through([(.450, 1.156), (.505, 1.118), (.545, 1.108)], .015), [(.5795, 1.108), (.5795, 1.236), (.45, 1.240), (0, 1.240)]]))
    s.cut("TAIL BAND", s.by("back", band), "gloss", gap=.003, r=.003, depth=.016, lift=.001)
    joint = through([(t + .260, 1.236), (t + .300, 1.330), (t + .375, 1.500), (t + .470, 1.710), (t + .530, 1.848)], .03)
    if glazed and not two:
        s.pane("REAR GLASS", "back", REAR_GLASS, deep=.7, band=.045, back=.004, gap=.006, dots=((.006, .0032), (.015, .0022)))
    if glazed and two:
        s.pane("REAR GLASS", "backs", REAR_GLASS_2, deep=.7, band=.040, back=.005, gap=.006, dots=((.006, .0032), (.015, .0022)))
    s.sunk("PLATE BOWL", s.by("back", PLATE_BOWL), .020, "body", "body", (1, 0, .20), .975, gap=.0015, r=.006)
    low = np.concatenate([[(0, .566), (.480, .566)], through([(.514, .576), (.540, .608), (.572, .690), (.598, .752)], .015), [(.625, .782), (.790, .786), (.796, 1.105), (.900, 1.105), (1.30, 1.105)]])
    if two:
        hz = [(.838, 1.105), (.838, 1.300), (.812, 1.45), (.770, 1.62), (.722, 1.760), (.690, 1.802), (.60, 1.812), (.0025, 1.818)]
        o = np.concatenate([[(.0025, .566)], low[1:-2], hz])
        s.cut("REAR DOOR", Cut(cutter(o, FRONT, s.B.rear - .4, t + .80), True), "body", gap=.0045, r=.0040, depth=.030)
    else:
        a, b = s.by("back", sym(np.concatenate([low, [(1.30, 2.2), (0, 2.2)]])), 1.2), full(np.concatenate([[(t - .6, .30), (t + .260, .30)], joint, [(t + .28, 1.875), (t - .6, 1.875)]]))
        s.cut("TAILGATE", Cut(lambda off=0.0: a(off) ^ b(off)), "body", gap=.0045, r=.0040, depth=.026)
    s.cut("REAR LOWER", full([(t - .6, .02), (t - .6, .352), (t + .07, .344), (t + .24, .306), (t + .62, .276), (t + .62, .02)]), "black", gap=.004, r=.006, depth=.020, lift=.004)
    s.cut("REAR BUMPER", full([(t - .6, .05), (t - .6, .788), (t + .252, .776), (t + .272, .736), (t + .490, .602), (t + .62, .545), (t + .62, .05)]), "body", gap=.0040, r=.004, depth=.024, lift=.001)


# --------------------------------------------------------------------------------------------- the face, the things on the sheet
def face(s, v):
    """The lamps' insides, the light strip, badge, plate. The pattern and the light's shape are our own."""
    out, near = v.out, v.near
    L, lamps = [], []
    M.lens_box(s, L, lamps, "dipped.L", "dipped", .632, 1.022, .072, .046, .040)
    M.lens_box(s, L, lamps, "main.L", "main", .745, 1.012, .072, .046, .046)
    # two strokes, one over the other: a long one that carries the strip on, a short one that rises to it
    M.ribbon(s, L, lamps, "drl.L", "daytime", through([(.366, 1.0885), (.48, 1.0925), (.62, 1.098), (.74, 1.1015), (.838, 1.103)], .03), .0100, .010, "white_lamp", frame="")
    M.ribbon(s, L, lamps, "position.L", "front_position", through([(.548, .989), (.64, .967), (.74, .957), (.815, .953)], .03), .0070, .010, "white_lamp", tag="POSITION LAMP", frame="")
    M.ribbon(s, L, lamps, "turn_front.L", "indicator", through([(.470, 1.076), (.60, 1.079), (.74, 1.0815), (.838, 1.0825)], .03), .0110, .012, "lens_amber", "left", "INDICATOR", frame="")
    if near:                                                                                     # its long tail on the wing: a fine step
        P, N = s.line(through([(.36, 1.090), (.20, 1.1165), (.02, 1.1365)], .03), "side")
        L.append(bar("HEAD LAMP MASK", "alu", P - N * .012, [(-.006, -.0015), (.003, -.0015), (.003, .0015), (-.006, .0015)], N))
    v.pair(L, lamps)
    P, N = s.line([(y, 1.0835) for y in np.linspace(-.318, .318, 13 if near else 3)], "front")               # the middle only guides: two lamps stand 600 mm apart (R48)
    out.append(bar("LIGHT STRIP GUIDE", "white_lamp" if not near else "reflector", P - N * .010, [(-.006, -.005), (.004, -.005), (.0055, 0), (.004, .005), (-.006, .005)], N))
    P, N = s.line([(0, 1.052)], "front")
    n = np.array([1.0, 0, .22])
    n = n / np.linalg.norm(n)
    out.extend(fr_badge(P[0] + [.006, 0, 0], n, .128, v.close) if near else [replace(p, name="FRONT MARK") for p in fr_badge(P[0] + [.006, 0, 0], n, .128, near)])
    if near:
        out.append(rbox("BADGE FOOT", "black", (.045, .100, .090), P[0] + [-.024, 0, 0], .010, 1))
        x = float(s.front_x(0, .347))
        out.append(rbox("RADAR COVER", "gloss", (.020, .180, .078), (x - .026, 0, .347), .010, 3))
        out.append(revolve("CAMERA", "gloss", [(0, .006), (.012, .005), (.015, -.006)], 18, "x").moved(t=(float(s.front_x(0, .598)) + .0005, 0, .598)))
    x = float(s.front_x(0, .52)) + .004
    if near:
        out.append(plate("PLATE PANEL", "body", rect(-.272, .456, .272, .588, .012, 4), FRONT, x - .020, x + .001, .003))
    out.extend(number_plate(np.array([x + .001, 0, .522]), np.array([1.0, 0, 0])))
    if near:
        L = []
        M.sensors(s, L, [(.440, .575), (.660, .588)], lift=.0, mat="body")
        v.pair(L, [])


def dressed(s, v, q, van, slides):
    """What sits on the sheet: seals, mirrors, wiper, markers, aerial; behind them the rear's things."""
    out, near, t, wb = v.out, v.near, q.tail, q.wb
    s.strip("BELT SEAL", "black", [(x, np.interp(x, [-1.322, -.622], [1.332, 1.317])) for x in np.linspace(-1.315, -.628, 10)], M.GLIDE, "side")
    if slides:
        s.strip("DOOR RAIL BAR", "alu", [(x, np.interp(x, [t + .55, SPLIT], [1.235, 1.219])) for x in np.linspace(t + .58, SPLIT - .03, 12)], [(-.036, -.008), (-.012, -.008), (-.012, .002), (-.036, .002)], slides)
    L, lamps = M.mirror(s, v, (-.700, -.500), (.985, 1.106), (1.285, 1.470), (-.560, 1.302), r=(.050, .045, .080, .030), lean=.45, skin="gloss", indicator=1.345)
    v.pair(L, lamps)
    rear(s, v, t, van)
    if near:
        fx = lambda y: .405 - float(foot(y))                                                                       # noqa: E731
        M.wipers(s, v, (([(.62, 1.283), (.28, 1.288), (-.12, 1.300)], (.660, 1.215)), ([(-.66, 1.284), (-.36, 1.289), (-.14, 1.296)], (-.690, 1.210))), fx)
        P, N = s.line([(0, 1.700)], "front")
        out.append(dress(s.S, "SENSOR BOX", "dark", P[0] - N[0] * .042, N[0], (.20, .10, .050), .012))
        out.append(dress(s.S, "SENSOR BOX LENS", "gloss", P[0] - N[0] * .014, N[0], (.030, .030, .008), .004))
        x = t + .80                                                                                               # the aerial: a small fin
        z = float(s.line([(x, 0)], "roof")[0][0][2])
        out.append(solid("AERIAL", "gloss", prism(cross(rounded([(x - .10, z - .006), (x + .10, z - .008), (x + .03, z + .018), (x - .055, z + .060), (x - .085, z + .058)], [.01, .01, .06, .012, .012], 4)), SIDE, -.018, .018), 40))
        for x in (-wb,):
            v.pair([rbox("MUD FLAP", "black", (.010, .200, .14), (x - .446, .815, .275), .004, 1)])


def rear(s, v, t, van):
    """Reflectors, plate with its lamps, stop lamp, handle, badge, wiper; the hinges of two doors."""
    out, near, gate = v.out, v.near, van.rear_doors == "gate"
    L, lamps = [], []
    P, N = s.line([(.835, z) for z in ((.425, .490, .550) if near else (.425, .550))], "back")
    p = tagged(bar("REFLECTOR", "lens_red", P + N * .002, [(-.004, -.016), (.003, -.014), (.004, 0), (.003, .014), (-.004, .016)], N), "reflector.L", "face")
    L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    if near:
        M.sensors(s, L, [(.270, .470), (.660, .470)], "back", 0, "body")
    P, N = s.line([(.480, .337), (.640, .337)], "back")
    p = tagged(bar("FOG LAMP REAR", "lens_red", P + N * .005, [(-.006, -.011), (.003, -.010), (.004, 0), (.003, .010), (-.006, .011)], N), "rear_fog.L", "face")
    L.append(p), lamps.append(lamp_over("rear_fog.L", "rear_fog", [p], (-1, 0, 0)))
    if not gate:
        edge = lambda z: float(np.interp(z, [.6, .8, 1.1, 1.30, 1.45, 1.62], [.60, .790, .796, .838, .812, .770]))                         # noqa: E731
        M.hinges(s, L, edge, (.930, 1.335) if near else (1.335,), near, mat="black")
    v.pair(L, lamps)
    y = 0 if gate else .295
    M.rear_plate(s, v, y, .672, .008, holder=(.532, .122), lamp_z=.072)
    if gate:
        P, N = s.line([(0, 1.128)], "back")
        out.append(dress(s.S, "GATE HANDLE", "black", P[0] + N[0] * .004, N[0], (.220, .030, .020), .008))
        if near:
            M.rear_wiper(s, v, (0, 1.382), (-.40, 1.402))
    else:
        P, N = s.line([(-.075, 1.128)], "back")
        out.append(dress(s.S, "REAR DOOR HANDLE", "black", P[0] + N[0] * .004, N[0], (.130, .030, .020), .008))
    P, N = s.line([(0, 1.790)], "back")
    p = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .006, N[0], (.300, .016, .012), .003), "stop_high", "face")
    out.append(p), v.lamps.append(lamp_over("stop_high", "stop", [p], (-1, 0, 0)))
    edge = [(y, 1.836 - .040 * abs(y) ** 1.6) for y in (np.linspace(-.715, .715, 31) if near else (-.715, -.4, 0, .4, .715))]                                    # the roof's edge over the glass
    for piece in ((edge,) if gate or not near else (edge[:15] + [(-.003, 1.836)], [(.003, 1.836)] + edge[16:])):
        P, N = s.line(piece, "back")
        w = np.clip((.735 - np.abs(P[:, 1])) / .14, .12, 1)[:, None]                                        # it runs out towards the corners
        out.append(ledge("SPOILER", "body", P, w))
    if near:
        P, N = s.line([(0 if gate else .40, .985)], "back")
        out.extend(fr_badge(P[0], N[0], .100, v.close))


def ledge(name, mat, P, w):
    """A thin edge that stands out backwards along ``P``, ``w`` = its share there."""
    sec = [(.030, .022), (-.030, .016), (-.056, .004), (-.058, -.004), (-.050, -.010), (.0, -.024), (.030, -.030)]
    G = np.stack([P + np.concatenate([x * np.where(x < 0, w, 1), 0 * w, z * np.maximum(w, .4)], 1) for x, z in sec], 1)
    n, k = G.shape[:2]
    i = np.arange(n * k).reshape(n, k)
    j = np.roll(i, -1, 1)
    q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], 2).reshape(-1, 4)
    T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]], [(0, a, a + 1) for a in range(1, k - 1)], [(i[-1, 0], i[-1, a + 1], i[-1, a]) for a in range(1, k - 1)]])
    V = G.reshape(-1, 3)
    if np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, 32)


def distant(v):
    """For further away than Traffic (from 70 m)."""
    return far_off(make, v)


def seam(v):
    return VanSeam(front=.82, width=1.985, back=back_at(v), floor=FLOOR, half=HALF, half_top=.75, tail=round(v.rear + .20, 4), side=(-1.480, SPLIT), boxes=BOXES, arch=BOX,
                   top=(-1.00, round(v.rear + .60, 4), .60), mounts={"bumper": Mount((.82, 0.0, .50), (1.0, 0.0, 0.0), .86, .25)})


# sizes: tasks/0887/REF-vans.md, type 5; empty weights are estimates
MODULE = VanType("electric", "Electric van", make, seam=seam, waist=lambda v: 1.17, steps=(Step("l1", 2.989, 4.712), Step("l2", 3.238, 4.962)), roofs={"low": Roof(1.940, .10)}, forms={"closed": 7, "crew": 1, "glazed": 4},
                 rears=("gate", "doors", "glass"), drives=("rear", "four"), powers=("battery",), tyre=(.343, .215, .2163), track=(.80, .80), rims=("aero",), gross={"rear": 3.0, "four": 3.0}, kerb=1.80, battery=.35, usual={"length": "l1"},
                 colour="RAL 6027", often=1.5, about="An electric van, two lengths")
