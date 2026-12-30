"""Checks on placed maker parts, before baking. Coordinates in m, projected areas in m².

Part indices refer to the input list, even for repeated names. No scene or mesh
is edited. A finding is a witness, not a certificate that the rest fits.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
import itertools
import math
import re

import numpy as np
from mathutils.bvhtree import BVHTree


@dataclass(frozen=True)
class Fault:
    kind: str
    parts: tuple
    names: tuple
    point: tuple
    depth: float = 0.
    area: float = 0.
    detail: str = ""
    visible: bool = True

    def rank(self):
        return (not self.visible, -self.depth * math.sqrt(self.area or .01), self.kind, self.parts)


_LINE = re.compile(r"\b(HOSE|CABLE|PIPE|ROD|RAIL|ROPE|WIRE)$")
_FIT = (("PIN", "EYE"), ("BOLT", "HOLE"), ("PIPE", "FLANGE"), ("ROD", "BARREL"),
        ("ROD", "CYLINDER"), ("RIM", "TYRE"), ("ROPE", "DRUM"), ("ROPE", "SHEAVE"))
_AXES = np.eye(3)


class _Part:
    def __init__(self, i, p):
        self.i, self.p = i, p
        self.lo, self.hi = p.V.min(0), p.V.max(0)
        self.mid = (self.lo + self.hi) / 2
        self.size = self.hi - self.lo
        self.name = p.name.upper()
        self.words = set(self.name.split())
        self.near = []

    @cached_property
    def tree(self):
        return BVHTree.FromPolygons(self.p.V.tolist(), self.p.T.tolist(), all_triangles=True)

    def spans(self, start, axis):
        """Enter/leave pairs along a ray. Discard open skins and tangencies."""
        o = start.copy()
        o[axis] = self.lo[axis] - .01
        cuts = []
        while o[axis] < self.hi[axis]:
            hit, normal, _, _ = self.tree.ray_cast(o, _AXES[axis])
            if hit is None:
                break
            if abs(normal[axis]) < 1e-4 or hit[axis] < o[axis] - .00005:
                return ()
            cuts.append(hit[axis])
            o[axis] = max(o[axis], hit[axis]) + .0001
        if len(cuts) % 2:
            return ()
        return list(zip(cuts[::2], cuts[1::2]))

    def touches(self, point, margin):
        if np.any(point < self.lo - margin) or np.any(point > self.hi + margin):
            return False
        if self.tree.find_nearest(point, margin)[0] is not None:
            return True
        return all(any(a <= point[k] <= b for a, b in self.spans(point, k)) for k in (0, 2))


def _pairs(parts, margin):
    """Sweep on the longest model axis. Keep the neighbours for end checks too."""
    k = np.ptp([p.mid for p in parts], axis=0).argmax()
    i, j = (k + 1) % 3, (k + 2) % 3
    live = []
    for p in sorted(parts, key=lambda a: a.lo[k]):
        x, y, z = p.lo[k] - margin, p.lo[i] - margin, p.lo[j] - margin
        u, v = p.hi[i] + margin, p.hi[j] + margin
        live = [a for a in live if a.hi[k] >= x]
        for a in live:
            if a.hi[i] >= y and a.hi[j] >= z and a.lo[i] <= u and a.lo[j] <= v:
                a.near.append(p)
                p.near.append(a)
                yield a, p
        live.append(p)


def _fault(kind, pieces, point, depth=0., area=0., detail=""):
    return Fault(kind, tuple(a.i for a in pieces), tuple(a.p.name for a in pieces),
                 tuple(map(float, point)), float(depth), float(area), detail)


def _overlap(a, b):
    lo, hi = np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi)
    size = hi - lo
    k = size.argmin()
    limit = .04 if a.p.node != b.p.node else .06
    if size[k] < limit or "WELD" in a.words | b.words:
        return
    if any(x in u.words and y in v.words for x, y in _FIT for u, v in ((a, b), (b, a))):
        return
    # Positive common chords on a grid through the narrowest dimension.
    # Require more than a single grazing ray. The point is inside both solids.
    i, j = (k + 1) % 3, (k + 2) % 3
    area = size[i] * size[j] / 25
    best, count = 0., 0
    q = lo.copy()
    for x, y in itertools.product((.1, .3, .5, .7, .9), repeat=2):
        q[i], q[j] = lo[i] + size[i] * x, lo[j] + size[j] * y
        spans = a.spans(q, k)
        if not spans:
            continue
        common = [(max(r, t), min(s, u)) for t, u in b.spans(q, k) for r, s in spans]
        d, mid = max(((u - t, (u + t) / 2) for t, u in common), default=(0., 0.))
        if d > .002:
            count += 1
        if d > best:
            best, point = d, q.copy()
            point[k] = mid
    if best >= limit and count >= 2:
        return _fault("overlap", (a, b), point, best, area * count)


def _ends(p):
    """Circular cap fans of kit.tube, including bent tubes and split normals."""
    if len(p.T) < 12:
        return
    tri = p.V[p.T]
    n = np.count_nonzero(np.all(tri[:, 0] == tri[-1, 0], axis=1))
    if n < 4 or 2 * n >= len(tri):
        return
    caps = tri[-2*n:].reshape(2, n, 3, 3)
    for cap in caps:
        if not np.all(cap[:, 0] == cap[0, 0]) or not np.allclose(cap[:, 1].mean(0), cap[0, 0]):
            return
    return [(c[0, 0], np.linalg.norm(c[0, 1] - c[0, 0])) for c in caps]


def _access(a, parts):
    ladder = a.name == "LADDER"
    k = np.argmin(a.size[:2])
    point = a.mid.copy()
    point[2] = a.hi[2] if ladder else a.lo[2]
    for sign in (-1, 1):
        above = point.copy()
        above[k] += sign * (a.size[k] / 2 + .12)
        above[2] += .35 if ladder else .1
        for b in parts:
            if b is a or np.any(above[:2] < b.lo[:2]) or np.any(above[:2] > b.hi[:2]):
                continue
            hit, normal, _, _ = b.tree.ray_cast(above, (0, 0, -1), .75 if ladder else .4)
            if hit is not None and abs(normal.z) > .8:
                return
    return _fault("short ladder" if ladder else "no floor", (a,), point)


def _loose(a, parts, ground):
    if a.name in ("DOOR", "CAB DOOR", "LADDER") and a.size[2] > .8:
        fault = _access(a, parts)
        if fault:
            yield fault
        return
    if _LINE.search(a.name):
        ends = _ends(a.p)
        if ends:
            for pt, radius in ends:
                if pt[2] > ground + radius and not any(b.touches(pt, radius + .015) for b in a.near):
                    yield _fault("loose end", (a,), pt)
            return
    if a.lo[2] <= ground + .02 or a.size.max() < .15:
        return
    if not a.near:
        yield _fault("unsupported", (a,), a.mid)


def inspect(parts, *, allowed=None, ground=0.):
    """One state. allowed maps an unordered pair of maker names to a reason."""
    ignore = set()
    for names, reason in (allowed or {}).items():
        if len(names) != 2 or not reason.strip():
            raise ValueError("An allowed pair needs two names and a reason")
        ignore.add(frozenset(names))
    placed = [_Part(i, p) for i, p in enumerate(parts) if len(p.T)]
    if not placed:
        return []
    out = []
    for a, b in _pairs(placed, .04):
        if frozenset((a.p.name, b.p.name)) not in ignore:
            f = _overlap(a, b)
            if f:
                out.append(f)
    for a in placed:
        out.extend(_loose(a, placed, ground))
    return sorted(out, key=Fault.rank)
