"""A Real place outline (1052a/b). Metres east and north, origin at the centre of the fetch box.

box() returns west, south, east, north like real_place.rect_of. No repeated last point.
cut_line returns a list of polylines, keeping any further columns interpolated at the cuts.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def _edges(p):
    return zip(p, p[1:] + p[:1])


def _meets(a, b, c, d):
    for i in (0, 1):
        if max(a[i], b[i]) < min(c[i], d[i]) or max(c[i], d[i]) < min(a[i], b[i]):
            return False
    ab, cd = _sub(b, a), _sub(d, c)
    return (_cross(ab, _sub(c, a)) * _cross(ab, _sub(d, a)) <= 0 and
            _cross(cd, _sub(a, c)) * _cross(cd, _sub(b, c)) <= 0)


@dataclass(frozen=True)
class Shape:
    kind: str
    points: tuple = ()
    radius: float = 0.0

    def __post_init__(self):
        p = tuple((float(x), float(y)) for x, y in self.points)
        if len(p) > 1 and p[0] == p[-1]:
            p = p[:-1]
        if sum(_cross(a, b) for a, b in _edges(p)) < 0:
            p = p[::-1]
        object.__setattr__(self, "points", p)
        object.__setattr__(self, "radius", float(self.radius))

    @classmethod
    def square(cls, width, depth=None):
        x, y = width / 2, (width if depth is None else depth) / 2
        return cls("SQUARE", ((-x, -y), (x, -y), (x, y), (-x, y)))

    def box(self):
        if self.kind == "CIRCLE":
            r = self.radius
            return -r, -r, r, r
        x, y = zip(*(self.points or ((0, 0),)))
        return min(x), min(y), max(x), max(y)

    def area_m2(self):
        if self.kind == "CIRCLE":
            return math.pi * self.radius ** 2
        return sum(_cross(a, b) for a, b in _edges(self.points)) / 2

    def fault(self):
        from .real_place import SIZE_MOST
        p = self.points
        if self.kind not in ("SQUARE", "CIRCLE", "LINES") or not all(
                math.isfinite(v) for v in (self.radius, *(v for xy in p for v in xy))):
            return "Draw the area again."
        if self.kind != "CIRCLE" and len(p) < 3:
            return "Pick at least three corners."
        a, b, c, d = self.box()
        if min(c - a, d - b) < 50:
            return "Make the area at least 50 m across in both directions."
        if max(c - a, d - b) > SIZE_MOST:
            return f"Too large. Keep each side within {SIZE_MOST / 1000:g} km."
        if self.kind == "CIRCLE":
            return ""
        if self.kind == "SQUARE" and (len(p) != 4 or set(p) != {(a, b), (a, d), (c, b), (c, d)}):
            return "Draw the square again."
        for i, (u, v) in enumerate(_edges(p)):
            if u == v or _meets(p[i - 1], u, v, v) or _meets(u, v, p[i - 1], p[i - 1]):
                return "Move the corners apart so the sides do not overlap."
            for j in range(i + 2, len(p) - (i == 0)):
                if _meets(u, v, p[j], p[(j + 1) % len(p)]):
                    return "Move a corner so the lines do not cross."
        return ""

    def inside(self, x, y):
        """Boundary included. Coordinate arrays broadcast like NumPy."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        if self.kind == "CIRCLE":
            return x*x + y*y <= self.radius**2 + 1e-8
        if self.kind == "SQUARE":
            a, b, c, d = self.box()
            return (x >= a) & (x <= c) & (y >= b) & (y <= d)
        odd = np.zeros(x.shape, bool)
        edge = np.zeros_like(odd)
        for (a, b), (c, d) in _edges(self.points):
            cross = (x - a) * (d - b) - (y - b) * (c - a)
            edge |= ((abs(cross) < 1e-8) & (x >= min(a, c)) & (x <= max(a, c))
                     & (y >= min(b, d)) & (y <= max(b, d)))
            odd ^= ((y > b) != (y > d)) & ((cross < 0) == (d > b))
        return odd | edge

    def _cuts(self, a, direction):
        dx, dy = direction[:2]
        length2 = dx*dx + dy*dy
        if self.kind == "CIRCLE":
            mid = -(a[0]*dx + a[1]*dy) / length2
            r2 = (self.radius**2 - _cross(a, direction)**2 / length2) / length2
            if r2 >= 0:
                yield mid - math.sqrt(r2)
                yield mid + math.sqrt(r2)
            return
        for c, d in _edges(self.points):
            side, offset = _sub(d, c), _sub(c, a)
            det = _cross(direction, side)
            if det:
                if 0 <= _cross(offset, direction) / det <= 1:
                    yield _cross(offset, side) / det
            elif not _cross(offset, direction):
                for v in (c, d):
                    yield ((v[0]-a[0])*dx + (v[1]-a[1])*dy) / length2

    def cut_line(self, points):
        pieces, current = [], None
        p = np.asarray(points, float)
        for a, b in zip(p, p[1:]):
            v = b - a
            if not np.any(v[:2]):
                continue
            t = sorted({0., 1., *(s for s in self._cuts(a, v) if 0 < s < 1)})
            mid = a + ((np.array(t[1:]) + t[:-1]) / 2)[:, None] * v
            for lo, hi, keep in zip(t, t[1:], self.inside(*mid[:, :2].T)):
                if hi - lo < 1e-12:
                    continue
                if not keep:
                    current = None
                    continue
                if current is None:
                    current = [tuple(a + lo*v)]
                    pieces.append(current)
                current.append(tuple(a + hi*v))
        return pieces

    def to_json(self):
        return json.dumps(dict(kind=self.kind, points=self.points, radius=self.radius), allow_nan=False)


def from_json(text, width=500., depth=None):
    """Empty is the old rectangle, including its independent width and depth."""
    if not text:
        return Shape.square(width, depth)
    try:
        s = Shape(**json.loads(text))
        why = s.fault()
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError("The saved area cannot be read. Draw it again.") from None
    if why:
        raise ValueError(why)
    return s
