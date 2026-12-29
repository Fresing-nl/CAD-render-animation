"""Side tipper (task 0893c): a trough that rolls over to the left or the right on hinges along the frame, rams at both ends."""
import numpy as np

from ..kit import FRONT, Door, plate
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, FILL, HALF, OVER_THE_REAR, SUB, Bed, arms, cargo, full, loose, ram, subframe, walled

TILT = 50.0
PIN = (.62, SUB + .10)                      # the hinge: y, z
FLOOR = SUB + .24
FLAT = .62                                  # half the flat bottom


def tilt(v):
    return v.tilt or TILT


def high_of(v):
    return v.height or 1.10


def section(v, off=0.0, up=0.0):
    """The trough from the front: [(y, z)] from the left rim round to the right one."""
    h, y = high_of(v), HALF - .06 - off
    a = FLAT - off * .4
    half = [(y, FLOOR + h + up), (y, FLOOR + h * .55), (a, FLOOR + off)]
    return half + [(-q, z) for q, z in half[::-1]]


def make(v):
    s, L, h = Bed(v), v.length, high_of(v)
    side = {"left": 1, "right": -1}.get(v.pose, 0)
    subframe(s, .05, L - .06)
    arms(s, L)
    z1 = FLOOR + h
    ends = (.32, L - .32)
    for d in (*ends, L / 2):                                                          # four or six hinge blocks: the pins on one side stay in, the others open
        s.box("HINGE BEAM", "chassis", (d - .06, d + .06), (-PIN[0] - .10, PIN[0] + .10), (SUB - .06, SUB + .02), .008)
        for q in (-.05, .05):
            s.side_plate("HINGE BLOCK", "chassis", [(d + q - .012 - .07, SUB), (d + q - .012 + .07, SUB), (d + q + .03, PIN[1] + .06), (d + q - .054, PIN[1] + .06)], (PIN[0] - .02, PIN[0] + .02), both=True) if s.near else None
        s.pin("HINGE PIN", d, (PIN[0] - .075, PIN[0] + .075), PIN[1], .030, both=True)
        s.box("HINGE EAR", "body", (d - .035, d + .035), (PIN[0] - .05, PIN[0] + .05), (PIN[1] - .03, FLOOR + .01), .008, both=True, node="tip")
    out, inn = section(v), section(v, .008, .001)
    s.end_plate("TROUGH", "body", out + inn[::-1], (.10, L - .05), node="tip")
    for d in (.10, L - .058):                                                          # its ends, with beams
        s.end_plate("TROUGH END", "body", out, (d, d + .008), node="tip")
    for d, k in ((.10, -1), (L - .05, 1)):
        for z in np.linspace(FLOOR + .25, z1 - .06, 3):
            y = np.interp(z, [FLOOR, FLOOR + h * .55, z1], [FLAT, HALF - .06, HALF - .06]) - .06
            s.box("TROUGH END BEAM", "body", tuple(sorted((d + k * .001, d + k * .050))), (-y, y), (z - .035, z + .035), .008, node="tip")
        s.box("TROUGH END POST", "body", tuple(sorted((d + k * .051, d + k * .085))), (-.05, .05), (FLOOR + .05, z1), .008, node="tip")
    s.box("TROUGH RIM", "body", (.04, L), (HALF - .105, HALF - .012), (z1 - .07, z1 + .015), .018, 2 if s.close else 1, both=True, node="tip")
    for d in (.10, L - .05):
        s.box("TROUGH RIM", "body", (d - .035, d + .035), (-HALF + .106, HALF - .106), (z1 - .07, z1 + .015), .012, node="tip")
    for d in np.linspace(.45, L - .40, max(3, round(L / (.75 if s.near else 1.8)))):     # ribs that follow the trough
        rib = [(y, z) for y, z in section(v)][:3]
        for q in (1, -1):
            line = [(q * y, z) for y, z in rib]
            o = [(q * (HALF - .012), z1 - .07), (q * (HALF - .012), FLOOR + h * .53), (q * (FLAT + .03), FLOOR - .05), (q * (FLAT - .10), FLOOR - .05), (q * (FLAT - .10), FLOOR - .001)]
            s.end_plate("TROUGH RIB", "body", [*line[::-1], *o[:3], *o[3:]][::q], (d - .028, d + .028), node="tip")
        s.box("TROUGH BEARER", "body", (d - .028, d + .028), (-FLAT + .10, FLAT - .10), (FLOOR - .05, FLOOR - .001), .003, node="tip")
    if v.cargo != "empty":
        f = full(v)
        z = FLOOR + h * .78 * f
        half = float(np.interp(z, [FLOOR, FLOOR + h * .55, z1], [FLAT, HALF - .06, HALF - .06])) - .014
        if not side:
            G.heap(s, .12, L - .07, half, z, z + h * .34 * min(1, .3 + f), v.cargo, "tip", peaks=2 if L > 4.6 else 1)
        else:
            G.heap(s, .12, L - .07, FLAT - .02, FLOOR + .03, FLOOR + .03 + h * .30 * f, v.cargo, "tip")
    a = np.radians(-tilt(v) * side)
    turn = lambda y, z: (float((y - side * PIN[0]) * np.cos(a) - (z - PIN[1]) * np.sin(a) + side * PIN[0]), float((y - side * PIN[0]) * np.sin(a) + (z - PIN[1]) * np.cos(a) + PIN[1]))     # noqa: E731
    for d in (.0 + .02, L + .02):                                                       # a ram at each end, up the middle
        head = turn(0, z1 - .30) if side else (0, z1 - .30)
        s.box("RAM CRADLE", "chassis", (d - .05, d + .05), (-.30, .30), (-.10, .02), .008)
        ram(s, (d, -.04), (d, head[1]), .062, 3 if side else 1, .34 if side else .88, bend=head[0])
        k = 1 if d < 1 else -1
        s.box("RAM EAR", "body", tuple(sorted((d + k * .062, .099 if k > 0 else L - .049 + .036))), (-.07, .07), (z1 - .36, z1 - .24), .006, node="tip")
    if side:
        s.m.doors["tip"] = Door((0.0, side * PIN[0], PIN[1]), "x", -tilt(v) * side)
    else:
        s.m.doors["tip"] = Door((0.0, PIN[0], PIN[1]), "x", -tilt(v))
    far = [plate("w", "body", section(v)[::-1], FRONT, s.x(L - .05), s.x(.10), node="tip")]
    return s.finish([(0, L, .45, 0, SUB)], {"tip": 1.0} if side else {}, far)


def corners(v):
    """Where the rims are while it is tipped (to the left): (highest, widest)."""
    a = np.radians(-tilt(v))
    pts = [(y - PIN[0], z - PIN[1]) for y, z in ((HALF, FLOOR + high_of(v) + .02), (-HALF, FLOOR + high_of(v) + .02), (HALF, FLOOR + high_of(v) * .5), (FLAT + .03, FLOOR - .05), (-HALF, FLOOR + high_of(v) * .5))]
    return max(y * np.sin(a) + z * np.cos(a) for y, z in pts) + PIN[1], max(y * np.cos(a) - z * np.sin(a) for y, z in pts) + PIN[0]


def high(v):
    if v.pose != "rest":
        return float(corners(v)[0]) + .03
    return FLOOR + high_of(v) * (1.0 if v.cargo == "empty" else 1.12 + .02) + .06


def inside(v):
    """Its inside for loose material (0898): the trough as it is; it empties over its rim, nothing opens."""
    pts, x0, x1 = section(v, .008), -v.length + .058, -.108
    return walled([[(x, y, z) for y, z in pts] for x in (x0, x1)] + [[(x0, *p), (x1, *p), (x1, *q), (x0, *q)] for p, q in zip(pts, pts[1:])], v, (), "tip")


MODULE = Body("side_tipper", "Side tipper", make, weight=.5, length=(3.4, 6.4, .05, 4.8), asks=("bed",), usual=BARE, needs=OVER_THE_REAR, gives=("open", "tips"),
              fields=(Number("height", "Side height", .70, 1.60, .10), Field("pose", "Position", (Option("rest", "Down", 1), Option("left", "Tipped to the left", 0), Option("right", "Tipped to the right", 0))),
                      Number("tilt", "Tipped by", 5, 50, 5, "°"), cargo(*loose("gravel", "rubble", "soil")), FILL), holds=inside,
              says=lambda v: {"height": 1.10, "tilt": 50, "fill": 100}, high=high, width=lambda v: 2.55 if v.pose == "rest" else round(2 * max(HALF, float(corners(v)[1])) + .06, 2), reach=lambda v: .22,
              mass=lambda v: 1.0 + .36 * v.bed, least=lambda v: 4.0, standing=lambda v: v.pose != "rest")
