"""Invented tools for the prototype and its tests: closed meshes in metres, x = forward, the origin at the ground line."""
import math

import numpy as np


def plough(depth=0.8, width=0.5, above=0.7):
    w = width / 2
    low = [(0.35, 0.0, -depth), (-0.45, w * 0.8, -depth), (-0.45, -w * 0.8, -depth)]
    top = [(-0.05, 0.0, above), (-0.45, w * 1.15, above), (-0.45, -w * 1.15, above)]
    f = [[0, 2, 1], [3, 4, 5], [0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]]
    return np.array(low + top, float), np.array(f)


def box(lx, ly, lz, at=(0, 0, 0)):
    x, y, z = lx / 2, ly / 2, lz / 2
    v = np.array([[a, b, c] for a in (-x, x) for b in (-y, y) for c in (-z, z)], float) + np.asarray(at, float)
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def join(*parts):
    vs, fs, n = [], [], 0
    for v, f in parts:
        vs.append(v)
        fs.append(f + n)
        n += len(v)
    return np.concatenate(vs), np.concatenate(fs)


def tyre(radius=0.6, width=0.4, lugs=22, lug=0.035):
    """A tyre with a chevron tread, axle along y, centre at the origin."""
    n = 72
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    w = width / 2
    rings = [(radius * 0.55, -w * 0.9), (radius * 0.9, -w), (radius, -w * 0.8), (radius, w * 0.8), (radius * 0.9, w),
             (radius * 0.55, w * 0.9)]
    v = np.array([[r * math.cos(t), y, r * math.sin(t)] for r, y in rings for t in a])
    f = []
    m = len(rings)
    for k in range(m):
        for i in range(n):
            p, q = k * n + i, k * n + (i + 1) % n
            r, s = ((k + 1) % m) * n + i, ((k + 1) % m) * n + (i + 1) % n
            f += [(p, r, q), (q, r, s)]
    parts = [(v, np.array(f))]
    for i in range(lugs):
        for side in (-1, 1):
            t = 2 * math.pi * (i + (0.5 if side > 0 else 0)) / lugs
            b, bf = box(0.05, w * 0.95, lug * 2, (0, 0, 0))
            c, s = math.cos(0.5 * side), math.sin(0.5 * side)
            b = b @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T + (0, side * w * 0.47, radius)
            ct, st = math.cos(t), math.sin(t)
            b = b @ np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]]).T
            parts.append((b, bf))
    return join(*parts)
