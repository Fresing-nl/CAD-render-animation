"""The electric van (task 0887c): a closed face, a short nose, wheels far out; 4.71 and 4.96 m, one roof, closed, crew and glazed. Our own badge, light and pattern."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import van_more as M
from ..slots import Also, Slot, about, corners
from ..van_frame import Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_people import _windows
from ..van_kit import (FRONT, SIDE, far_off, Cut, Form, Pressed, Sheet, Van, bar, circle, cross, curve, cutter, dress, fr_badge, grown, halves, less, number_plate, part, plate, prism, rbox, rect, replace, revolve, rounded, solid, sym, tagged, through, tube,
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
           (t + .098, .728, .09, .012), (t + .102, .690, .09, .012), (t + .062, .590, .09, .014), (t + .012, .545, .09, .010), (t + .001, .500, .10, .010), (t + .004, .420, .10), (t + .020, .372, .09, .010), (t + .046, .318, .07, .010), (t + .062, .290, .04, .010), (t + .11, .282, .03), (t + .46, .258, .03), (-q.wb, .240, .03), (-1.5, .235, .03), (.20, .200, .03)]
    bump = [(0, 0), (.25, .002), (.40, .018), (.60, .062), (.75, .122), (.84, .185), (.90, .255), (.95, .37), (.99, .55)]
    lamp = [(0, 0), (.20, .004), (.35, .019), (.50, .044), (.60, .072), (.70, .113), (.80, .175), (.87, .250), (.91, .335), (.95, .50)]
    foot = [(0, 0), (.20, .004), (.35, .015), (.50, .036), (.60, .056), (.70, .083), (.80, .117), (.864, .146), (.93, .22)]
    head = [(0, 0), (.20, .008), (.35, .026), (.50, .055), (.60, .090), (.70, .142), (.80, .215)]
    half = [(.18, .925), (.30, .955), (.45, .976), (.65, .989), (.85, .9925), (1.00, .990), (1.12, .981), (1.22, .967), (1.32, .949), (1.42, .928), (1.52, .904), (1.62, .879), (1.72, .851), (1.82, .820), (1.95, .775)]
    narrow = [(t, .080), (t + .12, .062), (t + .34, .040), (t + .64, .019), (t + .95, .005), (t + 1.35, 0), (-.70, 0), (-.30, .003), (.0, .012), (.25, .026), (.45, .046), (.65, .080)]
    return Form(out, [(.62, bump), (1.02, lamp), (1.24, foot), (1.80, head)], half, narrow, (1.75, .070), stern=.105)


# --------------------------------------------------------------------------------------------- outlines read from the drawing
ARCH = [(.440, .10), (.440, .300), (.430, .425), (.400, .540), (.350, .640), (.275, .722), (.185, .778), (.095, .806), (0, .814), (-.095, .806), (-.185, .778), (-.275, .722), (-.350, .640), (-.400, .540), (-.430, .425), (-.440, .300), (-.440, .10)]
WS = sym(np.concatenate([through([(0, 1.262), (.40, 1.2605), (.68, 1.252), (.815, 1.2435)], .05), through([(.850, 1.250), (.860, 1.268), (.852, 1.305)], .010), through([(.806, 1.455), (.764, 1.595), (.733, 1.705)], .03),
                         through([(.720, 1.744), (.703, 1.766), (.674, 1.778)], .010), through([(.55, 1.7845), (.40, 1.790), (.20, 1.794), (0, 1.795)], .05)]))
DOOR = np.concatenate([[(-1.470, .302), (-.522, .302)], through([(-.516, .315), (-.505, .400), (-.478, .530), (-.449, .640), (-.436, .740), (-.432, .860)], .02), [(-.432, 1.02), (-.432, 1.15)],
                       through([(-.443, 1.215), (-.484, 1.285), (-.562, 1.415), (-.661, 1.580), (-.741, 1.712), (-.779, 1.775)], .02), through([(-.808, 1.799), (-.88, 1.806), (-1.10, 1.811), (-1.519, 1.814)], .03), [(-1.500, 1.60), (-1.474, 1.300), (-1.470, 1.20)]])
FRAME = np.concatenate([[(-1.4655, 1.294), (-1.10, 1.292), (-.70, 1.284), (-.472, 1.274)], through([(-.491, 1.305), (-.567, 1.430), (-.666, 1.594), (-.739, 1.716), (-.770, 1.767)], .02), [(-.800, 1.786), (-1.10, 1.797), (-1.5085, 1.800), (-1.492, 1.60)]])
PANE = rounded([(-1.322, 1.347), (-.648, 1.332), (-.684, 1.450), (-.816, 1.690), (-.852, 1.738), (-1.392, 1.752), (-1.360, 1.560)], [.016, .020, .3, .3, .040, .022, .5], 6)
FORE = np.concatenate([[(-.450, 1.2735), (-.10, 1.258), (.30, 1.236), (.30, 1.30)], [(-.425, 1.768), (-.500, 1.788), (-.570, 1.797), (-.730, 1.798), (-.757, 1.784)], through([(-.727, 1.725), (-.649, 1.590), (-.551, 1.425), (-.472, 1.292)], .02)])
QUARTER = rounded([(-.392, 1.318), (-.052, 1.302), (-.060, 1.325), (-.545, 1.688), (-.630, 1.694), (-.492, 1.470)], [.020, .012, .010, .024, .014, .3], 5)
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


SPOT = {"bumper": (.820, 0, .513), "headlamps": (.677, .660, 1.043), "grille": (.684, 0, 1.050), "mirrors": (-.590, .945, 1.370), "handles": (-1.303, .976, 1.089)}    # the slots' middles, on the finished van
OWN = {"bumper": "", "headlamps": "", "grille": ""}
EYES = {"": (rounded([(.560, .990), (.815, .972), (.822, 1.052), (.545, 1.056)], .014, 4),),                                        # what one looks through in the lamps' trim
        "round": (circle(.655, 1.020, .047, 40), circle(.775, 1.012, .047, 40)),
        "line": (rounded([(.500, 1.028), (.838, 1.022), (.842, 1.068), (.462, 1.072)], .012, 4),)}


BACK, ROW = -1.48, .87                                                      # the wall behind the seats; metres a second row takes
FLOOR, HALF, BOXES, BOX, BOX_HIGH = .633, .86, (.615, .50), .45, .23        # load floor, half its width, to the wheel boxes, half their length, their height


def back_at(v):
    return round(BACK - {"crew": ROW}.get(v.form, 0), 4)


full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                                   # noqa: E731


def front(s, v, style=OWN):
    """The front's own pieces of the sheet, first come first cut: lamps, the strip between them, the bumper's face, bonnet, bumper. ``style`` = which of its
    drawings stands in a slot: the van's own, or that of a part (``van_parts/electric_fronts.py``): both are cut here, so their joints meet."""
    near = v.near
    s.cut("HEAD LAMP COVER", s.wrap(LAMP, LAMP_SIDE), "clear", gap=.0045, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", s.wrap(LAMP, LAMP_SIDE), .100, "bezel", "bezel", (-1, -.35, 0), .86, cut=False)
    room = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.003))
    eyes = None
    for o in EYES[style["headlamps"]]:
        q = cutter(grown(o, .004), FRONT, 0, 1.3)(0)
        eyes = q if eyes is None else eyes + q
    if near:
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .020, .036)
    s.sunk("LIGHT STRIP", s.by("front", STRIP), .018, "gloss", "gloss", gap=.0025, r=.002)
    s.sunk("AIR SLOT", s.by("pair", SLOT), .060, "black", "black", (-1, -.5, 0), .90, gap=.003, r=.006)
    look = style["bumper"]
    s.sunk("FACE BACK", s.by("front", FACE), .055, "black", "black", gap=.004, r=.004)
    lattice(s, v, look)
    # the bonnet: its joint runs down in a wide bow and up again under the lamps to the pillars
    bow = through([(0, .728), (.25, .731), (.42, .748), (.55, .795), (.65, .862), (.725, .935)], .03)
    face_ = s.by("front", sym(np.concatenate([bow, [(.80, 1.00), (1.05, 1.13), (1.30, 1.16), (1.30, 1.6), (0, 1.6)]])), 1.4)
    beside = full(np.concatenate([through([(.178, 1.262), (.215, 1.180), (.290, 1.075), (.330, 1.03)], .02), [(.30, .60), (1.3, .60), (1.3, 1.7), (.178, 1.7)]]))
    s.cut("BONNET", Cut(lambda off=0.0: face_(off) ^ beside(off)), "body", gap=.004, r=.004, depth=.022, lift=.0015)
    s.cut("BUMPER LOWER", full([(1.3, .02), (1.3, .262), (.76, .262), (.66, .274), (.56, .292), (.42, .300), (.42, .02)]), "alu" if look == "skid" else "black", gap=.004, r=.004, depth=.020, lift=.004)
    s.cut("BUMPER", full(np.concatenate([[(1.3, .05), (1.3, .955), (.52, .955)], through([(.46, .957), (.385, .945), (.315, .890), (.250, .800)], .02), [(.185, .700), (.185, .05)]])), "body", gap=.004, r=.004, depth=.026, lift=.001)


def tucked(s, out, wb):
    """The wheel arches' liners end behind the sheet, whose lower side stands further in than their edge, and no lower than it."""
    for p in out:
        if p.name == "WHEEL ARCH LINER":
            p.V[:, 2] = np.maximum(p.V[:, 2], np.where(p.V[:, 0] < -wb, .270, .246))
        if p.name == "WHEEL ARCH LINER" and p.mat == "black":
            for q in p.V:
                hit = s.S.on((q[0], 3.0, q[2]), (0, -1, 0)) if abs(q[1]) > .6 else None
                if hit is not None:
                    q[1] = np.sign(q[1]) * min(abs(q[1]), hit[0][1] - .014)


def make(v):
    q = Rows(v.wheelbase, -(v.rear) - v.wheelbase)
    van = v
    v, split = Van(v), van.split
    f = form(q)
    s = Sheet(v, f, pressed(q), None)
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    for x in (0, -wb):
        v.arch(s, opening(x), x, .343, .466, (.50, .925), trim=0)
    tucked(s, out, wb)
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
    s.cut("BELLY", cutter(np.array([(.42, .10), (.42, .330), (-wb - .44, .330), (-wb - .44, .10)]), SIDE, -.60, .60), "black", gap=0, r=0, depth=.010)              # what the sheet is below, between the wheels
    front(s, v)
    # ---- the sides
    slides = {"right": "right", "both": "side"}.get(van.side_door, "")
    grip = dict(w=.238, high=.094, deep=.028, mat="body")
    s.handle(-1.303, 1.076, "side", hinge=1, **grip)
    if slides:
        s.handle(-1.660, 1.083, slides, hinge=-1, **grip)
    side_windows(s, van, t)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0045, r=.0040, depth=.030)
    s.cut("SILL COVER", Cut(cutter(np.array([(-.420, .02), (-.420, .294), (-wb + .420, .290), (-wb + .420, .02)]), SIDE, .60, 1.7), True), "black", gap=.004, r=.006, depth=.024, lift=.004)
    behind(s, v, van, q, f, slides)
    if near:
        s.cut("ROOF", full([(-.30, 1.690), (-.560, 1.788), (-.745, 1.803), (-.830, 1.818), (-.96, 1.825), (-1.523, 1.830), (SPLIT, 1.830), (t + .80, 1.826), (t + .575, 1.822), (-9, 1.822), (-9, 3.2), (-.30, 3.2)]), "body", gap=.0025, r=.002, depth=.012)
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
    out[:] = [p for p in out if p.name not in ("ENGINE", "ENGINE TRAY")]                       # no engine; its tray stood out under the bumper
    for p in out:
        if p.name == "UNDERSIDE" and p.V[:, 0].max() < -wb - .3:                               # inside the rear bumper, not through its corners
            p.V = np.stack([np.maximum(p.V[:, 0], t + .20), np.clip(p.V[:, 1], -.74, .74), p.V[:, 2]], 1)
    return v.done(s, RIDE, split, None, [(k, (SPLIT + t + .70) / 2, 1.560, .85, .34, None) for k in (1, -1)])


def lattice(s, v, look=""):
    """The bumper's face: painted, with our pattern of leaning slots that runs up towards the corners; the radar's window in the middle."""
    mat = {"grey": "bumper_black"}.get(look, "body")
    if look == "skid":                                                                                    # four long slots instead, each shorter than the one under it
        plan = s.by("front", grown(FACE, -.0045))
        C = None
        for k, (z, y) in enumerate(((.330, .740), (.375, .735), (.420, .725), (.465, .705))):
            o = cross(rounded([(.150 if k < 2 else .300, z - .0125), (y, z - .0125), (y + .010, z + .0125), (.150 if k < 2 else .300, z + .0125)], .008, 3))
            C = o if C is None else C + o
        cut = prism(C + C.mirror([1, 0]) + cross(sym([(0, .300), (.085, .300), (.104, .314), (.104, .380), (.085, .394), (0, .394)])), FRONT, .2, 1.4)
        s.inset("FACE PANEL", mat, Cut(lambda off=0.0: plan(off) - cut) if v.near else plan, .0015, .016)
        return
    rows, holes = (.312, .352, .392, .432, .472, .512, .552), []
    if v.near:
        for i, z in enumerate(rows):
            for k in range(0, 17):
                y = (k + (.5 if i % 2 else 0)) * .0475
                rim = .398 + .150 * np.clip((y - .24) / .50, 0, 1) ** 1.25                                    # up to here: low in the middle, under the plate
                if z > rim or y > .765 or (y < .125 and z < .41) or (y > .72 and z < .33):
                    continue
                w, h = (.0165, .0115)
                o = [(y - w - .006, z - h), (y + w - .006, z - h), (y + w + .006, z + h), (y - w + .006, z + h)]
                holes.append(rounded(o, .0055, 3 if v.close else 2) if v.close or not look else np.array(o))
    plan = s.by("front", grown(FACE, -.0045))
    if holes and look and not v.close:                                                                     # a part has 1,800 triangles in Near: there its slots lie on the panel
        s.inset("FACE PANEL", mat, plan, .0015, .012)
        P, N = s.line(np.concatenate(holes), "front")
        i = 4 * np.arange(len(holes))[:, None] + np.array([[0, 1, 2, 0, 2, 3]])
        d = part("FACE SLOTS", "black", P - N * .0005, i.reshape(-1, 3), 40)
        v.out.extend([d, d.mirrored()])
    elif holes:
        C = cross(holes[0])
        for h in holes[1:]:
            C = C + cross(h)
        C = C + C.mirror([1, 0]) + cross(sym([(0, .300), (.085, .300), (.104, .314), (.104, .380), (.085, .394), (0, .394)]))
        cut = prism(C, FRONT, .2, 1.4)
        s.inset("FACE PANEL", mat, Cut(lambda off=0.0: plan(off) - cut), .0015, .016)
    else:
        s.inset("FACE PANEL", mat, plan, .0015, .012)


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
    joint = through([(t + .260, 1.150), (t + .260, 1.236), (t + .300, 1.330), (t + .375, 1.500), (t + .470, 1.710), (t + .530, 1.848)], .03)
    if glazed and not two:
        s.pane("REAR GLASS", "back", REAR_GLASS, deep=.7, band=.045, back=.004, gap=.006, dots=((.006, .0032), (.015, .0022)))
    if glazed and two:
        s.pane("REAR GLASS", "backs", REAR_GLASS_2, deep=.7, band=.040, back=.005, gap=.006, dots=((.006, .0032), (.015, .0022)))
    s.sunk("PLATE BOWL", s.by("back", PLATE_BOWL), .020, "body", "body", (1, 0, .20), .975, gap=.0015, r=.006)
    low = np.concatenate([[(0, .566), (.480, .566)], through([(.514, .576), (.540, .608), (.572, .690), (.598, .752)], .015), [(.625, .782), (.790, .786), (1.30, .786), (1.30, 2.2), (0, 2.2)]])
    side = full(np.concatenate([[(t - .6, .30), (t + .260, .30)], joint, [(t + .556, 1.905), (t + .560, 2.2), (t - .6, 2.2)]]))          # round the corners to one joint in the sides and over the roof
    if two:
        corner = s.by("back", [(.586, .70), (1.4, .70), (1.4, 1.17), (.586, 1.17)], 1.2)                                            # the doors' corners are pieces of their own under the lamps
        low[[0, -1], 0] = .0025
        plan = s.by("backs", low, 1.2)
        s.cut("REAR DOOR", Cut(lambda off=0.0: plan.one(off) ^ side(off) ^ corner(off), True), "body", gap=.0025, r=.002, depth=.030) if near else None
        s.cut("REAR DOOR", Cut(lambda off=0.0: plan.one(off) ^ side(off), True), "body", gap=.0045, r=.0040, depth=.030)
    else:
        plan = s.by("back", sym(low), 1.2)
        s.cut("TAILGATE", Cut(lambda off=0.0: plan(off) ^ side(off)), "body", gap=.0045, r=.0040, depth=.026)
    corner_lamps(s, v)
    s.cut("REAR LOWER", full([(t - .6, .02), (t - .6, .372), (t + .05, .370), (t + .20, .358), (t + .62, .345), (t + .62, .02)]), "black", gap=.004, r=.006, depth=.020, lift=.004)
    s.cut("REAR BUMPER", full([(t - .6, .05), (t - .6, .788), (t + .252, .776), (t + .272, .736), (t + .490, .602), (t + .62, .545), (t + .62, .05)]), "body", gap=.0040, r=.004, depth=.024, lift=.001)


def corner_lamps(s, v):
    """Upright in the rear bumper's corners: the fog lamp over the reflector in one dark frame."""
    o = rounded([(.804, .416), (.858, .416), (.858, .524), (.804, .524)], .010, 4)
    c = s.by("backs", o, .5)
    for z0, z1, name, nm, kind in ((.420, .480, "REFLECTOR", "reflector", "reflector_red"), (.484, .520, "FOG LAMP REAR", "rear_fog", "rear_fog")):
        band = cutter(rect(-30, z0, 30, z1, 0, 1), SIDE, -1.7, 1.7)(0)
        p = s.S.cut(name, Cut(lambda off=0.0, b=band: c.one(-.004) ^ b, True), "lens_red", gap=0, r=.002, depth=.008, lift=.001)
        v.out.remove(p)
        for half, k in zip(halves(p), "LR"):
            half = tagged(half, f"{nm}.{k}", "face")
            v.out.append(half), v.lamps.append(lamp_over(f"{nm}.{k}", kind, [half], (-1, 0, 0)))
    if v.near:
        s.cut("REAR LAMP FRAME", c, "black", gap=.002, r=.002, depth=.016, lift=-.002)


# --------------------------------------------------------------------------------------------- the face, the things on the sheet
def face(s, v, style=OWN):
    """What stands in lamps, strip and bumper. The patterns and the light's shapes are our own."""
    lamps_in(s, v, style["headlamps"]), strip_in(s, v, style["grille"]), bumper_in(s, v, style["bumper"])


def lamps_in(s, v, look=""):
    near = v.near
    L, lamps = [], []
    if look == "round":                                                                          # two round lenses, a ring of light round each
        for y, z, nm, kind in ((.655, 1.020, "dipped.L", "dipped"), (.775, 1.012, "main.L", "main")):
            M.ring_lamp(s, L, lamps, nm, kind, y, z, .030, .030)
        a = np.radians(np.linspace(2, 358, 33 if near else 7))
        M.ribbon(s, L, lamps, "position.L", "front_position", [(.655 + .040 * np.cos(q), 1.020 + .040 * np.sin(q)) for q in a], .0060, .016, "white_lamp", tag="POSITION LAMP", frame="")
        M.ribbon(s, L, lamps, "drl.L", "daytime", [(.775 + .040 * np.cos(q), 1.012 + .040 * np.sin(q)) for q in a], .0060, .016, "white_lamp", frame="")
        M.ribbon(s, L, lamps, "turn_front.L", "indicator", through([(.400, 1.0905), (.55, 1.0955), (.72, 1.0985), (.838, 1.0995)], .03), .0130, .012, "lens_amber", "left", "INDICATOR", frame="")
    elif look == "line":                                                                         # four small lenses in a row, one line of light under them that runs out to the wing
        for y, nm, kind in ((.545, "main.L", "main"), (.628, "main_2.L", "main"), (.711, "dipped.L", "dipped"), (.794, "dipped_2.L", "dipped")):
            M.lens_box(s, L, lamps, nm, kind, y, 1.049 - .012 * (y - .545), .060, .030, .036, r=.006)
        M.ribbon(s, L, lamps, "drl.L", "daytime", through([(.368, 1.076), (.45, 1.038), (.55, .998), (.64, .977), (.74, .966), (.838, .962)], .03), .0085, .010, "white_lamp", frame="")
        M.ribbon(s, L, lamps, "position.L", "front_position", through([(.60, 1.004), (.70, .993), (.838, .987)], .03), .0045, .010, "white_lamp", tag="POSITION LAMP", frame="")
        M.ribbon(s, L, lamps, "turn_front.L", "indicator", through([(.400, 1.0905), (.55, 1.0955), (.72, 1.0985), (.838, 1.0995)], .03), .0110, .012, "lens_amber", "left", "INDICATOR", frame="")
    else:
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


def strip_in(s, v, look=""):
    """Between the lamps: a dark line with our badge on it."""
    out, near = v.out, v.near
    if look == "field":                                                                          # a dark field with rounded ends, thin upright strokes that grow shorter outwards
        o = sym([(0, .984), (.20, .984), (.268, 1.012), (.300, 1.0625), (0, 1.0625)])
        s.inset("LIGHT STRIP FIELD", "gloss", s.by("front", o), -.0035, .008)
        if near:
            for k in range(3, 9):
                y = .0315 * k
                z0 = float(np.interp(y, [.20, .268, .300], [.984, 1.012, 1.0625])) + .012
                P, N = s.line([(y, z) for z in np.linspace(z0, 1.052, 3)], "front")
                b = bar("LIGHT STRIP STROKE", "alu", P + N * .0035, [(-.002, -.0018), (.0010, -.0018), (.0010, .0018), (-.002, .0018)], N)
                out.extend([b, b.mirrored()])
    h = .011 if look == "bright" else .005                                                      # one broad bright bar, or a thin guide
    mat = {"bright": "chrome"}.get(look, "white_lamp" if not near else "reflector")
    P, N = s.line([(y, 1.0835) for y in np.linspace(-.318, .318, 13 if near else 3)], "front")               # the middle only guides: two lamps stand 600 mm apart (R48)
    out.append(bar("LIGHT STRIP GUIDE", mat, P - N * .010, [(-.006, -h), (.004, -h), (.0055, 0), (.004, h), (-.006, h)], N))
    P, N = s.line([(0, 1.052)], "front")
    n = np.array([1.0, 0, .22])
    n = n / np.linalg.norm(n)
    out.extend(fr_badge(P[0] + [.006, 0, 0], n, .128, v.close) if near else [replace(p, name="BADGE MARK") for p in fr_badge(P[0] + [.006, 0, 0], n, .128, near)])
    if near:
        out.append(rbox("BADGE FOOT", "black", (.045, .100, .090), P[0] + [-.024, 0, 0], .010, 1))


def bumper_in(s, v, look=""):
    out, near = v.out, v.near
    if near:
        x = float(s.front_x(0, .347))
        out.append(rbox("RADAR COVER", "gloss", (.020, .180, .078), (x - .026, 0, .347), .010, 3))
        out.append(revolve("CAMERA", "gloss", [(0, .006), (.012, .005), (.015, -.006)], 18, "x").moved(t=(float(s.front_x(0, .598)) + .0005, 0, .598)))
    x = float(s.front_x(0, .52)) + .004
    if near:
        out.append(plate("PLATE PANEL", "bumper_black" if look == "grey" else "body", rect(-.272, .456, .272, .588, .012, 4), FRONT, x - .020, x + .001, .003))
    out.extend(number_plate(np.array([x + .001, 0, .522]), np.array([1.0, 0, 0])))
    if near:
        L = []
        M.sensors(s, L, [(.440, .575), (.660, .588)], lift=.0, mat="bumper_black" if look == "grey" else "body")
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
        fin = prism(cross(rounded([(x - .10, z - .006), (x + .10, z - .008), (x + .03, z + .018), (x - .055, z + .060), (x - .085, z + .058)], [.01, .01, .06, .012, .012], 4)), SIDE, -.020, .020)
        out.append(solid("AERIAL", "gloss", fin.warp(lambda p: (p[0], p[1] * (1 - .72 * min(max((p[2] - z) / .060, 0), 1)), p[2])), 40))


def rear(s, v, t, van):
    """Plate with its lamps, stop lamp, handle, badge, wiper; the hinges of two doors."""
    out, near, gate = v.out, v.near, van.rear_doors == "gate"
    L, lamps = [], []
    if near:
        M.sensors(s, L, [(.270, .470), (.660, .470)], "back", 0, "body")
    if not gate:
        for z in (.930, 1.310) if near else (1.310,):
            hinge(s, L, float(np.interp(z, [1.236, 1.330, 1.500], [t + .260, t + .300, t + .375])), z, near)
    v.pair(L, lamps)
    M.rear_plate(s, v, *((0, .672) if gate else (.272, .692)), .008, holder=(.532, .122), lamp_z=.072 if gate else .066)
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
    edge = np.linspace(-.735, .735, 33) if near else np.array([-.735, -.6, 0, .6, .735])                                                  # the roof runs on over the glass to a thin edge
    for ys in ((edge,) if gate or not near else (np.append(edge[:16], -.003), np.append(.003, edge[17:]))):
        out.append(ledge(s, "SPOILER", "body", ys))
    if near:
        P, N = s.line([(0 if gate else .40, .985)], "back")
        out.extend(fr_badge(P[0], N[0], .100, v.close))


def hinge(s, L, x, z, near):
    """A door's outside hinge over the joint in the side at ``x``: a broad black leaf round the door's corner, a small one on the post, the pin between."""
    for name, a, b, h in (("REAR DOOR HINGE", -.090, -.008, .036), ("HINGE PLATE", .008, .044, .027)):
        P, N = s.line([(x + d, z) for d in np.linspace(a, b, 6 if near else 2)], "side")
        L.append(bar(name, "black", P, [(-.004, -h), (.009, -h), (.013, .004 - h), (.013, h - .004), (.009, h), (-.004, h)] if near else [(-.004, -h), (.013, -h), (.013, h), (-.004, h)], N))
    P, N = s.line([(x, z)], "side")
    c = P[0] + N[0] * .013
    L.append(tube("HINGE PIN", "black", [c - [0, 0, .038], c + [0, 0, .038]], .0095, 12 if near else 5))


def ledge(s, name, mat, ys):
    """The roof's thin edge over the rear glass, at each of ``ys``: on from the roof's own slope, hollow below; it runs out towards the corners."""
    P, _n = s.line([(y, 1.812 - .040 * abs(y) ** 1.6) for y in ys], "back")
    R, _n = s.line(np.stack([P[:, 0] + .052, ys], 1), "roof")
    F, _n = s.line(np.stack([P[:, 0] + .152, ys], 1), "roof")
    w = np.clip((.76 - np.abs(ys)) / .20, 0, 1)
    w = .105 * w * w * (3 - 2 * w)
    G = lambda x, z: np.stack([x, ys, z], 1)                                                                    # noqa: E731
    tx, tz = R[:, 0] - w, R[:, 2] - .9 * (F[:, 2] - R[:, 2]) * w / .1 - .002
    sec = [G(R[:, 0] + .020, R[:, 2] - .012), G(R[:, 0], R[:, 2] + .0006), G(R[:, 0] - .5 * w, (R[:, 2] + tz) / 2 + .001), G(tx, tz), G(tx - .002, tz - .004), G(tx + .003, tz - .010),
           G(.45 * tx + .55 * P[:, 0], .75 * tz + .25 * P[:, 2] - .008), G(P[:, 0] - .001, P[:, 2]), G(P[:, 0] + .020, P[:, 2] - .002)]
    G = np.stack(sec, 1)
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
    """For further away than Traffic (from 70 m); a flat plate closes the rear arch beside the wheel, where the plain sheet lets one see through."""
    def whole(v):                                                                           # these are cut into the sheet here: left away they would leave holes
        m = make(v)
        m.parts[:] = [replace(p, name="FAR " + p.name) if p.name.startswith(("PLATE BOWL", "REFLECTOR", "FOG LAMP REAR")) else p for p in m.parts if p.name != "BELLY"]
        return m
    m, x = far_off(whole, v), -v.wheelbase - .30
    for k in (1, -1):
        V = np.array([(x, k * y, z) for y, z in ((.90, .29), (.975, .29), (.975, .765), (.90, .765))])
        m.parts.append(part("WHEEL ARCH LINER", "black", V, np.array([(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)]), 35))
    return m


def seam(v):
    return VanSeam(driver=(-1.000, 0.42, 0.955 + RIDE), wheel=(-0.56, 0.42, 1.13 + RIDE, 0.62, .20), beside=(-0.540, -0.100),
                   second=(back_at(v) + .23, (-.5, 0., .5), 0.955 + RIDE) if v.form in ("crew", "chassis_crew") else (), front=.82, width=1.985, back=back_at(v), floor=FLOOR, half=HALF, half_top=.75, tail=round(v.rear + .20, 4), side=(-1.480, SPLIT), boxes=BOXES, arch=BOX,
                   top=(-1.00, round(v.rear + .60, 4), .60), mounts={"bumper": Mount((.82, 0.0, .50), (1.0, 0.0, 0.0), .86, .25)})


up = lambda o: [(round(float(a), 3), round(float(b) + RIDE, 3)) for a, b in o]                                                 # noqa: E731  (an outline of the drawing on the finished van)


def nose_line(at, D, first=0.0):
    """How the front goes back towards both corners, from a slot's middle: ``D`` = ((y, metres), …) from the middle of the van."""
    y, d = np.array(D).T
    q, x = np.concatenate([-y[:0:-1], y]), np.concatenate([d[:0:-1], d])
    return tuple((round(float(a - at[1]), 3), round(float(b - np.interp(at[1], y, d)), 3)) for a, b in zip(q, x) if at[1] == 0 or a >= first)


def _handles(v):
    """The sliding door's handle beside the front doors' own."""
    side = {"right": "right", "both": True}.get(v.side_door)
    return {"also": (Also((-1.660, SPOT["handles"][1], SPOT["handles"][2] + .007), side),)} if side else {}


def _steps(v):
    a, b = -.62, -v.wheelbase + .62
    return {"at": (round((a + b) / 2, 4), .952, .330), "outline": corners(round((b - a) / 2, 4), -.045, round((a - b) / 2, 4), .045)}


TAGS = ("van", "now", "new", "electric")
NOSE = ((0, 0), (.20, -.001), (.30, -.005), (.40, -.018), (.50, -.037), (.60, -.062), (.65, -.079), (.70, -.099), (.75, -.123), (.80, -.155), (.85, -.199), (.88, -.243), (.90, -.286), (.92, -.344), (.94, -.410), (.97, -.48))
LAMPS = ((0, 0), (.34, -.017), (.42, -.028), (.50, -.043), (.55, -.056), (.60, -.071), (.65, -.090), (.70, -.112), (.75, -.140), (.80, -.176), (.84, -.215), (.87, -.259), (.90, -.325), (.95, -.50))
_FACE = [(0, .171), (.674, .171), (.847, .187), (.890, .229), (.920, .362), (.967, .780), (.901, .940), (.884, .950), (.806, .950), (.722, .937), (.604, .826), (.501, .770), (.420, .744), (.231, .726), (0, .726)]
# what of it can be changed for another part (task 0903a); its own parts: van_parts/electric_fronts.py
SLOTS = (
    Slot("bumper", SPOT["bumper"], tuple(about(SPOT["bumper"], up([*_FACE, *[(-y, z) for y, z in _FACE[::-1] if y]]))), drawn=("BUMPER", "FACE", "AIR SLOT", "PLATE PANEL", "RADAR COVER", "CAMERA", "PARK SENSOR@front", "NUMBER PLATE@front"), room=(.30, .06), corner=(.26, .72),
         tags=TAGS, bow=nose_line(SPOT["bumper"], NOSE), lean=((-.33, -.17), (-.27, -.047), (-.21, -.012), (-.16, -.002), (0, 0), (.14, -.009), (.19, -.035), (.24, -.074), (.29, -.085), (.44, -.106))),
    Slot("headlamps", SPOT["headlamps"], tuple(about(SPOT["headlamps"], up([(.330, 1.072), (.332, 1.046), (.537, .970), (.664, .939), (.811, .949), (.858, .993), (.914, 1.067), (.950, 1.093), (.963, 1.149), (.914, 1.140), (.896, 1.122), (.351, 1.101)]))), drawn=("HEAD LAMP", "DAY LIGHT", "POSITION LAMP", "INDICATOR"), pair=True, room=(.20, .05),
         form="electric_van", corner=(.18, .86), tags=TAGS, bow=nose_line(SPOT["headlamps"], LAMPS, .25), lean=((-.11, .028), (-.05, .013), (0, 0), (.04, -.016), (.07, -.038), (.10, -.075))),
    Slot("grille", SPOT["grille"], tuple(about(SPOT["grille"], up([(-.322, 1.0985), (-.322, 1.060), (-.268, .980), (.268, .980), (.322, 1.060), (.322, 1.0985), (.070, 1.118), (-.070, 1.118)]))), drawn=("LIGHT STRIP", "BADGE@front"), open=False, room=(.08, .06), tags=TAGS, label="Between the lamps",
         bow=nose_line(SPOT["grille"], ((0, 0), (.15, -.002), (.25, -.007), (.35, -.019))), lean=((-.06, .018), (0, 0), (.03, -.015), (.06, -.036))),
    Slot("mirrors", SPOT["mirrors"], corners(-.17, -.11, .10, .12), look="side", drawn=("MIRROR",), pair=True, open=False, room=(.06, .30), tags=TAGS, lean=((-.11, .015), (0, 0), (.12, -.032))),
    Slot("handles", SPOT["handles"], corners(-.135, -.060, .135, .060), look="side", drawn=("DOOR HANDLE@side", "DOOR LOCK@side"), pair=True, open=False, room=(.05, .09), tags=TAGS, sized=_handles),
    Slot("steps", (-1.50, .952, .330), corners(-.88, -.045, .88, .045), look="side", pair=True, open=False, room=(.35, .20), tags=TAGS, sized=_steps, label="Side step"),
)
# sizes: tasks/0887/REF-vans.md, type 5; empty weights are estimates
MODULE = VanType("electric", "Electric van", make, seam=seam, fields=_windows.FIELDS, waist=lambda v: 1.17, steps=(Step("l1", 2.989, 4.712), Step("l2", 3.238, 4.962)), roofs={"low": Roof(1.940, .10)}, forms={"closed": 7, "crew": 1, "glazed": 4},
                 rears=("gate", "doors", "glass"), drives=("rear", "four"), powers=("battery",), tyre=(.343, .215, .2163), track=(.80, .80), rims=("aero",), gross={"rear": 3.0, "four": 3.0}, kerb=1.80, battery=.35, usual={"length": "l1"},
                 colour="RAL 6027", often=1.5, offered=True, about="An electric van, two lengths", slots=SLOTS)
