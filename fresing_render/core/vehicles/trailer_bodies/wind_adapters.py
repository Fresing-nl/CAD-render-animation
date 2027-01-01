"""Two clamps that hold a piece of a tower by its flanges (task 0884n): the tower itself is all there is between them. x = 0 the front edge, z = 0 the deck.

Read at the source (tasks/0884/REF-trailers.md): flanges from about 2.2 to 5.8 m across, 1.8 m of lift, 0.60 m of stroke, over obstacles of up to 3 m.
"""
from __future__ import annotations

import math

import numpy as np

from .. import wind_loads as W
from ..spec import Number
from ..trailer_chassis._kit import SIDE, Bench, Door, plate
from ..trailer_frame import Body, shares
from . import _wind as K

STOCK = ("tower", 28.0, 4.0, 3.4)
STANDS = .78                             # (as in trailer_chassis/wind.py: it says what the truck carries)
LOW, UP, GRIP = .45, 1.80, .20           # metres from the road to the tower's skin; how far it lifts; how far an arm is drawn in
ARMS = (90, 210, 330)


def _held(v):
    return W.made(v.held or STOCK)


def hold(q):
    return (q.at.seat[0] if q.at.seat else 0.0), round(LOW + max(W.made(q.held or STOCK).ends) / 2 - q.floor, 4)


def _clamp(s, v, face, look, t, r, z, e):
    """One clamp: ``face`` = where the flange is, ``look`` = 1 when the tower lies behind it, ``t`` = the turntable's middle, ``e`` = "f" / "r"."""
    def D(a, b):                                                      # metres away from the tower -> along the trailer
        return tuple(sorted((face - look * a, face - look * b)))
    turn, up = f"turn_{e}", f"lift_{e}"
    K.turntable(s, v, t, .56, 0.0, turn)
    far = abs(face - t) + .80
    f = min(.62, r * .42)
    s.box("CLAMP TABLE", "body", D(.62, far), (-f - .24, f + .24), (.105, .30), .014, 1, node=turn)
    for y in (f, -f):
        s.side_plate("CLAMP TABLE RIB", "body", [(face - look * .64, .30), (face - look * far, .30), (face - look * (far - .1), .36), (face - look * 1.25, .62), (face - look * .64, .62)][::look], (y + (.16 if y > 0 else -.20), y + (.20 if y > 0 else -.16)), both=False, node=turn)
        K.column(s, "CLAMP COLUMN", face - look * .86, y, .30, max(1.05, z + r * .30), (.15, .13), up, turn)
        s.tube("COLUMN BRACE", "body", [(face - look * (far - .15), y, .33), (face - look * 1.02, y, .30 + (max(1.05, z + r * .3) - .3) * .72)], .055, v.pick(20, 14, 5), node=turn)
        K.ram(s, (face - look * 1.14, y * .45, .32), (face - look * 1.14, y * .45, max(.95, z + r * .12)), .085, node=turn, rod_node=up)
    top = max(1.12, z + r * .30)
    s.box("CLAMP CARRIAGE", "body", D(.50, 1.24), (-f - .20, f + .20), (top - .10, top + .16), .014, 1, node=up)
    s.box("CLAMP CARRIAGE", "body", D(.46, .66), (-f - .20, f + .20), (z - .25, top - .08), .012, 1, node=up)
    # the head: a hub with three arms, a shoe on each that reaches behind the flange
    n = v.pick(64, 40, 12)
    s.add(K.revolve("CLAMP HUB", "body", [(0, 0), (.46, 0), (.46, .30), (.40, .34), (0, .34)] if look < 0 else [(0, -.34), (.40, -.34), (.46, -.30), (.46, 0), (0, 0)], n, "x", node=up).moved(t=(s.x(face - look * (.46 if look < 0 else .12)), 0, z)))
    inner = r - .20
    top = inner - .085 if v.level != "light" else inner * .945 - .02  # (few corners: the round hole is a little smaller there)
    for k, deg in enumerate(ARMS):
        q = math.radians(deg)
        node = f"arm_{e}{k + 1}"
        c, h = math.cos(q), math.sin(q)

        def slab(name, mat, a0, a1, r0, r1, w, nd, bevel=.008):
            """A bar along the arm: from radius r0 to r1, ``w`` = half its width, a0 … a1 away from the flange."""
            P = [(c * p - h * u, z + h * p + c * u) for p, u in ((r0, -w), (r1, -w), (r1, w), (r0, w))]
            K.across(s, name, mat, K.cs_of(P), *D(a0, a1), nd, bevel)
        slab("CLAMP ARM", "body", .16, .42, .30, max(.75, inner - .34), .17, up)
        slab("CLAMP SLIDE", "steel", .20, .38, .55, inner - .10, .11, node)
        slab("CLAMP HEAD", "body", .055, .43, inner - .24, inner + .30, .20, node, .012)
        slab("CLAMP SHOE", "body", -.17, .055, inner - .24, top, .16, node)                 # through the flange …
        slab("CLAMP HOOK", "steel", -.17, -.105, top - .005, inner + .08, .16, node)                # … and behind it
        if v.level == "light":
            s.m.doors[node] = Door((s.x(face), c * r, z + h * r), "slide", (0.0, -c * GRIP, -h * GRIP), up)
            continue
        slab("CLAMP PAD", "rubber", .002, .054, inner + .02, inner + .19, .17, node, 0)
        for u in (-.10, .10) if s.near else ():
            m = inner + .10
            K.nuts(s, "CLAMP BOLT", "steel", 1, 0, *D(.43, .47), z + h * m + c * u, .034, node, c * m - h * u)
        s.m.doors[node] = Door((s.x(face), c * r, z + h * r), "slide", (0.0, -c * GRIP, -h * GRIP), up)
    s.m.doors[turn] = Door((s.x(t), 0.0, 0.0), "z", 60.0)
    s.m.doors[up] = Door((s.x(face), 0.0, z), "slide", (0.0, 0.0, UP), turn)
    if s.near:
        s.tube("HOSE", "black", [(face - look * (far - .2), .1, .31), (face - look * 1.4, .12, .50), (face - look * 1.24, .10, z * .6 + .3), (face - look * .70, .14, z + .1)], .018, 8, node=turn)


def adapters(v):
    s, what = Bench(v, "body"), _held(v)
    a, b, k = v.seat[0] + v.ahead, v.seat[1] + v.ahead, v.front_lines
    t = (STANDS * sum(v.axles[:k]) / k if k else 0.0) + v.ahead
    _clamp(s, v, a, 1, t, what.ends[0] / 2, v.axis, "f")
    _clamp(s, v, b, -1, b + 2.35, what.ends[1] / 2, v.axis, "r")
    z = v.axis
    far = [plate("w", "body", [(-p, .1), (-q, .1), (-q, z + .5), (-p, z + .5)] if p < q else [(-q, .1), (-p, .1), (-p, z + .5), (-q, z + .5)], SIDE, -.7, .7) for p, q in ((a - 1.2, a - .1), (b + .1, b + 1.2))]
    return s.ready([(a - .43, a, .5, z - .6, z + .6), (b, b + .43, .5, z - .6, z + .6)], far, shares(MODULE, v))


_FREE = {f"arm_{e}{k}": ("grip", GRIP) for e in "fr" for k in (1, 2, 3)}
MODULE = Body("wind_adapters", "Two clamps for the flanges of a tower", adapters, weight=.1, asks=("held", "axis", "seat", "ahead", "axles", "front_lines", "floor"), needs=(("tower_ends", "They stand on two ends with nothing between them"),),
              fields=(Number("up", "Lifted, both ends", 0.0, UP, .05), Number("grip", "Arms drawn in", 0.0, GRIP, .01)), angles={"lift_f": ("up", UP), "lift_r": ("up", UP), **_FREE}, takes_along="lift_f",
              moved=lambda q, own: [("slide", (0, 0, 0), (0.0, 0.0, own["up"]))] if own.get("up") else [], hold=hold, stock=STOCK, lets=lambda own: "With its arms drawn in the clamp holds nothing: put the arms out, or take the load off" if (own.get("grip") or 0) > .02 else "", over=lambda v: 1.732 * (max(_held(v).ends) / 2 + .10) + .22, high=lambda v: max(1.28, v.axis + max(_held(v).ends) * .15 + .16, v.axis + max(_held(v).ends) / 2 + .12) + (v.up or 0.0),
              closed=False, dense=.4, mass=9.0, gives=("rings",), close=False, moving={"turn_f": "The turntable under the front clamp", "turn_r": "The turntable under the rear clamp", "lift_f": "The front clamp, lifted", "lift_r": "The rear clamp, lifted",
              **{n: f"Arm {n[-1]} of the {'front' if n[4] == 'f' else 'rear'} clamp" for n in _FREE}})
