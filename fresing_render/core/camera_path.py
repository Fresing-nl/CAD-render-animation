"""Camera paths (task 0087): a smooth curve through points, flown at an even speed with a ramp up and down.

No Blender here: points are (x, y, z) in metres. ``Path`` goes through every point (a centripetal Catmull-Rom curve,
which never makes loops or overshoots between points that lie close together), measured along its length so the
camera can fly it at an even speed. ``ramped`` is the share of the way done at a moment of the step, with the speed
rising evenly at the start and falling evenly at the end (the even part in between).
"""

from __future__ import annotations

import math

import numpy as np

SAMPLES = 200            # points worked out per piece between two path points (the length is measured on them)
SAME = 1e-4              # path points closer than this (m) are one point


def clean(points) -> np.ndarray:
    """The points as an n x 3 array, without points that lie on the one before."""
    pts = np.asarray(points, dtype=float).reshape(-1, 3)
    if len(pts) < 2:
        return pts
    keep = [0]
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[keep[-1]]) > SAME:
            keep.append(i)
    return pts[keep]


def _catmull_rom(p0, p1, p2, p3, n: int) -> np.ndarray:
    """``n`` + 1 points from p1 to p2 (both included) of a centripetal Catmull-Rom piece."""
    def knot(t, a, b):
        return t + max(np.linalg.norm(b - a), 1e-9) ** 0.5
    t0 = 0.0
    t1 = knot(t0, p0, p1)
    t2 = knot(t1, p1, p2)
    t3 = knot(t2, p2, p3)
    t = np.linspace(t1, t2, n + 1)[:, None]
    a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
    a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
    a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
    b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
    b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
    out = (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2
    out[0], out[-1] = p1, p2                    # exactly through the points
    return out


def _beyond(p0, p1, p2) -> np.ndarray:
    """The neighbour the curve is given before its first point ``p0`` when its ends go on round (task 0854d): the next
    point of the circle through the first three points, as far before p0 as p1 lies behind it. Three points on one line
    give the mirrored point, as an end always had."""
    d, a, b = p1 - p0, p0 - p2, p1 - p2
    n = float(np.linalg.norm(d))
    side = -a - d * (float(np.dot(-a, d)) / max(n * n, 1e-18))       # square to p0 -> p1, to the side p2 lies on
    h, la, lb = float(np.linalg.norm(side)), float(np.linalg.norm(a)), float(np.linalg.norm(b))
    if h < 1e-9 * max(n, 1.0) or la < 1e-9 or lb < 1e-9:
        return 2 * p0 - p1
    # half the arc p0 -> p1 = the angle p2 sees it under; a sharp corner at p1 is no arc: never more than 45 degrees
    half = min(math.atan2(float(np.linalg.norm(np.cross(a, b))), float(np.dot(a, b))), math.pi / 4)
    return p0 - d * math.cos(2 * half) + side / h * (n * math.sin(2 * half))


class Path:
    """A smooth curve through ``points`` (at least two different ones), measured along its length.

    ``closed`` (task 0551d, the owner's pick P3 (a)): the curve runs on from the last point back to the first and
    closes without a corner – a last point on the first one is dropped (it is the same place). ``at_point`` then has
    one more entry: the first point again, at the path's length.

    ``round_ends`` (task 0854d): an open curve leaves its first point and reaches its last one along the circle through
    the three points there, not heading straight at the next point – what keeps an arc round up to its ends."""

    def __init__(self, points, samples: int = SAMPLES, closed: bool = False, round_ends: bool = False):
        pts = clean(points)
        if closed and len(pts) > 2 and np.linalg.norm(pts[-1] - pts[0]) <= SAME:
            pts = pts[:-1]
        if len(pts) < 2:
            raise ValueError("a path needs at least two different points")
        self.points = pts
        self.closed = bool(closed) and len(pts) > 2
        if self.closed:                      # the neighbours wrap round: every piece is an inside piece
            ends = np.vstack([pts[-1:], pts, pts[:2]])
            n = len(pts)
        elif round_ends and len(pts) > 2:
            ends = np.vstack([_beyond(*pts[:3]), pts, _beyond(*pts[:-4:-1])])
            n = len(pts) - 1
        else:
            # end points mirrored, so the curve leaves the first point and reaches the last one heading at the next
            ends = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
            n = len(pts) - 1
        pieces = [_catmull_rom(ends[i], ends[i + 1], ends[i + 2], ends[i + 3], samples) for i in range(n)]
        self.dense = np.vstack([pieces[0]] + [p[1:] for p in pieces[1:]])
        seg = np.linalg.norm(np.diff(self.dense, axis=0), axis=1)
        self.along = np.concatenate([[0.0], np.cumsum(seg)])
        self.length = float(self.along[-1])
        self.at_point = self.along[::samples].copy()      # the distance along the path of each path point

    def point(self, s: float) -> np.ndarray:
        """The place ``s`` metres along the path (clamped to its ends)."""
        s = min(max(float(s), 0.0), self.length)
        i = int(np.searchsorted(self.along, s, side="right")) - 1
        i = min(max(i, 0), len(self.dense) - 2)
        d = self.along[i + 1] - self.along[i]
        f = (s - self.along[i]) / d if d > 0 else 0.0
        return self.dense[i] + (self.dense[i + 1] - self.dense[i]) * f

    def locate(self, p) -> float:
        """How far along the path (m) the point of the path nearest to ``p`` lies (to measure speed along it)."""
        p = np.asarray(p, dtype=float)
        a, b = self.dense[:-1], self.dense[1:]
        ab = b - a
        n2 = np.einsum("ij,ij->i", ab, ab)
        t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.where(n2 > 0, n2, 1.0), 0.0, 1.0)
        d = np.linalg.norm(a + ab * t[:, None] - p, axis=1)
        i = int(np.argmin(d))
        return float(self.along[i] + t[i] * (self.along[i + 1] - self.along[i]))

    def direction(self, s: float) -> np.ndarray:
        """The way the path heads ``s`` metres along it (a unit vector), smoothed over a short stretch."""
        h = max(self.length * 0.01, 1e-4)
        if self.closed and self.length > 0:  # round the seam: no turn where the loop closes
            v = self.point((s + h) % self.length) - self.point((s - h) % self.length)
            n = np.linalg.norm(v)
            return v / n if n > 0 else np.array([0.0, 1.0, 0.0])
        a, b = self.point(max(0.0, s - h)), self.point(min(self.length, s + h))
        if s - h < 0.0:
            b = self.point(min(self.length, 2 * h))
        if s + h > self.length:
            a = self.point(max(0.0, self.length - 2 * h))
        v = b - a
        n = np.linalg.norm(v)
        return v / n if n > 0 else np.array([0.0, 1.0, 0.0])


def ramped(p: float, up: float, down: float) -> float:
    """The share of the way done at ``p`` (0 … 1 of the step's time): even speed, which rises evenly during the
    first ``up`` share of the time and falls evenly during the last ``down`` share."""
    p = min(max(float(p), 0.0), 1.0)
    up, down = max(0.0, up), max(0.0, down)
    if up + down > 1.0:
        k = 1.0 / (up + down)
        up, down = up * k, down * k
    v = 1.0 / (1.0 - (up + down) / 2.0)        # the top speed, in shares of the way per share of the time
    if p < up:
        return 0.5 * v * p * p / up
    done_up = 0.5 * v * up
    if p <= 1.0 - down:
        return done_up + v * (p - up)
    q = 1.0 - p
    return 1.0 - 0.5 * v * q * q / down


def ramp_shares(easing: str, ramp: float, duration: float) -> tuple[float, float]:
    """(up, down) shares of the step's time for a path flown with ``easing`` and a ramp of ``ramp`` seconds."""
    if duration <= 0.0:
        return 0.0, 0.0
    r = max(0.0, ramp) / duration
    up = r if easing in ("SMOOTH", "EASE_IN", "MACHINE") else 0.0
    down = r if easing in ("SMOOTH", "EASE_OUT", "MACHINE") else 0.0
    if up + down > 1.0:
        k = 1.0 / (up + down)
        up, down = up * k, down * k
    return up, down


def heading(rot3) -> float:
    """The turn about the vertical (radians) of a 3 x 3 rotation: where it takes the X axis, seen from above."""
    m = np.asarray(rot3, dtype=float)
    x = m[:, 0]
    if math.hypot(x[0], x[1]) < 1e-6:          # X points straight up or down: use Y instead
        y = m[:, 1]
        return math.atan2(y[1], y[0]) - math.pi / 2
    return math.atan2(x[1], x[0])


# ---------------------------------------------------------------------------
# task 0528: a camera's keyed places as a curve through few points ("Make it a curve")
# ---------------------------------------------------------------------------

FIT_SAMPLES = 24         # points per piece when a fitted path is measured against the keyed places
FIT_MOST = 16            # a fitted path has at most this many points


def deviation(points, samples, closed: bool = False, round_ends: bool = False) -> np.ndarray:
    """How far (m) each of ``samples`` (N x 3) lies from the smooth path through ``points``."""
    path = Path(points, samples=FIT_SAMPLES, closed=closed, round_ends=round_ends)
    a, b = path.dense[:-1], path.dense[1:]
    ab = b - a
    n2 = np.einsum("ij,ij->i", ab, ab)
    q = np.asarray(samples, dtype=float).reshape(-1, 3)
    out = np.empty(len(q))
    for k in range(0, len(q), 256):                  # (N x segments at a time: kept small)
        p = q[k:k + 256, None, :]
        t = np.clip(np.einsum("nij,ij->ni", p - a[None], ab) / np.where(n2 > 0, n2, 1.0)[None], 0.0, 1.0)
        d = np.linalg.norm(a[None] + ab[None] * t[..., None] - p, axis=2)
        out[k:k + 256] = d.min(axis=1)
    return out


def fit(samples, tolerance: float | None = None, most: int = FIT_MOST, closed: bool = False) -> tuple[np.ndarray, float]:
    """``fit_index``'s points themselves: (points K x 3, the largest distance left in m)."""
    pts = np.asarray(samples, dtype=float).reshape(-1, 3)
    idx, worst = fit_index(pts, tolerance, most, closed)
    return pts[idx], worst


def is_loop(samples, tolerance: float | None = None) -> bool:
    """Do the camera's places end where they start (within the fit's tolerance) after going round – an orbit of a
    whole turn (task 0551d)? Then its curve is made a closed loop."""
    pts = np.asarray(samples, dtype=float).reshape(-1, 3)
    if len(clean(pts)) < 3:
        return False
    along = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
    tol = max(0.005, 0.005 * along) if tolerance is None else float(tolerance)
    reach = float(np.max(np.linalg.norm(pts - pts[0], axis=1)))
    return float(np.linalg.norm(pts[-1] - pts[0])) <= tol and reach > 4 * tol


def fit_index(samples, tolerance: float | None = None, most: int = FIT_MOST,
              closed: bool = False) -> tuple[list, float]:
    """A few points whose smooth path (``Path``) runs within ``tolerance`` m of every one of ``samples`` (the camera's
    places, frame by frame), starting with the first and the last sample. Each round adds one point: either the
    samples spread evenly along the way with one more point, or the fit so far plus the sample lying farthest from
    it – whichever runs closer – until all samples lie within the tolerance or ``most`` points are used. Default
    tolerance: 0.5 % of the way the samples travel, at least 5 mm. Returns (points K x 3, the largest distance left
    in m). Raises ValueError when the samples do not travel (fewer than two different places). ``fit_index`` gives
    the samples' indices instead of the points (task 0551d: the lens and roll of the keyed camera at each point);
    ``closed`` fits a closed loop (its last sample on its first)."""
    pts = np.asarray(samples, dtype=float).reshape(-1, 3)
    if len(clean(pts)) < 2:
        raise ValueError("the camera does not travel")
    along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    travel = float(along[-1])
    tol = max(0.005, 0.005 * travel) if tolerance is None else float(tolerance)
    last = len(pts) - 1

    def judge(idx):
        idx = sorted(set(idx))
        try:
            dev = deviation(pts[idx], pts, closed=closed)
        except ValueError:                   # (the chosen samples lie on one spot: a loop back to its start)
            dev = np.linalg.norm(pts - pts[0], axis=1) + 1e9
        return idx, dev

    def even(n):
        return {int(np.argmin(np.abs(along - d))) for d in np.linspace(0.0, travel, n)} | {0, last}

    idx, dev = judge(even(2))
    while dev.max() > tol and len(idx) < max(2, int(most)):
        tries = [judge(even(len(idx) + 1)), judge(idx + [int(np.argmax(dev))])]
        tries = [t for t in tries if len(t[0]) > len(idx)] or tries
        idx, dev = min(tries, key=lambda t: float(t[1].max()))
    return idx, float(min(dev.max(), 1e9))


# ---------------------------------------------------------------------------
# task 0854d: an arc stays round as a curve
# ---------------------------------------------------------------------------

ARC_STEP = math.radians(30.0)   # a point at least every 30 degrees of an arc
ARC_LEAST = math.radians(10.0)  # less of a turn than this is fitted like any other way
ARC_OFF = 1e-3                  # places this share of the radius off one circle still are an arc


def arc_angles(samples) -> np.ndarray | None:
    """How far round (radians, from 0, always growing) each of ``samples`` (N x 3) lies when they all lie on one circle
    and go round it one way – an orbit, a ride on a swinging boom; None when they do not."""
    pts = np.asarray(samples, dtype=float).reshape(-1, 3)
    if len(pts) < 4 or len(clean(pts)) < 4:
        return None
    mid = pts.mean(axis=0)
    _u, _s, axes = np.linalg.svd(pts - mid, full_matrices=False)
    xy, off = (pts - mid) @ axes[:2].T, (pts - mid) @ axes[2]
    size = float(np.abs(xy).max())                          # the circle through them by least squares, in units of 1
    q = xy / size
    sol, _r, rank, _sv = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], np.einsum("ij,ij->i", q, q), rcond=1e-12)
    r2 = float(sol[2] + sol[0] ** 2 + sol[1] ** 2)
    if rank < 3 or r2 <= 0.0:
        return None
    radius, d = math.sqrt(r2) * size, xy - sol[:2] * size
    if max(float(np.abs(np.hypot(d[:, 0], d[:, 1]) - radius).max()), float(np.abs(off).max())) > ARC_OFF * radius:
        return None
    turn = np.arctan2(d[:, 1], d[:, 0])
    step = (np.diff(turn) + math.pi) % (2 * math.pi) - math.pi
    ang = np.concatenate([[0.0], np.cumsum(step)])
    if ang[-1] < 0.0:
        ang, step = -ang, -step
    if ang[-1] < ARC_LEAST or float(step.min()) < -ARC_OFF:             # (it swings back: no arc)
        return None
    return np.maximum.accumulate(ang)


def arc_places(samples) -> tuple[np.ndarray, np.ndarray] | None:
    """A point every 30 degrees (or a little less) of the arc that ``samples`` go round, evenly spread, the first and
    the last sample among them: (points K x 3, which sample each one is – between two samples a fraction). None when
    they are no arc."""
    pts = np.asarray(samples, dtype=float).reshape(-1, 3)
    ang = arc_angles(pts)
    if ang is None:
        return None
    n = max(2, int(math.ceil(ang[-1] / ARC_STEP - 1e-3)))
    want = np.linspace(0.0, ang[-1], n + 1)
    hi = np.clip(np.searchsorted(ang, want), 1, len(ang) - 1)
    lo = hi - 1
    gap = ang[hi] - ang[lo]
    f = np.where(gap > 0.0, (want - ang[lo]) / np.where(gap > 0.0, gap, 1.0), 1.0)
    # on the circle itself, also between two samples: place = c0 + (cos - 1) x c1 + sin x c2, by least squares
    def terms(t):
        return np.c_[np.ones(len(t)), np.cos(t) - 1.0, np.sin(t)]
    out = pts[0] + terms(want) @ np.linalg.lstsq(terms(ang), pts - pts[0], rcond=None)[0]
    out[0], out[-1] = pts[0], pts[-1]
    at = lo + f
    at[0], at[-1] = 0.0, len(pts) - 1.0
    return out, at
