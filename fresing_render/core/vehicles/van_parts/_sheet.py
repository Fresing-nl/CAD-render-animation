"""A van's own sheet for the parts made for it (task 0887d; the way 0903c found for the large van).

A bumper, a lamp, a grille is cut out of the same form as the van itself, so it has the van's folds, joints and round corners, whatever stands beside it.
``On(van module, v, slot)`` = the sheet with a part's words; ``done()`` = the part from the slot's zero, thinned as the van is. Only the nose is drawn: it is
the same for every length."""
from __future__ import annotations

import copy
from dataclasses import replace
from functools import lru_cache

from .. import slots as SL, van_kit as K
from ..kit import LEVEL, SIDE, Model          # noqa: F401

END = {"old": -.30, "large_old": -.45}


class _Fine:
    def __init__(self, level):
        self.near, self.close = level in ("close", "near"), level == "close"


@lru_cache(6)
def _sheet(which, level):
    from importlib import import_module
    M = import_module(f"..vans_new.{which}", __package__)
    q = M.Rows()
    return M, K.Sheet(K.Van(_Fine(level)), M.form(q), M.pressed(q, True), END[which])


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
    """A part while it is made on the van's sheet, in the van's own coordinates as drawn. ``pair``: only the left one is drawn."""
    def __init__(self, which, v, slot, pair=False):
        self.v, self.near, self.close, self.pair = v, v.near, v.close, pair
        self.level = LEVEL[0] if LEVEL[0] in ("close", "near") else "light"
        self.M, sheet = _sheet(which, self.level)
        self.van = K.Van(v)
        self.s = s = copy.copy(sheet)
        s.S = copy.copy(s.S)
        s.S.taken, s.S.parts, s.van, s.out, s.holes = [], self.van.out, self.van, self.van.out, []
        self.out, self.lamps = self.van.out, self.van.lamps
        x, y, z = next(q for q in self.M.SLOTS if q.id == slot).at
        self.move = (-x, -y, self.M.RIDE - z)

    def left(self, c):
        """Only the left one of two."""
        return K.Cut(c.one, False)

    def take(self, c, gap=.005, r=.002):
        """What the van itself has there: a joint is left to it."""
        self.s.cut("GONE", c, gap=gap, r=r, keep=False)

    def at(self, y, z, look="front"):
        """A point of the sheet and its normal, by the drawing's (across, up)."""
        P, N = self.s.line([(y, z)], look)
        return P[0], N[0]

    def done(self) -> Model:
        most = SL.LIMIT[("close", "near", "light").index(self.level)] // (2 if self.pair else 1)
        parts = [p.moved(t=self.move) for p in fewer(self.out, self.level, most)]
        return Model(parts, None, [replace(q, at=tuple(float(a + b) for a, b in zip(q.at, self.move))) for q in self.lamps])
