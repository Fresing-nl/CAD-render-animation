"""The kit the Close-up forms of props and gear are drawn with (task 0918) – plain Python + NumPy, no Blender.

``Kit`` collects pieces, each a closed shell with what it is made of (``look``), and gives them out as one
``lifting_shapes.Mesh`` with normals per corner and, per vertex, ``attrs["wear"]``: + 1 on a sharp outer edge (where paint
chips and hands polish), − 1 in an inner corner (where dirt stays), 0 on a flat. A face that is flat needs a row of its own
just inside its edge (``rbox``, ``turned`` have one), or the wear of the edge would run across it."""

from __future__ import annotations

import math

import numpy as np

from . import gear_hardware as HW
from . import lifting_shapes as SH

EDGE = 0.003                    # m: an outer edge this round or sharper wears fully


class Kit:
    def __init__(self, edge: float = EDGE):
        self.parts: list = []
        self.edge = edge

    def add(self, m: SH.Mesh, look: int | None = None, M=None, sharp: float = 40.0) -> SH.Mesh:
        """``sharp``: an edge that turns more than this (degrees) stays an edge."""
        if M is not None:
            m = m.moved(M)
        if look is not None:
            m.look = np.full(len(m.tris), look, np.int8)
        if "corner" not in m.attrs:
            HW.crisp(m, sharp)
        m.attrs["wear"] = wear(m, self.edge)
        self.parts.append(m)
        return m

    def mesh(self) -> SH.Mesh:
        out = SH.join(*self.parts)
        out.attrs["wear"] = np.concatenate([p.attrs["wear"] for p in self.parts])
        return out


def wear(m: SH.Mesh, edge: float = EDGE) -> np.ndarray:
    """How sharply each vertex sticks out (+) or lies in (−): the curvature along its edges, 1 = a radius of ``edge``."""
    V, T = m.verts, m.tris
    A = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.stack([np.bincount(T.reshape(-1), np.repeat(A[:, k], 3), len(V)) for k in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-30)[:, None]
    a, b = np.concatenate([T[:, 0], T[:, 1], T[:, 2]]), np.concatenate([T[:, 1], T[:, 2], T[:, 0]])
    d = V[a] - V[b]
    k = 2 * np.einsum("ij,ij->i", N[a], d) / np.maximum(np.einsum("ij,ij->i", d, d), 1e-12)
    hi, lo = np.zeros(len(V)), np.zeros(len(V))
    np.maximum.at(hi, a, k)
    np.minimum.at(lo, a, k)
    return np.clip((hi + lo) * edge, -1.0, 1.0)


def spline(points, k: int, closed: bool = False) -> np.ndarray:
    """``k`` points a stretch on a smooth way through ``points`` (n, any), by its length (no overshoot at uneven steps)."""
    P = np.asarray(points, float)
    n = len(P)
    if closed:
        P = np.vstack([P[-2:], P, P[:3]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    d = np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-12) ** 0.5
    out = []
    u = np.linspace(0, 1, k, endpoint=False)[:, None]
    first = 2 if closed else 1
    for i in range(first, first + (n if closed else n - 1)):
        a, b, c = d[i - 1], d[i], d[i + 1]
        t1 = ((P[i] - P[i - 1]) / a - (P[i + 1] - P[i - 1]) / (a + b) + (P[i + 1] - P[i]) / b) * b
        t2 = ((P[i + 1] - P[i]) / b - (P[i + 2] - P[i]) / (b + c) + (P[i + 2] - P[i + 1]) / c) * b
        out.append((2 * u**3 - 3 * u**2 + 1) * P[i] + (u**3 - 2 * u**2 + u) * t1
                   + (3 * u**2 - 2 * u**3) * P[i + 1] + (u**3 - u**2) * t2)
    if not closed:
        out.append(P[n][None])
    return np.vstack(out)


def _frames(P, closed: bool = False):
    """Two directions square to the way at each of its points, turning as little as possible."""
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    u = np.cross(t[0], [0.0, 0.0, 1.0] if abs(t[0][2]) < 0.9 else [1.0, 0.0, 0.0])
    U = []
    for q in t:
        u = u - q * (u @ q)
        u /= max(1e-12, np.linalg.norm(u))
        U.append(u)
    U = np.array(U)
    return U, np.cross(t, U)


def tube(path, r, n: int = 16, closed: bool = False, round_ends: bool = True) -> SH.Mesh:
    """A round bar along ``path`` (m, 3); ``r`` one radius or one per point; its ends rounded."""
    P = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), len(P)).astype(float)
    U, W = _frames(P, closed)
    if not closed:
        t0, t1 = (P[0] - P[1]) / np.linalg.norm(P[0] - P[1]), (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])
        q = [(0.2, 0.0), (0.55, 0.0), (0.92, 0.0)] if not round_ends else [(math.sin(a), math.cos(a)) for a in (0.35, 0.8, 1.2)]
        P = np.vstack([[P[0] + t0 * r[0] * c for _s, c in q], P, [P[-1] + t1 * r[-1] * c for _s, c in q[::-1]]])
        k = np.array([s for s, _c in q])
        r = np.concatenate([r[0] * k, r, r[-1] * k[::-1]])
        U, W = np.vstack([[U[0]] * 3, U, [U[-1]] * 3]), np.vstack([[W[0]] * 3, W, [W[-1]] * 3])
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    R = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None])
    return HW.loft(R, closed)


def rounded(w: float, d: float, r: float, k: int = 5) -> np.ndarray:
    """A rounded oblong's outline (4 (k + 2), 2) round 0, with a point just past each round, so its sides stay flat."""
    r = min(r, 0.499 * w, 0.499 * d)
    a = np.linspace(0, math.pi / 2, k)
    in_ = min(0.8 * r, 0.25 * (min(w, d) - 2 * r) + 1e-5)
    c, s = np.r_[1.0, np.cos(a), 0.0], np.r_[0.0, np.sin(a), 1.0]
    q = np.stack([c * r, s * r], 1)
    q[0, 1], q[-1, 0] = -in_, -in_
    out = []
    for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        g, h = [(1, 0), (0, 1), (-1, 0), (0, -1)][j]
        out.append(q @ np.array([[g, h], [-h, g]]) + [sx * (w / 2 - r), sy * (d / 2 - r)])
    return np.vstack(out)


def rbox(x: float, y: float, z: float, w: float, d: float, h: float, r: float = 0.002, k: int = 4, corner: float = 0.0) -> SH.Mesh:
    """A box ``w`` x ``d`` x ``h`` standing on z at (x, y), every edge rounded by ``r``, its upright ones by ``corner``."""
    r = min(r, 0.45 * h, 0.45 * w, 0.45 * d)
    c = max(corner, r)
    a = np.linspace(0, math.pi / 2, k)
    rows = [(r + r * 0.8, 0.0)] + [(r - r * math.sin(q), r - r * math.cos(q)) for q in a]
    in_ = min(0.8 * r, 0.25 * (h - 2 * r) + 1e-6)
    rows += [(0.0, r + in_)]
    rows += [(i, h - q) for i, q in rows[::-1]]
    R = []
    for i, q in rows:
        o = rounded(w - 2 * i, d - 2 * i, max(c - i, 1e-5), max(4, k + 1))
        R.append(np.column_stack([o + [x, y], np.full(len(o), z + q)]))
    return HW.loft(R)


def turned(profile, n: int = 48, M=None, r: float = 0.0) -> SH.Mesh:
    """A turned part from its half section [(radius, z)] round z, first and last point on the axis. ``r``: its corners broken
    by this much."""
    p = [np.asarray(q, float) for q in profile]
    rows = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        g = min(r, 0.4 * lu, 0.4 * lv)
        if g <= 0:
            rows.append(b)
            continue
        u, v = u / lu, v / lv
        rows += [b + u * g * 1.9 if lu > 5 * g else b + u * g * 1.2, b + u * g, b + (u + v) * g * 0.29, b + v * g,
                 b + v * g * 1.9 if lv > 5 * g else b + v * g * 1.2]
    rows.append(p[-1])
    rows = np.array(rows)
    m = HW.turned(np.vstack([rows[0], np.maximum(rows[1:-1], [1e-6, -1e9]), rows[-1]]), n)
    return m if M is None else m.moved(M)


def nut(across: float, height: float, bore: float = 0.0, n: int = 96, both: bool = True) -> SH.Mesh:
    """A hexagon nut or head standing on z 0, its corners turned off at 30° as they are made: the round on each flat comes of
    itself. ``bore``: its hole (a countersink round it)."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    f = across / 2
    hexa = f / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    r0 = 0.95 * f
    drop = np.maximum(hexa - r0, 0.0) * math.tan(math.radians(30.0))
    edge = 0.035 * across
    soft = hexa - edge * 0.25

    def ring(r, z):
        return np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z, n)], 1)
    top = [ring(soft, height - drop - 0.3 * edge), ring(np.minimum(hexa, soft), height - drop), ring(np.full(n, r0), height),
           ring(np.full(n, 0.9 * r0), height)]
    low = [ring(np.full(n, 0.9 * r0), 0.0), ring(np.full(n, r0), 0.0), ring(np.minimum(hexa, soft), drop), ring(soft, drop + 0.3 * edge)] \
        if both else [ring(np.full(n, 0.9 * f), 0.0), ring(np.minimum(hexa, soft), 0.0), ring(soft, 0.3 * edge)]
    if bore <= 0:
        return HW.loft([*low, *top], False, [(0, 0, 0), (0, 0, height)])
    b, c = bore / 2, 0.06 * bore
    inner = [ring(np.full(n, b + c), height), ring(np.full(n, b), height - c), ring(np.full(n, b), c), ring(np.full(n, b + c), 0.0)]
    return HW.loft([*low, *top, *inner], True)


def screw_thread(d: float, length: float, pitch: float, n: int = 40, M=None) -> SH.Mesh:
    """The end of a threaded bolt ``d``, from z 0 up to ``length``: one real screw line with its flanks, a bevelled end."""
    k = max(2, int(round(length / pitch)))
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    deep = 0.61 * pitch
    rows = []
    for i in range(k * 6 + 1):
        z = i * length / (k * 6)
        ph = (z / pitch - a / (2 * math.pi)) % 1.0
        tri = np.clip(np.abs(ph - 0.5) * 2.4 - 0.15, 0.0, 1.0)              # 1 on the crest, 0 in the root
        r = d / 2 - deep * (1 - tri)
        r = np.minimum(r, d / 2 - np.maximum(0.0, z - (length - 1.1 * deep)))
        rows.append(np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1))
    m = HW.loft(rows, False, [(0, 0, 0), (0, 0, length)])
    return m if M is None else m.moved(M)


def sheet(us, vs, height, thick: float = 0.0) -> SH.Mesh:
    """A pressed sheet over the grid ``us`` x ``vs`` (x, y), ``height(U, V)`` its z; closed underneath at ``-thick``."""
    U, V = np.meshgrid(np.asarray(us, float), np.asarray(vs, float), indexing="ij")
    Z = np.asarray(height(U, V), float) + 0.0 * U
    m, n = U.shape
    top = np.stack([U, V, Z], 2).reshape(-1, 3)
    low = top.copy()
    low[:, 2] = Z.min() - max(thick, 1e-4)
    i = np.arange(m * n).reshape(m, n)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    T = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    rim = np.concatenate([i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]])
    r2 = np.roll(rim, -1)
    k = m * n
    ring = np.arange(len(rim)) + k                               # the rim once more, underneath, and one middle point
    ring2 = np.roll(ring, -1)
    verts = np.vstack([top, low[rim], [[U.mean(), V.mean(), low[0, 2]]]])
    T = np.vstack([T, np.stack([rim, ring, ring2], 1), np.stack([rim, ring2, r2], 1),
                   np.stack([ring, np.full(len(rim), k + len(rim)), ring2], 1)])
    return SH.Mesh(verts, T, look=np.zeros(len(T), np.int8))


def rows_of(lo: float, hi: float, at=(), step: float = 0.05, soft: float = 0.001) -> np.ndarray:
    """Grid lines from ``lo`` to ``hi`` at most ``step`` apart, with pairs ``soft`` either side of every value of ``at``."""
    keys = sorted({lo, hi, *(q + s * soft for q in at for s in (-1.6, -1, -0.35, 0.35, 1, 1.6))})
    keys = [q for q in keys if lo <= q <= hi]
    out = [keys[0]]
    for a, b in zip(keys, keys[1:]):
        n = max(1, int(math.ceil((b - a) / step)))
        out += list(np.linspace(a, b, n + 1)[1:])
    return np.array(out)


def stroke_letters(text: str, height: float, r: float) -> list:
    """The strokes of raised letters as lines (m, 2) round 0, for ``tube``: forged letters have no sharp edge."""
    u, x0, out = height / 6.0, 0.0, []
    for ch in str(text):
        for st in HW._STROKES.get(ch, HW._STROKES.get(ch.upper(), ())):
            out.append(np.array([[float(v) for v in q.split(",")] for q in st.split()]) + [x0, -3.0])
        x0 += 2.6 if ch in " .,:" else 5.6
    return [(p - [(x0 - 1.6) / 2, 0]) * u for p in out]
