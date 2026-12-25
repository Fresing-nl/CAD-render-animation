"""What heavy trailers have at the rear (task 0884g): two wide ramps that fold double. z = 0 the bed."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..spec import Field, Number, Option
from ..trailer_chassis._kit import SIDE, Bench, Door, opened, plate, rbox
from ..trailer_frame import Thing

_LOW = (("low", "Ramps need a low bed"),)


def _parts(v):
    """(length of the ramp, its upper half, half the width of one, the middle of one)."""
    L = v.long_ or round(min(4.2, max(2.0, v.hang * 4.0)), 2)
    half = min(.62, (v.wide / 2 - .14) / 2)
    return L, half, v.wide / 2 - half - .02


def _flat(v):
    L = _parts(v)[0]
    return round(.04 + float(np.sqrt(max(0, (L + .06) ** 2 - (v.hang - .07) ** 2))) + .03, 3)


def ramps(v):
    """Wide enough for tracks and for wheels of any gauge; on the road the lower half lies folded against the upper one."""
    s, down, z = Bench(v, "body"), v.ramps == "down", v.hang
    L, half, y0 = _parts(v)
    a = L / 2                                                         # where it folds
    upper, lower = [], []
    for q in (1, -1):
        y = q * y0
        for e in np.linspace(-half + .04, half - .04, 4 if v.near else 2):
            upper.append(plate("RAMP BEAM", "body", [(s.x(.02), -.05), (s.x(.13), -.05), (s.x(.13), a - .03), (s.x(.02), a - .03)], SIDE, y + e - .02, y + e + .02, node="ramps"))
            lower.append(plate("RAMP BEAM", "body", [(s.x(.02), a + .03), (s.x(.12), a + .03), (s.x(.06), L - .02), (s.x(.02), L)], SIDE, y + e - .02, y + e + .02, node="ramp_ends"))
        upper.append(rbox("RAMP PLATE", "body", (.016, 2 * half, a - .04), (s.x(.012), y, (a - .10) / 2), .003, 0, "ramps"))
        lower.append(rbox("RAMP PLATE", "body", (.016, 2 * half, L - a - .05), (s.x(.012), y, (a + L) / 2), .003, 0, "ramp_ends"))
        for h in np.arange(.10, L - .06, .17) if v.near else ():
            if abs(h - a) > .06:
                (upper if h < a else lower).append(rbox("RAMP GRIP", "galv", (.012, 2 * half - .08, .022), (s.x(-.002), y, h), 0, 0, "ramps" if h < a else "ramp_ends"))
        s.tube("RAMP HINGE", "steel", [(.05, y - half + .03, -.06), (.05, y + half - .03, -.06)], .034, 10)
        s.tube("RAMP RAM", "chrome" if down else "steel", [(-.34, y - q * (half + .05), -.17), (.34 if down else .07, y - q * (half + .05), .02 if down else a * .7)], .034, 10)
    turn = 90 + np.degrees(np.arcsin(min(.8, (z - .06) / (L + .06))))
    doors = {"ramps": Door((s.x(.05), 0.0, -.06), "y", round(float(turn), 2)), "ramp_ends": Door((s.x(.145), 0.0, a), "y", 180.0, "ramps")}
    parts = [*upper, *lower]
    for r in parts:
        r.zone = 0
    s.add(opened(parts, doors, {"ramps": 1.0} if down else {"ramp_ends": 1.0}))
    whole = [rbox("w", "body", (.10, 2 * half, L if down else a), (s.x(.06), q * y0, (L if down else a) / 2 - .05), 0, 0, "ramps") for q in (1, -1)]
    if down:                                                          # from here they fold up: the other way round, about hinges that went along
        (px, _y, pz), t = doors["ramps"].pivot, math.radians(doors["ramps"].far)
        dx, dz = s.x(.145) - px, a - pz
        s.m.doors["ramps"] = replace(doors["ramps"], far=-doors["ramps"].far)
        s.m.doors["ramp_ends"] = Door((px + dx * math.cos(t) - dz * math.sin(t), 0.0, pz + dx * math.sin(t) + dz * math.cos(t)), "y", 180.0, "ramps")
        return s.ready((), opened(whole, doors, {"ramps": 1.0}))
    s.m.doors["ramps"], s.m.doors["ramp_ends"] = doors["ramps"], replace(doors["ramp_ends"], far=-180.0)
    return s.ready((), whole)


MODULES = (
    Thing("ramps_wide", "Wide ramps that fold double", ramps, weight=.6, where="rear", asks=("wide", "hang", "ramps"), fields=(Number("long_", "Length", 1.8, 5.0, .1, "m"),), states=(Field("ramps", "Ramps", (Option("up", "Up", 1), Option("down", "Down", 0))),),
          room=lambda v: _flat(v) if v.ramps == "down" else .26, high=lambda v: .30 if v.ramps == "down" else round(_parts(v)[0] / 2 + .02, 3), slots=("floor",), special=lambda v: v.ramps == "down", needs=_LOW,
          moving={"ramps": "Ramps", "ramp_ends": "The ends of the ramps"}),
)
