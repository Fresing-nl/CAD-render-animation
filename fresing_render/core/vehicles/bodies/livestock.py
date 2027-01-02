"""Livestock body: one to three decks, long openings for air, a ramp at the rear with its side gates (task 0883g). Its gates, flaps before the openings, the
ramp's length, a closed front part with a door or a window (0893b). Without animals."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import body_places as P

from .. import interior_fittings as fittings
from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from . import _places as S
from ._closed import FLOOR, SUB, W, Closed, base, bearing, front, height, rear_frame, roof, tape
from ._inside import MORE

USUAL = 2.70
LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}


def high(v):
    return v.height or USUAL


def decks(v):
    return int(v.decks or 2)


def make(v):
    b = Closed(v, high(v))
    n, down, things = decks(v), v.open in ("rear", "all"), S.Things(b, v)
    base(b, floor="alu")
    front(b)
    S.cut_front(b, things)
    roof(b)
    S.cut_roof(b, things)
    z0, z1 = FLOOR + .03, b.top - .135
    levels = [FLOOR + (z1 - FLOOR) * k / n for k in range(n)]
    a, e, h = .075, b.L - .105, b.h
    if v.closed_front:
        a = closed_part(b, v, things, a, z1)
    posts = np.linspace(a, e, max(3, round((b.L - (v.closed_front or 0)) / (1.05 if v.look == "planks" else 1.30))) + 1)
    for k, z in enumerate(levels):
        up = (levels + [z1])[k + 1]
        tall = up - z
        lo, hi = z + tall * .50, up - .10                                    # the open band of this deck
        shut = v.air == "shut" or v.air == "lower" and k == 0 or v.air == "upper" and k == n - 1
        if shut and b.near:                                                  # flaps slid over the openings from inside, a grip in each bay
            for p, q in zip(posts, posts[1:]):
                b.box("AIR FLAP", "alu", (p + .036, q - .036), (h - .052, h - .0445), (lo - .02, hi + .02), .002, both=True)
                not b.v.close or b.box("FLAP GRIP", "black", ((p + q) / 2 - .06, (p + q) / 2 + .06), (h - .046, h - .030), (lo + .03 * (hi - lo), lo + .03 * (hi - lo) + .022), .004, both=True) if v.look == "windows" else None
        if v.look == "planks" and not b.near:
            for c, d in ((z, lo), (lo + (hi - lo) * .3, lo + (hi - lo) * .7)):
                b.box("SIDE PLANK", "body", (a, e), (h - .046, h - .010), (c, d), 0, both=True, seg=0)
        elif v.look == "planks":                                               # hollow planks lying one over another, with a gap between the upper ones
            m = max(3, round((lo - z) / .15))
            for q in range(m):
                c, d = z + (lo - z) * q / m, z + (lo - z) * (q + 1) / m
                b.run("SIDE PLANK", "body", [(h - .046, c + .003), (h - .016, c + .003), (h - .010, c + .014), (h - .010, d - .014), (h - .016, d - .003), (h - .046, d - .003)] if b.near else rect(h - .046, c, h - .010, d, 0), a, e, both=True)
            g = max(1, int((hi - lo) / .17))
            for q in range(g):
                c = lo + (hi - lo) * (q + .55) / g
                b.run("SIDE PLANK", "body", rect(h - .044, c - .012, h - .012, c + .058, .008, 2) if b.near else rect(h - .044, c, h - .012, c + .06, 0), a, e, both=True)
            b.run("SIDE PLANK", "body", rect(h - .046, hi, h - .010, up, .006, 1), a, e, both=True)
        else:                                                                # smooth sheet with a round-ended window in each bay, a flap that slides over it
            holes = [rect(p + .10, lo, q - .10, hi, min(.12, (hi - lo) * .45), b.v.pick(6, 2, 1)) for p, q in zip(posts, posts[1:])]
            b.across("BOX WALL", "body", [(a, z), (e, z), (e, up), (a, up)], h - .044, h - .012, both=True, holes=holes)
            for p, q in zip(posts, posts[1:]) if b.near else ():
                b.across("WINDOW EDGE", "alu", rect(p + .085, lo - .015, q - .085, hi + .015, min(.13, (hi - lo) * .5), b.v.pick(6, 2, 1)), h - .014, h - .004, both=True, holes=(rect(p + .108, lo + .008, q - .108, hi - .008, min(.11, (hi - lo) * .42), b.v.pick(6, 2, 1)),))
                for s in (.38, .68) if b.v.close else (.52,):
                    b.rod("WINDOW BAR", "stainless", [(p + .09, h - .03, lo + (hi - lo) * s), (q - .09, h - .03, lo + (hi - lo) * s)], .010, 6 if b.v.close else 4, both=True)
        if k:
            b.box("DECK", "alu", (a if v.closed_front else .06, b.L - .130), (-h + .043, h - .043), (z - .05, z), .004)
            b.box("DECK EDGE", "alu", (a, e), (h - .012, h + .004), (z - .055, z + .012), .005, both=True)
    if v.look == "planks" and b.near:
        for d in posts[1:-1]:
            b.box("SIDE POST", "alu", (d - .032, d + .032), (h - .012, h + .001), (.212, z1), .005, both=True)
            b.rivets([(d + s, h + .001, z) for z in np.arange(.30, z1 - .05, .15) for s in (-.02, .02)], .005)
    if b.near:                                                               # gates inside, seen through the openings
        for d in np.linspace(a, e - .12, (max(2, round(b.L / 2.4)) - 1 if v.gates is None else int(v.gates)) + 2)[1:-1]:
            for z, up in zip(levels, [*levels[1:], z1]):
                w = h - .072                                                 # two leaves, each hung at a wall; they meet in the middle, a sheet below against hooves
                t = z + (up - z) * .86
                for q in (.40, .62, .86):
                    b.rod("GATE", "galv", [(d, w, z + (up - z) * q), (d, .021, z + (up - z) * q)], .014, b.v.pick(6, 4, 3), both=True)
                for y in (w, .021):
                    b.rod("GATE", "galv", [(d, y, z + .02), (d, y, t)], .016, b.v.pick(6, 4, 3), both=True)
                b.box("GATE PANEL", "alu", (d - .004, d + .004), (.030, w - .010), (z + .05, z + min(.52, (up - z) * .40)), 0, both=True, seg=0)
                if b.v.close:
                    fittings.gate(b, d, w, z, up-z, t)
                    b.box("GATE LATCH", "red_hose", (d - .024, d + .024), (-.045, .045), (t - .10, t - .07), .003)
                    for q in (.12, .80):
                        b.box("GATE HINGE", "galv", (d - .02, d + .02), (w - .02, h - .046), (z + (up - z) * q - .02, z + (up - z) * q + .02), .003, both=True)
            if b.v.close:                                                    # a drinking bowl by each gate
                b.box("DRINKER", "stainless", (d - .34, d - .16), (h - .20, h - .056), (FLOOR + .42, FLOOR + .53), .020, both=True)
                b.rod("DRINKER", "blue_cap", [(d - .25, h - .068, FLOOR + .52), (d - .25, h - .068, min(FLOOR + .80, (levels + [z1])[1] - .06))], .010, 8, both=True)
        b.box("STRAW", "yellow_hose", (.10, e - .05), (-h + .07, h - .07), (FLOOR, FLOOR + .03), 0, seg=0) if v.cargo == "straw" else None
    fr = rear_frame(b, sill=.15, head=.14, buffer=False)
    ramp(b, fr, down, v.ramp or 2.05)
    was = len(b.out), len(b.lamps)
    tape(b, h - .008 if v.look == "planks" else h - .0105, .235, wall=h - .0085)
    S._corners_give_way(b, things, *was)
    things.draw()
    return b.finish(logo=False)


def closed_part(b, v, things, a, z1) -> float:
    """A smooth wall over the first metres on both sides, with what stands in it, and a partition behind it. -> where the planks begin."""
    e = a + v.closed_front
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            b.across("BOX WALL", "body", rect(a, FLOOR - .01, e, z1 + .02, 0, 1), b.h - .044, b.h - .012, both=True, holes=[rect(p, q0, q, q1, .012, 2) for p, q, q0, q1 in things.holes(name)])
    b.box("PARTITION", "plate_white", (e - .034, e - .004), (-b.h + .05, b.h - .05), (FLOOR, z1), 0, seg=0)
    b.box("SIDE POST", "alu", (e - .040, e + .040), (b.h - .046, b.h + .001), (.212, z1), .005, both=True)
    return e


TOE = 1.08                               # the ramp's end that folds back on it: with it the slope stays under 20 degrees


def slope(b_z, long) -> float:
    """How a ramp lies: radians; ``b_z`` = its hinge above the road."""
    return math.asin(min(.95, (b_z + .050) / (long + TOE)))


def ramp(b, fr, down, long):
    """The rear wall is the ramp: it folds down on its hinge at the floor; cross battens, and a gate on each side that swings out."""
    L, (y1, z0, zt) = b.L, fr
    hi = min(zt - .02, z0 + long)
    node = "ramp"
    b.box("RAMP", "body", (L - .046, L - .008), (-y1 + .012, y1 - .012), (z0 + .012, hi), .006, node=node, zone=2)
    for y in (-y1 + .012, y1 - .072):
        b.box("RAMP EDGE", "alu", (L - .052, L + .004), (y, y + .060), (z0 + .008, hi + .004), .006, node=node)
    for z in (z0 + .010, hi - .06):
        b.box("RAMP EDGE", "alu", (L - .052, L + .004), (-y1 + .012, y1 - .012), (z, z + .062), .006, node=node)
    b.box("RAMP FLOOR", "alu", (L - .050, L - .046), (-y1 + .07, y1 - .07), (z0 + .07, hi - .06), 0, node=node, seg=0)
    if b.near:
        for z in np.arange(z0 + .22, hi - .10, .20):                         # the battens, on the inside
            b.box("RAMP BATTEN", "alu", (L - .076, L - .046), (-y1 + .09, y1 - .09), (z, z + .035), .005, node=node)
        for z in (z0 + long * .27, z0 + long * .54, z0 + long * .81):
            b.box("RAMP RIB", "alu", (L - .010, L + .006), (-y1 + .07, y1 - .07), (z - .030, z + .030), .006, node=node)
        for y in (-.75, 0, .75):
            b.rod("RAMP HINGE", "steel", [(L + .008, y - .10, z0 - .004), (L + .008, y + .10, z0 - .004)], .014, 10)
        for s in (1, -1):
            b.box("RAMP CATCH", "galv", (L + .002, L + .030), (s * (y1 + .010) - .030, s * (y1 + .010) + .030), (hi - .22, hi - .06), .008)
            b.rod("RAMP SPRING", "black", [(L - .10, s * (y1 - .003), z0 + 1.10), (L - .10, s * (y1 - .003), z0 + .45)], .022, 10)
    drop = z0 + (b.v.frame_z)                                                # how high the hinge stands above the road
    lean = slope(drop, hi - z0)
    b.hinge(node, (L + .008, 0, z0 - .002), "y", 90 + math.degrees(lean), 1.0 if down else 0.0)
    toe(b, lambda d0, d1, z_0, z_1, name, mat, y_, c=0.0: b.box(name, mat, (L - d1, L - d0), y_, (z_0, z_1), c, node="ramp_toe", seg=1 if c else 0), y1 - .10, hi)
    b.hinge("ramp_toe", (L - .078, 0, hi + .003), "y", 180, 1.0 if down else 0.0)
    b.doors["ramp_toe"] = replace(b.doors["ramp_toe"], on=node)
    if zt - hi > .12:                                                        # above the ramp: a pair of small doors
        b.box("REAR DOOR TOP", "body", (L - .042, L - .010), (.006, y1 - .010), (hi + .02, zt - .010), .006, both=True, zone=2)
        if b.near:
            for z in (hi + .10, zt - .10):
                b.box("BOX HINGE", "galv", (L - .010, L + .006), (y1 - .20, y1 + .03), (z - .024, z + .024), .004, both=True)
            b.rod("LOCK BAR", "galv", [(L + .010, .12, hi + .0), (L + .010, .12, zt + .02)], .0125, 8, both=True)
    if down:                                                                 # the gates that keep them on the ramp, closed below; feet under its end
        c, s = math.cos(lean), math.sin(lean)
        at = lambda u, w: (L + u * c + w * s, z0 - u * s + w * c)            # noqa: E731
        for w in (.30, .62, .95):
            p, q = at(.10, w), at(long - .35, w)
            b.rod("RAMP GATE", "galv", [(p[0], y1 - .04, p[1]), (q[0], y1 - .04, q[1])], .017, 8, both=True)
        p, q, k = at(.12, .10), at(long - .37, .10), .46
        b.across("RAMP PANEL", "alu", [p, q, (q[0] + k * s, q[1] + k * c), (p[0] + k * s, p[1] + k * c)], y1 - .043, y1 - .037, both=True)
        p = at(hi - z0 - .16, .0)
        for w in (y1 - .16,):
            b.box("RAMP FOOT", "galv", (p[0] - .022, p[0] + .022), (w - .022, w + .022), (-b.v.frame_z + .010, p[1] - .012), .003, both=True)
            b.box("RAMP FOOT", "galv", (p[0] - .06, p[0] + .06), (w - .06, w + .06), (-b.v.frame_z + .001, -b.v.frame_z + .012), .002, both=True)
        for u in (.10, long / 2 - .13, long - .35):
            p, q = at(u, .02), at(u, .95)
            b.rod("RAMP GATE", "galv", [(p[0], y1 - .04, p[1]), (q[0], y1 - .04, q[1])], .017, 8, both=True)


def toe(b, box, half, hi):
    """The ramp's end, folded back against its inner face: a sheet with battens, a rubber lip. ``box`` = draws a piece by its distance from the outer face and its height."""
    box(.078, .112, hi - TOE + .03, hi - .004, "RAMP TOE", "alu", (-half, half), .003)
    box(.080, .110, hi - TOE, hi - TOE + .032, "RAMP TOE LIP", "rubber", (-half, half), .004)
    if b.near:                                                               # (its upper side when it lies is the one towards the ramp now: the battens stand between the ramp's)
        for z in np.arange(hi - TOE + .18, hi - .06, .20):
            box(.066, .079, z, z + .035, "RAMP BATTEN", "alu", (-half + .03, half - .03))


def reach(v) -> float:
    """Metres the ramp lies out behind the body."""
    long = min(v.ramp or 2.05, SUB + high(v) - .14 - FLOOR - .032)
    lean = slope(v.frame_z + FLOOR + .012, long)
    return round((long + TOE) * math.cos(lean) + .12, 3)


def check(v, lay):
    if v.closed_front and v.closed_front > lay.bed - 2.4:
        yield f"A closed front part of {v.closed_front:.2f} m leaves {lay.bed - v.closed_front:.2f} m for the animals; 2.40 m are the least", ("body_closed_front", "body_length")


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    out["rear"] = replace(out["rear"], closed="The rear is the ramp: nothing can be set in it")
    k = v.closed_front or 0
    for i in ("left", "right"):
        out[i] = replace(out[i], closed="" if k else "The side is open to the air: doors and windows go in a closed front part (More of the body)", kept=(P.Keep(.075 + k - .06, lay.bed, -1, 9, "the side is open to the air"),))
    return out


def says(v):
    return {"decks": 2, "gates": max(2, round(v.bed / 2.4)) - 1, "ramp": 2.05, "closed_front": 0.0}


FIELDS = (Number("decks", "Decks", 1, 3, 1, ""), Field("look", "Walls", (Option("planks", "Planks with long gaps", 3), Option("windows", "Smooth with windows", 2))),
          height(2.0, 3.0), Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Ramp down", 0))),
          Field("cargo", "Inside", (Option("straw", "Straw on the floor", 2), Option("none", "Empty", 1))), S.PLACES,
          Field("air", "Openings for air", (Option("open", "Open", 1), Option("lower", "Shut on the lowest deck", 0), Option("upper", "Shut on the highest deck", 0), Option("shut", "All shut", 0)), group=MORE),
          Number("gates", "Gates inside", 0, 4, 1, "", True, MORE), Number("ramp", "Ramp's length", 1.6, 2.4, .05, "m", True, MORE), Number("closed_front", "Closed front part", 0, 2.4, .05, "m", True, MORE))
MODULE = Body("livestock", "Livestock body", make, version=4, weight=1, fields=FIELDS, length=(4.8, 9.6, .05, 7.1), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: .8 + (.20 + .10 * decks(v)) * v.bed, asks=("bed", "frame_z", "tyres_up"), over_tyres=.10, usual=LAMPS, standing=lambda v: v.open == "rear", reach=lambda v: reach(v) if v.open == "rear" else 0.0, check=check, walls=walls, says=says)
