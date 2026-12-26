"""The big trucks' painted skins (task 0891c): a body asked once, on a grid close to its surface, and from then on read from that grid.

A counterweight is a formula of a dozen cuts with true rounds; asked three million times over it took minutes. ``Net`` asks it only at the grid's points beside the surface (one side
of a machine that is the same on both) and reads all else between them with a cubic that bends without a jump: a sharp hollow becomes a round of about one grid cell, so evening the
triangles comes to an end there too."""
from __future__ import annotations

import numpy as np

from .. import kit
from .. import machine_kit as K
from . import truck_small_hidden as H

B = 8                                                                # points of the grid along a block
OFF = (np.arange(4)[:, None, None] * 121 + np.arange(4)[None, :, None] * 11 + np.arange(4)[None, None, :]).reshape(-1)


def _weights(t):
    """How much each of four points beside a place counts (a cubic B-spline)."""
    s = 1 - t
    return np.stack([s ** 3, 3 * t ** 3 - 6 * t * t + 4, 3 * s ** 3 - 6 * s * s + 4, t ** 3], 1) / 6


def fine(pts, r):
    """``machine_kit.soft`` for a painted body's outline: drawn so finely that its corners' own short straights do not show (5° each on a round of 40 cm do)."""
    return K.soft(pts, r, 5.0 if K.light() else 1.5)


class Net:
    def __init__(self, f: K.Sd, g: float):
        self.f, self.g = f, g
        lo, hi = np.asarray(f.lo, float), np.asarray(f.hi, float)
        self.even = bool(lo[1] < 0 < hi[1] and abs(lo[1] + hi[1]) < 1e-3)
        if self.even:                                                # the same on both sides?
            P = np.random.default_rng(3).uniform(lo, hi, (900, 3))
            self.even = bool(np.abs(f(P) - f(P * [1, -1, 1])).max() < 3e-4)
        self.lo = lo - 2.5 * g
        if self.even:
            self.lo[1] = -3.0 * g
        self.n = -(-(np.ceil((hi - self.lo) / g).astype(int) + 4) // B)                  # blocks
        n = self.n
        I = np.stack(np.meshgrid(*[np.arange(q) for q in n], indexing="ij"), 3).reshape(-1, 3)
        self.far = K._ask(f, self.lo + (I * B + (B - 1) / 2) * g).astype(np.float32)
        near = np.flatnonzero(np.abs(self.far) < 1.15 * B * g)
        self.slot = np.full(len(I), -1)
        self.slot[near] = np.arange(len(near))
        self.at = I = I[near]
        k = np.stack(np.meshgrid(*[np.arange(4)] * 3, indexing="ij"), 3).reshape(-1, 3)
        C = K._ask(f, self.lo + ((I[:, None] * B + k[None] * 2).reshape(-1, 3) + .5) * g).reshape(-1, 4, 4, 4)
        D = np.clip(np.stack(np.gradient(C, axis=(1, 2, 3)), 0), -2 * g, 2 * g)         # (where the formula jumps, far beside the body, no step across it)
        self.v = V = np.empty((len(I), B, B, B), np.float32)
        for o in np.ndindex(2, 2, 2):                                # first from the point in the middle of every eight, then asked where the surface is
            V[:, o[0]::2, o[1]::2, o[2]::2] = C + sum(D[c] * (.25 if o[c] else -.25) for c in range(3))
        ask = np.repeat(np.repeat(np.repeat(np.abs(C) < 2.3 * g, 2, 1), 2, 2), 2, 3)
        J = np.argwhere(ask)
        V[ask] = K._ask(f, self.lo + (I[J[:, 0]] * B + J[:, 1:]) * g)
        p = np.arange(-1, B + 2)
        b, q = p // B, p % B
        loc = (q[:, None, None] * B * B + q[None, :, None] * B + q[None, None, :]).reshape(-1)
        nb = np.stack(np.meshgrid(b, b, b, indexing="ij"), 3).reshape(-1, 3)
        way, which = np.unique(nb, axis=0, return_inverse=True)
        which = which.reshape(-1)
        self.pad = np.empty((len(I), 1331), np.float32)
        flat = V.reshape(len(I), -1)
        for j, w in enumerate(way):
            N = I + w
            ok = ((N >= 0) & (N < n)).all(1)
            c = (np.clip(N, 0, n - 1) * [n[1] * n[2], n[2], 1]).sum(1)
            s = np.where(ok, self.slot[c], -1)
            m = np.flatnonzero(which == j)
            self.pad[:, m] = np.where((s >= 0)[:, None], flat[np.maximum(s, 0)][:, loc[m]], np.where(ok, self.far[c], .2)[:, None])

    def __call__(self, P):
        P = np.asarray(P, float)
        out = np.empty(len(P))
        for a in range(0, len(P), 40000):
            out[a:a + 40000] = self._read(P[a:a + 40000])
        return out

    def _read(self, P):
        q = P - self.lo
        if self.even:
            q[:, 1] = np.abs(P[:, 1]) - self.lo[1]
        q /= self.g
        i = np.floor(q).astype(int)
        b = i >> 3
        ok = ((i >= 0) & (b < self.n)).all(1)
        s = np.where(ok, self.slot[(np.clip(b, 0, self.n - 1) * [self.n[1] * self.n[2], self.n[2], 1]).sum(1)], -1)
        t, l = q - i, i & 7
        D = self.pad.reshape(-1)[((np.maximum(s, 0) * 1331 + l[:, 0] * 121 + l[:, 1] * 11 + l[:, 2])[:, None] + OFF)].reshape(-1, 16, 4).astype(float)
        D = np.einsum("nik,nk->ni", D, _weights(t[:, 2])).reshape(-1, 4, 4)
        v = np.einsum("nik,nk,ni->n", D, _weights(t[:, 1]), _weights(t[:, 0]))
        away = np.flatnonzero(s < 0)
        if len(away):
            v[away] = self.f(P[away])
        return v

    def surface(self):
        """The surface as triangles, a point in every cell it runs through (as ``machine_kit.nets``), read block by block; of a body the same on both sides only one half. Its cells are two
        of the grid wide: where it bends it is divided later, on the grid itself."""
        g, N = 2 * self.g, self.n * B // 2
        code = lambda C: (C[:, 0] * N[1] + C[:, 1]) * N[2] + C[:, 2]                                    # noqa: E731
        corner = np.array([(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)])
        cells, points, edges = [], [], ([], [], [])
        for a in range(0, len(self.at), 1500):
            D = self.pad[a:a + 1500].reshape(-1, 11, 11, 11)
            S = D < 0
            at = lambda q, o: q[:, 1 + 2 * o[0]:9 + 2 * o[0]:2, 1 + 2 * o[1]:9 + 2 * o[1]:2, 1 + 2 * o[2]:9 + 2 * o[2]:2]              # noqa: E731
            c = [at(S, o) for o in corner]
            w = np.argwhere(np.logical_or.reduce(c) & ~np.logical_and.reduce(c))
            C = self.at[a + w[:, 0]] * B // 2 + w[:, 1:]
            if self.even:
                w, C = w[C[:, 1] >= 1], C[C[:, 1] >= 1]
            e = np.stack([D[w[:, 0], 1 + 2 * (w[:, 1] + o[0]), 1 + 2 * (w[:, 2] + o[1]), 1 + 2 * (w[:, 3] + o[2])] for o in corner], 1).astype(float)
            V, n = np.zeros((len(C), 3)), np.zeros(len(C))
            for i, o in enumerate(corner):
                for ax in range(3):
                    if not o[ax]:
                        j = i + (4, 2, 1)[ax]
                        x = (e[:, i] < 0) != (e[:, j] < 0)
                        q = np.repeat(o[None].astype(float), len(C), 0)
                        q[:, ax] += np.where(x, e[:, i] / np.where(x, e[:, i] - e[:, j], 1), 0)
                        V += np.where(x[:, None], q, 0)
                        n += x
            cells.append(code(C)), points.append(self.lo + (C + V / n[:, None]) * g)
            for ax in range(3):
                w = np.argwhere(c[0] != c[(4, 2, 1)[ax]])
                E = self.at[a + w[:, 0]] * B // 2 + w[:, 1:]
                into = c[0][tuple(w.T)]
                if self.even:
                    ok = E[:, 1] >= (1 if ax == 1 else 2)
                    E, into = E[ok], into[ok]
                edges[ax].append(np.concatenate([E, into[:, None]], 1))
        cells, P = np.concatenate(cells), np.concatenate(points)
        if not len(cells):
            raise ValueError("nothing there: the body is empty")
        k = np.argsort(cells)
        self.cells, P = cells[k], P[k]
        half = (self.cells // N[2]) % N[1] == 1 if self.even else None
        for _ in range(2):
            gr, v = K._grad(self.sd, P)
            P = P - np.clip(v / np.maximum((gr * gr).sum(1), .2), -g, g)[:, None] * gr
        if self.even:
            P[half, 1] = 0
        Q = []
        for ax in range(3):
            E = np.concatenate(edges[ax])
            into, E = E[:, 3].astype(bool), E[:, :3]
            u, k = np.eye(3, dtype=int)[(ax + 1) % 3], np.eye(3, dtype=int)[(ax + 2) % 3]
            f4 = np.stack([np.searchsorted(self.cells, code(E - d)) for d in (u + k, k, 0 * u, u)], 1)
            f4 = np.where(into[:, None], f4, f4[:, ::-1])
            Q.append(f4)
            if self.even:
                f4 = f4[E[:, 1] >= 2] if ax == 1 else f4
                Q.append(np.where(half[f4], f4, f4 + len(P))[:, ::-1])
        Q = np.concatenate(Q)
        if self.even:
            P = np.concatenate([P, P * [1, -1, 1]])
            used, Q = np.unique(Q, return_inverse=True)
            P, Q = P[used], Q.reshape(-1, 4)
        return P, K.tris(Q)

    def beside(self, P):
        """Whether each point lies by the surface: in a cell it runs through or one next to it."""
        q = np.asarray(P, float) - self.lo
        if self.even:
            q[:, 1] = np.abs(P[:, 1]) - self.lo[1]
        C, N, out = np.floor(q / self.g / 2).astype(int), self.n * B // 2, np.zeros(len(P), bool)
        for o in np.ndindex(3, 3, 3):
            D = C + np.array(o) - 1
            c = (D[:, 0] * N[1] + D[:, 1]) * N[2] + D[:, 2]
            out |= self.cells[np.minimum(np.searchsorted(self.cells, c), len(self.cells) - 1)] == c
        return out

    @property
    def sd(self):
        return K.Sd(self, self.f.lo, self.f.hi)


def _back(f, V, T, most, net):
    """Points that evening the triangles threw off the body come back onto it, between their neighbours."""
    for _ in range(6):
        bad = np.abs(f(V)) > most                                    # (far beside it a body's formula may be zero once more: so near the first surface too)
        bad |= ~net.beside(V)
        if not bad.any():
            break
        e = np.unique(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=0)
        e = e[bad[e[:, 0]] & ~bad[e[:, 1]]]
        S, n = np.zeros_like(V), np.zeros(len(V))
        np.add.at(S, e[:, 0], V[e[:, 1]])
        np.add.at(n, e[:, 0], 1)
        k = np.flatnonzero(n > 0)
        P = S[k] / n[k, None]
        for _i in range(3):
            gr, v = K._grad(f, P)
            P = P - np.clip(v / np.maximum((gr * gr).sum(1), .2), -.02, .02)[:, None] * gr
        V = V.copy()
        V[k] = P
    return V


def skin(name, mat, f, g, rounds=8, most=None, off=None):
    """``truck_small_hidden.skin`` on a body read from a grid of ``g``."""
    close = K.close()
    most, off = most or (.00028 if close else .00035), off or (1.6 if close else 2.4)
    net = Net(f, g)
    f = net.sd
    V, T = net.surface()
    M = K.m3.Manifold(K.m3.Mesh64(V, T.astype(np.uint64)))
    if M.status() == K.m3.Error.NoError:
        me = M.simplify(.0009).to_mesh64()
        V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
    V, T = K.evened(f, V, T, off, rounds if close else min(rounds, 6))
    V, T = H._mended(f, V, T, H._shine(f, V))
    N = H._shine(f, V)
    if close:
        V, T, N = H._sleek(V, T, N, most)
    else:
        for again in (True, True, False):
            V, T, N = H._sleek(V, T, N, most, off=5.9, slim_=.015, away_=.60, turn=.5)
            T = K._flip(f, V, T, N, 2) if again else T
    V = _back(f, V, T, .35 * g, net)
    p = kit.part(name, mat, V, T, 40)
    n = H._shine(f, p.V)
    ok = np.einsum("ij,ij->i", n, p.N) > .60
    p.N[ok] = n[ok]
    return p
