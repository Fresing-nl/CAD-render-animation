"""Soil that moves, the Live level (task 0795, prototype – not app code). NumPy only: no Blender, no graphics card.

The ground is a height field in tiles of ``TILE`` x ``TILE`` cells (2.5 cm: a tile = 2 m = four steps of the app's
terrain). Only tiles a tool touched exist, and only a window round what moves is worked on: the cost does not grow with
the trench's length. Per cell: ``S`` the height of the soil itself (the tool's hole left out), ``L`` how much of its top
is loose (dug, fallen, heaped), and the kind of soil.

One step (``Sim.step``): 1 the tool's real surface gives every cell its lowest and highest point; 2 soil above the
lowest point is pushed out the way the tool's side faces (a tool deep in the soil lifts it instead); 3 undercut firm
soil breaks and falls; 4 what is steeper than the soil's natural slope slides. Volume is kept (dug soil swells by the
soil's own factor, on purpose).

Tiles are never changed in place, so a snapshot (``keep`` / ``back``) is a copy of a small dict.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

TILE = 80
CELL = 0.025
F = np.float32


@dataclass(frozen=True)
class Soil:
    name: str
    slope: float          # deg: loose soil's natural slope
    firm: float           # deg: how steep undug soil stands between two cells
    stand: float          # m: how high a wall of undug soil stands before it breaks (0 = not at all)
    swell: float          # dug soil takes this much more room
    pack: float           # share of what a wheel or track presses down that is packed, not pushed aside
    rate: float           # how quickly it slides (1 = dry sand)
    lumps: float          # m: size of the lumps it breaks into (the picture's roughness)
    dust: float           # 0 … 1


SOILS = {
    "Dry sand": Soil("Dry sand", 33.0, 34.0, 0.0, 1.10, 0.45, 1.0, 0.0, 1.0),
    "Wet sand": Soil("Wet sand", 38.0, 80.0, 0.45, 1.18, 0.60, 0.8, 0.04, 0.0),
    "Clay": Soil("Clay", 45.0, 88.0, 1.60, 1.25, 0.35, 0.45, 0.12, 0.0),
    "Gravel": Soil("Gravel", 38.0, 42.0, 0.0, 1.12, 0.25, 1.0, 0.03, 0.25),
    "Mud": Soil("Mud", 6.0, 8.0, 0.0, 1.0, 0.0, 0.7, 0.0, 0.0),
}


def noise(i, j, seed=0):
    """0 … 1 per cell, the same for the same cell for ever (no random numbers: two runs are the same)."""
    h = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF).astype(F) / 65535.0


def smooth_noise(i, j, size, seed=0):
    x, y = np.asarray(i) / size, np.asarray(j) / size
    x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    u, v = (x - x0).astype(F), (y - y0).astype(F)
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return ((noise(x0, y0, seed) * (1 - u) + noise(x0 + 1, y0, seed) * u) * (1 - v)
            + (noise(x0, y0 + 1, seed) * (1 - u) + noise(x0 + 1, y0 + 1, seed) * u) * v)


class Field:
    """The ground. ``base(x, y)`` gives the undug height (the app's terrain) at world places."""

    def __init__(self, base=None, cell=CELL, soil="Dry sand", hard=None):
        self.base = base or (lambda x, y: np.zeros(np.broadcast(x, y).shape))
        self.hard = hard                    # function (x, y) -> height below which nothing moves, or None
        self.cell = cell
        self.soil = SOILS[soil] if isinstance(soil, str) else soil
        self.tiles: dict = {}               # (tx, ty) -> (S, L), never changed in place

    def _new(self, tx, ty):
        i = np.arange(tx * TILE, (tx + 1) * TILE)
        j = np.arange(ty * TILE, (ty + 1) * TILE)
        X, Y = np.meshgrid((i + 0.5) * self.cell, (j + 0.5) * self.cell)
        return np.asarray(self.base(X, Y), F).reshape(TILE, TILE), np.zeros((TILE, TILE), F)

    def tile(self, tx, ty):
        return self.tiles.get((tx, ty)) or self._new(tx, ty)

    def read(self, i0, j0, i1, j1):
        """(S, L) of the cells i0 <= i < i1, j0 <= j < j1 as new arrays (rows = y)."""
        S = np.empty((j1 - j0, i1 - i0), F)
        L = np.empty_like(S)
        for ty in range(j0 // TILE, (j1 - 1) // TILE + 1):
            for tx in range(i0 // TILE, (i1 - 1) // TILE + 1):
                s, l = self.tile(tx, ty)
                a, b = max(i0, tx * TILE), min(i1, (tx + 1) * TILE)
                c, d = max(j0, ty * TILE), min(j1, (ty + 1) * TILE)
                o = (slice(c - j0, d - j0), slice(a - i0, b - i0))
                q = (slice(c - ty * TILE, d - ty * TILE), slice(a - tx * TILE, b - tx * TILE))
                S[o], L[o] = s[q], l[q]
        return S, L

    def write(self, i0, j0, S, L, changed):
        """Put a window back; ``changed`` (bool per cell) says where. Returns the tiles written."""
        out = []
        ny, nx = S.shape
        for ty in range(j0 // TILE, (j0 + ny - 1) // TILE + 1):
            for tx in range(i0 // TILE, (i0 + nx - 1) // TILE + 1):
                a, b = max(i0, tx * TILE), min(i0 + nx, (tx + 1) * TILE)
                c, d = max(j0, ty * TILE), min(j0 + ny, (ty + 1) * TILE)
                o = (slice(c - j0, d - j0), slice(a - i0, b - i0))
                if not changed[o].any():
                    continue
                s, l = self.tile(tx, ty)
                s, l = s.copy(), l.copy()
                q = (slice(c - ty * TILE, d - ty * TILE), slice(a - tx * TILE, b - tx * TILE))
                s[q], l[q] = S[o], L[o]
                self.tiles[(tx, ty)] = (s, l)
                out.append((tx, ty))
        return out

    def volume(self):
        """Soil above the undug ground, m3 (a trench counts below 0)."""
        v = 0.0
        for (tx, ty), (s, _l) in self.tiles.items():
            v += float((s.astype(np.float64) - self._new(tx, ty)[0]).sum())
        return v * self.cell ** 2


def surface_points(verts, tris, step):
    """Points on a closed or open triangle mesh, at most ``step`` apart (the tool's real shape)."""
    v = np.asarray(verts, np.float64)
    t = np.asarray(tris, np.int64).reshape(-1, 3)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    longest = np.sqrt(np.max(np.stack([((b - a) ** 2).sum(1), ((c - b) ** 2).sum(1), ((a - c) ** 2).sum(1)]), axis=0))
    n = np.clip(np.ceil(longest / step).astype(int), 1, 400)
    out = [v[np.unique(t)]]
    for k in np.unique(n):
        s = n == k
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        ok = i + j <= k
        u, w = (i[ok] / k)[None, :, None], (j[ok] / k)[None, :, None]
        out.append((a[s][:, None] * (1 - u - w) + b[s][:, None] * u + c[s][:, None] * w).reshape(-1, 3))
    p = np.concatenate(out)
    q = np.unique(np.round(p / (step * 0.5)).astype(np.int64), axis=0, return_index=True)[1]   # one point per spot
    return p[np.sort(q)]


class Tool:
    """A body that moves the ground. ``press`` True: a wheel or a track (packs the soil under it)."""

    def __init__(self, verts, tris, press=False, cell=CELL):
        self.points = surface_points(verts, tris, cell * 0.45).astype(F)
        self.press = press
        self.radius = float(np.sqrt((self.points ** 2).sum(1).max()))
        self.last = None                    # 4 x 4 place of the step before


def between(A, B, t):
    """The place a share ``t`` of the way from A to B: turned about its axis, moved along."""
    A, B = np.asarray(A, np.float64), np.asarray(B, np.float64)
    R = B[:3, :3] @ A[:3, :3].T
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    ang = math.acos(c)
    M = np.eye(4)
    if ang > 1e-7 and ang < math.pi - 1e-4:
        k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(ang))
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        a = ang * t
        M[:3, :3] = (np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K) @ A[:3, :3]
    else:
        M[:3, :3] = A[:3, :3] if t < 0.5 else B[:3, :3]
    M[:3, 3] = A[:3, 3] * (1 - t) + B[:3, 3] * t
    return M


def _shift(a, dj, di, fill=0.0):
    """a moved so that out[j, i] = a[j - dj, i - di] (what comes from outside = fill)."""
    out = np.full_like(a, fill)
    ny, nx = a.shape
    out[max(dj, 0):ny + min(dj, 0), max(di, 0):nx + min(di, 0)] = \
        a[max(-dj, 0):ny + min(-dj, 0), max(-di, 0):nx + min(-di, 0)]
    return out


def _blur(a, n):
    for _ in range(n):
        b = a.copy()
        b[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) * 0.25
        a = b.copy()
        a[:, 1:-1] = (b[:, :-2] + 2 * b[:, 1:-1] + b[:, 2:]) * 0.25
    return a


def _box(a, r):
    """The mean over 2 r + 1 cells each way, three times over (a round bell), what is outside counts as 0."""
    w = 2 * r + 1
    for _ in range(3):
        for ax in (0, 1):
            p = [(0, 0), (0, 0)]
            p[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, p), axis=ax, dtype=np.float64)
            a = ((c[w:] - c[:-w]) if ax == 0 else (c[:, w:] - c[:, :-w])) / w
    return a


def _open3(a):
    """Specks (cells the tool's points missed) take their neighbours' height: 3 x 3 minimum, then 3 x 3 maximum."""
    for f in (np.minimum, np.maximum):
        for ax in (0, 1):
            b = a.copy()
            m, p = (slice(None, -1), slice(1, None)) if ax == 0 else ((slice(None), slice(None, -1)),
                                                                     (slice(None), slice(1, None)))
            f(b[p], a[m], out=b[p])
            f(b[m], a[p], out=b[m])
            a = b
    return a


DIRS = [(0, 1), (1, 0), (1, 1), (1, -1)]                       # (dj, di): four pairs of neighbours
ALL8 = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
LIFT = 0.12                  # m: a tool whose top is at most this far over the soil's surface is under it
MARGIN = 26                  # cells round a tool in its window
HOP = 0.6                    # cells a tool may move in one step
JUMP = 1.5                   # m: further than this between two calls = put down there, nothing swept
QUIET = 4e-5                 # m a step: below this nothing slides any more
HZ = 50.0                    # slides a second


class Sim:
    def __init__(self, field: Field, tools=()):
        self.f = field
        self.tools = list(tools)
        self.awake: dict = {}               # tile -> time it last slid
        self.t = 0.0
        self.grains = []                    # what moved this step: (x, y, z, vx, vy) for loose grains and dust
        self.want_grains = False
        self.swollen = 0.0                  # m3 the soil grew by being dug (volume check)
        self.packed = 0.0
        self.taken = 0.0                    # soil that was where a tool was put down (not moved there)
        self._debt = 0.0

    # ---- keeping a state ---------------------------------------------------------------------------------------
    def keep(self):
        return (dict(self.f.tiles), dict(self.awake), self.t, [None if t.last is None else t.last.copy()
                                                               for t in self.tools],
                self.swollen, self.packed, self.taken, self._debt)

    def back(self, st):
        self.f.tiles, self.awake = dict(st[0]), dict(st[1])
        self.t = st[2]
        for t, m in zip(self.tools, st[3]):
            t.last = None if m is None else m.copy()
        self.swollen, self.packed, self.taken, self._debt = st[4:]

    # ---- a step ----------------------------------------------------------------------------------------------------
    def step(self, places, dt):
        """Move every tool to its place (4 x 4 world matrices, None = out of the way) in ``dt`` seconds and let the soil
        slide that long. Returns the set of tiles that changed."""
        dirty = set()
        self.grains = []
        todo = []
        n = 1
        for tool, M in zip(self.tools, places):
            if M is None:
                tool.last = None
                continue
            M = np.asarray(M, np.float64)
            if not np.isfinite(M).all():
                continue
            A = tool.last
            if A is not None:
                far = float(np.linalg.norm(M[:3, 3] - A[:3, 3]))
                turn = math.acos(np.clip((np.trace(M[:3, :3] @ A[:3, :3].T) - 1) / 2, -1, 1))
                if far > JUMP:
                    A = None
                else:
                    reach = min(tool.radius, 1.5)
                    n = max(n, int(math.ceil((far + turn * reach) / (HOP * self.f.cell))))
            todo.append((tool, A, M))
        n = min(n, 160)
        for tool, A, M in todo:
            tool.use = self._near_points(tool, A, M)
        slides = self._debt + dt * HZ
        k = int(slides)
        self._debt = slides - k
        done = 0
        for s in range(n):
            for tool, A, M in todo:
                P = M if A is None or s == n - 1 else between(A, M, (s + 1) / n)
                Q = (A if s == 0 else between(A, M, s / n)) if A is not None else None
                if A is None and s:
                    continue
                self._cut(tool, P, Q, dirty)
            want = (k * (s + 1)) // n
            if want > done:
                self._slide(want - done, dirty)
                done = want
        if not todo and k:
            self._slide(k, dirty)
        for tool, _A, M in todo:
            tool.last = M.copy()
        self.t += dt
        return dirty

    def _near_points(self, tool, A, M):
        """The tool's points that come within 0.5 m over the soil in this step (a tyre: its lower part)."""
        c, r = self.f.cell, tool.radius
        x, y = M[0, 3], M[1, 3]
        top = float(np.asarray(self.f.base(np.array([x - r, x, x + r, x, x]), np.array([y, y, y, y - r, y + r]))).max())
        for tx in range(math.floor((x - r) / c / TILE), math.floor((x + r) / c / TILE) + 1):
            for ty in range(math.floor((y - r) / c / TILE), math.floor((y + r) / c / TILE) + 1):
                if (tx, ty) in self.f.tiles:
                    top = max(top, float(self.f.tiles[(tx, ty)][0].max()))
        z = tool.points @ M[2, :3].astype(F) + F(M[2, 3])
        if A is not None:
            z = np.minimum(z, tool.points @ A[2, :3].astype(F) + F(A[2, 3]))
        return tool.points[z < top + 0.5]

    def _span(self, tool, P, points=None):
        """The tool's lowest and highest point over every cell of its window: (i0, j0, zlo, zhi) or None."""
        c = self.f.cell
        pts = tool.points if points is None else points
        if not len(pts):
            return None
        oi, oj = math.floor(P[0, 3] / c), math.floor(P[1, 3] / c)       # 32-bit numbers near the tool: twice as fast
        R = P[:3, :3].astype(F)
        i = np.floor((pts @ R[0] + F(P[0, 3] - oi * c)) / F(c)).astype(np.int32)
        j = np.floor((pts @ R[1] + F(P[1, 3] - oj * c)) / F(c)).astype(np.int32)
        z = pts @ R[2] + F(P[2, 3])
        i0, j0 = int(i.min()) - MARGIN, int(j.min()) - MARGIN
        nx, ny = int(i.max()) + MARGIN + 1 - i0, int(j.max()) + MARGIN + 1 - j0
        if nx * ny > 4_000_000:
            return None
        k = ((j - j0) * nx + (i - i0)).astype(np.intp)
        zlo = np.full(nx * ny, np.inf, F)
        zhi = np.full(nx * ny, -np.inf, F)
        np.minimum.at(zlo, k, z)
        np.maximum.at(zhi, k, z)
        i0, j0 = i0 + oi, j0 + oj
        return i0, j0, _open3(zlo.reshape(ny, nx)), -_open3(-zhi.reshape(ny, nx))

    def _cut(self, tool, P, Q, dirty):
        sp = self._span(tool, P, tool.use)
        if sp is None:
            return
        i0, j0, zlo, zhi = sp
        ny, nx = zlo.shape
        S, L = self.f.read(i0, j0, i0 + nx, j0 + ny)
        if self.f.hard is not None:
            X, Y = self._xy(i0, j0, nx, ny)
            zlo = np.maximum(zlo, np.asarray(self.f.hard(X, Y), F))
        inside = zlo < S - 1e-5
        if not inside.any():
            return
        soil = self.f.soil
        S0, L0 = S.copy(), L.copy()
        X, Y = self._xy(i0, j0, nx, ny)
        ground = np.asarray(self.f.base(X, Y), F)
        deep = inside & (zhi < S) & (zhi < ground + LIFT)               # wholly under the surface: it lifts the soil
        push = inside & ~deep
        if deep.any():
            # broken up while the tool passes: loose down to the tool's top (the drawn bump comes from ``bulge``)
            grow = np.minimum((S - zhi - L).clip(0), 0.6) * (soil.swell - 1.0) * deep
            L = np.where(deep, np.maximum(L, S - zhi), L)
            S = S + grow
            self.swollen += float(grow.sum()) * self.f.cell ** 2
        E = np.where(push, S - zlo, 0.0).astype(F)
        if push.any():
            if tool.press:                                              # a wheel packs part of it
                packed = E * soil.pack
                self.packed += float(packed.sum()) * self.f.cell ** 2
                E = E - packed
            firm = np.minimum(E, (np.where(push, S - zlo, 0) - L).clip(0))
            E = E + firm * (soil.swell - 1.0)                           # dug soil swells
            self.swollen += float((firm * (soil.swell - 1.0)).sum()) * self.f.cell ** 2
            S = np.where(push, np.minimum(S, zlo), S)
            L = np.where(push, np.minimum(L, 0.01), L)
            free = ~inside
            if Q is None:                                               # put down in the ground: no heap from nowhere
                self.taken += float(E.sum()) * self.f.cell ** 2
                E = np.zeros_like(E)
            add = self._push_out(E, free, inside, P, Q, tool)
            # the soil beside the tool gives way as a wedge about as wide as the tool is deep, not only at its skin
            r = min(int(0.16 * float((S0 - zlo)[push].max()) / self.f.cell), 7)
            if r > 0:
                v = float(add.sum())
                wide = _box(add, r) * free
                tot = float(wide.sum())
                if tot > 1e-9:
                    add = (0.15 * add + 0.85 * wide * (v / tot)).astype(F)
            S = S + add
            L = L + add
        ch = (S != S0) | (L != L0)
        if ch.any():
            for t in self.f.write(i0, j0, S, L, ch):
                self.awake[t] = self.t
                dirty.add(t)
            if self.want_grains and push.any():
                self._note(i0, j0, S, np.maximum(S - S0, 0), P, Q, 1.0)

    def _push_out(self, E, free, body, P, Q, tool):
        """Soil in the tool's way goes out through the side it is nearest to, more of it ahead of the tool."""
        m = _blur(body.astype(F), 3)
        gx = np.zeros_like(m)
        gy = np.zeros_like(m)
        gx[:, 1:-1] = m[:, :-2] - m[:, 2:]
        gy[1:-1] = m[:-2] - m[2:]
        if Q is not None:
            v = P[:2, 3] - Q[:2, 3]
            s = math.hypot(*v)
            if s > 1e-6 and not tool.press:
                w = 0.12 * float(np.sqrt(gx * gx + gy * gy).max() + 1e-6)
                gx = gx + w * v[0] / s
                gy = gy + w * v[1] / s
        jj, ii = np.nonzero(E)
        if not len(jj):
            return np.zeros_like(E)
        full = np.zeros_like(E)
        box = (slice(max(0, jj.min() - 20), jj.max() + 21), slice(max(0, ii.min() - 20), ii.max() + 21))
        E, free, body, gx, gy = E[box], free[box], body[box], gx[box], gy[box]
        r = np.sqrt(gx * gx + gy * gy) + 1e-9
        gx, gy = gx / r, gy / r
        W = []
        for dj, di in ALL8:
            q = (gx * di + gy * dj) / math.hypot(dj, di)
            W.append(np.maximum(q, 0.0) ** 3 + 1e-4)
        tot = sum(W)
        W = [w / tot for w in W]
        add = np.zeros_like(E)
        e = E
        for _ in range(48):
            new = np.zeros_like(e)
            for (dj, di), w in zip(ALL8, W):
                new += _shift(e * w, dj, di)
            # the window's rim lies MARGIN cells away; what would leave it stays where it is
            lost = float(e.sum() - new.sum())
            add += np.where(free, new, 0)
            e = np.where(free, 0, new)
            if lost > 1e-6 and free.any():
                add += free * (lost / free.sum())
            if e.sum() < 1e-6 * max(1.0, E.sum()):
                break
        left = float(e.sum())
        if left > 0:                                                    # a very wide flat tool: the rest goes round it
            ring = free & (_blur(body.astype(F), 2) > 0.01)
            ring = ring if ring.any() else free
            add += ring * (left / max(int(ring.sum()), 1))
        full[box] = add
        return full

    # ---- sliding -------------------------------------------------------------------------------------------------------
    def _groups(self):
        """The awake tiles in clusters: [(tx0, ty0, tx1, ty1)] windows, so two tools far apart do not share one."""
        left = set(self.awake)
        out = []
        while left:
            todo = [left.pop()]
            got = list(todo)
            while todo:
                x, y = todo.pop()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        n = (x + dx, y + dy)
                        if n in left:
                            left.discard(n)
                            todo.append(n)
                            got.append(n)
            xs, ys = [g[0] for g in got], [g[1] for g in got]
            out.append((min(xs), min(ys), max(xs), max(ys)))
        return sorted(out)

    def _xy(self, i0, j0, nx, ny):
        c = self.f.cell
        return np.meshgrid((np.arange(i0, i0 + nx) + 0.5) * c, (np.arange(j0, j0 + ny) + 0.5) * c)

    def _slide(self, times, dirty):
        soil = self.f.soil
        cell = self.f.cell
        tl = math.tan(math.radians(soil.slope))
        tf = math.tan(math.radians(soil.firm))
        for tx0, ty0, tx1, ty1 in self._groups():
            pad = 2 * times + 2
            i0, j0 = tx0 * TILE - pad, ty0 * TILE - pad
            nx, ny = (tx1 - tx0 + 1) * TILE + 2 * pad, (ty1 - ty0 + 1) * TILE + 2 * pad
            S, L = self.f.read(i0, j0, i0 + nx, j0 + ny)
            S0, L0 = S.copy(), L.copy()
            zlo = np.full_like(S, np.inf)
            for tool in self.tools:
                if tool.last is not None:
                    self._mask(tool, i0, j0, zlo)
            shut = zlo <= S + 0.002                                     # a tool stands on it: nothing flows in
            if soil.stand > 0:
                self._break(S, L, i0, j0, shut)
            for _ in range(times):
                self._once(S, L, shut, zlo, tl, tf, cell, soil.rate)
            d = np.abs(S - S0)
            ch = (d > 1e-7) | (np.abs(L - L0) > 1e-7)
            if ch.any():
                for t in self.f.write(i0, j0, S, L, ch):
                    dirty.add(t)
            # which tiles still move
            busy = d > QUIET * times
            for ty in range(ty0 - 1, ty1 + 2):
                for tx in range(tx0 - 1, tx1 + 2):
                    a, b = max(0, tx * TILE - i0), min(nx, (tx + 1) * TILE - i0)
                    c, e = max(0, ty * TILE - j0), min(ny, (ty + 1) * TILE - j0)
                    if a < b and c < e and busy[c:e, a:b].any():
                        self.awake[(tx, ty)] = self.t
                    elif (tx, ty) in self.awake and self.t - self.awake[(tx, ty)] > 0.25:
                        del self.awake[(tx, ty)]
            if self.want_grains:
                self._note(i0, j0, S, np.maximum(S - S0, 0), None, None, 0.35)

    def _mask(self, tool, i0, j0, zlo):
        key = tool.last.tobytes()
        if getattr(tool, "_span_key", None) != key:
            tool._span = self._span(tool, tool.last, self._near_points(tool, None, tool.last))
            tool._span_key = key
        sp = tool._span
        if sp is None:
            return
        ny, nx = zlo.shape
        a, b = max(i0, sp[0]), min(i0 + nx, sp[0] + sp[2].shape[1])
        c, d = max(j0, sp[1]), min(j0 + ny, sp[1] + sp[2].shape[0])
        if a >= b or c >= d:
            return
        o = (slice(c - j0, d - j0), slice(a - i0, b - i0))
        q = (slice(c - sp[1], d - sp[1]), slice(a - sp[0], b - sp[0]))
        zlo[o] = np.minimum(zlo[o], sp[2][q])

    @staticmethod
    def _once(S, L, shut, zlo, tl, tf, cell, rate):
        """Every pair of neighbours at once: the higher one gives to the lower what is too steep."""
        dS = np.zeros_like(S)
        dL = np.zeros_like(S)
        open_ = ~shut
        for dj, di in DIRS:
            ny, nx = S.shape
            if di >= 0:
                a = (slice(0, ny - dj), slice(0, nx - di))
                b = (slice(dj, ny), slice(di, nx))
            else:
                a = (slice(0, ny - dj), slice(-di, nx))
                b = (slice(dj, ny), slice(0, nx + di))
            run = cell * math.hypot(dj, di)
            Sa, Sb = S[a], S[b]
            dz = Sa - Sb
            up = dz > 0
            ad = np.abs(dz)
            Lup = np.where(up, L[a], L[b])                              # loose soil on the higher one
            # loose soil slides at its own slope; firm soil under it stands steeper
            ql = np.minimum((ad - tl * run).clip(0), Lup)
            qf = (ad - ql - tf * run).clip(0) - 0.0
            qf = np.where(ad > tf * run, qf, 0.0)
            q = np.maximum(ql, qf) * (0.16 * rate)
            into = np.where(up, open_[b], open_[a])
            q = q * into
            sg = np.where(up, q, -q)
            dS[a] -= sg
            dS[b] += sg
            dL[a] -= sg
            dL[b] += sg
        S += dS
        np.maximum(L + dL, 0.0, out=L)

    def _break(self, S, L, i0, j0, shut):
        """Walls of firm soil that are too high break along a line that is not straight, and fall as loose soil."""
        soil = self.f.soil
        r = 4                                                           # cells to look down over: 10 cm
        ny, nx = S.shape
        low = S.copy()
        for dj, di in ((0, r), (0, -r), (r, 0), (-r, 0)):
            low = np.minimum(low, _shift(S, dj, di, np.inf))
        j, i = np.mgrid[j0:j0 + ny, i0:i0 + nx]
        lim = soil.stand * (0.45 + 1.1 * smooth_noise(i, j, max(6.0, soil.lumps * 6 / self.f.cell), 5))
        over = (S - low > lim) & ~shut
        if over.any():
            L[over] = np.maximum(L[over], (S - low)[over])

    # ---- loose grains -----------------------------------------------------------------------------------------------------
    def _note(self, i0, j0, S, moved, P, Q, share):
        c = self.f.cell
        j, i = np.nonzero(moved > 0.0015)
        if not len(j):
            return
        n = min(len(j), 400)
        pick = np.argsort(noise(i + i0, j + j0, int(self.t * 1000) % 100003) / moved[j, i], kind="stable")[:n]
        j, i = j[pick], i[pick]
        ny, nx = S.shape
        gx = (S[j, np.maximum(i - 1, 0)] - S[j, np.minimum(i + 1, nx - 1)]) / (2 * c)
        gy = (S[np.maximum(j - 1, 0), i] - S[np.minimum(j + 1, ny - 1), i]) / (2 * c)
        self.grains.append(np.stack([(i + i0 + 0.5) * c, (j + j0 + 0.5) * c, S[j, i], gx * share, gy * share,
                                     moved[j, i]], axis=1))
