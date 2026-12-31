"""Shapes put together for a railway's bridges, tunnels and walls (task 0904g): beams, plates, boxes with broken edges, bolts, things swept along a
track. No Blender.

``Mesh`` collects them; every closed piece is turned so that its faces look out. A point carries what the looks need: ``at`` = (metres along the piece, metres up,
a number of the piece's own 0 … 1, or 2 … 3 where the looks
take the place in the world) and ``low`` = how far under its piece's upper edge it lies (rain runs down from there)."""

from __future__ import annotations

import math

import numpy as np

MATS = ("concrete", "steel", "timber", "wall", "zinc", "rubber", "rail", "lamp", "paint", "dark", "stone", "brick", "leaf", "moss", "rock", "sign", "marks")
MAT = {m: i for i, m in enumerate(MATS)}


class Mesh:
    def __init__(self, seed: int = 1):
        self.V, self.F, self.M, self.S, self.A, self.L = [], [], [], [], [], []
        self.n = 0
        self.rng = np.random.default_rng(seed)

    # ---- the one door --------------------------------------------------------------------------------------------------
    def add(self, V, faces, mat, at=None, low=None, smooth=False, closed=True):
        """``faces``: one or more arrays (k, 3 or 4) of numbers of ``V``. ``closed``: a solid; turned when its faces look in."""
        V = np.asarray(V, float).reshape(-1, 3)
        faces = [np.asarray(f, np.int64) for f in (faces if isinstance(faces, (list, tuple)) else [faces]) if len(f)]
        if closed:
            c = V.mean(0)
            vol = 0.0
            for f in faces:
                a, b, d = V[f[:, 0]] - c, V[f[:, 1]] - c, V[f[:, 2]] - c
                vol += (np.cross(a, b) * d).sum()
                if f.shape[1] == 4:
                    vol += (np.cross(a, d) * (V[f[:, 3]] - c)).sum()
            if vol < 0.0:
                faces = [f[:, ::-1] for f in faces]
        if at is None:
            at = np.stack([V[:, 0] * 0.7 + V[:, 1] * 0.7, V[:, 2], np.full(len(V), 2.0 + 0.99 * self.rng.random())], 1)
        self.V.append(V)
        self.A.append(np.asarray(at, float))
        self.L.append(np.broadcast_to(np.asarray(V[:, 2].max() - V[:, 2] if low is None else low, float), (len(V),)))
        for f in faces:
            self.F.append((f + self.n).astype(np.int32))
            self.M.append(np.full(len(f), MAT[mat], np.int32))
            self.S.append(np.full(len(f), bool(smooth)))
        self.n += len(V)

    def data(self) -> dict:
        """``co`` (n, 3), ``loops``, ``counts``, ``mat``, ``smooth``, ``at`` (n, 3), ``low``."""
        if not self.V:
            z = np.zeros(0, np.int32)
            return dict(co=np.zeros((0, 3)), loops=z, counts=z, mat=z, smooth=z.astype(bool), at=np.zeros((0, 3)), low=np.zeros(0))
        return dict(co=np.concatenate(self.V), loops=np.concatenate([f.ravel() for f in self.F]),
                    counts=np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in self.F]), mat=np.concatenate(self.M),
                    smooth=np.concatenate(self.S), at=np.concatenate(self.A), low=np.concatenate(self.L))

    # ---- boxes ---------------------------------------------------------------------------------------------------------
    def boxes(self, O, X, Y, Z, mat, edge: float = 0.0, low=None):
        """Many blocks: middle ``O`` (n, 3) and their half sides ``X``, ``Y``, ``Z`` (n, 3). ``edge``: m its edges are broken."""
        O = np.asarray(O, float).reshape(-1, 3)
        n = len(O)
        if not n:
            return
        X, Y, Z = (np.broadcast_to(np.asarray(v, float), (n, 3)) for v in (X, Y, Z))
        flip = (np.cross(X, Y) * Z).sum(1) < 0
        X = np.where(flip[:, None], -X, X)
        s = np.array([(i, j, k) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)], float)
        tone = self.rng.random(n)
        lx = np.linalg.norm(X, axis=1)
        if edge <= 0.0:
            V = O[:, None] + s[None, :, :1] * X[:, None] + s[None, :, 1:2] * Y[:, None] + s[None, :, 2:] * Z[:, None]
            f = np.array([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
            k, tri, S = 8, None, s
        else:
            e = [np.minimum(edge / np.maximum(np.linalg.norm(v, axis=1), 1e-9), 0.45)[:, None, None] for v in (X, Y, Z)]
            c = np.repeat(s, 3, 0)                         # three points per corner: moved in along two of the axes
            a = np.tile(np.eye(3), (8, 1))                 # the axis on whose face the point lies
            q = [c[None, :, i:i + 1] * (1.0 - e[i] * (1.0 - a[None, :, i:i + 1])) for i in range(3)]
            V = O[:, None] + q[0] * X[:, None] + q[1] * Y[:, None] + q[2] * Z[:, None]
            f, tri, S = _CHAMFER[0], _CHAMFER[1], c
            k = 24
        base = (np.arange(n) * k)[:, None, None]
        F = [(f[None] + base).reshape(-1, 4)] + ([(tri[None] + base).reshape(-1, 3)] if tri is not None else [])
        at = np.empty((n, k, 3))
        at[..., 0], at[..., 1], at[..., 2] = S[None, :, 0] * lx[:, None] + tone[:, None] * 7.0, V[..., 2], tone[:, None] * 0.99 + 2.0
        w = (V[..., 2].max(1)[:, None] - V[..., 2]) if low is None else np.broadcast_to(np.asarray(low, float).reshape(-1, 1), (n, k))
        self.add(V.reshape(-1, 3), F, mat, at.reshape(-1, 3), w.ravel(), closed=False)

    # ---- bars ----------------------------------------------------------------------------------------------------------
    def bars(self, A, B, sec, up, mat, smooth=False):
        """Straight members from ``A`` to ``B`` (n, 3) with a section (``i_beam`` …) whose height looks to ``up`` (3,) or (n, 3)."""
        A, B = np.asarray(A, float).reshape(-1, 3), np.asarray(B, float).reshape(-1, 3)
        n = len(A)
        if not n:
            return
        d = B - A
        long = np.linalg.norm(d, axis=1)
        d = d / np.maximum(long, 1e-9)[:, None]
        up = np.broadcast_to(np.asarray(up, float), (n, 3))
        z = up - (up * d).sum(1)[:, None] * d
        z = z / np.maximum(np.linalg.norm(z, axis=1), 1e-9)[:, None]
        y = np.cross(z, d)
        pts, caps = sec
        k = len(pts)
        off = pts[None, :, :1] * y[:, None] + pts[None, :, 1:] * z[:, None]
        V = np.stack([A[:, None] + off, B[:, None] + off], 1).reshape(n, 2 * k, 3)
        i = np.arange(k)
        side = np.stack([i, (i + 1) % k, (i + 1) % k + k, i + k], 1)
        area = 0.5 * float((pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]).sum())
        if area < 0:
            side = side[:, ::-1]
        ends = np.asarray(caps)
        a = pts[ends]
        turn = ((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])) > 0
        far = np.where(turn[:, None], ends, ends[:, ::-1])                        # seen from the far end: against the clock
        base = (np.arange(n) * 2 * k)[:, None, None]
        F = [(side[None] + base).reshape(-1, 4), (far[None] + k + base).reshape(-1, ends.shape[1]), (far[None, :, ::-1] + base).reshape(-1, ends.shape[1])]
        tone = self.rng.random(n)
        at = np.empty((n, 2 * k, 3))
        at[:, :k, 0], at[:, k:, 0] = tone[:, None] * 5.0, tone[:, None] * 5.0 + long[:, None]
        at[..., 1] = np.tile(pts[:, 1], 2)[None] + 0.37 * np.tile(pts[:, 0], 2)[None]
        at[..., 2] = tone[:, None]
        top = np.maximum(A[:, 2], B[:, 2])
        self.add(V.reshape(-1, 3), F, mat, at.reshape(-1, 3), np.minimum(np.maximum(top[:, None] + pts[:, 1].max() - V[..., 2], 0), 1.0).ravel(), smooth, closed=False)

    def bolts(self, P, N, r: float = 0.017, high: float = 0.016, mat="steel"):
        """Heads of bolts on a plate: places (n, 3), the way they look (3,) or (n, 3)."""
        P = np.asarray(P, float).reshape(-1, 3)
        N = np.broadcast_to(np.asarray(N, float), P.shape)
        self.bars(P - N * 0.002, P + N * high, tube(r, 6), np.where(np.abs(N[:, 2:]) > 0.9, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)), mat)

    # ---- plates --------------------------------------------------------------------------------------------------------
    def plate(self, P, normal, thick: float, mat, at=None):
        """A flat piece with the outline ``P`` (k, 3), convex, ``thick`` along ``normal`` (half to each side)."""
        P, nrm = np.asarray(P, float), np.asarray(normal, float)
        k = len(P)
        V = np.vstack([P - 0.5 * thick * nrm, P + 0.5 * thick * nrm])
        i = np.arange(k)
        fan = np.stack([np.zeros(k - 2, int), np.arange(1, k - 1), np.arange(2, k)], 1)
        side = np.stack([i, (i + 1) % k, (i + 1) % k + k, i + k], 1)
        t = self.rng.random()
        if at is None:
            at = np.stack([V @ _flat(nrm), V[:, 2], np.full(2 * k, 2.0 + 0.99 * t)], 1)
        self.add(V, [fan[:, ::-1], fan + k, side], mat, at)

    # ---- along a track --------------------------------------------------------------------------------------------------
    def sweep(self, P, N, prof, mat, caps=True, along=None, smooth=False, low=None, closed=True, own=None, up=None):
        """A section carried along: places ``P`` (n, 3), left ``N`` (n, 2); ``prof`` (k, 2) or (n, k, 2) = (metres left, metres up), a closed
        ring when ``closed``. ``caps``: its ends are closed."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        n = len(P)
        prof = np.broadcast_to(np.asarray(prof, float), (n, *np.shape(prof)[-2:]))
        k = prof.shape[1]
        V = np.empty((n, k, 3))
        V[..., :2] = P[:, None, :2] + N[:, None] * prof[..., :1]
        V[..., 2] = P[:, None, 2] + prof[..., 1]
        i, j = np.meshgrid(np.arange(n - 1), np.arange(k if closed else k - 1), indexing="ij")
        i, j = i.ravel(), j.ravel()
        h = (j + 1) % k
        F = [np.stack([i * k + j, i * k + h, (i + 1) * k + h, (i + 1) * k + j], 1)]
        if caps and closed:
            t = triangles(prof[0])
            F += [t, triangles(prof[-1])[:, ::-1] + (n - 1) * k]
        if along is None:
            along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))])
        at = np.empty((n, k, 3))
        ring = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(prof[0], axis=0), axis=1))])
        at[..., 0], at[..., 1], at[..., 2] = np.asarray(along)[:, None], ring[None] if up is None else up, self.rng.random() if own is None else own
        w = prof[..., 1].max(1)[:, None] - prof[..., 1] if low is None else np.broadcast_to(low, (n, k))
        if caps and closed:                                # (the ring's faces look one way: against the clock seen from the front = out behind)
            a = prof[0]
            s = 0.5 * float((a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]).sum())
            if s > 0:
                F[0] = F[0][:, ::-1]
            F[1] = F[1][:, ::-1] if _turn(prof[0], F[1]) > 0 else F[1]
            q = F[2] - (n - 1) * k
            F[2] = F[2] if _turn(prof[-1], q) > 0 else F[2][:, ::-1]
            # (left, up) seen along the way: left is to the left, so against the clock looks back
            F = [F[0], F[1][:, ::-1], F[2][:, ::-1]]
        self.add(V.reshape(-1, 3), F, mat, at.reshape(-1, 3), w.ravel(), smooth, closed=caps and closed)


def _turn(p, F):
    a = p[F]
    return float(((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])).sum())


def _flat(n):
    v = np.cross((0.0, 0.0, 1.0), n)
    h = np.linalg.norm(v)
    return v / h if h > 1e-6 else np.array([1.0, 0.0, 0.0])


def _chamfer():
    s = [(i, j, k) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    num = {(c, a): 3 * n + a for n, c in enumerate(s) for a in range(3)}
    q = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for w in (-1, 1):
            ring = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]
                c[a], c[b], c[d] = w, u, v
                ring.append(num[tuple(c), a])
            q.append(ring if w > 0 else ring[::-1])
            for x in (-1, 1):                              # the broken edge between face a (w) and face b (x)
                lo, hi = [0, 0, 0], [0, 0, 0]
                lo[a], lo[b], lo[d] = w, x, -1
                hi[a], hi[b], hi[d] = w, x, 1
                e = [num[tuple(lo), a], num[tuple(lo), b], num[tuple(hi), b], num[tuple(hi), a]]
                q.append(e if w * x > 0 else e[::-1])
    t = []
    for c in s:
        e = [num[c, 0], num[c, 1], num[c, 2]]
        t.append(e if c[0] * c[1] * c[2] > 0 else e[::-1])
    return np.array(q), np.array(t)


_CHAMFER = _chamfer()


def triangles(p) -> np.ndarray:
    """A flat ring of points (k, 2), also one with dents, as triangles (ears cut off)."""
    p = np.asarray(p, float)
    idx = list(range(len(p)))
    area = float((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum())
    sg = 1.0 if area >= 0 else -1.0
    cr = lambda a, b, c: sg * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))      # noqa: E731
    out = []
    while len(idx) > 3:
        best = None
        for n in range(len(idx)):
            i, j, k = idx[n - 1], idx[n], idx[(n + 1) % len(idx)]
            c = cr(p[i], p[j], p[k])
            if c < -1e-12:
                continue
            if any(cr(p[i], p[j], p[q]) > 1e-10 and cr(p[j], p[k], p[q]) > 1e-10 and cr(p[k], p[i], p[q]) > 1e-10 for q in idx if q not in (i, j, k)):
                continue
            best = n
            break
        if best is None:
            best = 0
        out.append((idx[best - 1], idx[best], idx[(best + 1) % len(idx)]))
        idx.pop(best)
    out.append(tuple(idx))
    return np.array(out)


# --------------------------------------------------------------------------------------------------------------------
# sections: (points (k, 2) = (across, up) round it, the quads / triangles that close its end)

def rect(w: float, h: float):
    a, b = 0.5 * w, 0.5 * h
    return np.array([(-a, -b), (a, -b), (a, b), (-a, b)]), np.array([(0, 1, 2, 3)])


def i_beam(w: float, h: float, tf: float, tw: float):
    a, b, c, d = 0.5 * w, 0.5 * h, 0.5 * tw, 0.5 * h - tf
    p = [(-a, -b), (-c, -b), (c, -b), (a, -b), (a, -d), (c, -d), (c, d), (a, d), (a, b), (c, b), (-c, b), (-a, b), (-a, d), (-c, d), (-c, -d), (-a, -d)]
    return np.array(p), np.array([(0, 1, 14, 15), (1, 2, 5, 14), (2, 3, 4, 5), (14, 5, 6, 13), (13, 6, 9, 10), (6, 7, 8, 9), (12, 13, 10, 11)])


def angle(w: float, t: float):
    p = np.array([(0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w)]) - 0.3 * w
    return p, np.array([(0, 1, 2, 3), (0, 3, 4, 5)])


def tube(r: float, n: int = 8):
    w = (np.arange(n) + 0.5) * 2 * math.pi / n
    p = np.stack([r * np.cos(w), r * np.sin(w)], 1)
    return p, np.array([(i, i + 1, n - 2 - i, n - 1 - i) for i in range(n // 2 - 1)])


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
