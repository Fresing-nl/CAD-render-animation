"""The small real things of the ground near the camera (task 0800, round 3), no Blender: grass tufts and turf, stones, clods and
the sand that lies against them – shapes about 1 m wide or 1 m high as plain arrays, and how many stand where."""

from __future__ import annotations

import math

import numpy as np

VERSION = 3
TURF_LIGHT = 1.75           # the short grass shades itself: so much lighter, it is as light as the picture under it
CELL = 0.25                 # m²: a terrain square; the numbers below are per square
WIND = 0.6                  # rad: the same as in ``tools/make_ground_tiles.py`` – sand rests behind what stands in it
# per sort of piece: how many per square right at the camera, how far (m) until the last one is gone, the sizes (m)
SORTS = {"tuft": (110, 10.0, (0.032, 0.095)), "turf": (56, 6.0, (0.09, 0.16)), "stone": (20, 11.0, (0.006, 0.036)),
         "clod": (3, 12.0, (0.018, 0.075)),         "drift": (3, 12.0, (0.018, 0.075))}
VARIANTS = 4
# true relief right at the camera, on grounds with lumps or something loose on them (not grass and gravel: they have pieces)
RELIEF_KINDS = ("sand", "mud", "snow", "rock", "dirt")
RELIEF_REACH = 4.5          # m from the camera (gone there, whole 1.5 m nearer)
RELIEF_CUTS = 5             # a square of 0.5 m in 32 x 32: 1.6 cm
RELIEF_FROM = 0.35          # heights below this stay on the terrain: the relief only rises
LOOSE_RISE = 0.36           # how much of a loose ground's own relief is real (more would bury the clods in it)
THICK = 0.012               # m: how thick loose ground lies a little inside its edge …
THICK_IN = 0.60             # … (this far inside, in the measure of ``ground_looks.heights``)


def tuft(seed: int) -> tuple:
    """A tuft 1 high: some 22 blades that fall outwards. (points, triangles, how far up each point is 0 … 1)"""
    rng = np.random.default_rng(8000 + seed)
    n, steps = 22, (0.0, 0.45, 0.8, 1.0)
    turn, r = rng.random(n) * 2 * math.pi, np.abs(rng.normal(0, 0.28, n))
    lean, tall = rng.uniform(0.15, 1.1, n), rng.uniform(0.45, 1.15, n)
    wide, face = rng.uniform(0.05, 0.085, n), turn + rng.normal(0, 0.6, n)
    x, y = r * np.cos(turn), r * np.sin(turn)
    V, F, up = [], [], []
    for k in range(n):
        c, s = math.cos(face[k]), math.sin(face[k])
        at = len(V)
        for t in steps:
            out, z = lean[k] * tall[k] * t * t, tall[k] * (t - 0.32 * lean[k] * t * t)
            w = wide[k] * (1 - t) * 0.5 + 0.004
            for side in ((-1, 1) if t < 1.0 else (0,)):
                V.append((x[k] + c * out - s * w * side, y[k] + s * out + c * w * side, z))
                up.append(t)
        F += [(at, at + 1, at + 3), (at, at + 3, at + 2), (at + 2, at + 3, at + 5), (at + 2, at + 5, at + 4),
              (at + 4, at + 5, at + 6)]
    return np.array(V, np.float32), np.array(F, np.int32), np.array(up, np.float32)


def turf(seed: int) -> tuple:
    """A piece of lawn 1 across: some 40 short thin blades, every way and at every slant – what closes the ground between
    the tufts right at the camera."""
    rng = np.random.default_rng(8300 + seed)
    n = 42
    r, turn = 0.5 * np.sqrt(rng.random(n)), rng.random(n) * 2 * math.pi
    way, lean = rng.random(n) * 2 * math.pi, rng.uniform(0.2, 1.5, n)
    long, wide = rng.uniform(0.16, 0.42, n) * (1.15 - 0.6 * r), rng.uniform(0.024, 0.042, n)
    V, F, up = [], [], []
    for k in range(n):
        c, s, at = math.cos(way[k]), math.sin(way[k]), len(V)
        for t in (0.0, 0.55, 1.0):
            a = lean[k] * (0.45 + 0.75 * t)                       # (it bends over more towards its tip)
            out, z = long[k] * t * math.sin(min(a, 1.5)), long[k] * t * math.cos(min(a, 1.35))
            w = wide[k] * 0.5 * (1.0 - 0.45 * t)
            for side in ((-1, 1) if t < 1.0 else (0,)):
                V.append((r[k] * math.cos(turn[k]) + c * out - s * w * side, r[k] * math.sin(turn[k]) + s * out + c * w * side, z))
                up.append(t)
        F += [(at, at + 1, at + 3), (at, at + 3, at + 2), (at + 2, at + 3, at + 4)]
    return np.array(V, np.float32), np.array(F, np.int32), np.array(up, np.float32)


def _ball(rings: int, around: int) -> tuple:
    V = [(0.0, 0.0, 1.0)]
    for i in range(1, rings):
        a = math.pi * i / rings
        V += [(math.sin(a) * math.cos(2 * math.pi * j / around), math.sin(a) * math.sin(2 * math.pi * j / around),
               math.cos(a)) for j in range(around)]
    V.append((0.0, 0.0, -1.0))
    F = [(0, 1 + j, 1 + (j + 1) % around) for j in range(around)]
    for i in range(rings - 2):
        a, b = 1 + i * around, 1 + (i + 1) * around
        for j in range(around):
            k = (j + 1) % around
            F += [(a + j, b + j, b + k), (a + j, b + k, a + k)]
    e = len(V) - 1
    F += [(e, e - around + (j + 1) % around, e - around + j) for j in range(around)]
    return np.array(V, float), np.array(F, np.int32)


def lump(seed: int, crumbly: bool) -> tuple:
    """A stone (flat broken faces) or a clod (``crumbly``: rounder, lumpy) about 1 across, a third of it in the ground."""
    rng = np.random.default_rng(8100 + seed + 50 * crumbly)
    V, F = _ball(9, 14) if crumbly else _ball(6, 9)
    r = np.full(len(V), 1.0)
    for _ in range(16 if crumbly else 13):                        # cut by planes all round
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        far = V @ d
        r = np.minimum(r, np.where(far > 0.2, rng.uniform(0.72, 0.95) / np.maximum(far, 0.2), 9.0))
    if crumbly:
        r = r * (1 + 0.03 * rng.normal(size=len(V)))
    V = V * r[:, None] * (0.5, rng.uniform(0.32, 0.46), rng.uniform(0.28, 0.4))
    V[:, 2] += 0.09
    return V.astype(np.float32), F, np.ones(len(V), np.float32)


def drift(seed: int) -> tuple:
    """Sand that came to rest behind something 1 across at the origin: a low tongue 2 … 3 long, high at the thing, its rim
    in the ground."""
    rng = np.random.default_rng(8200 + seed)
    n, m = 13, 9
    long, wide = rng.uniform(1.9, 2.8), rng.uniform(0.55, 0.75)
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    x = -0.55 + (long + 0.55) * u
    half = wide * np.sin(np.pi * np.clip(0.10 + 0.86 * u, 0, 1) ** 0.62) ** 0.8
    y = v * half + 0.10 * np.sin(3.1 * u + seed)
    z = 0.26 * (1 - u) ** 1.5 * (1 - v * v) ** 1.5 * np.minimum(1, 4 * u + 0.35) - 0.012
    c, s = math.cos(WIND), math.sin(WIND)
    V = np.stack([x * c - y * s, x * s + y * c, z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (i * m + j).ravel()
    F = np.concatenate([np.stack([a, a + m, a + m + 1], 1), np.stack([a, a + m + 1, a + 1], 1)])
    return V.astype(np.float32), F.astype(np.int32), np.ones(len(V), np.float32)


def shape(sort: str, seed: int) -> tuple:
    return {"tuft": tuft, "turf": turf, "drift": drift}.get(sort, lambda k: lump(k, sort == "clod"))(seed)
