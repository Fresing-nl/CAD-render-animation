"""A ship that floats deeper when she is loaded (task 0890e2; no Blender): her lines are drawn once, for the water she was designed for, and only her height in the water follows her draught.

``ship_form.One`` draws bulb, stem and run about the water she floats in. A ship that is seen empty and full (a dredger, a production ship) must stay the same ship: ``Afloat(lines)`` asks
``lines`` = a ``One`` of her design draught and moves the answers up or down.
``up`` = how much higher than at her design draught she lies, metres."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .ship_form import Form, Numbers, One


class Afloat(Form):
    def __init__(self, n: Numbers, kept: float, lines=One):
        self.lines = q = lines(replace(n, draught=kept))
        self.draught, self.up = n.draught, kept - n.draught
        self.n, self.length, self.beam, self.depth, self.stern, self.bow, self.high, self.r = n, q.length, q.beam, q.depth, q.stern, q.bow, q.high, q.r
        self.why = q.why
        self.mid = q.mid
        self._water = {}

    def front(self, h):
        return self.lines.front(h)

    def half(self, x, h):
        return self.lines.half(x, h)

    def areas(self):
        if "areas" not in self._water:
            self._water["areas"] = tuple(replace(a, z=a.z + self.up) for a in self.lines.areas())
        return self._water["areas"]

    def deck(self, x):
        return self.lines.deck(x) + self.up

    def edge(self, x):
        return self.lines.edge(x)

    def side(self, x, z):
        return self.lines.side(x, z - self.up)

    def under(self, x, y):
        return self.lines.under(x, y) + self.up

    def blocks(self):
        return [(*b[:4], b[4] + self.up, b[5] + self.up) for b in self.lines.blocks()]

    def water(self, draught=None):
        return self.lines.water(self.draught if draught is None else draught)

    def solid(self, fine):
        return self.lines.solid(fine).translate([0, 0, self.up])

    def skin(self, M, angle=28.0):
        from .ship_form import painted
        return painted(self, M, angle)

    def normals(self, V):
        return self.lines.normals(np.asarray(V) - [0, 0, self.up])

    def spots(self, what, n):
        return tuple((x, y, z + self.up, r, top + self.up) for x, y, z, r, top in self.lines.spots(what, n))
