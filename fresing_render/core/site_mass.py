"""Many buildings from a map as ONE terrain stamp (study 0756 part "Many" – a prototype, never merged). No Blender.

A real place (study 0636) has hundreds to thousands of buildings. Each as its own ``workshop_site.BuildingStamp``
costs the terrain a loop over every stamp for every tile it works out, and a stamp evaluated on whole windows; and a
map building must not become a workshop part at all (SITE-API F6). ``MassStamp`` ("mass", order 80 like a building)
holds every map footprint as arrays and gives the SAME ground as one ``BuildingStamp`` per footprint, in the same
order: flat at its z over the outline grown by ``reach`` (half a wall + 1 m), blending over ``slope`` (4 m), a gravel
strip, no plants on it + 1 m.

How: a bucket index (``CELL`` m squares -> the footprints whose grown box meets the square, in list order). ``shape``
groups the points it is asked about by bucket and works out, per bucket, the distance of each point to each footprint
there at once (points x edges, then a min per footprint; even-odd inside per footprint) – the same + - * / sqrt as
``workshop_site.poly_dist`` element for element, so the result is bit for bit the per-building stamps' (tested). It
works on ANY points (the grid's, or 0598's 5 cm rows): nothing is baked into the grid (TERRAIN-API §4).

``move_one(t, sid, i, poly=, z=)`` moves one footprint: only its old and new tiles are worked out again.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import terrain as T
from . import workshop_site as S

MEMO_POINTS = 100_000 # a window this small keeps its distances from shape to paint (a tile: 4,225)
CELL = 32.0          # m: the bucket squares of the index (one tile at 0.5 m, half a tile at 1 m)
REACH = 0.15 + S.MARGIN      # a map building has no wall thickness on record: half a 0.3 m wall + the 1 m margin


def _poly_tuple(poly) -> tuple:
    try:
        pts = tuple((T._number(x, "A map building's corners"), T._number(y, "A map building's corners"))
                    for x, y in poly)
    except (TypeError, ValueError):
        raise T.TerrainError("A map building's corners must be pairs of numbers") from None
    if len(pts) < 3:
        raise T.TerrainError("A map building needs an outline of at least 3 corners")
    return pts


@T.stamp_kind("mass")
@dataclass
class MassStamp(T.Stamp):
    """Every map building of an area in one stamp: ``polys`` = one outline per building, ``levels`` = the ground's z
    under each (its floor − ``STEP_DOWN``, like ``BuildingStamp.z``); one ``reach`` / ``slope`` / ``strip`` / ``slot``
    for all."""
    polys: tuple = ()
    levels: tuple = ()
    reach: float = REACH
    slope: float = S.SLOPE
    strip: float = 0.15 + S.GRAVEL
    slot: int = 1
    id: str = "map buildings"
    order = S.ORDER_BUILDING

    # ---- the index (attributes with "_" are not settings and are not saved) -----------------------------------------
    def _grow(self) -> float:
        return max(self.reach + self.slope, self.strip + 0.6, self.reach + 1.0)      # as BuildingStamp.bounds

    def _build(self) -> None:
        n = len(self.polys)
        counts = np.array([len(p) for p in self.polys], np.int64)
        self._starts = np.zeros(n + 1, np.int64)
        np.cumsum(counts, out=self._starts[1:])
        a = np.array([c for p in self.polys for c in p], float).reshape(-1, 2)
        b = np.array([p[(k + 1) % len(p)] for p in self.polys for k in range(len(p))], float).reshape(-1, 2)
        self._E = np.concatenate([a, b], axis=1) if n else np.zeros((0, 4))          # ax, ay, bx, by per edge
        self._z = np.array(self.levels, float)
        self._box = np.array([(min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p),
                               max(y for _, y in p)) for p in self.polys], float).reshape(-1, 4)
        self._cells: dict = {}
        for i in range(n):
            for c in self._cells_of(i):
                self._cells.setdefault(c, []).append(i)
        self._arr: dict = {}
        self._memo = None

    def _cells_of(self, i: int, grow: float | None = None):
        g = self._grow() if grow is None else grow
        x0, y0, x1, y1 = self._box[i]
        return [(cx, cy) for cx in range(math.floor((x0 - g) / CELL), math.floor((x1 + g) / CELL) + 1)
                for cy in range(math.floor((y0 - g) / CELL), math.floor((y1 + g) / CELL) + 1)]

    def _cand(self, c) -> np.ndarray:
        a = self._arr.get(c)
        if a is None:
            a = self._arr[c] = np.array(sorted(self._cells.get(c, ())), np.int64)
        return a

    def rect_of(self, i: int, grow: float | None = None) -> tuple:
        g = self._grow() if grow is None else grow
        x0, y0, x1, y1 = self._box[i]
        return (x0 - g, y0 - g, x1 + g, y1 + g)

    # ---- the stamp contract --------------------------------------------------------------------------------------
    def bounds(self):
        if not len(self.polys):
            return (math.inf, math.inf, -math.inf, -math.inf)        # meets nothing
        g = self._grow()
        return (float(self._box[:, 0].min() - g), float(self._box[:, 1].min() - g),
                float(self._box[:, 2].max() + g), float(self._box[:, 3].max() + g))

    def areas(self):
        return [self.rect_of(i) for i in range(len(self.polys))]

    def _groups(self, X, Y, grow: float = 0.0):
        """(point indices, footprint indices) per bucket the points fall in. ``grow`` > 0 (keep's reach): candidates
        by their boxes grown that much more."""
        if not X.size or not len(self.polys):
            return
        cx = np.floor(X / CELL).astype(np.int64)
        cy = np.floor(Y / CELL).astype(np.int64)
        key = (cx - cx.min()) * (int(cy.max() - cy.min()) + 1) + (cy - cy.min())
        order = np.argsort(key, kind="stable")
        ks = key[order]
        cut = np.flatnonzero(np.diff(ks)) + 1
        for part in np.split(order, cut):
            if not part.size:
                continue
            c = (int(cx[part[0]]), int(cy[part[0]]))
            ring = math.ceil(grow / CELL) if grow > 0.0 else 0       # keep's reach: the buckets round it too
            if ring == 0:
                cand = self._cand(c)
            else:
                cand = np.unique(np.concatenate([self._cand((c[0] + i, c[1] + j)) for i in range(-ring, ring + 1)
                                                 for j in range(-ring, ring + 1)]))
            if cand.size:
                yield part, cand

    def _dist(self, x, y, cand):
        """(points, footprints): the distance of each point to each candidate footprint's edges, 0 inside – element
        for element the same numbers as ``workshop_site.poly_dist`` of that one footprint."""
        st = self._starts
        cols = np.concatenate([np.arange(st[i], st[i + 1]) for i in cand])
        ax, ay, bx, by = (self._E[cols, k] for k in range(4))
        X, Y = x[:, None], y[:, None]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        safe = np.where(L2 < 1e-18, 1.0, L2)
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / safe, 0.0, 1.0)
        px, py = ax + t * dx - X, ay + t * dy - Y
        d = np.sqrt(px * px + py * py)
        if (L2 < 1e-18).any():
            d = np.where(L2 < 1e-18, np.sqrt((X - ax) ** 2 + (Y - ay) ** 2), d)
        flat = ay == by
        den = np.where(flat, 1.0, by - ay)
        hit = ((ay > Y) != (by > Y)) & (X < ax + (Y - ay) * (bx - ax) / den) & ~flat
        lens = st[cand + 1] - st[cand]
        at = np.concatenate([[0], np.cumsum(lens)[:-1]])
        dmin = np.minimum.reduceat(d, at, axis=1)
        inside = np.bitwise_xor.reduceat(hit.astype(np.uint8), at, axis=1).astype(bool)
        return np.where(inside, 0.0, dmin)

    def _pairs(self, X, Y, x, y):
        """[(points, footprints, distances)] for the flattened points – kept for the next call with the very same
        X, Y (the terrain asks ``shape`` then ``paint`` of one window; a window up to ``MEMO_POINTS`` points)."""
        m = self._memo
        if m is not None and m[0] is X and m[1] is Y:
            return m[2]
        out = [(pts, cand, self._dist(x[pts], y[pts], cand)) for pts, cand in self._groups(x, y)]
        self._memo = (X, Y, out) if x.size <= MEMO_POINTS else None
        return out

    def shape(self, X, Y, H):
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        shp = np.broadcast(X, Y, H).shape
        out = np.array(np.broadcast_to(H, shp), float).reshape(-1)
        x, y = np.broadcast_to(X, shp).reshape(-1), np.broadcast_to(Y, shp).reshape(-1)
        for pts, cand, d in self._pairs(X, Y, x, y):
            k = T._fall(self.reach + self.slope, self.reach, d)
            o = out[pts]
            for j, i in enumerate(cand):                  # list order, as the per-building stamps are applied
                o = o * (1.0 - k[:, j]) + self._z[i] * k[:, j]
            out[pts] = o
        return out.reshape(shp)

    def paint(self, X, Y, W_):
        if self.slot < 0:
            return None
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        shp = W_.shape[1:]
        out = np.array(W_, float).reshape(W_.shape[0], -1)
        x, y = np.broadcast_to(X, shp).reshape(-1), np.broadcast_to(Y, shp).reshape(-1)
        for pts, cand, d in self._pairs(X, Y, x, y):
            w = T.smoothstep(self.strip + 0.4, self.strip, d)
            o = out[:, pts]
            for j in range(len(cand)):
                o = T._give(o, self.slot, w[:, j])
            out[:, pts] = o
        return out.reshape(W_.shape)

    def keep(self, X, Y, reach: float = 0.0):
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        shp = np.broadcast(X, Y).shape
        r = max(0.0, float(reach))
        out = np.ones(int(np.prod(shp)))
        x, y = np.broadcast_to(X, shp).reshape(-1), np.broadcast_to(Y, shp).reshape(-1)
        for pts, cand in self._groups(x, y, grow=r):
            k = T.smoothstep(self.reach + r, self.reach + r + 1.0, self._dist(x[pts], y[pts], cand))
            out[pts] = out[pts] * np.prod(k, axis=1)
        return out.reshape(shp)

    def check(self):
        self.polys = tuple(_poly_tuple(p) for p in self.polys)
        self.levels = tuple(T._number(v, "A map building's ground height") for v in self.levels)
        if len(self.levels) != len(self.polys):
            raise T.TerrainError("The map buildings need one ground height each")
        for k, what in (("reach", "margin"), ("slope", "slope"), ("strip", "gravel strip")):
            if T._number(getattr(self, k), f"The map buildings' {what}") < 0:
                raise T.TerrainError(f"The map buildings' {what} cannot be below 0")
        self.slot = int(T._number(self.slot, "The map buildings' paint"))
        self._build()


def move_one(t: T.Terrain, sid: str, i: int, poly=None, z: float | None = None) -> None:
    """Move (or reshape / re-level) footprint ``i`` of the mass ``sid``: only the tiles of its old and new places are
    worked out again (``move_stamp`` with all the outlines would work out every building's tiles)."""
    st = t.stamp(sid)
    if not isinstance(st, MassStamp):
        raise T.TerrainError(f"There are no map buildings '{sid}' on this terrain")
    if not (isinstance(i, int) and 0 <= i < len(st.polys)):
        raise T.TerrainError("There is no such map building")
    new = _poly_tuple(poly) if poly is not None else st.polys[i]
    nz = T._number(z, "A map building's ground height") if z is not None else st.levels[i]
    old_rect = st.rect_of(i)
    old_cells = st._cells_of(i)
    st.polys = st.polys[:i] + (new,) + st.polys[i + 1:]
    st.levels = st.levels[:i] + (nz,) + st.levels[i + 1:]
    if len(new) != st._starts[i + 1] - st._starts[i]:
        st._build()                                      # another corner count: the edge arrays are laid out again
    else:
        a = np.array(new, float)
        st._E[st._starts[i]:st._starts[i + 1]] = np.concatenate([a, np.roll(a, -1, axis=0)], axis=1)
        st._z[i] = nz
        st._box[i] = (a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max())
        for c in old_cells:
            st._cells[c].remove(i)
            st._arr.pop(c, None)
        for c in st._cells_of(i):
            st._cells.setdefault(c, []).append(i)
            st._arr.pop(c, None)
    st._memo = None
    t.refresh_areas([old_rect, st.rect_of(i)])
