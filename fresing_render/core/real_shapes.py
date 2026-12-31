"""Shapes for a real place (task 0863a): outlines and lines -> the terrain's grid points and clean building plans.
NumPy only, metres, plain arithmetic (the same numbers on every processor).

``Grid`` = the points of a terrain (origin, step, rows from the south). Outlines are lists of rings (N x 2, no repeated
last point); inside = an odd number of rings round the point, so islands and courtyards need no words.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Grid:
    origin: tuple
    step: float
    shape: tuple                 # (rows, columns)

    @classmethod
    def of(cls, t) -> "Grid":
        return cls(t.origin, t.step, t.shape)

    @property
    def rect(self) -> tuple:
        ox, oy = self.origin
        return ox, oy, ox + (self.shape[1] - 1) * self.step, oy + (self.shape[0] - 1) * self.step

    def window(self, x0, y0, x1, y1):
        ny, nx = self.shape
        c0 = min(max(int(math.floor((x0 - self.origin[0]) / self.step)), 0), nx)
        c1 = min(max(int(math.ceil((x1 - self.origin[0]) / self.step)) + 1, 0), nx)
        r0 = min(max(int(math.floor((y0 - self.origin[1]) / self.step)), 0), ny)
        r1 = min(max(int(math.ceil((y1 - self.origin[1]) / self.step)) + 1, 0), ny)
        return slice(r0, max(r1, r0)), slice(c0, max(c1, c0))

    def xy(self, rs, cs):
        return (self.origin[0] + np.arange(cs.start, cs.stop) * self.step,
                self.origin[1] + np.arange(rs.start, rs.stop) * self.step)

    def cell(self, x, y):
        """(row, column) of the point nearest to places x, y (clipped to the grid)."""
        i = np.clip(np.floor((np.asarray(x, float) - self.origin[0]) / self.step + 0.5), 0, self.shape[1] - 1)
        j = np.clip(np.floor((np.asarray(y, float) - self.origin[1]) / self.step + 0.5), 0, self.shape[0] - 1)
        return j.astype(np.int64), i.astype(np.int64)


# ------------------------------------------------------------------------------------------------- filling and drawing

def fill(g: Grid, rings: list):
    """The grid points inside an area: (rows, columns, mask of that window). Every edge toggles, on each grid row it
    crosses, all points to its right (the study's prototype)."""
    rings = [r for r in rings if len(r) >= 3]
    if not rings:
        return slice(0, 0), slice(0, 0), np.zeros((0, 0), bool)
    lo = np.min([r.min(0) for r in rings], 0)
    hi = np.max([r.max(0) for r in rings], 0)
    rs, cs = g.window(lo[0], lo[1], hi[0], hi[1])
    h, w = rs.stop - rs.start, cs.stop - cs.start
    if h <= 0 or w <= 0:
        return slice(0, 0), slice(0, 0), np.zeros((0, 0), bool)
    A = np.vstack(rings)
    B = np.vstack([np.roll(r, -1, 0) for r in rings])
    ya = (A[:, 1] - g.origin[1]) / g.step - rs.start
    yb = (B[:, 1] - g.origin[1]) / g.step - rs.start
    xa = (A[:, 0] - g.origin[0]) / g.step - cs.start
    xb = (B[:, 0] - g.origin[0]) / g.step - cs.start
    first = np.clip(np.ceil(np.minimum(ya, yb)), 0, h).astype(np.int64)
    last = np.clip(np.ceil(np.maximum(ya, yb)), 0, h).astype(np.int64)
    n = last - first
    e = np.repeat(np.arange(len(A)), n)
    if not len(e):
        return rs, cs, np.zeros((h, w), bool)
    row = first[e] + np.arange(len(e)) - np.repeat(np.cumsum(n) - n, n)
    xc = xa[e] + (row - ya[e]) / (yb[e] - ya[e]) * (xb[e] - xa[e])
    col = np.clip(np.ceil(xc), 0, w).astype(np.int64)
    par = np.bincount(row * (w + 1) + col, minlength=h * (w + 1)).reshape(h, w + 1)
    return rs, cs, (np.cumsum(par, 1)[:, :-1] & 1).astype(bool)


def segments_of(lines: list, closed: bool) -> tuple:
    """(A, B): every straight piece of the lines / rings, as two arrays of ends."""
    A, B = [], []
    for p in lines:
        if len(p) >= 2:
            A.append(p if closed else p[:-1])
            B.append(np.roll(p, -1, 0) if closed else p[1:])
    if not A:
        return np.zeros((0, 2)), np.zeros((0, 2))
    return np.vstack(A), np.vstack(B)


def cut_segments(A, B, longest: float) -> tuple:
    """The same pieces, none longer than ``longest`` (a long slanting piece would otherwise look at a huge window)."""
    if not len(A):
        return A, B
    d = B - A
    n = np.maximum(np.ceil(np.sqrt((d * d).sum(1)) / longest), 1).astype(np.int64)
    if (n == 1).all():
        return A, B
    e = np.repeat(np.arange(len(A)), n)
    k = np.arange(len(e)) - np.repeat(np.cumsum(n) - n, n)
    return A[e] + d[e] * (k / n[e])[:, None], A[e] + d[e] * ((k + 1) / n[e])[:, None]


def near(g: Grid, A, B, reach: float, value=None):
    """The distance (m) from every grid point to the nearest of the straight pieces A-B, exact up to ``reach`` and inf
    beyond. ``value`` = (one number per piece's start, one per its end): also returns that number at the nearest place;
    ``value="side"``: … + 1 left of the nearest piece, - 1 right of it."""
    if isinstance(value, str):
        side, value = True, None
    else:
        side = False
    D2 = np.full(g.shape, np.inf, np.float32)
    V = np.zeros(g.shape, np.float32) if value is not None or side else None
    if not len(A):
        return D2 if V is None else (D2, V)
    if value is None:
        A, B = cut_segments(A, B, max(24.0 * g.step, 2 * reach))
        va = vb = None
    else:
        Q = np.column_stack([A, value[0]])
        R = np.column_stack([B, value[1]])
        L = np.sqrt(((B - A) ** 2).sum(1))
        n = np.maximum(np.ceil(L / max(24.0 * g.step, 2 * reach)), 1).astype(np.int64)
        e = np.repeat(np.arange(len(A)), n)
        k = np.arange(len(e)) - np.repeat(np.cumsum(n) - n, n)
        P0 = Q[e] + (R - Q)[e] * (k / n[e])[:, None]
        P1 = Q[e] + (R - Q)[e] * ((k + 1) / n[e])[:, None]
        A, B, va, vb = P0[:, :2], P1[:, :2], P0[:, 2], P1[:, 2]
    x0, y0, x1, y1 = g.rect
    lo, hi = np.minimum(A, B) - reach, np.maximum(A, B) + reach
    hit = np.nonzero((hi[:, 0] >= x0) & (lo[:, 0] <= x1) & (hi[:, 1] >= y0) & (lo[:, 1] <= y1))[0]
    r2 = reach * reach
    for i in hit:
        rs, cs = g.window(lo[i, 0], lo[i, 1], hi[i, 0], hi[i, 1])
        xs, ys = g.xy(rs, cs)
        if not len(xs) or not len(ys):
            continue
        ax, ay = A[i]
        dx, dy = B[i] - A[i]
        L2 = dx * dx + dy * dy
        px, py = xs - ax, (ys - ay)[:, None]
        t = np.clip((px * dx + py * dy) / L2, 0.0, 1.0) if L2 > 0 else np.zeros((len(ys), len(xs)))
        qx, qy = t * dx - px, t * dy - py
        d2 = qx * qx + qy * qy
        w = D2[rs, cs]
        m = (d2 < w) & (d2 <= r2)
        w[m] = d2[m]
        if side:
            V[rs, cs][m] = np.where(dx * py - dy * px >= 0, 1.0, -1.0)[m]
        elif V is not None:
            V[rs, cs][m] = (va[i] + t * (vb[i] - va[i]))[m]
    np.sqrt(D2, out=D2)
    return D2 if V is None else (D2, V)


def distance_in(mask: np.ndarray, step: float, reach: float) -> np.ndarray:
    """For every True point the distance (m) to the nearest False one, at most ``reach`` (0 on False points): along the
    rows first, then over the rows (both exact)."""
    n = max(1, int(math.ceil(reach / step)))
    h, w = mask.shape
    big = float(n + 1)
    idx = np.arange(w, dtype=np.float32)[None, :]
    a = np.where(mask, -np.inf, idx).astype(np.float32)
    left = idx - np.maximum.accumulate(a, 1)
    b = np.where(mask, np.inf, idx).astype(np.float32)
    right = np.minimum.accumulate(b[:, ::-1], 1)[:, ::-1] - idx
    d2 = np.minimum(np.minimum(left, right), big)
    d2 = d2 * d2
    best = d2.copy()
    for k in range(1, min(n, h - 1) + 1):
        kk = np.float32(k * k)
        np.minimum(best[k:], d2[:-k] + kk, out=best[k:])
        np.minimum(best[:-k], d2[k:] + kk, out=best[:-k])
    return np.minimum(np.sqrt(best) * step, reach) * mask


def label(mask: np.ndarray) -> tuple:
    """(numbers 1 … n per connected body of True points – side by side, not corner to corner –, n)."""
    h, w = mask.shape
    m = np.zeros((h, w + 2), np.int8)
    m[:, 1:-1] = mask
    d = np.diff(m, axis=1).ravel()
    s = np.nonzero(d == 1)[0]
    e = np.nonzero(d == -1)[0]
    if not len(s):
        return np.zeros((h, w), np.int32), 0
    W = w + 1
    row = s // W
    # two runs touch when, one row apart, they share a column
    up_lo = np.searchsorted(e, s - W, side="right")              # first run of the row before that ends after this starts
    up_hi = np.searchsorted(s, e - W, side="left")               # first run there that starts at or after this ends
    n = np.where(row > 0, np.maximum(up_hi - up_lo, 0), 0)
    a = np.repeat(np.arange(len(s)), n)
    b = up_lo[a] + np.arange(len(a)) - np.repeat(np.cumsum(n) - n, n)
    root = np.arange(len(s))
    while True:
        ra, rb = root[a], root[b]
        diff = ra != rb
        if not diff.any():
            break
        hi, lo = np.maximum(ra, rb)[diff], np.minimum(ra, rb)[diff]
        np.minimum.at(root, hi, lo)
        while True:
            nxt = root[root]
            if (nxt == root).all():
                break
            root = nxt
    _u, num = np.unique(root, return_inverse=True)
    out = np.zeros(h * W + 1, np.int32)
    out[s] = num + 1
    out[e] -= num.astype(np.int32) + 1
    lab = np.cumsum(out[:-1]).reshape(h, W)[:, :w]
    return lab.astype(np.int32), len(_u)


def blur(a: np.ndarray, cells: int, passes: int = 2) -> np.ndarray:
    """Moving means over 2·cells + 1 points both ways, edges held."""
    out = np.asarray(a, np.float32)
    if cells <= 0:
        return out
    for _ in range(passes):
        for ax in (0, 1):
            p = np.moveaxis(out, ax, 0)
            p = np.concatenate([np.repeat(p[:1], cells + 1, 0), p, np.repeat(p[-1:], cells, 0)])
            c = np.cumsum(p, 0, dtype=np.float64)
            out = np.moveaxis((c[2 * cells + 1:] - c[:-2 * cells - 1]) / (2 * cells + 1), 0, ax).astype(np.float32)
    return out


def grow(mask: np.ndarray, cells: int = 1) -> np.ndarray:
    out = mask.copy()
    for _ in range(cells):
        p = out.copy()
        p[1:] |= out[:-1]
        p[:-1] |= out[1:]
        p[:, 1:] |= out[:, :-1]
        p[:, :-1] |= out[:, 1:]
        out = p
    return out


# -------------------------------------------------------------------------------------------------------------- lines

def length(p) -> float:
    d = np.diff(p, axis=0)
    return float(np.sqrt((d * d).sum(1)).sum())


def simplify(p: np.ndarray, tol: float, keep=()) -> np.ndarray:
    """Which points of a line to keep so that it stays within ``tol`` (Douglas-Peucker): a sorted array of indices, the
    ends and ``keep`` always in it."""
    n = len(p)
    on = np.zeros(n, bool)
    on[[0, n - 1]] = True
    on[list(keep)] = True
    fixed = np.nonzero(on)[0]
    todo = list(zip(fixed[:-1], fixed[1:]))
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        q = p[a + 1:b]
        d = p[b] - p[a]
        L2 = float(d @ d)
        v = q - p[a]
        t = np.clip((v @ d) / L2, 0.0, 1.0) if L2 > 0 else np.zeros(len(q))
        r = v - t[:, None] * d
        e = (r * r).sum(1)
        k = int(e.argmax())
        if e[k] > tol * tol:
            k += a + 1
            on[k] = True
            todo += [(a, k), (k, b)]
    return np.nonzero(on)[0]


def clip_line(p: np.ndarray, rect) -> list:
    """The parts of a line inside a rectangle: [(points, first index, last index)] – an index is the line's own point
    there, or -1 for an end made on the rectangle's edge; in between the parts keep the line's own points."""
    x0, y0, x1, y1 = rect
    inside = (p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1)
    if inside.all():
        return [(p, list(range(len(p))))]
    out, cur, ids = [], [], []

    def close():
        nonlocal cur, ids
        if len(cur) >= 2:
            out.append((np.array(cur), ids))
        cur, ids = [], []

    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        d = b - a
        t0, t1 = 0.0, 1.0
        for k, lo, hi in ((0, x0, x1), (1, y0, y1)):
            if d[k] == 0:
                if a[k] < lo or a[k] > hi:
                    t0, t1 = 1.0, 0.0
                continue
            u, v = (lo - a[k]) / d[k], (hi - a[k]) / d[k]
            t0, t1 = max(t0, min(u, v)), min(t1, max(u, v))
        if t1 <= t0:
            close()
            continue
        if not cur:
            cur, ids = [a if t0 == 0.0 else a + t0 * d], [i if t0 == 0.0 else -1]
        elif t0 > 0.0:
            close()
            cur, ids = [a + t0 * d], [-1]
        cur.append(b if t1 == 1.0 else a + t1 * d)
        ids.append(i + 1 if t1 == 1.0 else -1)
        if t1 < 1.0:
            close()
    close()
    return [(q, k) for q, k in out if length(q) > 1e-6]


def round_corners(p: np.ndarray, radius: float, most_off: float = 1.5, least: float = 0.0) -> np.ndarray:
    """A line whose corners are bends of about ``radius`` m: each corner's point gives way to points on an arc between
    its two legs (never further than ``most_off`` m from the corner, unless ``least`` – the tightest bend that still
    works – asks for more), so a smooth curve through the points neither swings out nor folds."""
    if len(p) < 3:
        return p
    d = np.diff(p, axis=0)
    L = np.sqrt((d * d).sum(1))
    u = d / L[:, None]
    out = [p[0]]
    for i in range(1, len(p) - 1):
        c = float(np.clip(u[i - 1] @ u[i], -1.0, 1.0))
        if c > 0.985:                                    # under 10 degrees: the curve takes it
            out.append(p[i])
            continue
        half = math.sqrt(max((1.0 + c) / 2.0, 1e-6))      # cos of half the turn
        tan = math.sqrt(max(1.0 - half * half, 0.0)) / half
        off = 1.0 / half - 1.0                            # an arc of radius r leaves the corner by r x this
        r = max(min(radius, most_off / max(off, 1e-6)), least)
        room = 0.48 * min(L[i - 1], L[i])
        if i == 1:
            room = min(0.9 * L[0], 0.48 * L[1]) if len(p) > 3 else 0.9 * min(L[0], L[1])
        elif i == len(p) - 2:
            room = min(0.48 * L[i - 1], 0.9 * L[i])
        t = min(r * tan, room)
        a, b = p[i] - u[i - 1] * t, p[i] + u[i] * t
        n = 1 if c > 0.7 else 2 if c > 0.17 else 3
        r = t / max(tan, 1e-9)
        m = (a + b) / 2 - p[i]
        ml = math.sqrt(float(m @ m))
        out.append(a)
        if ml > 1e-9:
            centre = p[i] + m / ml * (r / half)
            va, vb = a - centre, b - centre
            for k in range(1, n + 1):
                v = va + (vb - va) * (k / (n + 1))
                out.append(centre + v * (r / max(math.sqrt(float(v @ v)), 1e-9)))
        out.append(b)
    out.append(p[-1])
    q = np.array(out)
    step = np.diff(q, axis=0)
    keep = np.r_[True, (step * step).sum(1) > 0.01]
    keep[-1] = True
    q = q[keep]
    if len(q) > 2 and float(((q[-1] - q[-2]) ** 2).sum()) <= 0.01:
        q = np.delete(q, -2, 0)
    return q


def crossings(A0, A1, B0, B1) -> tuple:
    """Where straight pieces A0-A1 (n) cross pieces B0-B1 (m): (index in A, index in B, share along A, share along B);
    a touch at an end counts."""
    r, s = A1 - A0, B1 - B0
    w = B0[None] - A0[:, None]
    den = r[:, None, 0] * s[None, :, 1] - r[:, None, 1] * s[None, :, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (w[..., 0] * s[None, :, 1] - w[..., 1] * s[None, :, 0]) / den
        u = (w[..., 0] * r[:, None, 1] - w[..., 1] * r[:, None, 0]) / den
    i, j = np.nonzero((np.abs(den) > 1e-12) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1))
    return i, j, t[i, j], u[i, j]


def close_pairs(lo, hi, cell: float) -> np.ndarray:
    """Pairs (i < j) of boxes that meet, found by a grid of ``cell`` metres."""
    n = len(lo)
    if n < 2:
        return np.zeros((0, 2), np.int64)
    a = np.floor(lo / cell).astype(np.int64)
    b = np.floor(hi / cell).astype(np.int64)
    bins: dict = {}
    for i in range(n):
        for x in range(a[i, 0], b[i, 0] + 1):
            for y in range(a[i, 1], b[i, 1] + 1):
                bins.setdefault((x, y), []).append(i)
    pairs = set()
    for mine in bins.values():
        if len(mine) < 2:
            continue
        m = np.array(mine)
        L, H = lo[m], hi[m]
        ok = (L[:, None] <= H[None]).all(2) & (L[None] <= H[:, None]).all(2)
        i, j = np.nonzero(np.triu(ok, 1))
        pairs.update(zip(m[i].tolist(), m[j].tolist()))
    return np.array(sorted(pairs), np.int64).reshape(-1, 2)


def border_place(rect, p) -> float:
    """How far round the rectangle (from its lower left corner, counter-clockwise) a point on its edge lies."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    d = [abs(p[1] - y0), abs(p[0] - x1), abs(p[1] - y1), abs(p[0] - x0)]
    k = d.index(min(d))
    return (p[0] - x0, w + p[1] - y0, w + h + x1 - p[0], 2 * w + h + y1 - p[1])[k]


def close_on_border(pieces: list, rect) -> list:
    """Outlines from pieces that run from edge to edge of the rectangle (an area whose far side the map file does not
    hold): along the edge, inside and outside take turns; of the two ways to read it the smaller area is taken."""
    x0, y0, x1, y1 = rect
    ends = []
    for i, p in enumerate(pieces):
        ends += [(border_place(rect, p[0]), i, 0), (border_place(rect, p[-1]), i, 1)]
    ends.sort()
    n = len(ends)
    if n < 2:
        return []
    where = {(i, e): k for k, (_s, i, e) in enumerate(ends)}
    total = 2 * (x1 - x0 + y1 - y0)
    corners = [(0.0, (x0, y0)), (x1 - x0, (x1, y0)), (x1 - x0 + y1 - y0, (x1, y1)), (2 * (x1 - x0) + y1 - y0, (x0, y1))]

    def along(a, b):                                       # the corners passed from place a forwards to place b
        return [c for _s, c in sorted(((s - a) % total, c) for s, c in corners) if 0 < _s < (b - a) % total]

    best = None
    for first in (0, 1):
        partner = {}
        for k in range(first, n + first, 2):
            a, b = k % n, (k + 1) % n
            partner[a], partner[b] = (b, True), (a, False)
        seen, rings = set(), []
        for start in range(n):
            if start in seen:
                continue
            ring, k = [], start
            while k not in seen:
                seen.add(k)
                _s, i, e = ends[k]
                ring += list(map(tuple, pieces[i] if e == 0 else pieces[i][::-1]))
                k = where[(i, 1 - e)]
                seen.add(k)
                m, forward = partner[k]
                c = along(ends[k][0], ends[m][0]) if forward else along(ends[m][0], ends[k][0])[::-1]
                ring += c
                k = m
            if len(ring) >= 3:
                rings.append(np.array(ring, float))
        size = sum(abs(area(r)) for r in rings)
        if best is None or size < best[0]:
            best = (size, rings)
    return best[1]


# ------------------------------------------------------------------------------------------------------ building plans

def area(ring) -> float:
    x, y = ring[:, 0], ring[:, 1]
    x2, y2 = np.concatenate((x[1:], x[:1])), np.concatenate((y[1:], y[:1]))    # (np.roll, 5x as fast: 11,000 houses' rings)
    return 0.5 * float((x * y2 - x2 * y).sum())


def inside(ring, x, y):
    """Even-odd, for arrays x, y."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(ring, np.roll(ring, -1, 0)):
        if ay != by:
            out ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    return out


def is_simple(ring) -> bool:
    """No side crosses or touches another one (neighbours meet in their corner only)."""
    n = len(ring)
    if n < 3:
        return False
    B = np.roll(ring, -1, 0)
    i, j, t, u = crossings(ring, B, ring, B)
    far = (i != j) & ((i + 1) % n != j) & ((j + 1) % n != i)
    if far.any():
        return False
    d = B - ring
    L = np.sqrt((d * d).sum(1))
    if (L < 1e-9).any():
        return False
    e = d / L[:, None]
    back = (e * np.roll(e, -1, 0)).sum(1)                 # a side that runs straight back on the one before
    return bool((back > -0.9998).all())


def tidy(ring, tol: float) -> np.ndarray:
    """A ring without repeated points and points that lie (within ``tol``) on a straight side; counter-clockwise."""
    r = np.asarray(ring, float)
    r = r[((r - np.roll(r, 1, 0)) ** 2).sum(1) > 1e-6]
    if len(r) < 3:
        return r
    c = r.mean(0)
    a = int(((r - c) ** 2).sum(1).argmax())               # two far points that are corners for sure
    r = np.roll(r, -a, 0)
    b = int(((r - r[0]) ** 2).sum(1).argmax())
    line = np.vstack([r, r[:1]])
    r = line[simplify(line, tol, keep=(b,))][:-1]
    return r if area(r) >= 0 else r[::-1]


def axis_of(ring) -> tuple:
    """(cos, sin) of the direction most of the outline runs along, a quarter turn counting as the same."""
    d = np.roll(ring, -1, 0) - ring
    L2 = (d * d).sum(1)
    L2 = np.where(L2 > 0, L2, 1.0)
    c, s = d[:, 0], d[:, 1]
    c2, s2 = (c * c - s * s) / L2, 2 * c * s / L2          # double, then four times the angle, by products only
    c4, s4 = c2 * c2 - s2 * s2, 2 * c2 * s2
    w = np.sqrt(L2)
    C, S = float((c4 * w).sum()), float((s4 * w).sum())
    n = math.sqrt(C * C + S * S)
    if n < 1e-9:
        return 1.0, 0.0
    for _ in range(2):                                      # halve the angle twice
        C, S = C / n, S / n
        C, S = math.sqrt(max((1 + C) / 2, 0.0)), math.copysign(math.sqrt(max((1 - C) / 2, 0.0)), S)
        n = math.sqrt(C * C + S * S)
    return C / n, S / n


def box_of(ring) -> tuple:
    """The rectangle round an outline along its own direction: (cos, sin, u0, v0, u1, v1), u along (cos, sin)."""
    c, s = axis_of(ring)
    u, v = ring[:, 0] * c + ring[:, 1] * s, -ring[:, 0] * s + ring[:, 1] * c
    return c, s, float(u.min()), float(v.min()), float(u.max()), float(v.max())


def turn_back(uv, c: float, s: float) -> np.ndarray:
    uv = np.asarray(uv, float).reshape(-1, 2)
    return np.column_stack([uv[:, 0] * c - uv[:, 1] * s, uv[:, 0] * s + uv[:, 1] * c])


SMALL_STEP = 0.6            # m: a jog in a wall smaller than this is drawing noise
SQUARE_SHARE = 0.75         # so much of an outline must run square for it to be made square


def square(ring) -> tuple:
    """(clean outline, how): "square" = every corner made a right angle, "as drawn" = a building that is not square (a
    round or slanting one), only tidied; None when nothing usable is left. Counter-clockwise."""
    r = tidy(ring, 0.25)
    if len(r) < 3 or abs(area(r)) < 1e-6:
        return None, ""
    c, s = axis_of(r)
    uv = np.column_stack([r[:, 0] * c + r[:, 1] * s, -r[:, 0] * s + r[:, 1] * c])
    d = np.roll(uv, -1, 0) - uv
    ad = np.abs(d)
    L = np.sqrt((d * d).sum(1))
    flat, up = ad[:, 1] <= 0.27 * ad[:, 0], ad[:, 0] <= 0.27 * ad[:, 1]       # within 15 degrees
    if float(L[flat | up].sum()) >= SQUARE_SHARE * float(L.sum()):
        q = _squared(uv, flat, up, L)
        if q is not None:
            q = turn_back(q, c, s)
            a, b = area(r), area(q)
            if b > 0 and abs(b - a) <= max(0.12 * a, 2.0) and is_simple(q) and _far(r, q) <= 1.6:
                return q, "square"
    r = tidy(ring, 0.4)
    return (r, "as drawn") if len(r) >= 3 and is_simple(r) else (None, "")


def _far(r, q) -> float:
    """How far the outline ``r``'s corners lie from ``q``'s sides at most."""
    B = np.roll(q, -1, 0)
    d = B - q
    L2 = np.maximum((d * d).sum(1), 1e-12)
    v = r[:, None] - q[None]
    t = np.clip((v * d[None]).sum(2) / L2[None], 0.0, 1.0)
    e = v - t[..., None] * d[None]
    return math.sqrt(float((e * e).sum(2).min(1).max()))


def _squared(uv, flat, up, L):
    """The outline (turned so that it runs along u and v) with every side made level or upright: sides that follow each
    other in one direction become one, or get a step between them; jogs under ``SMALL_STEP`` go."""
    n = len(uv)
    runs = []                                              # [level?, sum of place x length, length, its last corner]
    for i in range(n):
        a, b = uv[i], uv[(i + 1) % n]
        f = bool(flat[i]) if flat[i] or up[i] else bool(abs(b[0] - a[0]) >= abs(b[1] - a[1]))
        runs.append([f, float((a[1] + b[1]) / 2 if f else (a[0] + b[0]) / 2) * L[i], float(L[i]), b])
    for _ in range(6 * n):
        k = len(runs)
        if k < 4:
            return None
        i = next((i for i in range(k) if runs[i][0] == runs[(i + 1) % k][0]), None)
        if i is None:                                      # level and upright take turns: is there a jog to take out?
            pos = [r[1] / r[2] for r in runs]
            size = [abs(pos[(i + 1) % k] - pos[i - 1]) for i in range(k)]
            i = min(range(k), key=lambda i: size[i])
            if size[i] >= SMALL_STEP or k == 4:
                break
            del runs[i]
            continue
        a, b = runs[i], runs[(i + 1) % k]
        if abs(a[1] / a[2] - b[1] / b[2]) < SMALL_STEP or min(a[2], b[2]) < SMALL_STEP:
            runs[i] = [a[0], a[1] + b[1], a[2] + b[2], b[3]]
            del runs[(i + 1) % k]
        else:
            w = 0.01
            runs.insert(i + 1, [not a[0], float(a[3][0] if a[0] else a[3][1]) * w, w, a[3]])
    k = len(runs)
    if k < 4 or k % 2 or any(runs[i][0] == runs[(i + 1) % k][0] for i in range(k)):
        return None
    pos = [r[1] / r[2] for r in runs]
    out = np.array([(pos[(i + 1) % k], pos[i]) if runs[i][0] else (pos[i], pos[(i + 1) % k]) for i in range(k)])
    return out if area(out) > 0 else None


def inset(ring, by: float) -> np.ndarray | None:
    """The outline moved in by ``by`` m on every side (its walls' centre lines); None when nothing is left."""
    r = np.asarray(ring, float)
    d = np.roll(r, -1, 0) - r
    L = np.sqrt((d * d).sum(1))
    if (L < 1e-6).any():
        return None
    e = d / L[:, None]
    nrm = np.column_stack([-e[:, 1], e[:, 0]])             # inwards for a counter-clockwise outline
    e0, n0 = np.roll(e, 1, 0), np.roll(nrm, 1, 0)
    den = e0[:, 0] * e[:, 1] - e0[:, 1] * e[:, 0]
    out = np.empty_like(r)
    for i in range(len(r)):
        if abs(den[i]) < 0.05:
            out[i] = r[i] + (nrm[i] + n0[i]) * by / 2
            continue
        p, q = r[i] + n0[i] * by, r[i] + nrm[i] * by
        t = ((q[0] - p[0]) * e[i, 1] - (q[1] - p[1]) * e[i, 0]) / den[i]
        out[i] = p + e0[i] * t
    d2 = np.roll(out, -1, 0) - out
    if ((d2 * d).sum(1) <= 0).any() or area(out) <= 0 or not is_simple(out):
        return None
    return out


def apart(p, q, gap: float = 0.0) -> bool:
    """Do two outlines stand clear of each other (no side crosses, neither lies in the other, no corner nearer than
    ``gap`` to the other's sides)?"""
    i, _j, _t, _u = crossings(p, np.roll(p, -1, 0), q, np.roll(q, -1, 0))
    if len(i):
        return False
    if inside(p, q[:1, 0], q[:1, 1])[0] or inside(q, p[:1, 0], p[:1, 1])[0]:
        return False
    return gap <= 0 or not (_near_corner(p, q, gap) or _near_corner(q, p, gap))


def _near_corner(r, q, gap: float) -> bool:
    d = np.roll(q, -1, 0) - q
    L2 = np.maximum((d * d).sum(1), 1e-12)
    v = r[:, None] - q[None]
    e = v - np.clip((v * d[None]).sum(2) / L2[None], 0.0, 1.0)[..., None] * d[None]
    return float((e * e).sum(2).min()) < gap * gap
