"""A large van ten years older and squarer (task 0836e1): upright sides, a short steep bonnet, high upright lamps with round reflectors
on the wings and a huge black bumper.

Sizes of the class (5.41 x 2.05 x 2.52 m, wheelbase 3.45 m): ``tasks/0836/REFERENCES-VANS.md``. The face is our own.
"""
from __future__ import annotations

import numpy as np

from .. import van_body as B
from ..van_body import *  # noqa: F401,F403
from ..van_body import LEVEL, Body, Relief, both2, cutter
from ..van_frame import Roof, Step, Van
from ..van_people._windows import FIELDS
from ._first import First, seam_of, shape

WB = 3.45
R = -WB


def body(sp):
    rel = Relief()
    rel.field(-2.50, 1.42, -1.44, 2.12, .05, .012, .022)
    rel.field(-4.28, 1.42, -2.74, 2.12, .05, .012, .022)
    rel.line(1.34, high=.010, w=.022, fade=.10, x=(-4.45, -.15))
    rel.line(.90, high=-.008, w=.022, fade=.10, x=(-4.45, .35))
    rel.ribs((-.72, -.43, -.14, .14, .43, .72), -4.25, -1.75, 2.42, .035, .012)
    return Body(
        wb=WB, r=.345, tyre=(.225, .2032), track=.90, arch=.425, belt=1.10,
        xs=[-4.32, -3.95, -3.0, -2.2, -1.65, -1.25, -.93, -.66, -.30, 0, .12, .30, .50, .62],
        top=[(-4.45, 2.40), (-4.25, 2.44), (-2.2, 2.465), (-1.65, 2.445), (-1.25, 2.36), (-.93, 2.21), (-.66, 2.02), (-.30, 1.715), (0, 1.465), (.12, 1.385), (.30, 1.335), (.50, 1.265), (.62, 1.21), (.72, 1.13)],
        crown=[(-4.45, .045), (-1.65, .06), (-1.25, .05), (-.9, .035), (-.3, .015), (.12, .005), (.35, .035), (.72, .035)],
        bow=[(-1.65, 0), (-1.25, .03), (-.66, .08), (-.3, .10), (.12, .12), (.5, .12), (.72, 0)],
        plan=[(-4.5, .985), (-4.2, 1.018), (-3.5, 1.025), (-.4, 1.025), (.1, 1.012), (.4, .99), (.7, .95)],
        section=[(.26, .975), (.42, .992), (.75, 1), (1.15, .995), (1.4, .985), (1.8, .960), (2.1, .936), (2.35, .91), (2.46, .875)],
        front=[(.26, .90), (.36, .935), (.60, .935), (.78, .915), (.95, .895), (1.08, .860), (1.18, .80), (1.26, .71)], sweep=(.20, 3.2),
        rear=[(.26, -4.40), (.36, -4.435), (.55, -4.435), (.62, -4.42), (1.2, -4.415), (2.0, -4.40), (2.46, -4.37)], rear_sweep=(.035, 5),
        across=(0, .42, .78, .955, 1.0), up=(.18, .5, .82, .965, 1.0), bottom=[(-4.5, .31), (0, .30), (.95, .27)], relief=rel)


WS = rounded([(-.915, 1.460), (0, 1.425), (.915, 1.460), (.865, 1.92), (.80, 1.985), (0, 2.020), (-.80, 1.985), (-.865, 1.92)], [.05, 0, .05, .04, .06, 0, .06, .04], 6)
LAMP = rounded([(.655, .925), (.93, .905), (1.2, .92), (1.2, 1.30), (.86, 1.235), (.690, 1.165)], [.03, .04, 0, 0, .06, .05], 5)
LAMP_SIDE = rounded([(.385, 1.225), (.44, 1.02), (.60, .905), (1.4, .85), (1.4, 1.5), (.60, 1.27)], [.03, .08, .05, 0, 0, .05], 5)
GRILLE = rounded([(-.545, .905), (.545, .905), (.600, 1.045), (-.600, 1.045)], .025, 5)
MOUTH = rounded([(-.62, .615), (.62, .615), (.62, .745), (-.62, .745)], .03, 5)
LOW = rounded([(-.50, .335), (.50, .335), (.50, .420), (-.50, .420)], .02, 4)
FOG = circle(.785, .445, .062, 30)
DOOR = [(-.060, 1.0), (-.060, 1.420), (-.165, 1.560), (-.655, 1.975), (-.86, 2.105), (-1.280, 2.130), (-1.280, .38), (-.505, .38)]
WINDOW = rounded([(-.115, 1.335), (-.115, 1.420), (-.215, 1.530), (-.67, 1.915), (-.88, 2.035), (-1.215, 2.055), (-1.215, 1.355), (-.52, 1.355), (-.47, 1.325)], [.02, .02, .03, .15, .10, .04, .04, .02, .02], 5)
TAIL = rounded([(.885, .82), (.985, .82), (.985, 1.46), (.885, 1.46)], .02, 4)


def make(sp, level="near", split=False):
    near = level == "near"
    b = body(sp)
    S, m = B.start(b, level)
    out, r = S.parts, .0028
    B.arches(S, b)
    back, ff = (-4.8, -4.24), (.25, 1.4)
    B.pane(S, "WINDSCREEN", WS, FRONT, -.86, .9, edge=.045, two=False)
    B.pane(S, "DOOR GLASS", WINDOW, SIDE, .45, 1.3, edge=.024)
    door = B.door_with_arch(b, DOOR, [0, .03, .04, .2, .12, .05, .04, 0], 97, 172, .07)
    for s in (rect(-1.274, .640, -.53, .755, .012, 2), rect(R + b.arch + .05, .640, -1.286, .755, .012, 2), rect(-4.36, .640, R - b.arch - .04, .755, .012, 2)):
        S.cut("RUB STRIP", both(s, SIDE, .5, 1.3), "black", gap=0, r=.005, depth=.014, lift=.016)
    B.side_doors(S, door, rounded([(-2.60, .38), (-1.292, .38), (-1.292, 2.20), (-2.60, 2.20)], .04, 5), rect(-4.25, 1.255, -2.64, 1.295, .008, 2), rect(-1.52, 1.05, -1.34, 1.24, .02, 4), r)
    # the lamps sit on the back beside the doors: red, amber, white, red from above
    segs = [("REVERSING LAMP", "reversing", "reverse", "lens_white", .82, .97), ("TAIL LAMP", "tail", "tail", "lens_red", .97, 1.13),
            ("TAIL INDICATOR", "indicator", "turn_rear", "lens_amber", 1.13, 1.29), ("TAIL STOP", "stop", "stop", "lens_red", 1.29, 1.46)]
    B.tail_lamps(S, m, TAIL, segs, -4.8, -4.32, rim="black")
    B.rear_pair(S, rounded([(.0025, .56), (.865, .56), (.865, 2.10), (.80, 2.26), (.62, 2.325), (.0025, 2.345)], [.01, .03, .1, .06, .1, .01], 5), back,
                rounded([(.10, 1.45), (.72, 1.45), (.72, 2.06), (.10, 2.06)], .05, 6), .035)
    S.cut("REAR BUMPER", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .76), (.90, .76), (.90, .545), (-.90, .545), (-.90, .76), (-1.2, .76)]), FRONT, -4.8, R - b.arch - .035), "black", gap=.005, r=.008, depth=.025, lift=.014)
    # ---- the face
    S.cut("HEAD LAMP COVER", B.wrap(LAMP, LAMP_SIDE, *ff), "clear", gap=.006, r=.0025, depth=.010, lift=.004)
    S.cut("GRILLE", cutter(GRILLE, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("INTAKE", cutter(MOUTH, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("INTAKE", cutter(LOW, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("FOG LAMP", both2(FOG, *ff), "gloss", gap=.004, keep=False)
    S.cut("FRONT BUMPER", cutter(rounded([(-1.2, .1), (1.2, .1), (1.2, .795), (.93, .795), (.70, .860), (-.70, .860), (-.93, .795), (-1.2, .795)], [0, 0, 0, .05, .05, .05, .05, 0], 5), FRONT, b.arch - .06, 1.5),
          "black", gap=.006, r=.010, depth=.025, lift=.022)
    B.bonnet_cowl(S, .225, .83, 1.115, 1.29, back=(.025, .16), nose=.84, r=r)
    S.rest("BODY", "body", r=r, depth=.024)
    S.open = [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, 1.26), (-1.2, 1.26)]), FRONT, .24, 1.5)()]
    B.tail_lamps_on(out, m, segs)
    if near:
        out += B.inside(S, b, cab_back=-1.40, floor=.60, dash=(-.26, 1.36), seats=(-.98, [.47, -.25, -.64]), wheel=(-.46, .47, 1.33, .80), roof=2.32, liner=1.96)
    face(S, m, near)
    # ---- fitted on
    for x, s in ((-1.145, 1), (-1.145, -1), (-1.43, -1)):
        out += B.handle(S, x, 1.155, s, "black", .20)
    out.append(B.back_handle(S, -.07, 1.16, (.05, .10, .20)))
    out += B.hinge(S, [(s * .895, z) for s in (1, -1) for z in (.70, 1.60, 2.10)], "black", (.05, .10, .06))
    out += B.mirrors(m, (-.27, 1.035, 1.50), (.42, .235, .15), [(-.27, .93, 1.330), (-.28, 1.03, 1.310), (-.27, 1.12, 1.315)], near=near)
    out += B.plate_front(S, .505) + B.plate_rear(S, m, .43, .90)
    B.back_things(S, m, (.68, .45), (0, .45), (0, 2.385))
    if near:
        out += wiper(S, (.62, 1.445), (.16, 1.525), ((.52, 1.515), (-.16, 1.510))) + wiper(S, (-.10, 1.432), (-.54, 1.530), ((-.24, 1.505), (-.84, 1.575)))
        out.append(tube("AERIAL", "black", [(-1.0, .55, 2.27), (-1.04, .55, 2.32), (-1.22, .55, 2.52)], [.012, .005, .003], 6))
        for x in (0, R):
            out += [rbox("MUD FLAP", "black", (.008, .24, .27), (x - b.arch + .015, s * .88, .30), .003, 1) for s in (1, -1)]
    out += B.underside(b, near, 1.025)
    m.steer = ((-.46, .47, 1.33), (-np.cos(.80), 0, np.sin(.80)))
    m.logo = [(s, -2.90, 1.77, 1.9, .52, None) for s in (1, -1)]
    return B.finish(S, m, b, "steel", "front")


def face(S, m, near):
    out = m.parts
    L, lamps = [B.well(S, LAMP, .10, ymax=.93)], []
    B.lamps_round(S, L, lamps, [("dipped.L", "dipped", .775, 1.110, .068, .070, True), ("main.L", "main", .745, .985, .046, .060, True), ("turn_front.L", "indicator", .875, 1.000, .036, .055, False)])
    B.lamp_block(S, L, lamps, "position.L", "front_position", .872, 1.105, (.02, .035, .05), mat="white_lamp", back=.045)
    g, q = B.guide(S, "DAY LIGHT", "drl.L", [(.690, .945), (.76, .932), (.83, .928)], .007, .016)
    L.append(g), lamps.append(q)
    L.append(lamp_well(S, "FOG LAMP", FOG, 1, .05, inset=0))
    B.lamps_round(S, L, lamps, [("fog.L", "front_fog", .785, .445, .050, .026, True)])
    L, lamps = both_sides(L, lamps)
    out += L
    m.lamps += lamps
    out += B.opening(S, GRILLE, "GRILLE", .05, "black") + B.opening(S, MOUTH, "INTAKE", .07, "black") + B.opening(S, LOW, "INTAKE", .06, "black")
    out += B.slats(S, GRILLE, (.942, .977, 1.012), "black", .012) + B.fins(S, GRILLE, np.arange(-.56, .57, .07), "black", .020)
    out += B.slats(S, MOUTH, (.658, .702), "black", .012, name="INTAKE SLAT") + B.fins(S, MOUTH, np.arange(-.56, .57, .08), "black", .018, name="INTAKE SLAT")
    out += B.slats(S, LOW, (.377,), "black", .012, name="INTAKE SLAT")
    P, N = front_line(S, [(0, 1.085)])
    out += fr_badge(P[0], N[0], .080, near)


FIRST = First(make, 3.45, -4.49, 2.53, wheel=(-1.36, -2.94), tail=(-3.94, -4.28), above=(2.13, 2.42), back=-1.40, door=(-1.292, -2.60), sill=(.38, 2.20), pane=(1.44, 2.05), glass=(.10, .72, 1.45, 2.06))
SEAM = seam_of(FIRST, .97, 2.06, .62, .72, .89, .82, -1.45, .74, (.67, .50), cab=(-1.08, .09),
               sit=(-.98, (.47, -.25, -.64,), .60, (-.46, .47, 1.33, .80)))
ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew")
# sizes: tasks/0887/REF-vans.md, type 4; empty weights are estimates
MODULE = Van("large_old", "Large van, ten years older", lambda v: shape(FIRST, v, SEAM), seam=SEAM, fields=FIELDS, waist=lambda v: 1.10,
             steps=(Step("l1", 3.250, 5.245, ("low", "high"), (*ALL, *BARE), 5.30), Step("l2", 3.665, 5.910, ("low", "high", "extra_high"), (*ALL, *BARE), 5.90), Step("l3", 4.325, 6.940, ("high", "extra_high"), (*ALL, *BARE), 6.93), Step("l4", 4.325, 7.345, ("high", "extra_high"), ("closed",))),
             roofs={"low": Roof(2.435, .30), "high": Roof(2.715, .15), "extra_high": Roof(3.050, 0.0)}, forms={"closed": 8, "crew": 2, "half": 1, "glazed": 1, "chassis": 3, "chassis_crew": 1.5}, drives=("rear", "twin", "four"),
             tyre=(.345, .225, .2032), twin=(.350, .195, .2032), track=(.90, .90), rims=("steel", "cover"), gross={"rear": 3.5, "twin": 5.0, "four": 3.5}, kerb=2.00, usual={"length": "l2", "roof": "high", "rear_doors": "glass"}, often=2,
             about="A large van of about 2010, four lengths and three roofs", close=False)
