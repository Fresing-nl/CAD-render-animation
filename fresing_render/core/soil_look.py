"""What the look of the live ground needs beside its heights (task 0861c; no Blender): how uneven loose soil lies between
the points, which crumbs lie on it, the prints of tracks and tyres, and what came up from below the water.

Everything is worked out from the ground (``core/soil.py``) and the parts' places alone, with numbers that belong to a spot
of the world: no clock, no dice. The same picture is the same whether it was played, jumped to or rendered on another PC, and a
crumb stays where it fell for as long as soil lies there. It only looks: the ground itself is never changed."""

from __future__ import annotations

import functools
import math
import time

import numpy as np

from . import soil as C

F = np.float32
THIN = 0.022               # m: a heap thinner than this lets what is under it show between its grains
LOOSE = 0.10               # m of loose soil that looks loose all through
SMEAR, TRACK, TYRE = 0, 1, 2
_TYRES = {"WHEEL", "TYRE", "TIRE", "WIEL", "RAD", "REIFEN"}
_TRACKS = {"TRACK", "CRAWLER", "RUPS", "KETTE", "SHOE"}

# how uneven loose soil lies: m up and down over so many metres; the finest is a cell
ROUGH = {"Dry sand": ((0.35, 0.010),), "Wet sand": ((0.42, 0.030), (0.13, 0.016)), "Clay": ((0.50, 0.055), (0.16, 0.034)),
         "Gravel": ((0.35, 0.020), (0.10, 0.008)), "Mud": ((0.60, 0.018),)}
# crumbs: (one place for one every so many metres, smallest and largest m across, how many of the places have one)
CRUMBS = {"Dry sand": ((0.10, 0.008, 0.020, 0.40), (0.40, 0.020, 0.045, 0.30)),
          "Wet sand": ((0.062, 0.012, 0.032, 0.62), (0.17, 0.035, 0.080, 0.60), (0.55, 0.08, 0.15, 0.40)),
          "Clay": ((0.060, 0.015, 0.045, 0.72), (0.15, 0.050, 0.120, 0.68), (0.45, 0.12, 0.24, 0.50)),
          "Gravel": ((0.050, 0.014, 0.034, 0.70), (0.13, 0.034, 0.075, 0.62)),
          "Mud": ((0.16, 0.020, 0.070, 0.45),)}
PRINT = {"Dry sand": 0.55, "Wet sand": 1.0, "Clay": 1.0, "Gravel": 0.30, "Mud": 0.60}       # how clear a print stays


def _word(name: str) -> set:
    return {w for t in "".join(c if c.isalpha() else " " for c in str(name).upper()).split() for w in (t, t.rstrip("SN"))}


def tread_of(name: str, round_: bool, link: bool = False) -> int:
    """The print a part leaves, by its name and shape: a track's bars, a tyre's lugs, else a smooth smear."""
    w = _word(name)
    if link or w & _TRACKS:
        return TRACK
    return TYRE if round_ and w & _TYRES else SMEAR


# ------------------------------------------------------------------------------------------------ between the points

@functools.lru_cache(maxsize=1500)
def _clods(kind: str, i0: int, j0: int, nx: int, ny: int, cell: float):
    """The clods and hollows of a window, m: the same for the same place for ever, so they are worked out once (7 kB a tile)."""
    i, j = np.meshgrid(np.arange(i0, i0 + nx), np.arange(j0, j0 + ny))
    out = np.zeros((ny, nx), F)
    for n, (size, high) in enumerate(ROUGH[kind]):
        k = max(size / cell, 1.7)
        # (turned a little for each size: the lattice never lies along the trench)
        a = 0.6 + 0.9 * n
        x, y = i * math.cos(a) - j * math.sin(a), i * math.sin(a) + j * math.cos(a)
        out += F(2.0 * high) * (C.smooth_noise(x, y, k, 71 + n) - F(0.5))
    out.flags.writeable = False
    return out


def uneven(kind: str, L, i0: int, j0: int, cell: float):
    """m to add to the heights of a window whose loose soil is ``L`` deep: clods and hollows, so a ridge is no string of beads.
    Never more than a share of the loose soil there: nothing digs into the firm ground, a thin edge stays thin."""
    ny, nx = L.shape
    if not L.any():
        return np.zeros_like(L)
    return _clods(kind, int(i0), int(j0), nx, ny, float(cell)) * np.minimum(L / F(0.08), F(1.0))


def beside(L, cell: float):
    """How deep the loose soil is, two cells smaller all round: where a thin film lies on the edge of a filled trench, the trench's
    depth – else the edge would show as a straight line of untouched ground through the heap."""
    here = L[2:-2, 2:-2]
    if L.max() < 4 * cell + 0.05:
        return here
    most = np.maximum.reduce([L[2 + b:L.shape[0] - 2 + b, 2 + a:L.shape[1] - 2 + a]
                              for a, b in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1))])
    return np.where((most > here + 4 * cell + 0.05) & (here > 0), most, here)


def covered(D, L):
    """The tile picture's fourth number: 1 = as it was, 1 … 2 = a thin layer that runs out, 2 … 3 = dug (how loose)."""
    if not L.any():
        return np.where(np.abs(D) > 5e-4, F(2.0), F(1.0))
    # (a slope of loose soil that comes down past the old ground is no thin layer: the larger of the two counts)
    thin = np.minimum(np.maximum(D, L) * F(1.0 / THIN), F(1.0))
    thin[(D < 0) | (L <= 0)] = 1.0
    out = np.minimum(L * F(1.0 / LOOSE), F(1.0))
    out[thin < 1.0] = 0.0
    out += thin
    out += F(1.0)
    out[(np.abs(D) <= 5e-4) & (L <= 5e-4)] = 1.0
    return out


# ------------------------------------------------------------------------------------------------ crumbs

def _places(kind: str, tile, cell: float) -> list:
    """Per size of crumb: where on this tile one may lie (cell, share of it, x, y), which soil it takes, how large it is."""
    n, out = C.TILE, []
    i0, j0, size = tile[0] * n, tile[1] * n, n * cell
    for k, (every, lo, hi, _much) in enumerate(CRUMBS[kind]):
        a = np.arange(math.floor(tile[0] * size / every) - 1, math.floor((tile[0] + 1) * size / every) + 2)
        b = np.arange(math.floor(tile[1] * size / every) - 1, math.floor((tile[1] + 1) * size / every) + 2)
        A, B = (q.ravel() for q in np.meshgrid(a, b))
        s = 200 + 10 * k
        x, y = (A + C.noise(A, B, s)) * every, (B + C.noise(A, B, s + 1)) * every
        u, v = x / cell - i0, y / cell - j0
        ok = (u >= 0) & (u < n) & (v >= 0) & (v < n)
        A, B, x, y, u, v = (q[ok] for q in (A, B, x, y, u, v))
        i, j, r = u.astype(int), v.astype(int), C.noise(A, B, s + 3)
        out.append((i, j, (u - i).astype(F), (v - j).astype(F), x.astype(F), y.astype(F), C.noise(A, B, s + 2), (lo + (hi - lo) * r * r).astype(F)))
    return out


def crumbs(field, tile, covers=None, kept: dict | None = None, least: float = 0.0, shape=None) -> list:
    """What lies loose on a tile, a list per size (largest last) of (n, 4): x, y (m), z less ``z0``, m across. ``covers`` (i0, j0, nx,
    ny) -> the parts' lowest points: nothing lies where a part stands. ``kept``: a dict that remembers the places.
    ``least``: sizes that never get larger than this are left out. ``shape``: (heights with ``uneven`` in them, loose soil) of the
    tile's window when the drawing has just worked them out (``soil_draw.numbers``)."""
    kind, c, n = field.soil.name, field.cell, C.TILE
    i0, j0 = tile[0] * n, tile[1] * n
    out = [np.zeros((0, 4), F) for _ in CRUMBS[kind]]
    if shape is None:
        S, L = field.read(i0 - 3, j0 - 3, n + 7, n + 7)
        S, L = S[2:-2, 2:-2], beside(L, c)
        S = S + uneven(kind, L, i0 - 1, j0 - 1, c)
    else:
        S, L = shape
    if L.max() < 0.004:
        return out
    top = S[1:-1, 1:-1]
    big = (S[:-2, 1:-1] + S[2:, 1:-1] + S[1:-1, :-2] + S[1:-1, 2:]) / 4 - top       # + = a hollow, the foot of a slope
    foot = np.clip(big / F(0.25 * c), -0.35, 1.0)
    share = np.minimum(L[1:-1, 1:-1] / F(0.05), F(1.0))
    if covers is not None:
        low = covers(i0, j0, n + 1, n + 1)
        share = np.where(np.isfinite(low), F(0.0), share)
    places = kept.get(tile) if kept is not None else None
    if places is None:
        places = _places(kind, tile, c)
        if kept is not None:
            kept[tile] = places
    for k, (_every, _lo, hi, much) in enumerate(CRUMBS[kind]):
        if hi < least:
            continue
        i, j, fu, fv, x, y, h, across = places[k]
        d = share[j, i] * (0.55 + (0.35 + 0.5 * k) * foot[j, i]) * (much / 0.55) - h      # (it appears small and grows)
        on = np.nonzero(d > 0)[0]
        if len(on):
            i, j, fu, fv = i[on], j[on], fu[on], fv[on]
            z = (top[j, i] * (1 - fu) + top[j, i + 1] * fu) * (1 - fv) + (top[j + 1, i] * (1 - fu) + top[j + 1, i + 1] * fu) * fv
            out[k] = np.stack([x[on], y[on], z, across[on] * np.minimum(d[on] / 0.12, 1.0)], 1).astype(F)
    return out


# ------------------------------------------------------------------------------------------------ prints

class Tread:
    """How a part that presses stands on the ground: its underside in axes of its own (along, across, up)."""

    def __init__(self, verts, points, cell: float, first, kind: int | None = None, name: str = "", link: bool = False):
        lo, hi = verts.min(0), verts.max(0)
        self.mid = (lo + hi) / 2
        dims = hi - lo
        R = np.asarray(first, float)[:3, :3]
        up = int(np.argmax(np.abs(R[2])))
        a, b = (k for k in range(3) if k != up)
        # a wheel or roller: two sizes the same, and its rim as far from the middle all round
        self.axle = None
        for k in range(3):
            p, q = (m for m in range(3) if m != k)
            if abs(dims[p] - dims[q]) < 0.05 * max(dims[p], dims[q]) and k != up:
                r = np.hypot(*(verts[:, (p, q)] - self.mid[[p, q]]).T)
                rim = verts[r > 0.93 * r.max()][:, (p, q)] - self.mid[[p, q]]
                turn = np.sort(np.arctan2(rim[:, 1], rim[:, 0]))
                if len(turn) > 6 and np.diff(np.r_[turn, turn[0] + 2 * math.pi]).max() < 1.0:
                    self.axle, self.radius, self.wide = k, float(r.max()), float(dims[k])
        self.kind = tread_of(name, self.axle is not None, link) if kind is None else kind
        if dims[a] < dims[b]:
            a, b = b, a
        Q = np.zeros((3, 3))
        Q[up, 2] = 1.0 if R[2, up] > 0 else -1.0
        Q[a, 0] = 1.0
        Q[:, 1] = np.cross(Q[:, 2], Q[:, 0])
        self.Q, self.cell = Q, cell
        self.s, self.at = 0.0, None
        self.size = (float(dims[a]), float(dims[b]))
        if self.axle is None:
            p = (points - self.mid) @ Q
            self.half = np.ceil(np.abs(p[:, :2]).max(0) / cell).astype(int) + 2
            nx, ny = 2 * self.half + 1
            g = np.full(nx * ny, np.inf)
            i = np.floor(p[:, :2] / cell + self.half + 0.5).astype(int)
            np.minimum.at(g, i[:, 1] * nx + i[:, 0], p[:, 2])
            g = g.reshape(ny, nx)
            g = C._grow(C._grow(g, np.minimum), np.maximum)
            low = float(g.min())
            self.under = np.where(g < low + 0.10 * min(max(self.size[1], 0.2), 1.0), g, np.inf)    # what stands on the ground
            self.low = low

    def stand(self, M):
        """(middle, direction it goes, to its left) in the world, flat."""
        M = np.asarray(M, float)
        c = M[:3, :3] @ self.mid + M[:3, 3]
        if self.axle is not None:
            left = M[:3, self.axle].copy()
            left[2] = 0.0
            left /= max(np.linalg.norm(left), 1e-9)
            if left[0] < -1e-6 or (abs(left[0]) <= 1e-6 and left[1] < 0):    # (one of its two ends, always the same one)
                left = -left
            go = np.array([left[1], -left[0], 0.0])
        else:
            go = M[:3, :3] @ self.Q[:, 0]
            go[2] = 0.0
            go /= max(np.linalg.norm(go), 1e-9)
            left = np.array([-go[1], go[0], 0.0])
        return c, go, left

    def press(self, M, z0: float):
        """The cells under it at a place: (i0, j0, its lowest points less ``z0`` – inf where it is not –, along, across)."""
        c, go, left = self.stand(M)
        cell = self.cell
        if self.axle is not None:
            reach = 0.45 * self.radius
            a, b = reach, self.wide / 2
        else:
            a, b = self.size[0] / 2 + cell, self.size[1] / 2 + cell
        hx, hy = abs(go[0]) * a + abs(left[0]) * b, abs(go[1]) * a + abs(left[1]) * b
        i0, j0 = math.floor((c[0] - hx) / cell), math.floor((c[1] - hy) / cell)
        i1, j1 = math.ceil((c[0] + hx) / cell), math.ceil((c[1] + hy) / cell)
        x = (np.arange(i0, i1 + 1) + 0.5) * cell - c[0]
        y = ((np.arange(j0, j1 + 1) + 0.5) * cell - c[1])[:, None]
        along, across = x * go[0] + y * go[1], x * left[0] + y * left[1]
        if self.axle is not None:
            on = (np.abs(along) < a) & (np.abs(across) <= b)
            z = np.where(on, c[2] - np.sqrt(np.maximum(self.radius ** 2 - along ** 2, 0.0)), np.inf)
        else:
            B = np.asarray(M, float)[:3, :3] @ self.Q
            D = np.array([[B[1, 1], -B[0, 1]], [-B[1, 0], B[0, 0]]]) / max(B[0, 0] * B[1, 1] - B[0, 1] * B[1, 0], 1e-6)
            px, py = x - B[0, 2] * self.low, y - B[1, 2] * self.low
            u, v = D[0, 0] * px + D[0, 1] * py, D[1, 0] * px + D[1, 1] * py
            i = np.floor(u / cell + self.half[0] + 0.5).astype(int)
            j = np.floor(v / cell + self.half[1] + 0.5).astype(int)
            ok = (i >= 0) & (j >= 0) & (i < self.under.shape[1]) & (j < self.under.shape[0])
            w = np.where(ok, self.under[np.clip(j, 0, self.under.shape[0] - 1), np.clip(i, 0, self.under.shape[1] - 1)], np.inf)
            z = np.where(np.isfinite(w), c[2] + B[2, 0] * u + B[2, 1] * v + B[2, 2] * np.where(np.isfinite(w), w, 0.0), np.inf)
        return i0, j0, (z - z0).astype(F), along, across, (c, go)


class Marks:
    """The prints on a ground, picture by picture. ``tiles`` = {tile: (rows, columns, 5)}: how low the part's underside was there,
    metres along and across its way, which print, when. A print is seen where the ground still lies as low as that."""
    EVERY = 10

    def __init__(self, field, treads):
        self.z0, self.cell, self.soil = field.z0, field.cell, field.soil.name
        self.treads = list(treads)                       # (which place in the path it takes, Tread)
        self.path = None
        self.start()

    def start(self) -> None:
        self.tiles: dict = {}
        self.k = -1
        self.way = [(0.0, None)] * len(self.treads)
        self.marks = {}

    def keep(self):
        return dict(self.tiles), self.k, list(self.way)

    def back(self, st) -> None:
        self.tiles, self.k, self.way = dict(st[0]), st[1], list(st[2])

    def step(self, places) -> None:
        self.k += 1
        n = C.TILE
        for t, (which, tr) in enumerate(self.treads):
            M = places[which] if which < len(places) else None
            s, last = self.way[t]
            if M is None:
                self.way[t] = (s, None)
                continue
            if last is not None and np.array_equal(last[0], M):
                continue
            i0, j0, low, along, across, (c, go) = tr.press(M, self.z0)
            if last is not None:
                d = c - last[1]
                if float(d @ d) < 2.25:
                    s += float(d[:2] @ go[:2])
            self.way[t] = (s, (np.array(M, float), c))
            on = np.isfinite(low)
            if not on.any():
                continue
            ny, nx = low.shape
            for ty in range(j0 // n, (j0 + ny - 1) // n + 1):
                for tx in range(i0 // n, (i0 + nx - 1) // n + 1):
                    a, b = max(i0, tx * n), min(i0 + nx, (tx + 1) * n)
                    p, q = max(j0, ty * n), min(j0 + ny, (ty + 1) * n)
                    src = (slice(p - j0, q - j0), slice(a - i0, b - i0))
                    if not on[src].any():
                        continue
                    old = self.tiles.get((tx, ty))
                    new = np.zeros((n, n, 5), F) if old is None else old.copy()
                    if old is None:
                        new[..., 0] = np.inf
                        new[..., 4] = -1e6
                    w = new[p - ty * n:q - ty * n, a - tx * n:b - tx * n]
                    z = low[src]
                    better = on[src] & ((z <= w[..., 0] + 1e-3) | (self.k - w[..., 4] > 15))
                    for m, v in enumerate((z, s + along[src], across[src])):
                        np.copyto(w[..., m], v, where=better, casting="same_kind")
                    w[..., 3][better] = tr.kind
                    w[..., 4][on[src]] = self.k
                    self.tiles[(tx, ty)] = new

    def film(self, path) -> None:
        """The places of every picture. What was worked out for the same first pictures stays."""
        old, self.path = self.path, path
        same = 0
        if old is not None:
            for p, q in zip(old, path):
                if p is not q and not all((a is None) == (b is None) and (a is None or np.array_equal(a, b)) for a, b in zip(p, q)):
                    break
                same += 1
        self.marks = {k: v for k, v in self.marks.items() if k < same}
        if self.k >= same or old is None:
            last = max(self.marks, default=None)
            if last is None:
                marks, self.marks = self.marks, {}
                self.start()
                self.marks = marks
            else:
                self.back(self.marks[last])

    def at(self, k: int) -> dict:
        """The prints at picture ``k``: the same whether it was played or jumped to."""
        if k < self.k or (k > self.k + self.EVERY and self.marks):
            best = max((m for m in self.marks if m <= k), default=None)
            if best is None:
                if k < self.k:
                    marks = self.marks
                    self.start()
                    self.marks = marks
            elif k < self.k or best > self.k:
                self.back(self.marks[best])
        while self.k < min(k, len(self.path) - 1):
            self.step(self.path[self.k + 1])
            if self.k % self.EVERY == 0 and self.k not in self.marks:
                self.marks[self.k] = self.keep()
        return self.tiles

    def ahead(self, budget: float) -> bool:
        """Works the film's prints out for later, ``budget`` s of it. True = there is more."""
        t0, end = time.perf_counter(), len(self.path or ()) - 1
        while (k := (max(self.marks, default=-1) // self.EVERY + 1) * self.EVERY) <= end:
            if time.perf_counter() - t0 > budget:
                return True
            self.at(k)
        return False

    def kept(self, k: int):
        """The prints up to ``EVERY`` pictures before ``k``, at no cost (while it plays: the track still stands on the newest ones). None: not
        worked out yet."""
        st = self.marks.get(k - k % self.EVERY)
        return st[0] if st is not None else None

    def picture(self, tile, S, tiles: dict | None = None):
        """(along, across, 2 x which + how clear) at a tile's points, one more than its cells; ``S``: the drawn heights less ``z0``, with
        nothing added. ``tiles``: other prints than those of now (``kept``). None: no print there."""
        n = C.TILE
        tiles = self.tiles if tiles is None else tiles
        near = {(a, b): tiles.get((tile[0] + a, tile[1] + b)) for a in (0, 1) for b in (0, 1)}
        if all(v is None for v in near.values()):
            return None
        w = np.zeros((n + 1, n + 1, 5), F)
        w[..., 0] = np.inf
        for (a, b), v in near.items():
            if v is not None:
                dst = (slice(n, None) if b else slice(0, n), slice(n, None) if a else slice(0, n))
                w[dst] = v[slice(0, 1) if b else slice(None), slice(0, 1) if a else slice(None)]
        on = np.isfinite(w[..., 0])
        if not on.any():
            return None
        tol = 0.30 * self.cell + 0.003
        clear = np.minimum(np.maximum(1.6 - np.abs(w[..., 0] - S) / tol, 0.0), 1.0) * PRINT[self.soil]      # (no part there: inf, so 0)
        out = np.empty((n + 1, n + 1, 3), F)
        out[..., :2] = w[..., 1:3]
        out[..., 2] = 2 * w[..., 3] + np.minimum(clear, 0.999)
        # beside a print the same numbers go on for a cell, so nothing jumps between two points
        if not on.all():
            wide = np.zeros((n + 3, n + 3), bool)
            wide[1:-1, 1:-1] = on
            j, i = np.nonzero(~on)
            has = wide.ravel()[(j + 1) * (n + 3) + i + 1 + _ROUND[:, 1:] * (n + 3) + _ROUND[:, :1]]        # (8, cells)
            take = has.any(0)
            if take.any():
                j, i, r = j[take], i[take], has[:, take].argmax(0)
                a, b = j + _ROUND[r, 1], i + _ROUND[r, 0]
                out[j, i, :2] = w[a, b, 1:3]
                out[j, i, 2] = 2 * w[a, b, 3]
        return out.astype(F)


_ROUND = np.array(((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))      # (x, y) of the cells round one


# ------------------------------------------------------------------------------------------------ wet soil that came up

class Damp:
    """How much of the soil beside a digging part came up from below the water: from the way it went alone."""
    EVERY, REACH, FAR = 0.25, 0.9, 2.2                            # m between two places kept; m a heap lies from the part that made it; so many of those

    def __init__(self, level: float | None):
        self.level = level                               # the water, a world height; None = none
        self.rows = [np.zeros((0, 4))]
        self.last: dict = {}
        self.k = -1

    def add(self, k: int, n: int, M, points, ground) -> None:
        """Part ``n`` stands at ``M`` in picture ``k``; ``points`` = some of its shape, ``ground`` (x, y) -> world height undug."""
        if self.level is None or M is None:
            return
        p = points @ M[:3, :3].T + M[:3, 3]
        i = int(p[:, 2].argmin())
        x, y, z = p[i]
        at = self.last.get(n)
        g = float(np.asarray(ground(np.array([x]), np.array([y])))[0])
        if z > g - 0.05 or (at is not None and math.hypot(at[0] - x, at[1] - y) + abs(at[2] - z) < self.EVERY):
            return
        self.last[n] = (x, y, z)
        wet = min(max((self.level - z) / max(g - z, 1e-3), 0.0), 1.0)
        self.rows.append(np.array([[k, x, y, wet]]))

    def table(self):
        if len(self.rows) > 1:
            self.rows = [np.concatenate(self.rows)]
        return self.rows[0]

    def near(self, tiles, k: int, size: float) -> list:
        """How many places say something about each tile in picture ``k``: its wetness changes when this number does."""
        t = self.table()
        t = t[t[:, 0] <= k]
        if not len(t) or not tiles:
            return [0] * len(tiles)
        q = np.array(tiles, float) * size
        far = self.FAR * self.REACH
        on = (np.abs(t[:, 1] - q[:, :1] - size / 2) < far + size / 2) & (np.abs(t[:, 2] - q[:, 1:] - size / 2) < far + size / 2)
        return on.sum(1).tolist()

    def picture(self, tile, k: int, size: float):
        """0 … 1 at a tile's 41 x 41 points in picture ``k``; None: all dry."""
        t = self.table()
        t = t[t[:, 0] <= k]
        x0, y0 = tile[0] * size, tile[1] * size
        far = self.FAR * self.REACH
        t = t[(t[:, 1] > x0 - far) & (t[:, 1] < x0 + size + far) & (t[:, 2] > y0 - far) & (t[:, 2] < y0 + size + far)]
        if not len(t) or t[:, 3].max() < 0.02:
            return None
        g = np.linspace(0.0, size, 5)
        X, Y = np.meshgrid(x0 + g, y0 + g)
        w = np.exp(-((X[..., None] - t[:, 1]) ** 2 + (Y[..., None] - t[:, 2]) ** 2) / self.REACH ** 2)
        a = (w * t[:, 3]).sum(-1) / (w.sum(-1) + 0.3)
        u = np.linspace(0.0, 4.0, C.TILE + 1)
        i = np.minimum(u.astype(int), 3)
        f = u - i
        r = a[i] * (1 - f)[:, None] + a[i + 1] * f[:, None]
        return (r[:, i] * (1 - f) + r[:, i + 1] * f).astype(F)
