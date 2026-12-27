"""The shine of a body that is a ``cushion`` cut to shape by others (task 0891f, round 2): the skid steers and the loader on steel tracks use it."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..kit import Part, solid

ON, SAME, SOFT = .0015, .966, np.cos(np.radians(32))


def true(p, c):
    """``earth_kit.true`` triangle by triangle: a triangle that lies on the cushion takes its shine from the cushion's own curve, any other from its own neighbours,
    so the edge between them stays an edge."""
    if not X.near() or not len(p.T):
        return p
    V, T = p.V, p.T
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    a = np.linalg.norm(f, axis=1)
    f = f / np.maximum(a, 1e-15)[:, None]
    g, off = c.at(V)
    gm, om = c.at(V[T].mean(1))
    near = off[T] < ON
    # a big flat triangle's middle lies on the curve just as its corners do; one across a cut corner does not
    own = near.all(1) & (om < ON) & (np.einsum("ij,ij->i", gm, f) > (SAME if X.K.close() else .92))
    thin = a < 2e-8
    N = np.zeros((len(T), 3, 3))
    N[own] = g[T[own]]
    # where the curve looks another way than the triangle by more than a facet's share, the triangle belongs to a cut
    bad = own[:, None] & (np.einsum("tcj,tj->tc", N, f) < (.966 if X.K.close() else .87))
    own &= ~bad.any(1)
    _, spot = np.unique(np.round(V, 6), axis=0, return_inverse=True)
    spot = spot.ravel()[T]
    rest = np.flatnonzero(~own)
    at: dict = {}
    for t in rest:
        for k in range(3):
            at.setdefault(spot[t, k], []).append(t)
    for t in rest:
        for k in range(3):
            q = np.array(at[spot[t, k]])
            d = f[q] @ f[t]
            q = q[(d > SOFT) & ~thin[q]] if not thin[t] else q[~thin[q]]
            n = (f[q] * a[q][:, None]).sum(0) if len(q) else f[t]
            N[t, k] = n / max(np.linalg.norm(n), 1e-15) if np.linalg.norm(n) > 1e-15 else (0, 0, 1)
    key = np.concatenate([np.round(V[T].reshape(-1, 3), 6), np.round(N.reshape(-1, 3), 3)], 1)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    q = Part(p.name, p.mat, V[T].reshape(-1, 3)[first], back.reshape(-1, 3), N.reshape(-1, 3)[first], p.node)
    return q


def pressed(name, mat, corners, radii, frame, w0, w1, r, n=None, seg=None, node="body"):
    """``earth_kit.pressed`` with this shine: a corner without a radius stays a corner."""
    M = X.cushion(corners, radii, frame, w0, w1, r, n or X.pick(10, 5, 1), seg or X.pick(6, 3, 1))
    return true(solid(name, mat, M, 32, node), X.Curve(corners, radii, frame, w0, w1, r))


def rows(V, T, axis, planes):
    """The same surface with points along planes across it, so it can be bent there."""
    V, T = [tuple(p) for p in np.asarray(V, float)], [tuple(int(i) for i in t) for t in T]
    for c in planes:
        new, out = {}, []

        def mid(i, j):
            q = (min(i, j), max(i, j))
            if q not in new:
                a, b = np.array(V[q[0]]), np.array(V[q[1]])
                new[q] = len(V)
                V.append(tuple(a + (b - a) * (c - a[axis]) / (b[axis] - a[axis])))
            return new[q]
        for t in T:
            s = [0 if abs(V[i][axis] - c) < 1e-9 else 1 if V[i][axis] > c else -1 for i in t]
            if min(s) >= 0 or max(s) <= 0:
                out.append(t)
                continue
            if 0 in s:                                                # one corner on it: two triangles
                k = s.index(0)
                a, b, d = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
                m = mid(b, d)
                out += [(a, b, m), (a, m, d)]
                continue
            k = next(i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3])
            a, b, d = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            m, n = mid(a, b), mid(d, a)
            out += [(a, m, n), (m, b, d), (m, d, n)]
        T = out
    return np.array(V), np.array(T, int)


def bent(name, mat, corners, radii, thick, rim, under, over, n, seg, step, node="body"):
    """A cap drawn from above, round at all its edges, then bent: its underside follows the line ``under``, its top the line ``over`` (points x, z; x falling or
    rising). Nothing is cut, so its shine runs through everywhere."""
    from ..kit import TOP
    M = X.cushion(corners, radii, TOP, 0.0, thick, rim, n, seg)
    c = X.Curve(corners, radii, TOP, 0.0, thick, rim)
    q = M.to_mesh()
    V, T = np.array(q.vert_properties, float)[:, :3], np.array(q.tri_verts, int)
    x0, x1 = V[:, 0].min(), V[:, 0].max()
    fine = np.linspace(x0 - .3, x1 + .3, 1200)
    w = max(int(.045 / (fine[1] - fine[0])), 1)

    def line(P):
        P = np.asarray(sorted((float(a), float(b)) for a, b in P))
        y = np.interp(fine, P[:, 0], P[:, 1])
        for _ in range(3):
            y = np.convolve(np.pad(y, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid")
        return y
    lo, hi = line(under), line(over) - thick
    # rows where the lines bend
    turn = np.abs(np.gradient(np.gradient(lo, fine), fine)) + np.abs(np.gradient(np.gradient(hi, fine), fine))
    run = np.cumsum(np.sqrt(turn) + .25)
    run = (run - np.interp(x0, fine, run)) / (np.interp(x1, fine, run) - np.interp(x0, fine, run))
    V, T = rows(V, T, 0, np.interp(np.linspace(0, 1, step + 2)[1:-1], run, fine))
    N, _ = c.at(V)
    f = lambda y, x: np.interp(x, fine, y)                            # noqa: E731
    r = rim if np.isscalar(rim) else max(rim)
    u = np.clip((V[:, 2] - r) / max(thick - 2 * r, 1e-6), 0, 1)
    a, b = f(lo, V[:, 0]), f(hi, V[:, 0])
    da, db = f(np.gradient(lo, fine), V[:, 0]), f(np.gradient(hi, fine), V[:, 0])
    hx = da * (1 - u) + db * u
    hz = np.where((u > 0) & (u < 1), (b - a) / max(thick - 2 * r, 1e-6), 0)
    V = V + np.stack([0 * a, 0 * a, a * (1 - u) + b * u], 1)
    N = np.stack([N[:, 0] - hx / (1 + hz) * N[:, 2], N[:, 1], N[:, 2] / (1 + hz)], 1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    return Part(name, mat, V, T, N, node)
