"""Slings that follow a hull (task 0889e; no Blender): the tight line of a flat sling from one block under anything to the other block.

``section(V, T, x0, x1)`` = every point of a mesh's outline between two places along it, as (y, z); ``taut(points, a, b)`` = the tight line round them
from hang point a to hang point b: it bends only where it touches (the two bilges, the keel) and is straight between. ``fit`` does both for a set of
slings and says how long each is; ``places`` proposes where along the hull they go. Metres; x along the hull, y across, z up.

The line is the hull as it is when it hangs still. It does not stretch, does not slide along the hull and works out no forces.
"""
from __future__ import annotations

import math

import numpy as np


def section(V, T, x0: float, x1: float) -> np.ndarray:
    """The points (y, z) of the mesh between x0 and x1: its corners there, and where its edges cross the two planes."""
    V, T = np.asarray(V, float), np.asarray(T, int)
    if not len(T):
        return np.zeros((0, 2))
    x = V[:, 0]
    tx = x[T]
    T = T[(tx.max(1) >= x0) & (tx.min(1) <= x1)]
    if not len(T):
        return np.zeros((0, 2))
    used = np.unique(T)
    out = [V[used[(x[used] >= x0) & (x[used] <= x1)]][:, 1:]]
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    a, b = V[E[:, 0]], V[E[:, 1]]
    for p in (x0, x1):
        hit = (a[:, 0] - p) * (b[:, 0] - p) < 0
        s = (p - a[hit, 0]) / (b[hit, 0] - a[hit, 0])
        out.append(a[hit, 1:] + (b[hit, 1:] - a[hit, 1:]) * s[:, None])
    return np.concatenate(out)


def _hull(P: np.ndarray) -> np.ndarray:
    """The convex hull, anticlockwise, without points on its straight lines."""
    P = np.unique(np.round(P, 6), axis=0)
    if len(P) < 3:
        return P

    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-12:
                out.pop()
            out.append(p)
        return out
    P = P.tolist()
    lo, up = half(P), half(P[::-1])
    return np.array(lo[:-1] + up[:-1])


def taut(points, a, b, off: float = 0.0) -> np.ndarray:
    """The tight line from ``a`` (on the left, +y) round the points to ``b`` (on the right), [(y, z)]. ``off`` = how far outside the points it runs: half
    the sling's thickness. What stands higher than the hang points (a mast, a wheelhouse) is not in its way."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = np.asarray(points, float).reshape(-1, 2)
    P = P[P[:, 1] < min(a[1], b[1]) - 1e-6]
    if off and len(P) > 2:
        P = _hull(P)
        t = np.arange(12) * math.pi / 6
        P = (P[:, None] + off / math.cos(math.pi / 12) * np.stack([np.cos(t), np.sin(t)], 1)[None]).reshape(-1, 2)
        P = P[P[:, 1] < min(a[1], b[1]) - 1e-6]
    if not len(P):
        return np.array([a, b])
    H = _hull(np.concatenate([P, [a, b]]))
    i, j = (int(np.argmin(np.linalg.norm(H - q, axis=1))) for q in (a, b))
    # anticlockwise from b (−y) it goes down, under and up again to a (+y)
    return (H[j:i + 1] if j < i else np.concatenate([H[j:], H[:i + 1]]))[::-1]


def length(line) -> float:
    return float(np.linalg.norm(np.diff(np.asarray(line, float), axis=0), axis=1).sum())


def thinned(line, tol: float = .004, most: int = 24) -> np.ndarray:
    """The line with fewer points, never more than ``tol`` off (more only to come to ``most`` points). The ends stay."""
    L = np.asarray(line, float)
    while True:
        keep = [0]
        stack, got = [(0, len(L) - 1)], {0, len(L) - 1}
        while stack:
            i, j = stack.pop()
            if j - i < 2:
                continue
            d = L[j] - L[i]
            n = np.linalg.norm(d)
            w = L[i + 1:j] - L[i]
            far = np.abs(d[0] * w[:, 1] - d[1] * w[:, 0]) / n if n > 1e-9 else np.linalg.norm(w, axis=1)
            k = int(far.argmax())
            if far[k] > tol:
                got.add(i + 1 + k)
                stack += [(i, i + 1 + k), (i + 1 + k, j)]
        keep = sorted(got)
        if len(keep) <= most:
            return L[keep]
        tol *= 1.5


def round_corners(line, r: float = .12, turn: float = 14.0) -> np.ndarray:
    """The line for drawing: a corner sharper than ``turn`` degrees gets a small bend – a flat sling does not fold on an edge."""
    L = np.asarray(line, float)
    out = [L[0]]
    for i in range(1, len(L) - 1):
        a, b = L[i - 1] - L[i], L[i + 1] - L[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        ang = math.pi - math.acos(float(np.clip(a @ b / max(la * lb, 1e-12), -1, 1)))
        if ang < math.radians(turn):
            out.append(L[i])
            continue
        d = min(r * math.tan(ang / 2), .3 * la, .3 * lb)
        p, q = L[i] + a / la * d, L[i] + b / lb * d
        n = max(2, math.ceil(math.degrees(ang) / 18))
        s = np.linspace(0, 1, n + 1)[:, None]
        out += list((1 - s) ** 2 * p + 2 * s * (1 - s) * L[i] + s * s * q)
    return np.array([*out, L[-1]])


def places(V, T, n: int, lo: float, hi: float, wide: float = .3) -> list:
    """Where along the hull ``n`` slings go, front to back: as many before as behind the middle of its volume, evenly spread, between ``lo`` and ``hi``
    (the machine's reach) and only under the part where the hull is deep and its keel nearly level – not under a rising bow."""
    V = np.asarray(V, float)
    a, b = V[:, 0].min(), V[:, 0].max()
    xs = np.linspace(a + .02 * (b - a), b - .02 * (b - a), 49)
    low, area = np.full(len(xs), np.nan), np.zeros(len(xs))
    for i, x in enumerate(xs):
        P = section(V, T, x - .01, x + .01)
        if len(P) > 2:
            low[i] = P[:, 1].min()
            H = _hull(P)
            area[i] = abs(np.sum(H[:, 0] * np.roll(H[:, 1], -1) - np.roll(H[:, 0], -1) * H[:, 1])) / 2
    keel, top = np.nanmin(low), np.nanmax(V[:, 2])
    good = xs[np.nan_to_num(low, nan=1e9) < keel + .12 * (top - keel)]
    p, q = max(lo, good.min() + wide), min(hi, good.max() - wide)
    if q <= p:
        p, q = max(lo, a), min(hi, b)
    mid = float((xs * area).sum() / max(area.sum(), 1e-9))
    mid = min(max(mid, p), q)
    half = min(mid - p, q - mid)
    if half < .15 * (b - a):                                        # the middle of the weight near one end of what is good: spread as far as it goes
        half = max(half, min(.5 * (q - p), .25 * (b - a)))
        mid = min(max(mid, p + half), q - half)
    if n == 1:
        return [round(mid, 3)]
    return [round(float(mid + half - 2 * half * i / (n - 1)), 3) for i in range(n)]


def fit(V, T, xs, a, b, wide: float = .2, thick: float = .012) -> list:
    """One sling per place in ``xs``: {"x", "line": [(y, z)] from left to right, "length", "touches": it lies against the hull}."""
    out = []
    for x in xs:
        P = section(V, T, x - wide / 2, x + wide / 2)
        line = thinned(taut(P, a, b, thick / 2))
        out.append({"x": round(float(x), 3), "line": [(round(float(y), 3), round(float(z), 3)) for y, z in line], "length": round(length(line), 3), "touches": len(line) > 2})
    return out
