"""Study 0598 – curve kinds for a "drive path" (cars, trucks, vessels). Plain NumPy, no Blender, no SciPy.

Every candidate is a function ``f(points (n x 2), start_dir=None, end_dir=None, samples=None) -> dense (m x 2)``.
The dense line has ``samples`` pieces per span, so click k is ``dense[k * samples]`` (``samples_for`` gives the
count ``ride.Route`` uses: a dense point about every 2 cm of the longest span, at least 24).

  catmull          the app's centripetal Catmull-Rom (``core/camera_path._catmull_rom``), C1
  c2               study 0306's cubic spline, chord-length knots, C2, global (``ride.spline_c2``)
  c2_centripetal   the same C2 system with centripetal knots (sqrt of the chord)
  quintic          local C2: quintic Hermite pieces; first and second derivative at a click = those of the parabola
                   through the click and its two neighbours (centripetal knots; the first derivative is exactly the
                   Catmull-Rom tangent)
  c2_guard         c2 through the clicks plus helper points the app would add by itself on a span much longer than
  c2c_guard        its neighbour (``guards``; c2_guard: three per end, c2c_guard = c2_centripetal with two): the
                   remedy tried for "a long straight, then a corner clicked close together"

Tried and dropped (``tried_variants.py``): other second derivatives for the quintic, Akima-style weights.
  clothoid         a G2 clothoid spline: curvature linear in arc length between clicks and continuous at them
                   (Newton on headings / curvatures / lengths, started from ``c2``); global; can fail to converge
"""

from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PROTO = os.path.join(ROOT, "tasks", "0598", "proto")
for p in (ROOT, PROTO):
    if p not in sys.path:
        sys.path.insert(0, p)

from fresing_render.core import camera_path as CP      # noqa: E402
import ride as R                                        # noqa: E402


def clean(points) -> np.ndarray:
    P = np.asarray(points, float)[:, :2]
    keep = [0]
    for i in range(1, len(P)):
        if np.linalg.norm(P[i] - P[keep[-1]]) > CP.SAME:
            keep.append(i)
    return P[keep]


def samples_for(P, step: float = 0.02, least: int = 24) -> int:
    gaps = np.linalg.norm(np.diff(np.asarray(P, float)[:, :2], axis=0), axis=1)
    return max(least, int(np.ceil(gaps.max() / step)))


def _unit(v):
    v = np.asarray(v, float)[:2]
    return v / max(np.linalg.norm(v), 1e-12)


def _phantoms(P, start_dir, end_dir):
    """One point before the first and one after the last click, as far away as the first / last span is long, so
    that the parabola through (phantom, end, neighbour) heads exactly along the wanted direction at the end
    (no direction given: the camera path's mirrored end = straight on towards the neighbour)."""
    c0, c1 = P[1] - P[0], P[-1] - P[-2]
    if start_dir is None:
        a = P[0] - c0
    else:
        d = _unit(start_dir)
        a = P[1] - 2.0 * float(c0 @ d) * d              # |a - P0| = |P1 - P0| and (P1 - a) parallel to d
    if end_dir is None:
        b = P[-1] + c1
    else:
        d = _unit(end_dir)
        b = P[-2] + 2.0 * float(c1 @ d) * d
    return a, b


# ---------------------------------------------------------------------------------------------------------------
# 1. the app's centripetal Catmull-Rom
# ---------------------------------------------------------------------------------------------------------------

def catmull(points, start_dir=None, end_dir=None, samples=None) -> np.ndarray:
    P = clean(points)
    samples = samples or samples_for(P)
    a, b = _phantoms(P, start_dir, end_dir)
    E = np.vstack([a, P, b])
    E3 = np.column_stack([E, np.zeros(len(E))])
    pieces = [CP._catmull_rom(E3[i], E3[i + 1], E3[i + 2], E3[i + 3], samples) for i in range(len(P) - 1)]
    return np.vstack([pieces[0]] + [q[1:] for q in pieces[1:]])[:, :2]


# ---------------------------------------------------------------------------------------------------------------
# 2 / 3. the C2 cubic spline
# ---------------------------------------------------------------------------------------------------------------

def c2(points, start_dir=None, end_dir=None, samples=None) -> np.ndarray:
    P = clean(points)
    samples = samples or samples_for(P)
    return R.spline_c2(P, samples, start_dir, end_dir)


def _c2_knots(P, h, samples, start_dir, end_dir):
    """ride.spline_c2's system with any knot spacing ``h`` (a clamped end's derivative is scaled to the knots)."""
    n = len(P)
    chord = np.linalg.norm(np.diff(P, axis=0), axis=1)
    if n == 2 and start_dir is None and end_dir is None:
        return np.linspace(P[0], P[1], samples + 1)
    A = np.zeros((n, n))
    rhs = np.zeros((n, 2))
    i = np.arange(1, n - 1)
    A[i, i - 1] = h[i]
    A[i, i] = 2 * (h[i - 1] + h[i])
    A[i, i + 1] = h[i - 1]
    rhs[i] = 3 * (h[i, None] * (P[i] - P[i - 1]) / h[i - 1, None] + h[i - 1, None] * (P[i + 1] - P[i]) / h[i, None])
    if start_dir is not None:
        A[0, 0] = 1.0
        rhs[0] = _unit(start_dir) * chord[0] / h[0]
    else:
        A[0, 0], A[0, 1] = 2.0, 1.0
        rhs[0] = 3 * (P[1] - P[0]) / h[0]
    if end_dir is not None:
        A[-1, -1] = 1.0
        rhs[-1] = _unit(end_dir) * chord[-1] / h[-1]
    else:
        A[-1, -2], A[-1, -1] = 1.0, 2.0
        rhs[-1] = 3 * (P[-1] - P[-2]) / h[-1]
    D = np.linalg.solve(A, rhs)
    u = np.linspace(0.0, 1.0, samples + 1)[1:]
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1
    h10 = u ** 3 - 2 * u ** 2 + u
    h01 = -2 * u ** 3 + 3 * u ** 2
    h11 = u ** 3 - u ** 2
    out = [P[:1]]
    for k in range(n - 1):
        out.append(h00[:, None] * P[k] + h10[:, None] * D[k] * h[k] + h01[:, None] * P[k + 1]
                   + h11[:, None] * D[k + 1] * h[k])
    return np.vstack(out)


def c2_centripetal(points, start_dir=None, end_dir=None, samples=None) -> np.ndarray:
    P = clean(points)
    samples = samples or samples_for(P)
    h = np.sqrt(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-9))
    return _c2_knots(P, h, samples, start_dir, end_dir)


# ---------------------------------------------------------------------------------------------------------------
# 4. local C2: quintic Hermite pieces
# ---------------------------------------------------------------------------------------------------------------

def _quintic_pieces(P, D, A, h, samples):
    u = np.linspace(0.0, 1.0, samples + 1)[1:, None]
    u2, u3, u4, u5 = u ** 2, u ** 3, u ** 4, u ** 5
    H0 = 1 - 10 * u3 + 15 * u4 - 6 * u5
    H1 = u - 6 * u3 + 8 * u4 - 3 * u5
    H2 = 0.5 * u2 - 1.5 * u3 + 1.5 * u4 - 0.5 * u5
    H3 = 0.5 * u3 - u4 + 0.5 * u5
    H4 = -4 * u3 + 7 * u4 - 3 * u5
    H5 = 10 * u3 - 15 * u4 + 6 * u5
    out = [P[:1]]
    for k in range(len(P) - 1):
        hk = h[k]
        q = (H0 * P[k] + H1 * hk * D[k] + H2 * hk * hk * A[k] + H3 * hk * hk * A[k + 1] + H4 * hk * D[k + 1]
             + H5 * P[k + 1])
        q[-1] = P[k + 1]
        out.append(q)
    return np.vstack(out)


def _parabola(Ea, Eb, Ec, ta, tb, tc, t):
    """First and second derivative at parameter ``t`` of the parabola through Ea, Eb, Ec at ta < tb < tc."""
    fab = (Eb - Ea) / (tb - ta)[:, None]
    fbc = (Ec - Eb) / (tc - tb)[:, None]
    fabc = (fbc - fab) / (tc - ta)[:, None]
    return fab + (2 * t - ta - tb)[:, None] * fabc, 2 * fabc


def quintic(points, start_dir=None, end_dir=None, samples=None) -> np.ndarray:
    P = clean(points)
    samples = samples or samples_for(P)
    a, b = _phantoms(P, start_dir, end_dir)
    E = np.vstack([a, P, b])
    hh = np.sqrt(np.maximum(np.linalg.norm(np.diff(E, axis=0), axis=1), 1e-9))   # centripetal knots
    t = np.concatenate([[0.0], np.cumsum(hh)])
    D, A = _parabola(E[:-2], E[1:-1], E[2:], t[:-2], t[1:-1], t[2:], t[1:-1])
    return _quintic_pieces(P, D, A, hh[1:-1], samples)


def guards(points, count: int = 2, ratio: float = 2.5) -> np.ndarray:
    """The clicks plus helper points on long spans: where a span is more than ``ratio`` times as long as the span
    next to it, ``count`` points on the long span, one, two … neighbour-span lengths from the shared click (never
    past 45 % of the long span). People click a long straight and then a corner with three clicks close together:
    the helpers keep the straight straight."""
    P = clean(points)
    ch = np.linalg.norm(np.diff(P, axis=0), axis=1)
    out = [P[0]]
    for i in range(len(P) - 1):
        e = (P[i + 1] - P[i]) / ch[i]
        add = []
        if i > 0 and ch[i] > ratio * ch[i - 1]:
            add += [ch[i - 1] * j for j in range(1, count + 1) if ch[i - 1] * j < 0.45 * ch[i]]
        if i < len(P) - 2 and ch[i] > ratio * ch[i + 1]:
            add += [ch[i] - ch[i + 1] * j for j in range(1, count + 1) if ch[i + 1] * j < 0.45 * ch[i]]
        out += [P[i] + a * e for a in sorted(add)] + [P[i + 1]]
    return np.array(out)


def _guards3(points):
    return guards(points, 3)


def c2_guard(points, start_dir=None, end_dir=None, samples=None) -> np.ndarray:
    """``c2`` through the clicks and three helper points per long span's end (``guards``). The dense line then has
    ``samples`` pieces per span of ``guards(points, 3)``, not of the clicks."""
    P = guards(points, 3)
    samples = samples or samples_for(P)
    return R.spline_c2(P, samples, start_dir, end_dir)


def c2c_guard(points, start_dir=None, end_dir=None, samples=None) -> np.ndarray:
    """``c2_centripetal`` through the clicks and two helper points per long span's end."""
    P = guards(points, 2)
    samples = samples or samples_for(P)
    return c2_centripetal(P, start_dir, end_dir, samples)


# ---------------------------------------------------------------------------------------------------------------
# 5. a G2 clothoid spline (curvature piecewise linear in arc length)
# ---------------------------------------------------------------------------------------------------------------

_GX, _GW = np.polynomial.legendre.leggauss(16)
_GX, _GW = 0.5 * (_GX + 1.0), 0.5 * _GW


class NoClothoid(ValueError):
    pass


def clothoid(points, start_dir=None, end_dir=None, samples=None, info: dict | None = None) -> np.ndarray:
    P = clean(points)
    samples = samples or samples_for(P)
    n = len(P)
    if n == 2 and start_dir is None and end_dir is None:
        return np.linspace(P[0], P[1], samples + 1)
    # start values from the C2 spline
    g = R.spline_c2(P, 64, start_dir, end_dir)
    seg = np.linalg.norm(np.diff(g, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    hd = np.unwrap(np.arctan2(np.gradient(g[:, 1], s), np.gradient(g[:, 0], s)))
    kp = np.gradient(hd, s)
    L0 = s[64::64] - s[:-64:64]
    th0 = float(hd[0]) if start_dir is None else float(np.arctan2(start_dir[1], start_dir[0]))
    k0 = kp[::64].copy()
    free_k = np.ones(n, bool)
    if start_dir is None:
        free_k[0], k0[0] = False, 0.0
    if end_dir is None:
        free_k[-1], k0[-1] = False, 0.0
    th_end = None if end_dir is None else float(np.arctan2(end_dir[1], end_dir[0]))
    free_th = start_dir is None
    nk = int(free_k.sum())

    def unpack(X):
        """X (m, N) -> theta0 (m,), kappa (m, n), L (m, n - 1)."""
        j = 0
        if free_th:
            th = X[:, 0]
            j = 1
        else:
            th = np.full(len(X), th0)
        k = np.zeros((len(X), n))
        k[:, free_k] = X[:, j:j + nk]
        return th, k, X[:, j + nk:]

    def resid(X):
        th, k, L = unpack(X)
        thn = th[:, None] + np.concatenate([np.zeros((len(X), 1)),
                                            np.cumsum(0.5 * L * (k[:, :-1] + k[:, 1:]), axis=1)], axis=1)
        sq = L[:, :, None] * _GX[None, None, :]
        ang = thn[:, :-1, None] + k[:, :-1, None] * sq + (k[:, 1:] - k[:, :-1])[:, :, None] * sq * sq / (
            2.0 * L[:, :, None])
        dx = L * (np.cos(ang) * _GW).sum(-1)
        dy = L * (np.sin(ang) * _GW).sum(-1)
        r = [dx - (P[1:, 0] - P[:-1, 0])[None], dy - (P[1:, 1] - P[:-1, 1])[None]]
        if th_end is not None:
            e = thn[:, -1] - th_end
            r.append(((e + np.pi) % (2 * np.pi) - np.pi)[:, None])
        return np.concatenate(r, axis=1)

    x = np.concatenate(([np.array([th0])] if free_th else []) + [k0[free_k], L0])
    N = len(x)
    f = resid(x[None])[0]
    its, ok = 0, False
    for its in range(1, 41):
        if np.abs(f).max() < 1e-9:
            ok = True
            break
        h = 1e-6
        J = (resid(x[None] + h * np.eye(N)) - f[None]).T / h
        try:
            dx_ = np.linalg.solve(J, -f)
        except np.linalg.LinAlgError:
            break
        lam = 1.0
        while lam > 1e-3:
            xn = x + lam * dx_
            if (xn[-(n - 1):] > 0).all():
                fn = resid(xn[None])[0]
                if np.abs(fn).max() < np.abs(f).max() or np.abs(fn).max() < 1e-9:
                    break
            lam *= 0.5
        else:
            break
        x, f = xn, fn
    else:
        ok = np.abs(f).max() < 1e-9
    if np.abs(f).max() < 1e-7:
        ok = True
    if info is not None:
        info.update(iterations=its, residual=float(np.abs(f).max()), ok=bool(ok))
    if not ok:
        raise NoClothoid(f"no clothoid spline through these points (residual {np.abs(f).max():.2g} m)")
    th, k, L = unpack(x[None])
    th, k, L = th[0], k[0], L[0]
    thn = th + np.concatenate([[0.0], np.cumsum(0.5 * L * (k[:-1] + k[1:]))])
    out = [P[:1]]
    um = (np.arange(samples) + 0.5) / samples
    w3 = np.array([1.0, 4.0, 1.0]) / 6.0
    off = np.array([-0.5, 0.0, 0.5]) / samples
    for i in range(n - 1):
        sq = (um[:, None] + off[None, :]) * L[i]           # Simpson per dense step
        ang = thn[i] + k[i] * sq + (k[i + 1] - k[i]) * sq * sq / (2 * L[i])
        step = L[i] / samples
        q = P[i] + np.column_stack([np.cumsum((np.cos(ang) * w3).sum(1)) * step,
                                    np.cumsum((np.sin(ang) * w3).sum(1)) * step])
        q += (P[i + 1] - q[-1]) * (np.arange(1, samples + 1) / samples)[:, None]    # closure (well under a µm)
        out.append(q)
    return np.vstack(out)


CURVES = {"catmull": catmull, "c2": c2, "c2_centripetal": c2_centripetal, "quintic": quintic,
          "clothoid": clothoid, "c2_guard": c2_guard, "c2c_guard": c2c_guard}
MAIN = ("catmull", "c2", "c2_centripetal", "quintic", "clothoid")      # one piece per span of the clicks
KNOTS = {"c2_guard": _guards3, "c2c_guard": guards}                                           # candidates that add points of their own


# ---------------------------------------------------------------------------------------------------------------
# measuring a dense line the way ride.Route does
# ---------------------------------------------------------------------------------------------------------------

class Line:
    """A dense polyline measured like ``ride.Route``: a point every ``step`` (5 cm), heading, curvature smoothed over
    ``box`` samples. Route's own box is ``int(0.15 / 0.05)`` = 2 samples (the float division gives 2.99…), so 2 here:
    the same numbers as study 0306."""

    def __init__(self, dense, samples: int | None = None, step: float = 0.05, box: int = 2):
        d = np.asarray(dense, float)[:, :2]
        self.dense = d
        self.samples = samples
        self.s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))])
        self.length = float(self.s[-1])
        n = max(int(self.length / step), 8)
        self.ss = np.linspace(0.0, self.length, n + 1)
        self.xy = np.column_stack([np.interp(self.ss, self.s, d[:, 0]), np.interp(self.ss, self.s, d[:, 1])])
        t = np.gradient(self.xy, self.ss, axis=0)
        self.heading = np.unwrap(np.arctan2(t[:, 1], t[:, 0]))
        k = np.gradient(self.heading, self.ss)
        self.kappa = np.convolve(k, np.ones(box) / box, mode="same") if box > 1 else k
        self.at_click = self.s[::samples] if samples else None

    def too_tight(self, r_min: float):
        bad = np.abs(self.kappa) > 1.0 / r_min
        out, i = [], 0
        while i < len(bad):
            if bad[i]:
                j = i
                while j < len(bad) and bad[j]:
                    j += 1
                out.append((float(self.ss[i]), float(self.ss[j - 1]), float(1.0 / np.abs(self.kappa[i:j]).max())))
                i = j
            else:
                i += 1
        return out


def line(name: str, points, start_dir=None, end_dir=None, dense_step: float = 0.02, **kw) -> Line:
    """The candidate's curve through the clicks, measured. ``.knots`` = the points the curve was made through (the
    clicks, plus helper points for c2c_guard), ``.at_click`` = their distance along the curve."""
    P = clean(points)
    K = KNOTS[name](P) if name in KNOTS else P
    smp = samples_for(K, step=dense_step)
    ln = Line(CURVES[name](P, start_dir, end_dir, samples=smp), smp, **kw)
    ln.knots = K
    ln.clicks = P
    idx = [int(np.argmin(np.linalg.norm(K - p, axis=1))) for p in P]
    ln.click_s = ln.at_click[idx]
    return ln
