"""A large van with a high roof, of today (task 0836e1): a tall gloss grille with three wide bars, L-shaped LED lamps that climb into
the wings, a painted bumper with a step at each corner, two rear doors with windows and tall slim lamps.

Sizes of the class (5.97 x 2.04 x 2.50 m, wheelbase 3.64 m): ``tasks/0836/REFERENCES-VANS.md``. The face is our own.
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

WB = 3.64
R = -WB


def body(sp):
    rel = Relief()
    rel.line(1.215, high=.008, w=.045, fade=.42, x=(-4.85, .40))
    rel.field(-2.70, 1.33, -1.60, 2.06, .10, .009)
    rel.field(-4.60, 1.33, -2.95, 2.06, .10, .009)
    rel.ribs((-.54, -.18, .18, .54), -4.62, -1.60, 2.36, .045, .010)
    rel.on_top(lambda P: np.where((P[:, 0] > 0) & (P[:, 2] > 1.02), -.008 * smoothstep((.44 - np.abs(P[:, 1])) / .05) * smoothstep((P[:, 0] - .1) / .15), 0))
    return Body(
        wb=WB, r=.356, tyre=(.235, .2032), track=.872, arch=.425, belt=1.02,
        xs=[-4.81, -4.45, -3.6, -2.6, -1.75, -1.30, -.97, -.70, -.35, -.05, .03, .20, .42, .60],
        top=[(-4.88, 2.35), (-4.72, 2.40), (-3.6, 2.425), (-1.75, 2.445), (-1.30, 2.41), (-.97, 2.27), (-.70, 2.05), (-.35, 1.72), (-.05, 1.43), (.03, 1.40), (.20, 1.33), (.42, 1.235), (.60, 1.150), (.72, 1.08)],
        crown=[(-4.88, .05), (-1.75, .06), (-1.3, .05), (-.97, .035), (-.35, .02), (-.05, .01), (.2, .05), (.42, .06), (.72, .045)],
        bow=[(-1.3, 0), (-.97, .04), (-.70, .08), (-.35, .12), (-.05, .17), (.2, .18), (.6, .15), (.72, 0)],
        plan=[(-4.95, .905), (-4.81, .948), (-4.45, .996), (-3, 1.018), (-.7, 1.018), (-.05, 1.01), (.3, .985), (.6, .95), (.75, .915)],
        section=[(.26, .955), (.34, .985), (.55, 1), (.9, 1), (1.05, .994), (1.3, .966), (1.7, .914), (2.05, .873), (2.34, .828), (2.5, .78)],
        front=[(.26, .955), (.40, .995), (.56, 1.000), (.75, .985), (.90, .965), (1.02, .925), (1.12, .855), (1.2, .77)], sweep=(.27, 2.6),
        rear=[(.26, -4.94), (.36, -4.985), (.56, -4.985), (.63, -4.925), (1.1, -4.92), (1.7, -4.895), (2.35, -4.85)], rear_sweep=(.05, 3.4),
        bottom=[(-4.95, .30), (0, .29), (.95, .28)], relief=rel)


WS = rounded([(-.885, 1.468), (0, 1.440), (.885, 1.468), (.83, 1.93), (.73, 2.030), (0, 2.070), (-.73, 2.030), (-.83, 1.93)], [.07, 0, .07, .05, .08, 0, .08, .05], 6)
LAMP = rounded([(.575, .885), (.90, .840), (1.2, .85), (1.2, 1.27), (.86, 1.160), (.735, 1.005), (.575, .990)], [.02, .05, 0, 0, .06, .06, .02], 6)
LAMP_SIDE = rounded([(.315, 1.215), (.42, 1.06), (.62, .875), (1.4, .60), (1.4, 1.3), (.72, 1.12), (.52, 1.185)], [.02, .06, .05, 0, 0, .04, .05], 6)
GRILLE = rounded([(-.500, .735), (.500, .735), (.555, .995), (0, 1.012), (-.555, .995)], [.05, .05, .02, 0, .02], 5)
MOUTH = rounded([(-.60, .345), (.60, .345), (.66, .480), (-.66, .480)], .03, 5)
FOG = rounded([(.775, .440), (.880, .455), (.880, .610), (.790, .630)], .02, 5)
DOOR = [(-.214, 1.05), (-.214, 1.30), (-.222, 1.465), (-.82, 2.035), (-1.445, 2.110), (-1.445, .37), (-.505, .37)]
WINDOW = rounded([(-1.375, 1.360), (-.62, 1.345), (-.55, 1.300), (-.255, 1.290), (-.255, 1.420), (-.835, 1.980), (-1.375, 2.045)], [.05, .04, .04, .02, .03, .10, .05], 6)
TAIL = rounded([(.878, .80), (1.2, .80), (1.2, 1.495), (.846, 1.495)], [.02, 0, 0, .02], 4)


def make(sp, level="near", split=False):
    near = level == "near"
    b = body(sp)
    S, m = B.start(b, level)
    out, r = S.parts, .0025
    B.arches(S, b, .05)
    back, ff = (-5.3, -4.66), (.25, 1.4)
    B.pane(S, "WINDSCREEN", WS, FRONT, -.90, .8, edge=.055, two=False)
    B.pane(S, "DOOR GLASS", WINDOW, SIDE, .45, 1.3, edge=.028)
    door = B.door_with_arch(b, DOOR, [0, .04, .05, .12, .06, .05, 0], 116, 172, .078)
    for s in (rect(-1.439, .575, -.51, .670, .012, 2), rect(R + b.arch + .06, .575, -1.451, .670, .012, 2), rect(-4.72, .575, R - b.arch - .065, .670, .012, 2)):
        S.cut("RUB STRIP", both(s, SIDE, .5, 1.3), "black", gap=0, r=.004, depth=.012, lift=.012)
    B.side_doors(S, door, rounded([(-2.82, .37), (-1.457, .37), (-1.457, 2.17), (-2.82, 2.17)], .07, 5), rect(-4.50, 1.150, -2.86, 1.185, .008, 2), rect(-1.80, .86, -1.62, 1.06, .03, 4), r)
    segs = [("TAIL LAMP", "tail", "tail", "lens_red", .95, 1.15), ("TAIL INDICATOR", "indicator", "turn_rear", "lens_amber", 1.15, 1.28),
            ("REVERSING LAMP", "reversing", "reverse", "lens_white", .80, .95), ("TAIL STOP", "stop", "stop", "lens_red", 1.28, 1.495)]
    B.tail_lamps(S, m, TAIL, segs, -5.3, -4.80)
    B.rear_pair(S, rounded([(.0025, .56), (.850, .56), (.845, 1.1), (.795, 2.17), (.60, 2.265), (.0025, 2.29)], [.01, .05, .3, .07, .10, .01], 5), back,
                rounded([(.12, 1.36), (.70, 1.36), (.665, 1.99), (.12, 1.99)], .06, 6), .035)
    S.cut("REAR BUMPER", cutter(rounded([(-1.2, .1), (1.2, .1), (1.2, .67), (.90, .67), (.85, .545), (-.85, .545), (-.90, .67), (-1.2, .67)], [0, 0, 0, .04, .04, .04, .04, 0], 4), FRONT, -5.3, R - b.arch - .05),
          "black", gap=.005, r=.006, depth=.02, lift=.006)
    # ---- the face
    S.cut("HEAD LAMP COVER", B.wrap(LAMP, LAMP_SIDE, *ff), "clear", gap=.005, r=.0018, depth=.008)
    S.cut("GRILLE", cutter(GRILLE, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("INTAKE", cutter(MOUTH, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("FOG LAMP", both2(FOG, *ff), "gloss", gap=.004, keep=False)
    low = rounded([(-1.2, .1), (1.2, .1), (1.2, .700), (.735, .665), (.700, .520), (-.700, .520), (-.735, .665), (-1.2, .700)], [0, 0, 0, .05, .06, .06, .05, 0], 5)
    S.cut("BUMPER LOWER", cutter(low, FRONT, b.arch + .055, 1.5), "black", gap=.004, r=.005, depth=.02, lift=.010)
    S.cut("FRONT BUMPER", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .815), (.60, .840), (.50, .72), (-.50, .72), (-.60, .840), (-1.2, .815)]), FRONT, b.arch - .10, 1.5), "body", gap=.005, r=r, depth=.018)
    B.bonnet_cowl(S, .118, .815, 1.018, 1.28, back=(.035, .20), nose=.80, r=r)
    S.rest("BODY", "body", r=r, depth=.022)
    S.open = [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, 1.20), (-1.2, 1.20)]), FRONT, .20, 1.5)()]
    B.tail_lamps_on(out, m, segs)
    if near:
        out += B.inside(S, b, cab_back=-1.56, floor=.60, dash=(-.32, 1.36), seats=(-1.08, [.46, -.24, -.62]), wheel=(-.55, .46, 1.34, .75), roof=2.30, liner=1.98)
    face(S, m, near)
    # ---- fitted on
    for x, s in ((-1.30, 1), (-1.30, -1), (-1.60, -1)):
        out += B.handle(S, x, 1.13, s, "black", .18)
    out.append(B.back_handle(S, -.06, 1.12, (.05, .22, .03)))
    out += B.hinge(S, [(s * y, z) for s in (1, -1) for y, z in ((.825, .76), (.79, 1.62), (.755, 2.03))])
    out += B.mirrors(m, (-.40, 1.015, 1.44), (.38, .235, .15), [(-.40, .90, 1.300), (-.41, .99, 1.295), (-.40, 1.09, 1.300)], near=near)
    out += B.plate_front(S, .605) + B.plate_rear(S, m, .42, .92)
    B.back_things(S, m, (.70, .46), (0, .46), (0, 2.335))
    if near:
        P, N = back_line(S, [(-.50, .78)])
        out += fr_badge(P[0], N[0], .095, near)
        out += wiper(S, (.62, 1.452), (.20, 1.510), ((.54, 1.500), (-.12, 1.495))) + wiper(S, (-.08, 1.445), (-.50, 1.512), ((-.20, 1.498), (-.80, 1.550)))
        out.append(tube("AERIAL", "black", [(-1.36, 0, 2.455), (-1.41, 0, 2.51), (-1.54, 0, 2.60)], [.012, .005, .003], 6))
        for x in (0, R):
            out += [rbox("MUD FLAP", "black", (.008, .24, .27), (x - b.arch + .015, s * .86, .30), .003, 1) for s in (1, -1)]
    out += B.underside(b, near, 1.018)
    m.steer = ((-.55, .46, 1.34), (-np.cos(.75), 0, np.sin(.75)))
    m.logo = [(s, -3.05, 1.70, 1.9, .55, None) for s in (1, -1)]
    return B.finish(S, m, b, "steel", "rear")


def face(S, m, near):
    out = m.parts
    L, lamps = [B.well(S, LAMP, .10)], []
    for nm, kind, y, z in (("main.L", "main", .650, .938), ("dipped.L", "dipped", .775, .938)):
        c, _n = B.on_front(S, y, z, .050)
        L += B.led("HEAD LAMP", nm, c, .095, .066)
        lamps.append(Lamp(nm, kind, tuple(c), (1.0, 0.0, 0.0), .095, .066, round=False))
    g, q = B.guide(S, "DAY LIGHT", "drl.L", [(.600, .975), (.70, .985), (.755, 1.000), (.800, 1.055), (.845, 1.115), (.880, 1.150)], .0085, .014)
    L.append(g), lamps.append(q)
    g, q = B.guide(S, "POSITION LAMP", "position.L", [(.600, .898), (.70, .884), (.80, .871)], .005, .016, kind="front_position")
    L.append(g), lamps.append(q)
    B.lamp_block(S, L, lamps, "turn_front.L", "indicator", .885, .965, (.02, .05, .10), mat="lens_amber")
    L.append(lamp_well(S, "FOG LAMP", FOG, 1, .045, inset=0))
    c, _n = B.on_front(S, .828, .535, .030)
    L += B.led("FOG LAMP", "fog.L", c, .052, .10, .03)
    lamps.append(Lamp("fog.L", "front_fog", tuple(c), (1.0, 0.0, 0.0), .052, .10, round=False))
    L, lamps = both_sides(L, lamps)
    out += L
    m.lamps += lamps
    out += B.opening(S, GRILLE, "GRILLE", .06, "gloss") + B.opening(S, MOUTH, "INTAKE", .06, "black")
    wide = [(-.020, -.022), (.004, -.026), (.012, -.018), (.012, .016), (.004, .024), (-.020, .020)]
    out += B.slats(S, GRILLE, (.782, .868, .952), "gloss", .010, wide)
    if near:
        thin = [(-.020, -.004), (-.004, -.004), (-.004, .004), (-.020, .004)]
        out += B.slats(S, GRILLE, (.782, .868, .952), "chrome", .010, [(x + .0165, z * .7 + .012) for x, z in thin], name="GRILLE TRIM")
        out += B.sensors(S, [(y, .755) for y in (-.72, .72)], "body")
    out += B.slats(S, MOUTH, (.375, .412, .449), "black", .016, name="INTAKE SLAT")
    P, N = front_line(S, [(0, .868)])
    out += fr_badge(P[0] + N[0] * .006, N[0], .125, near)


FIRST = First(make, 3.64, -5.0, 2.51, wheel=(-2.90, -3.12), tail=(-4.14, -4.60), above=(2.10, 2.40), back=-1.56, door=(-1.457, -2.82), sill=(.37, 2.17), pane=(1.38, 2.00), glass=(.12, .70, 1.36, 1.99))
SEAM = seam_of(FIRST, 1.02, 2.05, .57, .70, .91, .80, -1.45, .72, (.69, .55), cab=(-1.20, .04),
               sit=(-1.08, (.46, -.24, -.62,), .60, (-.55, .46, 1.34, .75)))
ALL, BARE = ("closed", "crew", "half", "glazed"), ("chassis", "chassis_crew", "platform")
# sizes: tasks/0887/REF-vans.md, type 3; roof loads: carwiki.de; empty weights are estimates
MODULE = Van("large", "Large van", lambda v: shape(FIRST, v, SEAM), seam=SEAM, fields=FIELDS, waist=lambda v: 1.02,
             steps=(Step("l3", 3.640, 5.986, ("low", "high"), (*ALL, *BARE), 5.996), Step("l4", 4.490, 6.836, ("high", "extra_high"), (*ALL, *BARE), 6.846), Step("l5", 4.490, 7.391, ("high", "extra_high"), ("closed", "glazed"))),
             roofs={"low": Roof(2.355, .30), "high": Roof(2.590, .15), "extra_high": Roof(2.798, 0.0)}, forms={"closed": 8, "crew": 2, "half": 1, "glazed": 1.5, "chassis": 3, "chassis_crew": 1, "platform": .5},
             drives=("front", "rear", "twin", "four"), powers=("engine", "battery"), tyre=(.356, .235, .2032), twin=(.357, .205, .2032), track=(.872, .872), rims=("steel", "cover"), gross={"front": 3.5, "rear": 3.5, "twin": 5.0, "four": 3.5, "battery": 4.25}, floors={"rear": .10, "twin": .12, "four": .05}, kerb=2.05, battery=.45,
             rules=(Rule({"power": "battery"}, {"drive": ("rear", "twin", "four")}, "With a battery it has front-wheel drive"), Rule({"form": "platform"}, {"drive": ("rear", "twin", "four")}, "A platform cab has front-wheel drive: its floor is low")),
             usual={"length": "l3", "roof": "high", "rear_doors": "glass"}, colour="RAL 5010", often=3, about="A large van of today, three lengths and three roofs", close=False)
