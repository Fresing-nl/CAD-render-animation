"""The medium van of today (task 0887c): 4.90 and 5.30 m, two wheelbases, three roofs, closed, crew, glazed and as a chassis cab. Our own badge, grille and light."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import van_more as M
from ..slots import Also, Slot, about, corners
from ..spec import Rule
from ..van_frame import OPEN, Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_people import _windows
from ..van_kit import (FRONT, SIDE, TOP, far_off, Cut, Form, Pressed, Sheet, Van, bar, circle, cross, curve, cutter, dress, fewer, fr_badge, grown, less, number_plate, part, plate, poly_sd, prism, rbox, rect, replace, revolve,
                       rounded, smoothstep, soft_box, solid, sym, tagged, through, tube, lamp_over)


@dataclass(frozen=True)
class Rows:
    """What changes from length to length and from roof to roof: numbers of the drawing, never a stretch."""
    wb: float = 3.000                        # wheelbase
    over: float = .998                       # from the rear axle to the rear bumper's end
    high: int = 0                            # 0 the low roof, 1 the raised one, 2 the high one

    @property
    def tail(self):
        return -self.wb - self.over


# the roof: from the screen's top backwards (x), and before the rear end (metres ahead of it)
ROOF = {0: ([(-.622, 1.878, .06, .02), (-.749, 1.902), (-.957, 1.928), (-1.270, 1.949), (-1.478, 1.957), (-1.95, 1.967)], [(1.20, 1.973), (.75, 1.964), (.386, 1.942)]),
        1: ([(-.600, 1.875, .06, .02), (-.800, 2.012), (-.960, 2.090), (-1.130, 2.130), (-1.40, 2.148), (-1.95, 2.158)], [(1.20, 2.160), (.75, 2.152), (.440, 2.128)]),
        2: ([(-.590, 1.880, .06, .02), (-.800, 2.052), (-1.027, 2.236), (-1.220, 2.362), (-1.381, 2.440), (-1.560, 2.468), (-1.95, 2.474)], [(1.10, 2.474), (.70, 2.470), (.46, 2.448)])}
REAR = {0: [(.262, 1.931, .06, .010), (.264, 1.900, .06, .008), (.245, 1.845)], 1: [(.330, 2.106, .06, .012), (.322, 2.060, .06), (.266, 1.900)], 2: [(.392, 2.420, .06, .014), (.372, 2.350, .06), (.300, 2.080), (.250, 1.880)]}
TOP_AT = {0: 1.973, 1: 2.160, 2: 2.474}
RIDE = .017                                                                                                   # the empty van stands this much higher than the sheet draws it


def form(q: Rows) -> Form:
    t = q.tail
    nose = [(.500, .235, .03, .02), (.708, .246, .04, .02), (.833, .280, .05, .015), (.889, .330, .06, .012), (.905, .400, .07), (.907, .500, .07), (.906, .575, .07), (.898, .618, .06), (.876, .660, .06), (.862, .736, .06), (.859, .815, .06),
            (.850, .880, .06), (.832, .950, .06, .010), (.808, .990, .06, .010), (.771, 1.052, .06, .02), (.708, 1.110, .05), (.604, 1.162, .05), (.500, 1.203, .05), (.396, 1.241, .05), (.300, 1.275, .05, .008), (.232, 1.293, .05, .006),
            (.206, 1.297, .05, .006), (-.050, 1.484, .055), (-.300, 1.665, .055), (-.500, 1.808, .055, .014)]
    front, back = ROOF[q.high]
    out = nose + [p if len(p) > 2 else (*p, .06) for p in front] + [(t + a, z, .065) for a, z in back] + [(t + a, z, *(r or (.07,))) for a, z, *r in REAR[q.high]]
    out += [(t + .214, 1.756, .07), (t + .188, 1.652, .075), (t + .162, 1.496, .085), (t + .141, 1.340, .09), (t + .126, 1.184, .095), (t + .114, 1.080, .095), (t + .096, .960, .095), (t + .090, .760, .095)]
    out += [(t + .084, .640, .09), (t + .046, .535, .09), (t + .002, .450, .10)]
    out += [(t, .390, .10), (t + .024, .330, .08, .02), (t + .20, .300, .04), (-q.wb, .270, .03), (-1.5, .265, .03), (.20, .245, .03)]
    low = [(0, 0), (.20, .004), (.30, .012), (.40, .026), (.50, .054), (.605, .106), (.70, .168), (.757, .212), (.82, .275), (.862, .335), (.90, .42), (.95, .56)]
    foot = [(0, 0), (.20, .004), (.30, .015), (.40, .034), (.50, .058), (.60, .092), (.70, .134), (.80, .196), (.85, .250), (.90, .34)]
    head = [(0, 0), (.20, .004), (.35, .017), (.50, .046), (.60, .078), (.68, .112), (.75, .152), (.85, .23)]
    half = [(.22, .912), (.30, .926), (.42, .938), (.55, .943), (.80, .940), (.95, .936), (1.05, .930), (1.12, .921), (1.20, .909), (1.30, .895), (1.40, .879), (1.50, .860), (1.60, .839), (1.70, .816), (1.80, .791), (1.90, .764), (2.10, .712), (2.30, .666), (2.46, .632)]
    narrow = [(t, .085), (t + .10, .068), (t + .32, .046), (t + .62, .022), (t + .92, .006), (t + 1.35, 0), (-.60, 0), (-.20, .003), (.10, .010), (.30, .018), (.50, .034), (.70, .060)]
    return Form(out, [(.99, low), (1.297, foot), (1.86, head)], half, narrow, (TOP_AT[q.high] - .17, .072), stern=.115)


# --------------------------------------------------------------------------------------------- outlines read from the drawing
ARCH = [(.425, .10), (.425, .270), (.415, .400), (.385, .505), (.335, .595), (.265, .672), (.175, .727), (.090, .755), (0, .764), (-.090, .757), (-.170, .732), (-.250, .686), (-.320, .612), (-.370, .515), (-.402, .400), (-.420, .270), (-.420, .10)]
WS = sym(np.concatenate([through([(0, 1.3035), (.40, 1.3035), (.70, 1.302), (.785, 1.3015)], .05), through([(.800, 1.314), (.797, 1.36), (.776, 1.47), (.748, 1.595), (.720, 1.705), (.700, 1.780)], .03),
                         through([(.692, 1.800), (.678, 1.815), (.655, 1.823)], .010), through([(.56, 1.834), (.40, 1.845), (.20, 1.8535), (0, 1.856)], .05)]))
DOOR = np.concatenate([[(-1.345, .288), (-.36, .288), (-.33, .450), (-.27, .600), (-.226, .660)], [(-.224, .95), (-.225, 1.19)],                       # over the wheel's opening: that one cuts its edge

                       through([(-.226, 1.285), (-.238, 1.345), (-.270, 1.392)], .012), through([(-.400, 1.508), (-.500, 1.602), (-.600, 1.688), (-.700, 1.752), (-.800, 1.788), (-.900, 1.804), (-1.10, 1.814), (-1.345, 1.819)], .02)])
FRAME = np.concatenate([[(-1.196, 1.214), (-.700, 1.204), (-.345, 1.174), (-.140, 1.166)], through([(-.110, 1.184), (-.118, 1.204), (-.150, 1.236)], .01),
                        through([(-.240, 1.332), (-.380, 1.470), (-.500, 1.577), (-.620, 1.676), (-.720, 1.737), (-.820, 1.768), (-1.00, 1.782), (-1.255, 1.788)], .02), [(-1.272, 1.784), (-1.277, 1.770), (-1.212, 1.232)]])
PANE = np.concatenate([[(-1.180, 1.246), (-.372, 1.228), (-.372, 1.424)], through([(-.392, 1.448), (-.500, 1.548), (-.620, 1.646), (-.722, 1.706), (-.822, 1.738), (-1.00, 1.752), (-1.225, 1.757)], .02), [(-1.242, 1.752), (-1.244, 1.738), (-1.192, 1.258)]])
LAMP = rounded([(.497, .826), (.515, .984), (.700, 1.000), (1.30, 1.050), (1.30, .800), (.900, .812), (.700, .796), (.630, .800)], [.006, .010, .1, 0, 0, .05, .04, .03], 4)
LAMP_SIDE = rounded([(1.30, 1.060), (.700, .998), (.345, .988), (.322, .976), (.470, .842), (.560, .808), (.700, .796), (1.30, .780)], [0, .05, .012, .010, .02, .04, .06, 0], 5)
STRAKE = rounded([(.372, .9935), (.300, .995), (.022, 1.014), (.012, 1.006), (.055, .980), (.318, .969), (.372, .960)], [0, .1, .004, .004, .012, .01, 0], 4)
BROW = [(.500, .978), (.515, .982), (.700, .998), (1.30, 1.048), (1.30, 1.075), (.700, 1.015), (.515, 1.000), (.500, .999)]                   # between lamp and bonnet
GRILLE = sym([(0, .842), (.468, .842), (.483, .848), (.500, .980), (.492, .985), (.25, .984), (0, .984)])
MOUTH = sym(np.concatenate([[(0, .600), (.420, .600)], through([(.480, .604), (.530, .626), (.572, .672), (.622, .742)], .015), [(.640, .782), (.634, .790), (.45, .797), (0, .800)]]))
SLOT = sym([(0, .438), (.470, .438), (.500, .446), (.528, .462), (.520, .478), (.490, .482), (0, .482)])
VENT = rounded([(.640, .520), (.690, .566), (1.30, .580), (1.30, .275), (.720, .290), (.655, .330), (.595, .385), (.600, .470)], [.03, .02, 0, 0, .03, .03, .03, .02], 4)
VENT_SIDE = rounded([(1.30, .345), (.610, .345), (.585, .372), (.600, .562), (.640, .585), (1.30, .585)], [0, .015, .02, .03, .02, 0], 4)
REAR_GLASS = sym(np.concatenate([[(0, 1.288), (.750, 1.288)], through([(.768, 1.293), (.775, 1.310), (.770, 1.350)], .008), through([(.742, 1.520), (.712, 1.700), (.697, 1.780)], .04), through([(.685, 1.806), (.665, 1.822), (.635, 1.829)], .010), [(.35, 1.841), (0, 1.848)]]))
REAR_GLASS_2 = rounded([(.075, 1.290), (.742, 1.290), (.706, 1.520), (.646, 1.785), (.075, 1.805)], [.05, .05, .3, .055, .05], 6)
_FOOT = curve([(0, 0), (.20, .004), (.30, .015), (.40, .034), (.50, .058), (.60, .092), (.70, .134), (.80, .196), (.85, .250), (.90, .34)])


def foot(y):
    """How far the screen's lower edge has gone back at y."""
    return _FOOT(np.abs(np.asarray(y, float)))


def opening(x):
    """A wheel's opening in the side."""
    return np.concatenate([[ARCH[0]], through(ARCH[1:-1], .03), [ARCH[-1]]]) + [x, 0]


SPLIT = -2.532                                                               # where the sliding door ends


SPOT = {"bumper": (.907, 0, .517), "foglamps": (.690, .745, .359), "headlamps": (.677, .700, .917), "grille": (.842, 0, .932), "mirrors": (-.330, .900, 1.300), "handles": (-1.150, .918, 1.147)}    # the slots' middles, on the finished van
OWN = {"bumper": "", "headlamps": "", "grille": ""}
EYES = {"": (rounded([(.532, .862), (.790, .872), (.796, .966), (.545, .952)], .014, 4),),                                        # what one looks through in the lamps' trim
        "halogen": (circle(.752, .908, .068, 40), circle(.600, .903, .056, 40), rounded([(.838, .866), (.880, .872), (.880, .972), (.838, .966)], .012, 3)),
        "line": (rounded([(.545, .905), (.802, .917), (.802, .974), (.558, .960)], .012, 4),)}
SKID = sym([(0, .235), (.400, .235), (.440, .262), (.520, .372), (.420, .392), (.330, .392), (.315, .270), (0, .270)])


shape_of = form                                                             # (``form`` is also the name of a van's body)


def door_edge(form, z):
    """How wide two rear doors are at a height: a little less than the van there."""
    return form.half(np.asarray(z, float)) - .100


def low_fold(q: Rows, n=24):
    """Where the side stands furthest in: a hand's breadth outside each wheel's opening, low along the doors, behind the rear wheel along the bumper's top (drawing, x and z)."""
    hump = lambda x, a, b: np.array([(x, .335)]) + np.array([(np.cos(u), np.sin(u)) for u in np.radians(np.linspace(a, b, n))]) * [.478, .518]                # noqa: E731
    line = np.concatenate([[(1.05, .17), (.47, .17)], hump(0, -12, 160), [(-.485, .492), (-1.4, .490), (-q.wb + .485, .492)], hump(-q.wb, 20, 154), [(-q.wb - .455, .546), (q.tail - .3, .546)]])
    return np.concatenate([line, [(q.tail - .30, -.3), (1.05, -.3)]])


def pressed(q: Rows, form="closed", sheet=None, close=False) -> Pressed:
    """The side's fields, folds and flares, the bonnet's two folds, the ribs of the roof. ``sheet`` = the form it is pressed into, ``close`` = with more rows of points."""
    t, p, low = q.tail, Pressed(), low_fold(q, 44 if close else 24)
    p.waist(low, [opening(0), opening(-q.wb)], .985, .020, .010, wide=.062, flare=.013, lip=(.024, .005), below=-.010, hollow=.006, ahead=.30, ends=(t + .24, .66))
    if close:                                                                                              # a flare's shoulder is narrow: more rows round it
        p.more(lambda P: np.zeros(len(P)), *[cutter(low, SIDE, *w)(-d) for d in (.012, .026, .042) for w in ((.70, 1.6), (-1.6, -.70))])
    still, both = lambda P: np.zeros(len(P)), lambda z: cutter(rect(-9, z, 9, z + 3, 0, 1), SIDE, -1.7, 1.7)(0)                                    # noqa: E731
    if close:
        p.more(still, *[both(z) for z in (.62, .74, .86, 1.12, 1.17, 1.22, 1.36, 1.48, 1.60, 1.69, 1.765)])
    # the wide fold through the handles, all along
    p.crease([(.34, 1.004), (.02, 1.022), (-.70, 1.036), (-1.40, 1.054), (-2.50, 1.072), (t + .30, 1.084)], .0125, .055, "side", .12)
    # the sill's fold between the wheels
    p.crease([(-.44, .476), (-1.0, .476), (-2.0, .481), (-q.wb + .44, .486)], .0085, .035, "side", .06)
    if form not in ("chassis", "chassis_crew", "platform"):
        for o in (rounded([(-1.405, 1.252), (-1.405, 1.792), (SPLIT + .048, 1.806), (SPLIT + .034, 1.262)], .045, 5),
                  rounded([(SPLIT - .030, 1.270), (SPLIT - .012, 1.806), (t + .605, 1.796), (t + .545, 1.300)], [.045, .045, .055, .07], 5)):
            p.field(o, -.0105, .016)
            if close:                                                                                      # the step's light must not run on into the flat field
                p.more(still, *[cutter(o, SIDE, *w)(-d) for d in (.0185, .040) for w in ((.70, 1.6), (-1.6, -.70))])
    if q.high == 2:                                                                                        # a fold where the high roof stands on the side
        p.crease([(-1.05, 1.946), (t + .42, 1.946)], .005, .045, "side", .34)
        p.more(still, *[both(z) for z in (1.956, 1.972)])                                                  # its light ends right above it
    if form not in ("chassis", "chassis_crew", "platform"):                                                # the tailgate and the lamps' covers stand upright down to the bumper, which comes out
        C = (sheet or shape_of(q)).C
        C = C[C[:, 0] < t + .30]
        C, z_ = C[np.argsort(C[:, 1])], np.arange(.40, .88, .02)
        x_ = np.interp(z_, C[:, 1], C[:, 0]) - t                                                         # how far ahead of the bumper's end the sheet stands at a height
        wide = .014 if close else .034                                                                   # (the fold's width: a thinned sheet cannot hold the narrow one)
        tail, level = curve(list(zip(z_, x_))), curve(list(zip(z_, np.sqrt(1 + np.gradient(x_, z_) ** 2))))

        def upright(P):
            h, on = np.zeros(len(P)), (P[:, 2] < .84) & (P[:, 0] < t + .60)
            x, y, z = P[on, 0] - t, np.abs(P[on, 1]), P[on, 2]
            gate, out = y < .7243, tail(z)
            a = .0885 - out
            a = (a + np.sqrt(a * a + 9e-6)) / 2 * smoothstep((.84 - z) / .06)
            round_ = np.where(gate, 1, smoothstep(1 - (x - out - .115 * y * y) / .165))                      # round the corner it runs out
            h[on] = -(a * level(z) * round_ + .0045 * gate * smoothstep((.753 - z) / wide)) * (z > np.where(gate, .4588, .5385))                 # the last: the fold right across the gate
            return h
        border = cutter(sym([(0, .4588), (.7243, .4588), (.7243, .5385), (1.3, .5385), (1.3, .70), (0, .70)]), FRONT, t - .5, t + .60)
        across = lambda z: cutter(rect(-1.3, z, 1.3, z + 3, 0, 1), FRONT, t - .5, t + .45)(0)                                                  # noqa: E731
        p.more(upright, *[border(d) for d in (-.0045, .0045)], *[across(z) for z in ((.500, .575, .650, .729, .739, .7425, .746, .7495, .753, .763) if close else (.500, .575, .650, .719, .736, .753))])
        if close:                                                                                          # rows of points where the sheet is large and even: its shine runs smoothly there
            p.more(still, *[across(z) for z in (.80, 1.06, 1.12, 1.19, 1.26)])
    top = TOP_AT[q.high] - .14
    p.ribs((-.50, -.30, -.10, .10, .30, .50), t + .52, -1.35 if not q.high else -1.75, .060, .0065, top, soft=.022)
    # the bonnet: a broad middle that stands proud, a hollow outside its two folds
    p.crease([(.12, .640), (.35, .600), (.55, .572), (.70, .545), (.80, .528)], .015, .065, side=-1, ends=.12)
    p.crease([(0, .586), (.45, .586), (.60, .582), (.80, .570), (.925, .563)], .006, .030, "front", ends=.06)                        # the edge across the bumper: gone before the wheel
    return p


BACK, ROW, ROW_CAB = -1.43, .87, .80                                       # the wall behind the seats; metres a second row takes: in a van, on a chassis
FLOOR, HALF, BOXES, BOX, BOX_HIGH = .57, .85, (.62, .50), .44, .24         # load floor, half its width, to the wheel boxes (single, twin tyres), half their length, their height


def back_at(v):
    return round(BACK - {"crew": ROW, "chassis_crew": ROW_CAB}.get(v.form, 0), 4)


full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                                   # noqa: E731


def front(s, v, style=OWN):
    """The front's own pieces of the sheet, first come first cut: lamps, grilles, bonnet, bumper. ``style`` = which of its drawings stands in a slot: the van's own,
    or that of a part (``van_parts/medium_fronts.py``): both are cut here, so their joints meet."""
    f, near = s.B, v.near
    s.cut("HEAD LAMP COVER", s.wrap(LAMP, LAMP_SIDE), "clear", gap=.005, r=.002, depth=.010, lift=-.001)
    trim = {"halogen": "grey"}.get(style["headlamps"], "bezel")
    s.sunk("HEAD LAMP", s.wrap(LAMP, LAMP_SIDE), .120, trim, trim, (-1, -.35, 0), .86, cut=False)
    room = s.wrap(grown(LAMP, -.004), grown(LAMP_SIDE, -.004))
    eyes = None
    for o in EYES[style["headlamps"]]:
        q = cutter(grown(o, .004), FRONT, 0, 1.3)(0)
        eyes = q if eyes is None else eyes + q
    if near:
        s.inset("HEAD LAMP TRIM", trim, Cut(lambda off=0.0: room.one(off) - eyes, True), .024, .042)
    s.cut("WING STRAKE", s.by("side", STRAKE), "gloss", gap=.003, r=.002, depth=.012, lift=.001)
    s.sunk("GRILLE", s.by("front", GRILLE), .090, "black", "dark", gap=.003, r=.004)
    s.sunk("INTAKE", s.by("front", MOUTH), .100, "black", "dark", gap=.003, r=.005)
    s.sunk("BUMPER SLOT", s.by("front", SLOT), .070, "black", "dark", gap=.002, r=.006)
    s.sunk("BUMPER VENT", s.wrap(VENT, VENT_SIDE), .050, "black", "black", (-1, -.6, 0), .82, gap=.002, r=.006)
    # the bonnet: over the wings to its shut line, forward to the edge over grille and lamps
    y = np.linspace(0, .99, 24)
    half = np.stack([np.where(y < .84, .272 - foot(np.minimum(y, .84)) * 1.02, -.06), y], 1)
    half = np.concatenate([half, [(1.3, .99)]])
    top = s.by("roof", np.concatenate([half, [(x, -y_) for x, y_ in half[::-1]]]), f.top - .90)
    line = through([(-.075, 1.283), (0, 1.226), (.10, 1.180), (.20, 1.138), (.30, 1.088), (.365, 1.042), (.392, 1.006)], .02)
    over = full(np.concatenate([line, [(.42, .991), (1.3, .991), (1.3, 1.7), (-.075, 1.7)]]))
    edge = s.by("front", sym([(0, .991), (.498, .991), (.515, .992), (.700, 1.007), (.96, 1.030), (1.3, 1.062), (1.3, 1.6), (0, 1.6)]), 1.2)
    s.cut("BONNET", Cut(lambda off=0.0: top(off) ^ over(off) ^ edge(off)), "body", gap=.0045, r=.004, depth=.022, lift=.002)
    s.cut("LAMP EDGE", s.by("pair", [(.480, .826), (.500, 1.00), (.516, 1.00), (.498, .826)]), "gloss", gap=.001, r=.002, depth=.02, lift=-.002)
    b = s.by("pair", BROW)
    s.cut("LAMP EDGE", Cut(lambda off=0.0: b.one(off) ^ over(.02), True), "gloss", gap=.0015, r=.0015, depth=.02, lift=-.002)
    look = style["bumper"]
    if look == "skid" and near:                                                                           # a plate of folded aluminium under the middle
        s.cut("BUMPER SKID", s.by("front", SKID, .16), "alu", gap=.004, r=.004, depth=.020, lift=.030)
    if look == "painted":                                                                                # grey below the fog lamps only
        s.cut("BUMPER LOWER", full([(1.3, .05), (1.3, .505), (.262, .505), (.262, .05)]), "bumper_black", gap=.004, r=.005, depth=.030, lift=.006)
    s.cut("BUMPER", full(np.concatenate([[(1.3, .05), (1.3, .840), (.60, .840), (.468, .842)], [(.300, .672), (.262, .640), (.262, .05)]])), "body" if look == "painted" else "bumper_black", gap=.005, r=.005, depth=.030, lift=.007)


def make(v):
    open_, end = v.form in OPEN, None
    q = Rows(3.4) if open_ else Rows(v.wheelbase, -(v.rear) - v.wheelbase, {"low": 0, "medium": 1, "high": 2}[v.roof])
    if open_:                                                              # one shape for every length: it ends behind the cab
        end = back_at(v)
    van = v
    v, split = Van(v), van.split
    f = form(q)
    s = Sheet(v, f, pressed(q, van.form, f, v.close), end)
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    # ---- the wheels' room
    for x in (0, -wb)[:1 if open_ else 2]:
        v.arch(s, opening(x), x, .337, .425, (.50, .885), trim=0)
    # ---- glass
    clear = less(grown(WS, -.030), [(-1, 1.29), (1, 1.29), (1, 1.350), (-1, 1.350)], [(-1, 1.806), (1, 1.806), (1, 2.2), (-1, 2.2)], r=.025)
    clear = less(clear, [(-.150, 1.90), (-.140, 1.79), (-.085, 1.742), (.085, 1.742), (.140, 1.79), (.150, 1.90)], r=.018)                    # the print's tongue in front of the sensors
    s.pane("WINDSCREEN", "front", WS, inner=clear, back=.007, gap=.007, deep=1.65, dots=((.006, .0024), (.013, .0017), (.019, .0011)))
    s.pane("DOOR GLASS", "side", PANE, band=.004, back=.012, gap=.004, deep=.45, edge="rubber")
    s.cut("DOOR WINDOW FRAME", s.by("side", FRAME, .45), "black", gap=.003, r=.002, depth=.012, lift=-.002)
    # ---- the shelf in front of the screen
    y = np.linspace(-.835, .835, 41)
    cowl = np.concatenate([np.stack([.262 - foot(y) * 1.02, y], 1), np.stack([.200 - foot(y), y], 1)[::-1]])
    s.sunk("COWL", s.by("roof", cowl, f.top - 1.12), .050, "black", "black", (-.25, 0, -1), gap=.004, r=.004)
    if near:
        for x in (.246, .230, .214):
            yy = np.linspace(-.76, .76, 31)
            P, N = s.line(np.stack([x - foot(yy), yy], 1), "roof")
            out.append(bar("COWL SLAT", "black", P - [0, 0, .030], [(-.010, -.005), (.004, -.004), (.004, .003), (-.010, .001)], N))
    front(s, v)
    # ---- the sides
    slides = {"right": "right", "both": "side"}.get(van.side_door, "")                                   # where a sliding door is
    grip = dict(w=.205, high=.108, deep=.030)
    s.handle(-1.150, 1.130, "side", hinge=1, **grip)                                                    # x or y, z, seen from, its hinge's end
    if slides:
        s.handle(-1.535, 1.140, slides, hinge=-1, **grip)
    if van.form == "chassis_crew":
        s.handle(-1.500, 1.140, "side", hinge=-1, **grip)
    side_windows(s, van, t)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0055, r=.0045, depth=.030)
    if open_:
        if van.form == "chassis_crew":
            s.panel("CREW DOOR", "side", rounded([(-1.357, .288), (-1.357, 1.822), (-2.150, 1.826), (-2.150, .288)], .03, 4), gap=.0055, r=.0045, depth=.030)
    else:
        behind(s, v, van, q, f, slides)
    # ---- the joints of the sheet itself
    if near:
        s.cut("ROOF", full([(-1.352, 1.832), (SPLIT, 1.846), (t + 1.0, 1.846), (t + .392, 1.838), (-9, 1.838), (-9, 3.2), (-1.352, 3.2)]), "body", gap=.0028, r=.0022, depth=.012)
        s.cut("WING", Cut(cutter(np.array([(-.224, .20), (-.224, 1.283), (-.075, 1.293), (.42, 1.02), (1.3, 1.0), (1.3, .20)]), SIDE, .50, 1.7), True), "body", gap=.004, r=.003, depth=.020)
        s.cut("SILL", Cut(cutter(np.array([(-.60, .05), (-.60, .278), (-wb + .60, .278), (-wb + .60, .05)]), SIDE, .60, 1.7), True), "body", gap=.003, r=.003, depth=.012)
    if not open_:                                                                                    # the black behind the joints ends where the tailgate is pressed in
        s.holes.append(cutter(rect(-1.3, .20, 1.3, .665, 0, 1), FRONT, t - .4, t + .24)(0))
        if near:                                                                                     # dark behind the lower joints
            v.pair([rbox("JOINT BACK", "black", (.010, .070, .30), (t + .205, .722, .600), .002, 0)])
    s.rest("BODY")
    face(s, v)
    dressed(s, v, q, van, slides)
    # ---- inside and below
    v.lining(s, 1.50, .56)
    wall = back_at(van) + .015
    v.room(s, .56, 1.245, -.27, (-.790, .43), (-.480, 1.245, .75), wall, single=False, behind=van.wall)
    if van.form in ("crew", "chassis_crew") and near:
        M.second_row(out, BACK, back_at(van), .56 if end is not None else FLOOR + van.floor_up - RIDE, van.high - .02, .78)
    if end is None and near:
        M.load_floor(out, back_at(van), (-wb + BOX - .01, -wb - BOX + .01), van.rear + .19, FLOOR + van.floor_up - RIDE, BOX_HIGH - van.floor_up, HALF, BOXES[1 if van.twin else 0])
    M.lower_seats(out, .56, .87)
    M.clear_arch(out, -.44, .47, .90)
    v.under(s, wb, .337 - RIDE, .815, .425, .935, tail=t + .07, tank=van.power == "engine" and not open_)
    for p in out:                                                                                 # what hangs below: inside this van's lower edge and bumper
        if p.name == "ENGINE TRAY":
            p.V = p.V + [0, 0, .035]
        elif p.name == "UNDERSIDE" and p.V[:, 0].max() < -wb:
            p.V = np.stack([np.maximum(p.V[:, 0], t + .19), np.clip(p.V[:, 1], -.76, .76), p.V[:, 2]], 1)
    if open_:                                                                                     # its back wall, with a window
        o = M.section(s, end + .004)
        out.append(plate("CAB BACK", "body", o, FRONT, end, end + .012))
        if near:
            out.append(plate("CAB BACK WINDOW", "gloss", rect(-.50, 1.30, .50, 1.66, .06, 4), FRONT, end - .004, end + .002, 0))
    if near and not v.close:                                                                       # room for the axles, which count with the van: the trim gives way, never the paint
        out[:] = fewer(out, "near")
        paint = [p for p in out if p.mat == "body"]
        out[:] = paint + fewer([p for p in out if p.mat != "body"], "near", 47450 - sum(len(p.T) for p in paint))
    return v.done(s, RIDE, split, end, () if open_ else [(k, (SPLIT + t + .60) / 2 + .1, 1.53, .9, .40, None) for k in (1, -1)])


def side_windows(s, van, t):
    """The windows behind the front doors: in the second row's side, or all along."""
    a = np.array([(SPLIT + .052, 1.268), (-1.410, 1.256), (-1.410, 1.786), (SPLIT + .062, 1.800)])
    b = np.array([(t + .556, 1.300), (SPLIT - .042, 1.276), (SPLIT - .026, 1.800), (t + .610, 1.790)])
    c = np.array([(-2.095, 1.262), (-1.420, 1.256), (-1.420, 1.786), (-2.095, 1.794)])
    for o in {"crew": (a,), "half": (a,), "glazed": (a, b), "chassis_crew": (c,)}.get(van.form, ()):
        M.side_glass(s, rounded(o, .050, 5))


def behind(s, v, van, q, f, slides):
    """The side behind the front door and the rear: sliding doors or panels, fuel flap, rail, lamps, tailgate or two doors, bumper."""
    near, t = v.near, q.tail
    door = np.array([(-1.357, .288), (-1.357, 1.822), (SPLIT + .016, 1.838), (SPLIT + .010, 1.250), (SPLIT, 1.225), (SPLIT, .500), (SPLIT + .010, .288)])
    door = rounded(door, [.01, .015, .02, .01, .01, .08, .01], 4)
    if slides:
        s.sunk("DOOR RAIL", s.by(slides, rounded([(SPLIT - .008, 1.034), (SPLIT - .008, 1.064), (t + .390, 1.080), (t + .382, 1.066), (t + .400, 1.060)], .004, 2)), .040, "black", "black", (0, 1, 0), gap=.002, r=.003)
        s.panel("SLIDING DOOR", slides, door, gap=.0055, r=.0045, depth=.030)
        if near:                                                                                         # the strip over the rail comes off by itself
            s.panel("RAIL COVER", slides, [(SPLIT - .008, 1.086), (SPLIT - .008, 1.217), (t + .316, 1.234), (t + .310, 1.100)], gap=.0025, r=.002, depth=.012)
    s.panel("FUEL FLAP", "left", rect(-1.590, .800, -1.420, .975, .028, 5) if slides != "side" else rect(SPLIT - .24, .860, SPLIT - .08, 1.010, .028, 5), gap=.004, r=.003, depth=.014)
    if near and slides != "side":                                                                        # no door there: the panel's fine joint
        s.panel("SIDE PANEL", "left" if slides else "side", door, gap=.0030, r=.0025, depth=.012)
    # the lamps, under each a black cover down to the bumper
    lz0, lz1 = .788, 1.096
    lamp = [(.7285, lz0), (1.30, lz0), (1.30, lz1 + .004), (.885, lz1), (.812, lz1 - .010), (.781, lz1 - .028), (.7285, 1.012)]
    side = rounded([(t - .5, lz0), (t + .304, lz0), (t + .310, lz1), (t - .5, lz1)], [0, .004, .010, 0], 3)
    M.chambers(s, v, s.wrap(lamp, side, True), ((.788, .826, "rear_fog", "rear_fog", "lens_red"), (.829, .874, "reversing", "reversing", "lens_white"), (.877, .930, "turn_rear", "indicator", "lens_white"),
                                                (.933, 1.020, "tail", "tail", "lens_red"), (1.023, 1.100, "stop", "stop", "lens_red")), look=("back", .838), guide=("tail", [(.765, 1.000), (.765, .952), (.822, .952)]))
    cover = [(.7285, .541), (1.30, .541), (1.30, lz0 - .003), (.7285, lz0 - .003)]
    s.cut("CORNER COVER", s.wrap(cover, [(t - .5, .541), (t + .304, .541), (t + .304, lz0 - .003), (t - .5, lz0 - .003)], True), "bumper_black", gap=.004, r=.004, depth=.020, lift=.003)
    top = f.top - .02
    two = van.rear_doors != "gate"
    glazed = van.rear_doors != "doors"
    # the outline of what opens: seen from behind between the lamps, higher up right round the corners to the joint in the side
    low = [(0, .4615), (.700, .4615), (.714, .475), (.7215, .540), (.7215, .760), (.7215, 1.010), (.775, 1.072), (.806, 1.098), (.880, 1.108), (1.30, 1.110)]
    z1 = {0: 1.90, 1: 2.085, 2: 2.385}[q.high]
    joint = through([(t + .310, 1.100), (t + .318, 1.230), (t + .350, 1.500), (t + .396, 1.700), (t + .440, 1.838)] + ([(t + .446, z1 + .035)] if not q.high else [(t + .455, 2.00), (t + .470, z1)]), .03)
    back = np.concatenate([[(t - .6, .30), (t + .310, .30)], joint, [(t - .6, z1 + (.045 if not q.high else 0))]])
    if two:
        x0, x1 = s.B.rear - .4, t + .80
        zs = np.arange(1.13, z1 - .07, .05)
        o = np.concatenate([[(.003, .4615)], np.asarray(low[1:-3], float), [(.792, 1.0905)], np.stack([door_edge(s.B, zs), zs], 1), through([(float(door_edge(s.B, z1 - .05)), z1 - .05), (float(door_edge(s.B, z1)) - .018, z1 - .012), (float(door_edge(s.B, z1)) - .07, z1)], .01), [(.003, z1 + .010)]])
        if glazed:
            s.pane("REAR GLASS", "backs", REAR_GLASS_2, deep=.7, band=.040, back=.006, gap=.006, dots=((.006, .0032), (.015, .0022)))
        s.sunk("PLATE BOWL", s.by("back", rounded([(.090, .862), (.655, .862), (.655, 1.040), (.090, 1.040)], .03, 4)), .026, "body", "body", (1, 0, 0), .97, gap=.002, r=.006)
        s.handle(-.150, 1.130, "back", hinge=-1, w=.205, high=.108, deep=.030)
        s.cut("REAR DOOR", Cut(cutter(o, FRONT, x0, x1), True), "body", gap=.0055, r=.0045, depth=.030)
    else:
        if glazed:
            s.pane("REAR GLASS", "back", REAR_GLASS, deep=.7, band=.050, back=.005, gap=.006, dots=((.006, .0032), (.015, .0022)))
        bowl = sym(np.concatenate([[(0, .832), (.300, .832)], through([(.375, .838), (.440, .862), (.505, .915), (.560, .975), (.592, 1.012)], .02), [(0, 1.012)]]))
        s.sunk("PLATE BOWL", s.by("back", bowl), .036, "body", "body", (1, 0, .25), .95, gap=.001, r=.008)
        s.sunk("GATE HANDLE BOWL", s.by("back", rounded([(-.095, .592), (.095, .592), (.122, .632), (.122, .644), (-.122, .644), (-.122, .632)], [.03, .03, .01, 0, 0, .01], 4)), .026, "body", "body", (1, 0, 0), .90, gap=.001, r=.004)
        a, b = s.by("back", sym([*low, (1.30, z1 + .2), (0, z1 + .2)]), 1.2), full(back)
        s.cut("TAILGATE", Cut(lambda off=0.0: a(off) ^ b(off)), "body", gap=.0055, r=.0045, depth=.026)
    del top
    s.cut("REAR BUMPER", full([(t - .6, .05), (t - .6, .541), (t + .640, .541), (t + .640, .05)]), "bumper_black", gap=.005, r=.006, depth=.060, lift=.004)


# --------------------------------------------------------------------------------------------- the face, the things on the sheet
def face(s, v, style=OWN):
    """What stands in lamps, grille and bumper. The patterns and the light's shapes are our own."""
    lamps_in(s, v, style["headlamps"]), grille_in(s, v, style["grille"]), bumper_in(s, v, style["bumper"])


def lamps_in(s, v, look=""):
    near = v.near
    L, lamps = [], []
    if look == "halogen":                                                                        # two deep mirrors, a bulb behind a cap in each, a long amber lens at the outside
        for y, z, rad, nm, kind, back in ((.752, .908, .064, "dipped.L", "dipped", .062), (.600, .903, .052, "main.L", "main", .052)):
            M.mirror_lamp(s, L, lamps, nm, kind, y, z, rad, back)
        M.ribbon(s, L, lamps, "position.L", "front_position", [(.560, .838), (.60, .837), (.64, .8365)], .0070, .018, "white_lamp", tag="POSITION LAMP")
        M.ribbon(s, L, lamps, "turn_front.L", "indicator", [(.859, z) for z in np.linspace(.876, .960, 6)], .016, .016, "lens_amber", "left", "INDICATOR", frame="")
    elif look == "line":                                                                         # three small lenses in a row; under them one line of light from the grille to the wing
        for y, z, nm, kind in ((.602, .9335, "main.L", "main"), (.680, .938, "dipped.L", "dipped"), (.758, .9425, "dipped_2.L", "dipped")):
            M.lens_box(s, L, lamps, nm, kind, y, z, .058, .040, .044)
        M.ribbon(s, L, lamps, "drl.L", "daytime", through([(.520, .962), (.516, .920), (.519, .893), (.545, .884), (.65, .882), (.76, .886), (.842, .897)], .018), .0070, .012, "white_lamp", frame="")
        M.ribbon(s, L, lamps, "position.L", "front_position", [(.548, .8575), (.65, .855), (.76, .857), (.835, .865)], .0045, .013, "white_lamp", tag="POSITION LAMP", frame="")
        M.ribbon(s, L, lamps, "turn_front.L", "indicator", [(.575, .8265), (.65, .8225), (.72, .8235), (.79, .8285), (.840, .835)], .013, .012, "lens_amber", "left", "INDICATOR", frame="")
    else:
        M.lens_box(s, L, lamps, "main.L", "main", .600, .911, .088, .056, .046)
        M.lens_box(s, L, lamps, "dipped.L", "dipped", .724, .917, .088, .056, .052)
        line = np.concatenate([through([(.806, .9785), (.72, .9755), (.62, .971), (.535, .966)], .03), through([(.526, .961), (.521, .948), (.516, .905), (.514, .876)], .012)])           # round the inner end: with the lamp below a bracket open to the outside
        M.ribbon(s, L, lamps, "drl.L", "daytime", line, .0080, .014, "white_lamp", frame="")
        M.ribbon(s, L, lamps, "position.L", "front_position", [(.536, .853), (.62, .852), (.70, .853), (.780, .858)], .0060, .014, "white_lamp", tag="POSITION LAMP", frame="")
        M.ribbon(s, L, lamps, "turn_front.L", "indicator", [(.575, .8265), (.65, .8225), (.72, .8235), (.79, .8285), (.840, .835)], .013, .012, "lens_amber", "left", "INDICATOR", frame="")
    if near:                                                                                     # round the corner: two steps in the trim, an amber reflector between them
        for x0, x1, z0, z1 in ((.400, .610, .968, .966), (.455, .610, .905, .892)):
            P, N = s.line([(x, np.interp(x, [x0, x1], [z0, z1])) for x in np.linspace(x0, x1, 8)], "side")
            L.append(bar("HEAD LAMP MASK", "gloss", P - N * .020, [(-.008, -.003), (.004, -.003), (.004, .003), (-.008, .003)], N))
        P, N = s.line([(.500, .936)], "side")
        L.append(dress(s.S, "HEAD LAMP REFLEX", "reflex_amber", P[0] - N[0] * .018, N[0], (.075, .030, .008), .004))
        P, N = s.line([(.055, .998), (.10, .996)], "side")
        L.append(bar("STRAKE LINE", "alu", P + N * .003, [(-.002, -.005), (.001, -.005), (.001, .005), (-.002, .005)], N))
    v.pair(L, lamps)


BLADE = [(-.030, -.0075), (-.004, -.010), (.004, -.005), (.005, .003), (-.002, .009), (-.030, .007)]


def grille_in(s, v, look=""):
    out, near = v.out, v.near
    if look == "plain":                                                                          # grey plastic: five plain slats
        s.across("GRILLE SLAT", "bumper_black", GRILLE, (.858, .884, .910, .936, .962), [(-.034, -.003), (-.004, -.0065), (.003, -.004), (.003, .003), (-.004, .006), (-.034, .003)], .010)
        s.upright("GRILLE FIN", "black", grown(GRILLE, -.006), [-.36, -.18, .18, .36], [(-.022, -.004), (.0, -.004), (.0, .004), (-.022, .004)], .034)
    elif look == "bright":                                                                       # two broad bright bars, a net of small upright cells behind them
        s.upright("GRILLE FIN", "black", grown(GRILLE, -.006), [k * .029 for k in range(-16, 17)] if v.close else [k * .058 for k in range(-8, 9)], [(-.018, -.002), (.0, -.0015), (.0, .0015), (-.018, .002)], .036)
        s.across("GRILLE FIN", "black", GRILLE, (.862, .913, .964), [(-.018, -.002), (0, -.002), (0, .002), (-.018, .002)], .038)
        s.across("GRILLE BLADE", "chrome", GRILLE, (.888, .939), [(-.030, -.010), (-.004, -.0125), (.005, -.007), (.0065, .003), (-.001, .011), (-.030, .009)], .008, rise=.004)
    else:
        # three blades, our upright strokes between them in a rising step
        s.across("GRILLE BLADE", "gloss", GRILLE, (.866, .908, .950), BLADE, .010, rise=.004)
        s.upright("GRILLE FIN", "black", grown(GRILLE, -.006), [k * .058 for k in range(-8, 9)], [(-.022, -.0035), (.0, -.002), (.0, .002), (-.022, .0035)], .034)
    s.cooler(GRILLE, .080)
    if near:
        P, N = s.ring(GRILLE, "front", 110 if v.close else 36)
        out.append(bar("GRILLE FRAME", {"plain": "bumper_black", "bright": "chrome"}.get(look, "gloss"), P, [(-.050, -.001), (.003, -.001), (.005, .003), (.003, .008), (-.050, .007)], N, closed=True))
    P, N = s.line([(0, .868)], "front")
    n = np.array([1.0, 0, .06])
    n = n / np.linalg.norm(n)
    out.extend(fr_badge(P[0] + [.010, 0, 0], n, .122, v.close) if near else [replace(p, name="BADGE MARK") for p in fr_badge(P[0] + [.010, 0, 0], n, .122, near)])
    if near:
        out.append(revolve("BADGE FOOT", "black", [(0, .046), (.048, .046), (.048, 0)], 20, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0] + [.008, 0, 0]))


def bumper_in(s, v, look=""):
    out, near = v.out, v.near
    # between the two grilles: a dark band with a bright moulding, bent up at its ends under the lamps
    P, N = s.line(through([(-.655, .806), (-.52, .809), (-.30, .817), (0, .820), (.30, .817), (.52, .809), (.655, .806)], .05) if near else [(-.655, .806), (-.4, .814), (0, .820), (.4, .814), (.655, .806)], "front")
    P = P - N * (.024 * smoothstep((np.abs(P[:, 1:2]) - .585) / .07))                                  # its ends run into the bumper
    out.append(bar("INTAKE LINE", "bumper_black" if look == "skid" else "alu", P, [(-.020, -.0075), (.008, -.0075), (.0125, -.001), (.009, .0075), (-.020, .0075)], N))
    if near:
        P, N = s.ring(MOUTH, "front", 120 if v.close else 40)
        out.append(bar("INTAKE FRAME", "gloss", P, [(-.050, -.001), (.005, -.001), (.008, .004), (.004, .011), (-.050, .008)], N, closed=True))
    s.across("INTAKE SLAT", "gloss", MOUTH, (.646, .692, .738), BLADE, .006, rise=.006)
    s.upright("INTAKE FIN", "black", grown(MOUTH, -.010), [k * .0775 for k in range(-8, 9)], [(-.022, -.0035), (.0, -.002), (.0, .002), (-.022, .0035)], .034)
    s.cooler(MOUTH, .090)
    if near:
        out.append(rbox("RADAR COVER", "gloss", (.012, .125, .082), (float(s.front_x(0, .698)) + .004, 0, .698), .008, 3))
    # slot, plate, vents with slats, fog lamps, sensors, lip
    s.across("INTAKE SLAT", "black", SLOT, (.460,), [(-.02, -.004), (0, -.004), (0, .004), (-.02, .004)], .022)
    s.cooler(SLOT, .06)
    x = float(s.front_x(0, .36)) + .013
    out.append(plate("PLATE PANEL", "bumper_black", sym([(0, .280), (.285, .280), (.296, .290), (.296, .428), (.285, .436), (0, .436)]), FRONT, x - .050, x, .005))
    out.extend(number_plate(np.array([x, 0, .358]), np.array([1.0, 0, 0])))
    L, lamps = [], []
    for z in (.395, .448, .500, .546) if look != "skid" else ():
        P, N = s.line([(y, z) for y in np.linspace(np.interp(z, [.38, .47, .55], [.605, .610, .682]), .862, 9)], "front")
        L.append(bar("VENT SLAT", "black", P - N * .008, [(-.030, -.007), (.002, -.009), (.006, .001), (.002, .008), (-.030, .006)], N))
    if look == "skid":                                                                           # round lamps in a grey plate, an eye to be towed by
        M.round_fog(s, L, lamps, .735, .452, .050)
    else:
        P, N = s.line([(.745, .342)], "front")
        p = tagged(dress(s.S, "FOG LAMP", "lens_white", P[0] - N[0] * .014, N[0], (.118, .040, .012), .008), "fog.L", "face")
        L.append(p), lamps.append(lamp_over("fog.L", "front_fog", [p], (1, 0, 0)))
        if near:
            L.append(dress(s.S, "FOG LAMP RING", "gloss", P[0] - N[0] * .026, N[0], (.140, .058, .024), .010))
    if near:
        M.sensors(s, L, [(.360, .395), (.560, .520)], lift=.010, mat="bumper_black")
    v.pair(L, lamps)
    s.girdle("BUMPER LIP", "black", .275, (s.B.front - .80, 0), 69.5, [(-.03, -.026), (.012, -.022), (.022, -.008), (.016, .006), (-.03, .010)])


def dressed(s, v, q, van, slides):
    """What sits on the sheet: hinges, rail, mirrors, wipers, markers, aerial; behind them the rear's things."""
    out, near, t, wb, open_ = v.out, v.near, q.tail, q.wb, van.form in OPEN
    s.strip("BELT SEAL", "black", [(x, np.interp(x, [-1.196, -.36], [1.232, 1.214])) for x in np.linspace(-1.186, -.372, 12)], M.GLIDE, "side")
    s.strip("WINDOW GUIDE", "black", [(-.372, 1.225), (-.372, 1.33), (-.372, 1.430)], [(-.012, -.010), (.001, -.009), (.003, 0), (.001, .009), (-.012, .010)], "side")
    if slides:
        s.strip("DOOR RAIL BAR", "alu", [(x, np.interp(x, [t + .39, SPLIT], [1.068, 1.047])) for x in np.linspace(t + .42, SPLIT - .03, 14)], [(-.036, -.009), (-.012, -.009), (-.012, .003), (-.036, .003)], slides)
    L, lamps = M.mirror(s, v, (-.430, -.205), (.958, 1.148), (1.200, 1.408), (-.275, 1.232), r=(.060, .055, .095, .035), lean=.55, skin="black", indicator=1.262)
    v.pair(L, lamps)
    L, lamps = [], []
    for k, x in enumerate([-.62] if open_ else [-.62, -2.30, t + .47]):
        P, N = s.line([(x, .420)], "side")
        p = tagged(dress(s.S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .004, N[0], (.075, .028, .012), .003), f"side_{k + 1}.L", "face")
        L.append(p), lamps.append(lamp_over(f"side_{k + 1}.L", "side_marker", [p], (0, 1, 0)))
    v.pair(L, lamps)
    if not open_:
        rear(s, v, t, q, van)
    if near:
        fx = lambda y: .228 - float(foot(y))                                                                       # noqa: E731
        M.wipers(s, v, (([(.60, 1.322), (.26, 1.325), (-.10, 1.334)], (.640, 1.262)), ([(-.16, 1.322), (-.45, 1.324), (-.735, 1.326)], (-.100, 1.268))), fx)
        x = (-1.05, -1.32, -1.66)[q.high]                                                                 # where the roof lies flat
        z = float(s.line([(x, 0)], "roof")[0][0][2])
        out.append(soft_box("AERIAL FOOT", "black", (.120, .050, .046), (x, 0, z + .015), r=.022, taper=.6))
        P, N = s.line([(0, 1.790)], "front")
        out.append(dress(s.S, "SENSOR BOX", "dark", P[0] - N[0] * .042, N[0], (.20, .10, .050), .012))
        out.append(dress(s.S, "SENSOR BOX LENS", "gloss", P[0] - N[0] * .014, N[0], (.030, .030, .008), .004))
        for x in (0,) if open_ else (0, -wb):
            v.pair([rbox("MUD FLAP", "black", (.010, .215, .20 if x else .13), (x - .432, .815, .295 if x else .330), .004, 1)])


def rear(s, v, t, q, van):
    """Reflectors, plate with its lamps, stop lamp, handle, badge, wiper; the hinges of two doors."""
    out, near, gate = v.out, v.near, van.rear_doors == "gate"
    L, lamps = [], []
    P, N = s.line([(y, .490) for y in np.linspace(.752, .862, 6 if near else 2)], "back")                                      # a red strip round the bumper's corner
    p = tagged(bar("REFLECTOR", "lens_red", P + N * .004, [(-.004, -.013), (.003, -.013), (.005, 0), (.003, .013), (-.004, .013)], N), "reflector.L", "face")
    L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    if near:
        M.sensors(s, L, [(.260, .405), (.660, .405)], "back", .012, "bumper_black")
    if not gate:
        edge = lambda z: .7215 if z < 1.05 else float(door_edge(s.B, z))                                             # noqa: E731
        M.hinges(s, L, edge, (.690, 1.225, 1.72) if near else (1.72,), near, .14 if van.rear_doors == "wide" else 0.0, t + .22, drop=(.690, 1.225, 1.72))
        for z in (1.225, 1.72):                                                                      # their other half lies round the post's corner
            P, N = s.line([(edge(z) + d, z) for d in (.008, .020, .032, .044, .054)], "back")
            L.append(bar("HINGE PLATE", "body", P, [(-.004, -.032), (.0055, -.032), (.007, -.030), (.007, .030), (.0055, .032), (-.004, .032)], N))
    v.pair(L, lamps)
    P, _n = s.line([(y, .4545) for y in np.linspace(-.7185, .7185, 21 if near else 3)], "back")                                          # the bumper's top between its corners: a step
    out.append(bar("REAR STEP", "bumper_black", P, [(-.110, -.012), (-.006, -.012), (-.002, -.008), (-.006, -.0005), (-.110, -.0005)], np.array([-1.0, 0, 0])))
    if near:
        M.treads(s, .4555, .64, .036)
    if gate:
        M.rear_plate(s, v, 0, .922, .020, lamp_z=.078)
        P, _n = s.line([(y, 1.0195) for y in np.linspace(-.575, .575, 13 if near else 3)], "back")                                  # the edge over the plate: it shades it
        out.append(bar("PLATE EDGE", "body", P, [(-.030, -.012), (.000, -.0125), (.0065, -.008), (.0055, .004), (-.004, .010), (-.030, .010)], np.array([-1.0, 0, 0])))
        P, N = s.line([(0, .664)], "back")
        out.append(dress(s.S, "GATE HANDLE", "black", P[0] + N[0] * .007, N[0], (.250, .046, .026), .010))
        if near and van.rear_doors == "gate":
            M.rear_wiper(s, v, (0, 1.322), (-.42, 1.345))
    else:
        M.rear_plate(s, v, .372, .935, .014, lamp_z=.082)
    z = {0: 1.862, 1: 2.020, 2: 2.310}[q.high]
    P, N = s.line([(0, z)], "back")
    out.append(dress(s.S, "STOP LAMP HOUSING", "gloss", P[0] + N[0] * .002, N[0], (.36, .032, .016), .006))
    p = tagged(dress(s.S, "HIGH STOP LAMP", "lens_red", P[0] + N[0] * .010, N[0], (.330, .019, .008), .003), "stop_high", "face")
    out.append(p), v.lamps.append(lamp_over("stop_high", "stop", [p], (-1, 0, 0)))
    if near:
        P, N = s.line([(0 if gate else -.50, 1.150 if gate else 1.00)], "back")
        out.extend(fr_badge(P[0], N[0], .095, v.close))


def distant(v):
    """For further away than Traffic (from 70 m)."""
    return far_off(make, v)


def seam(v):
    open_, back = v.form in OPEN, back_at(v)
    end = v.rear if not open_ else back - .20
    flat = (-1.15, round(end + .50, 4), .62) if not open_ else (-1.08, round(back + .05, 4), .62)
    return VanSeam(driver=(-0.890, 0.43, 0.985 + RIDE), wheel=(-0.48, 0.43, 1.245 + RIDE, 0.75, .20), beside=(-0.550, -0.110),
                   second=(back_at(v) + .23, (-.5, 0., .5), 0.985 + RIDE) if v.form in ("crew", "chassis_crew") else (), front=.91, width=1.91, back=back, floor=(.52 if v.form == "platform" else .66) if open_ else FLOOR, half=HALF, half_top=.76, tail=round(end + .19, 4), side=(-1.357, SPLIT), boxes=BOXES, arch=BOX,
                   top=flat, dip=.04 if v.form in ("chassis", "platform") else 0.0, mounts={"bumper": Mount((.91, 0.0, .55), (1.0, 0.0, 0.0), .86, .25)})


ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew", "platform")
up = lambda o: [(round(float(a), 3), round(float(b) + RIDE, 3)) for a, b in o]                                                 # noqa: E731  (an outline of the drawing on the finished van)


def nose_line(at, D, first=0.0):
    """How the front goes back towards both corners, from a slot's middle: ``D`` = ((y, metres), …) from the middle of the van."""
    y, d = np.array(D).T
    q, x = np.concatenate([-y[:0:-1], y]), np.concatenate([d[:0:-1], d])
    return tuple((round(float(a - at[1]), 3), round(float(b - np.interp(at[1], y, d)), 3)) for a, b in zip(q, x) if at[1] == 0 or a >= first)


def _handles(v):
    """The sliding door's handle, or a crew cab's second door's, beside the front doors' own."""
    y, z = SPOT["handles"][1:]
    if v.form == "chassis_crew":
        return {"also": (Also((-1.500, y, z + .010), True),)}
    side = {"right": "right", "both": True}.get(v.side_door) if v.form in ALL else None
    return {"also": (Also((-1.535, y, z + .010), side),)} if side else {}


def _steps(v):
    a, b = -.62, -v.wheelbase + .62
    return {"at": (round((a + b) / 2, 4), .925, .320), "outline": corners(round((b - a) / 2, 4), -.045, round((a - b) / 2, 4), .045)}


TAGS = ("van", "now", "new", "medium")
NOSE = ((0, 0), (.20, -.004), (.30, -.012), (.40, -.026), (.50, -.055), (.60, -.104), (.65, -.134), (.70, -.168), (.75, -.207), (.80, -.255), (.85, -.327), (.88, -.390), (.90, -.435), (.94, -.52))
LAMPS = ((0, 0), (.34, -.013), (.42, -.027), (.50, -.051), (.55, -.073), (.60, -.100), (.65, -.131), (.70, -.165), (.75, -.204), (.80, -.252), (.84, -.304), (.87, -.363), (.89, -.416), (.91, -.485), (.94, -.60))
_BUMPER = [(0, .230), (.755, .230), (.851, .246), (.877, .264), (.896, .294), (.912, .361), (.930, .563), (.928, .702), (.893, .773), (.878, .837), (.839, .837), (.803, .806), (.666, .799), (.655, .812), (.551, .816), (.463, .830), (0, .830)]
# what of it can be changed for another part (task 0903a); its own parts: van_parts/medium_fronts.py
SLOTS = (
    Slot("bumper", SPOT["bumper"], tuple(about(SPOT["bumper"], up([*_BUMPER, *[(-y, z) for y, z in _BUMPER[::-1] if y]]))), drawn=("BUMPER", "INTAKE", "VENT SLAT", "PLATE PANEL", "RADAR COVER", "PARK SENSOR@front", "NUMBER PLATE@front"), room=(.30, .06), corner=(.30, .72),
         tags=TAGS, bow=nose_line(SPOT["bumper"], NOSE), lean=((-.27, -.060), (-.21, -.045), (-.16, -.012), (-.11, -.002), (0, 0), (.09, -.005), (.14, -.021), (.19, -.037), (.24, -.044), (.34, -.054))),
    Slot("foglamps", SPOT["foglamps"], corners(-.070, -.029, .070, .029), drawn=("FOG LAMP",), pair=True, inside="bumper", room=(.10, .04), tags=TAGS, bow=((-.07, .052), (0, 0), (.07, -.075))),
    Slot("headlamps", SPOT["headlamps"], tuple(about(SPOT["headlamps"], up([(.480, .823), (.596, .801), (.691, .796), (.831, .809), (.873, .841), (.905, .973), (.898, .989), (.663, .997), (.522, .984), (.493, .969)]))), drawn=("HEAD LAMP", "DAY LIGHT", "POSITION LAMP", "INDICATOR"), pair=True, room=(.20, .05),
         form="medium_van", corner=(.18, .46), tags=TAGS, bow=nose_line(SPOT["headlamps"], LAMPS, .40), lean=((-.12, .015), (-.06, .009), (0, 0), (.04, -.015), (.07, -.035), (.11, -.060))),
    Slot("grille", SPOT["grille"], tuple(about(SPOT["grille"], up([*[p for p in GRILLE.tolist() if p[1] > .9 or abs(p[0]) > .1], (-.080, .842), (-.074, .818), (.074, .818), (.080, .842)][::1]))), drawn=("GRILLE", "BADGE@front"), room=(.13, .06), tags=TAGS, bow=nose_line(SPOT["grille"], ((0, 0), (.15, -.002), (.25, -.007), (.35, -.018), (.42, -.029), (.50, -.044))),
         lean=((-.075, .013), (-.03, .005), (0, 0), (.03, -.010), (.055, -.026), (.075, -.040))),
    Slot("mirrors", SPOT["mirrors"], corners(-.21, -.13, .13, .15), look="side", drawn=("MIRROR",), pair=True, open=False, room=(.06, .36), tags=TAGS, lean=((-.13, .013), (0, 0), (.13, -.032))),
    Slot("handles", SPOT["handles"], corners(-.125, -.070, .125, .070), look="side", drawn=("DOOR HANDLE@side", "DOOR LOCK@side"), pair=True, open=False, room=(.05, .09), tags=TAGS, sized=_handles),
    Slot("steps", (-1.50, .925, .320), corners(-.88, -.045, .88, .045), look="side", pair=True, open=False, room=(.35, .20), tags=TAGS, only={"form": ALL}, sized=_steps, label="Side step"),
)
# sizes: tasks/0887/REF-vans.md, type 2; a chassis cab is sold with the long wheelbase; empty weights are estimates
MODULE = VanType("medium", "Medium van", make, seam=seam, fields=_windows.FIELDS, waist=lambda v: 1.05,
                 steps=(Step("l1", 3.000, 4.904, ("low", "medium"), ALL), Step("l2", 3.400, 5.304, ("low", "medium", "high"), (*ALL, *BARE), 5.50)),
                 roofs={"low": Roof(1.990, .10), "medium": Roof(2.176, .10), "high": Roof(2.476, .05)}, forms={"closed": 7, "crew": 3, "half": 1, "glazed": 3, "chassis": 1, "chassis_crew": .8, "platform": .3},
                 rears=("gate", "doors", "glass", "wide"), drives=("front", "four"), tyre=(.337, .215, .2032), track=(.815, .815), rims=("slots", "steel", "cover"), gross={"front": 3.0, "four": 3.08}, kerb=1.80,
                 rules=(Rule({"form": "platform"}, {"drive": "four"}, "A platform cab has front-wheel drive: its floor is low"),), usual={"length": "l1", "roof": "low"}, colour="RAL 7016", often=3, offered=True, about="A medium van, two lengths and three roofs", slots=SLOTS)
