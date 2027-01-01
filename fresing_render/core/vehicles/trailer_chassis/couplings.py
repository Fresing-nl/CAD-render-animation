"""King pin, drawbars and the ball of a trailer behind a car (0884a; piece by piece: 0884d; more of them: 0884i)."""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..kit import circle, rounded
from ..trailer_frame import Coupling
from . import _under as U
from ._kit import SIDE, TOP, Bench, Door, bar, plate, rbox, revolve

X = U.X


def king_pin(v):
    s = Bench(v)
    s.king_pin(v.pin, -v.ahead + min(.15, v.ahead * .1), .95, max(0.0, min(.075, v.floor - v.pin - .135)))
    return s.ready()


def _eye(s, z, node="body", r=.045):
    """The eye: a ring with its bush, a neck, a flange with six bolts on the drawbar's end plate."""
    c = s.close
    if not s.near:
        s.add(revolve("DRAWBAR EYE", "steel", [(.025, -.022), (.055, -.022), (.055, .022), (.025, .022)], 8, "z", closed=True, node=node).moved(t=(0, 0, z)))
        s.tube("DRAWBAR", s.frame, [(.045, 0, z), (.34, 0, z)], r, 5, node=node)
        return
    n = 28 if c else 12
    s.add(revolve("DRAWBAR EYE", "castiron", [(.030, -.022), (.034, -.026), (.056, -.026), (.064, -.016), (.064, .016), (.056, .026), (.034, .026), (.030, .022)], n, "z", 40, node, closed=True).moved(t=(0, 0, z)),
          revolve("DRAWBAR BUSH", "steel", [(.0252, -.024), (.030, -.024), (.030, .024), (.0252, .024)], n, "z", 40, node, closed=True).moved(t=(0, 0, z)),
          S.turned("DRAWBAR NECK", "castiron", [(0, 0), (.030, 0), (.034, .04), (.040, .13), (.062, .150), (.080, .152), (.080, .172), (0, .172)], X(.052, 0, z), X(9, 0, z), 18 if c else 8, node=node),
          rbox("DRAWBAR PLATE", s.frame, (.022, .19, .17), X(.236, 0, z), .006, 1, node))
    if c:
        s.add(S.bolts("DRAWBAR BOLT", "steel", [X(.202, .062 * math.cos(a), z + .062 * math.sin(a)) for a in np.radians(np.arange(6) * 60 + 30)], (1, 0, 0), .024, .016, node))


def _tube(s, name, way, w, h, node="body", mat=None):
    """A square tube along points (d, y, z)."""
    r = .012
    a, b = h / 2, w / 2
    sec = [(-a, -b + r), (-a + r, -b), (a - r, -b), (a, -b + r), (a, b - r), (a - r, b), (-a + r, b), (-a, b - r)] if s.close else [(-a, -b), (a, -b), (a, b), (-a, b)]
    s.add(bar(name, mat or s.frame, [X(*p) for p in way], sec, (0, 0, 1.0), node, angle=30))


def _parked(s, d, z, y=.0, node="body"):
    """The hoses and the cable of a drawbar, their heads parked on a bar with lids."""
    if not s.near:
        return
    s.add(rbox("HOSE BAR", s.frame, (.012, .40, .055), X(d, y, z + .17), .003, 1, node), rbox("HOSE BAR", s.frame, (.030, .012, .19), X(d, y - .14, z + .075), .002, 1, node), rbox("HOSE BAR", s.frame, (.030, .012, .19), X(d, y + .14, z + .075), .002, 1, node))
    for q, mat in ((-.15, "red_hose"), (-.05, "black"), (.05, "black"), (.15, "yellow_hose")):
        big = mat != "black"
        s.add(S.turned("HOSE HEAD", "castiron" if big else "black", [(0, 0), (.020, 0), (.032, .012), (.032, .045), (.024, .052), (0, .052)], X(d - .008, y + q, z + .17), X(-9, y + q, z + .17), 14 if s.close else 6, node=node))
        if big:
            s.add(rbox("HOSE HEAD LID", mat, (.008, .062, .066), X(d - .064, y + q, z + .175), .003, 1, node))
        pts = [(d + .008, y + q, z + .17), (d + .10, y + q, z + .16), (d + .20, y + q * .8, z + .02 - .05), (d + .34, y + q * .6, z - .045), (d + .60, y + q * .4, z + .035)]
        s.add(S.hose("HOSE LOOP", mat, [X(*p) for p in pts], .0095 if big else .0075, 6 if s.close else 4, 5 if s.close else 2, node))


def drawbar(v):
    """An A of two beams that turns with the front axle: node "dolly", about the middle of its axles."""
    s = Bench(v)
    c, t, z = s.close, v.turns, v.pin
    _eye(s, z, "dolly")
    top = v.floor - .30
    h = min(z, top - .10)
    s.m.doors["dolly"] = Door((-t, 0.0, 0.0), "z", 90.0)
    if not s.near:
        for y in (.34, -.34):
            s.tube("DRAWBAR", s.frame, [(.30, y * .12, z), (t - .55, y * 1.5, h), (t + .2, y * 1.5, h)], .055, 5, node="dolly")
        s.add(rbox("TURNTABLE FRAME", s.frame, (1.10, 1.24, .10), (-t, 0, top - .07), .01, 1, "dolly"))
        s.add(revolve("TURNTABLE", "steel", [(.40, 0), (.55, 0), (.55, .05), (.40, .05)], 10, "z", closed=True, node="dolly").moved(t=(-t, 0, top - .02)))
        return s.ready()
    box = lambda nm, d, y, q, r=.004: s.box(nm, s.frame, d, y, q, r, node="dolly")                     # noqa: E731
    for q in (1, -1):                                                 # the A: from the plate behind the eye to its hinges on the frame
        _tube(s, "DRAWBAR", [(.24, q * .045, z), (.46, q * .085, z), (t - .72, q * .47, h)], .075, .10, "dolly")
        s.add(S.turned("DRAWBAR HINGE", "castiron", [(0, 0), (.040, 0), (.046, .006), (.046, .124), (.040, .13), (0, .13)], X(t - .70, q * .47 - .065, h), X(t - .70, 9, h), 14 if c else 7, node="dolly"),
              *[plate("DRAWBAR EAR", s.frame, rounded([(-t + .755, h - .055), (-t + .755, h + .055), (-t + .65, top - .03), (-t + .58, top - .03), (-t + .58, top - .12)], .02, 2 if c else 1), SIDE, q * .47 + e - .007, q * .47 + e + .007, 0, "dolly") for e in (-.078, .078)])
    s.add(plate("DRAWBAR GUSSET", s.frame, [(-.24, -.10), (-.24, .10), (-.62, .15), (-.62, -.15)], TOP, z + .050, z + .058, 0, "dolly"))
    _tube(s, "DRAWBAR BRACE", [(t - 1.02, -.36, (z + h) / 2), (t - 1.02, .36, (z + h) / 2)], .06, .06, "dolly")
    _parked(s, .50, z + .05, node="dolly")
    lo = top - .12                                                    # the frame that turns: two channels over the springs, two beams across
    for q in (1, -1):
        s.add(bar("TURNTABLE FRAME", s.frame, [X(t - .68, q * .60, lo + .05), X(t + .66, q * .60, lo + .05)], U.I(.10, .13, .012, .008), (0, 0, 1.0), "dolly"))
    for d in (-.66, -.36, .36, .54):
        box("TURNTABLE FRAME", (t + d - .035, t + d + .035), (-.592, .592), (lo + .012, lo + .088))
    s.add(plate("TURNTABLE PLATE", s.frame, circle(-t, 0, .60, 40 if c else 16), TOP, lo + .088, lo + .10, 0, "dolly", [circle(-t, 0, .36, 32 if c else 12)]))
    n = 48 if c else 20
    s.add(revolve("TURNTABLE", "steel", [(.44, 0), (.57, 0), (.57, .022), (.545, .026), (.545, .044), (.44, .044)], n, "z", 40, "dolly", closed=True).moved(t=(-t, 0, top - .020)),
          revolve("TURNTABLE RING", s.frame, [(.42, .034), (.53, .034), (.53, .046), (.56, .050), (.56, .080), (.42, .080)], n, "z", 40, closed=True).moved(t=(-t, 0, top - .020)))
    if c:
        s.add(S.bolts("TURNTABLE BOLT", "steel", [X(t + .555 * math.cos(a), .555 * math.sin(a), top + .002) for a in np.radians(np.arange(16) * 22.5)], (0, 0, 1), .020, .010, "dolly"),
              S.turned("GREASE NIPPLE", "steel", [(0, 0), (.007, 0), (.007, .02), (0, .024)], X(t - .57, .1, top - .008), X(-9, .1, top - .008), 6, node="dolly"))
    for q in (-.30, .30):                                             # the bed's beams rest on the upper ring
        s.box("TURNTABLE SEAT", s.frame, (t + q - .04, t + q + .04), (-.55, .55), (top + .058, top + .066), .002)
    return s.ready()


def stiff(v):
    """A drawbar that is one with the frame: the axles stand in the middle."""
    s = Bench(v)
    z, L = v.pin, v.bar_long
    _eye(s, z)
    h = v.floor - .22
    if not s.near:
        for y in (1, -1):
            s.tube("DRAWBAR", s.frame, [(.30, y * .05, z), (L * .55, y * .34, min(z, h)), (L + .35, y * .52, h - .04)], .060, 5)
        s.tube("DRAWBAR BRACE", s.frame, [(L * .55, -.34, min(z, h)), (L * .55, .34, min(z, h))], .04, 5)
        return s.ready()
    for y in (1, -1):
        _tube(s, "DRAWBAR", [(.24, y * .050, z), (.42, y * .11, z), (L * .55, y * .34, min(z, h)), (L + .35, y * .52, h - .04)], .08, .13)
        s.side_plate("DRAWBAR GUSSET", s.frame, [(L - .05, h - .10), (L + .42, h - .10), (L + .42, h + .10), (L + .25, h + .10)], sorted((y * .565, y * .573)), both=False)
    _tube(s, "DRAWBAR BRACE", [(L * .55, -.31, min(z, h)), (L * .55, .31, min(z, h))], .08, .08)
    for q in (.066, -.074):
        s.add(plate("DRAWBAR GUSSET", s.frame, [(-.24, -.095), (-.24, .095), (-.66, .19), (-.66, -.19)], TOP, z + q, z + q + .008))
    _parked(s, .50, z + .06)
    return s.ready()


def ball(v):
    """Behind a car: the head with its handle, the rubber bellow of the overrun brake, the hand brake, the thin cable for when it breaks loose."""
    s = Bench(v)
    c, z, L, h = s.close, v.pin, v.bar_long, v.floor - .10
    if not s.near:
        s.add(revolve("BALL HEAD", "steel", [(0, .055), (.032, .045), (.044, .015), (.044, -.03), (0, -.03)], 16, "z").moved(t=(0, 0, z)))
        s.box("BALL COUPLING", "steel", (.02, .26), (-.035, .035), (z - .02, z + .045), .012, 2)
        s.box("BALL HANDLE", "black", (.08, .24), (-.018, .018), (z + .05, z + .085), .010, 2)
    else:
        s.add(revolve("BALL HEAD", "galv", [(0, .052), (.024, .048), (.040, .034), (.048, .012), (.049, -.026), (.044, -.030), (.030, -.030)], 24 if c else 10, "z", 40).moved(t=(0, 0, z)))
        s.add(S.loft("BALL COUPLING", "galv", [(-q, S.ring(w, a, 4.0, 14 if c else 8, 0, z + e)) for q, w, a, e in ((.025, .040, .032, .010), (.09, .036, .034, .012), (.17, .034, .034, .012), (.235, .042, .042, .010))]))
        s.side_plate("BALL HANDLE", "black", rounded([(.02, z + .050), (.06, z + .062), (.17, z + .088), (.26, z + .094), (.262, z + .108), (.16, z + .106), (.05, z + .084), (.01, z + .064)], .008, 3 if c else 1), (-.020, .020), both=False, bevel=.004 if c else 0)
        q = np.linspace(.235, .40, 11 if c else 5)                    # the rubber bellow over the sliding tube
        s.add(S.turned("OVERRUN BELLOW", "rubber", [(0, 0)] + [(.050 if k % 2 else .040, d - .235) for k, d in enumerate(q)] + [(0, .165)], X(.235, 0, z + .008), X(9, 0, z + .008), 16 if c else 8))
        s.box("OVERRUN HOUSING", "galv", (.40, .62), (-.055, .055), (z - .055, z + .060), .010)
        s.tube("HAND BRAKE", "galv", [(.55, .068, z - .02), (.50, .068, z + .10), (.36, .068, z + .30)], .011, 8 if c else 5)
        s.tube("HAND BRAKE GRIP", "lens_red", [(.41, .068, z + .23), (.35, .068, z + .315)], .016, 8 if c else 5)
        s.add(S.turned("HAND BRAKE PIVOT", "steel", [(0, 0), (.030, 0), (.030, .024), (0, .024)], X(.55, .052, z - .02), X(.55, 9, z - .02), 12 if c else 6))
        if v.axles:
            # The overrun lever pulls one link under the axle tubes, through the equaliser at each axle.
            link = v.tyre_r - .097
            s.tube("OVERRUN LEVER", "galv", [(.55, .052, z - .02), (.60, 0, link)], .012, 8)
            s.tube("BRAKE ROD", "steel", [(.60, 0, link), (v.axles[-1] - .55, 0, link)], .008, 8)
        U.hose(s, "BREAKAWAY CABLE", "lens_red", [(.53, .075, z + .03), (.40, .10, z - .06), (.20, .08, z - .065), (.04, .055, z - .02)], .003, 5)
        U.hose(s, "PLUG CABLE", "black", [(.60, .0, z + .040), (.56, -.02, z + .10), (.50, -.075, z + .09), (.42, -.085, z + .02), (.28, -.06, z + .075)], .006, 6)
        s.add(S.turned("PLUG", "black", [(0, 0), (.012, 0), (.022, .012), (.024, .05), (.020, .055), (0, .055)], X(.30, -.06, z + .068), X(-.2, -.05, z + .16), 14 if c else 7))
        U.bolts(s, "DRAWBAR BOLT", [(d, .055, z - .030) for d in (.45, .59)], (0, 1, 0), .019, .013, both=True)
    for y in (1, -1):
        way = [(.20 if not s.near else .50, y * (.03 if not s.near else .045), z), (L, y * (v.wide * .30), h), (L + .6, y * (v.wide * .30), h)]
        if s.near:
            _tube(s, "DRAWBAR", way, .05, .07, mat="galv")
        else:
            s.tube("DRAWBAR", "galv", way, .032, 8)
    return s.ready()


MODULES = (
    Coupling("king_pin", "King pin, on a fifth wheel", king_pin, weight=9, asks=("pin", "ahead", "floor", "paint"), how="fifth_wheel", height=(.95, 1.35, 1.15), ahead=(.50, 2.00, 1.60), fold=90.0),
    Coupling("drawbar", "Drawbar that turns the front axle", drawbar, weight=2, asks=("pin", "turns", "floor", "paint"), how="drawbar", height=(.40, 1.05, .82), ahead=(1.00, 4.00, 1.75), turns=True, fold=70.0, needs=(("-light", "A front axle that turns needs a heavier frame than this light bed"),)),
    Coupling("bar", "Stiff drawbar, axles in the middle", stiff, weight=2, asks=("pin", "bar_long", "floor", "paint"), how="drawbar", height=(.35, 1.05, .82), ahead=(1.20, 5.00, 2.20), fold=60.0),
    Coupling("ball", "Ball coupling, behind a car", ball, weight=.5, asks=("pin", "bar_long", "floor", "wide", "tyre_r", "axles"), how="ball", wide=(1.0, 2.55), needs=(("light", "Behind a car goes a light bed"),), height=(.35, .50, .42), ahead=(.80, 2.50, 1.30), fold=70.0),
)
