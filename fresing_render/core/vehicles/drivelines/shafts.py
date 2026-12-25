"""Propeller shafts (task 0896a): from the gearbox to every driven axle, with their joints; a long way gets bearings in the middle, hung from a beam
between the rails. In the frame's coordinates: x = 0 the first axle, z = 0 the rails' upper edge.

``shafts_from`` = the gearbox' flange (x, z); ``shafts_to`` = ((x, height of the wheels' middle below the frame), …) of the driven rear axles, front to back;
``shaft_front`` = () or (from x, y, z, to x, y, z) of the shaft to a driven front axle. Each piece of shaft turns by itself: ``shaft_1``, ``shaft_2`` …, ``shaft_front``.
"""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import Door
from ..truck_frame import Shape
from . import _draw as D

NOSE, TAIL_ = .315, -.315                                             # where an axle takes a shaft, and where it hands one on (from its middle)
FRONT_NOSE = (-.32, -.20, .015)                                       # the same of a driven front axle: x, y, above its wheels' middle (``chassis/axle.py``)


def path(v) -> list:
    """[(from, to, is there a bearing at its end)] from the gearbox back."""
    out, at = [], np.array([v.shafts_from[0], 0.0, v.shafts_from[1]])
    for q, (x, z) in enumerate(v.shafts_to):
        e = np.array([x + NOSE, 0.0, z + .015])
        way = at[0] - e[0]
        if q == 0 and way >= 2.6:                                     # no piece longer than 1.9 m: longer ones would whip
            k = max(1, math.ceil(way / 1.9) - 1)
            for i in range(1, k + 1):
                m = np.array([v.shafts_from[0] + (e[0] + 1.35 - v.shafts_from[0]) * i / k, 0.0, -.29])
                out.append((at, m, True))
                at = m
        out.append((at, e, False))
        at = np.array([x + TAIL_, 0.0, z + .015])
    return out


def shafts(v):
    b = D.Drive(v)
    b.tilt = 0
    c, n = b.c, 20 if b.c else 8
    ways = [(f"shaft_{k + 1}", a, e, held, .058) for k, (a, e, held) in enumerate(path(v))]
    if v.shaft_front:
        ways.append(("shaft_front", np.array(v.shaft_front[:3]), np.array(v.shaft_front[3:]), False, .042))
    for node, a, e, held, r in ways:
        d = (e - a) / np.linalg.norm(e - a)
        b.doors[node] = Door(tuple(float(q) for q in a), "spin", (1.0, *(float(q) for q in (-d if d[0] < 0 else d))))
        if not b.near:
            b.add(S.turned("PROPSHAFT", "chassis", [(0, 0), (r, 0), (r, float(np.linalg.norm(e - a))), (0, float(np.linalg.norm(e - a)))], a, e, 5, node=node))
            continue
        b.add(*S.shaft(a, e, r, n, c, node))
        if held:
            x, z = e[0] + .137, e[2]
            b.add(S.turned("SHAFT BEARING", "rubber", [(.055, 0), (.095, 0), (.095, .045), (.055, .045)], e + [.16, 0, 0], e, n), rbox("SHAFT BEARING", "chassis", (.06, .82, .045), (x, 0, -.232), .006, 1),
                  *[rbox("SHAFT BEARING", "chassis", (.055, .016, .09), (x, s * .098, z + .015), .004, 1) for s in (1, -1)], rbox("SHAFT BEARING", "chassis", (.055, .21, .014), (x, 0, z - .10), .004, 1))
            if c:
                b.add(S.bolts("SHAFT BEARING BOLT", "zinc", [(x, s * .080, z - .107) for s in (1, -1)], (0, 0, -1), .020, .013), S.turned("SHAFT BEARING RING", "steel", [(.095, .004), (.101, .004), (.101, .041), (.095, .041)], e + [.16, 0, 0], e, n))
    return b.done()


MODULE = Shape("shafts", "Propeller shafts", shafts, asks=("shafts_from", "shafts_to", "shaft_front", "condition"))
