"""The open ground round the machine (task 0638; no Blender): flat where the machine stands, low hills further off,
a rim beyond the haze. One grid whose lines pass along the edges of what must stay free (the Outdoor tab's terrain,
the quay): the cells inside are left out, so a terrain is never covered and never cut.

Metres, in the surroundings' frame (the machine's middle at 0, its floor at z = 0).
"""

from __future__ import annotations

import math
import random

import numpy as np

RADIUS = 3300.0           # how far the ground reaches (the view's near clip stays 0.01 m below 5 km: ``view_clip_start``)
RIM = 420.0               # the ground's end rises this much, inside the haze: no gap under the horizon from a crane
RIM_FROM = 2300.0
HILLS = 26.0              # m: the highest low hill, 700 … 1900 m away
STEP = 8.0                # m: the grid near the machine
BLEND = 45.0              # m: the ground meets a terrain's own edge over this width


def _smooth(a, b, v):
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lines(edges=(), near: float = 48.0, step: float = STEP, radius: float = RADIUS, grow: float = 1.13) -> np.ndarray:
    """Grid lines from -radius to radius: ``step`` apart near 0, further apart outwards, one on every edge given."""
    out = list(np.arange(0.0, near + step / 2, step))
    while out[-1] < radius:
        step *= grow
        out.append(out[-1] + step)
    out[-1] = radius
    both = sorted({round(v, 4) for v in out} | {round(-v, 4) for v in out})
    edges = sorted({round(float(e), 4) for e in edges if abs(e) < radius})
    keep = [v for v in both if all(abs(v - e) > 0.6 for e in edges)]        # no slivers beside an edge
    return np.array(sorted(keep + edges))


def hills(x, y) -> np.ndarray:
    """The ground's height far from the machine: 0 within 350 m, low hills, then the rim."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    r = np.hypot(x, y)
    n = (np.sin(x / 410.0 + 1.3) * np.cos(y / 350.0 - 0.7) + 0.6 * np.sin((x + 1.7 * y) / 263.0 + 2.1)
         + 0.4 * np.cos((1.4 * x - y) / 171.0 + 0.4))
    low = np.clip(0.5 + 0.28 * n, 0.0, 1.0) * HILLS * _smooth(350.0, 1300.0, r) * (1.0 - _smooth(1500.0, 2200.0, r))
    return low + RIM * np.clip((r - RIM_FROM) / (RADIUS - RIM_FROM), 0.0, 1.0) ** 2


def _rect_distance(x, y, rect) -> np.ndarray:
    x0, y0, x1, y1 = rect
    return np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0.0), np.maximum(np.maximum(y0 - y, y - y1), 0.0))


def mesh(holes=(), sinks=(), rim=None, coast: float | None = None,
         ditch: tuple | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(points, quads) of the ground, facing up.

    ``holes``: rectangles (x0, y0, x1, y1) left free. ``rim``: ``(rect, height(x, y))`` – the ground takes that height
    along the rectangle's edge (a terrain's own border). ``sinks``: rectangles where it lies 4 cm lower (under a floor
    of its own: a workshop's slab). ``coast``: only the land at y <= coast (the quay's edge).
    ``ditch`` (task 0815): (y, depth, x of the road that crosses it) – a ditch along x, filled up under the road."""
    holes = [tuple(float(v) for v in h) for h in holes]
    ex, ey = [], []
    for x0, y0, x1, y1 in holes:
        ex += [x0, x1]
        ey += [y0, y1]
    for x0, y0, x1, y1 in sinks:
        ex += [x0 - 1.0, x0, x1, x1 + 1.0]
        ey += [y0 - 1.0, y0, y1, y1 + 1.0]
    if rim is not None:                                    # finer lines along a terrain, so its border is followed
        x0, y0, x1, y1 = rim[0]
        ex += list(np.linspace(x0, x1, max(2, min(40, int((x1 - x0) / 4.0) + 1))))
        ey += list(np.linspace(y0, y1, max(2, min(40, int((y1 - y0) / 4.0) + 1))))
        for d in (3.0, 9.0, 20.0, BLEND):
            ex += [x0 - d, x1 + d]
            ey += [y0 - d, y1 + d]
    if coast is not None:
        ey.append(coast)
    if ditch is not None:
        ey += [ditch[0] + d for d in (-2.8, -0.9, 0.9, 2.8)]
        ex += [ditch[2] + d for d in (-6.4, -4.2, 4.2, 6.4)]
    xs, ys = lines(ex), lines(ey)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = hills(X, Y)
    if coast is not None:                                  # flat along the water
        Z *= _smooth(0.0, 260.0, coast - Y) * (np.hypot(X, Y) < RIM_FROM) + (np.hypot(X, Y) >= RIM_FROM)
    if ditch is not None:
        yd, deep, xr = ditch
        Z -= deep * (np.abs(Y - yd) < 0.95) * _smooth(4.3, 6.3, np.abs(X - xr)) * (1.0 - _smooth(380.0, 560.0, np.abs(X)))
    for rect in sinks:
        Z -= 0.04 * (_rect_distance(X, Y, rect) < 1e-6)
    if rim is not None:
        rect, height = rim
        x0, y0, x1, y1 = rect
        d = _rect_distance(X, Y, rect)
        near = d < BLEND
        if near.any():
            h = np.asarray(height(np.clip(X[near], x0, x1), np.clip(Y[near], y0, y1)), float)
            t = 1.0 - _smooth(0.0, BLEND, d[near])
            Z[near] = Z[near] * (1.0 - t) + h * t
    cx, cy = (X[:-1, :-1] + X[1:, 1:]) / 2, (Y[:-1, :-1] + Y[1:, 1:]) / 2
    keep = np.hypot(cx, cy) < RADIUS
    for x0, y0, x1, y1 in holes:
        keep &= ~((cx > x0) & (cx < x1) & (cy > y0) & (cy < y1))
    if coast is not None:
        keep &= cy < coast
    i, j = np.nonzero(keep)
    n = len(ys)
    quads = np.column_stack([i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1])
    used = np.unique(quads)
    renum = np.full(X.size, -1, np.int64)
    renum[used] = np.arange(len(used))
    pts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])[used]
    return pts, renum[quads]


def tree_rows(holes=(), clear: float = 330.0, count: int = 34, seed: int = 638, coast: float | None = None) -> list:
    """Hedgerows and woods far off: per row a list of rings (a low, uneven ridge) for a ``Loft``."""
    rng = random.Random(seed)
    out = []
    for k in range(count):
        r = clear * (1.0 + 3.6 * (k / count) ** 1.3)
        a = (k * 2.399963 + rng.uniform(-0.25, 0.25)) % (2 * math.pi)      # the golden angle: spread all round
        cx, cy = r * math.cos(a), r * math.sin(a)
        turn = a + math.pi / 2 + rng.uniform(-0.6, 0.6)
        length = rng.uniform(70.0, 260.0) * (0.6 + r / 1200.0)
        depth = rng.uniform(4.0, 9.0) if k % 3 else rng.uniform(18.0, 45.0)  # a hedgerow, or a wood
        height = rng.uniform(7.0, 13.0)
        n = max(6, int(length / 3.5))
        rings = []
        for i in range(n + 1):
            t = i / n - 0.5
            x = cx + t * length * math.cos(turn) + 6.0 * math.sin(t * 5.0 + k) * -math.sin(turn)
            y = cy + t * length * math.sin(turn) + 6.0 * math.sin(t * 5.0 + k) * math.cos(turn)
            env = min(1.0, 7.0 * (0.5 - abs(t)))
            crown = 0.5 + 0.5 * abs(math.sin(i * 0.83 + k)) ** 0.6        # crowns side by side, some higher
            h = max(0.3, height * crown * rng.uniform(0.75, 1.1) * (0.25 + 0.75 * env))
            w = depth * (0.4 + 0.6 * env) * rng.uniform(0.8, 1.15) / 2
            nx, ny = -math.sin(turn), math.cos(turn)
            z = float(hills(x, y)) - 1.0
            rings.append([(x - nx * w, y - ny * w, z), (x - nx * w * 0.9, y - ny * w * 0.9, z + 1.0 + h * 0.55),
                          (x - nx * w * 0.35, y - ny * w * 0.35, z + 1.0 + h),
                          (x + nx * w * 0.35, y + ny * w * 0.35, z + 1.0 + h * rng.uniform(0.85, 1.0)),
                          (x + nx * w * 0.9, y + ny * w * 0.9, z + 1.0 + h * 0.55), (x + nx * w, y + ny * w, z)])
        xs, ys = [p[0] for r_ in rings for p in r_], [p[1] for r_ in rings for p in r_]
        if coast is not None and max(ys) > coast - 60.0:
            continue
        if any(max(xs) > x0 - 60 and min(xs) < x1 + 60 and max(ys) > y0 - 60 and min(ys) < y1 + 60
               for x0, y0, x1, y1 in holes):
            continue
        out.append(rings)
    return out
