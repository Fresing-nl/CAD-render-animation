"""Potholes, ruts and a ground's own unevenness (task 0847d, study 0598 V6): what is finer than the terrain's points. No Blender.

A terrain has a point every 0.5 m; a rut is 0.3 m wide. So these are **stamps that leave the terrain's points alone** (their
``shape`` changes nothing) and say with ``depth_at`` how much higher or lower the ground lies at any place, in metres:

``Potholes``  a stroke's holes, each (x, y, radius, depth, seed): a broken edge, a floor that is not flat, their real depth
``Ruts``      one or two worn tracks along a line: width, depth, the ridges pressed up beside them; mud shows in them

``marks(t, x, y)`` = all of them together, ``rough(t, x, y)`` = the unevenness of the ground kinds there (``terrain.KINDS``:
mud 5 cm, gravel 2 cm; asphalt and concrete none, and none beside them), ``height(t, x, y)`` = the ground a wheel feels.

They are drawn where they are: ``patch`` = the squares of a terrain tile that need it, cut fine, on exactly the heights the
wheels feel (the terrain's own squares there are hidden); ``refine`` = the same for a road's ribbon. At a patch's border the
height is the terrain's own, so nothing gapes.

Metres, world x, y; z up; depths are positive downwards.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import terrain as T

ORDER = 45                      # after roads (30) and crossings (35): a ribbon is drawn again when one on it changes
CELL = 0.1                      # m between two points of a patch (what a wheel feels: ``vehicle_ground``), half of it with marks
MOST = 800_000                  # more squares than this in one tile: not halved
HOLE_R = (0.05, 3.0)            # m
DEPTH = (0.002, 0.6)            # m
WIDTH = (0.05, 2.0)             # m, a rut's
FLAT = 2e-4                     # m: less than this is nothing
STEP = 0.4                      # m between two points of a rut's line
ENDS = 1.2                      # m over which a rut runs out at its ends


def _boxes_to_groups(X, Y, boxes, size: float = 4.0):
    """(points, things) that can meet: the points in squares of ``size``, and per square the ``boxes`` that reach into it."""
    if not len(boxes) or not X.size:
        return
    x0, y0 = float(X.min()), float(Y.min())
    i, j = np.floor((X - x0) / size).astype(np.int64), np.floor((Y - y0) / size).astype(np.int64)
    code = i * (int(j.max()) + 1) + j
    order = np.argsort(code, kind="stable")
    cuts = np.nonzero(np.diff(code[order]))[0] + 1
    for k in np.split(order, cuts):
        x, y = X[k], Y[k]
        near = np.nonzero((boxes[:, 0] <= x.max()) & (boxes[:, 2] >= x.min()) & (boxes[:, 1] <= y.max())
                          & (boxes[:, 3] >= y.min()))[0]
        if len(near):
            yield k, near


class Mark(T.Stamp):
    """What the two share: nothing of the terrain's own points changes, plants keep off by themselves (none on a track)."""
    order = ORDER
    tight = True

    def _boxes(self) -> np.ndarray:
        raise NotImplementedError

    def bounds(self):
        b = self._boxes()
        return (float(b[:, 0].min()), float(b[:, 1].min()), float(b[:, 2].max()), float(b[:, 3].max()))

    def areas(self) -> list:
        return [tuple(float(v) for v in b) for b in self._boxes()]

    def depth_at(self, x, y) -> np.ndarray:
        """How much lower (−) or higher (+) the ground lies at the points (n,), and nothing (0) away from the mark."""
        raise NotImplementedError


@T.stamp_kind("potholes")
@dataclass
class Potholes(Mark):
    id: str = "Potholes"
    holes: tuple = ()                           # ((x, y, radius, depth, seed), …)

    def check(self) -> None:
        if not len(self.holes):
            raise T.TerrainError("There is no pothole to put there")
        for h in self.holes:
            if len(h) != 5:
                raise T.TerrainError("A pothole needs its place, its size and its depth")
            for v in h:
                T._number(v, "A pothole's numbers")
            if not HOLE_R[0] <= h[2] <= HOLE_R[1]:
                raise T.TerrainError(f"A pothole is {HOLE_R[0] * 2000:.0f} mm to {HOLE_R[1] * 2:g} m wide")
            if not DEPTH[0] <= h[3] <= DEPTH[1]:
                raise T.TerrainError(f"A pothole is {DEPTH[0] * 1000:.0f} to {DEPTH[1] * 1000:.0f} mm deep")
        self.holes = tuple(tuple(float(v) for v in h) for h in self.holes)

    def _boxes(self):
        h = np.asarray(self.holes, float).reshape(-1, 5)
        r = h[:, 2] * 1.4
        return np.stack([h[:, 0] - r, h[:, 1] - r, h[:, 0] + r, h[:, 1] + r], -1)

    def depth_at(self, x, y):
        out = np.zeros(len(x))
        H = np.asarray(self.holes, float).reshape(-1, 5)
        for k, near in _boxes_to_groups(x, y, self._boxes()):
            dx, dy = x[k][:, None] - H[near, 0], y[k][:, None] - H[near, 1]
            d = np.sqrt(dx * dx + dy * dy)
            a = np.arctan2(dy, dx)
            s = H[near, 4]
            edge = H[near, 2] * (1.0 + 0.16 * np.sin(2 * a + s) + 0.10 * np.sin(3 * a + 2.3 * s)
                                 + 0.07 * np.sin(5 * a + 4.1 * s) + 0.04 * np.sin(9 * a + 1.7 * s))
            q = d / edge
            floor = 1.0 - 0.18 * (0.5 + 0.5 * np.sin(4.0 * dx / H[near, 2] + s) * np.sin(4.0 * dy / H[near, 2] + 2 * s))
            out[k] = np.minimum(out[k], -(H[near, 3] * floor * T.smoothstep(1.0, 0.62, q)).max(axis=1))
        return out


def _smooth_line(points) -> np.ndarray:
    """A drawn line without the hand's shaking, a point every ``STEP`` metres."""
    P = np.asarray(points, float).reshape(-1, 2)
    keep = np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-6]
    P = P[keep]
    if len(P) < 2:
        return P
    for _ in range(2):
        d = np.r_[0.0, np.cumsum(np.sqrt((np.diff(P, axis=0) ** 2).sum(1)))]
        s = np.linspace(0.0, d[-1], max(int(math.ceil(d[-1] / STEP)), 1) + 1)
        P = np.stack([np.interp(s, d, P[:, a]) for a in (0, 1)], -1)
        for _ in range(4):
            if len(P) > 2:
                P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return P


@T.stamp_kind("ruts")
@dataclass
class Ruts(Mark):
    id: str = "Ruts"
    points: tuple = ()                          # the line as drawn ((x, y), …): the middle between two tracks
    gauge: float = 1.8                          # m between the two tracks' middles; 0 = one track
    width: float = 0.35                         # m, one track
    depth: float = 0.10                         # m
    seed: int = 1

    def check(self) -> None:
        P = tuple(tuple(T._number(v, "A rut's line") for v in p) for p in self.points)
        if len(P) < 2 or any(len(p) != 2 for p in P):
            raise T.TerrainError("A rut needs a line: drag along the ground")
        self.points = P
        for v, (lo, hi), what in ((self.width, WIDTH, "wide"), (self.depth, DEPTH, "deep")):
            if not lo <= T._number(v, "A rut's size") <= hi:
                raise T.TerrainError(f"A rut is {lo * 1000:.0f} to {hi * 1000:.0f} mm {what}")
        if not 0.0 <= T._number(self.gauge, "The tracks' distance") <= 6.0:
            raise T.TerrainError("Two tracks lie at most 6 m apart")
        if len(self.line()) < 2:
            raise T.TerrainError("That line is too short for a rut")

    def on_ground(self, t) -> None:
        self._mud = next((i for i, s in enumerate(t.slots) if s.kind == "mud"), None)
        self._made = [i for i, s in enumerate(t.slots) if s.kind in ("asphalt", "concrete")]

    def line(self) -> np.ndarray:
        key = tuple(self.points)
        if getattr(self, "_line", (None,))[0] != key:
            self._line = (key, _smooth_line(self.points))
        return self._line[1]

    def reach(self) -> float:
        return self.gauge / 2 + self.width * 1.25

    def _boxes(self):
        P, r = self.line(), self.reach()
        A, B = P[:-1], P[1:]
        return np.c_[np.minimum(A, B) - r, np.maximum(A, B) + r]

    def _across(self, x, y) -> tuple:
        """(offset from the nearest track's middle, metres along) – per point the piece of the line that brings it nearest to a
        track; infinite where none does."""
        P = self.line()
        A, D = P[:-1], np.diff(P, axis=0)
        L = np.sqrt((D * D).sum(1))
        S = np.r_[0.0, np.cumsum(L)]
        off, along = np.full(len(x), np.inf), np.zeros(len(x))
        last = len(A) - 1
        for k, near in _boxes_to_groups(x, y, self._boxes()):
            ux, uy = D[near, 0] / L[near], D[near, 1] / L[near]
            dx, dy = x[k][:, None] - A[near, 0], y[k][:, None] - A[near, 1]
            u = dx * ux + dy * uy
            v = np.clip(u, 0.0, L[near])
            ex, ey = dx - v * ux, dy - v * uy
            d = np.sqrt(ex * ex + ey * ey)
            inside = (u >= 0.0) & (u <= L[near])
            first = np.arange(len(k)), d.argmin(1)               # (the outside of a bend lies beside no piece)
            inside[first] = True
            inside &= ((u >= -1e-9) | (near != 0)) & ((u <= L[near] + 1e-9) | (near != last))
            e = np.where(inside, np.abs(d - self.gauge / 2), np.inf)
            b = e.argmin(1)
            row = np.arange(len(k))
            off[k], along[k] = e[row, b], (S[near] + v)[row, b]
        return off, along

    def _fade(self, along):
        total = float(np.sqrt((np.diff(self.line(), axis=0) ** 2).sum(1)).sum())
        ends = min(ENDS, total / 3)
        return T.smoothstep(0.0, ends, along) * T.smoothstep(0.0, ends, total - along)

    def depth_at(self, x, y):
        off, along = self._across(x, y)
        on = np.isfinite(off) & (off < self.width * 1.25)
        out = np.zeros(len(x))
        if not on.any():
            return out
        e, s = off[on] / self.width, along[on]
        deep = 0.82 + 0.18 * T.fbm(s, np.full(len(s), 7.7), 1.7, 3, 900 + int(self.seed))
        down = T.smoothstep(0.56, 0.30, e)                       # steep sides, a floor half as wide
        ridge = np.sin(np.clip((e - 0.5) / 0.75, 0.0, 1.0) * math.pi) ** 2
        lump = 0.7 + 0.3 * T.fbm(x[on], y[on], 0.5, 2, 911 + int(self.seed))
        out[on] = self.depth * self._fade(s) * (0.32 * ridge * lump * (1.0 - down) - deep * down)
        return out

    def paint(self, X, Y, W):
        """Mud in the tracks (not on asphalt or concrete)."""
        if getattr(self, "_mud", None) is None:
            return None
        off, along = self._across(np.ravel(X), np.ravel(Y))
        w = np.where(np.isfinite(off), T.smoothstep(self.width * 1.25, self.width * 0.4, np.minimum(off, 1e6)), 0.0)
        w = (0.75 * w * self._fade(along)).reshape(np.shape(X))
        for i in self._made:
            w = w * (1.0 - W[i])
        return T._give(W, self._mud, w)

    def keep(self, X, Y, reach: float = 0.0):
        off, _s = self._across(np.ravel(X), np.ravel(Y))
        return np.where(off < self.width * 0.7, 0.0, 1.0).reshape(np.shape(X))


# --------------------------------------------------------------------------------------------- what a wheel feels

def of(t) -> list:
    """The terrain's marks."""
    return [st for st in t.stamps if isinstance(st, Mark)]


def marks(t, x, y) -> np.ndarray:
    """All marks together at the points (any shape): the deepest counts, a ridge only where nothing is deeper."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    X, Y = x.ravel(), y.ravel()
    low, high = np.zeros(X.size), np.zeros(X.size)
    for st in of(t):
        x0, y0, x1, y1 = st.bounds()
        on = np.nonzero((X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1))[0]
        if len(on):
            d = st.depth_at(X[on], Y[on])
            low[on], high[on] = np.minimum(low[on], d), np.maximum(high[on], d)
    return np.where(low < 0.0, low, high).reshape(x.shape)


MADE = ("asphalt", "concrete")


def rough(t, x, y) -> np.ndarray:
    """The ground kinds' own unevenness at the points: up to ± half their ``bump_h``, by how much of each lies there; none on
    asphalt and concrete, and none where a road's edge is near (its ribbon lies flat over the ground)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    S = t.shares_at(x, y)
    kinds = [s.kind for s in t.slots]
    made = sum(S[..., i] for i, k in enumerate(kinds) if k in MADE) if set(kinds) & set(MADE) else 0.0
    out = np.zeros(x.shape)
    for i, k in enumerate(kinds):
        kind = T.KINDS[k]
        if k in MADE or not (S[..., i] > 0.0).any():
            continue
        out += S[..., i] * 0.5 * kind.bump_h * T.fbm(x, y, kind.bump_l, 3, 700 + list(T.KINDS).index(k))
    return out * (1.0 - T.smoothstep(0.0, 0.35, made)) if np.ndim(made) else out


def height(t, x, y, uneven: bool = True) -> np.ndarray:
    """The ground a wheel feels: the terrain as drawn, its marks, its kinds' unevenness."""
    h = t.height(x, y).astype(np.float64) + marks(t, x, y)
    return h + rough(t, x, y) if uneven else h


# --------------------------------------------------------------------------------------------- drawing it

def cells_of(t, tx: int, ty: int) -> np.ndarray:
    """(TILE, TILE) bool, row = y: the squares of a tile a mark may reach."""
    out = np.zeros((T.TILE, T.TILE), bool)
    size = T.TILE * t.step
    for st in of(t):
        a = st.bounds()
        if a[0] > (tx + 1) * size or a[2] < tx * size or a[1] > (ty + 1) * size or a[3] < ty * size:
            continue
        b = st._boxes() - np.array([tx, ty, tx, ty]) * size
        i = np.floor(b / t.step).astype(np.int64)
        for x0, y0, x1, y1 in i[(b[:, 2] > 0) & (b[:, 3] > 0) & (b[:, 0] < size) & (b[:, 1] < size)]:
            out[max(y0, 0):max(y1 + 1, 0), max(x0, 0):max(x1 + 1, 0)] = True
    return out


class Corridor:
    """Where the ground's own unevenness is drawn: ``wide`` metres on both sides of the ways ((n, 2) each), fading out over the
    last half metre."""
    FADE = 0.6

    def __init__(self, ways):
        self.ways = []
        for xy, wide in ways:
            P = np.asarray(xy, float).reshape(-1, 2)
            if len(P) > 1:
                P = _resample(P, 1.0)
            if len(P) > 1:
                self.ways.append((P[:-1], np.diff(P, axis=0), float(wide)))

    def __bool__(self) -> bool:
        return bool(self.ways)

    def boxes(self) -> np.ndarray:
        got = [np.c_[np.minimum(A, A + D) - w, np.maximum(A, A + D) + w] for A, D, w in self.ways]
        return np.concatenate(got) if got else np.zeros((0, 4))

    def tiles(self, t) -> set:
        size = T.TILE * t.step
        lo, hi = np.split(np.floor(self.boxes() / size).astype(np.int64), 2, axis=1)
        out = set()
        for a, b in zip(lo.tolist(), hi.tolist()):
            out |= {(i, j) for i in range(a[0], b[0] + 1) for j in range(a[1], b[1] + 1)}
        return out & set(t.tile_ids())

    def share(self, x, y) -> np.ndarray:
        """1 under the ways, 0 away from them, at the points (n,)."""
        out = np.zeros(len(x))
        for A, D, w in self.ways:
            L2 = np.maximum((D * D).sum(1), 1e-12)
            box = np.c_[np.minimum(A, A + D) - w, np.maximum(A, A + D) + w]
            for k, near in _boxes_to_groups(x, y, box):
                dx, dy = x[k][:, None] - A[near, 0], y[k][:, None] - A[near, 1]
                u = np.clip((dx * D[near, 0] + dy * D[near, 1]) / L2[near], 0.0, 1.0)
                d = np.sqrt((dx - u * D[near, 0]) ** 2 + (dy - u * D[near, 1]) ** 2).min(1)
                out[k] = np.maximum(out[k], T.smoothstep(w, w - self.FADE, d))
        return out

    def cells(self, t, tx: int, ty: int) -> np.ndarray:
        size, out = T.TILE * t.step, np.zeros((T.TILE, T.TILE), bool)
        x0, y0 = tx * size, ty * size
        q = (np.arange(T.TILE) + 0.5) * t.step
        X, Y = np.meshgrid(x0 + q, y0 + q)
        half = 0.75 * t.step
        for A, D, w in self.ways:
            box = np.c_[np.minimum(A, A + D) - w, np.maximum(A, A + D) + w]
            near = (box[:, 0] <= x0 + size) & (box[:, 2] >= x0) & (box[:, 1] <= y0 + size) & (box[:, 3] >= y0)
            if near.any():
                one = Corridor.__new__(Corridor)
                one.ways = [(A[near], D[near], w + half)]
                out |= one.share(X.ravel(), Y.ravel()).reshape(X.shape) > 0.0
        return out


def _resample(P, gap: float) -> np.ndarray:
    d = np.r_[0.0, np.cumsum(np.sqrt((np.diff(P, axis=0) ** 2).sum(1)))]
    keep = np.r_[True, np.diff(d) > 1e-9]
    s = np.linspace(0.0, d[-1], max(int(math.ceil(d[-1] / gap)), 1) + 1)
    return np.stack([np.interp(s, d[keep], P[keep, a]) for a in (0, 1)], -1)


@dataclass
class Patch:
    cells: np.ndarray                           # (TILE, TILE) bool: the squares it draws
    co: np.ndarray                              # (n, 3) from the tile's corner
    faces: np.ndarray                           # (m, 4)
    normal: np.ndarray                          # (n, 3)
    at: np.ndarray                              # (n, 2) in the tile's points: column, row
    dark: np.ndarray                            # (n,) 0 … 1: how deep in a hole or a rut
    square: np.ndarray                          # (m,) the tile's square each face lies in (row * TILE + column)
    mid: np.ndarray                             # (m,) bool: one face per square, its middle
    cell: float


def _halved(t, tx: int, ty: int, corridor) -> bool:
    """Is this tile laid out in squares of half a ``CELL``: it has marks, and not too many squares."""
    if (tx, ty) not in t.tile_ids():
        return False
    want = cells_of(t, tx, ty)
    if not want.any():
        return False
    if corridor:
        want = want | corridor.cells(t, tx, ty)
    n = max(int(round(t.step / CELL)), 1)
    return bool(want.sum() * 4 * n * n <= MOST)


def patch(t, tx: int, ty: int, corridor: Corridor | None = None, hidden=None) -> Patch | None:
    """The fine ground of a tile, or None: its squares with a mark in them or under the ``corridor``, but not the ``hidden``
    ones (under a ribbon)."""
    want = cells_of(t, tx, ty)
    some = _halved(t, tx, ty, corridor)
    under = corridor.cells(t, tx, ty) if corridor else np.zeros_like(want)
    want |= under
    if hidden is not None:
        want &= ~hidden
    if not want.any():
        return None
    n = max(int(round(t.step / CELL)), 1)
    if some:
        n *= 2
    x0, y0 = tx * T.TILE * t.step, ty * T.TILE * t.step
    q = t.step / n

    def lay(cells):
        cy, cx = np.nonzero(cells)
        j, i = np.mgrid[0:n, 0:n]
        J, I = (cy[:, None] * n + j.ravel()).ravel(), (cx[:, None] * n + i.ravel()).ravel()
        N = T.TILE * n + 1
        F = np.stack([J * N + I, J * N + I + 1, (J + 1) * N + I + 1, (J + 1) * N + I], -1)
        ids, F = np.unique(F, return_inverse=True)
        return cy, cx, ids // N, ids % N, F.reshape(-1, 4)

    cy, cx, J, I, F = lay(want)
    X, Y = x0 + I * q, y0 + J * q

    def deep(X, Y):
        m = marks(t, X, Y)
        r = np.zeros(len(X))
        if under.any():
            s = corridor.share(X, Y)
            on = s > 0.0
            r[on] = s[on] * rough(t, X[on], Y[on])
        return m, m + r
    m, d = deep(X, Y)
    if some:                                                     # a tile beside it that is cut half as fine: no gap there
        for A, B, dx, dy, end, beside in ((I, J, 0.0, q, 0, (-1, 0)), (I, J, 0.0, q, T.TILE * n, (1, 0)),
                                          (J, I, q, 0.0, 0, (0, -1)), (J, I, q, 0.0, T.TILE * n, (0, 1))):
            on = np.nonzero((A == end) & (B % 2 == 1))[0]
            if len(on) and _halved(t, tx + beside[0], ty + beside[1], corridor):
                continue
            if len(on):
                d[on] = 0.5 * (deep(X[on] - dx, Y[on] - dy)[1] + deep(X[on] + dx, Y[on] + dy)[1])
    keep = (np.abs(d)[F].max(1) > FLAT).reshape(len(cy), -1).any(1)          # squares where nothing is
    if not keep.any():
        return None
    if not keep.all():
        want = np.zeros_like(want)
        want[cy[keep], cx[keep]] = True
        N = T.TILE * n + 1
        code = J * N + I
        cy, cx, J, I, F = lay(want)
        at = np.searchsorted(code, J * N + I)
        d, m = d[at], m[at]
        X, Y = x0 + I * q, y0 + J * q
    z = t.height(X, Y).astype(np.float64)
    normal = _normals(t, tx, ty, J / n, I / n, d, F, q)
    k = n * n
    mid = np.zeros(len(F), bool)
    mid[np.arange(len(cy)) * k + (n // 2) * n + n // 2] = True
    return Patch(want, np.stack([X - x0, Y - y0, z + d], -1), F, normal, np.stack([I / n, J / n], -1),
                 np.clip(-m / 0.08, 0.0, 1.0), np.repeat(cy * T.TILE + cx, k), mid, q)


def _normals(t, tx, ty, row, col, d, F, q) -> np.ndarray:
    """The terrain's own normals between its points, leant by the slope of what is added: no seam at a patch's border."""
    Nm = t.normals(t.tile_window(tx, ty)).astype(np.float64)
    g = between(-Nm[..., :2] / Nm[..., 2:], row, col)
    a, b, c, e = d[F].T
    gx, gy = (b - a + c - e) / (2 * q), (e - a + c - b) / (2 * q)
    much = np.bincount(F.ravel(), minlength=len(d))
    sx = np.bincount(F.ravel(), np.repeat(gx, 4), len(d)) / much
    sy = np.bincount(F.ravel(), np.repeat(gy, 4), len(d)) / much
    out = np.stack([-g[:, 0] - sx, -g[:, 1] - sy, np.ones(len(d))], -1)
    return out / np.sqrt((out * out).sum(1, keepdims=True))


def between(A, row, col) -> np.ndarray:
    """Values of a tile's points (rows, columns, …) at places between them."""
    j = np.minimum(np.floor(row).astype(np.int64), A.shape[0] - 2)
    i = np.minimum(np.floor(col).astype(np.int64), A.shape[1] - 2)
    v, u = (row - j)[:, None], (col - i)[:, None]
    return (A[j, i] * (1 - u) + A[j, i + 1] * u) * (1 - v) + (A[j + 1, i] * (1 - u) + A[j + 1, i + 1] * u) * v


# --------------------------------------------------------------------------------------------- a road's ribbon

def refine(m: dict, t, cell: float = 0.06, most: int = 40) -> dict:
    """A ribbon's mesh (``roads.mesh`` / ``road_junctions.mesh``) with the marks in it: the faces a mark reaches cut fine and
    laid as deep as it is; the others stay as they are. ``deep`` (per point, 0 … 1) comes with it. The same dict when no mark
    reaches it."""
    st = of(t)
    V, F = np.asarray(m["co"], float), np.asarray(m["faces"], np.int64).reshape(-1, 4)
    tris = np.asarray(m["tris"], np.int64).reshape(-1, 3) if m.get("tris") is not None else np.zeros((0, 3), np.int64)
    if not st or not len(V):
        return m
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    box = np.concatenate([s._boxes() for s in st])
    box = box[(box[:, 0] <= hi[0]) & (box[:, 2] >= lo[0]) & (box[:, 1] <= hi[1]) & (box[:, 3] >= lo[1])]
    if not len(box):
        return m

    def met(f):
        out = np.zeros(len(f), bool)
        if len(f):
            a, b = V[f][..., :2].min(1), V[f][..., :2].max(1)
            for s in range(0, len(box), 256):
                q = box[s:s + 256]
                out |= ((a[:, None] <= q[None, :, 2:]) & (b[:, None] >= q[None, :, :2])).all(-1).any(1)
        return out
    hitq, hitt = met(F), met(tris)
    if not (hitq.any() or hitt.any()):
        return m
    # every edge is cut in as many pieces from both its sides: opposite edges of a face belong together
    parent: dict = {}

    def root(e):
        parent.setdefault(e, e)
        while parent[e] != e:
            parent[e] = parent[parent[e]]
            e = parent[e]
        return e

    def edge(a, b):
        return (a, b) if a < b else (b, a)
    Q, R = F[hitq].tolist(), tris[hitt].tolist()
    for a, b, c, d in Q:
        for p, q in ((edge(a, b), edge(d, c)), (edge(b, c), edge(a, d))):
            parent[root(p)] = root(q)
    for a, b, c in R:
        parent[root(edge(a, b))] = root(edge(b, c))
        parent[root(edge(b, c))] = root(edge(c, a))
    count: dict = {}
    for e in list(parent):
        d = V[e[0], :2] - V[e[1], :2]
        r = root(e)
        count[r] = max(count.get(r, 1), min(int(math.ceil(math.sqrt(float(d @ d)) / cell)), most))
    keys = [k for k in ("uv", "mark", "wear", "colour") if m.get(k) is not None]
    rows = [np.asarray(m[k], float).reshape(len(V), -1) for k in keys]
    A = np.concatenate([V, *rows], 1)
    new_v, new_f, new_m, new_t, new_tm = [A], [F[~hitq]], [np.asarray(m["mat"])[~hitq]], [], []
    at = len(A)
    grids: dict = {}
    for f, mat in zip(Q, np.asarray(m["mat"])[hitq].tolist()):
        a, b, c, d = f
        nu, nv = count[root(edge(a, b))], count[root(edge(b, c))]
        if (nu, nv) not in grids:
            v, u = (g.ravel()[:, None] for g in np.meshgrid(np.linspace(0, 1, nv + 1), np.linspace(0, 1, nu + 1), indexing="ij"))
            j, i = (g.ravel() for g in np.mgrid[0:nv, 0:nu])
            k = j * (nu + 1) + i
            grids[nu, nv] = (u, v, np.stack([k, k + 1, k + nu + 2, k + nu + 1], -1))
        u, v, g = grids[nu, nv]
        new_v.append((A[a] * (1 - u) + A[b] * u) * (1 - v) + (A[d] * (1 - u) + A[c] * u) * v)
        new_f.append(g + at)
        new_m.append(np.full(len(g), mat))
        at += len(new_v[-1])
    fans: dict = {}
    for f, mat in zip(R, (np.asarray(m["tri_mat"])[hitt].tolist() if len(R) else ())):
        a, b, c = f
        n = count[root(edge(a, b))]
        if n not in fans:
            ij = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]
            num = {p: k for k, p in enumerate(ij)}
            g = [(num[i, j], num[i + 1, j], num[i, j + 1]) for i, j in ij if i + j < n]
            g += [(num[i + 1, j], num[i + 1, j + 1], num[i, j + 1]) for i, j in ij if i + j < n - 1]
            w = np.array(ij, float) / n
            fans[n] = (w[:, :1], w[:, 1:], np.array(g, np.int64))
        u, v, g = fans[n]
        new_v.append(A[a] * (1 - u - v) + A[b] * u + A[c] * v)
        new_t.append(g + at)
        new_tm.append(np.full(len(g), mat))
        at += len(new_v[-1])
    A = np.concatenate(new_v)
    d = np.zeros(len(A))
    d[len(V):] = marks(t, A[len(V):, 0], A[len(V):, 1])
    A[:, 2] += d
    # (points of two faces at one place become one: a hole is shaded in one piece)
    part = A[len(V):]
    _u, first, back = np.unique(np.round(part[:, :3] * 1e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    to = np.r_[np.arange(len(V)), len(V) + back]
    A = np.concatenate([A[:len(V)], part[first]])
    deep = np.r_[d[:len(V)], d[len(V):][first]]
    out = dict(m, co=A[:, :3], faces=to[np.concatenate(new_f)], mat=np.concatenate(new_m).astype(np.int64),
               deep=np.clip(-deep / 0.03, 0.0, 1.0))
    c = 3
    for k, r in zip(keys, rows):
        a = A[:, c:c + r.shape[1]]
        out[k] = a if np.ndim(m[k]) > 1 else a[:, 0]
        c += r.shape[1]
    if len(tris):
        out["tris"] = to[np.concatenate([tris[~hitt], *new_t])]
        out["tri_mat"] = np.concatenate([np.asarray(m["tri_mat"])[~hitt], *new_tm]).astype(np.int64)
    return out


# --------------------------------------------------------------------------------------------- the strokes

def holes_along(points, reach: float, size: float, depth: float, seed: int = 1, amount: float = 0.5) -> tuple:
    """Potholes scattered along a stroke: a brush of radius ``reach``, holes ``size`` metres wide (some smaller), ``depth``
    deep (the smaller ones less), ``amount`` 0 … 1 = how close together."""
    rng = np.random.default_rng(int(seed))
    P = np.asarray(points, float).reshape(-1, 2)
    if len(P) > 1:
        P = _resample(P, 0.25)
    r0 = min(max(size / 2, HOLE_R[0]), HOLE_R[1])
    reach = max(float(reach), 0.0)
    length = 0.25 * (len(P) - 1)
    area = math.pi * reach * reach + 2 * reach * length
    want = max(int(round(area * (0.05 + 0.5 * amount) / (math.pi * r0 * r0 * 2.2))), 1)
    out: list = []
    for tries in range(want * 12):
        if len(out) >= want:
            break
        p = P[int(rng.integers(len(P)))]
        a, d = rng.random() * 2 * math.pi, max(reach - r0, 0.0) * math.sqrt(rng.random())
        k = 1.0 if not out else 0.35 + 0.65 * rng.random()       # (the first one is as big and deep as it says)
        x, y, r = p[0] + d * math.cos(a), p[1] + d * math.sin(a), max(r0 * k, HOLE_R[0])
        if not out:
            x, y = P[len(P) // 2]
        if all((x - q[0]) ** 2 + (y - q[1]) ** 2 > (1.25 * (r + q[2])) ** 2 for q in out):
            deep = min(max(depth * (0.45 + 0.55 * k), DEPTH[0]), DEPTH[1])
            out.append(tuple(round(float(v), 4) for v in (x, y, r, deep, rng.random() * 6.283)))
    return tuple(out)


def free_id(t, word: str) -> str:
    used = {s.id for s in t.stamps}
    k = 1
    while f"{word} {k}" in used:
        k += 1
    return f"{word} {k}"


def fill(t, points, reach: float) -> int:
    """The marks under a stroke away again: whole potholes whose middle it passes, the ruts' pieces it covers. Returns how many
    holes and ruts it touched."""
    P = np.asarray(points, float).reshape(-1, 2)
    if len(P) > 1:
        P = _resample(P, 0.2)

    def under(q, more=0.0):
        q = np.asarray(q, float).reshape(-1, 2)
        near = np.full(len(q), np.inf)
        for s in range(0, len(P), 512):
            near = np.minimum(near, ((q[:, None] - P[None, s:s + 512]) ** 2).sum(-1).min(1))
        return np.sqrt(near) <= reach + more
    n = 0
    for st in of(t):
        if isinstance(st, Potholes):
            gone = under([h[:2] for h in st.holes])
            if not gone.any():
                continue
            n += int(gone.sum())
            left = tuple(h for h, g in zip(st.holes, gone) if not g)
            if left:
                t.move_stamp(st.id, holes=left)
            else:
                t.remove_stamp(st.id)
        else:
            L = st.line()
            gone = under(L, st.gauge / 2)
            if not gone.any():
                continue
            n += 1
            runs = np.split(np.arange(len(L)), np.nonzero(np.diff(gone.astype(int)))[0] + 1)
            runs = [r for r in runs if not gone[r[0]] and len(r) > 3]
            keep = {k: getattr(st, k) for k in ("gauge", "width", "depth", "seed")}
            if not runs:
                t.remove_stamp(st.id)
                continue
            t.move_stamp(st.id, points=tuple(map(tuple, L[runs[0]].round(3).tolist())))
            for r in runs[1:]:
                t.add_stamp(Ruts(id=free_id(t, "Ruts"), points=tuple(map(tuple, L[r].round(3).tolist())), **keep))
    return n
