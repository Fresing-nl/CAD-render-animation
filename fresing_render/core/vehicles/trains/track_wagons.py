"""The wagons behind the machine that lays the track (task 0907c): one that hands the sleepers on, carries the engine and has the places where the clips are pressed on; flat ones with
stacks of sleepers and the long rails lying under them. Along all of them run the two rails the gantries drive on. x = 0 the body's middle, z = 0 the top of the rail."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..machines import beacon
from ..parts import seat
from ..train_frame import Bay, Body, Field, Load, Number, Option, Thing
from ._look import LIMITS, Look, drawn
from ._works import (BELT, C, KIND_WORDS, LAYER, PITCH, TAIL, TONNES, TRACK_Y, TRACK_Z, YELLOW, beam, box_beam, grating, hazard, kit_model, ladder, ram, rail_bar, railing, ribs, roller, say, sign, tie_high,
                     ties, turned, work_lamp)
from .body_wagon import brake, steps
from .gear_goods import along

BED = 1.20                          # the frame's upper edge
STACK = 1.50                        # what the lowest sleepers lie on: over the rails that lie on the wagon
RAILS = .93                         # where those lie, from the middle
ROW = 24                            # sleepers in a layer
W = 1.50
KIND = Field("kind", "Sleepers", tuple(Option(i, t) for i, t in KIND_WORDS))
YES = (Option("yes", "Yes"), Option("no", "No"))


def gantry_rails(s, v, x0, x1, xs, deep=.13, posts=None):
    """Two slender beams with a running strip on top, on brackets at ``xs``; they reach half over the gap to the next wagon."""
    y, z = TRACK_Y, TRACK_Z
    s.both(box_beam("GANTRY RAIL BEAM", C, (x0, y, z - .02 - deep / 2), (x1, y, z - .02 - deep / 2), deep, .076, .008), beam("GANTRY RAIL", "worn_steel", (x0, y, z - .010), (x1, y, z - .010), "box", .020, .058))
    if not v.near:
        return
    for x in xs:
        s.both(M.slab("RAIL BRACKET", C, [(1.02, BED - .30), (1.06, BED - .30), (1.485, z - .02 - deep - .05), (1.485, z - .02 - deep), (1.02, z - .02 - deep)], FRONT, x - .007, x + .007, 0), M.slab("RAIL BRACKET", C, rect(x - .07, 1.36, x + .07, 1.49, 0), TOP, z - .034 - deep, z - .02 - deep, 0))
        s.close(M.bolt((x + .045, 1.372, z - .02 - deep), (0, 0, 1), .014), M.bolt((x - .045, 1.372, z - .02 - deep), (0, 0, 1), .014), both=True)


def frame_line(L, mid, a, b, deep):
    low = [(-L, BED - .30), (L, BED - .30)]
    if b > .3:
        low[1:1] = [(mid - a, BED - .30), (mid - b, BED - deep), (mid + b, BED - deep), (mid + a, BED - .30)]
    return low


@drawn
def flat(v):
    s, L = Look(v, LIMITS["body"], 0, drop=("BOLT",)), v.length / 2
    mid = (v.front_x + v.rear_x) / 2
    a, b = v.low / 2 + .05, max(0.0, v.low / 2 - 1.5)
    line = frame_line(L, mid, a, b, .72)
    under = lambda x: float(np.interp(x, *np.array(line).T))                                                      # noqa: E731
    Y, half = 1.02, v.whole / 2
    s.boxes.append(((2 * L, 2.9, .34), (0, 0, BED - .16)))
    xs = np.linspace(-L + .55, L - .55, max(4, round(2 * L / (1.35 if v.near else 5))))
    if not v.near:
        s.both(M.slab("LONG BEAM", C, [*line, (L, BED), (-L, BED)], SIDE, Y - .06, Y + .06, 0))
        s.box("DECK", "scuffed", (-L, L), (-1.38, 1.38), (BED - .06, BED), 0, 0)
    else:
        r = v.pick(.003, 0, 0)
        s.both(M.slab("LONG BEAM", C, [*line, (L, BED), (-L, BED)], SIDE, Y - .006, Y + .006, 0), along(line, Y, .17, .018, "BEAM FLANGE", C), along([(-L, BED - .009), (L, BED - .009)], Y, .17, .018, "BEAM FLANGE", C))
        ribs(s, "BEAM RIB", C, xs, Y + .006, Y + .080, lambda x: under(x) + .01, BED - .018)
        for x in xs:
            s.put(beam("CROSS BEAM", C, (x, -Y, BED - .12), (x, Y, BED - .12), "I", .20, .10))
        s.put(M.slab("DECK PLATE", "scuffed", rect(-L + .02, -Y - .06, L - .02, Y + .06, 0), TOP, BED - .002, BED + .006, 0))
        if v.close:                                                 # the raised pattern of a tread plate would be invisible under the sleepers: only seams
            for x in np.arange(-L + 1.5, L - .5, 1.5):
                s.put(M.slab("DECK SEAM", "scuffed", rect(x - .004, -Y - .06, x + .004, Y + .06, 0), TOP, BED + .006, BED + .008, 0))
        for px, k in ((v.front_x, 1), (v.rear_x, -1)):
            e = k * L
            s.put(M.slab("END BEAM", C, rect(-1.36, BED - .36, 1.36, BED - .002, .012, 2), FRONT, min(e, e - k * .016), max(e, e - k * .016), r, seg=1), M.slab("END BEAM", C, rect(min(e, e - k * .13), -1.36, max(e, e - k * .13), 1.36, 0), TOP, BED - .36, BED - .345, 0))
            s.put(M.slab("BOLSTER", C, rect(-Y, BED - .27, Y, BED - .02, 0), FRONT, px - .20, px + .20, r, seg=1), revolve("CENTRE PLATE", "greased", [(0, .905), (.18, .905), (.19, BED - .24), (0, BED - .24)], v.pick(28, 14, 6), "z").moved(t=(px, 0, 0)))
            y = -k * 1.32
            s.put(*steps(v, e - k * .42, y, BED - .05, C))
        gap = v.low / 2 - 1.5
        brake(s, v, L, 1.30, Y, BED, mid, gap, under)
    if v.tracks == "yes":
        gantry_rails(s, v, -half + .004, half - .004, xs)
        if v.near:                                                  # the ends that hang over the coupling
            for k in (1, -1):
                s.both(M.slab("RAIL NOSE", C, [(k * L, BED - .30), (k * L, TRACK_Z - .15), (k * (half - .05), TRACK_Z - .15), (k * (half - .05), TRACK_Z - .20)], SIDE, 1.40, 1.415, 0))
    rails(s, v, L, half, xs)
    if v.frames == "yes":
        stack_frames(s, v, L)
    if v.power == "yes":
        power_box(s, v, L)
    if v.near:
        writing(s, v, L, mid, under, Y)
    return s.ready()


def rails(s, v, L, half, xs):
    """The long rails that go into the track later, lying on rollers from wagon to wagon; they end in clamps on the first one."""
    if v.rails == "no":
        return
    front = half - .003 if v.rails == "through" else L - 1.1
    s.both(rail_bar(-half + .003, front, RAILS, BED + .03, v.level))
    if not v.near:
        return
    for x in xs[1:-1:2]:
        s.both(tube("RAIL ROLLER", "worn_steel", [(x, RAILS - .13, BED + .008), (x, RAILS + .13, BED + .008)], .024, v.pick(12, 6, 4)))
        for y in (RAILS - .12, RAILS + .12):
            s.both(M.slab("RAIL GUIDE", C, rounded([(y - .012, BED), (y + .012, BED), (y + .012, BED + .11), (y - .012, BED + .11)], .004, 1), FRONT, x - .05, x + .05, 0))
    if v.rails == "end":                                            # the clamps, and the pair of rollers that sends the next rail forward
        for x in (front - .5, front - 1.7):
            s.both(M.slab("RAIL HOLD", YELLOW, rounded([(RAILS - .16, BED), (RAILS + .16, BED), (RAILS + .16, BED + .06), (RAILS + .07, BED + .24), (RAILS - .07, BED + .24), (RAILS - .16, BED + .06)], .02, 2), FRONT, x - .05, x + .05, v.pick(.004, 0, 0), seg=1), M.bolt((x, RAILS, BED + .24), (0, 0, 1), .024))
        x = L - .55
        for q in (.10, -.10):
            s.both(roller("THREAD ROLLER", (x, RAILS + q, BED + .30), (0, 0, 1), .070, .16, v.pick(20, 12, 6)))
        s.both(roller("THREAD ROLLER", (x + .02, RAILS, BED + .11), (0, 1, 0), .075, .16, v.pick(20, 12, 6)), M.slab("THREAD STAND", C, rect(x - .18, RAILS - .24, x + .18, RAILS + .24, .02, 2), TOP, BED + .006, BED + .036, 0))
        for q in (.21, -.21):
            s.both(M.slab("THREAD STAND", C, rounded([(x - .14, BED), (x + .14, BED), (x + .09, BED + .46), (x - .09, BED + .46)], .03, 2), SIDE, RAILS + q - .010, RAILS + q + .010, 0))
        s.both(M.slab("THREAD STAND", C, rect(x - .08, RAILS - .195, x + .08, RAILS + .195, .01, 1), TOP, BED + .42, BED + .445, 0))


def stack_frames(s, v, L):
    """What keeps the stacks in their place: beams across under them, a frame at each end, posts in the middle."""
    z0, z1 = BED + .006, 2.42
    at = [k * (.21 + .8 + q) for k in (1, -1) for q in (0, 1.95, 3.9, 5.85)]
    for x in at if v.near else at[::2]:
        if abs(x) < L - .2:
            s.put(box_beam("STACK BEAM", C, (x, -1.27, STACK - .055), (x, 1.27, STACK - .055), .11, .12, .008))
            for y in (.70, 1.17, .12) if v.near else ():
                s.both(box_beam("STACK FOOT", C, (x, y, z0), (x, y, STACK - .10), .09, .09, .006, up=(1, 0, 0)))
    for x, lean in ((L - .10, .20), (-L + .10, -.20), (0, 0)):
        for y in (1.12, .40) if v.near else (1.12,):
            s.both(beam("STACK POST", C, (x - lean * .8, y, z0), (x, y, z1) if lean else (x, y, z1), "I", .12, .10, up=(1, 0, 0), plain=not v.near))
        if lean:
            for z in (z1 - .05, 1.98):
                s.put(beam("STACK RAIL", C, (x - lean * .8 * (z1 - z) / (z1 - z0), -1.17, z), (x - lean * .8 * (z1 - z) / (z1 - z0), 1.17, z), "box", .09, .06))
            s.put(hazard((x + (.034 if lean > 0 else -.034), 0, z1 - .05), (0, 1 if lean > 0 else -1, 0), (0, 0, 1), 1.6, .075, stripe=.05) if v.near else [])


def power_box(s, v, L):
    """A generator in a closed box and a rack with cans and tools at the rear end."""
    x = -L + .75
    s.box("POWER BOX", "panel_grey", (x - .42, x + 1.45), (-.70, .70), (BED + .06, 2.30), v.pick(.03, .02, 0), v.pick(3, 1, 0))
    s.box("POWER SKID", C, (x - .46, x + 1.50), (-.62, .62), (BED, BED + .07), .006, 1)
    if not v.near:
        return
    for sgn in (1, -1):
        for a in (-.32, .30, .92):
            s.put(M.slab("POWER DOOR", "panel_grey", rounded([(x + a, 1.42), (x + a + .50, 1.42), (x + a + .50, 2.20), (x + a, 2.20)], .025, 3), SIDE, min(sgn * .70, sgn * .708), max(sgn * .70, sgn * .708), v.pick(.003, 0, 0), seg=1))
            if v.close:
                s.put(*[M.slab("POWER LOUVRE", "black", rect(x + a + .07, z, x + a + .43, z + .018, .006, 1), SIDE, min(sgn * .708, sgn * .710), max(sgn * .708, sgn * .710), 0) for z in np.arange(1.52, 1.86, .042)])
                s.put(M.slab("DOOR LATCH", "blackpaint", rect(x + a + .42, 1.95, x + a + .47, 2.06, .01, 2), SIDE, min(sgn * .708, sgn * .716), max(sgn * .708, sgn * .716), 0))
    s.put(tube("POWER EXHAUST", "discrust", [(x - .15, .35, 2.28), (x - .15, .35, 2.50), (x - .24, .35, 2.58)], .035, v.pick(14, 8, 4)))
    s.put(sign("warn", .20, (x - .421, -.3, 1.85), (-1, 0, 0)))
    for y, m in ((.22, "tap_red"), (.50, "tap_red"), (-.52, "panel_grey")):                        # cans, behind the box
        s.box("CAN", m, (x - .64, x - .49), (y - .13, y + .13), (BED + .01, BED + .46), .03, 2)


def writing(s, v, L, mid, under, Y):
    """The number on a plate on the beam, the mark on the other side of the middle, what it may carry."""
    for sgn in (1, -1):
        o = (0, sgn, 0)
        y0, y1 = sorted((sgn * (Y + .080), sgn * (Y + .086)))
        x = mid - sgn * 1.75
        z = min(BED - .30, under(x) + .26)
        s.put(M.slab("NUMBER PLATE", C, rect(x - .85, z - .13, x + .85, z + .13, .008, 1), SIDE, y0, y1, 0), words.strip("number", .11, 1.62, (x, sgn * (Y + .086), z), o, "auto", name="WAGON NUMBER", lift=.002))
        q = mid + sgn * 1.05
        s.put(M.slab("MARK PLATE", C, rect(q - .30, z - .14, q + .30, z + .14, .008, 1), SIDE, y0, y1, 0))
        s.logo.append((sgn, q, z, .50, .24, Y + .088))
        if v.close:
            for i, t in enumerate(("17.40 M   22.0 T", "MAX 64.0 T", "WORK TRAIN")):
                s.put(say(t, .036, (mid + sgn * 2.05, sgn * (Y + .0075), BED - .20 - .06 * i), o, "marking", .15))


# ------------------------------------------------------------------------------------------------- the wagon the laying machine rests on
@drawn
def feeder(v):
    s, L = Look(v, LIMITS["body"], 0, drop=("BOLT", "HOSE CLIP")), v.length / 2
    f, q = v.front_x, v.rear_x
    a, b = f - 1.95, q + 1.95                                       # between these it goes up over the places where people work
    lo, hi = 1.74, 2.28
    half = L + .62
    s.boxes += [((2 * L, 2.6, .3), (0, 0, BED - .15)), ((a - b, 2.6, .55), ((a + b) / 2, 0, 2.0)), ((4.0, 2.4, 1.45), (q - .35, 0, 1.95))]
    Y0, Y1 = 1.10, 1.28
    neck = [(L, BED - .30), (L, BED), (a + .42, BED), (a - .10, hi), (b + .10, hi), (b - .42, BED), (-L, BED), (-L, BED - .30), (b + .02, BED - .30), (b + .55, lo), (a - .55, lo), (a - .02, BED - .30)]
    soft = rounded(neck, [0, 0, .12, .12, .12, .12, 0, 0, .15, .15, .15, .15], v.pick(6, 3, 1))
    if not v.near:
        s.both(M.slab("NECK BEAM", C, neck, SIDE, Y0, Y1, 0))
        s.box("DECK", "scuffed", (q - 2.0, b - .42), (-1.1, 1.1), (BED - .08, BED), 0, 0)
        s.box("DECK", "scuffed", (a + .42, L), (-1.1, 1.1), (BED - .08, BED), 0, 0)
        s.box("BELT", "rubber", (-1.7, L - .1), (-.8, .8), (BELT - .1, BELT), 0, 0)
        s.box("ENGINE HOUSE", C, (-L + .25, b - .62), (-.88, .88), (BED, 2.68), 0, 0)
        gantry_rails(s, v, -half, L, ())
        return s.ready()
    r = v.pick(.008, .004, 0)
    s.both(M.slab("NECK BEAM", C, soft, SIDE, Y1 - .014, Y1, r, seg=1), M.slab("NECK BEAM", C, soft, SIDE, Y0, Y0 + .012, 0))
    # its edges: plates bent round the neck, above and below
    top = [(-L, BED - .006), *_part(soft, lambda x, z: z > BED - .01 and -L + .01 < x < L - .01), (L, BED - .006)]
    s.both(along(_clean(top), (Y0 + Y1) / 2, Y1 - Y0 + .02, .014, "NECK EDGE", C))
    low = _clean([(-L, BED - .294), *_part(soft, lambda x, z: BED - .31 < z < lo + .01 and not (z > BED - .01 and (x > a + .3 or x < b - .3)) and _under(x, z, neck)), (L, BED - .294)])
    s.both(along(low, (Y0 + Y1) / 2, Y1 - Y0 + .02, .014, "NECK EDGE", C))
    for x in [*np.linspace(b + .6, a - .6, v.pick(6, 5, 2))]:
        s.put(beam("CROSS BEAM", C, (x, -Y0, lo + .12), (x, Y0, lo + .12), "I", .20, .12))
    for x0, x1 in ((a + .45, L - .05), (-L + .05, b - .45)):
        for x in np.arange(x0 + .15, x1, .85):
            s.put(beam("CROSS BEAM", C, (x, -Y0, BED - .15), (x, Y0, BED - .15), "I", .20, .10))
        s.put(M.slab("DECK PLATE", "scuffed", rect(x0, -Y0, x1, Y0, 0), TOP, BED - .010, BED, 0))
    for px in (f, q):
        s.put(M.slab("BOLSTER", C, rect(-Y0, BED - .28, Y0, BED - .02, 0), FRONT, px - .22, px + .22, r, seg=1), revolve("CENTRE PLATE", "greased", [(0, .905), (.18, .905), (.19, BED - .24), (0, BED - .24)], v.pick(28, 14, 6), "z").moved(t=(px, 0, 0)))
    s.put(M.slab("END BEAM", C, rect(-1.36, BED - .36, 1.36, BED - .002, .012, 2), FRONT, -L, -L + .016, r, seg=1))
    # the gantries' rails: on brackets beside the frame, hung from the neck between
    xs = [x for x in np.linspace(-L + .4, L - .3, 13) if x > a + .1 or x < b - .1]
    gantry_rails(s, v, -half + .004, L - .02, (), .15)
    for x in xs:
        s.both(M.slab("RAIL BRACKET", C, [(Y1, BED - .28), (Y1 + .04, BED - .28), (1.485, TRACK_Z - .22), (1.485, TRACK_Z - .17), (Y1, TRACK_Z - .17)], FRONT, x - .007, x + .007, 0))
    for x in np.linspace(b + .75, a - .75, v.pick(4, 3, 2)):
        s.both(M.slab("RAIL HANGER", C, rounded([(Y1 - .02, 2.18), (Y1 + .016, 2.18), (Y1 + .016, 1.42), (1.485, TRACK_Z - .17), (1.485, TRACK_Z - .20), (1.38, TRACK_Z - .20), (Y1 - .02, 1.38)], .01, 1), FRONT, x - .03, x + .03, r, seg=1))
    # stops for the gantries, with a rubber
    s.both(M.slab("GANTRY STOP", YELLOW, rounded([(L - .30, TRACK_Z), (L - .04, TRACK_Z), (L - .04, TRACK_Z + .30), (L - .12, TRACK_Z + .30)], .02, 2), SIDE, TRACK_Y - .04, TRACK_Y + .04, r, seg=1), revolve("STOP RUBBER", "rubber", [(0, 0), (.045, 0), (.04, .06), (0, .06)], v.pick(16, 8, 4), "x").moved(np.diag([-1., 1, 1]), (L - .20, TRACK_Y, TRACK_Z + .17)))
    belt(s, v, L, hi)
    engine_house(s, v, L, b)
    k = -1                                                          # steps at the rear corners
    s.put(*steps(v, k * L - k * .42, 1.30, BED - .05, C))
    s.put(ladder(v, b - .15, 1.40, .35, BED - .06, .40))
    s.put(tube("MAIN PIPE", C, [(-L + .02, .30, BED - .30), (-L + .5, .42, BED - .22), (b - .5, .42, BED - .22), (b + .7, .42, lo + .04), (a - .7, .42, lo + .04), (a + .5, .42, BED - .22), (L - .3, .42, BED - .22)], .020, v.pick(10, 6, 4)))
    lamps(s, v, L, a, b, lo)
    h = np.linspace(b + .75, a - .75, 4)                            # between the hangers of the gantries' rails
    for sgn in (1, -1):
        o = (0, sgn, 0)
        s.put(words.strip("number", .11, 1.6, ((h[0] + h[1]) / 2 if sgn > 0 else (h[2] + h[3]) / 2, sgn * Y1, 2.00), o, "auto", name="WAGON NUMBER", lift=.002))
        s.logo.append((sgn, (h[2] + h[3]) / 2 if sgn > 0 else (h[0] + h[1]) / 2, 2.01, .80, .36, Y1 + .001))
        for e, d in ((a - .30, 1), (b + .30, -1)):
            s.put(hazard((e - d * .30, sgn * (Y1 + .001), 1.86), (-sgn, 0, 0), (0, 0, 1), .34, .20))
        if v.close:
            x = (h[1] + h[2]) / 2
            s.put(sign("warn", .16, (x + sgn * .52, sgn * (Y1 + .001), 2.00), o), say("MIND YOUR HEAD", .050, (x - sgn * .10, sgn * (Y1 + .001), 2.00), o))
    return s.ready()


def _under(x, z, neck):
    """Is a point on the lower one of the two lines of the neck (the inner one of the slope)."""
    (_, _), (_, _), (xa, _), (xt, zt), (xu, _), (xb, _), *_rest = neck
    mid = (xt + xu) / 2
    up = np.interp(abs(x - mid), (abs(xt - mid), abs(xa - mid)), (zt, BED))
    return z < up - .15


def _part(line, ok):
    return sorted(((float(x), float(z)) for x, z in line if ok(x, z)), key=lambda p: p[0])


def _clean(line):
    out = [line[0]]
    for p in line[1:]:
        if math.dist(p, out[-1]) > .012:
            out.append(p)
    return out


def belt(s, v, L, hi):
    """The belt the gantry sets a layer of sleepers on; it hands them to the one of the laying machine."""
    x0, x1 = -1.75, L - .12
    n = v.pick(18, 9, 4)
    for y in (.52, -.52):
        s.box("BELT", "rubber", (x0, x1), (y - .20, y + .20), (BELT - .012, BELT), .004, 1)
        for x in (x0, x1):
            s.put(revolve("BELT DRUM", "rubber", [(0, -.20), (.082, -.20), (.082, .20), (0, .20)], n, "y").moved(t=(x, y, BELT - .082)))
    for y in (.88, -.88, .14, -.14) if v.close else (.88, -.88):
        s.put(beam("BELT FRAME", C, (x0 - .05, y, BELT - .10), (x1 + .05, y, BELT - .10), "U", .15, .055))
    if v.close:
        for x in np.arange(x0 + .3, x1 - .1, .46):
            s.put(tube("BELT ROLLER", "worn", [(x, -.86, BELT - .045), (x, .86, BELT - .045)], .030, 8))
    for x in np.linspace(x0 + .3, x1 - .25, v.pick(6, 5, 2)):
        s.put(beam("BELT CROSS BEAM", C, (x, -1.2, BELT - .20), (x, 1.2, BELT - .20), "box", .05, .08))
    x = x1 - .35                                                    # in front it stands on posts beside the arms that rest there
    for q in (x, x - 1.5):
        s.both(box_beam("BELT POST", C, (q, 1.14, BED), (q, 1.14, BELT - .20), .10, .10, .008, up=(1, 0, 0)))
    s.both(beam("BELT STRUT", C, (x, 1.14, BED + .06), (x - 1.5, 1.14, BELT - .26), "L", .06, .06, up=(1, 0, 0)))
    s.put(turned("BELT MOTOR", "castiron", [(0, 0), (.10, 0), (.10, .05), (.075, .06), (.075, .24), (.05, .26), (0, .26)], n).moved(M._turn((0, 1, 0)), (x0, .90, BELT - .082)))
    if v.on_belt:
        k = int(min(v.on_belt, (x1 - x0 - .3) / PITCH))
        s.put(ties(v.kind, [(x1 - .30 - PITCH * i, BELT, 0.0, 0.0) for i in range(k)], v.pick("near", "far", "far")))


def engine_house(s, v, L, b):
    """The engine that drives it all: a closed house, doors with louvres, the cooler's grille at its end, exhaust and air filter on the roof."""
    x0, x1, w, z0, z1 = -L + .28, b - 2.05, .88, BED + .02, 2.62
    r = v.pick(5, 2, 1)
    open_bay(s, v, x1, b - .50, w, z0, z1)
    s.both(M.slab("WALKWAY", "scuffed", rect(-L + .10, 1.08, b - .50, 1.372, 0), TOP, BED - .004, BED + .008, 0), beam("WALKWAY EDGE", C, (-L + .10, 1.367, BED + .02), (b - .50, 1.367, BED + .02), "box", .06, .008), tube("HOUSE GRIP", YELLOW, [(x0 + .06, w, 2.30), (x0 + .06, w + .07, 2.30), (x1 - .06, w + .07, 2.30), (x1 - .06, w, 2.30)], .016, v.pick(8, 5, 4)))
    s.put(M.slab("ENGINE HOUSE", C, rounded([(-w, z0), (w, z0), (w, z1 - .10), (w - .22, z1), (-w + .22, z1), (-w, z1 - .10)], [0, 0, .04, .05, .05, .04], r), FRONT, x0, x1, v.pick(.012, .006, 0), seg=v.pick(2, 1, 1)))
    s.put(M.slab("HOUSE ROOF", "panel_grey", rounded([(-w + .25, z1 - .004), (w - .25, z1 - .004), (w - .30, z1 + .05), (-w + .30, z1 + .05)], .01, 1), FRONT, x0 + .1, x1 - .1, v.pick(.006, 0, 0), seg=1))
    n = max(2, round((x1 - x0 - .2) / .95))
    step = (x1 - x0 - .16) / n
    for sgn in (1, -1):
        for k in range(n):
            a = x0 + .08 + step * k
            leaf = rounded([(a + .02, z0 + .10), (a + step - .02, z0 + .10), (a + step - .02, z1 - .20), (a + .02, z1 - .20)], .03, r)
            y = sgn * w
            pair = lambda p, q: (min(y + sgn * p, y + sgn * q), max(y + sgn * p, y + sgn * q))                    # noqa: E731
            s.put(M.slab("HOUSE DOOR", C, leaf, SIDE, *pair(-.001, .012), v.pick(.004, 0, 0), seg=1))
            if not v.close:
                if k % 2 == 0:
                    s.put(M.slab("HOUSE GRILLE", "black", rect(a + .12, 1.60, a + step - .12, 2.14, .01, 1), SIDE, *pair(.012, .014), 0))
                continue
            if k % 2 == 0:
                s.put(M.slab("HOUSE GRILLE", "black", rect(a + .12, 1.60, a + step - .12, 2.14, .01, 1), SIDE, *pair(.012, .0135), 0))
                for z in np.arange(1.625, 2.13, .042):
                    s.put(M.slab("GRILLE BLADE", C, [(y + sgn * .013, z), (y + sgn * .030, z - .016), (y + sgn * .032, z - .013), (y + sgn * .015, z + .006)], FRONT, a + .12, a + step - .12, 0))
            s.put(M.slab("DOOR LATCH", "blackpaint", rect(a + step - .12, 1.42, a + step - .07, 1.54, .012, 2), SIDE, *pair(.012, .020), .002, seg=1))
            for z in (1.50, 2.24):
                s.put(M.hinge((a + .03, y + sgn * .012, z), (0, 0, 1), (0, sgn, 0), .09, .009, .03, C))
    g = rounded([(-.68, z0 + .16), (.68, z0 + .16), (.68, z1 - .22), (-.68, z1 - .22)], .05, r)
    s.put(M.slab("COOLER FRAME", "blackpaint", M.grown(g, .03), FRONT, x0 - .022, x0, v.pick(.005, 0, 0), holes=[g], seg=1), M.slab("COOLER", "dark", g, FRONT, x0 - .003, x0 - .001, 0))
    if v.close:
        s.put(*[M.slab("GRILLE BLADE", "blackpaint", rect(-.68, z, .68, z + .008, 0), FRONT, x0 - .018, x0 - .004, 0) for z in np.arange(z0 + .19, z1 - .23, .036)])
    x = x0 + .75
    s.put(revolve("EXHAUST", "discrust", [(0, z1), (.085, z1), (.085, z1 + .15), (.055, z1 + .17), (.055, z1 + .23), (0, z1 + .23)], v.pick(20, 10, 5), "z").moved(t=(x, .42, 0)), M.slab("EXHAUST FLAP", "discrust", rounded([(x - .07, .35), (x + .07, .35), (x + .07, .49), (x - .07, .49)], .06, 3), TOP, z1 + .235, z1 + .243, 0),
          revolve("AIR FILTER", "blackpaint", [(0, z1), (.06, z1), (.06, z1 + .06), (.14, z1 + .07), (.14, z1 + .20), (.12, z1 + .23), (0, z1 + .23)], v.pick(24, 12, 6), "z").moved(t=(x + .8, -.40, 0)))


def open_bay(s, v, x0, x1, w, z0, z1):
    """Before the house, under a roof on posts: the oil tank, the pumps, valves in rows with their pipes, filters."""
    n = v.pick(18, 9, 4)
    s.both(*[box_beam("BAY POST", C, (x, w - .045, z0 - .02), (x, w - .045, z1 - .02), .08, .08, .008, up=(1, 0, 0)) for x in (x1 - .05,)], box_beam("BAY EDGE", C, (x0 - .02, w - .045, z1 - .05), (x1, w - .045, z1 - .05), .10, .08, .008))
    s.put(box_beam("BAY EDGE", C, (x1 - .05, -w + .05, z1 - .05), (x1 - .05, w - .05, z1 - .05), .10, .08, .008), M.slab("BAY ROOF", "panel_grey", rounded([(-w - .02, z1), (w + .02, z1), (w - .20, z1 + .06), (-w + .20, z1 + .06)], .01, 1), FRONT, x0 + .02, x1 + .05, v.pick(.006, 0, 0), seg=1))
    m = (x0 + x1) / 2
    s.box("OIL TANK", "panel_grey", (m - .10, x1 - .16), (-.70, .70), (z0 + .26, 2.14), .05, v.pick(4, 2, 0))
    s.put(*[M.slab("TANK FOOT", C, rect(x - .04, z0 - .02, x + .04, z0 + .28, 0), SIDE, -.60, .60, 0) for x in (m, x1 - .28)])
    for sg in (1, -1):
        s.put(turned("PUMP MOTOR", "castiron", [(0, 0), (.13, 0), (.13, .04), (.115, .05), (.115, .34), (.08, .36), (.08, .46), (.06, .48), (.06, .60), (0, .60)], n).moved(M._turn((1, 0, 0)), (x0 + .04, sg * .52, z0 + .24)), M.slab("PUMP FOOT", C, rect(x0 + .06, sg * .52 - .12, x0 + .40, sg * .52 + .12, .01, 1), TOP, z0 - .01, z0 + .12, 0))
        s.box("VALVE BLOCK", "castiron", (x0 + .06, m - .22), sorted((sg * .60, sg * .74)), (1.86, 2.02), .008, 1)
        if v.close:
            for k in range(4):
                x = x0 + .10 + .088 * k
                s.box("VALVE", "greypaint" if k % 2 else "tap_red", (x, x + .060), sorted((sg * .74, sg * .83)), (1.89, 1.985), .006, 1)
                s.put(M.hose([(x + .03, sg * .67, 1.855), (x + .03, sg * .69, 1.72), (x + .05 + .02 * k, sg * .62, 1.60), (x + .02, sg * .55, z0 + .42 + .03 * k)], .013, ends=False))
            s.put(M.slab("SIGHT GLASS", "gloss", rect(m + .06, 1.72, m + .10, 2.00, .015, 2), SIDE, min(sg * .70, sg * .712), max(sg * .70, sg * .712), 0), revolve("OIL FILTER", "tap_red" if sg > 0 else "greypaint", [(0, 1.62), (.055, 1.62), (.055, 1.84), (.035, 1.86), (0, 1.86)], 18, "z").moved(t=(m + .30, sg * .765, 0)), sign("warn", .13, (x1 - .32, sg * .702, 1.95), (0, sg, 0)))
    s.put(tube("OIL PIPE", "zinc", [(m - .12, .30, 1.50), (x0 + .55, .34, 1.50), (x0 + .55, .50, z0 + .30)], .030, v.pick(10, 6, 4)), revolve("TANK CAP", "black", [(0, 2.14), (.06, 2.14), (.06, 2.18), (.04, 2.19), (0, 2.19)], n, "z").moved(t=(m + .15, -.30, 0)))


def lamps(s, v, L, a, b, lo):
    m = kit_model()
    for i, x in enumerate((a - .8, (a + b) / 2, b + .8)):
        for k in (1, -1):
            work_lamp(m, f"work_{i + 1}.{'L' if k > 0 else 'R'}", (x, k * .55, lo - .05), (0, k * .15, -1), (.15, .11, .06))
    beacon(m, (b - .9, .66, 2.66))
    s.out += m.parts
    s.lamps += m.lamps


# ------------------------------------------------------------------------------------------------- where the clips go on
@drawn
def clip_place(v):
    """A small carriage on the new rails with a press over each side of both rails, a hopper with clips; behind it two low seats. x = 0 its front."""
    s = Look(v, LIMITS["works"], 0, drop=("BOLT", "HOSE CLIP"))
    n = v.pick(20, 10, 5)
    y = .7535
    s.boxes.append(((1.2, 2.0, .8), (-.9, 0, .6)))
    # ---- the carriage: a frame on four small wheels
    for x in (-.42, -1.42):
        s.both(turned("CARRIAGE WHEEL", "worn_steel", [(0, -.045), (.150, -.045), (.150, -.036), (.125, -.034), (.125, .045), (0, .045)], v.pick(28, 14, 6)).moved(M._turn((0, 1, 0)), (x, y, .125)), M.slab("WHEEL CHEEK", C, rounded([(x - .09, .10), (x + .09, .10), (x + .11, .42), (x - .11, .42)], .03, 3), SIDE, y + .06, y + .08, 0))
        s.put(box_beam("CARRIAGE BEAM", C, (x, -.92, .44), (x, .92, .44), .10, .10))
    s.both(box_beam("CARRIAGE SIDE", C, (-.30, y, .44), (-1.54, y, .44), .12, .12))
    for k in (1, -1):                                               # the press: two feet that swing in from both sides on the rail's foot
        x = -.92
        s.both(M.slab("PRESS ARM", YELLOW, rounded([(y + k * .06, .74), (y + k * .17, .74), (y + k * .22, .40), (y + k * .17, -.06), (y + k * .085, -.115), (y + k * .075, -.075), (y + k * .12, .0), (y + k * .13, .38)], .02, v.pick(3, 1, 1)), FRONT, x - .055, x + .055, v.pick(.005, 0, 0), seg=1), tube("PRESS PIN", "zinc", [(x - .09, y + k * .165, .42), (x + .09, y + k * .165, .42)], .024, n))
        s.both(M.slab("PRESS SHOE", "worn_steel", rect(x - .07, y + k * .10 - .035, x + .07, y + k * .10 + .035, .006, 1), TOP, -.128, -.100, 0))
    s.both(ram("PRESS RAM", (-.92, y - .13, .72), (-.92, y + .13, .72), .038, .10, way=(0, 0, 1), across=(1, 0, 0)), M.slab("PRESS HEAD", C, rounded([(y - .20, .38), (y + .20, .38), (y + .15, .60), (y - .15, .60)], .02, 2), FRONT, -1.04, -.80, v.pick(.006, 0, 0), seg=1),
           ram("CARRIAGE LIFT", (-.60, y, .52), (-.60, y, 1.66), .045, .55, way=(1, 0, 0)), box_beam("HANGER RAIL", C, (-.12, y, 1.715), (-3.02, y, 1.715), .11, .11))      # under the wagon's cross beams: all of it hangs there
    # ---- the hopper with clips and its slide on each side
    # ---- between the rails the hoppers with clips, a slide from each: beside them one sees the rail from the seat
    s.both(M.slab("CLIP HOPPER", C, [(-1.18, .60), (-1.72, .60), (-1.90, 1.12), (-1.18, 1.12)], SIDE, .10, .46, v.pick(.008, 0, 0), seg=1), M.slab("CLIP HOPPER", "black", rect(-1.86, .12, -1.20, .44, 0), TOP, 1.08, 1.124, 0), box_beam("CLIP SLIDE", "scuffed", (-1.24, .36, .72), (-1.06, .66, .50), .05, .16, .008), box_beam("HOPPER FOOT", C, (-1.42, .28, .60), (-1.42, .28, .40), .08, .10, up=(1, 0, 0)), M.slab("WARNING FRAME", C, rect(-1.80, .458, -1.22, .464, 0), TOP, .70, 1.10, 0))
    if v.close:
        rng = np.random.default_rng(3)
        for k in range(26):
            x, q, t = rng.uniform(-1.78, -1.28), rng.uniform(.17, .39), rng.uniform(0, 6.28)
            c, d = math.cos(t), math.sin(t)
            for g in (1, -1):
                s.put(tube("LOOSE CLIP", "castiron", [(x - .05 * c, g * (q - .05 * d), 1.125), (x, g * q, 1.145 + rng.uniform(0, .02)), (x + .05 * c - .03 * d, g * (q + .05 * d + .03 * c), 1.128), (x + .02 * c - .05 * d, g * (q + .02 * d + .05 * c), 1.125)], .0075, 5))
    # ---- two people behind it: a low seat on a hanging frame, a foot rest, levers
    s.both(box_beam("SEAT HANGER", C, (-2.85, 1.02, .30), (-2.85, 1.02, 1.70), .09, .08, up=(1, 0, 0)), box_beam("SEAT HANGER", C, (-2.85, .70, 1.715), (-2.85, 1.06, 1.715), .10, .10), box_beam("SEAT HANGER", C, (-2.86, 1.02, .30), (-2.05, 1.02, .22), .08, .06), box_beam("SEAT HANGER", C, (-2.60, 1.06, .28), (-2.60, .40, .28), .06, .06))
    s.both([p.moved(np.eye(3) * [.95, 1.0, .86], (-2.52, .62, .28)) for p in seat("SEAT", .46, v.near)], grating(v, -2.12, -1.86, .42, .98, .24))
    s.both(tube("HAND LEVER", "black", [(-2.12, .98, .36), (-2.06, .98, .80), (-2.10, .98, .92)], .012, v.pick(8, 5, 4)))
    if v.close:
        s.both(M.hose([(-.92, .52, .77), (-.80, .42, .95), (-.90, .36, 1.45), (-1.0, .60, 1.70)], .012), M.hose([(-.60, .80, .62), (-.45, .86, .95), (-.55, .82, 1.40), (-.70, .80, 1.68)], .012))
        s.both(sign("warn", .13, (-1.52, .4645, .92), (0, 1, 0)))
    if v.near:
        s.both(hazard((-.92, .955, .44), (-1, 0, 0), (0, 0, 1), 1.1, .10, stripe=.05))
    return s.ready()


# ------------------------------------------------------------------------------------------------- what they carry
def count(v) -> int:
    return ROW * int(v.layers)


@drawn
def stack(v):
    """A stack of sleepers, layer on layer with timbers between. x = 0 its middle, z = 0 what it stands on."""
    s, n = Look(v, LIMITS["works"], 0), int(v.layers)
    s.boxes.append(((ROW * PITCH, 2.6, LAYER * n - .06), (0, 0, LAYER * n / 2)))
    xs = [(k - (ROW - 1) / 2) * PITCH for k in range(ROW)]
    high = tie_high(v.kind)
    for i in range(n):
        z = LAYER * i
        if i:
            for y in (.52, -.52):
                s.box("STACK TIMBER", "wood", (-ROW * PITCH / 2 + .02, ROW * PITCH / 2 - .02), (y - .04, y + .04), (LAYER * (i - 1) + min(.2, high), z), 0, 0)
        row = [(x, z, 0.0, 0.0) for x in xs]
        if i == n - 1:                                              # what one looks down on, as well as there are triangles for it
            fine = {"close": min(ROW, int((41000 - 180 * ROW * (n - 1)) / 1700) if v.kind != "concrete" else ROW), "near": ROW, "light": ROW}[v.level]
            s.put(ties(v.kind, row[:fine], v.pick("near", "mid", "far")), ties(v.kind, row[fine:], "mid") if row[fine:] else [])
        elif v.near or i == n - 2:
            s.put(ties(v.kind, row, v.pick("mid", "far", "far")))
        else:
            s.box("SLEEPER", "concrete" if v.kind in ("concrete", "two_block") else "tarwood" if v.kind == "timber" else "rust", (-ROW * PITCH / 2, ROW * PITCH / 2), (-1.3, 1.3), (z, z + .2), 0, 0)
    return s.ready()


ASKS = ("length", "whole", "front_x", "rear_x", "low")
OVER = dict(kinds=("rail_wagon",), weight=.05, width=lambda v: 2.98, floor=lambda v: BED, says=("number", "mark"), gives=("track_wagon",), zone=0)
MODULES = (
    Body("track_flat", "Flat wagon of a track-building train", flat, version=1, asks=ASKS, length=(12.0, 22.0, .01, 17.4), over=2.7, high=lambda v: TRACK_Z, belly=lambda v: BED - .5, waist=lambda v: BED, mass=lambda v: .62 * v.length,
         stand=lambda v: TRACK_Z, roof=lambda v: ((v.length / 2, -v.length / 2),) if v.tracks == "yes" else (), bays=lambda v: (Bay(v.length / 2 - .12, -v.length / 2 + .12, STACK, 2.7, ("sleepers",)),) if v.frames == "yes" else (),
         fields=(Field("tracks", "Rails for the gantries", YES), Field("rails", "Rails lying on it", (Option("through", "From end to end"), Option("end", "They end on it"), Option("no", "None"))), Field("frames", "Frames for stacks of sleepers", YES),
                 Field("power", "Generator box", (Option("no", "No"), Option("yes", "Yes")))), usual={"gear": "goods", "head": "wall", "tail": "wall"}, **{**OVER, "gives": ("track_wagon", "bays")}),
    Body("track_feeder", "Wagon that hands the sleepers on", feeder, version=1, asks=("length", "front_x", "rear_x"), length=(14.0, 18.0, .01, 15.4), over=2.4, high=lambda v: 2.86, belly=lambda v: BED + .1, waist=lambda v: BED, mass=lambda v: 1.5 * v.length,
         stand=lambda v: TRACK_Z, roof=lambda v: ((v.length / 2, -v.length / 2),),
         fields=(KIND, Number("on_belt", "Sleepers on the belt", 0, 28, 1, "")), usual={"gear": "goods", "head": "wall", "tail": "wall", "body_on_belt": 14, "front": "layer_seat", "below": (["clip_place", {}], ["clip_place", {}])}, **OVER),
    Thing("clip_place", "Place where the clips are pressed on", clip_place, version=1, where="below", kinds=("rail_wagon",), room=lambda v: 3.05, high=lambda v: 1.25, limit="works", most=2, weight=.05, mass=1.6),
    Load("sleepers", "Stack of sleepers", stack, version=1, on="sleepers", weight=.05, size=lambda v: (ROW * PITCH + .02, 2.6, LAYER * int(v.layers)), full=lambda v: round(count(v) * TONNES[v.kind], 1), most=40.0, gap=.42, limit="works", usual={"layers": 3},
         fields=(KIND, Number("layers", "Layers", 1, 4, 1, ""))),
)
