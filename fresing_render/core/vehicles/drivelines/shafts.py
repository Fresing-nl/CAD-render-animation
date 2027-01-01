"""Propeller shafts (task 0896a): from the gearbox to every driven axle, with their joints; a long way gets bearings in the middle, hung from a beam
between the rails. In the frame's coordinates: x = 0 the first axle, z = 0 the rails' upper edge.

``shafts_from`` = the gearbox' flange (x, z); ``shafts_to`` = ((x, height of the wheels' middle below the frame), …) of the driven rear axles, front to back;
``shaft_front`` = () or (transfer output, driven front stations in the same form). Each piece of shaft turns by itself: ``shaft_1``, ``shaft_2`` …, ``shaft_front``.
"""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S, driven
from ..chassis._steel import rbox
from ..kit import Door
from ..truck_frame import Shape
from . import _draw as D

NOSE = driven.NOSE
DROP = .60                      # depth of the separate transfer's low output below the frame
TOP = -.27                      # its input and rear output
OFFSET = -.80                   # its input behind the second front axle


def spans(v):
    """Yield (node, start, end, bearing, radius, source axle x, target axle x).
    A None station is fixed to the frame. Both the drawing and rig use this route.
    """
    at = np.array([v.shafts_from[0], 0.0, v.shafts_from[1]])
    count = 0
    if v.shaft_front:
        source, fronts = v.shaft_front
        if fronts[-1][0] < 0:                                        # free-standing transfer behind the second axle
            x = fronts[-1][0] + OFFSET
            yield "shaft_feed", at, np.array([x, 0., TOP]), False, .058, None, None
            at = np.array([x - driven.BOX_LENGTH, 0., TOP])
            source = (x, driven.FRONT_OFF, -DROP)
        start, previous = np.array(source), None
        for k, (x, z) in enumerate(reversed(fronts)):
            end = np.array([x - NOSE, driven.FRONT_OFF, z + .015])
            yield "shaft_front" if k == 0 else "shaft_front_2", start, end, False, .042, previous, x
            start, previous = end + [2 * NOSE, 0., 0.], x

    previous = None
    for x, z in v.shafts_to:
        end = np.array([x + NOSE, 0., z + .015])
        way = at[0] - end[0]
        if previous is None and way >= 2.6:
            k = max(1, math.ceil(way / 1.9) - 1)
            first = at[0]
            for i in range(1, k + 1):
                mid = np.array([first + (end[0] + 1.35 - first) * i / k, 0., -.29])
                count += 1
                yield f"shaft_{count}", at, mid, True, .058, None, None
                at = mid
        count += 1
        yield f"shaft_{count}", at, end, False, .058, previous, x
        at, previous = end - [2 * NOSE, 0., 0.], x


def shafts(v):
    b = D.Drive(v)
    b.tilt = 0
    c, n = b.c, 20 if b.c else 8
    if v.shaft_front and v.shaft_front[1][-1][0] < 0:
        driven.transfer_box(b, v.shaft_front[1][-1][0] + OFFSET, TOP, DROP)
    for node, a, e, held, r, _, target in spans(v):
        d = (e - a) / np.linalg.norm(e - a)
        b.doors[node] = Door(tuple(float(q) for q in a), "spin", (1.0, *(float(q) for q in (-d if d[0] < 0 else d))))
        if not b.near:
            b.add(S.turned("PROPSHAFT", "chassis", [(0, 0), (r, 0), (r, float(np.linalg.norm(e - a))), (0, float(np.linalg.norm(e - a)))], a, e, 5, node=node))
            continue
        socket = node + ".end" if target is not None else ""
        if socket:
            b.doors[socket] = Door(tuple(float(q) for q in e), "spin", b.doors[node].far)
        b.add(*S.shaft(a, e, r, n, c, node, socket))
        if held:
            x, z = e[0] + .137, e[2]
            # Bridge the carrier above the pipe clips. The arms hang
            # from that bridge and reach right down to the retaining strap.
            b.add(S.turned("SHAFT BEARING", "rubber", [(.055, 0), (.095, 0), (.095, .045), (.055, .045)], e + [.16, 0, 0], e, n), rbox("SHAFT BEARING", "chassis", (.06, .834, .036), (x, 0, -.171), .006, 1),
                  *[rbox("SHAFT BEARING", "chassis", (.055, .016, .197), (x, s * .098, z + .0025), .004, 1) for s in (1, -1)], rbox("SHAFT BEARING", "chassis", (.055, .21, .014), (x, 0, z - .10), .004, 1))
            if c:
                b.add(S.bolts("SHAFT BEARING BOLT", "zinc", [(x, s * .080, z - .107) for s in (1, -1)], (0, 0, -1), .020, .013), S.turned("SHAFT BEARING RING", "steel", [(.095, .004), (.101, .004), (.101, .041), (.095, .041)], e + [.16, 0, 0], e, n))
    return b.done()


MODULE = Shape("shafts", "Propeller shafts", shafts, version=3, asks=("shafts_from", "shafts_to", "shaft_front", "condition"))
