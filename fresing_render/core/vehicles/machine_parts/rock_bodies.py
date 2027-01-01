"""The rigid dump truck (task 0891f, round 2): two axles, twin tyres behind, the cab beside a deck over the front wheels, a bed with a canopy over the cab.

The outlines are read off the drawing of a 60-tonner (tasks/0891/REF-dumpers.md): metres from the front axle, over the ground. ``k`` = this one's size against it.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid
from . import dumper_forms as D
from ._kit import Arm, Bench, Body, Move, Node, Put, Ram, Rig, Shape
from .bodies import SIZES

RAIL = .60                                                            # half the distance between the frame's long beams
HINGE = (-4.870, 2.470)                                               # what the bed tips about
FOOT, EYE, AT = (-2.765, .840), (-3.107, 2.190), .950                 # the lifting cylinder's pins, and how far from the middle
BEAM = ((2.70, .98), (2.70, 1.30), (1.20, 1.42), (-1.50, 1.46), (-2.70, 1.80), (-4.62, 2.150), (-4.72, 2.52), (-4.80, 2.62), (-4.94, 2.62), (-5.02, 2.50), (-5.06, 1.94), (-4.62, 1.70), (-3.20, 1.30), (-1.50, .95), (1.20, .92))
HOOD = ((.95, 1.56), (2.388, 1.569), (2.402, 1.799), (2.379, 2.559), (2.324, 2.673), (2.121, 2.897), (.95, 2.915))
ACROSS = ((.985, 1.50), (.985, 2.640), (.720, 2.915))                 # the hood from the front: half its width, height


def at(k, pts):
    return np.asarray(pts, float) * k


def soft(P, r, n=6):
    return rounded(P, r, pick(n, 2, 1)) if X.near() else np.asarray(P, float)


def halves(P):
    P = np.asarray(P, float)
    return np.concatenate([P, P[::-1] * [-1, 1]])


def rail(P, k, r=.021, bend=.09):
    """A handrail as painted pipe."""
    return X.pipe([tuple(np.asarray(p, float) * k) for p in P], r * k, bend * k, "blackpaint", "HAND RAIL", False, 5)


@drawn
def truck(v):
    b, k, near = Bench(v), v.tyre_r / 1.084, X.near()
    S = lambda n, m, P, y0, y1, r=.006, seg=1: X.slab(n, m, K._ccw(P), SIDE, *sorted((y0 * k, y1 * k)), pick(r, 0, 0), seg=seg)      # noqa: E731
    # ---- the frame: two long beams that rise to the hinge, pipes and boxes across
    for s in BOTH:
        b.add(S("FRAME BEAM", "greypaint", soft(at(k, BEAM), .03 * k, 3), s * RAIL - .055, s * RAIL + .055))
        if near:
            b.add(*X.flat(X.pin("BED PIN", (HINGE[0] * k, s * RAIL * k, HINGE[1] * k), .125 * k, .050 * k, s, 60, side=(s,))))
            b.add(rbox("CYLINDER FOOT", "greypaint", (.20 * k, .16 * k, .22 * k), (FOOT[0] * k, s * (RAIL + .125) * k, FOOT[1] * k), 0, 0), tube("CYLINDER PIN", "castiron", [(FOOT[0] * k, s * (RAIL + .2) * k, FOOT[1] * k), (FOOT[0] * k, s * (AT + .13) * k, FOOT[1] * k)], .055 * k, pick(18, 8, 4)))
            b.add(tube("SPRING STRUT", "greypaint", [(-4.42 * k, s * .72 * k, 1.35 * k), (-4.20 * k, s * .70 * k, 1.78 * k)], .075 * k, pick(18, 8, 4)))
    for x, z, w, h in ((-1.9, 1.25, .16, .34), (-3.05, 1.52, .22, .30), (-4.85, 1.94, .24, .26)):
        b.add(rbox("FRAME", "greypaint", (w * k, 2 * RAIL * k, h * k), (x * k, 0, z * k), 0, 0))
    b.add(rbox("AXLE SEAT", "castiron", (.50 * k, 1.36 * k, .30 * k), (-v.wheelbase, 0, v.tyre_r + .30 * k), .02 if near else 0, 1))
    # ---- between them the engine and gearbox, only seen as something dark
    b.add(rbox("ENGINE", "dark", (2.75 * k, 1.06 * k, 1.42 * k), (.62 * k, 0, 1.72 * k), 0, 0), rbox("GEARBOX", "dark", (1.3 * k, .80 * k, .62 * k), (-1.35 * k, 0, 1.30 * k), 0, 0))
    b.add(rbox("AXLE SEAT", "castiron", (.46 * k, 1.36 * k, .24 * k), (0, 0, v.tyre_r + .24 * k), 0, 0))
    # ---- the hood: a box with sloped shoulders, its face a deep frame round the grille
    P, Q = at(k, HOOD), halves(at(k, ACROSS))
    skin = prism(cross(soft(P, np.array([0, .02, .05, .12, .10, .10, 0]) * k)), SIDE, -2, 2) ^ prism(cross(soft(Q, np.array([0, .10, .10, .10, .10, 0]) * k)), FRONT, .5 * k, 4 * k)
    gy, gz = .860 * k, (1.665 * k, 2.800 * k)
    hole = prism(cross(soft([(-gy, gz[0]), (gy, gz[0]), (gy, gz[1]), (-gy, gz[1])], .05 * k)), FRONT, 2.28 * k, 3 * k)
    if near:
        b.add(D.piece("HOOD", "body", skin - hole), X.slab("RADIATOR", "dark", [(-gy - .01, gz[0] - .01), (gy + .01, gz[0] - .01), (gy + .01, gz[1] + .01), (-gy - .01, gz[1] + .01)], FRONT, 2.27 * k, 2.285 * k, 0))
        for z in np.linspace(gz[0], gz[1], 5)[1:-1]:
            b.add(rbox("GRILLE", "blackpaint", (.05 * k, 2 * gy + .01, .055 * k), (2.335 * k, 0, z), 0, 0))
        o = [(-gy, gz[0]), (gy, gz[0]), (gy, gz[1]), (-gy, gz[1])]
        i = [(a * .955, gz[0] + (c - gz[0]) * .93 + .035 * (gz[1] - gz[0])) for a, c in o]
        b.add(X.slab("GRILLE", "blackpaint", o, FRONT, 2.31 * k, 2.36 * k, 0, holes=[i]))
        if K.close():
            for y in np.linspace(-gy, gy, 27)[1:-1]:
                b.add(rbox("GRILLE WIRE", "blackpaint", (.008, .009, gz[1] - gz[0]), (2.330 * k, y, sum(gz) / 2), 0, 0))
            for z in np.linspace(gz[0], gz[1], 17)[1:-1]:
                b.add(rbox("GRILLE WIRE", "blackpaint", (.008, 2 * gy, .009), (2.322 * k, 0, z), 0, 0))
    else:
        b.add(solid("HOOD", "body", skin, 30), rbox("RADIATOR", "dark", (.02, 2 * gy, gz[1] - gz[0]), (2.395 * k, 0, sum(gz) / 2), 0, 0))
    # ---- the bumper: a step right across, a dark beam below it, the blocks for its wheels on brackets, a ladder that hangs
    W = [(1.95, -1.50), (2.50, -1.50), (2.985, -1.24), (2.985, 1.24), (2.50, 1.50), (1.95, 1.50)]
    b.add(X.slab("BUMPER", "body", soft(at(k, W), .05 * k, 4), TOP, 1.285 * k, 1.568 * k, pick(.018, .010, 0), seg=pick(3, 1, 1)))
    b.add(X.slab("BUMPER BEAM", "greypaint", at(k, [(1.95, -1.30), (2.46, -1.30), (2.90, -1.06), (2.90, 1.06), (2.46, 1.30), (1.95, 1.30)]), TOP, 1.00 * k, 1.290 * k, pick(.010, 0, 0), seg=1))
    if near:
        b.add(X.slab("STEP TREAD", "blackpaint", at(k, [(2.42, -1.44), (2.50, -1.44), (2.95, -1.20), (2.95, 1.20), (2.50, 1.44), (2.42, 1.44)]), TOP, 1.562 * k, 1.576 * k, 0))
        for s in BOTH:
            y = s * .72 * k
            c = at(k, [(3.015, 1.095), (3.056, .964), (3.148, .969), (3.310, 1.147), (3.310, 1.272), (3.136, 1.442), (3.012, 1.415)])
            b.add(X.slab("WHEEL BLOCK", "body", soft(c, .02 * k, 8), SIDE, y - .15 * k, y + .15 * k, pick(.010, 0, 0), seg=1), S("BLOCK BRACKET", "blackpaint", at(k, [(2.96, 1.05), (3.06, 1.05), (3.06, 1.46), (2.96, 1.46)]), s * .72 - .17, s * .72 + .17, 0),
                  S("BLOCK STRAP", "blackpaint", at(k, [(3.0, 1.23), (3.325, 1.13), (3.325, 1.18), (3.0, 1.28)]), s * .72 - .155, s * .72 + .155, 0))
            yl = s * 1.30
            for u in (2.44, 2.83):
                b.add(S("LADDER", "blackpaint", at(k, [(u - .025, .60), (u + .025, .60), (u + .025, 1.29), (u - .025, 1.29)]), yl - .010, yl + .010, 0))
            b.add(*(rbox("LADDER", "blackpaint", (.40 * k, .09 * k, .035 * k), (2.635 * k, yl * k, z * k), 0, 0) for z in (.62, .92)))
    # ---- stairs on both sides of the hood up to the deck
    n = 4
    x = np.linspace(2.42, 1.60, n + 1)
    z = np.linspace(1.56, 2.50, n + 1)
    P = [(x[0], 1.42)]
    for i in range(n):
        P += [(x[i], z[i + 1]), (x[i + 1], z[i + 1])]
    P = np.array(P + [(1.40, 2.50), (1.40, 2.26), (1.78, 1.42)])
    for s in BOTH:
        b.add(S("STAIRS", "body", at(k, P), s * .97, s * 1.56, .004))
        for i in range(n) if near else ():
            b.add(rbox("STEP TREAD", "blackpaint", ((x[i] - x[i + 1]) * k * .94, .52 * k, .012), ((x[i] + x[i + 1]) / 2 * k, s * 1.265 * k, z[i + 1] * k + .004), 0, 0))
    # ---- the wings: a sheet before each front wheel with the lamps in a dark face, leaning back
    f0, f1 = (1.835, 1.700), (1.985, 2.44)
    for s in BOTH:
        q = "L" if s > 0 else "R"
        P = at(k, [(1.30, 2.44), (1.30, 2.18), (1.42, 1.98), (1.68, 1.700), f0, f1])
        b.add(S("WING", "body", soft(P, np.array([0, .06, .10, .03, .03, 0]) * k, 4), s * 1.56, s * 2.06, .008, 2))
        t = np.array([f1[0] - f0[0], 0, f1[1] - f0[1]])
        t /= np.linalg.norm(t)
        m = np.array([t[2], 0, -t[0]])
        R = np.stack([np.array([0, 1.0, 0]), t, m], 1)
        c = np.array([(f0[0] + f1[0]) / 2, s * 1.84, (f0[1] + f1[1]) / 2]) * k
        h = .74 * k
        b.add(X.slab("LAMP FACE", "blackpaint", soft([(-.17 * k, -h / 2 + .01), (.17 * k, -h / 2 + .01), (.17 * k, h / 2 - .02), (-.17 * k, h / 2 - .02)], .06 * k, 5), K.FLAT, -.02, .022 * k, pick(.008, 0, 0), seg=pick(2, 1, 1)).moved(R, c))
        if near:
            for i, (nm, lamp, kind, mat, more) in enumerate((("TURN LAMP", f"indicator_front.{q}", "indicator", "lens_amber", {"function": "left" if s > 0 else "right"}), ("HEAD LAMP", f"dipped.{q}", "dipped", "lens_white", {}), ("HEAD LAMP", f"main.{q}", "main", "lens_white", {}))):
                D.round_lamp(b, nm, lamp, kind, c + t * (.22 - .19 * i) * k + m * .030 * k, tuple(m), .070 * k, mat, **more)
    # ---- the deck over the wheels, its dark skirt, what stands on it
    P = [(-.84, -2.12), (1.30, -2.12), (1.72, -1.72), (1.72, 1.72), (1.30, 2.12), (-.84, 2.12)]
    b.add(X.slab("DECK", "body", soft(at(k, P), .04 * k, 4), TOP, 2.436 * k, 2.540 * k, pick(.008, 0, 0), seg=1))
    if near:
        b.add(X.slab("DECK PLATE", "blackpaint", at(k, [(-.80, -2.06), (1.28, -2.06), (1.67, -1.69), (1.67, 1.69), (1.28, 2.06), (-.80, 2.06)]), TOP, 2.532 * k, 2.548 * k, 0))
        for s in BOTH:                                                # rubber before and behind the wheels
            b.add(rbox("MUD FLAP", "rubber", (.016, .70 * k, 1.10 * k), (-1.33 * k, s * 1.55 * k, 1.90 * k), 0, 0))
            b.add(rbox("FLAP HOLDER", "greypaint", (.62 * k, .06 * k, .06 * k), (-1.03 * k, s * 1.55 * k, 2.42 * k), 0, 0))
    b.add(rbox("TANK", "body", (.42 * k, .46 * k, .78 * k), (1.10 * k, -1.24 * k, 2.93 * k), .03 * k if near else 0, pick(5, 3, 1)))
    if near:
        b.add(D.turned("TANK CAP", "blackpaint", [(0, 0), (.055, 0), (.055, .05), (0, .05)], pick(18, 8, 4)).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (1.10 * k, -1.24 * k, 3.31 * k)))
        for x_ in (-.45, .40):
            b.add(rbox("FILTER FOOT", "greypaint", (.06 * k, .84 * k, .24 * k), (x_ * k, -1.49 * k, 2.64 * k), 0, 0))
        for y in (-1.70, -1.28):                                      # the air cleaners, lying along
            b.add(tube("AIR CLEANER", "blackpaint", [(-.62 * k, y * k, 2.82 * k), (.62 * k, y * k, 2.82 * k)], .185 * k, pick(28, 12, 6)), *few(tube("AIR CLEANER", "greypaint", [(.60 * k, y * k, 2.82 * k), (.66 * k, y * k, 2.82 * k)], .165 * k, 24)))
        b.add(rbox("BATTERY BOX", "greypaint", (.75 * k, .62 * k, .42 * k), (.10 * k, -.35 * k, 2.75 * k), .015, 1))
        # rails: over the hood before the windscreen's side, round the deck, up the stairs
        r = lambda *P: b.add(*rail(P, k))                             # noqa: E731
        z0, z1, z2 = 2.54, 3.60, 3.09
        r((2.02, -.86, 2.88), (2.02, -.86, 3.78), (2.02, .28, 3.78), (2.02, .28, 2.88)), r((2.02, -.86, 3.34), (2.02, .28, 3.34)), r((2.02, -.28, 2.88), (2.02, -.28, 3.76))
        r((1.66, -1.66, z0), (1.66, -1.66, z1), (1.27, -2.07, z1), (-.78, -2.07, z1), (-.78, -2.07, z0)), r((1.66, -1.66, z2), (1.27, -2.07, z2), (-.78, -2.07, z2))
        for x_ in (1.27, .60, -.10):
            r((x_, -2.07, z0), (x_, -2.07, z1 - .01))
        r((1.66, 1.66, z0), (1.66, 1.66, 3.05), (1.45, 1.92, 3.05), (1.45, 1.92, z0))
        r((1.27, 2.09, z0), (1.27, 2.09, z1), (-.78, 2.09, z1), (-.78, 2.09, z0)), r((1.27, 2.09, z2), (-.78, 2.09, z2)), r((.30, 2.09, z0), (.30, 2.09, z1 - .01))
        for s in BOTH:
            r((2.90, s * 1.16, 1.57), (2.90, s * 1.16, 2.62), (2.52, s * 1.16, 2.62), (2.52, s * 1.16, 1.57)), r((2.90, s * 1.16, 2.10), (2.52, s * 1.16, 2.10))
            r((2.36, s * 1.545, 1.86), (2.36, s * 1.545, 2.50), (1.66, s * 1.545, 3.42), (1.62, s * 1.545, z0))
        # mirrors on arms at both front corners, a round one that looks down over the nose
        for s in BOTH:
            y = s * 2.10
            r((1.27, y, z0), (1.27, y, 3.52)), r((1.27, y, 3.42), (1.42, s * 2.40, 3.42), (1.42, s * 2.40, 2.96), (1.27, y, 2.96))
            b.add(rbox("MIRROR", "blackpaint", (.09 * k, .30 * k, .44 * k), (1.45 * k, s * 2.42 * k, 3.19 * k), .03 * k, pick(5, 1, 1)), rbox("MIRROR GLASS", "mirror", (.008, .25 * k, .38 * k), (1.403 * k, s * 2.42 * k, 3.19 * k), 0, 0))
            r((1.66, s * 1.66, 2.93) if s > 0 else (1.66, s * 1.66, 3.3), (2.02, s * 1.72, 3.28))
            b.add(D.turned("MIRROR", "blackpaint", [(0, -.05), (.10, -.04), (.13, 0), (0, 0)], pick(22, 10, 5)).moved(np.array([[0, -.94, .34], [1.0, 0, 0], [0, .34, .94]]), np.array([2.04, s * 1.72, 3.28]) * k))
        b.add(rbox("AERIAL MAST", "blackpaint", (.06 * k, .06 * k, 1.55 * k), (1.60 * k, -1.62 * k, 3.90 * k - .57 * k), 0, 0), tube("AERIAL", "blackpaint", [(1.60 * k, -1.62 * k, 4.1 * k), (1.60 * k, -1.62 * k, 4.60 * k)], .008, 5))
    else:                                                             # what stands out furthest, for its size from afar
        for s in BOTH:
            b.add(rbox("MIRROR", "blackpaint", (.09 * k, .30 * k, .44 * k), (1.45 * k, s * 2.42 * k, 3.19 * k), 0, 0), rbox("WHEEL BLOCK", "body", (.32 * k, .30 * k, .30 * k), (3.15 * k, s * .72 * k, 1.20 * k), 0, 0))
    # ---- between the axles: batteries on the left, fuel on the right
    for s in BOTH:
        o = [(-2.50, .605), (-1.48, .605), (-1.42, .69), (-1.42, 1.70), (-2.50, 1.70)] if s > 0 else [(-2.50, .70), (-2.42, .605), (-1.52, .605), (-1.42, .74), (-1.42, 1.62), (-1.52, 1.70), (-2.42, 1.70), (-2.50, 1.62)]
        b.add(S("BATTERY BOX" if s > 0 else "FUEL TANK", "greypaint", at(k, o), s * .98, s * 1.80, .015, 2), rbox("TANK BRACKET", "greypaint", (.60 * k, .40 * k, .16 * k), (-1.96 * k, s * .80 * k, 1.20 * k), 0, 0))
        if near and s > 0:
            for a, c in ((-2.44, -1.98), (-1.94, -1.48)):
                b.add(X.slab("BOX DOOR", "blackpaint", soft(at(k, [(a, .74), (c, .74), (c, 1.62), (a, 1.62)]), .03 * k, 3), SIDE, 1.795 * k, 1.812 * k, pick(.004, 0, 0), seg=1), rbox("LATCH", "zinc", (.05, .012, .09), ((c - .07) * k, 1.815 * k, 1.18 * k), 0, 0))
        elif near:
            b.add(tube("FUEL CAP", "zinc", [(-1.70 * k, -1.60 * k, 1.68 * k), (-1.70 * k, -1.60 * k, 1.76 * k)], .06 * k, pick(18, 8, 4)), *(X.slab("TANK STRAP", "blackpaint", at(k, [(a, .64), (a + .06, .64), (a + .06, 1.72), (a, 1.72)]), SIDE, -1.806 * k, -1.79 * k, 0) for a in (-2.24, -1.74)))
    # ---- behind them the gearbox's oil and air bottles, under the engine a plate that keeps stones off
    b.add(S("OIL TANK", "greypaint", soft(at(k, [(-3.06, .74), (-2.98, .665), (-2.49, .665), (-2.49, 1.20), (-3.06, 1.20)]), .04 * k, 3), 1.18, 1.66, .012))
    if near:
        b.add(S("STONE GUARD", "greypaint", at(k, [(1.03, .665), (1.88, .665), (2.10, .84), (2.39, .935), (2.39, 1.02), (1.03, 1.02)]), -.50, .50))
        for y in (-1.38, -1.64):
            b.add(D.turned("AIR BOTTLE", "blackpaint", [(0, 0), (.10, .02), (.12, .06), (.12, .46), (.10, .50), (0, .52)], pick(22, 9, 5), 12).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), np.array([-3.04, y, .92]) * k), rbox("BOTTLE STRAP", "greypaint", (.05 * k, .27 * k, .27 * k), (-2.78 * k, y * k, .92 * k), 0, 0))
        b.add(rbox("BOTTLE STRAP", "greypaint", (.33 * k, .30 * k, .05 * k), (-2.64 * k, -1.51 * k, 1.06 * k), 0, 0))
    # ---- the rear lamps on a bar across behind the frame
    b.add(rbox("REAR LAMP BAR", "greypaint", (.18 * k, 1.60 * k, .20 * k), (-4.99 * k, 0, 1.78 * k), 0, 0))
    if near:
        for s in BOTH:
            for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.02, .10 * k, .10 * k), (-5.085 * k, s * (.44 + .125 * i) * k, 1.78 * k), (-1, 0, 0), .010, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
    b.boxes = [((1.4 * k, 1.96 * k, 1.3 * k), (1.7 * k, 0, 2.2 * k)), ((2.5 * k, 4.2 * k, .1 * k), (.43 * k, 0, 2.49 * k)), ((5.0 * k, 1.3 * k, .5 * k), (-2.5 * k, 0, 1.45 * k)), ((1.0 * k, 3.6 * k, 1.0 * k), (-1.96 * k, 0, 1.18 * k))]
    return b.done()


# ------------------------------------------------------------------------------------------------- its bed
RISE = .2125                                                          # the floor climbs to the back
SIDES = ((-1.690, 2.060), (-7.320, 3.256), (-7.343, 3.313), (-6.873, 3.862), (-6.795, 3.998), (-1.119, 3.998), (-.747, 4.438), (-.450, 4.300), (-.564, 3.960), (-.785, 3.539))
FLOOR = lambda x: 2.060 + RISE * (-1.690 - x)                         # noqa: E731    its sheet's underside
WALL = ((0.0, .0), (1.70, .045), (2.070, .340), (2.070, 3.5))         # across, over that line: a shallow V, the bend up to the side
WIDE = 2.130


def lifted(M, k):
    """What is drawn over the floor's line put on it."""
    return M.transform(np.array([[1, 0, 0, 0], [0, 1, 0, 0], [-RISE, 0, 1, (2.060 - RISE * 1.690) * k]]))


def under(k, d=0.0, low=None):
    P = np.array(WALL)
    if low is not None:
        P = np.array([(0.0, -low), (1.60, -low), *P[1:]])
    P = at(k, P)
    P = np.concatenate([P, P[::-1][:-1] * [-1, 1]]) if low is None else halves(P)
    c = cross(K._ccw(P))
    if d:
        c = c.offset(-d * k, m3.JoinType.Miter, 4.0)
    return lifted(prism(c, FRONT, -9 * k, 3 * k), k)


@drawn
def bed(v):
    """Seen from its hinge: floor and sides, the wall in front, the canopy over the cab; under it long beams and boxes across."""
    b, k, near = Bench(v), v.r, X.near()
    h = -np.array([HINGE[0], 0, HINGE[1]]) * k
    out = []
    S = lambda n, m, P, y0, y1, r=.006, seg=1: X.slab(n, m, K._ccw(at(k, P)), SIDE, *sorted((y0 * k, y1 * k)), pick(r, 0, 0), seg=seg)      # noqa: E731
    t = .035
    side = lambda P: prism(cross(K._ccw(at(k, P))), SIDE, -3 * k, 3 * k)      # noqa: E731
    F = FLOOR
    room = under(k, t) ^ side([(-1.72, F(-1.72) + t), (-1.69, 2.14), (-.835, 3.52), (-.625, 3.95), (-.55, 4.12), (-.55, 6), (-9, 6), (-9, F(-9) + t)])
    skin = under(k) ^ side(SIDES)
    M = skin - room
    out.append(solid("BED", "body", M, 24))
    if near:
        inner = lambda d: under(k, t + d) ^ side([(-1.72 - d, F(-1.72) + t + d), (-1.69 - d, 2.14), (-.835 - d, 3.52), (-.625 - d, 3.95), (-.55 - d, 4.12), (-.55 - d, 6), (-9, 6), (-9, F(-9) + t + d)])      # noqa: E731
        liner = (inner(-.010) - inner(.004)) ^ side([(-1.70, 1.9), (-7.30, 3.1), (-7.28, 3.30), (-6.83, 3.80), (-6.75, 3.90), (-1.1, 3.90), (-.70, 3.90)])
        out.append(solid("BED LINING", "worn", liner, 24))
    # ---- outside: the strong rim, the band that follows the floor, uprights between them
    fit = side(SIDES)
    for s in BOTH:
        def band(P, d, name="BED RIM"):
            q = prism(cross(K._ccw(at(k, P))), SIDE, *sorted((s * 2.06 * k, s * d * k))) ^ fit
            if not q.is_empty():
                out.append(solid(name, "body", q, 24))
        if near:
            band([(-9, 3.64), (-.98, 3.64), (-1.119, 3.998), (-9, 3.998)], WIDE)
        if near:
            band([(-9, F(-9) + .30), (0, F(0) + .30), (0, F(0) + .44), (-9, F(-9) + .44)], WIDE - .025, "BED BAND")
            band([(0, 2.96), (0, 3.22), (-9, 3.22), (-9, F(-9) + .32), ((2.060 - RISE * 1.690 + .32 - 2.96) / RISE, 2.96)], WIDE - .012, "BED BAND")
            for x_, w in ((-1.62, .10), (-4.02, .12), (-6.12, .12)):
                band([(x_ - w / 2, F(x_) + .32), (x_ + w / 2, F(x_) + .32), (x_ + w / 2, 3.7), (x_ - w / 2, 3.7)], WIDE - .020, "BED UPRIGHT")
        if K.close():
            for q in X.badge(f"FR {v.count}", -3.75 * k, -1.85 * k, 3.22 * k, 3.60 * k, s * 2.0705 * k, s, .34 * k):
                q.mat = "blackpaint"
                out.append(q)
            for x_ in (-2.3, -4.35, -5.8):                            # eyes to lift it by
                out.append(X.slab("LIFTING HOLE", "blackpaint", K.circle(x_ * k, 3.80 * k, .055 * k, 24), SIDE, *sorted((s * 2.128 * k, s * 2.1325 * k)), 0))
    # ---- under the floor: boxes across that bend up at their ends, two long beams, the plates at the hinge and the cylinders
    ribs = [-2.10, -3.42, -4.25, -5.42, -6.55, -7.18] if near else []
    shell = under(k, low=.225) - under(k, .004)
    for x_ in ribs:
        w = .13 if x_ > -7 else .09
        up = min(.37, float(np.interp(-x_ + w, (6.873, 7.343), (3.862, 3.313))) - F(x_) - .06)
        P = [(x_ - w, 1.0), (x_ + w, 1.0), (x_ + w, F(x_) + up), (x_ - w, F(x_) + up)]
        out.append(solid("BED BOX", "body", shell ^ prism(cross(K._ccw(at(k, P))), SIDE, -2.055 * k, 2.055 * k), 24))
    for s in BOTH:
        y = s * (RAIL - .135)
        P = [(-1.78, F(-1.78) + .01), (-1.80, 1.86), (-1.874, 1.80), (-3.966, 2.165), (-4.72, 2.315), (-4.80, 2.335), (-4.94, 2.345), (-5.02, 2.375), (-6.068, 2.660), (-6.984, 2.880), (-7.20, 3.05), (-7.22, F(-7.22) + .01)]
        if not near:
            continue
        out.append(S("BED BEAM", "body", P, y - .060, y + .060))
        a = np.linspace(0, 2 * math.pi, pick(20, 9, 5), endpoint=False)
        o = m3.CrossSection.hull_points(np.concatenate([at(k, np.stack([EYE[0] + .10 * np.cos(a), EYE[1] + .10 * np.sin(a)], 1)), at(k, [(EYE[0] - .24, F(EYE[0] - .24) + .02), (EYE[0] + .24, F(EYE[0] + .24) + .02)])])).to_polygons()[0]
        for q in BOTH if near else (0,):
            out.append(X.slab("CYLINDER EAR", "body", K._ccw(o), SIDE, *sorted(((s * AT + q * .165 - .022) * k, (s * AT + q * .165 + .022) * k)), pick(.006, 0, 0), seg=1))
        if near:
            out += X.flat(X.pin("CYLINDER PIN", (EYE[0] * k, s * AT * k, EYE[1] * k), .195 * k, .050 * k, s, -90, side=(s,)))
    # ---- the canopy: a sheet over the cab with an edge all round, ribs under it that come up the wall
    out.append(S("CANOPY", "body", [(-.665, 3.90), (-.44, 4.27), (-.30, 4.38), (1.31, 4.392), (1.31, 4.436), (-.36, 4.424), (-.51, 4.33), (-.735, 3.93)], -2.075, 2.075, 0))
    out.append(S("CANOPY EDGE", "body", [(1.30, 4.192), (1.324, 4.189), (1.342, 4.204), (1.336, 4.436), (1.30, 4.438)], -WIDE, WIDE, 0))
    for s in BOTH:
        out.append(S("CANOPY EDGE", "body", [(1.335, 4.437), (1.335, 4.196), (-.382, 4.141), (-.55, 4.02), (-.785, 3.60), (-1.00, 3.66), (-1.119, 3.998), (-.747, 4.439)], s * 2.070, s * (WIDE + .004), .006))
    for y in ((-1.42, -.48, .48, 1.42) if near else ()):
        out.append(S("CANOPY RIB", "body", [(-.80, 3.52), (-.585, 3.93), (-.40, 4.135), (.10, 4.20), (1.31, 4.24), (1.31, 4.40), (-.30, 4.39), (-.45, 4.28), (-.74, 3.78)], y - .085, y + .085, 0))
    for z_ in (2.62, 3.12) if near else ():                           # and two boxes along the wall
        x_ = -1.69 + (z_ - 2.06) * .905 / 1.479
        out.append(S("WALL BOX", "body", [(x_ - .095, z_ - .11), (x_ + .02, z_ - .13), (x_ + .20, z_ + .06), (x_ + .062, z_ + .15)], -2.0, 2.0, 0))
    b.out += [p.moved(t=h) for p in out]
    b.boxes = [((5.6 * k, 4.2 * k, 1.1 * k), (-4.2 * k + h[0], 0, 3.45 * k + h[2])), ((2.0 * k, 4.2 * k, .2 * k), (.35 * k + h[0], 0, 4.32 * k + h[2])), ((4.0 * k, 3.0 * k, .5 * k), (-3.6 * k + h[0], 0, 2.6 * k + h[2]))]
    return b.done()


def rig(v, base) -> Rig:
    k = v.tyre_r / 1.084
    x, _y, z = v.arm
    p = lambda q, s: (q[0] * k, s * AT * k, q[1] * k)                  # noqa: E731
    rams = [Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, p(FOOT, s)), ("bed", p(EYE, s)), .098 * k) for s, t in ((1, "left"), (-1, "right"))]
    ends = [("bed", (a * k, s * WIDE * k, c * k)) for s in BOTH for a, c in ((1.336, 4.436), (-7.343, 3.313), (-6.8, 3.998), (-7.3, 3.25))]
    return Rig([TIP], [Node("bed", "Bed", base, (x, 0.0, z), "y", lambda q, _at: q["tip"])], [Put("rock_bed", {"r": round(k, 4), "count": int(v.klass) if str(v.klass).isdigit() else 0}, "bed", (x, 0.0, z), "arm")], rams, [], None, ends)


TIP = Move("tip", "Bed tipped", 0.0, 48.0, "°", 1.0)
MODULES = (Body("rock_truck", "Rigid frame, a deck over the front wheels", truck, weight=5, asks=(*SIZES, "n", "lifts", "top", "room")),
           Arm("rock_bed", "Bed with a canopy over the cab", None, asks=("arm", "klass", "tyre_r"), rig=rig, moves=(TIP,), head=""), Shape("rock_bed", "Bed with a canopy", bed, asks=("r", "count")))
