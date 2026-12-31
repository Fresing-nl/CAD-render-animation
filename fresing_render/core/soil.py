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

**A slot** (task 0869a, ``Slot``): a digging part that holds its walls. What it digs stands upright however deep it is; a
share of the soil comes up to heaps beside it, the rest waits, stirred (``Field.slots``), and fills the slot again behind
the part. How far it is shut goes by the metres the part went on, not by the clock. ``Field.profile`` tells what a height
map cannot: how deep the slot went and what is disturbed soil, also where it is shut.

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
# a tile without a slot: B how deep one ever went · W firm soil (m) that waits to fill it · U how far its tool had gone when
# it last stood there · K whose it is: the tool's number + 1 (+ ``LEFT``: it is somewhere else now), -1 = stands open for
# good, 0 = none, or shut · E how far inside its wall the cell's middle lies (m; less than 0 = outside), exact near the wall ·
# X how much loose soil came in from outside (m; a blade, a heap that ran in): that much of it slides
OUT = -1e6
LEFT = 16384
NONE = (np.full((TILE, TILE), np.inf, F), ZERO, ZERO, np.zeros((TILE, TILE), np.int16), np.full((TILE, TILE), OUT, F),
        ZERO)
for _a in NONE:
    _a.flags.writeable = False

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
AWAY = 0.5                   # m/s: a slot whose part is out of the ground falls shut at this pace
BERM = 0.3                   # m between a slot and the heap beside it
LIP = 0.1                    # m: loose soil that lies higher than this over the undug ground at a slot's edge runs into it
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
    shuts: float = 1.0    # how much of a slot falls shut behind the part that digs it


SOILS = {s.name: s for s in (                 # in this order: 0 … 4 where a number is kept (0795)
    Soil("Dry sand", 33.0, 34.0, 0.0, 1.10, 0.45, 1.0, 0.0, 1.0),
    Soil("Wet sand", 38.0, 80.0, 0.45, 1.18, 0.60, 0.8, 0.04, 0.0),
    Soil("Clay", 45.0, 88.0, 1.60, 1.25, 0.35, 0.45, 0.12, 0.0, 0.0),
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


@dataclass(frozen=True)
class Profile:
    """The ground at some places, heights less ``z0``. Between ``firm`` and ``top`` lies disturbed soil, below ``firm``
    nobody touched it."""
    top: np.ndarray       # the soil's height
    loose: np.ndarray     # how much of the top is loose
    undug: np.ndarray     # the ground before anything moved
    bottom: np.ndarray    # how deep a slot ever went; NaN = no slot was here
    firm: np.ndarray      # undisturbed soil begins here
    slot: np.ndarray      # a slot was dug here (shut again or not): its walls are where this changes
    open: np.ndarray      # … and its walls still stand
    wall: np.ndarray      # m to the slot's wall, + inside it, - outside; NaN farther away than 1.5 cells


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
        self.slots: dict = {}               # (tx, ty) -> (B, W, U, K, E, X), never changed in place: see ``NONE``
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

    def read_slots(self, i0, j0, nx, ny):
        """(B, W, U, K, E, X) of a window, as new arrays: see ``NONE``."""
        out = tuple(np.full((ny, nx), a[0, 0], a.dtype) for a in NONE)
        if self.slots:
            self._window(i0, j0, nx, ny, lambda x, y: self.slots.get((x, y), NONE), out)
        return out

    def write_slots(self, i0, j0, new, changed):
        """Put a window of (B, W, U, K, E, X) back where ``changed`` says so. Returns the tiles."""
        ny, nx = changed.shape
        out = []
        for ty in range(j0 // TILE, (j0 + ny - 1) // TILE + 1):
            for tx in range(i0 // TILE, (i0 + nx - 1) // TILE + 1):
                a, b = max(i0, tx * TILE), min(i0 + nx, (tx + 1) * TILE)
                c, d = max(j0, ty * TILE), min(j0 + ny, (ty + 1) * TILE)
                o = (slice(c - j0, d - j0), slice(a - i0, b - i0))
                ch = changed[o]
                if ch.any():
                    q = (slice(c - ty * TILE, d - ty * TILE), slice(a - tx * TILE, b - tx * TILE))
                    mine = tuple(m.copy() for m in self.slots.get((tx, ty), NONE))
                    for m, n in zip(mine, new):
                        m[q][ch] = n[o][ch]
                    if not mine[5].any():
                        mine = mine[:5] + (ZERO,)
                    self.slots[(tx, ty)] = mine
                    out.append((tx, ty))
        return out

    def walls(self, i0, j0, nx, ny):
        """Where to draw the cells of a window beside a slot's standing wall: (dx, dy) in metres from the cell's middle,
        onto the wall, for the cell inside and the one outside alike. So a wall is straight and upright in any direction;
        without it, it follows the cells' corners. 0 everywhere else. None: no such wall in the window."""
        if not self.slots:
            return None
        _b, _w, _u, K, E, _x = self.read_slots(i0 - 1, j0 - 1, nx + 2, ny + 2)
        on = K != 0
        edge = _cross(on, np.logical_or) & ~_cross(on, np.logical_and) & (np.abs(E) < F(1.5 * self.cell))
        E = np.maximum(E, F(-3 * self.cell))
        gx, gy = np.zeros_like(E), np.zeros_like(E)
        gx[:, 1:-1], gy[1:-1] = E[:, 2:] - E[:, :-2], E[2:] - E[:-2]
        n = np.hypot(gx, gy)
        k = np.where(edge & (n > 0), -E / np.maximum(n, F(1e-9)), 0)[1:-1, 1:-1]
        return (gx[1:-1, 1:-1] * k, gy[1:-1, 1:-1] * k) if k.any() else None

    def foot(self, i0, j0, S):
        """The heights ``S`` of a window as they are drawn: the two outermost cells of a slot as deep as the cells inside them.
        A boom leans, so on a bend its upper end goes a few cm beside its foot and digs those cells to its own depth only:
        drawn as they are, the wall had a dark notch there. Soil that ran in at the wall stays. Nothing dug is changed."""
        if not self.slots:
            return S
        ny, nx = S.shape
        _b, _w, _u, K, E, X = self.read_slots(i0, j0, nx, ny)
        on = K != 0
        E = np.maximum(E, F(-3 * self.cell))
        gx, gy = np.zeros_like(E), np.zeros_like(E)
        gx[:, 1:-1], gy[1:-1] = E[:, 2:] - E[:, :-2], E[2:] - E[:-2]
        n = np.hypot(gx, gy)
        j, i = np.nonzero(on & (E < F(2 * self.cell)) & (n > 0))
        if not len(j):
            return S
        q = np.clip(j + np.rint(gy[j, i] / n[j, i]).astype(int), 0, ny - 1)
        p = np.clip(i + np.rint(gx[j, i] / n[j, i]).astype(int), 0, nx - 1)
        m = on[q, p]
        j, i, q, p = j[m], i[m], q[m], p[m]
        S, ran = S.copy(), np.maximum(X[j, i] - X[q, p], 0)
        for _ in range(2):
            S[j, i] = np.minimum(S[j, i], S[q, p] + ran)
        return S

    def held(self, tx, ty):
        """Which cells of a tile are a slot whose walls stand (None: none)."""
        t = self.slots.get((tx, ty))
        return None if t is None else t[3] != 0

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
        return self._places(x, y, lambda a, b: self.tile(a, b)[:1])[0]

    def profile(self, x, y):
        """What lies under world places (arrays; nearest cell), also where a slot is shut again: a ``Profile``."""
        none = (NONE[0], NONE[3], NONE[4])

        def get(a, b):
            s, l = self.tile(a, b)[:2]
            t = self.slots.get((a, b))
            return (s, l, self.undug(a, b)) + (none if t is None else (t[0], t[3], t[4]))

        s, l, g, b, k, e = self._places(x, y, get)
        slot = np.isfinite(b)
        bottom = np.where(slot, np.minimum(b, s), F(np.nan))
        firm = np.where(slot, np.fmin(bottom, s - l), s - l)
        return Profile(s, l, g, bottom, firm, slot, k != 0, np.where(np.abs(e) < 1.5 * self.cell, e, F(np.nan)))

    def _places(self, x, y, get):
        """Layers at world places (nearest cell): ``get(tx, ty)`` = a tile's arrays."""
        i = np.floor(np.asarray(x, np.float64) / self.cell).astype(np.int64)
        j = np.floor(np.asarray(y, np.float64) / self.cell).astype(np.int64)
        if not i.size:
            return tuple(np.empty(i.shape, a.dtype) for a in get(0, 0))
        out = None
        tx, ty = i // TILE, j // TILE
        key = (tx - tx.min()) * (int(ty.max() - ty.min()) + 1) + ty - ty.min()
        for k in np.unique(key):
            m = key == k
            a, b = int(tx[m][0]), int(ty[m][0])
            q = (j[m] - b * TILE, i[m] - a * TILE)
            layers = get(a, b)
            if out is None:
                out = tuple(np.empty(i.shape, n.dtype) for n in layers)
            for o, n in zip(out, layers):
                o[m] = n[q]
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
        """Firm soil more than on the undug ground, m3 (loose soil counted without its extra room; with what waits in
        slots to fill them again)."""
        w = 1.0 - 1.0 / self.soil.swell
        v = 0.0
        for (tx, ty), (s, l, _h, _top) in self.tiles.items():
            v += float((s.astype(np.float64) - self.undug(tx, ty)).sum()) - w * float(l.sum(dtype=np.float64))
        v += sum(float(t[1].sum(dtype=np.float64)) for t in self.slots.values())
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


@dataclass(frozen=True)
class Slot:
    """A part that digs a slot and holds its walls (a chain trencher's boom, a box). ``width`` m (None = the part's own).
    ``shuts``: how much of the slot falls shut behind it (1 = shut, a shallow dip is left; 0 = stays open; None = as its
    soil does). ``within``: metres the part goes on until it is shut; ``hold``: metres behind it that a box keeps open.
    ``up``: share of the soil that comes up, to ``heaps`` "both" sides, "left", "right", or "away". What a slot that stays
    open has no room for comes up too. ``across``: the slot's sideways direction in the part's own axes, to its left (``across``)."""
    width: float | None = None
    shuts: float | None = None
    within: float = 6.0
    hold: float = 0.0
    up: float = 0.10
    heaps: str = "both"
    across: tuple = (0.0, 1.0, 0.0)

    def __post_init__(self):
        if self.heaps not in ("both", "left", "right", "away"):
            raise ValueError(f"Heaps go to both sides, left, right or away, not {self.heaps!r}")
        if self.width is not None and not (0 < self.width < 1e3):
            raise ValueError("A slot needs a width")
        for much, what in ((self.shuts, "How much of a slot falls shut"), (self.up, "How much of a slot's soil comes up")):
            if much is not None and not math.isfinite(much):
                raise ValueError(f"{what} is a share, 0 to 1")
        for far, what in ((self.within, "within how many metres it falls shut"), (self.hold, "how many metres stay open")):
            if not (math.isfinite(far) and far >= 0):
                raise ValueError(f"A slot needs a number, 0 or more, for {what}")
        a = np.asarray(self.across, np.float64)
        if a.shape != (3,) or not np.isfinite(a).all() or not np.linalg.norm(a) > 1e-9:
            raise ValueError("A slot needs a sideways direction")


def across(places, points=None, ground=None):
    """The sideways direction (to the left as it goes) of a part in its own axes, from its places along a film: what
    ``Slot.across`` wants. Onto the nearest of its axes when it is within 15 degrees of one. ``points`` (n, 3) in its own axes and
    ``ground(x, y)``: only the metres it goes in the ground count, and a sweep over its broad side counts less."""
    ms = [None if M is None else np.asarray(M, np.float64) for M in places]
    own = []
    P = None if points is None else np.asarray(points, np.float64)
    for a, b in zip(ms, ms[1:]):
        if a is None or b is None:
            continue
        d = b[:2, 3] - a[:2, 3]
        if not 1e-9 < np.hypot(*d) < 1.5:
            continue
        if P is not None:
            W = P @ b[:3, :3].T + b[:3, 3]
            q = W[int(W[:, 2].argmin())]
            if q[2] >= float(np.ravel(ground(q[:1], q[1:2]))[0]):
                continue
        own.append(b[:3, :3].T @ np.array((-d[1], d[0], 0.0)))
    if not own:
        return (0.0, 1.0, 0.0)
    own = np.array(own)
    far = np.linalg.norm(own, axis=1)
    if not far.sum() > 1e-6:
        return (0.0, 1.0, 0.0)
    u = own / far[:, None]
    # the directions it goes in, backwards as good as forwards: the one with the most metres within 20 degrees, then the middle of those
    seeds = u[np.unique(np.linspace(0, len(u) - 1, 60).astype(int))]
    near = np.abs(seeds @ u.T) > math.cos(math.radians(20))
    votes = near @ far
    if P is not None:
        votes = votes / np.maximum(np.ptp(P @ seeds.T, axis=0), 1e-3)
    mine = near[int(np.argmax(votes >= votes.max() * (1 - 1e-9)))]
    _w, v = np.linalg.eigh((u[mine] * far[mine, None]).T @ u[mine])
    way = v[:, -1]
    if float((own @ way).sum()) < 0:                                       # (to the left of where it goes on the whole)
        way = -way
    k = int(np.argmax(np.abs(way)))
    if abs(way[k]) > math.cos(math.radians(15)):
        way = np.eye(3)[k] * math.copysign(1.0, way[k])
    return tuple(float(q) for q in way)


class Tool:
    """A body that moves the ground: a triangle mesh in metres in its own axes (a scale worked in). ``press``: a wheel, a
    track or a skid that packs part of what is under it. ``takes``: how much of the soil in its way it takes away
    (0 … 1: a dredge head, a suction pipe). ``slot``: a ``Slot``: it digs one and holds its walls."""

    def __init__(self, verts, tris, press=False, takes=0.0, cell=CELLS[0], name="The part", slot=None):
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
        self.slot, self._way, self._in = slot, 0.0, False       # … how far it went, and whether it stands in the ground
        self._gone = 0.0                    # the same for a slot it left behind when it went away or jumped
        if slot is not None:
            self.press, self.takes = False, 0.0
            self._side(w, p, cell)

    def _side(self, w, p, cell):
        """The part seen from its side: the rim of its shape, all a slot needs."""
        a = np.asarray(self.slot.across, np.float64)
        a = a / np.linalg.norm(a)
        e = np.eye(3)[int(np.argmin(np.abs(a)))]
        e = np.cross(a, e)
        e /= np.linalg.norm(e)
        f = np.cross(a, e)
        side = w @ a
        mid = (side.min() + side.max()) / 2
        self.width = float(self.slot.width or max(np.ptp(side), cell))
        g = cell / 2
        x, y = p @ e, p @ f
        i, j = (np.floor(q / g).astype(np.int64) for q in (x, y))
        i, j = i - i.min() + 1, j - j.min() + 1
        full = np.zeros((int(i.max()) + 2, int(j.max()) + 2), bool)
        full[i, j] = True
        rim = full & ~_cross(full, np.logical_and)
        _u, k = np.unique(i * full.shape[1] + j, return_index=True)
        k = k[rim[i[k], j[k]]]
        self.side = np.ascontiguousarray((x[k, None] * e + y[k, None] * f + mid * a).T, F)
        self.across = a


def cell_for(tools):
    """The cell that fits the parts: ``tools`` = [(verts, press), …] or (verts, press, its ``Slot``). About 20 cells over a
    share or blade, 16 over a wheel's width; bigger when the largest part would cover too many. With a slot: 6 over its
    width, whatever else there is (it is long and deep, and its walls are straight)."""
    want, big = 1e9, 0.0
    slots = [(np.asarray(v, np.float64).reshape(-1, 3), more[0]) for v, _p, *more in tools if more and more[0] and len(v)]
    if slots:
        want = min(s.width or float(np.ptp(v @ np.asarray(s.across, float))) / np.linalg.norm(s.across) for v, s in slots) / 6
        return max((c for c in CELLS if c <= want * 1.001), default=CELLS[0])
    for verts, press, *_more in tools:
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


def between(A, B, t, swings=True):
    """The place a share ``t`` of the way from A to B: along a line, or – when it turns – round the axis that takes it
    there in one turn (an arm swings along its circle). ``swings`` False: it goes along the line and turns as it goes, as what presses the
    ground does: a wheel that rolls a little over half a turn from one picture to the next looks as if it rolled back, and
    round *that* axis it went half a metre down into the ground on its way."""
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
        if not swings:
            M[:3, :3] = turn @ A[:3, :3]
            return M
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
        self.open: set = set()              # tiles with a slot that is not done yet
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
                tuple((t.last, t._at, t._zlo, t._key, t._seen, t._way, t._in, t._gone) for t in self.tools),
                self.taken, self.packed, self._debt, self._turn, self._go, self._fell, self._births,
                dict(self.f.slots), frozenset(self.open))

    def back(self, state):
        self.f.tiles, self.awake, self.falling, self.t = dict(state[0]), set(state[1]), set(state[2]), state[3]
        for t, mine in zip(self.tools, state[4]):
            t.last, t._at, t._zlo, t._key, t._seen, t._way, t._in, t._gone = mine
        self.taken, self.packed, self._debt, self._turn, self._go, self._fell, self._births = state[5:12]
        self.f.slots, self.open = dict(state[12]), set(state[13])

    # ---- a step ----------------------------------------------------------------------------------------------------
    def step(self, places, dt):
        """Every tool to its place (4 x 4 world matrices without a scale; None = away) in ``dt`` seconds. A tool that was
        away, or comes from farther than 1.5 m or its own size, is lowered into the ground there: nothing in between is
        cut. Returns the tiles that changed."""
        old = dict(self.f.tiles)
        c = self.f.cell
        dt = min(max(float(np.nan_to_num(dt)), 0.0), 1e6)
        ways, n = [], 1
        before = [(t._way, t._gone) for t in self.tools]
        for tool, M in zip(self.tools, list(places) + [None] * len(self.tools)):
            tool._gone += AWAY * dt
            M = None if M is None else np.array(M, np.float64)
            if M is None or M.shape != (4, 4) or not np.isfinite(M).all():
                if tool._at is not None:
                    self._wake(tool)
                    self._leave(tool)
                tool.last = tool._at = tool._key = None
                tool._in = False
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
                    self._leave(tool)
                    A = None
                else:
                    on = math.hypot(M[0, 3] - A[0, 3], M[1, 3] - A[1, 3])           # (up and down is not on)
                    tool._way += on if tool._in else max(on, AWAY * dt)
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
                P0 = None if A is None else (A if k == 0 else between(A, M, k / n, not tool.press))
                P1 = M if A is None or k == n - 1 else between(A, M, (k + 1) / n, not tool.press)
                self._cut(tool, P0, P1)
            while done < (slides * (k + 1)) // n:
                self._slide()
                done += 1
        if self.open:
            self._shut(before)
        self.t += dt
        if self.f.falls > 0:
            self._fall()
        if self._births:
            self._births = tuple(b for b in self._births if self.t - b[0, 6] < CRUMB_LIFE)
        return {k for k, v in self.f.tiles.items() if old.get(k) is not v}

    def _leave(self, tool):
        """The part went away, or jumped: the slot it leaves behind falls shut by itself from now on."""
        if tool.slot is None or not self.open:
            return
        me, more = self.tools.index(tool) + 1, F(tool._gone - tool._way)
        for key in self.open:
            t = self.f.slots[key]
            m = t[3] == me
            if m.any():
                self.f.slots[key] = t[:2] + (np.where(m, t[2] + more, t[2]), np.where(m, np.int16(me + LEFT), t[3])) + t[4:]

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
        if tool.slot is not None:
            return self._dig(tool, P0, P1)
        f, c, soil = self.f, self.f.cell, self.f.soil
        if P0 is None or np.array_equal(P0, P1):
            way = [P1]
        else:
            far = max(float(np.linalg.norm((P1 - P0)[:3, 3])),
                      float(np.linalg.norm((P1 - P0)[:3, :3])) * tool.radius) / c
            k = min(max(1, math.ceil(far)), 40)
            way = [between(P0, P1, (q + 1) / k, not tool.press) for q in range(k - 1)] + [P1]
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
        old = {k: f.tile(*k)[0] for k in f.slots if i1 - TILE < k[0] * TILE < i1 + w and j1 - TILE < k[1] * TILE < j1 + h}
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
                held = f.read_slots(i1, j1, w, h)[3] != 0 if f.slots else None
                (s, l), at = self._settle(S, L, add, cover, tops, reach, held)
                S[at], L[at] = s, l
                if self.want_crumbs:
                    self._crumble(i1, j1, S, add, go, 1.0)
        ch = (S != S0) | (L != L0)
        if ch.any():
            keys = f.write(i1, j1, S, L, ch)
            if f.slots:
                self._came_in({k: S0_ for k, S0_ in old.items() if k in keys})
            self._stir(keys, i1, j1, ch)

    def _came_in(self, old):
        """Tiles of slots that a tool changed, with their soil before: where it rose in a slot, that much came in."""
        for k, S0 in old.items():
            t = self.f.slots[k]
            m = np.where(t[3] != 0, self.f.tile(*k)[0] - S0, 0)
            if (m > 0).any():
                self.f.slots[k] = t[:5] + (t[5] + np.maximum(m, 0),)

    def _stir(self, keys, i0, j0, ch):
        """These tiles changed where the window ``ch`` says so: what comes near to a border wakes the tile behind it."""
        far, near = self.far, []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                near.append([])
                for tx, ty in keys:
                    x, y = tx * TILE - i0, ty * TILE - j0
                    xa, xb = x + (TILE - far if dx > 0 else 0), x + (far if dx < 0 else TILE)
                    ya, yb = y + (TILE - far if dy > 0 else 0), y + (far if dy < 0 else TILE)
                    near[-1].append(ch[max(ya, 0):max(yb, 0), max(xa, 0):max(xb, 0)].any())
        self._moved(keys, near)

    # ---- a slot: its walls stand, and it falls shut behind the part --------------------------------------------------------
    def _shape(self, tool, P, level):
        """The part's side under a height: (u, v, along, lowest, left, right) – ``u`` along the slot and ``v`` across it
        (level, to its left), then per half cell along it the lowest point and how far it reaches sideways (a machine that
        leans). Counted from P."""
        s, g = tool.side, F(self.f.cell / 2)
        z = _along(s, P[2], P[2, 3])
        s, z = s[:, z < level], z[z < level]
        v = P[:2, :3] @ tool.across
        n = math.hypot(*v)
        if not len(z) or n < 0.1:                                       # (lying on its side: no slot)
            return None
        v = v / n
        u = np.array((v[1], -v[0]))
        x, y = _along(s, P[0], 0), _along(s, P[1], 0)
        a, t = x * F(u[0]) + y * F(u[1]), x * F(v[0]) + y * F(v[1])
        k = np.floor(a / g).astype(np.int64)
        k0 = int(k.min())
        k -= k0
        m = int(k.max()) + 1
        lo, left, right = np.full(m, np.inf, F), np.full(m, -np.inf, F), np.full(m, np.inf, F)
        np.minimum.at(lo, k, z)
        np.maximum.at(left, k, t)
        np.minimum.at(right, k, t)
        on = np.flatnonzero(np.isfinite(lo))
        at, lo, left, right = (on + k0 + 0.5) * float(g), lo[on], left[on], right[on]
        gaps = np.flatnonzero(np.diff(on) > 4)                          # between two legs nothing is dug
        if len(gaps):
            q = np.sort(np.concatenate([np.arange(len(on)), gaps, gaps + 1]))
            at, lo, left, right = at[q], lo[q], left[q], right[q]
            e = gaps + 1 + 2 * np.arange(len(gaps))                     # (the two new ones between each pair of legs)
            at[e] += g * 0.5
            at[e + 1] -= g * 0.5
            lo[e] = lo[e + 1] = 1e6
        ends = min(at[0], float(a.min())), max(at[-1], float(a.max()))
        more = max(1.02 * self.f.cell - (ends[1] - ends[0]), 0) / 2     # thinner than a cell: no row is left between two places
        if len(at) == 1:
            at, lo, left, right = (np.repeat(q, 2) for q in (at, lo, left, right))
        at[0], at[-1] = ends[0] - more, ends[1] + more
        return u, v, at, lo, left, right

    def _dig(self, tool, P0, P1):
        f, c, soil, slot = self.f, self.f.cell, self.f.soil, tool.slot
        me = self.tools.index(tool) + 1
        way = [P1]
        if P0 is not None and not np.array_equal(P0, P1):
            far = max(float(np.linalg.norm((P1 - P0)[:3, 3])), float(np.linalg.norm((P1 - P0)[:3, :3])) * tool.radius) / c
            k = min(max(1, math.ceil(far)), 40)
            way = [between(P0, P1, (q + 1) / k, not tool.press) for q in range(k - 1)] + [P1]
        tool._at = P1
        level = self._level(tool, *way)
        shapes = [(P, sh) for P, sh in ((P, self._shape(tool, P, level)) for P in way) if sh is not None]
        tool._in = False
        if not shapes:
            return
        # the window: the part and the heaps beside it
        low = min(float(sh[3].min()) for _P, sh in shapes)
        shuts = min(max(float(soil.shuts if slot.shuts is None else slot.shuts), 0.0), 1.0)
        stays = shuts * (1 - min(max(float(slot.up), 0.0), 1.0))
        half, sides = tool.width / 2, 2 if slot.heaps == "both" else 1
        deep = max(level - low, 0.0)
        _P, (_u, _v, _at, lo, left, right) = shapes[-1]                 # (a part that leans reaches farther to its side)
        halves = max(float(left.max()), 0.0) + half, max(-float(right.min()), 0.0) + half
        wide = (1 - stays) * soil.swell * deep * sum(halves) / sides    # the heap's section, and half its foot
        foot = max(math.sqrt(wide / (EASE * math.tan(math.radians(soil.slope)))), 1.5 * c)
        out = half + (0 if slot.heaps == "away" or stays >= 1 else BERM + 2 * foot) + 2 * c
        x, y = [], []
        for P, (u, v, at, _lo, left, right) in shapes:
            for a in (at[0] - c, at[-1] + c):
                for t in (float(right.min()) - out, float(left.max()) + out):
                    x.append(P[0, 3] + a * u[0] + t * v[0])
                    y.append(P[1, 3] + a * u[1] + t * v[1])
        i0, j0 = math.floor(min(x) / c), math.floor(min(y) / c)
        nx, ny = math.floor(max(x) / c) + 1 - i0, math.floor(max(y) / c) + 1 - j0
        if nx * ny > 16_000_000:
            return
        Lo, now, Near = np.full((ny, nx), np.inf, F), None, np.full((ny, nx), OUT, F)
        m = F(2.5 * c)
        for P, (u, v, at, lo, left, right) in shapes:
            X = (np.arange(nx) + i0 + 0.5) * c - P[0, 3]
            Y = ((np.arange(ny) + j0 + 0.5) * c - P[1, 3])[:, None]
            A, T = (X * u[0] + Y * u[1]).astype(F), (X * v[0] + Y * v[1]).astype(F)
            k = np.flatnonzero((A > at[0] - m) & (A < at[-1] + m)
                               & (T < left.max() + half + m) & (T > right.min() - half - m))
            a, t = A.reshape(-1)[k], T.reshape(-1)[k]
            p, q = np.interp(a, at, left) + half - t, t - np.interp(a, at, right) + half
            near = np.minimum(np.minimum(p, q), np.minimum(a - at[0], at[-1] - a)).astype(F)
            Near.reshape(-1)[k] = np.maximum(Near.reshape(-1)[k], near)
            ok = (p >= -1e-6) & (q > 1e-6) & (a >= at[0]) & (a <= at[-1])
            k, a = k[ok], a[ok]
            z = np.interp(a, at, lo).astype(F)
            Lo.reshape(-1)[k] = np.minimum(Lo.reshape(-1)[k], z)
            now = k, z
        S, L = f.read(i0, j0, nx, ny)
        H = f.read_hard(i0, j0, nx, ny)
        if H is not None:
            Lo = np.maximum(Lo, H)
        ground = f.read_undug(i0, j0, nx, ny)
        B, W, U, K, E, X = f.read_slots(i0, j0, nx, ny)
        inside = Lo < S - F(SMALL)
        stands = np.zeros(S.shape, bool)
        stands.reshape(-1)[now[0]] = now[1] < ground.reshape(-1)[now[0]]
        tool._in = bool(stands.any())
        stands &= inside | (K == me) | (K == me + LEFT)
        new = (inside | stands) & ((K != me) | (U != F(tool._way)))
        if inside.any():
            S0, L0, sw = S.copy(), L.copy(), F(soil.swell)
            out = np.where(inside, S - Lo, 0).astype(F)
            loose = np.minimum(out, L)
            firm = (out - loose) + loose / sw
            S, L = np.where(inside, Lo, S), L - loose
            rise = firm * F(1 - stays)
            E = np.where((K == 0) & (E > 0), F(OUT), E)                 # (of a slot that is shut)
            X = np.where(inside, 0, X).astype(F)
            K = np.where(inside, np.int16(me), K)
            if slot.heaps == "away":
                self.taken += float(rise.sum(dtype=np.float64)) * c * c
            else:
                add = self._heap(rise * sw, i0, j0, S, K, A, T, halves, foot, slot.heaps)
                if add is None:                                         # no room beside it: it stays in the slot
                    rise = np.zeros_like(firm)
                else:
                    S, L = S + add, L + add
                    if self.want_crumbs:
                        self._crumble(i0, j0, S, add, np.zeros(2) if P0 is None else (P1 - P0)[:2, 3], 1.0)
            W = W + (firm - rise)
            B = np.where(inside & (S < ground), np.minimum(B, S), B)
            near = _grow(inside, np.logical_or, 2) & (Near > E)
            E = np.where(near, Near, E)
            new |= inside | near
            ch = (S != S0) | (L != L0)
            self._stir(f.write(i0, j0, S, L, ch), i0, j0, ch)
        if new.any():
            U = np.where(inside | stands, F(tool._way), U)
            K = np.where(stands, np.int16(me), K)
            self.open.update(f.write_slots(i0, j0, (B, W, U, K, E, X), new))

    def _heap(self, E, i0, j0, S, K, A, T, halves, foot, sides):
        """What comes up (loose, m) lies down beside where it came from, as steep as its soil stands: ``A`` / ``T`` = every
        cell's place along and across the slot, ``halves`` = how far the slot reaches to its left and right. None: there
        is no room."""
        c = self.f.cell
        whole = float(E.sum(dtype=np.float64))
        if whole <= 0:
            return None
        j, i = np.nonzero(E)
        a0 = float(A[j, i].min()) - 1.0
        k = ((A[j, i] - a0) / c).astype(np.int64)
        much = np.bincount(k, E[j, i], int(k.max()) + 2 + int(1 / c))
        r = max(1, round(0.4 / c))                                      # spread a little along it
        w = np.bartlett(2 * r + 3)[1:-1]
        much = np.convolve(much, w / w.sum(), "same")
        at = a0 + (np.arange(len(much)) + 0.5) * c
        uneven = 0.5 if self.f.soil.stand > 0 else 0.25
        free = K == 0
        Z = self._covers(i0, j0, S.shape[1], S.shape[0])[0]
        free &= ~(Z < S + F(0.5))                                       # not into another part
        add, got = np.zeros(E.shape, np.float64), []
        for side in ((1, -1) if sides == "both" else (1,) if sides == "left" else (-1,)):
            half = halves[side < 0]
            q = 1 - np.abs(T * side - F(half + BERM + foot)) / F(foot)
            q = np.flatnonzero((q > 0) & free)
            t = 1 - np.abs(T.reshape(-1)[q] * side - (half + BERM + foot)) / foot
            j, i = np.divmod(q, E.shape[1])
            lumps = 1 - uneven / 2 + uneven * smooth_noise(i + i0, j + j0, max(0.35 / c, 2.0), 21)
            v = t * np.interp(A.reshape(-1)[q], at, much, 0, 0) * lumps
            if v.sum() > 1e-9:
                got.append((q, v / v.sum()))
        if not got:
            return None
        for q, v in got:
            add.reshape(-1)[q] += v * (whole / len(got))
        return add.astype(F)

    def _shut(self, before):
        """The slots behind their parts fill with the soil that waits in them, by the metres the parts went on since
        ``before``; where one is done its walls are left to themselves, or stand open for good."""
        f, soil, sw = self.f, self.f.soil, self.f.soil.swell
        done, ready = {}, []
        for key in sorted(self.open):
            B, W, U, K, E, X = f.slots[key]
            S, L, D, _top = f.tile(*key)
            S1, L1, W1, K1 = S, L, W, K
            busy = False
            for n in np.unique(K[K > 0]).tolist():
                tool = self.tools[n % LEFT - 1]
                slot, m = tool.slot, K == n
                busy = True
                was, way = before[n % LEFT - 1][n > LEFT], tool._gone if n > LEFT else tool._way
                if way == was:
                    continue
                q1, q2 = (np.clip((F(w) - U[m] - F(slot.hold)) / F(max(slot.within, 1e-3)), 0, 1) for w in (was, way))
                if not (q2 > 0).any():
                    continue
                if S1 is S:
                    S1, L1, W1, K1 = S.copy(), L.copy(), W.copy(), K.copy()
                g1, g2 = (q * q * (3 - 2 * q) for q in (q1, q2))
                part = np.where(q2 >= 1, 1, (g2 - g1) / np.maximum(1 - g1, F(1e-6)))
                w = (W[m] * part).astype(F)
                j, i = np.nonzero(m)
                ground = f.undug(*key)[m]
                deep = np.where(np.isfinite(B[m]), ground - B[m], F(0))             # (0: it only cut through a heap)
                # half of it lies loose: it takes half of its extra room (a little uneven: 6 cm at most)
                bump = np.minimum(0.25, 0.12 / np.maximum(deep * F(sw - 1), F(1e-3)))
                bump = 1 + bump * (2 * smooth_noise(i + key[0] * TILE, j + key[1] * TILE, max(0.5 / f.cell, 2.0), 22) - 1)
                loose = (w * F(sw / 2) * bump).astype(F)
                S1[m] += w + loose * F(1 - 1 / sw)
                L1[m] += loose
                W1[m] -= w
                end = q2 >= 1
                if end.any():
                    shuts = soil.shuts if slot.shuts is None else slot.shuts
                    # what stays open – as if it were filled evenly, or it would be shut in one spot and open in the next
                    left = ground - S1[m] + L1[m] * (1 - 1 / bump) * F(1 - 1 / sw)
                    free = (left <= np.minimum(tool.width, 0.2 * deep)) | (deep <= 0) | (shuts >= 1)
                    was = K1[m]
                    was[end] = np.where(free[end], 0, -1)
                    K1[m] = was
            if S1 is not S:
                if (S1 != S).any():
                    if D is not ZERO:
                        D = np.where(S1 != S, 0, D).astype(F)
                    f.put(*key, S1, L1, D)
                f.slots[key] = (B, W1, U, K1, E, X)
                go = (K1 == 0) & (K != 0)
                if go.any():
                    ready.append((key, go))
                busy = bool((K1 > 0).any())
            if not busy:
                done[key] = True
        self.open -= set(done)
        for key, go in ready:
            self._stir([key], key[0] * TILE, key[1] * TILE, go)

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

    def _settle(self, S, L, add, cover, tops, reach, held=None):
        """What a tool throws up runs off at once: a heap before a wide blade is as high as its slopes let it stand,
        however big the blade is. Loose soil only, in the tool's window (nothing over its rim)."""
        soil, c = self.f.soil, self.f.cell
        j0, j1, i0, i1 = _box(add)
        at = (slice(max(j0 - reach, 0), j1 + reach), slice(max(i0 - reach, 0), i1 + reach))
        S, L, Z = S[at].copy(), L[at].copy(), None
        if np.isfinite(cover[at]).any():
            Z = (cover[at][None], tops[at][None])
        rim = np.ones(S.shape, bool)
        rim[1:-1, 1:-1] = False if held is None else held[at][1:-1, 1:-1]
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
        for b, (S, L, S0, L0, C) in zip((b for b, _z in todo), done):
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
                if C is not None and k in self.f.slots:
                    t = self.f.slots[k]
                    if t[5] is not ZERO or (C[n] > 0).any():
                        self.f.slots[k] = t[:5] + (np.maximum(C[n], 0),)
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
        came = np.full((n, w, w), -1, F) if f.slots else None           # slots whose walls stand: what came in; -1 = none
        some = False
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
                    if came is not None and (x, y) in f.slots:
                        t = f.slots[(x, y)]
                        q = t[3][qy, qx] != 0
                        if t[5] is ZERO:
                            came[k, oy, ox] = q - F(1)
                        else:
                            some = True
                            came[k, oy, ox] = np.where(q, np.minimum(t[5][qy, qx], l[qy, qx]), -1)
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
            self._break(S, L, G, H, Z, keys, None if came is None else came >= 0)
        if came is not None:
            held = came >= 0
            if not held.any():
                came = None
            elif not some and not self._runs_in(S, G, held):            # (nearly always: nothing passes a wall)
                shut |= held
                came = None
        tl, tf = (math.tan(math.radians(q)) * (EASE if soil.slope > 15 else 0.75) for q in (soil.slope, soil.firm))
        for m in PASSES[self._go % 2:][:1] if self.flows else PASSES:
            self._give(S, L, G, H, Z, shut, m, tl * c, tf * c, soil.rate / 8, F(soil.swell), c, came=came)
        return S[core], L[core], S0, L0, None if came is None else came[core]

    @staticmethod
    def _runs_in(S, G, held):
        """Whether soil lies so high beside a slot that it may run into it."""
        high = (S > F(LIP) if G is None else S - G > F(LIP)) & ~held
        return any((high[:, y:, max(x, 0):w + min(x, 0)] & held[:, :h - y, max(-x, 0):w - max(x, 0)]).any()
                   or (held[:, y:, max(x, 0):w + min(x, 0)] & high[:, :h - y, max(-x, 0):w - max(x, 0)]).any()
                   for h, w in (S.shape[1:],) for m in (1, 2) for y, x in ((0, m), (m, 0), (m, m), (m, -m)))

    @staticmethod
    def _give(S, L, G, H, Z, stop, m, tl, tf, rate, sw, cell, slack=SLACK, came=None):
        """Every two cells ``m`` apart at once: the higher one gives the lower one an eighth of what is too steep, of its
        loose soil first (an eighth: it has eight neighbours, so it never gives more than it has). ``tf`` None: loose soil
        only. Only the few pairs that are too steep are looked at closely; less than ``CREEP`` does not go. ``came``: slots
        whose walls stand (0 or more: how much loose soil came in there). What lies high over the undug ground runs in, and
        what came in runs level; nothing else passes."""
        _n, ny, nx = S.shape
        creep, film = CREEP * cell, FILM * cell
        s, l = S.reshape(-1), L.reshape(-1)
        closed = stop.reshape(-1)
        x, some = None if came is None else came.reshape(-1), False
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
            if came is not None:
                q = np.flatnonzero(ok & (x[a] >= 0) | ok & (x[b] >= 0))
                if len(q):
                    top = np.where(s[a[q]] > s[b[q]], a[q], b[q])
                    over = s[top] - (0 if G is None else G.reshape(-1)[top])
                    ok[q] = np.where(x[top] >= 0, x[top] > F(film), over > F(LIP))
                    some |= ok[q].any()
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
        if some:
            out_, in_ = x[hi] >= 0, x[lo] >= 0
            by = out_ | in_
            most = np.where(out_, x[hi] - F(film), s[hi] - (0 if G is None else G.reshape(-1)[hi]) - F(LIP))
            ql = np.where(by, np.maximum(np.minimum(ql, most), 0), ql)
            if qf is not None:
                qf[by] = 0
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
        if some:
            np.subtract.at(x, hi[out_], ql[out_])
            np.add.at(x, lo[in_], got[in_])

    def _break(self, S, L, G, H, Z, keys, held=None):
        """Walls of firm soil that stand too high break along a line that is not straight, and fall as loose soil."""
        soil, c, k, PAD = self.f.soil, self.f.cell, self._look(), self._pad()

        def drop_of(S):
            low = S.copy()
            for a, b in (((..., slice(k, None), slice(None)), (..., slice(None, -k), slice(None))),
                         ((..., slice(k, None)), (..., slice(None, -k)))):
                np.minimum(low[a], S[b], out=low[a])
                np.minimum(low[b], S[a], out=low[b])
            return S - low

        if held is not None and held.any():                             # (a slot's walls stand: no drop there)
            drop = np.where(held, 0, drop_of(np.where(held, F(1e6), S)))
        else:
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
        for q, k in enumerate(keys):                                    # not a slot whose walls stand
            if k in f.slots:
                dug[q][f.held(*k)] = 0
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

    def __init__(self, sim: Sim, path, fps=25.0, every=5, limit_mb=150):
        self.sim, self.fps, self.every, self.limit = sim, max(float(fps), 0.01), max(int(every), 1), limit_mb
        self.path = [self._copy(p) for p in path]
        self.zero = sim.keep()              # before the first picture: the ground as it was given
        self.k = None                       # the picture the sim stands at
        self.marks: dict = {}
        self.after = None                   # fn(k, sim) after every picture (task 0879b: turning marks, a pit); set it before ``work``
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
                if self.after is not None:
                    self.after(0, self.sim)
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
            if self.after is not None:
                self.after(self.k, self.sim)
            if self.k % self.every == 0:
                self._mark()
        return True

    def _mark(self):
        if self.k in self.marks:
            return
        before = self.marks.get(self.k - self.every, self.zero)
        self.marks[self.k] = state = self.sim.keep()
        self._new += sum(ZERO.nbytes * 2 for q, t in state[0].items() if before[0].get(q) is not t)
        self._new += sum(ZERO.nbytes * 3 for q, t in state[12].items() if before[12].get(q) is not t)
        if self._new > self.limit * 5e5:
            self._new = 0
            while len(self.marks) > 8 and self.memory_mb() > self.limit:
                last = max(self.marks)
                self.marks = {m: s for n, (m, s) in enumerate(sorted(self.marks.items())) if n % 2 == 0 or m == last}

    def memory_mb(self):
        """What the kept states take together (shared tiles counted once)."""
        seen = {id(a): a.nbytes for s in self.marks.values() for t in s[0].values() for a in t[:3] if a is not ZERO}
        seen.update((id(a), a.nbytes) for s in self.marks.values() for t in s[12].values() for a in t)
        return sum(seen.values()) / 1e6
