"""A medium van, low (task 0836e1): a long low box, a short sloping nose, sharp slanted lamps with an upright-finned grille between
them, one tailgate with a wide window.

Sizes of the class (4.90 x 1.90 x 1.99 m, wheelbase 3.00 m): ``tasks/0836/REFERENCES-VANS.md``. The face is our own.
"""
from __future__ import annotations

import numpy as np

from .. import van_body as B
from ..spec import Rule
from ..van_body import *  # noqa: F401,F403
from ..van_body import LEVEL, Body, Relief, both2, cutter
from ..van_frame import Roof, Step, Van
from ..van_people._windows import FIELDS
from ._first import First, seam_of, shape

WB = 3.0
R = -WB


def body(sp):
    rel = Relief()
    rel.flare((0, R), .327, .41, .08, .011)
    rel.line(1.125, high=.009, w=.028, fade=.36, x=(-3.75, .55), slope=-.004)
    rel.line(.545, high=.007, w=.03, fade=.22, x=(-2.55, -.45))
    rel.field(-2.46, 1.29, -1.46, 1.76, .07, .008)
    rel.field(-3.50, 1.29, -2.62, 1.75, .07, .008)
    rel.ribs((-.52, -.17, .17, .52), -3.45, -1.35, 1.88, .035, .008)
    rel.on_top(lambda P: np.where((P[:, 0] > -.1) & (P[:, 2] > .93), .007 * smoothstep((np.abs(P[:, 1]) - .40 - .1 * P[:, 0]) / .05) * smoothstep((P[:, 0] + .1) / .15), 0))
    return Body(
        wb=WB, r=.337, tyre=(.215, .2032), track=.815, arch=.41, belt=1.02,
        xs=[-3.6, -3.2, -2.3, -1.5, -1.15, -.93, -.73, -.50, -.30, -.18, 0, .25, .47],
        top=[(-3.8, 1.84), (-3.62, 1.89), (-3.3, 1.915), (-2.3, 1.935), (-1.39, 1.915), (-.93, 1.872), (-.73, 1.81), (-.60, 1.71), (-.40, 1.53), (-.18, 1.36),
             (0, 1.315), (.25, 1.235), (.47, 1.14), (.68, 1.02)],
        crown=[(-3.8, .05), (-1.4, .05), (-.9, .04), (-.2, .02), (.1, .04), (.4, .05), (.68, .05)],
        bow=[(-3.8, 0), (-1.4, 0), (-.93, .05), (-.4, .11), (-.18, .12), (.3, .14), (.68, 0)],
        plan=[(-3.95, .89), (-3.6, .935), (-3.0, .952), (-.5, .952), (0, .945), (.35, .92), (.6, .888), (.8, .84)],
        section=[(.2, .945), (.38, .98), (.65, 1), (.92, 1), (1.12, .988), (1.25, .965), (1.5, .92), (1.75, .868), (1.9, .81)],
        front=[(.2, .84), (.32, .895), (.48, .908), (.62, .895), (.78, .868), (.90, .825), (1.0, .765), (1.1, .67)], sweep=(.22, 2.7),
        rear=[(.2, -3.92), (.33, -3.99), (.53, -3.996), (.60, -3.93), (.8, -3.87), (1.15, -3.80), (1.5, -3.735), (1.9, -3.645)], rear_sweep=(.06, 3.4),
        bottom=[(-3.95, .28), (-3.5, .23), (-2.5, .22), (0, .22), (.6, .21), (.9, .23)], relief=rel)


WS = rounded([(-.835, 1.410), (0, 1.378), (.835, 1.410), (.735, 1.782), (0, 1.838), (-.735, 1.782)], [.05, 0, .05, .07, 0, .07], 6)
LAMP = rounded([(.505, .742), (.80, .715), (1.1, .790), (1.1, 1.00), (.80, .925), (.505, .868)], [.012, .04, .02, .02, .04, .012], 5)
LAMP_SIDE = rounded([(.33, .985), (.47, .865), (.70, .735), (1.3, .55), (1.3, 1.2), (.62, 1.02)], [.015, .05, .05, 0, 0, .05], 5)
GRILLE = rounded([(-.490, .722), (.490, .722), (.490, .866), (-.490, .866)], .010, 4)
MOUTH = rounded([(-.60, .315), (.60, .315), (.52, .430), (-.52, .430)], .02, 4)
SLOT = rounded([(.68, .325), (.855, .345), (.855, .445), (.70, .445)], .018, 4)
DOOR = [(-.205, 1.18), (-.150, 1.300), (-.40, 1.505), (-.60, 1.685), (-.735, 1.785), (-.93, 1.848), (-1.350, 1.888), (-1.350, .35), (-.52, .35)]
WINDOW = rounded([(-.160, 1.236), (-.42, 1.462), (-.60, 1.626), (-.735, 1.728), (-.93, 1.794), (-1.265, 1.832), (-1.225, 1.262)], [.02, 0, .5, .2, .4, .04, .05], 6)
TAIL = rounded([(.795, .80), (1.2, .80), (1.2, 1.40), (.775, 1.40)], [.02, 0, 0, .02], 4)


def make(sp, level="near", split=False):
    near = level == "near"
    b = body(sp)
    S, m = B.start(b, level)
    out, r = S.parts, .0022
    B.arches(S, b)
    back, ff = (-4.3, -3.52), (.28, 1.3)
    B.pane(S, "WINDSCREEN", WS, FRONT, -1.0, .6, edge=.045, two=False)
    B.pane(S, "DOOR GLASS", WINDOW, SIDE, .45, 1.3, edge=.022)
    door = B.door_with_arch(b, DOOR, [.03, .03, .5, .5, .2, .4, .05, .05, 0], 118, 172)
    B.side_doors(S, door, B.cut_by_arch(b, rounded([(-2.54, .35), (-1.360, .35), (-1.360, 1.885), (-2.54, 1.885)], .05, 5)), rect(-3.56, 1.150, -2.57, 1.182, .008, 2),
                 rect(-1.60, .84, -1.42, 1.02, .03, 4))
    segs = [("REVERSING LAMP", "reversing", "reverse", "lens_white", .80, .93), ("TAIL INDICATOR", "indicator", "turn_rear", "lens_amber", .93, 1.06),
            ("TAIL LAMP", "tail", "tail", "lens_red", 1.06, 1.23), ("TAIL STOP", "stop", "stop", "lens_red", 1.23, 1.40)]
    B.tail_lamps(S, m, TAIL, segs, -4.3, -3.60)
    gate = [(.785, .50), (.785, 1.10), (.765, 1.45), (.715, 1.72), (.60, 1.815), (0, 1.850)]
    g = [(.690, 1.265), (.655, 1.70), (.58, 1.735), (0, 1.755)]
    B.pane(S, "REAR GLASS", rounded(g + [(-y, z) for y, z in g[::-1][1:]], [.05, .06, .05, 0, .05, .06, .05], 5), FRONT, *back, edge=.045, two=False, lift=-.002)
    S.cut("REAR DOOR", cutter(rounded(gate + [(-y, z) for y, z in gate[::-1][1:]], [.03, .2, .2, .06, .05, 0, .05, .06, .2, .2, .03], 5), FRONT, *back), "body", gap=.005, r=r, depth=.016)
    S.cut("REAR BUMPER", cutter(rounded([(-1.2, .1), (1.2, .1), (1.2, .62), (.80, .62), (.77, .49), (-.77, .49), (-.80, .62), (-1.2, .62)], [0, 0, 0, .03, .03, .03, .03, 0], 4), FRONT, -4.4, R - b.arch - .02),
          "black", gap=.005, r=.005, depth=.02, lift=.004)
    # ---- the face
    S.cut("HEAD LAMP COVER", B.wrap(LAMP, LAMP_SIDE, *ff), "clear", gap=.005, r=.0015, depth=.008)
    S.cut("GRILLE", cutter(GRILLE, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("INTAKE", cutter(MOUTH, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("FOG LAMP", both2(SLOT, *ff), "gloss", gap=.003, keep=False)
    low = rounded([(-1.2, .1), (1.2, .1), (1.2, .52), (.88, .500), (.62, .470), (-.62, .470), (-.88, .500), (-1.2, .52)], [0, 0, 0, .05, .05, .05, .05, 0], 5)
    S.cut("BUMPER LOWER", cutter(low, FRONT, b.arch - .02, 1.4), "black", gap=.003, r=.004, depth=.014, lift=.004)
    S.cut("FRONT BUMPER", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .700), (.80, .700), (.50, .716), (-.50, .716), (-.80, .700), (-1.2, .700)]), FRONT, b.arch - .06, 1.4), "body", gap=.005, r=r, depth=.016)
    B.bonnet_cowl(S, -.065, .805, .872, 1.20, nose=.80)
    S.rest("BODY", "body", r=r, depth=.022)
    S.open = [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, 1.02), (-1.2, 1.02)]), FRONT, .12, 1.5)()]
    B.tail_lamps_on(out, m, segs)
    if near:
        out += B.inside(S, b, cab_back=-1.43, floor=.50, dash=(-.36, 1.22), seats=(-.98, [.42, -.22, -.60]), wheel=(-.50, .42, 1.20, .62), roof=1.84, liner=1.70)
    face(S, m, near)
    # ---- fitted on
    for x, s in ((-1.225, 1), (-1.225, -1), (-1.485, -1)):
        out += B.handle(S, x, 1.045, s, "black", .17)
    P, N = back_line(S, [(0, 1.175)])
    out.append(rbox("PLATE LAMP", "gloss", (.03, .62, .040), P[0] + N[0] * .012, .012, 2))
    out += B.mirrors(m, (-.34, .975, 1.355), (.225, .225, .13), [(-.31, .89, 1.245), (-.325, .96, 1.250), (-.335, 1.05, 1.275)], paint="body", near=near)
    out += B.plate_front(S, .585) + B.plate_rear(S, m, 0, 1.045)
    B.back_things(S, m, (.60, .40), (0, .40), (0, 1.802))
    if near:
        P, N = back_line(S, [(.55, .72)])
        out += fr_badge(P[0], N[0], .075, near)
        out += wiper(S, (.60, 1.395), (.12, 1.440), ((.46, 1.430), (-.18, 1.425))) + wiper(S, (-.10, 1.385), (-.54, 1.445), ((-.26, 1.425), (-.76, 1.480)))
        P, N = back_line(S, [(-.10, 1.30), (-.40, 1.315)])
        out.append(bar("REAR WIPER", "black", P + N * .018, [(-.004, -.010), (.004, -.010), (.004, .010), (-.004, .010)], N))
        out.append(tube("AERIAL", "black", [(-1.15, -.5, 1.93), (-1.20, -.5, 1.97), (-1.36, -.5, 2.08)], [.010, .005, .003], 6))
    out += B.underside(b, near, .952)
    m.steer = ((-.50, .42, 1.20), (-np.cos(.62), 0, np.sin(.62)))
    m.logo = [(s, -2.50, 1.52, 1.5, .40, None) for s in (1, -1)]
    return B.finish(S, m, b, "slots", "front")


def face(S, m, near):
    out = m.parts
    L, lamps = [B.well(S, LAMP, .09)], []
    for nm, kind, y, z, w in (("dipped.L", "dipped", .735, .815, .085), ("main.L", "main", .615, .805, .075)):
        c, _n = B.on_front(S, y, z, .045)
        L += B.led("HEAD LAMP", nm, c, w, .060)
        lamps.append(Lamp(nm, kind, tuple(c), (1.0, 0.0, 0.0), w, .060, round=False))
    g, q = B.guide(S, "DAY LIGHT", "drl.L", [(.530, .848), (.66, .874), (.78, .897), (.865, .925)], .006, .014)
    L.append(g), lamps.append(q)
    g, q = B.guide(S, "POSITION LAMP", "position.L", [(.530, .757), (.66, .746), (.78, .737)], .004, .016, kind="front_position")
    L.append(g), lamps.append(q)
    B.lamp_block(S, L, lamps, "turn_front.L", "indicator", .845, .835, (.02, .045, .06), mat="lens_amber")
    L.append(lamp_well(S, "FOG LAMP", SLOT, 1, .045, inset=0))
    B.lamps_round(S, L, lamps, [("fog.L", "front_fog", .785, .390, .036, .026, True)])
    L, lamps = both_sides(L, lamps)
    out += L
    m.lamps += lamps
    out += B.opening(S, GRILLE, "GRILLE", .05, "chrome") + B.opening(S, MOUTH, "INTAKE", .06, "black")
    out += B.fins(S, GRILLE, np.linspace(-.462, .462, 23), "gloss", .008, .009, .03)
    out += B.slats(S, MOUTH, (.350, .392), "black", .016, name="INTAKE SLAT") + B.fins(S, MOUTH, np.arange(-.55, .56, .10), "black", .022, name="INTAKE SLAT")
    P, N = front_line(S, [(0, .800)])
    out += fr_badge(P[0] + N[0] * .004, N[0], .085, near)
    if near:
        out += B.sensors(S, [(y, .585) for y in (-.40, .40, -.80, .80)])


FIRST = First(make, 3.0, -4.01, 2.00, wheel=(-2.26, -2.50), tail=(-3.49, -3.78), above=(1.86, 1.97), back=-1.43, door=(-1.360, -2.45), sill=(.35, 1.885), pane=(1.26, 1.80), glass=(.0, .0, .0, .0))
SEAM = seam_of(FIRST, .91, 1.91, .57, .66, .85, .76, -1.55, .62, (.62, .50), .44, .07, cab=(-1.08, .04),
               sit=(-.98, (.42, -.22, -.60,), .50, (-.50, .42, 1.20, .62)))
ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew", "platform")
# sizes: tasks/0887/REF-vans.md, type 2; a chassis cab is sold with the long wheelbase; empty weights are estimates
MODULE = Van("medium", "Medium van", lambda v: shape(FIRST, v, SEAM), seam=SEAM, fields=FIELDS, waist=lambda v: 1.02,
             steps=(Step("l1", 3.000, 4.904, ("low", "medium"), ALL), Step("l2", 3.400, 5.304, ("low", "medium", "high"), (*ALL, *BARE), 5.50)),
             roofs={"low": Roof(1.990, .10), "medium": Roof(2.176, .10), "high": Roof(2.476, .05)}, forms={"closed": 7, "crew": 3, "half": 1, "glazed": 3, "chassis": 1, "chassis_crew": .8, "platform": .3},
             rears=("gate", "doors", "glass", "wide"), drives=("front", "four"), tyre=(.337, .215, .2032), track=(.815, .815), rims=("slots", "steel", "cover"), gross={"front": 3.0, "four": 3.08}, kerb=1.80,
             rules=(Rule({"form": "platform"}, {"drive": "four"}, "A platform cab has front-wheel drive: its floor is low"),), usual={"length": "l1", "roof": "low"}, colour="RAL 7016", often=3, about="A medium van, two lengths and three roofs", close=False)
