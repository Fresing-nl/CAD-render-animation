"""The line of a railway track (task 0904a; hand-over note ``tasks/0904/RAIL-API.md``). No Blender.

A rail bend has ONE radius: a ``Line`` is a chain of straights, true arcs and transition curves (clothoids: the bend
grows evenly along them) – never a free spline. It is worked out from

- **corners** (``from_corners``): the clicked points are the corners of the straights; each gets a radius and a
  transition at either side. A bend that has no room gets smaller, keeping its shape, and says so (``Bend.want``);
- **two ends that are given** (``connect``, ``lead``): from a turnout's end to a point or to another turnout's end;
- **a map's points** (``core/rail_fit.py``).

Everything about a place on it is exact at any metre: ``at`` (place, direction, bend), ``locate`` (the metre and how far
beside), ``part`` (a stretch, also backwards), ``beside`` (the parallel: the same distance all along), ``bent`` (a
turnout's branch laid along a bent track), ``cross`` (where two lines cross).

SI, radians; x, y in the world; + = to the left of the direction of travel; the bend ``k`` = 1 / radius, + = to the left.
Past its ends a line goes straight on. The same numbers on every computer: sine and arc tangent are worked out here with
+ - * / and square roots only (CLAUDE.md 8, task 0184).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

TINY = 1e-9                 # m: a piece shorter than this is none
CHORD_SAG = 0.02            # m: how far the search polyline's chords lie beside the line at most
CHORD_MAX = 50.0            # m: the longest chord on a bend (a straight is one)
TURN_MAX = math.radians(170.0)   # a corner sharper than this is nearly "straight back": two corners are needed
R_HUGE = 100_000.0          # m: a bend wider than this counts as straight in words
R_LEAST = 1.0               # m: no bend is worked out tighter


class RailError(ValueError):
    """Something a track cannot be; the message says why in plain words."""


# --------------------------------------------------------------------------------------------------------------------
# sine, cosine, arc tangent with plain arithmetic
# --------------------------------------------------------------------------------------------------------------------

_P1, _P2 = 1.5707963267341256, 6.077100506506192e-11        # pi / 2 in two parts


def sincos(a):
    a = np.asarray(a, float)
    q = np.floor(a * (2.0 / math.pi) + 0.5)
    r = (a - q * _P1) - q * _P2
    r2 = r * r
    s = r * (1 + r2 * (-1 / 6 + r2 * (1 / 120 + r2 * (-1 / 5040 + r2 * (1 / 362880 + r2 * (
        -1 / 39916800 + r2 * (1 / 6227020800 - r2 / 1307674368000)))))))
    c = 1 + r2 * (-1 / 2 + r2 * (1 / 24 + r2 * (-1 / 720 + r2 * (1 / 40320 + r2 * (
        -1 / 3628800 + r2 * (1 / 479001600 - r2 / 87178291200))))))
    m = q - 4.0 * np.floor(q / 4.0)
    odd = (m == 1) | (m == 3)
    return np.where(odd, c, s) * np.where(m >= 2, -1.0, 1.0), np.where(odd, s, c) * np.where((m == 1) | (m == 2), -1.0, 1.0)


def atan(v):
    v = np.asarray(v, float)
    big = np.abs(v) > 1.0
    w = np.where(big, 1.0 / np.where(big, v, 1.0), v)
    for _ in range(2):
        w = w / (1.0 + np.sqrt(1.0 + w * w))
    w2 = w * w
    p = np.zeros(np.shape(w))
    for n in range(27, 0, -2):
        p = p * -w2 + 1.0 / n
    a = 4.0 * w * p
    return np.where(big, np.where(v > 0, 0.5, -0.5) * math.pi - a, a)


def atan2(y, x):
    y, x = np.asarray(y, float), np.asarray(x, float)
    ok = x != 0
    a = atan(y / np.where(ok, x, 1.0))
    a = np.where(ok, a, np.where(y > 0, 0.5 * math.pi, np.where(y < 0, -0.5 * math.pi, 0.0)))
    return np.where(ok & (x < 0), a + np.where(y >= 0, math.pi, -math.pi), a)


def sc(a: float) -> tuple:
    """``sincos`` of one number, the same to the last bit, without NumPy's cost."""
    q = math.floor(a * (2.0 / math.pi) + 0.5)
    r = (a - q * _P1) - q * _P2
    r2 = r * r
    s = r * (1 + r2 * (-1 / 6 + r2 * (1 / 120 + r2 * (-1 / 5040 + r2 * (1 / 362880 + r2 * (
        -1 / 39916800 + r2 * (1 / 6227020800 - r2 / 1307674368000)))))))
    c = 1 + r2 * (-1 / 2 + r2 * (1 / 24 + r2 * (-1 / 720 + r2 * (1 / 40320 + r2 * (
        -1 / 3628800 + r2 * (1 / 479001600 - r2 / 87178291200))))))
    return ((s, c), (c, -s), (-s, -c), (-c, s))[q % 4]


def direction(dx, dy) -> float:
    dx, dy = float(dx), float(dy)
    if dx == 0.0:
        return 0.5 * math.pi if dy > 0 else -0.5 * math.pi if dy < 0 else 0.0
    v = dy / dx
    big = abs(v) > 1.0
    w = 1.0 / v if big else v
    for _ in range(2):
        w = w / (1.0 + math.sqrt(1.0 + w * w))
    w2, p = w * w, 0.0
    for n in range(27, 0, -2):
        p = p * -w2 + 1.0 / n
    a = 4.0 * w * p
    if big:
        a = (0.5 if v > 0 else -0.5) * math.pi - a
    return a + (math.pi if dy >= 0 else -math.pi) if dx < 0 else a


def unit(h):
    s, c = sc(float(h))
    return np.array([c, s])


def wrap(a: float) -> float:
    """An angle in -pi … pi."""
    a = float(a)
    return a - 2.0 * math.pi * math.floor(a / (2.0 * math.pi) + 0.5)


# --------------------------------------------------------------------------------------------------------------------
# one piece
# --------------------------------------------------------------------------------------------------------------------

_GX, _GW = (a.reshape(12, 1) for a in np.polynomial.legendre.leggauss(12))
_GAUSS = tuple((float(g), float(w)) for g, w in zip(_GX[:, 0], _GW[:, 0]))


def _run(h, k, dk, u, more=None):
    """How far a piece gets after ``u`` metres: it starts in direction ``h`` with bend ``k`` that grows ``dk`` a metre.
    ``more``: angles as many as ``u``: their (sine, cosine) too – all angles go through ``sincos`` at once (for the few
    places a fit asks at a time that takes a third of the time; the same numbers to the last bit)."""
    h, k, dk, u = np.broadcast_arrays(*(np.asarray(v, float) for v in (h, k, dk, u)))
    shape = u.shape
    h, k, dk, u = h.ravel(), k.ravel(), dk.ravel(), u.ravel()
    n = len(u)
    # an arc in closed form (any length), a straight comes out of it exactly; a transition: 12 places of Gauss, all at once
    a = 0.5 * k * u
    ask = [a, h + a]
    if more is not None:
        ask.append(np.asarray(more, float).ravel())
    grows = dk != 0.0
    some = bool(grows.any())
    if some:
        uu = u[grows]
        v = 0.5 * uu * (1.0 + _GX)
        ask.append((h[grows] + v * (k[grows] + 0.5 * dk[grows] * v)).ravel())
    sn, cs = sincos(np.concatenate(ask))
    big = np.abs(a) > 1e-4
    q = np.where(big, sn[:n] / np.where(big, a, 1.0), 1.0 - a * a / 6.0)
    x, y = u * q * cs[n:2 * n], u * q * sn[n:2 * n]
    if some:
        g = n * (2 if more is None else 3)
        sg, cg = sn[g:].reshape(12, -1), cs[g:].reshape(12, -1)
        px, py = np.zeros(len(uu)), np.zeros(len(uu))
        for i in range(12):
            px = px + _GW[i, 0] * cg[i]
            py = py + _GW[i, 0] * sg[i]
        x[grows], y[grows] = 0.5 * uu * px, 0.5 * uu * py
    x, y = x.reshape(shape), y.reshape(shape)
    if more is None:
        return x, y
    return x, y, sn[2 * n:3 * n].reshape(shape), cs[2 * n:3 * n].reshape(shape)


class Line:
    """A chain of pieces (length, bend at its start, bend at its end). Made once, never changed. ``closed``: it ends where
    it begins and has no ends: a metre below 0 or past its length goes on round it."""

    def __init__(self, x: float, y: float, h: float, pieces, bends=(), closed: bool = False):
        out = []
        for L, k0, k1 in pieces:
            L, k0, k1 = float(L), float(k0), float(k1)
            if not (math.isfinite(L) and math.isfinite(k0) and math.isfinite(k1)):
                raise RailError("A track's line needs numbers")
            if L <= TINY:
                continue
            if out and out[-1][1] == out[-1][2] == k0 == k1:            # one straight, one arc: one piece
                out[-1] = (out[-1][0] + L, k0, k1)
                continue
            n = 1 if k0 == k1 else max(1, math.ceil(max(abs(k0), abs(k1)) * L / 1.5))     # (the sums stay exact)
            for i in range(n):
                out.append((L / n, k0 + (k1 - k0) * i / n, k0 + (k1 - k0) * (i + 1) / n))
        if not out:
            raise RailError("A track needs a length")
        self.L = np.array([p[0] for p in out])
        self.k0 = np.array([p[1] for p in out])
        self.k1 = np.array([p[2] for p in out])
        self.s = np.concatenate([[0.0], np.cumsum(self.L)])
        self.dk = np.where(self.k0 == self.k1, 0.0, (self.k1 - self.k0) / self.L)
        self.h = float(h) + np.concatenate([[0.0], np.cumsum(0.5 * (self.k0 + self.k1) * self.L)])
        dx, dy = _run(self.h[:-1], self.k0, self.dk, self.L)
        self.x = float(x) + np.concatenate([[0.0], np.cumsum(dx)])
        self.y = float(y) + np.concatenate([[0.0], np.cumsum(dy)])
        self.length = float(self.s[-1])
        self.bends = tuple(bends)
        self.closed = bool(closed)
        self.base = None                                   # ``beside``: (own metres, the other line's), straight between
        self._poly = None
        self.corners = ()                                  # the corners it was made from (``from_corners``)
        self.put_in = 0                                    # corners ``lead`` put in before the first point

    # ---- asked at any metre ------------------------------------------------------------------------------------------
    def _piece(self, s):
        return np.clip(np.searchsorted(self.s, s, "right") - 1, 0, len(self.L) - 1)

    def on(self, s):
        """The metres ``s`` on the line: round and round a closed one, no further than the ends of any other."""
        s = np.asarray(s, float)
        if not self.closed:
            return np.clip(s, 0.0, self.length)
        return np.where((s < 0.0) | (s > self.length), np.mod(s, self.length), s)

    def heading(self, s):
        s = self.on(s)
        i = self._piece(s)
        u = s - self.s[i]
        return self.h[i] + u * (self.k0[i] + 0.5 * self.dk[i] * u)

    def k(self, s):
        """The bend (1/m); at a joint of two pieces the one ahead; 0 past the ends."""
        s = self.on(s) if self.closed else np.asarray(s, float)
        i = self._piece(s)
        return np.where((s < 0.0) | (s > self.length), 0.0, self.k0[i] + self.dk[i] * (s - self.s[i]))

    def at(self, s):
        """(places (…, 2), directions as unit vectors (…, 2), bends (…))."""
        s = self.on(s) if self.closed else np.asarray(s, float)
        c = np.clip(s, 0.0, self.length)
        i = self._piece(c)
        u = c - self.s[i]
        h, k0, dk = self.h[i], self.k0[i], self.dk[i]
        dx, dy, sn, cs = _run(h, k0, dk, u, h + u * (k0 + 0.5 * dk * u))
        e = s - c
        return (np.stack([self.x[i] + dx + e * cs, self.y[i] + dy + e * sn], -1), np.stack([cs, sn], -1),
                np.where(e == 0.0, k0 + dk * u, 0.0))

    def side(self, s, o):
        """The places ``o`` metres to the left of the metres ``s``."""
        p, t, _k = self.at(s)
        o = np.asarray(o, float)
        return np.stack([p[..., 0] - o * t[..., 1], p[..., 1] + o * t[..., 0]], -1)

    def pieces(self) -> list:
        return [(float(a), float(b), float(c)) for a, b, c in zip(self.L, self.k0, self.k1)]

    @property
    def start(self):
        return (float(self.x[0]), float(self.y[0]), float(self.h[0]))

    @property
    def end(self):
        return (float(self.x[-1]), float(self.y[-1]), float(self.h[-1]))

    # ---- a chain of chords: for searching and drawing -----------------------------------------------------------------
    def chords(self):
        """(places, metres) of points along the line whose chords lie within ``CHORD_SAG`` of it."""
        if self._poly is None:
            ss = [np.zeros(1)]
            for i in range(len(self.L)):
                kk = max(abs(self.k0[i]), abs(self.k1[i]))
                n = 1 if kk == 0 else math.ceil(self.L[i] / min(CHORD_MAX, math.sqrt(8.0 * CHORD_SAG / kk)))
                ss.append(self.s[i] + self.L[i] * np.arange(1, n + 1) / n)
            s = np.concatenate(ss)
            self._poly = (self.at(s)[0], s)
        return self._poly

    def box(self, more: float = 0.0):
        p, _s = self.chords()
        m = more + CHORD_SAG
        return (float(p[:, 0].min()) - m, float(p[:, 1].min()) - m, float(p[:, 0].max()) + m, float(p[:, 1].max()) + m)

    def locate(self, X, Y, far: float | None = None):
        """For points (any shape): the metre of the nearest place, how far beside it (+ = left) and how far past an
        end (0 along the line). ``far``: points further than this from the line may get ``past`` = infinity (quicker for
        a small window on a long line; the others get the same numbers to the last bit)."""
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        x, y = X.ravel(), Y.ravel()
        P, S = self.chords()
        if far is None or not len(x):
            s, o, past = self._refine(nearest(P, S, x, y, only=_may_be(P, x, y))[0], x, y)
            return s.reshape(X.shape), o.reshape(X.shape), past.reshape(X.shape)
        out = [np.full(len(x), v) for v in (0.0, np.inf, np.inf)]
        lo, hi = np.minimum(P[:-1], P[1:]), np.maximum(P[:-1], P[1:])
        r = far + 2.0 * CHORD_SAG + 0.01
        j = np.nonzero((lo[:, 0] <= x.max() + r) & (hi[:, 0] >= x.min() - r) &
                       (lo[:, 1] <= y.max() + r) & (hi[:, 1] >= y.min() - r))[0]
        if len(j):
            s, d2 = nearest(P, S, x, y, only=j)
            on = np.nonzero(d2 <= r * r)[0]
            if len(on):
                for a, v in zip(out, self._refine(s[on], x[on], y[on])):
                    a[on] = v
        return tuple(a.reshape(X.shape) for a in out)

    def locate_near(self, x, y, far: float, block: int = 200):
        """``locate`` with ``far`` for many points that follow each other, as those along another line do: a block of them
        lies in a small box, so a long line costs hardly more than a short one."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        rows = [self.locate(x[i:i + block], y[i:i + block], far) for i in range(0, len(x), block)]
        return tuple(np.concatenate(v) for v in zip(*rows)) if rows else (np.zeros(0),) * 3

    def _refine(self, s, x, y) -> tuple:
        for _ in range(3):                                 # (always as often: the same numbers in any window)
            p, t, k = self.at(s)
            dx, dy = x - p[:, 0], y - p[:, 1]
            f = dx * t[:, 0] + dy * t[:, 1]
            o = dy * t[:, 0] - dx * t[:, 1]
            s = self.on(s + f / np.maximum(1.0 - k * o, 0.2))
        p, t, _k = self.at(s)
        dx, dy = x - p[:, 0], y - p[:, 1]
        along = dx * t[:, 0] + dy * t[:, 1]
        o = dy * t[:, 0] - dx * t[:, 1]
        if self.closed:
            return s, o, np.zeros(len(s))
        past = np.where(s <= 0.0, np.maximum(-along, 0.0), np.where(s >= self.length, np.maximum(along, 0.0), 0.0))
        return s, o, past

    # ---- other lines from this one ------------------------------------------------------------------------------------
    def part(self, a: float, b: float) -> "Line":
        """The stretch from metre ``a`` to ``b`` (``b`` < ``a``: driven backwards; past an end: straight on; a closed
        line: on round it)."""
        if b < a:
            return self.part(b, a).turned()
        if b - a <= TINY:
            raise RailError("A stretch of track needs a length")
        out = []
        if self.closed:
            r = math.floor(a / self.length) * self.length
            a, b = a - r, b - r
            if b > self.length:
                n = math.floor(b / self.length)
                ps = [*Line.part(self.opened(), a, self.length).pieces(), *self.pieces() * (n - 1)] if self.length - a > TINY \
                    else self.pieces() * (n - 1)
                if b - n * self.length > TINY:
                    ps += Line.part(self.opened(), 0.0, b - n * self.length).pieces()
                p, _t, _k = self.at(a)
                return Line(p[0], p[1], self.heading(a), ps)
        if a < 0.0:
            out.append((min(b, 0.0) - a, 0.0, 0.0))
        for i in range(len(self.L)):
            u0, u1 = max(a - self.s[i], 0.0), min(b - self.s[i], self.L[i])
            if u1 - u0 > TINY:
                e0 = self.k0[i] if u0 == 0.0 else self.k0[i] + self.dk[i] * u0
                e1 = self.k1[i] if u1 == self.L[i] else self.k0[i] + self.dk[i] * u1
                out.append((u1 - u0, e0, e1))
        if b > self.length:
            out.append((b - max(a, self.length), 0.0, 0.0))
        p, _t, _k = self.at(a)
        return Line(p[0], p[1], self.heading(a), out)

    def opened(self) -> "Line":
        """The same line with two ends."""
        return self if not self.closed else Line(*self.start, self.pieces(), self.bends)

    def turned(self) -> "Line":
        """The same line from its other end."""
        x, y, h = self.end
        return Line(x, y, h + math.pi, [(L, -k1, -k0) for L, k0, k1 in reversed(self.pieces())], (), self.closed)

    def bent(self, pieces) -> "Line":
        """The bends of ``pieces`` added to this line's own, from its start: how a turnout is laid along a bent track
        (1 / R' = 1 / R + 1 / R of the track). As long as ``pieces``."""
        cut = {0.0}
        at, u = [], 0.0
        for L, a, b in pieces:
            at.append((u, u + L, a, b))
            u += L
            cut.add(u)
        cut |= {float(s) for s in self.s if s < u}
        cut = sorted(cut)
        cut = [c for i, c in enumerate(cut) if i == 0 or c - cut[i - 1] > TINY]
        out = []
        for a, b in zip(cut, cut[1:]):
            m = 0.5 * (a + b)
            u0, u1, p, q = next((v for v in at if v[0] <= m <= v[1]), at[-1])
            i = int(self._piece(m))
            own = [self.k0[i] + self.dk[i] * (c - self.s[i]) if m < self.length else 0.0 for c in (a, b)]
            add = [p + (q - p) * (c - u0) / (u1 - u0) for c in (a, b)]
            out.append((b - a, own[0] + add[0], own[1] + add[1]))
        x, y, h = self.start
        return Line(x, y, h, out)

    def beside(self, o: float) -> "Line":
        """The line ``o`` metres to the left (- = right), the same distance all along: straights stay as long, arcs keep
        their middle, transitions are followed in short pieces (within 0.1 mm)."""
        if o == 0.0:
            return self
        kk = np.concatenate([self.k0, self.k1])
        if (1.0 - kk * o).min() < 0.05:
            raise RailError(f"There is no track {abs(o):.1f} m beside this one: the bend is tighter than that")
        out, along = [], []
        for L, k0, k1 in self.pieces():
            if k0 == k1:
                out.append((L * (1.0 - o * k0), k0 / (1.0 - o * k0), k0 / (1.0 - o * k0)))
                along.append(L)
                continue
            n = 12
            for i in range(n):
                a, b = k0 + (k1 - k0) * i / n, k0 + (k1 - k0) * (i + 1) / n
                turn = 0.5 * (a + b) * L / n
                qa, qb = a / (1.0 - o * a), b / (1.0 - o * b)
                long = L / n - o * turn
                fix = turn / long - 0.5 * (qa + qb)                      # the turn of the piece stays exact
                out.append((long, qa + fix, qb + fix))
                along.append(L / n)
        p = self.side(0.0, o)
        ln = Line(p[0], p[1], self.h[0], out, (), self.closed)
        ln.base = tuple(np.concatenate([[0.0], np.cumsum(v)]) for v in ([q[0] for q in out], along))
        return ln


def nearest(P, S, x, y, block: int = 2_000_000, only=None):
    """The metre of the nearest place on the chain of chords ``P`` (metres ``S``) and how far off it is, squared, for every point;
    ``only`` these chords."""
    A, D = P[:-1], P[1:] - P[:-1]
    S0, S1 = S[:-1], S[1:]
    if only is not None:
        A, D, S0, S1 = A[only], D[only], S0[only], S1[only]
    L2 = D[:, 0] ** 2 + D[:, 1] ** 2
    out, off = np.zeros(len(x)), np.zeros(len(x))
    step = max(1, block // max(len(A), 1))
    for i in range(0, len(x), step):
        px, py = x[i:i + step, None] - A[None, :, 0], y[i:i + step, None] - A[None, :, 1]
        t = np.clip((px * D[:, 0] + py * D[:, 1]) / L2, 0.0, 1.0)
        qx, qy = px - t * D[:, 0], py - t * D[:, 1]
        q = qx * qx + qy * qy
        j = q.argmin(1)
        n = np.arange(len(j))
        out[i:i + step] = S0[j] + t[n, j] * (S1[j] - S0[j])
        off[i:i + step] = q[n, j]
    return out, off


def _may_be(P, x, y):
    """The chords that can be the nearest one to some of the points (None = all): a few points lie together, a line is kilometres long. The
    middle of the points lies ``d`` off the line and they within ``r`` of it, so none of them is further than d + r from it: a chord further
    than d + 2 r from the middle is never the nearest. The answers are the same to the last bit."""
    if len(P) < 60 or len(x) < 2:
        return None
    c = np.array([0.5 * (x.min() + x.max()), 0.5 * (y.min() + y.max())])
    r = math.sqrt(float(((x - c[0]) ** 2 + (y - c[1]) ** 2).max()))
    D = P[1:] - P[:-1]
    q = c - P[:-1]
    t = np.clip((q * D).sum(1) / (D * D).sum(1), 0.0, 1.0)
    d = np.sqrt(((q - t[:, None] * D) ** 2).sum(1))
    j = np.flatnonzero(d <= float(d.min()) + 2.0 * r + 1e-6)
    return j if len(j) < 0.7 * len(d) else None


def chain(lines) -> Line:
    """Lines that follow each other as one (the first one's place counts)."""
    x, y, h = lines[0].start
    return Line(x, y, h, [p for ln in lines for p in ln.pieces()])


def _same_metre(ln: Line, s: float, m: float) -> bool:
    d = abs(s - m)
    return min(d, abs(ln.length - d)) < 1e-3 if ln.closed else d < 1e-3


def cross(a: Line, b: Line) -> list:
    """Where two lines cross: [(metre on a, metre on b, angle from a to b, -pi … pi)], along ``a``."""
    PA, SA = a.chords()
    PB, SB = b.chords()
    out = []
    qa, qb = PB[:-1], PB[1:]
    lo, hi = np.minimum(qa, qb) - 0.1, np.maximum(qa, qb) + 0.1
    for i in range(len(PA) - 1):
        p, r = PA[i], PA[i + 1] - PA[i]
        q0, q1 = np.minimum(p, PA[i + 1]), np.maximum(p, PA[i + 1])
        for j in np.nonzero((lo[:, 0] <= q1[0]) & (hi[:, 0] >= q0[0]) & (lo[:, 1] <= q1[1]) & (hi[:, 1] >= q0[1]))[0]:
            d = qb[j] - qa[j]
            den = r[0] * d[1] - r[1] * d[0]
            if abs(den) < 1e-12 * math.sqrt((r @ r) * (d @ d)):
                continue
            w = qa[j] - p
            t, u = (w[0] * d[1] - w[1] * d[0]) / den, (w[0] * r[1] - w[1] * r[0]) / den
            if not (-0.05 <= t <= 1.05 and -0.05 <= u <= 1.05):
                continue
            s, v, ok = SA[i] + t * (SA[i + 1] - SA[i]), SB[j] + u * (SB[j + 1] - SB[j]), False
            for _ in range(12):
                pa, ta, _ = a.at(s)
                pb, tb, _ = b.at(v)
                e = pb - pa
                den = ta[0] * tb[1] - ta[1] * tb[0]
                if abs(den) < 1e-9:
                    break
                ds, dv = (e[0] * tb[1] - e[1] * tb[0]) / den, (e[0] * ta[1] - e[1] * ta[0]) / den
                s, v = s + ds, v + dv
                if abs(ds) + abs(dv) < 1e-10:
                    ok = True
                    break
            if not ok or not (a.closed or -1e-6 <= s <= a.length + 1e-6) or not (b.closed or -1e-6 <= v <= b.length + 1e-6):
                continue
            s, v = (float(q.on(m)) if q.closed else m for q, m in ((a, s), (b, v)))
            if not any(_same_metre(a, s, c[0]) and _same_metre(b, v, c[1]) for c in out):
                out.append((float(s), float(v), float(wrap(b.heading(v) - a.heading(s)))))
    return sorted(out)


# --------------------------------------------------------------------------------------------------------------------
# bends at corners
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Bend:
    """One bend as it came out. ``want``: the radius that was asked for (0 = the app chose); ``share`` < 1: there was no
    room, everything about it was made this much smaller."""
    a: float                 # from this metre
    b: float                 # to this one
    r: float                 # radius, m
    into: float              # transition before the arc, m
    out: float               # and after it
    turn: float              # how far it turns, + = left
    corner: int              # the corner's number (in ``Laid.bends``: which of the track's radii, -1 = the app's own)
    want: float = 0.0
    share: float = 1.0


def _spiral(r: float, L: float):
    """A transition from straight to radius r: (its turn, how far the arc shifts inwards, where the arc's own tangent
    point lies along the leg)."""
    if L <= 0.0:
        return 0.0, 0.0, 0.0
    th = 0.5 * L / r
    if L / r < 1.5:
        x = y = 0.0
        for g, w in _GAUSS:
            v = 0.5 * (1.0 + g)
            s, c = sc(th * v * v)
            x += w * c
            y += w * s
        x, y = 0.5 * L * x, 0.5 * L * y
    else:
        x, y, _h = Line(0, 0, 0, [(L, 0.0, 1.0 / r)]).end
    s, c = sc(th)
    return th, y - r * (1.0 - c), x - r * s


def tangents(turn: float, r: float, into: float, out: float):
    """(leg used before the corner, leg after it, into, out): transitions too long for the turn are made shorter."""
    d = abs(turn)
    if (into + out) > 2.0 * r * d:
        f = 2.0 * r * d / (into + out)
        into, out = into * f, out * f
    _t1, p1, q1 = _spiral(r, into)
    _t2, p2, q2 = (_t1, p1, q1) if out == into else _spiral(r, out)
    s, c = sc(d)
    if p1 == p2:
        t = (r + p1) * s / (1.0 + c)
        return q1 + t, q2 + t, into, out
    a, b = q1 + ((r + p2) - (r + p1) * c) / s, q2 + ((r + p1) - (r + p2) * c) / s
    if min(a, b) <= 0.0:                                  # (a small turn, two very different transitions)
        m = 0.5 * (into + out)
        return tangents(turn, r, m, m)
    return a, b, into, out


def from_corners(points, radii=(), transitions=None, rule=None, closed: bool = False, only_bends: bool = False):
    """The line whose straights run through ``points`` (its ends: the first and last one, unless ``closed``).

    ``radii``: per point between the ends (closed: per point) a radius, 0 / None = the app chooses. ``transitions``: per
    such point a length, or (before, after), None = by the rule. ``rule(turn, room, r)`` -> (radius, before, after): what
    a corner gets – ``r`` 0 when the radius is free, ``room`` = the leg it may use (None -> 300 m and no transitions).
    ``line.bends`` tells what every corner got. ``only_bends``: just (these, the length)."""
    P = [np.array([float(p[0]), float(p[1])]) for p in points]
    if not all(np.isfinite(p).all() for p in P):
        raise RailError("A track's points need x and y")
    n = len(P)
    if n < (3 if closed else 2):
        raise RailError("A track that closes needs three points or more" if closed else "A track needs two points")
    idx = list(range(n)) if closed else list(range(1, n - 1))
    legs = [P[(i + 1) % n] - P[i] for i in range(n if closed else n - 1)]
    size = [math.sqrt(v[0] * v[0] + v[1] * v[1]) for v in legs]
    if min(size) < 1e-6:
        raise RailError("Two of a track's points lie on each other")
    head = [direction(*v) for v in legs]
    rule = rule or (lambda turn, room, r: (r or 300.0, 0.0, 0.0))
    radii = list(radii) + [0] * (len(idx) - len(radii))
    trans = list(transitions or ()) + [None] * (len(idx) - len(transitions or ()))
    C = []
    for j, i in enumerate(idx):
        turn = float(wrap(head[i] - head[i - 1]))
        if abs(turn) > TURN_MAX:
            raise RailError("A track cannot turn straight back at one point: give the turn two points or more")
        want = float(radii[j] or 0.0)
        room = min(size[i - 1], size[i]) * (0.5 if n > 3 or closed else 1.0)
        r, a, b = rule(turn, room, want)
        if want:
            r = want
        if trans[j] is not None:
            a, b = trans[j] if isinstance(trans[j], (tuple, list)) else (trans[j], trans[j])
        r, a, b = max(float(r), R_LEAST), max(float(a), 0.0), max(float(b), 0.0)
        if abs(turn) < 1e-9:
            C.append([i, turn, r, 0.0, 0.0, 0.0, 0.0, want, 1.0])
            continue
        t0, t1, a, b = tangents(turn, r, a, b)
        C.append([i, turn, r, a, b, t0, t1, want, 1.0])
    # room: a leg is shared by the bends at its two ends; a bend that has too little is made smaller, all of it alike
    m = len(C)
    at = {c[0]: c for c in C}
    share = {i: 1.0 for i in at}
    for turnround in range(5):
        new = {}
        for i, c in at.items():
            f = 1.0
            for leg, mine, other, theirs in ((i - 1, 5, (i - 1) % n if closed else i - 1, 6),
                                             (i, 6, (i + 1) % n if closed else i + 1, 5)):
                o = at.get(other)
                if c[mine] <= 0.0:
                    continue
                t2 = o[theirs] if o is not None and (closed or 0 < other < n - 1) else 0.0
                L = size[leg]
                half = L * c[mine] / (c[mine] + t2) if t2 else L
                free = L - t2 * share.get(other, 1.0) if t2 else L
                f = min(f, max(half, free if turnround else half) / c[mine])
            new[i] = min(1.0, f)
        share = new
        if not turnround and all(f == 1.0 for f in new.values()):
            break                                         # (room for all of them: the next rounds say the same)
    for _ in range(2):                                    # nobody takes more than there is
        for i, c in at.items():
            leg, other = i, ((i + 1) % n if closed else i + 1)
            o = at.get(other)
            use = c[6] * share[i] + (o[5] * share[other] if o is not None else 0.0)
            if use > size[leg]:
                f = size[leg] / use
                share[i] *= f
                if o is not None:
                    share[other] *= f
        if not closed and m and at[1][5] * share[1] > size[0]:
            share[1] = size[0] / at[1][5]
    out, bends, s = [], [], 0.0
    first = C[0][0] if closed else 0

    def leg_left(i):                                      # the straight between the bends at both ends of leg i
        a, b = at.get(i), at.get((i + 1) % n if closed else i + 1)
        return size[i] - (a[6] * share[i] if a else 0.0) - (b[5] * share[b[0]] if b else 0.0)

    for i in ([(first + j) % n for j in range(n)] if closed else range(n - 1)):
        straight = max(leg_left(i), 0.0)
        if straight > TINY:
            out.append((straight, 0.0, 0.0))
            s += straight
        c = at.get((i + 1) % n if closed else i + 1)
        if c is None or abs(c[1]) < 1e-9:
            continue
        f = share[c[0]]
        r, a, b = c[2] * f, c[3] * f, c[4] * f
        k = math.copysign(1.0 / r, c[1])
        arc = max(abs(c[1]) * r - 0.5 * (a + b), 0.0)
        out += [(a, 0.0, k), (arc, k, k), (b, k, 0.0)]
        bends.append(Bend(s, s + a + arc + b, r, a, b, c[1], c[0], c[7], f))
        s += a + arc + b
    if only_bends:
        return bends, s
    if closed:
        p, t = P[first], legs[first] / size[first]
        p = p + t * (at[first][6] * share[first])
        ln = Line(p[0], p[1], head[first], out, bends, True)
    else:
        ln = Line(P[0][0], P[0][1], head[0], out, bends)
    ln.corners = tuple((float(p[0]), float(p[1])) for p in P)
    return ln


# --------------------------------------------------------------------------------------------------------------------
# from an end that is given
# --------------------------------------------------------------------------------------------------------------------

def _corner_on_ray(p, h, q, rule, r: float):
    """How far to go from ``p`` in direction ``h`` before turning to ``q``, so that the bend starts at once: metres."""
    d, v = unit(h), np.asarray(q, float) - p
    along, beside = float(v @ d), float(d[0] * v[1] - d[1] * v[0])
    if abs(beside) < 1e-6 * max(1.0, abs(along)) and along > 0:
        return None                                       # straight ahead

    def used(a):
        w = v - a * d
        L = float(np.sqrt(w @ w))
        if L < 1e-6:
            return None
        turn = float(wrap(direction(*w) - h))
        if abs(turn) > TURN_MAX:
            return None
        rr, i, o = rule(turn, max(a, L), r)
        t0, t1, _i, _o = tangents(turn, r or rr, i, o)
        return t0, t1, L

    far = float(np.sqrt(v @ v))
    best, last = None, 0.0
    for a in np.linspace(0.0, max(far, along) * 1.5, 121)[1:]:
        u = used(a)
        if u is not None and u[0] <= a and u[1] <= u[2]:
            lo, hi = last, float(a)
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                w = used(mid)
                if w is not None and w[0] <= mid and w[1] <= w[2]:
                    hi = mid
                else:
                    lo = mid
            return hi
        if u is not None:                                 # no room: where it is made smaller least
            f = min(a / max(u[0], 1e-9), u[2] / max(u[1], 1e-9))
            if best is None or f > best[0]:
                best = (f, float(a))
        last = float(a)
    if best is None:
        raise RailError("The track would have to turn straight back here")
    return best[1]


def lead(start, points, radii=(), transitions=None, rule=None, end=None) -> Line:
    """A line that leaves ``start`` (x, y, direction) in that direction, runs through the corners ``points`` and ends at
    the last one – or, with ``end`` (x, y, direction it arrives in), exactly there."""
    rule = rule or (lambda turn, room, r: (r or 300.0, 0.0, 0.0))
    p = np.array(start[:2], float)
    pts = [np.array([float(a[0]), float(a[1])]) for a in points]
    radii = list(radii) + [0] * (len(pts) - len(radii))
    trans = list(transitions or ()) + [None] * (len(pts) - len(transitions or ()))
    if not pts:
        if end is None:
            raise RailError("A track needs a point to go to")
        return connect(start, end, rule)
    before, after = [], []
    a = _corner_on_ray(p, start[2], pts[0], rule, 0.0)
    if a is not None:
        before = [p + a * unit(start[2])]
    if end is None:
        # (the last point is the end: it has no bend)
        out = from_corners([p, *before, *pts], [0] * len(before) + radii[:len(pts) - 1],
                           [None] * len(before) + trans[:len(pts) - 1], rule)
        out.put_in = len(before)
        return out
    e = np.array(end[:2], float)
    b = _corner_on_ray(e, end[2] + math.pi, pts[-1], rule, 0.0)
    if b is not None:
        after = [e - b * unit(end[2])]
    out = from_corners([p, *before, *pts, *after, e], [0] * len(before) + radii + [0] * len(after),
                       [None] * len(before) + trans + [None] * len(after), rule)
    out.put_in = len(before)
    return out


def connect(start, end, rule=None) -> Line:
    """From ``start`` (x, y, direction) to ``end`` (x, y, direction it arrives in) with one bend, or two (an S, or both to
    the same side). Bends that have no room get smaller (``line.bends``)."""
    rule = rule or (lambda turn, room, r: (r or 300.0, 0.0, 0.0))
    p, e = np.array(start[:2], float), np.array(end[:2], float)
    d, g = unit(start[2]), unit(end[2])
    v = e - p
    far = float(np.sqrt(v @ v))
    if far < 1e-6:
        raise RailError("A track needs a length")
    if abs(d[0] * v[1] - d[1] * v[0]) < 1e-5 and abs(g[0] * v[1] - g[1] * v[0]) < 1e-5 and v @ d > 0 and v @ g > 0:
        return Line(p[0], p[1], direction(*v), [(far, 0.0, 0.0)])
    turn = float(wrap(end[2] - start[2]))
    best = None

    def keep(points):
        nonlocal best
        try:
            bends, long = from_corners(points, rule=rule, only_bends=True)
        except RailError:
            return
        # (a radius the rule already gave way on counts too: the widest tightest bend wins, then the shorter line)
        key = (round(min((b.share for b in bends), default=1.0), 6), round(min((b.r for b in bends), default=1e9), 3),
               -round(long, 3))
        if best is None or key > best[0]:
            best = (key, points)

    den = d[0] * g[1] - d[1] * g[0]
    if abs(den) > 1e-9 and abs(turn) < TURN_MAX:
        a, b = (v[0] * g[1] - v[1] * g[0]) / den, (v[1] * d[0] - v[0] * d[1]) / den
        # p + a d = e - b g'  (b counted back along the arrival)
        if a > 1e-6 and b > 1e-6:
            keep([p, p + a * d, e])
            if best and best[0][0] >= 1.0:
                return from_corners(best[1], rule=rule)
    for a in np.linspace(0.04, 0.96, 24):                 # two corners, the same way out of either end
        for f in (1.0, 0.6, 1.6) if best is None or best[0][0] < 1.0 else (1.0,):
            q0, q1 = p + a * far * d, e - a * f * far * g
            w = q1 - q0
            if w @ w < 1e-6:
                continue
            keep([p, q0, q1, e])
    if best is None:
        raise RailError("There is no way from one end to the other: the track would have to turn straight back")
    return from_corners(best[1], rule=rule)
