"""The inside of a bed, bucket, hopper, drum or tank (task 0898a), found from any mesh. NumPy only, no Blender.

``Shape(verts, tris)``: metres, the part's own axes, a scale worked in. The mesh may be of thin sheets or thick plates, open
or closed; a tank drawn as one closed skin or a solid block is its own inside. ``core/carried.py`` puts the material in.
Hand-over note: ``tasks/0898/MATERIAL-API.md``.

**How it is found.** A grid of points round the mesh; two neighbours are linked when no face lies between them. The inside
is what cannot run out: level by level from below, every point from which no way leads out that stays as low as the point.

**A view** (``View``) is that inside seen along one of the grid's six directions: per column its floor and its roof, between two
columns the height of what stands there (``sx``, ``sy``: a side board, a baffle, a rim). The material is a height per
column in the view that lies nearest to "up", so a bucket may turn right over.
"""

from __future__ import annotations

import math

import numpy as np

COLUMNS = 1400               # about so many columns over the inside
IN, RIM, OUT = 1, 2, 0       # a column: inside, the top of a wall beside it, nothing under it
HEAP = math.degrees(math.atan(0.5))       # deg: "heaped" is counted with sides of 1 : 2


class NoInside(ValueError):
    """Nothing would stay in it; the text says so in words."""


# ---- lines through a mesh ------------------------------------------------------------------------------------------------


def _lines(v, t, ax, n):
    """Where the lines along ``ax`` through the middles of the cells pass through the faces (``v`` in cells): (a, b, place
    along ``ax``), a and b counted on the two other axes. The lines lie a hair beside the middles, so that none runs along
    an edge that two faces share."""
    a, b = (k for k in range(3) if k != ax)
    P = v[:, (a, b, ax)] - (0.5 + 1.3e-6, 0.5 + 2.1e-6, 0)
    A, B, C = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
    lo, hi = np.minimum(np.minimum(A, B), C)[:, :2], np.maximum(np.maximum(A, B), C)[:, :2]
    k0 = np.maximum(np.ceil(lo), 0).astype(np.int64)
    k1 = np.minimum(np.floor(hi), (n[a] - 1, n[b] - 1)).astype(np.int64)
    m = np.maximum(k1 - k0 + 1, 0)
    area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
    num = m[:, 0] * m[:, 1] * (np.abs(area) > 1e-12)
    todo, out = np.nonzero(num)[0], []
    while len(todo):
        k = max(1, int(np.searchsorted(np.cumsum(num[todo]), 3_000_000)))
        f, todo = todo[:k], todo[k:]
        r = np.repeat(f, num[f])
        i = np.arange(len(r)) - np.repeat(np.cumsum(num[f]) - num[f], num[f])
        p, q = k0[r, 0] + i // m[r, 1], k0[r, 1] + i % m[r, 1]
        u = ((p - A[r, 0]) * (C[r, 1] - A[r, 1]) - (q - A[r, 1]) * (C[r, 0] - A[r, 0])) / area[r]
        w = ((B[r, 0] - A[r, 0]) * (q - A[r, 1]) - (B[r, 1] - A[r, 1]) * (p - A[r, 0])) / area[r]
        ok = (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)           # (rather twice on an edge than never: a hole)
        r, u, w = r[ok], u[ok], w[ok]
        out.append((p[ok], q[ok], A[r, 2] + u * (B[r, 2] - A[r, 2]) + w * (C[r, 2] - A[r, 2])))
    if not out:
        return np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0)
    return tuple(np.concatenate(c) for c in zip(*out))


class _Grid:
    """Points in cells of ``d`` from ``o`` on, ``n`` of them, and the mesh between them. All arrays (n0, n1, n2)."""

    def __init__(self, v, t, o, d, n):
        self.o, self.d, self.n = np.asarray(o, float), np.asarray(d, float), tuple(int(q) for q in n)
        self.below, self.above, self.block = [], [], []
        w = (v - self.o) / self.d
        votes = np.zeros(self.n, np.int8)
        for ax in range(3):
            a, b, z = _lines(w, t, ax, self.n)
            na, nb, m = *(self.n[k] for k in range(3) if k != ax), self.n[ax]
            k = np.ceil(z - 0.5).astype(np.int64)                       # the first point over it (0 … m: m = over them all)
            k = np.clip(k, 0, m)
            z = z * self.d[ax] + self.o[ax]
            at = (a * nb + b) * (m + 1) + k
            num = np.bincount(at, minlength=na * nb * (m + 1)).reshape(na, nb, m + 1)
            hi = np.full(na * nb * (m + 1), -np.inf)
            np.maximum.at(hi, at, z)
            lo = np.full(na * nb * (m + 1), np.inf)
            np.minimum.at(lo, at, z)
            hi, lo = hi.reshape(num.shape), lo.reshape(num.shape)
            under = np.cumsum(num, 2)
            odd = (under[..., :-1] % 2 == 1) & ((under[..., -1:] - under[..., :-1]) % 2 == 1)
            votes += np.moveaxis(odd, 2, ax)
            self.block.append(np.moveaxis(num[..., 1:-1] > 0, 2, ax))   # between a point and the next one
            self.below.append(np.moveaxis(np.maximum.accumulate(hi, 2)[..., :-1], 2, ax))
            self.above.append(np.moveaxis(np.minimum.accumulate(lo[..., ::-1], 2)[..., ::-1][..., 1:], 2, ax))
        self.solid = votes >= 2                                         # (one line in three may have met an edge)
        for ax in range(3):                                             # a point a hair from the skin: in for one line, out for another
            a = np.moveaxis(votes, ax, 0)
            np.moveaxis(self.block[ax], ax, 0)[...] |= (np.maximum(a[1:], a[:-1]) == 3) & (np.minimum(a[1:], a[:-1]) <= 1)
        c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        self.skin = float(np.linalg.norm(c, axis=1).sum()) / 2          # m2 of mesh
        if self.solid.any():                                            # what the open air gets into is no solid
            rim = np.ones(self.n, bool)
            rim[1:-1, 1:-1, 1:-1] = False
            seen = (rim & (votes == 0)).reshape(-1)
            self._flood(np.flatnonzero(seen), seen, np.ones(len(seen), bool), self._links())
            self.solid &= ~seen.reshape(self.n)

    # ---- floods, on flat numbers
    def _links(self):
        out = []
        for ax, s in zip(range(3), (self.n[1] * self.n[2], self.n[2], 1)):
            pad = [(0, 0)] * 3
            pad[ax] = (0, 1)
            out.append((s, ~np.pad(self.block[ax], pad, constant_values=True).reshape(-1)))
        return out

    @staticmethod
    def _flood(front, seen, ok, links):
        while len(front):
            new = []
            for s, open_ in links:
                c = front[open_[front]] + s
                c = c[ok[c] & ~seen[c]]
                seen[c] = True
                new.append(c)
                c = front - s
                c = c[open_[c]]                                         # (before the first point: the last one, never open)
                c = c[ok[c] & ~seen[c]]
                seen[c] = True
                new.append(c)
            front = np.concatenate(new)

    def held(self):
        """The points that cannot run out."""
        links, free = self._links(), ~self.solid.reshape(-1)
        n0, n1, n2 = self.n
        edge = np.zeros((n0, n1), bool)
        edge[(0, -1), :] = edge[:, (0, -1)] = True
        edge = np.flatnonzero(edge.reshape(-1)) * n2
        cols = np.arange(n0 * n1) * n2
        seen, out = np.zeros(len(free), bool), np.zeros(len(free), bool)
        ok = np.zeros(len(free), bool)
        for k in range(n2):
            here = cols + k
            ok[here] = free[here]
            s = edge + k if k else here                                 # (under the grid is the open air)
            s = s[ok[s] & ~seen[s]]
            seen[s] = True
            if k:
                c = here[seen[here - 1] & links[2][1][here - 1] & ok[here] & ~seen[here]]
                seen[c] = True
                s = np.concatenate([s, c])
            self._flood(s, seen, ok, links)
            out[here] = ok[here] & ~seen[here]
        return out.reshape(self.n)

    def pieces(self, mask, share=0.08):
        """The biggest connected piece of ``mask`` and those of at least ``share`` of it."""
        links, ok = self._links(), mask.reshape(-1)
        seen, got = np.zeros(len(ok), bool), []
        left = np.flatnonzero(ok)
        while len(left) and len(got) < 60:
            was = seen.copy()
            seen[left[0]] = True
            self._flood(left[:1], seen, ok, links)
            got.append(seen & ~was)
            left = left[~seen[left]]
            if len(left) < share * max(g.sum() for g in got):
                break
        if not got:
            return mask
        most = max(g.sum() for g in got)
        got = [g.reshape(self.n) for g in got if g.sum() >= share * most]
        if len(got) > 1:                                                # the hollow between two skins goes round the real one
            box = [[(q[0], q[-1]) for q in (np.flatnonzero(g.any(tuple(k for k in range(3) if k != ax))) for ax in range(3))]
                   for g in got]
            col = [g.any(2) for g in got]

            def skin(n, m):                                             # n goes round m, and under it too
                return (all(a[0] <= b[0] + 1 and a[1] >= b[1] - 1 for a, b in zip(box[n], box[m])) and box[n][2][0] < box[m][2][0]
                        and (col[n] & col[m]).sum() > 0.5 * col[m].sum())

            got = [g for n, g in enumerate(got) if not any(m != n and skin(n, m) for m in range(len(got)))]
        return np.any(got, 0)

    def inside(self, solid=None):
        """(points inside, whether the body itself is the inside)."""
        if solid is None or not solid:
            h = self.held()
            if h.any():
                h = self.pieces(h)
            if solid is False or h.sum() > 0.1 * self.solid.sum():
                return h, False
        if solid is None and self.plates():
            return np.zeros(self.n, bool), True
        return (self.pieces(self.solid) if self.solid.any() else self.solid), True

    def plates(self):
        """The body is no closed tank but plates: much surface for what is in it, or a ring one looks through from above (a bed
        without its floor)."""
        k = [np.flatnonzero(self.solid.any(tuple(q for q in range(3) if q != ax))) for ax in range(3)]
        if not len(k[0]):
            return False
        n = np.array([q[-1] - q[0] + 1 for q in k])
        if self.skin ** 1.5 > 60 * float(self.solid.sum() * np.prod(self.d)):       # (a round tank 18, a flat one 32, a sheet 80)
            return True
        free = np.pad(~self.solid.any(2), 1, constant_values=True)      # seen from above
        out = np.zeros(free.shape, bool)
        out[0], out[-1], out[:, 0], out[:, -1] = True, True, True, True
        for _ in range(sum(free.shape) * 4):
            new = out.copy()
            new[1:] |= out[:-1]
            new[:-1] |= out[1:]
            new[:, 1:] |= out[:, :-1]
            new[:, :-1] |= out[:, 1:]
            new &= free
            if (new == out).all():
                break
            out = new
        return int((free & ~out).sum()) > 0.02 * n[0] * n[1]

    @staticmethod
    def faces(v, t, o, d, n):
        """What the mesh shuts between a point and the next one: an array (n0, n1, n2) per axis."""
        out, w = [], (v - o) / d
        for ax in range(3):
            a, b, z = _lines(w, t, ax, n)
            m = n[ax]
            k = np.clip(np.ceil(z - 0.5).astype(np.int64), 0, m) - 1
            f = np.zeros([n[q] for q in range(3) if q != ax] + [m], bool)
            ok = (k >= 0) & (k < m - 1)
            f[a[ok], b[ok], k[ok]] = True
            out.append(np.moveaxis(f, 2, ax))
        return out

    def bounds(self, K):
        """The box round the inside, to the faces that bound it."""
        lo, hi = np.empty(3), np.empty(3)
        for ax in range(3):
            c = self.o[ax] + (np.arange(self.n[ax]) + 0.5) * self.d[ax]
            c = c.reshape([-1 if q == ax else 1 for q in range(3)])
            half = self.d[ax] / 2
            lo[ax] = np.maximum(self.below[ax], c - half * 2.001)[K].min()
            hi[ax] = np.minimum(self.above[ax], c + half * 2.001)[K].max()
            j = np.flatnonzero(K.any(tuple(q for q in range(3) if q != ax)))
            if lo[ax] <= c.reshape(-1)[j[0]] - half * 2:                # no face there: open
                lo[ax] = c.reshape(-1)[j[0]] - half
            if hi[ax] >= c.reshape(-1)[j[-1]] + half * 2:
                hi[ax] = c.reshape(-1)[j[-1]] + half
        return lo, hi


# ---- a view ----------------------------------------------------------------------------------------------------------------


def _wide(a, how):
    """Each cell and its 8 neighbours."""
    for ax in (0, 1):
        b = a.copy()
        p, q = [slice(None)] * 2, [slice(None)] * 2
        p[ax], q[ax] = slice(1, None), slice(None, -1)
        p, q = tuple(p), tuple(q)
        how(b[p], a[q], out=b[p])
        how(b[q], a[p], out=b[q])
        a = b
    return a


class View:
    """The inside along grid axis ``ax`` (``sign`` -1: seen the other way up). Arrays (rows = the later of the two other
    axes): ``what`` IN / RIM / OUT, ``floor``, ``roof`` (inf = open sky), ``sx`` (ny, nx - 1) and ``sy`` (ny - 1, nx) = how high
    it is between two columns. ``x``, ``y`` = the columns' middles, ``area`` m2 each. Heights count along the view's up."""

    def __init__(self, grid: _Grid, K, edges, ax, sign, lids):
        a0, a1 = (k for k in range(3) if k != ax)
        self.ax, self.sign, self.a0, self.a1 = ax, sign, a0, a1
        self.dx, self.dy, self.dz = grid.d[a0], grid.d[a1], grid.d[ax]
        self.area = self.dx * self.dy
        nx, ny, nz = grid.n[a0], grid.n[a1], grid.n[ax]
        self.nx, self.ny = nx, ny
        self.x0, self.y0 = grid.o[a0], grid.o[a1]
        self.x = self.x0 + (np.arange(nx) + 0.5) * self.dx
        self.y = self.y0 + (np.arange(ny) + 0.5) * self.dy
        z0 = grid.o[ax] if sign > 0 else -(grid.o[ax] + nz * self.dz)
        self.z0, self.nz = z0, nz

        def turn(a):
            a = np.transpose(a, (a1, a0, ax))
            return a if sign > 0 else a[..., ::-1]

        k3 = turn(K)
        below, above = turn(grid.below[ax]), turn(grid.above[ax])
        if sign < 0:
            below, above = -above, -below
        any_ = k3.any(2)
        first = np.argmax(k3, 2)[..., None]
        floor = np.take_along_axis(below, first, 2)[..., 0]
        roof = np.take_along_axis(above, first, 2)[..., 0]
        top = below[..., -1]
        inside = any_ & np.isfinite(floor)
        low = _wide(np.where(inside, floor, np.inf), np.minimum)
        k = np.clip(np.ceil((np.where(np.isfinite(low), low, 0) - z0) / self.dz - 0.5 + 1e-9), 0, nz - 1).astype(np.int64)
        thick = np.take_along_axis(turn(grid.solid), k[..., None], 2)[..., 0]           # a wall from the floor up, not a roof beside it
        rim = ~any_ & np.isfinite(top) & (top > low) & thick
        self.what = np.where(inside, IN, np.where(rim, RIM, OUT)).astype(np.int8)
        self.void = self.what == OUT
        self.floor = np.where(inside, floor, np.where(rim, top, -np.inf))
        self.roof = np.where(inside, roof, np.inf)
        self.hole = any_ & ~inside                                      # inside, but nothing under it
        near = np.where(any_, np.arange(nx * ny).reshape(ny, nx), -1)   # the column of the inside beside each one, up to 3 off
        for _ in range(3):
            old = np.pad(near, 1, constant_values=-1)
            for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                near = np.where(near < 0, old[1 + dj:1 + dj + ny, 1 + di:1 + di + nx], near)
        self.near = near

        e = edges[:, (a0, a1, ax)] * (1, 1, sign)
        fx, fy, fz = (e[:, 0] - self.x0) / self.dx, (e[:, 1] - self.y0) / self.dy, (e[:, 2] - z0) / self.dz
        self.sx = self._between(turn(grid.block[a0]), 1, fy, fx, fz, e[:, 2])
        self.sy = self._between(turn(grid.block[a1]), 0, fy, fx, fz, e[:, 2])
        # the wall a point meets to the right, left, back and front (for drawing)
        self.walls = tuple(turn(a) for a in (grid.above[a0], grid.below[a0], grid.above[a1], grid.below[a1]))
        for a in (self.what, self.void, self.floor, self.roof, self.hole, self.sx, self.sy):
            a.flags.writeable = False
        # where it can go out: (face, column it comes from, which way)
        self.outs = []
        for ax2, s in ((1, self.sx), (0, self.sy)):
            p, q = self._pair(self.void, ax2)
            for way, f in ((1, ~p & q), (-1, p & ~q)):
                self.outs.append((ax2, way, np.flatnonzero(f & np.isfinite(s))))
        self.lids = [self._lid(lo, hi) for lo, hi in lids]
        self._kept: dict = {}

    @staticmethod
    def _pair(a, ax):
        return (a[:, :-1], a[:, 1:]) if ax == 1 else (a[:-1], a[1:])

    def _between(self, block, ax, fy, fx, fz, z):
        """How high it is between two columns: from the higher floor up as far as something is in the way."""
        f = np.maximum(*self._pair(self.floor, ax))
        nz = self.nz
        # the highest edge of the mesh between the two columns, per level
        u, w = (fx, fy) if ax == 1 else (fy, fx)
        i, j, k = np.floor(u - 0.5).astype(np.int64), np.floor(w).astype(np.int64), np.ceil(fz - 0.5).astype(np.int64)
        row, col = (j, i) if ax == 1 else (i, j)
        ok = (row >= 0) & (col >= 0) & (row < f.shape[0]) & (col < f.shape[1]) & (k >= 0) & (k <= nz)
        most = np.full(f.size * (nz + 1), -np.inf)
        np.maximum.at(most, ((row * f.shape[1] + col) * (nz + 1) + k)[ok], z[ok])
        most = most.reshape(*f.shape, nz + 1)
        start = np.where(np.isfinite(f), np.ceil((np.where(np.isfinite(f), f, 0) - self.z0) / self.dz - 0.5 + 1e-9), 0)
        start = np.clip(start, 0, nz).astype(np.int64)
        b = np.concatenate([block, np.zeros((*f.shape, 1), bool)], 2) | (np.arange(nz + 1) < start[..., None])
        end = np.argmin(b, 2)                                           # the first level where nothing is in the way
        edge = np.take_along_axis(most, end[..., None], 2)[..., 0]
        wall = self.z0 + end * self.dz
        s = np.where(end > start, np.where(edge > wall - self.dz / 2 - 1e-9, edge, wall), np.maximum(f, edge))
        at = self.z0 + (end + 0.5) * self.dz                            # over both roofs: shut all the way up
        s = np.where((end >= nz) | (at > np.minimum(*self._pair(self.roof, ax))), np.inf, s)
        return np.where(np.isfinite(f), s, np.inf)

    def _lid(self, lo, hi):
        """A lid's box in this view: the faces it shuts, the columns whose floor it is, its height from … to, the size of
        its hole and the columns whose roof it is."""
        a, b = lo[[self.a0, self.a1]], hi[[self.a0, self.a1]]
        z = sorted((lo[self.ax] * self.sign, hi[self.ax] * self.sign))
        inside, out = self.what == IN, []
        for ax2 in (1, 0):
            p, q = self._pair(inside, ax2)
            nx, ny = (self.nx - 1, self.ny) if ax2 == 1 else (self.nx, self.ny - 1)
            x = self.x0 + (np.arange(nx) + (1 if ax2 == 1 else 0.5)) * self.dx
            y = self.y0 + (np.arange(ny) + (0.5 if ax2 == 1 else 1)) * self.dy
            gx, gy = (1.01 * self.dx, 0) if ax2 == 1 else (0, 1.01 * self.dy)
            m = ((x >= a[0] - gx) & (x <= b[0] + gx))[None] & ((y >= a[1] - gy) & (y <= b[1] + gy))[:, None]
            fl = np.where(np.isfinite(self.floor), self.floor, np.inf)
            m = m & (np.minimum(*self._pair(fl, ax2)) < z[1])
            for way, f in ((1, p & ~q), (-1, ~p & q)):
                out.append((ax2, way, np.flatnonzero(f & m)))
        m = ((self.x >= a[0]) & (self.x <= b[0]))[None] & ((self.y >= a[1]) & (self.y <= b[1]))[:, None]
        with np.errstate(invalid="ignore"):
            under = inside & m & (self.floor >= z[0] - self.dz / 2) & (self.floor <= z[1] + self.dz / 2)
            over = inside & m & (self.roof >= z[0] - self.dz / 2) & (self.roof <= z[1] + self.dz / 2)
        size = min(b[0] - a[0], b[1] - a[1])
        return out, np.flatnonzero(under), z[0], z[1], max(float(size), min(self.dx, self.dy)), np.flatnonzero(over)

    def most(self, u, slope):
        """The highest the material can lie in every column: no steeper than ``slope`` (deg; 0 = level) seen from "up"
        ``u`` (three numbers in this view), and nowhere over the edge it would run out at."""
        key = (round(u[0] * 50), round(u[1] * 50), u[2] > 0, round(slope, 1))
        Z = self._kept.get(key)
        if Z is not None:
            return Z
        uz = max(math.sqrt(max(1 - (key[0] / 50) ** 2 - (key[1] / 50) ** 2, 0.0)), 0.2)
        s = math.radians(key[3])

        def up(e, d):                       # how much it may rise over ``d`` metres in a direction where "up" leans by e
            return math.tan(min(max(math.atan2(-e, uz) + s, -1.45), 1.45)) * d

        ways = [(1, self.sx, up(key[0] / 50, self.dx), up(-key[0] / 50, self.dx)),
                (0, self.sy, up(key[1] / 50, self.dy), up(-key[1] / 50, self.dy))]
        Z = np.where(self.void, -np.inf, np.inf)
        for _ in range(4 * (self.nx + self.ny)):
            old = Z.copy()
            for ax2, s2, on, back in ways:
                p, q = self._pair(Z, ax2)
                np.minimum(q, np.maximum(p + on, s2 + on / 2), out=q)
                np.minimum(p, np.maximum(q + back, s2 + back / 2), out=p)
            Z[self.void] = -np.inf
            if np.array_equal(Z, old):
                break
        Z = np.maximum(np.minimum(Z, self.roof), self.floor)
        Z.flags.writeable = False
        if len(self._kept) > 60:
            self._kept.clear()
        self._kept[key] = Z
        return Z


# ---- the shape -------------------------------------------------------------------------------------------------------------


def _mesh(verts, tris, name):
    v = np.asarray(verts, np.float64).reshape(-1, 3)
    t = np.asarray(tris, np.int64).reshape(-1, 3)
    if not len(v) or not len(t):
        raise ValueError(f"{name} has no surface")
    if t.min() < 0 or t.max() >= len(v):
        raise ValueError(f"{name} has a face without its corners")
    if not np.isfinite(v).all():
        raise ValueError(f"{name} has broken points in its shape")
    return v, t


def _edges(v, t, s):
    """Points along all edges, at most ``s`` apart."""
    e = np.unique(np.sort(np.concatenate([t[:, (0, 1)], t[:, (1, 2)], t[:, (2, 0)]]), 1), axis=0)
    a, b = v[e[:, 0]], v[e[:, 1]]
    num = np.clip(np.ceil(np.linalg.norm(b - a, axis=1) / s), 1, 4000).astype(np.int64)
    if num.sum() > 4_000_000:
        num = np.maximum(num * 4_000_000 // num.sum(), 1)
    r = np.repeat(np.arange(len(e)), num + 1)
    i = np.arange(len(r)) - np.repeat(np.cumsum(num + 1) - (num + 1), num + 1)
    return a[r] + (b[r] - a[r]) * (i / num[r])[:, None]


def _frame(v, t, up):
    """A turned set of axes (rows): the third one ``up``, the others along most of the walls."""
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    e = np.eye(3)[0] if abs(up[0]) < 0.9 else np.eye(3)[1]
    a = e - (e @ up) * up
    a /= np.linalg.norm(a)
    b = np.cross(up, a)
    p, q = n @ a, n @ b
    size = np.hypot(p, q)
    k = size > 1e-12
    w = (size[k] * np.exp(4j * np.arctan2(q[k], p[k]))).sum()
    yaw = np.angle(w) / 4 if abs(w) > 0.05 * size.sum() and size.sum() > 0 else 0.0
    if abs(yaw) < 1e-3:
        yaw = 0.0
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([a * c + b * s, b * c - a * s, up])


class Shape:
    """The inside of a part. ``up``: which way is up for it when it stands ready to be filled (its own axes; None = found: the
    way in which the most stays in it). ``lids``: meshes (verts, tris) in the same axes that shut it (a tailgate, a flap in the
    floor), needed when the part has a hole without them; ``carried.Container`` opens them. ``cell``: the width of a column."""

    def __init__(self, verts, tris, up=(0.0, 0.0, 1.0), lids=(), cell=None, name="The part"):
        v, t = _mesh(verts, tris, name)
        self.name = name
        self.own = (v, t)
        lids = [_mesh(*q, f"{name}: a lid") for q in lids]
        for lv, lt in lids:
            t = np.concatenate([t, lt + len(v)])
            v = np.concatenate([v, lv])
        if np.ptp(v, axis=0).max() < 1e-4:
            raise NoInside(f"{name} is too small to carry anything")
        self.up = np.array(self._find_up(v, t) if up is None else up, float)
        if self.up.shape != (3,) or not np.isfinite(self.up).all() or np.linalg.norm(self.up) < 1e-9:
            raise ValueError(f"{name}: which way is up needs three numbers")
        self.up /= np.linalg.norm(self.up)
        self.B = B = _frame(v, t, self.up)
        w = v @ B.T
        g, K, solid = self._rough(w, t, 60)
        if not K.any():
            raise NoInside(f"{name} has no inside: nothing would stay in it")
        lo, hi = g.bounds(K)
        size = np.maximum(hi - lo, 1e-4)
        if cell is not None and not (math.isfinite(cell) and cell > 0):
            raise ValueError(f"{name}: a column needs a width")
        c = float(cell or math.sqrt(size[0] * size[1] / COLUMNS))
        c = min(max(c, max(size[:2]) / 160), min(size[:2]) / 5)
        n = np.maximum(np.round(size / c), (4, 4, 5))
        n[2] = min(n[2], 60)
        d = size / n
        over = min(size[0], size[1]) * 0.45                             # room for a heap over the rim
        pad0, pad1 = np.array([3, 3, 2]), np.array([3, 3, 2 + math.ceil(over / d[2])])
        self.grid = _Grid(w, t, lo - pad0 * d, d, n + pad0 + pad1)
        self.K, _s = self.grid.inside(solid)
        if not self.K.any():
            raise NoInside(f"{name} has no inside: nothing would stay in it")
        self.lid_faces = []                                             # what only this lid shuts: flat places per axis
        if lids:
            g = self.grid
            own = g.faces(self.own[0] @ B.T, self.own[1], g.o, g.d, g.n)
            for lv, lt in lids:
                self.lid_faces.append([np.flatnonzero(a & ~b) for a, b in zip(g.faces(lv @ B.T, lt, g.o, g.d, g.n), own)])
        self.edges = _edges(w, t, float(d.min()) / 2)
        self.cell = c
        self.lids = [((lv @ B.T).min(0), (lv @ B.T).max(0)) for lv, _t in lids]
        self.lo, self.hi = lo, hi
        self.middle = (lo + hi) / 2 @ B                                 # of the inside, own axes
        self.size = float(np.linalg.norm(size))
        self.views: dict = {}
        self._mouth()
        if self.level < 1e-4 * float(np.prod(size)):
            raise NoInside(f"{name} has no inside: nothing would stay in it")

    @staticmethod
    def _rough(w, t, most):
        lo, hi = w.min(0), w.max(0)
        size = np.maximum(hi - lo, (hi - lo).max() * 1e-3)
        c = max(float(size.max()) / most, float(np.prod(size) / 60_000) ** (1 / 3))
        d = np.minimum(np.full(3, c), size / 9)                         # a flat one: thin cells
        if np.prod(size / d) > 400_000:
            d *= (np.prod(size / d) / 400_000) ** (1 / 3)
        n = np.ceil(size / d) + 4
        o = (lo + hi) / 2 - n * d / 2
        g = _Grid(w, t, o + d * (0.013, 0.017, 0.011), d, n)
        K, solid = g.inside()
        return g, K, solid

    def _find_up(self, v, t):
        """The way up in which the most stays in it (straight up wins when it is nearly as good): six sides and between them,
        square to its biggest flat faces, then a little to and fro round the best."""
        best, much, tried = np.array((0.0, 0.0, 1.0)), 0.0, []

        def holds(up, bonus=1.0):
            nonlocal best, much
            up = up / np.linalg.norm(up)
            if any(up @ q > 0.9995 for q in tried):
                return False
            tried.append(up)
            g, K, solid = self._rough(v @ _frame(v, t, up).T, t, 22)
            if solid and K.any():
                return not much
            q = 0.0 if solid else float(K.sum() * np.prod(g.d)) * bonus
            if q > much * 1.02:
                best, much = up, q
            return False

        if holds(best, 1.15):
            return best                                                 # a closed one: any way will do
        n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        size = np.linalg.norm(n, axis=1)
        n, size = n[size > 1e-12] / size[size > 1e-12, None], size[size > 1e-12]
        n = n * np.where((n * (1.0, 1e-3, 1e-6)).sum(1) < 0, -1, 1)[:, None]        # (one way or the other round: both are tried)
        k, back = np.unique(np.round(n, 2) + 0.0, axis=0, return_inverse=True)
        size = np.bincount(back.reshape(-1), size)
        for q in k[np.argsort(-size, kind="stable")[:6]]:
            holds(q)
            holds(-q)
        for way in [(x, y, z) for z in (1, 0, -1) for x in (-1, 0, 1) for y in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]:
            if holds(np.array(way, float)):
                return best
        if best[2] < 0.9999:
            for step in (0.26, 0.12):
                a = np.cross(best, np.eye(3)[int(np.argmin(np.abs(best)))])
                a /= np.linalg.norm(a)
                for q in (a, -a, np.cross(best, a), -np.cross(best, a)):
                    holds(best + q * step)
        return best

    def _mouth(self):
        """Where it is open: the direction out of it and its middle (own axes), and how big (m2)."""
        g, K = self.grid, self.K
        way, at, much = np.zeros(3), np.zeros(3), 0.0
        for ax in range(3):
            face = g.d[(ax + 1) % 3] * g.d[(ax + 2) % 3]
            p, q = [slice(None)] * 3, [slice(None)] * 3
            p[ax], q[ax] = slice(None, -1), slice(1, None)
            a, b = K[tuple(p)], K[tuple(q)]
            free = ~g.block[ax]
            solid = g.solid[tuple(p)] | g.solid[tuple(q)]
            for m, s in ((a & ~b & free & ~solid, 1.0), (b & ~a & free & ~solid, -1.0)):
                if m.any():
                    c = (np.argwhere(m) + 0.5 + 0.5 * np.eye(3)[ax]) * g.d + g.o
                    way[ax] += s * len(c) * face
                    at += c.sum(0) * face
                    much += len(c) * face
        n = float(np.linalg.norm(way))
        self.open = n
        self.mouth = way / n @ self.B if n > 1e-9 else self.up.copy()
        self.mouth_at = at / much @ self.B if much else self.middle

    def view(self, ax=2, sign=1) -> View:
        k = (ax, sign)
        if k not in self.views:
            self.views[k] = View(self.grid, self.K, self.edges, ax, sign, self.lids)
        return self.views[k]

    def volume(self, slope=0.0, up=None):
        """m3 that go in, no steeper than ``slope`` (deg), standing with ``up`` (own axes) upwards."""
        u = self.B @ (self.up if up is None else np.asarray(up, float) / np.linalg.norm(up))
        ax = 2 if abs(u[2]) > 0.45 else int(np.argmax(np.abs(u)))
        V = self.view(ax, 1 if u[ax] > 0 else -1)
        Z = V.most((u[V.a0], u[V.a1], 1.0), slope)
        m = ~V.void
        h = Z[m] - V.floor[m]
        return float(h[np.isfinite(h)].sum() * V.area)

    @property
    def level(self):
        """m3 up to its edge."""
        return self.volume()

    @property
    def heaped(self):
        """m3 with a heap on it, sides 1 : 2."""
        return self.volume(HEAP)


# ---- the app's own bodies as numbers -----------------------------------------------------------------------------------------


def _sheets(faces):
    """Flat faces (lists of corners) as one mesh of thin sheets."""
    v, t = [], []
    for f in faces:
        k = len(v)
        v += [tuple(map(float, p)) for p in f]
        t += [(k, k + i, k + i + 1) for i in range(1, len(f) - 1)]
    return np.array(v), np.array(t)


def bed(length, width, height, front=None, rear=None, gate=True, **more):
    """A tipper's bed: x = 0 at the tailgate, forward to ``length``; its floor at z = 0; ``front`` / ``rear`` = other heights
    there. ``gate``: the rear is a lid (0 = the tailgate). Returns a ``Shape``."""
    f, r, w = front or height, rear or height, width / 2
    a = [(0, -w, 0), (length, -w, 0), (length, w, 0), (0, w, 0)]
    side = [[(0, s * w, 0), (length, s * w, 0), (length, s * w, height), (0, s * w, height)] for s in (-1, 1)]
    back = _sheets([[(0, -w, 0), (0, w, 0), (0, w, r), (0, -w, r)]])
    v, t = _sheets([a, *side, [(length, -w, 0), (length, w, 0), (length, w, f), (length, -w, f)]])
    if not gate:
        t, v = np.concatenate([t, back[1] + len(v)]), np.concatenate([v, back[0]])
    return Shape(v, t, lids=[back] if gate else (), **{"name": "The bed", **more})


def walls(faces, lids=(), **more):
    """A bed as its flat walls and floor, in any place: each a list of corners. Where a ``lid`` is there is no wall."""
    return Shape(*_sheets(faces), lids=lids, **{"name": "The bed", **more})


def trough(outline, width, lids=(), **more):
    """A bucket, skip or trough: an open line of (x, z) points, ``width`` in y, with its two flat ends."""
    p, w = [(float(x), float(z)) for x, z in outline], width / 2
    f = [[(a[0], -w, a[1]), (b[0], -w, b[1]), (b[0], w, b[1]), (a[0], w, a[1])] for a, b in zip(p, p[1:])]
    v, t = _sheets(f)
    q = np.array(p)
    ends = _ears(q)
    for s in (-w, w):
        t = np.concatenate([t, ends + len(v)])
        v = np.concatenate([v, np.column_stack([q[:, 0], np.full(len(q), s), q[:, 1]])])
    return Shape(v, t, lids=lids, **{"name": "The bucket", **more})


def _ears(q):
    """A flat shape's corners as triangles (ears cut off one by one)."""
    x, z = q[:, 0], q[:, 1]
    left = list(range(len(q)))
    if (x * np.roll(z, -1) - np.roll(x, -1) * z).sum() < 0:
        left.reverse()

    def turn(a, b, c):
        return (x[b] - x[a]) * (z[c] - z[a]) - (z[b] - z[a]) * (x[c] - x[a])

    out = []
    while len(left) > 3:
        for k, b in enumerate(left):
            a, c = left[k - 1], left[(k + 1) % len(left)]
            if turn(a, b, c) > 0 and not any(turn(a, b, p) >= 0 and turn(b, c, p) >= 0 and turn(c, a, p) >= 0
                                             for p in left if p not in (a, b, c)):
                break
        else:
            k, a, b, c = 0, left[-1], left[0], left[1]
        out.append((a, b, c))
        left.pop(k)
    return np.array(out + [tuple(left)])


def hopper(top, bottom, height, box=0.0, **more):
    """A hopper: ``top`` and ``bottom`` = (length, width), ``box`` = height of its upright part on top. The hole below is a lid."""
    def ring(s, z):
        return [(-s[0] / 2, -s[1] / 2, z), (s[0] / 2, -s[1] / 2, z), (s[0] / 2, s[1] / 2, z), (-s[0] / 2, s[1] / 2, z)]

    rings = [ring(bottom, 0), ring(top, height)] + ([ring(top, height + box)] if box else [])
    f = [[a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]] for a, b in zip(rings, rings[1:]) for i in range(4)]
    return Shape(*_sheets(f), lids=[_sheets([rings[0]])], **{"name": "The hopper", **more})


def turned(profile, sides=40, close=(True, True), **more):
    """Turned about x: a drum or a round tank from (x, radius) points. ``close``: its two ends are walls; False = a hole, made
    a lid (for a drum: ``close=(True, False)``, the mouth at the far end)."""
    a = np.arange(sides) * 2 * math.pi / sides
    rings = [[(x, r * math.cos(q), r * math.sin(q)) for q in a] for x, r in profile]
    f = [[p[i], p[(i + 1) % sides], q[(i + 1) % sides], q[i]] for p, q in zip(rings, rings[1:]) for i in range(sides)]
    f += [r for r, c in zip((rings[0], rings[-1]), close) if c]
    lids = [_sheets([r]) for r, c in zip((rings[0], rings[-1]), close) if not c]
    return Shape(*_sheets(f), lids=lids, **{"name": "The drum", **more})


def drum_of(verts, tris, axis, at, mouth=None, name="The drum", stations=24):
    """A mixer's drum from its mesh, whatever blades are in it: its outside turned about ``axis`` (own axes) through ``at``.
    ``mouth``: a point on the side where it is open (None = its narrow end). Returns (``Shape`` in the drum's axes – x along
    the axis towards the mouth, from ``at`` –, the axis towards the mouth in the part's own axes)."""
    v, t = _mesh(verts, tris, name)
    a, p = np.asarray(axis, float), np.asarray(at, float)
    if np.linalg.norm(a) < 1e-9:
        raise ValueError(f"{name} needs an axis to turn about")
    a = a / np.linalg.norm(a)
    q = _edges(v, t, float(np.ptp(v, axis=0).max()) / 200) - p
    x = q @ a
    r = np.linalg.norm(q - x[:, None] * a, axis=1)
    lo, hi = float(x.min()), float(x.max())
    k = np.clip(((x - lo) / max(hi - lo, 1e-9) * stations).astype(int), 0, stations - 1)
    big = np.zeros(stations)
    np.maximum.at(big, k, r)
    if big.max() < 1e-4:
        raise NoInside(f"{name} is not round about this axis")
    big = np.maximum(big, big.max() * 0.02)
    end = (np.asarray(mouth, float) - p) @ a > (lo + hi) / 2 if mouth is not None else big[-3:].mean() <= big[:3].mean()
    line = [(lo + (i + 0.5) * (hi - lo) / stations, big[i]) for i in range(stations)]
    line = [(lo, big[0])] + line + [(hi, big[-1])]
    if not end:
        line, a = [(-u, w) for u, w in reversed(line)], -a
    return turned(line, close=(True, False), name=name), a
