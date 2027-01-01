"""Water on the terrain (task 0631a): ponds, lakes and rivers on 0627's terrain, and the sea's shore data for the Sea
lane (0597 E1–E3). No Blender. The hand-over note is ``tasks/0631/WATER-API.md``.

**Stamps** (``core/terrain.py`` ``@stamp_kind``, saved in the terrain's store as their settings only):

- ``Pond`` ("pond"): a drawn outline (a closed polygon) with its water at ``level``. With ``dig`` the bed falls at
  1 : ``bank`` from the outline to ``depth`` under the level, the ground beside it is cut back to a bank that starts
  at the water's edge (so the shore lies ON the outline, never on the grid's cells), and a low berm lifts ground that is
  lower than the water so the pond holds it. Without ``dig`` the ground stays as it is and only its hollows fill.
- ``Lake`` ("lake"): no digging – a ``level`` that floods the hollow round ``seed`` (0571's flood fill).
- ``River`` ("river"): a path; ``levels`` = the water's surface at each path point (filled from the ground by
  ``fit_river`` when drawn, never moved by a later brush), never rising downstream; the bed is carved under it
  (a parabola across ``width``), the banks rise at 1 : ``bank`` and flatter higher up (a deep cut is a valley, not a
  canal); a low levee where the ground beside it lies lower than its water. ``into`` = the lake or pond it ends in,
  ``meets`` = its level: the river's water backs up to it (``water_levels``), its own ``levels`` stay as drawn.

**Derived** (never saved – worked out from the heights as drawn): ``sync(t)`` -> ``Water`` = per body its wet points,
its surface, its warnings in plain words and, for a river, where its level falls steeply (``falls``, for 0631e's
waterfalls and weirs); each stamp's ``keep`` (0628: no plants in water and ``BANK_REACH`` + reach round it).
``surface_mesh`` = a body's water mesh; ``bank_height`` = the terrain tiles' attribute for the wet band; ``spec_of`` =
a lake's / river's own ``core/sea.Spec`` (one sea: the same rows, the same shader); ``shore`` = the sea's shore band
(0597's ``INTERFACE-0571.md``).

Units: metres, seconds, degrees; x / y on the floor, z up (the terrain's frame = the sea's world frame).
"""

from __future__ import annotations

import dataclasses
import math
import weakref
from dataclasses import dataclass, field

import numpy as np

from . import sea as S
from . import terrain as T
from . import water_kinds

FREEBOARD = 0.15        # m: a pond's berm / a river's levee stands this much above its water
LEVEE = 2.0             # m: a river's low bank where the ground beside it is lower than its water
BANK_REACH = 1.0        # m: no plants this far round open water (0628's ``keep``); a stamp's ``reach`` adds to it
KEEP_REACH_MAX = 8.0    # m: the largest ``reach`` ``keep`` looks at (a bigger one counts as this)
WET_REACH = 3.0         # m: the wet band is looked for this far from a body's water (sideways)
STILL_BAND = 0.12       # m: the wet band above still water (calm: a narrow film) – what 0631b reads ``fr_wb`` against
LEVEL_TOL = 1e-4        # m
EDGE_OVER = 0.05        # m: a pond's water mesh reaches this far past the outline (under the bank: no gap shows)
MANNING_N = 0.035       # a natural river bed with some stones and weeds (Chow 1959, table 5-6)
FRESH = ((0.010, 0.032, 0.026), (0.040, 0.070, 0.045))     # fresh water's deep / lit colours (sea_types' form)
# the bank's profile: 1 : bank for the first RISE1 m above the water, then 1 : (bank x WIDEN) up to MAX_RISE; beyond,
# a stamp blends back into the ground over BLEND m (a cut deeper than MAX_RISE ends in a steep step – a warning)
RISE1 = 1.0
WIDEN = 1.5
MAX_RISE = 4.0
BLEND = 2.0
BELOW = 0.4             # m: a fitted river's water lies this much under the smoothed ground along its path
CUT_WARN = 1.5          # m: a river whose water lies more than this under the ground is said to cut into it
ABOVE_WARN = 0.5        # m: … and more than this above the ground: a levee holds it
CLIMB_WARN = 0.5        # m: a path whose smoothed ground climbs more than this "climbs a hill"
FALL_SLOPE = 0.15       # a river reach steeper than 1 : 6.7 …
FALL_MIN = 0.3          # … that drops at least this much is a fall (0631e builds a waterfall or a weir on it)
DROP_HEIGHT = (0.3, 10.0)  # m: the drops "Make a drop" puts in a river (what a waterfall, weir or rapid is made for)
DROP_POOL = 6.0        # m: … the river's own rise over this far up may be used to raise the water above the step
POND_GAP = 1.0          # m: two ponds' outlines must stay this far apart (overlapping ponds are refused – L3)
POND_UNDER = 0.2        # m: a new pond's level under the lowest ground of its outline (``pond_level``)
FAR = 99.0              # ``bank_height`` far from any water (and on dry ground below a water's level)
LEVEL_MAX = 10000.0     # m: a water level lies within ± this (a typo of 1e300 would make the ground infinite)
SIZE_MAX = 100.0        # m: the largest depth, bank slope or berm
WIDTH_MAX = 1000.0      # m: the widest river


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


OFF_REACH = 1.0e6                 # m: ``_seg_dist``'s answer for a point further than its ``reach``


def _seg_dist(X, Y, P, closed: bool, reach: float | None = None):
    """Distance of points X, Y to the polyline P (n x 2), the arc length ``s`` of the nearest point and the signed
    side ``n`` (left of the direction of travel +). Vectorised over the points, a loop over the segments. A point
    beyond an open line's end measures to that end (round ends). 0631's own copy (lead item L2: 0629 has its own).
    ``reach``: segments further than that from all the points are not looked at (task 0863a: a stream of some km asked by
    one tile) – a point nearer than ``reach`` gets the same numbers, one further off ``OFF_REACH`` or more than ``reach``."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    segs = list(zip(P[:-1], P[1:])) + ([(P[-1], P[0])] if closed else [])
    best = np.full(X.shape, np.inf)
    s_best = np.zeros(X.shape)
    n_best = np.zeros(X.shape)
    s0 = 0.0
    if reach is not None and X.size:
        x0, x1 = float(X.min()) - reach, float(X.max()) + reach
        y0, y1 = float(Y.min()) - reach, float(Y.max()) + reach
    else:
        reach = None
    for a, b in segs:
        d = b - a
        L2 = float(d @ d)
        if L2 <= 0.0:
            continue
        L = math.sqrt(L2)
        if reach is not None and (max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < y0
                                  or min(a[1], b[1]) > y1):
            s0 += L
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
    if reach is not None:
        best = np.minimum(best, OFF_REACH)
    return best, s_best, n_best


def _inside(X, Y, P):
    """Even-odd point in polygon (vectorised over the points)."""
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    inside = np.zeros(X.shape, bool)
    n = len(P)
    for i in range(n):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]
        if y0 == y1:
            continue
        cond = (y0 > Y) != (y1 > Y)
        xc = x0 + (Y - y0) * (x1 - x0) / (y1 - y0)
        inside ^= cond & (X < xc)
    return inside


def _signed(X, Y, P):
    """Signed distance to the closed polygon P: negative inside, positive outside."""
    d, _s, _n = _seg_dist(X, Y, P, closed=True)
    return np.where(_inside(X, Y, P), -d, d)


def _cross(a, b, c, d) -> bool:
    """Do the segments a-b and c-d cross or touch?"""
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)

    def on(p, q, r):
        return min(p[0], r[0]) - 1e-12 <= q[0] <= max(p[0], r[0]) + 1e-12 and \
            min(p[1], r[1]) - 1e-12 <= q[1] <= max(p[1], r[1]) + 1e-12
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    if o1 != o2 and o3 != o4:
        return True
    return (o1 == 0 and on(a, c, b)) or (o2 == 0 and on(a, d, b)) or (o3 == 0 and on(c, a, d)) or \
        (o4 == 0 and on(c, b, d))


def _self_crossing(P) -> bool:
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue                            # neighbours share a corner
            if _cross(a, b, P[j], P[(j + 1) % n]):
                return True
    return False


def _area(P) -> float:
    x, y = P[:, 0], P[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def _box(P, r):
    return (float(P[:, 0].min() - r), float(P[:, 1].min() - r), float(P[:, 0].max() + r), float(P[:, 1].max() + r))


def _rise(e, bank):
    """The bank's height above the water at ``e`` m (horizontal) from the water's edge: 1 : bank for the first RISE1
    m, then 1 : (bank x WIDEN) – the deeper the cut, the wider its bank (a valley, not a canal)."""
    e = np.maximum(np.asarray(e, float), 0.0)
    a = bank * RISE1
    return np.where(e <= a, e / bank, RISE1 + (e - a) / (bank * WIDEN))


def _bank_run(bank) -> float:
    """How far (m) from the water's edge the bank reaches MAX_RISE; the stamp blends back into the ground beyond it."""
    return bank * RISE1 + bank * WIDEN * (MAX_RISE - RISE1)


def _arc(P):
    return np.concatenate([[0.0], np.cumsum(np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1)))])


def _join(levels, level: float) -> tuple:
    """A river's levels ending in still water at ``level``: never under it (the lake backs the river up), the last
    one exactly on it (a river above it falls into it) – still never rising downstream."""
    lv = np.maximum(np.asarray(levels, float), level)
    lv[-1] = level
    return tuple(float(v) for v in np.minimum.accumulate(lv))


def _num(v, what: str) -> float:
    try:
        return T._number(v, what)
    except T.TerrainError as e:
        raise WaterError(str(e)) from None


def _level(v, what: str) -> float:
    f = _num(v, what)
    if abs(f) > LEVEL_MAX:
        raise WaterError(f"{what} must lie between -{LEVEL_MAX:.0f} and {LEVEL_MAX:.0f} m")
    return f


def _size(v, what: str, below: str, zero_ok: bool = False, hi: float = SIZE_MAX) -> float:
    """A size typed as a number (text of a number is taken as that number): above 0 (or 0 when ``zero_ok``), at most
    ``hi``; ``below`` = the words when it is too small."""
    f = _num(v, what)
    if f < 0 or (f == 0 and not zero_ok):
        raise WaterError(below)
    if f > hi:
        raise WaterError(f"{what} must be at most {hi:g}")
    return f


def _id(v, what: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise WaterError(f"{what} needs a name")
    return v


# ---------------------------------------------------------------------------------------------------------- stamps

class _Body(T.Stamp):
    """What the three kinds share: the cache ``sync`` fills for ``keep`` (the wet points of the body, their window) and
    ``look`` = which water it is (task 1035i, ``water_kinds.Pick.text``; "" = as it always was, and then not stored)."""
    order = 80                       # after roads (30) and bumps (40), before the pad (90): the machine stays level

    def to_data(self) -> dict:
        d = super().to_data()
        if not d.get("look"):
            d.pop("look", None)
        return d

    def keep(self, X, Y, reach: float = 0.0):
        """0 on the water and ``BANK_REACH`` + ``reach`` (≤ ``KEEP_REACH_MAX``) round it, 1 elsewhere – as the last
        ``sync`` found it (None before the first: plants everywhere). 0628's contract (``keep(X, Y, reach)``)."""
        c = getattr(self, "_keep", None)
        if c is None:
            return None
        return c.keep(X, Y, reach)

    def wade(self, X, Y, deep: float):
        """``keep`` for a plant that stands in water up to ``deep`` m (task 0818c): 0 only where the water is deeper."""
        c = getattr(self, "_keep", None)
        return None if c is None else c.wade(X, Y, deep)


class _Keep:
    """A body's water as the last ``sync`` found it, for ``keep``: per point of a window round it the water's depth
    (surface − ground where wet, ≤ 0 elsewhere – its zero is the water's true edge between the grid's points) and,
    worked out at the first ``keep``, the place of the nearest point of the water's edge (where it crosses a grid line,
    or a wet point) – a jump flood of those places, so the distance is measured to the true edge, not to a wet point a
    grid step inside it."""

    def __init__(self, t: T.Terrain, body: "Body"):
        self.step = t.step
        self.origin = t.origin
        ny, nx = t.shape
        k = int(math.ceil((BANK_REACH + KEEP_REACH_MAX) / t.step)) + 1
        rows, cols = body.win
        self.win = (slice(max(rows.start - k, 0), min(rows.stop + k, ny)),
                    slice(max(cols.start - k, 0), min(cols.stop + k, nx)))
        self.k = k
        shape = (self.win[0].stop - self.win[0].start, self.win[1].stop - self.win[1].start)
        wet = np.zeros(shape, bool)
        dep = np.full(shape, -1.0)
        r0, c0 = rows.start - self.win[0].start, cols.start - self.win[1].start
        sl = (slice(r0, r0 + body.wet.shape[0]), slice(c0, c0 + body.wet.shape[1]))
        wet[sl] = body.wet
        d = body.surface.astype(np.float64) - t.h[body.win].astype(np.float64)
        dep[sl] = np.where(body.wet, d, np.minimum(d, -1e-6))
        self.wet = wet
        self.dep = dep
        self.seed = None

    def _seeds(self):
        """(sx, sy) per point: the nearest place of the water found (NaN: none within the window)."""
        ox, oy = self.origin
        h, w = self.wet.shape
        X = ox + (np.arange(w) + self.win[1].start) * self.step
        Y = oy + (np.arange(h) + self.win[0].start) * self.step
        X, Y = (a.astype(np.float32) for a in np.meshgrid(X - ox, Y - oy))      # from the origin: float32 is mm-exact
        sx = np.where(self.wet, X, np.float32(np.nan))
        sy = np.where(self.wet, Y, np.float32(np.nan))
        best = np.where(self.wet, np.float32(0.0), np.float32(np.inf))
        dep, wet = self.dep.astype(np.float32), self.wet

        def shifted(a, dj, di, fill):
            o = np.full_like(a, fill)
            ys, yd = (slice(dj, None), slice(None, h - dj)) if dj >= 0 else (slice(None, h + dj), slice(-dj, None))
            xs, xd = (slice(di, None), slice(None, w - di)) if di >= 0 else (slice(None, w + di), slice(-di, None))
            o[yd, xd] = a[ys, xs]
            return o

        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):            # the edge where a grid line leaves the water
            aw = shifted(wet, dj, di, False)
            m = aw & ~wet
            if not m.any():
                continue
            ad = shifted(dep, dj, di, np.float32(-1.0))
            ax, ay = shifted(X, dj, di, np.float32(0.0)), shifted(Y, dj, di, np.float32(0.0))
            with np.errstate(divide="ignore", invalid="ignore"):
                f = np.clip(np.where(dep < 0, ad / (ad - dep), 0.5), 0.0, 1.0)
            cx, cy = ax + f * (X - ax), ay + f * (Y - ay)
            d2 = (cx - X) ** 2 + (cy - Y) ** 2
            upd = m & (d2 < best)
            sx, sy, best = np.where(upd, cx, sx), np.where(upd, cy, sy), np.where(upd, d2, best)
        jump = 1 << max(int(math.ceil(math.log2(max(self.k, 1)))), 0)
        jumps = []
        while jump >= 1:
            jumps.append(jump)
            jump //= 2
        for s_ in jumps + [1]:                                        # jump flood (+ one more pass of 1)
            for dj in (-s_, 0, s_):
                for di in (-s_, 0, s_):
                    if not (dj or di) or abs(dj) >= h or abs(di) >= w:
                        continue
                    cx, cy = shifted(sx, dj, di, np.float32(np.nan)), shifted(sy, dj, di, np.float32(np.nan))
                    d2 = (cx - X) ** 2 + (cy - Y) ** 2
                    upd = d2 < best                                   # NaN never wins
                    sx, sy, best = np.where(upd, cx, sx), np.where(upd, cy, sy), np.where(upd, d2, best)
        return sx.astype(np.float64) + ox, sy.astype(np.float64) + oy

    def wade(self, X, Y, deep):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        h, w = self.dep.shape
        j = np.rint((Y - self.origin[1]) / self.step).astype(np.int64) - self.win[0].start
        i = np.rint((X - self.origin[0]) / self.step).astype(np.int64) - self.win[1].start
        ok = (i >= 0) & (i < w) & (j >= 0) & (j < h)
        out = np.ones(X.shape)
        out[ok] = self.dep[j[ok], i[ok]] <= deep
        return out

    def keep(self, X, Y, reach):
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        out = np.ones(X.shape, np.float64)
        if not self.wet.any():
            return out
        if self.seed is None:
            self.seed = self._seeds()
        sx, sy = self.seed
        reach = min(max(float(reach), 0.0), KEEP_REACH_MAX)
        ox, oy = self.origin
        fx = (X - ox) / self.step - self.win[1].start
        fy = (Y - oy) / self.step - self.win[0].start
        h, w = self.wet.shape
        ok = (fx >= 0) & (fx <= w - 1) & (fy >= 0) & (fy <= h - 1)
        if ok.any() and h > 1 and w > 1:
            x, y, px, py = fx[ok], fy[ok], X[ok], Y[ok]
            i = np.minimum(np.floor(x).astype(np.int64), w - 2)
            j = np.minimum(np.floor(y).astype(np.int64), h - 2)
            u, v = x - i, y - j
            D = self.dep
            depth = (D[j, i] * (1 - u) + D[j, i + 1] * u) * (1 - v) + (D[j + 1, i] * (1 - u) + D[j + 1, i + 1] * u) * v
            d2 = np.full(x.shape, np.inf)
            for dj, di in ((0, 0), (0, 1), (1, 0), (1, 1)):            # the nearest edge place its cell's corners know
                cx, cy = sx[j + dj, i + di], sy[j + dj, i + di]
                with np.errstate(invalid="ignore"):
                    d2 = np.fmin(d2, (cx - px) ** 2 + (cy - py) ** 2)
            near = (depth > 0) | (d2 <= (BANK_REACH + reach) ** 2 + 1e-9)
            out[ok] = np.where(near, 0.0, 1.0)
        return out


@T.stamp_kind("pond")
@dataclass
class Pond(_Body):
    """A pond: a drawn outline, its water at ``level``. ``dig``: the bed is dug out (``depth`` at most, banks
    1 : ``bank``) and a ``berm`` m wide lifts low ground round it; without it only the ground's own hollows inside the
    outline fill ("Leave the ground as it is")."""
    outline: tuple = ((-5.0, -4.0), (5.0, -4.0), (6.0, 3.0), (-4.0, 5.0))
    level: float = -0.4              # m: the water's surface (world z)
    depth: float = 1.4               # m: the deepest water
    bank: float = 3.0                # the bank's slope 1 : bank (horizontal per vertical)
    berm: float = 2.0                # m round the outline where low ground is lifted to level + FREEBOARD
    dig: bool = True
    id: str = "pond 1"
    look: str = ""

    def check(self):
        _id(self.id, "A pond")
        P = _poly(self.outline, "A pond's outline")
        if len(P):
            P = P[np.r_[True, np.any(P[1:] != P[:-1], axis=1)]]     # a point clicked twice counts once
        if len(P) > 1 and np.allclose(P[0], P[-1]):
            P = P[:-1]                                   # a closing point that repeats the first
        if len(P) < 3:
            raise WaterError("A pond's outline needs at least 3 points")
        if _self_crossing(P):
            raise WaterError("A pond's outline crosses itself: draw it round once")
        if _area(P) < 1.0:
            raise WaterError("A pond's outline needs an area of at least 1 m²")
        self.outline = tuple(tuple(float(v) for v in p) for p in P)
        self.look = str(self.look or "")
        self.level = _level(self.level, "A pond's water level")
        self.depth = _size(self.depth, "A pond's depth", "A pond needs a depth above 0")
        self.bank = _size(self.bank, "A pond's bank", "A pond's bank needs a slope above 0")
        self.berm = _size(self.berm, "A pond's berm", "A pond's berm cannot be below 0", zero_ok=True)
        if not isinstance(self.dig, (bool, np.bool_)):
            raise WaterError("A pond's 'dig the ground' is yes or no")
        self.dig = bool(self.dig)

    def _P(self):
        return np.asarray(self.outline, float)

    def bounds(self):
        if not self.dig:
            return _box(self._P(), 0.5)
        return _box(self._P(), max(_bank_run(self.bank) + BLEND, 2.0 * self.berm) + 0.5)

    def shape(self, X, Y, H):
        if not self.dig:
            return H
        sd = _signed(X, Y, self._P())
        e = np.maximum(sd, 0.0)
        bed = self.level - np.minimum(self.depth, np.maximum(-sd, 0.0) / self.bank)
        line = np.where(sd < 0.0, bed, self.level + _rise(e, self.bank))
        w = np.where(sd < 0.0, 1.0, T.smoothstep(_bank_run(self.bank) + BLEND, _bank_run(self.bank), e))
        out = H - w * np.maximum(H - line, 0.0)                     # dug / cut back, never raised
        if self.berm > 0:                            # outside: low ground lifted so the pond holds its water
            top = self.level + FREEBOARD * T.smoothstep(0.0, min(1.0, self.berm), e)   # rises from the waterline
            k = T.smoothstep(2.0 * self.berm, self.berm, e) * (sd >= 0.0)
            out = out + k * np.maximum(top - out, 0.0)
        return out

    def wet_box(self):
        return _box(self._P(), 0.0)

    def wet(self, X, Y, h):
        return _inside(X, Y, self._P()) & (h < self.level - LEVEL_TOL)

    def surface(self, X, Y):
        return np.full(np.shape(X), float(self.level))


@T.stamp_kind("lake")
@dataclass
class Lake(_Body):
    """A lake: the ground's hollow round ``seed`` filled to ``level`` (nothing is dug)."""
    seed: tuple = (0.0, 0.0)
    level: float = -0.5
    id: str = "lake 1"
    look: str = ""

    def check(self):
        _id(self.id, "A lake")
        try:
            sd = tuple(self.seed)
        except TypeError:
            raise WaterError("A lake needs the point it fills round: x and y") from None
        if len(sd) != 2:
            raise WaterError("A lake needs the point it fills round: x and y")
        self.seed = tuple(_num(v, "A lake's point") for v in sd)
        self.look = str(self.look or "")
        self.level = _level(self.level, "A lake's water level")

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
    """A river along ``points`` (downstream: first to last), its own water at ``levels`` (one per point, never
    rising), ``width`` at the surface, ``depth`` in the middle, banks 1 : ``bank``; ``into`` = the id of the lake or
    pond it ends in ("" = none) and ``meets`` = that water's level (kept by ``move_body``; None = none): the river's
    water backs up to it – its surface is ``levels`` but never under ``meets`` (``water_levels``). Its own ``levels``
    stay as drawn, so a lake dragged up and down again gives the river back as it was."""
    order = 81                       # after ponds (80): a pond's berm never dams the channel – the river carves last
    points: tuple = ((-40.0, 0.0), (40.0, 0.0))
    levels: tuple = (-0.3, -0.5)
    width: float = 6.0
    depth: float = 1.0
    bank: float = 2.0
    into: str = ""
    meets: float | None = None
    id: str = "river 1"
    look: str = ""

    def check(self):
        _id(self.id, "A river")
        P = _poly(self.points, "A river")
        if len(P) < 2:
            raise WaterError("A river needs at least 2 points")
        if _arc(P)[-1] <= 0.0:
            raise WaterError("A river needs a length: its points all lie on one spot")
        self.points = tuple(tuple(float(v) for v in p) for p in P)
        self.look = str(self.look or "")
        try:
            lv = tuple(_level(v, "A river's water level") for v in self.levels)
        except TypeError:
            raise WaterError("A river needs a water level at each of its points") from None
        if len(lv) != len(P):
            raise WaterError("A river needs a water level at each of its points")
        if any(b > a + LEVEL_TOL for a, b in zip(lv, lv[1:])):
            raise WaterError("A river cannot flow uphill: its water level must fall (or stay) downstream")
        self.levels = lv
        self.width = _size(self.width, "A river's width", "A river needs a width and a depth above 0", hi=WIDTH_MAX)
        self.depth = _size(self.depth, "A river's depth", "A river needs a width and a depth above 0")
        self.bank = _size(self.bank, "A river's bank", "A river's bank needs a slope above 0")
        if not isinstance(self.into, str):
            raise WaterError("A river's 'flows into' is the name of a lake or pond")
        if self.meets is not None:
            self.meets = _level(self.meets, "The level a river flows into")
        if not self.into:
            self.meets = None

    def water_levels(self) -> np.ndarray:
        """The water's surface at each point: its own ``levels``, backed up to ``meets`` (never under it)."""
        lv = np.asarray(self.levels, float)
        return lv if self.meets is None else np.maximum(lv, float(self.meets))

    def _P(self):
        return np.asarray(self.points, float)

    def _reach(self):
        return self.width / 2 + max(_bank_run(self.bank) + BLEND, 2.0 * LEVEE) + 0.5

    def bounds(self):
        return _box(self._P(), self._reach())

    def areas(self):
        """One rectangle per piece of its line (task 0863a): a long stream across the whole area is worked out along its
        course, not over its bounds box."""
        P, r = self._P(), self._reach()
        n = np.maximum(np.ceil(np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1)) / 48.0), 1).astype(int)
        out = []
        for a, b, k in zip(P[:-1], P[1:], n.tolist()):
            q = a + (b - a) * (np.arange(k + 1) / k)[:, None]
            out += [_box(q[i:i + 2], r) for i in range(k)]
        return out

    def wet_box(self):
        return _box(self._P(), self.width / 2 + self.bank * 0.5 + 0.5)

    def _sn(self, X, Y, reach: float | None = None):
        P = self._P()
        d, s, n = _seg_dist(X, Y, P, closed=False, reach=reach)
        z = np.interp(s, _arc(P), np.asarray(self.levels, float))
        if self.meets is not None:                    # backed up by its lake or pond (inside a step too)
            z = np.maximum(z, float(self.meets))
        return d, s, n, z

    def shape(self, X, Y, H):
        """Carve the bed under the water (a parabola across ``width``), cut the banks back to the bank's profile and,
        where the ground beside the water lies lower than it + ``FREEBOARD``, lift a low levee (``LEVEE`` m wide) – so
        the water never stands above dry ground. Never raises the channel, and never lifts ground under the water it
        flows into (``meets``): no levee or dam inside its lake or pond."""
        d, _s, _n, z = self._sn(X, Y, self._reach())
        hw = self.width / 2
        c = np.clip(d / hw, 0.0, 1.0)
        e = np.maximum(d - hw, 0.0)
        bankline = z + _rise(e, self.bank)
        bed = np.where(d < hw, z - self.depth * (1.0 - c * c), bankline)
        run = _bank_run(self.bank)
        w = np.where(d < hw, 1.0, T.smoothstep(run + BLEND, run, e))
        out = H - w * np.maximum(H - bed, 0.0)
        k = T.smoothstep(2.0 * LEVEE, LEVEE, e) * (d >= hw)
        if self.meets is not None:
            k = k * (np.asarray(H) >= float(self.meets))      # that ground is its lake's or pond's: never lifted
        lift = np.minimum(bankline, z + FREEBOARD)
        return out + k * np.maximum(lift - out, 0.0)

    def wet(self, X, Y, h):
        d, _s, _n, z = self._sn(X, Y)
        return (d < self.width / 2 + self.bank * 0.5) & (h < z - LEVEL_TOL)

    def surface(self, X, Y):
        return self._sn(X, Y)[3]

    def flow(self, X, Y):
        """(s along the river from its first point, n across, left +) – the water shader's coordinates."""
        _d, s, n, _z = self._sn(X, Y)
        return s, n

    def length(self) -> float:
        return float(_arc(self._P())[-1])

    def speed(self) -> float:
        """Mean flow speed (m/s) by Manning: v = R^(2/3) S^(1/2) / n, R the hydraulic radius of the parabola, S the
        water surface's mean slope; between 0.05 and 3 m/s (a still-looking river moves a little)."""
        L = self.length() or 1.0
        lv = self.water_levels()
        slope = max(float(lv[0] - lv[-1]) / L, 0.0)
        area = 2.0 / 3.0 * self.width * self.depth
        wet_perim = self.width + 8.0 * self.depth ** 2 / (3.0 * self.width)
        R = area / wet_perim
        return float(min(max(R ** (2 / 3) * math.sqrt(slope) / MANNING_N, 0.05), 3.0))

    def toward(self) -> float:
        """The river's mean direction of flow (degrees from +x): first point to last."""
        P = self._P()
        return math.degrees(math.atan2(P[-1, 1] - P[0, 1], P[-1, 0] - P[0, 0]))


KINDS = ("pond", "lake", "river")


# ---------------------------------------------------------------------------------------------- making and changing

def _bodies(t: T.Terrain):
    return [st for st in t.stamps if isinstance(st, _Body)]


def new_id(t: T.Terrain, kind: str) -> str:
    """The next free name of a kind: "pond 1", "pond 2" …"""
    if kind not in KINDS:
        raise WaterError(f"There is no water body called a '{kind}'")
    used = {s.id for s in t.stamps}
    n = 1
    while f"{kind} {n}" in used:
        n += 1
    return f"{kind} {n}"


def pond_level(t: T.Terrain, outline) -> float:
    """A new pond's level: ``POND_UNDER`` under the lowest ground along its outline."""
    P = _poly(outline, "A pond's outline")
    P2 = np.vstack([P, P[:1]])
    L = _arc(P2)
    s = np.linspace(0.0, L[-1], max(int(L[-1] / t.step) + 2, 4))
    return float(t.height(np.interp(s, L, P2[:, 0]), np.interp(s, L, P2[:, 1])).min()) - POND_UNDER


def spill_level(t: T.Terrain, x: float, y: float, tol: float = 0.01) -> tuple[float, float]:
    """(lowest, highest) water level a lake round (x, y) can have: the ground at the point, and the highest level
    whose water stays on the ground (above it the water runs off the edge – the hollow's spill point). Both are the
    ground at the point when it is no hollow at all. Bisection on the flood (~20 floods)."""
    win = t.window(x, y, x, y)
    if win is None:
        raise WaterError("This point lies outside the ground")
    ox, oy = t.origin
    ny, nx = t.shape
    i = int(round((float(x) - ox) / t.step))
    j = int(round((float(y) - oy) / t.step))
    i, j = min(max(i, 0), nx - 1), min(max(j, 0), ny - 1)
    lo = float(t.h[j, i])

    def runs_off(level):
        return _runs_off(t, *_flood_at(t.h, level, j, i))

    hi = float(t.h.max()) + 1.0
    if runs_off(lo + 2 * tol):
        return lo, lo
    a, b = lo, hi
    while b - a > tol:
        m = 0.5 * (a + b)
        if runs_off(m):
            b = m
        else:
            a = m
    return lo, a


def fit_river(t: T.Terrain, points, width=6.0, depth=1.0, bank=2.0, below=BELOW, rid=None, into=None,
              water: "Water | None" = None) -> River:
    """A river along ``points`` whose water lies ``below`` m under the ground along its path (smoothed over ~10
    widths), never rising downstream – what "Draw a river" makes; the levels are its settings from then on. On ground
    that falls the whole way its water stays ``below`` under the smoothed ground; where the path climbs, the water
    keeps its level and the channel cuts through (``sync`` says where and by how much). Its end in a lake's or pond's
    water (or ``into``) backs up to that water's level (``meets``). Read the heights with the river not yet on the
    terrain."""
    if rid is None:
        rid = new_id(t, "river")
    if t.stamp(rid) is not None:
        raise WaterError(f"There is already a '{rid}' on this terrain: take it off before drawing it again")
    P = _poly(points, "A river")
    if len(P) < 2:
        raise WaterError("A river needs at least 2 points")
    width = _size(width, "A river's width", "A river's width must be above 0", hi=WIDTH_MAX)
    depth = _size(depth, "A river's depth", "A river's depth must be above 0")
    bank = _size(bank, "A river's bank", "A river's bank must be above 0")
    if _num(below, "A river's depth under the ground") < 0:
        raise WaterError("A river's water cannot lie above the ground it is drawn on")
    L = _arc(P)
    if L[-1] <= 0.0:
        raise WaterError("A river needs a length: its points all lie on one spot")
    s, gs = _smoothed_ground(t, P, L, width, t.h)
    surf = _falling_fit(gs - float(below))   # the closest profile that never rises downstream (digs and banks evenly)
    lv = np.minimum.accumulate(np.interp(L, s, surf))
    r = River(points=tuple(map(tuple, P.tolist())), levels=tuple(float(v) for v in lv), width=float(width),
              depth=float(depth), bank=float(bank), id=rid)
    r.check()
    return join_river(t, r, into=into, water=water)


def _smoothed_ground(t: T.Terrain, P, L, width, heights, widths: float = 10.0):
    """Samples along the path (every grid step) and the ground there, smoothed over ``widths`` river widths."""
    s = np.linspace(0.0, L[-1], max(int(L[-1] / max(t.step, 0.25)) + 1, 2))
    xs, ys = np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])
    g = t._bilinear(heights, xs, ys).astype(np.float64)
    ds = s[1] - s[0] if len(s) > 1 else 1.0
    k = min(max(int(0.5 * widths * width / max(ds, 1e-6)), 1), len(s))
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    # padded by the ground's own trend at each end (a straight line fitted to the last k samples): a plain slope stays a
    # plain slope to its ends ("edge" padding bent it – the water stood above the ground at a river's end)
    gp = _pad_trend(g, k)
    return s, np.convolve(gp, ker, mode="valid")


def _pad_trend(g: np.ndarray, k: int) -> np.ndarray:
    n = len(g)
    if n < 2:
        return np.pad(g, k, mode="edge")
    m = min(k + 1, n)
    x = np.arange(m, dtype=np.float64)
    a = np.polyfit(x, g[:m], 1)
    b = np.polyfit(x, g[n - m:], 1)
    return np.concatenate([np.polyval(a, np.arange(-k, 0, dtype=np.float64)), g,
                           np.polyval(b, np.arange(m, m + k, dtype=np.float64))])


def _falling_fit(y: np.ndarray) -> np.ndarray:
    """Least-squares fit of y by a profile that never rises (pool adjacent violators, Barlow et al. 1972)."""
    vals, wts, lens = [], [], []
    for v in np.asarray(y, float):
        vals.append(v)
        wts.append(1.0)
        lens.append(1)
        while len(vals) > 1 and vals[-1] > vals[-2]:
            v2, w2, n2 = vals.pop(), wts.pop(), lens.pop()
            vals[-1] = (vals[-1] * wts[-1] + v2 * w2) / (wts[-1] + w2)
            wts[-1] += w2
            lens[-1] += n2
    return np.repeat(vals, lens)


def _still_at(t: T.Terrain, water: "Water", x: float, y: float):
    """The lake or pond whose water is at (x, y) (its stamp), or None."""
    for b in water.bodies:
        if b.kind == "river" or not b.wet.any():
            continue
        win = t.window(x, y, x, y)
        if win is None:
            continue
        j, i = win[0].start, win[1].start
        rj, ri = j - b.win[0].start, i - b.win[1].start
        if 0 <= rj < b.wet.shape[0] and 0 <= ri < b.wet.shape[1] and b.wet[rj, ri]:
            return t.stamp(b.id)
    return None


def join_river(t: T.Terrain, r: River, into: str | None = None, water: "Water | None" = None) -> River:
    """Lead item L3: a river that ends in a lake or pond ends at its level – its water backs up to it (``meets``);
    its own ``levels`` stay. ``into`` names it (None: the still water under the river's last point, if any; "" =
    none). Changes ``r.into`` / ``r.meets`` (not yet on the terrain, or call ``t.move_stamp`` with them)."""
    if into is None:
        water = sync(t) if water is None else water
        st = _still_at(t, water, *r.points[-1])
        into = "" if st is None else st.id
    meets = None
    if into:
        st = t.stamp(into)
        if not isinstance(st, (Lake, Pond)):
            raise WaterError(f"A river can flow into a lake or a pond, not into '{into}'")
        meets = float(st.level)
    r.into, r.meets = into, meets
    return r


def _ponds_meet(a: Pond, b: Pond) -> bool:
    Pa, Pb = a._P(), b._P()
    if _inside(Pb[:1, 0], Pb[:1, 1], Pa)[0] or _inside(Pa[:1, 0], Pa[:1, 1], Pb)[0]:
        return True
    da = _seg_dist(Pb[:, 0], Pb[:, 1], Pa, closed=True)[0].min()
    db = _seg_dist(Pa[:, 0], Pa[:, 1], Pb, closed=True)[0].min()
    if min(da, db) < POND_GAP:
        return True
    for i in range(len(Pa)):
        for j in range(len(Pb)):
            if _cross(Pa[i], Pa[(i + 1) % len(Pa)], Pb[j], Pb[(j + 1) % len(Pb)]):
                return True
    return False


def _check_ponds(t: T.Terrain, st: Pond) -> None:
    for o in _bodies(t):
        if isinstance(o, Pond) and o is not st and o.id != st.id and _ponds_meet(st, o):
            raise WaterError(f"'{st.id}' overlaps '{o.id}' (or comes within {POND_GAP:g} m of it): move it away, "
                             "or draw them as one pond")


def add_body(t: T.Terrain, st: _Body, water: "Water | None" = None) -> _Body:
    """Put a pond, lake or river on the terrain with the water's own rules: overlapping ponds are refused in words; a
    river ending in a lake or pond ends at its level (``join_river``). Then ``t.add_stamp``."""
    if not isinstance(st, _Body):
        raise WaterError("Only a pond, a lake or a river is water")
    T._checked(st)
    if isinstance(st, Pond):
        _check_ponds(t, st)
    if isinstance(st, River):
        join_river(t, st, into=st.into or None, water=water)
    t.add_stamp(st)
    if isinstance(st, (Lake, Pond)):                 # a river already drawn that ends in its water now flows into it
        free = [r for r in _bodies(t) if isinstance(r, River) and not r.into]
        if free:
            w = sync(t)
            for r in free:
                if _still_at(t, w, *r.points[-1]) is st:
                    t.move_stamp(r.id, into=st.id, meets=float(st.level))
    return st


def move_body(t: T.Terrain, sid: str, **settings) -> None:
    """``t.move_stamp`` with the water's rules: a pond moved onto another is refused (the old settings stay); a lake's
    or pond's new level carries to the rivers that end in it; a river's new points or levels end at its lake's level."""
    st = t.stamp(sid)
    if not isinstance(st, _Body):
        raise WaterError(f"There is no water called '{sid}' on this terrain")
    known = st.settings()
    for k in settings:
        if k == "id":
            raise WaterError(f"A {st.KIND}'s name (its id) stays as it is: '{sid}'")
        if k not in known:
            raise WaterError(f"A {st.KIND} has no setting '{k}'")
    if isinstance(st, Pond):
        trial = Pond(**{**{k: getattr(st, k) for k in known}, "id": st.id, **settings})
        T._checked(trial)
        _check_ponds(t, trial)
    if isinstance(st, River) and ({"points", "levels", "into"} & set(settings)):
        trial = River(**{**{k: getattr(st, k) for k in known}, "id": st.id, **settings})
        T._checked(trial)
        join_river(t, trial, into=trial.into)
        settings = {**settings, "into": trial.into, "meets": trial.meets}
    t.move_stamp(sid, **settings)
    if isinstance(st, (Lake, Pond)) and "level" in settings:     # its rivers back up to the new level
        for r in _bodies(t):
            if isinstance(r, River) and r.into == sid:
                t.move_stamp(r.id, meets=float(st.level))


def remove_body(t: T.Terrain, sid: str) -> None:
    """Take a body off; rivers that ended in it keep their levels and flow into nothing."""
    t.remove_stamp(sid)
    for r in _bodies(t):
        if isinstance(r, River) and r.into == sid:
            t.move_stamp(r.id, into="", meets=None)


# ------------------------------------------------------------------------------------------------- the flood fill

def flood(mask: np.ndarray, seeds: np.ndarray) -> np.ndarray:
    """The cells of ``mask`` 4-connected to any True cell of ``seeds``. Worked out on whole runs of cells along a row: two
    runs of neighbouring rows that share a column belong together, the runs that belong together get one number (the
    smallest), and those a seed lies in are filled. The number of rounds grows with the logarithm of the water's length
    (task 0863c; filling rows and columns in turn took one round per bend: 170 on a 2 km square of level ground)."""
    out = seeds & mask
    if not out.any():
        return out
    ny, nx = mask.shape
    flat = mask.ravel()
    start = flat.copy()
    start[1:] &= ~flat[:-1]
    start[::nx] = flat[::nx]                             # a row starts a run
    lab = np.cumsum(start, dtype=np.int32)               # run number 1 … per cell of the mask, 0 outside it
    lab *= flat
    n = int(lab.max()) + 1
    up, dn = flat[:-nx], flat[nx:]
    both = up & dn
    first = both.copy()                                  # one pair per stretch two runs share
    first[1:] &= ~both[:-1] | start[1:len(both)] | start[nx + 1:]
    at = np.flatnonzero(first)
    u, v = lab[at], lab[at + nx]
    p = np.arange(n, dtype=np.int32)
    while True:
        pu, pv = p[u], p[v]
        apart = pu != pv
        if not apart.any():
            break
        u, v, pu, pv = u[apart], v[apart], pu[apart], pv[apart]
        np.minimum.at(p, np.maximum(pu, pv), np.minimum(pu, pv))
        while True:                                      # every run points straight at its group's smallest
            q = p[p]
            if (q == p).all():
                break
            p = q
    hit = np.zeros(n, bool)
    hit[p[lab[out.ravel()]]] = True
    keep = hit[p]
    keep[0] = False
    return keep[lab].reshape(mask.shape)


def _flood_at(h: np.ndarray, level: float, j: int, i: int, r: int = 64):
    """(window, wet) of the ground under ``level`` 4-connected to point (j, i): flooded in a window of ±``r`` points
    round it, grown 4 x while the water reaches a side of the window that is not the ground's edge – the same answer as
    a flood of the whole ground, at the cost of the water's own size."""
    ny, nx = h.shape
    r = max(int(r), 8)
    while True:
        j0, j1, i0, i1 = max(j - r, 0), min(j + r + 1, ny), max(i - r, 0), min(i + r + 1, nx)
        low = h[j0:j1, i0:i1] < level - LEVEL_TOL
        seeds = np.zeros_like(low)
        seeds[j - j0, i - i0] = True
        wet = flood(low, seeds)
        whole = j0 == 0 and i0 == 0 and j1 == ny and i1 == nx
        if whole or not ((j0 > 0 and wet[0].any()) or (j1 < ny and wet[-1].any()) or (i0 > 0 and wet[:, 0].any())
                         or (i1 < nx and wet[:, -1].any())):
            return (slice(j0, j1), slice(i0, i1)), wet
        r *= 4


def _runs_off(t: T.Terrain, win, wet) -> bool:
    ny, nx = t.shape
    return bool((win[0].start == 0 and wet[0].any()) or (win[0].stop == ny and wet[-1].any())
                or (win[1].start == 0 and wet[:, 0].any()) or (win[1].stop == nx and wet[:, -1].any()))


# ------------------------------------------------------------------------------------------------------ derived

@dataclass
class Fall:
    """Where a river's water falls steeply (0631e: a waterfall or a weir): ``river`` id, ``s`` m along it, the place
    (``x``, ``y``) of its steepest point, the water's ``top`` and ``bottom`` (m), ``height`` = top − bottom, the
    river's ``width``, ``length`` = how long the steep reach is (m) and ``toward`` = the flow's direction there
    (degrees from +x)."""
    river: str
    s: float
    x: float
    y: float
    top: float
    bottom: float
    height: float
    width: float
    length: float
    toward: float


@dataclass
class Body:
    """One water body as drawn (derived): its stamp's id and kind, the grid window it covers, its wet points there,
    its surface height at each point of the window, its warnings in plain words; ``level`` (lake / pond), ``outline``
    (pond: the shore is cut along it), ``falls`` (river)."""
    id: str
    kind: str
    win: tuple
    wet: np.ndarray
    surface: np.ndarray
    warnings: list = field(default_factory=list)
    level: float | None = None
    outline: np.ndarray | None = None
    falls: list = field(default_factory=list)


@dataclass
class Water:
    """Every body of a terrain at one ``version``; ``warnings`` = every body's and those between bodies."""
    bodies: list
    version: int
    step: float
    warnings: list = field(default_factory=list)

    def body(self, bid: str) -> Body | None:
        return next((b for b in self.bodies if b.id == bid), None)

    @property
    def falls(self) -> list:
        return [f for b in self.bodies for f in b.falls]


def _trim(win, wet, surf):
    if not wet.any():
        return win, wet, surf
    rr = np.flatnonzero(wet.any(1))
    cc = np.flatnonzero(wet.any(0))
    r0, r1 = max(rr[0] - 2, 0), min(rr[-1] + 3, wet.shape[0])
    c0, c1 = max(cc[0] - 2, 0), min(cc[-1] + 3, wet.shape[1])
    gr0, gc0 = win[0].start, win[1].start
    return ((slice(gr0 + r0, gr0 + r1), slice(gc0 + c0, gc0 + c1)), wet[r0:r1, c0:c1], surf[r0:r1, c0:c1])


def _grow_win(t, win, k):
    ny, nx = t.shape
    return (slice(max(win[0].start - k, 0), min(win[0].stop + k, ny)),
            slice(max(win[1].start - k, 0), min(win[1].stop + k, nx)))


def _lake(t: T.Terrain, st: Lake):
    """(body, the window whose heights decide it): the flood of the ground under its level round its point."""
    warn = []
    ox, oy = t.origin
    ny, nx = t.shape
    i = int(round((st.seed[0] - ox) / t.step))
    j = int(round((st.seed[1] - oy) / t.step))
    if not (0 <= i < nx and 0 <= j < ny):
        warn.append(f"{st.id}: its point lies outside the ground")
        win = (slice(0, 1), slice(0, 1))
        return Body(st.id, st.KIND, win, np.zeros((1, 1), bool), np.full((1, 1), st.level), warn, st.level), None
    prev = getattr(st, "_bbox", None)
    r = 64 if prev is None else int((max(prev[2] - prev[0], prev[3] - prev[1]) + 8.0) / t.step)
    fwin, wet = _flood_at(t.h, st.level, j, i, r)
    if not wet.any():
        warn.append(f"{st.id}: the ground at its point is above its water level – nothing to fill")
        win = (slice(j, j + 1), slice(i, i + 1))
        body = Body(st.id, st.KIND, win, np.zeros((1, 1), bool), np.full((1, 1), st.level), warn, st.level)
        return body, _grow_win(t, win, 1)
    if _runs_off(t, fwin, wet):
        warn.append(f"{st.id}: the water runs off the edge of the ground – lower its level or raise the edge")
    win, wet, surf = _trim(fwin, wet, np.full(wet.shape, float(st.level)))
    body = Body(st.id, st.KIND, win, wet, surf, warn, st.level)
    return body, _grow_win(t, win, 1)            # the flood only changes when a point next to its water changes


def _shaped(t: T.Terrain, st):
    """(body, the window whose heights decide it) of a pond or a river."""
    win = t.window(*st.wet_box(), pad=1)
    if win is None:
        return Body(st.id, st.KIND, (slice(0, 1), slice(0, 1)), np.zeros((1, 1), bool), np.zeros((1, 1)),
                    [f"{st.id}: it lies outside the ground"], getattr(st, "level", None)), None
    X, Y = t.grid(win)
    h = t.h[win]
    wet = st.wet(X, Y, h)
    surf = np.asarray(st.surface(X, Y), np.float64)
    warn = []
    if not wet.any():
        warn.append(f"{st.id}: the ground is above its water everywhere – no water shows")
    if isinstance(st, Pond):
        if not st.dig and wet.any():
            sd = _signed(X, Y, st._P())
            low_out = (sd > 0) & (sd < 1.5 * t.step) & (h < st.level - LEVEL_TOL)
            if low_out.any():
                warn.append(f"{st.id}: the ground at its edge is lower than its water, so the water would run out – "
                            "let it dig the ground, or lower its level")
        body_win, wet2, surf2 = _trim(win, wet, surf)
        b = Body(st.id, st.KIND, body_win, wet2, surf2, warn, st.level, st._P())
    else:
        body_win, wet2, surf2 = _trim(win, wet, surf)
        b = Body(st.id, st.KIND, body_win, wet2, surf2, warn)
        b.warnings += _river_words(t, st)
        b.falls = falls(t, st)
    return b, win


def _river_words(t: T.Terrain, r: River) -> list:
    """Where a river climbs a hill, cuts deep into the ground or stands above it (the ground as the user drew it:
    ``t.base``), in plain words with the place and the metres."""
    P = r._P()
    L = _arc(P)
    s, gs = _smoothed_ground(t, P, L, r.width, t.base, widths=1.0)      # a hill, not a stone
    xs, ys = np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])
    z = np.interp(s, L, r.water_levels())
    g = t._bilinear(t.base, xs, ys).astype(np.float64)
    if r.meets is not None:                          # the reach backed up by its lake is the lake's water, not its own
        own = (z > float(r.meets) + 0.01) & (g > float(r.meets))     # over ground under its lake: the lake's
        own[0] = True
        s, gs, xs, ys, z, g = s[own], gs[own], xs[own], ys[own], z[own], g[own]
    out = []
    climb = gs - np.minimum.accumulate(gs)
    i = int(np.argmax(climb))
    if climb[i] > CLIMB_WARN:
        out.append(f"{r.id}: its path climbs {climb[i]:.1f} m over a hill at ({xs[i]:.0f}, {ys[i]:.0f}) – water cannot "
                   "run uphill, so its channel cuts through there; draw it round the hill to keep it shallow")
    cut = g - z
    i = int(np.argmax(cut))
    if cut[i] > CUT_WARN:
        out.append(f"{r.id}: it cuts {cut[i]:.1f} m into the ground at ({xs[i]:.0f}, {ys[i]:.0f})")
    i = int(np.argmin(cut))
    if -cut[i] > ABOVE_WARN:
        out.append(f"{r.id}: its water stands {-cut[i]:.1f} m above the ground at ({xs[i]:.0f}, {ys[i]:.0f}) – a "
                   "bank holds it")
    if float(cut.max()) > MAX_RISE:
        out.append(f"{r.id}: its banks end in a steep step where it cuts more than {MAX_RISE:g} m deep")
    return out


def falls(t: T.Terrain, r: River) -> list:
    """Where the river's water falls steeply: reaches steeper than ``FALL_SLOPE`` that drop at least ``FALL_MIN``
    (a step the user made between two close points – or on one spot, a point clicked twice) and the river's end where
    its own water lies higher than the lake or pond it flows into (a fall into it, ``length`` 0). One ``Fall`` per such
    reach, at its steepest point."""
    P = r._P()
    L = _arc(P)
    lv = r.water_levels()
    out = []
    # the surface is straight between the points: a reach is a run of segments steeper than FALL_SLOPE
    seg = np.diff(L)
    drop = -np.diff(lv)
    with np.errstate(divide="ignore", invalid="ignore"):
        slope = np.where(seg > 0, drop / np.where(seg > 0, seg, 1.0), np.where(drop > LEVEL_TOL, np.inf, 0.0))
    steep = slope > FALL_SLOPE
    i = 0
    while i < len(steep):
        if not steep[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(steep) and steep[j + 1]:
            j += 1
        top, bottom = lv[i], lv[j + 1]
        if top - bottom >= FALL_MIN:
            k = i + int(np.argmax(slope[i:j + 1]))
            sm = 0.5 * (L[k] + L[k + 1])
            x = float(np.interp(sm, L, P[:, 0]))
            y = float(np.interp(sm, L, P[:, 1]))
            d = P[k + 1] - P[k]
            if not d.any():                                      # a step on one spot: the river's way there
                d = P[min(k + 2, len(P) - 1)] - P[max(k - 1, 0)]
            out.append(Fall(r.id, float(sm), x, y, float(top), float(bottom), float(top - bottom), float(r.width),
                            float(L[j + 1] - L[i]), math.degrees(math.atan2(d[1], d[0]))))
        i = j + 1
    if r.meets is not None and lv[-1] - float(r.meets) >= FALL_MIN:      # it ends above its lake: it falls into it
        d = P[-1] - P[-2]
        out.append(Fall(r.id, float(L[-1]), float(P[-1, 0]), float(P[-1, 1]), float(lv[-1]), float(r.meets),
                        float(lv[-1] - r.meets), float(r.width), 0.0, math.degrees(math.atan2(d[1], d[0]))))
    return out


def nearest(r: River, x: float, y: float) -> tuple[float, float]:
    """(m along the river, m beside its middle line) of a point on the ground."""
    d, s, _n = _seg_dist(np.array([float(x)]), np.array([float(y)]), r._P(), closed=False)
    return float(s[0]), float(d[0])


def with_drop(r: River, s: float, height: float, near: float = DROP_POOL) -> dict:
    """The river's ``points`` and ``levels`` with a step of ``height`` m at ``s`` m along it (task 0850b: "Make a drop
    here"), for ``move_body``. Above the step the water stands level (a pool, raised by at most half the height, and only
    as far as the river itself rises within ``near`` m up); below it the bed is dug level until the river's own water is
    as low. A river that ends in a lake or pond is never dug under that water: its upper part is raised instead."""
    height, s = _num(height, "A drop's height"), _num(s, "A drop's place")
    if not DROP_HEIGHT[0] - 1e-6 <= height <= DROP_HEIGHT[1] + 1e-6:
        raise WaterError(f"A drop is {DROP_HEIGHT[0]:g} to {DROP_HEIGHT[1]:g} m high")
    height = max(height, FALL_MIN + 0.001)              # (rounded levels never make the lowest one too low to count)
    P = r._P()
    L = _arc(P)
    room = max(1.0, r.width / 2)
    if s < room or s > L[-1] - room:
        raise WaterError(f"That is too near the river's end: click at least {room:.1f} m from it")
    lv = np.asarray(r.levels, float)
    own = float(np.interp(s, L, r.water_levels()))
    top = min(own + height / 2, max(float(np.interp(s - near, L, r.water_levels())), own))
    bottom = top - height
    if r.meets is not None and bottom < float(r.meets):
        bottom = float(r.meets)
        top = bottom + height

    def meets_level(level, a, b):                        # where between a and b m the river's own line passes ``level``
        at = []
        for i in range(len(L) - 1):
            hi, lo = lv[i], lv[i + 1]
            if L[i + 1] > L[i] and hi > level > lo:
                q = L[i] + (hi - level) / (hi - lo) * (L[i + 1] - L[i])
                if a + 0.01 < q < b - 0.01:
                    at.append(q)
        return at

    ups = sorted({*(float(v) for v in L[L < s - 1e-6]), *meets_level(top, 0.0, s)})
    downs = sorted({*(float(v) for v in L[L > s + 1e-6]), *meets_level(bottom, s, L[-1])})
    points, levels = [], []

    def put(at, level):
        points.append((float(np.interp(at, L, P[:, 0])), float(np.interp(at, L, P[:, 1]))))
        levels.append(round(float(level), 4))

    # a step the river already has (two points on one spot) keeps both of its levels
    def own_levels(q):
        on = np.nonzero(np.abs(L - q) < 1e-9)[0]
        return [float(lv[i]) for i in on] if len(on) else [float(np.interp(q, L, lv))]
    for q in ups:
        for v in own_levels(q):
            put(q, max(v, top))
    put(s, top)
    put(s, bottom)
    for q in downs:
        for v in own_levels(q):
            put(q, min(v, bottom))
    return {"points": tuple(points), "levels": tuple(levels)}


def _between(t: T.Terrain, out: list) -> list:
    """Warnings between bodies: ponds that overlap (a store from before the rule), rivers whose lake is gone or
    whose end is not at its lake's level."""
    warn = []
    ponds = [s for s in _bodies(t) if isinstance(s, Pond)]
    for a in range(len(ponds)):
        for b in range(a + 1, len(ponds)):
            if _ponds_meet(ponds[a], ponds[b]):
                warn.append(f"'{ponds[a].id}' and '{ponds[b].id}' overlap: move one away, or draw them as one pond")
    for r in _bodies(t):
        if isinstance(r, River) and r.into:
            st = t.stamp(r.into)
            if not isinstance(st, (Lake, Pond)):
                warn.append(f"{r.id}: it flows into '{r.into}', which is gone")
            elif r.meets is None or abs(r.meets - st.level) > 0.01:
                m = r.levels[-1] if r.meets is None else r.meets
                warn.append(f"{r.id}: its end lies {m - st.level:+.2f} m from {st.id}'s level")
    return warn


def _share(t: T.Terrain, bodies: list) -> list:
    """A river and the lake or pond it flows into never draw water twice on one spot: where both are wet, the still
    water keeps the points where the river's surface is no more than ``FREEBOARD`` above its level (the backed-up
    reach is the lake), the river those where it runs higher (a lake that crept up its channel). New ``Body`` objects
    – the cached ones stay as they are."""
    by = {b.id: i for i, b in enumerate(bodies)}
    out = list(bodies)
    for ri, rb in enumerate(bodies):
        st = t.stamp(rb.id)
        if rb.kind != "river" or not isinstance(st, River) or not st.into or not rb.wet.any():
            continue
        si = by.get(st.into)
        if si is None or out[si].kind == "river" or not out[si].wet.any():
            continue
        sb = out[si]
        rr = slice(max(rb.win[0].start, sb.win[0].start), min(rb.win[0].stop, sb.win[0].stop))
        cc = slice(max(rb.win[1].start, sb.win[1].start), min(rb.win[1].stop, sb.win[1].stop))
        if rr.start >= rr.stop or cc.start >= cc.stop:
            continue
        ra = (slice(rr.start - rb.win[0].start, rr.stop - rb.win[0].start),
              slice(cc.start - rb.win[1].start, cc.stop - rb.win[1].start))
        sa = (slice(rr.start - sb.win[0].start, rr.stop - sb.win[0].start),
              slice(cc.start - sb.win[1].start, cc.stop - sb.win[1].start))
        both = rb.wet[ra] & sb.wet[sa]
        if not both.any():
            continue
        river_high = rb.surface[ra] > float(sb.level) + FREEBOARD
        rw, sw = out[ri].wet.copy(), sb.wet.copy()
        rw[ra] &= ~(both & ~river_high)
        sw[sa] &= ~(both & river_high)
        out[ri] = dataclasses.replace(out[ri], wet=rw)
        out[si] = dataclasses.replace(sb, wet=sw)
    return out


def sync(t: T.Terrain, cache: dict | None = None) -> Water:
    """Every water body of ``t`` worked out from the heights as drawn; each stamp's ``keep`` is set (no plants in the
    water and ``BANK_REACH`` round it). ``cache`` = a dict the caller keeps: with nothing changed (``t.version``) it
    returns the last ``Water`` at once, and after a change only the bodies whose settings or the heights that decide
    them changed are worked out again (a brush dab away from every body: none)."""
    if cache is not None:
        same_t = cache.get("t") is not None and cache["t"]() is t
        if not same_t:
            cache.clear()
            cache["t"] = weakref.ref(t)
            cache["bodies"] = {}
        elif cache.get("version") == t.version and cache.get("water") is not None:
            return cache["water"]
    old = cache["bodies"] if cache is not None else {}
    new = {}
    out = []
    for st in _bodies(t):
        key = (st.KIND, repr(st.to_data()))
        if isinstance(st, River):                    # its words read the ground as drawn along its path
            P = st._P()
            L = _arc(P)
            ss = np.linspace(0.0, L[-1], max(int(L[-1] / max(t.step, 0.25)) + 1, 2))
            key += (t._bilinear(t.base, np.interp(ss, L, P[:, 0]), np.interp(ss, L, P[:, 1])).tobytes(),)
        prev = old.get(st.id)
        if prev is not None and prev[0] == key and prev[1] is not None and prev[2] is not None \
                and t.h[prev[1]].shape == prev[2].shape and np.array_equal(t.h[prev[1]], prev[2]):
            body = prev[3]
            new[st.id] = prev
        else:
            body, deciding = _lake(t, st) if isinstance(st, Lake) else _shaped(t, st)
            new[st.id] = (key, deciding, None if deciding is None else t.h[deciding].copy(), body)
            st._keep = _Keep(t, body)
            if isinstance(st, Lake):
                if body.wet.any():
                    x0, y0, x1, y1 = t.win_rect(body.win)
                    st._bbox = (x0 - BANK_REACH, y0 - BANK_REACH, x1 + BANK_REACH, y1 + BANK_REACH)
                else:
                    st._bbox = None
        if getattr(st, "_keep", None) is None:       # a stamp object made again (undo, a store read) with the same id
            st._keep = _Keep(t, body)
        out.append(body)
    out = _share(t, out)
    w = Water(out, t.version, t.step)
    w.warnings = [s for b in out for s in b.warnings] + _between(t, out)
    if cache is not None:
        cache["version"], cache["water"], cache["bodies"] = t.version, w, new
    return w


# --------------------------------------------------------------------------------------------------------- meshes

def surface_mesh(t: T.Terrain, b: Body):
    """A body's water mesh: (points n x 3 float32, triangles m x 3 int32, attributes). The grid's cells that touch a
    wet point, at the water's surface: a lake's and a river's shore is where it goes under the ground (the cells past
    it are hidden by the ground); a pond's is cut along its outline (``EDGE_OVER`` past it, under its bank) – no
    stair of cells. Triangles turn counter-clockwise seen from above. Attributes per point: ``fr_depth`` (m, surface −
    ground, ≥ 0) for the colour and the see-through; a river's also ``fr_flow`` (n x 2: s along it, n across)."""
    X, Y = t.grid(b.win)
    h = t.h[b.win].astype(np.float64)
    S_ = b.surface.astype(np.float64)
    ny, nx = b.wet.shape
    if ny < 2 or nx < 2 or not b.wet.any():
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), {"fr_depth": np.zeros(0, np.float32)}
    cell = b.wet[:-1, :-1] | b.wet[1:, :-1] | b.wet[:-1, 1:] | b.wet[1:, 1:]
    if b.outline is not None:
        f = EDGE_OVER - _signed(X, Y, b.outline)           # > 0: keep (inside the outline + EDGE_OVER)
    else:
        f = np.ones(b.wet.shape)
    keep = f > 0
    c0, c1, c2, c3 = keep[:-1, :-1], keep[:-1, 1:], keep[1:, 1:], keep[1:, :-1]
    full = cell & c0 & c1 & c2 & c3
    part = cell & ~full & (c0 | c1 | c2 | c3)
    # points: every grid point a full cell uses, then the crossings of the partial cells
    used = np.zeros(b.wet.shape, bool)
    for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0)):
        used[dj:ny - 1 + dj, di:nx - 1 + di] |= full
    pj, pi = np.nonzero(part)
    for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0)):
        used[pj + dj, pi + di] |= keep[pj + dj, pi + di]
    idx = -np.ones(b.wet.shape, np.int64)
    idx[used] = np.arange(int(used.sum()))
    gx, gy, gz, gh = list(X[used]), list(Y[used]), list(S_[used]), list(h[used])
    n0 = len(gx)
    j, i = np.nonzero(full)
    a, bb, c, d = idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]
    tris = [np.stack([a, bb, c], 1), np.stack([a, c, d], 1)]
    extra = []
    cross_id = {}

    def cross(p, q):                   # p kept, q not: the point where f = 0 on the edge p-q
        key = (p, q) if p < q else (q, p)
        v = cross_id.get(key)
        if v is None:
            (jp, ip), (jq, iq) = divmod(p, nx), divmod(q, nx)
            u = f[jp, ip] / (f[jp, ip] - f[jq, iq])
            gx.append(X[jp, ip] + u * (X[jq, iq] - X[jp, ip]))
            gy.append(Y[jp, ip] + u * (Y[jq, iq] - Y[jp, ip]))
            gz.append(S_[jp, ip] + u * (S_[jq, iq] - S_[jp, ip]))
            gh.append(h[jp, ip] + u * (h[jq, iq] - h[jp, ip]))
            v = cross_id[key] = n0 + len(cross_id)
        return v

    for jj, ii in zip(pj.tolist(), pi.tolist()):
        corners = [(jj, ii), (jj, ii + 1), (jj + 1, ii + 1), (jj + 1, ii)]
        flat = [cj * nx + ci for cj, ci in corners]
        k = [bool(keep[cj, ci]) for cj, ci in corners]
        if k == [True, False, True, False] or k == [False, True, False, True]:     # a saddle: two corner triangles
            for m in range(4):
                if k[m]:
                    pv, nv = flat[m - 1], flat[(m + 1) % 4]
                    extra.append((cross(flat[m], pv), int(idx[corners[m]]), cross(flat[m], nv)))
            continue
        poly = []
        for m in range(4):
            p, q = flat[m], flat[(m + 1) % 4]
            if k[m]:
                poly.append(int(idx[corners[m]]))
            if k[m] != k[(m + 1) % 4]:
                poly.append(cross(p, q) if k[m] else cross(q, p))
        for m in range(1, len(poly) - 1):
            extra.append((poly[0], poly[m], poly[m + 1]))
    if extra:
        tris.append(np.asarray(extra, np.int64))
    F = np.concatenate(tris).astype(np.int32) if tris else np.zeros((0, 3), np.int32)
    V = np.stack([np.asarray(gx), np.asarray(gy), np.asarray(gz)], 1)
    attrs = {"fr_depth": np.clip(np.asarray(gz) - np.asarray(gh), 0.0, None).astype(np.float32)}
    if b.kind == "river":
        st = t.stamp(b.id)
        if isinstance(st, River):
            s, n = st.flow(V[:, 0], V[:, 1])
            attrs["fr_flow"] = np.stack([s, n], 1).astype(np.float32)
    return V.astype(np.float32), F, attrs


def bank_height(t: T.Terrain, water: Water, shore: "Shore | None" = None, reach: float = WET_REACH) -> np.ndarray:
    """Per grid point: the height above the nearest water's surface (m; negative = under water by that much) – the
    terrain tiles' attribute ``fr_wb`` the ground's wet band reads (wet where it is under the band: ``STILL_BAND`` for
    still water, the sea's set-up + R2 at its shore). Far from any water (more than ``reach`` sideways) it is ``FAR``.
    The sea counts where ``shore.sea`` says (its mask: a dry hollow behind a dune stays dry), and dry ground lower than
    a water's level next to it (past a pond's berm on a hillside) reads ``FAR`` too: dry stays dry (DESIGN 5.7)."""
    out = np.full(t.shape, FAR, np.float32)
    wet_all = np.zeros(t.shape, bool)
    k = max(int(math.ceil(reach / t.step)), 1)
    layers = [(b.win, b.wet, b.surface) for b in water.bodies if b.wet.any()]
    if shore is not None and shore.sea.any():
        rr = np.flatnonzero(shore.sea.any(1))
        cc = np.flatnonzero(shore.sea.any(0))
        win = (slice(int(rr[0]), int(rr[-1]) + 1), slice(int(cc[0]), int(cc[-1]) + 1))
        layers.append((win, shore.sea[win], np.full(shore.sea[win].shape, float(shore.level))))
    for bwin, bwet, bsurf in layers:
        rows, cols = bwin
        win = _grow_win(t, bwin, k)
        wet = np.zeros((win[0].stop - win[0].start, win[1].stop - win[1].start), bool)
        surf = np.zeros(wet.shape)
        r0, c0 = rows.start - win[0].start, cols.start - win[1].start
        wet[r0:r0 + bwet.shape[0], c0:c0 + bwet.shape[1]] = bwet
        surf[r0:r0 + bwet.shape[0], c0:c0 + bwet.shape[1]] = bsurf
        wet_all[win] |= wet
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
    out[~wet_all & (out < 0.0)] = FAR
    return out


# ----------------------------------------------------------------------------------------------- the bodies' seas

def fetch(b: Body, toward_deg: float, step: float) -> float:
    """The longest stretch of open water the wind blows over (m): the wet points' extent along the wind."""
    j, i = np.nonzero(b.wet)
    if not len(i):
        return 0.0
    a = math.radians(toward_deg)
    along = (i * math.cos(a) + j * math.sin(a)) * step
    return float(along.max() - along.min() + step)


def spec_of(b: Body, stamp, bft: float, toward_deg: float, step: float) -> S.Spec:
    """The body's own sea – one sea: a ``core/sea.Spec`` the app's water shader draws as it draws the sea. A lake /
    pond: the wind sea at Beaufort ``bft`` over its fetch (``sea.wind_sea``); a river: the same over its width, with
    its flow (Manning) as the current along its mean direction. Fresh water's colours, no white caps."""
    f = max(fetch(b, toward_deg, step), 5.0)
    if isinstance(stamp, River):
        f = max(stamp.width, 5.0)
    hs, tp, gamma = S.wind_sea(bft, f)
    cur = (0.0, 0.0)
    if isinstance(stamp, River):        # one mean current: a bend needs the shader's flow coordinates (DESIGN S3)
        cur = (stamp.speed(), stamp.toward())
    return S.Spec(hs=hs, tp=tp, gamma=gamma, toward=toward_deg, depth=0.0, current=cur, foam=0.0,
                  colours=water_kinds.colours(getattr(stamp, "look", "")) or FRESH, wind_bft=float(bft))


# ------------------------------------------------------------------------------------------------- the sea's shore

def runup(hs: float, tp: float, beta: float) -> tuple[float, float, float]:
    """(R2 %, set-up, swash) m on a beach of slope ``beta`` (tan) – Stockdon et al. 2006, Coastal Engineering 53(7),
    eq. 18–19 (H0 ~ Hs, L0 = g Tp² / 2π); a very flat beach (Iribarren < 0.3): R2 = 0.043 sqrt(H0 L0)."""
    if hs <= 0 or tp <= 0:
        return 0.0, 0.0, 0.0
    beta = max(float(beta), 0.0)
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
    """What the Sea lane needs from the terrain at the sea (0597's ``INTERFACE-0571.md`` §2–3), on the terrain's grid:
    ``sea`` = points under the sea's still ``level`` connected to the ground's edge (the open sea); ``dry_below`` =
    points under that level the sea cannot reach (a hollow behind a dune); ``band`` = the sea's points shallower than
    half the longest row's wavelength (at least ``BAND_L0`` / 2) plus the run-up zone up the beach (dry ground up to
    set-up + R2 above the level, next to the sea); ``offshore`` = the band's seaward edge (where the maps start);
    ``line`` = shore points (sea next to dry); ``slope`` = the beach slope (tan) at each ``line`` point, in the order of
    ``np.nonzero(line)``; ``beta`` = their median; ``r2`` / ``setup`` / ``swash`` (Stockdon, m); ``hs`` / ``tp`` = what
    they used; ``offshore_depth`` = the deepest water of the band (m); ``long_wave`` = the longest row's length (m)."""
    level: float
    sea: np.ndarray
    dry_below: np.ndarray
    band: np.ndarray
    offshore: np.ndarray
    line: np.ndarray
    slope: np.ndarray
    beta: float
    r2: float
    setup: float
    swash: float
    hs: float
    tp: float
    offshore_depth: float
    long_wave: float
    warnings: list


BAND_L0 = 20.0          # m: the band reaches at least to the depth where a 20 m wave feels the bottom (0597)


def _dominant_tp(spec: S.Spec) -> float:
    sy = S.systems(spec)
    return max(sy, key=lambda r: r[0])[1] if sy else spec.tp


WALL = 0.5                          # a slope at the water steeper than this (27 degrees) is a wall: the run-up's formula is
                                    # one for beaches; a quay's wall (2 … 6) gave 7 m of it on a calm day, all of the quay wet


def shore(t: T.Terrain, level: float, spec: S.Spec) -> Shore:
    """The sea's shore on the terrain at the sea's still ``level`` (the one ``fr_waterline_z`` – 0631 keeps no sea
    level of its own) for the sea ``spec``. Run-up from the whole sea's Hs and the strongest system's Tp on the median
    beach slope at the waterline."""
    level = _num(level, "The sea's level")
    low = t.h < level - LEVEL_TOL
    edge = np.zeros_like(low)
    edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
    sea = flood(low, edge & low)
    dry_below = low & ~sea
    depth = np.where(sea, level - t.h, 0.0)
    rows = S.sines(spec)
    kmin = min((r[3] for r in rows if r[0] > 0), default=0.0)
    long_wave = 2 * math.pi / kmin if kmin > 0 else 0.0
    feel = max(long_wave, BAND_L0) / 2.0
    dry = ~sea
    nb = np.zeros_like(sea)
    nb[1:] |= dry[:-1]
    nb[:-1] |= dry[1:]
    nb[:, 1:] |= dry[:, :-1]
    nb[:, :-1] |= dry[:, 1:]
    line = sea & nb
    gy, gx = np.gradient(t.h.astype(np.float64), t.step)
    slope = np.hypot(gx, gy)[line]
    beach = slope[slope <= WALL]                      # (a quay's wall is no beach: 0863c)
    beta = float(np.median(beach)) if beach.size else 0.0
    hs, tp = S.hs_total(spec), _dominant_tp(spec)
    r2, setup, swash = runup(hs, tp, beta)
    wet_band = sea & (depth < feel)
    # the run-up zone: dry ground below set-up + R2, reached from the sea over such ground
    up = (~sea) & (t.h < level + setup + r2) & ~dry_below
    runup_zone = flood(up | sea, sea) & up
    band = wet_band | runup_zone
    deep = sea & ~wet_band
    nd = np.zeros_like(sea)
    nd[1:] |= deep[:-1]
    nd[:-1] |= deep[1:]
    nd[:, 1:] |= deep[:, :-1]
    nd[:, :-1] |= deep[:, 1:]
    off_d = float(depth[wet_band].max()) if wet_band.any() else 0.0
    if deep.any():                                   # where the band meets deeper water: its seaward line
        offshore = wet_band & nd
    else:                                            # the ground's edge is the band's seaward end: its deep part only
        offshore = wet_band & edge & (depth >= 0.75 * off_d)
    warn = []
    if dry_below.any():
        warn.append(f"{int(round(dry_below.sum() * t.step ** 2))} m² of ground lies below the sea's level but out of "
                    "its reach (behind higher ground): the sea is drawn there today")
    off = off_d
    if sea.any() and not deep.any() and off < 0.5 * feel:
        warn.append(f"the ground's edge is shallower ({off:.1f} m) than the waves feel ({feel:.1f} m): the waves start "
                    "in shallow water")
    if not sea.any():
        warn.append("the sea does not reach the ground: no shore")
    return Shore(level, sea, dry_below, band, offshore, line, slope, beta, r2, setup, swash, hs, tp, off, long_wave,
                 warn)
