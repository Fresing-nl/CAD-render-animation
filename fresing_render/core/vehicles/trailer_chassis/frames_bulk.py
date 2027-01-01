"""Frames for the open and bulk bodies (task 0884f): containers that pull out from 40 to 45 ft, a side loader with its own cranes, bunks for timber, a
well for steel coils, an open well between wheels without an axle for glass and concrete walls, a short one for a three-way tipper. As ``frames.py``."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import trailer_walls as TW
from ..kit import FRONT
from ..modular import values
from ..spec import Field, Option
from ..trailer_frame import Axle, Chassis, Deck, Lamps, Lay
from ._kit import SIDE, Bench, bearers, plate, revolve
from .frames import _BIG, _SMALL, _front_axles, _on_arms, lay_narrow


def _beam(s, a, b, z0, z1, y, t=.012, w=.12, m=None):
    """One light I-beam a side, straight."""
    s.girder([(a, z1), (b, z1)], [(a, z0), (b, z0)], y, w, t, mat=m)


def _holes(s, a, b, z, y, r=.05, step=.45):
    """Round holes in a beam's web, seen close by as dark discs on both faces."""
    if s.v.close:
        for d in np.arange(a + step / 2, b, step):
            s.tube("BEAM HOLE", "dark", [(d, y - .010, z), (d, y + .010, z)], r, 14, both=True)


# --------------------------------------------------------------------------------------------- containers, 40 ft to 45 ft
PULL = 1.524                             # 45 ft less 40 ft (REF-trailers.md, f)


def lay_pull(q):
    rear = q.whole - q.ahead + q.pull
    joint = 3.55
    return Lay((), rear, q.group(rear), ((q.front_d, joint - .1), (joint + q.pull + .1, rear - .60)) if q.pull else ((q.front_d, rear - .60),), seat=(q.front_d, rear - .012), split=(joint,), spots=(2.83,))


def _longer(q):
    """As far as the container on it is longer than the frame pushed together."""
    L = q.L
    if L.make is None or L.on != "locks":
        return 0.0
    n = L.size(values(L, q.own("load", L), {}))[0]
    return PULL if n > q.auto("length", q.F.numbers["length"][3]) + .05 else 0.0


def container_pull(v):
    """Two frames, one in the other: the front one with the neck, the rear one with the wheels."""
    s = Bench(v, "body")
    a, r, bed, p, c, e = -v.ahead, v.rear, v.floor, v.pin, v.joint[0], v.pull
    top, m = bed + .118, c + e
    s.girder([(a + .08, top), (2.45, top), (2.65, bed - .02), (c, bed - .02)], [(a + .08, p + .014), (2.0, p + .014), (2.75, bed - .38), (c, bed - .40)], .47, .13)
    s.girder([(m, bed - .02), (r - .05, bed - .02)], [(m, bed - .40), (v.axles[0] - .8, bed - .42), (r - 1.4, bed - .36), (r - .05, bed - .22)], .47, .13)
    s.box("INNER BEAM", "body", (c - .9, m + .7), (.30, .38), (bed - .34, bed - .06), .008, both=True)
    for q in np.arange(c - .6, m + .5, .254) if s.near else ():
        s.box("PIN HOLE", "dark", (q - .03, q + .03), (.379, .383), (bed - .22, bed - .16), .001, 0, both=True)
    for d in (c, m) if e else (c,):
        s.box("BEAM COLLAR", "body", (d - .10, d + .03 if d == c else d + .10), (.26, .56), (bed - .44, bed - .021), .010, both=True)
    s.tube("LOCK PIN", "steel", [(c - .05, .25, bed - .19), (c - .05, .60, bed - .19)], .022, 10, both=True)
    s.tube("LOCK PIN HANDLE", "yellow_hose", [(c - .05, .60, bed - .19), (c - .05, .66, bed - .19), (c - .05, .66, bed - .06)], .010, 6, both=True)
    if e:
        for q, w in ((0, "red_hose"), (1, "yellow_hose"), (2, "black")):
            s.tube("BEAM HOSE", w, [(c - .2, .10 + q * .04, bed - .30), (m + .2, .10 + q * .04, bed - .30)], .012, 6)
    first = v.axles[0]
    for d in (a + .25, 1.0, 2.1, 3.0, *np.linspace(m + .3, r - .6, max(3, round((r - m) / 1.5)))):
        z = top - .015 if d < 2.4 else bed - .04
        s.box("CROSS MEMBER BEAM", "body", (d - .045, d + .045), (-.45, .45), (p + .02 if d < 2.4 else z - .20, z), .006)
    _holes(s, m + .5, first - .7, bed - .20, .47, .06, .55)
    s.box("BOLSTER", "body", (a, a + .16), (-1.21, 1.21), (max(bed - .16, p - .05), bed - .003), .012)
    front20 = r - 6.058 + .09 - .012
    places = [d for d in (2.92, front20, r - .10) if d < c - .15 or d > m + .12]
    for d in places:
        over = any(abs(d - q) < v.tyre_r + .16 for q in v.axles)
        h = max(.05, min(.20, bed - 2 * v.tyre_r - .02)) if over else .06 if d < 3 else .20
        s.box("BOLSTER", "body", (d - .09, d + .09), (-1.22, 1.22), (bed - h, bed - .012), .010 if h > .06 else .004)
    TW.twist_locks(s, (a + .07, *places), bed, 1.13)
    s.box("RUBBER BUFFER", "rubber", (r - .01, r + .02), (1.02, 1.20), (bed - .19, bed - .03), .010, both=True)
    return s.ready([(a, 2.5, .53, p, top), (2.5, c, .53, bed - .40, bed), (c, m, .38, bed - .34, bed - .06), (m, r, .53, bed - .40, bed)])


# --------------------------------------------------------------------------------------------- the side loader's
CRANE = .692                             # metres a crane takes at each end


def lay_side(q):
    rear = q.whole - q.ahead
    a, b = q.front_d + CRANE, rear - CRANE
    return Lay((), rear, q.group(rear), ((q.front_d + .1, rear - .55),), seat=(a, b), spots=(round((a + b) / 2 - 3.03, 4), round(a + .6, 4)))


def side_frame(v):
    """Two deep straight beams with a rail on top that both cranes slide on."""
    s = Bench(v, "body")
    a, r, bed, p = -v.ahead, v.rear, v.floor, v.pin
    low = bed - .52
    s.girder([(a + .01, bed - .05), (r - .04, bed - .05)], [(a + .01, p + .015), (1.35, p + .015), (2.0, low), (r - 1.0, low), (r - .04, bed - .36)], .50, .18, .018)
    s.box("CRANE RAIL", "steel", (a + .03, r - .03), (.43, .57), (bed - .05, bed - .012), .004, both=True)
    s.box("CRANE RACK", "grease", (a + .10, r - .10), (.585, .605), (bed - .10, bed - .05), .002, 0, both=True)
    for d in np.linspace(a + .06, r - .5, max(5, round((r - a) / 1.15))):
        s.box("CROSS MEMBER BEAM", "body", (d - .05, d + .05), (-.50, .50), (bed - .24, bed - .06), .008)
    lo, hi = a + CRANE, r - CRANE
    n20 = (lo + hi) / 2 - 3.03
    for d in (hi - 12.192 + .09, n20 + .09, n20 + 5.968, hi - .09):
        if lo < d < hi:
            over = any(abs(d - q) < v.tyre_r + .16 for q in v.axles)
            s.box("BOLSTER", "body", (d - .09, d + .09), (.59, 1.215), (bed - (.09 if over else .20), bed - .012), .010, both=True)
            TW.twist_locks(s, (d,), bed, 1.13)
    _holes(s, 2.3, v.axles[0] - .8, bed - .28, .50, .07, .6)
    return s.ready([(a, r, .59, low, bed - .02)])


# --------------------------------------------------------------------------------------------- two bare beams for bunks
def lay_bunks(q):
    rear = q.whole - q.ahead + q.pull
    front = q.front_d + (.20 if q.semi else .10)
    joint = 3.6
    ax = (*_front_axles(q), *q.group(rear))
    under = ((q.front_d + .05, joint - .05), (joint + q.pull + .05, rear - .45)) if q.pull else ((q.front_d + .05, rear - .45),)
    return Lay((), rear, ax, under, seat=(round(front, 4), round(rear - .06, 4)), split=(joint,) if q.pull else ())


def bunk_frame(v):
    s = Bench(v)
    a, r, z, p, e, semi = -v.ahead, v.rear, v.floor, v.pin, v.pull, v.ahead > 0
    c = v.joint[0] if v.joint else None
    deep = min(.40, max(.24, z - .62))

    def beams(d0, d1, neck):
        low = [(d0, p + .014), (1.7, p + .014), (2.45, z - deep), (d1 - (.04 if d1 < r else 1.2), z - deep), *([(d1, z - .24)] if d1 >= r - .1 else [])] if neck else \
            [(d0, z - deep), (d1 - 1.0, z - deep), (d1, z - .22)]
        s.girder([(d0, z - .004), (d1, z - .004)], low, .43, .14)
        for d in np.linspace(d0 + .10, d1 - .25, max(3, round((d1 - d0) / 1.6))):
            s.box("CROSS MEMBER BEAM", s.frame, (d - .045, d + .045), (-.43, .43), (z - .20 if d > 2.2 or not neck else z - .09, z - .02), .006)
        _holes(s, max(d0, 2.6) + .3, d1 - 1.2, z - deep * .55, .43, .055, .5)
    if e:
        beams(a + .02, c, semi)
        beams(c + e, r - .05, False)
        s.box("INNER BEAM", "body", (c - .8, c + e + .8), (.27, .35), (z - deep + .04, z - .05), .008, both=True)
        for d in (c, c + e):
            s.box("BEAM COLLAR", s.frame, (d - .06, d + .06), (.25, .51), (z - deep - .02, z - .005), .008, both=True)
    else:
        beams(a + .02, r - .05, semi)
    return s.ready([(a, c if e else r, .50, z - deep, z), *([(c, c + e, .35, z - deep, z - .05), (c + e, r, .50, z - deep, z)] if e else [])])


# --------------------------------------------------------------------------------------------- a level bed with a well for coils
WELL, DEEP, FLAT = .64, .42, .22         # half the well's width above, its depth, half its flat bottom


def lay_coil(q):
    rear = q.whole - q.ahead
    a = 2.85 if q.semi else q.front_d + .8
    return Lay((Deck(q.front_d, rear, q.floor),), rear, q.group(rear), ((q.front_d + .05, rear - .42),), seat=(a, round(min(rear - .9, a + 6.0), 4)))


def coil(v):
    """A flat bed on two beams set wide; between them a trough of steel that a coil lies in with its axis along the road."""
    s = Bench(v)
    a, b, z, w = -v.ahead, v.rear, v.floor, v.wide / 2
    c0, c1 = v.seat[0] - .12, v.seat[1] + .12
    t = z - .030
    s.girder([(a + .04, t), (b - .04, t)], [(a + .04, v.pin + .014), (1.75, v.pin + .014), (2.70, t - .42), (b - 1.3, t - .42), (b - .04, t - .26)], .72, .13)
    bearers(s, a + .35, c0 - .10, t - .010, 2.40, .55, .085)
    bearers(s, c1 + .10, b - .2, t - .010, 2.40, .55, .085)
    for d in np.linspace(c0 + .25, c1 - .25, max(4, round((c1 - c0) / .6))):            # beside the well short ones
        s.box("CROSS BEARER", s.frame, (d - .025, d + .025), (WELL + .02, 1.20), (t - .095, t - .010), .003, both=True)
    s.box("FLOOR", "wood", (a + .04, c0), (-w + .05, w - .05), (t, z), .002, 0)
    s.box("FLOOR", "wood", (c1, b - .04), (-w + .05, w - .05), (t, z), .002, 0)
    s.box("FLOOR", "wood", (c0, c1), (WELL + .035, w - .05), (t, z), .002, 0, both=True)
    s.box("SIDE RAIL", "body", (a + .04, b - .04), (w - .055, w), (z - .158, z + .012), .012, both=True)
    s.box("END RAIL", "body", (a + .005, a + .06), (-w + .056, w - .056), (z - .12, z + .011), .010)
    s.box("WELL EDGE", "steel", (c0 - .03, c1 + .03), (WELL, WELL + .035), (z - .05, z + .004), .004, both=True)
    for d in (c0 - .03, c1):
        s.box("WELL EDGE", "steel", (d, d + .03), (-WELL, WELL), (z - .05, z + .004), .004)
    trough = [(-WELL, z - .01), (-FLAT, z - DEEP), (FLAT, z - DEEP), (WELL, z - .01), (WELL, z - .05), (FLAT + .01, z - DEEP - .014), (-FLAT - .01, z - DEEP - .014), (-WELL, z - .05)]
    s.add(plate("COIL WELL", "steel", trough, FRONT, s.x(c1), s.x(c0)))
    for d in (c0, c1 - .012):
        s.add(plate("COIL WELL", "steel", [(-WELL, z - .01), (-FLAT, z - DEEP), (FLAT, z - DEEP), (WELL, z - .01)], FRONT, s.x(d + .012), s.x(d)))
    if s.near:
        for q in (.25, .45):                                              # rubber the coil lies on
            y = FLAT + (WELL - FLAT) * q
            h = z - DEEP + (DEEP - .01) * q
            s.side_plate("WELL PAD", "rubber", [(c0 + .1, h + .002), (c1 - .1, h + .002), (c1 - .1, h + .10), (c0 + .1, h + .10)], (y, y + .006))
        for d in np.arange(c0 + .5, c1 - .2, .37):                        # pockets for the posts
            s.box("POST POCKET", "dark", (d - .05, d + .05), (WELL + .045, WELL + .125), (z - .001, z + .0015), 0, 0, both=True)
        for y in np.linspace(WELL + .035, w - .05, 5)[1:-1]:
            s.box("FLOOR JOINT", "dark", (a + .06, b - .06), (y - .003, y + .003), (z, z + .0012), 0, 0, both=True)
    if v.covers == "on":
        n = max(3, round((c1 - c0) / 1.2))
        for k in range(n):
            q0, q1 = c0 + (c1 - c0) * k / n, c0 + (c1 - c0) * (k + 1) / n
            s.box("WELL COVER", "wood", (q0 + .004, q1 - .004), (-WELL + .004, WELL - .004), (z - .035, z - .001), .003, 0)
            s.tube("COVER RING", "steel", [((q0 + q1) / 2 - .05, 0, z), ((q0 + q1) / 2, 0, z + .012), ((q0 + q1) / 2 + .05, 0, z)], .006, 6)
    return s.ready([(a, b, w, z - .16, z), (2.6, b - .1, .79, t - .42, t)])


# --------------------------------------------------------------------------------------------- an open well between wheels on arms
LEDGE, IN = 1.26, .72                    # the beams beside the well: their top; half the well inside
PLATFORM = 1.33


def lay_inloader(q):
    rear = q.whole - q.ahead
    a = q.legs_place() + .42
    return Lay((Deck(q.front_d, a, PLATFORM, "front"), Deck(a, rear, LEDGE, "bogie")), rear, q.group(rear), ((a, rear - .45),), seat=(round(a + .12, 4), round(rear - .16, 4)))


def inloader(v):
    """No axle and no floor between the wheels: two deep walls with a ledge below that the rack stands on; it lowers, drives under it and lifts it."""
    s = Bench(v, "body")
    a, r, z, w, p = -v.ahead, v.rear, v.floor, v.wide / 2, v.pin
    c = v.seat[0] - .12
    s.side_plate("NECK ARM", "body", [(a + .05, PLATFORM - .03), (c + .25, PLATFORM - .03), (c + .25, z - .02), (c + .05, z - .02), (c - .10, p - .15), (c - .55, p + .014), (a + .05, p + .014)], (.50, .56))
    s.box("NECK DECK", "alu", (a, c), (-w + .06, w - .06), (PLATFORM - .03, PLATFORM), .003)
    s.box("NECK EDGE", "body", (a, c), (w - .06, w), (PLATFORM - .16, PLATFORM + .008), .010, both=True)
    s.box("NECK EDGE", "body", (a, a + .05), (-w + .061, w - .061), (PLATFORM - .16, PLATFORM + .008), .010)
    for d in np.linspace(a + .3, c - .3, 5):
        s.box("CROSS MEMBER BEAM", "body", (d - .04, d + .04), (-w + .06, w - .06), (PLATFORM - .11, PLATFORM - .032), .004)
    s.box("WELL FRONT", "body", (c + .02, c + .08), (-IN - .02, IN + .02), (z - .02, PLATFORM - .03), .006)
    # the walls of the well
    s.box("WELL WALL", "body", (c + .05, r), (IN, IN + .020), (z - .03, LEDGE - .02), .003, both=True)
    s.box("WELL FOOT", "body", (c + .05, r), (IN - .11, IN + .030), (z - .06, z - .004), .008, both=True)           # the ledge the rack hangs on
    s.box("SIDE BEAM", "body", (c, r), (IN + .021, IN + .12), (LEDGE - .20, LEDGE - .001), .010, both=True)
    s.box("LEDGE", "alu", (c, r), (IN + .121, w - .05), (LEDGE - .03, LEDGE), .003, both=True)
    s.box("SIDE RAIL", "body", (c, r), (w - .05, w), (LEDGE - .19, LEDGE + .010), .010, both=True)
    free = lambda d: all(abs(d - q) > .12 for q in v.axles)                # noqa: E731
    for d in np.arange(c + .35, r - .1, .62):
        if s.near and free(d):
            s.side_plate("WELL RIB", "body", [(d - .012, z + .02), (d + .012, z + .02), (d + .012, LEDGE - .2), (d - .012, LEDGE - .2)], (IN + .02, IN + .060))
            s.box("LEDGE BEARER", "body", (d - .02, d + .02), (IN + .12, w - .05), (LEDGE - .10, LEDGE - .031), .003, both=True)
    first = v.axles[0] - v.tyre_r - .15
    s.box("SIDE BOX", "body", (c + .55, first - .1), (IN + .06, w - .05), (.42, .98), .025, 2, both=True) if first - c > 1.6 else None
    if s.near and first - c > 1.6:
        for q in np.linspace(c + .55, first - .1, 4)[1:-1]:
            s.box("BOX JOINT", "dark", (q - .003, q + .003), (w - .051, w - .048), (.44, .96), 0, 0, both=True)
        s.box("BOX CATCH", "steel", (c + .9, c + .96), (w - .052, w - .036), (.84, .90), .004, both=True)
    s.box("WELL GUIDE", "yellow_hose", (r - .45, r - .02), (IN - .012, IN), (.62, .80), .004, both=True)
    far = [plate("w", "body", [(-a, p), (-a, PLATFORM), (-r, LEDGE), (-r, z), (-c, z), (-c, p)], SIDE, -w, w)]
    return s.ready([], far)


def arm(v):
    """A wheel on an arm of its own beside the well: pivot, arm, air bag, damper, brake; nothing runs across."""
    s = Bench(v)
    y0, z = v.track - v.tyre_w / 2, v.tyre_r - .012
    y = y0 - .055
    s.side_plate("WHEEL ARM", s.frame, [(-.56, z + .20), (-.44, z + .20), (.02, z + .10), (.40, z + .12), (.40, z + .06), (.05, z - .09), (-.08, z - .09), (-.56, z + .06)], (y - .035, y + .035), bevel=.004)
    if s.near:
        s.tube("ARM PIVOT", "steel", [(-.50, y - .05, z + .13), (-.50, y + .05, z + .13)], .055, 14, both=True)
        s.side_plate("ARM HANGER", s.frame, [(-.62, v.hang + .02), (-.38, v.hang + .02), (-.45, z + .07), (-.55, z + .07)], (y - .052, y - .038))
        s.tube("AXLE STUB", "castiron", [(0, y, z), (0, v.track - .08, z)], .062, 14, both=True)
        k = max(.05, (v.hang - z - .14) / .30)
        s.add(revolve("AIR SPRING", "rubber", [(0, .30 * k), (.05, .30 * k), (.062, .24 * k), (.056, .15 * k), (.064, .08 * k), (.05, 0), (0, 0)], 16, "z").moved(t=(s.x(.36), y, z + .125)), both=True)
        s.tube("BRAKE CYLINDER", s.frame, [(-.36, y + .02, z + .22), (-.20, y + .02, z + .19)], .045, 12, both=True)
    return s.ready()


def apart(v):
    """Lamps in two blocks beside the well; between them the gate opens. The plate hangs over the left ones."""
    s = Bench(v)
    n = len(s.m.parts)
    s.rear(0.0, .56, "small", round(v.wide - .13, 3), .15, 0, arm_top=v.top)
    y1 = v.wide / 2 - .065
    keep = [q for q in s.m.parts[n:] if q.name not in ("UNDERRUN BAR", "UNDERRUN ARM")]
    for q in keep:
        if "PLATE" in q.name:                                             # beside the well, above the lamps
            q.V = q.V + [0.0, y1 - .27, .19]
    s.m.lamps[:] = [replace(q, at=(q.at[0], q.at[1] + y1 - .27, q.at[2] + .19)) if q.name.startswith("plate") else q for q in s.m.lamps]
    s.m.parts[n:] = keep
    s.box("UNDERRUN BAR", s.frame, (-.09, 0), (.75, y1 + .02), (.485, .635), .014, both=True)
    s.box("LAMP CARRIER", s.frame, (-.08, -.004), (.76, .81), (.62, v.top - .05), .006, both=True)
    s.box("PLATE CARRIER", s.frame, (-.02, -.002), (y1 - .53, y1 - .01), (.66, .84), .004)
    return s.ready([(-.10, 0, v.wide / 2 - .05, .48, .64)])


# --------------------------------------------------------------------------------------------- a short one for a three-way tipper
def tipper_short(v):
    """Two beams, three cross tubes with a ball on each end for the body, the ram's cradle in the middle."""
    s = Bench(v)
    a, r, z = -v.ahead, v.rear, v.floor
    low = z - .28
    if v.ahead > 0:
        s.girder([(a, z), (r - .10, z)], [(a, v.pin + .014), (1.2, v.pin + .014), (1.8, low), (r - .8, low), (r - .10, z - .20)], .44, .14)
    else:
        s.girder([(a, z), (r - .10, z)], [(a, low), (r - .8, low), (r - .10, z - .20)], .44, .14)
    for d in np.linspace(a + .05, r - .2, max(4, round((r - a) / 1.1))):
        s.box("CROSS MEMBER BEAM", s.frame, (d - .04, d + .04), (-.44, .44), (z - .20, z - .01), .006)
    for d in (a + .45, r - .55):
        s.box("BALL BEAM", s.frame, (d - .07, d + .07), (-1.12, 1.12), (z + .002, z + .075), .010)
        s.side_plate("BALL BRACE", s.frame, [(d - .04, z), (d + .04, z), (d + .03, z - .16), (d - .03, z - .16)], (.51, .53))
    m = (a + r) / 2
    s.box("RAM CRADLE", s.frame, (m - .20, m + .20), (-.43, .43), (z - .26, z - .10), .012)
    return s.ready([(a, r - .1, .52, low, z + .07)])


# --------------------------------------------------------------------------------------------- the list
_ALL = ("ahead", "rear", "floor", "pin", "paint")
_TUBE = Field("tubes", "How often it pulls out", (Option("1", "Once", 1),))
MODULES = (
    Chassis("container_pull", "For containers, pulls out from 40 to 45 ft", container_pull, weight=1.5, asks=("ahead", "rear", "floor", "pin", "pull", "joint", "axles", "tyre_r"), lay=lay_pull,
            numbers={"length": (12.10, 12.40, .01, 12.21), "floor": (1.05, 1.50, .01, 1.09)}, fronts=("straight",), tyres=_BIG, lines=(2, 4), over=.09, over_pin=0.0, pull=(PULL, 0.0, PULL), pulls=_longer, legs=lambda q: q.floor - .07, girder=.47,
            under=lambda q: min(.80, q.floor - .42), top=lambda q: q.floor + .13, nose=lambda q: {"head_z": q.floor + .085, "lamp_z": q.floor - .08, "lamp_y": 1.10, "out": .02},
            marks=lambda q, d: (q.floor - .03, .50) if d < 2.4 else (q.floor - .19, .39), gives=("locks", "narrow_nose", "pulls"),
            usual={"body": "bare", "load": "c40", "stand": "square", "ahead": 1.75, "coupling_z": 1.08, "tyre": "385/55R22.5", "frame_paint": "body", "overhang": 2.10}, close=True),
    Chassis("side_loader", "For containers, with two cranes of its own", side_frame, weight=.6, asks=("ahead", "rear", "floor", "pin", "axles", "tyre_r"), lay=lay_side, numbers={"length": (10.0, 13.75, .01, 13.58), "floor": (1.15, 1.50, .01, 1.24)},
            fronts=("straight",), tyres=_BIG, lines=(2, 4), over=.10, over_pin=.03, legs=lambda q: q.floor - .26, girder=.50, under=lambda q: q.floor - .54, nose=lambda q: {"head_z": q.floor - .10, "lamp_z": q.floor - .16, "lamp_y": 1.10, "bar": True, "out": .03},
            marks=_on_arms(.50, .20, 1.9), gives=("locks", "side_lift"), usual={"body": "side_cranes", "load": "c40", "ahead": 1.585, "coupling_z": 1.10, "tyre": "385/55R22.5", "frame_paint": "body"}, close=True),
    Chassis("bunks", "Two bare beams for bunks", bunk_frame, weight=.8, asks=(*_ALL, "pull", "joint"), fields=(_TUBE,), lay=lay_bunks, numbers={"length": (5.5, 13.6, .01, 13.6), "floor": (.95, 1.45, .01, 1.20)},
            fronts=("straight", "level"), tyres=(*_BIG, *_SMALL), lines=(1, 4), over=.08, over_pin=.04, pull=(6.0, 0.0, .5), legs=lambda q: q.floor - .06, girder=.43, under=lambda q: q.floor - .41, marks=_on_arms(.43, .12, 1.8),
            nose=lambda q: {"head_z": q.floor + .10 if q.B.id == "bunks" else q.floor - .10, "lamp_z": q.floor - .07, "lamp_y": 1.08, "bar": True, "out": .03}, gives=("bunk_beams", "narrow_nose"),
            usual={"body": "bunks", "load": "logs", "ahead": 1.65, "frame_paint": "body"}, close=True),
    Chassis("coil_deep", "Level bed with a 420 mm well for steel coils", coil, weight=1, asks=(*_ALL, "wide", "seat"), fields=(Field("covers", "Covers over the well", (Option("off", "Taken off", 1), Option("on", "Over the well", 1))),), lay=lay_coil,
            numbers={"length": (11.0, 13.7, .01, 13.6), "floor": (1.22, 1.45, .01, 1.27)}, tyres=("385/65R22.5", "385/55R22.5", "445/45R19.5"), lines=(2, 4), over=.19, girder=.72, legs=lambda q: q.floor - .13, under=lambda q: q.floor - .46,
            gives=("floor", "level", "coil_well", "spine", "funnels"), usual={"body": "open", "frame_paint": "body", "ahead": 1.60}, close=True),
    Chassis("inloader", "Open well between wheels on their own arms", inloader, weight=.8, asks=("ahead", "rear", "floor", "wide", "pin", "seat", "axles", "tyre_r"), lay=lay_inloader,
            numbers={"length": (9.5, 13.9, .01, 13.58), "floor": (.25, .40, .01, .30)}, fronts=("straight",), axle=("arm",), tyres=("385/55R22.5", "445/45R19.5"), lines=(1, 4), over=.0, over_pin=-3.0, well=2 * IN - .02, legs=lambda q: PLATFORM - .12, girder=IN + .04,
            under=lambda q: .24, top=lambda q: PLATFORM, nose=lambda q: {"head_z": PLATFORM - .08, "lamp_z": PLATFORM - .08, "lamp_y": 1.12}, marks=lambda q, d: (q.deck_at(d).z - .10 if q.deck_at(d) else LEDGE - .10, 0.0),
            gives=("well", "spine", "funnels"), usual={"body": "inloader_closed", "load": "glass", "lamps": "apart", "ahead": 1.585, "coupling_z": 1.15, "tyre": "385/55R22.5", "spacing": 1.40, "overhang": 2.47, "legs_at": 2.0,
                                                        "frame_paint": "body", "guards": "each", "steering": "self"}, close=True),
    Chassis("tipper_short", "Short frame for a three-way tipper", tipper_short, weight=.8, asks=_ALL, lay=lay_narrow, numbers={"length": (3.6, 7.0, .01, 5.75), "floor": (.95, 1.40, .01, 1.04)}, fronts=("level",),
            tyres=(*_BIG, *_SMALL), lines=(1, 3), over=.06, legs=lambda q: q.floor - .10, girder=.44, out=.01, nose=lambda q: {"head_z": q.floor - .08, "lamp_z": q.floor - .08, "lamp_y": 1.08, "bar": True, "out": .03},
            marks=_on_arms(.44, .10, 1.7), gives=("tips_three",), usual={"body": "tipper_three", "frame_paint": "dark"}, close=True),
    Axle("arm", "Wheels on their own arms, nothing between them", arm, weight=.5, asks=("tyre_r", "tyre_w", "twin", "track", "hang", "paint"), track=lambda t, w: (round(w / 2 - t.w / 2 - .045, 4), 0.0), apart=True, close=False,
         needs=(("well", "Wheels on their own arms are for a well between them"),)),
    Lamps("apart", "Lamps in two blocks beside a well", apart, weight=.5, asks=("wide", "top", "girder", "paint"), needs=(("well", "These lamps stand beside a well"),), close=False),
)
