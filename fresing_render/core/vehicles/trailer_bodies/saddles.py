"""Two turning beams whose saddles fit what lies on them by themselves (task 0884g): a cradle under a tube, posts close beside a beam. x = 0 the frame's front,
z = 0 the front one's bed. "The same machine with another top" (tasks/0884/REF-trailers.md): this is the top for tubes, poles, tanks and beams."""
from __future__ import annotations

import math

import numpy as np

from ..kit import circle
from ..trailer_chassis._kit import SIDE, Bench, Door, plate, prism, revolve, cross, solid             # noqa: F401
from ..trailer_frame import Body

PAD = .29                                # what the load lies on, above the bed


def reach(v):
    """Half the width between the posts: a little more than the load."""
    w = v.carried[1] if v.carried else 1.6
    return min(1.18, max(.22, w / 2 + .03))


def _cradle(s, d, r, node):
    """A round cradle: it touches a tube of radius ``r`` whose lowest point is at PAD."""
    a, r = math.radians(52 if r < .8 else 40), r + .006                # (a hair of air round the tube)
    half = min(1.16, r * math.sin(a))
    a = math.asin(min(1.0, half / r))
    arc = [(r * math.sin(q), PAD - .006 + r - r * math.cos(q)) for q in np.linspace(-a, a, 25 if s.near else 9)]
    out = [*arc, (half + .10, arc[-1][1] - .02), (half + .10, .24), (-half - .10, .24), (-half - .10, arc[0][1] - .02)]
    pad = [*[(y * 1.0, z) for y, z in arc], *[((r + .022) * math.sin(q), PAD - .006 + r - (r + .022) * math.cos(q)) for q in np.linspace(a, -a, 25 if s.near else 9)]]
    lower = [(y * (r + .022) / r, PAD - .006 + r - (PAD - .006 + r - z) * (r + .022) / r) for y, z in arc]
    out = [*lower, *out[len(arc):]]
    F = np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])                 # (y, z) across the trailer, its depth along it
    s.add(plate("SADDLE", "body", out, F, s.x(d + .11), s.x(d - .11), node=node), plate("SADDLE PAD", "rubber", pad, F, s.x(d + .125), s.x(d - .125), node=node))
    return half, arc[-1][1]


def saddles(v):
    s = Bench(v, "body")
    up = round(v.floor - v.bogie_z, 4)
    round_ = bool(v.carried and v.carried[3])
    y, h = reach(v), min(.90, max(.45, (v.carried[2] if v.carried else 1.0) * .55))
    for d, low, node in ((v.seat[0] + v.ahead, 0.0, "bolster_f"), (v.seat[1] + v.ahead, -up, "bolster_r")):
        if low:
            s.box("BOLSTER STAND", "body", (d - .40, d + .40), (-.50, .50), (min(low, 0), max(low, 0)), .02, 2)
        s.add(revolve("TURNTABLE", "steel", [(0, 0), (.52, 0), (.52, .035), (.49, .05), (0, .05)], v.pick(48, 36, 12), "z").moved(t=(s.x(d), 0, 0)))
        if s.near:
            for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                s.tube("TURNTABLE BOLT", "galv", [(d + .505 * math.cos(a), .505 * math.sin(a), .03), (d + .505 * math.cos(a), .505 * math.sin(a), .046)], .012, 6)
        s.side_plate("TURNING BEAM", "body", [(d - .17, .052), (d + .17, .052), (d + .17, .235), (d - .17, .235)], (-1.20, 1.20), both=False, node=node, bevel=.010)
        for q in (1, -1):
            s.box("BEAM END", "body", (d - .19, d + .19), (q * 1.20, q * 1.215), (.045, .245), .004, node=node)
        if round_:
            half, z = _cradle(s, d, v.carried[1] / 2, node)
            for q in (1, -1):                                         # a chain over it, pulled tight on each side
                s.box("STRAP WINCH", "galv", (d - .09, d + .09), (q * min(1.17, half + .20) - .045, q * min(1.17, half + .20) + .045), (.236, .33), .012, node=node)
            if s.near:
                r = v.carried[1] / 2
                e = min(1.17, half + .20)
                a0 = math.atan2(PAD + r - .32, e)
                dist = math.hypot(e, PAD + r - .32)
                t = math.acos(min(1.0, (r + .022) / dist)) if dist > r + .022 else 0.0
                a1 = -a0 + t                                          # where it leaves the tube, seen from its middle
                arc = [((r + .022) * math.cos(q), PAD + r + (r + .022) * math.sin(q)) for q in np.linspace(a1, math.pi - a1, 19)]
                pts = [(e, .32), *arc, (-e, .32)]
                for k in (-.05, .05):
                    s.tube("STRAP", "yellow_hose", [(d + k, p[0], p[1]) for p in pts], .014, 5, node=node)
        else:
            s.box("SADDLE PAD", "rubber", (d - .14, d + .14), (-y + .06, y - .06), (.236, PAD), .006, node=node)
            for q in (1, -1):
                s.box("SADDLE POST", "body", (d - .08, d + .08), (q * y, q * (y + .10)), (.14, PAD + h), .012, 2, node=node)
                s.box("SADDLE POST PAD", "rubber", (d - .07, d + .07), (q * (y - .018), q * y), (PAD + .06, PAD + h - .05), .004, node=node)
                s.side_plate("SADDLE POST FOOT", "body", [(d - .15, .234), (d + .15, .234), (d + .08, .40), (d - .08, .40)], (q * (y + .02), q * (y + .08)), both=False, node=node)
        s.m.doors[node] = Door((s.x(d), 0.0, 0.0), "z", 100.0)
    return s.ready([(d + v.ahead - .17, d + v.ahead + .17, 1.2, .0, .28) for d in v.seat])


def _high(v):
    if not v.carried:
        return PAD + .90
    if v.carried[3]:
        return PAD + v.carried[1] + .03
    return PAD + min(.90, max(.45, v.carried[2] * .55)) + .01


MODULE = Body("saddles", "Two turning beams with saddles that fit the load", saddles, weight=1, asks=("seat", "ahead", "floor", "bogie_z", "carried"), high=_high, width=None, closed=False, rest=PAD, dense=1.4, gives=("beam",),
              needs=(("rests", "Two turning beams need a frame with places for them"),), mass=1.1, moving={"bolster_f": "The turning beam at the front", "bolster_r": "The turning beam at the rear"})
