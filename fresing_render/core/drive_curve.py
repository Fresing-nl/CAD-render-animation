"""The curve through a path's points (task 0839a; ``tasks/0598/DRIVE-API.md`` section 7, "The curve"). No Blender.

One curve for everything that drives over a surface – cars, cranes on wheels, vessels: a **C2 cubic spline through the
points, knots by chord length** (study 0598 measured it against Catmull-Rom, clothoids and a quintic: the steering
never jumps at a point). Nothing here knows what drives along it.

    c = Curve([(0, 0), (50, 10), (90, 60)])
    c.length · c.point(s) · c.heading(s) · c.curvature(s)      s = metres along, numbers or arrays
    c.locate((x, y)) -> (s, metres off)
    c.too_tight(r_min) -> [Tight(s0, s1, radius, s)]            the stretches that turn tighter than r_min
    c.at_to_s(at) · c.s_to_at(s)                               at = a place counted in path points (2.25 = a quarter
                                                               of the way from point 2 to point 3)

Metres and radians; heading = the direction of travel from +x, anticlockwise, never jumping by a whole turn; curvature
+ = turning left. ``start_dir`` / ``end_dir``: the direction the curve leaves its first / reaches its last point in
(vectors, any length); without them it starts and ends without a bend. ``closed``: a loop back to the first point.

* **Points are cleaned first:** a point within 1 mm of the one before it is dropped (``at`` still counts it: it has the
  place of the one before), a point that is not a number and a path of fewer than two different points are refused in
  words (``PathError``).
* **Helper points:** beside a span much shorter than itself (``HELPER_RATIO``) a long span gets up to three points of
  its own at that end, on the straight between its points: a long straight into a tight corner stays straight. They are
  never counted, shown or stored (``helpers``: for a drawing in a test).
* The numbers are exact, not read from a polyline: place, direction and curvature come from the cubic itself, the
  distance along from an integral over it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

SAME = 1e-3                  # m: two points closer than this are one
HELPERS = 3                  # per end of a long span
HELPER_RATIO = 2.5           # a span this many times as long as its neighbour gets them
SUB = 48                     # pieces per span the distance along is tabulated at
FINE = 0.25                  # m: … and at least this fine near …
FINE_MAX = 2000              # … but never more pieces per span than this
STILL = 1e-9                 # the cubic's speed (m per m of chord) below which it has no direction (a turn back)
KAPPA_MAX = 1e6              # 1/m: what a turn back on the spot counts as
BACK = 2.0                   # rad between two table rows: a turn back that lies between them
FAR = 1e7                    # m: farther out is a slip of the hand, not a path

_GX, _GW = np.polynomial.legendre.leggauss(6)
_GX, _GW = 0.5 * (_GX + 1.0), 0.5 * _GW


class PathError(ValueError):
    """A path that cannot be driven; its text is for the user."""


@dataclass(frozen=True)
class Tight:
    """A stretch that turns tighter than asked: from ``s0`` to ``s1`` (m), the tightest ``radius`` (m) at ``s``."""
    s0: float
    s1: float
    radius: float
    s: float


def clean(points, closed: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """(points without doubles n x 2, for each given point the row it became). Refuses what is no path."""
    rows = []
    try:
        points = list(points)
    except TypeError:
        raise PathError("A path needs at least two different points.") from None
    for i, p in enumerate(points):
        try:
            x, y = float(p[0]), float(p[1])
        except (TypeError, ValueError, IndexError, KeyError, OverflowError):
            x = y = math.nan
        if not (math.isfinite(x) and math.isfinite(y)):
            raise PathError(f"Path point {i + 1} is not a number – move or delete it.")
        if max(abs(x), abs(y)) > FAR:
            raise PathError(f"Path point {i + 1} lies too far away – move or delete it.")
        rows.append((x, y))
    keep, index = [], []
    for x, y in rows:
        if not keep or math.hypot(x - keep[-1][0], y - keep[-1][1]) > SAME:
            keep.append((x, y))
        index.append(len(keep) - 1)
    if closed and len(keep) > 1 and math.hypot(keep[-1][0] - keep[0][0], keep[-1][1] - keep[0][1]) <= SAME:
        last = len(keep) - 1
        keep.pop()
        index = [-1 if i == last else i for i in index]           # -1: the loop's end = its first point again
    if len(keep) < 2:
        raise PathError("A path needs at least two different points.")
    if closed and len(keep) < 3:
        raise PathError("A loop needs at least three different points.")
    return np.array(keep, float), np.array(index, int)


def _direction(d, which: str):
    if d is None:
        return None
    try:
        x, y = float(d[0]), float(d[1])
    except (TypeError, ValueError, IndexError, KeyError, OverflowError):
        x = y = math.nan
    n = math.hypot(x, y)
    if not math.isfinite(n) or n <= 0.0:
        raise PathError(f"The path's {which} direction is not a direction.")
    return np.array((x / n, y / n))


def _with_helpers(P: np.ndarray, closed: bool) -> tuple[np.ndarray, np.ndarray]:
    """(the points and the helper points in order, which rows are the path's own)."""
    n = len(P)
    Q = np.vstack([P, P[:1]]) if closed else P
    ch = np.hypot(*np.diff(Q, axis=0).T)
    m = len(ch)
    out, own = [P[0]], [0]
    for i in range(m):
        before = ch[i - 1] if i > 0 or closed else None
        after = ch[(i + 1) % m] if i < m - 1 or closed else None
        add = []
        if before is not None and ch[i] > HELPER_RATIO * before:
            add += [before * j for j in range(1, HELPERS + 1) if before * j < 0.45 * ch[i]]
        if after is not None and ch[i] > HELPER_RATIO * after:
            add += [ch[i] - after * j for j in range(1, HELPERS + 1) if after * j < 0.45 * ch[i]]
        e = (Q[i + 1] - Q[i]) / ch[i]
        out += [Q[i] + a * e for a in sorted(add)]
        if i + 1 < n:
            own.append(len(out))
        out.append(Q[i + 1])
    if closed:
        out.pop()
    return np.array(out), np.array(own, int)


def _banded(A, rhs):
    """``np.linalg.solve`` for a matrix with only the diagonal and its two neighbours, in one pass down and up."""
    low, mid, up = np.diag(A, -1).tolist(), np.diag(A).tolist(), np.diag(A, 1).tolist()
    x, y = rhs[:, 0].tolist(), rhs[:, 1].tolist()
    for i in range(1, len(mid)):
        f = low[i - 1] / mid[i - 1]
        mid[i] -= f * up[i - 1]
        x[i] -= f * x[i - 1]
        y[i] -= f * y[i - 1]
    x[-1], y[-1] = x[-1] / mid[-1], y[-1] / mid[-1]
    for i in range(len(mid) - 2, -1, -1):
        x[i] = (x[i] - up[i] * x[i + 1]) / mid[i]
        y[i] = (y[i] - up[i] * y[i + 1]) / mid[i]
    return np.column_stack([x, y])


def _tangents(P: np.ndarray, start, end, closed: bool) -> tuple[np.ndarray, np.ndarray]:
    """(derivative per metre of chord at every point, chord lengths): the C2 system."""
    n = len(P)
    Q = np.vstack([P, P[:1]]) if closed else P
    d = np.diff(Q, axis=0)
    h = np.hypot(d[:, 0], d[:, 1])
    A, rhs = np.zeros((n, n)), np.zeros((n, 2))
    for i in range(0 if closed else 1, n if closed else n - 1):
        a, b = i - 1, i                                 # the chords before and after point i (closed: -1 = the last)
        A[i, i - 1] += h[b]
        A[i, i] += 2 * (h[a] + h[b])
        A[i, (i + 1) % n] += h[a]
        rhs[i] = 3 * (h[b] * d[a] / h[a] + h[a] * d[b] / h[b])
    if not closed:
        if start is not None:
            A[0, 0], rhs[0] = 1.0, start
        else:
            A[0, 0], A[0, 1], rhs[0] = 2.0, 1.0, 3 * d[0] / h[0]
        if end is not None:
            A[-1, -1], rhs[-1] = 1.0, end
        else:
            A[-1, -2], A[-1, -1], rhs[-1] = 1.0, 2.0, 3 * d[-1] / h[-1]
    return (np.linalg.solve(A, rhs) if closed else _banded(A, rhs)), h


class Curve:
    """The smooth curve through ``points`` (see the module's text)."""

    def __init__(self, points, start_dir=None, end_dir=None, closed: bool = False):
        self.closed = bool(closed)
        P, index = clean(points, self.closed)
        self.points = P
        start = None if closed else _direction(start_dir, "start")
        end = None if closed else _direction(end_dir, "end")
        K, own = _with_helpers(P, self.closed)
        self.helpers = np.delete(K, own, axis=0)
        D, h = _tangents(K, start, end, self.closed)
        Q, E = (np.vstack([K, K[:1]]), np.vstack([D, D[:1]])) if self.closed else (K, D)
        # span i: p(w) = c0 + c1 w + c2 w^2 + c3 w^3, w = metres of chord from its first point
        d = np.diff(Q, axis=0) / h[:, None]
        self._c = (Q[:-1], E[:-1], (3 * d - 2 * E[:-1] - E[1:]) / h[:, None],
                   (E[:-1] + E[1:] - 2 * d) / (h * h)[:, None])
        # the distance along, tabulated: (span, w) of every table row and s there
        spans, ws = [], []
        for i, L in enumerate(h):
            m = int(min(max(SUB, math.ceil(L / FINE)), FINE_MAX))
            spans.append(np.full(m, i))
            ws.append(np.arange(m) * (L / m))
        self._span, self._w = np.concatenate(spans), np.concatenate(ws)
        step = np.concatenate([np.full(len(w), L / len(w)) for w, L in zip(ws, h)])
        part = np.zeros(len(step))
        for gx, gw in zip(_GX, _GW):
            v = self._d1(self._span, self._w + gx * step)
            part += gw * step * np.hypot(v[:, 0], v[:, 1])
        self._step = step
        self._s = np.concatenate([[0.0], np.cumsum(part)])
        self.length = float(self._s[-1])
        first = np.searchsorted(self._span, np.arange(len(h)))
        knots = np.append(self._s[first], self.length)
        ks = knots[own] if self.closed else knots[own]
        self._knot_s = np.append(ks, self.length) if self.closed else ks
        self._at_s = np.array([self.length if j < 0 else ks[j] for j in index])
        if self.closed and index[-1] >= 0:
            self._at_s = np.append(self._at_s, self.length)          # the way back to the first point counts as one more
        # the direction at every table row, unwrapped: which whole turn a direction belongs to
        last = np.array([[self._span[-1]], [h[-1]]])
        sp, w = np.append(self._span, last[0].astype(int)), np.append(self._w, last[1])
        self._tab_h = np.unwrap(self._raw_heading(sp, w))
        self._tab_k = self._kappa(sp, w)
        # a turn so sharp that it lies between two rows (a line back over itself: no bend on either side of it)
        turn = np.diff(self._tab_h)
        k = np.where(np.abs(turn) > BACK, np.copysign(KAPPA_MAX, turn), turn / np.maximum(np.diff(self._s), 1e-12))
        hidden = np.abs(k) > np.maximum(2.0 * np.maximum(np.abs(self._tab_k[:-1]), np.abs(self._tab_k[1:])), 1e-4)
        for q in (slice(None, -1), slice(1, None)):
            self._tab_k[q] = np.where(hidden, k, self._tab_k[q])

    # ---- the cubic ------------------------------------------------------------------------------------------------
    def _d0(self, i, w):
        c0, c1, c2, c3 = (c[i] for c in self._c)
        w = w[:, None]
        return c0 + w * (c1 + w * (c2 + w * c3))

    def _d1(self, i, w):
        _c0, c1, c2, c3 = (c[i] for c in self._c)
        w = w[:, None]
        return c1 + w * (2 * c2 + w * 3 * c3)

    def _d2(self, i, w):
        _c0, _c1, c2, c3 = (c[i] for c in self._c)
        return 2 * c2 + 6 * c3 * w[:, None]

    def _raw_heading(self, i, w):
        v = self._d1(i, w)
        still = np.hypot(v[:, 0], v[:, 1]) < STILL
        if still.any():                                    # a turn back on the spot: the way it goes on
            v = np.where(still[:, None], self._d2(i, w), v)
        return np.arctan2(v[:, 1], v[:, 0])

    def _kappa(self, i, w):
        v, a = self._d1(i, w), self._d2(i, w)
        n3 = np.hypot(v[:, 0], v[:, 1]) ** 3
        cross = v[:, 0] * a[:, 1] - v[:, 1] * a[:, 0]
        k = cross / np.maximum(n3, STILL ** 3)
        k = np.where(n3 <= STILL ** 3, KAPPA_MAX, k)
        return np.clip(k, -KAPPA_MAX, KAPPA_MAX)

    def _find(self, s):
        """(span, w, table row) at the distances ``s`` (already inside 0 … length)."""
        j = np.clip(np.searchsorted(self._s, s, side="right") - 1, 0, len(self._step) - 1)
        i, w0, dw = self._span[j], self._w[j], self._step[j]
        ds = self._s[j + 1] - self._s[j]
        f = np.where(ds > 0, (s - self._s[j]) / np.where(ds > 0, ds, 1.0), 0.0)
        for _ in range(3):                                 # Newton: the length from the row's start to w0 + f dw
            got, w = np.zeros(len(s)), f * dw
            for gx, gw in zip(_GX, _GW):
                v = self._d1(i, w0 + gx * w)
                got += gw * w * np.hypot(v[:, 0], v[:, 1])
            v = self._d1(i, w0 + w)
            rate = np.hypot(v[:, 0], v[:, 1]) * dw
            f = np.clip(f - (got - (s - self._s[j])) / np.maximum(rate, 1e-12 * np.maximum(dw, 1e-12)), 0.0, 1.0)
        return i, w0 + f * dw, j

    def _ask(self, s):
        """(flat s inside the curve, whole loops, the shape asked for)."""
        a = np.asarray(s, float)
        flat = np.atleast_1d(a).ravel()
        if self.closed:
            laps = np.floor(flat / self.length)
            laps = np.where((flat == self.length), 0.0, laps)
            return flat - laps * self.length, laps, a.shape
        return np.clip(flat, 0.0, self.length), np.zeros(len(flat)), a.shape

    # ---- what the callers read ------------------------------------------------------------------------------------
    def point(self, s):
        """(…, 2): the place at ``s`` (held at the ends; a loop goes round)."""
        q, _laps, shape = self._ask(s)
        i, w, _j = self._find(q)
        return self._d0(i, w).reshape(shape + (2,))

    def heading(self, s):
        """The direction of travel at ``s`` (rad, no jump of a whole turn along the curve)."""
        q, laps, shape = self._ask(s)
        i, w, j = self._find(q)
        raw = self._raw_heading(i, w)
        f = np.clip((w - self._w[j]) / self._step[j], 0.0, 1.0)
        near = self._tab_h[j] + f * (self._tab_h[j + 1] - self._tab_h[j])
        out = raw + 2 * math.pi * np.round((near - raw) / (2 * math.pi))
        if self.closed:
            out = out + laps * 2 * math.pi * round((self._tab_h[-1] - self._tab_h[0]) / (2 * math.pi))
        return out.reshape(shape) if shape else float(out[0])

    def curvature(self, s):
        """1 / radius at ``s`` (1/m, + = to the left)."""
        q, _laps, shape = self._ask(s)
        i, w, _j = self._find(q)
        out = self._kappa(i, w)
        return out.reshape(shape) if shape else float(out[0])

    def locate(self, xy, near=None, window: float = 8.0) -> tuple[float, float]:
        """(s of the nearest place on the curve, metres from it); ``near``: look only within ``window`` m of that s."""
        try:
            p = np.array((float(xy[0]), float(xy[1])))
        except (TypeError, ValueError, IndexError, KeyError, OverflowError):
            p = np.array((math.nan, math.nan))
        if not np.isfinite(p).all():
            raise PathError("That place is not a number.")
        lo, hi = 0.0, self.length
        if near is not None:
            lo, hi = max(float(near) - window, 0.0), min(float(near) + window, self.length)
            if hi <= lo:
                lo = hi = min(max(float(near), 0.0), self.length)
        a, b = np.searchsorted(self._s, (lo, hi))
        ss = np.unique(np.concatenate([[lo], self._s[a:b + 1][(self._s[a:b + 1] > lo) & (self._s[a:b + 1] < hi)], [hi]]))
        q = self.point(ss)
        d = np.hypot(*(q - p).T)
        # the best few pieces, each narrowed down (golden section would do; three rounds of 17 places are simpler)
        best = (math.inf, 0.0)
        for k in np.argsort(d)[:4]:
            l, r = ss[max(k - 1, 0)], ss[min(k + 1, len(ss) - 1)]
            for _ in range(8):
                t = np.linspace(l, r, 17)
                e = np.hypot(*(self.point(t) - p).T)
                m = int(np.argmin(e))
                l, r = t[max(m - 1, 0)], t[min(m + 1, 16)]
            best = min(best, (float(e[m]), float(t[m])))
        return best[1], best[0]

    def too_tight(self, r_min: float) -> list[Tight]:
        """The stretches that turn tighter than ``r_min`` metres, each with its tightest radius and where that is."""
        r_min = float(r_min)
        if not r_min > 0:
            return []
        bad = np.abs(self._tab_k) > (1.0 + 1e-9) / r_min
        edge = np.flatnonzero(np.diff(np.concatenate([[0], bad.astype(int), [0]])))
        out = []
        for a, b in zip(edge[::2], edge[1::2]):
            k = np.abs(self._tab_k[a:b])
            m = int(np.argmax(k))
            out.append(Tight(float(self._s[a]), float(self._s[b - 1]), float(1.0 / k[m]), float(self._s[a + m])))
        return out

    def at_to_s(self, at):
        """Metres along of a place counted in the given points (0 = the first)."""
        a = np.asarray(at, float)
        n = len(self._at_s)
        out = np.interp(np.clip(a, 0.0, n - 1), np.arange(n), self._at_s)
        return out if a.shape else float(out)

    def s_to_at(self, s):
        """The place counted in the given points of a distance along (a doubled point: the first of the two)."""
        a = np.asarray(s, float)
        ks, first = np.unique(self._at_s, return_index=True)
        # after a doubled point the count goes on from the last of the doubles
        last = len(self._at_s) - 1 - np.unique(self._at_s[::-1], return_index=True)[1]
        q = np.clip(np.atleast_1d(a), 0.0, self.length)
        j = np.clip(np.searchsorted(ks, q, side="right") - 1, 0, len(ks) - 2)
        f = (q - ks[j]) / (ks[j + 1] - ks[j])
        out = np.where(f <= 0.0, first[j].astype(float), last[j] + f * (first[j + 1] - last[j]))
        return out.reshape(a.shape) if a.shape else float(out[0])
