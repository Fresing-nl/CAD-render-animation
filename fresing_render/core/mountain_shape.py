"""Mountains (task 1035a): the shape and the cover below the 30 m of the height data. **No Blender, no network.**
Hand-over note: ``tasks/1035/a-API.md``. The kinds and their numbers: ``core/mountain_kinds``.

``Shape(measured, kind, lat, …)`` holds what is worked out once for the whole land that was measured (slopes, ridges, where
stones fall, the map's cliffs, ridges and peaks). Everything else is asked **at points**, so the square, the far land and
a wall's pieces read the same land:

- ``height(x, y, spacing)`` – the measured heights with ridges, gullies that run downhill, spurs and rock layers added.
  Details finer than ``spacing`` stay out. **At every measured point it is at most ``OFF`` = 2 m from what was measured**
  (only a peak whose height the map gives may be higher), and where the measured land is flat nothing is added.
- ``cover(x, y, z, …)`` – how much of a point is rock, scree, turf, soil, snow, ice, and how thick wood and dwarf shrubs
  may stand there.
- ``square(rect, step)`` – both on a grid, with the streams and the walls: what a terrain is filled with.
- ``rock(p)`` – how far a wall's rock stands out at a point in space: layers, blocks, cracks.

How the gullies are made: stripes across the slope whose direction is the slope's own, each finer set following the slope
the coarser one left – so branches run into gullies and never uphill or side by side with the grid.
"""

from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from . import mountain_kinds as MK

OFF = 2.0                   # m: the most a measured point is missed by
_KEEP = 1.5                # … what the shape itself allows (the rest: the grid between the points, rounding)
FLAT = (7.0, 20.0)          # deg of the measured land: up to the first nothing is added, from the second on all of it
SCREE_CELL = 15.0           # m: the grid on which stones fall
LAYERS = ("rock", "scree", "turf", "soil", "snow", "ice")
_CHUNK = 32_000
_THREADS = 4


class MountainError(ValueError):
    """What cannot be made, in one plain sentence."""


# ------------------------------------------------------------------------------------------------------ small maths

def smooth(a, b, v):
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _hash(i, j, k=0, seed=0):
    """A number 0 … 1 for whole numbers, the same on every computer."""
    h = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + np.asarray(k, np.int64) * 2147483647
         + int(seed) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2654435761) & 0xFFFFFFFF
    return ((h ^ (h >> 15)) & 0xFFFFFF) / 16777215.0


def noise(x, y, size, seed=0, octaves=1, gain=0.5):
    """Smooth noise -1 … 1 at points, ``size`` m its largest wave."""
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        u, v = np.asarray(x, float) / size + 17.3 * o, np.asarray(y, float) / size - 9.1 * o
        i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
        u, v = u - i, v - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a = _hash(i, j, o, seed) * (1 - u) + _hash(i + 1, j, o, seed) * u
        b = _hash(i, j + 1, o, seed) * (1 - u) + _hash(i + 1, j + 1, o, seed) * u
        out = out + amp * (2.0 * (a * (1 - v) + b * v) - 1.0)
        tot += amp
        amp *= gain
        size = size * 0.5
    return out / tot


def _planes(u, v, seed):
    """-1 … 1 at points: a value by chance at every corner of a grid, and flat between them (two triangles a cell)."""
    i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    u, v = u - i, v - j
    a, b, c, d = _hash(i, j, 0, seed), _hash(i + 1, j, 0, seed), _hash(i + 1, j + 1, 0, seed), _hash(i, j + 1, 0, seed)
    one = np.where(u > v, a + (b - a) * u + (c - b) * v, a + (c - d) * u + (d - a) * v)
    two = np.where(u + v < 1.0, a + (b - a) * u + (d - a) * v, c + (d - c) * (1.0 - u) + (b - c) * (1.0 - v))
    return 2.0 * np.where(_hash(i, j, 1, seed) > 0.5, one, two) - 1.0


def facets(x, y, size, seed=0):
    """-1 … 1: flat faces about ``size`` m across that meet in straight, sharp edges, as rock breaks (``noise`` is cloth)."""
    u, v = x / size, y / size
    return _planes(u + 0.33 * _planes(u + 0.5, v + 0.5, seed + 1), v + 0.33 * _planes(u + 0.5, v + 0.5, seed + 2), seed)


def _parts(fn, n, *arrays):
    """``fn`` over long arrays in pieces, side by side (numpy lets go of Python meanwhile)."""
    if n <= _CHUNK:
        return fn(*arrays)
    cut = [slice(a, min(a + _CHUNK, n)) for a in range(0, n, _CHUNK)]
    with ThreadPoolExecutor(_THREADS) as pool:
        got = list(pool.map(lambda c: fn(*(None if a is None else a[c] for a in arrays)), cut))
    if isinstance(got[0], tuple):
        return tuple(np.concatenate(g) for g in zip(*got))
    if isinstance(got[0], dict):
        return {k: np.concatenate([g[k] for g in got]) for k in got[0]}
    return np.concatenate(got)


def _to_lines(x, y, lines):
    """(m to the nearest of ``lines``, which side: + left of the way it runs, how far along it) at points."""
    best, side, along = np.full(x.shape, 1e9), np.ones(x.shape), np.zeros(x.shape)
    for q in lines:
        run = 0.0
        for (ax, ay), (bx, by) in zip(q[:-1], q[1:]):
            dx, dy = bx - ax, by - ay
            ln = math.hypot(dx, dy)
            if ln < 1e-6:
                continue
            t = np.clip(((x - ax) * dx + (y - ay) * dy) / ln ** 2, 0.0, 1.0)
            ox, oy = x - ax - t * dx, y - ay - t * dy
            d = np.sqrt(ox * ox + oy * oy)
            w = d < best
            best = np.where(w, d, best)
            side = np.where(w, np.where(dx * (y - ay) - dy * (x - ax) >= 0, 1.0, -1.0), side)
            along = np.where(w, run + t * ln, along)
            run += ln
    return best, side, along


# ------------------------------------------------------------------------------------------------ the measured heights

@dataclass
class Measured:
    """Heights as they were measured: ``z`` (rows south to north, columns west to east; m), its first point at (``x0``,
    ``y0``) m from the place's middle, ``step`` m from point to point (30 for the world's data). More than the square: at
    least 4 points all round, and as far out as the far land shall follow. ``ice``: cells the map calls glacier."""
    z: np.ndarray
    x0: float
    y0: float
    step: float = 30.0
    ice: np.ndarray | None = None

    def __post_init__(self):
        self.z = np.asarray(self.z, float)
        if self.z.ndim != 2 or min(self.z.shape) < 5:
            raise MountainError("These heights are too few to make a mountain from: at least 5 x 5 points")
        if not np.isfinite(self.z).all():
            raise MountainError("These heights have holes: fill them in first")
        if not self.step > 0:
            raise MountainError("The points of these heights lie on one another")

    @property
    def rect(self) -> tuple:
        return (self.x0, self.y0, self.x0 + (self.z.shape[1] - 1) * self.step, self.y0 + (self.z.shape[0] - 1) * self.step)

    def _cell(self, x, y):
        ny, nx = self.z.shape
        u, v = (np.asarray(x, float) - self.x0) / self.step, (np.asarray(y, float) - self.y0) / self.step
        i, j = np.clip(np.floor(u).astype(np.int64), 0, nx - 2), np.clip(np.floor(v).astype(np.int64), 0, ny - 2)
        return j, i, np.clip(u - i, 0.0, 1.0), np.clip(v - j, 0.0, 1.0)

    def grid(self, a, x, y, how="exact"):
        """The grid ``a`` at points: ``exact`` goes through its numbers (smooth between), ``soft`` near them (twice as
        smooth) with its slopes and bends: (z, zx, zy, zxx, zxy, zyy); ``line`` = straight between."""
        j, i, u, v = self._cell(x, y)
        ny, nx = a.shape
        if how == "line":
            i1, j1 = i + 1, j + 1
            return (a[j, i] * (1 - u) + a[j, i1] * u) * (1 - v) + (a[j1, i] * (1 - u) + a[j1, i1] * u) * v
        if how == "exact":
            def w(t):
                return (((-0.5 * t + 1.0) * t - 0.5) * t, (1.5 * t - 2.5) * t * t + 1.0, ((-1.5 * t + 2.0) * t + 0.5) * t,
                        (0.5 * t - 0.5) * t * t)
            wu, wv = w(u), w(v)
            out = 0.0
            for q in range(4):
                jj = np.clip(j + q - 1, 0, ny - 1)
                out = out + wv[q] * sum(wu[p] * a[jj, np.clip(i + p - 1, 0, nx - 1)] for p in range(4))
            return out

        def b(t):
            s = 1.0 - t
            return ((s * s * s / 6, (3 * t * t * t - 6 * t * t + 4) / 6, (3 * s * s * s - 6 * s * s + 4) / 6, t * t * t / 6),
                    (-0.5 * s * s, 1.5 * t * t - 2 * t, -1.5 * s * s + 2 * s, 0.5 * t * t),
                    (s, 3 * t - 2, 3 * s - 2, t))
        (bu, du, cu), (bv, dv, cv) = b(u), b(v)
        z = zx = zy = xx = xy = yy = 0.0
        for q in range(4):
            jj = np.clip(j + q - 1, 0, ny - 1)
            r = rd = rc = 0.0
            for p in range(4):
                g = a[jj, np.clip(i + p - 1, 0, nx - 1)]
                r, rd, rc = r + bu[p] * g, rd + du[p] * g, rc + cu[p] * g
            z, zx, xx = z + bv[q] * r, zx + bv[q] * rd, xx + bv[q] * rc
            zy, xy, yy = zy + dv[q] * r, xy + dv[q] * rd, yy + cv[q] * r
        s = self.step
        return z, zx / s, zy / s, xx / s ** 2, xy / s ** 2, yy / s ** 2


# --------------------------------------------------------------------------------------------------------- the land

@dataclass
class Square:
    """The land on a grid: ``h`` heights, ``cover`` {layer: share, adding up to 1}, ``wood`` / ``dwarf`` 0 … 1 how thick
    they may stand, ``wet`` 0 … 1, ``bed`` the rock layer's place (m), ``slope`` deg, ``wall`` 0 … 1 where the rock stands as
    a wall. ``streams``: [{id, line [(x, y, z)], width, area}] from the spring down."""
    rect: tuple
    step: float
    h: np.ndarray
    cover: dict
    wood: np.ndarray
    dwarf: np.ndarray
    wet: np.ndarray
    slope: np.ndarray
    wall: np.ndarray
    streams: list
    notes: list = field(default_factory=list)
    off: np.ndarray | None = None       # 1 = something else stands, runs or flows here: no rock piece, no boulder

    def keep_clear(self, off) -> None:
        """``off`` (0 … 1, on this grid) = roads, rails, houses, yards, water with the room they need: no rock wall and no boulder there."""
        off = np.clip(np.asarray(off, float), 0.0, 1.0)
        if off.shape != self.h.shape:
            raise MountainError("The ground to keep clear is not on the square's grid")
        self.off = off if self.off is None else np.maximum(off, self.off)
        self.wall = self.wall * (1.0 - self.off)
        self.cover = dict(self.cover)
        for name in ("rock", "scree"):                               # … and no paint of them either
            self.cover["turf"] = self.cover["turf"] + self.cover[name] * self.off
            self.cover[name] = self.cover[name] * (1.0 - self.off)
        self.wood, self.dwarf = self.wood * (1.0 - self.off), self.dwarf * (1.0 - self.off)

    @property
    def xy(self):
        ny, nx = self.h.shape
        return self.rect[0] + np.arange(nx) * self.step, self.rect[1] + np.arange(ny) * self.step

    def at(self, a, x, y):
        """A grid of the square at points, straight between its own."""
        ny, nx = a.shape
        u, v = (np.asarray(x) - self.rect[0]) / self.step, (np.asarray(y) - self.rect[1]) / self.step
        i, j = np.clip(np.floor(u).astype(np.int64), 0, nx - 2), np.clip(np.floor(v).astype(np.int64), 0, ny - 2)
        u, v = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v


class Shape:
    """One mountain land. ``above_sea``: m to add to ``measured.z`` to get the height above the sea (snow and tree line).
    ``month`` 1 … 12. ``cliffs``: [(line [(x, y)], height m or None)] with the **high side on the left** of the way it runs
    (as the open map draws them); ``ridges``: lines; ``peaks``: [(x, y, height in the measure of ``z`` or None)];
    ``seed``: the same number, the same land."""

    def __init__(self, measured: Measured, kind="high_alps", lat: float = 46.5, month: float = 7.0, seed: int = 1, above_sea: float = 0.0,
                 cliffs=(), ridges=(), peaks=(), strength: float = 1.0, sea: float | None = None):
        self.m, self.k, self.lat, self.month, self.seed = measured, MK.kind(kind), float(lat), float(month), int(seed)
        self.above, self.strength, self.sea = float(above_sea), float(strength), sea
        self.notes: list = []
        self.cliffs = [(np.asarray(q, float), None if h is None else float(h)) for q, h in cliffs if len(q) >= 2]
        self.ridges = [np.asarray(q, float) for q in ridges if len(q) >= 2]
        self._pin(peaks)
        k = self.k
        self.tree = MK.tree_line(k, lat)
        self.snow = MK.snow_line(k, lat, month)
        self.sun = -1.0 if lat >= 0 else 1.0                     # which side the sun is: south (-y) in the northern half
        d, a = math.radians(k.dip[0]), math.radians(k.dip[1])
        # the layers' own axes: up through them, along them (level), down them
        dx, dy = math.sin(a), math.cos(a)
        self.axes = np.array([(dy, -dx, 0.0), (dx * math.cos(d), dy * math.cos(d), -math.sin(d)), (dx * math.sin(d), dy * math.sin(d), math.cos(d))])
        t = np.array([b[0] for b in k.beds] or [10.0], float)
        self.bed_top = np.cumsum(t)
        self.bed_hard = np.array([b[1] for b in k.beds] or [0.5], float)
        self._falls()
        ny, nx = measured.z.shape
        X, Y = np.meshgrid(measured.x0 + np.arange(nx) * measured.step, measured.y0 + np.arange(ny) * measured.step)
        raw = _parts(lambda x, y: self._raw(x, y, np.zeros_like(x)), X.size, X.ravel(), Y.ravel()).reshape(ny, nx)
        self.over = raw - np.clip(raw, -_KEEP, _KEEP)            # what is too much at the measured points: taken off again

    # ---- once for the land
    def _pin(self, peaks) -> None:
        self.peaks = []
        for x, y, h in peaks:
            x0, y0, x1, y1 = self.m.rect
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            here = float(self.m.grid(self.m.z, np.array([x]), np.array([y]))[0])
            if h is None:
                h = here + 3.0 * self.k.crest
            if abs(h - here) > 40.0:
                self.notes.append(f"The map's peak at {x:.0f}, {y:.0f} is {h - here:+.0f} m from the measured land: left as measured")
                continue
            self.peaks.append((float(x), float(y), float(h) - here))

    def _falls(self) -> None:
        """Where stones that fall off the walls come to lie, on a grid of ``SCREE_CELL``."""
        m, k = self.m, self.k
        c = SCREE_CELL if m.step > SCREE_CELL else m.step
        x0, y0, x1, y1 = m.rect
        nx, ny = max(int((x1 - x0) / c) + 1, 5), max(int((y1 - y0) / c) + 1, 5)
        X, Y = np.meshgrid(x0 + np.arange(nx) * c, y0 + np.arange(ny) * c)
        z, zx, zy, *_ = m.grid(m.z, X, Y, "soft")
        slope = np.degrees(np.arctan(np.sqrt(zx * zx + zy * zy)))
        src = smooth(k.wall - 9.0, k.wall + 1.0, slope + 4.0 * noise(X, Y, 90.0, self.seed + 5)) if k.scree > 0 else np.zeros_like(z)
        keep = smooth(16.0, 30.0, slope) * (1.0 - 0.5 * src)
        p = np.pad(z, 1, "edge")
        w = []
        lie = smooth(41.0, 33.0, slope)                                          # out of the gully they spread to a fan
        for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            drop = np.maximum(z - p[1 + dj:ny + 1 + dj, 1 + di:nx + 1 + di], 0.0) / (1.4142 if dj and di else 1.0)
            w.append((dj, di, drop * drop * (1.0 - lie) + 9.0 * np.sqrt(drop) * lie))
        tot = sum(q[2] for q in w) + 1e-9
        s = src.copy()
        for _ in range(int(500 / c)):
            out = s * keep * 0.985
            q = np.zeros((ny + 2, nx + 2))
            for dj, di, v in w:
                q[1 + dj:ny + 1 + dj, 1 + di:nx + 1 + di] += out * v / tot
            s = src + q[1:-1, 1:-1]
        self._top = None
        self._margin = None
        self.fall = np.log1p(0.5 * s + 0.5 * _blur(s, 1))
        self._fm = Measured(self.fall, x0, y0, c)

    # ---- the shape
    def _raw(self, x, y, spacing):
        """What is added to the measured heights at points, before the measured points are looked after."""
        k, m, seed = self.k, self.m, self.seed
        _z, gx, gy, xx, xy, yy = m.grid(m.z, x, y, "soft")
        s = np.sqrt(gx * gx + gy * gy)
        deg = np.degrees(np.arctan(s))
        go = smooth(*FLAT, deg)
        some = smooth(FLAT[0] * 0.6, FLAT[1], deg)
        ice = self._ice(x, y)
        st = m.step
        # ---- ridges: the soft land bends down across them; the crest runs where the slope across is nothing
        h = np.sqrt(((xx - yy) / 2) ** 2 + xy * xy)
        low, high = (xx + yy) / 2 - h, (xx + yy) / 2 + h
        a = 0.5 * np.arctan2(2 * xy, xx - yy)                     # the way it bends most upwards …
        cx, cy = -np.sin(a), np.cos(a)                            # … and most downwards
        out = 0.0
        if k.crest > 0:
            off = (gx * cx + gy * cy) / np.minimum(low, -1e-6)
            bend = np.clip(-low - 0.0035, 0.0, 0.05)
            out = out + k.crest * bend * ((0.31 if k.ice else 0.24) * st * st) * np.clip(1.0 - np.abs(off) / (0.95 * st), 0, 1) ** 2 * smooth(3.0, 14.0, deg + 700.0 * bend)
        off = -(gx * -cy + gy * cx) / np.maximum(high, 1e-6)      # and the valley lines, a little
        bend = np.clip(high - 0.004, 0.0, 0.05)
        out = out - 0.55 * bend * (0.24 * st * st) * np.clip(1.0 - np.abs(off) / (0.8 * st), 0, 1) ** 2 * go * (1.0 - ice)
        # ---- gullies and spurs
        big = 0.85 + 1.35 * noise(x, y, 260.0, seed + 11, 3)
        wx, wy = noise(x, y, 160.0, seed + 12), noise(x, y, 160.0, seed + 13)
        fall = m_line(self._fm, x, y)
        scree = self._scree(deg, fall)
        soft = 1.0 - smooth(k.soil[0] - 4.0, k.soil[1], deg)      # under turf the shapes are drawn softer
        much = np.clip(big, 0.12, 2.0) * go * (1.0 - 0.5 * soft) * (1.0 - 0.85 * scree) * (1.0 - ice)
        px, py = gx.copy(), gy.copy()
        steep = np.minimum(s, 1.7)
        for n, (size, cut) in enumerate(zip(k.gully, k.cut)):
            seen = smooth(2.0, 3.6, size / np.maximum(spacing, 0.1))
            if not seen.any():
                break
            q = np.sqrt(px * px + py * py) + 1e-9
            sx, sy = -py / q, px / q
            c, sn = _stripes(x + 0.16 * size * wx, y + 0.16 * size * wy, sx, sy, size, seed + 20 + n)
            f = np.abs(np.arctan2(sn, c)) / math.pi               # 0 on the spur, 1 in the gully
            f = np.sqrt(f * f + 0.004)                            # (a spur is not a knife)
            e = k.vee
            amp = seen * cut * size * steep * much * (1.0 if n == 0 else np.clip(0.7 + 1.3 * noise(x, y, 2.6 * size, seed + 14 + n, 2), 0.05, 1.7))
            out = out + amp * (0.9 - 2.0 * f ** e)
            way = np.where(sn >= 0, -1.0, 1.0) * 2.0 * e * f ** (e - 1.0) * 2.0 / size * amp
            px, py = px - way * sx * -1.0, py - way * sy * -1.0
        # ---- the map's own lines
        for q, tall in self.cliffs:
            d, side, _al = _to_lines(x, y, [q])
            r = 26.0
            t = np.where(d < r, side * d, np.nan)
            if tall is None:
                tall_ = np.minimum(np.maximum(s * 2 * r * 0.8, 3.0), 40.0)
            else:
                tall_ = np.minimum(tall, np.maximum(s * 2 * r * 1.1, 6.0))
            wave = 3.0 * noise(x, y, 14.0, seed + 31, 2)
            step = np.clip((np.nan_to_num(t) + wave * 0.5) / 2.2, -1, 1)
            out = out + np.where(d < r, 0.5 * tall_ * (step - np.nan_to_num(t) / r), 0.0)
        for q in self.ridges:
            d, _s, _al = _to_lines(x, y, [q])
            out = out + 5.0 * (0.4 + 0.6 * k.crest) * np.clip(1.0 - d / 24.0, 0, 1) ** 1.6 * some
        # ---- the rock's layers: hard ones stand steep, soft ones lie flat
        if k.bed_share > 0 and k.stairs:
            w = smooth(24.0, 36.0, deg) * (1.0 - 0.8 * scree) * (1.0 - ice) * np.clip(0.85 + 0.6 * noise(x, y, 210.0, seed + 41, 2), 0.2, 1.0)
            w = w * smooth(16.0, 9.0, spacing)
            if w.any():
                out = out + w * k.bed_share * self._stair(x, y, m.grid(m.z, x, y) + out)
        # ---- bare rock is broken: ribs, corners and hollows between the gullies
        crag = smooth(k.soil[0] - 2.0, k.soil[1] + 3.0, deg) * (1.0 - scree) * (1.0 - ice) * (1.0 - 0.6 * k.smooth)
        ca, sa = math.cos(math.radians(k.dip[1] + 20.0)), math.sin(math.radians(k.dip[1] + 20.0))          # (the edges keep to the rock's own directions)
        for size, tall in ((52.0, 7.5), (23.0, 4.8), (10.0, 2.4)):
            seen = smooth(2.0, 3.6, size / np.maximum(spacing, 0.1))
            if not seen.any():
                break
            u, v = x + 0.8 * _z, y - 0.8 * _z                      # (with the height: else it would run down the wall as flutes)
            out = out + seen * crag * (1.0 - 0.55 * k.bed_share) * tall * facets((u * ca + v * sa) * 1.35, v * ca - u * sa, size, seed + 45)
        # ---- unevenness of the ground itself
        seen = smooth(6.0, 3.4, spacing)
        if seen.any():
            out = out + seen * go * (1.0 - ice) * ((0.55 - 0.2 * soft) * noise(x, y, 13.0, seed + 51, 2) + 0.30 * soft * noise(x, y, 5.5, seed + 52, 2))
        return out * self.strength

    def _stair(self, x, y, z):
        """How far the layers lift or lower the slope at a height: hard ones get most of the climb."""
        thick = np.array([t for t, _h in self.k.stairs], float)
        got = thick * (0.12 + np.array([h for _t, h in self.k.stairs]) ** 1.5)
        top = np.concatenate([[0.0], np.cumsum(thick)])
        b = np.mod(self.bed(x, y, z), top[-1])
        return np.interp(b, top, np.concatenate([[0.0], np.cumsum(got * top[-1] / got.sum())])) - b

    def bed(self, x, y, z):
        """m through the rock's layers at a point (they lean and wave)."""
        a = self.axes[2]
        b = x * a[0] + y * a[1] + z * a[2] if self.k.dip[0] else np.asarray(z, float) * 1.0
        return b + self.k.fold * noise(x, y, 420.0, self.seed + 61, 2) + 0.8 * noise(x, y, 37.0, self.seed + 62)

    def ice_in(self, x, y):
        """m from the glacier's margin: > 0 on the ice (up to 1200), < 0 beside it (down to -300)."""
        if self.m.ice is None or not np.any(self.m.ice):
            return np.full(np.shape(x), -300.0)
        if self._margin is None:
            def far(mask, times):
                s = self.m.step
                d = np.where(mask, 1e6, 0.0)
                for _ in range(times):
                    q = np.pad(d, 1, mode="edge")
                    d = np.minimum.reduce([d, q[:-2, 1:-1] + s, q[2:, 1:-1] + s, q[1:-1, :-2] + s, q[1:-1, 2:] + s, q[:-2, :-2] + 1.414 * s,
                                           q[:-2, 2:] + 1.414 * s, q[2:, :-2] + 1.414 * s, q[2:, 2:] + 1.414 * s])
                return np.minimum(d, times * s)
            ice = np.asarray(self.m.ice, bool)
            self._margin = far(ice, 40) - far(~ice, 10)
        return self.m.grid(self._margin, x, y, "soft")[0]

    def field(self, x, y, deg):
        """0 … 1: a block field, large stones that frost broke off long ago, on a gentle slope."""
        n = noise(x, 0.7 * y, 75.0, self.seed + 81, 3) + 0.12 * noise(x, y, 9.0, self.seed + 82, 2)
        cut = 0.62 - 2.2 * self.k.field
        return smooth(cut, cut + 0.05, n) * smooth(7.0, 12.0, deg) * (1.0 - smooth(27.0, 33.0, deg))

    def _ice(self, x, y):
        if self.m.ice is None:
            return np.zeros(np.shape(x))
        # Break up the margin below the survey spacing. The centres of
        # mapped cells stay ice or land, even at the tip of a narrow tongue.
        fraction = self.m.grid(self.m.ice, x, y, "line")
        rim = np.flatnonzero((fraction > 0.) & (fraction < 1.))
        if len(rim):
            u, v = x[rim], y[rim]
            shift = .46*noise(u, v, 31., self.seed+411, 2) + .15*noise(u, v, 9., self.seed+412)
            fraction[rim] += shift * 4*fraction[rim]*(1-fraction[rim])
        return smooth(.38, .62, fraction)

    def _scree(self, deg, fall):
        k = self.k
        if k.scree <= 0:
            return np.zeros(np.shape(deg))
        a, b = k.scree_deg
        need = 1.95 - 1.25 * k.scree
        return smooth(a - 9.0, a, deg) * (1.0 - smooth(b, b + 7.0, deg)) * smooth(need - 0.7, need + 0.6, fall)

    def _peaks_at(self, x, y):
        out = 0.0
        for px, py, up in self.peaks:
            d = np.sqrt((x - px) ** 2 + (y - py) ** 2)
            out = out + up * np.clip(1.0 - d / 30.0, 0.0, 1.0) ** 1.5
        return out

    def height(self, x, y, spacing: float = 0.0) -> np.ndarray:
        """The land's height at points (any shape). ``spacing``: m from one point to the next, one number or one per point; what
        is too small to be drawn with that fades out."""
        x, y, far = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(spacing, float))
        shape = x.shape

        def one(u, v, w):
            m = self.m
            h = m.grid(m.z, u, v) + self._raw(u, v, w) - m.grid(self.over, u, v)
            if self.k.plates > 0.6:                               # a table's rim is level: nothing stands up over all the points around it
                h = np.minimum(h, m.grid(self._table(), u, v, "line") + 2.0 + 0.8 * noise(u, v, 30.0, self.seed + 78, 2))
            return h + self._peaks_at(u, v)
        return np.reshape(_parts(one, x.size, x.ravel(), y.ravel(), far.ravel()), shape)

    def _table(self):
        """The highest of the nine measured points around each."""
        if self._top is None:
            q = np.pad(self.m.z, 1, mode="edge")
            ny, nx = self.m.z.shape
            self._top = np.maximum.reduce([q[a:a + ny, b:b + nx] for a in range(3) for b in range(3)])
        return self._top

    # ---- what lies on it
    def cover(self, x, y, z, gx, gy, bowl=None, spacing: float = 0.0) -> dict:
        """The shares of ``LAYERS`` and ``wood``, ``dwarf``, ``slope`` at points with height ``z`` and slopes ``gx``, ``gy`` (rise per
        metre). ``bowl`` > 0 = in a hollow (m below the land around)."""
        k, seed = self.k, self.seed
        x, y, z, gx, gy = (np.asarray(v, float).ravel() for v in (x, y, z, gx, gy))
        bowl = np.zeros_like(z) if bowl is None else np.asarray(bowl, float).ravel()
        up = z + self.above
        s = np.sqrt(gx * gx + gy * gy)
        deg = np.degrees(np.arctan(s))
        north = -self.sun * -gy / np.maximum(s, 0.05) * smooth(5.0, 25.0, deg)       # 1 = looks away from the sun
        patch = noise(x, y, 60.0, seed + 71, 3)
        fine = noise(x, y, 11.0, seed + 72, 2)
        _z, mx, my, cxx, _cxy, cyy = self.m.grid(self.m.z, x, y, "soft")
        wide = np.degrees(np.arctan(np.sqrt(mx * mx + my * my)))
        ice = self._ice(x, y)
        bare = smooth(k.soil[0], k.soil[1], deg + 5.0 * patch + 4.0 * fine)
        high = smooth(self.tree + 250.0, self.tree + 900.0, up + 120.0 * patch) if self.lat and k.snow > 0 else 0.0
        if k.ice:
            # Thin soil on convex, wind-scoured shoulders above the wood.
            exposure = smooth(self.tree-80., self.tree+510., up + 115.*patch)
            high = np.maximum(high, exposure)
            bare = np.maximum(bare, exposure*smooth(9., 29., wide + 5.*fine))   # turf ends in the cold
        fall = m_line(self._fm, x, y)
        scree = self._scree(wide + 3.0 * fine, fall + 0.45 * patch + 0.04 * np.clip(bowl, -8, 8))
        scree = scree * (1.0 - smooth(k.scree_deg[1] + 3.0, k.scree_deg[1] + 9.0, deg))
        if self.m.ice is not None:                               # what the ice left a short while ago has no turf yet
            aside = self.ice_in(x, y) + 35.0 * patch + 12.0 * fine
            scree = np.maximum(scree, smooth(-200.0, -120.0, aside) * (1.0 - bare))
        if k.field > 0:
            scree = np.maximum(scree, 0.95 * self.field(x, y, deg))
        scree = np.maximum(scree, high * (1.0 - bare) * smooth(0.5, 0.75, 0.6 + 0.3 * patch) * (1.0 if k.scree > 0 else 0.0))
        rock = np.maximum(bare, high * 0.6 * smooth(20.0, 32.0, deg)) * (1.0 - scree)
        ledge = k.ledge * smooth(0.1, 0.7, fine + 0.6 * patch) * (1.0 - smooth(56.0, 66.0, deg)) * (1.0 - high) * 0.75
        rock = rock * (1.0 - ledge)
        soil = 0.35 * smooth(0.35, 0.8, patch - 0.3 * fine) * smooth(14.0, 30.0, deg) * (1.0 - rock) * (1.0 - scree)
        if not math.isfinite(self.snow):
            snow = np.zeros_like(z)
        else:
            line = self.snow - MK.SIDE * north - 26.0 * np.clip(bowl, -6, 12) + 90.0 * patch + 45.0 * fine
            snow = smooth(-70.0, 130.0, up - line) * (1.0 - smooth(43.0, 56.0, deg + 6.0 * fine))
            snow = np.where(snow > 0.5, 0.5 + 0.5 * smooth(0.5, 0.62, snow), 0.5 * smooth(0.38, 0.5, snow))
        out = {"ice": ice}
        left = 1.0 - ice
        out["snow"] = left * snow
        left = left * (1.0 - snow)
        for name, v in (("rock", rock), ("scree", scree), ("soil", soil)):
            v = np.clip(v, 0.0, 1.0)
            out[name] = left * v
            left = left * (1.0 - v)
        out["turf"] = left
        thin = 1.0 - smooth(self.tree - k.tree_width, self.tree + 0.35 * k.tree_width, up - 0.5 * MK.SIDE * -north * 0.6 + 45.0 * patch + 40.0 * fine)
        land = (1.0 - smooth(min(k.soil[0] + 2.0, 40.0), min(k.soil[1] + 4.0, 54.0), deg)) * (1.0 - ice)     # (steeper: fern and grass hold, trees do not)
        if self.sea is not None:
            land = land * smooth(self.sea + 1.0, self.sea + 3.0, z)
        if k.woods < 1.0:                                        # … in patches, first where it is steep and wet
            grows = noise(x, y, 340.0, seed + 75, 4) + 0.02 * np.clip(deg - 14.0, -12.0, 14.0) + 0.04 * np.clip(-bowl, -6, 6) * 0.5
            land_ = land * smooth(0.95 - 1.75 * k.woods, 1.10 - 1.75 * k.woods, grows)
        else:
            land_ = land
        land_ = land_ * (1.0 - 0.95 * k.crest * smooth(0.0015, 0.006, -(cxx + cyy)))       # a sharp ridge is swept bare by the wind
        land_ = land_ * (1.0 - 0.9 * smooth(0.25, 0.7, rock))                    # … and nothing tall stands on bare slabs
        out["wood"] = thin * land_ * (1.0 - scree) * (1.0 if k.wood else 0.0)
        out["dwarf"] = land * (1.0 - scree) * (1.0 if k.dwarf else 0.0) * np.clip(
            1.0 - smooth(self.tree + 0.8 * k.tree_width, self.tree + 2.6 * k.tree_width, up + 60.0 * patch) - 0.75 * out["wood"], 0.0, 1.0)
        out["slope"] = deg
        return out

    def square(self, rect, step: float = 2.0) -> Square:
        """The land on a grid of ``step`` m over ``rect`` (x0, y0, x1, y1)."""
        x0, y0, x1, y1 = (float(v) for v in rect)
        nx, ny = int(round((x1 - x0) / step)) + 1, int(round((y1 - y0) / step)) + 1
        if nx < 3 or ny < 3:
            raise MountainError("This square is too small for its detail")
        a, b, c, d = self.m.rect
        if x0 < a - 1e-6 or y0 < b - 1e-6 or x1 > c + 1e-6 or y1 > d + 1e-6:
            raise MountainError("The measured heights do not reach as far as this square")
        pad = 3                                                  # (so the edge's slopes are the land's, not half ones)
        X, Y = np.meshgrid(x0 + np.arange(-pad, nx + pad) * step, y0 + np.arange(-pad, ny + pad) * step)
        H = self.height(X, Y, step)
        G = _blur(H, 1)
        gy, gx = np.gradient(G, step)
        n = max(int(round(9.0 / step)), 1)
        bowl = _blur(H, n) - H
        cut = (slice(pad, -pad), slice(pad, -pad))
        X, Y, gx, gy, bowl, H = (v[cut] for v in (X, Y, gx, gy, bowl, H))
        c = _parts(lambda *q: self.cover(*q, spacing=step), X.size, *(v.ravel() for v in (X, Y, H, gx, gy, bowl)))
        c = {k: v.reshape(ny, nx).astype(np.float32) for k, v in c.items()}
        slope = c.pop("slope")
        wood, dwarf = c.pop("wood"), c.pop("dwarf")
        wall = (smooth(self.k.wall - 3.0, self.k.wall + 4.0, slope) * (1.0 - c["ice"])).astype(np.float32)
        streams, wet = self._streams(H, (x0, y0), step)
        return Square((x0, y0, x1, y1), step, H, c, wood, dwarf, wet, slope, wall, streams, list(self.notes))

    def _streams(self, H, at, step) -> tuple:
        """Where water runs: down the steepest way from every point; from ``Kind.stream`` m2 of land on it is a stream."""
        ny, nx = H.shape
        wet = np.zeros(H.shape, np.float32)
        q = max(int(round(4.0 / step)), 1)
        h = H[::q, ::q]
        gy, gx = h.shape
        cell = step * q
        area, rec = drain(h, cell)
        lg = np.log10(np.maximum(area, 1.0)).reshape(gy, gx)
        near = np.clip((lg - 3.3) / 1.7, 0.0, 1.0)
        up = near[np.minimum(np.arange(ny) // q, gy - 1)][:, np.minimum(np.arange(nx) // q, gx - 1)]
        wet[:] = _blur(up.astype(float), q)
        if self.k.stream <= 0:
            return [], wet
        need = self.k.stream
        A, R = area, rec
        run = (A >= need) & (h.ravel() > (self.sea if self.sea is not None else -1e9))
        start = np.flatnonzero(run & (np.bincount(R[run & (R != np.arange(len(A)))], minlength=len(A)) == 0))
        done, out = np.zeros(len(A), bool), []
        hl, rl, al = h.ravel().tolist(), R.tolist(), A.tolist()
        for s in sorted(start.tolist(), key=lambda i: (hl[i], i), reverse=True):
            line, i = [], s
            while True:
                line.append(i)
                if done[i] or rl[i] == i or not run[rl[i]]:
                    break
                done[i] = True
                i = rl[i]
            if len(line) < 6:
                continue
            j, k = np.divmod(np.array(line), gx)
            p = np.stack([at[0] + k * cell, at[1] + j * cell], 1).astype(float)
            for _ in range(3):
                p[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
            z = np.minimum.accumulate([hl[i] for i in line])
            ar = np.array([al[i] for i in line])
            out.append({"id": f"stream/{int(round(p[0, 0]))}/{int(round(p[0, 1]))}", "line": np.column_stack([p, z]),
                        "width": np.clip(0.5 + 0.9 * np.sqrt(ar / 1e5), 0.4, 9.0), "area": ar, "source": "guess"})
        return out, wet

    # ---- the rock of a wall
    def rock(self, p, size: float = 0.0) -> tuple:
        """(m the rock stands out 0 … ``Kind.stick``, how deep in a crack 0 … 1, its layer's number) at points in space ``p`` (n x 3).
        Blocks smaller than ``size`` (one number or one per point: m from a point to its neighbour) stay out."""
        k = self.k
        p = np.asarray(p, float).reshape(-1, 3)
        size = np.broadcast_to(np.asarray(size, float), len(p))

        def one(q, size):
            x, y, z = q.T
            b = self.bed(x, y, z)
            nb = len(self.bed_top)
            r = np.mod(b, self.bed_top[-1])
            i = np.minimum(np.searchsorted(self.bed_top, r, side="right"), nb - 1)
            hard = self.bed_hard[i]
            thick = np.diff(self.bed_top, prepend=0.0)[i]
            to_top = self.bed_top[i] - r
            at = np.minimum(to_top, thick - to_top)
            no = np.floor(b / self.bed_top[-1]).astype(np.int64) * nb + i
            some = _hash(no, 7, 3, self.seed)
            lay = min(k.bed_share + 0.25, 1.0) * (0.75 * hard + 0.35 * some - 0.2)
            lay = lay * smooth(0.0, 0.55, at + 0.12)                       # a groove between two layers
            q2 = q @ self.axes.T
            q2[:, 2] = b                                                   # blocks end at the layer they are in
            wob = facets(x + z, y - z, 31.0, self.seed + 81)
            q2[:, 0] += 1.4 * wob
            q2[:, 1] += 1.4 * facets(x - z, y + z, 31.0, self.seed + 82)
            out, crack, wt, tot = lay * 0.9, np.zeros(len(q)), 1.0, 0.9
            for o, j in enumerate((*k.joint, 0.36 * k.joint[-1])):
                seen = smooth(1.8, 3.6, j / np.maximum(size, 0.01))
                if not seen.any():
                    break
                v, c = _blocks(q2, j, k.upright, k.tilt, self.seed + 90 + o, np.maximum(1.8 * size, 0.025) / j)     # (narrower than the mesh = a comb of teeth)
                g = wt * seen * (1.0 - 0.75 * k.smooth * (o > 0)) * (1.0 if o < 3 else 0.7)
                c = c * seen
                out = out + g * v
                crack = np.maximum(crack, c * (1.0 - 0.6 * k.smooth) * (1.0 - 0.25 * o))
                tot += g if o < 3 else 0.0
                wt *= 0.55
            if k.smooth:
                sl = 0.5 + 0.5 * noise(x + 0.6 * z, y - 0.6 * z, 19.0, self.seed + 97, 3)
                out = out * (1.0 - 0.55 * k.smooth) + 0.55 * k.smooth * sl * tot
            out = k.stick * np.clip(1.7 * (out / tot - 0.5) + 0.5, 0.0, 1.0) - 0.10 * k.stick * crack * min(k.joint[-1] * 1.4, 1.0)
            return np.clip(out, 0.0, k.stick), np.clip(crack, 0.0, 1.0), i.astype(np.int32)
        return _parts(one, len(p), p, size)


def m_line(m: Measured, x, y):
    return m.grid(m.z, x, y, "line")


def _blur(a, n):
    """Mean over 2n + 1 points each way, twice."""
    a = np.asarray(a, float)
    for _ in range(2):
        for ax in (0, 1):
            p = np.concatenate([np.repeat(a.take([0], ax), n + 1, ax), a, np.repeat(a.take([-1], ax), n, ax)], ax)
            c = np.cumsum(p - p.mean(), ax)
            m = a.shape[ax]
            hi, lo = [slice(None)] * 2, [slice(None)] * 2
            hi[ax], lo[ax] = slice(2 * n + 1, m + 2 * n + 1), slice(0, m)
            a = (c[tuple(hi)] - c[tuple(lo)]) / (2 * n + 1) + p.mean()
    return a


def _stripes(x, y, sx, sy, size, seed):
    """(cos, sin) of waves ``size`` m long that run along (sx, sy) at each point, put together from cells so that they
    end, fork and join instead of running on for ever."""
    c = 2.0 * size
    u, v = x / c, y / c
    i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    u, v = u - i, v - j
    a = b = 0.0
    f = 2.0 * math.pi * c / size
    for dj in (-1, 0, 1, 2):
        for di in (-1, 0, 1, 2):
            r1, r2 = _hash(i + di, j + dj, 1, seed), _hash(i + di, j + dj, 2, seed)
            ox, oy = u - di - 0.7 * (r1 - 0.5), v - dj - 0.7 * (r2 - 0.5)
            t = ox * sx + oy * sy                             # (a cell reaches twice as far down the slope as across it)
            w = np.exp(-2.2 * (ox * ox + oy * oy) - 3.2 * t * t) - 0.012
            w = np.maximum(w, 0.0)
            t = f * t + 6.2832 * _hash(i + di, j + dj, 3, seed)
            a, b = a + w * np.cos(t), b + w * np.sin(t)
    n = np.sqrt(a * a + b * b)
    n = np.maximum(n, 0.12)
    return a / n, b / n


def _blocks(q, size, upright, tilt, seed, soft=0.05):
    """(0 … 1 how far a block's face stands out, 0 … 1 how near its edge) at points ``q`` in the layers' own axes. ``soft``: the
    share of a block over which one face goes over into the next (a mesh cannot show less than its own edges: saw teeth)."""
    u = q[:, 0] / size
    v = q[:, 1] / size
    w = q[:, 2] / (size * upright)
    i, j, k = (np.floor(a - 0.5).astype(np.int64) for a in (u, v, w))
    first, second = np.full(len(q), 9.0), np.full(len(q), 9.0)
    val, other = np.zeros(len(q)), np.zeros(len(q))
    for dk in (0, 1):
        for dj in (0, 1):
            for di in (0, 1):
                a, b, c = i + di, j + dj, k + dk
                r1, r2, r3 = _hash(a, b, c, seed), _hash(a, b, c, seed + 1), _hash(a, b, c, seed + 2)
                ox, oy, oz = u - a - 0.5 - 0.5 * (r1 - 0.5), v - b - 0.5 - 0.5 * (r2 - 0.5), w - c - 0.5 - 0.5 * (r3 - 0.5)
                d = np.maximum(np.maximum(np.abs(ox + 0.25 * oz * (r2 - 0.5)), np.abs(oy + 0.25 * oz * (r1 - 0.5))), np.abs(oz) * 0.92)
                d = d + 0.18 * np.sqrt(ox * ox + oy * oy + oz * oz)
                r4 = _hash(a, b, c, seed + 3)
                face = r4 + tilt * ((r1 - 0.5) * 2.2 * ox + (r2 - 0.5) * 2.2 * oy + (r3 - 0.35) * 2.0 * oz)
                near = d < first
                other = np.where(near, val, np.where(d < second, face, other))
                second = np.where(near, first, np.minimum(second, d))
                val = np.where(near, face, val)
                first = np.where(near, d, first)
    edge = 1.0 - smooth(0.0, np.clip(np.maximum(0.10 / size, soft), 0.004, 0.10), second - first)            # (a crack is a hand wide, whatever the block)
    val = val + 0.5 * (other - val) * (1.0 - smooth(0.0, 1.0, (second - first) / np.maximum(soft, 1e-3)))
    return np.clip(val, 0.0, 1.0), edge


def drain(h, cell: float) -> tuple:
    """(m2 of land that drains through each point, the point its water runs to) of a grid of heights; hollows are filled
    to their brim first, so that water always finds a way out over the edge."""
    ny, nx = h.shape
    z = _brim(h)
    p = np.pad(z, 1, constant_values=np.inf)
    idx = np.arange(ny * nx).reshape(ny, nx)
    ip = np.pad(idx, 1)
    best, rec = np.zeros_like(z), idx.copy()
    for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        at = (slice(1 + dj, ny + 1 + dj), slice(1 + di, nx + 1 + di))
        s = (z - p[at]) / (1.4142 if dj and di else 1.0)
        up = s > best
        best[up], rec[up] = s[up], ip[at][up]
    order = np.argsort(z, axis=None, kind="stable")[::-1].tolist()
    r = rec.ravel().tolist()
    a = [cell * cell] * (ny * nx)
    for i in order:
        j = r[i]
        if j != i:
            a[j] += a[i]
    return np.asarray(a), rec.ravel()


def _brim(h):
    """Hollows filled to where they run over (a hair of fall towards the way out)."""
    import heapq
    ny, nx = h.shape
    z = h.astype(float).copy()
    low = z.copy()
    p = np.pad(z, 1, constant_values=-np.inf)
    least = np.min([p[1 + b:ny + 1 + b, 1 + a:nx + 1 + a] for b in (-1, 0, 1) for a in (-1, 0, 1) if a or b], axis=0)
    pit = (z <= least) & np.isfinite(least)
    if not pit.any():
        return z
    zl = z.ravel().tolist()
    seen = bytearray(ny * nx)
    heap = []
    for i in (*range(nx), *range((ny - 1) * nx, ny * nx), *range(0, ny * nx, nx), *range(nx - 1, ny * nx, nx)):
        if not seen[i]:
            seen[i] = 1
            heap.append((zl[i], i))
    heapq.heapify(heap)
    push, pop = heapq.heappush, heapq.heappop
    around = (1, -1, nx, -nx, nx + 1, nx - 1, -nx + 1, -nx - 1)
    last, n = nx - 1, ny * nx
    while heap:
        v, i = pop(heap)
        c = i % nx
        for d in around:
            j = i + d
            if j < 0 or j >= n or seen[j] or (c == 0 and j % nx == last) or (c == last and j % nx == 0):
                continue
            seen[j] = 1
            if zl[j] <= v:
                zl[j] = v + 1e-4
            push(heap, (zl[j], j))
    del low
    return np.asarray(zl).reshape(ny, nx)


def missed(shape: Shape, square: Square) -> dict:
    """How far the grid's surface is from every measured point inside the square: {"most", "mean", "points", "over"} (m). The
    points under a peak of the map are left out."""
    m = shape.m
    ny, nx = m.z.shape
    X, Y = np.meshgrid(m.x0 + np.arange(nx) * m.step, m.y0 + np.arange(ny) * m.step)
    x0, y0, x1, y1 = square.rect
    w = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    for px, py, _up in shape.peaks:
        w &= (X - px) ** 2 + (Y - py) ** 2 > 30.0 ** 2
    d = np.abs(square.at(square.h, X[w], Y[w]) - m.z[w])
    return {"most": float(d.max()), "mean": float(d.mean()), "points": int(w.sum()), "over": int((d > OFF).sum())}
