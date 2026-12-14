"""A smooth line through clicked points: the C2 cubic spline with chord-length knots (prep 0629 prototype).

Study 0598 settled this curve for everything that drives (``tasks/0598/DRIVE-API.md`` §7: the steering never jumps).
A road's centre line is the same curve, so "Drive along this road" gives a vehicle exactly the road's line. Proposed as
the ONE shared piece: the road task builds it first, the drive core (0598 V0, ``core/drive_curve.py``) wraps it.

Deterministic (CLAUDE.md 8, task 0184): only + - * / and sqrt – no LAPACK (``np.linalg.solve`` may differ in the last
bit per processor), no trig. The same points give the same dense line on any computer.

- ``helpers(points)`` – hidden points on a span more than ``LONG`` x as long as its neighbour (DRIVE-API §7.1: a C2
  bows off a long straight beside a short span); never shown, never stored, worked out again at every edit.
- ``Line(points, step)`` – the dense line: ``xy`` (n x 2), ``s`` (metres along), ``t`` (unit tangents), ``k``
  (signed curvature, 1/m, + = turning left), ``knot_s`` (s at every clicked point), ``length``.
"""

from __future__ import annotations

import math

import numpy as np

LONG = 2.5            # a span this many times as long as its neighbour gets helper points at that end
HELPERS = (0.35, 0.7, 1.05)   # where they go: shares of the short neighbour's length, from the shared point


def _clean(P) -> np.ndarray:
    P = np.asarray(P, float).reshape(-1, 2)
    if len(P) < 2:
        raise ValueError("A line needs two points")
    if not np.isfinite(P).all():
        raise ValueError("A line's points must be numbers")
    d = np.diff(P, axis=0)
    keep = np.r_[True, (d[:, 0] * d[:, 0] + d[:, 1] * d[:, 1]) > 1e-12]
    P = P[keep]
    if len(P) < 2:
        raise ValueError("A line needs two different points")
    return P


def helpers(points) -> np.ndarray:
    """The points with hidden helpers added (DRIVE-API §7.1). Returns (m x 2) and, per row, the index of the clicked
    point it is (or -1 for a helper) – ``Line`` keeps the clicked points' places along the line."""
    P = _clean(points)
    n = len(P)
    seg = np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1))
    out, idx = [P[0]], [0]
    for i in range(n - 1):
        a, b, L = P[i], P[i + 1], seg[i]
        u = (b - a) / L
        extra = []
        if i > 0 and L > LONG * seg[i - 1]:
            extra += [(f * seg[i - 1]) for f in HELPERS]
        if i < n - 2 and L > LONG * seg[i + 1]:
            extra += [L - f * seg[i + 1] for f in reversed(HELPERS)]
        for d in sorted(d for d in extra if 0.0 < d < L):
            out.append(a + u * d)
            idx.append(-1)
        out.append(b)
        idx.append(i + 1)
    return np.array(out), np.array(idx)


def _solve_tridiag(lo, di, up, rhs):
    """Thomas algorithm in plain floats (rows of rhs are (x, y))."""
    n = len(di)
    c = [0.0] * n
    d = [None] * n
    c[0] = up[0] / di[0]
    d[0] = rhs[0] / di[0]
    for i in range(1, n):
        m = di[i] - lo[i] * c[i - 1]
        c[i] = (up[i] / m) if i < n - 1 else 0.0
        d[i] = (rhs[i] - lo[i] * d[i - 1]) / m
    x = [None] * n
    x[-1] = d[-1]
    for i in range(n - 2, -1, -1):
        x[i] = d[i] - c[i] * x[i + 1]
    return np.array(x)


def tangents(P: np.ndarray) -> np.ndarray:
    """The C2 spline's first derivatives per unit of chord length (natural ends)."""
    n = len(P)
    h = np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1))
    lo, di, up = [0.0] * n, [0.0] * n, [0.0] * n
    rhs = [None] * n
    di[0], up[0], rhs[0] = 2.0, 1.0, 3.0 * (P[1] - P[0]) / h[0]
    for i in range(1, n - 1):
        lo[i], di[i], up[i] = h[i], 2.0 * (h[i - 1] + h[i]), h[i - 1]
        rhs[i] = 3.0 * (h[i] * (P[i] - P[i - 1]) / h[i - 1] + h[i - 1] * (P[i + 1] - P[i]) / h[i])
    lo[-1], di[-1], rhs[-1] = 1.0, 2.0, 3.0 * (P[-1] - P[-2]) / h[-1]
    return _solve_tridiag(lo, di, up, rhs), h


class Line:
    """The dense C2 line through ``points`` (with helpers), a point about every ``step`` metres."""

    def __init__(self, points, step: float = 0.25):
        P, idx = helpers(points)
        n = len(P)
        if n == 2:
            D = np.array([P[1] - P[0], P[1] - P[0]]) / math.sqrt(((P[1] - P[0]) ** 2).sum())
            h = np.array([math.sqrt(((P[1] - P[0]) ** 2).sum())])
        else:
            D, h = tangents(P)
        xs, ds, dds, knot = [P[:1]], [D[:1] * h[0]], [np.zeros((1, 2))], [0]
        for i in range(n - 1):
            per = max(2, int(math.ceil(h[i] / step)))
            u = (np.arange(1, per + 1) / per)[:, None]
            p0, p1, m0, m1 = P[i], P[i + 1], D[i] * h[i], D[i + 1] * h[i]
            u2, u3 = u * u, u * u * u
            xs.append((2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1)
            ds.append((6 * u2 - 6 * u) * p0 + (3 * u2 - 4 * u + 1) * m0 + (-6 * u2 + 6 * u) * p1 + (3 * u2 - 2 * u) * m1)
            dds.append((12 * u - 6) * p0 + (6 * u - 4) * m0 + (-12 * u + 6) * p1 + (6 * u - 2) * m1)
            knot.append(knot[-1] + per)
        self.xy = np.vstack(xs)
        d1 = np.vstack(ds)
        d2 = np.vstack(dds)
        sp = np.sqrt((d1 * d1).sum(1))
        self.t = d1 / sp[:, None]
        self.k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / (sp * sp * sp)
        seg = self.xy[1:] - self.xy[:-1]
        self.s = np.r_[0.0, np.cumsum(np.sqrt((seg * seg).sum(1)))]
        self.length = float(self.s[-1])
        knot = np.array(knot)
        self.knot_s = self.s[knot[idx >= 0]]          # s at every clicked point (helpers left out)

    def offset(self, o: float) -> np.ndarray:
        """The line moved ``o`` metres to the left (a lane's middle: o < 0 is to the right)."""
        nrm = np.column_stack([-self.t[:, 1], self.t[:, 0]])
        return self.xy + nrm * o

    def tightest(self) -> float:
        """The tightest radius on the line (m; inf for a straight)."""
        k = float(np.abs(self.k).max())
        return math.inf if k < 1e-12 else 1.0 / k
