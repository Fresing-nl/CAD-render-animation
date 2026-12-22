"""Standing on the ground (task 0797): where a machine, a sub-assembly or a prop comes to rest on what is under it. No
Blender; metres, NumPy.

* ``underside`` reads a thing's triangles once and keeps what can touch the ground: the lowest points of its underside
  (``pts`` – feet, wheels, tracks, the corners of a flat base –, a finer set ``fine`` for the last look, and the
  triangles themselves for a closer look round a contact). All in **body coordinates**: the world's axes with the thing
  standing upright, z = 0 at its lowest point.
* ``settle`` puts it down at a place (x, y, turn) on a ``ground`` = a function (points (n, 2)) -> heights (n,):
  **upright** – straight down until the first point touches (the highest contact decides), or **follow** – it leans
  until at least three points touch round its middle. The heading stays exactly what it was: the forward direction seen
  from above does not turn when it leans.
* Leaning is a small linear programme: the lowest plane over the contacts at the middle of the feet (``facet``),
  repeated because the points shift a little when the thing leans. With ``fine`` on (the release), points that would
  sink in are added and it is solved again, so what is not among the few drag points cannot sink in unseen.
* ``stance`` – does a thing follow the ground by itself? Things on wheels or tracks do, all others stay upright.

Nothing here knows what the ground is made of: ``blender/ground_drag.py`` gives the heights.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

UPRIGHT, FOLLOW = "UPRIGHT", "FOLLOW"
LEAN_SAY = 15.0            # degrees: a lean above this is said in words
LEAN_MAX = 45.0            # degrees: steeper than this it is not put down leaning (it would fall over)
FLAT = 0.002               # m: gaps this small under it = the ground is flat there, it stays exactly level
DRAG_POINTS = 80           # contacts looked at while the mouse moves
FINE = 96                  # cells of the fine underside along its longer side
BLOCK = 6                  # fine cells per drag cell
ROUNDS = 10                 # looks at the release: each takes in what still sticks in
SINK = 1e-4                # m: a point deeper than this is put right at the release
THIN = 0.04                # the feet's shape narrower than this share of its length = it stands on one line


# ---------------------------------------------------------------------------------------------- the underside

def lower(tris, x0: float, y0: float, step: float, nx: int, ny: int) -> np.ndarray:
    """The lowest height of the triangles (k, 3, 3) at the grid points (x0 + i step, y0 + j step): (nx, ny), inf where
    nothing is above the point. Upright triangles (no area seen from below) are left out."""
    out = np.full(nx * ny, np.inf)
    t = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
    if len(t):
        lo, hi = t[:, :, :2].min(axis=1), t[:, :, :2].max(axis=1)
        i0 = np.clip(np.ceil((lo[:, 0] - x0) / step - 1e-9), 0, nx).astype(np.int64)
        i1 = np.clip(np.floor((hi[:, 0] - x0) / step + 1e-9), -1, nx - 1).astype(np.int64)
        j0 = np.clip(np.ceil((lo[:, 1] - y0) / step - 1e-9), 0, ny).astype(np.int64)
        j1 = np.clip(np.floor((hi[:, 1] - y0) / step + 1e-9), -1, ny - 1).astype(np.int64)
        w, h = np.maximum(i1 - i0 + 1, 0), np.maximum(j1 - j0 + 1, 0)
        n = w * h
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        keep = np.nonzero((n > 0) & (np.abs(det) > 1e-14))[0]
        at = 0
        while at < len(keep):                                   # in portions of at most ~2 million grid points
            cum = np.cumsum(n[keep[at:]])
            upto = at + max(1, int(np.searchsorted(cum, 2_000_000, side="right")))
            k = keep[at:upto]
            at = upto
            rep = np.repeat(np.arange(len(k)), n[k])
            first = np.concatenate(([0], np.cumsum(n[k])[:-1]))
            m = np.arange(len(rep)) - first[rep]
            kk = k[rep]
            i, j = i0[kk] + m // h[kk], j0[kk] + m % h[kk]
            z, inside = _at(a[kk], b[kk], c[kk], det[kk], x0 + i * step, y0 + j * step)
            np.minimum.at(out, (i * ny + j)[inside], z[inside])
    return out.reshape(nx, ny)


def _at(a, b, c, det, x, y):
    """(height, inside?) of the points x, y in their triangles a, b, c (row by row)."""
    px, py = x - a[:, 0], y - a[:, 1]
    u = (px * (c[:, 1] - a[:, 1]) - py * (c[:, 0] - a[:, 0])) / det
    v = (py * (b[:, 0] - a[:, 0]) - px * (b[:, 1] - a[:, 1])) / det
    e = 1e-9
    return a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]), (u >= -e) & (v >= -e) & (u + v <= 1.0 + e)


def lower_at(tris, xy) -> np.ndarray:
    """The lowest height of the triangles at a few points (n, 2): inf where nothing is above the point."""
    t = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
    xy = np.asarray(xy, dtype=np.float64).reshape(-1, 2)
    out = np.full(len(xy), np.inf)
    if not len(t):
        return out
    lo, hi = t[:, :, :2].min(axis=1), t[:, :, :2].max(axis=1)
    for i, (x, y) in enumerate(xy):
        k = np.nonzero((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= y) & (hi[:, 1] >= y))[0]
        if not len(k):
            continue
        a, b, c = t[k, 0], t[k, 1], t[k, 2]
        det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        ok = np.abs(det) > 1e-14
        if ok.any():
            z, inside = _at(a[ok], b[ok], c[ok], det[ok], np.full(ok.sum(), x), np.full(ok.sum(), y))
            if inside.any():
                out[i] = z[inside].min()
    return out


def hull(xy) -> np.ndarray:
    """The convex hull (h, 2) of points, anticlockwise."""
    p = np.asarray(xy, dtype=np.float64).reshape(-1, 2)
    if len(p) > 4000:                                             # squares that lie well inside go first, points and all
        lo, side = p.min(axis=0), np.ptp(p, axis=0).max() / 128 or 1.0
        c = ((p - lo) * (1.0 / side)).astype(np.int32)
        n = c.max(axis=0) + 1
        key = c[:, 0] * n[1] + c[:, 1]
        full = np.zeros(int(n[0] * n[1]), dtype=bool)
        full[key] = True
        u = np.nonzero(full)[0]
        mid = np.column_stack([u // n[1], u % n[1]]).astype(np.float64)
        q = _hull(mid)                                            # (round the squares' corners: every point is within 1)
        if len(q) >= 3:
            e = np.roll(q, -1, axis=0) - q
            d = np.stack([-e[:, 1], e[:, 0]]) / np.linalg.norm(e, axis=1)          # inwards
            full[u] = ((mid @ d) - (q * d.T).sum(axis=1)).min(axis=1) <= 3.0
            p = p[full[key]]
    return _hull(p)


def _hull(p) -> np.ndarray:
    p = np.unique(np.round(p, 9), axis=0)
    if len(p) < 3:
        return p

    def half(seq):
        out: list = []
        for q in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 0.0:
                out.pop()
            out.append(q)
        return out
    rows = [tuple(q) for q in p.tolist()]
    a, b = half(rows), half(rows[::-1])
    return np.array(a[:-1] + b[:-1])


def _centroid(h) -> tuple:
    """(x, y, area) of a convex outline (the mean of its points when it has no area)."""
    if len(h) < 3:
        m = h.mean(axis=0)
        return float(m[0]), float(m[1]), 0.0
    o = h.mean(axis=0)
    p = h - o
    q = np.roll(p, -1, axis=0)
    cr = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
    A = cr.sum() / 2.0
    if A < 1e-12:
        return float(o[0]), float(o[1]), 0.0
    c = ((p + q) * cr[:, None]).sum(axis=0) / (6.0 * A)
    return float(o[0] + c[0]), float(o[1] + c[1]), float(A)


def _width(h) -> tuple:
    """(narrowest width, length) of a convex outline."""
    if len(h) < 3:
        return 0.0, float(np.linalg.norm(h.max(axis=0) - h.min(axis=0))) if len(h) else 0.0
    e = np.roll(h, -1, axis=0) - h
    L = np.linalg.norm(e, axis=1)
    e = e[L > 1e-9] / L[L > 1e-9][:, None]
    d = h @ np.stack([-e[:, 1], e[:, 0]])                        # every point along every side's normal
    w = float((d.max(axis=0) - d.min(axis=0)).min())
    far = float(np.linalg.norm(h[:, None] - h[None], axis=2).max())
    return w, far


@dataclass
class Underside:
    pts: np.ndarray                      # (n, 3) what can touch, few enough for a mouse step
    fine: np.ndarray                     # (m, 3) the same, closer together (the release)
    tris: np.ndarray                     # (k, 3, 3) the triangles of the underside
    grid: np.ndarray                     # the fine grid's heights (inf: nothing) …
    x0: float                            # … its first point
    y0: float
    step: float                          # … and how far apart
    feet: np.ndarray                     # bool per ``pts``: the lowest ones, what it stands on
    centre: tuple                        # (x, y) the middle of the feet
    outline: np.ndarray                  # (h, 2) round everything it is seen from above
    foot_tol: float
    thin: bool                           # it stands on one line or one point: it cannot be leant onto three points
    lo: np.ndarray = field(default_factory=lambda: np.zeros(3))
    hi: np.ndarray = field(default_factory=lambda: np.zeros(3))
    owner: np.ndarray | None = None      # per ``pts``: which part it belongs to
    _low: np.ndarray | None = None       # per cell of the fine grid: the lowest point in it or beside it

    def about(self, xy) -> np.ndarray:
        """Roughly how low the underside is at body points (n, 2) – never higher than it is, inf where there is none."""
        if self._low is None:
            c = np.floor((self.fine[:, :2] - [self.x0, self.y0]) / self.step + 1e-9).astype(np.int64)
            n = c.max(axis=0) + 1
            g = np.full((n[0] + 4, n[1] + 4), np.inf)
            np.minimum.at(g, (c[:, 0] + 2, c[:, 1] + 2), self.fine[:, 2])
            for ax in (0, 1):
                g = np.minimum(np.minimum(np.roll(g, 1, ax), np.roll(g, -1, ax)), g)
            self._low = g
        g = self._low
        c = np.floor((np.asarray(xy) - [self.x0, self.y0]) / self.step + 1e-9)
        c = np.clip(c + 2, 0, np.array(g.shape) - 1).astype(np.int64)
        return g[c[:, 0], c[:, 1]]

    @property
    def size(self) -> float:
        return float(np.linalg.norm((self.hi - self.lo)[:2]))


def band_of(lo, hi) -> float:
    """How far above its lowest point a thing's underside can still meet the ground (m)."""
    L = float(np.linalg.norm((np.asarray(hi) - np.asarray(lo))[:2]))
    return float(np.clip(0.35 * L, 0.3, 4.0))


def underside(tris, owner=None, points=DRAG_POINTS, box=None) -> Underside:
    """Read a thing's underside from its triangles (k, 3, 3) in body coordinates (z up; any origin – kept).
    ``owner`` = a number per triangle (which part). ``box`` = (lo, hi) of the whole thing when ``tris`` is only its
    lower part. Raises ``ValueError`` when there is nothing."""
    t = np.asarray(tris, dtype=np.float64).reshape(-1, 3, 3)
    t = t[np.isfinite(t).all(axis=(1, 2))] if not np.isfinite(t).all() else t
    if not len(t):
        raise ValueError("nothing to stand on")
    own = np.zeros(len(t), dtype=np.int64) if owner is None else np.asarray(owner, dtype=np.int64)
    if len(own) != len(t):
        own = np.zeros(len(t), dtype=np.int64)
    flat = t.reshape(-1, 3)
    lo, hi = flat.min(axis=0), flat.max(axis=0)
    if box is not None:
        lo, hi = np.minimum(lo, box[0]), np.maximum(hi, box[1])
    zlo = lo[2]
    near = t[:, :, 2].min(axis=1) <= zlo + band_of(lo, hi)
    t, own = t[near], own[near]
    flat = t.reshape(-1, 3)
    a, b = flat[:, :2].min(axis=0), flat[:, :2].max(axis=0)
    side = float(max(b - a))
    step = max(side / FINE, 1e-4)
    nx, ny = (int(math.floor((b[i] - a[i]) / step + 1e-6)) + 1 for i in (0, 1))
    x0, y0 = float(a[0]), float(a[1])
    grid = lower(t, x0, y0, step, nx, ny)
    grid[grid > zlo + band_of(lo, hi)] = np.inf
    ii, jj = np.nonzero(np.isfinite(grid))
    nodes = np.column_stack([x0 + ii * step, y0 + jj * step, grid[ii, jj]])
    # the lowest corner of every fine cell too: a foot smaller than a cell, the exact corners of a plate
    v = flat[flat[:, 2] <= zlo + band_of(lo, hi)]
    vo = np.repeat(own, 3)[flat[:, 2] <= zlo + band_of(lo, hi)]
    ci = np.minimum(np.floor((v[:, 0] - x0) / step), nx).astype(np.int64)
    cj = np.minimum(np.floor((v[:, 1] - y0) / step), ny).astype(np.int64)
    cell = ci * (ny + 1) + cj
    mid = (a + b) / 2.0
    far = np.linalg.norm(v[:, :2] - mid, axis=1)
    order = np.lexsort((-far, np.round(v[:, 2], 5), cell))
    first = order[np.concatenate(([True], np.diff(cell[order]) != 0))]
    # a corner well above the grid round it is not underside (it lies inside the thing): left out
    lowest = np.full((nx + 2, ny + 2), np.inf)
    lowest[:nx, :ny] = grid
    fi, fj = ci[first], cj[first]
    around = np.minimum.reduce([lowest[fi, fj], lowest[fi + 1, fj], lowest[fi, fj + 1], lowest[fi + 1, fj + 1]])
    first = first[v[first, 2] <= around + step]
    corners, co = v[first], vo[first]
    allp = np.concatenate([corners, nodes])
    ao = np.concatenate([co, np.full(len(nodes), -1, dtype=np.int64)])
    # the drag's points: the lowest of every block, on a tie the one furthest out (the plate's corners)
    big = step * BLOCK
    key = (np.floor((allp[:, 0] - x0) / big + 1e-9).astype(np.int64) * 100_003
           + np.floor((allp[:, 1] - y0) / big + 1e-9).astype(np.int64))
    far = np.linalg.norm(allp[:, :2] - mid, axis=1)
    order = np.lexsort((ao < 0, -np.round(far, 6), np.round(allp[:, 2], 4), key))
    pick = order[np.concatenate(([True], np.diff(key[order]) != 0))]
    L = float(np.linalg.norm(b - a))
    tol = float(np.clip(0.002 * L, 0.002, 0.02))
    pick = _few(allp, pick, zlo, tol, points)
    pts, po = allp[pick], ao[pick]
    feet = pts[:, 2] <= zlo + tol
    low = allp[allp[:, 2] <= zlo + tol]
    fh = hull(low[:, :2])
    cx, cy, area = _centroid(fh)
    w, length = _width(fh)
    return Underside(pts=pts, fine=allp, tris=t, grid=grid, x0=x0, y0=y0, step=step, feet=feet, centre=(cx, cy),
                     outline=hull(flat[:, :2]), foot_tol=tol, thin=w < max(THIN * length, 0.01), lo=lo, hi=hi, owner=po)


def _few(p, pick, zlo, tol, limit) -> np.ndarray:
    """At most ``limit`` of the points ``pick``: the outline of the feet and of all of them first, then an even share
    of the feet, then of the rest."""
    if len(pick) <= limit:
        return pick
    q = p[pick]
    feet = q[:, 2] <= zlo + tol
    keep = np.zeros(len(pick), dtype=bool)
    for sel in (np.nonzero(feet)[0], np.arange(len(pick))):
        h = hull(q[sel, :2])
        if len(h) > limit // 3:
            h = h[np.linspace(0, len(h) - 1, limit // 3).astype(int)]
        d = np.linalg.norm(q[sel, None, :2] - h[None], axis=2)
        keep[sel[d.argmin(axis=0)]] = True
    for sel, share in ((np.nonzero(feet & ~keep)[0], 0.6), (None, 1.0)):
        if sel is None:
            sel = np.nonzero(~keep)[0]
            sel = sel[np.argsort(q[sel, 2], kind="stable")][:4 * limit]        # the lower ones
        n = int((limit - keep.sum()) * share)
        if n > 0 and len(sel):
            keep[sel[np.unique(np.linspace(0, len(sel) - 1, min(n, len(sel))).astype(int))]] = True
    return pick[keep]


# ------------------------------------------------------------------------------------------------- the plane

def facet(x, y, h, cx: float = 0.0, cy: float = 0.0) -> tuple:
    """The lowest plane over the points (x, y, h) at (cx, cy): (a, b, c, touching) with height a + b (x - cx) + c (y -
    cy), and the three points it rests on – ``touching`` is None when (cx, cy) is not inside the points (nothing holds
    it there). A dual simplex on three points: each round takes in the point most above the plane."""
    x, y, h = (np.asarray(v, dtype=np.float64) for v in (x, y, h))
    n = len(x)
    if n < 3:
        return (float(h.max()) if n else 0.0), 0.0, 0.0, None
    x, y = x - cx, y - cy
    R = max(float(np.hypot(x, y).max()), 1e-6)
    base = float(h.min()) - 1.0e3 * max(R, float(h.max() - h.min()), 1e-3)
    ang = np.radians([90.0, 210.0, 330.0])                      # three far, deep helpers: the first plane
    X = np.concatenate([x, 50.0 * R * np.cos(ang)])
    Y = np.concatenate([y, 50.0 * R * np.sin(ang)])
    H = np.concatenate([h, np.full(3, base)])
    tri = [n, n + 1, n + 2]
    tol = 1e-9 * max(1.0, abs(float(h.max())), R)

    def plane(t):
        M = np.array([[1.0, X[i], Y[i]] for i in t])
        return np.linalg.solve(M, H[t])
    p = plane(tri)
    for _ in range(200):
        over = h - (p[0] + p[1] * x + p[2] * y)
        k = int(over.argmax())
        if over[k] <= tol or k in tri:
            break
        # the middle's shares in the triangle and the new point's: the corner whose share runs out first leaves
        M = np.array([[1.0, 1.0, 1.0], X[tri], Y[tri]])
        try:
            mine = np.linalg.solve(M, [1.0, 0.0, 0.0])
            new = np.linalg.solve(M, [1.0, X[k], Y[k]])
        except np.linalg.LinAlgError:
            break
        ratio = [(mine[i] / new[i], i) for i in range(3) if new[i] > 1e-12]
        if not ratio:
            break
        trial = list(tri)
        trial[min(ratio)[1]] = k
        try:
            q = plane(trial)
        except np.linalg.LinAlgError:
            break
        if not np.isfinite(q).all():
            break
        tri, p = trial, q
    held = all(i < n for i in tri)
    return float(p[0]), float(p[1]), float(p[2]), (tuple(tri) if held else None)


def tilt(b: float, c: float, forward=(1.0, 0.0)) -> np.ndarray:
    """The 3x3 turn that lays an upright thing on a plane rising b along x and c along y, its forward direction seen
    from above unchanged."""
    n = np.array([-b, -c, 1.0])
    n /= np.linalg.norm(n)
    fx, fy = forward
    L = math.hypot(fx, fy) or 1.0
    fx, fy = fx / L, fy / L
    f = np.array([fx, fy, b * fx + c * fy])
    f /= np.linalg.norm(f)
    s = np.cross(n, f)
    up = np.array([[fx, -fy, 0.0], [fy, fx, 0.0], [0.0, 0.0, 1.0]])        # forward, side, up of the upright thing
    return np.column_stack([f, s, n]) @ up.T


def turn_z(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


@dataclass
class Stand:
    matrix: np.ndarray                   # 4x4: body coordinates -> world
    mode: str                            # what was asked …
    leans: float = 0.0                   # … and how much it leans (degrees)
    gap: float = 0.0                     # m: the largest gap under its feet
    sink: float = 0.0                    # m: the deepest point below the ground (0 = nothing sinks in)
    touching: int = 0                    # contacts within 1 mm (FLAT) of the ground
    points: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))   # world points it touches at
    note: str = ""                       # why it stays upright although it should follow: "line" / "steep" / ""


def settle(u: Underside, x: float, y: float, turn: float, ground, mode: str = UPRIGHT, offset: float = 0.0,
           fine: bool = False, forward=(1.0, 0.0), rounds: int | None = None, bumps=None) -> Stand:
    """Put the thing down with the middle of its feet at (x, y), turned by ``turn`` degrees from how ``u`` was read.
    ``ground(points)`` gives the heights. ``fine``: the release – every point of the fine underside is looked at, and
    ``bumps`` (world points (n, 3) of the ground itself: corners of what it stands on) are looked at from below.
    ``offset`` = how far above the ground it stands (blocks, mats)."""
    T = turn_z(turn)
    pc = np.array([u.centre[0], u.centre[1], u.lo[2]])
    fwd = (T @ np.array([forward[0], forward[1], 0.0]))[:2]
    P = (u.pts - pc) @ T.T
    F = (u.fine - pc) @ T.T if fine else None
    at = np.array([x, y])

    def pose(Rm, pts, known=None):
        q = pts @ Rm.T
        g = np.asarray(ground(q[:, :2] + at), dtype=np.float64)
        return q, (g if known is None else np.maximum(g, known)) - q[:, 2]

    def solve(pts, known=None):
        """(turn matrix, height at the middle, note) for these points."""
        q, h = pose(np.eye(3), pts, known)
        up = float(h.max())
        if mode != FOLLOW:
            return np.eye(3), up, ""
        low = pts[:, 2] <= u.foot_tol
        if low.any() and float((up - h[low] - pts[low, 2]).max()) <= FLAT:
            return np.eye(3), up, ""                             # flat here: exactly level
        if u.thin:
            return np.eye(3), up, "line"
        # how far it still hangs = its height now less the lowest plane over the contacts at its middle: 0 when no lean
        # brings it lower (three points round the middle touch)
        sb = sc = 0.0
        best = None
        for _ in range(rounds or (12 if fine else 3)):
            R_ = tilt(sb, sc, fwd)
            q, h = pose(R_, pts, known)
            z = float(h.max())
            a, b, c, tri = facet(q[:, 0], q[:, 1], h)
            if tri is None:
                return np.eye(3), up, "line"
            hangs = z - a
            if best is None or hangs < best[0] - 1e-9:
                best = (hangs, R_, z)
            if hangs <= 2e-5 or not (math.isfinite(b) and math.isfinite(c)):
                break
            sb, sc = sb + b, sc + c
            if math.hypot(sb, sc) > math.tan(math.radians(LEAN_MAX)):
                return np.eye(3), up, "steep"
        return best[1], best[2], ""

    pts, known = P, None
    Rm, z, note = solve(pts)
    if fine:
        every, tops = F, np.full(len(F), -np.inf)
        known = np.full(len(P), -np.inf)
        for k in range(ROUNDS):
            extra, top = _from_bumps(u, bumps, Rm, T, pc, at, z)   # corners of the ground that stick into it as it is now
            if len(extra):
                every, tops = np.concatenate([every, (extra - pc) @ T.T]), np.concatenate([tops, top])
            q, h = pose(Rm, every, tops)
            # a closer look round where it touches, then closer still: between two points of the fine grid, where an edge
            # of it lies across an edge of the ground
            for half in (u.step, u.step / 6.0):
                close = every[_apart(every, z - h, 2.0 * half)]
                more = (_patches(u, close @ T + pc, half) - pc) @ T.T
                if len(more):
                    every = np.concatenate([every, more])
                    tops = np.concatenate([tops, np.full(len(more), -np.inf)])
                    h = np.concatenate([h, pose(Rm, more)[1]])
            deep = h - z
            bad = np.nonzero(deep > SINK)[0]
            if not len(bad):
                break
            if k == ROUNDS - 1:
                z += float(deep.max())
                break
            bad = bad[np.argsort(-deep[bad], kind="stable")][:40]
            pts, known = np.concatenate([pts, every[bad]]), np.concatenate([known, tops[bad]])
            Rm, z, note = solve(pts, known)
        pts, known = every, tops
    q, h = pose(Rm, pts, known)
    clear = z - h
    low = pts[:, 2] <= u.foot_tol
    M = np.eye(4)
    M[:3, :3] = Rm @ T
    M[:3, 3] = np.array([x, y, z + offset]) - M[:3, :3] @ pc
    touch = clear <= 1e-3
    world = q[touch] + np.array([x, y, z])
    return Stand(matrix=M, mode=mode, leans=math.degrees(math.acos(max(-1.0, min(1.0, float(Rm[2, 2]))))),
                 gap=max(0.0, float((clear[low] - pts[low, 2]).max())) if low.any() else 0.0, sink=max(0.0, float(-clear.min())),
                 touching=int(touch.sum()), points=world, note=note)


def _from_bumps(u, bumps, Rm, T, pc, at, z) -> tuple:
    """Body points of the underside straight above corners of the ground (a bolt head, a kerb's corner), and how high
    those corners are."""
    none = np.zeros((0, 3)), np.zeros(0)
    if bumps is None or not len(bumps):
        return none
    w = np.asarray(bumps, dtype=np.float64).reshape(-1, 3)
    M = Rm @ T
    b = (w - np.array([at[0], at[1], z])) @ M + pc
    k = np.nonzero((b[:, 0] >= u.lo[0]) & (b[:, 0] <= u.hi[0]) & (b[:, 1] >= u.lo[1]) & (b[:, 1] <= u.hi[1])
                   & (b[:, 2] > u.lo[2]))[0]
    into = b[k, 2] - u.about(b[k, :2])                           # how far it sticks in (at least): only those matter
    k, into = k[into > SINK], into[into > SINK]
    k = k[np.argsort(-into, kind="stable")][:200]
    zu = lower_at(u.tris, b[k, :2])
    k, zu = k[np.isfinite(zu)], zu[np.isfinite(zu)]
    return np.column_stack([b[k, :2], zu]), w[k, 2]


def _apart(p, gap, reach: float, n: int = 8) -> list:
    """The ``n`` points with the least room under them, no two within ``reach`` of each other: all the spots that touch
    or nearly do, not one spot over and over."""
    out: list = []
    for i in np.argsort(gap, kind="stable")[:2000].tolist():
        if all(abs(p[i, 0] - p[k, 0]) > reach or abs(p[i, 1] - p[k, 1]) > reach for k in out):
            out.append(i)
            if len(out) == n:
                break
    return out


def _patches(u, points, half: float, n: int = 9) -> np.ndarray:
    """The underside round a few body points, n x n points within ``half`` of each."""
    out = []
    for p in np.asarray(points).reshape(-1, 3):
        x0, y0, st = p[0] - half, p[1] - half, 2.0 * half / (n - 1)
        t = u.tris
        k = ((t[:, :, 0].min(axis=1) <= p[0] + half) & (t[:, :, 0].max(axis=1) >= x0)
             & (t[:, :, 1].min(axis=1) <= p[1] + half) & (t[:, :, 1].max(axis=1) >= y0))
        g = lower(t[k], x0, y0, st, n, n)
        i, j = np.nonzero(np.isfinite(g))
        out.append(np.column_stack([x0 + i * st, y0 + j * st, g[i, j]]))
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------------------------- wheels, tracks, or neither

_WORDS = re.compile(r"(?<![a-z])(?:wheels?|tyres?|tires?|casters?|castors?|crawlers?|tracks?|track ?(?:shoe|pad|link|plate)s?"
                    r"|wiel(?:en)?|(?:rups)?band(?:en)?|rups(?:en)?|zwenkwiel(?:en)?"
                    r"|(?:lenk|lauf)?r(?:a|ae|ä)d(?:er)?|reifen|raupen?|(?:raupen|lauf|gleis)ketten?)(?![a-z])", re.I)
_NOT = re.compile(r"hand ?wheels?|handwiel|handrad|steering|stuurwiel|lenkrad|fly ?wheels?|vliegwiel|schwungrad|gears?|"
                  r"tandwiel|zahnrad|cable ?tracks?|energy|linear|curtain|wheel ?(?:stop|chock)s?", re.I)


def rolls_by_name(name: str) -> bool:
    """Does a part's name say it is a wheel, a tyre or a track (English, Dutch, German; whole words)?"""
    t = re.sub(r"[_\-.]+", " ", str(name))
    t = re.sub(r"(?<=[a-zäöü])(?=[A-Z0-9])|(?<=\d)(?=[A-Za-zÄÖÜäöü])", " ", t)
    return bool(_WORDS.search(t)) and not _NOT.search(t)


@dataclass
class Foot:
    """A part the thing stands on: its name, whether a track of the app holds it, its middle seen from above, and – when
    it is round about a lying axis – that axis' height over the lowest point and the round face's radius (m)."""
    name: str = ""
    track: bool = False
    at: tuple = (0.0, 0.0)
    axis_height: float | None = None
    radius: float | None = None

    @property
    def round(self) -> bool:
        if not self.radius or self.axis_height is None:
            return False
        return abs(self.axis_height - self.radius) <= max(0.004, 0.04 * self.radius)


def stance(feet, on_wheels: bool = False) -> tuple:
    """(mode, why) for a thing standing on the parts ``feet``: FOLLOW when nearly all of them are tracks or wheels at
    three places at least (two for tracks), else UPRIGHT. ``on_wheels`` = known from elsewhere (a prop with castors)."""
    if on_wheels:
        return FOLLOW, "it stands on wheels"
    feet = list(feet)
    if not feet:
        return UPRIGHT, "nothing says it has wheels or tracks"
    tracks = [f for f in feet if f.track]
    if tracks and len(tracks) >= 0.8 * len(feet):
        return FOLLOW, "it stands on its tracks"
    rolls = [f for f in feet if f.track or f.round or rolls_by_name(f.name)]
    if len(rolls) < 0.8 * len(feet):
        return UPRIGHT, "nothing says it stands on wheels or tracks" if not rolls else "not all it stands on are wheels"
    places: list = []
    for f in rolls:
        r = max(0.05, float(f.radius or 0.0))
        if all(math.hypot(f.at[0] - p[0], f.at[1] - p[1]) > r for p in places):
            places.append(f.at)
    crawl = any(re.search(r"track|crawler|rups|raupe|kette", f.name, re.I) for f in rolls)
    if len(places) >= (2 if crawl else 3):
        return FOLLOW, "it stands on its tracks" if crawl else f"it stands on {len(places)} wheels"
    return UPRIGHT, "too few wheels to be sure"


# ---------------------------------------------------------------------------------------------------- words

def said(st: Stand, mm, over: str = "") -> str:
    """How it stands, in one line. ``mm`` = metres -> text in the user's unit; ``over`` = the name of what it is on."""
    on = over[0].upper() + over[1:] if over.startswith("at ") else f"On {over}" if over else "On the ground"
    parts = [on]
    if st.mode == FOLLOW and st.leans >= 0.05:
        parts.append(f"leans {st.leans:.1f}°" + (" – steep: more than 15°" if st.leans > LEAN_SAY else ""))
    elif st.note == "steep":
        parts.append("upright: the ground is too steep to lean on it (more than 45°)")
    elif st.note == "line":
        parts.append("upright: it stands on one line, not on three points")
    if st.gap > FLAT:
        parts.append(f"largest gap under it {mm(st.gap)}")
    return " · ".join(parts)
