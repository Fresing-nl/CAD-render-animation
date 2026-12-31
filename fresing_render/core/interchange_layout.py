"""A motorway interchange worked out from its choices (tasks 0629e, 0629f): lines, heights, bridges, piers. No Blender.

``Layout(iv)`` answers for ``road_interchange.Interchange``. **How a shape is made** (``interchange_shapes.py``, one method each):

1. a **plan** in the *driving frame*: u along the motorway, v to its left; the four ways of driving are ``q`` 0-3 with the
   headings ``H[q]`` = 0, the crossing angle, 180°, 180° + that angle; traffic on the left mirrors the frame. A slip road is a
   start and pieces (``road_course``); ``turn`` finds where a set of bends leaves one road and reaches the next at any angle.
2. the **mains** (``main``) with their heights: which one passes over, and how the difference is shared (``iv.top``, ``iv.lift``).
3. the **slip roads** (``slip``): beside a parent they take its height; between, the smoothest line (``profile``) that keeps the
   free height over and under everything they cross; ``rel`` says which passes over which.
4. **bridges by themselves** (``_decks``): wherever a bank would lie on a lower road; **piers** (``_piers``) stand beside or
   between the lanes below, never on a road.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import interchange_rules as Q
from . import roads as R
from . import road_course as K
from . import road_decks as D
from . import road_junctions as J
from . import road_look as L
from . import terrain as T

SPEEDS = Q.LANES
AUX = D.LE + D.SLIP                    # 12.6: the middle of a slip road beside a motorway of two lanes each way
R_LOOP, EASE = Q.R_LOOP, 45.0
GRADE, GRADE_MAX = Q.GRADE, Q.GRADE_MAX
YR, RR, RING = 82.0, 20.0, 7.0         # the diamond's roundabouts: m from the motorway's middle, their size
LEVEL = 45.0                           # m each side of a bridge the upper road stays level
PAST = 20.0                            # m of plain motorway past the last slip road
SIDE_HALF = 3.5                        # half the side road
STEP = 1.0
GOAL = 0.055                           # a slip road is laid out longer until it is no steeper (the ground's own slope comes on top)
SQUARE = math.radians(75.0)
SPAN = 30.0                            # m: the span the piers aim at
FAR = 4000.0


class NoRoom(ValueError):
    """The shape cannot be made with these choices; the words go to the user."""


def _smooth(a: float, b: float, x):
    return np.zeros(np.shape(x)) if np.ndim(a) == 0 and np.ndim(b) == 0 and a == b else T.smoothstep(a, b, x)


def d(h: float) -> np.ndarray:
    return np.array([math.cos(h), math.sin(h)])


def right(h: float) -> np.ndarray:
    return np.array([math.sin(h), -math.cos(h)])


class Inner:
    """What ``road_junctions`` asks of a terrain, for the junctions on a side road: the roads and junctions on it."""

    def __init__(self, stamps, high):
        self.stamps, self.height_fine = stamps, high

    def stamp(self, sid):
        return next((s for s in self.stamps if s.id == sid), None)


@dataclass(frozen=True)
class Port:
    """Where a road goes on: ``at`` and ``out`` (the way out) in the world, what fits (``motorway`` or an ordinary road)."""
    at: tuple
    out: tuple
    motorway: bool
    name: str


@dataclass
class Way:
    """The plan of a slip road: start (u, v, heading) in the driving frame and its pieces; ``fork`` = the stations where another
    slip road may leave / join (its first right bend's end, its last one's start)."""
    name: str
    start: tuple
    pieces: list
    set: dict
    fork: tuple = (0.0, 0.0)
    bends: tuple = (0.0, 0.0)                    # the lengths of that first and that last bend

    @property
    def length(self) -> float:
        return sum(p[0] for p in self.pieces)

    def state(self, s: float) -> tuple:
        return K.place(cut(self.pieces, 0.0, s), *self.start) if s > 1e-9 else self.start


def cut(pieces, a: float, b: float) -> list:
    """The pieces between two stations."""
    out, s = [], 0.0
    for n, k0, k1 in pieces:
        x, y = max(a, s), min(b, s + n)
        if y - x > 1e-9:
            out.append((y - x, k0 + (k1 - k0) * (x - s) / n, k0 + (k1 - k0) * (y - s) / n))
        s += n
    return out


def beside(pieces, o: float) -> list:
    """The pieces of the line ``o`` m to the left of these."""
    out = []
    for n, k0, k1 in pieces:
        m = max(1, int(math.ceil(n / 12.0))) if (k0 or k1) else 1
        for i in range(m):
            a, b = (k0 + (k1 - k0) * f for f in (i / m, (i + 1) / m))
            out.append((n / m * (1.0 - 0.5 * o * (a + b)), a / (1.0 - o * a), b / (1.0 - o * b)))
    return out


def aside(c: float, aux: float, R2: float, rho: float) -> tuple:
    """The right bend from a lane ``aux`` m beside a road that brings the middle of the arc after it (``R2`` m, to the left)
    ``c`` m to the left of that road: (pieces, angle)."""
    e, want = min(60.0, 0.3 * R2), c
    for _ in range(8):
        cos = (c + aux + R2) / (2.0 * R2)
        if cos > 0.995:
            raise NoRoom("the roads cross too much along each other")
        a = min(math.acos(cos), 0.42 * rho)
        r = (R2 * math.cos(a) - c - aux) / (1.0 - math.cos(a))
        out = K.bend(-a, r, min(e, 0.8 * a * r))
        _x, y, h = K.place(out + [(e, 0.0, 1.0 / R2)])       # (the easing pieces push it out: measured, and put right)
        err = want - (y + R2 * math.cos(h) - aux)
        if abs(err) < 0.01:
            break
        c += err
    return out, a


def meets(P, Q_) -> bool:
    """Do two lines of points cross?"""
    ends = []
    for a, b in ((P, Q_), (Q_, P)):                          # only the pieces that reach the other one's box
        lo, hi = b.min(0), b.max(0)
        m = ((np.maximum(a[:-1], a[1:]) >= lo) & (np.minimum(a[:-1], a[1:]) <= hi)).all(1)
        ends.append((a[:-1][m], a[1:][m]))
    (p, p1), (q, q1) = ends
    if not len(p) or not len(q):
        return False
    r, s, p, q = (p1 - p)[:, None], (q1 - q)[None], p[:, None], q[None]
    x = r[..., 0] * s[..., 1] - r[..., 1] * s[..., 0]
    w = q - p
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (w[..., 0] * s[..., 1] - w[..., 1] * s[..., 0]) / x
        u = (w[..., 0] * r[..., 1] - w[..., 1] * r[..., 0]) / x
    return bool(((t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)).any())


@lru_cache(32)
def _least(n: int) -> tuple:
    """(second differences at ``n`` + 2 stations, the ends mirrored by their slope; their weights; the inverse of the bending
    energy's matrix): the same for every slip road of ``n`` steps. Never written to."""
    A = np.zeros((n + 2, n))
    i = np.arange(n)
    A[0, 0] = A[-1, -1] = 2.0
    A[i + 1, i] = -2.0
    A[i[1:], i[1:]] += 1.0
    A[i[:-1] + 2, i[:-1]] += 1.0
    A[1, 0], A[-2, -1] = -2.0, -2.0
    w = np.ones(n + 2)
    w[0] = w[-1] = 0.5
    # that matrix is 1 -4 6 -4 1 (7 in its two corners): solved row by row, as ``linalg.inv`` wakes numpy's helper threads
    H, m1, m2 = np.eye(n), np.zeros(n), np.zeros(n)            # (row i on: 1, m1, m2)
    for i in range(n):
        a = 1.0 if i > 1 else 0.0
        c = (-4.0 if i else 0.0) - (a * m1[i - 2] if i > 1 else 0.0)
        p = (7.0 if i in (0, n - 1) else 6.0) - (c * m1[i - 1] if i else 0.0) - (a * m2[i - 2] if i > 1 else 0.0)
        if i > 1:
            H[i] -= H[i - 2]
        if i:
            H[i] -= c * H[i - 1]
        H[i] /= p
        m1[i], m2[i] = (-4.0 - (c * m2[i - 1] if i else 0.0)) / p, 1.0 / p
    for i in range(n - 2, -1, -1):
        H[i] -= m1[i] * H[i + 1]
        if i < n - 2:
            H[i] -= m2[i] * H[i + 2]
    return A, w, H


def profile(s, z0, m0, z1, m1, low, high) -> np.ndarray:
    """The height line that bends least from (z0, slope m0) to (z1, slope m1) at the even stations ``s`` and stays between
    ``low`` and ``high`` where those are numbers (an active set on the bending energy). What cannot be kept is broken as
    little as it can be: the caller measures."""
    n = len(s) - 2
    if n < 2:
        return np.interp(s, [s[0], s[-1]], [z0, z1])
    dx = float(s[1] - s[0])
    A, w, H = _least(n)
    b = np.zeros(n + 2)
    b[0], b[1] = -2.0 * (z0 + m0 * dx), z0
    b[-1] = -2.0 * (z1 - m1 * dx)
    b[-2] += z1
    x0 = -np.einsum("ij,j", H, np.einsum("ij,i", A, w * b))   # (no ``@``: ``road_course._run``)
    lo, hi = low[1:-1], high[1:-1]
    on: dict = {}
    x = x0
    for _ in range(60):
        v = np.maximum(np.where(np.isfinite(lo), lo - x, -1.0), np.where(np.isfinite(hi), x - hi, -1.0))
        j = int(np.argmax(v))
        if v[j] < 1e-4 or j in on:
            break
        on[j] = lo[j] if np.isfinite(lo[j]) and lo[j] - x[j] >= v[j] - 1e-12 else hi[j]
        while True:
            I = np.array(sorted(on))
            c = np.array([on[q] for q in I])
            lam = np.linalg.solve(H[np.ix_(I, I)] + 1e-9 * np.eye(len(I)) * H[I[0], I[0]], c - x0[I])
            x = x0 + np.einsum("ij,j", H[:, I], lam)
            up = np.array([np.isfinite(lo[q]) and on[q] == lo[q] for q in I])
            bad = np.where(up, -lam, lam)                    # (a pin that pulls the wrong way lets go)
            q = int(np.argmax(bad))
            if bad[q] <= 1e-9 or I[q] == j or len(I) == 1:
                break
            del on[int(I[q])]
    return np.concatenate([[z0], x, [z1]])


class Layout:
    """The interchange worked out in the world; heights are over its plane."""

    def __init__(self, iv, k: float = 1.0, draft: bool = False, deep: float = 0.0):
        self.C = np.array(iv.at, float)
        a = math.radians(iv.turn)
        self.e = np.array([math.cos(a), math.sin(a)])
        self.n = np.array([-self.e[1], self.e[0]])
        self.hand = 1.0 if iv.drive == "right" else -1.0
        self.iv = iv
        self.k = k                               # how much larger than the rule's bends it is laid out
        an = math.radians(iv.angle)
        self.angle = an if self.hand > 0 else math.pi - an
        self.bent = 0.0                          # a road that ends here comes in nearly square: past the interchange it bends
        if iv.form in THREE:
            a = min(max(self.angle, SQUARE), math.pi - SQUARE)
            self.angle, self.bent = a, self.angle - a
        self.sin = math.sin(self.angle)
        self.H = (0.0, self.angle, math.pi, math.pi + self.angle)
        self.lengths = SPEEDS[iv.speed]
        self.big = iv.form not in SIDE_ROAD                 # is the second road a motorway too
        self.aux = (D.lanes_edge(iv.lanes) + D.SLIP, (D.lanes_edge(iv.lanes2) if self.big else SIDE_HALF) + D.SLIP)
        self.half = (D.lanes_edge(iv.lanes) + D.HARD, D.lanes_edge(iv.lanes2) + D.HARD if self.big else iv.half2)
        a, b = Q.across(iv.country)
        self.wl, self.wr = D.SLIP + a, D.SLIP_LANE - D.SLIP + b       # a slip road's edges, m from its line
        self.free = iv.free
        self.up, self.depth = Q.between(max(self.half) if iv.top == "motorway" and self.big else
                                        self.half[1] if iv.top == "motorway" else self.half[0],
                                        self.free + Q.RAIL_UP.get(iv.below, 0.0), self.sin)
        self.deep = max(self.depth, deep)        # the slip roads' decks: thicker where they span further
        hi, lo = iv.lift * self.up, -(1.0 - iv.lift) * self.up
        self.level = (lo, hi) if iv.top == "second" else (hi, lo)      # the motorway's and the second road's at the crossing
        self.mains: list = []
        self.slips: list = []
        self.ports: list = []
        self.rings: list = []                    # (x, y) of the roundabouts / crossings in the world
        self.ring_h: list = []
        self.inner: list = []
        self.onto: dict = {}                     # an inner road's name -> [(strip, its station from the road's)]
        self.kind = "roundabout"
        self.rr = RR                             # their radius
        self.paint: list = []                    # what is painted on a strip: (strip, quads n x 4 x (station, offset))
        self.reach: tuple = ([0.0], [0.0])       # stations on the two mains that must lie inside them
        self.rel = None
        self.met: list = []                      # (slip road, what it crosses, where, over 1 / under -1, that one's height)
        self.M = self.N = None
        SHAPE[iv.form](self)
        if not draft:                            # (else: how steep it gets is known, no more is asked)
            self.finish()

    def finish(self) -> None:
        """The edges, the bridges and their piers."""
        for m in (*self.mains, *self.slips):
            self._edges(m)
        self._decks()
        if self.rings and self.N is not None:                # a roundabout or a crossing needs firm ground
            _n, at, _o, _a = self.N.locate(*np.array(self.rings, float).T, 30.0)
            least = self.rr + 6.0 if self.kind == "roundabout" else 15.0
            if any(abs(x - e) < least for x in at for d in self.N.decks for e in d[:2]):
                raise NoRoom("it is too small: its roundabouts would lie on the bridge" if self.kind == "roundabout" else
                             "it is too small: its traffic lights would stand on the bridge")
        self._piers()
        self.strips = self.mains + [q for s in self.slips for q in (s.part(s.span[0], 0.5 * sum(s.span)),
                                                                     s.part(0.5 * sum(s.span), s.span[1]))]
        self.ground = self.strips                # (the ground runs on under a roundabout's edge: ``settle`` cuts the ribbons)
        P = np.vstack([s.xy for s in self.mains + self.slips])
        r = max(self.half) + D.VERGE + 1.0
        self.box = tuple(float(v) for v in (P[:, 0].min() - r, P[:, 1].min() - r, P[:, 0].max() + r, P[:, 1].max() + r))
        self.radius = float(np.hypot(*(P - self.C).T).max())

    # ---- measuring ------------------------------------------------------------------------------------------------------
    def steep(self) -> float:
        """The steepest slip road's grade over the plane."""
        return max((float(np.abs(np.diff(s.h) / np.diff(s.s)).max()) for s in self.slips), default=0.0)

    def tight(self) -> float:
        """The tightest bend, m."""
        return min((1.0 / max(float(np.abs(s.k).max()), 1e-6) for s in self.slips if s.name not in self.short), default=math.inf)

    more = 0.0                                   # m: slip roads' lanes beside a motorway longer than the rule
    short: tuple = ()                            # slip roads whose tight bend is a junction's (a large roundabout's mouths)

    def bridge(self) -> float:
        """m of bridge."""
        return sum(b - a for s in self.mains + self.slips for a, b, *_ in s.decks)

    def tall(self) -> float:
        """m from its lowest road to its highest."""
        h = [s.h for s in self.mains + self.slips]
        return float(max(v.max() for v in h) - min(v.min() for v in h))

    # ---- places ---------------------------------------------------------------------------------------------------------
    def world(self, u, v) -> np.ndarray:
        """A place in the driving frame, in the world."""
        return self.C + self.e * u + self.n * (v * self.hand)

    def way(self, u, v) -> np.ndarray:
        return self.world(u, v) - self.C

    def frame(self, q: int, u: float, v: float, h: float = 0.0) -> tuple:
        """(u, v, heading) seen driving the way ``q`` -> in the driving frame."""
        c, s = math.cos(self.H[q % 4]), math.sin(self.H[q % 4])
        return (c * u - s * v, s * u + c * v, self.H[q % 4] + h)

    def course(self, pieces, start) -> K.Course:
        u, v, h = start
        x, y = self.world(u, v)
        ux, uy = self.way(*d(h))
        return K.Course(K.data(pieces, x, y, ux, uy, self.hand), STEP)

    def psi(self, q: int) -> float:
        """The angle of a left turn from the way ``q``."""
        return self.angle if q % 2 == 0 else math.pi - self.angle

    # ---- the plan -------------------------------------------------------------------------------------------------------
    def turn(self, q: int, p: int, bends: list, a0=None, a1=None) -> tuple:
        """From the way ``q`` to the way ``p`` with ``bends``: (the station on q where they start, on p where they end)."""
        a0 = self.aux[q % 2] if a0 is None else a0
        a1 = self.aux[p % 2] if a1 is None else a1
        h = self.H[p % 4] - self.H[q % 4]
        end = np.array([FAR, a0]) + right(h) * a1 + d(h) * FAR
        try:
            got = K.connect([None, bends, None], (float(end[0]), float(end[1])))
        except ValueError:
            raise NoRoom("the roads cross too much along each other") from None
        return got[0][0] - FAR, FAR - got[-1][0]

    def ramp(self, name, q: int, p: int, bends: list, tapers=None, **kw) -> Way:
        """A slip road from the lane beside ``q`` over ``bends`` to the lane beside ``p``."""
        x0, y1 = self.turn(q, p, bends)
        te, la, lb, tb = tapers or self.lengths
        if not tapers and self.more:                         # (longer lanes, for a second slip road out of them)
            la, lb = la + self.more, lb + self.more
        self.span(q, x0 - te - la, x0)
        self.span(p, y1, y1 + lb + tb)
        w = Way(name, self.frame(q, x0 - te - la, -self.aux[q % 2]), K.straight(te + la) + bends + K.straight(lb + tb),
                dict(exit=q % 2, entry=p % 2, tapers=(te, la, lb, tb), **kw))
        w.nose = (x0, y1)
        return w

    def span(self, q: int, *at) -> None:
        for v in at:
            self.reach[q % 2].append(v if q % 4 < 2 else -v)

    def left(self, name, q: int, R2: float, c: float, shift: float = 0.0, least: float = 0.0, **kw) -> Way:
        """A left turn without a loop: a little to the right, then one wide arc of ``R2`` m that passes ``c`` m from the
        crossing (< 0: on the inner side), then a little to the right on to the other road. ``shift``: the arc's middle this far
        nearer to the second road than to the first (a turbine's spiral)."""
        psi = self.psi(q)
        rho = math.pi - psi
        D_ = (R2 - c) * math.cos(0.5 * psi)

        first, a = aside(D_ - 0.5 * shift, self.aux[q % 2], R2, rho)
        last, b = aside(D_ + 0.5 * shift, self.aux[(q + 1) % 2], R2, rho)
        e = min(60.0, 0.3 * R2)
        w = self.ramp(name, q, q + 1, first + K.bend(a + psi + b, R2, e) + last, **kw)
        te, la, lb, tb = w.set["tapers"]
        w.bends = (sum(p[0] for p in first), sum(p[0] for p in last))
        w.fork = (te + la + w.bends[0], w.length - lb - tb - w.bends[1])
        return w

    def fork(self, name, a, b, R_: float, clear: float = 0.0, **kw) -> Way:
        """A right turn that leaves ``a`` and joins ``b``: each a way of driving 0-3 (its own lanes there) or a slip road,
        which it leaves where that one's first bend ends and joins where its last one starts, or earlier and later where there is
        no room. ``clear``: it stays this far from the crossing."""
        key = (*(round(v, 6) for v in (R_, clear, self.more, *self.aux, *self.lengths, self.angle)), self._from(a), self._from(b),
               round((b.start[2] - a.start[2]) % (2 * math.pi), 6) % 6.283185 if isinstance(a, Way) and isinstance(b, Way) else
               (b - a) % 4 if not isinstance(a, Way) and not isinstance(b, Way) else None)   # (the same corner, or its twin across)
        if key in _FORKS:
            sa, sb, out = _FORKS[key]
            return self._fork(name, a, b, sa, sb, R_, clear + out, kw)
        lines = []
        for w in (a, b):                                     # (their right edges: it stays outside)
            if isinstance(w, Way):
                r = right(w.start[2]) * (2.0 * D.SLIP - 0.5)
                lines.append(K._run(beside(w.pieces, 0.5 - 2.0 * D.SLIP), w.start[0] + r[0], w.start[1] + r[1], w.start[2], 6.0, True)[0])
        for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0, *(1.0 + v for v in (30, 60, 90, 120, 150) if v <= self.more)):
            back = max(f - 1.0, 0.0)                         # (m along the lane beside the motorway)
            sa = a.fork[0] - min(f, 1.0) * a.bends[0] - back if isinstance(a, Way) else 0.0
            sb = b.fork[1] + min(f, 1.0) * b.bends[1] + back if isinstance(b, Way) else 0.0
            for out in (0.0, 15.0, 30.0, 50.0, 80.0):
                w = self._fork(name, a, b, sa, sb, R_, clear + out, kw)
                if w is None:
                    break
                P = K._run(w.pieces, *w.start, 6.0, True)[0]
                if not any(meets(P, q) for q in lines):
                    if len(_FORKS) > 400:
                        _FORKS.clear()
                    _FORKS[key] = sa, sb, out
                    return w
        raise NoRoom("there is no room for its right turns at this angle")

    @staticmethod
    def _from(w) -> tuple:
        """What a slip road that leaves or joins ``w`` sees of it, whichever way it points."""
        if not isinstance(w, Way):
            return (w % 2,)
        u, v, h = w.start
        c, s = math.cos(h), math.sin(h)
        return tuple(round(float(x), 6) for x in (u * c + v * s, v * c - u * s, *w.fork, *w.bends, *(x for p in w.pieces for x in p)))

    def _fork(self, name, a, b, sa, sb, R_, clear, kw):
        te, la, lb, tb = self.lengths
        n, o = Q.FORK, -2.0 * D.SLIP

        def off(st):
            u, v, h = st
            r = right(h)
            return u - o * r[0], v - o * r[1], h
        head, tail, tap = [], [], [te, la, lb, tb]
        if isinstance(a, Way):
            head = beside(cut(a.pieces, sa - n, sa), o)
            s0 = off(a.state(sa - n))
            s1, tap[:2] = K.place(head, *s0), (n, 0.0)
        else:
            s1 = self.frame(a, -FAR, -self.aux[a % 2])
        if isinstance(b, Way):
            tail = beside(cut(b.pieces, sb, sb + n), o)
            s2, tap[2:] = off(b.state(sb)), (0.0, n)
        else:
            s2 = self.frame(b, FAR, -self.aux[b % 2])
        turn = (s2[2] - s1[2]) % (2 * math.pi) - 2 * math.pi

        def make(r, mid):
            e = min(60.0, 0.4 * r)
            half = K.bend(0.5 * turn, r, e)
            bends = [K.bend(turn, r, e)] if mid <= 0 else [half, K.straight(mid), half]
            got = K.connect([None, *bends, None], (s2[0] - s1[0], s2[1] - s1[1]), s1[2])
            return got, float(np.hypot(*K._run(got, *s1, 8.0)[0].T).min()) if clear else 0.0

        def most(r):                                         # the longest straight there is room for between two half bends
            g = K.connect([None, K.bend(turn, 2.0, 0.5), None], (s2[0] - s1[0], s2[1] - s1[1]), s1[2])
            t = r * math.tan(0.25 * abs(turn)) + 0.5 * min(60.0, 0.4 * r)
            return 2.0 * (min(g[0][0], g[-1][0]) - t - 2.0) * math.cos(0.5 * turn) - 2.0 * t
        for r in max(R_, 80.0) * np.array([1.0, 0.8, 0.65, 0.5, 0.4, 0.3]):
            if r < 75.0:
                break
            try:
                got, near = make(float(r), 0.0)
                if near < clear:                             # further out: the shortest straight that is far enough
                    a_, b_ = 0.0, most(float(r))
                    if b_ < 1.0:
                        continue
                    got, near = make(float(r), b_)
                    if near < clear:
                        continue
                    for _ in range(6):
                        c = 0.5 * (a_ + b_)
                        g, near = make(float(r), c)
                        if near < clear:
                            a_ = c
                        else:
                            got, b_ = g, c
            except ValueError:
                continue
            if not isinstance(a, Way):
                x0 = got[0][0] - FAR
                s0, head, got = self.frame(a, x0 - te - la, -self.aux[a % 2]), K.straight(te + la), got[1:]
                self.span(a, x0 - te - la)
            if not isinstance(b, Way):
                y1, tail, got = FAR - got[-1][0], K.straight(lb + tb), got[:-1]
                self.span(b, y1 + lb + tb)
            return Way(name, s0, head + got + tail, dict(exit=a.name if isinstance(a, Way) else a % 2,
                                                         entry=b.name if isinstance(b, Way) else b % 2, tapers=tuple(tap), **kw))
        return None

    # ---- heights of the mains --------------------------------------------------------------------------------------------
    def hill(self, i: int, top: float, grade: float = GRADE):
        """(height along main ``i``: its level at the crossing, held for ``top`` m, then back to the ground; where it is there)."""
        z = self.level[i]
        foot = top + 1.5 * abs(z) / grade
        return (lambda x: z * _smooth(foot, top, np.abs(x))), (foot if z else 0.0)

    # ---- building -------------------------------------------------------------------------------------------------------
    def main(self, name, a, b, q, h, half=None, kind="dual", ends=(True, True), tail=(), **marks):
        """A road straight through (or on along ``tail``, pieces): from ``a`` to ``b`` m along its own axis (``q`` 0 the motorway's, 1 the second road's).
        ``h`` and ``half`` ask a place along the axis."""
        ln = self.course(K.straight(b - a) + list(tail), self.frame(q, a, 0.0))
        x = ln.s + a
        w = self.half[q] if half is None else half(x) if callable(half) else half
        if kind == "dual":
            marks = {"n": (self.iv.lanes, self.iv.lanes2)[q], **marks}
        st = D.Strip(name, ln, h(x) if callable(h) else h, w, w, kind, self.hand, ends=ends, **marks)
        st.a = a                                    # station 0 lies here on its axis
        st.depth = self.depth
        st.base = D.lanes_edge(marks["n"]) if kind == "dual" else None
        self.mains.append(st)
        if q == 0:
            self.M = st
        else:
            self.N = st
        return st

    def through(self, h0, h1=None, names=("Motorway", "Second motorway"), feet=(0.0, 0.0), **kw) -> None:
        """Both motorways, as long as their slip roads and slopes need, and their four ends."""
        for q, h in ((0, h0), (1, h1)):
            if h is None:
                continue
            a = min(min(self.reach[q]), -feet[q] - 10.0) - PAST
            b = max(max(self.reach[q]), feet[q] + 10.0) + PAST
            self.main(names[q], a, b, q, h, **(kw if q else {}))
            for n, x, s in zip((("west", "east"), ("south", "north"))[q], (a, b), (-1.0, 1.0)):
                self.port(n, *self.frame(q, x, 0.0)[:2], *(d(self.H[q]) * s))

    def away(self) -> list:
        """The bend of the road that ends here towards where it comes from."""
        return K.bend(self.bent, 750.0, 100.0) + K.straight(10.0) if abs(self.bent) > 1e-6 else []

    def _parent(self, what):
        if what is None:
            return None
        if isinstance(what, str):
            return next(s for s in self.mains + self.slips if s.name == what)
        return (self.M, self.N)[what]

    def slip(self, w: Way, kind="slip"):
        """A slip road from its plan. In ``w.set``: ``exit`` / ``entry`` = the road it leaves / joins (0, 1 or a name); ``h0`` /
        ``h1`` its height at an end without one, kept for ``keep0`` / ``keep1`` m; ``weave``: m of lane beside a main road at its
        start / end that goes on into another slip road (no taper there); ``left`` / ``right``: edges other than a lane's."""
        kw = w.set
        ln = self.course(w.pieces, w.start)
        exit, entry = self._parent(kw.get("exit")), self._parent(kw.get("entry"))
        weave = kw.get("weave", (0.0, 0.0))
        n, tot = len(ln.s), ln.length
        te, _la, _lb, tb = kw.get("tapers") or self.lengths
        side = np.full(n, self.wr)
        ls, lw = [0.0, tot], [D.SLIP_LANE, D.SLIP_LANE]

        def grow(m, x, t):                                  # its outer edge x m from its end: the hard shoulder's, or the parent's, to its own
            a = (D.HARD if m.kind == "dual" else self._past(m) if m.kind == "slip" else 0.02) - D.SLIP
            b = D.SLIP if m.kind == "ring" else self.wr      # (off a roundabout the lane first: ``_sides`` gives it its shoulder)
            return np.where(x < t, a + (b - a) * np.clip(x / t, 0, 1), self.wr)
        if exit is not None and not weave[0]:
            side = np.minimum(side, grow(exit, ln.s, te))
            ls, lw = [0.0, te] + ls[1:], [0.0, D.SLIP_LANE] + lw[1:]
        if entry is not None and not weave[1]:
            side = np.minimum(side, grow(entry, tot - ln.s, tb))
            ls, lw = ls[:-1] + [tot - tb, tot], lw[:-1] + [D.SLIP_LANE, 0.0]
        st = D.Strip(w.name, ln, 0.0, D.SLIP, side, kind, self.hand)
        st.marks["lane"] = (ls, lw)
        st.on, st.depth, st.base = (exit, entry), self.depth if kw.get("beside") else self.deep, D.SLIP
        P = st.place(ln.s, st.left)                         # its inner edge against the road beside it
        h, slope, at = [kw.get("h0", 0.0), kw.get("h1", 0.0)], [0.0, 0.0], [kw.get("keep0", 8.0), tot - kw.get("keep1", 8.0)]
        near = []
        for k, m in enumerate((exit, entry)):
            if m is None:
                continue
            u, o = np.full(n, np.nan), np.full(n, 1e3)
            i, sc, oo, over = m.locate(P[:, 0], P[:, 1], m.wide + 30.0)
            u[i], o[i] = sc, np.where(over > 0.5, 1e3, np.abs(oo))
            base = m.base if m.base is not None else m.half
            run = (o if k == 0 else o[::-1]) < base + 0.5
            i = int(np.argmin(run)) if not run.all() else n - 1
            run2 = (o if k == 0 else o[::-1]) < (base + D.HARD if m.kind == "dual" else base + 0.6 + self._past(m)) + 0.5
            i2 = max(int(np.argmin(run2)) if not run2.all() else n - 1, i)
            nose, free = (ln.s[i], ln.s[i2]) if k == 0 else (ln.s[n - 1 - i], ln.s[n - 1 - i2])
            on = ln.s <= free if k == 0 else ln.s >= free
            zz = m.of("h", u)
            st.h[on] = zz[on]
            j = int(np.clip(np.searchsorted(ln.s, free), 1, n - 2))
            h[k], at[k] = float(zz[on][-1 if k == 0 else 0]), float(free)
            a_, b_ = (j - 1, j) if k == 0 else (j, j + 1)
            slope[k] = float((zz[b_] - zz[a_]) / (ln.s[b_] - ln.s[a_])) if np.isfinite(zz[[a_, b_]]).all() else 0.0
            t = 0.0 if weave[k] else (0.5 * te if k == 0 else 0.5 * tb)
            near.append((-1.0, nose, t, nose) if k == 0 else (nose, tot + 1.0, nose, tot - t))
            m.side = getattr(m, "side", [])
            m.side.append((st, k, u, o, i if k == 0 else n - 1 - i))
        st.marks["beside"] = near
        st.free = tuple(at)
        if exit is None:
            st.h[ln.s <= at[0]] = h[0]
        if entry is None:
            st.h[ln.s >= at[1]] = h[1]
        if at[1] - at[0] > 1.0:
            m = max(4, int(math.ceil((at[1] - at[0]) / 6.0)) + 1)
            q = np.linspace(at[0], at[1], m)
            low, high = self._limits(st, q, h, exit, entry)
            z = profile(q, h[0], slope[0], h[1], slope[1], low, high)
            mid = (ln.s > at[0]) & (ln.s < at[1])
            st.h[mid] = _curve(q, z, slope, ln.s[mid])
        self._sides(st, exit, entry, at, kw)
        self.slips.append(st)
        return st

    def _past(self, m) -> float:
        """m of hard shoulder a slip road has beyond where another one runs beside it."""
        return self.wr - D.SLIP if m.kind == "slip" else 0.0

    def _sides(self, st, exit, entry, at, kw) -> None:
        """Its asphalt beside the lane as wide as the rule asks (``interchange_rules.ACROSS``) wherever it runs by itself: on the
        inner side from where it is clear of the road it leaves, on the outer side but where it ends on a junction – the
        hard shoulder ends 50 m before one – or lies beside another way (``shoulder``: there it goes on; ``pair``: with the oncoming one on its left)."""
        s, tot, slim = st.s, st.line.length, 0.0 if kw.get("slim") else 1.0
        left, right = np.full(len(s), slim), np.full(len(s), slim)
        for m, x, on in ((exit, s, at[0]), (entry, tot - s, tot - at[1])):
            go, far = (40.0, on) if m is not None or kw.get("shoulder") or kw.get("pair") else (15.0, 15.0)
            left = np.minimum(left, np.clip((x - far) / go, 0, 1))
            if (m is None and not kw.get("shoulder")) or (m is not None and m.kind == "ring"):
                right = np.minimum(right, np.clip((x - (50.0 if m is None else 20.0)) / 40.0, 0, 1))
        st.left[:] = D.SLIP + left * (self.wl - D.SLIP)
        st.right[:] = np.minimum(st.right, D.SLIP + right * (self.wr - D.SLIP))

    def _limits(self, st, q, h, *own):
        """What a slip road must keep over and under where it crosses the roads that are there already."""
        low, high = np.full(q.shape, -np.inf), np.full(q.shape, np.inf)
        over = self.up + self.deep - self.depth + 0.03       # (its own deck above, the other road's below)
        guess = np.interp(q, [q[0], q[-1]], h)
        P = np.vstack([st.place(q, o) for o in (-self.wr - 1.5, 0.0, self.wl + 1.5)])
        k = np.tile(np.arange(len(q)), 3)
        for r in self.mains + self.slips:
            n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide + 2.0)
            hit = (np.abs(o) < r.edge(sc, o) + 1.5) & (a <= 0.5)
            if r in own and hit.any():                       # (not where it only leaves its own road)
                there = np.zeros(len(q) + 2, bool)
                there[k[n[hit]] + 1] = True
                gap = np.nonzero(~there)[0]                  # the stretches that reach the start or the end
                first, last = gap[gap > 0][0] - 1, gap[gap < len(q) + 1][-1] - 1
                hit &= ((k[n] >= first) & (k[n] <= last)) | ((np.abs(o) < r.base - 2.0) if r.base else False)
            if not hit.any():
                continue
            z, at = r.of("h", sc), k[n]
            up, dn = np.full(q.shape, -np.inf), np.full(q.shape, np.inf)
            np.maximum.at(up, at[hit], z[hit])
            np.minimum.at(dn, at[hit], z[hit])
            on = np.isfinite(up)
            mid = np.full(q.shape, np.nan)                   # where the middle line lies on it, left (+) or right (-)
            m = hit & (n >= len(q)) & (n < 2 * len(q))
            mid[at[m]] = o[m]
            run = np.nonzero(on)[0]
            for i in np.split(run, np.nonzero(np.diff(run) > 1)[0] + 1):       # every place where they meet
                v = mid[i][np.isfinite(mid[i])]
                if not len(v) or (v.min() * v.max() > 0 and np.abs(v).min() > 2.0):
                    continue                                 # (side by side only)
                m = hit & (at >= i[0]) & (at <= i[-1])
                f = float(sc[m].mean()) / r.line.length
                way = self.rel(st, r, float(q[i].mean()) / st.line.length, f) if self.rel else 0
                if not way:
                    way = 1 if guess[i].mean() > z[m].mean() - 0.5 else -1
                self.met.append((st.name, r.name, float(q[i].mean()), way, float(z[m].mean())))
                j = np.arange(max(i[0] - 1, 0), min(i[-1] + 2, len(q)))        # (one place more: it holds in between too)
                need = over if r.kind != "dual" else self.up + 0.03
                if way > 0:
                    low[j] = np.maximum(low[j], up[i].max() + over if len(i) < 6 else np.interp(j, i, up[i]) + over)
                else:
                    high[j] = np.minimum(high[j], dn[i].min() - need if len(i) < 6 else np.interp(j, i, dn[i]) - need)
        return low, high

    def _edges(self, m) -> None:
        """Where slip roads run beside it a road ends at its outer lane line; past the nose the hard shoulder comes back."""
        for st, k, u, o, i in getattr(m, "side", ()):
            ok = np.isfinite(u)
            n = len(u)
            e0 = 0 if k == 0 else n - 1
            _j, _sc, oo0, _a = m.locate(st.xy[[e0], 0], st.xy[[e0], 1], 1e3)
            side = "left" if oo0[0] > 0 else "right"
            idx = np.arange(n) if k == 0 else np.arange(n)[::-1]
            base = m.base if m.base is not None else m.half
            past = D.HARD if m.kind == "dual" else self._past(m)
            far = np.nonzero(~ok[idx] | (o[idx] > base + past + 1.0))[0]
            idx = idx[:int(far[0])] if len(far) else idx
            a, b = sorted((float(u[e0]), float(u[i])))
            m.marks.setdefault("open_" + side, []).append((a, b))
            if m.kind not in ("dual", "slip"):
                continue
            uu, oo = u[idx], np.maximum(o[idx], base)
            if uu[0] > uu[-1]:
                uu, oo = uu[::-1], oo[::-1]
            e = getattr(m, side)
            tip, step = float(u[e0]), float(np.diff(m.s).max()) + 1e-6
            on = (m.s >= uu[0]) & (m.s <= uu[-1]) & (np.abs(m.s - tip) > step)       # (full width again just before the tip)
            e[on] = np.minimum(e[on], np.interp(m.s[on], uu, oo) + 0.005)            # (no hairline between the two)

    def port(self, name, u, v, du, dv, motorway=True):
        self.ports.append(Port(tuple(float(x) for x in self.world(u, v)), tuple(float(x) for x in self.way(du, dv)),
                               motorway, name))

    # ---- bridges ---------------------------------------------------------------------------------------------------------
    def _decks(self) -> None:
        """Bridges where a bank would lie on a lower road (its edge and verge), the slope 1 : 2 under a deck's end included;
        roads that lie side by side share them; what lies more than 8 m up goes on as one."""
        S = self.mains + self.slips
        at, need, touch = {}, {}, {}
        for s in S:
            q = at[id(s)] = np.append(np.arange(0.0, s.line.length, 2.0), s.line.length)
            need[id(s)] = np.zeros(len(q), bool)
        for s in S:
            q = at[id(s)]
            P, z = s.place(q, 0.0), s.of("h", q)
            _c, t, _k = s.line.at(q)
            for r in S:
                if r is s:
                    continue
                n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide + s.wide + 45.0)
                if not len(n):
                    continue
                dz = z[n] - r.of("h", sc)
                _c, t2, _k = r.line.at(sc)
                own = np.maximum(s.of("left", q[n]), s.of("right", q[n]))
                cos = np.abs((t[n] * t2).sum(1))
                gap = np.hypot(np.maximum(np.abs(o) - r.edge(sc, o) - own * cos, 0.0), a)
                need[id(s)][n] |= (dz > 2.0) & (gap - D.VERGE < D.BANK * (dz - s.depth) + 0.3)
                m = (gap < 3.0) & (np.abs(dz) < 0.5) & (cos > 0.8) & (a <= 0.01)
                if m.any():
                    touch[id(s), id(r)] = (q[n[m]], sc[m])
        runs = {}
        for s in S:
            q, m = at[id(s)], need[id(s)]
            e = np.diff(np.concatenate([[0], m.astype(int), [0]]))
            runs[id(s)] = _joined([(max(q[a] - 1.0, 0.0), min(q[b - 1] + 1.0, q[-1])) for a, b in
                                   zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0])], s)
        for _ in range(4):
            for (i, j), (q, sc) in touch.items():
                for a, b in list(runs[i]):
                    m = (q >= a - 2.0) & (q <= b + 2.0)
                    if m.sum() < 2:
                        continue
                    x = np.interp([max(a, q[m][0]), min(b, q[m][-1])], q[m], sc[m])
                    if abs(x[1] - x[0]) > 2.0:
                        r = next(v for v in S if id(v) == j)
                        runs[j] = _joined([*runs[j], (float(min(x)), float(max(x)))], r)
        for s in S:
            out = []
            for a, b in runs[id(s)]:
                if b - a < 10.0:
                    a, b = max(0.0, a - 4.0), min(s.line.length, b + 4.0)
                out.append((a, b))
            s.decks = [(a, b, True, True) for a, b in out]
        for s in S:                                          # past its own end the bridge may go on under the next road
            new = []
            for a, b, e, f in s.decks:
                for k, x in enumerate((a, b)):
                    if (x > 0.5) if k == 0 else (x < s.line.length - 0.5):
                        continue
                    p = s.place(np.array([x + (-3.0 if k == 0 else 3.0)]), 0.0)
                    on = False
                    for r in S:
                        n, sc, o, over = r.locate(p[:, 0], p[:, 1], r.wide + 1.0) if r is not s else (np.zeros(0), 0, 0, 0)
                        if len(n) and over[0] <= 0 and abs(o[0]) < r.edge(sc, o)[0] + 1.0 and r.on_deck(sc)[0] \
                                and abs(r.of("h", sc)[0] - s.of("h", x)) < 1.0:
                            on = True
                    if on and k == 0:
                        e = False
                    elif on:
                        f = False
                new.append((a, b, e, f))
            s.decks = new

    def _piers(self) -> None:
        S = self.mains + self.slips
        got, self.spans = self.stand()
        for s in S:
            s.piers = got.get(s.name)

    def stand(self, ok=None) -> tuple:
        """Where the piers stand: spans near ``SPAN`` m, never on a road below nor within 1.5 m of one – between the
        carriageways of a motorway there is room. ``ok(points, heights of the road over the plane, radius)``: may a column stand there
        (``interchange_tracks``)? -> ({strip: [(station, columns, foot, way)]}, {(strip, its deck's start): the longest span})."""
        S = self.mains + self.slips
        foot = min(0.0, *self.level) - 12.0
        spans: dict = {}
        out: dict = {}

        def clear(s, P, z, middle=True):
            good = self._clear(s, P, z, middle)
            return good if ok is None else good & ok(P, z, 0.8)
        for s in S:
            if s.decks:
                out[s.name] = []
            for a, b, *_ in s.decks:
                cand = []                                    # (station, columns, way)
                st = np.arange(a + 4.0, b - 4.0 + 1e-6, 2.0)
                if len(st):
                    lo, hi = -s.of("right", st), s.of("left", st)
                    m = max(1, int(round((float((hi - lo).max()) - 1.8) / 7.0)))
                    if float((hi - lo).max()) < 8.0:
                        off = [0.5 * (lo + hi)]
                    else:
                        off = [lo + 0.9 + f * (hi - lo - 1.8) for f in (np.linspace(0, 1, m + 1) if m > 1 else (0.2, 0.8))]
                    C = np.stack([s.place(st, o) for o in off], 1)
                    good = clear(s, C.reshape(-1, 2), s.of("h", np.repeat(st, len(off))), False).reshape(len(st), -1).all(1)
                    _c, t, _k = s.line.at(st)
                    cand += [(float(st[i]), C[i], np.array([-t[i, 1], t[i, 0]]) * s.hand) for i in np.nonzero(good)[0]]
                for r in self.mains:                         # … in the reserve of a motorway below, along it
                    if r is s or r.kind != "dual":
                        continue
                    got = self._reserve(s, r, a, b, clear)
                    if got is not None:
                        cand.append(got)
                cand.sort(key=lambda c: c[0])
                x = np.array([a, *(c[0] for c in cand), b])
                n = len(x)
                cost, prev = np.full(n, np.inf), np.zeros(n, int)
                cost[0] = 0.0
                for i in range(1, n):
                    L_ = x[i] - x[:i]
                    v = cost[:i] + (L_ / SPAN) ** 3 / 2.0 + (1.0 if i < n - 1 else 0.0) + np.where(L_ < 9.0, 3.0, 0.0)
                    prev[i] = int(np.argmin(v))
                    cost[i] = v[prev[i]]
                i, longest = n - 1, 0.0
                while i > 0:
                    longest = max(longest, float(x[i] - x[prev[i]]))
                    i = prev[i]
                    if i:
                        at, C, way = cand[i - 1]
                        out[s.name].append((at, C, foot, way))
                spans[s.name, round(a)] = longest
        return out, spans

    def _reserve(self, s, r, a, b, clear):
        """The place of a pier under ``s`` in the middle of the motorway ``r``, or None."""
        q = np.arange(a, b, 2.0)
        P = s.place(q, 0.0)
        n, sc, o, over = r.locate(P[:, 0], P[:, 1], r.wide + 30.0)
        i = np.nonzero((np.diff(np.sign(o)) != 0) & (np.diff(n) == 1) & (over[1:] <= 0))[0]
        if not len(i):
            return None
        i = int(i[0])
        f = o[i] / (o[i] - o[i + 1])
        at, sr = q[n[i]] + 2.0 * f, sc[i] + (sc[i + 1] - sc[i]) * f
        res = np.interp(sr, *r.marks["reserve"]) if "reserve" in r.marks else D.RES
        if res < 1.5 or r.of("h", sr) > s.of("h", at) - 3.0:
            return None
        _c, t, _k = s.line.at(np.array([at]))
        c, t2, _k = r.line.at(np.array([sr]))
        x = float(t[0, 0] * t2[0, 1] - t[0, 1] * t2[0, 0]) * s.hand
        if abs(x) < 0.25:
            return None
        w = t2[0] * math.copysign(1.0, x)
        lo, hi = float(-s.of("right", at)) + 0.9, float(s.of("left", at)) - 0.9
        m = max(1, int(round((hi - lo) / 7.0)))
        off = np.linspace(lo, hi, m + 1) if m > 1 else np.array([lo + 0.2 * (hi - lo), hi - 0.2 * (hi - lo)])
        C = c[0] + w[None, :] * (off / abs(x))[:, None]
        return (float(at), C, w) if clear(s, C, np.full(len(C), float(s.of("h", at)))).all() else None

    def _clear(self, s, P, z, middle: bool = True) -> np.ndarray:
        """Is there no road within 1.5 m of a pier at P, but over it? (``middle``: in a motorway's middle it may stand – there
        its crossbeam lies along that motorway: ``_reserve``.)"""
        ok = np.ones(len(P), bool)
        if not hasattr(self, "halves"):                      # (a loop passes one place twice: each half answers for itself)
            self.halves = self.mains + [q for r in self.slips for q in (r.part(r.span[0], 0.5 * sum(r.span)),
                                                                        r.part(0.5 * sum(r.span), r.span[1]))]
        for r in self.halves:
            n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide + 3.0)
            if not len(n):
                continue
            hit = (np.hypot(np.maximum(np.abs(o) - r.edge(sc, o), 0.0), a) < 2.2) & (r.of("h", sc) < z[n] - 1.0)
            if r.kind == "dual" and middle:
                res = np.interp(sc, *r.marks["reserve"]) if "reserve" in r.marks else np.full(len(n), D.RES)
                hit &= ~((np.abs(o) < 0.3) & (res >= 1.5))
            ok[n[hit]] = False
        for c, h in zip(self.rings, self.ring_h):
            ok &= (np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) > self.rr + 3.0) | (z < h + 1.0)
        return ok

    # ---- the junctions on a side road ------------------------------------------------------------------------------------
    def ring(self, u, v, z) -> int:
        self.rings.append(tuple(float(x) for x in self.world(u, v)))
        self.ring_h.append(float(z))
        return len(self.rings) - 1

    def road(self, name, line, pts, width, lanes, h) -> R.Road:
        """A road as the junctions know one (never on the terrain)."""
        r = R.Road(points=tuple(pts), id=name, **{**R.kind_settings("road"), "width": width, "lanes": lanes, "camber": 0.0,
                                                "shoulder": D.VERGE, "fill": D.BANK, "cut": D.BANK, "shoulder_slot": 0,
                                                "drive": self.iv.drive}, country=self.iv.country)
        if line is not None:
            r._line, r._key = line, tuple(tuple(float(v) for v in p) for p in r.points)
        r._over = h
        self.inner.append(r)
        return r

    def settle(self, iv) -> None:
        """The side road's roundabouts or crossings and the roads as they know them, at the interchange's plane."""
        key = (iv.z, iv.gx, iv.gy, iv.country)
        if not self.rings or getattr(self, "_settled", None) == key:
            return
        rds = self.inner
        inner = Inner([], lambda x, y: iv.surface(x, y))
        inner.stamps = list(rds)
        self.js = []
        for r in rds:
            r.country, r.nodes = iv.country, ()
            ln = r.line()
            q = np.linspace(0.0, ln.length, max(2, int(math.ceil(ln.length / R.LEVEL_STEP)) + 1))
            P = ln.at(q)[0]
            r.levels = tuple((iv.plane(P[:, 0], P[:, 1]) + np.interp(q / ln.length, *r._over)).tolist())
        for i, (c, h) in enumerate(zip(self.rings, self.ring_h)):
            size = {"radius": self.rr, "ring": RING} if self.kind == "roundabout" else {"stops": "none"}
            j = J.Junction(at=c, kind=self.kind, id=f"{self.kind.capitalize()} {i + 1}", **size,
                           z=float(iv.plane(np.array([c[0]]), np.array([c[1]]))[0] + h), gx=iv.gx, gy=iv.gy,
                           reach=min(D.BANK * max(abs(h), 1.0) + 8.0, R.REACH_MAX), country=iv.country)
            if iv.country:
                for k, v in L.settings(iv.country, self.kind, rds).items():
                    if k in ("splitters", "apron", "signs", "zebra", "planting") and hasattr(j, k):
                        setattr(j, k, v)
                j.cycle = False
                if self.kind == "crossing":
                    j.stops, j.signs, j.zebra = "all", False, False
            j._t = inner
            j._guard = lambda g: self._guard
            inner.stamps.append(j)
            self.js.append(j)
        try:
            for r in rds:
                r.nodes = J.nodes_of(inner, r)
            for j in self.js:
                j.geo()
        except T.TerrainError:                                  # (in the junction's own words: about roads nobody drew)
            raise NoRoom(f"there is no room for its {'roundabouts' if self.kind == 'roundabout' else 'crossings'} at this angle and "
                         "width of the other road") from None
        S = self.mains + self.slips
        cuts: dict = {}
        for j in self.js:                                       # the strips stop at the junctions' seams
            g = j.geo()
            for k, r in enumerate(g.roads):
                a, b = g.sc[k] - g.zone(k)[0], g.sc[k] + g.zone(k)[1]
                for st, f in self.onto.get(r.id) or [(next(s for s in S if s.name == r.id), lambda x: x)]:
                    cuts.setdefault(st.name, []).append(tuple(sorted((f(a), f(b)))))
        out = []
        for s in S:
            a, b = s.span
            parts = [(a, b)]
            s.marks["fade"] = [v for p in cuts.get(s.name, ()) for v in p]
            for x, y in cuts.get(s.name, ()):
                parts = [p for u, v in parts for p in ((u, min(v, x)), (max(u, y), v)) if p[1] - p[0] > 0.01]
            if s.kind != "dual" and s in self.slips:
                m = 0.5 * (a + b)
                parts = [p for u, v in parts for p in ((u, min(v, m)), (max(u, m), v)) if p[1] - p[0] > 0.01]
            out += [s.part(*p) if p != (a, b) else s for p in parts]
        self.strips = out
        self._settled = key

    def _guard(self, x, y):
        """A junction's banks make way for the strips."""
        w = np.ones(x.shape)
        for s in self.strips:
            n, sc, o, a = s.locate(x, y, s.wide + D.VERGE + J.GUARD)
            dd = np.sqrt(np.maximum(np.abs(o) - s.edge(sc, o) - D.VERGE, 0.0) ** 2 + a * a)
            w[n] = np.minimum(w[n], np.where(s.on_deck(sc) | (a > 0), 1.0, _smooth(0.0, J.GUARD, dd)))
        return w

    # ---- asking ---------------------------------------------------------------------------------------------------------
    def field(self, x, y, far: float = 3.0, skip=None):
        """m outside the nearest pavement (< 0 inside, ``far`` at most) and that pavement's height over the plane; a deck
        counts as pavement too."""
        e, h = np.full(x.shape, float(far)), np.zeros(x.shape)
        for s in self.strips:
            if s is skip:
                continue
            n, sc, o, a = s.locate(x, y, s.wide + far)
            q = np.abs(o) - s.edge(sc, o)
            q = np.where(a > 0.02, np.sqrt(np.maximum(q, 0.0) ** 2 + a * a), q)
            m = q < e[n]
            e[n[m]], h[n[m]] = q[m], s.of("h", sc[m])
        for j, z in zip(getattr(self, "js", ()), self.ring_h):
            g = j._try()
            if g is None:
                continue
            m = np.nonzero((x - g.C[0]) ** 2 + (y - g.C[1]) ** 2 <= (g.core + far) ** 2)[0]
            if len(m):
                q, _el, _loc = g.field(x[m], y[m])
                q = np.where(np.isfinite(q), q, far)
                m2 = q < e[m]
                e[m[m2]], h[m[m2]] = q[m2], z
        return e, h

    def shapes(self) -> list:
        """[(left edge, right edge)] of every stretch of road, as many points on both (the Map)."""
        out = []
        for s in self.strips:
            q = np.linspace(*s.span, max(2, int((s.span[1] - s.span[0]) / 5.0) + 1))
            out.append((s.place(q, s.of("left", q)), s.place(q, -s.of("right", q))))
        return out

    def outline(self) -> list:
        """The edges of everything as lines (x, y): what is shown while it is put down or moved."""
        out = []
        for s in self.mains + self.slips:
            q = np.linspace(*s.span, max(2, int((s.span[1] - s.span[0]) / (30.0 if s in self.mains and s.kind != "ring" else 8.0)) + 1))
            out += [s.place(q, s.of("left", q)), s.place(q, -s.of("right", q))]
        k = np.linspace(0, 2 * math.pi, 49)
        for c in self.rings if self.kind == "roundabout" else ():
            out.append(np.array(c) + self.rr * np.column_stack([np.cos(k), np.sin(k)]))
        return out


def _key(iv) -> tuple:
    """The choices a layout depends on, besides its place, direction and size."""
    return iv.form, iv.speed, iv.angle, iv.drive, iv.lanes, iv.lanes2, iv.half2, iv.top, iv.lift, iv.free, Q.across(iv.country)


def laid(iv) -> Layout:
    """The layout at the user's size: 1 = as large as the rules ask – larger bends until no slip road is steeper than ``GOAL``;
    its slip roads' decks as thick as their longest span asks."""
    key = _key(iv)
    if key not in _RULE:
        if len(_RULE) > 200:
            _RULE.clear()
        (k, lay), deep = _grown(iv, 1.0, 0.0), 0.0
        lay.finish()
        most = max((v for (name, _a), v in lay.spans.items() if name in {s.name for s in lay.slips}), default=0.0)
        if Q.depth(most, True) > lay.depth + 0.1:
            deep = round(Q.depth(most, True), 1)
            k, lay = _grown(iv, k, deep)
            if iv.size == 1.0:
                lay.finish()
        _RULE[key] = k, deep
        if iv.size == 1.0:
            lay.rule = k
            return lay
    k, deep = _RULE[key]
    lay = Layout(iv, k * iv.size, deep=deep)
    lay.rule = k
    return lay


def _grown(iv, k: float, deep: float) -> tuple:
    """(How much larger than the tightest bends it must be, its layout as far as a draft goes)."""
    good, why, no = None, None, 0
    for _ in range(14):
        try:
            lay = Layout(iv, k, True, deep)
            g = lay.steep()
        except NoRoom as e:
            why, no = e, no + 1
            if no > 4 or good is not None:                   # (a little steeper is better than five more tries: it had room once)
                break
            k = round(k * 1.15, 3)
            continue
        good = k, lay
        if g <= GOAL:
            break
        k = round(k * min(max((g / GOAL) ** 0.9, 1.02), 1.4), 3)
    if good is None:
        raise why
    return good


_FORKS: dict = {}                                # what a slip road runs between -> where it leaves and joins, how far out
_RULE: dict = {}                                 # choices -> (how much larger than the tightest bends, the decks' depth)


def _curve(q, z, ends, s) -> np.ndarray:
    """A smooth line through (q, z) read at ``s`` (Hermite, the slopes from both sides; the given ones at the ends)."""
    m = np.gradient(z, q)
    m[0], m[-1] = ends
    i = np.clip(np.searchsorted(q, s, side="right") - 1, 0, len(q) - 2)
    w = q[i + 1] - q[i]
    f = (s - q[i]) / w
    return (z[i] * (1 + 2 * f) * (1 - f) ** 2 + m[i] * w * f * (1 - f) ** 2 + z[i + 1] * f * f * (3 - 2 * f)
            - m[i + 1] * w * f * f * (1 - f))


def _joined(runs, s) -> list:
    """Stretches put together: overlapping ones, ones less than 30 m apart, and across what lies more than 8 m up."""
    out: list = []
    for a, b in sorted(runs):
        if out:
            x = out[-1][1]
            q = np.linspace(x, max(a, x), 20)
            if a - x < 30.0 or float(s.of("h", q).min()) > 8.0:
                out[-1] = (out[-1][0], max(b, x))
                continue
        out.append((a, b))
    return out


from .interchange_shapes import SHAPE, SIDE_ROAD, THREE  # noqa: E402 - the shapes build on ``Layout``
