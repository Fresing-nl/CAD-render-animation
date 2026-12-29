"""Stones in a hopper (task 0907b): one bent sheet with real stones on it."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M


def stones(v, x0, x1, half, floor, level, seed=1, size=.05, mat="gravel"):
    """A heap between ``x0`` and ``x1``, ``level`` high in the middle, lower at the walls; close by with stones lying on it."""
    g = np.random.default_rng(seed)
    nx, ny = v.pick((26, 14), (12, 7), (5, 3))
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(-half, half, ny), indexing="ij")
    hill = lambda x, y: level - .16 * (np.abs(y) / half) ** 2 - .10 * np.cos((x - x0) / (x1 - x0) * 2 * np.pi * max(1, round((x1 - x0) / 3))) - .06             # noqa: E731
    Z = np.maximum(hill(X, Y) + g.normal(0, .012 if v.near else 0, X.shape), floor + .02)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)[None]).ravel()
    out = [M.part("STONES", mat, P, np.concatenate([np.stack([i, i + ny, i + ny + 1], 1), np.stack([i, i + ny + 1, i + 1], 1)]), 60)]
    if v.close:
        n = int(min(900, 34 * (x1 - x0) * 2 * half))
        base = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
        F = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        x, y = g.uniform(x0 + size, x1 - size, n), g.uniform(-half + size, half - size, n)
        r = g.uniform(.5, 1.15, n) * size
        V = base[None] * g.uniform(.55, 1.0, (n, 6, 1)) + g.normal(0, .14, (n, 6, 3))
        a = g.uniform(0, 2 * np.pi, n)
        c, s = np.cos(a), np.sin(a)
        R = np.stack([np.stack([c, -s, 0 * c], -1), np.stack([s, c, 0 * c], -1), np.stack([0 * c, 0 * c, 0 * c + 1], -1)], 1)
        V = np.einsum("nij,nkj->nki", R, V) * r[:, None, None] + np.stack([x, y, np.maximum(hill(x, y), floor + .02) + r * .3], -1)[:, None]
        q = M.part("STONES LUMPS", mat, V.reshape(-1, 3), (F[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3), 10)
        q.even = True
        out.append(q)
    return out


def falling(v, x0, x1, y, wide, z0, z1, seed=1, size=.045, mat="gravel"):
    """Stones that run out: a dense curtain between ``z1`` and the ground ``z0``, wider below, a small heap where they land."""
    g = np.random.default_rng(seed)
    n = int(v.pick(480, 170, 20) * (x1 - x0))
    t = np.sqrt(g.uniform(0, 1, n))                                    # (they get faster: further apart below)
    p = np.stack([g.uniform(x0, x1, n), y + g.normal(0, wide * (.28 + .30 * t), n), z1 + (z0 - z1) * t], 1)
    base = np.array([[x_, y_, z_] for x_ in (-1, 1) for y_ in (-1, 1) for z_ in (-1, 1)], float) * .62
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    R, _r = np.linalg.qr(g.normal(size=(n, 3, 3)))
    R[:, :, 0] *= np.linalg.det(R)[:, None]
    V = np.einsum("nij,nkj->nki", R, base[None] * g.uniform(.6, 1, (n, 1, 3)) + g.normal(0, .10, (n, 8, 3))) * (g.uniform(.6, 1.15, n) * size)[:, None, None] + p[:, None]
    q = M.part("STONES FALLING", mat, V.reshape(-1, 3), (F[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 3), 10)
    q.even = True
    return [q, *stones(v, x0 - .15, x1 + .15, wide * 2.0, z0 - .22, z0 + .10, seed + 1)]
