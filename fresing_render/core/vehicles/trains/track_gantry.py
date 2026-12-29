"""The gantry that runs along the whole train on rails of its own and brings the sleepers forward, a layer at a time (task 0907c): four legs outside the stacks, a frame with claws on chains
that holds the layer, a cab in front with two arms for the rails beside it, its engine on a platform at the back. x = 0 its front, it stands back from there; z = 0 the rails it runs on."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rbox, rect, revolve, rounded, tube
from ..machines import beacon
from ..parts import seat
from ..train_frame import Field, Number, Option, Thing
from ._look import LIMITS, Look, drawn
from ._works import C, KIND_WORDS, PITCH, TRACK_Y, TRACK_Z, YELLOW, beam, box_beam, grating, hazard, kit_model, ladder, ram, railing, roller, say, sign, ties, turned, work_lamp
from .track_wagons import ROW

LONG = 14.4
LEGS = (3.25, 12.15)                # metres behind its front: the middles of the legs
CLAWS = 1.66                        # the underside of the layer it carries; under it a stack of four passes
Y0, Y1 = 1.362, 1.535               # a leg from its inner to its outer side
TOP_ = 2.86


@drawn
def gantry(v):
    s, X = Look(v, LIMITS["gantry"], 0, drop=("BOLT", "HOSE CLIP")), lambda d: -v.back - d
    legs(s, v, X)
    bridge(s, v, X)
    claws(s, v, X)
    cab(s, v, X)
    engine(s, v, X)
    if v.near:
        arms(s, v, X)
        dressing(s, v, X)
    s.boxes += [((LONG - 1.2, 3.0, .45), (X(LONG / 2 + .6), 0, 2.75)), ((1.8, 2.2, 1.3), (X(1.85), 0, 2.3)), ((1.8, 2.2, 1.0), (X(13.5), 0, 2.1))] + [((.6, .18, 2.6), (X(d), k * 1.45, 1.4)) for d in LEGS for k in (1, -1)]
    if v.holds == "layer":
        s.boxes.append(((ROW * PITCH, 2.6, .22), (X(sum(LEGS) / 2), 0, CLAWS + .11)))
    return s.ready()


def legs(s, v, X):
    r = v.pick(.012, .006, 0)
    n = v.pick(26, 14, 6)
    for i, d in enumerate(LEGS):
        x = X(d)
        out = [(x - .52, .30), (x + .52, .30), (x + .46, .46), (x + .29, .62), (x + .29, 2.42), (x + .42, TOP_), (x - .42, TOP_), (x - .29, 2.42), (x - .29, .62), (x - .46, .46)]
        s.both(M.slab("GANTRY LEG", C, rounded(out, [.02, .02, .05, .10, .12, 0, 0, .12, .10, .05], v.pick(4, 2, 1)) if v.near else out, SIDE, Y0, Y1, r, seg=1))
        if not v.near:
            s.box("GANTRY TRUCK", C, (x - .62, x + .62), (Y0, Y1), (.03, .34), 0, 0, both=True)
            continue
        s.both(M.slab("LEG JOINT", C, rect(x - .33, 1.50, x + .33, 1.58, .01, 1), SIDE, Y0 - .004, Y1 + .016, .003, seg=1))
        if v.close:
            for q in (-.27, -.16, -.05, .06, .17, .28):
                s.both(M.bolt((x + q, Y1 + .016, 1.54), (0, 1, 0), .016))
        # the truck: two wheels with flanges in a cheek on each side, one of them driven
        cheek = rounded([(x - .66, .10), (x + .66, .10), (x + .66, .26), (x + .52, .345), (x - .52, .345), (x - .66, .26)], .05, v.pick(4, 2, 1))
        for a, b in ((Y0 - .002, Y0 + .016), (Y1 - .016, Y1 + .002)):
            s.both(M.slab("GANTRY TRUCK", C, cheek, SIDE, a, b, v.pick(.003, 0, 0), seg=1))
        s.both(M.slab("GANTRY TRUCK", C, rect(x - .54, Y0 + .01, x + .54, Y1 - .01, 0), TOP, .30, .345, 0))
        for q in (-.42, .42):
            prof = [(0, -.058), (.178, -.058), (.178, -.044), (.150, -.036), (.150, .036), (.178, .044), (.178, .058), (0, .058)]
            s.both(turned("GANTRY WHEEL", "worn_steel", prof, n).moved(M._turn((0, 1, 0)), (x + q, TRACK_Y, .150)), turned("WHEEL CAP", "castiron", [(0, 0), (.060, 0), (.060, .012), (.045, .022), (0, .022)], v.pick(18, 10, 5)).moved(M._turn((0, 1, 0)), (x + q, Y1 + .002, .150)))
            if v.close:
                s.both(*[M.bolt((x + q + .046 * math.cos(a), Y1 + .012, .150 + .046 * math.sin(a)), (0, 1, 0), .010, washer=False) for a in np.radians((45, 165, 285))])
        q = -1 if i == 0 else 1                                     # its motor lies along the rail, to the middle: beside the wheels it would run into the stacks
        s.both(turned("GANTRY MOTOR", "castiron", [(0, 0), (.095, 0), (.095, .05), (.072, .06), (.072, .27), (.052, .29), (0, .29)], v.pick(20, 10, 5)).moved(M._turn((q, 0, 0)), (x + q * .66, TRACK_Y, .195)))
        for k in (1, -1):                                           # what sweeps the rail, what it bumps with, stripes on its corners
            if k == q:
                continue
            s.both(M.slab("RAIL SWEEPER", YELLOW, rounded([(x + k * .66, .02), (x + k * .70, .02), (x + k * .70, .24), (x + k * .60, .24)], .01, 1), SIDE, TRACK_Y - .05, TRACK_Y + .05, 0), revolve("BUMPER", "rubber", [(0, 0), (.05, 0), (.045, .06), (0, .07)], v.pick(16, 8, 4), "x").moved(np.diag([k * 1.0, 1, 1]), (x + k * .70, TRACK_Y, .17)))
        s.both(hazard((x, Y1 + .0015, .80), (-1, 0, 0), (0, 0, 1), .56, .30))
        s.both(M.slab("LEG HATCH", C, rounded([(x - .15, 1.02), (x + .15, 1.02), (x + .15, 1.36), (x - .15, 1.36)], .03, 3), SIDE, Y1 - .001, Y1 + .006, .002, seg=1))


def bridge(s, v, X):
    """Two long box beams on the legs, beams across, a light roof."""
    a, b = X(2.55), X(LONG)
    z0, z1 = 2.46, TOP_
    r = v.pick(.012, .006, 0)
    s.both(M.slab("GANTRY BEAM", C, rounded([(a, z0 + .10), (a - .5, z0), (X(12.6), z0), (b, z0 + .16), (b, z1), (a, z1)], [.02, .1, .1, .02, .02, .02], v.pick(4, 2, 1)), SIDE, Y0 - .01, Y1 - .02, r, seg=1))
    for d in (2.62, LEGS[0], 5.25, 7.7, 10.15, LEGS[1], 14.3) if v.near else LEGS:
        s.put(box_beam("BRIDGE BEAM", C, (X(d), -Y0, z1 - .13), (X(d), Y0, z1 - .13), .24, .16, .01))
    lid = [(-1.56, z1), (1.56, z1), (1.56, z1 + .05), (1.36, z1 + .13), (-1.36, z1 + .13), (-1.56, z1 + .05)]
    s.put(M.slab("GANTRY ROOF", "panel_grey", rounded(lid, [0, 0, .02, .05, .05, .02], v.pick(4, 2, 1)) if v.near else lid, FRONT, X(LONG) - .02, X(2.45), v.pick(.006, 0, 0), seg=1))
    if v.near:
        for d in np.arange(3.2, LONG, 1.22):                         # seams of its sheets
            s.put(M.slab("ROOF SEAM", "panel_grey", M.grown(rounded(lid, [0, 0, .02, .05, .05, .02], 2), .008), FRONT, X(d) - .02, X(d) + .02, 0))
        if v.close:                                                  # knees where a leg meets the beam; joints in the beam
            for d in LEGS:
                for k in (1, -1):
                    s.both(M.slab("KNEE", C, [(X(d) + k * .29, 2.08), (X(d) + k * .62, z0 + .01), (X(d) + k * .29, z0 + .01)], SIDE, 1.43, 1.45, 0))
            for d in (5.25, 10.15):
                s.both(M.slab("BEAM JOINT", C, rect(X(d) - .10, z0 + .03, X(d) + .10, z1 - .03, .01, 1), SIDE, Y1 - .022, Y1 - .008, .002, seg=1), *[M.bolt((X(d) + q, Y1 - .008, z), (0, 1, 0), .014) for q in (-.06, .06) for z in np.linspace(z0 + .08, z1 - .08, 4)])


def claws(s, v, X):
    """The frame that is let down on the stack: two beams along, claws at both sides that swing in under the sleepers' ends, chains up to four winches."""
    m, half = X(sum(LEGS) / 2), ROW * PITCH / 2 + .04
    z = CLAWS + .54
    r = v.pick(.006, 0, 0)
    s.both(box_beam("CLAW BEAM", C, (m - half, .98, z), (m + half, .98, z), .16, .12))
    for x in np.linspace(m - half + .10, m + half - .10, v.pick(7, 5, 2)):
        s.put(box_beam("CLAW CROSS BEAM", C, (x, -1.26, z), (x, 1.26, z), .12, .10))
    hook = [(1.312, CLAWS - .035), (1.215, CLAWS - .035), (1.215, CLAWS - .004), (1.300, CLAWS + .006), (1.312, CLAWS + .10), (1.270, z - .02), (1.290, z + .06), (1.325, z + .06), (1.345, CLAWS + .12), (1.340, CLAWS - .02)]
    for x in np.linspace(m - half + .16, m + half - .16, v.pick(9, 7, 2)):
        s.both(M.slab("CLAW", YELLOW, hook, FRONT, x - .045, x + .045, r, seg=1))
    s.both(M.slab("CLAW BAR", "worn_steel", rect(m - half, 1.222, m + half, 1.305, 0), TOP, CLAWS - .012, CLAWS - .002, 0), tube("CLAW SHAFT", "worn", [(m - half + .05, 1.305, z + .02), (m + half - .05, 1.305, z + .02)], .022, v.pick(12, 6, 4)))
    if v.near:
        for q in (-1, 1):
            s.both(ram("CLAW RAM", (m + q * 1.4, .72, z + .10), (m + q * 1.4, 1.27, z + .10), .032, .20, way=(0, 0, 1), across=(1, 0, 0)))
    for d in (-2.45, 2.45):                                         # winches under the bridge
        x = m + d
        s.both(turned("WINCH DRUM", "castiron", [(0, -.17), (.15, -.17), (.15, -.15), (.095, -.145), (.095, .145), (.15, .15), (.15, .17), (0, .17)], v.pick(26, 12, 6)).moved(M._turn((0, 1, 0)), (x, .72, 2.60)))
        if v.near:
            s.both(tube("LIFT CHAIN", "greased", [(x + .10, .72, 2.60), (x + .10, .72, z + .10)], .013, v.pick(8, 5, 4)), M.slab("CHAIN LUG", C, rounded([(x + .04, z + .06), (x + .16, z + .06), (x + .13, z + .19), (x + .07, z + .19)], .02, 2), SIDE, .70, .74, 0))
            s.both(M.slab("WINCH CHEEK", C, rounded([(x - .13, 2.50), (x + .13, 2.50), (x + .16, TOP_ - .10), (x - .16, TOP_ - .10)], .03, 2), SIDE, .90, .915, 0), M.slab("WINCH CHEEK", C, rounded([(x - .13, 2.50), (x + .13, 2.50), (x + .16, TOP_ - .10), (x - .16, TOP_ - .10)], .03, 2), SIDE, .525, .540, 0))
            s.put(tube("WINCH SHAFT", "worn", [(x, -.55, 2.60), (x, .55, 2.60)], .026, v.pick(12, 6, 4)), turned("WINCH MOTOR", "castiron", [(0, 0), (.11, 0), (.11, .07), (.085, .08), (.085, .30), (.06, .32), (0, .32)], v.pick(22, 10, 5)).moved(M._turn((0, 1, 0)), (x, .02, 2.60)))
    if v.near:                                                      # two rods keep it from swinging: they slide in the legs
        for k, d in ((1, LEGS[0]), (-1, LEGS[1])):
            s.both(tube("STEADY ROD", "chrome", [(m + k * (half - .05), 1.10, z + .02), (X(d) - k * .28 + k * .02, 1.30, z + .26)], .030, v.pick(12, 6, 4)))
    if v.holds == "layer":
        s.put(ties(v.kind, [(m + (k - (ROW - 1) / 2) * PITCH, CLAWS, 0.0, 0.0) for k in range(ROW)], v.pick("near", "mid", "far")))


def cab(s, v, X):
    """Its driver sits in front, over the wagons, and looks down as well as ahead."""
    a, b, w, z0, z1 = X(.95), X(2.50), 1.02, CLAWS + .02, 2.94
    side = [(b, z0), (a - .32, z0), (a, z0 + .42), (a, z1 - .10), (a - .10, z1), (b, z1)]
    if not v.near:
        s.put(M.slab("GANTRY CAB", C, side, SIDE, -w, w, 0), M.slab("CAB WINDOW", "gloss", rect(-w + .08, z0 + .44, w - .08, z1 - .12, 0), FRONT, a, a + .004, 0))
        s.both(M.slab("CAB WINDOW", "gloss", rect(b + .30, z0 + .45, a - .10, z1 - .14, 0), SIDE, w, w + .004, 0))
        return
    k = v.pick(5, 3, 1)
    win = rounded([(b + .62, z0 + .16), (a - .34, z0 + .10), (a - .08, z0 + .46), (a - .08, z1 - .16), (b + .62, z1 - .16)], .06, k)
    for sg in (1, -1):
        s.put(M.slab("GANTRY CAB SIDE", C, rounded(side, [0, .05, .08, .06, .06, 0], k), SIDE, min(sg * (w - .04), sg * w), max(sg * (w - .04), sg * w), v.pick(.006, 0, 0), seg=1, holes=[win]))
        ps = M.pane_in("CAB WINDOW", win if sg > 0 else [(-x, z) for x, z in win], None)
        s.put([p.moved(np.stack([[sg * 1.0, 0, 0], [0, 0, 1.0], [0, sg * 1.0, 0]], 1), (0, sg * w, 0)) for p in ps])
    t = .035
    # behind him the door, half of glass, and the ladder that folds down from it: in the way of the stacks it stays up
    pane_ = rounded([(-.02, z0 + .55), (.62, z0 + .55), (.62, z1 - .20), (-.02, z1 - .20)], .05, k)
    gap = rounded([(-.12, z0 + .05), (.72, z0 + .05), (.72, z1 - .09), (-.12, z1 - .09)], .05, k)
    back = np.stack([[0, -1.0, 0], [0, 0, 1.0], [-1.0, 0, 0]], 1)
    s.put(M.slab("DOOR GAP", "black", gap, FRONT, b - .0016, b - .0004, 0, holes=[M.grown(gap, -.012)]), [p.moved(back, (b, 0, 0)) for p in M.pane_in("CAB WINDOW", [(-y, z) for y, z in pane_], None)])
    s.put(tube("DOOR GRIP", "stainless", [(b, .04, z0 + .30), (b - .05, .04, z0 + .30), (b - .05, .04, z0 + .50), (b, .04, z0 + .50)], .009, v.pick(8, 5, 4)))
    for q in (-.45, -.85):
        s.put(beam("FOLDING LADDER", YELLOW, (b - .05, q, z0 + .06), (b - .05, q, z1 - .14), "box", .045, .012, up=(1, 0, 0)), beam("FOLDING LADDER", YELLOW, (b - .11, q + .03, z0 + .10), (b - .11, q + .03, z1 - .20), "box", .045, .012, up=(1, 0, 0)))
    s.put(*[beam("LADDER TREAD", "galv", (b - d, -.85 + e, z0 + h), (b - d, -.45 + e, z0 + h), "box", .022, .05) for d, e, h0 in ((.05, 0, .14), (.11, .03, .25)) for h in np.arange(h0, z1 - z0 - .22, .27)])
    s.both(tube("CAB GRIP", YELLOW, [(a - .42, w, z0 + .50), (a - .42, w + .05, z0 + .52), (a - .42, w + .05, z0 + 1.02), (a - .42, w, z0 + 1.04)], .013, v.pick(8, 5, 4)))
    if v.close:                                                     # a wiper, a mirror at each side, the cable that feeds it
        s.put(tube("WIPER", "black", [(a + .012, .10, z1 - .13), (a + .030, .02, z1 - .32), (a + .030, -.16, z1 - .62)], .006, 6), beam("WIPER", "black", (a + .022, -.05, z1 - .28), (a + .022, -.27, z1 - .74), "box", .018, .012, up=(1, 0, 0)))
        s.both(tube("MIRROR ARM", "black", [(a - .06, w, z1 - .30), (a + .10, w + .10, z1 - .30), (a + .10, w + .12, z1 - .42)], .009, 7), rbox("MIRROR", "black", (.03, .15, .24), (a + .10, w + .13, z1 - .50), .012, 2), M.hose([(b + .04, .55, z1 - .01), (b - .02, .55, z1 + .12), (b - .18, .60, z1 + .10), (b - .34, .72, z1 - .10)], .014, ends=False))
    s.put(M.slab("GANTRY CAB BACK", C, rect(-w + .04, z0, w - .04, z1, 0), FRONT, b, b + t, 0, holes=[pane_]), M.slab("GANTRY CAB TOP", C, rect(b, -w + .04, a - .08, w - .04, 0), TOP, z1 - t, z1, 0), M.slab("GANTRY CAB FLOOR", C, rect(b, -w + .04, a - .32, w - .04, 0), TOP, z0, z0 + t, 0))
    # the front: an upright screen and a sloping one down to the floor, in a frame
    up = rounded([(-w + .10, z0 + .50), (w - .10, z0 + .50), (w - .10, z1 - .16), (-w + .10, z1 - .16)], .06, k)
    s.put(M.slab("GANTRY CAB FRONT", C, rect(-w + .04, z0 + .42, w - .04, z1 - .08, 0), FRONT, a - .035, a, 0, holes=[up]))
    s.put([p.moved(np.stack([[0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0]], 1), (a, 0, 0)) for p in M.pane_in("CAB WINDOW", up, None)])
    u = M.unit(.32, 0, .42)
    nrm = np.array([.42, 0, -.32]) / math.hypot(.42, .32)
    at = np.array([a - .16, 0, z0 + .21])
    long = math.hypot(.32, .42)
    low = rounded([(-w + .12, -long / 2 + .07), (w - .12, -long / 2 + .07), (w - .12, long / 2 - .06), (-w + .12, long / 2 - .06)], .05, k)
    R = np.stack([[0, 1.0, 0], u, np.cross([0, 1.0, 0], u)], 1)
    sg = 1.0 if R[:, 2] @ nrm > 0 else -1.0
    R = R if sg > 0 else np.stack([[0, -1.0, 0], u, nrm], 1)
    s.put(M.slab("GANTRY CAB CHIN", C, rect(-w + .04, -long / 2, w - .04, long / 2, 0), M.FLAT, -.035, 0, 0, holes=[low]).moved(R, at), [p.moved(R, at) for p in M.pane_in("CAB WINDOW", low, None)])
    # within: a seat, two boxes with sticks, a pale lining
    s.put([p.moved(np.eye(3) * [1, 1, .92], ((a + b) / 2 - .12, 0, z0 + .06)) for p in seat("SEAT", .50, v.close)], M.slab("CAB LINING", "headliner", rect(-w + .06, z0 + .05, w - .06, z1 - .05, 0), FRONT, b + t, b + t + .01, 0))
    if v.close:
        for y in (.42, -.42):
            s.box("STICK BOX", "interior", ((a + b) / 2 - .10, (a + b) / 2 + .32), (y - .09, y + .09), (z0 + .45, z0 + .60), .02, 2)
            s.put(tube("STICK", "black", [((a + b) / 2 + .20, y, z0 + .60), ((a + b) / 2 + .22, y, z0 + .74)], .012, 8))
        s.box("DESK SCREEN", "gloss", (a - .42, a - .39), (.52, .86), (z0 + .62, z0 + .86), .01, 1)
    # it hangs from the bridge on two brackets; its roof stands forward over the screen
    s.put(M.slab("CAB VISOR", "panel_grey", rounded([(X(2.46), -1.16), (a + .16, -1.16), (a + .16, 1.16), (X(2.46), 1.16)], .10, k), TOP, z1 + .006, z1 + .055, v.pick(.016, 0, 0), seg=v.pick(2, 1, 1), both=False))
    s.both(box_beam("CAB HANGER", C, (X(2.45), .85, 2.72), (X(3.0), .85, 2.72), .20, .10), box_beam("CAB HANGER", C, (X(2.45), .85, 1.86), (X(3.02), 1.40, 1.86), .12, .08))


def arms(s, v, X):
    """Beside the cab an arm on each side: with tongs it takes a rail that lies on the wagons and hands it on."""
    r = v.pick(.006, 0, 0)
    root, elbow, wrist = np.array([X(2.86), 1.24, 1.74]), np.array([X(.66), 1.24, 2.52]), np.array([X(.10), 1.24, 1.97])
    s.both(M.slab("ARM FOOT", C, rounded([(X(2.98), 1.58), (X(2.74), 1.58), (X(2.72), 1.98), (X(2.98), 2.02)], .04, 3), SIDE, 1.15, 1.17, 0), M.slab("ARM FOOT", C, rounded([(X(2.98), 1.58), (X(2.74), 1.58), (X(2.72), 1.98), (X(2.98), 2.02)], .04, 3), SIDE, 1.31, 1.33, 0), box_beam("ARM FOOT", C, (X(3.02), 1.24, 1.70), (X(3.02), 1.42, 1.70), .20, .10), turned("ARM POST", C, [(0, 1.56), (.085, 1.56), (.085, 1.585), (.070, 1.59), (.070, 1.98), (.085, 1.985), (.085, 2.01), (0, 2.01)], v.pick(20, 10, 5)).moved(t=(X(2.93), 1.24, 0)))      # round this post it swings in over the rails
    s.both(box_beam("ARM BOOM", C, root, elbow, .15, .11, .014), box_beam("ARM STICK", C, elbow, wrist, .12, .09, .012), M.pin(root - [0, .10, 0], root + [0, .10, 0], .032), M.pin(elbow - [0, .085, 0], elbow + [0, .085, 0], .028))
    t = (elbow - root) / np.linalg.norm(elbow - root)
    s.both(ram("ARM RAM", (X(2.82), 1.24, 1.97), root + t * 1.25 + np.array([0, 0, .11]), .036, .55), ram("STICK RAM", root + t * 1.40 + np.array([0, 0, .13]), elbow + np.array([.07, 0, .14]), .030, .45))
    s.both(M.slab("STICK EAR", C, rounded([(elbow[0] - .06, elbow[2] + .02), (elbow[0] + .06, elbow[2]), (elbow[0] + .11, elbow[2] + .16), (elbow[0] + .04, elbow[2] + .18)], .02, 2), SIDE, 1.215, 1.265, 0))
    # the tongs
    n = v.pick(14, 8, 4)
    s.both(turned("TONG TURNER", "castiron", [(0, -.17), (.055, -.17), (.055, -.05), (.035, -.03), (.035, .02), (0, .02)], n).moved(t=wrist))
    for k in (1, -1):
        s.both(M.slab("RAIL TONG", "castiron", rounded([(1.24 + k * .02, wrist[2] - .15), (1.24 + k * .08, wrist[2] - .17), (1.24 + k * .095, wrist[2] - .31), (1.24 + k * .035, wrist[2] - .38), (1.24 + k * .03, wrist[2] - .35), (1.24 + k * .06, wrist[2] - .29), (1.24 + k * .04, wrist[2] - .20)], .008, 2), FRONT, wrist[0] - .05, wrist[0] + .05, r, seg=1))
    if v.close:
        s.both(M.hose([root + t * .3 + [0, .07, .05], root + t * 1.2 + [0, .075, .04], elbow + [-.12, .075, -.06], elbow + [.03, .07, .10], elbow * .5 + wrist * .5 + [.09, .05, 0], wrist + [.05, 0, -.06]], .012))


def engine(s, v, X):
    """Its own engine at the back on a platform with railings, one gets there by a ladder on the leg."""
    a, b, z = X(12.50), X(LONG - .04), CLAWS + .02
    if not v.near:
        s.box("ENGINE PLATFORM", C, (b, a), (-1.2, 1.2), (z - .08, z), 0, 0)
        s.box("ENGINE BOX", "panel_grey", (b + .25, a - .15), (-.75, .75), (z, z + .85), 0, 0)
        return
    s.put(grating(v, b, a, -1.30, 1.30, z, frame=C), railing(v, [(a, 1.28, z), (b + .03, 1.28, z), (b + .03, -1.28, z), (X(13.20), -1.28, z)], .80, gap=.95))
    s.both(box_beam("PLATFORM HANGER", C, (b + .10, 1.40, z - .06), (b + .10, 1.40, 2.66), .09, .09, up=(1, 0, 0)), box_beam("PLATFORM BEAM", C, (b, 1.36, z - .06), (a + .12, 1.36, z - .06), .12, .08))
    # the engine under a hood with louvres, its cooler, exhaust through the roof's edge, tank
    x0, x1 = b + .22, a - .22
    s.put(M.slab("ENGINE BOX", "panel_grey", rounded([(-.72, z + .10), (.72, z + .10), (.72, z + .70), (.60, z + .82), (-.60, z + .82), (-.72, z + .70)], .03, v.pick(3, 1, 1)), FRONT, x0, x1, v.pick(.01, 0, 0), seg=1), M.slab("ENGINE SKID", "blackpaint", rect(x0 + .05, -.60, x1 - .05, .60, 0), TOP, z, z + .10, 0))
    for sg in (1, -1):
        for q in (x0 + .10, x0 + .10 + (x1 - x0) / 2):
            w = (x1 - x0) / 2 - .16
            s.put(M.slab("ENGINE GRILLE", "black", rect(q, z + .22, q + w, z + .62, .015, 1), SIDE, min(sg * .72, sg * .7225), max(sg * .72, sg * .7225), 0))
            if v.close:
                s.put(*[M.slab("GRILLE BLADE", "panel_grey", [(sg * .722, h), (sg * .736, h - .014), (sg * .738, h - .011), (sg * .724, h + .005)], FRONT, q, q + w, 0) for h in np.arange(z + .245, z + .61, .038)])
    s.put(tube("EXHAUST", "discrust", [(x0 + .30, .42, z + .80), (x0 + .30, .42, z + .98), (x0 + .12, .62, z + 1.02), (b - .02, .62, z + 1.02)], .038, v.pick(14, 8, 4)), revolve("AIR FILTER", "blackpaint", [(0, 0), (.05, 0), (.05, .04), (.11, .05), (.11, .19), (0, .20)], v.pick(20, 10, 5), "z").moved(t=(x1 - .35, -.35, z + .82)))
    s.box("FUEL TANK", C, (x0 + .1, x1 - .1), (.86, 1.18), (z + .02, z + .42), .04, 2)
    s.put(ladder(v, X(12.86), -1.40, .30, z + .02, .40, rise=.28), *[tube("LADDER GRIP", YELLOW, [(X(d), -1.40, z), (X(d), -1.42, z + .05), (X(d), -1.42, z + .72), (X(d), -1.30, z + .78)], .016, v.pick(8, 5, 4)) for d in (12.65, 13.07)])


def dressing(s, v, X):
    m = kit_model()
    for k, n in ((1, "L"), (-1, "R")):
        work_lamp(m, f"gantry_front.{n}", (X(2.42) + .12, k * 1.22, 2.90), (1, 0, -.6), (.15, .11, .06))
        work_lamp(m, f"gantry_mid_1.{n}", (X(5.0), k * 1.20, 2.60), (0, -k * .25, -1), (.15, .11, .06))
        work_lamp(m, f"gantry_mid_2.{n}", (X(10.4), k * 1.20, 2.60), (0, -k * .25, -1), (.15, .11, .06))
        work_lamp(m, f"gantry_rear.{n}", (X(LONG) - .04, k * 1.05, 2.66), (-1, 0, -.6), (.15, .11, .06))
    beacon(m, (X(3.0), .95, TOP_ + .13), name="beacon_front")
    beacon(m, (X(LONG - .35), -.95, TOP_ + .13), name="beacon_rear")
    s.out += m.parts
    s.lamps += m.lamps
    for sgn in (1, -1):
        o = (0, sgn, 0)
        s.put(say("FRESING", .17, (X(7.7), sgn * (Y1 - .018), 2.66), o, "ink", .18))
        if v.close:
            s.put(sign("warn", .17, (X(LEGS[0]), sgn * (Y1 + .001), 1.80), o), sign("hook", .15, (X(LEGS[1]), sgn * (Y1 + .001), 1.80), o))
            s.put(say("MAX 8 T", .07, (X(4.6), sgn * (Y1 - .018), 2.66), o, "ink"))


MODULES = (
    Thing("track_gantry", "Gantry that brings the sleepers forward", gantry, version=1, where="roof", kinds=("rail_wagon",), room=lambda v: LONG + v.back, high=lambda v: TOP_ + .13, limit="gantry", weight=.05,
          mass=lambda v: 13.0 + (7.0 if v.holds == "layer" and v.kind in ("concrete", "two_block") else 2.0 if v.holds == "layer" else 0.0), usual={"back": .60}, needs=(("track_wagon", "Gantry: it runs only on the wagons of a train that builds track"),),
          fields=(Field("holds", "In its claws", (Option("layer", "A layer of sleepers"), Option("none", "Nothing"))), Field("kind", "Sleepers", tuple(Option(i, t) for i, t in KIND_WORDS)), Number("back", "So far behind the wagon's front", 0.0, 3.0, .05, "m"))),
)
