"""Fewer triangles where nobody looks (task 0891c): inner sides, undersides, what lies behind a cover – the small forklifts' own modules use it.
And ``revolve`` that never comes out inside out."""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..kit import BVHTree, Part


def revolve(name, mat, prof, *more, **kw):
    """``kit.revolve`` with its outside always outside: the profile may be drawn either way round."""
    P = np.asarray(prof, float)
    r, h = P[:, 0], P[:, 1]
    return kit.revolve(name, mat, P if (r * np.roll(h, -1) - np.roll(r, -1) * h).sum() > 0 else P[::-1], *more, **kw)


def ring(name, mat, prof, n=12):
    """A plain turned shape for the light level, exactly ``n`` sides about y; ``prof`` = [(radius, along)] from the inner side outwards."""
    a = np.arange(n) * 2 * math.pi / n
    V, T = [], []
    for r, h in prof:
        V.append(np.stack([r * np.cos(a), 0 * a + h, r * np.sin(a)], 1) if r > 0 else np.array([[0, h, 0]]))
    at = np.cumsum([0] + [len(v) for v in V])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    for k in range(len(V) - 1):
        p, q = at[k], at[k + 1]
        if len(V[k]) > 1:
            T.append(np.stack([p + i, (q + i) if len(V[k + 1]) > 1 else 0 * i + q, p + j], 1))
        if len(V[k + 1]) > 1:
            T.append(np.stack([(p + j) if len(V[k]) > 1 else 0 * i + p, q + i, q + j], 1))
    return kit.part(name, mat, np.concatenate(V), np.concatenate(T), 40)


def light_wheel(m, R, W, rim, face, mat):
    """Twelve sides and no hole: the tyre, its disc set back on the outer side, a flat one behind."""
    b = W / 2
    m.add(ring("TYRE", "solid_rubber", [(rim, -.80 * b), (R, -.84 * b), (R, .84 * b), (rim, .80 * b)]), ring("DISC", mat, [(rim, .80 * b), (0, face)]), ring("DISC", "castiron", [(0, -.80 * b), (rim, -.80 * b)]))


def ways(n=64, low=-.20):
    """Directions one looks from: all round, down to a little from below."""
    g, out = (1 + 5 ** .5) / 2, []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        if z > low:
            r = math.sqrt(1 - z * z)
            out.append((r * math.cos(2 * math.pi * i / g), r * math.sin(2 * math.pi * i / g), z))
    return np.array(out)


def box(x0, x1, y0, y1, z0, z1):
    """A block that hides what lies behind it, of another module: (points, triangles)."""
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    T = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    return V, T


CLEAR = ("clear", "glass", "pane")


def hidden(parts, extra=(), least=300, only=None) -> dict:
    """{number of the part: which of its triangles no look from outside meets}. What moves on its own (a door, the
    steering wheel) hides nothing but itself, and nothing hides it: it may stand open."""
    P = [(p.V, p.T, p.node) for p in parts if p.mat not in CLEAR] + [(V, T, "body") for V, T in extra]
    D, trees, out = ways(), {}, {}

    def tree(node):
        if node not in trees:
            use = [(V, T) for V, T, n in P if n == node]
            at = np.cumsum([0] + [len(V) for V, _T in use])
            trees[node] = BVHTree.FromPolygons(np.concatenate([V for V, _T in use]).tolist(), np.concatenate([T + a for (_V, T), a in zip(use, at)]).tolist())
        return trees[node]
    for k, p in enumerate(parts):
        if len(p.T) < least or p.mat in CLEAR or only is not None and p.name not in only:
            continue
        c, n = p.V[p.T].mean(1), kit._normals(p.V, p.T)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        cast, dark, face = tree(p.node).ray_cast, np.ones(len(c), bool), n @ D.T
        for i, (a, q) in enumerate(zip((c + n * .0008).tolist(), face)):
            w = np.flatnonzero(q > .06)
            for d in D[w[np.argsort(-q[w], kind="stable")]].tolist():
                if cast(a, d)[0] is None:
                    dark[i] = False
                    break
        _u, at = np.unique(p.V.round(5), axis=0, return_inverse=True)                   # one row of triangles round what is seen stays
        T = at.reshape(-1)[p.T]
        lit = np.zeros(len(_u), bool)
        lit[T[~dark].ravel()] = True
        out[k] = dark & ~lit[T].any(1)
    return out


def coarse(p: Part, dark, share=.08) -> Part:
    """The part with its triangles ``dark`` made ``share`` as many; their border stays point for point, the rest is not touched."""
    u, first, at = np.unique(p.V.round(6), axis=0, return_index=True, return_inverse=True)
    V, T = p.V[first], at.reshape(-1)[p.T]
    S = T[dark]
    S = S[(S[:, 0] != S[:, 1]) & (S[:, 1] != S[:, 2]) & (S[:, 0] != S[:, 2])]
    if len(S) < 24:
        return p
    E = np.sort(np.concatenate([S[:, [0, 1]], S[:, [1, 2]], S[:, [2, 0]]]), 1)
    code, n = np.unique(E[:, 0] * len(V) + E[:, 1], return_counts=True)
    rim = np.stack([code[n == 1] // len(V), code[n == 1] % len(V)], 1)
    x = len(V)                                                                         # two fans on every edge of the border hold its points
    hold = np.concatenate([np.concatenate([rim, np.full((len(rim), 1), x + i)], 1) for i in (0, 1)]) if len(rim) else np.zeros((0, 3), int)
    W = np.concatenate([V, [V.mean(0) + (9, 9, 9), V.mean(0) + (9, 9, -9)]])
    W1, S1 = kit.decimate(W, np.concatenate([S, hold]), int(share * len(S)) + len(hold))
    S1 = S1[(np.abs(W1[S1] - V.mean(0)) < 8).all((1, 2))]
    q = kit.part(p.name, p.mat, W1, S1, 35, p.node)
    keep = p.T[~dark]
    used, K = np.unique(keep, return_inverse=True)
    return Part(p.name, p.mat, np.concatenate([p.V[used], q.V]), np.concatenate([K.reshape(-1, 3), q.T + len(used)]), np.concatenate([p.N[used], q.N]), p.node, p.lamp, p.zone)


def lighter(m, extra=(), share=.08, least=0, only=None):
    """The sheet's pieces with fewer triangles where nobody looks. ``extra`` = blocks (``box``) of what other modules put in front."""
    if m.light:
        return
    for k, dark in hidden(m.parts, extra, least or (160 if m.close else 90), only).items():
        p = m.parts[k]
        if p.uv is None and dark.sum() > 30:
            m.parts[k] = coarse(p, dark, share)
