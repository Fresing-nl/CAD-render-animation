"""What stands or moves in the water (task 0862a), for ``core/moving_water.py``. No Blender, NumPy only.

A ``Thing`` is a triangle mesh in its own coordinates; a 4 x 4 matrix puts it in the world. ``Thing.dip`` answers, for a
patch of cells, **exactly how much of every cell the thing takes up under the water**: the shape is read once as upright
columns in its own frame (rays through the mesh), and at every picture each column's volume is shared out over the cells
it lies on by area. So the volume under water stays the same while the thing moves (within half a percent when it slides,
one percent when it turns), and a thing that creeps on never jumps from cell to cell.

- **An open hull** (no deck) keeps the water out as long as its rim is above the water: the height at which water would run
  in over its lowest edge is found from the shape (``_rims``), the hold below it counts as full. A well right through the hull
  (nothing under it) and the bore of an open pipe stay open water – but not while its foot stands in the bed and its top out
  of the water (a driven pile, a cofferdam): no river runs through that. The water in it stays where it is, and the flow
  goes round it as round a closed one (``Columns.bore``). Single sheets count too: the walls are found from the
  mesh's edges. A hold that water has run into fills in about a second and stays full (``Patch.full``).
- **A thin thing** (thinner than about two cells: a cable, a pipe, a hook's shank) cannot be shown by the cells. Then
  the flow feels a drag, not a wall (``Dip.drag``).
- **A wheel** (``axle``) does not turn for the water: its shape is the same all round, so its tread never flickers.

Units: metres, seconds; z up.
"""

from __future__ import annotations

import math

import numpy as np

from .water_lift import FAST

F = np.float32
SUB = 3                 # rays each way in one column: the edge of a shape is right to a ninth of a column
FINE = 3                # columns each way in one cell (fewer for a big thing)
MOST = 12000            # columns: above this one cell gets fewer of them …
LIMIT = 200000          # … and above this a column is wider than a cell (a ship of 200 m in 10 cm cells)
CHUNK = 2_000_000       # ray tests at once
TILT = 0.02             # the shape is read again when it leans about this much (rad) more
KEEP_MB = 100           # readings kept per thing (a pitching hull goes through them again and again), at least two
ROOM = 0.03             # m: a hold is dry when its rim stands this much above the water, wet at 0
OVER = 0.06             # m: a thing this much above the water is a wall to it, one no higher than the water a raised bed


def _frame(b, ref):
    """Three axes: ``b``, the direction square to it nearest to ``ref``, and the third."""
    u = ref - (ref @ b) * b
    u /= np.linalg.norm(u)
    return np.stack([b, u, np.cross(b, u)], 1)


def _despun(R, a):
    """The turn that takes the axle ``a`` (the thing's own axes) to where ``R`` takes it, without the spin about it: the
    same mark on the wheel is always on top (only an axle that stands nearly upright has no top)."""
    b = R @ a
    b = b / np.linalg.norm(b)
    ref = np.array((0.0, 0.0, 1.0) if abs(b[2]) < 0.95 else (1.0, 0.0, 0.0))
    own = np.array((0.0, 0.0, 1.0) if abs(a[2]) < 0.9 else (1.0, 0.0, 0.0))
    return _frame(b, ref) @ _frame(a, own).T


def _turn_stretch(A):
    """A 3 x 3 matrix as a turn R (no mirror) after a stretch K: A = R K."""
    U, _S, Vt = np.linalg.svd(A)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        R = -R
    return R, R.T @ A


class Columns:
    """A shape read as upright columns: per piece its middle ``x``, ``y``, its bottom ``lo`` and top ``hi``, its ``area``,
    the column it belongs to (``col``: row x nx + column of the reading) and its number from below there (``level``).
    ``rim`` per piece: the height at which water would run into the hold over it (−inf: open to it, inf: closed all round),
    ``roof`` = what lies over that hold, ``hold`` = its number (−1: none). ``bore`` = no steel at all but the empty middle of
    a ring of it (``_bores``): it counts only while the ring stands in the bed and out of the water. ``holds`` = per hold its middle (x, y, floor) and
    its size (m)."""
    __slots__ = ("x", "y", "lo", "hi", "area", "col", "level", "rim", "roof", "hold", "holds", "bore", "shape", "s", "B", "n")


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


def _pieces(ray, z, sign, gap):
    """The solid pieces along each ray: (ray, bottom, top, number from below). A mesh that is not closed there (a single
    sheet, a hull without a deck, faces turned both ways) gives one piece from the lowest to the highest face; pieces
    less than ``gap`` apart are one."""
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
    if len(r) > 1:                                              # one stone on the other is one piece
        apart = np.r_[True, (r[1:] != r[:-1]) | (lo[1:] - hi[:-1] > gap)]
        r, lo, hi = r[apart], lo[apart], np.maximum.reduceat(hi, np.flatnonzero(apart))
    first = np.r_[True, r[1:] != r[:-1]]
    k = np.arange(len(r))
    return r, lo, hi, k - k[first][np.cumsum(first) - 1]


def _rims(floor, roof, start):
    """Over which height the water outside would run into the air above each column's floor (its lowest way in): a slow
    fill from the outside, walked over the rows and columns until nothing changes. ``floor`` = the top of the lowest
    piece per column (−inf: nothing there), ``roof`` = the bottom of the next one (inf: open sky), ``start`` = the height
    at which water comes in from below there (the end of a pipe; inf: nowhere)."""
    pad = lambda A, v: np.pad(A, 1, constant_values=v)          # noqa: E731
    Z, R = pad(floor, -np.inf), pad(roof, np.inf)
    L = np.where(np.isfinite(Z), np.maximum(pad(start, np.inf), Z), -np.inf)
    ny, nx = Z.shape

    def step(L, i, j):                                          # from line j into line i
        high = np.maximum(Z[i], Z[j])
        np.minimum(L[i], np.where(high < np.minimum(R[i], R[j]), np.maximum(L[j], Z[i]), np.inf), out=L[i])
    lines = [(np.s_[k], np.s_[k - 1]) for k in range(1, ny)] + [(np.s_[k], np.s_[k + 1]) for k in range(ny - 2, -1, -1)]
    lines += [(np.s_[:, k], np.s_[:, k - 1]) for k in range(1, nx)] + \
        [(np.s_[:, k], np.s_[:, k + 1]) for k in range(nx - 2, -1, -1)]
    for _ in range(64):
        was = L.copy()
        for i, j in lines:
            step(L, i, j)
        if np.array_equal(L, was):
            break
    return L[1:-1, 1:-1]


def _edges_top(P, tri, x0, y0, s, nx, ny, under):
    """The highest point of the mesh's edges in each column (an upright wall crosses no ray), as far as it lies below
    ``under`` there."""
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
        k = j * nx + i
        ok = p[:, 2] < under[k]
        np.maximum.at(out, k[ok], p[ok, 2])
        at = stop
    return out


def _bores(there, low, high):
    """The columns with nothing in them that a ring of others closes off all round (``there``: something stands in it):
    (their numbers, the height of the ring's foot, of its lowest top). ``low`` / ``high`` = the lowest and highest point
    of what stands in a column (not a number: not known)."""
    free = np.pad(~there, 1, constant_values=True)               # filled from the border: what is left is closed in
    seen = np.zeros_like(free)
    seen[0], seen[-1], seen[:, 0], seen[:, -1] = True, True, True, True

    def fill(seen, free):
        while True:
            was = int(seen.sum())
            for A, B in ((seen, free), (seen.T, free.T)):        # along whole lines at once, forth and back
                for i in range(1, len(A)):
                    A[i] |= A[i - 1] & B[i]
                for i in range(len(A) - 2, -1, -1):
                    A[i] |= A[i + 1] & B[i]
            if int(seen.sum()) == was:
                return seen
    left = free & ~fill(seen, free)
    low, high = (np.pad(A, 1, constant_values=np.nan) for A in (low, high))
    cols, foot, top = [], [], []
    while left.any():                                            # one empty middle at a time
        one = np.zeros_like(left)
        one.flat[int(np.argmax(left))] = True
        one = fill(one, left)
        left = left & ~one
        ring = np.zeros_like(one)
        ring[1:-1, 1:-1] = one[:-2, 1:-1] | one[2:, 1:-1] | one[1:-1, :-2] | one[1:-1, 2:]
        ring &= ~one
        a, b = low[ring], high[ring]
        a, b = a[np.isfinite(a)], b[np.isfinite(b)]
        if len(a) and len(b):
            k = np.flatnonzero(one[1:-1, 1:-1])
            cols.append(k)
            foot.append(np.full(len(k), a.max()))
            top.append(np.full(len(k), b.min()))
    if not cols:
        return np.zeros(0, np.int64), np.zeros(0), np.zeros(0)
    return np.concatenate(cols), np.concatenate(foot), np.concatenate(top)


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
    if not len(ray):
        c.x = c.y = c.lo = c.hi = c.area = c.rim = c.roof = np.zeros(0)
        c.col = c.level = c.hold = np.zeros(0, np.int64)
        c.holds, c.bore = np.zeros((0, 4)), np.zeros(0, bool)
        return c
    r, a, b, k = _pieces(ray, z, sign, 0.1 * s)
    i, j = r % (nx * sub), r // (nx * sub)
    col = (j // sub) * nx + i // sub
    # the rays of one column together: the same piece of each makes one piece (their mean: the volume stays exact) – in
    # parts where they are far apart (beside a step)
    most = int(k.max()) + 1
    _key, back = np.unique(col * most + k, return_inverse=True)
    n = int(back.max()) + 1
    least, top_ = np.full((2, n), np.inf), np.full((2, n), -np.inf)
    part = np.zeros(len(r), np.int64)
    for q, v in enumerate((a, b)):
        np.minimum.at(least[q], back, v)
        np.maximum.at(top_[q], back, v)
        far = (top_[q] - least[q])[back] > 1.5 * s
        part += (far & (v > 0.5 * (top_[q] + least[q])[back])) * (q + 1)
    key, back, cnt = np.unique((col * most + k) * 4 + part, return_inverse=True, return_counts=True)
    mean = lambda v: np.bincount(back, v, len(key)) / cnt                          # noqa: E731
    c.x, c.y = mean(x0 + (i + 0.5) * d), mean(y0 + (j + 0.5) * d)
    c.lo, c.hi = mean(a), mean(b)
    c.area = cnt * d * d
    c.col, c.level = key // 4 // most, key // 4 % most
    c.n = len(key)
    # Where water could stand inside it. Rays beside the end of a leaning pipe meet its upper wall only: what is the lowest
    # piece to them lies where the others have their roof. They see the open end: water comes in from below there.
    N = nx * ny
    G2 = lambda A: A.reshape(ny, nx)                                               # noqa: E731
    one, two = k == 0, k == 1
    roofed = np.zeros(int(r.max()) + 1, bool)
    roofed[r[two]] = True

    def middle(v, of):
        n = np.bincount(col[of], minlength=N)
        return np.where(n > 0, np.bincount(col[of], v[of], N) / np.maximum(n, 1), np.nan)

    def most_of(v, of, sign):
        out = np.full(N, -np.inf)
        np.maximum.at(out, col[of], sign * v[of])
        return sign * out
    with np.errstate(invalid="ignore"):
        rm, lm = middle(a, two), middle(a, one & roofed[r])
        upper = one & (np.abs(a - rm[col]) < np.abs(a - lm[col]))
        low = one & ~upper
        floor, flat = most_of(b, low, 1), most_of(b, low, -1)
        under, high = most_of(a, low, -1), most_of(a, low, 1)
        roof = np.minimum(most_of(a, two, -1), most_of(a, upper, -1))
        there = np.isfinite(floor)
        step = np.where(there, np.where(there, floor - flat, 0) + np.where(there, high - under, 0), 0)
        slack = 0.75 * s + 0.75 * step
        am = middle(a, low)
        ends = np.zeros(N, bool)                               # columns beside an open end: only the upper wall over them
        start = np.where((np.bincount(col[upper], minlength=N) > 0) & (floor + 2 * slack < rm), floor, np.inf)
        if len(r[two]):
            A, Rm, Lm, Zf, S = (G2(v) for v in (am, rm, lm, floor, slack))
            open_, E = np.zeros((ny, nx), bool), np.zeros((ny, nx), bool)
            for ax in (0, 1):
                p, q = [slice(None)] * 2, [slice(None)] * 2
                p[ax], q[ax] = slice(None, -1), slice(1, None)
                for i, j in ((tuple(p), tuple(q)), (tuple(q), tuple(p))):
                    hit = (np.abs(A[j] - Rm[i]) < np.abs(A[j] - Lm[i])) & (Zf[i] + S[i] + S[j] < A[j])
                    open_[i] |= hit
                    E[j] |= hit
            ends = E.ravel()
            start = np.where(open_.ravel(), floor, start)
    top = _edges_top(P, tri, x0, y0, s, nx, ny, np.where(ends, under, roof) - 2 * s)
    wall = np.where(ends, floor, np.maximum(floor, top))
    if ends.any():                                             # an upright sheet stands between them: over that
        E = np.pad(G2(np.where(ends, top, np.inf)), 1, constant_values=np.inf)
        beside = np.minimum(np.minimum(E[:-2, 1:-1], E[2:, 1:-1]), np.minimum(E[1:-1, :-2], E[1:-1, 2:])).ravel()
        start = np.where(np.isfinite(beside), np.maximum(start, beside), start)
    L = _rims(G2(wall), G2(roof), G2(start)).ravel()
    L = np.where(there & (L > floor + max(0.2 * s, 0.01)), L, -np.inf)             # (a dent holds nothing)
    c.rim = np.where(c.level == 0, L[c.col], -np.inf)
    c.roof = roof[c.col]
    # its holds: what one rim closes off
    c.hold, c.holds = np.full(c.n, -1), np.zeros((0, 4))
    has = c.rim > -np.inf
    if has.any():
        _rim, which = np.unique(c.rim[has], return_inverse=True)
        c.hold[has] = which
        w = np.bincount(which, c.area[has])
        c.holds = np.stack([np.bincount(which, v[has] * c.area[has]) / w for v in (c.x, c.y, c.hi)] + [np.sqrt(w)], 1)
    # the empty middle of a ring: a piece from the ring's foot to its lowest top, of no steel
    c.bore = np.zeros(c.n, bool)
    k, foot, crown = _bores(G2(there | np.isfinite(top)), G2(np.where(there, under, np.nan)), G2(np.where(there, wall, np.nan)))
    ok = crown > foot
    if ok.any():
        k, foot, crown = k[ok], foot[ok], crown[ok]
        m = len(k)
        for name, v in (("x", x0 + (k % nx + 0.5) * s), ("y", y0 + (k // nx + 0.5) * s), ("lo", foot), ("hi", crown),
                        ("area", np.full(m, s * s)), ("rim", np.full(m, -np.inf)), ("roof", np.full(m, np.inf)),
                        ("col", k), ("level", np.zeros(m, np.int64)), ("hold", np.full(m, -1)), ("bore", np.ones(m, bool))):
            setattr(c, name, np.concatenate([getattr(c, name), v]))
        c.n += m
    return c


def turned(P, tri, mid, axle, parts=48, rings=24):
    """A wheel as the water meets it (round its axle, through ``mid``): the body it sweeps, closed over its dish, its spokes'
    gaps and the inside of its tyre, for the water in there stands still beside it. Only where it is
    closed most of the way round; a hole of up to 3/4 of its width counts as filled (a tyre has a rim in it, a rim a hub), a
    hoop keeps its hole. (points, triangles), or None: nothing round (paddles)."""
    a = np.asarray(axle, np.float64)
    fr = _frame(a, np.array((0.0, 0.0, 1.0) if abs(a[2]) < 0.9 else (1.0, 0.0, 0.0)))
    Q = (P - mid) @ fr                                         # along the axle, and two square to it
    T = Q[tri]
    R = float(np.hypot(T[..., 1], T[..., 2]).max(initial=0))
    if not R > 0:
        return None
    fine = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1) / (R / rings)
    pts = [T.reshape(-1, 3)]
    for n in (2, 4, 8, 16, 32, 64):                            # big triangles: points all over them
        q = T[(fine > n / 2) & ((fine <= n) | (n == 64))]
        if len(q):
            i, j = (v.ravel() for v in np.meshgrid(np.arange(n + 1), np.arange(n + 1)))
            i, j = i[i + j <= n] / n, j[i + j <= n] / n
            pts += [q[k:k + 2000, 0][:, None] * (1 - i - j)[:, None] + q[k:k + 2000, 1][:, None] * i[:, None]
                    + q[k:k + 2000, 2][:, None] * j[:, None] for k in range(0, len(q), 2000)]
    pts = np.concatenate([v.reshape(-1, 3) for v in pts])
    r = np.hypot(pts[:, 1], pts[:, 2])
    k = np.minimum((r / R * rings).astype(np.int64), rings - 1)
    w = ((np.arctan2(pts[:, 2], pts[:, 1]) / (2 * np.pi) % 1.0) * parts).astype(np.int64) % parts
    seen = np.zeros((rings, parts), bool)
    seen[k, w] = True
    closed = seen.mean(1) >= 0.6
    if not closed[-1]:
        return None                                            # (paddles, a cross: nothing round)
    lo, hi = np.full(rings, np.inf), np.full(rings, -np.inf)
    np.minimum.at(lo, k, pts[:, 0])
    np.maximum.at(hi, k, pts[:, 0])
    lo, hi = np.where(closed, lo, np.inf), np.where(closed, hi, -np.inf)
    lo, hi = np.minimum.accumulate(lo[::-1])[::-1], np.maximum.accumulate(hi[::-1])[::-1]        # what is outside covers it
    first = int(np.argmax(closed))
    if first <= 0.75 * rings:                                  # (a rim sits in a tyre; a hoop keeps its hole)
        first = 0
    at = np.concatenate([[first], np.arange(first, rings) + 1]) * R / rings
    lo, hi = (np.concatenate([[v[first]], v[first:]]) for v in (lo, hi))
    line = np.concatenate([np.stack([at, hi], 1), np.stack([at, lo], 1)[::-1]])
    t = np.arange(parts) * 2 * np.pi / parts
    V = np.stack([np.repeat(line[:, 1], parts), np.outer(line[:, 0], np.cos(t)).ravel(), np.outer(line[:, 0], np.sin(t)).ravel()], 1)
    m = len(line)
    i, j = np.meshgrid(np.arange(m), np.arange(parts), indexing="ij")
    a0, a1 = i * parts + j, i * parts + (j + 1) % parts
    b0, b1 = (i + 1) % m * parts + j, (i + 1) % m * parts + (j + 1) % parts
    F_ = np.concatenate([np.stack(v, -1).reshape(-1, 3) for v in ((a0, a1, b1), (a0, b1, b0))])
    A, B, C = (V[F_[:, n]] for n in range(3))
    F_ = F_[np.linalg.norm(np.cross(B - A, C - A), axis=1) > 1e-12 * R * R]
    if float((V[F_[:, 0]] * np.cross(V[F_[:, 1]], V[F_[:, 2]])).sum()) < 0:
        F_ = F_[:, ::-1]
    return V @ fr.T + mid, F_


class Dip:
    """What a thing does to a patch at one moment, in the window ``win`` (rows, columns) of its cells: ``T`` = its mean
    thickness under the water per cell (m), ``cover`` = the share of the cell it covers there. What the flow feels of it:
    ``block`` = the share of the cell it closes from the bed to above the water, ``lift`` = how much it raises the bed on
    the rest (m; a low rock, a hull with water under it), ``pier`` = the share it stands out of the water with, ``drag`` = the thin part's share of the cell over its thickness
    (1/m). ``vx`` / ``vy`` = its speed there, ``fall`` = how fast it comes down through the surface, ``speed`` = its fastest
    point in the water (m/s).
    ``holds`` = what water is in it: per hold (its middle in its own axes, its size, how full, how much of it stands open
    to the water now)."""
    __slots__ = ("win", "T", "lift", "block", "cover", "pier", "drag", "vx", "vy", "fall", "speed", "holds")


def _handed_on(holds, old):
    """How full each of ``holds`` is, from the same holds in another reading of the shape (it leans a little more now):
    the nearest of about its size, or it is a new one and empty."""
    out = np.zeros(len(holds))
    if old:
        O = np.array(old)
        for i, h in enumerate(holds):
            far = np.sqrt(((O[:, :4] - h) ** 2).sum(1))
            n = int(far.argmin())
            if far[n] < 0.5 * (h[3] + O[n, 3]):
                out[i] = O[n, 4]
    return out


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
        self.body = (P, T)                                     # what the water meets
        if self.wheel > 0 and self.axle is not None and len(T):
            self.body = turned(P, T, self.mid, self.axle) or self.body

    # --------------------------------------------------------------------------------------------- places

    def place(self, M):
        """The matrix the water sees: a wheel without its spin; None when it cannot be (not a number, nothing there)."""
        if M is None or not len(self.tri):
            return None
        M = np.array(M, np.float64)
        if M.shape != (4, 4) or not np.isfinite(M).all() or np.abs(M).max() > 1e7:
            return None
        size = np.linalg.svd(M[:3, :3], compute_uv=False)
        if not size[0] > 0 or size[2] < 1e-6 * size[0]:         # (flat: no body)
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
        unit = 10.0 ** math.floor(math.log10(float(np.abs(K).max())))
        K = np.round(K / unit, 5) * unit
        key = (round(dx, 6), tuple(np.round(q, 6)), tuple(K.ravel()))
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
            hit = read_shape(self.body[0] @ (B @ K).T, self.body[1], dx)
            hit.B = B
            if hit.n:                                           # its holds' middles in the thing's own axes (scaled)
                hit.holds[:, :3] = hit.holds[:, :3] @ B
            while len(self._shapes) > 1 and (sum(c.n for c in self._shapes.values()) + hit.n) * 100 > KEEP_MB * 1e6:
                self._shapes.pop(next(iter(self._shapes)))
            self._shapes[key] = hit
        return hit, R @ hit.B.T

    # --------------------------------------------------------------------------------------------- in the water

    def _rate(self, M, M0, dt):
        """How fast its points go: a 3 x 4 matrix (speed = V · (x, y, z, 1)). A wheel's spin is left out."""
        if M0 is None or not dt > 0:
            return np.zeros((3, 4))
        if self.axle is None:
            return ((M - M0) @ np.linalg.inv(M))[:3] / dt
        V = np.zeros((3, 4))
        a, b = M0[:3, :3] @ self.axle, M[:3, :3] @ self.axle
        w = np.cross(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) * dt)
        V[:, :3] = [[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]
        V[:, 3] = (self.middle(M) - self.middle(M0)) / dt - V[:, :3] @ self.middle(M)
        return V

    def dip(self, patch, M, M0=None, dt=0.0, crest=0.0, full=None):
        """What it does to ``patch`` standing at ``M``, come from ``M0`` in ``dt`` seconds. ``crest`` = how high waves
        stand at it (m, one number or one per cell): a tall thing is a wall up to there. ``full`` = its holds as they were (``Dip.holds``: how much
        water is in them already; None: they are full where their rim is under water). None = not in this water."""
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
        up = Q[2, 2]
        zl, zh = base_z + up * cols.lo, base_z + up * cols.hi
        # where the piece stands in the water (it still leans a little from its reading): read in the middle of that part
        lowest, highest = patch.least_bed, patch.most_water
        for turn in range(2):
            f = (0.5 * (np.clip(zl, lowest, highest) + np.clip(zh, lowest, highest)) - base_z) / up
            f = np.clip(f, cols.lo, cols.hi)
            x, y = base_x + Q[0, 2] * f, base_y + Q[1, 2] * f
            s0, b0 = patch.at(patch.s0, x, y), patch.at(patch.b0, x, y)
            if abs(Q[0, 2]) + abs(Q[1, 2]) < 1e-9:
                break
            lowest, highest = b0, s0
        w = max(cols.s, 1e-6)
        inn = (x > -w - dx) & (x < nx * dx + w + dx) & (y > -w - dx) & (y < ny * dx + w + dx)
        if not inn.any():
            return None
        h0 = np.maximum(s0 - b0, 0.0)
        if np.ndim(crest):
            crest = patch.at(crest, x, y)
        V = self._rate(M, M0, dt)
        X, Y = x + patch.x0, y + patch.y0
        vx, vy, vz = (V[i, 0] * X + V[i, 1] * Y + V[i, 2] * s0 + V[i, 3] for i in range(3))
        lowz = np.maximum(zl, b0)
        wet = np.clip((s0 + 0.02 - lowz) / 0.04, 0, 1) * inn
        if cols.bore.any():                                    # closed only from the bed to above the water
            wet = np.where(cols.bore, wet * np.clip(1 - (zl - b0) / 0.05, 0, 1) * np.clip((zh - s0) / OVER, 0, 1), wet)
        th = np.maximum(np.minimum(zh, s0) - lowz, 0) * wet
        # the hold of an open hull: full of air as long as its rim is out of the water
        holds, now = cols.hold >= 0, ()
        if holds.any():
            rz = np.where(holds, base_z + up * np.where(np.isfinite(cols.rim), cols.rim, 0), 0)
            rz = np.where(cols.rim == np.inf, np.inf, rz)
            if full is None:
                dry = np.clip((rz - s0 - crest) / ROOM, 0, 1)
            else:
                n, number = len(cols.holds), np.where(holds, cols.hold, 0)
                under = cols.area * holds * wet * (np.minimum(rz, s0) > lowz + 1e-3)
                size = np.bincount(number, under, n)
                leak = np.bincount(number, under * np.clip((s0 + crest - rz) / ROOM, 0, 1), n) / np.maximum(size, 1e-12)
                share = np.where(size > 0, _handed_on(cols.holds, full), 0)
                now = tuple((*map(float, h), float(f), float(v)) for h, f, v in zip(cols.holds, share, leak) if f > 0 or v > 0)
                dry = 1.0 - share[number]
            dry = np.where(holds, dry, 0.0)
            top = np.minimum(np.where(holds, rz, zh), np.where(np.isfinite(cols.roof), base_z + up * np.where(
                np.isfinite(cols.roof), cols.roof, 0), np.inf))
            hold = np.maximum(np.minimum(top, s0) - lowz, 0) * wet
            th = np.where(holds, th * (1 - dry) + np.maximum(hold, th) * dry, th)
            zh = np.where(holds & (dry > 0), np.maximum(zh, zh + (np.minimum(top, s0 + 9.0) - zh) * dry), zh)
        if not (th > 1e-6).any() and not now:                  # (a boat full of water takes up nothing, and is there)
            return None
        sub = np.clip(th / 0.02, 0, 1)                         # 1 = really in the water
        # several pieces over one another cover their column once
        rny, rnx = cols.shape
        most = int(cols.level.max()) + 1
        there = np.bincount(cols.col * most + cols.level, cols.area * sub, rny * rnx * most).reshape(-1, most)
        many_ = there.sum(1)
        once = np.where(many_ > 0, there.max(1) / np.maximum(many_, 1e-12), 0)[cols.col] * sub if most > 1 else sub
        # from the bed to above the water it is a wall; with room under it, or with water over it, the bed rises
        wall = sub * np.clip(1 - (zl - b0) / np.maximum(h0 * 0.2, 0.02), 0, 1) * np.clip((zh - s0 - crest) / OVER, 0, 1)
        # a thing thinner than about two cells: the cells cannot show it (looked at in its own frame: it never flickers)
        k = max(int(round((3 * dx / cols.s - 1) / 2)), 1)
        C = np.bincount(cols.col, cols.area * once, rny * rnx).reshape(rny, rnx) / cols.s ** 2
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
        per = cols.area / (dx * dx)
        one = per * once
        # Same vertical threshold as the drawn crown. Horizontal motion still makes its own spray.
        slam = np.where((zl > s0 + vz * dt - 0.25) & (-vz >= FAST), -vz, 0)
        real = per * th * ~cols.bore                            # (the water in a standing pipe is not pushed away)
        vals = (real, real * so * (1 - wall), one, one * (1 - so) / thick * np.minimum(th / np.maximum(h0, 0.02), 1),
                one * vx, one * vy, per * wall * so, one * slam,
                one * np.clip((zh - s0 - crest) / OVER, 0, 1) * np.clip((s0 + crest + 0.02 - zl) / 0.04, 0, 1))
        acc = np.zeros((len(vals), H * W))
        for dj in range(many):
            sy = np.clip(np.minimum(fy + span, j + dj + 1) - np.maximum(fy, j + dj), 0, None) / span
            for di in range(many):
                sh = sy * np.clip(np.minimum(fx + span, i + di + 1) - np.maximum(fx, i + di), 0, None) / span
                ii, jj = i + di - i0, j + dj - j0
                ok = (ii >= 0) & (jj >= 0) & (ii < W) & (jj < H) & (sh > 0)
                q = (jj * W + ii)[ok]
                for n, v in enumerate(vals):
                    acc[n] += np.bincount(q, (sh * v)[ok], H * W)
        acc = acc.reshape(-1, H, W)
        d = Dip()
        d.win = (slice(j0, j1), slice(i0, i1))
        over = np.maximum(acc[2], 1.0)                          # (a turned grid of columns laps by a percent or two)
        d.T, d.block = acc[0] / over, np.minimum(acc[6] / over, 1.0)
        d.lift = acc[1] / over / np.maximum(1 - d.block, 0.1)
        cv = np.maximum(acc[2], 1e-9)
        d.cover, d.drag = np.minimum(acc[2], 1.0), acc[3] / over
        d.vx, d.vy, d.fall = np.clip(acc[4] / cv, -30, 30), np.clip(acc[5] / cv, -30, 30), np.minimum(acc[7] / cv, 30)
        d.pier = np.minimum(acc[8], 1.0)
        inwater = th > 1e-6
        d.speed = float(np.sqrt(np.minimum(vx * vx + vy * vy, 900.0) + np.minimum(vz * vz, 900.0))[inwater].max(initial=0))
        d.holds = now
        return d
