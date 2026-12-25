"""Cherry picker (task 0887e): a jointed boom on a turntable, a basket for two, four legs. Folded it lies along the bed; at work it stands on
its legs with a man in the basket works at about 9 m."""
from __future__ import annotations

import math

import numpy as np

from ..bodies._open import SUB, Bed, bearers, mark, ram, revolve, subframe, tipped
from ..kit import Door
from ._kit import body, one

TOP = .20                                   # the deck above the frame
TURN = TOP + .16                            # the turntable's upper side
KNEE, LOWER, UPPER = 1.18, 1.36, 1.72       # z: the lower boom's foot, where it lies, where the upper one lies
UP1, UP2, OUT = 70.0, 134.0, 2.10            # degrees the lower boom lifts, the upper one unfolds; metres its inner length slides out


def geo(v):
    L = v.length
    foot = L - .80                          # d of the turntable
    return foot, .32                        # … and of the knuckle in front


def make(v):
    s, L = Bed(v), v.length
    up = v.pose == "up"
    down = v.pose != "road"
    foot, knuckle = geo(v)
    subframe(s, .05, L - .05, mat="chassis")
    bearers(s, .12, L - .12, 1.96, SUB, TOP - .012)
    s.box("DECK", "galv", (.02, L - .02), (-1.00, 1.00), (TOP - .012, TOP), 0)
    s.box("DECK EDGE", "body", (0, L), (.985, 1.02), (TOP - .11, TOP + .012), .008, both=True)
    s.box("DECK END", "body", (L - .03, L), (-.984, .984), (TOP - .11, TOP + .012), .006)
    s.box("DECK END", "body", (0, .03), (-.984, .984), (TOP - .11, TOP + .012), .006)
    if s.near:
        for d in np.arange(.12, L - .10, .11 if s.close else .40):
            s.box("DECK GRIP", "galv", (d - .006, d + .006), (-.95, .95), (TOP, TOP + .004), 0)
    mark(s, L, 1.018, TOP - .055)
    s.tape(.1, L - .1, TOP + .004, 1.021)
    # lockers along the sides, a rail behind the cab with the boom's rest
    a, e = .45, foot - .62
    if e - a > .7:
        s.box("LOCKER", "body", (a, e), (.56, .985), (TOP, TOP + .44), .020, 2, both=True)
        for d0, d1 in ((a + .03, (a + e) / 2 - .01), ((a + e) / 2 + .01, e - .03)) if s.near else ():
            s.box("LOCKER DOOR", "body", (d0, d1), (.984, .997), (TOP + .04, TOP + .40), .008, both=True)
            s.box("LOCKER CATCH", "black", ((d0 + d1) / 2 - .05, (d0 + d1) / 2 + .05), (.996, 1.010), (TOP + .32, TOP + .36), .006, both=True)
    s.box("BOOM REST", "chassis", (.30, .38), (.26, .34), (TOP, LOWER - .16), .008, both=True)
    s.box("BOOM REST", "chassis", (.29, .39), (-.36, .36), (LOWER - .18, LOWER - .135), .008)
    s.box("BOOM REST PAD", "rubber", (.30, .38), (-.16, .16), (LOWER - .135, LOWER - .112), .006)
    # legs
    g = -v.frame_z
    for d in (.16, L - .16):
        s.box("LEG BEAM", "chassis", (d - .055, d + .055), (-1.0, 1.0), (.02, .118), .008)
        s.box("LEG", "body", (d - .05, d + .05), (.90, 1.00), (-.34, TOP + .16), .010, both=True)
        s.box("LEG HEAD", "black", (d - .054, d + .054), (.896, 1.004), (TOP + .16, TOP + .175), .006, both=True)
        z = g + .02 if down else -.40
        s.box("LEG INNER", "galv", (d - .038, d + .038), (.912, .988), (z + .02, -.30), .006, both=True)
        s.add(revolve("LEG FOOT", "steel", [(0, .035), (.05, .035), (.11, .012), (.115, 0), (0, 0)], 20 if s.close else 10, "z").moved(t=(s.x(d), .95, z)), both=True)
    # turntable and post
    r = .34
    s.add(revolve("TURN RING", "steel", [(0, 0), (r, 0), (r, .05), (0, .05)], s.v.pick(48, 24, 8), "z").moved(t=(s.x(foot), 0, TOP)))
    n0 = s.count
    s.add(revolve("TURNTABLE", "body", [(0, .052), (r - .02, .052), (r - .02, .11), (r - .05, .16), (0, .16)], s.v.pick(48, 24, 8), "z").moved(t=(s.x(foot), 0, TOP)))
    s.side_plate("TURN POST", "body", [(foot - .20, TURN), (foot + .22, TURN), (foot + .13, KNEE + .10), (foot - .13, KNEE + .10)], (.13, .16))
    s.box("TURN POST WEB", "body", (foot + .02, foot + .14), (-.13, .13), (TURN, KNEE - .24), .010)
    if s.near:
        s.box("VALVE BOX", "body", (foot - .16, foot + .16), (.17, .40), (TURN - .02, TURN + .42), .020, 2)
        s.box("VALVE LID", "black", (foot - .13, foot + .13), (.40, .412), (TURN + .06, TURN + .36), .008)
        for k in range(4):
            s.tube("VALVE LEVER", "steel", [(foot - .10 + .065 * k, .32, TURN + .40), (foot - .10 + .065 * k, .34, TURN + .52)], .008, 6)
    for p in s.m.parts[n0:]:
        p.node = "turn"
    # lower boom: from the post forward; its ram; the knuckle
    one_, two = "boom_1", "boom_2"
    s.pin("BOOM PIN", foot, (-.20, .20), KNEE, .040, node="turn")
    s.side_plate("BOOM LUG", "body", [(foot + .06, KNEE - .05), (foot + .06, KNEE + .05), (foot - .30, LOWER + .10), (foot - .42, LOWER - .09)], (-.10, .10), both=False, node=one_)
    s.box("LOWER BOOM", "body", (knuckle, foot - .20), (-.095, .095), (LOWER - .11, LOWER + .11), .022, 2, node=one_)
    s.side_plate("KNUCKLE", "body", [(knuckle - .05, LOWER - .12), (knuckle + .30, LOWER - .12), (knuckle + .30, LOWER + .12), (knuckle + .06, UPPER + .08), (knuckle - .07, UPPER + .08)], (.10, .125), node=one_)
    s.pin("BOOM PIN", knuckle, (-.16, .16), UPPER, .035, node=one_)
    # upper boom: lies back over the lower one, a second length slides in it
    end = L - .02
    s.box("UPPER BOOM", "body", (knuckle - .03, end - .42), (-.080, .080), (UPPER - .085, UPPER + .085), .018, 2, node=two)
    s.box("BOOM COLLAR", "black", (end - .47, end - .42), (-.088, .088), (UPPER - .093, UPPER + .093), .008, node=two)
    s.box("INNER BOOM", "alu", (knuckle + .25, end - .10), (-.060, .060), (UPPER - .062, UPPER + .062), .012, node="boom_3")
    s.side_plate("BASKET ARM", "body", [(end - .16, UPPER + .05), (end - .03, UPPER + .05), (end + .05, UPPER - .28), (end - .02, UPPER - .28)], (.062, .082), node="boom_3")
    s.pin("BOOM PIN", end + .012, (-.12, .12), UPPER - .25, .026, node="boom_3")
    if s.near:                                                             # hoses along the booms, in clips
        for y in (-.115, -.135):
            s.tube("BOOM HOSE", "black", [(foot - .30, y, LOWER + .03), (knuckle + .30, y, LOWER + .03)], .009, 6, node=one_)
            s.tube("BOOM HOSE", "black", [(knuckle + .12, y + .025, UPPER + .02), (end - .50, y + .025, UPPER + .02)], .009, 6, node=two)
    # the basket
    z0, z1, y1 = UPPER - 1.18, UPPER - .12, .70
    k = "basket"
    s.side_plate("BASKET BRACKET", "body", [(end - .02, UPPER - .28), (end + .05, UPPER - .28), (end + .05, z0 + .05), (end - .02, z0 + .05)], (.030, .055), node=k)
    d0 = end + .06                                                         # it hangs behind the boom's head
    s.box("BASKET FLOOR", "galv", (d0, d0 + .62), (-y1, y1), (z0, z0 + .03), .005, node=k)
    s.box("BASKET WALL", "plate_white", (d0, d0 + .62), (y1 - .012, y1), (z0 + .03, z0 + .58), .005, both=True, node=k)
    for q in (d0, d0 + .608):
        s.box("BASKET WALL", "plate_white", (q, q + .012), (-y1 + .012, y1 - .012), (z0 + .03, z0 + .58), .005, node=k)
    rail = [(d0 + .02, -y1 + .02), (d0 + .60, -y1 + .02), (d0 + .60, y1 - .02), (d0 + .02, y1 - .02), (d0 + .02, -y1 + .02)]
    for z in (z1, z0 + .80):
        for p, q in zip(rail, rail[1:]):
            s.tube("BASKET RAIL", "alu", [(*p, z), (*q, z)], .017, 8 if s.close else 4, node=k)
    for p in rail[:-1]:
        s.tube("BASKET RAIL", "alu", [(*p, z0 + .55), (*p, z1)], .017, 8 if s.close else 4, node=k)
    s.box("BASKET CONTROLS", "black", (d0 + .03, d0 + .16), (-.20, .20), (z1 - .10, z1 + .06), .015, node=k)
    # hinges: each on the one before
    X = s.x
    s.m.doors.update({"turn": Door((X(foot), 0, 0), "z", 180.0), one_: Door((X(foot), 0, KNEE), "y", UP1, "turn"), two: Door((X(knuckle), 0, UPPER), "y", -UP2, one_),
                      "boom_3": Door((X(end), 0, UPPER), "slide", (-OUT, 0, 0), two), k: Door((X(end + .012), 0, UPPER - .25), "y", UP2 - UP1, "boom_3")})
    share = {one_: 1.0, two: 1.0, "boom_3": 1.0, k: 1.0} if up else {}
    # the lower boom's ram: drawn where it is
    head = (foot - .62, LOWER - .10)
    head = tipped(head, (foot, KNEE), UP1) if up else head
    ram(s, (foot - .02, TURN + .10), head, .050, 1, min(.80, .55 / math.hypot(foot - .02 - head[0], TURN + .10 - head[1])))
    return s.finish([(0, L, 1.0, .02, TOP + .02), (knuckle, L, .1, LOWER - .1, UPPER + .08), (end + .06, end + .68, .70, UPPER - 1.18, UPPER - .4)], share)


def raised(v) -> tuple:
    """(how high its highest point stands above the frame, how far it reaches behind the body) at work."""
    foot, knuckle = geo(v)
    at = tipped((knuckle, UPPER), (foot, KNEE), UP1)
    lean = math.radians(UP1 - UP2)                                         # the upper boom: from the horizontal to the rear, turned back
    long = v.length - .02 - knuckle + OUT
    return at[1] + long * math.sin(-lean) + .15, at[0] + long * math.cos(lean) + .95 - v.length


MODULE = body("cherry", "Cherry picker", make, weight=1.5, length=(2.8, 3.6, .05, 3.2), asks=("frame_z",), gives=("lift",),
              fields=(one("pose", "Position", ("road", "Folded", 1), ("legs", "On its legs", 0), ("up", "Basket up", 0)),),
              high=lambda v: UPPER + .12 if v.pose != "up" else raised(v)[0], width=lambda v: 2.10, mass=lambda v: .95 + .03 * v.bed, least=lambda v: .20, standing=lambda v: v.pose != "road",
              reach=lambda v: .72 if v.pose != "up" else max(.72, raised(v)[1]))
