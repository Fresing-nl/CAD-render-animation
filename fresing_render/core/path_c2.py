"""A smooth line through clicked points: the C2 cubic spline with chord-length knots (task 0629a).

Study 0598 settled this curve for everything that drives (``tasks/0598/DRIVE-API.md`` §7: the steering never jumps).
A road's centre line is the same curve, so "Drive along this road" gives a vehicle exactly the road's line. This is
the ONE shared piece: the roads (``core/roads.py``) use it, and the drive core (0598 V0, ``core/drive_curve.py``) wraps
it – its ``start_dir``, ``end_dir`` and ``closed`` are DRIVE-API §6's.

Deterministic (CLAUDE.md 8, task 0184): only + - * / and sqrt – no LAPACK (``np.linalg.solve`` may differ in the last
bit per processor), no trig. The same points give the same dense line on any computer.

- ``helpers(points, closed)`` – hidden points on a span more than ``LONG`` x as long as its neighbour (DRIVE-API §7.1:
  a C2 bows off a long straight beside a short span); never shown, never stored, worked out again at every edit.
- ``tangents(P, start_dir, end_dir, closed)`` – the spline's first derivatives at the points (per metre of chord).
- ``Line(points, step, start_dir, end_dir, closed)`` – the dense line: ``xy`` (n x 2), ``s`` (metres along), ``t``
  (unit tangents), ``k`` (signed curvature, 1/m, + = turning left), ``knot_s`` (s at every clicked point – one
  per point given, a point clicked twice on one spot included), ``length``; a line that turns straight back on
  itself on a point (out and back along one line: no direction there) is refused (ValueError, in words);
  ``turns_back()``; ``at(s)``, ``offset(o)``, ``tightest()``.
"""

from __future__ import annotations

import math

import numpy as np

LONG = 2.5            # a span this many times as long as its neighbour gets helper points at that end
HELPERS = (0.35, 0.7, 1.05)   # where they go: shares of the short neighbour's length, from the shared point
SAME = 1e-6           # m: two clicked points closer than this are one point


def _clean(P, closed: bool = False, with_map: bool = False):
    """The points as an (n x 2) array, a point on top of the one before left out (and a loop's last point on its
    first). ``with_map`` also returns, per point given, the index of the point it became (a loop's last point drawn
    onto its first: n, the loop's end)."""
    try:
        P = np.asarray(P, float).reshape(-1, 2)
    except (TypeError, ValueError):
        raise ValueError("A line's points need x and y numbers") from None
    if len(P) < 2:
        raise ValueError("A line needs two points")
    if not np.isfinite(P).all():
        raise ValueError("A line's points must be numbers")
    d = np.diff(P, axis=0)
    keep = np.r_[True, (d[:, 0] * d[:, 0] + d[:, 1] * d[:, 1]) > SAME * SAME]
    where = np.cumsum(keep) - 1
    P = P[keep]
    if closed and len(P) > 1:
        e = P[-1] - P[0]
        if e[0] * e[0] + e[1] * e[1] <= SAME * SAME:          # a loop drawn back onto its first point
            P = P[:-1]
    if len(P) < 2:
        raise ValueError("A line needs two different points")
    if closed and len(P) < 3:
        raise ValueError("A loop needs three different points")
    return (P, where) if with_map else P


def _seg(P: np.ndarray, closed: bool) -> np.ndarray:
    Q = np.vstack([P, P[:1]]) if closed else P
    d = Q[1:] - Q[:-1]
    return np.sqrt(d[:, 0] * d[:, 0] + d[:, 1] * d[:, 1])


def helpers(points, closed: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """The points with hidden helpers added (DRIVE-API §7.1). Returns (m x 2) and, per row, the index of the clicked
    point it is (or -1 for a helper) – ``Line`` keeps the clicked points' places along the line. A loop's last span
    runs back to the first point (that point is not repeated)."""
    P = _clean(points, closed)
    n = len(P)
    seg = _seg(P, closed)
    ns = len(seg)
    out, idx = [P[0]], [0]
    for i in range(ns):
        a, b, L = P[i], P[(i + 1) % n], seg[i]
        u = (b - a) / L
        extra = []
        prev = i - 1 if i > 0 else (ns - 1 if closed else -1)
        nxt = i + 1 if i < ns - 1 else (0 if closed else -1)
        if prev >= 0 and L > LONG * seg[prev]:
            extra += [(f * seg[prev]) for f in HELPERS]
        if nxt >= 0 and L > LONG * seg[nxt]:
            extra += [L - f * seg[nxt] for f in reversed(HELPERS)]
        for d in sorted(d for d in extra if 0.0 < d < L):
            out.append(a + u * d)
            idx.append(-1)
        if i + 1 < n:
            out.append(b)
            idx.append(i + 1)
    return np.array(out), np.array(idx)


def _thomas(lo, di, up, rhs):
    """A tridiagonal solve in plain floats (rows of rhs are numbers or (x, y))."""
    n = len(di)
    c = [0.0] * n
    d = [None] * n
    c[0] = (up[0] / di[0]) if n > 1 else 0.0
    d[0] = rhs[0] / di[0]
    for i in range(1, n):
        m = di[i] - lo[i] * c[i - 1]
        c[i] = (up[i] / m) if i < n - 1 else 0.0
        d[i] = (rhs[i] - lo[i] * d[i - 1]) / m
    x = [None] * n
    x[-1] = d[-1]
    for i in range(n - 2, -1, -1):
        x[i] = d[i] - c[i] * x[i + 1]
    return x


def _cyclic(lo, di, up, rhs):
    """A cyclic tridiagonal solve (row 0 also holds ``lo[0]`` x x[n-1], row n-1 ``up[n-1]`` x x[0]): Sherman–Morrison
    on two plain Thomas solves."""
    n = len(di)
    a, b = lo[0], up[-1]
    g = -di[0]
    d2 = list(di)
    d2[0] = di[0] - g
    d2[-1] = di[-1] - a * b / g
    x = _thomas(lo, d2, up, rhs)
    u = [0.0] * n
    u[0], u[-1] = g, b
    z = _thomas(lo, d2, up, u)
    f = (x[0] + x[-1] * (a / g)) / (1.0 + z[0] + z[-1] * (a / g))
    return [x[i] - z[i] * f for i in range(n)]


def _unit(v, what: str) -> np.ndarray:
    v = np.asarray(v, float).reshape(2)
    if not np.isfinite(v).all():
        raise ValueError(f"The line's {what} must be numbers")
    L = math.sqrt(float(v[0] * v[0] + v[1] * v[1]))
    if L < 1e-12:
        raise ValueError(f"The line's {what} needs a direction")
    return v / L


def tangents(P: np.ndarray, start_dir=None, end_dir=None, closed: bool = False):
    """The C2 spline's first derivatives per metre of chord at the points P, and the chord lengths. Free ends are
    natural (no bend at the end); ``start_dir`` / ``end_dir`` clamp an end to a direction (a unit vector is made of
    it); ``closed`` makes a loop that is C2 at its first point too."""
    n = len(P)
    h = _seg(P, closed)
    lo, di, up = [0.0] * n, [0.0] * n, [0.0] * n
    rhs = [None] * n
    for i in range(n):
        if not closed and i in (0, n - 1):
            continue
        hp, hn = h[i - 1], h[i % len(h)]                       # the span before / after point i
        pp, pn = P[i - 1], P[(i + 1) % n]
        lo[i], di[i], up[i] = hn, 2.0 * (hp + hn), hp
        rhs[i] = 3.0 * (hn * (P[i] - pp) / hp + hp * (pn - P[i]) / hn)
    if closed:
        return np.array(_cyclic(lo, di, up, rhs)), h
    if start_dir is None:
        di[0], up[0], rhs[0] = 2.0, 1.0, 3.0 * (P[1] - P[0]) / h[0]
    else:
        di[0], up[0], rhs[0] = 1.0, 0.0, _unit(start_dir, "start direction")
    if end_dir is None:
        lo[-1], di[-1], rhs[-1] = 1.0, 2.0, 3.0 * (P[-1] - P[-2]) / h[-1]
    else:
        lo[-1], di[-1], rhs[-1] = 0.0, 1.0, _unit(end_dir, "end direction")
    return np.array(_thomas(lo, di, up, rhs)), h


class Line:
    """The dense C2 line through ``points`` (with helpers), a point about every ``step`` metres. A loop
    (``closed``) ends on its first point again (``xy[-1] == xy[0]``)."""

    def __init__(self, points, step: float = 0.25, start_dir=None, end_dir=None, closed: bool = False):
        if not (isinstance(step, (int, float)) and math.isfinite(step) and step > 0):
            raise ValueError("A line's step must be a number above 0")
        if closed and (start_dir is not None or end_dir is not None):
            raise ValueError("A loop has no ends to give a direction")
        _P, where = _clean(points, closed, with_map=True)
        P, idx = helpers(points, closed)
        self.closed = bool(closed)
        n = len(P)
        D, h = tangents(P, start_dir, end_dir, closed)
        xs, ds, dds, knot = [P[:1]], [D[:1] * h[0]], [np.zeros((1, 2))], [0]
        for i in range(len(h)):
            j = (i + 1) % n
            per = max(2, int(math.ceil(h[i] / step)))
            u = (np.arange(1, per + 1) / per)[:, None]
            p0, p1, m0, m1 = P[i], P[j], D[i] * h[i], D[j] * h[i]
            u2, u3 = u * u, u * u * u
            xs.append((2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1)
            ds.append((6 * u2 - 6 * u) * p0 + (3 * u2 - 4 * u + 1) * m0 + (-6 * u2 + 6 * u) * p1 + (3 * u2 - 2 * u) * m1)
            dds.append((12 * u - 6) * p0 + (6 * u - 4) * m0 + (-12 * u + 6) * p1 + (6 * u - 2) * m1)
            knot.append(knot[-1] + per)
        self.xy = np.vstack(xs)
        d1 = np.vstack(ds)
        d2 = np.vstack(dds)
        # the first row's second derivative: the spline's own at u = 0 of the first span
        p0, p1, m0, m1 = P[0], P[1 % n], D[0] * h[0], D[1 % n] * h[0]
        d2[0] = -6 * p0 - 4 * m0 + 6 * p1 - 2 * m1
        sp = np.sqrt(d1[:, 0] * d1[:, 0] + d1[:, 1] * d1[:, 1])
        tiny = sp <= 1e-9 * max(float(h.max()), 1.0)
        if tiny.any():                                       # a cusp on a point: out and back along one line
            raise ValueError("A line cannot turn straight back on itself – draw the way back as a second line")
        self.t = d1 / sp[:, None]
        self.k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / (sp * sp * sp)
        seg = self.xy[1:] - self.xy[:-1]
        self.s = np.r_[0.0, np.cumsum(np.sqrt(seg[:, 0] * seg[:, 0] + seg[:, 1] * seg[:, 1]))]
        self.length = float(self.s[-1])
        knot = np.array(knot)
        at = self.s[knot[:n][idx >= 0]]                     # s at every different point (helpers left out)
        if closed:
            at = np.r_[at, self.length]                     # a loop's last point drawn onto its first: its end
        self.knot_s = at[where]                             # s at every clicked point, a doubled click included

    def turns_back(self) -> bool:
        """Does the line reverse anywhere (two dense tangents more than 90° apart: a cusp, e.g. a loop through points
        on one line, or an end direction pointing back)? A road refuses such a line; a drive curve may start so."""
        t = self.t
        return bool(((t[1:, 0] * t[:-1, 0] + t[1:, 1] * t[:-1, 1]) < 0.0).any())

    def at(self, s):
        """Place, unit tangent and curvature at stations ``s`` (m; clipped to the line), between the dense points."""
        s = np.clip(np.asarray(s, float), 0.0, self.length)
        x = np.interp(s, self.s, self.xy[:, 0])
        y = np.interp(s, self.s, self.xy[:, 1])
        tx = np.interp(s, self.s, self.t[:, 0])
        ty = np.interp(s, self.s, self.t[:, 1])
        tl = np.sqrt(tx * tx + ty * ty)
        return np.stack([x, y], -1), np.stack([tx / tl, ty / tl], -1), np.interp(s, self.s, self.k)

    def offset(self, o: float) -> np.ndarray:
        """The line moved ``o`` metres to the left (a lane's middle: o < 0 is to the right)."""
        nrm = np.column_stack([-self.t[:, 1], self.t[:, 0]])
        return self.xy + nrm * o

    def tightest(self) -> float:
        """The tightest radius on the line (m; inf for a straight)."""
        k = float(np.abs(self.k).max())
        return math.inf if k < 1e-12 else 1.0 / k
