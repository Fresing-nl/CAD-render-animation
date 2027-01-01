"""Invented mountains for task 1035a, one per kind (``core/mountain_kinds``): heights every 30 m, as a real place's data
gives them. No place on earth: the land is raised, rain cuts it (a stream cuts by its water and its fall), ice widens the
valleys, hard and soft layers wear at their own speed. The same number gives the same land.

``make(kind_id, seed)`` -> ``Place``: ``z`` (rows south to north), ``x0``, ``y0``, ``step`` and what a map would say
(``water`` level, ``glacier`` cells). Used by ``tests/test_mountain_shape.py`` and ``tools/mountain_pictures.py``."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from fresing_render.core import mountain_shape as MS

STEP = 30.0


@dataclass
class Place:
    kind: str
    z: np.ndarray
    x0: float
    y0: float
    step: float = STEP
    lat: float = 46.0
    sea: float | None = None                    # the level of a sea, fjord or lake in it (m), None = none
    ice: np.ndarray | None = None               # cells the "map" calls glacier
    notes: dict = field(default_factory=dict)


def _noise(ny, nx, cell, seed, octaves=4, gain=0.5):
    """Smooth noise, about -1 … 1, ``cell`` = cells of its largest wave."""
    out, amp, tot = np.zeros((ny, nx)), 1.0, 0.0
    for k in range(octaves):
        r = np.random.default_rng((seed, k))
        c = max(cell / 2 ** k, 1.0)
        g = r.uniform(-1, 1, (int(ny / c) + 4, int(nx / c) + 4))
        y, x = np.arange(ny) / c, np.arange(nx) / c
        j, i = y.astype(int), x.astype(int)
        v, u = y - j, x - i
        v, u = v * v * (3 - 2 * v), u * u * (3 - 2 * u)
        a = g[j][:, i] * (1 - u) + g[j][:, i + 1] * u
        b = g[j + 1][:, i] * (1 - u) + g[j + 1][:, i + 1] * u
        out += amp * (a * (1 - v)[:, None] + b * v[:, None])
        tot += amp
        amp *= gain
    return out / tot * 1.8


def _flow(z, toss=None):
    """(receiver, order, length) of every cell: the steepest of its 8 neighbours – with ``toss`` (a random generator) a
    little by chance, so that no valley keeps to the grid's eight directions."""
    ny, nx = z.shape
    p = np.pad(z, 1, constant_values=np.inf)
    idx = np.arange(ny * nx).reshape(ny, nx)
    ip = np.pad(idx, 1)
    best, rec, ln = np.zeros_like(z), idx.copy(), np.ones_like(z)
    for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        d = math.sqrt(2.0) if dj and di else 1.0
        at = (slice(1 + dj, ny + 1 + dj), slice(1 + di, nx + 1 + di))
        s = (z - p[at]) / d
        if toss is not None:
            s = s * toss.uniform(0.6, 1.4, s.shape)
        up = s > best
        best[up], rec[up], ln[up] = s[up], ip[at][up], d
    return rec.ravel(), np.argsort(z, axis=None, kind="stable"), ln.ravel()


def _wear(z, up, k, steps, base, seed=1, m=0.45, diffuse=0.02, hard=None, steep=1.2, head=6.0):
    """Land that rises by ``up`` (m a step) while streams cut it: dz = -k (A - head)^m slope, worked out from the mouths
    (``base``) upwards; no slope stays steeper than ``steep`` (rise per metre): it falls down."""
    ny, nx = z.shape
    e = base.ravel().tolist()
    toss = np.random.default_rng((seed, 31))
    firm = np.exp(0.42 * _noise(ny, nx, 15, seed + 71, 4, 0.65))                # here the rock stands steeper, there less
    for _ in range(steps):
        z = z + np.where(base, 0.0, up)
        rec, order, ln = _flow(z, toss)
        o, r = order.tolist(), rec.tolist()
        area = [1.0] * len(o)
        for i in reversed(o):
            if r[i] != i:
                area[r[i]] += area[i]
        kk = k if hard is None else k * hard(z)
        f = (np.broadcast_to(kk, z.shape).ravel() * np.maximum(np.asarray(area) - head, 0.0) ** m / ln).tolist()
        cap = ((firm * (steep if hard is None else steep / hard(z) ** 0.8)).ravel() * ln * STEP).tolist()
        h = z.ravel().tolist()
        for i in o:
            j = r[i]
            if j != i and not e[i]:
                v = (h[i] + f[i] * h[j]) / (1.0 + f[i])
                h[i] = v if v < h[j] + cap[i] else h[j] + cap[i]
        z = np.asarray(h).reshape(ny, nx)
        if diffuse:
            c = np.pad(z, 1, "edge")
            z = np.where(base, z, z + diffuse * (c[2:, 1:-1] + c[:-2, 1:-1] + c[1:-1, 2:] + c[1:-1, :-2] - 4 * z))
    return z, np.asarray(area).reshape(ny, nx)


def _blur(a, n):
    for _ in range(3):
        for ax in (0, 1):
            p = np.concatenate([np.repeat(a.take([0], ax), n + 1, ax), a, np.repeat(a.take([-1], ax), n, ax)], ax)
            c = np.cumsum(p, ax)
            m = a.shape[ax]
            a = (c.take(range(2 * n + 1, m + 2 * n + 1), ax) - c.take(range(0, m), ax)) / (2 * n + 1)
    return a


def _to_line(shape, pts):
    """(cells to the line, how far along it 0 … 1) of every cell."""
    j, i = np.mgrid[:shape[0], :shape[1]].astype(float)
    best, along = np.full(shape, 1e9), np.zeros(shape)
    pts = np.asarray(pts, float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    tot, run = seg.sum(), 0.0
    for a, b, s in zip(pts[:-1], pts[1:], seg):
        t = np.clip(((i - a[0]) * (b[0] - a[0]) + (j - a[1]) * (b[1] - a[1])) / s ** 2, 0, 1)
        d = np.hypot(i - a[0] - t * (b[0] - a[0]), j - a[1] - t * (b[1] - a[1]))
        w = d < best
        best[w], along[w] = d[w], ((run + t * s) / tot)[w]
        run += s
    return best, along


def _valley(n, seed, bend=0.30):
    """A winding line across the square from south to north, in cells."""
    r = np.random.default_rng((seed, 77))
    y = np.linspace(-2, n + 1, 15)
    x = n * 0.5 + np.cumsum(r.normal(0, bend * n / 6, 15))
    x -= np.linspace(0, x[-1] - n * r.uniform(0.35, 0.65), 15)
    x = np.convolve(np.pad(x, 1, "edge"), [0.25, 0.5, 0.25], "valid")
    q = np.linspace(-2, n + 1, 80)
    return np.stack([np.interp(q, y, x), q], 1)


MARGIN = 14                  # cells cut off all round at the end: the edges' own shapes
SHRINK = 1.28                # the land is made so much larger, then turned and bent a little: nothing keeps to the grid


def _turned(a, seed):
    """``a`` turned by some degrees and bent, its middle kept, ``SHRINK`` smaller; smooth between its points."""
    n = a.shape[0]
    m = int(n / SHRINK)
    t = math.radians(24 + 9 * (seed % 4))
    v, u = np.mgrid[:m, :m] - (m - 1) / 2.0
    u, v = u * 0.93 + 7 * _noise(m, m, 50, seed + 301, 2) + 1.3 * _noise(m, m, 9, seed + 303, 2), v * 0.93 + 7 * _noise(m, m, 50, seed + 302, 2) + 1.3 * _noise(m, m, 9, seed + 304, 2)
    x, y = u * math.cos(t) - v * math.sin(t) + (n - 1) / 2, u * math.sin(t) + v * math.cos(t) + (n - 1) / 2
    x, y = (n - 1 - np.abs(np.abs(q) - (n - 1)) for q in (x, y))                # (what falls outside is mirrored)
    i, j = np.clip(x.astype(int), 0, n - 2), np.clip(y.astype(int), 0, n - 2)
    p, q = x - i, y - j

    def b(t):
        return (1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (3 * (1 - t) ** 3 - 6 * (1 - t) ** 2 + 4) / 6, t ** 3 / 6
    wx, wy = b(p), b(q)
    return sum(wy[d] * wx[c] * a[np.clip(j + d - 1, 0, n - 1), np.clip(i + c - 1, 0, n - 1)] for d in range(4) for c in range(4))


def make(kind: str, seed: int = 1, size: float = 6600.0, up: float = 0.0) -> Place:
    n = int((size / STEP + 1) * SHRINK) + 2 + 2 * MARGIN
    big = _noise(n, n, n / 3, seed + 3, 3)
    rough = _noise(n, n, n / 5, seed) * 60 + _noise(n, n, 9, seed + 9, 3) * 14
    d, along = _to_line((n, n), _valley(n, seed))
    low = d < 1.2
    for q, side in ((41, -0.40), (42, 0.42)):                                   # the valleys behind the next ridge
        v = _valley(n, seed + q)
        v[:, 0] += side * n + np.linspace(-0.16, 0.16, len(v)) * n * (1 if side > 0 else -1) * (1 if seed % 2 else -1)
        low |= _to_line((n, n), v)[0] < 1.2
    lift, up = up, 1.0 + 0.45 * big
    lat, sea, ice = 46.5, None, None
    if kind == "high_alps":
        z, _a = _wear(rough, 34 * up, 0.13, 60, low, seed, diffuse=0.035, steep=0.95)
        z = z * 1950 / np.percentile(z, 99.8)
        floor = 1250 + 160 * along
        u = 6.0 + 2.0 * _noise(n, n, 40, seed + 5, 2)
        trough = 5.0 * np.maximum(d - u, 0) ** 1.75                             # the ice's trough, the side valleys hang on it
        z = floor + np.where(trough > 700, z, np.minimum(z, trough + 0.45 * z)) + 0.02 * d * STEP
        z = z + lift
        high, lat = _blur(z, 3), 46.5
        gy, gx = np.gradient(high, STEP)
        ice = _blur(((high > 2750) & (np.hypot(gx, gy) < 0.55)).astype(float), 2) > 0.45
        if lift > 600:                                                          # so high that the valley itself is full of ice
            t = along * 2.0 - 1.0 if along.max() <= 1.01 else along / along.max() * 2.0 - 1.0
            top = z[d < 1.5].mean() + 120.0 + 330.0 * t + 75.0 * np.tanh((t - 0.05) / 0.035) - 0.05 * (d - u) ** 2
            full = _blur((top > z).astype(float), 1) > 0.5
            z, ice = np.where(full, np.maximum(top, z), z), ice | full
        z = np.where(ice, _blur(z, 2) * 0.85 + 0.15 * z, z)
    elif kind == "fjord_wall":
        z, _a = _wear(rough, 26 * up, 0.12, 50, low, seed, diffuse=0.05, steep=0.8)
        z = z * 1300 / np.percentile(z, 99)
        top = 1050 + 190 * _noise(n, n, 60, seed + 5, 3)
        z = -np.logaddexp(-z / 80, -(top + 0.22 * z) / 80) * 80                 # the old high land above
        u = 13 + 2.5 * _noise(n, n, 45, seed + 6, 2)
        rib = 5.5 * _noise(n, n, 9, seed + 12, 3) + 4.5 * _noise(n, n, 34, seed + 13, 2)      # the walls stand forward and back
        w = np.maximum(d - u, 0)
        w = np.maximum(w + rib * np.clip(w / 3.0, 0, 1), 0.4 * w)
        z = np.where(w > 0, np.minimum(z * 0.95 + 90, -70 + np.clip(38 + 34 * _noise(n, n, 22, seed + 16, 2), 21, 62) * w ** 1.12 + 0.42 * z), -70.0 - 12 * (u - d))
        b = (z + 110 * _noise(n, n, 26, seed + 14, 3)) / 175                       # benches the ice left, some hundred metres apart
        z = np.where(z > 20, z + 46 * np.sin(2 * math.pi * b) * np.clip(1.2 * _noise(n, n, 18, seed + 15, 2) + 0.55, 0, 1) * np.clip((z - 20) / 60, 0, 1), z)
        lat, sea = 62.0, 0.0
    elif kind == "british_hills":
        z, _a = _wear(rough, 13 * up, 0.13, 50, low, seed, diffuse=0.12, steep=0.6)
        z = z * 800 / np.percentile(z, 99.7)
        floor = 110 + 60 * along
        z = floor + np.minimum(z, 1.6 * np.maximum(d - 8, 0) ** 1.8 + 0.5 * z)
        z, lat = _blur(z, 1) * 0.6 + z * 0.4, 56.7
    elif kind == "south_limestone":
        wob = 14 * _noise(n, n, 60, seed + 8, 2)

        def hard(h):
            b = h + wob
            return np.where(((b > 330) & (b < 520)) | ((b > 760) & (b < 1010)), 0.22, 1.0)
        z, _a = _wear(rough, 26 * up, 0.13, 48, low, seed, diffuse=0.015, hard=hard, steep=0.72)
        top = 1010 + wob
        z, lat = 380 + 60 * along - np.logaddexp(-z / 25, -(top + 0.12 * z) / 25) * 25, 43.8
    elif kind == "desert_table":
        r = np.random.default_rng((seed, 5))
        z = np.zeros((n, n))
        cut = 11 * _noise(n, n, 34, seed + 2, 4, 0.5)
        j, i = np.mgrid[:n, :n]
        for q in range(8):                                                      # tables of different sizes, walls cut back
            cx, cy, s, e, t = r.uniform(0.1, 0.9) * n, r.uniform(0.1, 0.9) * n, (30, 22, 14, 9, 6, 5, 4, 4)[q], r.uniform(0.5, 1), r.uniform(0, 3.1)
            uu, vv = (i - cx) * math.cos(t) + (j - cy) * math.sin(t), -(i - cx) * math.sin(t) + (j - cy) * math.cos(t)
            o = (np.hypot(uu, vv / e) - s + cut * min(1.0, s / 12)) * STEP              # m outside the rim
            wall = 170.0
            foot = 460 - wall - 26 * _noise(n, n, 12, seed + 40 + q, 2)
            z = np.maximum(z, np.where(o <= 0, 460 + 5 * _noise(n, n, 30, seed + 3, 2), np.where(
                o < 30, 460 - (460 - foot) * o / 30, foot - 0.62 * (o - 30) + 0.00054 * np.minimum(o - 30, 570) ** 2)) * (o < 600))
        z = np.logaddexp(z / 14, (40 + 22 * _noise(n, n, 70, seed + 4, 3)) / 14) * 14 + 1480
        for q in range(3):                                                      # washes in the plain and the foot slopes
            rec, order, _l = _flow(z, np.random.default_rng((seed, q)))
            area = [1.0] * (n * n)
            for c in order[::-1].tolist():
                if rec[c] != c:
                    area[rec[c]] += area[c]
            z = z - np.clip(np.log1p(np.asarray(area).reshape(n, n)) - 2.2, 0, 4) * 1.6
        lat = 36.9
    elif kind == "volcano":
        j, i = np.mgrid[:n, :n]
        cx, cy = n * 0.52, n * 0.56
        r_ = np.hypot(i - cx, j - cy) * STEP
        cone = 2400 * np.exp(-r_ / 2050)
        rim = 2400 * math.exp(-78 / 2050)
        cone = np.where(r_ < 78, rim - 58 * (1 - (r_ / 78) ** 2), cone) + rough * 0.5
        turn = np.arctan2(j - cy, i - cx)
        cone -= 75 * np.exp(-((turn - 0.9) / 0.30) ** 2) * np.exp(-((r_ - 190) / 130) ** 2)                      # the notch in its rim
        rr = np.random.default_rng((seed, 59))
        ring = np.interp((turn / (2 * math.pi) % 1.0) * 46 + 0.6 * _noise(n, n, 20, seed + 58, 2), np.arange(-3, 50), np.concatenate([(q := rr.uniform(0, 1, 46))[-3:], q, q[:4]]))
        cone -= 85 * np.abs(2 * ring - 1) ** 0.7 * np.clip((r_ - 75) / 170, 0, 1) * np.exp(-r_ / 1700)           # the grooves that run out from it
        for q in range(7):
            rr = np.random.default_rng((seed, 60 + q))
            t, dd, s = rr.uniform(0, 6.28), rr.uniform(1500, 3100), rr.uniform(110, 230)
            c = np.hypot((i - cx) * STEP - dd * math.cos(t), (j - cy) * STEP - dd * math.sin(t))
            cone = np.maximum(cone, 2400 * math.exp(-dd / 2050) + 0.62 * (s - np.maximum(c, s * 0.28)) - 0.4 * np.maximum(s * 0.28 - c, 0))
        rim_ = (j < 2) | (i < 2) | (j > n - 3) | (i > n - 3)
        z, _a = _wear(cone, 0.0, 0.05, 14, rim_, seed, diffuse=0.03, steep=0.9)
        w = np.clip((r_ - 300) / 700, 0, 1)
        z, lat = cone * (1 - w) + w * (0.3 * cone + 0.7 * z) + 950, 28.3
    elif kind == "tropical":
        z, _a = _wear(rough, 27 * up, 0.14, 60, low, seed, diffuse=0.004, steep=1.75, head=1.0)
        z = z * 1250 / np.percentile(z, 99.7)
        gy, gx = np.gradient(_blur(z, 1), STEP)                                  # upright flutes side by side
        q = np.hypot(gx, gy) + 1e-6
        j, i = np.mgrid[:n, :n] * STEP
        c, _s = MS._stripes(i.astype(float), j.astype(float), -gy / q, gx / q, 128.0, seed + 90)
        z = z + 58 * np.clip(q - 0.35, 0, 0.9) * (1.0 - 2.0 * np.sqrt(np.clip(0.5 - 0.5 * c, 0, 1)))
        z, lat = z + 20 + 40 * along, -17.5
    elif kind == "wooded_range":
        z, _a = _wear(rough, 9 * up, 0.12, 50, low, seed, diffuse=0.16, steep=0.42)
        z, lat = _blur(z * 540 / np.percentile(z, 99.7) + 330 + 70 * along, 1), 48.4
    elif kind in EXTRA:
        # Distinct invented surveys. Dimensions in metres, all rotated and
        # warped below, before the same 30 m sampling used for the other eight.
        y, x = (np.mgrid[:n, :n] - n/2) * STEP
        u, v = x + 1.6*rough, y + 75*big
        rad = np.hypot(u, v)
        lat = EXTRA[kind]
        if kind == "dolomite":
            z = 1600 + 1.4*rough + 420*np.exp(-rad/1100)
            skirt = np.zeros_like(z)
            rock = np.zeros_like(z)
            cuts = 28*_noise(n, n, 5., seed+74, 3)
            for a, b, radius, h in ((-370, 0, 157, 650), (0, 40, 212, 950), (365, -50, 120, 690)):
                outside = np.hypot(x-a+.55*rough, v-b) - radius + cuts
                skirt = np.maximum(skirt, np.maximum(0., 310-.62*outside))
                rock = np.maximum(rock, h*np.clip(.63-outside/115., 0., 1.) + .9*rough - .42*abs(v-b))
            z += skirt + np.maximum(rock, 0.)
        elif kind == "granite_dome":
            z = 1100 + 860*np.sqrt(np.maximum(0, 1-(rad/920)**2))*np.clip((u+300)/110, 0, 1) + .21*rough
        elif kind == "slate":
            z = 420 + 350*np.exp(-abs(u)/340) + 60*np.sin(v/164) + rough
        elif kind in ("badlands", "loess"):
            z = 980 + (165 if kind == "loess" else 240)*np.sqrt(np.clip(d/11, 0, 1))
            z += 65*np.abs(_noise(n, n, 5, seed, 3)) + .7*rough
        elif kind in ("karst", "drumlin"):
            z = np.zeros_like(rad)
            for a, b in np.random.default_rng(seed).uniform(-1450, 1450, (42, 2)):
                if kind == "karst":
                    peak = 350*np.maximum(0., 1.-np.hypot(u-a, v-b)/250)**.58
                else:
                    peak = 95*np.exp(-((x-a)/127)**2-((v-b)/380)**2)
                z = np.maximum(z, peak)
            z += 40 + .12*rough
        elif kind in ("caldera", "old_volcano"):
            z = 670 + 890*np.exp(-rad/1000) + rough
            if kind == "caldera":
                z -= 645*np.clip((690-rad)/220, 0, 1)
            else:
                z -= 150*np.abs(np.sin(8*np.arctan2(v, u)))*np.minimum(rad/320, 1.)
        elif kind == "fold":
            z = 630 + 210*np.sin((u+110*np.sin(v/470))/177) + .7*rough
        elif kind == "glacial_valley":
            z = 1520 + np.minimum((abs(u)/25)**2, 1030) + .2*v
            z -= 350*np.exp(-((v+150)/190)**2)*np.clip((u-350)/450, 0., 1.)
            z += .35*rough
        elif kind == "horn":
            z = 1920 + 1880*np.exp(-np.maximum(abs(x), .68*abs(x)+.71*abs(y))/950) + rough
        elif kind == "dunes":
            phase = (x+80*np.sin(v/310)+.3*rough) % 440
            z = 120 + np.minimum(.26*phase, .64*(440-phase)) + .09*rough
        elif kind == "chalk":
            z = 8 + 130*np.clip((u+60)/45, 0, 1) + .08*rough
            sea = 10
        elif kind == "moor":
            z = 420 + 160*big + .95*rough + 54*np.cos(v/210)
        elif kind == "rift":
            z = 890 + 730*np.clip((u+140)/410, 0, 1) + .12*x + .85*rough
    else:
        raise ValueError(f"There is no invented place of the kind '{kind}'")
    z = np.round(z + np.random.default_rng((seed, 99)).normal(0, 0.15, z.shape), 2)[MARGIN:-MARGIN, MARGIN:-MARGIN]
    z, ice = _turned(z, seed), None if ice is None else _turned(ice[MARGIN:-MARGIN, MARGIN:-MARGIN].astype(float), seed) > 0.5
    half = -(z.shape[0] - 1) / 2 * STEP
    return Place(kind, z, half, half, lat=lat, sea=sea, ice=ice)


EXTRA = dict(dolomite=46.5, granite_dome=37.7, slate=53., badlands=44., karst=21., old_volcano=28., caldera=3.,
             fold=39., glacial_valley=37., horn=46., drumlin=53., dunes=-24., loess=36., chalk=51., moor=50.6, rift=-1.)
KINDS = ("high_alps", "fjord_wall", "british_hills", "south_limestone", "desert_table", "volcano", "tropical", "wooded_range", *EXTRA)
