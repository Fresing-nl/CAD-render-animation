"""What stands or moves in the water (task 0862a), for ``core/moving_water.py``. No Blender, NumPy only.

A ``Thing`` is a triangle mesh in its own coordinates; a 4 x 4 matrix puts it in the world. ``Thing.dip`` answers, for a
patch of cells, **exactly how much of every cell the thing takes up under the water**: the shape is read once as upright
columns in its own frame (rays through the mesh), and at every picture each column's volume is shared out over the cells
it lies on by area. So the volume under water stays the same while the thing moves (to the last drop when it slides,
within a percent when it turns), and a thing that creeps on never jumps from cell to cell.

- **An open hull** (no deck) keeps the water out as long as its rim is above the water: the height at which water would run
  in over its lowest edge is found once (``_rims``), the hold below it counts as full. A well right through the hull
  (nothing under it) stays open water. Single sheets count too: the walls are found from the mesh's edges.
- **A thin thing** (thinner than about two cells: a cable, a pipe, a hook's shank) cannot be shown by the cells. Then
  the flow feels a drag, not a wall (``Dip.drag``).
- **A wheel** (``axle``) does not turn for the water: its shape is the same all round, so its tread never flickers.

Units: metres, seconds; z up.
"""

from __future__ import annotations

import math

import numpy as np

F = np.float32
SUB = 3                 # rays each way in one column: the edge of a shape is right to a ninth of a column
FINE = 3                # columns each way in one cell (fewer for a big thing)
MOST = 12000            # columns: above this one cell gets fewer of them …
LIMIT = 200000          # … and above this a column is wider than a cell (a ship of 200 m in 10 cm cells)
CHUNK = 2_000_000       # ray tests at once
TILT = 0.2              # the shape is read again when it leans about this much (rad) from the last reading
KEEP_SHAPES = 24        # readings kept per thing (a pitching hull goes through a few of them again and again)
ROOM = 0.03             # m: a hold is dry when its rim stands this much above the water, wet at 0
OVER = 0.06             # m: a thing this much above the water is a wall to it, one no higher than the water a raised bed


def _despun(R, a):
    """The turn that takes the axle ``a`` (the thing's own axes) to where ``R`` takes it, without the spin about it."""
    b = R @ a
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.999999:                                          # turned right over: any half turn square to the axle
        n = np.cross(a, (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0))
        n /= np.linalg.norm(n)
        return 2.0 * np.outer(n, n) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1.0 + c)


def _turn_stretch(A):
    """A 3 x 3 matrix as a turn R (no mirror) after a stretch K: A = R K."""
    U, _S, Vt = np.linalg.svd(A)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        R = -R
    return R, R.T @ A


class Columns:
    """A shape read as upright columns: per piece its middle ``x``, ``y``, its bottom ``lo`` and top ``hi``, its ``area``,
    the column it belongs to (``col``: row x nx + column of the reading) and whether it is that column's lowest piece
    (``first``). ``rim`` per piece: the height at which water would run in over the edge (−inf: open to it)."""
    __slots__ = ("x", "y", "lo", "hi", "area", "col", "first", "rim", "low", "shape", "s", "B", "n")


def _rays(P, tri, x0, y0, d, nx, ny):
    """Every crossing of the upright rays (nx x ny, ``d`` apart, the first at x0, y0) with the triangles:
    (ray, z, sign) – sign +1 where the ray comes into the solid from below."""
    a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    lo = np.minimum(np.minimum(a, b), c)
    hi = np.maximum(np.maximum(a, b), c)
    i0 = np.clip(np.ceil((lo[:, 0] - x0) / d), 0, nx).astype(np.int64)
    i1 = np.clip(np.floor((hi[:, 0] - x0) / d) + 1, 0, nx).astype(np.int64)
    j0 = np.clip(np.ceil((lo[:, 1] - y0) / d), 0, ny).astype(np.int64)
    j1 = np.clip(np.floor((hi[:, 1] - y0) / d) + 1, 0, ny).astype(np.int64)
    w, q = np.maximum(i1 - i0, 0), np.maximum(j1 - j0, 0)
    n = w * q
    use = np.flatnonzero((n > 0) & (np.abs(det) > 1e-14))
    out = []
    ends = np.cumsum(n[use])
    at = 0
    while at < len(use):
        stop = max(int(np.searchsorted(ends, (ends[at - 1] if at else 0) + CHUNK, "right")), at + 1)
        t = use[at:stop]
        at = stop
        if len(t) == 1 and n[t[0]] > CHUNK:                      # one huge face: row by row
            rows = range(int(j0[t[0]]), int(j1[t[0]]), max(int(CHUNK // max(w[t[0]], 1)), 1))
            step = rows.step
            parts = [(t, np.array([r]), np.array([min(r + step, int(j1[t[0]])) - r])) for r in rows]
        else:
            parts = [(t, j0[t], q[t])]
        for tt, jj0, qq in parts:
            m = w[tt] * qq
            k = np.repeat(np.arange(len(tt)), m)
            e = np.arange(len(k)) - np.repeat(np.cumsum(m) - m, m)
            wk = w[tt][k]
            i, j = i0[tt][k] + e % wk, jj0[k] + e // wk
            x, y = x0 + i * d, y0 + j * d
            f = tt[k]
            A, B_, C, D = a[f], b[f], c[f], det[f]
            u = ((x - A[:, 0]) * (C[:, 1] - A[:, 1]) - (y - A[:, 1]) * (C[:, 0] - A[:, 0])) / D
            v = ((B_[:, 0] - A[:, 0]) * (y - A[:, 1]) - (B_[:, 1] - A[:, 1]) * (x - A[:, 0])) / D
            ok = (u >= 0) & (v >= 0) & (u + v <= 1)
            u, v, f, i, j = u[ok], v[ok], f[ok], i[ok], j[ok]
            z = a[f, 2] + u * (b[f, 2] - a[f, 2]) + v * (c[f, 2] - a[f, 2])
            out.append((j * nx + i, z, np.where(det[f] < 0, 1, -1)))
    if not out:
        return np.zeros(0, np.int64), np.zeros(0), np.zeros(0, np.int64)
    return tuple(np.concatenate(v) for v in zip(*out))


def _pieces(ray, z, sign):
    """The solid pieces along each ray: (ray, bottom, top, number from below). A mesh that is not closed there (a single
    sheet, a hull without a deck, faces turned both ways) gives one piece from the lowest to the highest face."""
    o = np.lexsort((z, ray))
    ray, z, sign = ray[o], z[o], sign[o]
    n = len(ray)
    head = np.r_[True, ray[1:] != ray[:-1]]
    g = np.cumsum(head) - 1                                     # ray number 0 …
    starts = np.flatnonzero(head)
    stops = np.r_[starts[1:], n] - 1
    run = np.cumsum(sign)
    run = run - (run[starts] - sign[starts])[g]                 # inside how many skins after this face
    whole = run[stops] == 0                                     # closed along this ray
    before = np.r_[0, run[:-1]]
    before[starts] = 0
    begin = np.where(whole[g], before == 0, head)
    end = np.where(whole[g], run == 0, np.isin(np.arange(n), stops, assume_unique=True))
    r, lo, hi = ray[begin], z[begin], z[end]
    first = np.r_[True, r[1:] != r[:-1]]
    k = np.arange(len(r))
    return r, lo, hi, k - k[first][np.cumsum(first) - 1]


def _rims(top):
    """Over which height the water outside would run into each column (its lowest way in): a slow fill from the outside,
    walked over the rows and columns until nothing changes. ``top`` = the highest point per column (−inf: nothing)."""
    Z = np.pad(top, 1, constant_values=-np.inf)
    L = np.full(Z.shape, np.inf)
    L[0], L[-1], L[:, 0], L[:, -1] = -np.inf, -np.inf, -np.inf, -np.inf
    ny, nx = Z.shape
    for _ in range(64):
        was = L.copy()
        for j in range(1, ny - 1):
            np.minimum(L[j], np.maximum(L[j - 1], Z[j]), out=L[j])
        for j in range(ny - 2, 0, -1):
            np.minimum(L[j], np.maximum(L[j + 1], Z[j]), out=L[j])
        for i in range(1, nx - 1):
            np.minimum(L[:, i], np.maximum(L[:, i - 1], Z[:, i]), out=L[:, i])
        for i in range(nx - 2, 0, -1):
            np.minimum(L[:, i], np.maximum(L[:, i + 1], Z[:, i]), out=L[:, i])
        if np.array_equal(L, was):
            break
    return L[1:-1, 1:-1]


def _edges_top(P, tri, x0, y0, s, nx, ny):
    """The highest point of the mesh's edges in each column (an upright wall crosses no ray)."""
    e = np.sort(np.concatenate([tri[:, (0, 1)], tri[:, (1, 2)], tri[:, (2, 0)]]), axis=1)
    e = np.unique(e, axis=0)
    a, b = P[e[:, 0]], P[e[:, 1]]
    n = np.maximum(np.ceil(np.hypot(b[:, 0] - a[:, 0], b[:, 1] - a[:, 1]) / (0.45 * s)), 1).astype(np.int64) + 1
    out = np.full(nx * ny, -np.inf)
    ends = np.cumsum(n)
    at = 0
    while at < len(n):
        stop = max(int(np.searchsorted(ends, (ends[at - 1] if at else 0) + CHUNK, "right")), at + 1)
        m = n[at:stop]
        k = np.repeat(np.arange(at, stop), m)
        f = (np.arange(len(k)) - np.repeat(np.cumsum(m) - m, m)) / np.repeat(np.maximum(m - 1, 1), m)
        p = a[k] + (b[k] - a[k]) * f[:, None]
        i = np.clip(np.floor((p[:, 0] - x0) / s), 0, nx - 1).astype(np.int64)
        j = np.clip(np.floor((p[:, 1] - y0) / s), 0, ny - 1).astype(np.int64)
        np.maximum.at(out, j * nx + i, p[:, 2])
        at = stop
    return out.reshape(ny, nx)


def _box_mean(A, r):
    """The mean of A over the square of 2 r + 1 columns round each one (0 outside)."""
    c = np.pad(np.cumsum(np.cumsum(np.pad(A, r + 1), 0), 1), 0)
    k = 2 * r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k])[:A.shape[0], :A.shape[1]] / (k * k)


def _box_most(A, r):
    """The largest of A in that square."""
    for ax in (0, 1):
        B = np.pad(A, [(r, r) if a == ax else (0, 0) for a in (0, 1)])
        A = np.lib.stride_tricks.sliding_window_view(B, 2 * r + 1, axis=ax).max(-1)
    return A


def read_shape(P, tri, dx):
    """``Columns`` of the mesh as it stands (points already in the reading's frame), for cells of ``dx``."""
    c = Columns()
    lo, hi = P[tri].reshape(-1, 3).min(0), P[tri].reshape(-1, 3).max(0)
    size = np.maximum(hi[:2] - lo[:2], 1e-9)
    fine = FINE
    while fine > 1 and math.prod(np.ceil(size / (dx / fine))) > MOST:
        fine -= 1
    s = dx / fine
    if math.prod(np.ceil(size / s)) > LIMIT:
        s = math.sqrt(float(size[0]) * float(size[1]) / LIMIT)
    nx, ny = (int(v) for v in np.ceil(size / s - 1e-9) + 0)
    nx, ny = max(nx, 1), max(ny, 1)
    mid = 0.5 * (lo[:2] + hi[:2])
    x0, y0 = mid[0] - nx * s / 2, mid[1] - ny * s / 2
    sub = SUB if nx * ny <= 40000 else 1
    d = s / sub
    # a hair off the middle, a different one each way: a ray never runs along an edge two faces share
    ray, z, sign = _rays(P, tri, x0 + d * 0.50013, y0 + d * 0.49991, d, nx * sub, ny * sub)
    c.s, c.shape, c.n = s, (ny, nx), 0
    c.low = float(lo[2])
    if not len(ray):
        c.x = c.y = c.lo = c.hi = c.area = c.rim = np.zeros(0)
        c.col, c.first = np.zeros(0, np.int64), np.zeros(0, bool)
        return c
    r, a, b, k = _pieces(ray, z, sign)
    i, j = r % (nx * sub), r // (nx * sub)
    col = (j // sub) * nx + i // sub
    # the rays of one column together: the same piece of each makes one piece (their mean: the volume stays exact)
    most = int(k.max()) + 1
    key, back, cnt = np.unique(col * most + k, return_inverse=True, return_counts=True)
    mean = lambda v: np.bincount(back, v, len(key)) / cnt                          # noqa: E731
    c.x, c.y = mean(x0 + (i + 0.5) * d), mean(y0 + (j + 0.5) * d)
    c.lo, c.hi = mean(a), mean(b)
    c.area = cnt * d * d
    c.col, c.first = key // most, key % most == 0
    c.n = len(key)
    top = np.full(nx * ny, -np.inf)
    np.maximum.at(top, col, b)
    floor = np.isfinite(top)
    top = np.maximum(top.reshape(ny, nx), _edges_top(P, tri, x0, y0, s, nx, ny))
    own = np.full(nx * ny, -np.inf)
    np.maximum.at(own, col, b)
    L = _rims(top).ravel()
    L = np.where(floor & (L > own + 1e-3), L, -np.inf)
    c.rim = L[c.col]
    return c


class Dip:
    """What a thing does to a patch at one moment, in the window ``win`` (rows, columns) of its cells: ``T`` = its mean
    thickness under the water per cell (m), ``cover`` = the share of the cell it covers there. What the flow feels of it:
    ``block`` = the share of the cell it closes from the bed to above the water, ``lift`` = how much it raises the bed on
    the rest (m; a low rock, a hull with water under it), ``drag`` = the thin part's share of the cell over its thickness
    (1/m). ``vx`` / ``vy`` = its speed there, ``speed`` = its fastest point in the water (m/s)."""
    __slots__ = ("win", "T", "lift", "block", "cover", "drag", "vx", "vy", "speed")


class Thing:
    """A thing in the water: ``points`` (n x 3) and ``triangles`` (m x 3) in its own coordinates. ``wheel`` > 0 = a rolling
    wheel's radius (its tread throws more water), ``axle`` = the direction it spins about, in its own coordinates."""

    def __init__(self, points, triangles, name: str = "", wheel: float = 0.0, axle=None):
        P = np.asarray(points, np.float64).reshape(-1, 3)
        T = np.asarray(triangles, np.int64).reshape(-1, 3)
        ok = np.isfinite(P).all(1)
        if len(T):
            inside = ((T >= 0) & (T < len(P))).all(1)
            T = T[inside]
            T = T[ok[T].all(1)]
        self.P, self.tri = P, T
        self.name, self.wheel = name, float(wheel)
        self.axle = None
        if axle is not None:
            a = np.asarray(axle, np.float64)
            n = float(np.linalg.norm(a))
            self.axle = a / n if np.isfinite(n) and n > 0 else None
        used = P[T].reshape(-1, 3) if len(T) else np.zeros((0, 3))
        self.mid = 0.5 * (used.min(0) + used.max(0)) if len(used) else np.zeros(3)
        self.reach = float(np.linalg.norm(used - self.mid, axis=1).max()) if len(used) else 0.0
        self._shapes = {}

    # --------------------------------------------------------------------------------------------- places

    def place(self, M):
        """The matrix the water sees: a wheel without its spin; None when it cannot be (not a number, nothing there)."""
        if M is None or not len(self.tri):
            return None
        M = np.array(M, np.float64)
        if M.shape != (4, 4) or not np.isfinite(M).all() or np.abs(M).max() > 1e7:
            return None
        if abs(np.linalg.det(M[:3, :3])) < 1e-12:
            return None
        if self.axle is not None:
            R, K = _turn_stretch(M[:3, :3])
            M[:3, 3] += M[:3, :3] @ self.mid                     # it spins about its own middle
            M[:3, :3] = _despun(R, self.axle) @ K
            M[:3, 3] -= M[:3, :3] @ self.mid
        return M

    def middle(self, M):
        return M[:3, :3] @ self.mid + M[:3, 3]

    def _columns(self, A, dx):
        """(columns, the turn from their frame to the world). The reading is made upright, or at the nearest of a fixed
        set of leans: the same place always gives the same columns, whatever came before."""
        R, K = _turn_stretch(A)
        up = R[2]                                               # the world's up, in the thing's axes
        q = np.round(up / TILT) * TILT
        q /= np.linalg.norm(q)
        key = (round(dx, 6), tuple(np.round(q, 6)), tuple(np.round(K, 5).ravel()))
        hit = self._shapes.get(key)
        if hit is None:
            B = np.eye(3)
            if q[2] < 0.999999:
                a, b = q, np.array((0.0, 0.0, 1.0))
                v, co = np.cross(a, b), float(a @ b)
                if co < -0.999999:
                    B = np.diag((1.0, -1.0, -1.0))
                else:
                    X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
                    B = np.eye(3) + X + X @ X / (1.0 + co)
            hit = read_shape(self.P @ (B @ np.round(K, 5)).T, self.tri, dx)
            hit.B = B
            while len(self._shapes) >= KEEP_SHAPES:
                self._shapes.pop(next(iter(self._shapes)))
            self._shapes[key] = hit
        return hit, R @ hit.B.T

    # --------------------------------------------------------------------------------------------- in the water

    def dip(self, patch, M, M0=None, dt=0.0, crest=0.0):
        """What it does to ``patch`` standing at ``M``, come from ``M0`` in ``dt`` seconds. ``crest`` = how high waves
        stand round it (m): a tall thing is a wall up to there. None = not in this water."""
        dx, nx, ny = patch.dx, patch.nx, patch.ny
        t = M[:3, 3] - (patch.x0, patch.y0, 0.0)
        c = self.middle(M) - (patch.x0, patch.y0, 0.0)
        far = self.reach * float(np.linalg.norm(M[:3, :3], 2)) + 2 * dx
        if not (-far < c[0] < nx * dx + far and -far < c[1] < ny * dx + far):
            return None
        if c[2] - far > patch.most_water or c[2] + far < patch.least_bed:
            return None
        cols, Q = self._columns(M[:3, :3], dx)
        if not cols.n:
            return None
        base_x = Q[0, 0] * cols.x + Q[0, 1] * cols.y + t[0]
        base_y = Q[1, 0] * cols.x + Q[1, 1] * cols.y + t[1]
        base_z = Q[2, 0] * cols.x + Q[2, 1] * cols.y + t[2]
        zl, zh = base_z + Q[2, 2] * cols.lo, base_z + Q[2, 2] * cols.hi
        # where the piece meets the water (a leaning thing's column leans too): read there
        x, y = base_x + Q[0, 2] * cols.lo, base_y + Q[1, 2] * cols.lo
        w = max(cols.s, 1e-6)
        inn = (x > -w - dx) & (x < nx * dx + w + dx) & (y > -w - dx) & (y < ny * dx + w + dx)
        if not inn.any():
            return None
        s0 = patch.at(patch.s0, x, y)
        if abs(Q[0, 2]) + abs(Q[1, 2]) > 1e-9:
            f = 0.5 * np.clip((s0 - zl) / np.maximum(zh - zl, 1e-6), 0, 1) * (cols.hi - cols.lo)
            x, y = x + Q[0, 2] * f, y + Q[1, 2] * f
            s0 = patch.at(patch.s0, x, y)
        b0 = patch.at(patch.b0, x, y)
        h0 = np.maximum(s0 - b0, 0.0)
        # how fast it is there
        V = np.zeros((2, 4))
        if M0 is not None and dt > 0:
            V = ((M - M0) @ np.linalg.inv(M))[:2] / dt
        ox, oy = patch.x0, patch.y0
        vz = 0.0
        if M0 is not None and dt > 0:
            A = ((M - M0) @ np.linalg.inv(M))[2] / dt
            vz = A[0] * (x + ox) + A[1] * (y + oy) + A[2] * s0 + A[3]
        vx = V[0, 0] * (x + ox) + V[0, 1] * (y + oy) + V[0, 2] * s0 + V[0, 3]
        vy = V[1, 0] * (x + ox) + V[1, 1] * (y + oy) + V[1, 2] * s0 + V[1, 3]
        v2 = np.minimum(vx * vx + vy * vy, 900.0)
        lowz = np.maximum(zl, b0)
        wet = np.clip((s0 + 0.02 - lowz) / 0.04, 0, 1) * inn
        th = np.maximum(np.minimum(zh, s0) - lowz, 0) * wet
        # the hold of an open hull: full as long as its rim is out of the water
        if np.isfinite(cols.rim).any():
            rz = base_z + Q[2, 2] * np.where(np.isfinite(cols.rim), cols.rim, cols.lo)
            dry = np.where(np.isfinite(cols.rim), np.clip((rz - s0 - crest) / ROOM, 0, 1), 0.0)
            hold = np.where(cols.first, np.maximum(np.minimum(rz, s0) - lowz, 0) * wet, 0.0)
            th = th * (1 - dry) + hold * dry
            zh = np.where(cols.first, np.maximum(zh, zh + (rz - zh) * dry), zh)
        if not (th > 1e-6).any():
            return None
        sub = np.clip(th / 0.02, 0, 1)                         # 1 = really in the water
        # from the bed to above the water it is a wall; with room under it, or with water over it, the bed rises
        wall = sub * np.clip(1 - (zl - b0) / np.maximum(h0 * 0.2, 0.02), 0, 1) * np.clip((zh - s0 - crest) / OVER, 0, 1)
        # a thing thinner than about two cells: the cells cannot show it (looked at in its own frame: it never flickers)
        rny, rnx = cols.shape
        k = max(int(round((3 * dx / cols.s - 1) / 2)), 1)
        C = np.bincount(cols.col, cols.area * sub * cols.first, rny * rnx).reshape(rny, rnx) / cols.s ** 2
        C = _box_mean(np.pad(np.minimum(C, 1), 2 * k), k)       # (3 cells wide: 1 = full, two cells round = 0.35)
        near = _box_most(C, k)[2 * k:-2 * k, 2 * k:-2 * k].ravel()[cols.col]
        so = np.clip((near - 0.42) / 0.30, 0, 1)
        so = so * so * (3 - 2 * so)
        thick = np.sqrt(np.maximum(near, 1e-3)) * 3 * dx        # how thick it is, about
        # shared out over the cells: every column is a square of its width, laid over the cells it touches
        fx, fy = (x - w / 2) / dx, (y - w / 2) / dx
        i, j = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
        span = w / dx
        many = max(int(math.ceil(span)) + 1, 2)
        i0, i1 = max(int(i.min()), 0), min(int(i.max()) + many, nx)
        j0, j1 = max(int(j.min()), 0), min(int(j.max()) + many, ny)
        if i1 <= i0 or j1 <= j0:
            return None
        W, H = i1 - i0, j1 - j0
        acc = np.zeros((7, H * W))
        per = cols.area / (dx * dx)
        one = per * sub * cols.first
        vals = (per * th, per * th * so * (1 - wall), one, one * (1 - so) / thick * np.minimum(th / np.maximum(h0, 0.02), 1),
                one * vx, one * vy, per * wall * so)
        for dj in range(many):
            sy = np.clip(np.minimum(fy + span, j + dj + 1) - np.maximum(fy, j + dj), 0, None) / span
            for di in range(many):
                sh = sy * np.clip(np.minimum(fx + span, i + di + 1) - np.maximum(fx, i + di), 0, None) / span
                ii, jj = i + di - i0, j + dj - j0
                ok = (ii >= 0) & (jj >= 0) & (ii < W) & (jj < H) & (sh > 0)
                q = (jj * W + ii)[ok]
                for n, v in enumerate(vals):
                    acc[n] += np.bincount(q, (sh * v)[ok], H * W)
        acc = acc.reshape(7, H, W)
        d = Dip()
        d.win = (slice(j0, j1), slice(i0, i1))
        over = np.maximum(acc[2], 1.0)                          # (a turned grid of columns laps by a percent or two)
        d.T, d.block = acc[0] / over, np.minimum(acc[6] / over, 1.0)
        d.lift = acc[1] / over / np.maximum(1 - d.block, 0.1)
        cv = np.maximum(acc[2], 1e-9)
        d.cover, d.drag = np.minimum(acc[2], 1.0), acc[3] / over
        d.vx, d.vy = np.clip(acc[4] / cv, -30, 30), np.clip(acc[5] / cv, -30, 30)
        inwater = th > 1e-6
        d.speed = float(np.sqrt(np.max((v2 + np.minimum(np.square(vz), 900.0))[inwater] if np.ndim(vz) else v2[inwater],
                                       initial=0.0)))
        return d
