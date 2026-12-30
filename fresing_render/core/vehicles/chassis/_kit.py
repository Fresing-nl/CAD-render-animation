"""What the plain modules are drawn with (task 0883a; the chassis half of 0836c1's ``truck_kit.py``, in a module's own coordinates).

``Bench`` = one module while it is made: parts, lamps, boxes of the far shape. ``pair`` puts a left thing on both sides.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..kit import Model, bar, plate, rbox, revolve, rounded, tube, SIDE, TOP          # noqa: F401
from ..parts import facing, lamp_box, number_plate, round_lamp, tagged               # noqa: F401


class Bench:
    def __init__(self, v):
        self.v, self.near, self.out, self.lamps, self.boxes, self.logo, self.doors, self.far = v, v.near, [], [], [], [], {}, []

    def add(self, *parts):
        self.out += parts

    def rail(self, name, mat, pts, r, n=10):
        self.out.append(tube(name, mat, pts, r, n if self.near else 5))

    def block(self, name, mat, size, at, r=.01, seg=2, far=False):
        self.out.append(rbox(name, mat, size, at, r, seg if self.near else 1))
        if far:
            self.boxes.append((size, at))

    def pair(self, parts, lamps=()):
        self.out += [*parts, *(p.mirrored() for p in parts)]
        for q in lamps:
            fn = {"left": "right", "right": "left"}.get(q.function, q.function)
            self.lamps += [q, replace(q, name=q.name.replace(".L", ".R"), at=(q.at[0], -q.at[1], q.at[2]), aim=(q.aim[0], -q.aim[1], q.aim[2]), function=fn)]

    def lamp(self, name, lamp, kind, size, at, aim, r=.008, mat="lens_red", both=False, **kw):
        p, q = lamp_box(name, lamp, kind, size, at, aim, r, mat, **kw)
        if both:
            self.pair([p], [q])
        else:
            self.out.append(p), self.lamps.append(q)

    def done(self, zone=0) -> Model:
        if zone:
            for p in self.out:
                p.zone = p.zone or zone
        return Model(self.out, None, self.lamps, boxes=self.boxes, logo=self.logo, doors=self.doors, far=self.far)


def markers(b: Bench, xs, y, z, first=2, side=0, r=.005):
    """Amber side markers at ``xs`` on both sides (``side`` 1: only on the left)."""
    for k, x in enumerate(xs):
        if side:
            b.lamp("SIDE MARKER", f"side_{first + k}.L", "side_marker", (.11, .016, .035), (x, y, z), (0, 1, 0), r, "reflex_amber")
        else:
            b.lamp("SIDE MARKER", f"side_{first + k}.L", "side_marker", (.11, .016, .035), (x, y, z), (0, 1, 0), r, "reflex_amber", both=True)


def arc(cx, cz, r, a0, a1, n):
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in a]
