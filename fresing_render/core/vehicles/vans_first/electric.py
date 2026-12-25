"""An electric van (task 0836e1): one line from the nose to the roof, a closed face with a bar of light across it, square lamps low in
dark pockets, a low window line, black edges round the wheels, upright light strips at the back.

Sizes of the class (4.70 x 1.90 x 1.90 m, wheelbase 2.995 m): ``tasks/0836/REFERENCES-VANS.md``. The face is our own.
"""
from __future__ import annotations

import numpy as np

from .. import van_body as B
from ..van_body import *  # noqa: F401,F403
from ..van_body import LEVEL, Body, Relief, both2, cutter
from ..van_frame import Roof, Step, Van
from ..van_people._windows import FIELDS
from ._first import First, seam_of, shape

WB = 2.995
R = -WB


def body(sp):
    rel = Relief()
    rel.line(.985, high=.006, w=.09, fade=.30, x=(-3.85, .25), sharp=False)
    rel.on_top(lambda P: np.where((np.abs(P[:, 1]) > .55) & (P[:, 0] < -1.36), -.008 * smoothstep(-rect_sd(P[:, 0], P[:, 2], -3.62, 1.12, -1.36, 1.60, .12) / .06), 0))
    return Body(
        wb=WB, r=.343, tyre=(.215, .2163), track=.80, arch=.395, belt=.95,
        xs=[-3.70, -3.3, -2.2, -1.45, -1.05, -.75, -.42, -.10, .16, .32, .44],
        top=[(-3.86, 1.755), (-3.6, 1.80), (-3.0, 1.835), (-2.0, 1.845), (-1.35, 1.825), (-1.0, 1.765), (-.75, 1.675), (-.42, 1.495), (-.10, 1.275), (.16, 1.090), (.32, 1.015), (.44, .965), (.58, .90)],
        crown=[(-3.86, .045), (-1.35, .05), (-.75, .035), (.16, .015), (.35, .035), (.58, .04)],
        bow=[(-1.45, 0), (-1.05, .06), (-.75, .11), (-.42, .15), (.16, .19), (.35, .18), (.58, 0)],
        plan=[(-3.9, .895), (-3.6, .932), (-3.0, .9475), (-.4, .9475), (.1, .938), (.35, .915), (.6, .875)],
        section=[(.2, .96), (.36, .985), (.55, 1), (.88, 1), (1.02, .988), (1.3, .944), (1.6, .890), (1.84, .835)],
        front=[(.2, .70), (.32, .765), (.48, .790), (.66, .788), (.80, .765), (.90, .715), (.98, .62)], sweep=(.20, 2.8),
        rear=[(.2, -3.85), (.32, -3.90), (.55, -3.905), (.64, -3.885), (1.2, -3.875), (1.55, -3.845), (1.83, -3.80)], rear_sweep=(.07, 3.6),
        bottom=[(-3.9, .26), (-3.4, .21), (0, .19), (.8, .21)], relief=rel)


WS = rounded([(-.83, 1.140), (0, 1.115), (.83, 1.140), (.745, 1.655), (0, 1.745), (-.745, 1.655)], [.05, 0, .05, .08, 0, .08], 6)
BAR_SIDE = rect(.36, .70, 1.3, 1.0, .02, 4)
POCKET = rounded([(.525, .520), (1.1, .520), (1.1, .705), (.560, .705)], [.03, 0, 0, .03], 5)
POCKET_SIDE = rounded([(.445, .705), (.505, .520), (1.3, .45), (1.3, .75)], [.03, .03, 0, 0], 5)
SLIT = rounded([(-.52, .265), (.52, .265), (.56, .325), (-.56, .325)], .02, 4)
DOOR = [(-.070, .90), (-.070, 1.215), (-.415, 1.452), (-.745, 1.640), (-1.0, 1.735), (-1.300, 1.780), (-1.300, .35), (-.49, .35)]
WINDOW = rounded([(-.125, 1.000), (-.125, 1.175), (-.43, 1.385), (-.75, 1.570), (-1.0, 1.665), (-1.235, 1.702), (-1.235, .985)], [.04, .04, .5, .5, .3, .05, .07], 6)
TAIL = rounded([(.835, .66), (1.2, .66), (1.2, 1.495), (.785, 1.495)], [.02, 0, 0, .02], 4)


def make(sp, level="near", split=False):
    near = level == "near"
    b = body(sp)
    S, m = B.start(b, level)
    out, r = S.parts, .0020
    B.arches(S, b, .055, lift=.007)
    back, ff = (-4.2, -3.66), (.30, 1.3)
    B.pane(S, "WINDSCREEN", WS, FRONT, -.95, .8, edge=.05, two=False)
    B.pane(S, "DOOR GLASS", WINDOW, SIDE, .45, 1.3, edge=.022)
    # black edges along the sill, from wheel to wheel and behind
    for s in (rect(R + b.arch + .058, .10, -b.arch - .058, .345, .0, 1), rect(-4.2, .10, R - b.arch - .058, .345, 0, 1)):
        S.cut("CLADDING", both(s, SIDE, .5, 1.3), "black", gap=.003, r=.004, depth=.014, lift=.005)
    door = B.door_with_arch(b, DOOR, [0, .04, .5, .5, .3, .05, .05, 0], 99, 172, .072)
    B.side_doors(S, door, B.cut_by_arch(b, rounded([(-2.42, .35), (-1.312, .35), (-1.312, 1.775), (-2.42, 1.775)], .06, 5), .065), rect(-3.45, 1.040, -2.45, 1.068, .008, 2), None, r)
    S.cut("CHARGE FLAP", cutter(rounded([(.02, .860), (.22, .860), (.22, 1.000), (.02, 1.000)], .03, 5), SIDE, -1.3, -.45), "body", gap=.004, r=.002, depth=.012)
    segs = [("REVERSING LAMP", "reversing", "reverse", "lens_white", .66, .80), ("TAIL LAMP", "tail", "tail", "lens_red", .80, 1.10),
            ("TAIL INDICATOR", "indicator", "turn_rear", "lens_amber", 1.10, 1.26), ("TAIL STOP", "stop", "stop", "lens_red", 1.26, 1.495)]
    B.tail_lamps(S, m, TAIL, segs, -4.2, -3.765)
    B.rear_pair(S, rounded([(.002, .48), (.805, .48), (.805, .9), (.735, 1.60), (.60, 1.710), (.002, 1.745)], [.01, .05, .2, .08, .08, .01], 5), back, None)
    S.cut("REAR BUMPER", cutter(rounded([(-1.2, .1), (1.2, .1), (1.2, .52), (.84, .52), (.79, .465), (-.79, .465), (-.84, .52), (-1.2, .52)], [0, 0, 0, .03, .03, .03, .03, 0], 4), FRONT, -4.2, R - b.arch - .06),
          "black", gap=.004, r=.004, depth=.018, lift=.004)
    # ---- the face
    bar_cut, bar_side = cutter(rect(-1.2, .792, 1.2, .834, 0, 1), FRONT, *ff), cutter(BAR_SIDE, SIDE, -1.3, 1.3)
    S.cut("LIGHT BAR COVER", lambda off=0.0: bar_cut(off) ^ bar_side(off), "clear", gap=.004, r=.0015, depth=.006)
    S.cut("HEAD LAMP COVER", B.wrap(POCKET, POCKET_SIDE, *ff), "clear", gap=.004, r=.0018, depth=.008)
    S.cut("INTAKE", cutter(SLIT, FRONT, *ff), "gloss", gap=.003, keep=False)
    low = rounded([(-1.2, .1), (1.2, .1), (1.2, .485), (.52, .485), (.47, .400), (-.47, .400), (-.52, .485), (-1.2, .485)], [0, 0, 0, .04, .04, .04, .04, 0], 5)
    S.cut("BUMPER LOWER", cutter(low, FRONT, b.arch + .058, 1.4), "black", gap=.003, r=.004, depth=.014, lift=.005)
    S.cut("FRONT PANEL", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .775), (-1.2, .775)]), FRONT, b.arch - .02, 1.4), "body", gap=.004, r=r, depth=.016)
    B.bonnet_cowl(S, .345, .79, .846, 1.00, wide=.075, back=(.03, .22), nose=.90, r=r, cowl="gloss")
    S.rest("BODY", "body", r=r, depth=.022)
    S.open = [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .96), (-1.2, .96)]), FRONT, .26, 1.5)()]
    B.tail_lamps_on(out, m, segs)
    if near:
        out += B.inside(S, b, cab_back=-1.42, floor=.46, dash=(-.20, 1.03), seats=(-.95, [.41, -.41]), wheel=(-.42, .41, 1.03, .50), roof=1.74, liner=1.58)
    face(S, m, near)
    # ---- fitted on: flush handles, slim mirrors
    for x, s in ((-1.17, 1), (-1.17, -1), (-1.45, -1)):
        P, N = side_line(S, [(x, .905)], 3 * s)
        out.append(dress(S, "DOOR HANDLE", "gloss", P[0] - N[0] * .001, N[0], (.20, .038, .008), .003))
    out.append(B.back_handle(S, -.075, .98, (.012, .10, .035), "gloss"))
    out += B.mirrors(m, (-.27, .975, 1.200), (.150, .235, .115), [(-.245, .89, 1.115), (-.260, .96, 1.122), (-.265, 1.05, 1.140)], paint="body", near=near)
    out += B.plate_front(S, .545) + B.plate_rear(S, m, .39, .82)
    B.back_things(S, m, (.62, .385), (0, .385), (0, 1.785))
    if near:
        P, N = back_line(S, [(-.42, .80)])
        out += fr_badge(P[0], N[0], .075, near)
        out += wiper(S, (.62, 1.125), (.10, 1.175), ((.48, 1.160), (-.24, 1.155))) + wiper(S, (-.16, 1.112), (-.62, 1.190), ((-.34, 1.155), (-.78, 1.235)))
        roof = S.on((-3.30, 0, 4.0), (0, 0, -1.0))[0][2]
        out.append(rbox("AERIAL", "gloss", (.15, .05, .06), (-3.30, 0, roof + .012), .02, 3))
    out += B.underside(b, near, .9475, tank=False)
    if near:
        out.append(rbox("BATTERY", "chassis", (1.95, 1.30, .13), (-1.50, 0, .235), .02, 1))
    m.steer = ((-.42, .41, 1.03), (-np.cos(.50), 0, np.sin(.50)))
    m.logo = [(s, -2.45, 1.36, 1.5, .42, None) for s in (1, -1)]
    return B.finish(S, m, b, "aero", "front")


def face(S, m, near):
    out = m.parts
    L, lamps = [B.well(S, POCKET, .07, ymax=.90)], []
    for nm, kind, y, z in (("main.L", "main", .610, .605), ("dipped.L", "dipped", .705, .605)):
        c, _n = B.on_front(S, y, z, .030)
        L += B.led("HEAD LAMP", nm, c, .070, .105, .05, r=.012)
        lamps.append(Lamp(nm, kind, tuple(c), (1.0, 0.0, 0.0), .070, .105, round=False))
    B.lamp_block(S, L, lamps, "turn_front.L", "indicator", .795, .607, (.016, .035, .105), mat="lens_amber", back=.028)
    g, q = B.guide(S, "DAY LIGHT", "drl.L", [(.306, .813), (.42, .813), (.50, .813), (.58, .813), (.70, .813), (.775, .813), (.825, .813)], .0095, .010)
    L.append(g), lamps.append(q)
    g, q = B.guide(S, "POSITION LAMP", "position.L", [(.575, .532), (.68, .532), (.78, .532)], .004, .014, kind="front_position")
    L.append(g), lamps.append(q)
    L.append(lamp_well(S, "LIGHT BAR", rect(0, .792, .87, .834, 0, 1), 1, .028, "gloss", inset=0, back=.99))
    L, lamps = both_sides(L, lamps)
    out += L
    out.append(light_bar(S, "LIGHT BAR", [(y, .813) for y in np.linspace(-.296, .296, 9 if near else 3)], .0095, .010))       # the middle only guides: two lamps stand 600 mm apart (R48)
    m.lamps += lamps
    out += B.opening(S, SLIT, "INTAKE", .06, "gloss") + B.slats(S, SLIT, (.283, .307), "black", .010, name="INTAKE SLAT")
    P, N = front_line(S, [(0, .715)])
    out += fr_badge(P[0], N[0], .085, near)
    if near:
        out += B.sensors(S, [(y, .44) for y in (-.62, .62)], "gloss")


FIRST = First(make, 2.995, -3.92, 1.91, wheel=(-2.30, -2.54), tail=(-3.45, -3.70), above=(1.78, 1.88), back=-1.42, door=(-1.312, -2.42), sill=(.35, 1.775), pane=(1.02, 1.66), glass=(.08, .62, 1.12, 1.58))
SEAM = seam_of(FIRST, .80, 1.90, .62, .64, .82, .74, -1.40, .60, (.61, .50), .44, .07,
               sit=(-.88, (.41, -.41,), .46, (-.42, .41, 1.03, .50)))
# sizes: tasks/0887/REF-vans.md, type 5; empty weights are estimates
MODULE = Van("electric", "Electric van", lambda v: shape(FIRST, v, SEAM), seam=SEAM, fields=FIELDS, waist=lambda v: .95,
             steps=(Step("l1", 2.989, 4.712), Step("l2", 3.238, 4.962)), roofs={"low": Roof(1.940, .10)}, forms={"closed": 7, "crew": 1, "glazed": 4}, rears=("gate", "doors", "glass"), drives=("rear", "four"), powers=("battery",),
             tyre=(.343, .215, .2163), track=(.80, .80), rims=("aero",), gross={"rear": 3.0, "four": 3.0}, kerb=1.80, battery=.35, usual={"length": "l1"}, colour="RAL 6027", often=1.5, about="An electric van, two lengths", close=False)
