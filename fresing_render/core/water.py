"""Water on the terrain (task 0631, PREP PROTOTYPE – branch ``prep/0631-water``, never merged): ponds, lakes, rivers
on 0627's terrain, and the sea's shore band for the Sea lane (0597 E1–E3). No Blender.

**Stamps** (``core/terrain.py`` ``@stamp_kind`` – saved in the terrain's store as settings only):

- ``Pond`` ("pond"): a dug hollow inside a drawn outline (a closed polygon), its water at ``level``; the bed falls at
  1 : ``bank`` from the outline to ``depth`` below the level; a low ``berm`` round it lifts any ground below
  level + ``freeboard`` so the pond always holds its water.
- ``Lake`` ("lake"): no digging – a ``level`` that floods the hollow round ``seed`` (0311 / 0571's flood fill).
- ``River`` ("river"): a path; ``levels`` = the water's surface at each path point (filled from the ground by
  ``fit_river`` when drawn, never moved by a later brush); the bed is carved under it (parabola across ``width``,
  banks at 1 : ``bank``), never raised.

**Derived** (never saved – worked out from the drawn heights): ``sync(t)`` -> ``Water`` = per body its wet mask, its
surface height per grid point, its depth; ``keep`` of the stamps reads the result (0628: no plants in water and a
bank round it). ``surface_mesh`` = a body's water mesh; ``bank_height`` = the terrain tiles' attribute for the wet
band; ``spec_of`` = a lake's / river's own ``core/sea.Spec`` (one sea: the same rows, the same shader); ``shore`` =
the sea's shore band for the Sea lane (0597's ``INTERFACE-0571.md``).

Units: metres, seconds; x / y on the floor, z up (the terrain's frame = the sea's world frame).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import sea as S
from . import terrain as T

FREEBOARD = 0.15        # m: a pond's berm / a river's levee stands this much above its water
LEVEE = 2.0             # m: a river's low bank where the ground beside it is lower than its water
BANK_REACH = 1.0        # m: no plants this far round open water (0628's ``keep``)
WET_REACH = 3.0         # m: the wet band is looked for this far from a body's water (sideways)
STILL_BAND = 0.12       # m: the wet band above still water (calm: a narrow film)
LEVEL_TOL = 1e-4        # m
MANNING_N = 0.035       # a natural river bed with some stones and weeds (Chow 1959, table 5-6)
FRESH = ((0.010, 0.032, 0.026), (0.040, 0.070, 0.045))     # fresh water's deep / lit colours (sea_types' form)


class WaterError(T.TerrainError):
    """A setting of a water body that cannot be, in plain words."""


# ------------------------------------------------------------------------------------------------- geometry helpers

def _poly(points, what: str) -> np.ndarray:
    try:
        p = np.asarray(points, float).reshape(-1, 2)
    except (TypeError, ValueError):
        raise WaterError(f"{what} needs points of x and y") from None
    if not np.isfinite(p).all():
        raise WaterError(f"{what} needs points that are numbers")
    return p


def _seg_dist(X, Y, P, closed: bool):
    """Distance of points X, Y to the polyline P (n x 2), and for an open one the arc length ``s`` of the nearest
    point and the signed side ``n`` (left +). Vectorised over the points, a loop over the segments."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    segs = list(zip(P[:-1], P[1:])) + ([(P[-1], P[0])] if closed else [])
    best = np.full(X.shape, np.inf)
    s_best = np.zeros(X.shape)
    n_best = np.zeros(X.shape)
    s0 = 0.0
    for a, b in segs:
        d = b - a
        L2 = float(d @ d)
        L = math.sqrt(L2) if L2 > 0 else 0.0
        if L == 0.0:
            continue
        u = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L2, 0.0, 1.0)
        qx, qy = a[0] + u * d[0] - X, a[1] + u * d[1] - Y
        dist = np.sqrt(qx * qx + qy * qy)
        side = (d[0] * (Y - a[1]) - d[1] * (X - a[0])) / L
        take = dist < best
        best = np.where(take, dist, best)
        s_best = np.where(take, s0 + u * L, s_best)
        n_best = np.where(take, side, n_best)
        s0 += L
    return best, s_best, n_best


def _inside(X, Y, P):
    """Even-odd point in polygon (vectorised over points)."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    inside = np.zeros(X.shape, bool)
    n = len(P)
    for i in range(n):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]
        cond = (y0 > Y) != (y1 > Y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = x0 + (Y - y0) * (x1 - x0) / (y1 - y0)
        inside ^= cond & (X < xc)
    return inside


def _box(P, r):
    return (float(P[:, 0].min() - r), float(P[:, 1].min() - r), float(P[:, 0].max() + r), float(P[:, 1].max() + r))


# ---------------------------------------------------------------------------------------------------------- stamps

class _Body(T.Stamp):
    """What the three kinds share: the derived cache ``sync`` fills (wet mask on the grid, for ``keep``)."""
    order = 80                       # after roads (30) and bumps (40), before the pad (90): the machine stays level

    def _cache(self, keep_grid, origin, step):
        self._keep = (keep_grid, origin, step)

    def keep(self, X, Y):
        c = getattr(self, "_keep", None)
        if c is None:
            return None
        g, (ox, oy), step = c
        ny, nx = g.shape
        fx = np.clip((np.asarray(X, float) - ox) / step, 0, nx - 1)
        fy = np.clip((np.asarray(Y, float) - oy) / step, 0, ny - 1)
        i, j = np.rint(fx).astype(int), np.rint(fy).astype(int)
        return g[j, i]


@T.stamp_kind("pond")
@dataclass
class Pond(_Body):
    outline: tuple = ((-5.0, -4.0), (5.0, -4.0), (6.0, 3.0), (-4.0, 5.0))
    level: float = -0.4              # m: the water's surface (world z)
    depth: float = 1.2               # m: the deepest water
    bank: float = 3.0                # the bank's slope 1 : bank (horizontal per vertical)
    berm: float = 2.0                # m round the outline where low ground is lifted to level + FREEBOARD
    id: str = "pond 1"

    def check(self):
        P = _poly(self.outline, "A pond's outline")
        if len(P) < 3:
            raise WaterError("A pond's outline needs at least 3 points")
        self.outline = tuple(tuple(float(v) for v in p) for p in P)
        T._number(self.level, "A pond's water level")
        if T._number(self.depth, "A pond's depth") <= 0:
            raise WaterError("A pond needs a depth above 0")
        if T._number(self.bank, "A pond's bank") <= 0:
            raise WaterError("A pond's bank needs a slope above 0")
        if T._number(self.berm, "A pond's berm") < 0:
            raise WaterError("A pond's berm cannot be below 0")

    def bounds(self):
        return _box(np.asarray(self.outline, float), 2.0 * self.berm + 0.5)

    def bed(self, X, Y):
        """(bed height inside, distance to the outline, inside?) at points X, Y."""
        P = np.asarray(self.outline, float)
        d, _s, _n = _seg_dist(X, Y, P, closed=True)
        ins = _inside(X, Y, P)
        bed = self.level - np.minimum(self.depth, d / self.bank)
        return bed, d, ins

    def shape(self, X, Y, H):
        bed, d, ins = self.bed(X, Y)
        out = np.where(ins, np.minimum(H, bed), H)
        if self.berm > 0:                            # outside: never lower than the berm near the outline
            top = self.level + FREEBOARD * T.smoothstep(0.0, min(1.0, self.berm), d)   # rises from the waterline
            k = T.smoothstep(2.0 * self.berm, self.berm, d)      # full on the berm, back to the ground beyond
            out = np.where(ins, out, out + k * np.maximum(top - out, 0.0))
        return out

    def wet(self, X, Y, h):
        return _inside(X, Y, np.asarray(self.outline, float)) & (h < self.level - LEVEL_TOL)

    def surface(self, X, Y):
        return np.full(np.shape(X), float(self.level))


@T.stamp_kind("lake")
@dataclass
class Lake(_Body):
    seed: tuple = (0.0, 0.0)
    level: float = -0.5
    id: str = "lake 1"

    def check(self):
        if len(tuple(self.seed)) != 2:
            raise WaterError("A lake needs the point it fills round: x and y")
        self.seed = tuple(T._number(v, "A lake's point") for v in self.seed)
        T._number(self.level, "A lake's water level")

    def bounds(self):
        b = getattr(self, "_bbox", None)
        if b is not None:
            return b
        x, y = self.seed
        return (x - 1.0, y - 1.0, x + 1.0, y + 1.0)

    def surface(self, X, Y):
        return np.full(np.shape(X), float(self.level))


@T.stamp_kind("river")
@dataclass
class River(_Body):
    points: tuple = ((-40.0, 0.0), (40.0, 0.0))     # downstream: from the first point to the last
    levels: tuple = (-0.3, -0.5)                    # m: the water's surface at each point (never rising downstream)
    width: float = 6.0                              # m: the water's width at the surface
    depth: float = 1.0                              # m: in the middle
    bank: float = 2.0
    id: str = "river 1"

    def check(self):
        P = _poly(self.points, "A river")
        if len(P) < 2:
            raise WaterError("A river needs at least 2 points")
        self.points = tuple(tuple(float(v) for v in p) for p in P)
        lv = tuple(T._number(v, "A river's water level") for v in self.levels)
        if len(lv) != len(P):
            raise WaterError("A river needs a water level at each of its points")
        if any(b > a + LEVEL_TOL for a, b in zip(lv, lv[1:])):
            raise WaterError("A river cannot flow uphill: its water level must fall (or stay) downstream")
        self.levels = lv
        if T._number(self.width, "A river's width") <= 0 or T._number(self.depth, "A river's depth") <= 0:
            raise WaterError("A river needs a width and a depth above 0")
        if T._number(self.bank, "A river's bank") <= 0:
            raise WaterError("A river's bank needs a slope above 0")

    def _reach(self):
        return self.width / 2 + max(self.bank * (self.depth + 3.0), 2.0 * LEVEE) + 0.5

    def bounds(self):
        return _box(np.asarray(self.points, float), self._reach())

    def _sn(self, X, Y):
        P = np.asarray(self.points, float)
        d, s, n = _seg_dist(X, Y, P, closed=False)
        L = np.concatenate([[0.0], np.cumsum(np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1)))])
        z = np.interp(s, L, np.asarray(self.levels, float))
        return d, s, n, z, L

    def shape(self, X, Y, H):
        """Carve the bed under the water (a parabola across ``width``, banks at 1 : ``bank``) and, where the ground
        beside it lies lower than the water + ``FREEBOARD``, lift a low bank (a levee, ``LEVEE`` m wide) – so the
        water never stands above dry ground."""
        d, _s, _n, z, _L = self._sn(X, Y)
        hw = self.width / 2
        c = np.clip(d / hw, 0.0, 1.0)
        bankline = z + np.maximum(d - hw, 0.0) / self.bank
        bed = np.where(d < hw, z - self.depth * (1.0 - c * c), bankline)
        out = np.minimum(H, bed)
        k = T.smoothstep(hw + 2.0 * LEVEE, hw + LEVEE, d) * (d >= hw)
        lift = np.minimum(bankline, z + FREEBOARD)
        return out + k * np.maximum(lift - out, 0.0)

    def wet(self, X, Y, h):
        d, _s, _n, z, _L = self._sn(X, Y)
        return (d < self.width / 2 + self.bank * 0.5) & (h < z - LEVEL_TOL)

    def surface(self, X, Y):
        return self._sn(X, Y)[3]

    def flow(self, X, Y):
        """(s along the river from its first point, n across, left +) – the water shader's coordinates."""
        _d, s, n, _z, _L = self._sn(X, Y)
        return s, n

    def speed(self) -> float:
        """Mean flow speed (m/s) by Manning: v = R^(2/3) S^(1/2) / n, R ~ the hydraulic radius of the parabola, S the
        water surface's mean slope; between 0.05 and 3 m/s (a pond-like river still moves a little)."""
        P = np.asarray(self.points, float)
        L = float(np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1)).sum()) or 1.0
        slope = max((self.levels[0] - self.levels[-1]) / L, 0.0)
        area = 2.0 / 3.0 * self.width * self.depth
        wet_perim = self.width + 8.0 * self.depth ** 2 / (3.0 * self.width)
        R = area / wet_perim
        return float(min(max(R ** (2 / 3) * math.sqrt(slope) / MANNING_N, 0.05), 3.0))


def fit_river(t: T.Terrain, points, width=6.0, depth=1.0, bank=2.0, below=0.4, rid="river 1") -> River:
    """A river along ``points`` whose water lies ``below`` m under the ground along its path (smoothed over ~5
    widths), never rising downstream – what "Draw a river" makes; the levels are its settings from then on."""
    P = _poly(points, "A river")
    L = np.concatenate([[0.0], np.cumsum(np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1)))])
    s = np.linspace(0.0, L[-1], max(int(L[-1] / max(t.step, 0.25)) + 1, 2))
    xs, ys = np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])
    g = t.height(xs, ys).astype(np.float64)
    k = max(int(5 * width / max(s[1] - s[0], 1e-6)), 1)
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    gs = np.convolve(np.pad(g, k, mode="edge"), ker, mode="valid") - below
    surf = _falling_fit(gs)          # the closest profile that never rises downstream (it digs and banks evenly)
    lv = np.interp(L, s, surf)
    lv = np.minimum.accumulate(lv)
    return River(points=tuple(map(tuple, P.tolist())), levels=tuple(float(v) for v in lv), width=float(width),
                 depth=float(depth), bank=float(bank), id=rid)


def _falling_fit(y: np.ndarray) -> np.ndarray:
    """Least-squares fit of y by a profile that never rises (pool adjacent violators, Barlow et al. 1972)."""
    vals, wts, lens = [], [], []
    for v in np.asarray(y, float):
        vals.append(v); wts.append(1.0); lens.append(1)
        while len(vals) > 1 and vals[-1] > vals[-2]:
            v2, w2, n2 = vals.pop(), wts.pop(), lens.pop()
            vals[-1] = (vals[-1] * wts[-1] + v2 * w2) / (wts[-1] + w2)
            wts[-1] += w2
            lens[-1] += n2
    return np.repeat(vals, lens)


# ------------------------------------------------------------------------------------------------- the flood fill

def flood(mask: np.ndarray, seeds: np.ndarray) -> np.ndarray:
    """The cells of ``mask`` 4-connected to any True cell of ``seeds``. Each round fills whole runs of a row, then
    whole runs of a column, that hold a filled cell (``np.maximum.reduceat`` over the runs) – the number of rounds is
    the number of turns of the path, not its length in cells (0571's shift-by-one took one round per cell)."""
    out = seeds & mask
    if not out.any():
        return out

    def runs(m, o):                  # along axis 1: a run of m that holds a cell of o is filled whole
        ny, nx = m.shape
        flat_m = m.ravel()
        flat_o = o.ravel()
        start = flat_m.copy()
        start[1:] &= ~flat_m[:-1]
        start[::nx] = flat_m[::nx]                       # a row starts a run
        idx = np.flatnonzero(start)
        if not len(idx):
            return o
        lab = np.cumsum(start) * flat_m                  # run number (1 …) per cell, 0 outside m
        hit = np.zeros(len(idx) + 1, bool)
        hit[lab[flat_o & flat_m]] = True
        hit[0] = False
        return hit[lab].reshape(m.shape)

    while True:
        a = runs(mask, out)
        b = runs(mask.T.copy(), a.T.copy()).T
        if (b == out).all():
            return b
        out = b


# ------------------------------------------------------------------------------------------------------ derived

@dataclass
class Body:
    """One water body as drawn (derived): its stamp's id and kind, the grid window it covers, its wet mask there and
    its surface height at each point of the window."""
    id: str
    kind: str
    win: tuple
    wet: np.ndarray
    surface: np.ndarray
    warnings: list = field(default_factory=list)


@dataclass
class Water:
    bodies: list
    version: int
    step: float


def _bodies(t: T.Terrain):
    return [st for st in t.stamps if isinstance(st, _Body)]


def sync(t: T.Terrain, cache: dict | None = None) -> Water:
    """Every water body of ``t`` worked out from the heights as drawn; each stamp's ``keep`` cache is filled (no
    plants in the water and ``BANK_REACH`` round it). Cheap to call again: nothing is worked out while ``t.version``
    is the one of the last call (``cache`` = a dict the caller keeps)."""
    if cache is not None and cache.get("version") == t.version and cache.get("water") is not None:
        return cache["water"]
    out = []
    ny, nx = t.shape
    ox, oy = t.origin
    for st in _bodies(t):
        warn = []
        if isinstance(st, Lake):
            win = t._all()
            X, Y = t.grid(win)
            h = t.h
            low = h < st.level - LEVEL_TOL
            i = int(round((st.seed[0] - ox) / t.step))
            j = int(round((st.seed[1] - oy) / t.step))
            seeds = np.zeros_like(low)
            if 0 <= i < nx and 0 <= j < ny:
                seeds[j, i] = True
            else:
                warn.append(f"{st.id}: its point lies outside the ground")
            wet = flood(low, seeds)
            if not wet.any() and not warn:
                warn.append(f"{st.id}: the ground at its point is above its water level – nothing to fill")
            if wet[0].any() or wet[-1].any() or wet[:, 0].any() or wet[:, -1].any():
                warn.append(f"{st.id}: the water runs off the edge of the ground – lower its level or raise the edge")
            surf = np.full(h.shape, float(st.level))
        else:
            win = t.window(*st.bounds(), pad=1)
            if win is None:
                continue
            X, Y = t.grid(win)
            h = t.h[win]
            wet = st.wet(X, Y, h)
            surf = st.surface(X, Y)
        if wet.any():                                         # trim the window to the wet cells + 2 points
            rr = np.flatnonzero(wet.any(1))
            cc = np.flatnonzero(wet.any(0))
            r0, r1 = max(rr[0] - 2, 0), min(rr[-1] + 3, wet.shape[0])
            c0, c1 = max(cc[0] - 2, 0), min(cc[-1] + 3, wet.shape[1])
            gr0, gc0 = win[0].start, win[1].start
            win = (slice(gr0 + r0, gr0 + r1), slice(gc0 + c0, gc0 + c1))
            wet = wet[r0:r1, c0:c1]
            surf = surf[r0:r1, c0:c1]
        b = Body(st.id, st.KIND, win, wet, surf.astype(np.float64), warn)
        out.append(b)
        # keep: no plants on the wet cells and BANK_REACH round them
        k = max(int(math.ceil(BANK_REACH / t.step)), 1)
        grown = _grow(wet, k)
        keep = np.ones((ny, nx), np.float32)
        keep[win] = np.where(grown, 0.0, 1.0)
        st._cache(keep, (ox, oy), t.step)
        if isinstance(st, Lake) and wet.any():
            x0, y0, x1, y1 = t.win_rect(win)
            st._bbox = (x0 - BANK_REACH, y0 - BANK_REACH, x1 + BANK_REACH, y1 + BANK_REACH)
    w = Water(out, t.version, t.step)
    if cache is not None:
        cache["version"], cache["water"] = t.version, w
    return w


def _grow(m: np.ndarray, k: int) -> np.ndarray:
    out = m.copy()
    for _ in range(k):
        g = out.copy()
        g[1:] |= out[:-1]
        g[:-1] |= out[1:]
        g[:, 1:] |= out[:, :-1]
        g[:, :-1] |= out[:, 1:]
        out = g
    return out


def surface_mesh(t: T.Terrain, b: Body):
    """A body's water mesh: (points n x 3, quads m x 4, attributes) – the grid's points of every cell that touches a
    wet point, at the water's surface (the shoreline is where it goes under the terrain: one cell past the last wet
    point, hidden by the ground). Attributes per point: ``fr_depth`` (m, surface − ground, ≥ 0) for the colour and
    the see-through; a river also ``fr_flow`` (s, n) for the shader's coordinates."""
    rows, cols = b.win
    X, Y = t.grid(b.win)
    h = t.h[b.win].astype(np.float64)
    cell = b.wet[:-1, :-1] | b.wet[1:, :-1] | b.wet[:-1, 1:] | b.wet[1:, 1:]
    used = np.zeros(b.wet.shape, bool)
    used[:-1, :-1] |= cell
    used[1:, :-1] |= cell
    used[:-1, 1:] |= cell
    used[1:, 1:] |= cell
    idx = -np.ones(b.wet.shape, np.int64)
    idx[used] = np.arange(int(used.sum()))
    j, i = np.nonzero(cell)
    quads = np.stack([idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]], 1)
    V = np.stack([X[used], Y[used], b.surface[used]], 1)
    attrs = {"fr_depth": np.clip(b.surface[used] - h[used], 0.0, None).astype(np.float32)}
    return V.astype(np.float32), quads.astype(np.int32), attrs


def bank_height(t: T.Terrain, water: Water, sea_level: float | None = None, reach: float = WET_REACH) -> np.ndarray:
    """Per grid point: the height above the nearest water's surface (m; negative = under water by that much) – the
    terrain tiles' attribute ``fr_wb`` the ground's wet band reads. Far from any water (more than ``reach`` sideways)
    it is ``FAR``. With the sea (``sea_level``): its still level counts everywhere (the sea covers the whole plane)."""
    FAR = 99.0
    out = np.full(t.shape, FAR, np.float32)
    if sea_level is not None:
        out = np.minimum(out, (t.h - sea_level).astype(np.float32))
    k = max(int(math.ceil(reach / t.step)), 1)
    ny, nx = t.shape
    for b in water.bodies:
        if not b.wet.any():
            continue
        rows, cols = b.win                                # widen the body's window by the reach
        win = (slice(max(rows.start - k, 0), min(rows.stop + k, ny)), slice(max(cols.start - k, 0), min(cols.stop + k, nx)))
        wet = np.zeros((win[0].stop - win[0].start, win[1].stop - win[1].start), bool)
        surf = np.zeros(wet.shape)
        r0, c0 = rows.start - win[0].start, cols.start - win[1].start
        wet[r0:r0 + b.wet.shape[0], c0:c0 + b.wet.shape[1]] = b.wet
        surf[r0:r0 + b.wet.shape[0], c0:c0 + b.wet.shape[1]] = b.surface
        s = np.where(wet, surf, -np.inf)                  # carry the surface sideways k points (max-dilation)
        for _ in range(k):
            g = s.copy()
            g[1:] = np.maximum(g[1:], s[:-1])
            g[:-1] = np.maximum(g[:-1], s[1:])
            g[:, 1:] = np.maximum(g[:, 1:], s[:, :-1])
            g[:, :-1] = np.maximum(g[:, :-1], s[:, 1:])
            s = g
        near = np.isfinite(s)
        hb = (t.h[win] - np.where(near, s, 0.0)).astype(np.float32)
        cur = out[win]
        out[win] = np.where(near & (np.abs(hb) < np.abs(cur)), hb, cur)
    return out


def fetch(b: Body, toward_deg: float, step: float) -> float:
    """The longest stretch of open water the wind blows over (m): the wet cells' extent along the wind."""
    j, i = np.nonzero(b.wet)
    if not len(i):
        return 0.0
    a = math.radians(toward_deg)
    along = (i * math.cos(a) + j * math.sin(a)) * step
    return float(along.max() - along.min() + step)


def spec_of(b: Body, stamp, bft: float, toward_deg: float, step: float) -> S.Spec:
    """The body's own sea – one sea: a ``core/sea.Spec`` the app's water shader draws as it draws the sea. A lake /
    pond: the wind sea over its fetch (JONSWAP, ``sea.wind_sea``) in its mean depth; a river: the same over its width,
    with the flow as a current along +x of the river's own (s, n) coordinates."""
    f = max(fetch(b, toward_deg, step), 5.0)
    if isinstance(stamp, River):
        f = max(stamp.width, 5.0)
    hs, tp, gamma = S.wind_sea(bft, f)
    cur = (0.0, 0.0)
    if isinstance(stamp, River):        # a straight river's flow; a bend needs the shader's flow coordinates (DESIGN)
        P = np.asarray(stamp.points, float)
        cur = (stamp.speed(), math.degrees(math.atan2(P[-1, 1] - P[0, 1], P[-1, 0] - P[0, 0])))
    return S.Spec(hs=hs, tp=tp, gamma=gamma, toward=toward_deg, depth=0.0, current=cur, colours=FRESH, foam=0.0)


# ------------------------------------------------------------------------------------------------- the sea's shore

def runup(hs: float, tp: float, beta: float) -> tuple[float, float, float]:
    """(R2 %, set-up, swash) m on a beach of slope ``beta`` (tan) – Stockdon et al. 2006, Coastal Engineering 53(7),
    eq. 18–19 (H0 ~ Hs, L0 = g Tp² / 2π); a very flat beach (Iribarren < 0.3): R2 = 0.043 sqrt(H0 L0)."""
    if hs <= 0:
        return 0.0, 0.0, 0.0
    L0 = S.G * tp * tp / (2 * math.pi)
    hl = math.sqrt(hs * L0)
    xi = beta / math.sqrt(hs / L0)
    setup = 0.35 * beta * hl
    swash = math.sqrt(hs * L0 * (0.563 * beta * beta + 0.004))
    if xi < 0.3:
        return 0.043 * hl, setup, swash
    return 1.1 * (setup + swash / 2), setup, swash


@dataclass
class Shore:
    """What the Sea lane needs from the terrain (0597's ``INTERFACE-0571.md`` §2–3): ``sea`` = the points under the
    sea's still level connected to the ground's edge (the open sea), ``dry_below`` = points under that level that the
    sea cannot reach (a hollow behind a dune – today's flat sea would fill it), ``band`` = sea points shallower than
    half the longest wave's length, ``line`` = shore points (sea next to dry), ``slope`` = the beach slope (tan) at
    each line point, ``r2`` / ``setup`` / ``swash`` from the median slope, ``offshore_depth`` = the band's outer depth."""
    sea: np.ndarray
    dry_below: np.ndarray
    band: np.ndarray
    line: np.ndarray
    slope: np.ndarray
    r2: float
    setup: float
    swash: float
    offshore_depth: float
    warnings: list


def shore(t: T.Terrain, level: float, spec: S.Spec) -> Shore:
    low = t.h < level - LEVEL_TOL
    edge = np.zeros_like(low)
    edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
    sea = flood(low, edge & low)
    dry_below = low & ~sea
    depth = np.where(sea, level - t.h, 0.0)
    rows = S.sines(spec)
    kmin = min((r[3] for r in rows), default=1.0)
    L_long = 2 * math.pi / kmin
    band = sea & (depth < L_long / 2)
    dry = ~sea
    nb = np.zeros_like(sea)
    nb[1:] |= dry[:-1]
    nb[:-1] |= dry[1:]
    nb[:, 1:] |= dry[:, :-1]
    nb[:, :-1] |= dry[:, 1:]
    line = sea & nb
    gy, gx = np.gradient(t.h.astype(np.float64), t.step)
    slope = np.hypot(gx, gy)[line]
    beta = float(np.median(slope)) if slope.size else 0.0
    hs = S.hs_total(spec)
    r2, setup, swash = runup(hs, spec.tp, beta)
    warn = []
    if dry_below.any():
        warn.append(f"{int(dry_below.sum() * t.step ** 2)} m² of ground lies below the sea's level but out of its "
                    "reach (behind higher ground): the sea is drawn there today (Sea lane)")
    off = float(depth[band].max()) if band.any() else 0.0
    if sea.any() and off < 0.5 * min(spec.depth or 1e9, L_long / 2):
        warn.append("the ground's edge is shallower than the waves feel: the waves start in shallow water")
    return Shore(sea, dry_below, band, line, slope, r2, setup, swash, off, warn)
