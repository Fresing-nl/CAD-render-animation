"""Test hulls with numbers known from formulas (task 0839c): a box, a rounded hull of any fullness, a catamaran. Metres,
the body's bottom at z = 0; (points, triangles[, exact])."""
import math

import numpy as np


def block_box(l, b, h, z0=0.0):
    x, y = l / 2, b / 2
    v = np.array([(sx * x, sy * y, z0 + z) for z in (0.0, h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    f = np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7),
                  (2, 7, 6), (3, 0, 4), (3, 4, 7)])
    return v, f


def moved(mesh, x=0.0, y=0.0, z=0.0):
    return mesh[0] + (x, y, z), mesh[1]


def joined(*meshes):
    n = np.cumsum([0] + [len(m[0]) for m in meshes])
    return np.concatenate([m[0] for m in meshes]), np.concatenate([m[1] + k for m, k in zip(meshes, n)])


def shape(l, b, t, depth, cb, stations=161, heights=61):
    """Half breadth ``b/2 (1 - |2x/l|^p) (z/t)^(1/p)`` up to the waterline at ``t``, straight sides above: a block
    coefficient of exactly ``cb`` with p/(p+1) = sqrt(cb)."""
    a = math.sqrt(cb)
    p = a / (1.0 - a)
    s = np.linspace(-1.0, 1.0, stations)
    x = l / 2 * np.sign(s) * (1.0 - (1.0 - np.abs(s)) ** 2)              # close together at the ends
    z = np.concatenate([t * np.linspace(0.0, 1.0, heights) ** 2, [depth]])
    fore = np.maximum(1.0 - np.abs(2 * x / l) ** p, 0.0)
    up = np.append((z[:-1] / t) ** (1 / p), 1.0)
    y = b / 2 * fore[:, None] * up[None, :]
    n, m = y.shape
    X, Z = np.broadcast_to(x[:, None], y.shape), np.broadcast_to(z, y.shape)
    v = np.concatenate([np.stack([X, y, Z], -1).reshape(-1, 3), np.stack([X, -y, Z], -1).reshape(-1, 3)])
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
    q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1)
    port = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    k, o = np.arange(n - 1), n * m
    top = np.stack([k * m + m - 1, o + k * m + m - 1, o + (k + 1) * m + m - 1, (k + 1) * m + m - 1], -1)
    deck = np.concatenate([top[:, [0, 1, 2]], top[:, [0, 2, 3]]])
    f = np.concatenate([port, port[:, ::-1] + o, deck])
    half = b / 2 * (1.0 - np.abs(np.linspace(-1, 1, 20001)) ** p)
    vol = l * b * t * cb
    return v, f, dict(kb=t * (p + 1) / (2 * p + 1), area=l * b * a, bm=2 / 3 * float((half ** 3).mean()) * l / vol)


def twin(l, b, demi, t, depth, cb):
    v, f, e = shape(l, demi, t, depth, cb)
    off = (b - demi) / 2
    return (*joined((v + (0, off, 0), f), (v - (0, off, 0), f)), e)
