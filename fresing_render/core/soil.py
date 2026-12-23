"""Soil that moves: the live ground (task 0861a, study 0795). NumPy only: no Blender, no graphics card, no helper.

The ground is a height map in tiles of ``TILE`` x ``TILE`` cells. A part that moves through it (``Tool``) cuts it with its
real shape, pushes the soil aside, and what is too steep slides to the soil's natural slope. Only tiles the soil moved in
exist, and only tiles where something still moves cost time, so a trench may be as long as it likes, in any direction.
It looks right; it is no calculation of depth, forces or stability. Hand-over note: ``tasks/0861/SOIL-API.md``.

Per cell: ``S`` the soil's height (the tool left out), ``L`` how much of its top is loose (dug, fallen, heaped; it takes
``swell`` times the room), ``D`` how far it sank or rose by "falls in again". Heights count from ``Field.z0``.

**The books.** A cell holds ``S - L + L / swell`` of firm soil. ``Sim.amount()`` adds that up over the ground, with what
was taken away and what wheels pressed together: it stays 0 whatever the tools do.

**One step** (``Sim.step``): 1 every tool goes a short way and cuts what it passes through; what was there is thrown out
over the tool's nearest side, where it runs off at once (so that a big heap is no steeper than a small one); 2 walls of
firm soil that stand too high break; 3 cells next to and two from each other give each other what is too steep; 4 the
trench falls in again.

**The same film from the same input:** no clock, no random numbers, tiles are never changed in place (a kept state is a
copy of a small dict), and ``Film`` works every frame out from the first one in the same steps.
"""

from __future__ import annotations

import copy
import math
import time
from dataclasses import dataclass

import numpy as np

F = np.float32
TILE = 40                    # cells: 1 m at 2.5 cm = two steps of the app's terrain
CELLS = (0.025, 0.05, 0.10, 0.25)      # m: the terrain's 0.5 m by a whole number (0795's HELPER-API.md)
ZERO = np.zeros((TILE, TILE), F)
ZERO.flags.writeable = False
FLAT = (ZERO, ZERO, ZERO, 0.0)

HZ = 50.0                    # slides a second
PASSES = (2, 1)              # a slide: between cells two apart, then between neighbours
EASE = 0.95                  # of the slope: slides end a little over what they aim at, so about at the slope
MANY = 12                    # with more tiles awake, those away from the tools slide every second time
HOP = 3.0                    # cells a tool goes between two throws
SMALL = 1e-5                 # m: nothing smaller counts
FILM = 0.15                  # of a cell: a layer of loose soil as thin as this does not slide on
STEEP = 1.3                  # ground that was steeper than its soil's slope from the start stands up to this much steeper
CREEP = 0.0016               # of a cell: less than this in one go does not slide (so that it ends)
STILL = 0.01                 # of a cell: a tile where nothing moves more in one slide is at rest (mud, which creeps: half)
SLACK = 0.04                 # share by which a slope may be too steep before it slides
REACH = 36                   # cells round a cut in which what is thrown up runs off at once …
SETTLE = ((13, 7, 3), (11, 5, 2), (16, 9, 4))      # … between cells so far apart: in turn, so that no pattern is left
LIFT = 0.12                  # m: a tool whose top lies less than this over the undug ground goes under the soil


@dataclass(frozen=True)
class Soil:
    name: str
    slope: float          # deg: loose soil's natural slope
    firm: float           # deg: how steep undug soil stands
    stand: float          # m: how high a wall of undug soil stands before it breaks (0 = not at all)
    swell: float          # dug soil takes this much more room
    pack: float           # share of what a wheel or track presses down that is packed, not pushed aside
    rate: float           # how quickly it slides (1 = dry sand)
    lumps: float          # m: size of the lumps it breaks into
    dust: float           # 0 … 1


SOILS = {s.name: s for s in (                 # in this order: 0 … 4 where a number is kept (0795)
    Soil("Dry sand", 33.0, 34.0, 0.0, 1.10, 0.45, 1.0, 0.0, 1.0),
    Soil("Wet sand", 38.0, 80.0, 0.45, 1.18, 0.60, 0.8, 0.04, 0.0),
    Soil("Clay", 45.0, 88.0, 1.60, 1.25, 0.35, 0.45, 0.12, 0.0),
    Soil("Gravel", 38.0, 42.0, 0.0, 1.12, 0.25, 1.0, 0.03, 0.25),
    Soil("Mud", 6.0, 8.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0),
)}


def noise(i, j, seed=0):
    """0 … 1 per cell, the same for the same cell for ever."""
    h = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF).astype(F) / F(65535.0)


def smooth_noise(i, j, size, seed=0):
    x, y = np.asarray(i) / size, np.asarray(j) / size
    x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    u, v = (x - x0).astype(F), (y - y0).astype(F)
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return ((noise(x0, y0, seed) * (1 - u) + noise(x0 + 1, y0, seed) * u) * (1 - v)
            + (noise(x0, y0 + 1, seed) * (1 - u) + noise(x0 + 1, y0 + 1, seed) * u) * v)


# ---- the ground ------------------------------------------------------------------------------------------------------


class Field:
    """The ground. ``base(x, y)``: the undug height at world places (arrays; the app's terrain), None = flat at ``z0``.
    ``hard``: below it nothing moves (a height, or a function as ``base``). ``falls``: how much of a trench falls in
    again (0 … 1) within ``falls_time`` seconds. All heights kept and read here are world heights less ``z0``."""

    def __init__(self, soil="Dry sand", base=None, cell=CELLS[0], hard=None, z0=0.0, falls=0.0, falls_time=60.0):
        if isinstance(soil, int):
            soil = dict(enumerate(SOILS)).get(soil, soil)
        if not isinstance(soil, Soil) and soil not in SOILS:
            raise ValueError(f"No soil is called {soil!r}: " + ", ".join(SOILS))
        self.soil = soil if isinstance(soil, Soil) else SOILS[soil]
        if not cell > 0:
            raise ValueError("A cell needs a size")
        self.base, self.hard = base, hard
        self.cell = float(cell)
        self.z0 = float(z0)
        self.falls = min(max(float(falls), 0.0), 1.0)
        self.falls_time = max(float(falls_time), 0.1)
        self.tiles: dict = {}               # (tx, ty) -> (S, L, D, highest S), never changed in place
        self._made: dict = {}               # what is worked out once per tile (undug ground, hard ground …)

    def _once(self, what, tx, ty, make):
        k = (what, tx, ty)
        a = self._made.get(k)
        if a is None:
            if len(self._made) > 6000:
                self._made.clear()
            a = self._made[k] = make()
            a.flags.writeable = False
        return a

    def _heights(self, fn, tx, ty, pad=0, gap=0.0):
        i = np.arange(tx * TILE - pad, (tx + 1) * TILE + pad)
        j = np.arange(ty * TILE - pad, (ty + 1) * TILE + pad)
        X, Y = np.meshgrid((i + 0.5) * self.cell, (j + 0.5) * self.cell)
        z = np.broadcast_to(np.asarray(fn(X, Y) if callable(fn) else fn, np.float64), X.shape) - self.z0
        return np.nan_to_num(z, nan=gap, posinf=1e6, neginf=-1e6).astype(F)     # no height there: ``gap``

    def undug(self, tx, ty):
        """The undug ground of a tile."""
        if self.base is None:
            return ZERO
        return self._once("base", tx, ty, lambda: self._heights(self.base, tx, ty))

    def tile(self, tx, ty):
        """(S, L, D, highest S) of a tile."""
        t = self.tiles.get((tx, ty))
        if t is not None:
            return t
        if self.base is None:
            return FLAT
        g = self.undug(tx, ty)
        return g, ZERO, ZERO, float(self._once("top", tx, ty, lambda: np.array(g.max()))[()])

    def put(self, tx, ty, S, L, D):
        self.tiles[(tx, ty)] = (S, L, D, float(S.max()))

    def _window(self, i0, j0, nx, ny, get, outs):
        for ty in range(j0 // TILE, (j0 + ny - 1) // TILE + 1):
            for tx in range(i0 // TILE, (i0 + nx - 1) // TILE + 1):
                a, b = max(i0, tx * TILE), min(i0 + nx, (tx + 1) * TILE)
                c, d = max(j0, ty * TILE), min(j0 + ny, (ty + 1) * TILE)
                o = (slice(c - j0, d - j0), slice(a - i0, b - i0))
                q = (slice(c - ty * TILE, d - ty * TILE), slice(a - tx * TILE, b - tx * TILE))
                for out, src in zip(outs, get(tx, ty)):
                    out[o] = src[q]
        return outs

    def read(self, i0, j0, nx, ny):
        """(S, L) of the cells from (i0, j0) on, ``nx`` x ``ny`` of them, as new arrays (rows = y). Cell (i, j) has its
        middle at ((i + 0.5) cell, (j + 0.5) cell)."""
        return self._window(i0, j0, nx, ny, self.tile, (np.empty((ny, nx), F), np.empty((ny, nx), F)))

    def read_undug(self, i0, j0, nx, ny):
        if self.base is None:
            return np.zeros((ny, nx), F)
        return self._window(i0, j0, nx, ny, lambda x, y: (self.undug(x, y),), (np.empty((ny, nx), F),))[0]

    def read_hard(self, i0, j0, nx, ny):
        """The hard ground, or None."""
        if self.hard is None:
            return None
        return self._window(i0, j0, nx, ny, lambda x, y: (self._hard(x, y),), (np.empty((ny, nx), F),))[0]

    def _hard(self, tx, ty):
        """Never over the undug ground: what sticks out is ground, not soil."""
        return self._once("hard", tx, ty, lambda: np.minimum(self._heights(self.hard, tx, ty, gap=-1e6), self.undug(tx, ty)))

    def at(self, x, y):
        """The soil's height at world places (nearest cell)."""
        i = np.floor(np.asarray(x, np.float64) / self.cell).astype(np.int64)
        j = np.floor(np.asarray(y, np.float64) / self.cell).astype(np.int64)
        out = np.empty(i.shape, F)
        if not i.size:
            return out
        tx, ty = i // TILE, j // TILE
        key = (tx - tx.min()) * (int(ty.max() - ty.min()) + 1) + ty - ty.min()
        for k in np.unique(key):
            m = key == k
            a, b = int(tx[m][0]), int(ty[m][0])
            out[m] = self.tile(a, b)[0][j[m] - b * TILE, i[m] - a * TILE]
        return out

    def write(self, i0, j0, S, L, changed):
        """Put a window back where ``changed`` says so (a tool's cut: what had fallen in there starts anew)."""
        ny, nx = S.shape
        out = []
        for ty in range(j0 // TILE, (j0 + ny - 1) // TILE + 1):
            for tx in range(i0 // TILE, (i0 + nx - 1) // TILE + 1):
                a, b = max(i0, tx * TILE), min(i0 + nx, (tx + 1) * TILE)
                c, d = max(j0, ty * TILE), min(j0 + ny, (ty + 1) * TILE)
                o = (slice(c - j0, d - j0), slice(a - i0, b - i0))
                ch = changed[o]
                if not ch.any():
                    continue
                q = (slice(c - ty * TILE, d - ty * TILE), slice(a - tx * TILE, b - tx * TILE))
                s, l, h, _top = self.tile(tx, ty)
                s, l = s.copy(), l.copy()
                s[q], l[q] = S[o], L[o]
                if h is not ZERO:
                    h = h.copy()
                    h[q][ch] = 0
                self.put(tx, ty, s, l, h)
                out.append((tx, ty))
        return out

    def volume(self):
        """Firm soil more than on the undug ground, m3 (loose soil counted without its extra room)."""
        w = 1.0 - 1.0 / self.soil.swell
        v = 0.0
        for (tx, ty), (s, l, _h, _top) in self.tiles.items():
            v += float((s.astype(np.float64) - self.undug(tx, ty)).sum()) - w * float(l.sum(dtype=np.float64))
        return v * self.cell ** 2


# ---- the tools -------------------------------------------------------------------------------------------------------


def _rays(v, t, n, s, eps):
    """Where lines parallel to x, y and z, ``s`` apart, pass through the triangles: points that do not depend on how the
    faces are cut into triangles, the same left and right on a part that is the same left and right."""
    out = []
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3
        A, B, C = (v[t[:, k]] for k in range(3))
        lo = np.minimum(np.minimum(A, B), C)[:, (a, b)] / s - 0.5
        hi = np.maximum(np.maximum(A, B), C)[:, (a, b)] / s - 0.5
        k0, k1 = np.ceil(lo - 1e-6).astype(np.int64), np.floor(hi + 1e-6).astype(np.int64)
        m = np.maximum(k1 - k0 + 1, 0)
        area = (B[:, a] - A[:, a]) * (C[:, b] - A[:, b]) - (B[:, b] - A[:, b]) * (C[:, a] - A[:, a])
        num = m[:, 0] * m[:, 1] * (np.abs(area) > 1e-14)
        todo = np.nonzero(num)[0]
        while len(todo):                                                # at most a few million lines at a time
            k = max(1, int(np.searchsorted(np.cumsum(num[todo]), 4_000_000)))
            f, todo = todo[:k], todo[k:]
            r = np.repeat(f, num[f])
            i = np.arange(len(r)) - np.repeat(np.cumsum(num[f]) - num[f], num[f])
            p = (k0[r, 0] + i // m[r, 1] + 0.5) * s
            q = (k0[r, 1] + i % m[r, 1] + 0.5) * s
            u = ((p - A[r, a]) * (C[r, b] - A[r, b]) - (q - A[r, b]) * (C[r, a] - A[r, a])) / area[r]
            w = ((B[r, a] - A[r, a]) * (q - A[r, b]) - (B[r, b] - A[r, b]) * (p - A[r, a])) / area[r]
            ok = (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)
            r, u, w = r[ok], u[ok], w[ok]
            x = np.empty((len(r), 3))
            x[:, a], x[:, b] = p[ok], q[ok]
            x[:, ax] = A[r, ax] + u * (B[r, ax] - A[r, ax]) + w * (C[r, ax] - A[r, ax])
            out.append(x - n[r] * eps)
    return out


def _edges(v, t, n, s, eps):
    """Points on the sharp edges (a share's nose, a blade's rim), once per face that meets there."""
    q = np.unique(np.round(v / 1e-6).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
    e = np.concatenate([t[:, (0, 1)], t[:, (1, 2)], t[:, (2, 0)]])
    f = np.tile(np.arange(len(t)), 3)
    k = np.sort(q[e], axis=1)
    k = k[:, 0] * (int(q.max()) + 1) + k[:, 1]
    _u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    mean = np.stack([np.bincount(inv, n[f][:, c]) for c in range(3)], 1)
    sharp = (np.linalg.norm(mean, axis=1) / cnt < 0.97) | (cnt == 1)    # the faces' directions differ by 28 deg or more
    m = sharp[inv]
    e, f = e[m], f[m]
    a, b = v[e[:, 0]], v[e[:, 1]]
    half = np.linalg.norm(b - a, axis=1) / 2
    num = np.minimum(np.ceil(half / (s * 0.5)).astype(np.int64), 4000)  # steps each way from the edge's middle
    r = np.repeat(np.arange(len(e)), 2 * num + 1)
    if not len(r):
        return []
    i = np.arange(len(r)) - np.repeat(np.cumsum(2 * num + 1) - (2 * num + 1), 2 * num + 1) - num[r]
    x = (a[r] + b[r]) / 2 + (b[r] - a[r]) / 2 * (i / (num[r] + 0.2))[:, None]   # (not its very ends)
    return [x - n[f[r]] * eps]


class Tool:
    """A body that moves the ground: a triangle mesh in metres in its own axes (a scale worked in). ``press``: a wheel, a
    track or a skid that packs part of what is under it. ``takes``: how much of the soil in its way it takes away
    (0 … 1: a dredge head, a suction pipe)."""

    def __init__(self, verts, tris, press=False, takes=0.0, cell=CELLS[0], name="The part"):
        v = np.asarray(verts, np.float64).reshape(-1, 3)
        t = np.asarray(tris, np.int64).reshape(-1, 3)
        if not len(t) or not len(v):
            raise ValueError(f"{name} has no surface")
        if t.min() < 0 or t.max() >= len(v):
            raise ValueError(f"{name} has a face without its corners")
        if not np.isfinite(v).all():
            raise ValueError(f"{name} has broken points in its shape")
        self.name, self.press = name, bool(press)
        self.takes = min(max(float(np.nan_to_num(takes)), 0.0), 1.0)
        n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        size = np.linalg.norm(n, axis=1, keepdims=True)
        n = n / np.maximum(size, 1e-30)
        mid = (v[t].min((0, 1)) + v[t].max((0, 1))) / 2
        s = max(cell * 0.7, math.sqrt(float(size.sum()) / 2 / 400_000))
        w = v - mid
        p = np.concatenate(_rays(w, t, n, s, cell * 0.004) + _edges(w, t, n, s, cell * 0.004) + [np.zeros((0, 3))])
        if len(p) < 50:                                                 # smaller than a cell
            p = np.concatenate([p, w[np.unique(t)]])
        self.points = np.ascontiguousarray(p.T, F)       # (3, n), counted from the middle of its shape: its origin may lie anywhere
        self.mid = mid
        self.radius = float(np.sqrt((p ** 2).sum(1).max()))
        self.last = None                    # its place at the end of the step before, as it was given
        self._at = None                     # where its middle is at the end of the step before (a matrix, less ``z0``)
        self._zlo = self._key = None        # what it covers there: (i0, j0, lowest point, top per cell)
        self._seen = -1e9                   # points up to this height were looked at


def cell_for(tools):
    """The cell that fits the parts: ``tools`` = [(verts, press), …]. About 20 cells over a share or blade, 16 over a
    wheel's width; bigger when the largest part would cover too many."""
    want, big = 1e9, 0.0
    for verts, press in tools:
        if not len(verts):
            continue
        d = np.sort(np.ptp(np.asarray(verts, np.float64).reshape(-1, 3), axis=0))
        want = min(want, d[0] / 16 if press else d[1] / 20)
        big = max(big, d[1] * d[2])
    good = [c for c in CELLS if c <= want * 1.001] or [CELLS[0]]
    k = CELLS.index(good[-1])
    while k < len(CELLS) - 1 and big / CELLS[k] ** 2 > 400_000:
        k += 1
    return CELLS[k]


def _along(p, row, more):
    """Points (3, n) along one row of a matrix. (Not ``@``: NumPy would start threads for it, which wait for each other
    when several programs calculate at once.)"""
    return p[0] * F(row[0]) + p[1] * F(row[1]) + p[2] * F(row[2]) + F(more)


def between(A, B, t):
    """The place a share ``t`` of the way from A to B: along a line, or – when it turns – round the axis that takes it
    there in one turn (an arm swings along its circle)."""
    R = B[:3, :3] @ A[:3, :3].T
    ang = math.acos(min(max((np.trace(R) - 1) / 2, -1.0), 1.0))
    M = np.eye(4)
    d = B[:3, 3] - A[:3, 3]
    M[:3, 3] = A[:3, 3] + d * t
    if ang > 1e-4:
        if ang < math.pi - 1e-3:
            k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
        else:                                                           # half a turn: the axis is what stays
            k = (R + np.eye(3))[:, int(np.argmax(np.diag(R)))]
        k = k / max(float(np.linalg.norm(k)), 1e-12)
        if t == 1:
            return B
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        turn = np.eye(3) + math.sin(ang * t) * K + (1 - math.cos(ang * t)) * K @ K
        up = (d @ k) * k
        c = (d - up) / 2 + np.cross(k, d - up) / (2 * math.tan(ang / 2))        # from A to the axis
        M[:3, :3] = turn @ A[:3, :3]
        M[:3, 3] = A[:3, 3] + up * t + c - turn @ c
    else:
        M[:3, :3] = B[:3, :3]
    return M


# ---- small helpers on windows (…, ny, nx) ----------------------------------------------------------------------------


def _grow(a, how, times=1):
    """The highest (``np.maximum`` / ``np.logical_or``) or lowest of each cell and its 8 neighbours."""
    for _ in range(times):
        for up, dn in (((..., slice(1, None), slice(None)), (..., slice(None, -1), slice(None))),
                       ((..., slice(1, None)), (..., slice(None, -1)))):
            b = a.copy()
            how(b[up], a[dn], out=b[up])
            how(b[dn], a[up], out=b[dn])
            a = b
    return a


def _cross(a, how):
    """The same with the 4 neighbours beside it."""
    b = a.copy()
    how(b[1:], a[:-1], out=b[1:])
    how(b[:-1], a[1:], out=b[:-1])
    how(b[:, 1:], a[:, :-1], out=b[:, 1:])
    how(b[:, :-1], a[:, 1:], out=b[:, :-1])
    return b


def _smooth(a):
    a = np.pad(a, 1, mode="edge")
    a = (a[:-2] + 2 * a[1:-1] + a[2:]) * F(0.25)
    return (a[:, :-2] + 2 * a[:, 1:-1] + a[:, 2:]) * F(0.25)


def _box(a):
    j, i = np.nonzero(a)
    return j.min(), j.max() + 1, i.min(), i.max() + 1


def _on_the_way(z, a, step, m):
    """The highest of ``z`` from each of the cells ``a`` to ``m`` cells on in this direction."""
    z = z.reshape(-1)
    top = np.maximum(z[a], z[a + step * m])
    for q in range(1, m):
        np.maximum(top, z[a + step * q], out=top)
    return top


DIRS = ((0, 1), (1, 0), (1, 1), (1, -1))                        # four pairs of neighbours
GRAVITY = 9.81
CRUMB_LIFE = 4.0             # s
CRUMBS = 12                  # new ones at most at each cut and each slide …
ALIVE = 6000                 # … and in all


class Sim:
    """The ground and the tools that move it."""

    def __init__(self, field: Field, tools=(), crumbs=True):
        self.f = field
        self.tools = [copy.copy(t) for t in tools]      # (where a tool stands is this Sim's own)
        self.want_crumbs = crumbs
        self.flows = field.soil.slope <= 15  # mud flows wide and flat: half as many slides, of one pass in turn
        self.hz = HZ / 2 if self.flows else HZ
        self.far = max(PASSES) if self.flows else sum(PASSES)   # cells a slide reaches
        self.awake: set = set()             # tiles in which something may still move
        self.falling: set = set()           # tiles that fall in again
        self.t = 0.0
        self.taken = 0.0                    # firm m3 taken away
        self.packed = 0.0                   # firm m3 pressed together under wheels
        self._debt = 0.0
        self._turn = 0
        self._go = 0
        self._fell = 0.0                    # when "falls in again" last ran
        self._births: tuple = ()            # loose crumbs: arrays of (x, y, z, vx, vy, vz, born, size)

    def amount(self):
        """The soil's books in firm m3: 0 as long as none is lost or won."""
        return self.f.volume() + self.taken + self.packed

    # ---- keeping a state ---------------------------------------------------------------------------------------
    def keep(self):
        """The state, small: it shares its tiles with the others."""
        return (dict(self.f.tiles), frozenset(self.awake), frozenset(self.falling), self.t,
                tuple((t.last, t._at, t._zlo, t._key, t._seen) for t in self.tools),
                self.taken, self.packed, self._debt, self._turn, self._go, self._fell, self._births)

    def back(self, state):
        self.f.tiles, self.awake, self.falling, self.t = dict(state[0]), set(state[1]), set(state[2]), state[3]
        for t, mine in zip(self.tools, state[4]):
            t.last, t._at, t._zlo, t._key, t._seen = mine
        self.taken, self.packed, self._debt, self._turn, self._go, self._fell, self._births = state[5:]

    # ---- a step ----------------------------------------------------------------------------------------------------
    def step(self, places, dt):
        """Every tool to its place (4 x 4 world matrices without a scale; None = away) in ``dt`` seconds. A tool that was
        away, or comes from farther than 1.5 m or its own size, is lowered into the ground there: nothing in between is
        cut. Returns the tiles that changed."""
        old = dict(self.f.tiles)
        c = self.f.cell
        dt = min(max(float(np.nan_to_num(dt)), 0.0), 1e6)
        ways, n = [], 1
        for tool, M in zip(self.tools, list(places) + [None] * len(self.tools)):
            M = None if M is None else np.array(M, np.float64)
            if M is None or M.shape != (4, 4) or not np.isfinite(M).all():
                if tool._at is not None:
                    self._wake(tool)
                tool.last = tool._at = tool._key = None
                continue
            tool.last = M.copy()
            M[:3, 3] += M[:3, :3] @ tool.mid
            M[2, 3] -= self.f.z0
            A = tool._at
            if A is not None:
                far = float(np.linalg.norm(M[:3, 3] - A[:3, 3]))
                turn = math.acos(min(max((np.trace(M[:3, :3] @ A[:3, :3].T) - 1) / 2, -1.0), 1.0))
                if far > max(1.5, tool.radius):
                    self._wake(tool)
                    A = None
                else:
                    hops = (far * (1 + 0.6 * (turn / math.pi) ** 2) + turn * tool.radius) / c
                    n = max(n, math.ceil(hops / HOP))
            ways.append((tool, A, M))
        n = min(n, 24)
        self._debt += dt * self.hz
        slides = int(self._debt + 1e-6)
        self._debt = max(self._debt - slides, 0.0)
        slides, done = min(slides, 50), 0
        for k in range(n):
            for tool, A, M in ways:
                if A is None and k:
                    continue
                if A is not None and np.array_equal(A, M) and k:
                    continue
                P0 = None if A is None else (A if k == 0 else between(A, M, k / n))
                P1 = M if A is None or k == n - 1 else between(A, M, (k + 1) / n)
                self._cut(tool, P0, P1)
            while done < (slides * (k + 1)) // n:
                self._slide()
                done += 1
        self.t += dt
        if self.f.falls > 0:
            self._fall()
        if self._births:
            self._births = tuple(b for b in self._births if self.t - b[0, 6] < CRUMB_LIFE)
        return {k for k, v in self.f.tiles.items() if old.get(k) is not v}

    # ---- the tool in the ground ---------------------------------------------------------------------------------------
    def _level(self, tool, *places):
        """How high the soil may be round a tool at these places."""
        c, r, top = self.f.cell * TILE, tool.radius, -1e9
        for P in places:
            for ty in range(math.floor((P[1, 3] - r) / c), math.floor((P[1, 3] + r) / c) + 1):
                for tx in range(math.floor((P[0, 3] - r) / c), math.floor((P[0, 3] + r) / c) + 1):
                    top = max(top, self.f.tile(tx, ty)[3])
        return top + 0.05

    @staticmethod
    def _near(tool, level, places):
        """The tool's points that come under this height at one of these places."""
        z = None
        for P in places:
            q = _along(tool.points, P[2], P[2, 3])
            z = q if z is None else np.minimum(z, q)
        return tool.points[:, z < level]

    def _span(self, pts, places):
        """The lowest and highest point of a tool over every cell, all these places together: (i0, j0, zlo, zhi)."""
        if not pts.size:
            return None
        c = self.f.cell
        oi, oj = math.floor(places[-1][0, 3] / c), math.floor(places[-1][1, 3] / c)     # 32 bits, counted from the tool
        I, J, Z = [], [], []
        for P in places:
            I.append(np.floor(_along(pts, P[0], P[0, 3] - oi * c) / F(c)).astype(np.int64))
            J.append(np.floor(_along(pts, P[1], P[1, 3] - oj * c) / F(c)).astype(np.int64))
            Z.append(_along(pts, P[2], P[2, 3]))
        i, j, z = (np.concatenate(a) if len(a) > 1 else a[0] for a in (I, J, Z))
        i0, j0 = int(i.min()) - 2, int(j.min()) - 2
        nx, ny = int(i.max()) + 3 - i0, int(j.max()) + 3 - j0
        if nx * ny > 16_000_000:
            return None
        k = (j - j0) * nx + (i - i0)
        lo, hi = np.full(nx * ny, np.inf, F), np.full(nx * ny, -np.inf, F)
        np.minimum.at(lo, k, z)
        np.maximum.at(hi, k, z)
        lo, hi = lo.reshape(ny, nx), hi.reshape(ny, nx)
        # a cell between the points takes its neighbours' height: grown by one cell, then shrunk again
        return (i0 + oi, j0 + oj, _grow(_grow(lo, np.minimum), np.maximum), _grow(_grow(hi, np.maximum), np.minimum))

    def _over(self, tool, P, z, i0, j0, shape):
        """The cells of a window where the tool goes on above height ``z`` (``_near`` leaves those points out)."""
        out = np.zeros(shape, bool)
        p = tool.points[:, _along(tool.points, P[2], P[2, 3]) >= F(z)]
        if p.size:
            c = self.f.cell
            i = np.floor(_along(p, P[0], P[0, 3] - i0 * c) / F(c)).astype(np.int64)
            j = np.floor(_along(p, P[1], P[1, 3] - j0 * c) / F(c)).astype(np.int64)
            ok = (i >= 0) & (j >= 0) & (i < shape[1]) & (j < shape[0])
            out[j[ok], i[ok]] = True
            out = _grow(out, np.logical_or)
        return out

    def _covers(self, i0, j0, nx, ny, spans=None):
        """What the tools cover in a window: (lowest point, top) per cell; inf where there is none, and a top of inf
        where a tool goes on above the soil. Not the tools that take all soil: there it may run in."""
        Z, T = np.full((ny, nx), np.inf, F), np.full((ny, nx), np.inf, F)
        for i, j, lo, top in spans or [t._zlo for t in self.tools if t._zlo is not None and t.takes < 1]:
            a, b = max(i0, i), min(i0 + nx, i + lo.shape[1])
            p, q = max(j0, j), min(j0 + ny, j + lo.shape[0])
            if a < b and p < q:
                o, src = (slice(p - j0, q - j0), slice(a - i0, b - i0)), (slice(p - j, q - j), slice(a - i, b - i))
                lo, top = lo[src], top[src]
                on = np.isfinite(lo)
                T[o] = np.where(on, np.where(np.isfinite(Z[o]), np.maximum(T[o], top), top), T[o])
                Z[o] = np.minimum(Z[o], lo)
        return Z, T

    def _wake(self, tool):
        """The tool goes away: the soil round it may slide."""
        sp = tool._zlo
        if sp is None:
            return
        ny, nx = sp[2].shape
        for ty in range((sp[1] - self.far) // TILE, (sp[1] + ny + self.far) // TILE + 1):
            for tx in range((sp[0] - self.far) // TILE, (sp[0] + nx + self.far) // TILE + 1):
                if (tx, ty) in self.f.tiles:
                    self.awake.add((tx, ty))
        tool._zlo = None

    def _place(self, tool, P, pts, level):
        """The tool stands at P: remember what it covers, wake the ground when it moved."""
        key = P.tobytes()
        if pts is None:
            return tool._zlo
        moved = tool._at is None or not np.array_equal(tool._at, P)
        if moved:
            self._wake(tool)
        sp = self._span(pts, [P])
        if sp is not None and pts.shape[1] < tool.points.shape[1]:      # where it goes on above the soil it has no top
            sp[3][self._over(tool, P, level - 0.01, sp[0], sp[1], sp[3].shape)] = np.inf
        tool._zlo = sp
        tool._key, tool._seen = key, level
        if moved and sp is not None:
            old = tool._zlo
            self._wake(tool)
            tool._zlo = old
        tool._at = P
        return tool._zlo

    @staticmethod
    def _both(p, q):
        """Two spans as one."""
        if p is None or q is None:
            return p or q or (0, 0, np.full((1, 1), np.inf, F), np.full((1, 1), -np.inf, F))
        i0, j0 = min(p[0], q[0]), min(p[1], q[1])
        nx = max(p[0] + p[2].shape[1], q[0] + q[2].shape[1]) - i0
        ny = max(p[1] + p[2].shape[0], q[1] + q[2].shape[0]) - j0
        lo, hi = np.full((ny, nx), np.inf, F), np.full((ny, nx), -np.inf, F)
        for i, j, a, b in (p, q):
            o = (slice(j - j0, j - j0 + a.shape[0]), slice(i - i0, i - i0 + a.shape[1]))
            np.minimum(lo[o], a, out=lo[o])
            np.maximum(hi[o], b, out=hi[o])
        return i0, j0, lo, hi

    def _cut(self, tool, P0, P1):
        f, c, soil = self.f, self.f.cell, self.f.soil
        if P0 is None or np.array_equal(P0, P1):
            way = [P1]
        else:
            far = max(float(np.linalg.norm((P1 - P0)[:3, 3])),
                      float(np.linalg.norm((P1 - P0)[:3, :3])) * tool.radius) / c
            k = min(max(1, math.ceil(far)), 40)
            way = [between(P0, P1, (q + 1) / k) for q in range(k - 1)] + [P1]
        level = self._level(tool, *way)
        pts = None if tool._key == P1.tobytes() and level <= tool._seen else self._near(tool, level, way)
        now = self._place(tool, P1, pts, level)
        if now is None and len(way) == 1:
            return
        i0, j0, zlo, zhi = now if len(way) == 1 else self._both(now, self._span(pts, way[:-1]))
        ny, nx = zlo.shape
        S, L = f.read(i0, j0, nx, ny)
        H = f.read_hard(i0, j0, nx, ny)
        if H is not None:
            zlo = np.maximum(zlo, H)
        inside = zlo < S - F(SMALL)
        if not inside.any():
            return
        # only a window round what is cut, with room for the throw
        a, b, p, q = _box(inside)
        depth = float((S - zlo)[inside].max())
        r = min(max(0.16 * depth / c, 1.0), 10.0)                       # cells beside the tool that give way with it
        reach = int(min(8 + 1.5 * depth / c, REACH))                    # … and how far what is thrown up runs
        half, body = 0, np.pad(np.isfinite(zlo), 1)                     # half the tool's width: so far out of its way
        while half < 40 and body.any():
            body = _grow(body, np.logical_and) if half % 2 else _cross(body, np.logical_and)
            half += 1
        m = max(int(r) + 6 + half, reach)
        i1, j1, w, h = i0 + p - m, j0 + a - m, q - p + 2 * m, b - a + 2 * m

        def put(src, at, fill):
            out = np.full((h, w), fill, src.dtype)
            di, dj = at[0] - i1, at[1] - j1
            sy, sx = src.shape
            ya, yb, xa, xb = max(0, dj), min(h, dj + sy), max(0, di), min(w, di + sx)
            if ya < yb and xa < xb:
                out[ya:yb, xa:xb] = src[ya - dj:yb - dj, xa - di:xb - di]
            return out

        zhi = put(zhi, (i0, j0), -np.inf)
        zlo = put(zlo, (i0, j0), np.inf)
        cover, tops = self._covers(i1, j1, w, h)
        S, L = f.read(i1, j1, w, h)
        S0, L0 = S.copy(), L.copy()
        inside = zlo < S - F(SMALL)
        ground = f.read_undug(i1, j1, w, h)
        under = inside & (zhi < S) & (zhi < ground + F(LIFT))
        if under.any():
            if tool.takes > 0:
                under[:] = False                                        # what lies over a dredge head comes down into it
            else:                                                       # (it came from a little further back)
                on = now is not None and np.isfinite(now[2]) & np.isinf(now[3])
                if np.any(on):
                    under &= ~_grow(put(on, now[:2], False), np.logical_or, 1 + int(HOP))
        sw = F(soil.swell)
        if under.any():                                                 # it goes under the soil: that is broken up
            firm = np.where(under, np.clip(S - zhi - L, 0, 0.6), 0).astype(F)
            L += firm * sw
            S += firm * (sw - 1)
        push = inside & ~under
        if push.any():
            out = np.where(push, S - zlo, 0).astype(F)
            loose = np.minimum(out, L)
            firm = (out - loose) + loose / sw                           # what it is as firm soil
            S = np.where(push, zlo, S)
            L = L - loose
            area = c * c
            if tool.takes > 0:
                self.taken += float((firm * F(tool.takes)).sum(dtype=np.float64)) * area
                firm = firm * F(1 - tool.takes)
            if tool.press and soil.pack > 0:
                self.packed += float((firm * F(soil.pack)).sum(dtype=np.float64)) * area
                firm = firm * F(1 - soil.pack)
            if tool.takes < 1:
                go = np.zeros(2) if P0 is None else (P1 - P0)[:2, 3]
                low = min(0.25, depth / 2) + 0.002                      # no room under a flank as low as that
                add = self._throw(firm * sw, cover <= S + F(low), go, r, tool.press)
                S = S + add
                L = L + add
                (s, l), at = self._settle(S, L, add, cover, tops, reach)
                S[at], L[at] = s, l
                if self.want_crumbs:
                    self._crumble(i1, j1, S, add, go, 1.0)
        ch = (S != S0) | (L != L0)
        if ch.any():
            keys = f.write(i1, j1, S, L, ch)
            far, near = self.far, []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    near.append([])
                    for tx, ty in keys:                                 # which borders it comes near to
                        x, y = tx * TILE - i1, ty * TILE - j1
                        xa, xb = x + (TILE - far if dx > 0 else 0), x + (far if dx < 0 else TILE)
                        ya, yb = y + (TILE - far if dy > 0 else 0), y + (far if dy < 0 else TILE)
                        near[-1].append(ch[max(ya, 0):max(yb, 0), max(xa, 0):max(xb, 0)].any())
            self._moved(keys, near)

    def _throw(self, E, body, go, r, press):
        """The soil ``E`` (loose, m) in the tool's way goes out over its nearest side, more of it ahead, and lies down
        within ``r`` cells beside it. Nothing is lost."""
        ny, nx = E.shape
        whole = float(E.sum(dtype=np.float64))
        add = np.zeros(E.shape, np.float64)
        if whole <= 0:
            return add.astype(F)
        free = ~body
        free[(0, -1), :] = free[:, (0, -1)] = True
        # how many cells it is to the tool's side, and which way
        dist = np.zeros(E.shape, F)
        b, k = ~free, 0
        while b.any() and k < 200:
            dist += b
            b = _cross(b, np.logical_and) if k % 2 else _grow(b, np.logical_and)
            k += 1
        d = _smooth(_smooth(dist))
        gx, gy = np.zeros_like(d), np.zeros_like(d)
        gx[:, 1:-1] = (d[:, :-2] - d[:, 2:]) / 2
        gy[1:-1] = (d[:-2] - d[2:]) / 2
        s = math.hypot(*go)
        if s > 1e-6 and not press:
            gx += F(0.25 * go[0] / s)
            gy += F(0.25 * go[1] / s)
        lots = ((0.0, 0.4), (r / 3, 0.3), (2 * r / 3, 0.2), (r, 0.1))
        e = E.astype(np.float64)
        flat = free.reshape(-1)
        for turn in range(12):
            j, i = np.nonzero(e)
            if not len(j):
                break
            v = e[j, i]
            u, w = gx[j, i].astype(np.float64), gy[j, i].astype(np.float64)
            g = np.hypot(u, w)
            lost = g < 0.05                                             # the middle of a tool that only sinks: all ways
            if lost.any():
                jj, ii, vv = j[lost], i[lost], v[lost] / 8
                way = [(math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)) for a in range(8)]
                j, i = np.concatenate([j[~lost]] + [jj] * 8), np.concatenate([i[~lost]] + [ii] * 8)
                v = np.concatenate([v[~lost]] + [vv] * 8)
                u = np.concatenate([(u / np.maximum(g, 1e-9))[~lost]] + [np.full(len(jj), a) for a, _b in way])
                w = np.concatenate([(w / np.maximum(g, 1e-9))[~lost]] + [np.full(len(jj), a) for _b, a in way])
            else:
                u, w = u / g, w / g
            away = np.maximum(dist[j, i].astype(np.float64), 0) + 0.5
            to, much = [], []
            open_ = None                                                # a lot behind something else stays before it
            carry = np.zeros(len(v))
            for n, (more, share) in enumerate(lots):
                x = np.clip(i + u * (away + more), 0, nx - 1.001)
                y = np.clip(j + w * (away + more), 0, ny - 1.001)
                xi, yi = x.astype(np.int64), y.astype(np.int64)
                p, q = x - xi, y - yi
                k0 = yi * nx + xi
                ks = (k0, k0 + 1, k0 + nx, k0 + nx + 1)
                ws = ((1 - p) * (1 - q), p * (1 - q), (1 - p) * q, p * q)
                if n == 0:
                    first = (ks, ws)
                    got = v * share
                else:
                    good = open_.copy()
                    for kk in ks:
                        good &= flat[kk]
                    open_ = good
                    got = np.where(good, v * share, 0)
                    carry += np.where(good, 0, v * share)
                if open_ is None:
                    open_ = flat[ks[0]] & flat[ks[1]] & flat[ks[2]] & flat[ks[3]]
                if n and not open_.any():
                    continue
                to += ks
                much += [got * ww for ww in ws]
            if carry.any():
                to += first[0]
                much += [carry * ww for ww in first[1]]
            new = np.bincount(np.concatenate(to), np.concatenate(much), ny * nx).reshape(ny, nx)
            add += np.where(free, new, 0)
            e = np.where(free, 0, new)
            left = e.sum()
            if left < 0.01 * whole:
                break
        left = float(e.sum())
        if left > 0:                                                    # the last bit: all round the tool
            ring = free & _grow(body, np.logical_or)
            ring = ring if ring.any() else free
            add += ring * (left / ring.sum())
        add *= whole / add.sum()
        return add.astype(F)

    def _settle(self, S, L, add, cover, tops, reach):
        """What a tool throws up runs off at once: a heap before a wide blade is as high as its slopes let it stand,
        however big the blade is. Loose soil only, in the tool's window (nothing over its rim)."""
        soil, c = self.f.soil, self.f.cell
        j0, j1, i0, i1 = _box(add)
        at = (slice(max(j0 - reach, 0), j1 + reach), slice(max(i0 - reach, 0), i1 + reach))
        S, L, Z = S[at].copy(), L[at].copy(), None
        if np.isfinite(cover[at]).any():
            Z = (cover[at][None], tops[at][None])
        rim = np.ones(S.shape, bool)
        rim[1:-1, 1:-1] = False
        tl = math.tan(math.radians(soil.slope)) * c * 1.1
        whole, S, L, rim = (S, L), S[None], L[None], rim[None]
        self._turn += 1
        big = reach > 20 and (soil.slope > 15 or max(j1 - j0, i1 - i0) > 60)        # (mud runs by itself, save a wide heap)
        for q in range(2 if big else 1):
            for m in SETTLE[(self._turn + q) % 3][:3 - q]:
                if m > reach // 2:
                    continue
                self._give(S, L, None, None, Z, rim, m, tl, None, 0.125, F(soil.swell), c, 0.0)
        if soil.slope > 15:                                             # rounds it off (mud does that by itself)
            self._give(S, L, None, None, Z, rim, 1, tl * 0.3, None, 0.1, F(soil.swell), c, 0.0)
        return whole, at

    # ---- sliding -------------------------------------------------------------------------------------------------------
    def _moved(self, keys, near=None):
        """These tiles changed: awake, and so are the neighbours the change comes near to."""
        for n, (tx, ty) in enumerate(keys):
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if near is None or near[(dy + 1) * 3 + dx + 1][n]:
                        self.awake.add((tx + dx, ty + dy))
        if self.f.falls > 0:
            self.falling.update(keys)

    def _look(self):
        """Cells over which a wall's height is looked at: 10 cm."""
        return min(4, max(1, round(0.1 / self.f.cell)))

    def _pad(self):
        """Cells of the neighbours a tile needs round it, so that both work out the same at their border."""
        return self.far + (self._look() if self.f.soil.stand > 0 else 0)

    def _slide(self):
        """One go at everything that may still move, tile by tile in one big array."""
        if not self.awake:
            return
        zlo = {}
        pad = self._pad()
        for tool in self.tools:                                         # which tiles a tool stands in
            sp = tool._zlo
            if sp is None or tool.takes >= 1:
                continue
            ny, nx = sp[2].shape
            for ty in range((sp[1] - pad) // TILE, (sp[1] + ny + pad) // TILE + 1):
                for tx in range((sp[0] - pad) // TILE, (sp[0] + nx + pad) // TILE + 1):
                    zlo.setdefault((tx, ty), []).append(sp)
        keys, wait = sorted(self.awake), set()
        self._go = (self._go + 1) % 4
        if (self._go // 2 if self.flows else self._go % 2) and zlo and len(keys) > MANY:
            wait = {k for k in keys if k not in zlo}
            keys = [k for k in keys if k in zlo]
        self.awake = wait
        with_ = [k for k in keys if k in zlo]
        without = [k for k in keys if k not in zlo]
        all_ = set(keys)
        todo = [(b[k:k + 24], z) for b, z in ((with_, zlo), (without, None)) for k in range(0, len(b), 24)]
        done = [self._slide_tiles(b, all_, z) for b, z in todo]         # all from the same ground, then all written
        gone = []
        for b, (S, L, S0, L0) in zip((b for b, _z in todo), done):
            ch = (S != S0) | (L != L0)
            busy = ch.any((1, 2))
            if not busy.any():
                continue
            lo, mid, hi = slice(None, self.far), slice(None), slice(-self.far, None)
            still = np.abs(S - S0).max((1, 2)) < F(STILL * self.f.cell / (1 if self.f.soil.slope > 15 else 2))
            ch &= ~still[:, None, None]
            near = [ch[:, y, x].any((1, 2))[busy] for y in (lo, mid, hi) for x in (lo, mid, hi)]
            some = [k for k, y in zip(b, busy) if y]
            for n, k in zip(np.nonzero(busy)[0], some):
                self.f.put(*k, S[n].copy(), L[n].copy(), self.f.tile(*k)[2])
            self._moved(some, near)
            if self.want_crumbs:
                gone += [(k, S[n], np.maximum(S[n] - S0[n], 0)) for n, k in zip(np.nonzero(busy)[0], some)]
        if gone:
            self._crumble_slid(gone)

    def _slide_tiles(self, keys, all_, zlo):
        f, soil, c, PAD = self.f, self.f.soil, self.f.cell, self._pad()
        n, w = len(keys), TILE + 2 * PAD
        S, L = np.empty((n, w, w), F), np.empty((n, w, w), F)
        G = None if f.base is None else np.empty((n, w, w), F)
        H = None if f.hard is None else np.empty((n, w, w), F)
        shut = np.zeros((n, w, w), bool)                                # tiles that do not take part in this go
        part = ((slice(0, PAD), slice(TILE - PAD, TILE)), (slice(PAD, PAD + TILE), slice(0, TILE)),
                (slice(PAD + TILE, w), slice(0, PAD)))
        for k, (tx, ty) in enumerate(keys):
            for dy in (0, 1, 2):
                oy, qy = part[dy]
                for dx in (0, 1, 2):
                    ox, qx = part[dx]
                    x, y = tx + dx - 1, ty + dy - 1
                    s, l = f.tile(x, y)[:2]
                    S[k, oy, ox], L[k, oy, ox] = s[qy, qx], l[qy, qx]
                    if (x, y) not in all_:
                        shut[k, oy, ox] = True
            if G is not None:
                G[k] = f._once("pad", tx, ty, lambda: f._heights(f.base, tx, ty, PAD))
            if H is not None:
                H[k] = f._once("hpad", tx, ty, lambda: f.read_hard(tx * TILE - PAD, ty * TILE - PAD, w, w).copy())
        Z = None
        if zlo is not None:
            Z = np.empty((n, w, w), F), np.empty((n, w, w), F)
            for k, (tx, ty) in enumerate(keys):
                Z[0][k], Z[1][k] = self._covers(tx * TILE - PAD, ty * TILE - PAD, w, w, zlo[(tx, ty)])
        core = (slice(None), slice(PAD, PAD + TILE), slice(PAD, PAD + TILE))
        S0, L0 = S[core].copy(), L[core].copy()
        if soil.stand > 0:
            self._break(S, L, G, H, Z, keys)
        tl, tf = (math.tan(math.radians(q)) * (EASE if soil.slope > 15 else 0.75) for q in (soil.slope, soil.firm))
        for m in PASSES[self._go % 2:][:1] if self.flows else PASSES:
            self._give(S, L, G, H, Z, shut, m, tl * c, tf * c, soil.rate / 8, F(soil.swell), c)
        return S[core], L[core], S0, L0

    @staticmethod
    def _give(S, L, G, H, Z, stop, m, tl, tf, rate, sw, cell, slack=SLACK):
        """Every two cells ``m`` apart at once: the higher one gives the lower one an eighth of what is too steep, of its
        loose soil first (an eighth: it has eight neighbours, so it never gives more than it has). ``tf`` None: loose soil
        only. Only the few pairs that are too steep are looked at closely; less than ``CREEP`` does not go."""
        _n, ny, nx = S.shape
        creep, film = CREEP * cell, FILM * cell
        s, l = S.reshape(-1), L.reshape(-1)
        closed = stop.reshape(-1)
        there = None
        if Z is not None and m > 1:                                     # what soil has to get over: the tools' tops
            there = np.where(Z[0] < S + F(0.02), Z[1], F(-np.inf))
        A, B, D, R, W = [], [], [], [], []
        for dj, di in DIRS:
            step = dj * nx + di
            dj, di = dj * m, di * m
            x0 = max(-di, 0)
            run = math.hypot(dj, di)
            dz = S[:, :ny - dj, x0:nx - max(di, 0)] - S[:, dj:, max(di, 0):nx - x0]
            k = np.flatnonzero(np.abs(dz) > F(tl * run + max(slack * tl * run, creep / rate)))
            if not len(k):
                continue
            j, i = np.divmod(k, dz.shape[2])
            if len(S) > 1:
                q, j = np.divmod(j, ny - dj)
                j += q * ny
            a = j * nx + i + x0
            b = a + step * m
            ok = ~(closed[a] | closed[b])
            if there is not None:                                       # never through a tool, only over it
                over = np.maximum(s[a], s[b]) - _on_the_way(there, a, step, m)
                ok &= over > 0
                W.append(over[ok])
            a = a[ok]
            A.append(a)
            B.append(b[ok])
            D.append(dz.reshape(-1)[k[ok]])
            R.append(np.full(len(a), run, F))
        if not A:
            return
        a, b, d, run = (np.concatenate(q) for q in (A, B, D, R))
        if not len(a):
            return
        up = d > 0
        hi, lo = np.where(up, a, b), np.where(up, b, a)
        ad = np.abs(d)
        Lu = l[hi]
        thin = np.maximum(Lu - F(film), 0)
        steep = run * F(tl)
        ql = np.minimum(ad - steep, thin)
        if W:
            ql = np.minimum(ql, np.concatenate(W))
        qf = None
        if tf is not None:
            stands = run * F(tf)
            if G is not None:                                           # ground nobody touched stands as it is
                g = G.reshape(-1)
                stands = np.maximum((g[hi] - g[lo]) * F(STEEP), stands)
            qf = ad - Lu - stands
            qf *= qf > F(slack) * steep
            if H is not None:
                qf = np.minimum(qf, np.maximum(s[hi] - Lu - H.reshape(-1)[hi], 0))
            qf *= F(rate)
        ql *= F(rate)
        if Z is not None:                                               # under a tool only up to the tool
            room = np.maximum(Z[0].reshape(-1)[lo] - s[lo], 0) * F(0.125)
            room = np.maximum(room, (s[hi] - Z[1].reshape(-1)[lo]) * F(rate))      # … or from above its top onto it
            k = np.minimum(1, room / np.maximum(ql if qf is None else ql + qf * sw, F(1e-9)))
            ql *= k
            if qf is not None:
                qf *= k
        ql *= ql > F(creep)
        out, got = ql, ql
        if qf is not None:
            qf *= qf > F(creep)
            out, got = ql + qf, ql + qf * sw
        np.subtract.at(s, hi, out)
        np.add.at(s, lo, got)
        np.subtract.at(l, hi, ql)
        np.add.at(l, lo, got)
        np.maximum(l, 0, out=l)

    def _break(self, S, L, G, H, Z, keys):
        """Walls of firm soil that stand too high break along a line that is not straight, and fall as loose soil."""
        soil, c, k, PAD = self.f.soil, self.f.cell, self._look(), self._pad()

        def drop_of(S):
            low = S.copy()
            for a, b in (((..., slice(k, None), slice(None)), (..., slice(None, -k), slice(None))),
                         ((..., slice(k, None)), (..., slice(None, -k)))):
                np.minimum(low[a], S[b], out=low[a])
                np.minimum(low[b], S[a], out=low[b])
            return S - low

        drop = drop_of(S)
        if float(drop.max()) < 0.45 * soil.stand:
            return

        def limit(tx, ty):
            j, i = np.mgrid[ty * TILE - PAD:(ty + 1) * TILE + PAD, tx * TILE - PAD:(tx + 1) * TILE + PAD]
            return F(soil.stand) * (F(0.45) + F(1.1) * smooth_noise(i, j, max(6.0, soil.lumps * 6 / c), 5))

        lim = np.stack([self.f._once("stand", *k_, lambda: limit(*k_)) for k_ in keys])
        firm = drop - L
        over = (drop > lim) & (firm > F(SMALL))
        if G is not None and over.any():                                # a step that was there from the start stands
            was = np.stack([self.f._once("drop", *k_, lambda: drop_of(G[n])) for n, k_ in enumerate(keys)])
            over &= drop > was * F(1.05) + F(0.02)
        if H is not None:
            firm = np.minimum(firm, S - L - H)
        if Z is not None:
            over &= Z[0] > S + F(0.002)
        if over.any():
            firm = np.where(over, np.maximum(firm, 0), 0)
            L += firm * F(soil.swell)
            S += firm * F(soil.swell - 1)

    # ---- a trench that falls in again ----------------------------------------------------------------------------------
    def _fall(self):
        """What lies beside the trench goes back into it, everywhere at the pace that it is done after ``falls_time``."""
        f = self.f
        dt = self.t - self._fell
        if dt < min(f.falls_time / 800, 0.2) - 1e-9:
            return
        self._fell = self.t
        keys = sorted(self.falling)
        if not keys:
            return
        n = len(keys)
        p, a = F(f.falls), F(min(dt / f.falls_time, 1.0))
        T = [f.tile(*k) for k in keys]
        S, L, D = (np.stack([t[q] for t in T]) for q in range(3))
        dug = S - D
        if f.base is not None:
            dug -= np.stack([f.undug(*k) for k in keys])
        want = -p * dug - D
        up = np.minimum(np.maximum(want, 0), -dug * p * a) * (dug < F(-0.002))
        down = np.minimum(np.minimum(np.maximum(-want, 0), dug * p * a), L) * (dug > F(0.002))
        np.maximum(up, 0, out=up)
        np.maximum(down, 0, out=down)
        # give and take balance over a few tiles; between the tiles' middles it changes smoothly
        at = {k: q for q, k in enumerate(keys)}
        near = [[at.get((x + dx, y + dy), n) for dy in (-1, 0, 1) for dx in (-1, 0, 1)] for x, y in keys]
        near = np.array(near)

        def round_(v):
            return np.append(v, 0.0)[near].sum(1)

        U, V = up.sum((1, 2), dtype=np.float64), down.sum((1, 2), dtype=np.float64)
        U3, V3 = round_(U), round_(V)
        for q, mine, other in ((down, V3, U3), (up, U3, V3)):
            share = np.minimum(1.0, other / np.maximum(mine, 1e-12))
            if (share < 1).any():
                q *= self._between_tiles(share, near, n)
        u, v = float(up.sum(dtype=np.float64)), float(down.sum(dtype=np.float64))
        if min(u, v) < 1e-9:
            self.falling = set()
            return
        if u > v:
            up *= F(v / u)
        else:
            down *= F(u / v)
        d = up - down
        S += d
        L += d
        np.maximum(L, 0, out=L)
        D += d
        firm = L * (dug < 0) * min(10 * p * a, F(1))                    # what fell in gets firm again: no mound is left
        L -= firm
        S -= firm * F(1 - 1 / f.soil.swell)
        big = np.maximum(np.abs(d), firm).max((1, 2))
        pace = np.maximum(-dug, 0).sum((1, 2), dtype=np.float64) * p * a       # done where hardly any of it comes any more
        on = round_(((np.maximum(want, 0).max((1, 2)) > 0.001) & (up.sum((1, 2)) > 0.05 * pace)).astype(float)) > 0
        for q, k in enumerate(keys):
            if big[q] > 0:
                f.put(*k, S[q].copy(), L[q].copy(), D[q].copy())
        self.falling = {k for q, k in enumerate(keys) if on[q]}

    @staticmethod
    def _between_tiles(v, near, n):
        """A number per tile as a smooth number per cell."""
        v = np.append(v, np.nan)[near].reshape(-1, 3, 3)
        v = np.where(np.isnan(v), v[:, 1:2, 1:2], v)
        x = (np.arange(TILE) + 0.5) / TILE
        w = np.stack([np.maximum(0.5 - x, 0), 1 - np.abs(x - 0.5), np.maximum(x - 0.5, 0)])
        return np.einsum("nab,ay,bx->nyx", v, w, w).astype(F)

    # ---- loose crumbs --------------------------------------------------------------------------------------------------
    def _crumble(self, i0, j0, S, moved, go, share):
        """Crumbs come off where soil was thrown up."""
        j, i = np.nonzero(moved > 0.0015)
        if not len(j):
            return
        ny, nx = S.shape
        c = self.f.cell
        r = noise(i + i0, j + j0, int(round(self.t * 1000)) % 100003)
        k = np.argsort(r / moved[j, i], kind="stable")[:CRUMBS]
        j, i = j[k], i[k]
        gx = (S[j, np.maximum(i - 1, 0)] - S[j, np.minimum(i + 1, nx - 1)]) / (2 * c)
        gy = (S[np.maximum(j - 1, 0), i] - S[np.minimum(j + 1, ny - 1), i]) / (2 * c)
        self._born((i + i0 + 0.5) * c, (j + j0 + 0.5) * c, S[j, i], gx * F(share), gy * F(share))

    def _crumble_slid(self, tiles):
        rows = []
        for (tx, ty), S, moved in tiles:
            j, i = np.nonzero(moved[::3, ::3] > 0.0015)
            if len(j):
                j, i = j * 3, i * 3
                a, b = np.maximum(i - 1, 0), np.minimum(i + 1, TILE - 1)
                p, q = np.maximum(j - 1, 0), np.minimum(j + 1, TILE - 1)
                rows.append(np.stack([i + tx * TILE, j + ty * TILE, S[j, i], S[j, a] - S[j, b], S[p, i] - S[q, i],
                                      moved[j, i]], 1))
        if not rows:
            return
        r = np.concatenate(rows)
        c = self.f.cell
        k = np.argsort(noise(r[:, 0], r[:, 1], int(round(self.t * 1000)) % 100003 + 7) / r[:, 5], kind="stable")
        r = r[k[:CRUMBS]]
        self._born((r[:, 0] + 0.5) * c, (r[:, 1] + 0.5) * c, r[:, 2], r[:, 3] / (2 * c) * 0.35, r[:, 4] / (2 * c) * 0.35)

    def _born(self, x, y, z, vx, vy):
        n = np.arange(len(x))
        seed = int(round(self.t * 1000)) + 31 * len(self._births)
        h1, h2, h3 = (noise(n, seed, s) for s in (11, 12, 13))
        size = (0.004 + self.f.soil.lumps * 0.12) * (0.5 + 1.2 * h3 ** 2)
        c = self.f.cell
        if sum(map(len, self._births)) > ALIVE:
            return
        self._births += (np.stack([x + (h1 - 0.5) * c, y + (h2 - 0.5) * c, z, np.clip(vx, -1, 1) * 0.6 + (h1 - 0.5) * 0.4,
                                   np.clip(vy, -1, 1) * 0.6 + (h2 - 0.5) * 0.4, 0.25 + 0.5 * h1,
                                   np.full(len(n), self.t), size], 1).astype(np.float64),)

    def crumbs(self):
        """The loose crumbs now: (n, 4) x, y, z (less ``z0``), radius. In the air for a moment, then they lie where
        they fell until they shrink away. Worked out from when and where each came off: nothing to keep per frame."""
        if not self._births:
            return np.zeros((0, 4), F)
        b = np.concatenate(self._births)
        age = np.maximum(self.t - b[:, 6], 0)
        air = np.minimum(age, 2 * b[:, 5] / GRAVITY)
        x, y = b[:, 0] + b[:, 3] * air, b[:, 1] + b[:, 4] * air
        low = self.f.at(x, y) + b[:, 7] * 0.6
        flying = age < 2 * b[:, 5] / GRAVITY
        z = np.where(flying, np.maximum(b[:, 2] + b[:, 5] * air - GRAVITY / 2 * air ** 2, low), low)
        return np.stack([x, y, z, b[:, 7] * np.clip((CRUMB_LIFE - age) / 0.8, 0, 1)], 1).astype(F)


# ---- a film ----------------------------------------------------------------------------------------------------------


class Film:
    """The ground along an animation. ``path[k]`` = the tools' places in picture k (a list as ``Sim.step`` takes).
    Every picture is worked out from the first one in the same steps, so it always looks the same: played, jumped to, or
    after going back. States are kept every ``every`` pictures; past ``limit_mb`` every second one of them goes."""

    def __init__(self, sim: Sim, path, fps=25.0, every=5, limit_mb=600):
        self.sim, self.fps, self.every, self.limit = sim, max(float(fps), 0.01), max(int(every), 1), limit_mb
        self.path = [self._copy(p) for p in path]
        self.zero = sim.keep()              # before the first picture: the ground as it was given
        self.k = None                       # the picture the sim stands at
        self.marks: dict = {}
        self._new = 0                       # bytes kept since the marks were counted

    @staticmethod
    def _copy(p):
        return [None if m is None else np.array(m, np.float64) for m in p]

    @staticmethod
    def _same(p, q):
        return len(p) == len(q) and all((a is None) == (b is None) and (a is None or np.array_equal(a, b))
                                        for a, b in zip(p, q))

    def change(self, path):
        """Another movement: what comes before the first changed picture stays. Returns that picture's number (the length
        of the shorter path when only pictures were added or taken off)."""
        new = [self._copy(p) for p in path]
        k = next((k for k, (p, q) in enumerate(zip(self.path, new)) if not self._same(p, q)),
                 min(len(self.path), len(new)))
        self.path = new
        self.marks = {m: s for m, s in self.marks.items() if m < k}
        if self.k is not None and self.k >= k:
            self.k = None
        if not new:
            self.sim.back(self.zero)
        return k

    def work(self, k, budget=None):
        """Bring the ground to picture ``k``. With a ``budget`` (seconds) it stops after that and returns False: call it
        again. True = there."""
        k = min(max(int(k), 0), len(self.path) - 1)
        if k < 0:
            return True
        end = None if budget is None else time.perf_counter() + budget
        near = max((m for m in self.marks if m <= k), default=None)
        if self.k is None or self.k > k or (near is not None and near > self.k):
            if near is None:
                self.sim.back(self.zero)
                self.sim.step(self.path[0], 0.0)
                self.k = 0
                self._mark()
            else:
                self.sim.back(self.marks[near])
                self.k = near
        first = True                                                    # always one step on, however little time there is
        while self.k < k:
            if end is not None and not first and time.perf_counter() > end:
                return False
            first = False
            self.sim.step(self.path[self.k + 1], 1.0 / self.fps)
            self.k += 1
            if self.k % self.every == 0:
                self._mark()
        return True

    def _mark(self):
        if self.k in self.marks:
            return
        before = self.marks.get(self.k - self.every, (self.zero[0],))[0]
        self.marks[self.k] = state = self.sim.keep()
        self._new += sum(ZERO.nbytes * 2 for q, t in state[0].items() if before.get(q) is not t)
        if self._new > self.limit * 5e5:
            self._new = 0
            while len(self.marks) > 8 and self.memory_mb() > self.limit:
                last = max(self.marks)
                self.marks = {m: s for n, (m, s) in enumerate(sorted(self.marks.items())) if n % 2 == 0 or m == last}

    def memory_mb(self):
        """What the kept states take together (shared tiles counted once)."""
        seen = {id(a): a.nbytes for s in self.marks.values() for t in s[0].values() for a in t[:3] if a is not ZERO}
        return sum(seen.values()) / 1e6
