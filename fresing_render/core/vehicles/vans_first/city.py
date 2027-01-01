"""A small city van (task 0836e1): a short rounded nose, big soft lamps, a painted bumper over a dark lower half, two rear doors.

Sizes of the class (4.50 x 1.86 x 1.82 m, wheelbase 2.755 m): ``tasks/0836/REFERENCES-VANS.md``. The face is our own.
"""
from __future__ import annotations

import numpy as np

from .. import van_body as B
from ..van_body import *  # noqa: F401,F403
from ..van_body import LEVEL, Body, Relief, both2, cutter
from ..slots import Also, Slot, about, arch, corners
from ..van_frame import Roof, Step, Van
from ..van_people._windows import FIELDS
from ._first import First, seam_of, shape

WB = 2.755
R = -WB


def body(sp):
    rel = Relief()
    rel.flare((0, R), .316, .385, .09, .012)
    rel.line(1.015, high=.008, w=.05, fade=.32, x=(-3.4, .35), slope=-.012)
    rel.line(.50, high=.006, w=.05, fade=.2, x=(-2.35, -.45), sharp=False)
    rel.field(-2.44, 1.17, -1.72, 1.61, .07, .007)
    rel.field(-3.30, 1.17, -2.62, 1.60, .07, .007)
    rel.ribs((-.36, 0, .36), -3.2, -1.45, 1.70, .03, .007)
    return Body(
        wb=WB, r=.326, tyre=(.205, .2032), track=.79, arch=.385, belt=.93,
        xs=[-3.42, -3.15, -2.5, -1.75, -1.35, -1.05, -.80, -.55, -.36, -.22, -.02, .25, .47],
        top=[(-3.5, 1.68), (-3.42, 1.70), (-3.05, 1.75), (-2.43, 1.765), (-1.60, 1.752), (-1.28, 1.70), (-1.03, 1.60), (-.80, 1.475), (-.55, 1.31), (-.36, 1.165), (-.22, 1.115),
             (-.02, 1.085), (.25, 1.03), (.47, .965), (.68, .885)],
        crown=[(-3.4, .05), (-1.6, .06), (-1.0, .04), (-.4, .025), (-.2, .03), (.3, .055), (.68, .055)],
        bow=[(-3.4, 0), (-1.6, 0), (-1.0, .07), (-.4, .13), (-.2, .14), (.2, .14), (.68, 0)],
        plan=[(-3.6, .865), (-3.3, .90), (-2.6, .9275), (-.6, .9275), (-.1, .922), (.3, .90), (.6, .865), (.8, .82)],
        section=[(.18, .925), (.35, .97), (.60, .995), (.80, 1), (.98, .985), (1.12, .952), (1.3, .905), (1.5, .845), (1.65, .785), (1.76, .72)],
        front=[(.18, .80), (.30, .862), (.45, .888), (.60, .885), (.74, .862), (.84, .81), (.93, .72), (1.0, .60)], sweep=(.24, 2.4),
        rear=[(.18, -3.52), (.33, -3.60), (.55, -3.605), (.62, -3.55), (.9, -3.525), (1.16, -3.497), (1.5, -3.45), (1.69, -3.40), (1.8, -3.36)], rear_sweep=(.06, 3.4),
        bottom=[(-3.6, .28), (-3.2, .22), (-2.3, .215), (0, .215), (.5, .205), (.9, .22)], relief=rel)


WS = rounded([(-.80, 1.185), (0, 1.160), (.80, 1.185), (.665, 1.585), (0, 1.632), (-.665, 1.585)], [.06, 0, .06, .08, 0, .08], 6)
LAMP = rounded([(.50, .775), (.68, .722), (1.05, .745), (1.05, .960), (.78, .940), (.57, .893)], [.05, .10, .02, .02, .12, .05], 6)
LAMP_SIDE = rounded([(.355, .905), (.42, .80), (.62, .735), (1.3, .60), (1.3, 1.1), (.60, 1.0)], [.03, .08, .05, 0, 0, .05], 6)
BAND = rounded([(-.45, .800), (.45, .800), (.505, .868), (-.505, .868)], .022, 5)
MOUTH = rounded([(-.50, .335), (.50, .335), (.62, .500), (-.62, .500)], [.05, .05, .05, .05], 6)
FOG = circle(.725, .425, .058, 28)
DOOR = [(-.500, .86), (-.480, 1.02), (-.400, 1.135), (-.62, 1.315), (-.86, 1.490), (-1.08, 1.605), (-1.33, 1.688), (-1.600, 1.706), (-1.615, .33), (-.545, .33)]
WINDOW = rounded([(-.445, 1.118), (-.70, 1.322), (-.93, 1.474), (-1.12, 1.566), (-1.32, 1.622), (-1.525, 1.634), (-1.485, 1.130)], [.025, .3, .5, .4, .3, .05, .06], 6)
TAIL = rounded([(.735, .70), (1.2, .70), (1.2, 1.36), (.735, 1.36)], [.04, 0, 0, .04], 5)


def make(sp, level="near", split=False):
    near = level == "near"
    b = body(sp)
    S, m = B.start(b, level)
    out, r = S.parts, .0022
    B.arches(S, b)
    front, back = (-1.4, .35), (-3.9, -3.30)
    B.pane(S, "WINDSCREEN", WS, FRONT, *front, edge=.045, two=False)
    B.pane(S, "DOOR GLASS", WINDOW, SIDE, .45, 1.3, edge=.022)
    ra = b.arch + .075
    a = np.radians(np.linspace(150, 172, 6))
    door = np.concatenate([rounded(DOOR, [0, .1, .04, .5, .5, .5, .4, .05, .05, 0], 6), [(ra * np.cos(t), b.az + ra * np.sin(t)) for t in a[::-1]]])
    S.cut("FRONT DOOR", both(door, SIDE, .45, 1.3), "body", gap=.005, r=r, depth=.016)
    slide = rounded([(-2.53, .33), (-1.625, .33), (-1.625, 1.69), (-2.53, 1.69)], [.06, .05, .05, .07], 5)
    ring = B.arch_line(R, b.az, b.arch + .06)
    S.cut("SLIDING DOOR", cutter(np.asarray(max((B.cross(slide) - B.cross(ring)).to_polygons(), key=len)), SIDE, -1.3, -.45), "body", gap=.005, r=r, depth=.016)
    S.cut("DOOR RAIL", cutter(rect(-3.27, 1.085, -2.56, 1.115, .008, 2), SIDE, -1.3, -.45), "dark", gap=.003, r=.002, depth=.012, lift=-.010)
    S.cut("FUEL FLAP", cutter(rect(-2.52, .86, -2.35, 1.03, .03, 4), SIDE, .45, 1.3), "body", gap=.004, r=.002, depth=.012)
    segs = [("TAIL LAMP", "tail", "tail", "lens_red", .70, .90), ("REVERSING LAMP", "reversing", "reverse", "lens_white", .90, 1.0),
            ("TAIL INDICATOR", "indicator", "turn_rear", "lens_amber", 1.0, 1.12), ("TAIL STOP", "stop", "stop", "lens_red", 1.12, 1.36)]
    B.tail_lamps(S, m, TAIL, segs, -3.9, -3.415)
    for s, y0 in ((1, .002), (-1, .002)):
        S.cut("REAR DOOR", cutter(rounded([(s * y0, .52), (s * .73, .52), (s * .715, 1.36), (s * .655, 1.60), (s * .50, 1.665), (s * y0, 1.685)], [.01, .05, .3, .12, .1, .01], 5), FRONT, *back), "body", gap=.005, r=r, depth=.016)
    S.cut("REAR BUMPER", cutter(rounded([(-1.2, .1), (1.2, .1), (1.2, .60), (.80, .60), (.74, .505), (-.74, .505), (-.80, .60), (-1.2, .60)], [0, 0, 0, .05, .05, .05, .05, 0], 4), FRONT, -4.0, R - b.arch - .02), "black", gap=.005, r=.005, depth=.02, lift=.006)
    # ---- the face
    ff = (.25, 1.3)
    S.cut("HEAD LAMP COVER", B.wrap(LAMP, LAMP_SIDE, *ff), "clear", gap=.005, r=.0018, depth=.008)
    S.cut("GRILLE", cutter(BAND, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("INTAKE", cutter(MOUTH, FRONT, *ff), "gloss", gap=.004, keep=False)
    S.cut("FOG LAMP", both2(FOG, *ff), "gloss", gap=.003, keep=False)
    lower = rounded([(-1.2, .1), (1.2, .1), (1.2, .545), (.86, .545), (.70, .560), (-.70, .560), (-.86, .545), (-1.2, .545)], [0, 0, 0, .1, .1, .1, .1, 0], 5)
    S.cut("BUMPER LOWER", cutter(lower, FRONT, b.arch + .02, 1.4), "black", gap=.003, r=.004, depth=.014, lift=.004)
    S.cut("FRONT BUMPER", cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .725), (.70, .705), (.50, .765), (-.50, .765), (-.70, .705), (-1.2, .725)]), FRONT, b.arch - .04, 1.4), "body", gap=.005, r=r, depth=.016)
    bonnet = rounded([(-.10, -.79), (-.02, -.45), (.01, 0), (-.02, .45), (-.10, .79), (1.3, .70), (1.3, -.70)], [.04, 0, 0, 0, .04, 0, 0], 6)
    S.cut("BONNET", cutter(bonnet, TOP, .874, 1.5), "body", gap=.005, r=r, depth=.016)
    cowl = rounded([(-.34, -.86), (-.12, -.45), (-.085, 0), (-.12, .45), (-.34, .86), (-.12, .82), (-.03, .45), (0, 0), (-.03, -.45), (-.12, -.82)], [.02, 0, 0, 0, .02, .02, 0, 0, 0, .02], 4)
    S.cut("COWL", cutter(cowl, TOP, 1.02, 1.4), "black", gap=.004, r=.002, depth=.012, lift=-.004)
    S.rest("BODY", "body", r=r, depth=.022)
    S.open = [cutter(np.array([(-1.2, .1), (1.2, .1), (1.2, .95), (-1.2, .95)]), FRONT, .10, 1.5)()]
    B.tail_lamps_on(out, m, segs)
    if near:
        out += B.inside(S, b, cab_back=-1.68, floor=.42, dash=(-.62, 1.06), seats=(-1.22, [.38, -.38]), wheel=(-.78, .38, 1.05, .45), roof=1.66, liner=1.52)
    face(S, m, near)
    # ---- fitted on
    for x, s in ((-1.49, 1), (-1.49, -1), (-1.74, -1)):
        out += B.handle(S, x, .935, s, "black", .16)
    out.append(B.back_handle(S, -.09, .98))
    out += B.hinge(S, [(s * .725, z) for s in (1, -1) for z in (.64, 1.44)], size=(.04, .045, .075))
    out += B.mirrors(m, (-.63, .945, 1.235), (.175, .235, .125), [(-.60, .86, 1.150), (-.615, .93, 1.155), (-.625, 1.02, 1.175)], paint="body", near=near)
    out += B.plate_front(S, .625) + B.plate_rear(S, m, .37, .82)
    B.back_things(S, m, (.62, .40), (0, .40), (0, 1.715))
    if near:
        out += wiper(S, (.60, 1.175), (.10, 1.215), ((.44, 1.205), (-.20, 1.200))) + wiper(S, (-.12, 1.165), (-.56, 1.222), ((-.28, 1.200), (-.74, 1.262)))
        out.append(tube("AERIAL", "black", [(-1.62, 0, 1.80), (-1.66, 0, 1.84), (-1.80, 0, 1.93)], [.010, .005, .003], 6))
    out += B.underside(b, near, .9275)
    m.steer = ((-.78, .38, 1.05), (-np.cos(.45), 0, np.sin(.45)))
    m.logo = [(s, -2.55, 1.38, 1.3, .36, None) for s in (1, -1)]
    return B.finish(S, m, b, "cover", "front")


def face(S, m, near):
    out = m.parts
    L, lamps = [B.well(S, LAMP, .10)], []
    B.lamps_round(S, L, lamps, [("dipped.L", "dipped", .765, .835, .058, .060, True), ("main.L", "main", .645, .826, .044, .060, True)])
    g, q = B.guide(S, "DAY LIGHT", "drl.L", [(.585, .872), (.66, .902), (.74, .915), (.82, .912), (.862, .870), (.866, .80), (.82, .762)], .008, .016)
    L.append(g), lamps.append(q)
    B.lamp_block(S, L, lamps, "turn_front.L", "indicator", .845, .790, (.02, .05, .03), mat="lens_amber")
    B.lamp_block(S, L, lamps, "position.L", "front_position", .585, .795, (.016, .05, .014))
    L.append(lamp_well(S, "FOG LAMP", FOG, 1, .05, inset=0))
    B.lamps_round(S, L, lamps, [("fog.L", "front_fog", .725, .425, .044, .028, True)])
    L, lamps = both_sides(L, lamps)
    out += L
    m.lamps += lamps
    out += B.opening(S, BAND, "GRILLE", .04) + B.opening(S, MOUTH, "INTAKE", .07, "black")
    out += B.slats(S, BAND, (.834,), "gloss", .014)
    out += B.slats(S, MOUTH, (.378, .418, .458), "black", .018, name="INTAKE SLAT")
    out += B.fins(S, MOUTH, np.arange(-.55, .56, .11), "black", .026, name="INTAKE SLAT")
    P, N = front_line(S, [(0, .905)])
    out += fr_badge(P[0], N[0], .078, near)
    if near:
        out += B.sensors(S, [(y, .60) for y in (-.36, .36, -.80, .80)])


FIRST = First(make, 2.755, -3.62, 1.84, wheel=(-2.06, -2.30), tail=(-3.20, -3.42), above=(1.68, 1.80), back=-1.68, door=(-1.625, -2.36), sill=(.33, 1.70), pane=(1.13, 1.60), glass=(.08, .62, 1.12, 1.56))
SEAM = seam_of(FIRST, .90, 1.86, .58, .60, .77, .68, -1.50, .56, (.61, .50), .42, .07,
               sit=(-1.22, (.38, -.38,), .42, (-.78, .38, 1.05, .45)))
_T = ("van", "now", "small")


def _back(x):
    """What stands at the rear end moves with it (measured at 4.50 m)."""
    return lambda v: {"at": (round(x[0] + v.rear + 3.60, 4), *x[1:])}


# measured from its own drawing (``slots.measured``, ``slots.surface``)
SLOTS = (
    Slot("bumper", (.893, 0, .474), about((0, 0, .474), ((-.895, .19), (.895, .19), (.895, .715), (.70, .70), (.50, .76), (-.50, .76), (-.70, .70), (-.895, .715))), drawn=("FRONT BUMPER", "BUMPER LOWER", "INTAKE", "NUMBER PLATE@front", "PARK SENSOR@front"),
         room=(.40, .16), tags=_T, bow=((-.895, -.34), (-.8, -.18), (-.598, -.055), (-.299, -.004), (.299, -.004), (.598, -.055), (.8, -.18), (.895, -.34)), lean=((-.285, -.03), (0, 0), (.288, -.05))),
    Slot("foglamps", (.72, .725, .425), corners(-.055, -.055, .055, .055), drawn=("FOG LAMP",), pair=True, inside="bumper", room=(.13, .05), tags=_T, bow=((-.058, 0), (.058, -.06))),
    Slot("headlamps", (.763, .706, .832), about((0, .706, .832), ((.53, .775), (.68, .728), (.885, .738), (.885, .935), (.78, .935), (.57, .893))), drawn=("HEAD LAMP", "INDICATOR", "DAY LIGHT", "POSITION LAMP"), pair=True, room=(.45, .06), form="van_city",
         tags=_T, bow=((-.179, 0), (-.06, -.044), (.06, -.10), (.18, -.25)), lean=((-.108, 0), (0, -.02), (.108, -.11))),
    Slot("grille", (.837, 0, .834), about((0, 0, .834), BAND), drawn=("GRILLE",), room=(.15, .05), tags=_T, bow=((-.505, -.045), (-.327, -.01), (.327, -.01), (.505, -.045)), lean=((-.044, 0), (.044, -.05))),
    Slot("mirrors", (-.60, .896, 1.18), corners(-.10, -.12, .16, .12), look="side", drawn=("MIRROR",), pair=True, open=False, room=(.10, .36), tags=_T, lean=((-.12, 0), (.12, -.06))),
    Slot("handles", (-1.49, .926, .94), corners(-.10, -.035, .10, .035), look="side", drawn=("DOOR HANDLE@side", "HANDLE POCKET@side"), pair=True, open=False, room=(.02, .08), tags=_T),
    Slot("steps", (-1.38, .909, .27), corners(-.88, -.04, .88, .04), look="side", pair=True, open=False, room=(.05, .18), tags=_T, label="Side step", lean=((-.04, -.035), (.04, -.015)),
         sized=lambda v: {"at": (round(-v.wheelbase / 2, 4), .909, .27), "outline": corners(-v.wheelbase / 2 + .48, -.04, v.wheelbase / 2 - .48, .04)}),
    Slot("arches", (0, .92, .326), arch(.388, .432, -.08), look="side", pair=True, room=(.03, .06), tags=_T, sized=lambda v: {"also": (Also((-v.wheelbase, .92, .326)),)}),
    Slot("railcover", (-2.915, .885, 1.10), corners(-.36, -.025, .36, .025), look="side", drawn=("DOOR RAIL",), pair="right", room=(.07, .05), tags=_T, only={"side_door": ("right", "both")}),
    Slot("rearbumper", (-3.585, 0, .40), about((0, 0, .40), ((-.895, .21), (.895, .21), (.895, .595), (.80, .595), (.74, .505), (-.74, .505), (-.80, .595), (-.895, .595))), "rear", drawn=("REAR BUMPER", "REAR REFLECTOR", "REAR FOG LAMP"),
         room=(.30, .28), tags=_T, sized=_back((-3.585, 0, .40)), bow=((-.895, -.10), (-.8, -.02), (0, 0), (.8, -.02), (.895, -.10)), lean=((-.19, -.03), (0, 0), (.2, -.05))),
    Slot("taillamps", (-3.488, .811, 1.03), corners(-.07, -.325, .07, .325), "rear", drawn=("TAIL", "REVERSING LAMP"), pair=True, room=(.14, .06), form="van_city", tags=_T, sized=_back((-3.488, .811, 1.03)), lean=((-.325, 0), (.325, -.08))),
    Slot("plateholder", (-3.519, .37, .83), corners(-.30, -.085, .30, .095), "rear", drawn=("NUMBER PLATE@rear", "PLATE LAMP"), open=False, room=(.03, .07), tags=_T, sized=_back((-3.519, .37, .83))),
)
# sizes: tasks/0887/REF-vans.md, type 1; empty weights are estimates
MODULE = Van("city", "Small city van", lambda v: shape(FIRST, v, SEAM), seam=SEAM, fields=FIELDS, waist=lambda v: .95,
             steps=(Step("l1", 2.755, 4.500), Step("l2", 2.970, 4.853)), roofs={"low": Roof(1.82, .10)}, forms={"closed": 7, "crew": 1.5, "glazed": 3}, rears=("doors", "glass", "gate", "wide"), drives=("front", "four"),
             tyre=(.326, .205, .2032), track=(.79, .79), rims=("cover", "steel"), gross={"front": 2.25, "four": 2.30}, kerb=1.46, seats=2, usual={"length": "l1"}, often=3, about="A small van for town, two lengths", close=False, slots=SLOTS)
