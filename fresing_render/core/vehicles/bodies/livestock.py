"""Livestock body: one to three decks, long openings for air, a ramp at the rear with its side gates (task 0883g). Without animals."""
from __future__ import annotations

import math

import numpy as np

from ..kit import rect
from ..truck_frame import Body, Field, Number, Option
from ._closed import FLOOR, SUB, W, Closed, base, bearing, front, height, rear_frame, roof, tape

USUAL = 2.70
LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}


def high(v):
    return v.height or USUAL


def decks(v):
    return int(v.decks or 2)


def make(v):
    b = Closed(v, high(v))
    n, down = decks(v), v.open in ("rear", "all")
    base(b, floor="alu")
    front(b)
    roof(b)
    z0, z1 = FLOOR + .03, b.top - .135
    levels = [FLOOR + (z1 - FLOOR) * k / n for k in range(n)]
    a, e, h = .075, b.L - .105, b.h
    posts = np.linspace(a, e, max(3, round(b.L / (1.05 if v.look == "planks" else 1.30))) + 1)
    for k, z in enumerate(levels):
        up = (levels + [z1])[k + 1]
        tall = up - z
        lo, hi = z + tall * .50, up - .10                                    # the open band of this deck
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
            b.box("DECK", "alu", (.06, e), (-h + .05, h - .05), (z - .05, z), .004)
            b.box("DECK EDGE", "alu", (a, e), (h - .012, h + .004), (z - .055, z + .012), .005, both=True)
    if v.look == "planks" and b.near:
        for d in posts[1:-1]:
            b.box("SIDE POST", "alu", (d - .032, d + .032), (h - .012, h + .001), (.212, z1), .005, both=True)
            b.rivets([(d + s, h + .001, z) for z in np.arange(.30, z1 - .05, .15) for s in (-.02, .02)], .005)
    if b.near:                                                               # gates inside, seen through the openings
        for d in np.linspace(a, e, max(2, round(b.L / 2.4)) + 1)[1:-1]:
            for z, up in zip(levels, [*levels[1:], z1]):
                for q in (.25, .55, .85):
                    b.rod("GATE", "galv", [(d, -h + .06, z + (up - z) * q), (d, h - .06, z + (up - z) * q)], .014, 6)
        b.box("STRAW", "yellow_hose", (.10, e - .05), (-h + .07, h - .07), (FLOOR, FLOOR + .03), 0, seg=0) if v.cargo == "straw" else None
    fr = rear_frame(b, sill=.15, head=.14, buffer=False)
    ramp(b, fr, down, levels, z1)
    tape(b, h - .008 if v.look == "planks" else h - .0105, .235, wall=h - .0085)
    return b.finish(logo=False)


def ramp(b, fr, down, levels, z1):
    """The rear wall is the ramp: it folds down on its hinge at the floor; cross battens, and a gate on each side that swings out."""
    L, (y1, z0, zt) = b.L, fr
    hi = min(zt - .02, z0 + 2.05)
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
        for z in (z0 + .55, z0 + 1.10, z0 + 1.65):
            b.box("RAMP RIB", "alu", (L - .010, L + .006), (-y1 + .07, y1 - .07), (z - .030, z + .030), .006, node=node)
        for y in (-.75, 0, .75):
            b.rod("RAMP HINGE", "steel", [(L - .02, y - .10, z0 - .006), (L - .02, y + .10, z0 - .006)], .018, 10)
        for s in (1, -1):
            b.box("RAMP CATCH", "galv", (L + .002, L + .030), (s * (y1 + .010) - .030, s * (y1 + .010) + .030), (hi - .22, hi - .06), .008)
            b.rod("RAMP SPRING", "black", [(L - .16, s * (y1 - .04), z0 + 1.10), (L - .16, s * (y1 - .04), z0 + .55)], .026, 10)
    drop = z0 + (b.v.frame_z)                                                # how high the hinge stands above the road
    b.hinge(node, (L - .02, 0, z0), "y", 90 + math.degrees(math.asin(min(.95, (drop - .03) / (hi - z0)))), 1.0 if down else 0.0)
    if zt - hi > .12:                                                        # above the ramp: a pair of small doors
        b.box("REAR DOOR TOP", "body", (L - .042, L - .010), (.006, y1 - .010), (hi + .02, zt - .010), .006, both=True, zone=2)
        if b.near:
            for z in (hi + .10, zt - .10):
                b.box("BOX HINGE", "galv", (L - .010, L + .006), (y1 - .20, y1 + .03), (z - .024, z + .024), .004, both=True)
            b.rod("LOCK BAR", "galv", [(L + .010, .12, hi + .0), (L + .010, .12, zt + .02)], .0125, 8, both=True)
    if down:                                                                 # the gates that keep them on the ramp
        slope = math.asin(min(.95, (drop - .03) / (hi - z0)))
        c, s = math.cos(slope), math.sin(slope)
        at = lambda u, w: (L + u * c + w * s, z0 - u * s + w * c)            # noqa: E731
        for w in (.30, .62, .95):
            p, q = at(.10, w), at(1.70, w)
            b.rod("RAMP GATE", "galv", [(p[0], y1 - .04, p[1]), (q[0], y1 - .04, q[1])], .017, 8, both=True)
        for u in (.10, .90, 1.70):
            p, q = at(u, .02), at(u, .95)
            b.rod("RAMP GATE", "galv", [(p[0], y1 - .04, p[1]), (q[0], y1 - .04, q[1])], .017, 8, both=True)


FIELDS = (Number("decks", "Decks", 1, 3, 1, ""), Field("look", "Walls", (Option("planks", "Planks with long gaps", 3), Option("windows", "Smooth with windows", 2))),
          height(2.0, 3.0), Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Ramp down", 0))),
          Field("cargo", "Inside", (Option("straw", "Straw on the floor", 2), Option("none", "Empty", 1))))
MODULE = Body("livestock", "Livestock body", make, weight=1, fields=FIELDS, length=(4.8, 9.6, .05, 7.1), high=lambda v: SUB + high(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: .8 + (.20 + .10 * decks(v)) * v.bed, asks=("bed", "frame_z", "tyres_up"), over_tyres=.10, usual=LAMPS)
