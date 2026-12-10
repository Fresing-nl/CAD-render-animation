"""Study 0598 – 0571's outdoor terrain as the ground the vehicles drive on. No Blender.

The terrain is 0571's (``tasks/0571/outdoor_proto/terrain.py``, the candidate ``core/terrain.py``): a height grid
every 0.5 m + eight paint layers, the same strokes as 0571's site, the road cut / filled. This file adds what the
Vehicles lane needs on top – and that is the finding: **a 0.5 m grid cannot hold a speed bump, a pothole or a rut**, so
the ground under the wheels is

    height(x, y) = terrain (0.5 m grid, bilinear)  +  roughness by ground kind  +  stamps (hump, pothole, ruts)

``Surface`` is DRIVE-API section 9 (height / normal / kind / grip at a point). ``FineTiles`` is what Build makes: tiles of
6.4 m at 5 cm, only where a drive's corridor passes – filled from the Surface, or from ANY mesh by ``raster_mesh``
(triangles drawn from above with NumPy: no rays).
"""

from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P0571 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "0571", "outdoor_proto")
for p in (HERE, P0571):
    if p not in sys.path:
        sys.path.insert(0, p)

import terrain as TR                               # noqa: E402   (0571's)

PAD = (-9.0, 21.0, -8.0, 8.0)
ROAD = [(-125, -52), (-80, -42), (-40, -26), (-14, -18), (14, -16), (40, -24), (70, -40), (125, -48)]
ROAD_W = 7.0
TRACK = [(70.0, -36.5), (82.0, -22.0), (92.0, 2.0), (90.0, 26.0), (76.0, 46.0), (54.0, 54.0)]   # the off-road track
YARD = (-12.0, 26.0, -9.0, 21.0)                  # the potholed gravel yard: 0571's pad and the gravel round it

# grip (share of dry asphalt) and roughness (amplitude m, shortest wave m) per ground kind
GRIP = {"grass": 0.55, "gravel": 0.6, "sand": 0.5, "asphalt": 1.0, "concrete": 1.0, "rock": 0.7, "mud": 0.4,
        "snow": 0.3}
ROUGH = {"grass": (0.020, 0.9), "gravel": (0.008, 0.35), "sand": (0.015, 1.2), "asphalt": (0.0, 1.0),
         "concrete": (0.0, 1.0), "rock": (0.05, 0.7), "mud": (0.035, 0.8), "snow": (0.015, 1.5)}


def make_site(seed: int = 3, scenery: bool = False):
    """0571's site (the same strokes as its ``scene.make_terrain`` up to the road) + the Vehicles additions, all as
    ordinary terrain strokes: the off-road track (mud, coarse bumps) and the yard (gravel)."""
    t = TR.Terrain(half=130.0, step=0.5)
    t.hills(amp=7.0, scale=75.0, seed=seed, flat_inside=22.0)
    t.stroke(lambda x, y: t.dab("raise", x, y, 22.0, 0.45), [(-120, 40), (-100, 80), (-70, 100)], 6.0)
    t.stroke(lambda x, y: t.dab("lower", x, y, 15.0, 0.45), [(-12, 70), (26, 74)], 4.0)
    t.pad = PAD
    t.keep_pad()
    t.stroke(lambda x, y: t.paint("gravel", x, y, 9.0, 1.0, seed=11), [(-12, -8), (24, -8), (24, 10), (-12, 10),
                                                                          (-12, -8)], 3.0)
    for x in np.linspace(-6, 18, 5):
        for y in np.linspace(-4, 6, 3):
            t.paint("gravel", x, y, 8.0, 1.0, seed=12)
    t.paint("sand", -24, 14, 7.0, 1.0)
    t.stroke(lambda x, y: t.paint("mud", x, y, 2.2, 0.85, edge_noise=0.5), [(-10, -16), (-18, -4), (-16, 8),
                                                                             (-30, 22)], 1.5)
    t.stroke(lambda x, y: t.paint("rock", x, y, 6.0, 1.0, edge_noise=0.6), [(-60, 60), (-50, 66)], 4.0)
    t.paint("concrete", -42, 30, 15.0, 1.0, edge_noise=0.05)
    t.paint("concrete", 44, 4, 13.0, 1.0, edge_noise=0.05)
    # --- Vehicles: the yard (gravel, flattened) and the off-road track (mud + coarse bumps), then the road last
    x0, x1, y0, y1 = YARD
    for x in np.linspace(x0 + 3, x1 - 3, 7):
        for y in np.linspace(y0 + 3, y1 - 3, 4):
            t.dab("flatten", x, y, 7.0, 0.9, target=0.0)
            t.paint("gravel", x, y, 6.5, 1.0, seed=21)
    rng = np.random.default_rng(seed + 40)
    track = TR.catmull_rom(np.asarray(TRACK, float), 1.0)
    for k in range(3):                                         # take the worst side slope out of the track's bed
        t.stroke(lambda x, y: t.dab("smooth", x, y, 4.0, 0.8), TRACK, 2.0)
    t.stroke(lambda x, y: t.paint("mud", x, y, 3.3, 1.0, edge_noise=0.15, seed=31), TRACK, 1.0)
    for i in range(8, len(track) - 6, 7):                      # coarse bumps and dips the 0.5 m grid can hold
        p = track[i] + rng.normal(0, 0.5, 2)
        t.dab("raise" if rng.random() < 0.5 else "lower", p[0], p[1], rng.uniform(2.0, 3.2), rng.uniform(0.10, 0.22))
    for st in site_stamps(t, None, track, road=False):          # a pothole in gravel shows the dirt under it
        if st["kind"] == "pothole" and x0 - 1 < st["x"] < x1 + 1 and y0 - 1 < st["y"] < y1 + 1:
            t.paint("mud", st["x"], st["y"], st["r"] * 1.5, 0.9, edge_noise=0.1, seed=5)
    line = t.road(ROAD, ROAD_W, shoulder=4.0)
    if scenery:                                                # 0571's later steps, as its scene.make_terrain has them
        t.water_level = -1.2
        t.water_seed = (8.0, 72.0)
        dep = t.depth()
        near = TR.grow(dep > 0, 8)
        t.set_weight("sand", TR.smoothstep(-0.9, -0.2, dep) * near)
        t.set_weight("mud", TR.smoothstep(-0.15, 0.3, dep))
        t.stroke(lambda x, y: t.paint_scatter("tree", x, y, 14.0, 1.0), [(-125, 95), (-60, 110), (0, 100), (60, 112),
                                                                          (125, 100)], 6.0)
        t.stroke(lambda x, y: t.paint_scatter("tree", x, y, 10.0, 0.6), [(-110, 40), (-90, 62), (-80, 90)], 5.0)
        t.stroke(lambda x, y: t.paint_scatter("tree", x, y, 9.0, 0.5), [(112, 30), (118, -10), (100, -70)], 6.0)
        t.stroke(lambda x, y: t.paint_scatter("bush", x, y, 6.0, 1.0), [(-60, -12), (-30, -4), (-28, 20)], 3.0)
        t.stroke(lambda x, y: t.paint_scatter("bush", x, y, 7.0, 1.0), [(-22, 62), (8, 88), (36, 64)], 3.0)
        t.stroke(lambda x, y: t.paint_scatter("bush", x, y, 5.0, 0.8), [(60, -8), (70, 14), (64, 34)], 3.0)
        t.stroke(lambda x, y: t.paint_scatter("rock", x, y, 9.0, 1.0), [(-62, 58), (-48, 68)], 3.0)
        t.paint_scatter("rock", 104, 6, 6.0, 0.5)
        t.scatter["grass"][:] = 1.0
    return t, line, track


# =====================================================================================================================
# stamps: what a 0.5 m grid cannot hold
# =====================================================================================================================

def site_stamps(t: TR.Terrain, road_line, track: np.ndarray, seed: int = 9, road: bool = True):
    """The fine things of this site: a long speed hump and a short one across the road, potholes in the yard, ruts +
    potholes along the off-road track."""
    rng = np.random.default_rng(seed)
    st = []
    along = np.r_[0.0, np.cumsum(np.hypot(*np.diff(road_line[:, :2], axis=0).T))] if road else None
    for s_at, kind in ((92.0, "hump_long"), (176.0, "hump_short")) if road else ():
        i = int(np.searchsorted(along, s_at))
        d = road_line[i + 1, :2] - road_line[i - 1, :2]
        st.append(dict(kind=kind, x=float(road_line[i, 0]), y=float(road_line[i, 1]), dir=float(math.atan2(d[1], d[0])),
                       length=3.7 if kind == "hump_long" else 0.9, height=0.075 if kind == "hump_long" else 0.07,
                       width=ROAD_W))
    x0, x1, y0, y1 = YARD
    for _ in range(34):
        st.append(dict(kind="pothole", x=float(rng.uniform(x0 + 1, x1 - 1)), y=float(rng.uniform(y0 + 1, y1 - 1)),
                       r=float(rng.uniform(0.35, 0.8)), depth=float(rng.uniform(0.06, 0.12))))
    st.append(dict(kind="ruts", line=track, gauge=1.7, width=0.18, depth=0.06))
    ta = np.r_[0.0, np.cumsum(np.hypot(*np.diff(track, axis=0).T))]
    for s_at in np.arange(9.0, ta[-1] - 5, 9.0):
        i = int(np.searchsorted(ta, s_at))
        d = track[min(i + 1, len(track) - 1)] - track[i - 1]
        n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        p = track[i] + n * (rng.choice([-0.85, 0.85]) + rng.uniform(-0.2, 0.2))
        st.append(dict(kind="pothole", x=float(p[0]), y=float(p[1]), r=0.35, depth=0.12))
    return st


def _dist_to_line(x, y, line):
    """Distance from points to a polyline and the signed side (+ = left), vectorised over the points."""
    a, b = line[:-1], line[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-12)
    best = np.full(x.shape, np.inf)
    side = np.zeros(x.shape)
    for k in range(len(a)):
        px, py = x - a[k, 0], y - a[k, 1]
        tt = np.clip((px * ab[k, 0] + py * ab[k, 1]) / L2[k], 0.0, 1.0)
        dx, dy = px - tt * ab[k, 0], py - tt * ab[k, 1]
        d = np.hypot(dx, dy)
        s = np.sign(ab[k, 0] * py - ab[k, 1] * px)
        better = d < best
        best = np.where(better, d, best)
        side = np.where(better, s, side)
    return best, side


def stamps_height(stamps, x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.zeros(x.shape)
    if x.size == 0:
        return z
    bx0, bx1, by0, by1 = x.min(), x.max(), y.min(), y.max()
    for s in stamps:
        k = s["kind"]
        if k in ("hump_long", "hump_short"):
            r = math.hypot(s["length"], s["width"])
            if s["x"] < bx0 - r or s["x"] > bx1 + r or s["y"] < by0 - r or s["y"] > by1 + r:
                continue
            c, sn = math.cos(s["dir"]), math.sin(s["dir"])
            u = (x - s["x"]) * c + (y - s["y"]) * sn
            w = -(x - s["x"]) * sn + (y - s["y"]) * c
            edge = np.clip((s["width"] / 2 - np.abs(w)) / 0.25, 0.0, 1.0)             # tapers at the kerbs
            z += np.where(np.abs(u) < s["length"] / 2, s["height"] * np.cos(np.pi * u / s["length"]) ** 2, 0.0) * edge
        elif k == "pothole":
            r = s["r"]
            if s["x"] < bx0 - r or s["x"] > bx1 + r or s["y"] < by0 - r or s["y"] > by1 + r:
                continue
            r2 = (x - s["x"]) ** 2 + (y - s["y"]) ** 2
            z -= s["depth"] * np.sqrt(np.clip(1 - r2 / (r * r), 0, 1))
        elif k == "ruts":
            ln = s["line"]
            near = (ln[:, 0] > bx0 - 3) & (ln[:, 0] < bx1 + 3) & (ln[:, 1] > by0 - 3) & (ln[:, 1] < by1 + 3)
            if not near.any():
                continue
            i0, i1 = max(np.argmax(near) - 1, 0), min(len(ln) - np.argmax(near[::-1]) + 1, len(ln))
            d, side = _dist_to_line(x, y, ln[i0:i1])
            off = d * side
            g = s["gauge"] / 2
            z -= s["depth"] * (np.exp(-((off - g) / s["width"]) ** 2) + np.exp(-((off + g) / s["width"]) ** 2))
    return z


def _rough(x, y, amp_wave, seed):
    """Deterministic roughness of unit amplitude ~1: a few sines of 1x … 6x the shortest wave."""
    rng = np.random.default_rng(seed)
    z = np.zeros(np.shape(x))
    for mult, amp in ((6.0, 1.0), (2.6, 0.55), (1.0, 0.3)):
        for _ in range(3):
            a = rng.uniform(0, 2 * np.pi)
            k = 2 * np.pi / (mult * amp_wave)
            z += amp * np.sin(k * (math.cos(a) * x + math.sin(a) * y) + rng.uniform(0, 2 * np.pi)) / 3
    return z


class Surface:
    """DRIVE-API section 9 for land: height / normal / kind / grip at world points (arrays in, arrays out)."""

    def __init__(self, t: TR.Terrain, stamps=(), rough: bool = True):
        self.t, self.stamps, self.rough = t, list(stamps), rough
        self.names = [n for n in TR.LAYERS]
        self.W = np.stack([t.layers[n] for n in self.names])            # (8, n, n)

    def _weights(self, x, y):
        t = self.t
        fx = np.clip((np.asarray(x, float) + t.half) / t.step, 0, t.n - 1.000001)
        fy = np.clip((np.asarray(y, float) + t.half) / t.step, 0, t.n - 1.000001)
        i, j = np.floor(fy).astype(int), np.floor(fx).astype(int)
        u, v = fx - j, fy - i
        W = self.W
        return (W[:, i, j] * (1 - u) + W[:, i, j + 1] * u) * (1 - v) + (W[:, i + 1, j] * (1 - u) + W[:, i + 1, j + 1] * u) * v

    def coarse(self, x, y):
        return self.t.sample(x, y)

    def height(self, x, y):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        z = self.t.sample(x, y)
        if self.rough:
            w = self._weights(x, y)
            for k, n in enumerate(self.names):
                amp, wave = ROUGH[n]
                if amp > 0 and w[k].max() > 0.01:
                    z = z + w[k] * amp * _rough(x, y, wave, 100 + k)
        if self.stamps:
            z = z + stamps_height(self.stamps, x, y)
        return z

    def normal(self, x, y, d: float = 0.25):
        zx = (self.coarse(x + d, y) - self.coarse(x - d, y)) / (2 * d)
        zy = (self.coarse(x, y + d) - self.coarse(x, y - d)) / (2 * d)
        n = np.stack([-zx, -zy, np.ones(np.shape(zx))], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def kind(self, x, y):
        return np.argmax(self._weights(x, y), axis=0)                    # index into TR.LAYERS

    def grip(self, x, y):
        w = self._weights(x, y)
        g = np.array([GRIP[n] for n in self.names])
        return (w * g[:, None]).sum(0) / np.maximum(w.sum(0), 1e-9)


# =====================================================================================================================
# fine tiles under a drive's corridor (what Build makes) – from a Surface or from any mesh
# =====================================================================================================================

class FineTiles:
    """Heights every ``step`` (5 cm) in square tiles of ``n`` cells, only where a corridor passes. ``height(x, y)`` is
    bilinear inside a tile and falls back to ``coarse`` outside (0.5 m terrain)."""

    def __init__(self, half: float, step: float = 0.05, n: int = 128, coarse=None):
        self.half, self.step, self.n = half, step, n
        self.size = step * n
        self.m = int(math.ceil(2 * half / self.size))
        self.slot = np.full((self.m, self.m), -1, np.int32)
        self.z = np.zeros((0, n + 1, n + 1), np.float32)
        self.coarse = coarse
        self.keys = []

    def tiles_for(self, xy: np.ndarray, half_width: float):
        """Tile indices (i = y, j = x) touched by a corridor of ``half_width`` round the line ``xy``."""
        out = set()
        r = int(math.ceil(half_width / self.size))
        ti = np.floor((xy[:, 1] + self.half) / self.size).astype(int)
        tj = np.floor((xy[:, 0] + self.half) / self.size).astype(int)
        for i, j in set(zip(ti.tolist(), tj.tolist())):
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if 0 <= i + a < self.m and 0 <= j + b < self.m:
                        cx = (j + b + 0.5) * self.size - self.half
                        cy = (i + a + 0.5) * self.size - self.half
                        d = np.hypot(xy[:, 0] - cx, xy[:, 1] - cy).min()
                        if d < half_width + 0.71 * self.size:
                            out.add((i + a, j + b))
        return sorted(out)

    def grid_of(self, i, j):
        g = np.arange(self.n + 1) * self.step
        X, Y = np.meshgrid(j * self.size - self.half + g, i * self.size - self.half + g)     # [row = y, col = x]
        return X, Y

    def fill(self, tiles, height_fn):
        new = [k for k in tiles if self.slot[k] < 0]
        if not new:
            return 0
        Z = np.empty((len(new), self.n + 1, self.n + 1), np.float32)
        for q, (i, j) in enumerate(new):
            X, Y = self.grid_of(i, j)
            Z[q] = height_fn(X, Y)
            self.slot[i, j] = len(self.z) + q
        self.z = np.concatenate([self.z, Z])
        self.keys += new
        return len(new)

    def height(self, x, y):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        fx = (x + self.half) / self.step
        fy = (y + self.half) / self.step
        tj = np.clip(np.floor(fx / self.n).astype(int), 0, self.m - 1)
        ti = np.clip(np.floor(fy / self.n).astype(int), 0, self.m - 1)
        q = self.slot[ti, tj]
        lx = np.clip(fx - tj * self.n, 0, self.n - 1e-6)
        ly = np.clip(fy - ti * self.n, 0, self.n - 1e-6)
        j, i = np.floor(lx).astype(int), np.floor(ly).astype(int)
        u, v = lx - j, ly - i
        qq = np.maximum(q, 0)
        Z = self.z
        h = (Z[qq, i, j] * (1 - u) + Z[qq, i, j + 1] * u) * (1 - v) + (Z[qq, i + 1, j] * (1 - u) + Z[qq, i + 1, j + 1] * u) * v
        if (q < 0).any():
            c = self.coarse(x, y) if self.coarse is not None else 0.0
            h = np.where(q >= 0, h, c)
        return h

    @property
    def megabytes(self):
        return self.z.nbytes / 1e6


def raster_mesh(V: np.ndarray, F: np.ndarray, tiles: FineTiles, keys):
    """ANY mesh -> the fine tiles ``keys``: every triangle drawn from above into the 5 cm grid (the highest surface
    wins), in NumPy – no rays. V (n x 3) world metres, F (m x 3) triangles. Returns the tiles' heights (k, n+1, n+1),
    NaN where no triangle covers a point."""
    st, n, half = tiles.step, tiles.n, tiles.half
    out = np.full((len(keys), n + 1, n + 1), -np.inf, np.float32)
    tri = V[F]                                                        # (m, 3, 3)
    lo, hi = tri[:, :, :2].min(1), tri[:, :, :2].max(1)
    for q, (i, j) in enumerate(keys):
        x0, y0 = j * tiles.size - half, i * tiles.size - half
        sel = (hi[:, 0] >= x0) & (lo[:, 0] <= x0 + tiles.size) & (hi[:, 1] >= y0) & (lo[:, 1] <= y0 + tiles.size)
        T = tri[sel]
        if not len(T):
            continue
        a0 = np.clip(np.floor((lo[sel, 0] - x0) / st).astype(int), 0, n)
        a1 = np.clip(np.ceil((hi[sel, 0] - x0) / st).astype(int), 0, n)
        b0 = np.clip(np.floor((lo[sel, 1] - y0) / st).astype(int), 0, n)
        b1 = np.clip(np.ceil((hi[sel, 1] - y0) / st).astype(int), 0, n)
        span = np.maximum(a1 - a0, b1 - b0) + 1
        zt = out[q]
        for size in (2, 4, 8, 16, 32, 64, 129):                      # triangles grouped by how many cells they span
            grp = np.nonzero((span <= size) & (span > (size // 2 if size > 2 else 0)))[0] if size < 129 else \
                np.nonzero(span > 64)[0]
            if not len(grp):
                continue
            for c0 in range(0, len(grp), max(1, 400000 // (size * size))):
                g = grp[c0:c0 + max(1, 400000 // (size * size))]
                ii = b0[g][:, None] + np.arange(size)[None, :]            # rows (y)
                jj = a0[g][:, None] + np.arange(size)[None, :]            # cols (x)
                ok_i, ok_j = ii <= n, jj <= n
                px = x0 + np.minimum(jj, n) * st                          # (g, size)
                py = y0 + np.minimum(ii, n) * st
                A, B, C = T[g, 0], T[g, 1], T[g, 2]
                den = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
                den = np.where(np.abs(den) < 1e-12, 1e-12, den)
                PX, PY = px[:, None, :], py[:, :, None]                   # (g, rows, cols)
                w0 = ((B[:, 1] - C[:, 1])[:, None, None] * (PX - C[:, 0][:, None, None])
                      + (C[:, 0] - B[:, 0])[:, None, None] * (PY - C[:, 1][:, None, None])) / den[:, None, None]
                w1 = ((C[:, 1] - A[:, 1])[:, None, None] * (PX - C[:, 0][:, None, None])
                      + (A[:, 0] - C[:, 0])[:, None, None] * (PY - C[:, 1][:, None, None])) / den[:, None, None]
                w2 = 1.0 - w0 - w1
                e = -1e-6
                inside = (w0 >= e) & (w1 >= e) & (w2 >= e) & ok_i[:, :, None] & ok_j[:, None, :]
                z = w0 * A[:, 2][:, None, None] + w1 * B[:, 2][:, None, None] + w2 * C[:, 2][:, None, None]
                gi, ri, ci = np.nonzero(inside)
                np.maximum.at(zt, (ii[gi, ri], jj[gi, ci]), z[gi, ri, ci].astype(np.float32))
    out[np.isinf(out)] = np.nan
    return out


# =====================================================================================================================
# a road as a ready path
# =====================================================================================================================

def lane_line(road_line: np.ndarray, offset: float) -> np.ndarray:
    """The road's centre line moved ``offset`` m to the right (driving on the right)."""
    d = np.gradient(road_line[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    return road_line[:, :2] + np.stack([d[:, 1], -d[:, 0]], 1) * offset


if __name__ == "__main__":
    t0 = time.perf_counter()
    t, line, track = make_site()
    print("site %.2f s; road %.0f m; track %.0f m; heights %.1f … %.1f m" % (
        time.perf_counter() - t0, np.hypot(*np.diff(line[:, :2], axis=0).T).sum(),
        np.hypot(*np.diff(track, axis=0).T).sum(), t.h.min(), t.h.max()))
