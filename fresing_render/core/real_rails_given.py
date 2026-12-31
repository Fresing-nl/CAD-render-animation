"""A track whose straights, bends, heights and cant are **given** (task 0906c; note ``tasks/0906/PRORAIL.md``): what the owner of
a railway publishes, taken as it is – nothing is fitted. No Blender, no network.

``Given`` = a chain of pieces, each with its own measured place at both ends, so that no error adds up along the way.
``corners`` turns one or more of them into what a track is made of (``core/rail_line.py``: corners, radii, transitions).
Metres and radians, x and y of the place; a bend is 1 / radius, + = to the left.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import rail_line as L
from . import rail_make as MK
from .rail_line import RailError

SAME_BEND = 1e-6            # 1/m: two pieces go on in each other
STILL = 5e-4                # radians: a turn between two pieces that is only their rounding
FLAT = 0.004                # m: a bend that lies nearer to its own straight is none
STEP_OFF = 0.03             # m a transition from bend to bend may lie beside its true line
SOFT = 190.0                # m: the radius a real kink gets where there is room for it


@dataclass
class Row:
    """One piece: its length, its bend at both ends, and the measured places (x, y, direction) of both ends."""
    long: float
    k0: float
    k1: float
    a: tuple
    b: tuple

    def line(self) -> L.Line:
        return L.Line(*self.a, [(self.long, self.k0, self.k1)])

    def at(self, m) -> np.ndarray:
        """Places on it: worked out from its start, the little it misses its end by spread along it."""
        m = np.asarray(m, float)
        ln = self.line()
        miss = np.subtract(self.b[:2], ln.at(self.long)[0])
        return ln.at(m)[0] + (m / self.long)[..., None] * miss

    def cut(self, a: float, b: float) -> "Row":
        a, b = max(a, 0.0), min(b, self.long)
        if a <= 0.0 and b >= self.long:
            return self
        ln = self.line()
        turn = float(L.wrap(self.b[2] - float(ln.heading(self.long))))

        def place(m):
            if m <= 0.0:
                return self.a
            if m >= self.long:
                return self.b
            return (*map(float, self.at(m)), float(ln.heading(m)) + turn * m / self.long)
        k = [self.k0 + (self.k1 - self.k0) * m / self.long for m in (a, b)]
        return Row(b - a, k[0], k[1], place(a), place(b))

    def turned(self) -> "Row":
        return Row(self.long, -self.k1, -self.k0, (*self.b[:2], self.b[2] + math.pi), (*self.a[:2], self.a[2] + math.pi))


@dataclass
class Known:
    """What ``real_rails.make(..., given=)`` takes as it is. ``pieces``: {number of a line: ``Given`` along its points}; ``turnouts``:
    {number of a point: (row of ``rail_types.POINTS``, where its two straights meet, words)}; ``crossings``: [(x, y, tags,
    number)] = where streets cross; ``by``: whose data it is."""
    pieces: dict = field(default_factory=dict)
    turnouts: dict = field(default_factory=dict)
    crossings: list = field(default_factory=list)
    by: str = "ProRail"


def _none():
    return np.zeros(0)


@dataclass
class Given:
    """``rows`` in the order of travel; ``heights`` = (metres, heights of the rails above the sea), ``cants`` = (metres, mm by
    which the left rail lies higher): both straight between their points, empty = not known."""
    rows: list
    heights: tuple = field(default_factory=lambda: (_none(), _none()))
    cants: tuple = field(default_factory=lambda: (_none(), _none()))

    def __post_init__(self):
        self.s = np.concatenate([[0.0], np.cumsum([r.long for r in self.rows])])

    @property
    def length(self) -> float:
        return float(self.s[-1])

    def points(self) -> tuple:
        """(places along it, their metres): close enough for the chords to lie within 1 cm of the bends."""
        P, S = [], []
        for r, s in zip(self.rows, self.s):
            k = max(abs(r.k0), abs(r.k1))
            step = min(math.sqrt(8.0 * 0.01 / k), 20.0) if k > 1e-9 else 50.0
            m = np.linspace(0.0, r.long, max(1, math.ceil(r.long / step)) + 1)[:-1]
            P.append(r.at(m))
            S.append(s + m)
        P.append(np.array([self.rows[-1].b[:2]], float))
        S.append(self.s[-1:])
        return np.vstack(P), np.concatenate(S)

    def cut(self, a: float, b: float) -> "Given":
        rows = []
        for r, s in zip(self.rows, self.s):
            lo, hi = max(a - s, 0.0), min(b - s, r.long)
            if hi - lo > 1e-6:
                rows.append(r.cut(lo, hi))
        if not rows:
            raise RailError("Nothing is left of this piece of track")

        def along(v):
            m, z = v
            if not len(m):
                return v
            keep = (m > a) & (m < b)
            return (np.concatenate([[a], m[keep], [b]]) - a, np.concatenate([[np.interp(a, m, z)], z[keep], [np.interp(b, m, z)]]))
        return Given(rows, along(self.heights), along(self.cants))

    def metre(self, q) -> float:
        """The metre of the place on it nearest to ``q``."""
        if not hasattr(self, "_drawn"):
            self._drawn = self.points()
        p, s = self._drawn
        a, v = p[:-1], np.diff(p, axis=0)
        t = np.clip(((np.asarray(q, float) - a) * v).sum(1) / np.maximum((v * v).sum(1), 1e-12), 0.0, 1.0)
        d = ((a + t[:, None] * v - q) ** 2).sum(1)
        i = int(d.argmin())
        return float(s[i] + t[i] * (s[i + 1] - s[i]))

    def turned(self) -> "Given":
        n = self.length
        return Given([r.turned() for r in self.rows[::-1]], (n - self.heights[0][::-1], self.heights[1][::-1]),
                     (n - self.cants[0][::-1], -self.cants[1][::-1]))


def _whole(rows) -> list:
    """Pieces that were only cut in two are one again; a transition from one bend to another is steps of one bend each; one that goes
    through straight is two."""
    out: list = []
    for r in rows:
        p = out[-1] if out else None
        if p is not None and abs(p.k1 - r.k0) < SAME_BEND and abs(L.wrap(r.a[2] - p.b[2])) < STILL:
            g, h = (p.k1 - p.k0) / p.long, (r.k1 - r.k0) / r.long
            if abs(g - h) <= 0.05 * max(abs(g), abs(h)) + 1e-9:
                out[-1] = Row(p.long + r.long, p.k0, r.k1, p.a, r.b)
                continue
        out.append(r)
    done = []
    for r in out:
        if abs(r.k1 - r.k0) < SAME_BEND:
            done.append(r)
        elif r.k0 * r.k1 < 0.0:
            m = r.long * r.k0 / (r.k0 - r.k1)
            a, b = r.cut(0.0, m), r.cut(m, r.long)
            done += [Row(a.long, a.k0, 0.0, a.a, a.b), Row(b.long, 0.0, b.k1, b.a, b.b)]
        elif abs(r.k0) > SAME_BEND and abs(r.k1) > SAME_BEND:
            # n steps of one bend each (its first and last half as long): the nearer, the more of them
            n = min(max(1, math.ceil(r.long * math.sqrt(abs(r.k1 - r.k0) / (24.0 * STEP_OFF)))), 6)
            m = np.concatenate([[0.0], (np.arange(n) + 0.5) / n, [1.0]]) * r.long
            for i, (a, b) in enumerate(zip(m, m[1:])):
                c, k = r.cut(float(a), float(b)), r.k0 + (r.k1 - r.k0) * i / n
                done.append(Row(c.long, k, k, c.a, c.b))
        else:
            done.append(r)
    return done


def _groups(rows) -> list:
    """[("bend", its pieces) | ("kink", place, radians, room)] in the order of travel."""
    out: list = []
    before = None
    for i, r in enumerate(rows):
        if before is not None:
            by = float(L.wrap(r.a[2] - before.b[2]))
            if abs(by) > STILL:
                out.append(("kink", before.b[:2], by, 0.45 * min(before.long, r.long)))
                before = None
        bent = max(abs(r.k0), abs(r.k1)) > 1e-7
        if bent:
            same = before is not None and out and out[-1][0] == "bend" and out[-1][1][-1] is before and \
                abs(before.k1 - r.k0) < SAME_BEND and abs(before.k1) > SAME_BEND and (before.k0 + before.k1) * (r.k0 + r.k1) > 0.0
            if same:
                out[-1][1].append(r)
            else:
                out.append(("bend", [r]))
        before = r
    return out


def corners(given) -> tuple:
    """(points, radii, transitions) of the track along ``given`` (a list of ``Given``, end to end): the first and the last
    point are its ends, each point between them is a corner."""
    rows = _whole([r for g in given for r in g.rows if r.long > 1e-4])
    if not rows:
        raise RailError("This track has no length")
    P, R, T = [rows[0].a[:2]], [], []
    for g in _groups(rows):
        if g[0] == "kink":
            half = math.tan(0.5 * abs(g[2]))
            r = max(min(SOFT, g[3] / half), min(2.0, g[3]) / half)
            P.append(g[1])
            R.append(r)
            T.append((0.0, 0.0))
            continue
        q = g[1]
        long, turn = sum(r.long for r in q), abs(float(L.wrap(q[-1].b[2] - q[0].a[2])))
        if turn < 0.02 and long * turn / 8.0 < FLAT:
            continue
        # from its own start to its own end: the pieces turned and stretched the little that takes
        ln = L.Line(*q[0].a, [(r.long, r.k0, r.k1) for r in q])
        c, r, t = MK._corners_of(ln)
        if len(c) == 1 and not any(abs(e.k1 - e.k0) < SAME_BEND for e in q):       # transitions alone: tightest where they meet
            up = sum(e.long for e in q if abs(e.k1) > abs(e.k0))
            t = [(up, long - up)]
        if len(c) == 1:                                    # one corner: where the two measured directions meet
            a, b = q[0].a, q[-1].b
            u, v = L.unit(a[2]), L.unit(b[2])
            den = float(u[0] * v[1] - u[1] * v[0])
            if abs(den) > 1e-3:
                w = np.subtract(b[:2], a[:2])
                f = float(w[0] * v[1] - w[1] * v[0]) / den
                x = np.add(a[:2], f * u)
                if math.dist(x, c[0]) < 0.5:
                    c = [tuple(map(float, x))]
        P += c
        R += r
        T += t
    P.append(rows[-1].b[:2])
    # a corner that does not lie ahead of the one before it (two hardly bent pieces side by side) is none
    i = 1
    while i < len(P) - 1:
        d = np.subtract(P[i], P[i - 1])
        if float(d @ d) < 1e-4:
            del P[i], R[i - 1], T[i - 1]
            continue
        i += 1
    if len(P) > 2 and math.dist(P[-1], P[-2]) < 0.01:
        del P[-2], R[-1], T[-1]
    return [tuple(map(float, p)) for p in P], R, T
