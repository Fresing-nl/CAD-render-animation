"""The large van's own sheet for the parts made for it (task 0903c).

A bumper, a lamp, a strip is cut out of the same form as the van itself (``vans_new/large.py``), so it has the van's folds, joints and round
corners, whatever stands beside it. ``On(v, slot)`` = the sheet with a part's words; ``done()`` = the part from the slot's zero, thinned as the van is.
A front part needs only the nose: the van is drawn short, the nose is the same for every length."""
from __future__ import annotations

import copy
from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import slots as SL, van_kit as K
from ..kit import FRONT, LEVEL, SIDE, Model          # noqa: F401
from ..vans_new import large as LV

FITS = ("large",)
ASK = ("form",)
END = -4.893                                    # where the drawing's rear doors are at 5.99 m: the slots at the rear count from there


class _Fine:
    def __init__(self, level):
        self.near, self.close = level in ("close", "near"), level == "close"


@lru_cache(12)
def _sheet(level, wb, over, end):
    q = LV.Rows(wb, over, 0)
    van = K.Van(_Fine(level))
    return K.Sheet(van, LV.form(q), LV.pressed(q), end)


def fewer(parts, level, limit):
    """``van_kit.fewer`` for one part. A part has little room and much paint in it, which keeps its folds and so would never come below the limit: what
    paint may be off grows step by step until it does."""
    if level != "close":
        parts = [p for p in parts if p.lamp or not p.name.startswith(K.SMALL if level == "near" else K.SMALL + K.FAR)]
    if K.triangles(parts) <= limit:
        return parts
    ease = [0 if p.name in K.KEEP or len(p.T) <= 12 else 1 if p.mat == "body" or p.name.startswith(K.FINE) else 4 for p in parts]
    for smear, turn in ((.012, .77), (.030, .70), (.080, .50), (0, -1.0)) if level == "near" else ((0, .77), (0, -1.0)) if level == "close" else ((0, -1.0),):
        steps = [K.Stairs(p, .12 if p.mat == "body" and level == "near" else .050, turn if p.mat == "body" else -1.0, smear if p.mat == "body" else 0) for p in parts]
        e, was = {"close": 2.6e-7, "near": 6.5e-6}.get(level, 1.5e-5), 0
        while e < (.02 if turn < 0 else 4e-4):
            out = [q.to(e * k) if k else q.p for q, k in zip(steps, ease)]
            n = K.triangles(out)
            if n <= limit:
                return out
            e *= min(2.0, max(1.15, (n / limit) ** 1.5)) if n != was else 2.0
            was = n
    return out


class On:
    """A part while it is made on the van's sheet, in the van's own coordinates as drawn (not raised). ``pair``: only the left one is drawn."""
    def __init__(self, v, slot, wb=2.6, over=1.253, end=-2.05, pair=False, at=None):
        self.v, self.near, self.close, self.pair = v, v.near, v.close, pair
        self.level = LEVEL[0] if LEVEL[0] in ("close", "near") else "light"
        self.van = K.Van(v)
        self.s = s = copy.copy(_sheet(self.level, wb, over, end))
        s.S = copy.copy(s.S)
        s.S.taken, s.S.parts, s.van, s.out, s.holes = [], self.van.out, self.van, self.van.out, []
        self.out, self.lamps, self.tail = self.van.out, self.van.lamps, -wb - over
        x, y, z = at or LV.SPOT[slot]
        self.move = np.array([-(x - END + self.tail) if slot in ("rearbumper", "taillamps", "plateholder") else -x, -y, LV.RIDE - z])

    def left(self, c):
        """Only the left one of two."""
        return K.Cut(c.one, False)

    def full(self, o):
        """An outline seen from the side, right across the van."""
        return K.Cut(K.cutter(np.asarray(o, float), SIDE, -1.7, 1.7))

    def take(self, c, gap=.005, r=.002):
        """What the van itself has there: a joint is left to it."""
        self.s.cut("GONE", c, gap=gap, r=r, keep=False)

    def at(self, y, z, look="front"):
        """A point of the sheet and its normal, by the drawing's (across, up)."""
        P, N = self.s.line([(y, z)], look)
        return P[0], N[0]

    def done(self, limit=None, **kw) -> Model:
        level = self.level
        most = limit or SL.LIMIT[("close", "near", "light").index(level)] // (2 if self.pair else 1)
        parts = [p.moved(t=self.move) for p in fewer(self.out, level, most)]
        lamps = [replace(q, at=tuple(float(a + b) for a, b in zip(q.at, self.move))) for q in self.lamps]
        return Model(parts, None, lamps, **kw)


def front(v, slot, pair=False) -> On:
    """The nose with what lies round bumper, lamps and grille already out of it."""
    d = On(v, slot, pair=pair)
    s = d.s
    s.gone(K.Cut(K.cutter(LV.opening(0), SIDE, .52, 1.7), True), False)
    if slot != "headlamps":
        d.take(s.wrap(LV.LAMP, LV.LAMP_SIDE))
    if slot != "grille":
        d.take(s.by("front", LV.GRILLE), .004, .004)
        s.gone(s.by("front", K.sym([(0, 1.0), (.58, 1.0), (.62, 1.12), (0, 1.12)])), False)          # the hair between it and the bonnet
    d.take(LV.bonnet(s), .0045, .004)
    if slot != "headlamps":
        d.take(s.by("pair", LV.LAMP_EDGE), .001, .002)
    return d
