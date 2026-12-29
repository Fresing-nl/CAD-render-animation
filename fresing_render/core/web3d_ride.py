"""How much of a drawn line each thing it lies on carries (task 0866a): the numbers of ``blender/web3d_ride.py`` without
Blender, and the page's side of it (``fr_ride.js`` is the twin of ``matrices`` and ``ride``: change both).

A page thing whose carriers move differently (a cable from the ship to the seabed) keeps, per point and kept moment, the
share of every group but its own. At page second ``ts`` (the sea's clock) and the animation's moment ``ta`` a point p moves by
Σ w_g D_g with D_g = N^-1 · Gb(ts)^-1 · Gg(ts) · Gg(ta)^-1 · Gb(ta) · N – nothing while the two clocks agree."""

from __future__ import annotations

import numpy as np

NEAR = 0.02                          # a point this share of a wheel's radius off its rim still lies on it
NEAR_M = 0.003                       # … and this many metres


def touching(X: np.ndarray, centre: np.ndarray, axis, radius: float):
    """(first, last) point of the line ``X`` (n, 3) that lies on a wheel, or passes a fitting (no axis: the nearest point
    and its neighbours). None: the line is not there (a wheel it has left)."""
    n = len(X)
    d = X - centre
    if axis is None:
        k = int(np.argmin(np.linalg.norm(d, axis=1)))
        return max(k - 1, 0), min(k + 1, n - 1)
    a = np.asarray(axis, np.float64) / max(float(np.linalg.norm(axis)), 1e-12)
    along = d @ a
    flat = d - along[:, None] * a
    rim = radius * (1.0 + NEAR) + NEAR_M
    r = np.linalg.norm(flat, axis=1)
    near = (r <= rim) & (np.abs(along) <= max(radius, 0.1))
    if not near.any():               # a straight run past a small roller: only the piece between two points is there
        if n < 2:
            return None
        e = flat[1:] - flat[:-1]
        u = np.clip(-(flat[:-1] * e).sum(axis=1) / np.maximum((e * e).sum(axis=1), 1e-18), 0.0, 1.0)
        at = np.linalg.norm(flat[:-1] + u[:, None] * e, axis=1)
        off = np.abs(along[:-1] + u * (along[1:] - along[:-1]))
        at = np.where(off <= max(radius, 0.1), at, np.inf)
        k = int(np.argmin(at))
        return (k, k + 1) if at[k] <= rim else None
    k = int(np.argmin(np.where(near, r + np.abs(along), np.inf)))
    i = j = k
    while i > 0 and near[i - 1]:
        i -= 1
    while j < n - 1 and near[j + 1]:
        j += 1
    return i, j


def spread(s: np.ndarray, held: list, carriers: int) -> np.ndarray:
    """(n, carriers): the weights along a line of lengths ``s``: 1 where a carrier holds it (``held`` = [(first, last,
    carrier)], a later one before an earlier), from one to the next by length, past the first and last as they."""
    who = np.full(len(s), -1)
    for i, j, e in held:
        who[i:j + 1] = e
    ks = np.where(who >= 0)[0]
    w = np.zeros((len(s), carriers))
    if not len(ks):
        w[:, 0] = 1.0
        return w
    for e in range(carriers):
        w[:, e] = np.interp(s, s[ks], (who[ks] == e).astype(np.float64))
    w[ks] = np.eye(carriers)[who[ks]]          # (points that fall on one place)
    return w


def along(points: np.ndarray, line: np.ndarray, w: np.ndarray) -> np.ndarray:
    """(points, …): the weights ``w`` of the line's own points at the spot of the line nearest to each point (``fr_ride.js``
    ``along``): how much of a chain drawn as one mesh goes with what."""
    p, line = np.asarray(points, np.float64), np.asarray(line, np.float64)
    a, d = line[:-1], line[1:] - line[:-1]
    best, seg, at = np.full(len(p), np.inf), np.zeros(len(p), int), np.zeros(len(p))
    for k in range(len(a)):
        v = p - a[k]
        u = np.clip((v @ d[k]) / max(float(d[k] @ d[k]), 1e-18), 0.0, 1.0)
        far = ((v - u[:, None] * d[k]) ** 2).sum(axis=1)
        near = far < best
        best[near], seg[near], at[near] = far[near], k, u[near]
    return w[seg] * (1.0 - at)[:, None] + w[seg + 1] * at[:, None]


def into_sea(w: np.ndarray, z: np.ndarray, last: int, bed: float, water: float, ground: int) -> np.ndarray:
    """A cable into the sea: past the last wheel (point ``last``) it goes over to the seabed by its height – at the last
    wheel or the water, whichever is lower, still with the ship, on the seabed all the ground's."""
    top = min(water, float(z[min(last, len(z) - 1)]))
    f = np.clip((z - bed) / max(top - bed, 1e-6), 0.0, 1.0)
    f[f < 1e-4] = 0.0
    f[:last + 1] = 1.0
    f = np.minimum.accumulate(f)
    out = w * f[:, None]
    out[:, ground] += 1.0 - f
    return out


def stiff(m: np.ndarray) -> np.ndarray:
    """The turn and place nearest to a mix of a few of them."""
    out = np.array(m, np.float64)
    u, _s, vt = np.linalg.svd(out[:3, :3])
    out[:3, :3] = u @ vt
    return out


def matrices(vessel: dict | None, on: bool, ts: float, ta: float, base: str, groups: list) -> np.ndarray:
    """(groups, 4, 4): what a point that goes with each group is moved by, in the node's parent (Blender's axes)."""
    from .web3d_env import vessel_matrix

    def g(t, mode):
        return vessel_matrix(vessel, t, mode) if vessel else np.eye(4)

    now = [g(ts, m) if on else np.eye(4) for m in [base] + list(groups)]
    back, then = np.linalg.inv(now[0]), g(ta, base)
    return np.stack([back @ n @ np.linalg.inv(g(ta, m)) @ then for n, m in zip(now[1:], groups)]) if groups else \
        np.zeros((0, 4, 4))


def ride(points: np.ndarray, w: np.ndarray, node: np.ndarray, D: np.ndarray) -> np.ndarray:
    """``points`` (n, 3; the node's own coordinates) with the shares ``w`` (n, groups), moved by ``matrices``."""
    M = np.linalg.inv(node) @ D @ node
    p = np.asarray(points, np.float64)
    out = p * (1.0 - w.sum(axis=1))[:, None]
    for g in range(w.shape[1]):
        out += w[:, g, None] * (p @ M[g, :3, :3].T + M[g, :3, 3])
    return out
