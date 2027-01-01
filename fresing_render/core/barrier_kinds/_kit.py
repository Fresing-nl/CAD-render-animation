"""What every kind draws with: a line over the ground cut into bays, and boards, wires, stones, skins and leaves put on it, many
at once (task 1015f).

``Run`` = one unbroken stretch of a barrier. Two ways to draw on it:

* **by bays** (fences): ``bays(pitch)`` gives straight fields between posts; ``box``, ``wire``, ``plate`` take places in a
  field's own metres: ``u`` along it, ``v`` over the ground, ``w`` to its right. A field follows the slope (uprights stay
  upright) or stands level (``step``).
* **by the line** (walls, hedges): ``skin`` takes rows of points in the world; ``xy(s, side)`` gives them, mitred at corners.

Each point carries three numbers for its look: ``tone`` (0 … 1, one a board or stone), how old it is, metres over the ground."""

from __future__ import annotations

import math
import zlib

import numpy as np

from .. import area_shapes as AS
from . import CLOSE, FAR, NORMAL

STEP_MOST = 0.30           # m a level field may stand over the ground at its low end; steeper: it follows the slope
OFF = 0.12                 # m the ground may leave a field's straight foot before the field is halved


class Line(AS._Line):
    """``area_shapes._Line`` asked at many metres at once."""

    def __init__(self, points, closed: bool):
        super().__init__([tuple(map(float, p[:2])) for p in points], closed)
        self.A = np.asarray(self.at, float)
        self.Pt, self.Rt = np.asarray(self.pts, float), np.asarray(self.right, float)
        d = np.diff(self.Pt, axis=0)
        self.D = d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]

    def segs(self, s) -> np.ndarray:
        return np.clip(np.searchsorted(self.A, np.asarray(s, float) + 1e-9, side="right") - 1, 0, len(self.A) - 2)

    def xy(self, s, side=0.0) -> np.ndarray:
        """(… x 2) at ``s`` metres, ``side`` to the right; on a corner by its mitre."""
        s, side = np.broadcast_arrays(np.asarray(s, float), np.asarray(side, float))
        i = self.segs(s)
        d = self.D[i]
        out = self.Pt[i] + d * (s - self.A[i])[..., None] + np.stack([d[..., 1], -d[..., 0]], -1) * side[..., None]
        for k in (i, i + 1):
            on = np.abs(s - self.A[k]) < 1e-6
            if on.any():
                out[on] = (self.Pt[k] + self.Rt[k] * side[..., None])[on]
        return out


class Bays:
    """Fields between posts: ``P`` start, ``d`` way, ``L`` length, ``z0`` / ``z1`` foot at both ends, ``s`` metres along the line."""

    def __init__(self, P, d, L, z0, z1, s, leg):
        self.P, self.d, self.L, self.z0, self.z1, self.s, self.leg = P, d, L, z0, z1, s, leg
        self.n = len(L)
        self.all = np.arange(self.n)


def noise(P, size: float, seed: float = 0.0) -> np.ndarray:
    """Smooth noise -1 … 1 by place (… x 3), lumps of ``size`` m."""
    q = np.asarray(P, float) / size + seed * 17.31
    i = np.floor(q)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for c in range(8):
        o = np.array([c & 1, (c >> 1) & 1, c >> 2])
        k = i + o
        h = np.sin(k[..., 0] * 127.1 + k[..., 1] * 311.7 + k[..., 2] * 74.7) * 43758.5453
        w = np.prod(np.where(o, f, 1 - f), -1)
        out = out + w * (h - np.floor(h))
    return 2.0 * out - 1.0


_BOX = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], float)
# front (w+), back (w-), end, start, top, bottom – corners counter-clockwise from outside in (u, v, w), which is right-handed
_SIDES = np.array([(4, 5, 6, 7), (1, 0, 3, 2), (5, 1, 2, 6), (0, 4, 7, 3), (7, 6, 2, 3), (0, 1, 5, 4)])


class Run:
    def __init__(self, M, no, t, line: Line, s0, s1, h, wide, age, season, seed, level, free=(True, True), gates=(False, False), details=None):
        self.details = details or {}
        self.seed = seed
        self.M, self.no, self.t, self.line = M, no, t, line
        self.s0, self.s1, self.h, self.wide = float(s0), float(s1), float(h), float(wide)
        self.age, self.season, self.level = float(age), season, level
        self.close, self.far = level == CLOSE, level == FAR
        self.free = free                                    # its start and its end stand free (not on to the first point)
        self.gates = gates                                  # ... and are the posts of a gate, which ``gate`` draws
        p = np.round(line.xy(np.array([s0, s1])), 2)
        self.rng = np.random.default_rng((zlib.crc32(p.tobytes()), int(seed) & 0xFFFFFFFF))
        self.flip = float(self.rng.random())

    # ----------------------------------------------------------------------------------------------------- the ground
    def xy(self, s, side=0.0):
        return self.line.xy(s, side)

    def z(self, P) -> np.ndarray:
        P = np.asarray(P, float)
        return np.asarray(self.t.height(P[..., 0].ravel(), P[..., 1].ravel()), float).reshape(P.shape[:-1])

    def ground(self, s, side=0.0) -> np.ndarray:
        return self.z(self.xy(s, side))

    def legs(self) -> list:
        """[(from, to)] metres of the straight stretches."""
        at = [a for a in self.line.at if self.s0 + 0.02 < a < self.s1 - 0.02]
        v = [self.s0, *at, self.s1]
        return [(a, b) for a, b in zip(v[:-1], v[1:]) if b - a > 0.02]

    def along(self, every: float) -> np.ndarray:
        """Metres along it: evenly, and at its corners."""
        out = [np.linspace(a, b, max(1, math.ceil((b - a) / every)) + 1)[:-1] for a, b in self.legs()]
        return np.concatenate([*out, [self.s1]])

    # ------------------------------------------------------------------------------------------------------- the bays
    def bays(self, pitch: float, step: bool = False, lean: float = 0.0) -> Bays:
        """Fields at most ``pitch`` long between corners. ``step``: each stands level where the ground lets it. ``lean``: how far (m)
        a neglected post has sunk or risen."""
        S, E, leg = [], [], []
        for j, (a, b) in enumerate(self.legs()):
            v = np.linspace(a, b, max(1, math.ceil((b - a) / pitch - 0.02)) + 1)
            for _ in range(2 if not self.far else 0):        # (a hollow or a hump under a field: a post there)
                m = (v[:-1] + v[1:]) / 2
                off = np.abs(self.ground(m) - (self.ground(v[:-1]) + self.ground(v[1:])) / 2)
                bad = (off > OFF) & (np.diff(v) > 1.0)
                if not bad.any():
                    break
                v = np.sort(np.concatenate([v, m[bad]]))
            S.append(v[:-1])
            E.append(v[1:])
            leg.append(np.full(len(v) - 1, j))
        s, e = np.concatenate(S), np.concatenate(E)
        L = e - s
        P, d = self.xy(s + 1e-4), self.line.D[self.line.segs((s + e) / 2)]
        z0, z1 = self.z(P), self.z(P + d * L[:, None])
        if lean:
            j = lean * self.rng.uniform(-1, 1, len(s) + 1)
            z0, z1 = z0 + j[:-1], z1 + j[1:]
        if step:
            flat = np.abs(z1 - z0) <= STEP_MOST
            top = np.maximum(z0, z1)
            z0, z1 = np.where(flat, top, z0), np.where(flat, top, z1)
        return Bays(P, d, L, z0, z1, s, np.concatenate(leg))

    def posts(self, B: Bays, last: bool = True) -> tuple:
        """(fields, u) of the posts: one at each field's start, and one where a stretch ends."""
        i = list(B.all)
        u = [0.0] * B.n
        if last:
            i.append(B.n - 1)
            u.append(float(B.L[-1]))
        return np.array(i), np.array(u)

    def world(self, B: Bays, i, q) -> np.ndarray:
        """Points ``q`` (n x k x 3: u, v, w) of the fields ``i`` (n) in the world."""
        i = np.asarray(i)
        d = B.d[i][:, None]
        u, v, w = q[..., 0:1], q[..., 1], q[..., 2:3]
        xy = B.P[i][:, None] + d * u + np.stack([d[..., 1], -d[..., 0]], -1) * w
        z = B.z0[i][:, None] + (B.z1 - B.z0)[i][:, None] * (u[..., 0] / B.L[i][:, None]) + v
        return np.concatenate([xy, z[..., None]], -1)

    # ----------------------------------------------------------------------------------------------- put into the mesh
    def tones(self, n: int) -> np.ndarray:
        return self.rng.random(n)

    def _put(self, P, UV, look: str, tone, age, up, F, tri: bool = False) -> None:
        """Points (n x k x 3), one thing a row; ``F`` its faces (m x 3 or 4)."""
        n, k = P.shape[:2]
        if not n:
            return
        C = np.empty((n, k, 3))
        C[..., 0] = np.broadcast_to(np.asarray(tone, float).reshape(-1, 1) if np.ndim(tone) == 1 else tone, (n, k))
        a = np.asarray(self.age if age is None else age, float)
        C[..., 1] = np.broadcast_to(a.reshape(-1, 1) if a.ndim == 1 else a, (n, k))
        C[..., 2] = up
        b = self.M.points(P, UV, C.reshape(-1, 3))
        F = (np.asarray(F)[None] + np.arange(n)[:, None, None] * k).reshape(-1, np.shape(F)[-1]) + b
        (self.M.tris if tri else self.M.quads)(F, self.no[look])

    def box(self, B, i, u0, u1, v0, v1, w0, w1, look, tone=None, age=None, turn=0.0, about=None, slant=None, bottom=False, grain=None,
            lift=None) -> None:
        """Boxes in the fields ``i``. ``turn``: radians in the fence's plane, about ``about`` (u, v; default the middle of its top).
        ``slant``: how far (m) its top stands to the right. ``lift`` (n x 2): its start and its end raised (a sagging rail).
        ``grain``: "u" / "v" along which its look runs (default: the longer)."""
        i = np.atleast_1d(np.asarray(i, int))
        n = len(i)
        if not n:
            return
        b = np.stack([np.broadcast_to(np.asarray(x, float), (n,)) for x in (u0, u1, v0, v1, w0, w1)], -1)
        lo, hi = b[:, None, 0::2], b[:, None, 1::2]
        c = lo + (hi - lo) * _BOX[None]
        if lift is not None:
            c[..., 1] += np.where(_BOX[None, :, 0] > 0, np.asarray(lift)[:, 1:2], np.asarray(lift)[:, :1])
        if slant is not None:
            c[..., 2] += np.broadcast_to(np.asarray(slant, float), (n,))[:, None] * (c[..., 1] / np.maximum(hi[..., 1], 0.05)).clip(0, None)
        if np.any(turn):
            c = _turned(c, np.broadcast_to(np.asarray(turn, float), (n,)), about if about is not None
                        else (b[:, 0:2].mean(1), b[:, 3]))
        faces = _SIDES if bottom else _SIDES[:5]
        P = self.world(B, i, c)[:, faces.ravel()]
        size = np.abs(b[:, 1::2] - b[:, 0::2])
        g = grain or ("u" if np.median(size[:, 0]) > np.median(size[:, 1]) else "v")
        q = (lo + (hi - lo) * _BOX[None])[:, faces.ravel()]
        tone = self.tones(n) if tone is None else np.broadcast_to(np.asarray(tone, float), (n,))
        across = np.where(np.repeat(np.array([0, 0, 1, 1, 0, 0])[: len(faces)], 4)[None], q[..., 2], q[..., 0 if g == "v" else 1])
        if g == "u":
            across = np.where(np.repeat(np.array([0, 0, 0, 0, 1, 1])[: len(faces)], 4)[None], q[..., 2], across)
        UV = np.stack([across + (tone * 7.7)[:, None], q[..., 1 if g == "v" else 0] + (tone * 31.0)[:, None]], -1)
        self._put(P, UV, look, tone, age, c[:, faces.ravel(), 1], np.arange(len(faces) * 4).reshape(-1, 4))

    def plate(self, B, i, outline, w0, w1, look, tone=None, age=None, turn=0.0, about=None, slant=None) -> None:
        """Flat pieces cut to a convex ``outline`` (n x k x 2 or k x 2, counter-clockwise in u, v), from ``w0`` to ``w1``."""
        i = np.atleast_1d(np.asarray(i, int))
        n = len(i)
        if not n:
            return
        o = np.broadcast_to(np.asarray(outline, float), (n, *np.shape(outline)[-2:]))
        k = o.shape[1]
        w0, w1 = (np.broadcast_to(np.asarray(x, float), (n,))[:, None] for x in (w0, w1))
        f = np.concatenate([o, np.broadcast_to(w1[..., None], (n, k, 1))], -1)
        r = np.concatenate([o, np.broadcast_to(w0[..., None], (n, k, 1))], -1)
        j = (np.arange(k) + 1) % k
        side = np.stack([r, r[:, j], f[:, j], f], 2).reshape(n, k * 4, 3)
        c = np.concatenate([f, r[:, ::-1], side], 1)
        if slant is not None:
            c = c.copy()
            c[..., 2] += np.broadcast_to(np.asarray(slant, float), (n,))[:, None] * (c[..., 1] / max(float(o[..., 1].max()), 0.05)).clip(0, None)
        q = c
        if np.any(turn):
            c = _turned(c, np.broadcast_to(np.asarray(turn, float), (n,)), about if about is not None
                        else (o[..., 0].mean(1), o[..., 1].max(1)))
        tone = self.tones(n) if tone is None else np.broadcast_to(np.asarray(tone, float), (n,))
        UV = np.stack([q[..., 0] + q[..., 2] + (tone * 7.7)[:, None], q[..., 1] + (tone * 31.0)[:, None]], -1)
        P = self.world(B, i, c)
        fan = np.array([(0, a, a + 1) for a in range(1, k - 1)])
        self._put(P[:, :2 * k], UV[:, :2 * k], look, tone, age, c[:, :2 * k, 1], np.vstack([fan, fan + k]), True)
        self._put(P[:, 2 * k:], UV[:, 2 * k:], look, tone, age, c[:, 2 * k:, 1], np.arange(4 * k).reshape(-1, 4))

    def wire(self, B, i, way, r, look, sides: int = 0, tone=None, age=None, cap: bool = False) -> None:
        """Round bars and wires along ``way`` (n x k x 3: u, v, w) in the fields ``i``. ``sides`` 0: by the level."""
        i = np.atleast_1d(np.asarray(i, int))
        way = np.broadcast_to(np.asarray(way, float), (len(i), *np.shape(way)[-2:]))
        self.tube(self.world(B, i, way), r, look, sides, tone, age, cap, way[..., 1])

    def tube(self, P, r, look, sides: int = 0, tone=None, age=None, cap: bool = False, up=None) -> None:
        """The same with ``P`` (n x k x 3) in the world; ``r``: a number, one a bar, or n x k."""
        n, k = P.shape[:2]
        if not n:
            return
        m = sides or (8 if self.close else 3)
        d = np.empty_like(P)
        d[:, 1:-1] = P[:, 2:] - P[:, :-2]
        d[:, 0], d[:, -1] = P[:, 1] - P[:, 0], P[:, -1] - P[:, -2]
        d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-12)
        main = d[:, k // 2]
        a = np.where(np.abs(main[:, 2:3]) > 0.8, [[1.0, 0.0, 0.0]], [[0.0, 0.0, 1.0]])[:, None]
        x = np.cross(d, a)
        x /= np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)
        y = np.cross(d, x)
        r = np.asarray(r, float)
        r = np.broadcast_to(r.reshape(-1, 1) if r.ndim == 1 else r, (n, k))
        w = np.arange(m) * 2 * math.pi / m + (0.5 * math.pi if m == 3 else math.pi / m)
        ring = P[:, :, None] + r[..., None, None] * (x[:, :, None] * np.cos(w)[:, None] + y[:, :, None] * np.sin(w)[:, None])
        run = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
        tone = self.tones(n) if tone is None else np.broadcast_to(np.asarray(tone, float), (n,))
        UV = np.stack(np.broadcast_arrays((np.arange(m) / m * 2 * math.pi * float(np.mean(r)))[None, None] + tone[:, None, None] * 7.7,
                                          run[..., None] + tone[:, None, None] * 31.0), -1)
        if up is None:
            up = np.full((n, k), 1.0)
        a_ = None if age is None else np.asarray(age, float)
        j0, j1 = (v.ravel() for v in np.meshgrid(np.arange(k - 1), np.arange(m), indexing="ij"))
        F = np.column_stack([j0 * m + j1, j0 * m + (j1 + 1) % m, (j0 + 1) * m + (j1 + 1) % m, (j0 + 1) * m + j1])
        up = np.repeat(np.broadcast_to(up, (n, k)), m, 1)
        self._put(ring.reshape(n, -1, 3), UV.reshape(n, -1, 2), look, tone, a_, up, F)
        if cap:                                             # both ends closed, points of their own (a flat end)
            for e, turn in ((0, True), (k - 1, False)):
                o = np.arange(m)[::-1] if turn else np.arange(m)
                self._put(ring[:, e][:, o], UV[:, e][:, o], look, tone, a_, up[:, e * m:e * m + m],
                          np.array([(0, a, a + 1) for a in range(1, m - 1)]), True)

    def skin(self, P, look, UV, up, tone=None, age=None, turn: bool = False) -> None:
        """A sheet of points (n along x m upwards x 3) in the world, seen from the line's right (``turn``: from its left)."""
        n, m = P.shape[:2]
        i, j = (v.ravel() for v in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
        F = np.column_stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1])
        if turn:
            F = F[:, ::-1]
        one = np.asarray(self.flip if tone is None else tone, float)
        a = np.asarray(self.age if age is None else age, float)
        self._put(P.reshape(1, -1, 3), UV.reshape(1, -1, 2), look, np.broadcast_to(one, (n, m)).reshape(1, -1),
                  np.broadcast_to(a, (n, m)).reshape(1, -1), np.broadcast_to(np.asarray(up, float), (n, m)).reshape(1, -1), F)

    def stones(self, C, X, size, look, tone=None, age=None, up=None, rough: float = 0.16, fine: bool | None = None) -> None:
        """Stones with middles ``C`` (n x 3): long along ``X`` (n x 3, level), ``size`` (n x 3: long, deep, high), corners broken."""
        n = len(C)
        if not n:
            return
        Q, F = _stone(6 if (self.close if fine is None else fine) else 1)
        X = np.asarray(X, float)
        X = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
        Y = np.column_stack([-X[:, 1], X[:, 0], np.zeros(n)])
        Y /= np.maximum(np.linalg.norm(Y, axis=1, keepdims=True), 1e-9)
        Z = np.cross(X, Y)
        q = np.broadcast_to(Q, (n, *Q.shape))
        k = noise(Q[None] * 0.9 + self.rng.uniform(0, 90, (n, 1, 3)), 0.8)
        q = q * (1.0 + rough * k[..., None])
        if len(Q) > 8:                                       # broken faces: what stands out over some slanting planes is gone
            for _ in range(7):
                m = self.rng.normal(0, 1, (n, 3))
                m /= np.linalg.norm(m, axis=1, keepdims=True)
                most = np.abs(m).sum(1) * self.rng.uniform(0.60, 0.92, n)
                over = np.maximum(0.0, (q * m[:, None]).sum(-1) - most[:, None])
                q = q - over[..., None] * m[:, None]
        q = q * (np.asarray(size, float)[:, None] / 2)
        P = np.asarray(C, float)[:, None] + q[..., 0:1] * X[:, None] + q[..., 1:2] * Y[:, None] + q[..., 2:3] * Z[:, None]
        tone = self.tones(n) if tone is None else np.asarray(tone, float)
        UV = np.stack([q[..., 0] + q[..., 1] + tone[:, None] * 9.0, q[..., 2] + q[..., 1] * 0.5 + tone[:, None] * 13.0], -1)
        self._put(P, UV, look, tone, age, np.zeros(P.shape[:2]) + (0.5 if up is None else np.asarray(up)[:, None]), F)

    def leaves(self, P, N, long, look, broad: float = 0.55, tone=None, age=None, up=None, droop: float = 0.35, spread: float = 0.9,
               plain: bool = False) -> None:
        """Leaves on ``P`` (n x 3) looking along ``N`` (n x 3), ``long`` m each (a number or n): one folded face each, at CLOSE two
        with a bend; ``plain``: a triangle (half the cost, for the many of a hedge)."""
        n = len(P)
        if not n:
            return
        rg = self.rng
        N = np.asarray(N, float) + spread * rg.normal(0, 0.5, (n, 3))
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        T_ = rg.normal(0, 1, (n, 3))
        T_[:, 2] -= droop * 2.0
        T_ -= (T_ * N).sum(1, keepdims=True) * N
        T_ /= np.maximum(np.linalg.norm(T_, axis=1, keepdims=True), 1e-9)
        S = np.cross(N, T_)
        long = np.broadcast_to(np.asarray(long, float), (n,)) * rg.uniform(0.7, 1.25, n)
        if self.close and look in _SHAPES:
            q, F = _SHAPES[look]
        elif self.close:
            q = np.array([(0, 0, 0), (0.28, 0.44, 0.10), (0.66, 0.36, 0.08), (1, 0, -0.10), (0.66, -0.36, 0.08), (0.28, -0.44, 0.10),
                          (0.30, 0, 0.0), (0.68, 0, 0.0)])
            F = np.array([(0, 6, 1), (6, 7, 2), (6, 2, 1), (7, 3, 2), (0, 5, 6), (5, 4, 7), (5, 7, 6), (4, 3, 7)])
        elif plain:
            q = np.array([(0.12, -0.5, 0.05), (1, 0, -0.04), (0.12, 0.5, 0.05)])
            F = np.array([(0, 1, 2)])
        else:
            q = np.array([(0, 0, 0), (0.45, -0.5, 0.08), (1, 0, -0.04), (0.45, 0.5, 0.08)])
            F = np.array([(0, 1, 2, 3)])
        V = np.asarray(P, float)[:, None] + long[:, None, None] * (
            q[None, :, 0:1] * T_[:, None] + q[None, :, 1:2] * broad * S[:, None] + q[None, :, 2:3] * N[:, None])
        tone = self.tones(n) if tone is None else np.broadcast_to(np.asarray(tone, float), (n,))
        UV = np.broadcast_to(q[None, :, 1::-1] + [0.5, 0.0], (n, len(q), 2))
        self._put(V, UV, look, tone, age, np.broadcast_to(np.asarray(1.0 if up is None else up, float).reshape(-1, 1), (n, len(q))), F,
                  self.close or plain)

    # -------------------------------------------------------------------------------------------- what time does to all
    def grown(self, side_off: float, share: float | None = None, high: float = 0.28) -> None:
        """Grass and weeds that nobody cuts along the foot, both sides, more the older it is."""
        a = self.age if share is None else share
        if self.far or a < 0.15:
            return
        L = self.s1 - self.s0
        n = int(L * (190 if self.close else 55) * a)
        s = self.s0 + L * self.rng.random(n)
        keep = noise(np.column_stack([s, s * 0, s * 0]), 1.3, self.flip) > 0.55 - 1.3 * a
        s = s[keep]
        n = len(s)
        if not n:
            return
        sg = np.where(self.rng.random(n) < 0.5, 1.0, -1.0)
        P = self.xy(s, sg * (side_off + 0.05 * self.rng.random(n)))
        P = np.column_stack([P, self.z(P) - 0.02])
        t = high * (.28 + a) * self.rng.uniform(.18, .98, n) * (.63 + .37 * noise(P, .42, self.flip))
        w = self.rng.uniform(0.0022, 0.0050, n) * (1.0 if self.close else 1.35)
        q = self.rng.uniform(0, 2 * math.pi, n)
        c = np.stack([np.cos(q), np.sin(q)], -1)
        out = np.clip(self.rng.normal(0, 0.28, (n, 2)) * t[:, None], -0.12, 0.12)
        V = np.stack([np.column_stack([P[:, :2] - c * w[:, None], P[:, 2]]), np.column_stack([P[:, :2] + c * w[:, None], P[:, 2]]),
                      np.column_stack([P[:, :2] + out * 0.4 + c * w[:, None] * 0.7, P[:, 2] + t * 0.6]),
                      np.column_stack([P[:, :2] + out, P[:, 2] + t])], 1)
        self._put(V, np.broadcast_to([(0, 0), (1, 0), (1, 0.6), (0.5, 1.0)], (n, 4, 2)), "bw_weed", self.tones(n), None, 0.5, [(0, 1, 2, 3)])

    def climbers(self, B, i, u0, u1, v0, v1, w, look: str = "bw_ivy", much: float | None = None) -> None:
        """Ivy up a fence or a wall, in patches, on both faces (``w`` half its thickness)."""
        a = (self.age - 0.55) * 2.2 if much is None else much
        if self.far or a <= 0:
            return
        i = np.atleast_1d(i)
        i = i[self.rng.random(len(i)) < min(0.55, 0.6 * a)]
        if not len(i):
            return
        u0, u1 = np.broadcast_to(u0, (B.n,))[i], np.broadcast_to(u1, (B.n,))[i]
        k = 700 if self.close else 90
        c = self.rng.random((len(i), 1))
        up = self.rng.random((len(i), k)) ** 1.4
        reach = (0.12 + 0.30 * self.rng.random((len(i), 1))) * (1.15 - up)
        u = u0[:, None] + (u1 - u0)[:, None] * np.clip(c + reach * self.rng.normal(0, 0.6, (len(i), k)), 0, 1)
        v = v0 + (np.broadcast_to(v1, (B.n,))[i][:, None] * min(1.0, 0.5 + a) - v0) * up
        sg = np.where(self.rng.random((len(i), k)) < 0.5, 1.0, -1.0)
        q = np.stack([u, v, sg * (w + 0.015 + 0.02 * self.rng.random((len(i), k)))], -1)
        P = self.world(B, i, q).reshape(-1, 3)
        d = np.repeat(B.d[i], k, 0)
        N = np.column_stack([d[:, 1], -d[:, 0], np.zeros(len(d))]) * sg.reshape(-1, 1)
        self.leaves(P, N, 0.055 if self.close else 0.13, look, 0.95, up=v.ravel(), droop=0.8, spread=0.45)


def _turned(c, a, about):
    p = np.stack([np.broadcast_to(np.asarray(x, float), a.shape) for x in about], -1)[:, None]
    q = c[..., :2] - p
    s, k = np.sin(a)[:, None], np.cos(a)[:, None]
    out = c.copy()
    out[..., 0] = p[..., 0] + q[..., 0] * k - q[..., 1] * s
    out[..., 1] = p[..., 1] + q[..., 0] * s + q[..., 1] * k
    return out


def _frond() -> tuple:
    """A flat spray of a cypress: fingers both sides of a rib. (points along, across, out; triangles)"""
    q, F = [(0, -0.05, 0), (0, 0.05, 0), (1, 0, -0.10)], [(0, 1, 2)]
    for j in range(5):
        x, reach = 0.06 + 0.16 * j, 0.62 - 0.09 * j
        for sg in (1, -1):
            k = len(q)
            q += [(x, 0, 0.02), (x + 0.13, 0, 0.02), (x + 0.30, sg * reach, 0.05 - 0.10 * (j % 2))]
            F.append((k, k + 1, k + 2))
    return np.array(q, float), np.array(F)


def _lobed(out: float, deep: float) -> tuple:
    """A leaf with lobes (ivy, hawthorn): a fan round its middle."""
    half = [(0.0, 0.0), (0.06, 0.40 * out), (0.30, 0.40 - deep), (0.52, 0.50 * out), (0.66, 0.24 - 0.4 * deep)]
    ring = [*half, (1.0, 0.0), *((x, -y) for x, y in half[:0:-1])]
    q = [(0.38, 0.0, -0.05), *((x, y, 0.05 * abs(y) * 2) for x, y in ring)]
    n = len(ring)
    return np.array(q, float), np.array([(0, 1 + k, 1 + (k + 1) % n) for k in range(n)])


_SHAPES = {"bw_leaf_conifer": _frond(), "bw_ivy": _lobed(1.0, 0.14), "bw_leaf_thorn": _lobed(1.0, 0.22)}          # at CLOSE
_STONES: dict = {}


def _stone(cut: int) -> tuple:
    """A block with broken corners, half sizes 1: (points, faces). ``cut``: fields along an edge between the corners."""
    if cut not in _STONES:
        n = cut + 1
        V: dict = {}
        F = []
        g = np.linspace(-1, 1, n)

        def at(p):
            return V.setdefault(tuple(np.round(p, 6)), len(V))
        for ax in range(3):
            for sg in (-1.0, 1.0):
                a, b = (ax + 1) % 3, (ax + 2) % 3
                for i in range(n - 1):
                    for j in range(n - 1):
                        f = []
                        for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                            p = [0.0, 0.0, 0.0]
                            p[ax], p[a], p[b] = sg, g[x], g[y]
                            f.append(at(p))
                        F.append(f if sg > 0 else f[::-1])
        Q = np.array(list(V))
        k = np.linalg.norm(Q, axis=1, keepdims=True)
        Q = Q * (1.0 - (0.20 if cut > 1 else 0.10) * (1.0 - 1.0 / k))         # a cube half way to a ball
        _STONES[cut] = Q, np.array(F)
    return _STONES[cut]


# ------------------------------------------------------------------------------------------------------------------ gates

LEAVES = ("boards", "lying", "pickets", "bars", "frame", "iron", "sheet", "none")
LEAF_MOST = 6.0            # m: a wider way has posts only


def gate(run: Run, K, g) -> None:
    """The posts at both sides of a way through and its leaf, in the kind's own manner. ``g`` = (middle, width, "swing" | "slide",
    how far open)."""
    _m, w, how, far_open = g
    look, thick = K.post
    if K.id in ("wood", "boards_lying") or K.defaults:
        from ..fence_rules import POSTS
        look, thick = POSTS[run.details.get("post", "wood")]
    B = run.bays(1e6)
    one = np.zeros(1, int)
    P = run.xy(np.array([run.s0, run.s1]))
    gz = run.z(P)
    d = run.line.D[run.line.segs((run.s0 + run.s1) / 2)]
    L = run.s1 - run.s0
    G = Bays(P[:1], d[None], np.array([L]), gz[:1], gz[1:], np.array([run.s0]), one)
    del B
    h = run.h
    hp = h + (0.10 if K.family == "fence" else 0.14)
    if K.family == "hedge":
        hp = min(hp, 1.35)
    for u, sg in ((0.0, -1.0), (L, 1.0)):
        a, b = sorted((u + sg * 0.01, u + sg * (thick + 0.01)))
        run.box(G, one, a, b, -0.3, hp, -thick / 2, thick / 2, look)
        if K.family == "wall" and thick > 0.2:              # a cap on a pier
            run.box(G, one, a - 0.03, b + 0.03, hp, hp + 0.06, -thick / 2 - 0.03, thick / 2 + 0.03, "bw_cope", bottom=True)
    if K.leaf == "none" or w > LEAF_MOST or w < 0.7:
        return
    if how == "slide" and far_open > 0.5 and (run.wide > 0.25 or w <= 1.8):
        return                                              # (nothing slides along a thick hedge, no garden gate does: posts only)
    lh = min(h - 0.04, 1.25 if K.family != "fence" or w > 1.8 else 2.0)
    if K.leaf in ("bars", "frame", "iron") and w > 1.8:
        lh = min(h, 1.3 if K.leaf == "bars" else 2.2)
    n = 2 if w > 3.0 and how == "swing" else 1
    wide = (L - 0.04) / n
    if how == "swing":
        f = np.array([0.4, 0.7, 1.0])
        a = 0.5 * math.pi * min(max(far_open, 0.0), 1.0)
        left = np.array([-d[1], d[0]])
        for side in (left, -left) if a > 0.05 else (left,):     # it opens to its left; never out over a street
            tips = np.concatenate([p + (e * math.cos(a) + side * math.sin(a)) * wide * f[:, None] for p, e in ((P[0], d), (P[1], -d))[:n]])
            if a <= 0.05 or not _on_street(run.t, tips):
                left = side
                break
        else:
            return
        for k in range(n):
            hinge = P[0] + d * 0.02 if k == 0 else P[1] - d * 0.02
            way = (d if k == 0 else -d) * math.cos(a) + left * math.sin(a)
            z = gz[k:k + 1]
            _leaf(run, Bays(hinge[None], way[None], np.array([wide]), z, z, np.zeros(1), one), K, wide, lh)
    else:
        room = (run.line.length - run.s1, run.s0)
        o = far_open * L * (1.0 if room[0] >= room[1] else -1.0)
        s = P[0] + d * (0.02 + o) + np.array([d[1], -d[0]]) * (run.wide / 2 + 0.08)
        z = run.z(np.array([s, s + d * wide]))
        _leaf(run, Bays(s[None], d[None], np.array([wide]), z[:1], z[1:], np.zeros(1), one), K, wide, lh, slide=True)


def _on_street(t, P) -> bool:
    from .. import roads
    lo, hi = P.min(0), P.max(0)
    for r in roads.roads(t):
        x0, y0, x1, y1 = r.bounds()
        if x0 <= hi[0] and x1 >= lo[0] and y0 <= hi[1] and y1 >= lo[1]:
            _s, o, a, near = r.locate(P[:, 0], P[:, 1], far=r.edge + 1.0)
            if (near & (a <= 0.0) & (np.abs(o) < r.edge)).any():
                return True
    return False


def _leaf(run: Run, G: Bays, K, w: float, h: float, slide=False) -> None:
    look = K.post[0] if K.family == "fence" and K.leaf != "iron" else "bw_green" if K.leaf == "boards" else "bw_iron"
    lo = 0.07
    one = np.zeros(1, int)
    if K.leaf in ("boards", "lying") and not run.far:
        from ._fence import decking
        natural = K.id in ("woven", "reed", "bamboo")
        look = K.post[0] if natural else "bw_larch"
        for x in (0., w - .065):
            run.box(G, one, x, x + .065, lo, h, -.025, .025, look, bottom=True)
        # Pintles share an axis on the post. The strap and the thumb latch sit
        # on the exposed plank face, clear of the second layer on lapped boards.
        face = .025 + run.details.get("thickness", .018) * (2 if run.details.get("layout") == "overlap" else 1)
        if natural:
            face = .025
            levels = (lo+.07, h-.07)
        elif run.details.get("rails"):
            face = .063
            levels = (lo+.14, h-.055)
        else:
            levels = tuple(lo + (h-lo)*v for v in (.18, .82))
            for z in levels:
                run.box(G, one, .065, w - .065, z - .04, z + .04, -.025, .025, look, bottom=True)
        for z in (() if slide else levels):
            run.plate(G, one, [(-.02, z - .026), (.24, z - .012), (.28, z), (.24, z + .012), (-.02, z + .026)],
                      face + .001, face + .008, "bw_iron")
            run.wire(G, one, [[(-.015, z - .05, face), (-.015, z + .05, face)]], .013, "bw_iron", 8, cap=True)
            for x in (.035, .12, .225):
                run.wire(G, one, [[(x, z, face), (x, z, face + .013)]], .006, "bw_zinc", 6, cap=True)
        z = lo + .68 * (h - lo)
        run.box(G, one, w - .103, w - .037, z - .052, z + .052, face, face + .01, "bw_iron", bottom=True)
        run.wire(G, one, [[(w - .07, z, face), (w - .07, z, face + .055), (w - .19, z, face + .055)]], .011, "bw_iron", 8, cap=True)
        run.box(G, one, w - .072, w + .046, z - .025, z - .01, face + .011, face + .025, "bw_iron", bottom=True)
        if K.id == "woven":
            from .woven import panel
            panel(run, G, h)
        elif natural:
            cane = K.id == "bamboo"
            n = max(2, round((w-.13) / (.024 if cane else .012)))
            pitch = (w-.13)/n
            centres = .065 + (np.arange(n)+.5)*pitch
            base = np.column_stack((centres, np.full(n, lo), np.full(n, .012)))
            tips = base.copy()
            tips[:, 1] = h + run.rng.uniform(-.016, .016, n)
            run.wire(G, np.zeros(n, int), np.stack((base, tips), 1), pitch*.49,
                     "bw_bamboo" if cane else "bw_reed", 6 if cane and run.close else 4, cap=run.close)
            for z in levels:
                run.box(G, one, .064, w-.064, z-.035, z+.035, -.025, 0, look, bottom=True)
            for z in np.arange(lo+.12, h-.06, .23):
                run.wire(G, one, [[(.04, z, .025), (w-.04, z, .025)]], .002, "bw_zinc", 4)
        else:
            decking(run, G, lo, h, K.id == "boards_lying" or run.details.get("lying"), .025, gate=True)
        return
    if run.close:
        # The catch clamps onto the end stile. A sliding leaf has no pintles.
        face = .035 if K.leaf == "bars" else .021
        z = lo + .68*(h-lo)
        run.box(G, one, w-.07, w+.04, z-.016, z+.016, face-.008, face+.018, "bw_iron", bottom=True)
        run.wire(G, one, [[(w-.04, z, face), (w-.04, z, face+.06), (w-.14, z, face+.06)]],
                 .009, "bw_iron", 8, cap=True)
        if not slide:
            for z in (lo+.08, h-.08):
                run.wire(G, one, [[(-.015, z-.045, 0), (-.015, z+.045, 0)]], .014, "bw_zinc", 8, cap=True)
                run.box(G, one, -.04, .055, z-.024, z+.024, -.015, .015, "bw_iron", bottom=True)
    if K.leaf in ("frame", "iron", "sheet"):
        look = "bw_iron" if K.leaf == "iron" else "bw_zinc"
        if K.leaf != "iron" and K.post[0] in ("bw_moss", "bw_grey"):   # coated as its posts
            look = K.post[0]
        r = 0.021
        ring = [(r, lo, 0), (w - r, lo, 0), (w - r, h, 0), (r, h, 0), (r, lo, 0)]
        for a, b in zip(ring[:-1], ring[1:]):
            run.wire(G, one, [[a, b]], r, look, 6 if not run.far else 4)
        if K.leaf == "iron":
            n = max(2, round(w / 0.12))
            u = np.linspace(0, w, n + 1)[1:-1]
            run.wire(G, np.zeros(len(u), int), np.stack([np.column_stack([u, u * 0 + lo, u * 0]), np.column_stack([u, u * 0 + h + (0. if K.id == "bars" else .08), u * 0])], 1),
                     0.008, look, 4)
        elif K.id == "chain_link":
            sheet(run, G, one, .03, w - .03, lo, h, "bw_net_chain")
        elif K.leaf == "sheet":
            run.box(G, one, 0.02, w - 0.02, lo, h, -0.004, 0.004, "bw_sheet", grain="v")
        else:
            mesh_panel(run, G, one, 0.03, w - 0.03, lo, h, 0.05, 0.05, 0.002, look)
        return
    if K.leaf == "bars":                                     # a field gate: five bars, a brace
        for v in np.linspace(lo + .055, h - .04, min(5, max(2, int((h - lo) / .12)))):
            run.box(G, one, 0, w, v - 0.045, v + 0.045, -0.015, 0.015, look, bottom=True)
        for u in (0.0, w - 0.09):
            run.box(G, one, u, u + 0.09, lo, h + 0.06, -0.035, 0.035, look, bottom=True)
        run.box(G, one, 0.08, math.hypot(w, h) - 0.2, lo + 0.05, lo + 0.14, 0.016, 0.031, look, turn=math.atan2(h - 0.25, w), about=(0.05, lo + 0.1),
                bottom=True)
        return
    for v in (lo + 0.16, h - 0.2):                           # two ledges and boards on them
        run.box(G, one, 0.01, w - 0.01, v - 0.045, v + 0.045, -0.045, -0.012, look, bottom=True)
    if K.leaf == "lying":
        n = max(2, round((h - lo) / 0.12))
        v = lo + np.arange(n) * (h - lo) / n
        run.box(G, np.zeros(n, int), 0, w, v, v + (h - lo) / n - 0.01, -0.012, 0.012, look, bottom=True)
        return
    n = max(2, round(w / (0.13 if K.leaf == "pickets" else 0.12)))
    u = np.arange(n) * w / n
    b = w / n - (0.05 if K.leaf == "pickets" else 0.006)
    if K.leaf == "pickets":
        o = np.stack([np.array([(x, lo), (x + b, lo), (x + b, h - 0.05), (x + b / 2, h + 0.02), (x, h - 0.05)]) for x in u])
        run.plate(G, np.zeros(n, int), o, -0.011, 0.011, look)
    else:
        run.box(G, np.zeros(n, int), u, u + b, lo, h, -0.011, 0.011, look, bottom=True)


def mesh_panel(run: Run, B, i, u0, u1, v0, v1, du, dv, r, look, wire: str = "bw_net_weld") -> None:
    """Welded wires: real ones, at FAR a sheet with holes."""
    i = np.atleast_1d(i)
    u0, u1 = np.broadcast_to(np.asarray(u0, float), i.shape), np.broadcast_to(np.asarray(u1, float), i.shape)
    if run.far:
        sheet(run, B, i, u0, u1, v0, v1, wire)
        return
    n = max(1, int(round(float(np.median(u1 - u0)) / du)))
    k = np.arange(n + 1) / n
    u = (u0[:, None] + (u1 - u0)[:, None] * k[None]).ravel()
    j = np.repeat(i, n + 1)
    run.wire(B, j, np.stack([np.column_stack([u, u * 0 + v0, u * 0]), np.column_stack([u, u * 0 + v1, u * 0])], 1), r, look)
    m = max(1, int(round((v1 - v0) / dv)))
    v = np.tile(v0 + np.arange(m + 1) * (v1 - v0) / m, len(i))
    a, b = np.repeat(u0, m + 1), np.repeat(u1, m + 1)
    run.wire(B, np.repeat(i, m + 1), np.stack([np.column_stack([a, v, v * 0 + 1.6 * r]), np.column_stack([b, v, v * 0 + 1.6 * r])], 1), r, look)


def sheet(run: Run, B, i, u0, u1, v0, v1, look, w: float = 0.0, both: bool = False) -> None:
    """One flat face a field (a net, a cloth, boards seen from afar); its look sees metres along the line and up."""
    i = np.atleast_1d(i)
    n = len(i)
    u0, u1, v0, v1 = (np.broadcast_to(np.asarray(x, float), (n,)) for x in (u0, u1, v0, v1))
    c = np.stack([np.column_stack([a, b, np.full(n, w)]) for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], 1)
    UV = np.stack([c[..., 0] + B.s[i][:, None], c[..., 1]], -1)
    P = run.world(B, i, c)
    run._put(P, UV, look, run.tones(n), None, c[..., 1], [(0, 1, 2, 3)])
    if both:
        c = c.copy()
        c[..., 2] = -w
        run._put(run.world(B, i, c)[:, ::-1], UV[:, ::-1], look, run.tones(n), None, c[:, ::-1, 1], [(0, 1, 2, 3)])


__all__ = ["Bays", "CLOSE", "FAR", "LEAVES", "Line", "NORMAL", "Run", "gate", "mesh_panel", "noise", "sheet"]
