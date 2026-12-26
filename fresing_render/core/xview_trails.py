"""Trail lines of an exploded view (task 0480h): where each piece came from, as thin lines – no Blender.

A line runs from where a piece stands in its parent (its CAD place, or the place its moved parent carries it to) to
where the view draws it. ``Layout`` fixes the dashes of every line once (so the geometry made for a render keeps its
size from frame to frame and only its points move); ``segments`` gives the dashes' ends for the lines' ends now – a
line grows with the piece (Shown %), a dash that lies beyond the piece's present place is a point; ``prisms`` writes
each dash as a thin three-sided tube (what Cycles and EEVEE draw).
"""

from __future__ import annotations

import numpy as np

DASH_SHARE = 0.6            # a dash is this share of its period (dashed lines)
PERIOD_SHARE = 0.018        # the period of the dashes, as a share of the model's size
WIDTH_SHARE = 0.0006        # the tube's radius of a width-1 line, as a share of the model's size (~1 px at 2560)
MAX_DASHES = 400            # of one line
EPS = 1e-9


def radius(size: float, width: float = 1.0) -> float:
    """The tube's radius for a model ``size`` m across and a line ``width`` (1 = thin, 2 = twice as thick …)."""
    return max(float(size), 0.05) * WIDTH_SHARE * max(float(width), 0.1)


def line_key(together: str, offset) -> tuple:
    """Pieces that leave together (same group, same move) share one line."""
    return (together, tuple(round(float(v), 4) for v in offset))


def one_per_group(items) -> list:
    """``items``: (together, offset, payload); the first of each group of pieces that leave together, the rest of
    the pieces kept – a piece with no group is its own."""
    seen, out = set(), []
    for together, offset, payload in items:
        if together:
            k = line_key(together, offset)
            if k in seen:
                continue
            seen.add(k)
        out.append(payload)
    return out


class Layout:
    """The dashes of ``n`` lines: ``lengths`` = each line's length at 100 % (m); ``size`` = the model's size (m);
    ``dashed`` False = one tube per line."""

    def __init__(self, lengths, size: float, dashed: bool = False):
        L = np.asarray(lengths, float).reshape(-1)
        self.n = len(L)
        self.dashed = bool(dashed)
        self.period = max(float(size), 0.05) * PERIOD_SHARE
        self.dash = self.period * DASH_SHARE
        if self.dashed:
            count = np.clip(np.ceil(L / self.period).astype(int), 1, MAX_DASHES)
        else:
            count = np.ones(self.n, int)
        self.count = count
        self.line = np.repeat(np.arange(self.n), count)          # the line of each dash
        first = np.cumsum(count) - count
        self.index = np.arange(int(count.sum())) - np.repeat(first, count)      # the dash's number on its line
        self.dashes = len(self.line)

    def segments(self, start, end):
        """(starts, ends) of every dash, each (dashes, 3), for lines from ``start`` to ``end`` (each (n, 3))."""
        a = np.asarray(start, float).reshape(-1, 3)[self.line]
        b = np.asarray(end, float).reshape(-1, 3)[self.line]
        if not self.dashed:
            return a, b
        d = b - a
        length = np.linalg.norm(d, axis=1)
        u = d / np.maximum(length, EPS)[:, None]
        s0 = self.index * self.period
        s1 = np.minimum(s0 + self.dash, length)
        gone = s0 >= length - EPS                                  # beyond where the piece is now: a point
        s0 = np.where(gone, 0.0, s0)
        s1 = np.where(gone, 0.0, s1)
        return a + u * s0[:, None], a + u * s1[:, None]


def faces(m: int) -> np.ndarray:
    """(m * 3, 4) quad corner indices of ``m`` three-sided tubes of ``prisms`` (6 points each)."""
    base = np.arange(m)[:, None] * 6
    q = np.array([[0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]])
    return (base[:, None, :] + q[None, :, :]).reshape(-1, 4)


def prisms(starts, ends, rad: float) -> np.ndarray:
    """(m * 6, 3) points of ``m`` thin three-sided tubes from ``starts`` to ``ends``; a dash of no length collapses to
    a point (its tube has no width either)."""
    a = np.asarray(starts, float).reshape(-1, 3)
    b = np.asarray(ends, float).reshape(-1, 3)
    d = b - a
    length = np.linalg.norm(d, axis=1)
    u = d / np.maximum(length, EPS)[:, None]
    ref = np.where((np.abs(u[:, 2]) < 0.9)[:, None], np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 0.0]))
    p = np.cross(u, ref)
    p /= np.maximum(np.linalg.norm(p, axis=1), EPS)[:, None]
    q = np.cross(u, p)
    r = np.where(length > EPS, rad, 0.0)[:, None]
    out = np.empty((len(a), 6, 3))
    for k in range(3):
        ang = 2.0 * np.pi * k / 3.0
        off = (np.cos(ang) * p + np.sin(ang) * q) * r
        out[:, k] = a + off
        out[:, k + 3] = b + off
    return out.reshape(-1, 3)
