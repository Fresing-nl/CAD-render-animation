"""A boat seen from below (task 0900a; no Blender but ``mathutils``): where a yard's blocks, pads, slings and rollers find her.

    b = Boat(points, triangles, z=0.0)           # any hull – the app's or the user's own model; z = the height of her waterline
    b = Boat(…, weight=12, wide=3.1)             # what the hull does not say: her weight; how wide she is with tubes and fenders
    b = Boat.numbers(80, 14, 4.5, 2600)          # no hull yet: a plain one of this length, width, draught and weight
    b.keel                                       # [Keel]: y, from x to x, how high – one, or two of a catamaran; a yacht's is her fin
    b.low(x, y)  b.pad(x, side)  b.flat(x)       # the lowest point there · where a pad holds her · half her flat bottom

Metres and tonnes; x forward, y to port, z up, in the hull's own coordinates."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .. import hull_read
from .spec import YardError


@dataclass(frozen=True)
class Keel:
    y: float
    x0: float
    x1: float
    z: float                    # the lowest of it

    @property
    def length(self):
        return self.x1 - self.x0


class Boat:
    def __init__(self, points, triangles, z: float | None = None, weight: float | None = None, wide: float | None = None):
        V, T = np.asarray(points, float).reshape(-1, 3), np.asarray(triangles, int).reshape(-1, 3)
        try:
            h = hull_read.Hull(V, T)
            w = h.at_weight(weight) if z is None and weight else h.at(0.0 if z is None else z)
        except hull_read.HullError as e:
            raise YardError(str(e)) from None
        self.V, self.T = V, T
        self.z, self.weight = w.z, float(weight or w.weight)
        self.x0, self.x1 = float(h.lo[0]), float(h.hi[0])
        self.y0, self.y1 = float(h.lo[1]), float(h.hi[1])
        self.bottom, self.top = float(h.lo[2]), float(h.hi[2])
        self.length, self.beam = self.x1 - self.x0, self.y1 - self.y0
        self.wide = max(self.beam, wide or 0.0)                          # with tubes and fenders, when they are not in the hull
        self.draught = self.z - self.bottom                              # to the deepest point: keel and all
        self.mid = (self.x0 + self.x1) / 2
        self.cx = w.middle[0]
        self._bvh = BVHTree.FromPolygons(V.tolist(), T.tolist())
        self.keel = self._keels()
        self._cog = None

    @classmethod
    def numbers(cls, length, beam, draught, weight=None):
        from .samples import plain
        for v, name in ((length, "length"), (beam, "width"), (draught, "draught")):
            if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
                raise YardError(f"Her {name} must be a number above 0.")
        if beam > length or draught > beam * 1.5:
            raise YardError("These numbers make no boat: she is longer than wide, and not much deeper than wide.")
        V, T = plain(length, beam, draught)
        b = cls(V, T, 0.0)
        if weight:
            b.weight = float(weight)
        return b

    # ---- looking up at her
    def low(self, x, y):
        """(z, normal that looks down and out) of the lowest point of her at this place, or None."""
        p, n, _i, _d = self._bvh.ray_cast(Vector((x, y, self.bottom - 1.0)), Vector((0, 0, 1)))
        if p is None:
            return None
        n = np.array(n)
        return p[2], (n if n[2] <= 0 else -n)

    def height(self, x, y, none=None):
        got = self.low(x, y)
        return none if got is None else got[0]

    def ahead(self, z, y=0.0):
        """How far forward her stem stands at this height (from ahead of her), or her whole length."""
        p, _n, _i, _d = self._bvh.ray_cast(Vector((self.x1 + 1.0, y, z)), Vector((-1, 0, 0)))
        return self.x1 if p is None else p[0]

    def section(self, x, n=61):
        """[(y, z)] of her underside from starboard to port, up to her widest places."""
        ys = np.linspace(self.y0 + 1e-3 * self.beam, self.y1 - 1e-3 * self.beam, n)
        return [(float(y), z) for y in ys if (z := self.height(x, y)) is not None]

    # ---- keels
    def _keels(self):
        votes = []
        for f in (.35, .45, .55, .65):
            S = self.section(self.x0 + f * self.length, 81)
            if len(S) < 9:
                continue
            ys, zs = np.array(S).T
            mid = np.abs(ys - ys.mean()) < .04 * self.beam
            c = zs[mid].min() if mid.any() else self.top
            if c - zs.min() > .35 * (self.z - self.bottom):
                p = ys[(ys > ys.mean()) & (zs <= zs[ys > ys.mean()].min() + .01 * self.beam)]
                s = ys[(ys < ys.mean()) & (zs <= zs[ys < ys.mean()].min() + .01 * self.beam)]
                votes.append((p.mean(), s.mean()))
        if len(votes) >= 2:
            p, s = np.median(np.array(votes), 0)
            lines = (float(p), float(s))
        else:
            lines = (float((self.y0 + self.y1) / 2),)
        out = [k for k in (self._stretch(y) for y in lines) if k]
        if not out:
            raise YardError("No keel or flat bottom was found to stand her on.")
        return out

    def _stretch(self, y):
        """The longest straight run along ``y``; a fin that hangs far below it is the keel then."""
        n = 241
        xs = np.linspace(self.x0 + .002 * self.length, self.x1 - .002 * self.length, n)
        zs = np.array([np.nan if (z := self.height(x, y)) is None else z for x in xs])
        d = np.abs(np.diff(zs)) / (xs[1] - xs[0])
        ok = np.nan_to_num(d, nan=9.0) < .09
        runs, i = [], 0
        while i < n - 1:
            if not ok[i]:
                i += 1
                continue
            j = i
            while j < n - 1 and ok[j]:
                j += 1
            runs.append((xs[i], xs[j], float(np.nanmin(zs[i:j + 1]))))
            i = j
        runs = [r for r in runs if r[1] - r[0] >= .035 * self.length and r[2] < self.z]
        if not runs:
            return None
        best = max(runs, key=lambda r: r[1] - r[0])
        fins = [r for r in runs if r[2] < best[2] - .12 * self.draught and r[1] - r[0] >= .05 * self.length]
        if fins:
            best = max(fins, key=lambda r: r[1] - r[0])
        return Keel(y, float(best[0]), float(best[1]), best[2])

    @property
    def fin(self) -> bool:
        """Does she stand on a short keel far below her body (a sailing yacht)?"""
        return len(self.keel) == 1 and self.keel[0].length < .45 * self.length

    def flat(self, x, y=None):
        """How far her bottom stays (nearly) flat to the side of the keel line ``y``, at most to her side; 0 on a sharp keel."""
        y = self.keel[0].y if y is None else y
        z0 = self.height(x, y)
        out = 0.0
        if z0 is None:
            return 0.0
        for s in np.linspace(0, self.beam / 2, 60)[1:]:
            got = self.low(x, y + s)
            if got is None or got[0] - z0 > .012 * self.beam + .05 * s or got[1][2] > -.97:
                break
            out = float(s)
        return out

    def pad(self, x, side, lean=38.0):
        """(point, normal) where a pad holds her at the bilge or chine, side 1 = port; None where she is too sharp or not there."""
        best, y0 = None, (self.y0 + self.y1) / 2
        half = self.beam / 2
        for f in np.linspace(.18, .985, 60):
            got = self.low(x, y0 + side * f * half)
            if got is None or got[0] > self.z + .25 * self.draught:
                continue
            a = math.degrees(math.acos(min(1.0, max(-1.0, -got[1][2]))))
            if got[1][1] * side < -.05 or a > 62:                                   # looks to the middle, or a wall
                continue
            score = abs(a - lean) - 6 * f
            if best is None or score < best[0]:
                best = (score, np.array([x, y0 + side * f * half, got[0]]), got[1])
        return None if best is None else best[1:]

    def girth(self, x, top: list, n=61, points=None):
        """A sling's way round her: from one hanging point over her underside to the other, tight. ``top`` = [(y, z), (y, z)] starboard, port."""
        S = list(points or self.section(x, n))
        if not S:
            raise YardError("A sling hangs beside the boat.")
        a, e = (tuple(map(float, q)) for q in top)
        P = sorted({a, e, *S})

        def chain(pts):
            low = []
            for p in pts:
                while len(low) > 1 and (low[-1][0] - low[-2][0]) * (p[1] - low[-2][1]) - (low[-1][1] - low[-2][1]) * (p[0] - low[-2][0]) <= 0:
                    low.pop()
                low.append(p)
            return low[:-1]
        ring = chain(P) + chain(P[::-1])                                           # her convex outline with both hanging points, starboard down and round to port
        if a not in ring or e not in ring:
            raise YardError("The hooks hang lower than her deck.")
        k = ring.index(a)
        ring = ring[k:] + ring[:k]
        return ring[:ring.index(e) + 1]
