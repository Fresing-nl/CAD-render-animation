"""An old working van (task 0836e1): the driver sits over the front wheels behind an upright flat face, round lamps in chrome rings,
steel bumpers, quarter windows, a gutter round the roof, hinges you can see.

Sizes of the class (4.84 x 2.02 x 2.15 m, wheelbase 2.50 m): ``tasks/0836/REFERENCES-VANS.md``. The face is our own.
"""
from __future__ import annotations

import numpy as np

from .. import van_body as B
from ..van_body import *  # noqa: F401,F403
from ..van_body import LEVEL, Body, Relief, both2, cutter
from ..van_frame import Roof, Step, Van
from ..van_people._windows import FIELDS
from ._first import First, seam_of, shape

WB = 2.50
R = -WB


def body(sp):
    rel = Relief()
    for z0, z1 in ((1.36, 1.86),):
        for x0, x1 in ((-1.70, -.70), (-2.62, -1.90), (-3.50, -2.78)):
            rel.field(x0, z0, x1, z1, .05, .011, .020)
    rel.line(1.215, high=.012, w=.018, fade=.045, x=(-3.62, .72), soft=.12)
    rel.line(.700, high=.010, w=.018, fade=.045, x=(-3.62, .60), soft=.12)
    rel.ribs((-.62, -.31, 0, .31, .62), -3.40, -.05, 2.05, .03, .012)
    return Body(
        wb=WB, r=.335, tyre=(.185, .1778), track=.865, arch=.40, belt=.98, pull=.3,
        xs=[-3.52, -3.2, -2.4, -1.6, -.8, -.2, .12, .33, .50, .64, .76],
        top=[(-3.68, 2.00), (-3.5, 2.035), (-3.0, 2.06), (-1.5, 2.075), (-.2, 2.07), (.12, 2.045), (.33, 1.985), (.47, 1.875), (.60, 1.690), (.72, 1.505), (.84, 1.330), (.90, 1.255)],
        crown=[(-3.68, .06), (-.2, .075), (.2, .06), (.47, .03), (.84, .012), (.9, .01)],
        bow=[(-.2, 0), (.12, .02), (.33, .04), (.52, .07), (.72, .075), (.9, 0)],
        plan=[(-3.75, .965), (-3.5, 1.000), (-2.8, 1.010), (.2, 1.010), (.5, 1.000), (.7, .985), (.9, .955)],
        section=[(.26, .965), (.40, .986), (.72, 1), (1.0, .998), (1.22, .990), (1.4, .978), (1.75, .948), (1.95, .922), (2.07, .88)],
        front=[(.26, .955), (.36, .995), (.60, 1.020), (.85, 1.020), (1.05, 1.005), (1.20, .975), (1.30, .93)], sweep=(.115, 4.0),
        rear=[(.26, -3.62), (.36, -3.66), (.8, -3.675), (1.3, -3.670), (1.8, -3.640), (2.05, -3.60)], rear_sweep=(.05, 4.5),
        across=(0, .42, .77, .93, 1.0), up=(.22, .5, .76, .91, 1.0), bottom=[(-3.7, .36), (.95, .34)], relief=rel)


WS = rounded([(-.885, 1.335), (0, 1.320), (.885, 1.335), (.830, 1.860), (0, 1.895), (-.830, 1.860)], [.09, 0, .09, .10, 0, .10], 7)
LAMP = circle(.655, .845, .100, 40)
SLOTS = rounded([(-.470, .755), (.470, .755), (.470, .935), (-.470, .935)], .03, 5)
MASK = rounded([(-.800, .715), (.800, .715), (.800, .975), (-.800, .975)], .12, 8)
DOOR = [(.590, .60), (.640, .75), (.655, 1.24), (.545, 1.690), (.440, 1.845), (.300, 1.935), (.10, 1.975), (-.500, 1.985), (-.500, .39), (-.470, .39)]
QUARTER = rounded([(.570, 1.310), (.480, 1.665), (.395, 1.795), (.300, 1.855), (.300, 1.310)], [.03, .1, .08, .02, .02], 5)
WINDOW = rounded([(.262, 1.310), (.262, 1.868), (.10, 1.895), (-.425, 1.900), (-.425, 1.310)], [.02, .02, .2, .06, .06], 5)
TAIL = rounded([(.790, .60), (.915, .60), (.915, 1.02), (.790, 1.02)], .025, 4)


def make(sp, level="near", split=False):
    near = level == "near"
    b = body(sp)
    S, m = B.start(b, level)
    out, r = S.parts, .0030
    B.arches(S, b)
    back, ff = (-4.0, -3.50), (.62, 1.4)
    B.pane(S, "WINDSCREEN", WS, FRONT, .2, 1.3, edge=.022, two=False)
    B.pane(S, "DOOR GLASS", WINDOW, SIDE, .45, 1.3, edge=.014)
    B.pane(S, "QUARTER GLASS", QUARTER, SIDE, .45, 1.3, edge=.014)
    door = B.door_with_arch(b, DOOR, [.05, .1, .04, .1, .12, .1, .2, .06, .02, 0], 35, 174, .055)
    B.side_doors(S, door, rounded([(-1.78, .39), (-.62, .39), (-.62, 1.965), (-1.78, 1.965)], .05, 5), rect(-3.30, 1.235, -1.82, 1.275, .008, 2), rect(-.86, .82, -.68, 1.00, .02, 4), r)
    segs = [("REVERSING LAMP", "reversing", "reverse", "lens_white", .60, .70), ("TAIL LAMP", "tail", "tail", "lens_red", .70, .81),
            ("TAIL STOP", "stop", "stop", "lens_red", .81, .91), ("TAIL INDICATOR", "indicator", "turn_rear", "lens_amber", .91, 1.02)]
    B.tail_lamps(S, m, TAIL, segs, -4.0, -3.54, rim="chrome")
    B.rear_pair(S, rounded([(.003, .50), (.760, .50), (.760, 1.70), (.735, 1.86), (.62, 1.930), (.003, 1.950)], [.01, .05, .1, .06, .08, .01], 5), back,
                rounded([(.13, 1.36), (.63, 1.36), (.615, 1.74), (.13, 1.74)], .07, 6), .018)
    # ---- the face
    S.cut("HEAD LAMP", both2(LAMP, *ff), "gloss", gap=.003, keep=False)
    S.cut("GRILLE", cutter(SLOTS, FRONT, *ff), "gloss", gap=.003, keep=False)
    S.cut("GRILLE PANEL", cutter(MASK, FRONT, *ff), "black", gap=.004, r=.004, depth=.015, lift=.006)
    S.cut("SERVICE FLAP", cutter(rounded([(-.62, 1.035), (.62, 1.035), (.62, 1.205), (-.62, 1.205)], .03, 5), FRONT, *ff), "body", gap=.005, r=r, depth=.014)
    S.rest("BODY", "body", r=r, depth=.024)
    S.open = [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, 1.02), (-1.2, 1.02)]), FRONT, .70, 1.5)()]
    B.tail_lamps_on(out, m, segs)
    if near:
        out += B.inside(S, b, cab_back=-.66, floor=.72, dash=(.40, 1.24, .42), seats=(-.20, [.46, -.30]), wheel=(.33, .46, 1.36, 1.05), roof=1.94, liner=1.70)
    face(S, m, near)
    # ---- fitted on
    for x, s in ((-.355, 1), (-.355, -1), (-.76, -1)):
        out += B.handle(S, x, 1.10, s, "chrome", .15)
    out.append(B.back_handle(S, -.06, 1.06, (.045, .035, .20), "chrome"))
    out += B.hinge(S, [(s * .775, z) for s in (1, -1) for z in (.62, 1.16, 1.66)], "body", (.045, .11, .055))
    for s in (1, -1):
        for x, z in ((.655, .84), (.650, 1.14)):
            P, N = side_line(S, [(x, z)], 3 * s)
            out.append(rbox("HINGE", "body", (.10, .040, .050), P[0] + N[0] * .004, .010, 1))
    for q in tubes_mirror(m, near):
        out.append(q)
    # the gutter: a lip along the roof's edge
    xs = np.concatenate([np.linspace(-3.55, -.2, 9), [.05, .22, .35, .45, .53]])
    G = np.array([(x, b.half(x, B.lerp(x, b.top) - .03) + .004, B.lerp(x, b.top) - .028) for x in xs])
    g = bar("GUTTER", "body", G, [(-.02, -.006), (.012, -.006), (.018, .010), (.013, .010), (.009, .000), (-.02, .000)], np.repeat([[0, 1.0, 0]], len(G), 0))
    out += [g, g.mirrored()]
    # steel bumpers, bent round the corners
    for look, z, zs in ((1, .470, .075), (-1, .420, .065)):
        w = np.array([-.985, -.97, -.90, -.6, 0, .6, .90, .97, .985])
        x0 = 1.085 if look > 0 else -3.735
        P = np.array([(x0 - look * (.30 if k in (0, 8) else .085 if k in (1, 7) else .022 if k in (2, 6) else 0), y, z) for k, y in enumerate(w)])
        n = np.array([(look * (.05 if k in (0, 8) else .6 if k in (1, 7) else 1), np.sign(y) * (1 if k in (0, 8) else .6 if k in (1, 7) else 0), 0) for k, y in enumerate(w)], float)
        n /= np.linalg.norm(n, axis=1)[:, None]
        out.append(bar("FRONT BUMPER" if look > 0 else "REAR BUMPER", "bumper", P, rounded([(-.030, -zs), (0, -zs), (.012, -zs * .5), (.012, zs * .5), (0, zs), (-.030, zs)], .008, 2), n))
        for s in (1, -1):
            out.append(rbox("BUMPER ARM", "chassis", (.14, .05, .08), (x0 - look * .10, s * .5, z), .008, 1))
            out.append(rbox("BUMPER HORN", "black", (.03, .05, .17), (x0 + look * .020, s * .42, z), .014, 2))
    out += number_plate(np.array([1.108, 0, .470]), np.array([1.0, 0, 0])) + B.plate_rear(S, m, .38, .66)
    B.back_things(S, m, (.86, .515), (-.60, .66), None, .10)
    if near:
        out += wiper(S, (.52, 1.300), (.10, 1.385), ((.40, 1.375), (-.16, 1.370))) + wiper(S, (-.20, 1.298), (-.58, 1.390), ((-.30, 1.372), (-.78, 1.410)))
        out.append(tube("AERIAL", "chrome", [(.42, .93, 1.93), (.38, .94, 2.02), (.20, .955, 2.26)], [.008, .004, .002], 6))
        for x in (0, R):
            out += [rbox("MUD FLAP", "black", (.008, .22, .26), (x - b.arch + .015, s * .86, .29), .003, 1) for s in (1, -1)]
        out += [rbox("STEP", "chassis", (.34, .14, .025), (.18 - .68, s * .90, .335), .006, 1) for s in (1, -1)]
    out += B.underside(b, near, 1.01)
    m.steer = ((.33, .46, 1.36), (-np.cos(1.05), 0, np.sin(1.05)))
    m.logo = [(s, -2.10, 1.00, 1.9, .34, None) for s in (1, -1)]
    return B.finish(S, m, b, "steel_old", "rear")


def tubes_mirror(m, near):
    """A flat upright mirror on a bent tube, on each side."""
    M = [p.moved(t=(.585, 1.075, 1.56)) for p in B.mirror_head(.34, .19, .06, "black", near)]
    M.append(tube("MIRROR ARM", "chrome", [(.610, .955, 1.33), (.625, 1.06, 1.345), (.612, 1.165, 1.40), (.605, 1.17, 1.56), (.590, 1.165, 1.74), (.575, 1.06, 1.775), (.545, .925, 1.76)], .0085, 8, spline=4))
    return M + [p.mirrored() for p in M]


def face(S, m, near):
    out = m.parts
    L, lamps = [lamp_well(S, "HEAD LAMP", LAMP, 1, .06, inset=0)], []
    c, _n = B.on_front(S, .655, .845, -.004)
    L += bowl("HEAD LAMP", "dipped.L", c, .088, .07, 1, True)
    main = c + [-.046, 0, .022] if near else c + [.004, 0, 0]                 # both beams behind one glass
    L.append(tagged(rbox("HEAD LAMP", "white_lamp", (.010, .050, .030), main, .003, 1), "main.L", "source" if near else "face"))
    lamps += [round_lamp("dipped.L", "dipped", c, .088), round_lamp("main.L", "main", c, .060)]
    a = np.linspace(0, 2 * np.pi, 40 if near else 14, endpoint=False)
    ring = np.stack([np.full(len(a), c[0] + .004), c[1] + .097 * np.cos(a), c[2] + .097 * np.sin(a)], 1)
    out_n = np.stack([np.zeros(len(a)), np.cos(a), np.sin(a)], 1)
    L.append(bar("HEAD LAMP RIM", "chrome", ring, [(-.010, -.014), (.002, -.014), (.008, -.004), (.007, .006), (-.001, .012), (-.010, .012)], out_n, closed=True))
    P, N = front_line(S, [(.852, .845)])
    p, q = lamp_box("INDICATOR", "turn_front.L", "indicator", (.030, .062, .150), P[0] + [-.002, 0, 0], (1, 0, 0), .010, "lens_amber", function="left")
    L.append(p), lamps.append(q)
    L.append(rbox("INDICATOR RIM", "chrome", (.012, .074, .162), P[0] + [-.010, 0, 0], .006, 1))
    p, q = lamp_box("POSITION LAMP", "position.L", "front_position", (.010, .030, .014), c + [-.012, 0, -.066], (1, 0, 0), .003, "white_lamp")
    L.append(p), lamps.append(q)
    L, lamps = both_sides(L, lamps)
    out += L
    m.lamps += lamps
    out += B.opening(S, SLOTS, "GRILLE", .05, "chrome")
    out += B.slats(S, SLOTS, (.785, .815, .845, .875, .905), "black", .008)
    P, N = front_line(S, [(0, 1.120)])
    out += fr_badge(P[0], N[0], .080, near)


FIRST = First(make, 2.50, -3.76, 2.16, wheel=(-1.82, -2.00), tail=(-2.98, -3.50), above=(1.99, 2.11), back=-.66, door=(-.62, -1.78), sill=(.39, 1.965), pane=(1.34, 1.86), glass=(.13, .63, 1.36, 1.74))
SEAM = seam_of(FIRST, 1.11, 2.03, .72, .76, .87, .80, -.10, .70, (.61, .48), cab=(-.10, 0.0),
               sit=(-.175, (.46, -.30,), .72, (.33, .46, 1.36, 1.05)))
ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew")
# sizes: tasks/0887/REF-vans.md, type 6 (the longest only as a chassis); empty weights are estimates
MODULE = Van("old", "Old working van", lambda v: shape(FIRST, v, SEAM), seam=SEAM, fields=FIELDS, waist=lambda v: .98,
             steps=(Step("l1", 2.500, 4.84, ("low", "high"), (*ALL, "chassis"), 4.80), Step("l2", 2.950, 5.40, ("low", "high"), (*ALL, *BARE), 5.40), Step("l3", 3.650, 6.560, ("low",), BARE, 6.56)),
             roofs={"low": Roof(2.16, .20), "high": Roof(2.58, .10)}, forms={"closed": 5, "crew": 2, "half": 1, "glazed": 2, "chassis": 2, "chassis_crew": 2}, sides=("right", "none"), rears=("glass", "doors"), drives=("rear", "twin", "four"),
             tyre=(.335, .185, .1778), twin=(.335, .185, .1778), track=(.865, .865), rims=("steel_old",), gross={"rear": 2.8, "twin": 4.6, "four": 3.0}, kerb=1.60, usual={"length": "l1", "roof": "low"}, colour="RAL 1015", often=.8,
             about="A working van of the eighties", close=False)
