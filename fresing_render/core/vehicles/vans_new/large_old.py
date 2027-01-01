"""The large van ten years older (task 0887d): 5.25 – 7.35 m, three wheelbases, three roofs, closed, crew, glazed and as a chassis cab. Upright and square,
the lamps standing beside the grille, a wide grey guard strip round it, painted flares over the wheels, the paint gone dull. Our own badge, grille and lamps."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from ..slots import Slot, about, corners
from ..van_frame import OPEN, Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_people import _windows
from ..van_kit import (FRONT, PLAIN, SIDE, TOP, circle, cross, far_off, grown, grown_cut, join, m3, prism, resample, solid, Cut, Form, Part, Pressed, Sheet, Van, bar, bowl, curve, cutter, dress, fr_badge, halves, lamp_box, lamp_over, less, number_plate,
                       plate, poly_sd, rbox, rect, revolve, round_lamp, rounded, smoothstep, soft_box, sym, tagged, through, tube)
from ..van_people._seat import seats


@dataclass(frozen=True)
class Rows:
    """What changes from length to length and from roof to roof: numbers of the drawing, never a stretch."""
    wb: float = 3.665                        # wheelbase
    over: float = 1.185                      # from the rear axle to the rear doors
    high: int = 1                            # 0 the low roof, 1 the high one, 2 the extra-high one

    @property
    def tail(self):
        return -self.wb - self.over


ROOF = {0: ([(-.690, 2.160, .06), (-.850, 2.238, .06), (-1.05, 2.305, .07), (-1.30, 2.350, .08), (-1.70, 2.374, .09), (-2.20, 2.380, .09)], [(.95, 2.376, .09), (.50, 2.355, .08), (.27, 2.318, .07), (.165, 2.262, .06), (.120, 2.190, .06)]),
        1: ([(-.700, 2.176, .06), (-.850, 2.296, .07), (-1.03, 2.418, .08), (-1.22, 2.516, .09), (-1.45, 2.582, .10), (-1.80, 2.616, .10), (-2.30, 2.626, .10)], [(.95, 2.620, .10), (.50, 2.602, .09), (.32, 2.580, .08), (.215, 2.544, .07), (.168, 2.490, .06)]),
        2: ([(-.700, 2.180, .06), (-.830, 2.340, .08), (-1.00, 2.548, .09), (-1.20, 2.750, .10), (-1.45, 2.892, .11), (-1.80, 2.968, .12), (-2.40, 2.995, .12)], [(.95, 2.990, .12), (.52, 2.965, .11), (.36, 2.915, .10), (.265, 2.825, .09), (.205, 2.660, .07), (.168, 2.500, .06)])}
TOP_AT = {0: 2.380, 1: 2.626, 2: 2.995}
RIDE = 0.0


def form(q: Rows) -> Form:
    t = q.tail
    front, rear = ROOF[q.high]
    out = [(.80, .332, .03), (.945, .350, .035, .012), (.978, .400, .05), (.992, .480, .06), (.992, .560, .06), (.984, .640, .06), (.973, .706, .06), (.965, .775, .06), (.952, .860, .06), (.938, .940, .06), (.920, 1.020, .055), (.893, 1.088, .05, .012),
           (.840, 1.139, .05, .016), (.740, 1.186, .05), (.600, 1.244, .05), (.450, 1.302, .05), (.300, 1.354, .05), (.150, 1.398, .05), (.037, 1.424, .055, .010), (-.150, 1.625, .06), (-.380, 1.866, .06), (-.608, 2.102, .06)]
    out += front + [(t + a, z, r) for a, z, r in rear]
    out += [(t + .070, 1.95, .06), (t + .018, 1.60, .06), (t, 1.30, .06), (t - .002, 1.05, .06), (t, .80, .06), (t + .008, .56, .06), (t + .030, .40, .05, .015), (t + .10, .372, .03), (t + .50, .360, .03), (-1.6, .333, .03), (.3, .330, .03)]
    low = [(0, 0), (.26, .010), (.40, .026), (.50, .052), (.60, .100), (.70, .170), (.77, .222), (.83, .262), (.88, .300), (.95, .37), (1.0, .46)]          # the bumper
    face = [(0, 0), (.26, .004), (.40, .014), (.50, .030), (.57, .066), (.638, .118), (.70, .145), (.80, .180), (.86, .205), (.90, .235), (.95, .30), (1.0, .40)]
    edge = [(0, 0), (.30, .010), (.53, .033), (.60, .066), (.657, .110), (.75, .140), (.82, .160), (.87, .180), (.92, .215), (1.0, .30)]
    lid = [(0, 0), (.30, .003), (.60, .010), (.80, .018), (.90, .026), (1.0, .045)]
    foot = [(0, 0), (.30, .010), (.60, .040), (.85, .084), (.92, .102), (1.0, .14)]
    head = [(0, 0), (.30, .011), (.60, .045), (.78, .092), (.84, .116), (.90, .16)]
    brow = [(0, 0), (.30, .008), (.60, .030), (.78, .060), (.84, .080), (.90, .12)]
    half = [(.30, .935), (.36, .950), (.45, .963), (.57, .980), (.70, .984), (.90, .985), (1.10, .985), (1.20, .982), (1.30, .974), (1.38, .966), (1.60, .944), (1.85, .915), (2.15, .879), (2.30, .852), (2.42, .812), (2.50, .772), (2.62, .705)]
    if q.high == 0:
        half = half[:13] + [(2.20, .870), (2.30, .846), (2.38, .820)]
    if q.high == 2:
        half = half[:14] + [(2.52, .822), (2.75, .780), (2.90, .748), (3.0, .725)]
    return Form(out, [(.62, low), (.80, face), (1.04, face), (1.10, edge), (1.19, lid), (1.42, foot), (2.05, head), (2.42, brow)], half, [(t + .02, .050), (t + .12, .036), (t + .30, .020), (t + 1.0, .008), (t + 1.8, 0), (.20, 0), (.32, .006), (.42, .026), (.55, .052), (.66, .082), (.75, .116), (.85, .180), (.95, .25)], (TOP_AT[q.high] - .26, .085), stern=.045)


# --------------------------------------------------------------------------------------------- outlines measured on photographs (two cameras worked out from fifty points each; within 5 to 8 mm)
ARCH = [(.386, .10), (.386, .420), (.375, .600), (.352, .700), (.318, .757), (.233, .806), (.120, .834), (0, .841), (-.100, .830), (-.196, .797), (-.290, .735), (-.360, .635), (-.400, .520), (-.440, .380), (-.452, .10)]
FLARE = through([(.424, .766), (.370, .830), (.270, .906), (.140, .954), (-.010, .964), (-.165, .940), (-.290, .880), (-.400, .785)], .03)            # its upper edge, painted, from the bumper to the guard strip
ARCH_REAR = [(.400, .10), (.400, .420), (.372, .580), (.318, .690), (.240, .757), (.130, .797), (0, .813), (-.110, .800), (-.215, .757), (-.310, .690), (-.380, .590), (-.425, .460), (-.445, .380), (-.450, .10)]
FLARE_REAR = through([(.400, .770), (.360, .800), (.280, .855), (.150, .913), (0, .938), (-.120, .930), (-.220, .892), (-.330, .828), (-.372, .782)], .03)
WS = sym(np.concatenate([through([(0, 1.4245), (.45, 1.4240), (.72, 1.4215), (.850, 1.4190)], .05), through([(.872, 1.4215), (.884, 1.434), (.886, 1.452)], .008), through([(.880, 1.60), (.862, 1.78), (.841, 1.95), (.8245, 2.045)], .04),
                        through([(.818, 2.068), (.805, 2.082), (.782, 2.0885)], .010), through([(.60, 2.0940), (.30, 2.0995), (0, 2.1015)], .05)]))
DOOR = np.concatenate([[(-1.189, .322), (-.560, .330)], through([(-.530, .470), (-.500, .575), (-.456, .690), (-.400, .780), (-.330, .848)], .03), [(-.258, .896), (-.252, 1.10), (-.252, 1.30)],
                       through([(-.254, 1.560), (-.272, 1.622), (-.363, 1.744), (-.522, 1.908), (-.633, 2.003), (-.738, 2.063), (-.910, 2.103), (-1.112, 2.128), (-1.330, 2.140)], .03), [(-1.349, 2.134), (-1.350, 1.85), (-1.338, 1.45), (-1.320, 1.067), (-1.273, .769)]])
FRAME = np.concatenate([[(-.446, 1.336)], [(-.446, 1.762)], through([(-.470, 1.790), (-.537, 1.853), (-.630, 1.937), (-.700, 1.987), (-.775, 2.025), (-.900, 2.056), (-1.070, 2.078), (-1.205, 2.084)], .02),
                        through([(-1.250, 2.070), (-1.280, 2.035), (-1.290, 1.985)], .012), through([(-1.279, 1.786), (-1.257, 1.672), (-1.222, 1.560), (-1.180, 1.489), (-1.120, 1.452), (-1.050, 1.434)], .02), [(-.750, 1.385), (-.470, 1.337)]])
SAIL = rounded([(-.262, 1.318), (-.440, 1.336), (-.440, 1.752), (-.372, 1.680), (-.300, 1.592), (-.262, 1.535)], [.012, .004, .004, 0, .03, .02], 3)               # black, before the small pane: on it the mirror
TIP = rounded([(-.030, 1.262), (-.120, 1.262), (-.243, 1.300), (-.243, 1.570), (-.200, 1.530)], [.012, .02, .010, .010, 0], 3)                                       # the black corner at the foot of the front pillar
VENT = lambda z: float(np.interp(z, [1.35, 2.05], [-.678, -.7265]))                                               # noqa: E731    (the bar between the small pane and the one that winds down)
LAMP = np.concatenate([[(.655, .822)], through([(.664, .944), (.680, 1.072), (.692, 1.130)], .03), through([(.753, 1.173), (.840, 1.212), (.935, 1.246)], .03), [(1.30, 1.32), (1.30, .80), (.90, .812)]])
LAMP_SIDE = np.concatenate([[(1.30, .815), (.751, .817)], through([(.741, .911), (.723, 1.018), (.691, 1.102), (.623, 1.177), (.545, 1.236)], .02), [(.536, 1.252), (.62, 1.30), (1.30, 1.34)]])
EYES = ((.764, .930, .060), (.790, 1.090, .046))                                                       # y, z, radius: the big round lens below, the smaller one over it
GRILLE = sym(np.concatenate([[(0, .776), (.500, .777), (.527, .782), (.646, .823)], through([(.655, .944), (.670, 1.070)], .03), [(.678, 1.108), (.655, 1.104), (.548, 1.082), (.300, 1.0745), (0, 1.073)]]))
INTAKE = sym([(0, .556), (.352, .556), (.374, .566), (.470, .676), (.462, .688), (0, .689)])
BOX = rounded([(.632, .548), (.815, .548), (.806, .667), (.640, .667)], [.012, .014, .014, .012], 3)
COWL = rounded([(.170, -.585), (.255, -.560), (.252, -.030), (.168, -.012)], .008, 3)
REAR_DOOR = {1: [(.003, .552), (.690, .552), (.752, .610), (.771, .660), (.793, .800), (.809, 1.186), (.837, 1.334), (.797, 1.843), (.756, 2.141), (.700, 2.415), (.683, 2.460), (.647, 2.489), (.600, 2.499), (.003, 2.508)],
             0: [(.003, .552), (.690, .552), (.752, .610), (.771, .660), (.793, .800), (.809, 1.186), (.837, 1.334), (.797, 1.843), (.768, 2.060), (.752, 2.140), (.728, 2.182), (.690, 2.200), (.600, 2.206), (.003, 2.212)]}
REAR_GLASS = rounded([(.014, 1.327), (.350, 1.336), (.750, 1.440), (.784, 1.494), (.730, 2.090), (.681, 2.120), (.014, 2.139)], [.004, .25, .04, .03, .045, .03, .004], 9)
REAR_CLEAR = rounded([(.119, 1.62), (.200, 1.455), (.240, 1.405), (.350, 1.434), (.620, 1.470), (.715, 1.53), (.672, 2.035), (.640, 2.064), (.200, 2.086), (.117, 2.02)], [.20, .06, .03, .20, .06, .04, .03, .04, .06, .05], 9)
FOLD = [(-.475, .9892), (-.62, 1.0079), (-.80, 1.0293), (-1.0, 1.0507), (-1.25, 1.0743), (-1.5, 1.0948), (-1.8, 1.1159), (-2.1, 1.1336), (-2.4, 1.1485), (-2.7, 1.1610), (-3.0, 1.1714), (-3.4, 1.1827), (-3.8, 1.1915), (-4.2, 1.1980)]
STRIP = (.572, .782)                                                                                   # the guard strip round the van
SLIDE = (-1.420, -2.936)

_FOOT = curve([(0, 0), (.30, .010), (.60, .040), (.85, .084), (.92, .102), (1.0, .14)])


def foot(y):
    """How far the screen's lower edge has gone back at y."""
    return _FOOT(np.abs(np.asarray(y, float)))


def opening(x, rear=False):
    """A wheel's opening in the side."""
    o = ARCH_REAR if rear else ARCH
    return np.concatenate([[o[0]], through(o[1:-1], .03), [o[-1]]]) + [x, 0]


def flare(x, rear=False):
    """The painted flare over a wheel: from its upper edge to the opening."""
    f = FLARE_REAR if rear else FLARE
    return np.concatenate([f, [(f[-1][0], .30), (f[0][0], .30)]]) + [x, 0]


def pressed(q: Rows, open_=False) -> Pressed:
    """The fields in the sides, the fold that climbs along them, the flares, the crease beside the bonnet, the folds of the high roof."""
    t, p = q.tail, Pressed()
    p.field(rounded([(-1.530, 1.338), (-1.535, 2.090), (t + .30, 2.090), (t + .275, 1.355)], [.115, .045, .055, .03], 6), -.014, .011)
    line = [*[a for a in FOLD if a[0] > t + 1.3], (t + .24, 1.203)]
    p.crease(line, -.0200, .070, "side", .45)                                                           # under it the sheet stands out: it looks at the sky
    p.crease([(-.26, 1.302), (-.12, 1.268), (-.03, 1.243), (.101, 1.206), (.300, 1.160), (.460, 1.120)], .013, .055, "side", .17)
    arches = [flare(0)] + ([] if open_ else [flare(-q.wb, True)])

    def press(P):
        x, y, z = P.T
        h = np.zeros(len(P))
        on = (np.abs(y) > .60) & (z < 1.05)
        if on.any():
            d = np.min([poly_sd(P[on][:, [0, 2]], a) for a in arches], axis=0)
            h[on] = .017 * (1 - smoothstep((d + .006) / .012)) * (1 - smoothstep((x[on] - .22) / .06) * smoothstep((.80 - z[on]) / .03))        # (over the bumper it has run out)
        on = (np.abs(y) > .60) & (z < .62) & (x < .3)                                                   # under the strip the sill leans in
        h[on] += -.010 * smoothstep((STRIP[0] - z[on]) / .02)
        on = x < t + .25                                                                                # the rear doors: a fold low down
        h[on] += -.008 * smoothstep((.812 - z[on]) / .014)
        return h
    rows = []
    for a in arches:
        for k in (-.020, -.006, 0, .006, .020):
            c = cutter(a, SIDE, .60, 1.6)(k)
            rows += [c, c.mirror([0, 1, 0])]
    rows += [cutter(rect(-9, -1, .3, z, 0, 1), SIDE, -2, 2)(0) for z in (STRIP[0], STRIP[0] - .02)] + [cutter(rect(-1, -1, 1, z, 0, 1), FRONT, t - .4, t + .25)(0) for z in (.812, .805, .798)]
    p.more(press, *rows)

    def dent(P):                                                                                        # … and one each side that falls from the lamp to the handle
        x, y, z = P.T
        a = np.abs(y)
        d = np.interp(a, [.34, .42, .52, .62, .80], [1.092, 1.112, 1.140, 1.158, 1.172]) - z
        return (x < t + .25) * .012 * np.maximum(d, 0) / .04 * np.exp((1 - (np.maximum(d, 0) / .04) ** 2) / 2) * smoothstep((a - .34) / .12)
    band = lambda d: np.array([(.34, 1.092 - d), (.42, 1.112 - d), (.52, 1.140 - d), (.62, 1.158 - d), (.80, 1.172 - d), (.80, 1.6), (.34, 1.6)])                        # noqa: E731
    p.more(dent, *[c for d in (-.004, .004, .04) for w in [cutter(band(d), FRONT, t - .4, t + .25)(0)] for c in (w, w.mirror([0, 1, 0]))])
    if q.high:                                                                                          # the long fold in the side of the high roof: over it the roof steps in
        p.crease([(-1.05, 2.250), (-1.20, 2.325), (-1.40, 2.352), (-2.90, 2.360), (t + .90, 2.350), (t + .42, 2.330)], -.0125, .035, "side", .22)
    if q.high == 2:
        p.crease([(-1.25, 2.560), (-1.45, 2.640), (-2.90, 2.655), (t + .90, 2.650), (t + .50, 2.62)], -.010, .040, "side", .25)
    if q.high:                                                                                          # … and one across the rear doors, over their windows
        up = 2.300 if q.high == 1 else 2.420
        p.more(lambda P: (P[:, 0] < t + .30) * -.0085 * np.maximum(1 - np.maximum(P[:, 2] - up, 0) / .07, 0) * smoothstep((P[:, 2] - up + .003) / .006) * smoothstep((.70 - np.abs(P[:, 1])) / .06),
               *[cutter(rect(-1, -1, 1, up + d, 0, 1), FRONT, t - .4, t + .30)(0) for d in (-.003, .003, .035, .070)])
    top = TOP_AT[q.high] - .13
    p.ribs((-.52, -.26, 0, .26, .52), t + .55, -1.75, .050, -.007, top)
    p.crease([(.12, .640), (.30, .622), (.55, .585), (.80, .545)], .010, .070, side=1, ends=.18)       # the bonnet: a soft fold each side
    return p


def bonnet(s) -> Cut:
    """From the shelf forward to the edge over grille and lamps, at the sides along the wings."""
    top, yy = s.B.top, np.linspace(0, .872, 24)
    half = np.concatenate([np.stack([.066 - foot(yy) * 1.02, yy], 1), rounded([(.02, .874), (.200, .880), (.326, .888), (.395, .895), (.532, .926), (.62, 1.0), (1.3, 1.0), (1.3, 0)], [.012, .3, .2, .1, .02, 0, 0, 0], 4)])
    lid = s.by("roof", np.concatenate([half, [(x, -y) for x, y in half[::-1]]]), top - 1.00)
    over = s.by("front", sym([(0, 1.0815), (.300, 1.0830), (.548, 1.0905), (.657, 1.1125), (.692, 1.137), (.753, 1.180), (.840, 1.219), (.935, 1.253), (1.3, 1.32), (1.3, 1.9), (0, 1.9)]), 1.2)
    return Cut(lambda off=0.0: lid(off) ^ over(off))


BACK, ROW, ROW_CAB = -1.50, .92, .86                                       # the wall behind the seats; metres a second row takes: in a van, on a chassis
FLOOR, HALF, BOXES, WBOX, BOX_HIGH = .64, .89, (.67, .50), .46, .23       # load floor, half its width, to the wheel boxes (single, twin tyres), half their length, their height


def back_at(v):
    return round(BACK - {"crew": ROW, "chassis_crew": ROW_CAB}.get(v.form, 0), 4)


def make(v):
    open_, end = v.form in OPEN, None
    q = Rows(high=0) if open_ else Rows(v.wheelbase, -(v.rear + .060) - v.wheelbase, {"low": 0, "high": 1, "extra_high": 2}[v.roof])
    if open_:                                                              # one shape for every length: it ends behind the cab
        end = back_at(v)
    van = v
    v, glazed, split = Van(v), van.rear_doors != "doors", van.split
    f = form(q)
    s = Sheet(v, f, pressed(q, open_), end)
    if v.close:
        s.S.fine = (.020, *s.S.fine[1:])
        v.own = {"BODY": .3, "SIDE PANEL": .3, "SLIDING DOOR": .3}                                # the wide sheet keeps the rows beside its pressed fields: without them the light breaks there
    if v.level == "light":
        v.begin = 2e-6                                                     # nearly few enough: hardly anything has to be thinned
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                               # noqa: E731
    for x, rear_ in ((0, False), (-wb, True))[:1 if open_ else 2]:
        v.arch(s, opening(x, rear_), x, .345, .478, (.52, .93), trim=0)
    # ---- glass
    clear = less(grown(WS, -.030), [(-1, 1.40), (1, 1.40), (1, 1.462), (-1, 1.462)], [(-1, 2.060), (1, 2.060), (1, 2.3), (-1, 2.3)], r=.030)
    clear = less(clear, [(-.62, 2.2), (-.55, 2.030), (-.44, 1.995), (.44, 1.995), (.55, 2.030), (.62, 2.2)], r=.045)                       # the print hangs down over the mirror, wide and flat
    s.pane("WINDSCREEN", "front", WS, inner=clear, back=.007, gap=.009, deep=1.90)
    pane = grown(FRAME, -.018)
    wind = less(pane, [(VENT(1.2) + .012, 1.2), (VENT(2.2) + .012, 2.2), (2, 2.2), (2, 1.2)], r=.010)
    fixed = less(pane, [(VENT(1.2) + .036, 1.2), (VENT(2.2) + .036, 2.2), (-3, 2.2), (-3, 1.2)], r=.010)
    s.pane("DOOR GLASS", "side", wind, band=.003, back=.013, gap=.003, deep=.45, edge="rubber")
    s.pane("QUARTER GLASS", "side", fixed, band=.008, back=.010, gap=.003, deep=.45)
    s.cut("DOOR WINDOW FRAME", s.by("side", FRAME, .45), "black", gap=.003, r=.003, depth=.012, lift=-.002)
    s.cut("DOOR SAIL", s.by("side", SAIL, .45), "black", gap=.003, r=.003, depth=.012, lift=.003)
    s.cut("PILLAR FOOT", s.by("side", TIP, .45), "black", gap=.003, r=.002, depth=.010, lift=.001)
    # ---- the shelf in front of the screen, the two slatted fields in the bonnet
    y = np.linspace(-.880, .880, 41)
    cowl = np.concatenate([np.stack([.098 - foot(y) * 1.02, y], 1), np.stack([.046 - foot(y), y], 1)[::-1]])
    s.sunk("COWL", s.by("roof", cowl, f.top - 1.24), .050, "black", "black", (-.25, 0, -1), gap=.004, r=.004)
    for k in (1, -1):
        o = COWL * [1, k]
        s.sunk("BONNET GRILLE", s.by("roof", o if k > 0 else o[::-1], f.top - 1.24), .024, "black", "dark", (-.25, 0, -1), gap=.002, r=.003)
        if near:
            for x in (.190, .211, .232):
                yy = k * np.linspace(.024, .562, 9)
                P, N = s.line(np.stack([np.full(9, x), yy], 1), "roof")
                out.append(bar("COWL SLAT", "black", P - N * .004, [(-.012, -.0085), (.002, -.0065), (.002, .0035), (-.012, .0015)], N))
    # ---- the face
    s.cut("HEAD LAMP COVER", s.wrap(LAMP, LAMP_SIDE), "clear", gap=.005, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", s.wrap(LAMP, LAMP_SIDE), .130, "bezel", "bezel", (-1, -.30, 0), .86, cut=False)
    room = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004))
    eyes = cutter(circle(EYES[0][0], EYES[0][1], EYES[0][2] + .010, 40), FRONT, 0, 1.3)(0) + cutter(circle(EYES[1][0], EYES[1][1], EYES[1][2] + .010, 40), FRONT, 0, 1.3)(0)
    if near:
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: room.one(off) - eyes, True), .024, .045)
    s.sunk("GRILLE", s.by("front", GRILLE), .100, "black", "dark", gap=.004, r=.004)
    s.sunk("INTAKE", s.by("front", INTAKE), .100, "black", "dark", gap=.002, r=.008)
    s.sunk("BUMPER BOX", s.by("pair", BOX), .034, "black", "black", gap=.002, r=.005)
    s.cut("BONNET", bonnet(s), "body", gap=.0045, r=.004, depth=.022, lift=.002)
    s.cut("FRONT BUMPER", full(BUMPER), "bumper_black", gap=.005, r=.006, depth=.030, lift=.012)
    # ---- flares, strip, sills
    arches = [opening(0), opening(-wb, True)]
    low = dict(gap=.002, r=.004, depth=.018, lift=.007)
    lips = [grown(a, .003) for a in arches]
    z0, z1 = STRIP
    s.cut("ARCH FLARE", s.by("side", less(flare_top(0), [(.25, .1), (1.3, .1), (1.3, .757), (.25, .757)], r=.0005)), "body", gap=.003, r=.003, depth=.018)
    if not open_:
        s.cut("ARCH FLARE", s.by("side", flare_top(-wb, True)), "body", gap=.003, r=.003, depth=.018)
    strip = lambda name, x0, x1, only=None, k=0, a=None: s.cut(name, s.by("side", _strip(x0, x1, lips, only, k, a)), "black", **low)                         # noqa: E731
    door = cross(grown(DOOR, -.0033))
    strip("DOOR GUARD", -1.262, -.300, lambda q: q ^ door)
    if not PLAIN[0]:
        strip("ARCH GUARD", -.640, -.150, lambda q: q - cross(grown(DOOR, .0033)), -1, 0)
    strip("SIDE GUARD", SLIDE[0] + .003, -1.279)
    if open_:
        strip("SIDE GUARD", -3.0, SLIDE[0] - .006)
    else:
        strip("SLIDE GUARD", SLIDE[1] + .003, SLIDE[0] - .006)
        if -wb + .47 < SLIDE[1] - .06:
            strip("SIDE GUARD", -wb + .150, SLIDE[1] - .006, None, 1, -wb)
        strip("SIDE GUARD", t + .260, -wb - .150, None, -1, -wb)
    # ---- handles, doors
    slides = {"right": "right", "both": "side"}.get(van.side_door, "")                                   # where a sliding door is
    lever(s, -1.170, 1.236, "side", 1)
    if van.form == "chassis_crew":
        lever(s, -1.640, 1.240, "side", -1)
    if slides and not open_:
        lever(s, -1.640, 1.240, slides, -1)
    if not open_:
        lever(s, -.175, 1.100, "back", -1)
    side_windows(s, van, t)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0065, r=.0045, depth=.030)
    if open_:
        if van.form == "chassis_crew":
            s.panel("CREW DOOR", "side", rounded([(SLIDE[0], .330), (SLIDE[0], 2.151), (-2.260, 2.157), (-2.260, .330)], .03, 4), gap=.0065, r=.0045, depth=.030)
    else:
        behind(s, v, van, q, f, slides, glazed)
    # ---- the joints of the sheet itself
    if near:
        gutter = [(-.62, 2.104), (-.80, 2.112), (-.95, 2.100), (-1.112, 2.118), (-1.34, 2.131), (-1.365, 2.150), (-1.41, 2.150), (-2.93, 2.163), (t + .9, 2.160), (t + .24, 2.146)]
        if not open_:
            s.cut("CORNER POST", s.by("side", [(t + .222, .10), (t + .222, 1.37), (t + .262, 2.146), (-9, 2.146), (-9, .10)], .30), "body", gap=.0025, r=.002, depth=.012)
        up = [(-9, 2.146), (-9, 3.4)]
        if q.high and not open_:                                                                         # a high roof is made of three lengths, their joints in line with the doors
            s.cut("ROOF FRONT", full([*gutter[:6], (-1.33, 2.36), (-1.20, 3.4), (3, 3.4), (3, 2.104)]), "body", gap=.0028, r=.0022, depth=.012)
            s.cut("ROOF MIDDLE", full([(-1.36, 2.150), (-2.932, 2.163), (-2.915, 2.36), (-2.86, 3.4), (-1.0, 3.4)]), "body", gap=.0028, r=.0022, depth=.012)
            s.cut("ROOF", full([(-2.0, 2.155), *gutter[7:], *up, (-2.0, 3.4)]), "body", gap=.0028, r=.0022, depth=.012)
        else:
            s.cut("ROOF", full([*gutter, *up, (3, 3.4), (3, 2.104)]), "body", gap=.0028, r=.0022, depth=.012)
        s.cut("WING", Cut(cutter(np.array([(-.246, .20), (-.246, 1.300), (-.120, 1.262), (-.020, 1.262), (.030, 1.425), (.10, 1.44), (1.3, 1.44), (1.3, .20)]), SIDE, .50, 1.7), True), "body", gap=.004, r=.003, depth=.020)
    s.rest("BODY")
    face(s, v)
    dressed(s, v, q, van, slides)
    # ---- inside and below
    v.lining(s, 1.72, .60)
    v.room(s, .66, 1.395, -.40, (-.93, .54), (-.62, 1.385, .85), back_at(van) + .015, single=False, behind=van.wall)
    inside(v, van, end)
    v.under(s, wb, .345, .90, .478, .985, floor=.50, tail=t, tank=van.power == "engine" and not open_)
    for p in out:
        if p.name.startswith("BULKHEAD"):                                                         # inside this roof's round shoulders
            k = smoothstep((p.V[:, 2] - 1.9) / .5)
            p.V = p.V * np.stack([np.ones(len(k)), 1 - .06 * k, 1 - .012 * k], 1)
        if p.name == "ENGINE TRAY":                                                               # the nose hangs low here: the tray lies above its lower edge
            p.V = p.V + [-.06, 0, .085]
    if open_:                                                                                     # its back wall, with a window
        o = section(s, end + .004)
        out.append(plate("CAB BACK", "body", o, FRONT, end - .002, end + .012))
        if near:
            out.append(plate("CAB BACK WINDOW", "gloss", rect(-.52, 1.50, .52, 1.94, .06, 4), FRONT, end - .005, end + .002, 0))
    return v.done(s, RIDE, split, end, () if open_ else [(k, (SLIDE[1] + t + .30) / 2, 1.72, 1.2, .5, None) for k in (1, -1)])


def _largest(q):
    return np.asarray(max(q.to_polygons(), key=lambda o: abs(np.sum(np.asarray(o)[:, 0] * np.roll(np.asarray(o)[:, 1], -1) - np.asarray(o)[:, 1] * np.roll(np.asarray(o)[:, 0], -1)))))


BUMPER = _largest(cross([(1.3, .1), (1.3, .700), (.944, .701), (.880, .728), (.800, .748), (.430, .757), (.28, .757), (.28, .10)]) - cross(grown(opening(0), .003)))          # the joint round the bumper, seen from the side; it ends at the wheel


def flare_top(x, rear=False):
    """The painted half ring over a wheel, down to the strip."""
    f = (FLARE_REAR if rear else FLARE) + [x, 0]
    o = np.asarray(max((cross(np.concatenate([f, [(f[-1][0], .30), (f[0][0], .30)]])) - cross(grown(opening(x, rear), .002)) - cross(rect(x - 2, -.2, x + 2, STRIP[1] - .002, 0, 1))).to_polygons(), key=len))
    return o


def _strip(x0, x1, lips, only=None, k=0, at=None):
    """A length of the guard strip up to the wheels' openings. ``k`` = -1 / 1: behind / ahead of the wheel at ``at`` it goes down along the opening to the sill."""
    z0, z1 = STRIP
    q = cross(rect(x0, z0, x1, z1, .0015, 1))
    if k and not PLAIN[0]:
        lip = lips[0] if at == 0 else lips[1]
        q = q + (cross(grown(lip, .052)) ^ cross(rect(at + min(k * .15, k * .62), .372, at + max(k * .15, k * .62), z0 + .01, 0, 1)))
    for a in lips:
        q = q - cross(a)
    return _largest(q if only is None else only(q))


def section(s, x):
    """The outside at x as an outline (y, z)."""
    M = s.S.whole.rotate((0.0, -90.0, 0.0)).slice(x).to_polygons()                                 # (x, y, z) -> (-z, y, x)
    o = max((np.asarray(q)[:, ::-1] * [1, -1] for q in M), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
    o = resample(o, 72 if s.near else 20)
    return o if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1)) > 0 else o[::-1]


def lever(s, x, z, look, hinge):
    """A door handle of that time: a round bowl in the sheet, across it a slim black lever that turns on its thicker end (``hinge``: 1 = towards +x, or +y at the rear)."""
    r, long = .063, .268
    way = {"side": (0, -1, 0), "right": (0, 1, 0), "back": (1, 0, 0)}[look]
    at = x + hinge * .025
    if s.near:
        s.sunk("HANDLE BOWL", s.by(look, circle(at, z - .006, r, 40 if s.van.close else 24)), .024, "body", "body", way, .72, gap=.001, r=.004)
    u = np.linspace(-.5, .5, 11 if s.near else 3)
    P, N = s.line(np.stack([x + hinge * u * long, z + (-.004 if look == "back" else .008) * (u + .5) - .004], 1), look)
    n = N.mean(0) / np.linalg.norm(N.mean(0))
    a, b = P[0], P[-1]
    P = a + (b - a) * (u + .5)[:, None] + n * (.010 + .010 * np.cos(math.pi * u))[:, None]
    high = np.interp(u, [-.5, -.46, -.36, .28, .44, .5], [.55, .85, 1.0, 1.15, 1.30, 1.0])
    L = []
    sec = np.array([(-.010, -.011), (.004, -.013), (.010, -.006), (.010, .006), (.004, .013), (-.010, .011)])
    side = np.cross([0, 0, 1.0], n)
    side /= np.linalg.norm(side)
    up = np.cross(n, side)
    V = np.concatenate([p + np.outer(sec[:, 0], n) + np.outer(sec[:, 1] * w, up) for p, w in zip(P, high)])
    m, i = len(sec), np.arange(len(sec))
    j = (i + 1) % m
    T = [q for r_ in range(len(P) - 1) for q in (np.stack([r_ * m + i, r_ * m + j, (r_ + 1) * m + j], 1), np.stack([r_ * m + i, (r_ + 1) * m + j, (r_ + 1) * m + i], 1))]
    e = np.stack([np.zeros(m - 2, int), np.arange(1, m - 1), np.arange(2, m)], 1)
    T += [e, (e + (len(P) - 1) * m)[:, ::-1]]
    T = np.concatenate(T)
    c = V.mean(0)
    if np.einsum("ij,ij->i", V[T].mean(1) - c, np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum() < 0:
        T = T[:, ::-1]
    from ..van_kit import part
    L.append(part("DOOR HANDLE", "black", V, T, 42))
    foot_ = P[-1] - n * .014
    L.append(dress(s.S, "DOOR HANDLE", "black", foot_, n, (.052, .034, .028), .008))
    if s.near:
        L.append(revolve("DOOR LOCK", "alu", [(0, .002), (.0085, .001), (.010, -.004)], 14, "x").moved(np.stack([n, side, up], 1), P[-1] + n * .011))
    s.out += L + [p.mirrored() for p in L] if look == "side" else L


def side_windows(s, van, t):
    """The windows behind the front doors: in the second row's side, or all along."""
    z0, z1, r = 1.385, 2.060, .060
    rows = {"crew": [(-1.600, -2.860)], "half": [(-1.600, -2.860)], "glazed": [(-1.600, -2.860), (-3.020, t + .345)], "chassis_crew": [(-1.545, -2.190)]}.get(van.form, ())
    for x0, x1 in rows:
        n = len(s.out)
        s.pane("SIDE GLASS", "side", rounded([(x1, z0), (x0, z0), (x0, z1), (x1, z1 - (.01 if x1 < -3.2 else 0))], r, 5), band=.032, back=.005, gap=.006, dots=((.006, .0030), (.014, .0020)))
        new = s.out[n:]
        s.out[n:] = [q for p in new for q in (halves(p) if p.name == "SIDE GLASS" and p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p])]


def inside(v, van, end):
    """A second row's seats, the load floor and its wheel boxes: things stand on them."""
    out, back = v.out, back_at(van)
    if van.form in ("crew", "chassis_crew") and v.near:
        z = .66 if end is not None else FLOOR + van.floor_up - RIDE
        out += seats([back + .33], (-.5, 0, .5), z, van.high - .22 - z)
        out.append(rbox("FLOOR", "interior", (BACK - back + .06, 1.70, .02), ((BACK + back) / 2, 0, z - .012), 0, 0))
    if end is not None or not v.near:
        return
    z, high, w, y = FLOOR + van.floor_up - RIDE, BOX_HIGH - van.floor_up, HALF, BOXES[1 if van.twin else 0]
    c, d = -van.wheelbase + WBOX - .01, -van.wheelbase - WBOX + .01
    for x0, x1, half in ((back, c, w), (c, d, y), (d, van.rear + .13, w)):
        out.append(rbox("LOAD FLOOR", "wood", (x0 - x1, 2 * half, .02), ((x0 + x1) / 2, 0, z - .011), 0, 0))
    y += .012
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (c - d, .01, high), (-van.wheelbase, k * y, z + high / 2 - .02), 0, 0), rbox("WHEEL BOX", "grey", (c - d, w - y, .01), (-van.wheelbase, k * (w + y) / 2, z + high - .02), 0, 0)]
        out += [rbox("WHEEL BOX", "grey", (.01, w - y, high), (x, k * (w + y) / 2, z + high / 2 - .02), 0, 0) for x in (c, d)]


def behind(s, v, van, q, f, slides, glazed):
    """The side behind the front door and the rear: sliding doors or panels, fuel flap, rail, lamps, rear doors with the plate, bumper."""
    near, t = v.near, q.tail
    slide = rounded([(SLIDE[0], .330), (SLIDE[0], 2.151), (SLIDE[1], 2.1635), (SLIDE[1], .342)], [.03, .03, .03, .02], 4)
    if slides:
        s.sunk("DOOR RAIL", s.by(slides, rounded([(SLIDE[1] - .012, 1.232), (SLIDE[1] - .012, 1.272), (t + .285, 1.282), (t + .285, 1.242)], .006, 2)), .042, "black", "black", (0, 1, 0), gap=.002, r=.004)
        s.panel("SLIDING DOOR", slides, slide, gap=.0065, r=.0045, depth=.030)
    s.panel("FUEL FLAP", "left", rect(-1.407, .800, -1.318, .965, .016, 4), gap=.0045, r=.003, depth=.014)
    if near and slides != "side":                                                                        # no door there: the panel's fine joint
        s.panel("SIDE PANEL", "left" if slides else "side", slide, gap=.0030, r=.0025, depth=.012)
    lz0, lz1 = .789, 1.360
    lamp = [(.795, lz0), (1.3, lz0), (1.3, lz1), (.8425, lz1), (.8425, 1.334), (.8135, 1.186), (.8005, .84)]
    rear_lamps(s, v, lamp, rounded([(t - .5, lz0), (t + .206, lz0), (t + .215, lz1), (t - .5, lz1)], [0, .012, .012, 0], 3), t)
    if glazed:
        s.pane("REAR GLASS", "backs", REAR_GLASS, inner=REAR_CLEAR, back=.004, gap=.006, mat="pane")
    s.sunk("PLATE BOWL", s.by("back", rounded([(.075, .580), (.720, .580), (.735, .770), (.060, .770)], [.04, .04, .02, .02], 4)), .022, "body", "body", (1, 0, 0), .97, gap=.002, r=.008)
    s.panel("REAR DOOR", "backs", rounded(np.asarray(REAR_DOOR[min(q.high, 1)], float), [.004, .02, .02, .02, .03, .05, .02, .3, .3, .03, .03, .03, .03, .004] if q.high else [.004, .02, .02, .02, .03, .05, .02, .3, .3, .03, .03, .03, .03, .004], 4), gap=.0065, r=.0045, depth=.030)
    s.cut("REAR BUMPER", Cut(cutter(np.array([(-1.3, .1), (1.3, .1), (1.3, .783), (.7965, .783), (.777, .660), (.757, .605), (.693, .546), (-.693, .546), (-.757, .605), (-.777, .660), (-.7965, .783), (-1.3, .783)]), FRONT, f.rear - .4, t + .250)),
          "bumper_black", gap=.005, r=.006, depth=.024, lift=.012)


# --------------------------------------------------------------------------------------------- the face, the things on the sheet
def face(s, v):
    """The lamps' insides, the grille, the intake, the bumper's things. The pattern and the lamps' faces are our own."""
    out, near = v.out, v.near
    L, lamps = [], []
    at = lambda y, z, back: s.line([(y, z)], "front")[0][0] - [back, 0, 0]                                          # noqa: E731
    n = 40 if v.close else 20
    for nm, kind, (y, z, r), back in (("dipped.L", "dipped", EYES[0], .034), ("main.L", "main", EYES[1], .040)):
        c = at(y, z, back)
        L += bowl("HEAD LAMP", nm, c, r, .75 * r, 1, True)
        lamps.append(round_lamp(nm, kind, c, r))
        if near:                                                                                 # a bright collar round each bowl
            M = cross(circle(y, z, r + .010, n)) - cross(circle(y, z, r + .001, n))
            L.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, c[0] - .012, c[0] + .012), 40))

    def guide(nm, kind, yz, high, back, mat, fn="", tag="POSITION LAMP"):
        P, N = s.line(yz if near else yz[::max(1, len(yz) - 1)], "front")
        b = high / 2 if near else max(high / 2, .010)
        if near:
            L.append(bar("HEAD LAMP MASK", "chrome", P - N * back, [(-.010, -b - .003), (.0015, -b - .003), (.0015, b + .003), (-.010, b + .003)], N))
        g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if near else "face")
        L.append(g), lamps.append(lamp_over(nm, kind, [g], function=fn))
    # our own arrangement: the amber lamp stands upright on the side to the grille, between the two bowls lies a short white bar
    guide("turn_front.L", "indicator", through([(.690, .880), (.697, .960), (.706, 1.040)], .02), .030, .016, "lens_amber", "left", "INDICATOR")
    guide("position.L", "front_position", through([(.752, 1.020), (.80, 1.022), (.838, 1.025)], .02), .010, .014, "white_lamp")
    v.pair(L, lamps)
    # the grille: a frame, two broad ribs joined by upright bars: open fields like a ladder's, the badge on the middle one
    rib = [(-.050, -.016), (-.008, -.024), (.004, -.016), (.007, .006), (-.002, .020), (-.050, .014)]
    s.across("GRILLE RIB", "black", GRILLE, (.868, .978), rib, .004, rise=.010)
    s.across("GRILLE FIN", "black", GRILLE, (.822, .923, 1.030), [(-.018, -.004), (0, -.003), (0, .003), (-.018, .004)], .030, rise=.010)
    s.upright("GRILLE BAR", "black", grown(GRILLE, -.008), [k * .104 for k in range(-6, 7) if k], [(-.040, -.008), (-.003, -.0065), (0, -.004), (0, .004), (-.003, .0065), (-.040, .008)], .008)
    if near:
        P, N = s.ring(GRILLE, "front", 130 if v.close else 44)
        out.append(bar("GRILLE FRAME", "black", P, [(-.055, -.002), (.004, -.002), (.007, .003), (.006, .014), (-.003, .018), (-.055, .010)], N, closed=True))
    s.cooler(GRILLE, .085)
    P, N = s.line([(0, .923)], "front")
    n_ = np.array([1.0, 0, .17]) / math.hypot(1, .17)
    if near:
        out.append(revolve("GRILLE BADGE FOOT", "black", [(0, .016), (.056, .016), (.062, .012), (.064, 0)], 28, "x").moved(np.stack([n_, [0, 1.0, 0], np.cross(n_, [0, 1.0, 0])], 1), P[0] - n_ * .006))
    out.extend(fr_badge(P[0] + n_ * .012, n_, .105, v.close) if near else [replace(p, name="BADGE FRONT") for p in fr_badge(P[0] + n_ * .012, n_, .105, near)])
    # the lower face
    slat = [(-.030, -.008), (-.002, -.010), (.004, -.003), (.002, .006), (-.030, .003)]
    s.across("INTAKE SLAT", "black", INTAKE, (.592, .624, .656), slat, .020)
    s.cooler(INTAKE, .085)
    if near:                                                                                    # a raised rim round it
        P, N = s.ring(grown(INTAKE, .024), "front", 90 if v.close else 40)
        out.append(bar("INTAKE RIM", "bumper_black", P, [(-.006, -.022), (.014, -.017), (.022, -.004), (.018, .010), (-.006, .024)], N, closed=True, angle=40))
    o = rounded([(-.285, .396), (.285, .396), (.285, .524), (-.285, .524)], .010, 3)
    x = float(s.front_x(0, .46)) + .016
    out.append(plate("BUMPER PLATE", "bumper_black", o, FRONT, x - .055, x, .005))
    out.extend(number_plate(np.array([x, 0, .460]), np.array([1.0, 0, 0])))
    L, lamps = [], []
    for z in (.575, .596, .617, .638):
        P, N = s.line([(y, z) for y in np.linspace(.648, .708, 4)], "front")
        L.append(bar("BUMPER RIB", "black", P - N * .022, [(-.014, -.004), (.004, -.005), (.006, 0), (.004, .005), (-.014, .004)], N))
    P, N = s.line([(.757, .608)], "front")
    n_ = N[0] * [1, .35, 0]
    n_ /= np.linalg.norm(n_)
    M = np.stack([n_, np.cross([0, 0, 1.0], n_), [0, 0, 1.0]], 1)
    L += [p.moved(M, P[0] - n_ * .022) for p in (tagged(revolve("FOG LAMP", "lens_white", [(0, .016), (.020, .014), (.034, .008), (.040, 0), (.040, -.010)], 28 if near else 10, "x"), "fog.L", "face"),
                                                  *([revolve("FOG LAMP RING", "gloss", [(.041, -.012), (.041, .006), (.045, .010), (.050, .006), (.050, -.012)], 28, "x")] if near else []))]
    lamps.append(lamp_over("fog.L", "front_fog", [L[-2 if near else -1]], (1, 0, 0)))
    v.pair(L, lamps)


def rear_lamps(s, v, lamp, side, t):
    """An upright lamp round each rear corner, five chambers behind one cover: from below fog, reversing, tail, stop, and amber at the top."""
    c = s.wrap(lamp, side, True)
    rows = ((.789, .864, "rear_fog", "rear_fog", "lens_red"), (.867, .975, "reversing", "reversing", "lens_white"), (.978, 1.108, "tail", "tail", "lens_red"), (1.111, 1.238, "stop", "stop", "lens_red"), (1.241, 1.360, "turn_rear", "indicator", "lens_amber"))
    lamps, lens = [], []
    for z0, z1, nm, kind, mat in rows:
        band = cutter(rect(t - 1, z0 + .0015, t + 1, z1 - .0015, 0, 1), SIDE, -1.7, 1.7)(0)
        a = grown_cut(c, -.009)
        p = s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0, a=a, b=band: a.one(min(off, 0)) ^ b, True), mat, gap=0, r=.0015, depth=.006, lift=.006)
        p.name = "TAIL LAMP LENS"
        lens.append((p, nm, kind))
    if v.near:
        s.cut("TAIL LAMP FRAME", c, "lens_red", gap=.004, r=.002, depth=.014)
    s.sunk("TAIL LAMP BOWL", grown_cut(c, -.006), .055, "bezel", "reflector", (1, -.55, 0), .90, cut=False)
    for p, nm, kind in lens:
        v.out.remove(p)
        z0, z1 = next(r[:2] for r in rows if r[2] == nm)
        glow = []
        if v.near:                                                                               # a bright round bowl behind each cover
            m = (z0 + z1) / 2
            P, N = s.line([(.890, m)], "back")
            n = np.array([-1.0, .55, 0]) / math.hypot(1, .55)
            M = np.stack([n, np.cross([0, 0, 1.0], n), [0, 0, 1.0]], 1)
            r = min(.050, (z1 - z0) * .46)
            glow.append(tagged(revolve("TAIL LAMP REFLECTOR", "reflector", [(0, -.012), (r * .55, -.009), (r, .006), (r + .003, .004)], 20 if v.close else 12, "x").moved(M, P[0] - n * .024), nm + ".L", "reflector"))
        for q, k, fn in zip(halves(p), "LR", ("left", "right")):
            mine = [tagged(q, f"{nm}.{k}", "lens" if v.near else "face")]
            mine += glow if k == "L" else [tagged(g.mirrored(), f"{nm}.R") for g in glow]
            v.out += mine
            lamps.append(lamp_over(f"{nm}.{k}", kind, mine[:1], (-1, 0, 0), **({"function": fn} if kind == "indicator" else {})))
    v.lamps += lamps


def dressed(s, v, q, van, slides):
    """What sits on the sheet: rail, hinges, mirrors, markers, step, plate, wipers, aerial, high stop lamp."""
    out, near, t, wb, open_ = v.out, v.near, q.tail, q.wb, van.form in OPEN
    s.strip("BELT SEAL", "black", [(x, np.interp(x, [-1.10, -.750, -.47], [1.462, 1.402, 1.354])) for x in np.linspace(-1.09, -.47, 9)], [(-.010, -.010), (.004, -.009), (.007, 0), (.004, .009), (-.010, .010)], "side")
    s.strip("WINDOW GUIDE", "black", [(VENT(z) + .024, z) for z in np.linspace(1.392, 1.985, 4)], [(-.012, -.013), (.001, -.012), (.003, 0), (.001, .012), (-.012, .013)], "side")
    if slides and not open_:
        s.strip("DOOR RAIL BAR", "alu", [(x, np.interp(x, [t + .285, SLIDE[1]], [1.262, 1.252])) for x in np.linspace(t + .31, SLIDE[1] - .04, 12)], [(-.038, -.012), (-.012, -.012), (-.012, .004), (-.038, .004)], slides)
    L = []
    for z in () if open_ else (.752, 1.748) if near else (1.748,):                                       # bright hinges, two bolts in each leaf
        edge = .800 if z > 1.3 else .790
        a, b = s.line([(edge - .034, z)], "back"), s.line([(edge + .042, z)], "back")
        m = np.array([s.line([(edge + .003, z)], "back")[0][0][0] - (0 if z > 1.3 else .010), edge + .003, z])
        nn = np.array([-1.0, .18, 0]) / math.hypot(1, .18)
        off = .003 if z > 1.3 else .014
        L += [dress(s.S, "REAR DOOR HINGE", "alu", a[0][0] + a[1][0] * .003, a[1][0], (.052, .078, .010), .003), dress(s.S, "HINGE PLATE", "alu", b[0][0] + b[1][0] * off, b[1][0], (.066, .078, .010), .003),
              tube("HINGE PIN", "alu", [m + nn * .013 - [0, 0, .039], m + nn * .013 + [0, 0, .039]], .0090, 12)]
        if near:
            L += [revolve("HINGE BOLT", "dark", [(0, .003), (.007, .0025), (.0085, 0)], 10, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], a[0][0] + np.array([-.008, -.004, h])) for h in (-.020, .020)]
        if van.rear_doors == "wide":                                                                 # opens round to the side: a long arm over the corner
            a = s.line([(edge + .012, z), (edge + .040, z)], "back")
            b = s.line([(t + .16, z), (t + .30, z)], "side")
            L.append(bar("HINGE ARM", "body", np.concatenate([a[0] + a[1] * .016, b[0] + b[1] * .014]), [(-.004, -.026), (.004, -.026), (.004, .026), (-.004, .026)], np.concatenate([a[1], b[1]])))
    if L:
        v.pair(L)
    mirrors(s, v)
    # markers and reflectors
    L, lamps = [], []
    for k, x in enumerate([-1.350] if open_ else [-1.350, -wb + .848 if wb > 4 else -2.62, t + .352]):
        P, N = s.line([(x, .640)], "side")
        if near:
            L.append(dress(s.S, "SIDE MARKER BASE", "black", P[0] + N[0] * .008, N[0], (.092, .044, .012), .006))
        p = tagged(dress(s.S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .014, N[0], (.076, .032, .012), .008), f"side_{k + 1}.L", "face")
        L.append(p), lamps.append(lamp_over(f"side_{k + 1}.L", "side_marker", [p], (0, 1, 0)))
    if not open_:
        P, N = s.line([(.600, .480)], "back")
        p = tagged(dress(s.S, "REAR REFLECTOR", "lens_red", P[0] + [-.080, 0, 0], np.array([-1.0, 0, 0]), (.150, .052, .008), .003), "reflector.L", "face")
        L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    v.pair(L, lamps)
    if not open_:
        rear(s, v, q, van)
    if near:
        wipers(s, v)
        P, N = s.line([(-.80 if q.high else -.78, 0)], "roof")
        out.append(soft_box("AERIAL FOOT", "black", (.110, .046, .040), P[0] + [0, 0, .010], r=.020, taper=.5))
        out.append(tube("AERIAL", "black", [P[0] + [0, 0, .015], P[0] + [-.030, 0, .17], P[0] + [-.075, 0, .43]], [.0065, .0035, .0028], 7))
        P, N = s.line([(0, 2.030)], "front")
        out.append(dress(s.S, "SENSOR BOX", "dark", P[0] - N[0] * .045, N[0], (.10, .06, .050), .012))
        for x in (0,) if open_ else (0, -wb):
            v.pair([rbox("MUD FLAP", "black", (.010, .225, .15), (x - .458, .868, .325), .004, 1)])


def mirrors(s, v):
    """One upright housing with a wide-angle glass under the main one, on a short thick foot; amber in its lower outer corner."""
    near = v.near
    L, lamps = [], []
    x, y, z = (-.400, -.235), (1.000, 1.200), (1.335, 1.680)
    shell, rim = v.mirror_shell("MIRROR", "bumper_black", x, y, z, .20, (.05, .045, .07, .06))
    L.append(shell)
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(shell.V.tolist(), shell.T.tolist())
    hits = [h for h in (tree.ray_cast((1.0, a, b), (-1, 0, 0)) for a, b in ((1.110, 1.370), (1.140, 1.376), (1.166, 1.389), (1.184, 1.413), (1.188, 1.446))[::1 if near else 2]) if h[0] is not None]
    turn = [h[1] if h[1].x > 0 else -h[1] for h in hits]
    band = tagged(bar("MIRROR INDICATOR", "lens_amber", [tuple(h[0] + n * .001) for h, n in zip(hits, turn)], [(-.006, -.012), (.0005, -.012), (.0022, -.007), (.0022, .007), (.0005, .012), (-.006, .012)], [tuple(n) for n in turn]), "turn_mirror.L", "face")
    L.append(band), lamps.append(lamp_over("turn_mirror.L", "indicator", [band], (1, 0, 0), function="left"))
    o = rim[:, 1:]
    for z0, z1 in ((1.440, 1.672), (1.345, 1.426)):
        g = less(grown(o, -.011), [(0, 0), (2, 0), (2, z0), (0, z0)], [(0, z1), (2, z1), (2, 3), (0, 3)], r=.012)
        r2 = np.concatenate([np.interp(g[:, 0], np.sort(o[:, 0]), rim[np.argsort(o[:, 0]), 0])[:, None], g], 1)
        L += v.glass_in(r2, .004, .004)
    lean = np.polyfit(o[:, 0], rim[:, 0], 1)
    tt = np.asarray(m3.triangulate([o]), int)
    V = np.stack([np.polyval(lean, o[:, 0]) + .006, o[:, 0], o[:, 1]], 1)
    n = np.cross(V[tt[:, 1]] - V[tt[:, 0]], V[tt[:, 2]] - V[tt[:, 0]])
    L.append(Part("MIRROR", "black", V, tt if n[:, 0].sum() < 0 else tt[:, ::-1], np.tile([-1.0, 0, 0], (len(V), 1))))
    P, N = s.line([(-.340, 1.420)], "side")
    P, N = P[0], N[0]
    L.append(bar("MIRROR ARM", "black", through([P - N * .012, P + N * .030, [-.345, 1.012, 1.440], [-.345, 1.050, 1.445]], .02), [(-.044, -.018), (-.036, -.026), (.030, -.026), (.040, -.016), (.040, .016), (.030, .026), (-.036, .026), (-.044, .018)], np.array([0, 0, 1.0])))
    L.append(dress(s.S, "MIRROR SOCKET", "black", P + N * .008, N, (.128, .130, .030), .014))
    v.pair(L, lamps)


def rear(s, v, q, van):
    """Step, plate with its lamp, stops for the open doors, high stop lamp, badge."""
    out, near, t = v.out, v.near, q.tail
    P, _N = s.line([(y, .47) for y in np.linspace(-.80, .80, 25 if near else 7)], "back")
    P[:, 2] = .485
    P[:, 0] += .062 * smoothstep((np.abs(P[:, 1]) - .66) / .14)                          # at its ends it goes over into the corners
    out.append(bar("REAR STEP", "bumper_black", P, [(-.06, -.058), (.060, -.054), (.076, -.040), (.079, .036), (.070, .052), (.056, .058), (-.06, .058)], np.array([-1.0, 0, 0])))
    if near:
        P, _N = s.line([(y, .47) for y in np.linspace(-.60, .60, 31)], "back")
        P[:, 2] = .542
        out.append(join([rbox("STEP TREAD", "black", (.030, .012, .003), p + [-.032, 0, 0], .001, 0) for p in P]))
    P, N = s.line([(.390, .660)], "back")
    out.append(rbox("PLATE HOLDER", "black", (.010, .535, .124), P[0] - N[0] * .012, .003, 1))
    out.extend(number_plate(P[0] - N[0] * .006, np.array([-1.0, 0, 0])))
    P, N = s.line([(y, .782) for y in np.linspace(.045, .735, 9 if near else 2)], "back")
    out.append(bar("PLATE VISOR", "black", P, [(-.010, -.024), (.028, -.022), (.036, -.014), (.034, .012), (.024, .024), (-.010, .026)], np.array([-1.0, 0, 0])))
    for tag, y in (("L", .505), ("R", .265)):
        p, a = lamp_box("PLATE LAMP", f"plate.{tag}", "plate", (.014, .06, .006), s.line([(y, .782)], "back")[0][0] + [-.028, 0, -.023], (.36, 0, -.93), .002, "white_lamp")
        out.append(p), v.lamps.append(a)
    P, N = s.line([(0, 2.535 if q.high else 2.250)], "back")
    n = np.array([-1.0, 0, .12]) / math.hypot(1, .12)
    out.append(dress(s.S, "STOP LAMP HOUSING", "body", P[0] + n * .000, n, (.356, .044, .030), .010))
    p = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + n * .016, n, (.336, .028, .010), .003), "stop_high", "face")
    out.append(p), v.lamps.append(lamp_over("stop_high", "stop", [p], (-1, 0, 0)))
    if near:
        P, N = s.line([(.530, 1.239)], "back")
        M = np.array([[-1.0, 0, 0], [0, 1, 0], [0, 0, -1]])
        v.pair([revolve("DOOR STOP", "rubber", [(0, .034), (.020, .033), (.027, .026), (.029, .008), (.036, .004), (.037, -.004)], 22 if v.close else 14, "x").moved(M, P[0])])
        P, N = s.line([(-.52, .930)], "back")
        out.extend(fr_badge(P[0], N[0], .085, v.close))


def wipers(s, v):
    """Two wipers at rest: their feet in the shelf, blades lying on the glass along its lower edge, tips towards the kerb."""
    L = []
    for y, tip in ((.600, -.140), (-.110, -.800)):
        blade = through([(y - .045, 1.440), ((y + tip) / 2, 1.440), (tip, 1.446)], .06)
        b, bn = s.line(blade, "front")
        b = b - bn * .009
        L.append(bar("WIPER BLADE", "black", b + bn * .013, [(.008, -.006), (.008, .006), (.000, .008), (-.012, .0015), (-.012, -.0015), (.000, -.008)], bn))
        k = len(b) // 2
        f = np.array([.072 - foot(y), y, 1.380])
        L.append(revolve("WIPER FOOT", "black", [(0, .028), (.012, .027), (.017, .018), (.018, 0)], 18, "z").moved(t=f))
        c = b[k] + bn[k] * .022
        e = b[max(k - 5, 1)] + bn[max(k - 5, 1)] * .022
        L.append(bar("WIPER ARM", "black", through([f + [0, 0, .018], f + [-.016, -.055, .030], e, c], .03), [(-.004, -.008), (.003, -.007), (.0045, 0), (.003, .007), (-.004, .008)], [.7, 0, .7]))
    v.out += L


def distant(v):
    """The van for further away than Traffic (from 70 m): at most 1,000 triangles without its wheels (tasks/0885, the fifth level)."""
    return far_off(make, v)


def seam(v):
    open_, back = v.form in OPEN, back_at(v)
    end = v.rear if not open_ else back - .20
    flat = (-1.45, round(end + .36, 4), .72) if not open_ else (-1.30 if v.form != "chassis_crew" else -1.45, round(back + .05, 4), .72)
    return VanSeam(driver=(-1.030, 0.54, 1.085 + RIDE), wheel=(-0.62, 0.54, 1.385 + RIDE, 0.85, .20), beside=(-0.660, -0.220),
                   second=(back_at(v) + .23, (-.5, 0., .5), 1.085 + RIDE) if v.form in ("crew", "chassis_crew") else (), front=1.00, width=2.05, back=back, floor=.72 if open_ else FLOOR, half=HALF, half_top=.78, tail=round(end + .13, 4), side=SLIDE, boxes=BOXES, arch=WBOX,
                   top=flat, dip=.04 if v.form == "chassis" else 0.0, mounts={"bumper": Mount((1.00, 0.0, .55), (1.0, 0.0, 0.0), .92, .25)})


ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew")
_T, SHUT = ("van", "now", "large_old"), {"form": ALL}
REAR_AT = -4.91                                                              # ``v.rear`` of the length the slots were measured at


def _back(at):
    """What stands at the rear end moves with it (measured at 5.91 m)."""
    return lambda v: {"at": (round(at[0] + v.rear - REAR_AT, 4), *at[1:])}


_NOSE = ((-.985, -.600), (-.95, -.330), (-.90, -.240), (-.793, -.150), (-.595, -.067), (-.397, -.012), (0, 0), (.397, -.012), (.595, -.067), (.793, -.150), (.90, -.240), (.95, -.330), (.985, -.600))
# measured from its own drawing (``slots.measured``, ``slots.surface``)
SLOTS = (
    Slot("bumper", (1.004, 0, .527), about((1.004, 0, .527), ((-.910, .312), (.910, .312), (.935, .360), (.950, .440), (.968, .600), (.985, .757), (.800, .752), (.660, .732), (.520, .703), (-.520, .703), (-.660, .732), (-.800, .752), (-.985, .757), (-.968, .600), (-.950, .440), (-.935, .360))),
         drawn=("FRONT BUMPER", "BUMPER BOX", "BUMPER PLATE", "BUMPER RIB", "INTAKE", "FOG LAMP", "NUMBER PLATE@front"), room=(.64, .08), tags=_T, bow=_NOSE, lean=((-.222, -.020), (-.05, 0), (.05, 0), (.23, -.030))),
    Slot("headlamps", (.826, .768, 1.025), about((0, .768, 1.025), ((.638, .820), (.846, .815), (.848, 1.018), (.858, 1.102), (.884, 1.177), (.930, 1.236), (.840, 1.212), (.748, 1.178), (.672, 1.140), (.655, 1.080), (.646, .944))),
         drawn=("HEAD LAMP", "INDICATOR", "POSITION LAMP"), pair=True, room=(.24, .07), form="van_large_old", tags=_T, bow=((-.113, 0), (-.03, -.025), (.035, -.055), (.080, -.073), (.116, -.108), (.162, -.130)), lean=((-.208, 0), (0, -.030), (.105, -.068), (.157, -.100), (.215, -.170))),
    Slot("grille", (.963, 0, .938), about((0, 0, .938), GRILLE), drawn=("GRILLE", "BADGE@front"), room=(.13, .07), form="van_large_old", tags=_T,
         bow=((-.678, -.095), (-.56, -.040), (-.40, -.012), (0, 0), (.40, -.012), (.56, -.040), (.678, -.095)), lean=((-.163, 0), (0, -.025), (.10, -.047), (.17, -.075))),
    Slot("mirrors", (-.330, .974, 1.475), corners(-.10, -.15, .11, .215), look="side", drawn=("MIRROR@side",), pair=True, open=False, room=(.06, .30), tags=_T, lean=((-.145, 0), (0, -.012), (.145, -.029), (.215, -.040))),
    Slot("steps", (-1.83, .955, .43), corners(-1.15, -.04, 1.15, .04), look="side", pair=True, open=False, room=(.05, .18), tags=_T, only=SHUT, sized=lambda v: {"at": (round(-v.wheelbase / 2, 4), .955, .43), "outline": corners(.62 - v.wheelbase / 2, -.04, v.wheelbase / 2 - .62, .04)}, label="Side step",
         lean=((-.04, -.012), (.04, 0))),
    Slot("taillamps", (-4.837, .880, 1.0745), about((0, .880, 1.0745), ((.795, .789), (.972, .789), (.972, 1.360), (.8425, 1.360), (.8135, 1.186), (.8005, .84)), "rear"), "rear", drawn=("TAIL LAMP",), pair=True, room=(.24, .05), form="van_large_old", tags=_T, only=SHUT,
         sized=_back((-4.837, .880, 1.0745)), bow=((-.096, 0), (.0, -.004), (.05, -.022), (.075, -.05), (.095, -.13))),
    Slot("plateholder", (-4.818, .391, .693), corners(-.355, -.115, .355, .118), "rear", drawn=("NUMBER PLATE@rear", "PLATE HOLDER", "PLATE VISOR", "PLATE LAMP"), open=False, room=(.05, .09), tags=_T, only=SHUT, sized=_back((-4.818, .391, .693))),
)
# sizes: tasks/0887/REF-vans.md, type 4; empty weights are estimates
MODULE = VanType("large_old", "Large van, ten years older", make, seam=seam, fields=_windows.FIELDS, waist=lambda v: 1.12,
                 steps=(Step("l1", 3.250, 5.245, ("low", "high"), (*ALL, *BARE), 5.30), Step("l2", 3.665, 5.910, ("low", "high", "extra_high"), (*ALL, *BARE), 5.90), Step("l3", 4.325, 6.940, ("high", "extra_high"), (*ALL, *BARE), 6.93), Step("l4", 4.325, 7.345, ("high", "extra_high"), ("closed",))),
                 roofs={"low": Roof(2.385, .30), "high": Roof(2.630, .15), "extra_high": Roof(3.000, 0.0)}, forms={"closed": 8, "crew": 2, "half": 1, "glazed": 1, "chassis": 3, "chassis_crew": 1.5}, drives=("rear", "twin", "four"),
                 tyre=(.345, .225, .2032), twin=(.350, .195, .2032), track=(.880, .880), rims=("steel_ovals", "cover"), gross={"rear": 3.5, "twin": 5.0, "four": 3.5}, kerb=2.00, usual={"length": "l2", "roof": "high", "rear_doors": "glass"}, colour="RAL 9002", often=2,
                 tired=.55, about="A large van of about 2010, four lengths and three roofs", slots=SLOTS)
