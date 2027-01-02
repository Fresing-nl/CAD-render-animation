"""What the loads are drawn with (task 0889d)."""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..heavy_parts._kit import bolts, slab                                                                   # noqa: F401
from ..kit import FRONT, SIDE, TOP, bar, circle, join, part, rbox, rect, revolve, tube                      # noqa: F401
from . import Load, Size                                                                                     # noqa: F401

STEEL = 7.85


def near() -> bool:
    return kit.LEVEL[0] != "light"


def lying(name, mat, prof, n=72, angle=30.0):
    """A closed profile [(radius, x)] turned round the x axis; its faces look out."""
    n = n if near() else 20
    P = np.asarray(prof, float)
    k = len(P)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = np.stack([np.repeat(P[:, 1:2], n, 1), np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a))], 2).reshape(-1, 3)
    i = np.arange(n)
    j = (i + 1) % n
    T = []
    for q in range(k):
        b, c = q * n, ((q + 1) % k) * n
        T += [np.stack([b + i, c + i, c + j], 1), np.stack([b + i, c + j, b + j], 1)]
    T = np.concatenate(T)
    if _volume(V, T) < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle)


def _volume(V, T) -> float:
    return float(np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum())


def upright(p):
    """A lying thing stood on its x = 0 end."""
    return p.moved(np.array([[0., 0, -1], [0, 1, 0], [1, 0, 0]]))


def sheet(name, mat, grid, angle=30.0, flip=False):
    """A surface through a grid of points (a, b, 3)."""
    G = np.asarray(grid, float)
    m, n = G.shape[:2]
    i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij"))
    a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return part(name, mat, G.reshape(-1, 3), T[:, ::-1] if flip else T, angle)


def pipe(name, mat, a, b, r, n=20):
    return tube(name, mat, [a, b], r, n if near() else 8)


def ladder(x, y, z0, z1, out=(0, 1), mat="load_yellow") -> list:
    """An upright ladder with its cage; ``out`` = the way it stands out (x, y)."""
    o = np.array([*out, 0.0])
    w = np.array([-o[1], o[0], 0]) * .22
    c = np.array([x, y, 0])
    up = lambda z: np.array([0, 0, z])                                # noqa: E731
    parts = [tube("LADDER", mat, [c + s * w + up(z0), c + s * w + up(z1)], .025, 6) for s in (1, -1)]
    if near():
        parts += [tube("LADDER RUNG", mat, [c + w + up(z), c - w + up(z)], .012, 5) for z in np.arange(z0 + .3, z1, .3)]
        a = np.linspace(0, math.pi, 7)
        for z in np.arange(z0 + 2.4, z1, 1.2):
            parts.append(tube("LADDER HOOP", mat, [c + w * 1.5 * math.cos(t) + o * .65 * math.sin(t) + up(z) for t in a], .012, 5))
    return parts


def rail(points, mat="load_yellow", high=1.1, closed=False) -> list:
    """A handrail along points of a floor."""
    P = np.asarray(points, float)
    up = np.array([0, 0, 1.0])
    parts = [tube("RAIL", mat, P + up * h, .024, 6, closed=closed) for h in ((high, high * .5) if near() else (high,))]
    if near():
        parts += [tube("RAIL POST", mat, [p, p + up * high], .022, 6) for p in P]
    return parts
