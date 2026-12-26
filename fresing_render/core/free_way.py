"""The free way of a slide or a turn (task 0852j): how far a set of parts goes each way until something touches – no
Blender's data, only shapes and places (``mathutils``' trees through ``core/clash_pairs``).

``free_way(kind, origin, direction, moving, still, store)`` -> ``Way``: for each way the distance (m) or the angle (rad)
at which the first real contact begins, and which two parts meet. "Real" is what the clash check calls a clash
(``core/clash``: deeper in each other than 0.5 mm, past what they overlap already where they stand): faces that slide
along each other, a shaft turning in its bore, facets that graze, do not stop the way.

How it works, for one way (the other way = the axis turned round):

1. Everything is put into the axis' own frame: z along the axis, the axis through the origin. A slide moves along z, a
   turn moves along the angle; the other two coordinates (x, y – or radius, z) never change. So only parts, and only
   triangles, whose boxes overlap in those two can ever meet.
2. The way is looked at in windows that grow (``WINDOWS``): most ways end soon, and then the rest of the model
   is never read.
3. In a window, a face of the moving side that looks ahead and a face of the still side that looks back meet at an
   exact moment (corner on face, face on corner, edge on edge: linear for a slide, A cos t + B sin t + C = 0 for a
   turn).
4. A moment counts when the point that touches there goes on into the other part deeper than the clash check allows
   (``_Tracks``). The first one that does is the end of the way – the moment it began to touch, not the moment it was
   too deep.

Metres and radians. ``stop()`` (called often) may raise to end the work.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import clash, clash_pairs

SLIDE, TURN = "slide", "turn"
MM = 0.001
FULL = 2.0 * math.pi
LOOKS = 1e-3                                # a face looks ahead when its normal leans this much along the way
WINDOWS = (0.02, 0.25, 2.0, 10.0)      # m (a turn: at the rim of what moves)
BACK = 0.02                                 # m: parts already in each other this deep where they stand are looked at too
JOIN = 1 << 19                              # triangle pairs compared at once
SOLVE = 40_000                              # triangle pairs solved at once …
FIRST = 8_000                               # … the first time: most ways end at once
STEPS = np.array([0.7, 1.4, 2.6, 4.5, 7.0, 10.0, 14.0, 20.0, 28.0, 40.0, 60.0, 90.0]) * MM   # looked at past a touch
LOOK = (slice(0, 1), slice(1, 4), slice(4, 8), slice(8, None))      # … in these portions
SLOW = 12 * MM                              # it takes longer than this to get too deep: the way ends there, not at the touch
DENSE = 5_000                               # triangle pairs of two parts: the same is asked before they are solved
MANY = 40                                   # touches of two parts at once: how deep they stand in each other is looked up first
LADDER = np.array([1.5, 4.0, 9.0, 18.0, 35.0, 70.0, 140.0, 280.0, 600.0, 1200.0, 2500.0, 5000.0, 10000.0]) * MM
AFTER = 8                                   # … and after at most so many of its touches in a window: a pair is measured whole
TOUCH = 0.05 * MM                           # closer than this where they stand: they touch
GRAIN = 1.0 * MM                            # touches of two parts closer than this are one


@dataclass
class End:
    """One end of the way. ``way``: m or rad, ``inf`` = nothing in the way (a turn: all the way round). ``mover`` /
    ``hit``: the two parts that meet (indices into ``moving`` / ``still``, -1 none). ``point``: where (world, at that moment);
    ``radius``: how far that is from the axis (m)."""
    way: float = math.inf
    mover: int = -1
    hit: int = -1
    point: tuple = ()
    radius: float = 0.0

    @property
    def open(self) -> bool:
        return math.isinf(self.way)

    def less(self, gap: float, kind: str) -> float:
        """The way with ``gap`` (m) left at its end."""
        if self.open:
            return self.way
        return max(0.0, self.way - (gap if kind == SLIDE else gap / max(self.radius, MM)))


@dataclass
class Way:
    """The free way: ``minus`` = against the axis' direction, ``plus`` = along it (both as positive numbers)."""
    kind: str
    minus: End = field(default_factory=End)
    plus: End = field(default_factory=End)


def add(store, name: str, points, tris, M) -> tuple:
    """Put a part's mesh in ``store`` -> (its name there, its place without scale). A part drawn mirrored or scaled gets a
    mesh of its own in its real size."""
    M = np.asarray(M, np.float64)
    A = M[:3, :3]
    if np.abs(A.T @ A - np.eye(3)).max() < 1e-5 and np.linalg.det(A) > 0:
        store.add_arrays(name, np.asarray(points, np.float32).reshape(-1, 3), np.asarray(tris, np.int32).reshape(-1, 3))
        return name, M
    u, _s, vt = np.linalg.svd(A)
    R = u @ vt
    if np.linalg.det(R) < 0:
        R = u @ np.diag([1.0, 1.0, -1.0]) @ vt
    B = R.T @ A                                                  # what is left: the size, and a mirror
    own = f"{name}\x1f{np.round(B, 5).tolist()}"
    if own not in store.lo:
        t = np.asarray(tris, np.int32).reshape(-1, 3)
        store.add_arrays(own, (np.asarray(points, np.float64).reshape(-1, 3) @ B.T).astype(np.float32),
                         t[:, ::-1].copy() if np.linalg.det(B) < 0 else t)
    out = M.copy()
    out[:3, :3] = R
    return own, out


def _frame(origin, direction) -> np.ndarray:
    """World -> the axis' frame (4 x 4)."""
    d = np.asarray(direction, np.float64)
    d = d / np.linalg.norm(d)
    a = np.eye(3)[int(np.argmin(np.abs(d)))]
    x = np.cross(d, a)
    x /= np.linalg.norm(x)
    F = np.eye(4)
    F[:3, :3] = np.array([x, np.cross(d, x), d])
    F[:3, 3] = -F[:3, :3] @ np.asarray(origin, np.float64)
    return F


def free_way(kind: str, origin, direction, moving: list, still: list, store, stop=None, tell=None, skip=()) -> Way:
    """``moving`` / ``still``: [(mesh name, world matrix 4 x 4, no scale)]; ``store``: the meshes by name
    (``clash_pairs.MeshStore``; every name was added). ``tell(share)``: how far the work is, 0 … 1. ``skip``:
    pairs (index in ``moving``, index in ``still``) that may go through each other (a cutter and its workpiece)."""
    d = np.asarray(direction, np.float64)
    out = Way(kind)
    start: dict = {}
    for k, (name, sign) in enumerate((("minus", -1.0), ("plus", 1.0))):
        one = _OneWay(kind, origin, d * sign, moving, still, store, stop, start, skip)
        setattr(out, name, one.run(lambda s, k=k: tell(0.5 * (k + s)) if tell else None))
    return out


# ------------------------------------------------------------------------------------------------ boxes in the frame

def _wrap(a):
    """Angles into [-pi, pi)."""
    return (a + math.pi) % FULL - math.pi


class _Boxes:
    """Boxes of many things (parts or triangles) in the frame: ``lo`` / ``hi`` (n, 2) = the two coordinates the motion
    does not change, ``a`` / ``b`` (n,) = from … to along the way."""

    def __init__(self, lo, hi, a, b):
        self.lo, self.hi, self.a, self.b = lo, hi, a, b
        self.round = None

    def all(self) -> tuple:
        """One box round them all (lo, hi, from, to), worked out once."""
        if self.round is None:
            self.round = (self.lo.min(axis=0), self.hi.max(axis=0), self.a.min(), self.b.max())
        return self.round

    def __len__(self):
        return len(self.a)

    def take(self, k):
        return _Boxes(self.lo[k], self.hi[k], self.a[k], self.b[k])


def _boxes(kind: str, P: np.ndarray, tight: bool) -> _Boxes:
    """Boxes of n things with k corners each, ``P`` (n, k, 3) in the frame. ``tight``: the things are triangles."""
    lo, hi = P.min(axis=1), P.max(axis=1)
    if kind == SLIDE:
        return _Boxes(lo[:, :2], hi[:, :2], lo[:, 2], hi[:, 2])
    xy = P[..., :2]
    r = np.hypot(xy[..., 0], xy[..., 1])
    mid = xy.mean(axis=1)
    m = np.hypot(mid[:, 0], mid[:, 1])
    n = mid / np.maximum(m, 1e-12)[:, None]
    ahead = np.einsum("nkj,nj->nk", xy, n).min(axis=1)         # > 0: a line keeps the thing off the axis
    if tight:
        near = _near_axis(xy)
    else:
        gap = np.maximum(0.0, np.maximum(lo[:, :2], -hi[:, :2]))
        near = np.maximum(np.hypot(gap[:, 0], gap[:, 1]), np.maximum(ahead, 0.0))
    at = np.arctan2(mid[:, 1], mid[:, 0])
    off = _wrap(np.arctan2(xy[..., 1], xy[..., 0]) - at[:, None])
    a, b = at + off.min(axis=1), at + off.max(axis=1)
    round_it = near < 1e-7 if tight else ahead <= 0.0
    a = np.where(round_it, -math.pi, a)
    b = np.where(round_it, math.pi, b)
    return _Boxes(np.stack([near, lo[:, 2]], 1), np.stack([r.max(axis=1), hi[:, 2]], 1), a, b)


def _near_axis(xy: np.ndarray) -> np.ndarray:
    """How near the origin comes to each triangle (n, 3, 2); 0 inside."""
    best = np.full(len(xy), np.inf)
    side = np.empty((len(xy), 3))
    for k in range(3):
        p, q = xy[:, k], xy[:, (k + 1) % 3]
        e = q - p
        t = np.clip(-np.einsum("ij,ij->i", p, e) / np.maximum(np.einsum("ij,ij->i", e, e), 1e-30), 0.0, 1.0)
        c = p + e * t[:, None]
        best = np.minimum(best, np.hypot(c[:, 0], c[:, 1]))
        side[:, k] = e[:, 0] * -p[:, 1] + e[:, 1] * p[:, 0]
    inside = np.all(side > 0, axis=1) | np.all(side < 0, axis=1)
    return np.where(inside, 0.0, best)


def _meets(kind: str, Aa, Ab, Ba, Bb, t0: float, t1: float):
    """Whether the thing from Aa to Ab, moved on by t0 … t1, can touch the one from Ba to Bb."""
    if kind == SLIDE:
        return (Aa + t0 <= Bb) & (Ab + t1 >= Ba)
    first = (Ba - Ab) % FULL                                    # the turn at which they begin to overlap, 0 … 2 pi
    wide = (Ab - Aa) + (Bb - Ba)
    return (first <= t1) | (first + wide - FULL >= t0) | (wide >= FULL)


def _join(kind: str, A: _Boxes, B: _Boxes, t0: float, t1: float):
    """Pairs (i, j) of boxes that can meet in this window."""
    todo = [(None, None, A, B)]
    I, J = [], []
    while todo:
        i, j, a, b = todo.pop()
        for _again in range(2):                                 # each side cut to where the other one is
            if not len(a) or not len(b):
                break
            (alo, ahi, aa, ab), (blo, bhi, ba, bb) = a.all(), b.all()
            if np.any(alo > bhi) or np.any(ahi < blo):
                a = a.take(slice(0, 0))
                break
            k = np.flatnonzero(np.all((a.lo <= bhi) & (a.hi >= blo), axis=1) & _meets(kind, a.a, a.b, ba, bb, t0, t1))
            if len(k) < len(a):
                i, a = (k if i is None else i[k]), a.take(k)
                if not len(a):
                    break
                alo, ahi, aa, ab = a.all()
            l = np.flatnonzero(np.all((b.lo <= ahi) & (b.hi >= alo), axis=1) & _meets(kind, aa, ab, b.a, b.b, t0, t1))
            if len(l) == len(b):
                break
            j, b = (l if j is None else j[l]), b.take(l)
        if not len(a) or not len(b):
            continue
        i = np.arange(len(a)) if i is None else i
        j = np.arange(len(b)) if j is None else j
        if len(a) * len(b) <= JOIN:
            ok = _meets(kind, a.a[:, None], a.b[:, None], b.a[None], b.b[None], t0, t1)
            for c in (0, 1):
                ok &= (a.lo[:, None, c] <= b.hi[None, :, c]) & (a.hi[:, None, c] >= b.lo[None, :, c])
            p, q = np.nonzero(ok)
            I.append(i[p])
            J.append(j[q])
            continue
        big = a if len(a) >= len(b) else b                      # halve the longer list where it is widest
        mid = np.concatenate([(big.lo + big.hi) * 0.5, ((big.a + big.b) * 0.5)[:, None]], 1)
        wide = np.ptp(mid, axis=0)
        if kind == TURN:
            wide[2] *= float(big.hi[:, 0].max())
        order = np.argsort(mid[:, int(np.argmax(wide))], kind="stable")
        h = len(order) // 2
        for part in (order[:h], order[h:]):
            todo.append((i[part], j, a.take(part), b) if big is a else (i, j[part], a, b.take(part)))
    if not I:
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    return np.concatenate(I), np.concatenate(J)


# ------------------------------------------------------------------------------------------------ when two triangles meet

def _cross(a, b):
    return np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1], a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                     a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)


def _dot(a, b):
    return a[..., 0] * b[..., 0] + a[..., 1] * b[..., 1] + a[..., 2] * b[..., 2]


def _go(kind: str, p, t):
    """Points ``p`` (…, 3) moved on by ``t`` (…)."""
    out = np.empty(np.broadcast_shapes(p.shape, (*np.shape(t), 3)))
    if kind == SLIDE:
        out[..., 0], out[..., 1], out[..., 2] = p[..., 0], p[..., 1], p[..., 2] + t
    else:
        c, s = np.cos(t), np.sin(t)
        out[..., 0], out[..., 1] = c * p[..., 0] - s * p[..., 1], s * p[..., 0] + c * p[..., 1]
        out[..., 2] = p[..., 2]
    return out


def _way(kind: str, p):
    """The direction in which the points ``p`` move."""
    if kind == SLIDE:
        out = np.zeros_like(p)
        out[..., 2] = 1.0
        return out
    return np.stack([-p[..., 1], p[..., 0], np.zeros_like(p[..., 0])], -1)


def _roots(A, B, C) -> np.ndarray:
    """A cos t + B sin t + C = 0: both answers in [0, 2 pi), (2, …); nan where there is none."""
    r = np.hypot(A, B)
    with np.errstate(divide="ignore", invalid="ignore"):
        q = np.where(r > 1e-15, -C / r, np.nan)
        w = np.arccos(np.where(np.abs(q) <= 1.0, q, np.nan))
    m = np.arctan2(B, A)
    return np.stack([(m + w) % FULL, (m - w) % FULL])


def _in_triangle(p, T, n, slack: float = 1e-9):
    """Whether points (m, 3) in the plane of triangles T (m, 3, 3) lie in them (n: unnormalised normals)."""
    ok = np.ones(len(p), bool)
    least = -slack * np.maximum(_dot(n, n), 1e-40)
    for k in range(3):
        a = T[:, k]
        ok &= _dot(_cross(T[:, (k + 1) % 3] - a, p - a), n) >= least
    return ok


def _crosses(kind, T, U, n, t0, t1, sign) -> np.ndarray:
    """Which triangles T can come to the plane of U (normals n) while they move on by sign x (t0 … t1). Indices."""
    far = 0.5 * (t1 - t0)
    mid = sign * 0.5 * (t0 + t1)
    k = _dot(U, n)
    if kind == SLIDE:
        k = k - mid * n[:, 2]
        m = n
    else:                                           # the plane turned back: less work than three corners turned on
        m = _go(kind, n, -mid)
        far = far * np.sqrt((T[..., 0] ** 2 + T[..., 1] ** 2).max(axis=1))
    room = (far + 1e-7) * np.sqrt(_dot(n, n))
    h0, h1, h2 = (_dot(T[:, c], m) - k for c in range(3))
    return np.flatnonzero((np.minimum(np.minimum(h0, h1), h2) <= room) & (np.maximum(np.maximum(h0, h1), h2) >= -room))


def _may_touch(kind, PA, PB, nA, nB, x, y, t0, t1) -> np.ndarray:
    """Which pairs (triangle ``x`` of A, ``y`` of B) can touch while A moves on by t0 … t1 (each pair its own): not those of
    which one stays on one side of the other's plane the whole time. Indices."""
    one = _crosses(kind, PA[x], PB[y, 0], nB[y], t0, t1, 1.0)
    x, y = x[one], y[one]
    return one[_crosses(kind, PB[y], PA[x, 0], nA[x], t0[one], t1[one], -1.0)]


def _corners_on_faces(kind, V, T, n, lo, hi, back: bool) -> tuple:
    """When corners ``V`` (m, 3, 3: three per pair) meet the faces ``T`` (m, 3, 3; normals n) within lo … hi (per pair).
    ``back``: the corners are the still side's and the faces move – the same as the corners moving the other way.
    -> (pair, t, the point as it stands at the start on the moving side)."""
    k = _dot(n, T[:, 0])[:, None]
    n_ = n[:, None]
    if kind == SLIDE:
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (k - _dot(n_, V)) / n_[..., 2]
        t = (-t if back else t)[None]
    else:
        flip = np.array([1.0, -1.0, 1.0]) if back else 1.0               # mirrored: the turn goes the other way
        W, N = V * flip, n_ * flip
        t = _roots(N[..., 0] * W[..., 0] + N[..., 1] * W[..., 1], N[..., 1] * W[..., 0] - N[..., 0] * W[..., 1],
                   N[..., 2] * W[..., 2] - k)
        t = np.where(t > hi[:, None] + 1e-9, t - FULL, t)
    with np.errstate(invalid="ignore"):
        _s, m, c = np.nonzero((t >= lo[:, None]) & (t <= hi[:, None]))
    t = t[_s, m, c]
    p = V[m, c]
    at = _go(kind, p, -t if back else t)
    ok = _in_triangle(at, T[m], n[m])
    m, t, p, at = m[ok], t[ok], p[ok], at[ok]
    return m, t, (at if back else p)


NEXT = np.array([1, 2, 0])


def _edges_on_edges(kind, TA, TB, lo, hi) -> tuple:
    """When the edges of TA (moving) meet those of TB, within lo … hi (per pair) -> as ``_corners_on_faces``."""
    ea, eb = TA[:, NEXT] - TA, TB[:, NEXT] - TB
    e, f = ea[:, :, None], eb[:, None]
    if kind == SLIDE:
        nz = e[..., 0] * f[..., 1] - e[..., 1] * f[..., 0]
        w = TB[:, None] - TA[:, :, None]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = _dot(w, _cross(*np.broadcast_arrays(e, f))) / nz
        t = t[None]
    else:
        p, q = _cross(TA, ea)[:, :, None], _cross(TB, eb)[:, None]        # the lines' moments about the axis' origin
        t = _roots(e[..., 0] * q[..., 0] + e[..., 1] * q[..., 1] + p[..., 0] * f[..., 0] + p[..., 1] * f[..., 1],
                   e[..., 0] * q[..., 1] - e[..., 1] * q[..., 0] + p[..., 0] * f[..., 1] - p[..., 1] * f[..., 0],
                   e[..., 2] * q[..., 2] + p[..., 2] * f[..., 2])
        t = np.where(t > hi[:, None, None] + 1e-9, t - FULL, t)
    with np.errstate(invalid="ignore"):
        _s, m, a, b = np.nonzero((t >= lo[:, None, None]) & (t <= hi[:, None, None]))
    t = t[_s, m, a, b]
    p, e, q, f = TA[m, a], ea[m, a], TB[m, b], eb[m, b]
    E = e if kind == SLIDE else _go(kind, e, t)
    N = _cross(E, f)
    w = q - _go(kind, p, t)
    with np.errstate(divide="ignore", invalid="ignore"):
        nn = _dot(N, N)
        s = _dot(_cross(w, f), N) / nn
        r = _dot(_cross(w, E), N) / nn
        ok = (s >= -1e-9) & (s <= 1 + 1e-9) & (r >= -1e-9) & (r <= 1 + 1e-9)
    return m[ok], t[ok], p[ok] + s[ok, None] * e[ok]


def _touches(kind, TA, TB, nA, nB, lo, hi) -> tuple:
    """When m pairs of triangles begin to touch, each within its own lo … hi: (pair, t, the point on A as it stands at the
    start, the point on B). Per pair the first touch and the middle of where they meet – the first often lies on the
    rim of both, where nothing goes deep."""
    found = [_corners_on_faces(kind, TA, TB, nB, lo, hi, False), _corners_on_faces(kind, TB, TA, nA, lo, hi, True),
             _edges_on_edges(kind, TA, TB, lo, hi)]
    m, t, p = (np.concatenate(c) for c in zip(*found))
    if len(m):                                       # only where the two go into each other: A's face looks ahead, B's back
        ok = (_dot(_way(kind, p), nA[m]) > 0) & (_dot(_way(kind, _go(kind, p, t)), nB[m]) < 0)
        m, t, p = m[ok], t[ok], p[ok]
    if not len(m):
        return m, t, p, p
    order = np.lexsort((t, m))
    m, t, p = m[order], t[order], p[order]
    pair, at = np.unique(m, return_index=True)
    many = np.diff(np.append(at, len(m)))
    tf, pf = t[at], p[at]
    pm = np.add.reduceat(p, at, axis=0) / many[:, None]
    tm = np.add.reduceat(t, at) / many
    n, c = nB[pair], TB[pair, 0]                     # when the middle point itself meets B's plane
    if kind == SLIDE:
        tt = _dot(n, c - pm) / n[:, 2]
    else:
        x = _roots(n[:, 0] * pm[:, 0] + n[:, 1] * pm[:, 1], n[:, 1] * pm[:, 0] - n[:, 0] * pm[:, 1],
                   n[:, 2] * pm[:, 2] - _dot(n, c))
        x = tm + _wrap(x - tm)
        tt = np.where(np.abs(x[0] - tm) <= np.abs(x[1] - tm), x[0], x[1])
    tt = np.where(np.isfinite(tt), np.maximum(tt, tf), tf)
    pair, time, pa = np.concatenate([pair, pair]), np.concatenate([tf, tt]), np.concatenate([pf, pm])
    return pair, time, pa, _go(kind, pa, time)


# ------------------------------------------------------------------------------------------------ how deep in a part

FEW = 2_000_000                             # points x triangles worked out one by one instead of making a tree first


def _depths(m, q: np.ndarray) -> np.ndarray:
    """``m.depths(q)`` (how deep points lie in a mesh, 0 outside). A few points in a light part are worked out from its
    triangles: making the tree of a 28 m boom's tube takes longer than all the rest."""
    if not m.closed:
        return np.zeros(len(q))
    if m._ptree is not None or len(q) * len(m.t) > FEW:
        return m.depths(q)[0]
    out = np.zeros(len(q))
    T = m.v[m.t]
    for k in range(0, len(q), 256):
        p = q[k:k + 256, None]
        a, b, c = T[None, :, 0] - p, T[None, :, 1] - p, T[None, :, 2] - p
        la, lb, lc = np.sqrt(_dot(a, a)), np.sqrt(_dot(b, b)), np.sqrt(_dot(c, c))
        solid = 2.0 * np.arctan2(_dot(a, _cross(b, c)), la * lb * lc + _dot(a, b) * lc + _dot(b, c) * la + _dot(c, a) * lb)
        for x in np.flatnonzero(solid.sum(axis=1) > FULL):                # once round = 4 pi: inside
            near = clash.closest_on_triangles(p[x, 0], T)
            d = near - p[x]
            out[k + x] = math.sqrt(float(_dot(d, d).min()))
    out[out <= clash_pairs.ON_SURFACE] = 0.0
    return out


# ------------------------------------------------------------------------------------------------ one way

class _OneWay:
    def __init__(self, kind, origin, direction, moving, still, store, stop, start, skip=()):
        self.kind, self.store, self.stop = kind, store, stop or (lambda: None)
        self.skip = set(skip)
        self.F = _frame(origin, direction)
        self.names = ([n for n, _m in moving], [n for n, _m in still])
        self.M = [np.array([m for _n, m in side], np.float64).reshape(-1, 4, 4) for side in (moving, still)]
        self.M = [self.F @ m for m in self.M]                             # part -> frame
        self.box = []
        for names, M in zip(self.names, self.M):
            lo = np.array([store.lo[n] for n in names]).reshape(-1, 3)
            hi = np.array([store.hi[n] for n in names]).reshape(-1, 3)
            c = clash.corners(lo, hi) if len(lo) else np.zeros((0, 8, 3))
            self.box.append(_boxes(kind, np.einsum("nij,nkj->nki", M[:, :3, :3], c) + M[:, None, :3, 3], False))
        self.tris: dict = {}
        self.start = start                                               # pair -> how deep in each other at the start
        self.best = End()
        self.met: dict = {}                                              # pair -> [(when, how far from the axis)] of its touches

    def run(self, tell) -> End:
        kind = self.kind
        A, B = self.box
        if not len(A) or not len(B):
            return self.best
        # the parts that can ever meet
        I, J = [], []
        chunk = max(1, 2_000_000 // len(B))
        for k in range(0, len(A), chunk):
            a = A.take(slice(k, k + chunk))
            ok = np.ones((len(a), len(B)), bool)
            for c in (0, 1):
                ok &= (a.lo[:, None, c] < B.hi[None, :, c]) & (a.hi[:, None, c] > B.lo[None, :, c])
            if kind == SLIDE:
                ok &= B.b[None] > a.a[:, None]                           # not behind it already
            i, j = np.nonzero(ok)
            I.append(i + k)
            J.append(j)
            self.stop()
        I, J = np.concatenate(I), np.concatenate(J)
        if self.skip:
            ok = np.array([k not in self.skip for k in zip(I.tolist(), J.tolist())], bool)
            I, J = I[ok], J[ok]
        t0 = 0.0
        rim = 1.0 if kind == SLIDE else max(float(A.hi[:, 0].max()), MM)
        end = math.inf if kind == SLIDE else FULL
        windows = [w / rim for w in WINDOWS if w / rim < 0.7 * end] + [end]
        for w, t1 in enumerate(windows):
            if self.best.way <= t0:
                break
            near = _meets(kind, A.a[I], A.b[I], B.a[J], B.b[J], t0, t1)
            i, j = I[near], J[near]
            soon = B.a[j] - A.b[i]                                       # the nearest parts first
            soon = soon if kind == SLIDE else np.where((A.b[i] - A.a[i]) + (B.b[j] - B.a[j]) + soon % FULL >= FULL, 0.0, soon % FULL)
            order = np.argsort(soon, kind="stable")
            self._window(i[order], j[order], soon[order], t0, t1)
            self._measure(t0, t1)
            if kind == SLIDE and not np.any(B.b[J] - A.a[I] > t1):
                break
            t0 = t1
            tell((w + 1) / len(windows))
        return self.best

    def _faces(self, side: int, k: int) -> tuple:
        """The triangles of a part that can touch: the moving side's that look ahead, the still side's that look back.
        (corners (n, 3, 3), normals, boxes)"""
        hit = self.tris.get((side, k))
        if hit is None:
            v, t = self.store.first[self.names[side][k]]
            M = self.M[side][k]
            P = (np.asarray(v, np.float64) @ M[:3, :3].T + M[:3, 3])[t]
            n = _cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            ln = np.sqrt(_dot(n, n))
            if self.kind == SLIDE:
                lean = n[:, 2]
                lean = lean if side == 0 else -lean
            else:
                far = np.maximum(np.hypot(P[..., 0], P[..., 1]).max(axis=1), 1e-9)
                x = (n[:, None, 1] * P[..., 0] - n[:, None, 0] * P[..., 1]) / far[:, None]
                top, low = x.max(axis=1), x.min(axis=1)
                lean = top if side == 0 else -low
                # a facet of a face round about the axis (a shaft, a bore): it only turns in its own place
                near = _near_axis(P[..., :2])
                lean = np.where((np.abs(top + low) <= 0.02 * np.maximum(top, -low)) & (far - near <= clash.DEPTH), 0.0, lean)
            keep = np.flatnonzero((lean > LOOKS * ln) & (ln > 1e-14))
            P = P[keep]
            hit = self.tris[(side, k)] = (P, n[keep], _boxes(self.kind, P, True))
        return hit

    def _window(self, I, J, soon, t0, t1) -> None:
        got, size, full = [], 0, FIRST
        for i, j, first in zip(I.tolist(), J.tolist(), soon.tolist()):
            self.stop()
            if first >= self.best.way:
                break
            PA, nA, bA = self._faces(0, i)
            PB, nB, bB = self._faces(1, j)
            if not len(PA) or not len(PB):
                continue
            a, b = _join(self.kind, bA, bB, t0 if t0 > 0 else (-BACK if self.kind == SLIDE else 0.0), min(t1, self.best.way))
            if len(a) > DENSE and clash.allowed_depth(self._start(i, j, False)) >= STEPS[-1]:
                continue                             # so deep in each other in the model that no touch can count
            for k in range(0, len(a), SOLVE):
                x, y = a[k:k + SOLVE], b[k:k + SOLVE]
                lo, hi = self._when(bA, bB, x, y, t0, min(t1, self.best.way))
                keep = np.flatnonzero(lo <= hi)
                x, y, lo, hi = x[keep], y[keep], lo[keep], hi[keep]
                keep = _may_touch(self.kind, PA, PB, nA, nB, x, y, lo, hi)      # (one in fifteen is left)
                x, y = x[keep], y[keep]
                if t0 <= 0 and len(x) and (i, j) not in self.met and lo[keep].min() <= 0 and self._together(i, j):
                    far = float(np.minimum(bA.hi[x, 0], bB.hi[y, 0]).max())
                    self.met[(i, j)] = [(np.zeros(1), np.full(1, far))]
                if len(x):
                    got.append((lo[keep], np.full(len(x), i), np.full(len(x), j), PA[x], PB[y], nA[x], nB[y], hi[keep]))
                    size += len(x)
            if size > full:
                self._nearest_first(got)
                got, size, full = [], 0, min(2 * full, SOLVE)
        if got:
            self._nearest_first(got)

    def _nearest_first(self, got) -> None:
        got = [np.concatenate(c) for c in zip(*got)]
        order = np.argsort(got[0], kind="stable")
        k, block = 0, FIRST
        while k < len(order) and got[0][order[k]] < self.best.way:
            self._solve([c[order[k:k + block]] for c in got])
            k += block
            block = min(2 * block, SOLVE)

    def _when(self, bA, bB, x, y, t0, t1) -> tuple:
        """From … to: when each pair of triangles can touch in the window (a pair in each other at the start: from a
        little before it)."""
        a0, a1, b0, b1 = bA.a[x], bA.b[x], bB.a[y], bB.b[y]
        if self.kind == SLIDE:
            back = BACK if t0 <= 0 else 0.0
            return np.maximum(b0 - a1, t0 - back) - 1e-9, np.minimum(b1 - a0, t1) + 1e-9
        lo = np.full(len(x), t0)
        hi = np.full(len(x), t1)
        first, wide = (b0 - a1) % FULL, (a1 - a0) + (b1 - b0)
        once = first + wide <= FULL                                      # (else it wraps round the start: the whole window)
        lo[once] = np.maximum(lo[once], first[once])
        hi[once] = np.minimum(hi[once], (first + wide)[once])
        if t0 <= 0:
            far = np.maximum(np.minimum(bA.hi[x, 0], bB.hi[y, 0]), MM)
            lo = np.where(once & (first > 0), lo, -np.minimum(BACK / far, 0.2))
        return lo - 1e-9, hi + 1e-9

    def _solve(self, got) -> None:
        self.stop()
        lo, i, j, PA, PB, nA, nB, hi = got
        pair, t, pa, pb = _touches(self.kind, PA, PB, nA, nB, lo, hi)
        if not len(pair):
            return
        i, j, t = i[pair], j[pair], np.maximum(t, 0.0)
        code = i * len(self.names[1]) + j
        order = np.argsort(code, kind="stable")
        c, one = np.unique(code[order], return_index=True)
        r = np.hypot(pa[:, 0], pa[:, 1])
        for k, sel in zip(c.tolist(), np.split(order, one[1:])):
            self.met.setdefault(divmod(k, len(self.names[1])), []).append((t[sel], r[sel]))
        # touches of two parts at one place are one
        key = np.concatenate([np.stack([i, j], 1), np.round(pa / GRAIN).astype(np.int64)], 1)
        order = np.lexsort((t,))
        _u, one = np.unique(key[order], axis=0, return_index=True)
        order = order[np.sort(one)]
        i, j, t, pa, pb = i[order], j[order], t[order], pa[order], pb[order]
        k, block = 0, 32
        while k < len(t) and t[k] < self.best.way:
            self.stop()
            s = slice(k, k + block)
            self._tracks(i[s], j[s], t[s], pa[s], pb[s])
            k += block
            block = min(block * 2, 1024)

    # -------------------------------------------------------------------------------------------- does it go deep?

    def _tracks(self, i, j, t, pa, pb) -> None:
        """Follow the touching points on into the other part; the first touch that gets too deep is the way's end."""
        n = len(t)
        # A's points in B's parts, then B's points in A's (seen from A, B goes the other way)
        t, r = np.tile(t, 2), np.tile(np.hypot(pa[:, 0], pa[:, 1]), 2)
        i, j, p = np.tile(i, 2), np.tile(j, 2), np.concatenate([pa, pb])
        per = np.ones(2 * n) if self.kind == SLIDE else np.maximum(r, MM)
        alive = np.ones(2 * n, bool)
        # two parts that touch all over and stand in each other already: a point that went less far than they may be deep
        # cannot be too deep – those looks are left out
        least = np.zeros(2 * n)
        _u, one, many = np.unique(i * len(self.names[1]) + j, return_inverse=True, return_counts=True)
        for k in np.flatnonzero(many > MANY):
            x = np.flatnonzero(one == k)
            least[x] = clash.allowed_depth(self._start(int(i[x[0]]), int(j[x[0]]), False))
        for cols in LOOK:
            idx = np.flatnonzero(alive & (t < self.best.way) & (least < STEPS[cols][-1]))
            if not len(idx):
                continue
            T = t[idx, None] + STEPS[None, cols] / per[idx, None]
            a, b = np.flatnonzero(idx < n), np.flatnonzero(idx >= n)
            deep = np.zeros(T.shape)
            deep[a] = self._deep(1, j[idx[a]], p[idx[a]], T[a])
            deep[b] = self._deep(0, i[idx[b]], p[idx[b]], -T[b])
            alive[idx[deep[:, -1] <= 0.0]] = False                       # it came out again, or never went in
            for q in np.flatnonzero((deep > clash.DEPTH).any(axis=1)):
                x = idx[q]
                if t[x] >= self.best.way:
                    continue
                for fine in (False, True):
                    bad = np.flatnonzero(deep[q] > clash.allowed_depth(self._start(int(i[x]), int(j[x]), fine)))
                    if not len(bad):
                        break
                if not len(bad):
                    continue
                at = float(t[x])
                gone = STEPS[cols][bad[0]]
                if gone > SLOW:                          # it slid on for long before it got deep
                    at = float(T[q, bad[0]] - (gone - STEPS[cols][bad[0] - 1] if bad[0] else 0.0) / per[x])
                if at < self.best.way:
                    where = _go(self.kind, p[x], np.float64(at)) if x < n else p[x]
                    w = np.linalg.inv(self.F) @ np.append(where, 1.0)
                    self.best = End(at, int(i[x]), int(j[x]), tuple(w[:3].tolist()), float(r[x]))
                alive[x] = False

    def _measure(self, t0, t1) -> None:
        """The pairs that touched so far, measured whole by the clash check's own ``narrow`` at some moments of this window:
        two edges that cross go into each other beside the point where they met, and a pair that stood in each other from
        the start goes deeper without a new touch – ``_tracks`` follows single points and sees neither."""
        A, B = self.box
        met = []
        for pair, got in self.met.items():
            if len(got) > 1:
                self.met[pair] = got = [tuple(np.concatenate(c) for c in zip(*got))]
            met.append((float(got[0][0].min()), pair))
        for first, (i, j) in sorted(met):
            if first >= self.best.way:
                break
            self.stop()
            t, r = self.met[(i, j)][0]
            per = 1.0 if self.kind == SLIDE else max(float(r.max()), MM)
            top = min(t1, self.best.way)
            if self.kind == SLIDE:
                top = min(top, float(B.b[j] - A.a[i]))                   # it has passed
            new = t[(t >= t0) & (t < top)]
            if len(new) > AFTER:
                new = np.sort(new)[np.linspace(0, len(new) - 1, AFTER).astype(int)]
            back = FULL - LADDER[:6] / per if self.kind == TURN and first <= 0 else ()      # all the way round, to its own start
            at = np.concatenate([back, first + LADDER / per, new + 3 * MM / per, new + SLOW / per, [top - 0.2 * MM / per]])
            at = np.sort(at[(at > max(t0, first)) & (at < top)])
            if len(at):
                at = at[np.append(True, np.diff(np.round(at * per / (2 * MM))) > 0)]
            low = max(t0, first)
            for m in at.tolist():
                if m >= self.best.way:
                    break
                if not self._clash(i, j, m):
                    low = m
                    continue
                high = m
                while (high - low) * per > 0.1 * MM:
                    mid = 0.5 * (low + high)
                    if self._clash(i, j, mid):
                        high = mid
                    else:
                        low = mid
                near = np.flatnonzero((t <= high) & (t >= high - SLOW / per))       # the touch it began with, when that is near
                x = int(near[np.argmin(t[near])]) if len(near) else int(np.argmin(np.abs(t - low)))
                end = float(t[x]) if len(near) else low
                if end < self.best.way:
                    self.best = End(end, i, j, (), float(r[x]))
                break

    def _clash(self, i: int, j: int, t: float) -> bool:
        """Whether two parts are a clash with the moving side moved on by ``t``."""
        a, b = self.store[self.names[0][i]], self.store[self.names[1][j]]
        M = np.eye(4)
        if self.kind == SLIDE:
            M[2, 3] = t
        else:
            c, s = math.cos(t), math.sin(t)
            M[:2, :2] = [[c, -s], [s, c]]
        rel = np.linalg.inv(M @ self.M[0][i]) @ self.M[1][j]
        deep = clash_pairs.narrow(a, b, rel)[0]
        return deep > clash.DEPTH and all(deep > clash.allowed_depth(self._start(i, j, fine)) for fine in (False, True))

    def _deep(self, side: int, part, p, T) -> np.ndarray:
        """How deep points of the one side, moved by T (n, s) against the other side's parts (``side``), lie in them."""
        out = np.zeros(T.shape)
        P = _go(self.kind, p[:, None, :], T)
        for k in np.unique(part):
            sel = np.flatnonzero(part == k)
            out[sel] = self._in(side, int(k), P[sel])
        return out

    def _in(self, side: int, k: int, P: np.ndarray) -> np.ndarray:
        """How deep points (…, 3) of the frame lie in a part as it stood at the start."""
        name = self.names[side][k]
        M = self.M[side][k]
        q = (P.reshape(-1, 3) - M[:3, 3]) @ M[:3, :3]
        out = np.zeros(len(q))
        lo, hi = self.store.lo[name], self.store.hi[name]
        ok = np.flatnonzero(np.all((q > lo) & (q < hi), axis=1))
        if len(ok):
            out[ok] = _depths(self.store[name], q[ok])
        return out.reshape(P.shape[:-1])

    def _together(self, i: int, j: int) -> bool:
        """Whether two parts touch, or are in each other, where they stand."""
        key = (i, j, "near")
        if key not in self.start:
            deep, gap = clash_pairs.narrow(self.store[self.names[0][i]], self.store[self.names[1][j]],
                                           np.linalg.inv(self.M[0][i]) @ self.M[1][j], near=TOUCH)
            self.start[key] = deep > 0.0 or gap <= TOUCH
        return self.start[key]

    def _start(self, i: int, j: int, fine: bool) -> float:
        """How deep two parts are in each other where they stand (``fine``: looked at much closer)."""
        if (i, j, fine) not in self.start:
            rel = np.linalg.inv(self.M[0][i]) @ self.M[1][j]
            a, b = self.names[0][i], self.names[1][j]
            blo, bhi = clash.world_boxes(rel[None], self.store.lo[b][None], self.store.hi[b][None])
            deep = 0.0
            if clash.boxes_overlap(self.store.lo[a], self.store.hi[a], blo[0], bhi[0]):
                deep = clash_pairs.narrow(self.store[a], self.store[b], rel, fine=fine)[0]
            self.start[(i, j, fine)] = deep
        return self.start[(i, j, fine)]
