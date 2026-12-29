"""Front parts out of a van's own drawing (task 0887c): ``shape(VAN, slot, style)`` -> the ``make`` of a part.

A van of ``vans_new/`` draws its whole front with ``front(s, v, style)`` and ``face(s, v, style)``. A part is that same front with another drawing in its
own slot; of it only what lies in that slot is kept. So a joint runs where the van's own runs, whatever stands beside it. The van is drawn short: its
nose is the same for every length. Needed in the van's file: ``Rows form pressed opening front face OWN SPOT RIDE``, its ``MODULE.slots``."""
from __future__ import annotations

import copy
from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import slots as SL, van_kit as K
from ..kit import LEVEL, SIDE, Model
from ..modular import Values                                                                       # noqa: F401


class _Fine:
    def __init__(self, level):
        self.near, self.close = level in ("close", "near"), level == "close"


def _corners(section, most=5):
    """A bar's outline with its ``most`` strongest corners: from a few metres nobody sees the others."""
    P = [tuple(map(float, q)) for q in section]
    while len(P) > most:
        cut = [abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) for a, b, c in zip(P[-1:] + P[:-1], P, P[1:] + P[:1])]
        P.pop(int(np.argmin(cut)))
    return P


class _Lean(K.Sheet):
    """Draws bars with few triangles at Normal, where a part has 1,800 in all: thinning a rich one tears it."""
    def across(self, name, mat, outline, zs, section, back=.010, n=21, pair=False, short=0.0, rise=0.0):
        super().across(name, mat, outline, zs, _corners(section, 4), back, 7, pair, short, rise)

    def upright(self, name, mat, outline, ys, section, back=.03, n=5, pair=False):
        super().upright(name, mat, outline, list(ys)[::2], _corners(section, 4), back, 2, pair)

    def ring(self, o, look, n=110, *a, **k):
        return super().ring(o, look, min(n, 26), *a, **k)


@lru_cache(8)
def _sheet(van, level):
    q = van.Rows()
    return K.Sheet(K.Van(_Fine(level)), van.form(q), van.pressed(q), -2.05)


def sheet(van, v, level):
    """A fresh start on a sheet that is made once (0.3 s)."""
    s, w = copy.copy(_sheet(van, level)), K.Van(v)
    s.S = copy.copy(s.S)
    if level == "near":
        s.__class__ = _Lean
    s.S.taken, s.S.parts, s.van, s.out, s.holes = [], w.out, w, w.out, []
    return s, w


def left(p):
    """What of a part lies on the left."""
    m = p.V[p.T][:, :, 1].mean(1) > 0
    if m.all():
        return p
    if not m.any():
        return None
    use, T = np.unique(p.T[m], return_inverse=True)
    return replace(p, V=p.V[use], T=T.reshape(-1, 3), N=p.N[use] if p.N is not None else None)


def fewer(parts, level, limit):
    """``van_kit.fewer`` for one part. A part has little room and much paint in it, which keeps its folds and so may never come below the limit: what paint may be
    off grows step by step until it does."""
    if level != "close":
        parts = [p for p in parts if p.lamp or not p.name.startswith(K.SMALL if level == "near" else K.SMALL + K.FAR)]
    if K.triangles(parts) <= limit:
        return parts
    ease = [0 if p.name in K.KEEP or len(p.T) <= 12 else 1 if p.mat == "body" or p.name.startswith(K.FINE) else 4 for p in parts]
    out = parts
    for smear, turn in ((.012, .77), (.030, .70), (.080, .50), (0, -1.0)) if level == "near" else ((0, .77), (0, -1.0)) if level == "close" else ((0, -1.0),):
        steps = [K.Stairs(p, .12 if p.mat == "body" and level == "near" else .050, turn if p.mat == "body" else -1.0, smear if p.mat == "body" else 0) for p in parts]
        e, was = {"close": 2.6e-7, "near": 6.5e-6}.get(level, 1.5e-5), 0
        while e < (.3 if level == "light" else .02 if turn < 0 else 3e-5 if level == "near" else 4e-4):
            out = [q.to(e * k) if k else q.p for q, k in zip(steps, ease)]
            n = K.triangles(out)
            if n <= limit:
                return out
            e *= min(2.0, max(1.15, (n / limit) ** 1.5)) if n != was else 2.0
            was = n
    return out


def shape(van, slot, style):
    def make(v):
        level = LEVEL[0] if LEVEL[0] in ("close", "near") else "light"
        s, w = sheet(van, v, level)
        s.gone(K.Cut(K.cutter(van.opening(0), SIDE, .52, 1.7), True), False)
        look = {**van.OWN, slot: style}
        van.front(s, w, look), van.face(s, w, look)
        places = van.MODULE.slots
        one = next(q for q in places if q.id == slot)
        mine = [p for p in w.out if SL.owner(places, p) == slot]
        if one.pair:
            mine = [q for q in map(left, mine) if q is not None]
        x, y, z = van.SPOT[slot]
        at = np.array([-x, -y, van.RIDE - z])
        names = {p.lamp.rpartition(":")[0] for p in mine if p.lamp}
        limit = SL.LIMIT[("close", "near", "light").index(level)] // (2 if one.pair else 1)
        lamps = [replace(q, at=tuple(float(a + b) for a, b in zip(q.at, at))) for q in w.lamps if q.name in names]
        return Model([p.moved(t=at) for p in fewer(mine, level, limit)], None, lamps)
    return make
