"""The ground a wheel feels (task 0847c, study 0598 V5): fine heights under a way, and where a wheel rests on them. No Blender.

``Fine``
    Tiles of 6.4 m with a height every 5 cm, only where the vehicle comes, filled once: from any triangles
    (``triangles``: a deck, a ramp, an imported ground) and from a height function (``function``: the terrain). After that
    nothing asks the scene again. Neighbouring tiles share their border, so there is no seam.
Levels
    A way may pass under a bridge and later go over it. A tile holds one layer per level the way has there, and a layer takes
    only what lies at or below the way's own height + ``climb`` (as ``blender/drive.Underfoot`` looks for its ground).
``Shape``, ``Growing``
    For a way nobody knows yet (task 0916b, somebody drives): an object's triangles sorted by place, and small tiles of ``Fine`` laid
    as the wheels come near. The same nodes and heights as ``Fine`` has for the whole way.
``rest``
    A wheel is no point: its round front meets a kerb long before its middle is over it. A rigid disc of its radius, as
    wide as the tyre, is laid on the heights: the centre sits as high as the highest thing under it holds it.

Metres, radians; world x, y, z up. A way = ``(xy (n, 2), z (n,))``: points in the order they are driven with their heights – one per
axle, so that only what lies under the wheels is filled. A point is
asked with the way's height there (``z``), which says the level.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

CELL = 0.05                       # m between two heights
CELLS = 128                       # per tile side: 6.4 m
MOST_TILES = 1600                 # about 100 MB; a longer way gets coarser cells (said by ``cell``)
CHUNK = 3_000_000                 # candidates looked at together
STEP_LEVEL = 1.0                  # m: heights of a way in one tile that lie further apart are two levels


NO_STEP = 0.25                    # m: the studio's own floor so much higher than the way is no step up


class Fine:
    def __init__(self, ways, reach: float, climb: float, cell: float = CELL, cells: int = CELLS):
        """``ways`` = [(xy, z)]; ``reach`` = how far from a way a wheel can touch the ground (m), ``climb`` = how far above it
        still is its ground, ``cells`` = of a tile's side (a multiple of 16)."""
        self.cells = cells
        ways = [(np.asarray(xy, float).reshape(-1, 2), np.asarray(z, float).ravel()) for xy, z in ways]
        self.reach, self.climb, self.cell = float(reach), float(climb), float(cell)
        while not self._lay(ways):
            self.cell *= 2.0

    # ------------------------------------------------------------------------------------------------ which tiles

    def _lay(self, ways) -> bool:
        size = self.size = self.cell * self.cells
        P, zp = [], []
        gap = max(size / 16, 0.4)                                      # a sample so often says which tiles a way needs
        for xy, z in ways:
            d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))] if len(xy) > 1 else np.zeros(1)
            want = np.linspace(0.0, d[-1], int(np.ceil(d[-1] / gap)) + 1)
            keep = np.r_[True, np.diff(d) > 1e-9]
            P.append(np.stack([np.interp(want, d[keep], xy[keep, a]) for a in (0, 1)], -1))
            zp.append(np.interp(want, d[keep], z[keep]))
        P, zp = np.concatenate(P), np.concatenate(zp)
        r = self.reach + 0.5 * gap + self.cell
        self.x0, self.y0 = (np.floor((P.min(0) - r) / size) * size).tolist()
        lo = np.floor((P - r - (self.x0, self.y0)) / size).astype(np.int64)
        hi = np.floor((P + r - (self.x0, self.y0)) / size).astype(np.int64)
        self.ni, self.nj = (hi.max(0) + 1).tolist()
        ti, tj, tk = _boxes(lo, hi)
        code = ti * self.nj + tj
        order = np.lexsort((zp[tk], code))
        code, tk = code[order], tk[order]
        new_tile = np.r_[True, np.diff(code) != 0]
        new = new_tile | np.r_[True, np.diff(zp[tk]) > STEP_LEVEL]
        layer = np.cumsum(new) - 1
        n = int(layer[-1]) + 1
        if n > MOST_TILES and self.cell < 1.0:
            return False
        self.tile_code = code[new]                                     # layer -> its tile
        self.ti, self.tj = self.tile_code // self.nj, self.tile_code % self.nj
        self.first = np.full(self.ni * self.nj, -1, np.int64)
        starts = np.nonzero(new_tile)[0]
        self.first[code[starts]] = layer[starts]
        self.count = np.zeros(self.ni * self.nj, np.int64)
        np.add.at(self.count, self.tile_code, 1)
        n_in = np.bincount(layer)
        self.level = np.bincount(layer, zp[tk]) / n_in                 # the way's mean height there
        # how high each layer looks: the nearest sample's height + climb, on a coarse net of every 16th node
        q = np.arange(0, self.cells + 1, 16)
        ends = np.r_[np.nonzero(new)[0], len(layer)]
        self.top = np.empty((n, len(q), len(q)), np.float32)
        self.near = np.empty((n, len(q), len(q)), np.float32)
        for a in range(n):
            s = tk[ends[a]:ends[a + 1]]
            X = self.x0 + (self.ti[a] * self.cells + q) * self.cell
            Y = self.y0 + (self.tj[a] * self.cells + q) * self.cell
            e = (X[:, None, None] - P[s, 0]) ** 2 + (Y[None, :, None] - P[s, 1]) ** 2
            m = e.argmin(-1)
            self.top[a] = zp[s][m] + self.climb
            self.near[a] = np.sqrt(np.take_along_axis(e, m[..., None], -1)[..., 0])
        self.h = np.full((n, self.cells + 1, self.cells + 1), -np.inf, np.float32)   # heights above ``level``
        return True

    def __len__(self) -> int:
        return len(self.tile_code)

    def box(self) -> tuple:
        """((x, y) low, (x, y) high) of all tiles, and the highest it looks."""
        lo = np.array([self.x0 + self.ti.min() * self.size, self.y0 + self.tj.min() * self.size])
        hi = np.array([self.x0 + (self.ti.max() + 1) * self.size, self.y0 + (self.tj.max() + 1) * self.size])
        return lo, hi, float(self.top.max())

    def touches(self, lo, hi) -> np.ndarray:
        """Which of the boxes (n, 3) low / high reach into a tile below what it looks at."""
        lo, hi = np.asarray(lo, float).reshape(-1, 3), np.asarray(hi, float).reshape(-1, 3)
        a, b, top = self.box()
        some = np.nonzero((lo[:, :2] <= b).all(1) & (hi[:, :2] >= a).all(1) & (lo[:, 2] <= top))[0]
        out = np.zeros(len(lo), bool)
        tx, ty = self.x0 + self.ti * self.size, self.y0 + self.tj * self.size
        most = self.top.max((1, 2))
        for i in some.tolist():
            out[i] = bool(((tx <= hi[i, 0]) & (tx + self.size >= lo[i, 0]) & (ty <= hi[i, 1]) & (ty + self.size >= lo[i, 1])
                           & (most >= lo[i, 2])).any())
        return out

    # ------------------------------------------------------------------------------------------------ filling

    def triangles(self, V, F, out=None) -> int:
        """The highest point of these triangles (``V`` (m, 3) world, ``F`` (t, 3)) at every node, below what a layer looks at.
        A face that looks down is no ground: where a solid sticks up higher than that, its underside does not count. (The file
        may draw it inside out: its highest face says which way is out; ``out`` = ``way_out`` of the whole object when ``F`` is only a
        part of it.) Returns how many triangles were near."""
        V, F = np.asarray(V, float).reshape(-1, 3), np.asarray(F, np.int64).reshape(-1, 3)
        if not len(F):
            return 0
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        nz = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        flat = np.abs(nz) > 1e-10
        if not flat.any():
            return 0
        high, way = out if out is not None else way_out(A, B, C, nz)
        if high > float(self.top.min()):
            flat &= nz * way > 0.0
        lo, hi = np.minimum(np.minimum(A, B), C), np.maximum(np.maximum(A, B), C)
        a, b, top = self.box()
        t = np.nonzero(flat & (lo[:, 0] <= b[0]) & (hi[:, 0] >= a[0]) & (lo[:, 1] <= b[1]) & (hi[:, 1] >= a[1])
                       & (lo[:, 2] <= top))[0]
        if not len(t):
            return 0
        org = np.array([self.x0, self.y0])
        n0 = np.ceil((lo[t, :2] - org) / self.cell - 1e-9).astype(np.int64)       # the nodes inside its box, over all tiles
        n1 = np.floor((hi[t, :2] - org) / self.cell + 1e-9).astype(np.int64)
        some = (n1 >= n0).all(1)
        t, n0, n1 = t[some], n0[some], n1[some]
        for s in range(0, len(t), 200_000):
            self._pairs(A, B, C, nz, t[s:s + 200_000], n0[s:s + 200_000], n1[s:s + 200_000])
        return len(t)

    def _pairs(self, A, B, C, nz, t, n0, n1) -> None:
        """Every triangle with every layer it reaches, then every node in both."""
        most = np.array([self.ni, self.nj]) - 1
        lo = np.clip((n0 - 1) // self.cells, 0, most)                       # (a border node belongs to both its tiles)
        hi = np.clip(n1 // self.cells, 0, most)
        ti, tj, tk = _boxes(lo, hi)
        code = ti * self.nj + tj
        on = self.first[code] >= 0
        code, tk = code[on], tk[on]
        if not len(code):
            return
        rep = np.repeat(np.arange(len(code)), self.count[code])
        nth = np.arange(len(rep)) - np.repeat(np.r_[0, np.cumsum(self.count[code])[:-1]], self.count[code])
        layer, tk = self.first[code[rep]] + nth, tk[rep]
        own = np.stack([self.ti[layer], self.tj[layer]], -1) * self.cells
        a = np.maximum(n0[tk] - own, 0)
        b = np.minimum(n1[tk] - own, self.cells)
        size = np.maximum(b - a + 1, 0).prod(1)
        some = size > 0
        layer, tk, a, b, size, own = layer[some], tk[some], a[some], b[some], size[some], own[some]
        done = 0
        total = np.cumsum(size)
        while done < len(size):
            end = max(int(np.searchsorted(total, (total[done - 1] if done else 0) + CHUNK, "right")), done + 1)
            self._nodes(A, B, C, nz, t[tk[done:end]], layer[done:end], a[done:end], b[done:end], size[done:end],
                        own[done:end])
            done = end

    def _nodes(self, A, B, C, nz, t, layer, a, b, size, own) -> None:
        p = np.repeat(np.arange(len(size)), size)
        nth = np.arange(len(p)) - np.repeat(np.r_[0, np.cumsum(size)[:-1]], size)
        wide = (b[:, 1] - a[:, 1] + 1)[p]
        i, j = a[p, 0] + nth // wide, a[p, 1] + nth % wide
        x = self.x0 + (own[p, 0] + i) * self.cell
        y = self.y0 + (own[p, 1] + j) * self.cell
        T = t[p]
        ax, ay, bx, by, cx, cy = A[T, 0], A[T, 1], B[T, 0], B[T, 1], C[T, 0], C[T, 1]
        n = nz[T]
        u = ((bx - x) * (cy - y) - (by - y) * (cx - x)) / n            # the three shares of the corners
        v = ((cx - x) * (ay - y) - (cy - y) * (ax - x)) / n
        w = 1.0 - u - v
        inside = (u >= -1e-7) & (v >= -1e-7) & (w >= -1e-7)
        i, j, L, T = i[inside], j[inside], layer[p[inside]], T[inside]
        z = u[inside] * A[T, 2] + v[inside] * B[T, 2] + w[inside] * C[T, 2]
        ok = z <= self.top[L, (i + 8) // 16, (j + 8) // 16]
        i, j, L, z = i[ok], j[ok], L[ok], z[ok]
        np.maximum.at(self.h.reshape(-1), (L * (self.cells + 1) + i) * (self.cells + 1) + j, (z - self.level[L]).astype(np.float32))

    def function(self, height, rect=None, every: int = 2) -> None:
        """Heights from ``height(x, y)`` (arrays) at every ``every``-th node, straight between them; they count at any height (the
        terrain has one level). ``rect`` = (x0, y0, x1, y1) where it has any."""
        q = np.arange(0, self.cells + 1, every)
        wide = (np.arange(self.cells + 1) + 8) // 16
        for a in range(len(self)):
            use = self.near[a][np.ix_(wide[q], wide[q])] <= self.reach + 24 * self.cell
            if not use.any():
                continue
            X = self.x0 + (self.ti[a] * self.cells + q) * self.cell
            Y = self.y0 + (self.tj[a] * self.cells + q) * self.cell
            X, Y = np.meshgrid(X, Y, indexing="ij")
            if rect is not None:
                use &= (X >= rect[0]) & (X <= rect[2]) & (Y >= rect[1]) & (Y <= rect[3])
                if not use.any():
                    continue
            H = np.full(X.shape, np.nan)
            H[use] = np.asarray(height(X[use], Y[use]), float) - self.level[a]
            for ax in (0, 1):
                H = _between(H, every, ax)
            self.h[a] = np.fmax(self.h[a], H.astype(np.float32))

    def floor(self, z: float) -> None:
        """Where nothing was found: the floor – never above what the layer looks at, and no step up from ground that lies lower (else a
        vehicle that comes to its end climbs on what it looks up to)."""
        wide = (np.arange(self.cells + 1) + 8) // 16
        for a in np.nonzero(~np.isfinite(self.h).all((1, 2)))[0].tolist():
            top = self.top[a][np.ix_(wide, wide)]
            low = np.where(z > top - self.climb + NO_STEP, top - self.climb, np.minimum(z, top)) - self.level[a]
            self.h[a] = np.where(np.isfinite(self.h[a]), self.h[a], low)

    # ------------------------------------------------------------------------------------------------ asking

    def layers(self, code, z) -> np.ndarray:
        """The layer of each tile ``code`` that belongs to a way at height ``z`` there."""
        L = self.first[code]
        many = np.nonzero(self.count[code] > 1)[0]
        if len(many):
            best = np.abs(self.level[L[many]] - z[many])
            for n in range(1, int(self.count.max())):
                has = self.count[code[many]] > n
                other = np.where(has, self.first[code[many]] + n, L[many])
                gap = np.where(has, np.abs(self.level[other] - z[many]), np.inf)
                L[many] = np.where(gap < best, other, L[many])
                best = np.minimum(best, gap)
        return L

    def height(self, x, y, z) -> np.ndarray:
        """Heights under points (same shape; ``z`` = the way's height there, it says the level)."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        shape = x.shape
        fi = np.clip((x.ravel() - self.x0) / self.cell, 0.0, self.ni * self.cells - 1e-6)
        fj = np.clip((y.ravel() - self.y0) / self.cell, 0.0, self.nj * self.cells - 1e-6)
        i, j = fi.astype(np.int64), fj.astype(np.int64)
        u, v = fi - i, fj - j
        code = (i // self.cells) * self.nj + j // self.cells
        zw = np.broadcast_to(np.asarray(z, float), shape).ravel()
        L = self.layers(code, zw)
        k = (L * (self.cells + 1) + i % self.cells) * (self.cells + 1) + j % self.cells
        h = self.h.reshape(-1)
        out = ((1 - u) * ((1 - v) * h[k] + v * h[k + 1]) + u * ((1 - v) * h[k + self.cells + 1] + v * h[k + self.cells + 2])
               + self.level[L])
        return np.where((L >= 0) & np.isfinite(out), out, zw).reshape(shape)


def way_out(A, B, C, nz) -> tuple:
    """(the highest corner, the way its highest face is wound: > 0 = anticlockwise from above) of triangles with these corners;
    ``nz`` = twice their areas on the map."""
    flat = np.abs(nz) > 1e-10
    high = np.where(flat, (A[:, 2] + B[:, 2] + C[:, 2]) / 3, -np.inf)
    steep = np.abs(nz) / (np.linalg.norm(np.cross(B - A, C - A), axis=1) + 1e-300)
    high = np.where(steep > 0.05, high, high - 1e6)                    # (an upright face says nothing)
    return float(max(A[:, 2].max(), B[:, 2].max(), C[:, 2].max())), float(nz[int(high.argmax())])


class Shape:
    """An object's triangles in the world, sorted into squares, so that a small piece of ground asks only those near it."""
    SQUARE, WIDE = 4.0, 16            # m; a triangle over more squares than this is always asked

    def __init__(self, V, F):
        V, F = np.asarray(V, float).reshape(-1, 3), np.asarray(F, np.int64).reshape(-1, 3)
        self.V, self.F, self.out = V, F, None
        self.wide, self.by, self.start = np.arange(len(F)), np.zeros(0, np.int64), np.zeros(1, np.int64)
        if not len(F):
            return
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        nz = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        self.out = way_out(A, B, C, nz) if (np.abs(nz) > 1e-10).any() else (-np.inf, 0.0)
        if len(F) < 500:
            return
        lo, hi = np.minimum(np.minimum(A, B), C)[:, :2], np.maximum(np.maximum(A, B), C)[:, :2]
        self.lo = lo.min(0)
        size = max(self.SQUARE, float((hi.max(0) - self.lo).max()) / 1000.0)
        self.size = size
        a, b = (np.floor((q - self.lo) / size).astype(np.int64) for q in (lo, hi))
        self.n = b.max(0) + 1
        some = (b - a + 1).prod(1) <= self.WIDE
        self.wide = np.nonzero(~some)[0]
        some = np.nonzero(some)[0]
        i, j, k = _boxes(a[some], b[some])
        code = i * self.n[1] + j
        order = np.argsort(code, kind="stable")
        self.by = some[k[order]]
        self.start = np.searchsorted(code[order], np.arange(int(self.n.prod()) + 1))

    def near(self, lo, hi) -> np.ndarray:
        """The triangles that can reach into the box ``lo`` … ``hi`` (x, y)."""
        if not len(self.by):
            return self.F
        a = np.clip(np.floor((np.asarray(lo) - self.lo) / self.size).astype(np.int64), 0, self.n)
        b = np.clip(np.floor((np.asarray(hi) - self.lo) / self.size).astype(np.int64), -1, self.n - 1)
        got = [self.wide] + [self.by[self.start[i * self.n[1] + a[1]]:self.start[i * self.n[1] + b[1] + 1]]
                             for i in range(int(a[0]), int(b[0]) + 1) if b[1] >= a[1]]
        return self.F[np.unique(np.concatenate(got))]


class Growing(Fine):
    """The ground under a vehicle that somebody drives: tiles of ``SMALL`` cells, laid where ``need`` says. ``make(ways, reach, climb,
    cells)`` gives a filled ``Fine``. The oldest tiles are forgotten when there are more than ``room``."""
    SMALL, ACROSS = 32, 2048          # cells of a tile's side (1.6 m); tiles of the whole square's side (3.3 km)

    def __init__(self, make, climb: float, room: int = 6000):
        self.make, self.climb, self.room = make, float(climb), room
        self.same = min(max(0.5 * self.climb, 0.25), STEP_LEVEL)       # a tile looks up to its height + climb: laid for another height it is laid anew
        self.cell, self.cells = CELL, self.SMALL
        self.size = self.cell * self.cells
        self.ni = self.nj = self.ACROSS
        self.x0 = self.y0 = None

    def _begin(self, x: float, y: float) -> None:
        """An empty square round here."""
        self.x0, self.y0 = ((np.floor(v / self.size) - self.ACROSS // 2) * self.size for v in (x, y))
        self.first = np.full(self.ni * self.nj, -1, np.int32)
        self.h = np.zeros((256, self.cells + 1, self.cells + 1), np.float32)
        self.level, self.tile_code, self.next = np.zeros(256), np.full(256, -1, np.int64), np.full(256, -1, np.int64)
        self.used = 0

    def __len__(self) -> int:
        return min(self.used, len(self.level)) if self.x0 is not None else 0

    def codes(self, x, y) -> np.ndarray:
        """The tile of each point; the square begins anew when one lies outside."""
        x, y = np.ravel(x), np.ravel(y)
        if self.x0 is None:
            self._begin(float(x[0]), float(y[0]))
        i, j = (np.floor((v - o) / self.size).astype(np.int64) for v, o in ((x, self.x0), (y, self.y0)))
        if len(i) and (min(i.min(), j.min()) < 0 or max(i.max(), j.max()) >= self.ACROSS):
            self._begin(float(x[0]), float(y[0]))
            i, j = (np.clip(np.floor((v - o) / self.size).astype(np.int64), 0, self.ACROSS - 1) for v, o in ((x, self.x0), (y, self.y0)))
        return i * self.nj + j

    def layers(self, code, z) -> np.ndarray:
        L = self.first[code].astype(np.int64)
        while True:
            other = np.where(L >= 0, self.next[L], -1)
            better = (other >= 0) & (np.abs(self.level[other] - z) < np.abs(self.level[L] - z))
            if not better.any():
                return L
            L = np.where(better, other, L)

    def missing(self, x, y, z) -> tuple:
        """(tiles, heights) these points need and that are not there yet, the first point's first."""
        code = self.codes(x, y)
        z = np.broadcast_to(np.asarray(z, float), np.shape(x)).ravel()
        L = self.layers(code, z)
        no = np.nonzero((L < 0) | (np.abs(self.level[L] - z) > self.same))[0]
        if not len(no):
            return no, z[:0]
        _u, k = np.unique(code[no], return_index=True)
        no = no[np.sort(k)]
        return code[no], z[no]

    def need(self, x, y, z) -> None:
        """The ground under these points is there afterwards."""
        for _again in range(3):                                        # (laying some may forget old ones among them)
            code, at = self.missing(x, y, z)
            if not len(code):
                return
            self.lay(code, at)
            if self.used <= self.room:
                return

    def lay(self, code, z) -> None:
        """These tiles, filled."""
        if not len(code):
            return
        i, j = code // self.nj, code % self.nj
        c = np.stack([self.x0 + (i + 0.5) * self.size, self.y0 + (j + 0.5) * self.size], -1)
        got = self.make([(c[k:k + 1], z[k:k + 1]) for k in range(len(code))], 0.25 * self.size, self.climb, self.cells)
        a, b = np.rint((got.x0 - self.x0) / self.size), np.rint((got.y0 - self.y0) / self.size)
        theirs = (got.ti + int(a)) * self.nj + got.tj + int(b)
        for k, (t, lev) in enumerate(zip(theirs.tolist(), got.level.tolist())):
            self._put(t, lev, got.h[k])

    def _put(self, code: int, level: float, h) -> None:
        n = len(self.level)
        if self.used == n and n < self.room:                           # twice the room
            self.h = np.concatenate([self.h, np.zeros_like(self.h)])
            self.level, self.tile_code, self.next = (np.concatenate([v, np.full(n, w, v.dtype)]) for v, w in
                                                     ((self.level, 0.0), (self.tile_code, -1), (self.next, -1)))
            n *= 2
        s = self.used % n
        old = int(self.tile_code[s])
        if old >= 0:                                                   # the oldest goes, with its other levels
            q, self.first[old] = int(self.first[old]), -1
            while q >= 0:
                self.tile_code[q], self.next[q], q = -1, -1, int(self.next[q])
        self.h[s], self.level[s], self.tile_code[s], self.next[s] = h, level, code, self.first[code]
        self.first[code] = s
        self.used += 1


def _boxes(lo, hi) -> tuple:
    """Every (i, j) of the boxes ``lo`` … ``hi`` (n, 2), with the number of its box."""
    size = (hi - lo + 1)
    n = size.prod(1)
    k = np.repeat(np.arange(len(lo)), n)
    nth = np.arange(len(k)) - np.repeat(np.r_[0, np.cumsum(n)[:-1]], n)
    return lo[k, 0] + nth // size[k, 1], lo[k, 1] + nth % size[k, 1], k


def _between(H, every: int, axis: int) -> np.ndarray:
    """Straight lines between every ``every``-th row (NaN where a neighbour has nothing)."""
    H = np.moveaxis(H, axis, 0)
    n = (len(H) - 1) * every + 1
    at = np.arange(n)
    i = np.minimum(at // every, len(H) - 2)
    t = ((at - i * every) / every)[:, None]
    out = np.where(t == 0.0, H[i], np.where(t == 1.0, H[i + 1], (1 - t) * H[i] + t * H[i + 1]))
    return np.moveaxis(out, 0, axis)


@lru_cache(maxsize=256)
def _disc(r: float, width: float, across: int) -> tuple:
    """The points of a wheel's round that ``rest`` lays on the ground: (ahead, to the left, over the hub's depth)."""
    n = max(int(np.ceil(2.75 * r / 0.03)) | 1, 13)
    dx = r * np.sin(np.linspace(-1.37, 1.37, n))                       # (closer together where the round is steep)
    dw = np.linspace(-width / 2, width / 2, across) * 0.9 if across > 1 and width > 0 else np.zeros(1)
    return dx, dw, np.sqrt(np.maximum(r * r - dx * dx, 0.0))


def rest(ground, x, y, heading, z, r: float, width: float, bank=0.0, across: int = 3) -> np.ndarray:
    """How high the centre of a wheel sits that rests on the ground at (x, y), rolling towards ``heading`` (arrays (n,)); ``z`` =
    the way's height there, ``bank`` = how much the tyre leans with its vehicle (up per metre to the left).
    ``ground.height(x, y, z)``."""
    x, y, h, z = (np.asarray(v, float).ravel() for v in (x, y, heading, z))
    bank = np.broadcast_to(np.asarray(bank, float).ravel(), x.shape)
    dx, dw, up = _disc(float(r), float(width), across)
    out = np.empty(len(x))
    for a in range(0, len(x), 20_000):
        b = slice(a, a + 20_000)
        c, s = np.cos(h[b])[:, None, None], np.sin(h[b])[:, None, None]
        X = x[b][:, None, None] + c * dx[:, None] - s * dw
        Y = y[b][:, None, None] + s * dx[:, None] + c * dw
        out[b] = (ground.height(X, Y, z[b][:, None, None]) + up[:, None]
                  - bank[b][:, None, None] * dw).max((1, 2))
    return out


class Flat:
    """A ground from a function ``fn(x, y)`` – tests and pictures without tiles."""

    def __init__(self, fn=lambda x, y: np.zeros(np.shape(x))):
        self.fn = fn

    def height(self, x, y, _z) -> np.ndarray:
        return np.asarray(self.fn(np.asarray(x, float), np.asarray(y, float)), float)
