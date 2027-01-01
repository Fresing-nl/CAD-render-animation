"""The old working van (task 0887d): 4.84 – 6.56 m, a van of the eighties. The driver sits over the front wheels behind a flat screen in its rubber, a gutter runs round the roof,
round lamps in a black band, steel bumpers. Two roofs, closed, crew, glazed, and as a chassis for a pick-up. Our own badge, grille and lamps."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..slots import Slot, about, corners
from ..van_frame import OPEN, Mount, Roof, Step, VanSeam
from ..van_frame import Van as VanType
from ..van_people import _windows
from ..van_kit import (FRONT, SIDE, circle, cross, far_off, grown, prism, solid, resample, Cut, Form, Part, Pressed, Sheet, Van, bar, bowl, curve, cutter, dress, fr_badge, halves, lamp_box, lamp_over, less, number_plate, part, plate, poly_sd,
                       rbox, rect, revolve, round_lamp, rounded, smoothstep, sym, tagged, through, tube)
from ..van_people._seat import seats


@dataclass(frozen=True)
class Rows:
    """What changes from length to length and from roof to roof: numbers of the drawing, never a stretch."""
    wb: float = 2.500                        # wheelbase
    over: float = 1.150                      # from the rear axle to the rear doors
    high: int = 0                            # 0 the low steel roof, 1 the high one

    @property
    def tail(self):
        return -self.wb - self.over


GUTTER, BELT, CREASE, LOW = 1.945, 1.322, 1.007, .622        # heights of the lines round the van: the gutter, the step under the windows, the crease, the step over the sills
ROOF = {0: ([(.500, 2.050, .10, .012), (.462, 2.078, .12), (.36, 2.106, .14), (.16, 2.130, .15), (-.20, 2.147, .15), (-.80, 2.155, .15)], [(.90, 2.153, .15), (.42, 2.142, .14), (.22, 2.120, .12), (.135, 2.075, .10), (.106, 2.00, .07)]),
        1: ([(.500, 2.050, .07, .012), (.440, 2.125, .08), (.250, 2.330, .09), (.070, 2.478, .10), (-.090, 2.543, .10), (-.36, 2.568, .10), (-.90, 2.575, .10)], [(.90, 2.573, .10), (.42, 2.562, .10), (.275, 2.530, .10), (.215, 2.450, .09), (.150, 2.180, .08), (.112, 2.00, .07)])}
TOP_AT = {0: 2.155, 1: 2.575}
RIDE = .005


def form(q: Rows) -> Form:
    t = q.tail
    front, rear = ROOF[q.high]
    out = [(.86, .380, .03, .012), (.975, .392, .04, .010), (.996, .445, .06), (1.014, .56, .06), (1.030, .66, .06), (1.044, .80, .06), (1.056, .94, .06), (1.0635, 1.100, .055, .004),
           (.938, 1.333, .055), (.810, 1.544, .055), (.660, 1.792, .055), (.523, 2.018, .055, .010)]
    out += front + [(t + a, z, r) for a, z, r in rear]
    out += [(t + .087, 1.915, .06), (t + .042, 1.60, .055), (t + .006, 1.31, .05), (t, 1.00, .05), (t + .006, .62, .05), (t + .018, .43, .04, .012), (t + .06, .392, .03, .012), (t + .30, .385, .03), (-1.2, .378, .03), (.3, .378, .03)]
    low = [(0, 0), (.26, .0055), (.55, .026), (.734, .046), (.85, .066), (.916, .084), (.952, .112), (.978, .165), (.995, .27), (1.01, .40)]
    foot = [(0, 0), (.30, .004), (.60, .017), (.80, .031), (.87, .042), (.905, .054), (.930, .080), (.95, .16)]
    head = [(0, 0), (.30, .004), (.60, .017), (.78, .031), (.84, .043), (.875, .066), (.905, .125), (.93, .235)]
    half = [(.34, .984), (.42, .999), (.62, 1.008), (.80, 1.012), (1.00, 1.014), (1.31, 1.010), (1.36, 1.004), (1.60, .980), (1.915, .952)]
    half += [(1.96, .946), (2.05, .930), (2.16, .900)] if not q.high else [(1.96, .944), (2.05, .925), (2.30, .868), (2.50, .815), (2.60, .785)]
    crown = (1.93, .125) if not q.high else (2.40, .050)
    return Form(out, [(1.085, low), (1.33, foot), (1.95, head)], half, [(t + .02, .030), (t + .10, .008), (t + .30, 0), (.40, 0), (.735, .014), (.95, .030)], crown, soft=.014, stern=.035)


# --------------------------------------------------------------------------------------------- outlines measured on photographs (cameras worked out from forty points; within 5 mm)
ARCH = [(.374, .10), (.374, .392), (.362, .490), (.327, .583), (.268, .662), (.190, .720), (.098, .756), (0, .767), (-.098, .756), (-.190, .720), (-.268, .662), (-.327, .583), (-.362, .490), (-.374, .392), (-.374, .10)]
WS = sym(np.concatenate([through([(0, 1.3330), (.40, 1.3315), (.70, 1.3270), (.840, 1.3245)], .05), through([(.880, 1.3290), (.908, 1.346), (.923, 1.374), (.9285, 1.410)], .010), through([(.9275, 1.50), (.921, 1.60), (.913, 1.70), (.902, 1.80), (.891, 1.885)], .04),
                        through([(.886, 1.920), (.873, 1.950), (.848, 1.970), (.812, 1.980)], .010), through([(.70, 1.9925), (.40, 2.0095), (0, 2.0180)], .05)]))
RING, NARROW = .054, .020                                                                    # how wide the raised ring round a wheel is, and at the front wheel's foot, where the door runs


def ring_of(front):
    """The ring's outer edge round a wheel at 0."""
    o = np.concatenate([[ARCH[0]], through(ARCH[1:-1], .025), [ARCH[-1]]])
    d = np.gradient(o, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    n *= np.sign(np.sum(n * (o - [0, .39])))
    wide = RING - (RING - NARROW) * smoothstep((o[:, 0] - .08) / .24) * bool(front)
    return o + n * wide[:, None]


_ring = grown(ring_of(True), .012)
_ring = _ring[(_ring[:, 0] > -.02) & (_ring[:, 1] > .475)]
DOOR = np.concatenate([[(-.380, .831)], _ring[np.argsort(_ring[:, 0])], [(float(_ring[:, 0].max()) + .014, .462), (.717, .468)],
                       through([(.732, .559), (.738, .80), (.736, 1.008), (.733, 1.330), (.710, 1.407)], .04), [(.513, 1.832), (.470, 1.908), (.445, 1.917), (-.380, 1.923)]])
WINDOW = rounded([(-.305, 1.394), (.640, 1.394), (.612, 1.470), (.418, 1.883), (-.305, 1.883)], [.045, .035, .20, .040, .045], 9)
BAR_AT = lambda z: float(np.interp(z, [1.39, 1.88], [.452, .432]))                                                # noqa: E731    (the post between the small fixed pane and the one that winds down)
SLIDE = (-.587, -1.885)
BAND = sym(np.concatenate([[(0, .7575), (.55, .7570)], rounded([(.55, .7570), (.9165, .7555), (.919, .986), (.55, .9985)], [0, .034, .026, 0], 7)[1:-1], [(.55, .9985), (0, 1.0030)]]))      # the black band across the face: grille in the middle, a lamp at each end
SPLIT, LAMP = .552, (.803, .874, .089)
REAR_DOOR = [(.003, .600), (.836, .600), (.838, .80), (.838, 1.00), (.838, 1.33), (.824, 1.68), (.812, 1.924), (.003, 1.932)]
REAR_GLASS = rounded([(.066, 1.392), (.770, 1.392), (.735, 1.893), (.066, 1.902)], [.055, .055, .055, .050], 9)


def opening(x):
    """A wheel's opening in the side."""
    return np.concatenate([[ARCH[0]], through(ARCH[1:-1], .025), [ARCH[-1]]]) + [x, 0]


GROOVE = (-.018, -.010, -.002, .006)
ROWS = (-1.2, -.5, 0, .5, 1.2)                                               # where points are wanted across a step, by its width: the outer ones lie on the flat


def pressed(q: Rows, open_=False) -> Pressed:
    """The three lines round the van as steps in the sheet, a raised ring round each wheel, beads along the roof."""
    t, p = q.tail, Pressed()
    rings = [ring_of(True), ring_of(False) + [-q.wb, 0]]

    def press(P):
        x, y, z = P.T
        side, h, ring = np.abs(y) > .72, np.zeros(len(P)), np.ones(len(P))
        s = z - LOW                                                                                              # under it the sheet stands proud, round the wheels too
        on = side & (z < 1.0)
        if on.any():
            ring[on] = np.min([poly_sd(P[on][:, [0, 2]], a) for a in rings], axis=0)
        h += .0085 * (1 - smoothstep((s + .006) / .012)) * smoothstep((ring - .001) / .012)
        h += .0175 * (1 - smoothstep((ring + .004) / .008)) * (1 - .35 * smoothstep((-ring - .012) / .034))           # the ring: a hard outer edge, from there it falls towards the wheel
        h += np.interp(z - CREASE, GROOVE, (0, -.0065, .0055, .0075)) * smoothstep((.78 - x) / .05)                          # a groove, over it the sheet hangs over it
        h += .0060 * smoothstep((z - CREASE + .002) / .008) * smoothstep((x - .73) / .05) * (1 - .8 * smoothstep((z - 1.03) / .10))      # across the face only the step
        belt = smoothstep((.760 - x) / .16)                                                                             # the step under the windows ends at the front pillar
        h += -.0110 * belt * smoothstep((z - BELT + .006) / .012) * (1 - .55 * smoothstep((z - 1.36) / .35))
        return h * (1 - smoothstep((z - 1.90) / .03))
    rows = [cutter(rect(-9, -1, 9, z + w * k, 0, 1), SIDE, -2, 2)(0) for z, w in ((LOW, .012), (BELT, .012)) for k in ROWS]
    rows += [cutter(rect(-9, -1, .80 if d < -.005 else 9, CREASE + d, 0, 1), SIDE, -2, 2)(0) for d in GROOVE]         # (right under the crease lies the face's band)
    for a in rings[:1 if open_ else 2]:
        for k in (-.048, -.016, -.005, -.0005, .004, .010):
            c = cutter(a, SIDE, .72, 1.6)(k)
            rows += [c, c.mirror([0, 1, 0])]
    p.more(press, *rows)
    if not q.high:
        p.ribs((-.50, 0, .50), t + .42, -.10, .050, .008, 2.03, soft=.022)
    else:
        p.ribs((-.46, 0, .46), t + .42, -.35, .050, .008, 2.45, soft=.022)
        for z in np.arange(2.08, 2.45, .06):                                 # the wide wall over the rear doors is nearly flat: rows of points keep its shine even
            p.scores.append(cutter(rect(-1, 0, 1, z, 0, 1), FRONT, t - .2, t + .19)(0))
        for y in np.arange(-.72, .73, .16):
            p.scores.append(cutter(rect(-2, 2.0, y, 2.44, 0, 1), FRONT, t - .2, t + .19)(0))
    return p


BACK, ROW, ROW_CAB = -.66, .92, .96                                        # the wall behind the seats; metres a second row takes: in a van, on a chassis
FLOOR, HALF, BOXES, BOX, BOX_HIGH = .72, .91, (.64, .48), .42, .10


def back_at(v):
    return round(BACK - {"crew": ROW, "chassis_crew": ROW_CAB}.get(v.form, 0), 4)


def make(v):
    open_, end = v.form in OPEN, None
    q = Rows() if open_ else Rows(v.wheelbase, -(v.rear + .09) - v.wheelbase, 1 if v.roof == "high" else 0)
    if open_:                                                              # one shape for every length: it ends behind the cab
        end = back_at(v)
    van = v
    v, glazed, split = Van(v), van.rear_doors != "doors", van.split
    f = form(q)
    s = Sheet(v, f, pressed(q, open_), end)
    near, out, t, wb = v.near, v.out, q.tail, q.wb
    if v.close:
        s.S.fine, v.begin, v.own = (.06, .0009, .018), 1.5e-9, {"ROOF": .2}                     # so many long steps in the sheet: a little less fine, and hardly anything has to be thinned
    elif not near and v.level == "light":
        v.begin = 2e-6
    for x in (0, -wb)[:1 if open_ else 2]:
        v.arch(s, opening(x), x, .335, .400, (.52, .95), trim=0)
    for p in out:
        if p.name == "WHEEL ARCH LINER":                                   # it ends with the sheet: these sills are high
            p.V = np.column_stack([p.V[:, :2], np.maximum(p.V[:, 2], .388)])
    # ---- glass: each pane in a thick rubber that stands out of the sheet
    in_rubber(s, "WINDSCREEN", WS, "front", .027, .80, "SCREEN BEAD")
    d = .003 if near else .024
    wind = less(grown(WINDOW, -d), [(BAR_AT(1.3) - .010, 1.3), (BAR_AT(2.0) - .010, 2.0), (2, 2), (2, 1.3)], r=.006)
    fixed = less(grown(WINDOW, -d), [(BAR_AT(1.3) + .010, 1.3), (BAR_AT(2.0) + .010, 2.0), (-2, 2), (-2, 1.3)], r=.006)
    s.cut("DOOR GLASS", s.by("side", wind, .45), "pane", gap=0, lip=False, lift=-.008)
    s.cut("QUARTER GLASS", s.by("side", fixed, .45), "pane", gap=0, lip=False, lift=-.006)
    s.holes.append(s.by("side", grown(WINDOW, -.012), .45)())
    s.cut("DOOR WINDOW FRAME", s.by("side", WINDOW, .45), "rubber", gap=0 if near else .003, r=.003, depth=.010, lift=-.002)
    bead(s, "WINDOW BEAD", WINDOW, "side", .022)
    if near:
        s.strip("WINDOW POST", "rubber", [(BAR_AT(z), z) for z in np.linspace(1.405, 1.872, 7)], [(-.012, -.015), (.001, -.015), (.004, -.011), (.004, .011), (.001, .015), (-.012, .015)])
    windows(s, van, t)
    # ---- the face
    face_holes(s)
    # ---- doors
    slides = {"right": "right", "both": "side"}.get(van.side_door, "") if not open_ else ""
    pull(s, -.271, 1.241, "side", (.101, .059), .008)
    if van.form == "chassis_crew":
        pull(s, -1.40, 1.241, "side", (.101, .059), .008)
    if slides:
        pull(s, -.790, 1.180, slides, None, 0)
    if not open_:
        pull(s, -.165, 1.258, "right_back", (.118, .044), .008)
    s.panel("FRONT DOOR", "side", DOOR, deep=.45, gap=.0060, r=.0045, depth=.026)
    if van.form == "chassis_crew":
        s.panel("CREW DOOR", "side", rounded([(-.590, .470), (-.590, 1.921), (-1.500, 1.919), (-1.500, .470)], .03, 4), gap=.0060, r=.0045, depth=.026)
    if not open_:
        slide = rounded([(SLIDE[0], .383), (SLIDE[0], 1.918), (SLIDE[1], 1.916), (SLIDE[1], .380)], [.02, .03, .03, .02], 4)
        if slides:
            s.sunk("DOOR RAIL", s.by(slides, rect(t + .465, 1.197, SLIDE[1] - .004, 1.224, .004, 2)), .030, "black", "black", (0, 1 if slides == "right" else -1, 0), gap=.002, r=.003)
            s.panel("RAIL COVER", slides, rect(t + .465, 1.230, SLIDE[1] - .010, BELT - .010, .006, 2), gap=.0025, r=.002, depth=.012)
            s.panel("SLIDING DOOR", slides, slide, gap=.0060, r=.0045, depth=.026)
        s.panel("FUEL FLAP", "left", rect(-2.050, .700, -1.925, .850, .012, 3), gap=.004, r=.003, depth=.012)
        if v.level != "distant" and slides != "side":
            s.panel("SIDE PANEL", "left" if slides else "side", slide, gap=.0025, r=.002, depth=.010)
        if glazed:
            in_rubber(s, "REAR GLASS", REAR_GLASS, "backs", .024, .35, "REAR BEAD")
        s.panel("REAR DOOR", "backs", rounded(REAR_DOOR, [.004, .02, 0, 0, 0, 0, .02, .004], 4), gap=.0060, r=.0045, depth=.026)
        if near:
            s.cut("CORNER POST", s.by("side", [(t + .460, .10), (t + .460, 1.915), (-9, 1.915), (-9, .10)], .30), "body", gap=.0022, r=.0018, depth=.010)
    if near:                                                                                                   # the front panel is a piece of its own: its joints run down the corners, behind lamp and indicator
        s.cut("FRONT PANEL", Cut(cutter(np.array([(1.4, .30), (1.4, 1.31), (.805, 1.31), (.925, 1.10), (.932, .80), (.915, .55), (.900, .30)]), SIDE, -1.7, 1.7)), "body", gap=.0022, r=.0018, depth=.010)
    G = gutter_line(s, 0)[0]                                                                                    # the roof's joint lies hidden in the gutter: along the sides seen from the side, over the screen from ahead
    a, b = G[G[:, 0] < .450][::-1], G[G[:, 0] > .425]
    a, b = a[a[:, 1] > .86], b[b[:, 1] < .92]
    over = np.concatenate([[(-1.4, b[-1, 2])], b[:0:-1, 1:] * [-1, 1], b[:, 1:], [(1.4, b[-1, 2]), (1.4, 3.2), (-1.4, 3.2)]])
    sides, ahead = cutter(np.concatenate([[(-9, GUTTER)], a[:, [0, 2]], [(.452, a[-1, 2]), (.452, 3.2), (-9, 3.2)]]), SIDE, -1.7, 1.7), cutter(over, FRONT, .430, 3)
    s.cut("ROOF", Cut(lambda off=0.0: sides(off) + ahead(off)), "body", gap=.002, r=.002, depth=.010)
    s.rest("BODY")
    face(s, v)
    dressed(s, v, q, van, slides)
    # ---- inside and below
    v.lining(s, 1.60, .66)
    v.room(s, .74, 1.335, .420, (-.17, .44), (.360, 1.345, 1.02), back_at(van) + .015, single=False, behind=van.wall)
    v.out[:] = [p for p in v.out if not (p.name == "SEAT" and p.V[:, 2].min() > 1.80)]                    # (no headrests yet, and the roof is low)
    for p in v.out:
        if p.name.startswith("BULKHEAD"):
            p.V = p.V * [1, .99, .985] + [0, 0, .011]
    inside(v, van, end)
    v.under(s, wb, .335 - RIDE, .865, .400, 1.000, floor=.46, tail=t, tank=not open_)
    for p in out:
        if p.name == "ENGINE TRAY":                                         # the engine stands between the seats: its tray lies further back and higher
            p.V = p.V + [-.46, 0, .125]
    if open_:                                                                                     # its back wall, with a window
        o = section(s, end + .004)
        out.append(plate("CAB BACK", "body", o, FRONT, end - .002, end + .012))
        if near:
            pane = rect(-.46, 1.42, .46, 1.82, .06, 5)
            out.append(plate("CAB BACK WINDOW", "gloss", pane, FRONT, end - .005, end + .002, 0))
            P = np.array([[end - .002, *q] for q in pane])
            out.append(bar("CAB BACK BEAD", "rubber", P, [(-.004, -.012), (.006, -.008), (.008, .002), (.005, .012), (-.004, .012)], [-1.0, 0, 0], closed=True))
    return v.done(s, RIDE, split, end, () if open_ else [(k, (SLIDE[1] + t + .46) / 2, 1.16, 1.15, .30, None) for k in (1, -1)])


def section(s, x):
    """The outside at x as an outline (y, z)."""
    M = s.S.whole.rotate((0.0, -90.0, 0.0)).slice(x).to_polygons()                                 # (x, y, z) -> (-z, y, x)
    o = max((np.asarray(q)[:, ::-1] * [1, -1] for q in M), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1]))
    o = resample(o, 72 if s.near else 20)
    return o if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - o[:, 1] * np.roll(o[:, 0], -1)) > 0 else o[::-1]


# --------------------------------------------------------------------------------------------- pieces of its own kind
def in_rubber(s, name, o, look, wide, deep, rubber):
    """A pane in its rubber: near, the glass runs under the bead; from afar the rubber is a flat border."""
    if not s.near:
        return s.pane(name, look, o, band=wide, back=.002, gap=.004, deep=deep, rubber=False, edge="rubber")
    s.cut(name, s.by(look, grown(o, -.003), deep), "pane", gap=.003, lip=False, lift=-.002)
    s.holes.append(s.by(look, grown(o, -.012), deep)())
    bead(s, rubber, o, look, wide)


def along(s, o, look, step):
    """An outline's own points and more of them on its long sides, on the skin: its corners stay as round as they are drawn."""
    o = np.asarray(o, float)
    q = [a + (b - a) * np.arange(k)[:, None] / k for a, b in zip(o, np.roll(o, -1, 0)) if np.linalg.norm(b - a) > 1e-4 for k in [max(1, math.ceil(np.linalg.norm(b - a) / step))]]
    return s.line(np.concatenate(q), look)


def bead(s, name, outline, look, wide):
    """The rubber round a pane as one sees it: a soft bead over the sheet's edge, a groove with the filler strip, its lip on the glass."""
    if not s.near:
        return
    o = grown(outline, -.004)
    P, N = along(s, o, look, .06) if s.van.close else s.ring(o, look, 64)
    w = wide - .004
    sec = [(-.004, .009), (.0045, .0075), (.0078, .001), (.0062, -.0085), (.0036, -.0105), (.0066, -.0130), (.0040, -w + .002), (-.004, -w)]
    p = bar(name, "rubber", P, sec, N, closed=True)
    s.out += [p, p.mirrored()] if look in ("side", "backs") else [p]


def windows(s, van, t):
    """The windows behind the front doors, each in its rubber."""
    rows = {"crew": [(-.677, -1.783)], "half": [(-.677, -1.783)], "glazed": [(-.677, -1.783), (-1.946, t + .514)], "chassis_crew": [(-.677, -1.420)]}.get(van.form, ())
    for x0, x1 in rows:
        o = rounded([(x1, 1.390), (x0, 1.390), (x0, 1.876), (x1, 1.872)], .055, 9)
        n = len(s.out)
        in_rubber(s, "SIDE GLASS", o, "side", .026, None, "WINDOW BEAD")
        s.out[n:] = [q for p in s.out[n:] for q in (halves(p) if p.name == "SIDE GLASS" and p.V[:, 1].min() < 0 < p.V[:, 1].max() else [p])]


def upright(n):
    """The way a small thing stands on the sheet: out, along, up."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    along_ = np.cross([0, 0, 1.0], n)
    along_ /= np.linalg.norm(along_)
    return np.stack([n, along_, np.cross(n, along_)], 1)


def pull(s, x, z, look, half, r):
    """A door handle of that time: a flat bowl pressed into the sheet, across it a slim lever on a round foot. ``half`` = half the bowl's size; None = the sliding door's shield."""
    right = look == "right_back"
    look_ = "back" if right else look
    if half is None:
        o = through([(.105, .062), (.100, -.02), (.055, -.090), (.010, -.112), (-.040, -.085), (-.085, -.01), (-.098, .062), (-.060, .098), (0, .108), (.070, .098)], .012, closed=True) * [1, 1]
        at, long, hinge = (x, z), .150, 1
    else:
        o, at, long, hinge = rounded([(-half[0], -half[1]), (half[0], -half[1]), (half[0], half[1]), (-half[0], half[1])], .012, 3), (x, z), min(1.62 * half[0], .185), 1
    o = np.asarray(o) + at
    c = s.by(look_, o)
    way = {"side": (0, -1, 0), "right": (0, 1, 0), "back": (1, 0, 0)}[look_]
    if s.near:
        s.sunk("HANDLE BOWL", c, .020, "body", "body", way, .93, gap=.001, r=.004)
    far = -1 if hinge > 0 else 1
    u = np.linspace(-.5, .5, 9 if s.near else 3) * long
    zz = at[1] + (.004 if half is not None else .012) + far * u * .07
    P, N = s.line(np.stack([at[0] + u, zz], 1), look_)
    N = np.tile(N.mean(0) / np.linalg.norm(N.mean(0)), (len(P), 1))
    L = [bar("DOOR HANDLE", "black", P + N * .006, [(-.005, -.010), (.006, -.012), (.011, -.004), (.011, .004), (.006, .012), (-.005, .010)], N)]
    e = P[-1] if hinge > 0 else P[0]
    L.append(dress(s.S, "DOOR HANDLE", "black", e - N[0] * .008, N[0], (.040, .044, .030), .008))
    if s.near:
        L.append(revolve("DOOR LOCK", "alu", [(0, .002), (.0085, .001), (.010, -.004)], 14, "x").moved(upright(N[0]), e + N[0] * .008))
    s.out += L + [p.mirrored() for p in L] if look_ == "side" else L


# --------------------------------------------------------------------------------------------- the face
def lamp_panel():
    """The band's left end, from the joint with the grille to its outer edge."""
    return less(BAND, [(-2, 0), (SPLIT + .003, 0), (SPLIT + .003, 2), (-2, 2)], r=.004)


def middle():
    return less(BAND, [(-2, 0), (-SPLIT + .003, 0), (-SPLIT + .003, 2), (-2, 2)], [(2, 0), (SPLIT - .003, 0), (SPLIT - .003, 2), (2, 2)], r=.004)


def slots_low():
    """Six slots under the grille, three at each side of the middle."""
    return [rounded([(y0, z - .0085), (y1, z - .0085), (y1, z + .0085), (y0, z + .0085)], .003, 2) for z in (.624, .667, .710) for y0, y1 in ((.030, .325), (-.325, -.030))]


def face_holes(s):
    y, z, r = LAMP
    ring = circle(y, z, r + .004, 48)
    P, E = s.by("pair", lamp_panel()), s.by("pair", ring)
    s.sunk("HEAD LAMP BOWL", E, .085, "black", "dark", gap=.001, r=.002)
    room = Cut(lambda off=0.0: P.one(off) - E.one(max(-off, 0) + .001), True)
    s.sunk("HEAD LAMP PANEL", room, .016, "black", "black", gap=.002, r=.003)
    s.sunk("GRILLE", s.by("front", middle()), .030, "black", "dark", gap=.002, r=.003)
    for o in slots_low():
        s.sunk("FACE SLOT", s.by("front", o), .024, "body", "dark", gap=.0005, r=.004)


def face(s, v):
    """Grille, lamps and indicators. The pattern is our own: slats that fall towards the middle bar, the badge in it."""
    out, near = v.out, v.near
    slat = [(-.020, -.0075), (.0, -.0085), (.004, -.004), (-.008, .0085), (-.020, .0085)]
    zs = [.7775 + .0258 * k for k in range(9)]
    s.across("GRILLE SLAT", "black", middle(), zs if near else zs[::2], slat, .003, short=.001)
    y, z, r = LAMP
    if near:
        for zz in zs:                                                                              # beside the lamp the slats go on, up to its ring
            a = math.sqrt(max((r + .010) ** 2 - (zz - z) ** 2, 0))
            for y0, y1 in ((SPLIT + .004, y - a), (y + a, .912)):
                if y1 - y0 > .012:
                    yy = np.linspace(y0, y1, 5)
                    P, N = s.line(np.stack([yy, np.full(5, zz)], 1), "front")
                    p = bar("HEAD LAMP SLAT", "black", P - N * .004, [(-.012, -.0075), (0, -.0085), (.003, -.004), (-.004, .0085), (-.012, .0085)], N)
                    out += [p, p.mirrored()]
        P, N = along(s, BAND, "front", .05 if v.close else .12)
        out.append(bar("GRILLE FRAME", "alu_paint", P, [(-.010, -.006), (.004, -.006), (.0065, -.003), (.0065, .003), (.004, .006), (-.010, .006)], N, closed=True))
    L, lamps = [], []
    c = s.line([(y, z)], "front")[0][0]
    c = c + [.005, 0, 0]
    L += bowl("HEAD LAMP", "dipped.L", c - [.010, 0, 0], r - .008, .062, 1, False)
    L.append(tagged(rbox("HEAD LAMP SOURCE", "white_lamp", (.010, .040, .026), c - [.052, 0, -.030], .003, 1), "main.L", "source" if near else "face"))
    lamps += [round_lamp("dipped.L", "dipped", c, r - .010), round_lamp("main.L", "main", c, r * .62)]
    if near:
        n = 40 if v.close else 26
        L.append(revolve("HEAD LAMP MASK COVER", "clear", [(0, .014), (.030, .0128), (.055, .0095), (.075, .0045), (r - .008, -.002)], n, "x", 40).moved(t=c))                                        # the lens: a shallow dome
        for k in np.linspace(-.056, .056, 9 if v.close else 5):                                                                                                              # its upright flutes
            h = math.sqrt((r - .014) ** 2 - k * k)
            zz = np.linspace(-h, h, 7)
            x = np.interp(np.hypot(k, zz), [0, .030, .055, .075, r - .008], [.014, .0128, .0095, .0045, -.002]) - .0022
            L.append(bar("HEAD LAMP MASK FLUTE", "clear", c + np.stack([x, np.full(7, k), zz], 1), [(-.0012, -.0045), (.0012, 0), (-.0012, .0045)], [1.0, 0, 0]))
        a = np.arange(m := 64 if v.close else 32) * 2 * math.pi / m
        R = np.stack([0 * a, np.cos(a), np.sin(a)], 1)
        L.append(bar("HEAD LAMP MASK RIM", "chrome", c + R * r, [(-.010, -.006), (-.008, .003), (-.002, .0075), (.004, .005), (.006, -.012)], R, closed=True, angle=60))
    else:                                                                                          # from afar: the bright ring alone
        a = np.arange(16) * math.pi / 8
        R = np.stack([0 * a, np.cos(a), np.sin(a)], 1)
        L.append(bar("HEAD LAMP RIM", "chrome", c + R * r * 1.015, [(-.010, -.006), (.000, .0075), (.006, -.010)], R, closed=True, angle=60))
    p, a = lamp_box("POSITION LAMP", "position.L", "front_position", (.008, .024, .012), c + [-.045, 0, -.050], (1, 0, 0), .003, "white_lamp")
    L.append(p), lamps.append(a)
    # the indicator over the lamp: an amber box in a dark frame
    P, N = s.line([(.827, 1.066)], "front")
    n = N[0] * [1, 1, 0]
    n /= np.linalg.norm(n)
    if near:
        L.append(dress(s.S, "INDICATOR FRAME", "black", P[0] - n * .004, n, (.190, .088, .020), .006))
        L.append(rib_lens(P[0] + n * .008, n, .176, .074, 10 if v.close else 0))
    p = tagged(dress(s.S, "INDICATOR", "lens_amber", P[0] + n * .004, n, (.180, .078, .018), .008), "turn_front.L", "face")
    L.append(p), lamps.append(lamp_over("turn_front.L", "indicator", [p], (1, 0, 0), function="left"))
    v.pair([q for q in L if q is not None], lamps)
    P, N = s.line([(0, .882)], "front")
    out.extend(fr_badge(P[0] + N[0] * .010, N[0], .105, near and v.close or near))


def rib_lens(c, n, w, h, k):
    """Fine upright ribs on a lens."""
    if not k:
        return None
    u = np.cross([0, 0, 1.0], n)
    V, T, m = [], [], 0
    for q in np.linspace(-.46, .46, 2 * k):
        a = np.array([[-.0035, 0], [0, .0014], [.0035, 0]])
        for zz in (-.44 * h, .44 * h):
            V.append(c + q * w * u + a[:, :1] * u + a[:, 1:] * n + [0, 0, zz])
        i = np.array([0, 1])
        T += [np.stack([m + i, m + i + 1, m + i + 4], 1), np.stack([m + i, m + i + 4, m + i + 3], 1)]
        m += 6
    return part("INDICATOR LENS", "lens_amber", np.concatenate(V) + n * .0052, np.concatenate(T), 60)


# --------------------------------------------------------------------------------------------- what sits on the sheet
def gutter_line(s, end):
    """Where the drip rail runs, on the left: over the screen, round the corner, along the side and round the rear."""
    n = 21 if s.near else 9
    y = np.concatenate([np.linspace(0, .62, n // 2, endpoint=False), np.linspace(.62, .840, n // 2)])
    P, N = s.line(np.stack([y, np.interp(y, [0, .30, .60, .70, .78, .84], [2.053, 2.0505, 2.043, 2.0365, 2.021, 1.9985])], 1), "front")
    x1 = s.B.rear + .16
    x = np.linspace(.345, x1, 26 if s.near else 9)
    z = np.interp(x, [x1, .10, .25, .345], [GUTTER, GUTTER, GUTTER + .004, GUTTER + .013])
    line = [(P, N), corner(s, (.20, .70), (31, 36, 41, 46, 51), (1.990, 1.981, 1.973, 1.966, 1.961)), s.line(np.stack([x, z], 1), "side")]
    if end is None:
        a = (100, 112, 124, 136, 148, 160, 170) if s.near else (112, 135, 158)
        line += [corner(s, (s.B.rear + .15, .80), a, [GUTTER] * len(a)), s.line([(y_, GUTTER) for y_ in np.linspace(.74, 0, 9 if s.near else 4)], "back")]
    return tuple(np.concatenate(q) for q in zip(*line))


def corner(s, c, angles, z):
    """Points round a corner of the van: rays from (x, y), 0 = forward, 90 = to the left."""
    a = np.radians(angles)
    d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    return s.S.on_many(np.column_stack([np.tile(c, (len(a), 1)), z]) + 3 * d, -d)


def gutter(s, end):
    """The drip rail: a folded lip round the whole roof, over the screen too."""
    P, N = gutter_line(s, end)
    N = N * [1, 1, .15]
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    p = bar("GUTTER", "body", P, [(-.006, -.009), (.014, -.010), (.019, -.007), (.0205, .011), (.0175, .012), (.0155, -.002), (.004, -.004), (-.006, .010)], N, angle=40)
    s.out += [p, p.mirrored()]


STEEL = [(-.030, -.080), (.058, -.080), (.070, -.072), (.0755, -.056), (.0755, .038), (.070, .052), (.056, .058), (-.030, .062)]       # a bumper of steel, seen along it


def bumper_front(s, mat="bumper_black", section=STEEL):
    s.girdle("FRONT BUMPER", mat, .498, (.18, 0), 57, section, n=61, far=17)


def dressed(s, v, q, van, slides):
    """Gutter, bumpers, mirrors, wipers, markers, hinges, aerial, plates."""
    out, near, t, wb, open_ = v.out, v.near, q.tail, q.wb, van.form in OPEN
    gutter(s, None if not open_ else 0)
    bumper_front(s)
    x = float(s.front_x(0, .498)) + .0755
    got = number_plate(np.array([x, 0, .470]), np.array([1.0, 0, 0]))
    out.extend(got)
    if near:
        L = [rbox("BUMPER ARM", "chassis", (.10, .06, .07), (.99, .46, .490), .008, 1)]
        L += [revolve("BUMPER BOLT", "alu", [(0, .006), (.009, .005), (.012, 0)], 12, "x").moved(t=(float(s.front_x(yy, .498)) + .074, yy, .498)) for yy in (.36, .70)]
        v.pair(L)
    mirrors(s, v)
    # markers
    L, lamps = [], []
    for k, xx in enumerate([] if open_ else [t + .60]):
        P, N = s.line([(xx, .665)], "side")
        p = tagged(dress(s.S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .010, N[0], (.075, .032, .012), .003), f"side_{k + 1}.L", "face")
        L.append(p), lamps.append(lamp_over(f"side_{k + 1}.L", "side_marker", [p], (0, 1, 0)))
    v.pair(L, lamps)
    if slides and near:
        s.strip("DOOR RAIL BAR", "alu", [(x_, 1.2105) for x_ in np.linspace(t + .48, SLIDE[1] - .02, 12)], [(-.026, -.009), (-.010, -.009), (-.010, .006), (-.026, .006)], slides)
    if not open_:
        rear(s, v, t)
    if near:
        wipers(s, v)
        out.append(tube("AERIAL", "chrome", [(.815, .955, 1.36), (.70, .960, 1.60), (.545, .965, 1.90), (.30, .985, 2.34)], [.0055, .0045, .0035, .002], 7))
        out += [dress(s.S, "AERIAL FOOT", "black", (.815, .945, 1.345), (.4553, .8903, 0), (.030, .055, .030), .008), dress(s.S, "AERIAL FOOT", "black", s.line([(.512, 1.905)], "side")[0][0] + [0, .012, 0], (0, 1.0, 0), (.022, .018, .030), .004)]
        for xx in (0,) if open_ else (0, -wb):
            v.pair([rbox("MUD FLAP", "black", (.008, .22, .25), (xx - .405, .865, .275), .004, 1)])


def mirrors(s, v):
    """A tall flat mirror on a bent tube that stands on the door at two feet."""
    L, near = [], v.near
    x = (.520, .562)
    p, rim = v.mirror_shell("MIRROR", "black", x, (1.095, 1.240), (1.440, 1.690), .20, (.028, .028, .028, .028))
    L.append(p)
    L += v.glass_in(rim, .008, .004)
    a, b = s.line([(.640, 1.352), (.400, 1.900)], "side")[0]
    path = [a + [0, -.004, 0], a + [.004, .045, .004], (.612, 1.110, 1.342), (.588, 1.165, 1.352), (.575, 1.180, 1.400), (.572, 1.180, 1.520), (.560, 1.180, 1.660), (.540, 1.170, 1.790), (.480, 1.080, 1.875), b + [.006, .045, .004], b + [0, -.004, 0]]
    L.append(tube("MIRROR ARM", "black", path, .0105, 12 if v.close else 8 if near else 4, spline=5 if near else 1))
    if near:
        L += [dress(s.S, "MIRROR FOOT", "black", q + [0, .006, 0], (0, 1, 0), (.046, .030, .022), .006) for q in (a, b)]
        L.append(rbox("MIRROR CLAMP", "black", (.030, .040, .050), (.566, 1.180, 1.560), .006, 1))
    v.pair(L)


def wipers(s, v):
    """Two wipers: their feet stand on the front panel below the rubber, the blades lie along the glass's lower edge."""
    L = []
    for y, tip in ((.535, .010), (-.075, -.575)):
        blade = through([(y - .110, 1.392), ((y - .110 + tip - .110) / 2, 1.398), (tip - .110, 1.408)], .06)
        b, bn = s.line(blade, "front")
        L.append(bar("WIPER BLADE", "black", b + bn * .012, [(.008, -.006), (.008, .006), (.000, .008), (-.012, .0015), (-.012, -.0015), (.000, -.008)], bn))
        f, fn = s.line([(y, 1.262)], "front")
        f, fn = f[0], fn[0]
        k = len(b) // 2
        c, m = b[k] + bn[k] * .022, (f + fn * .030) * .45 + (b[k] + bn[k] * .034) * .55
        L.append(revolve("WIPER FOOT", "black", [(0, .034), (.010, .033), (.015, .026), (.017, 0)], 18, "x").moved(np.stack([fn, np.cross([0, 0, 1.0], fn), np.cross(fn, np.cross([0, 0, 1.0], fn))], 1), f))
        L.append(bar("WIPER ARM", "black", through([f + fn * .028, m, c], .03), [(-.004, -.008), (.003, -.007), (.0045, 0), (.003, .007), (-.004, .008)], [.8, 0, .55]))
    v.out += L


def rear(s, v, t):
    """Lamps, hinges, plate, the bumper in two halves with the towing eye between them."""
    out, near = v.out, v.near
    L, lamps = [], []
    y0, y1 = .886, .994
    rows = ((.684, .741, "reversing", "reversing", "lens_white", ""), (.744, .806, "stop", "stop", "lens_red", ""), (.809, .876, "tail", "tail", "lens_red", ""), (.879, .990, "turn_rear", "indicator", "lens_amber", "left"))
    P, N = s.line([(.90, .84)], "back")
    x = P[0][0] + .010
    o = rounded([(y0, .680), (y1, .680), (y1, .994), (y0, .994)], .024, 6 if near else 1)
    L.append(plate("TAIL LAMP FRAME", "black", grown(o, .005), FRONT, x - .010, x + .050, .003 if near else 0))
    if near:
        L.append(solid("TAIL LAMP RIM", "chrome", prism(cross(grown(o, .006)) - cross(grown(o, -.002)), FRONT, x - .017, x - .009), 40))
    for z0, z1, nm, kind, mat, fn in rows:
        p = tagged(solid("TAIL LAMP LENS", mat, prism(cross(grown(o, -.002)) ^ cross(rect(y0 - .1, z0, y1 + .1, z1 + .0022, 0, 1)), FRONT, x - .0225, x - .008), 40), nm + ".L", "face")
        L.append(p), lamps.append(lamp_over(nm + ".L", kind, [p], (-1, 0, 0), **({"function": fn} if fn else {})))
        if v.close:
            L += [rbox("TAIL LAMP RIB", mat, (.0022, y1 - y0 - .020, .0030), (x - .0231, (y0 + y1) / 2, q), 0, 0) for q in np.arange(max(z0, .690) + .008, min(z1, .984) - .005, .0075)]
    P, N = s.line([(.944, .633)], "back")
    p = tagged(revolve("ROUND REFLECTOR", "lens_red", [(0, .010), (.024, .009), (.029, .004), (.030, -.004)], 28 if near else 8, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], P[0]), "reflector.L", "face")
    L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    # hinges one can see
    for z in (.910, 1.630):
        y_ = .825 if z > 1.3 else .841
        if near:
            (a, b), (na, nb) = s.line([(y_ - .020, z), (y_ + .022, z)], "back")
            m = (a + b) / 2 + [-.009, 0, 0]
            L += [dress(s.S, "REAR DOOR HINGE", "body", a + na * .004, na, (.042, .072, .012), .003), dress(s.S, "REAR DOOR HINGE", "body", b + nb * .004, nb, (.044, .072, .012), .003)]
            L.append(tube("HINGE PIN", "black", [m - [0, 0, .040], m + [0, 0, .040]], .0085, 12))
    # the bumper's half: from beside the towing eye round the corner
    a = 180 - np.concatenate([np.linspace(22.5, 52, 6), np.linspace(54, 60, 6 if near else 3), [63.5, 67.5]])
    P, N = corner(s, (t + .60, 0), a, [.505] * len(a))
    P[:, 2], N[:, 2] = .505, 0
    L.append(bar("REAR BUMPER", "bumper_black", P, [(-.030, -.082), (.082, -.082), (.096, -.072), (.102, -.056), (.102, .048), (.095, .064), (.080, .070), (-.030, .074)], N, angle=34))
    if near:
        L.append(rbox("BUMPER ARM", "chassis", (.12, .05, .07), (t + .02, .40, .490), .008, 1))
    v.pair(L, lamps)
    out.append(rbox("TOW EYE PLATE", "chassis", (.020, .11, .07), (t + .006, 0, .475), .004, 1))
    if near:
        out.append(tube("TOW EYE", "chassis", [(t, -.03, .47), (t - .055, -.03, .47), (t - .075, 0, .47), (t - .055, .03, .47), (t, .03, .47)], .009, 8, spline=4))
    # the plate on the left door, over it the lamp that shines on it; the fog lamp hangs under the bumper
    P, N = s.line([(.435, .838)], "back")
    out.append(rbox("PLATE HOLDER", "black", (.010, .535, .124), P[0] + [-.006, 0, 0], .003, 1))
    out.extend(number_plate(P[0] + [-.010, 0, 0], np.array([-1.0, 0, 0])))
    P, N = s.line([(.435, .945)], "back")
    out.append(rbox("PLATE LAMP HOUSING", "black", (.060, .100, .055), P[0] + [-.026, 0, 0], .012, 2 if near else 0))
    p, a = lamp_box("PLATE LAMP", "plate", "plate", (.020, .07, .006), P[0] + [-.036, 0, -.029], (.2, 0, -.98), .002, "white_lamp")
    out.append(p), v.lamps.append(a)
    p, a = lamp_box("REAR FOG LAMP", "rear_fog", "rear_fog", (.040, .110, .060), (t - .040, .62, .395), (-1, 0, 0), .010, "lens_red")
    out.append(p), v.lamps.append(a)
    if near:
        out.append(rbox("FOG LAMP BRACKET", "black", (.030, .030, .060), (t - .02, .62, .430), .004, 1))
        P, N = s.line([(-.46, 1.150)], "back")
        out.extend(fr_badge(P[0], N[0], .075, v.close))


def inside(v, van, end):
    """A second row's seats, the load floor and its wheel boxes: things stand on them."""
    out, back = v.out, back_at(van)
    if van.form in ("crew", "chassis_crew") and v.near:
        z = FLOOR + van.floor_up - RIDE
        out += seats([back + .33], (-.5, 0, .5), z, min(van.high, 2.16) - .16 - z)
        out.append(rbox("FLOOR", "interior", (BACK - back + .06, 1.70, .02), ((BACK + back) / 2, 0, z - .012), 0, 0))
    if end is not None or not v.near:
        return
    z, high, w, y = FLOOR + van.floor_up - RIDE, BOX_HIGH - van.floor_up, HALF, BOXES[1 if van.twin else 0]
    c, d = -van.wheelbase + BOX - .01, -van.wheelbase - BOX + .01
    for x0, x1, half in ((back, c, w), (c, d, y), (d, van.rear + .14, w)):
        out.append(rbox("LOAD FLOOR", "wood", (x0 - x1, 2 * half, .02), ((x0 + x1) / 2, 0, z - .011), 0, 0))
    y += .012
    for k in (1, -1):
        out += [rbox("WHEEL BOX", "grey", (c - d, .01, high), (-van.wheelbase, k * y, z + high / 2 - .02), 0, 0), rbox("WHEEL BOX", "grey", (c - d, w - y, .01), (-van.wheelbase, k * (w + y) / 2, z + high - .02), 0, 0)]
        out += [rbox("WHEEL BOX", "grey", (.01, w - y, high), (x, k * (w + y) / 2, z + high / 2 - .02), 0, 0) for x in (c, d)]


def distant(v):
    """The old van for further away than Traffic (from 70 m): at most 1,000 triangles without its wheels."""
    return far_off(make, v)


def seam(v):
    open_, back = v.form in OPEN, back_at(v)
    end = v.rear if not open_ else back - .20
    flat = (-.20, round(end + .42, 4), .70)
    return VanSeam(driver=(-0.195, 0.44, 1.165 + RIDE), wheel=(0.36, 0.44, 1.345 + RIDE, 1.02, .20), beside=(-0.560, -0.120),
                   second=(back_at(v) + .23, (-.5, 0., .5), 1.165 + RIDE) if v.form in ("crew", "chassis_crew") else (), front=1.10, width=2.05, back=back, floor=.72, half=HALF, half_top=.80, tail=round(end + .14, 4), side=SLIDE, boxes=BOXES, arch=BOX, top=flat,
                   dip=.02 if v.form == "chassis" else 0.0, mounts={"bumper": Mount((1.095, 0.0, .50), (1.0, 0.0, 0.0), .92, .20)})


ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew")
_T, SHUT = ("van", "old", "van_old"), {"form": ALL}


def _back(at):
    """What stands at the rear end moves with it (measured at 4.84 m)."""
    return lambda v: {"at": (round(at[0] + v.rear - REAR_AT, 4), *at[1:])}


REAR_AT = -3.74                                                              # ``v.rear`` of the length the slots were measured at
_NOSE = ((-1.045, -.24), (-.96, -.140), (-.768, -.052), (-.576, -.028), (-.384, -.013), (0, 0), (.384, -.013), (.576, -.028), (.768, -.052), (.96, -.140), (1.045, -.24))
# measured from its own drawing (``slots.measured``, ``slots.surface``)
SLOTS = (
    Slot("bumper", (1.022, 0, .490), corners(-1.045, -.085, 1.045, .080), drawn=("FRONT BUMPER", "BUMPER BOLT@front", "BUMPER ARM@front", "NUMBER PLATE@front"), open=False, room=(.12, .16), tags=_T, bow=_NOSE, lean=((-.085, -.018), (.080, 0))),
    Slot("headlamps", (1.034, .737, .938), about((0, .737, .938), ((.556, .761), (.917, .761), (.924, 1.112), (.730, 1.112), (.730, 1.000), (.556, 1.000))), drawn=("HEAD LAMP", "INDICATOR", "POSITION LAMP"), pair=True, room=(.12, .07), form="van_old",
         tags=_T, bow=((-.182, 0), (-.06, -.006), (.06, -.022), (.14, -.045), (.187, -.080)), lean=((-.177, -.020), (.06, 0), (.177, -.006))),
    Slot("grille", (1.041, 0, .885), about((0, 0, .885), ((-.545, .764), (.545, .764), (.545, .996), (0, 1.001), (-.545, .996))), drawn=("GRILLE", "BADGE@front"), room=(.06, .05), form="van_old", tags=_T,
         bow=((-.545, -.020), (-.27, -.005), (0, 0), (.27, -.005), (.545, -.020)), lean=((-.123, -.018), (0, -.007), (.123, 0))),
    Slot("mirrors", (.540, .980, 1.605), corners(-.14, -.285, .14, .285), look="side", drawn=("MIRROR",), pair=True, open=False, room=(.14, .33), tags=_T, lean=((-.285, .02), (.285, -.045))),
    Slot("steps", (-1.25, 1.01, .43), corners(-.75, -.035, .75, .035), look="side", pair=True, open=False, room=(.05, .18), tags=_T, only=SHUT, sized=lambda v: {"at": (round(-v.wheelbase / 2, 4), 1.01, .43), "outline": corners(.50 - v.wheelbase / 2, -.035, v.wheelbase / 2 - .50, .035)}, label="Side step"),
    Slot("strips", (-1.25, 1.012, .75), corners(-.70, -.045, .70, .045), look="side", pair=True, open=False, room=(.03, .05), tags=_T, only=SHUT, sized=lambda v: {"at": (round(-v.wheelbase / 2, 4), 1.012, .75), "outline": corners(.55 - v.wheelbase / 2, -.045, v.wheelbase / 2 - .55, .045)}),
    Slot("rearbumper", (-3.652, 0, .518), corners(-1.045, -.150, 1.045, .150), "rear", drawn=("REAR BUMPER", "BUMPER ARM@rear", "TOW EYE", "REAR FOG LAMP", "FOG LAMP BRACKET", "ROUND REFLECTOR"), open=False, room=(.12, .27), tags=_T, only=SHUT, sized=_back((-3.652, 0, .518)),
         bow=((-1.045, -.16), (-.97, -.046), (-.776, -.022), (0, 0), (.776, -.022), (.97, -.046), (1.045, -.16))),
    Slot("taillamps", (-3.623, .94, .842), corners(-.062, -.162, .062, .162), "rear", drawn=("TAIL LAMP",), pair=True, open=False, room=(.10, .06), form="van_old", tags=_T, only=SHUT, sized=_back((-3.623, .94, .842)), bow=((-.062, 0), (.02, -.011), (.062, -.045))),
    Slot("plateholder", (-3.649, .435, .879), corners(-.29, -.10, .29, .10), "rear", drawn=("NUMBER PLATE@rear", "PLATE"), open=False, room=(.02, .09), tags=_T, only=SHUT, sized=_back((-3.649, .435, .879))),
)
# sizes: tasks/0887/REF-vans.md, type 6 (the longest only as a chassis); empty weights are estimates
MODULE = VanType("old", "Old working van", make, seam=seam, fields=_windows.FIELDS, waist=lambda v: 1.02,
                 steps=(Step("l1", 2.500, 4.84, ("low", "high"), (*ALL, "chassis"), 4.80), Step("l2", 2.950, 5.40, ("low", "high"), (*ALL, *BARE), 5.40), Step("l3", 3.650, 6.560, ("low",), BARE, 6.56)),
                 roofs={"low": Roof(2.16, .20), "high": Roof(2.58, .10)}, forms={"closed": 5, "crew": 2, "half": 1, "glazed": 2, "chassis": 2, "chassis_crew": 2}, sides=("right", "none"), rears=("glass", "doors"), drives=("rear", "twin", "four"),
                 tyre=(.335, .185, .1778), twin=(.335, .185, .1778), track=(.865, .865), rims=("steel_old",), gross={"rear": 2.8, "twin": 4.6, "four": 3.0}, kerb=1.60, usual={"length": "l1", "roof": "low"}, colour="RAL 1015", often=.8,
                 tired=.85, about="A working van of the eighties", slots=SLOTS)
