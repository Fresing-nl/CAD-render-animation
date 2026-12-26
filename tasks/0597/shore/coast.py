"""Study 0597, piece S: an invented coast made with study 0571's terrain prototype (no Blender).

The coast is a ``Terrain`` of ``tasks/0571/outdoor_proto/terrain.py`` (0571's O1 candidate): a regular grid of heights
(m, z up), the still water at ``LEVEL`` = 0, depth = level - height. Sea coordinates: the open sea at -x, the land at +x
(the sea's waves run towards +x by default: an ocean type's "From" 0°). The grid reaches -500 … +500 m both ways.

What is on it (all made up):
* a long beach whose waterline lies at x ~ 150 m;
* a **bay** round y = -80 m (the waterline set back to x ~ 270 m, a gentle 1:60 beach) with a **sandbar** 1.3 m high
  ~110 m off its waterline;
* a **headland** round y = +330 m (the waterline out at x ~ -40 m, a steep 1:15 beach);
* a small **island** at (-230, -330) rising 4 m out of the water;
* 1:30 elsewhere; the beach slope eases into a shelf that reaches ``H_OFF`` = 30 m at the offshore edge (x = -500) all
  along it, so the wave maps start on one depth;
* low dunes on the land (0571's fractal noise), the sand layer painted where the ground is within 2.5 m of the water.

``straight(...)`` makes a plain beach (0312's: one slope, no bar, no island) for the check against 0312's tables.
"""

from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in (ROOT, os.path.join(ROOT, "tasks", "0571", "outdoor_proto")):
    if p not in sys.path:
        sys.path.insert(0, p)

import terrain as TR  # noqa: E402  (study 0571's prototype)

HALF = 500.0
STEP = 2.0
H_OFF = 30.0
LEVEL = 0.0


def _gauss(v, mid, width):
    return np.exp(-((v - mid) / width) ** 2)


def shoreline_x(y):
    """x of the waterline along y: the beach at 150 m, the bay set back, the headland out."""
    return 150.0 + 120.0 * _gauss(y, -80.0, 170.0) - 190.0 * _gauss(y, 330.0, 75.0)


def beach_slope(y):
    """The beach slope at the waterline along y: 1:60 in the bay, 1:15 at the headland, 1:30 elsewhere."""
    inv = 30.0 + 30.0 * _gauss(y, -80.0, 150.0) - 15.0 * _gauss(y, 330.0, 90.0)
    return 1.0 / inv


def make(step: float = STEP, bar: bool = True, island: bool = True, dunes: bool = True, seed: int = 4):
    """The invented coast as a 0571 ``Terrain`` (water_level = LEVEL)."""
    t = TR.Terrain(half=HALF, step=step)
    X, Y = t.X, t.Y                                         # [row = y, col = x]
    xs = shoreline_x(Y)
    s = beach_slope(Y)
    d = xs - X                                              # m seaward of the waterline (< 0 = on land)
    d_e = xs + HALF                                         # the edge's distance from the waterline
    beach = s * np.maximum(d, 0.0)
    # shelf: depth = s d + c d^2 with c set per y so that depth(d_e) = H_OFF; c >= 0 always here (s d_e < H_OFF)
    c = np.maximum(H_OFF - s * d_e, 0.0) / d_e ** 2
    depth = beach + c * np.maximum(d, 0.0) ** 2
    if bar:                                                 # a sandbar in the bay, ~110 m off the waterline
        depth -= 1.3 * _gauss(d, 110.0, 22.0) * _gauss(Y, -80.0, 160.0)
    if island:                                              # 4 m above the water, ~45 m round at the waterline
        r = np.hypot(X + 230.0, Y + 330.0)
        depth -= (depth + 4.0) * np.exp(-(r / 55.0) ** 2)
    land = np.where(d < 0.0, s * (-d), 0.0)                 # the beach goes on up the same slope …
    land = 4.0 * np.tanh(land / 4.0)                        # … easing to a 4 m dune line
    if dunes:
        land += 1.5 * np.clip(-d / 60.0, 0.0, 1.0) * (TR.fbm(X, Y, 40.0, 4, seed) + 0.4)
    h = np.where(d >= 0.0, -depth, land)
    t.h = LEVEL + h
    t.water_level = LEVEL
    dep = LEVEL - t.h
    t.set_weight("sand", TR.smoothstep(-3.0, -2.0, -np.abs(dep + 0.5)) * 1.0)
    return t


def straight(step: float = STEP, slope: float = 1 / 30, x_shore: float = 100.0, h0: float = 30.0):
    """0312's plain beach: depth = clip((x_shore - x) slope, 0, h0), land rising the same slope (no bar, no island)."""
    t = TR.Terrain(half=HALF, step=step)
    depth = np.clip((x_shore - t.X) * slope, -4.0, h0)
    t.h = LEVEL - depth
    t.water_level = LEVEL
    return t


class DepthField:
    """Depth and its gradient at any point, bilinear on a terrain's grid (what the rays read).

    Off the grid the edge's value (the terrain prototype's ``sample`` does the same)."""

    def __init__(self, terrain):
        self.t = terrain
        self.half = terrain.half
        self.step = terrain.step
        dep = (terrain.water_level - terrain.h).astype(float)
        self.dep = dep
        gy, gx = np.gradient(dep, terrain.step)
        self.gx, self.gy = gx, gy
        self.n = dep.shape[0]

    def _idx(self, x, y):
        fx = np.clip((x + self.half) / self.step, 0, self.n - 1.000001)
        fy = np.clip((y + self.half) / self.step, 0, self.n - 1.000001)
        j, i = fx.astype(np.int64), fy.astype(np.int64)
        return i, j, fx - j, fy - i

    def sample(self, x, y):
        """(depth, d depth/dx, d depth/dy) at the points (one gather of the three per corner)."""
        if not hasattr(self, "_flat"):
            self._flat = np.stack([self.dep, self.gx, self.gy], -1).reshape(-1, 3)
        i, j, u, v = self._idx(np.asarray(x, float), np.asarray(y, float))
        f = i * self.n + j
        A = self._flat
        u = u[..., None]
        v = v[..., None]
        out = (np.take(A, f, 0) * (1 - u) + np.take(A, f + 1, 0) * u) * (1 - v) + \
            (np.take(A, f + self.n, 0) * (1 - u) + np.take(A, f + self.n + 1, 0) * u) * v
        return out[..., 0], out[..., 1], out[..., 2]

    def depth_at(self, x, y):
        return self.sample(x, y)[0]
