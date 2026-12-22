"""Points on simple solids, spaced for ``flowpatch.Body`` (0796 prototype)."""
import numpy as np


def _grid(n, m):
    return [a.ravel() for a in np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))]


def cylinder(r, z0, z1, step):
    """Upright pile."""
    n = int(2 * r / step) + 2
    x, y = [a.ravel() for a in np.meshgrid(np.linspace(-r, r, n), np.linspace(-r, r, n))]
    k = x * x + y * y <= r * r
    x, y = x[k], y[k]
    return np.concatenate([np.stack([x, y, np.full_like(x, z)], 1) for z in (z0, z1)])


def wheel(r, w, step):
    """A wheel standing on z = 0 … axis along y through (0, 0, 0) (its hub)."""
    n, m = int(2 * r / step) + 2, max(int(w / step) + 2, 2)
    x, y = [a.ravel() for a in np.meshgrid(np.linspace(-r, r, n), np.linspace(-w / 2, w / 2, m))]
    z = np.sqrt(np.maximum(r * r - x * x, 0))
    return np.concatenate([np.stack([x, y, z], 1), np.stack([x, y, -z], 1)])


def hull(L, B, D, top, step):
    """A ship-like body: parabolic ends, box middle; keel at -D, deck at ``top``; bow at +x."""
    n, m = int(L / step) + 2, int(B / step) + 2
    x, y = [a.ravel() for a in np.meshgrid(np.linspace(-L / 2, L / 2, n), np.linspace(-B / 2, B / 2, m))]
    a = np.abs(2 * x / L)
    half = B / 2 * np.clip((1 - a ** 4), 0, 1)
    k = np.abs(y) <= half
    x, y, half = x[k], y[k], half[k]
    keel = -D * np.clip(1 - (np.abs(y) / np.maximum(half, 1e-6)) ** 6, 0.15, 1)
    return np.concatenate([np.stack([x, y, keel], 1), np.stack([x, y, np.full_like(x, top)], 1)])


def box(sx, sy, z0, z1, step):
    n, m = int(sx / step) + 2, int(sy / step) + 2
    x, y = [a.ravel() for a in np.meshgrid(np.linspace(-sx / 2, sx / 2, n), np.linspace(-sy / 2, sy / 2, m))]
    return np.concatenate([np.stack([x, y, np.full_like(x, z)], 1) for z in (z0, z1)])


def of_mesh(V, Tri, step, seed=0):
    """Points on any triangle mesh, about ``step`` apart (corners + even sampling)."""
    V = np.asarray(V, float)
    T = np.asarray(Tri, int)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    n = max(int(ar.sum() / step ** 2 * 3.0), 200)
    rng = np.random.default_rng(seed)
    k = np.minimum(np.searchsorted(np.cumsum(ar) / ar.sum(), (np.arange(n) + 0.5) / n), len(T) - 1)
    u, v = rng.random(n), rng.random(n)
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    return np.concatenate([V[np.unique(T)], a[k] + (b - a)[k] * u[:, None] + (c - a)[k] * v[:, None]])
