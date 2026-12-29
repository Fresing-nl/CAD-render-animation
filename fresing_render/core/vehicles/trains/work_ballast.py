"""The wagon that brings the stones and empties itself (task 0907b): a tub with ribbed walls, below it chutes to both sides of each rail, each with a flap; at one end the place where a person
opens them. x = 0 the body's middle, z from the rail.

What moves: ``flap_1`` … ``flap_4`` (from left to right: outside the left rail, inside it, inside the right one, outside it; both groups of chutes together)."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ... import track_work as W
from ..kit import FRONT, SIDE, TOP, rbox, rect, revolve, rounded, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.wagons import FULL, OVER, dense
from ._kit import sized
from ._look import LIMITS, drawn
from ._wagon_goods import falling, stones
from ._works import RAIL_MAT, Works

C = "body"
RIBS = 9                                        # on a side, between the two at the ends
STREAMS = (1.12, .36, -.36, -1.12)              # where the stones come down, beside each rail
FRAMES = {"body": "body", "dark": "chassis", "red": "tap_red"}


@drawn
def ballast(v):
    s = Works(v, LIMITS["body"], 0, drop=("BOLT", "STONES LUMPS"))
    L, z, h, w = v.length / 2, v.floor, v.high, v.wide / 2
    r = v.pick(.004, 0, 0)
    now = W.HOPPER.pose(v.pose)["flap"]
    x1, xb = L - 1.05, min(2.35, v.low / 2 - .15)                    # the tub's ends above, its opening below between the bogies
    knee = z + (h - z) * .42
    s.boxes += [((2 * x1, 2 * w - .1, h - knee), (0, 0, (h + knee) / 2)), ((2 * xb, 2 * w - .3, knee - .5), (0, 0, (knee + .5) / 2))]
    fr = FRAMES[v.frame]
    under(s, v, L, w, z, fr, r)
    tub(s, v, L, w, z, h, knee, x1, xb, r)
    chutes(s, v, w, z, xb, now, r)
    ends(s, v, L, w, z, h, knee, x1, r)
    gap = (2 * x1 - .04) / (RIBS + 1)                                # the owner's mark between two ribs, the number on the sole bar
    for k in (1, -1):
        s.put(words.strip("number", .115, 1.5, (k * (v.front_x - .35), k * (w - .227), z - .145), (0, k, 0), name="SIDE NUMBER", lift=.002))
        s.logo.append((k, -k * 2.5 * gap, ((knee + h) / 2 + .135 + h - .10) / 2, gap - .22, .34, w - .009))
    return s.ready()


def under(s, v, L, w, z, fr, r):
    """The frame: two sole bars, headstocks, cross beams over the bogies, air tanks, the pipe."""
    y = w - .24
    s.slab("SOLE BAR", fr, rect(-L, z - .28, L, z, 0), SIDE, y - .012, y + .012, 0, both=True)
    if v.near:
        for zz in (z - .28, z - .012):
            s.slab("SOLE FLANGE", fr, rect(-L, y - .07, L, y + .07, 0), TOP, zz, zz + .012, 0, both=True)
    for k in (1, -1):
        s.box("HEADSTOCK", fr, tuple(sorted((k * L, k * (L - .03)))), (-w + .10, w - .10), (z - .36, z + .02), .004, 1)
        for e in (0, .75, -.75) if v.near else (0,):
            s.box("CROSS BEAM", fr, tuple(sorted((k * (v.front_x + e) - .09, k * (v.front_x + e) + .09))), (-y, y), (z - .26, z - .02), 0, 0)
        if v.near:
            s.both(M.slab("BUFFER PLATE", fr, rounded(rect(.66, .84, 1.09, 1.27, 0), .03, 3), FRONT, *sorted((k * L, k * (L + .012))), r))
            for q in (1, -1):                                         # a step and a handle on each corner
                s.ladder(k * (L - .28), w - .10, .42, z - .10, k=q, wide=.36, step=.30, mat=RAIL_MAT, tread=.14)
                s.bar("GRAB RAIL", RAIL_MAT, [(k * (L - .06), q * (w - .16), z + .10), (k * (L - .06), q * (w - .06), z + .14), (k * (L - .06), q * (w - .06), z + .80), (k * (L - .06), q * (w - .16), z + .84)], .012, spline=2)
    if v.near:
        s.put(tube("MAIN PIPE", "chassis", [(-L + .02, .30, z - .30), (-L + .5, .30, z - .16), (L - .5, .30, z - .16), (L - .02, .30, z - .30)], .020, v.pick(8, 5, 3)))
        for q in (1, -1):
            s.put(M.turned("AIR TANK", "chassis", [(0, 0), (.10, .012), (.155, .05), (.165, .10), (.165, .95), (.155, 1.0), (.10, 1.038), (0, 1.05)][::-1], v.pick(26, 14, 6)).moved(np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float), (v.rear_x + 1.70 if q > 0 else -v.rear_x - 2.75, q * .62, z - .50)))


def tub(s, v, L, w, z, h, knee, x1, xb, r):
    """Walls that stand upright above and lean in below, ends that slope down to the chutes; ribs outside, a heavy edge on top, stones inside."""
    t, yo, yb = .008, w - .012, 1.36 if w > 1.4 else w - .1
    lo = z - .10
    # upright walls and ends
    for k in (1, -1):
        s.put(M.slab("TUB SIDE", C, [(-x1, knee), (x1, knee), (x1, h), (-x1, h)], SIDE, *sorted((k * (yo - t), k * yo)), 0))
        s.put(M.slab("TUB SIDE", C, [(-x1, knee), (-xb, lo), (xb, lo), (x1, knee)], SIDE, *sorted((k * (yb - t), k * yb)), 0) if yb < yo - .05 else M.slab("TUB SIDE", C, [(-x1, knee), (-xb, lo), (xb, lo), (x1, knee)], SIDE, *sorted((k * (yo - t), k * yo)), 0))
        if yb < yo - .05:
            s.put(M.slab("TUB SIDE", C, [(k * yb, knee - .004), (k * yo, knee - .004), (k * yo, knee + .004), (k * yb, knee + .004)][::k], FRONT, -x1, x1, 0))
        s.put(M.slab("TUB END", C, [(-yo, knee), (yo, knee), (yo, h), (-yo, h)], FRONT, *sorted((k * (x1 - t), k * x1)), 0))
        a, b = (k * xb, lo), (k * x1, knee)
        n = np.array([b[1] - a[1], -(b[0] - a[0])]) / np.hypot(b[0] - a[0], b[1] - a[1]) * k * .010
        s.put(M.slab("TUB SLOPE", C, [a, b, (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1])], SIDE, -yb, yb, 0))
    if v.near:
        m = RIBS
        for x in np.linspace(-x1 + .02, x1 - .02, m + 2):
            foot = knee - .02 if abs(x) > xb else lo
            if abs(x) > xb:
                foot = float(np.interp(abs(x), [xb, x1], [lo, knee]))
            s.both(M.slab("TUB RIB", C, [(x - .05, yo - .002), (x - .032, yo + .055 - .046), (x + .032, yo + .055 - .046), (x + .05, yo - .002)], TOP, foot, h - .10, 0),
                   M.slab("TUB RIB", C, [(x - .055, w - .015), (x + .055, w - .015), (x + .055, w), (x - .055, w)], TOP, knee, h - .10, 0))
        for zz in (knee, (knee + h) / 2 + .10):
            s.both(M.slab("TUB BELT", C, rect(-x1, zz - .035, x1, zz + .035, .01, 1), SIDE, yo - .001, yo + .010, r))
        for k in (1, -1):
            for y in np.linspace(-yo + .25, yo - .25, 4):
                s.box("TUB END RIB", C, tuple(sorted((k * x1, k * (x1 + .055)))), (y - .035, y + .035), (knee, h - .06), 0, 0)
                s.put(tube("TUB STRUT", C, [(k * (x1 + .02), y, knee + .03), (k * (x1 + .02), y, z)], .035, v.pick(8, 5, 3)))
    for q in (1, -1):
        s.box("TUB RIM", C, (-x1 - .05, x1 + .05), (q * yo - .05, w + .004) if q > 0 else (-w - .004, q * yo + .05), (h - .10, h), .012, 1)
        s.box("TUB RIM", C, tuple(sorted((q * (x1 - .05), q * (x1 + .055)))), (-yo, yo), (h - .10, h), .012, 1)
    inside = "hopper_steel"
    s.put(M.slab("SADDLE", inside, [(-.70, lo), (.70, lo), (0, lo + .62)], FRONT, -xb, xb, 0))
    if v.fill > 0:
        s.put(stones(v, -x1 + .02, x1 - .02, yo - .02, knee, knee + .12 + (h + .16 - knee) * min(1, v.fill), seed=3))
        if not v.near:
            return
    elif v.near:
        s.box("TUB INSIDE", inside, (-x1 + t, x1 - t), (-yo + t, yo - t), (knee + .002, knee + .004), 0, 0)


def chutes(s, v, w, z, xb, now, r):
    """Two groups of four chutes between the bogies: slanting ducts with cheeks, each with a flap on a shaft, a lever and a small cylinder."""
    lo, top = .50, z - .10
    xs = [xb * .5, -xb * .5]
    half = xb * .5 - .10
    n = v.pick(16, 8, 5)
    G = W.HOPPER.flap
    for i, y in enumerate(STREAMS):
        k = 1 if y > 0 else -1
        out = abs(y) > .75
        f = k if out else -k                                          # the side its flap opens to
        a = .15
        up0, up1 = (k * .72, k * 1.36) if out else (k * .02, k * .70)
        o = [(y - a, lo), (y + a, lo), (max(up0, up1), top), (min(up0, up1), top)]
        for x in xs:
            for e in (-half, half) if v.near else (0,):
                s.put(M.slab("CHUTE CHEEK", "body", o, FRONT, x + e - (.006 if v.near else half), x + e + (.006 if v.near else half), 0))
            if v.near:
                for q0, q1 in ((o[0], o[3]), (o[1], o[2])):
                    s.put(M.slab("CHUTE WALL", "hopper_steel", [(q0[0] - .004, q0[1]), (q0[0] + .004, q0[1]), (q1[0] + .004, q1[1]), (q1[0] - .004, q1[1])], FRONT, x - half, x + half, 0))
        if not v.near:
            continue
        if out:
            s.put([M.slab("CHUTE RIB", "hopper_steel", [(k * (abs(o[1][0] if k > 0 else o[0][0])), lo), (k * (abs(o[1][0] if k > 0 else o[0][0]) + .04), lo), (k * 1.40, top), (k * 1.36, top)][::k], FRONT, x + e - .02, x + e + .02, 0) for x in xs for e in (-half * .5, 0, half * .5)])
        hy, hz = y - f * .16, lo + .03
        with s.move(f"flap_{i + 1}", (0, hy, hz), "x", f * G, now):
            for x in xs:
                s.put(M.slab("FLAP", "scuffed", [(hy, hz - .035), (hy + f * .33, hz - .055), (hy + f * .33, hz - .045), (hy, hz - .02)][::f], FRONT, x - half - .02, x + half + .02, 0),
                      M.slab("FLAP LEVER", "tap_yellow", [(hy - f * .03, hz - .03), (hy + f * .04, hz - .03), (hy - f * .05, hz + .17), (hy - f * .10, hz + .17)][::f], FRONT, x - half - .045, x - half - .030, 0))
            s.put(tube("FLAP SHAFT", "castiron", [(-xb + .05, hy, hz), (xb - .05, hy, hz)], .022, n))
        if v.pose == "work" and v.stream == "yes":
            for x in xs:
                s.put(falling(v, x - half + .05, x + half - .05, y + f * .06, .13, -.17, lo - .02, seed=11 + i))
    if v.near:
        for x in (-xb + .04, 0, xb - .04):                             # what holds the shafts
            s.box("CHUTE FRAME", "body", (x - .02, x + .02), (-1.34, 1.34), (top - .10, top), 0, 0)
            for y in (1.30, .02, -1.30):
                s.box("CHUTE HANGER", "body", (x - .02, x + .02), (y - .025, y + .025), (lo + .06, top - .05), 0, 0)
            s.box("CHUTE FRAME", "body", (x - .02, x + .02), (-1.34, -.86), (lo + .05, lo + .10), 0, 0, both=True)


def ends(s, v, L, w, z, h, knee, x1, r):
    """At the rear a platform with a railing, the levers of the flaps, a hand wheel, steps up to look inside; in front only the bare end."""
    if not v.near:
        s.box("PLATFORM", "galv", (-L, -x1 + .1), (-w + .12, w - .12), (z, z + .03), 0, 0)
        return
    a, b = -L + .02, -x1 - .02
    s.grating(a, b + .45, -w + .14, w - .14, z + .05)
    s.rails([(a + .03, w - .17, z + .05), (a + .03, .45, z + .05)], posts=.6, high=1.0, both=True, kick=0)
    for i, y in enumerate((.60, .36, -.36, -.60)):
        s.put(tube("FLAP HANDLE", "tap_yellow", [(b - .10, y, z + .06), (b - .13, y, z + .62), (b - .20, y, z + .92)], .013, v.pick(9, 6, 4)), tube("FLAP KNOB", "tap_red", [(b - .20, y, z + .92), (b - .222, y, z + 1.02)], .020, v.pick(10, 6, 4)), rbox("HANDLE FOOT", "chassis", (.14, .07, .10), (b - .10, y, z + .10), .006, 1))
    c = np.array([b - .16, 0, z + .95])
    ring = [c + .19 * np.array([np.cos(q) * .25, np.sin(q), np.cos(q)]) for q in np.linspace(0, 2 * np.pi, v.pick(28, 14, 8))]
    s.put(tube("HAND WHEEL", "tap_red", ring, .013, v.pick(8, 5, 4)), [tube("HAND WHEEL", "tap_red", [c, ring[int(len(ring) * q)]], .009, 6) for q in (0, .25, .5, .75)], tube("HAND WHEEL POST", "chassis", [(b - .05, 0, z + .05), (b - .05, 0, z + .95), c], .022, v.pick(10, 6, 4)))
    n = max(3, round((h - z - .5) / .33))
    for k in (1, -1):                                                  # a ladder up the end wall
        for q in np.linspace(z + .45, h - .10, n):
            s.bar("END LADDER", RAIL_MAT, [(b - .02, k * (w - .55), q), (b - .12, k * (w - .55), q), (b - .12, k * (w - .20), q), (b - .02, k * (w - .20), q)], .010, n=(7, 5, 3))
    s.put(revolve("VALVE BOX", "castiron", [(0, 0), (.10, 0), (.10, .26), (0, .28)], v.pick(18, 9, 5), "z").moved(t=(L - .45, .55, z + .02)))


FIELDS = (
    Field("pose", "Its flaps", (Option("travel", "Shut", 5), Option("work", "Open", 1)), True), Field("stream", "Stones run out", (Option("yes", "Yes, with the flaps open"), Option("no", "No")), True),
    Field("frame", "Frame's colour", (Option("body", "As the tub"), Option("dark", "Dark"), Option("red", "Red")), False))
MOVING = {f"flap_{i + 1}": f"Flap, {n}" for i, n in enumerate(("outside the left rail", "inside the left rail", "inside the right rail", "outside the right rail"))}
MODULES = (
    Body("ballast", "Hopper for ballast", ballast, version=1, weight=2, kinds=("rail_wagon",), length=(10.0, 17.0, .01, 14.6), over=2.9, belly=lambda v: v.bed - .8, holds=dense(1.0), says=("number", "mark"), mass=lambda v: .9 * v.length, moving=MOVING,
         usual={"head": "wall", "tail": "wall", "gear": "goods", "body_across": 2.95, "body_bed": 1.24, "body_top": 3.55}, **OVER, **{**sized(FULL, bed=(1.1, 1.5), top=(2.6, 4.2), fields=FIELDS), "close": True}),
)
