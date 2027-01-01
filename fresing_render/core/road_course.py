"""A line made of straights, easing-in pieces and round pieces (task 0629e): slip roads and loops. No Blender.

A curve through clicked points (``core/path_c2``) went down to 17 m radius where a straight met a 55 m loop, so a slip road
is stored as what it is made of: ``(x, y, dir x, dir y, length, bend, bend, length, bend, bend, …)`` – where it starts and
its direction, then per piece its length (m) and its curvature at both ends (1/m, + = turning left), even in between:
0 / 0 a straight, 0 / 1/R an easing-in piece (a clothoid), 1/R / 1/R a round one.

- ``Course(data, step)`` – the same answers as ``path_c2.Line`` (``xy``, ``s``, ``t``, ``k``, ``knot_s``, ``length``, ``at``,
  ``offset``, ``tightest``, ``turns_back``), so a road reads it like any other line.
- ``bend(angle, radius, ease)`` – a bend over ``angle`` radians (+ = left) with ``ease`` m of easing in and out.
- ``shift(across, length)`` – a lane's taper: ``across`` m to the left over ``length`` m, straight again at its end.
- ``connect(items, end)`` – pieces with two straights left open (``None``), solved so that they end at a place and a
  direction. ``back(pieces)`` – the same way driven the other way and mirrored: an exit becomes an entry.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

_GX = np.array([-0.7745966692414834, 0.0, 0.7745966692414834])   # Gauss, three points
_GW = np.array([5.0, 8.0, 5.0]) / 18.0


def _headings(pieces: np.ndarray, h0: float) -> np.ndarray:
    turn = pieces[:, 0] * 0.5 * (pieces[:, 1] + pieces[:, 2])
    return h0 + np.concatenate([[0.0], np.cumsum(turn)])


def _run(pieces, x: float, y: float, h0: float, step: float, lean: bool = False):
    """(xy, s, heading, k, index of every piece's end) at points about ``step`` m apart (``lean``: a straight's two ends only)."""
    P = np.asarray(pieces, float).reshape(-1, 3)
    H = _headings(P, h0)
    L = np.maximum(P[:, 0], 0.0)
    n = np.where(L > 0, np.maximum(1, np.ceil(L / step - 1e-9)), 0).astype(np.int64)
    if lean:
        n = np.where((P[:, 1] == 0.0) & (P[:, 2] == 0.0), np.minimum(n, 1), n)
    ends = np.concatenate([[0], np.cumsum(n)])
    p = np.repeat(np.arange(len(P)), n)                       # every point's piece: all pieces in one go
    if not len(p):
        return np.array([[x, y]], float), np.zeros(1), np.array([h0], float), P[:1, 1].copy(), ends
    i = np.arange(len(p)) - ends[p]
    L_, k0, h = L[p], P[p, 1], H[p]
    dk, d = P[p, 2] - k0, L_ / n[p]
    q = (i[:, None] + 0.5 + 0.5 * _GX[None, :]) * d[:, None]           # inside every step
    hq = h[:, None] + k0[:, None] * q + dk[:, None] * q * q / (2.0 * L_[:, None])
    go = np.stack([np.einsum("ij,j", np.cos(hq), _GW), np.einsum("ij,j", np.sin(hq), _GW)], 1) * d[:, None]
    # (not ``@``: from ~3,000 rows on it wakes numpy's helper threads, which then spin through everything that follows)
    u = (i + 1) * d
    xy = np.cumsum(np.concatenate([[[x, y]], go]), axis=0)
    s0 = np.concatenate([[0.0], np.cumsum(L)])[p]
    return (xy, np.concatenate([[0.0], s0 + u]), np.concatenate([[h0], h + k0 * u + dk * u * u / (2.0 * L_)]),
            np.concatenate([P[:1, 1], k0 + dk * u / L_]), ends)


class Course:
    """The dense line of a course's numbers."""

    def __init__(self, data, step: float = 0.25):
        d = [float(v) for v in data]
        if len(d) < 7 or (len(d) - 4) % 3:
            raise ValueError("A course is a place, a direction and pieces of three numbers")
        if not all(math.isfinite(v) for v in d):
            raise ValueError("A course's numbers must be numbers")
        P = np.array(d[4:]).reshape(-1, 3)
        n = math.hypot(d[2], d[3])
        if n < 1e-9:
            raise ValueError("A course needs a direction")
        if (P[:, 0] < 0).any() or P[:, 0].sum() < 1.0:
            raise ValueError("A course's pieces need a length")
        self.closed = False
        self.xy, self.s, h, self.k, _e = _run(P, d[0], d[1], math.atan2(d[3], d[2]), step)
        self.t = np.column_stack([np.cos(h), np.sin(h)])
        self.length = float(self.s[-1])
        self.knot_s = np.array([0.0, self.length])
        self._all = np.column_stack([self.xy, self.t, self.k])
        self._per = 1.0 / np.maximum(np.diff(self.s), 1e-12)

    def turns_back(self) -> bool:
        return False

    def at(self, s):
        """Place, unit tangent and curvature at stations ``s`` (m; clipped to the line)."""
        s = np.clip(np.asarray(s, float), 0.0, self.length)
        i = np.clip(np.searchsorted(self.s, s, side="right") - 1, 0, len(self.s) - 2)      # (looked up once for all five)
        a = self._all[i]
        q = a + (self._all[i + 1] - a) * ((s - self.s[i]) * self._per[i])[..., None]
        t = q[..., 2:4]
        return q[..., :2], t / np.sqrt((t * t).sum(-1, keepdims=True)), q[..., 4]

    def offset(self, o: float) -> np.ndarray:
        return self.xy + np.column_stack([-self.t[:, 1], self.t[:, 0]]) * o

    def tightest(self) -> float:
        k = float(np.abs(self.k).max())
        return math.inf if k < 1e-12 else 1.0 / k


def straight(length: float) -> list:
    return [(float(length), 0.0, 0.0)]


def bend(angle: float, radius: float, ease: float) -> list:
    """``angle`` radians (+ = left) at ``radius`` m; the easing pieces are shorter where the bend is too short for them."""
    a, k = abs(angle), math.copysign(1.0 / radius, angle)
    e = min(ease, a * radius)
    out = [(e, 0.0, k), (a * radius - e, k, k), (e, k, 0.0)]
    return [p for p in out if p[0] > 1e-9]


def shift(across: float, length: float) -> list:
    """``across`` m to the left over a stretch that is ``length`` m long in the first direction."""
    q = 0.25
    k = 8.0 * across / (length * length)                       # (small angles; then made exact)
    L = length
    for _ in range(8):
        p = [(q * L, 0.0, k), (q * L, k, 0.0), (q * L, 0.0, -k), (q * L, -k, 0.0)]
        x, y = place(p)[:2]
        if abs(y - across) < 1e-10 and abs(x - length) < 1e-10:
            break
        k *= across / y if abs(y) > 1e-12 else 1.0
        L *= length / x
    return p


def place(pieces, x: float = 0.0, y: float = 0.0, h: float = 0.0) -> tuple:
    """(x, y, heading) at the end of ``pieces`` started at (x, y) in direction ``h``."""
    a, b, t = _end(tuple(map(tuple, pieces)))
    c, s = math.cos(h), math.sin(h)
    return x + a * c - b * s, y + a * s + b * c, h + t


@lru_cache(4096)
def _end(pieces: tuple) -> tuple:
    """``place`` from (0, 0) along x: the same few bends are asked hundreds of times while a slip road looks for room."""
    xy, _s, hh, _k, _e = _run(pieces, 0.0, 0.0, 0.0, 2.0, True)
    return float(xy[-1, 0]), float(xy[-1, 1]), float(hh[-1])


def connect(items: list, end: tuple, h: float = 0.0) -> list:
    """``items``: lists of pieces, and exactly two ``None`` = straights whose lengths are worked out so that the whole,
    started at (0, 0) in direction ``h``, ends at ``end`` (x, y). ``ValueError`` when one of them would be negative."""
    x = y = 0.0
    dirs, at = [], []
    for i, it in enumerate(items):
        if it is None:
            dirs.append((math.cos(h), math.sin(h)))
            at.append(i)
        else:
            x, y, h = place(it, x, y, h)
    (a, b), (c, d) = dirs
    den = a * d - b * c
    if abs(den) < 1e-6:
        raise ValueError("the two straights run the same way")
    ex, ey = end[0] - x, end[1] - y
    L = ((ex * d - ey * c) / den, (a * ey - b * ex) / den)
    if min(L) < -1e-9:
        raise ValueError(f"no room: a straight of {min(L):.0f} m")
    out = []
    for i, it in enumerate(items):
        out += straight(max(L[at.index(i)], 0.0)) if it is None else list(it)
    return [p for p in out if p[0] > 1e-9]


def back(pieces) -> list:
    """The same way mirrored and driven from its end to its start (left and right stay what they were)."""
    return [(L, k1, k0) for L, k0, k1 in reversed(list(pieces))]


def data(pieces, x: float, y: float, ux: float, uy: float, hand: float = 1.0) -> tuple:
    """The numbers a road stores; ``hand`` -1 = every bend the other way (driving on the left)."""
    out = [float(x), float(y), float(ux), float(uy)]
    for L, k0, k1 in pieces:
        out += [float(L), hand * float(k0), hand * float(k1)]
    return tuple(out)
