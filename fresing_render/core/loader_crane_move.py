"""A truck crane lifts something (task 0897b): where the crane, the hook and the thing are at every frame, or a sentence that says why not. No Blender.

Everything is in the crane's own axes (``core/vehicles/cranes/moving.py``: x ahead of the truck, y left, z up from the frame's top, 0 on the slewing axis).
**The hook leads.** Its way is laid first – up, round, over what stands in between, down – over a map of heights (:class:`Heights`); then the booms follow it
exactly: the main boom's angle is chosen along the whole way at once (where the limits and the room allow it, near what a driver would do, without hurry),
and the outer boom's angle and length follow from it. Then the time: no faster than the hook, the slewing, a boom or an extension may go.

``setup`` unfolds (legs, main boom, outer boom), ``lift`` takes one thing to one place, ``fold`` puts the crane away. Each takes the state the crane is in and
gives a :class:`Motion`. What cannot be raises :class:`No` with a sentence for the user.

The limits by weight are the class's tonne-metres over the reach: **an estimate, never a lifting plan** ("8 Lifting plan" has cranes with a real chart).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import swing
from .vehicles.cranes import _numbers as N
from .vehicles.cranes import moving as M

SPEED = {"hook": 1.0, "slew": math.radians(22), "a": math.radians(14), "b": math.radians(20), "ext": .7}      # at speed 1: m/s, rad/s
PUSH = .75                      # m/s²: how softly the hook starts and stops
OVER = .35                      # m the load passes over what stands in between
ROUND = .14                     # m: how softly the hook's way bends
BESIDE = .22                    # m to its sides that count as in between
BOOM = .10                      # m of air round the booms
HANDS = 1.8                     # s: the ring goes into the hook
HOVER = .42                     # m over the thing's top where the hook waits for the ring
READY = (math.radians(64), math.radians(-18))        # the booms unfolded, before the first lift
SPARE = .03                     # m the extensions stay inside their own way (between two points of the way they may use it)
OUT = .15                       # m the boom stands out when it is ready
AROUND = math.radians(N.BESIDE)  # behind the cab: from the rear, so far to each side
FREE = math.radians(200)        # at the rear: from the bed, so far to each side
TILT = 3.0                      # degrees the truck may lean
CLASS_WORDS = "an estimate from the crane's class, no lifting plan"


class No(Exception):
    """What cannot be, as a sentence for the user."""


# ------------------------------------------------------------------------------------------------ the ground and what stands on it
@dataclass
class Heights:
    """The highest surface over every cell: ``z[i, j]`` at x0 + (i + .5) cell, y0 + (j + .5) cell; ``who`` = whose it is (index into ``names``, -1 = the ground)."""
    x0: float
    y0: float
    cell: float
    z: np.ndarray
    who: np.ndarray
    names: list = field(default_factory=list)
    own: str = ""                                   # the truck's own name
    # what is thinner than a cell (a rail, a mirror, a post): the highest edge over every cell, of the others and of its own truck. It counts for everything
    # that goes past or over, not for where a thing is set down: that may be close beside its neighbour.
    thin: np.ndarray | None = None
    thin_own: np.ndarray | None = None
    thin_who: np.ndarray | None = None              # whose the others' are

    @classmethod
    def flat(cls, z: float, reach: float, cell: float = .10) -> "Heights":
        n = int(math.ceil(reach / cell))
        return cls(-n * cell, -n * cell, cell, np.full((2 * n, 2 * n), float(z)), np.full((2 * n, 2 * n), -1, np.int32), [])

    def copy(self) -> "Heights":
        own = lambda v: None if v is None else v.copy()                 # noqa: E731
        return replace(self, z=self.z.copy(), who=self.who.copy(), names=list(self.names), thin=own(self.thin), thin_own=own(self.thin_own), thin_who=own(self.thin_who))

    def index(self, x, y):
        i = np.floor((np.asarray(x) - self.x0) / self.cell).astype(int)
        j = np.floor((np.asarray(y) - self.y0) / self.cell).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.z.shape[0]) & (j < self.z.shape[1])
        return np.where(ok, i, 0), np.where(ok, j, 0), ok

    def at(self, x, y) -> np.ndarray:
        i, j, ok = self.index(x, y)
        return np.where(ok, self.z[i, j], -np.inf)

    def name(self, x, y) -> str:
        i, j, ok = self.index(x, y)
        w = int(self.who[i, j]) if ok else -1
        return self.names[w] if 0 <= w < len(self.names) else ""

    def box(self, x, y, hx, hy, yaw, top, name: str = "") -> None:
        """A thing that stands there, as its box seen from above."""
        r = math.hypot(hx, hy) + self.cell
        i0, i1 = (int(np.clip((v - self.x0) / self.cell, 0, self.z.shape[0])) for v in (x - r, x + r + self.cell))
        j0, j1 = (int(np.clip((v - self.y0) / self.cell, 0, self.z.shape[1])) for v in (y - r, y + r + self.cell))
        if i1 <= i0 or j1 <= j0:
            return
        X, Y = np.meshgrid(self.x0 + (np.arange(i0, i1) + .5) * self.cell - x, self.y0 + (np.arange(j0, j1) + .5) * self.cell - y, indexing="ij")
        c, s, e = math.cos(yaw), math.sin(yaw), self.cell * .5
        inside = (np.abs(X * c + Y * s) <= hx + e) & (np.abs(Y * c - X * s) <= hy + e)
        if name and name not in self.names:
            self.names.append(name)
        w = self.names.index(name) if name else -1
        z, who = self.z[i0:i1, j0:j1], self.who[i0:i1, j0:j1]
        up = inside & (top > z)
        z[up], who[up] = top, w

    def edges(self, P, Q, own: bool, name: str = "") -> None:
        """Lines (n, 3) to (n, 3) that stand there, so thin that a look down at every cell's middle may miss them."""
        long = np.linalg.norm((Q - P)[:, :2], axis=1)
        n = np.minimum(np.ceil(long / (.6 * self.cell)).astype(int), 4000) + 1
        at = np.repeat(np.arange(len(P)), n)
        k = np.arange(len(at)) - np.repeat(np.cumsum(n) - n, n)
        A = P[at] + (Q - P)[at] * (k / np.maximum(n[at] - 1, 1))[:, None]
        i, j, ok = self.index(A[:, 0], A[:, 1])
        if not ok.any():
            return
        if self.thin is None:
            self.thin, self.thin_own = (np.full_like(self.z, -np.inf) for _ in range(2))
            self.thin_who = np.full(self.z.shape, -1, np.int32)
        cell, z = i[ok] * self.z.shape[1] + j[ok], A[ok, 2]
        order = np.lexsort((z, cell))
        last = order[np.r_[np.diff(cell[order]) > 0, True]]              # the highest over every cell
        cell, z = cell[last], z[last]
        t = (self.thin_own if own else self.thin).reshape(-1)
        up = z > t[cell]
        t[cell[up]] = z[up]
        if not own:
            if name and name not in self.names:
                self.names.append(name)
            self.thin_who.reshape(-1)[cell[up]] = self.names.index(name) if name else -1

    def highest_name(self, x, y) -> str:
        """Whose the highest is over these places, thin things as well."""
        i, j, ok = self.index(x, y)
        i, j = i[ok], j[ok]
        if not len(i):
            return ""
        best, name = -np.inf, ""
        for z, who in ((self.z, self.who), (self.thin, self.thin_who), (self.thin_own, None)):
            if z is None:
                continue
            q = int(np.argmax(z[i, j]))
            if z[i[q], j[q]] > best + 1e-6:
                w = -1 if who is None else int(who[i[q], j[q]])
                best, name = z[i[q], j[q]], self.own if who is None else self.names[w] if 0 <= w < len(self.names) else ""
        return name

    def wider(self, r: float) -> np.ndarray:
        """The heights with everything ``r`` wider on all sides."""
        return self._wide(max(0, int(math.ceil(r / self.cell - 1e-6))))

    def _wide(self, k: int) -> np.ndarray:
        z = self.z
        for more in (self.thin, self.thin_own):
            z = z if more is None else np.maximum(z, more)
        for axis in (0, 1):
            left = k
            step = 1
            while left > 0:                                             # doubling: a window of any width in a few looks
                d = min(step, left)
                a, b = np.full_like(z, -np.inf), np.full_like(z, -np.inf)
                cut = [slice(None)] * 2
                into = [slice(None)] * 2
                cut[axis], into[axis] = slice(d, None), slice(None, -d)
                a[tuple(into)] = z[tuple(cut)]
                b[tuple(cut)] = z[tuple(into)]
                z = np.maximum(z, np.maximum(a, b))
                left -= d
                step *= 2
        return z


@dataclass(frozen=True)
class Load:
    """What hangs under the hook's seat (where the ring lies in the hook): a box ``low`` m below it to ``-up`` below it,
    ``hx`` / ``hy`` its half sizes, ``cx`` its middle ahead of the seat, in its own axes."""
    hx: float
    hy: float
    low: float
    up: float                                       # the box's top, above the seat (- = below it)
    cx: float = 0.0

    def points(self, more: float = 0.0, step: float = .18) -> np.ndarray:
        a = [np.linspace(-h - more, h + more, max(2, int(math.ceil(2 * (h + more) / step)) + 1)) for h in (self.hx, self.hy)]
        X, Y = np.meshgrid(*a, indexing="ij")
        return np.stack([X.ravel() + self.cx, Y.ravel()], 1)


@dataclass(frozen=True)
class Thing:
    """One thing: where it stands (the middle of its box, seen from above; its underside ``z``), its size, how it is turned, how heavy it is."""
    name: str
    x: float
    y: float
    z: float
    hx: float
    hy: float
    high: float
    yaw: float = 0.0
    kg: float = 0.0
    guessed: bool = True                            # the weight is a guess from its size
    rig: float = 0.0                                # from its top to the ring when the slings are tight; 0 = as it needs
    stiff: bool = False                             # the ring stands there by itself (the eye of a pallet fork): nothing to pull tight
    wide: float = 0.0                               # what the gear needs beyond the thing's own box, ahead of it (a fork's back)

    @property
    def top(self) -> float:
        return self.z + self.high

    def slings(self) -> float:
        """How high the ring hangs over its top: the slings 55 degrees or steeper."""
        return self.rig or max(.55, round(math.hypot(self.hx, self.hy) * .82 * math.tan(math.radians(55)), 2))


@dataclass(frozen=True)
class Place:
    x: float
    y: float
    z: float                                        # what its underside comes to stand on
    yaw: float = 0.0


@dataclass(frozen=True)
class Way:
    """What the user may change of a lift."""
    speed: float = 1.0
    height: float = 0.0                             # the thing's underside at least so high over the ground it stands on, on the way
    side: str = "AUTO"                              # LEFT, RIGHT: the way round of a crane that can go both ways
    swing: str = "CALM"                             # "", CALM, LIVELY


@dataclass
class Motion:
    """One step of the crane, a row per frame (both ends in it)."""
    st: M.State
    load: np.ndarray | None = None                  # (n, 4, 4) in the crane's axes: what the thing has moved since it stood where it was
    ring: np.ndarray | None = None                  # (n) m: the ring over the thing's top; it rests on it at 0
    held: np.ndarray | None = None                  # (n) 0 … 1: the ring is in the hook
    marks: dict = field(default_factory=dict)       # name -> frame
    said: list = field(default_factory=list)
    slings: float = 0.0
    reach: float = 0.0                              # the farthest the thing was from the crane's middle

    def __len__(self):
        return len(self.st)

    @property
    def last(self) -> M.State:
        return self.st.row(-1)

    def finish_with(self, back: Motion) -> None:
        """Fold in the same step. The released load and its gear stay put."""
        self.st = M.State.joined([self.st, back.st])
        for name in ("load", "ring", "held"):
            values = getattr(self, name)
            setattr(self, name, np.concatenate([values, np.repeat(values[-1:], len(back), axis=0)]))


# ------------------------------------------------------------------------------------------------ the crane's reach
def wrap(a):
    return (np.asarray(a) + math.pi) % (2 * math.pi) - math.pi


def middle_of(c: M.Crane) -> float:
    return math.pi if c.behind_cab else 0.0


def near_middle(c, phi):
    """The angle, counted so that it lies within half a turn of the middle of the slewing range."""
    m = middle_of(c)
    return m + wrap(np.asarray(phi) - m)


def ready_row(c: M.Crane) -> M.State:
    """Folded, with its angles counted as here."""
    st = M.folded(c)
    st.slew = near_middle(c, st.slew)
    st.yaw = st.slew.copy()
    return st


_STEEP: dict = {}


def steepest(c) -> float:
    if c.S not in _STEEP:
        _STEEP[c.S] = N.steepest(c.S)
    return _STEEP[c.S]


def grid(c) -> np.ndarray:
    return np.arange(math.radians(-38), steepest(c) + 1e-9, math.radians(1.0))


def booms(c: M.Crane, u, z, a):
    """(b, length) of the outer boom that bring its end to (u, z) with the main boom at ``a``; whether the crane can."""
    p2 = M.N_along(c.p1, a, c.S.main)
    dx, dz = u - p2[0], z - p2[1]
    L = np.sqrt(np.maximum(dx * dx + dz * dz - c.tz ** 2, 1e-9))
    b = np.arctan2(dz, dx) - np.arctan2(c.tz, L)
    rel = b - a
    ok = (L >= c.shortest + SPARE) & (L <= c.longest - SPARE) & (rel >= c.low_rel + .01) & (rel <= c.high_rel) & (b >= M.LOWEST) & (b <= c.up)
    return b, L, ok


def upright(c, r):
    """From the hook's distance to the axis to the distance along the booms' plane (the hook hangs beside it)."""
    return np.sqrt(np.maximum(np.asarray(r, float) ** 2 - c.off ** 2, .01))


def far_at(c: M.Crane, z: float) -> tuple:
    """(nearest, farthest) the pin at the boom's end gets to the axis at a height; (0, 0) = not at all."""
    r = np.arange(.6, c.reach + 1.0, .05)
    _b, _L, ok = booms(c, upright(c, r)[:, None], z, grid(c)[None])
    r = r[ok.any(1)]
    return (float(r[0]), float(r[-1])) if len(r) else (0.0, 0.0)


# ------------------------------------------------------------------------------------------------ the world round the crane
class Room:
    """The heights as the crane needs them: for the load (with the column and the legs in the way), and for the booms."""

    def __init__(self, c: M.Crane, heights: Heights):
        self.c, self.h = c, heights
        self.legs = heights.copy()
        for side, x in (() if c.rails else ((-1, c.front), (1, 0.0))):
            y0, y1 = side * c.y_in - c.y_mid, side * (c.y_out + .16) - c.y_mid
            self.legs.box(x, (y0 + y1) / 2, .20, abs(y1 - y0) / 2, 0.0, c.zc + .30 * c.k + .10, "its own support leg")
        self.all = self.legs.copy()
        self.all.box(0.0, 0.0, .55 * c.k + .12, .55 * c.k + .12, 0.0, c.p1[1] + .45, "the crane's own column")
        self.near = replace(self.all, z=self.all.wider(BESIDE))
        # what of the truck stands in the crane's own room: the booms are drawn to lie over it
        wide = c.wide + BOOM
        self.bare, self.lane = (self._without(heights, c, more, wide) for more in (0.0, wide + 2 * heights.cell))
        self.booms = replace(self.legs, z=self.legs.wider(c.wide + BOOM))
        self.tight = self.all

    @staticmethod
    def _without(h: Heights, c, more: float, wide: float) -> Heights:
        """The heights without the truck in the crane's own room and ``more`` to both sides of it. A crane that only raises its folded booms keeps to
        the lane they lie in: the cab and the headboard beside it (``lane``) are as near as they are drawn."""
        out = h.copy()
        if h.own in h.names:
            X = h.x0 + (np.arange(h.z.shape[0]) + .5) * h.cell
            own = (X > -.62 * c.S.room - more) & (X < -c.axis[0] + .25 + more)
            out.z[own[:, None] & (h.who == h.names.index(h.own))] = -c.frame_z
            if h.thin_own is not None:
                out.thin_own = np.where(own[:, None], -np.inf, h.thin_own)
        return replace(out, z=out.wider(wide))

    def need(self, xy, yaw, load: Load, near=True) -> np.ndarray:
        """(n) the height of the highest that lies under the load at each place."""
        P = load.points()
        cs, sn = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
        H = self.near if near else self.tight
        return H.at(xy[:, :1] + P[None, :, 0] * cs - P[None, :, 1] * sn, xy[:, 1:] + P[None, :, 0] * sn + P[None, :, 1] * cs).max(1)

    def highest(self, xy, yaw, load, near=True) -> str:
        """The name of the highest thing under the load on its way."""
        k = int(np.argmax(self.need(xy, yaw, load, near)))
        P = load.points()
        cs, sn = math.cos(yaw[k]), math.sin(yaw[k])
        x, y = xy[k, 0] + P[:, 0] * cs - P[:, 1] * sn, xy[k, 1] + P[:, 0] * sn + P[:, 1] * cs
        H = self.near if near else self.tight
        q = int(np.argmax(H.at(x, y)))
        return self.whose(x[q], y[q])

    def whose(self, x, y, r=.35) -> str:
        return _name(self.all, x, y, r)


def said(name: str) -> str:
    return "the ground" if not name else name if name.startswith(("its ", "the ")) else f"'{name}'"


# ------------------------------------------------------------------------------------------------ the hook's way
def ease(x) -> np.ndarray:
    """0 … 1, soft at both ends, even in between."""
    x, e = np.clip(np.asarray(x, float), 0, 1), .25
    v = 1.0 / (1.0 - e)
    lo = v * x * x / (2 * e)
    hi = 1 - v * (1 - x) ** 2 / (2 * e)
    return np.where(x < e, lo, np.where(x > 1 - e, hi, v * (x - e / 2)))


@dataclass
class Line:
    """The hook's way as points about evenly spaced: where the seat is (polar round the axis), how what hangs is turned."""
    phi: np.ndarray
    r: np.ndarray
    z: np.ndarray
    yaw: np.ndarray

    def xy(self):
        return np.stack([self.r * np.cos(self.phi), self.r * np.sin(self.phi)], 1)

    def __len__(self):
        return len(self.phi)


def spaced(phi, r, z, yaw, step=.04) -> Line:
    """The same way with points every ``step`` m (a turn on the spot counts as well)."""
    X = np.stack([phi, r, z, yaw], 1)
    d = np.sqrt((np.diff(r)) ** 2 + (r[1:] * np.diff(phi)) ** 2 + np.diff(z) ** 2 + (.6 * np.diff(yaw)) ** 2)
    q = np.r_[0.0, np.cumsum(d)]
    keep = np.r_[True, np.diff(q) > 1e-9]
    X, q = X[keep], q[keep]
    if q[-1] < 1e-6:
        return Line(*np.repeat(X[:1], 2, 0).T)
    n = max(3, int(math.ceil(q[-1] / step)) + 1)
    s = np.linspace(0, q[-1], n)
    return Line(*(np.interp(s, q, X[:, k]) for k in range(4)))


def over(room: Room, A, B, load: Load, base: float, more: float, pull: float) -> Line:
    """From ``A`` to ``B`` (both (phi, r, z, yaw)): up, round, down. The round starts as soon as the load is over what comes, and it goes down as soon as
    nothing more comes. ``base``: at least so high (the load's underside), ``more``: higher still; ``pull``: nearer to the crane on the way."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    n = 240
    s = np.linspace(0, 1, n)
    phi = A[0] + (B[0] - A[0]) * s
    r = (A[1] + (B[1] - A[1]) * s) * (1 - pull * np.sin(math.pi * s) ** .8)
    yaw = A[3] + (B[3] - A[3]) * ease(s)
    xy = np.stack([r * np.cos(phi), r * np.sin(phi)], 1)
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T) + .4 * np.abs(np.diff(yaw)))]
    long = far[-1]
    if long < .02:
        return spaced(np.r_[A[0], B[0]], np.r_[A[1], B[1]], np.r_[A[2], B[2]], np.r_[A[3], B[3]])
    need = room.need(xy, yaw, load) + OVER + load.low
    # over the first and the last hand's width it goes straight up and down beside what stands there
    free = (far < .03) | (far > long - .03)
    need[free] = -np.inf
    top = max(A[2], B[2], float(need.max()), base + load.low) + more
    if long < .5 and need.max() < min(A[2], B[2]):
        top = max(A[2], B[2])
    up, down = top - A[2], top - B[2]
    m = 500

    # time in metres of hook way: up, then the round, overlapping by as much as stays free
    def line(o1, o2):
        T1, T2, T3 = max(up, 1e-6), long, max(down, 1e-6)
        t1 = T1 - o1
        t2 = t1 + T2 - o2
        t = np.linspace(0, max(t2 + T3, t1 + T2, T1), m)
        w = ease((t - t1) / T2)
        z = A[2] + up * ease(t / T1) - down * ease((t - t2) / T3)
        return w, z

    def fine(o1, o2):
        w, z = line(o1, o2)
        d = w * long
        inside = (d >= .03) & (d <= long - .03)
        return bool((z[inside] >= np.interp(d[inside], far, np.where(free, -1e9, need))[...] - 1e-6).all())

    def most(test, limit):
        if test(limit):
            return limit
        lo, hi = 0.0, limit
        for _ in range(9):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if test(mid) else (lo, mid)
        return lo
    o1 = most(lambda o: fine(o, 0.0), min(up, long / 2) * .9)
    o2 = most(lambda o: fine(o1, o), min(down, long / 2) * .9)
    w, z = line(o1, o2)
    d = w * long
    way = spaced(np.interp(d, far, phi), np.interp(d, far, r), z, np.interp(d, far, yaw))
    return Line(*(_soft(v, ROUND / .04) for v in (way.phi, way.r, way.z, way.yaw)))                  # (a corner is a jerk at any speed)


# ------------------------------------------------------------------------------------------------ the booms follow
@dataclass
class Follow:
    line: Line
    slew: np.ndarray
    a: np.ndarray
    b: np.ndarray
    ext: np.ndarray


def clear(c, room: Room, slew, a, b, L, load=None, seat=None, yaw=None, over: Heights | None = None) -> np.ndarray:
    """Whether the booms stand free of everything (and of the load under the hook): any shape, the same for all. ``over`` = other heights than with the
    crane's own legs."""
    slew, a, b, L = np.broadcast_arrays(slew, a, b, L)
    cs, sn = np.cos(slew), np.sin(slew)
    ok = np.ones(a.shape, bool)
    H = room.booms if over is None else over
    p2 = M.N_along(c.p1, a, c.S.main)
    if load is not None:
        d = yaw - slew
        hu = np.abs(load.hx * np.cos(d)) + np.abs(load.hy * np.sin(d)) + np.abs(load.cx) + .12
        ru = seat[0]
        top, low = seat[1] + load.up + .08, seat[1] - load.low - .10
    for q in np.linspace(.30, 1.0, 8):
        u, z = M.N_along(c.p1, a, c.S.main * q)
        x, y = u * cs, u * sn
        half = c.half + .06 * c.k
        ok &= z - half - BOOM >= H.at(x, y)
        if load is not None:
            ok &= (np.abs(u - ru) > hu + .1) | (z - half >= top) | (z + half <= low)
    for q in np.linspace(-.1, 1.0, 15):
        far = np.where(q < 0, -.30 * c.k, L * q)
        u, z = M.N_along(p2, b, far)
        x, y = u * cs + c.off * sn, u * sn - c.off * cs
        half = c.half + .05
        ok &= z - half - BOOM >= H.at(x, y)
        if load is not None and q < .99:
            ok &= (np.abs(u - ru) > hu) | (z - half >= top) | (z + half <= low)
    return ok


def follow(c: M.Crane, room: Room, line: Line, load: Load, a0: float | None, what: str) -> Follow:
    """The main boom's angle along the whole way at once, the rest from it."""
    n = len(line)
    A = grid(c)
    tipz = line.z + c.seat
    u = upright(c, line.r)
    slew = line.phi + np.arctan2(c.off, u)
    b, L, can = booms(c, u[:, None], tipz[:, None], A[None])
    if not can.any(1).all():
        k = int(np.argmin(can.any(1)))
        near, far = far_at(c, float(tipz[k]))
        if far and line.r[k] < near:
            raise No(f"Too near: {what} would hang {line.r[k]:.1f} m from the crane's column, and the boom cannot fold closer than {max(near, line.r[k] + .1):.1f} m there")
        if not far:
            raise No(f"Too high: the hook would have to go {tipz[k] - c.seat + c.frame_z:.1f} m up, higher than this crane gets")
        most = int(np.argmax(np.where(can.any(1), -1.0, line.r)))       # (not the first place out of reach: how far it is)
        reach = far_at(c, float(tipz[most]))[1]
        k, far = (most, reach) if reach else (k, far)
        raise No(f"Too far: {what} is {max(line.r[k], far + .1):.1f} m from the crane and its boom reaches {far:.1f} m at that height – park the truck {line.r[k] - far + .15:.1f} m nearer")
    free = can & clear(c, room, slew[:, None], A[None], b, L, load, (u[:, None], line.z[:, None]), line.yaw[:, None])
    if not free.any(1).all():
        k = int(np.argmin(free.any(1)))
        raise No(_blocked(c, room, slew[k], A[can[k]], b[k][can[k]], L[k][can[k]], what))
    cost = ((np.degrees(A) - 60) / 26) ** 2 + ((np.degrees(b) - 16) / 26) ** 2 + .3 * (L - c.shortest) / c.S.step
    # a little more room is better than just enough
    edge = free[:, 1:-1] & free[:, :-2] & free[:, 2:]
    cost[:, 1:-1] += np.where(edge, 0.0, .6)
    cost = np.where(free, cost * .02, np.inf)
    best = cost.copy()
    if a0 is not None:
        j = int(np.argmin(np.abs(A - a0) + np.where(can[0], 0, 9)))
        best[0] = np.inf
        best[0, max(0, j - 1):j + 2] = 0.0
    m = len(A)
    back = np.zeros((n, m), np.int8)
    for i in range(1, n):
        look = np.full((7, m), np.inf)
        for w in range(-3, 4):
            src = best[i - 1, max(0, -w):m - max(0, w)] if w <= 0 else best[i - 1, w:]
            if w <= 0:
                look[w + 3, -w:] = best[i - 1, :m + w] + .05 * w * w
            else:
                look[w + 3, :m - w] = src + .05 * w * w
        k = np.argmin(look, 0)
        best[i] = np.take_along_axis(look, k[None], 0)[0] + cost[i]
        back[i] = k - 3
    j = int(np.argmin(best[-1]))
    if not np.isfinite(best[-1, j]):
        raise No(f"The booms cannot follow the hook with {what}: something stands in their way half-way")
    way = np.empty(n, int)
    way[-1] = j
    for i in range(n - 1, 0, -1):
        way[i - 1] = way[i] + back[i, way[i]]
    a, held = A[way], False
    far = np.arange(n) * .04
    # as smooth as the room allows; from the angle it has now to the way's own over so long a bit
    for ramp, wide in ((1.2, .9), (1.2, .5), (1.2, .25), (1.2, 0.0), (.5, .25), (.5, 0.0), (.2, 0.0)):
        s = a if a0 is None else a + (a0 - a[0]) * np.clip(1 - far / ramp, 0, 1)
        s = np.clip(_soft(s, wide / .04), A[0], A[-1])
        s[0] = a[0] if a0 is None else a0
        bb, LL, ok = booms(c, u, tipz, s)
        fits = (LL >= c.shortest - .002) & (LL <= c.longest + .002) & (bb <= c.up + .01)
        ok &= clear(c, room, slew, s, bb, LL, load, (u, line.z), line.yaw)
        if ok[1:].all():
            held = True
            break
        if (ok | (far < 1.6)).all() and fits.all():                    # just outside by the rounding of the angles at its start: held inside
            held = True
            break
    if not held:
        raise No(f"The booms cannot follow the hook with {what}: there is too little room")
    return Follow(line, slew, s, bb, LL - c.shortest)


def _soft(x, sigma):
    if sigma <= 0 or len(x) < 3:
        return x.copy()
    n = len(x)
    k = min(int(3 * sigma), n - 1)
    w = np.exp(-.5 * (np.arange(-k, k + 1) / sigma) ** 2)
    pad = np.r_[2 * x[0] - x[k:0:-1], x, 2 * x[-1] - x[-2:-k - 2:-1]]
    return np.convolve(pad, w / w.sum(), "valid")


def _blocked(c, room, slew, a, b, L, what) -> str:
    """Whose edge the booms hit at one place: of all the ways they can stand there (``a``, ``b``, ``L``) the one that fails by the least."""
    deep, X, Y = [], [], []
    p2 = M.N_along(c.p1, a, c.S.main)
    for main, q in [(True, q) for q in np.linspace(.30, 1.0, 8)] + [(False, q) for q in np.linspace(-.1, 1.0, 15)]:      # (the places ``clear`` looks at)
        u, z = M.N_along(c.p1, a, c.S.main * q) if main else M.N_along(p2, b, -.30 * c.k if q < 0 else L * q)
        w = 0.0 if main else c.off
        X.append(u * np.cos(slew) + w * np.sin(slew))
        Y.append(u * np.sin(slew) - w * np.cos(slew))
        deep.append(room.booms.at(X[-1], Y[-1]) - (z - c.half - (.06 * c.k if main else .05) - BOOM))
    deep = np.array(deep)
    k = int(np.argmin(deep.max(0)))
    q = int(np.argmax(deep[:, k]))
    if deep[q, k] <= 0:
        return f"In the way: {what} itself hangs too close under the boom – it is too large for this crane there"
    return f"In the way: the boom cannot get over {said(room.whose(X[q][k], Y[q][k], c.wide + BOOM + .1))} with {what}"


# ------------------------------------------------------------------------------------------------ the time
def timed(f: Follow, way: Way, fps: float) -> np.ndarray:
    """The place on the way (0 … len - 1) at every frame: as fast as the slowest joint allows, soft at the ends and in every bend."""
    n = len(f.line)
    x, y = f.line.xy().T
    P = np.stack([x, y, f.line.z], 1)
    ds = np.linalg.norm(np.diff(P, axis=0), axis=1)
    if n < 3:                                                           # it is there already
        return np.linspace(0, n - 1, max(2, int(round(.2 * fps))))
    k = max(way.speed, .05)
    lim = np.full(n - 1, 1e9)
    for v, top in ((ds, SPEED["hook"]), (np.abs(np.diff(f.slew)), SPEED["slew"]), (np.abs(np.diff(f.a)), SPEED["a"]), (np.abs(np.diff(f.b)), SPEED["b"]),
                   (np.abs(np.diff(f.ext)), SPEED["ext"]), (np.abs(np.diff(f.line.yaw)), math.radians(24))):
        lim = np.minimum(lim, top * k / np.maximum(v, 1e-9))            # places per second
    v = np.r_[lim[0], np.minimum(lim[1:], lim[:-1]), lim[-1]]
    if n > 4:                                                           # bends: the push sideways stays small
        K = np.r_[0, np.linalg.norm(np.diff(P, 2, axis=0), axis=1), 0]
        K = np.maximum.reduce([K, np.r_[K[1:], 0], np.r_[0, K[:-1]]])
        v = np.minimum(v, np.sqrt(1.5 * PUSH * k * k / np.maximum(K, 1e-9)))
        for q, top in ((f.slew, SPEED["slew"]), (f.a, SPEED["a"]), (f.b, SPEED["b"]), (f.ext, SPEED["ext"])):        # nor does a joint jerk
            K = np.r_[0, np.abs(np.diff(q, 2)), 0]
            K = np.maximum.reduce([K, np.r_[K[1:], 0], np.r_[0, K[:-1]]])
            v = np.minimum(v, np.sqrt(top / .35 * k * k / np.maximum(K, 1e-9)))
    step = np.maximum(np.r_[ds, ds[-1:]], .02)
    acc = PUSH * k * k / step
    v2 = v * v
    v2[0] = v2[-1] = 0.0
    for i in range(1, n):
        v2[i] = min(v2[i], v2[i - 1] + 2 * acc[i - 1])
    for i in range(n - 2, -1, -1):
        v2[i] = min(v2[i], v2[i + 1] + 2 * acc[i])
    s = np.sqrt(v2)
    t = np.r_[0.0, np.cumsum(2.0 / np.maximum(s[1:] + s[:-1], 1e-6))]
    m = max(2, int(math.ceil(t[-1] * fps)) + 1)
    q = np.interp(np.linspace(0, t[-1], m), t, np.arange(n))
    w = int(.35 / max(k, .2) * fps)                                     # and no jerk
    if w > 1:
        box = np.ones(w) / w
        q = np.convolve(np.r_[np.zeros(w), q, np.full(w, n - 1.0)], box, "same")[w // 2:m + w + w // 2]
        q = np.clip(q, 0, n - 1)
        q[0], q[-1] = 0.0, n - 1.0
    return q


def rows(c, f: Follow, q, legs: M.State) -> M.State:
    """The crane at every frame, worked out anew at the hook's exact place (not between two answers)."""
    i = np.arange(len(f.line))
    at = lambda v: _cubic(q, i, v)                                      # noqa: E731
    r, phi, z, a, yaw = at(f.line.r), at(f.line.phi), at(f.line.z), np.minimum(at(f.a), steepest(c)), at(f.line.yaw)
    u = upright(c, r)
    b, L, _ok = booms(c, u, z + c.seat, a)
    n = len(q)
    same = lambda v: np.repeat(np.asarray(v), n, 0)                     # noqa: E731
    return M.State(phi + np.arctan2(c.off, u), a, b, np.clip(L - c.shortest, 0, c.longest - c.shortest), same(legs.legs), same(legs.down), same(legs.feet), yaw, np.zeros((n, 3)))


def _cubic(q, i, v):
    """Between the points without corners (Catmull-Rom)."""
    n = len(v)
    k = np.clip(np.floor(q).astype(int), 0, n - 2)
    t = q - k
    p0, p1, p2, p3 = v[np.maximum(k - 1, 0)], v[k], v[k + 1], v[np.minimum(k + 2, n - 1)]
    return .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)


def still(row: M.State, seconds: float, fps: float) -> M.State:
    n = max(1, int(round(seconds * fps)))
    return M.State(*(np.repeat(getattr(row, k), n, 0) for k in M.FIELDS))


# ------------------------------------------------------------------------------------------------ one move of the hook
def seat_of(c, row: M.State) -> tuple:
    """(phi, r, z, yaw) of where the load hangs; without its swing."""
    p = M.seats(c, row)[0] if c.winch else M.tips(c, row)[0]
    phi = float(row.slew[0]) - math.atan2(c.off, float(upright(c, math.hypot(p[0], p[1]))))
    return phi, math.hypot(p[0], p[1]), p[2] if c.winch else p[2] - c.seat, float(row.yaw[0])


def turns(c, phi0: float, x: float, y: float, side: str) -> list:
    """The angles to go to for a point: every way round the crane has, the asked or the shorter one first."""
    mid, most = middle_of(c), AROUND if c.behind_cab else FREE
    to = math.atan2(y, x)
    r = max(math.hypot(x, y), .3)
    lead = math.atan2(c.off, float(upright(c, r)))
    got = [t for t in (mid + wrap(to - mid) + k * 2 * math.pi for k in (-1, 0, 1)) if abs(t + lead - mid) <= most + 1e-9]
    if not got:
        raise No("Not over the cab: a crane behind the cab turns to the sides and over the bed, not to the front")
    got.sort(key=lambda t: abs(t - phi0))
    if side in ("LEFT", "RIGHT") and len(got) > 1:                      # + is to the left
        got.sort(key=lambda t: (t - phi0 < 0) == (side == "LEFT"))
    return got


def _outward(c, room, line: Line, load: Load) -> Line | None:
    """The same way, but never nearer to the column than the boom's end can get at each height: what was set down close by lets the hook go outward."""
    tip = line.z + c.seat
    z = np.linspace(tip.min(), tip.max(), 24)
    near = np.array([far_at(c, float(v))[0] for v in z])
    if (near <= 0).any():
        return None
    i = np.arange(len(tip))
    r = np.maximum(line.r, np.interp(tip, z, near) + .07 * np.minimum(1, np.minimum(i, i[::-1]) / 5))       # (it starts where it hangs)
    if (r <= line.r + .005).all():
        return None
    new = spaced(line.phi, _soft(r, .12 / .04), line.z, line.yaw)
    if abs(new.r[-1] - line.r[-1]) > .01:                               # it still ends where it was asked to
        return None
    new.r[0], new.r[-1] = line.r[0], line.r[-1]
    low = room.need(new.xy(), new.yaw, load, False) + load.low
    return new if (new.z[3:] >= low[3:] + .02).all() else None


def go(c, room, row, to, load: Load, way: Way, fps, what, base=-np.inf, side="AUTO", pickup=-np.inf) -> tuple:
    """The hook from where it is to ``to`` = (x, y, z, yaw): (rows, the farthest it was). Tries higher and nearer to the crane before it says no."""
    if c.winch:
        from . import loader_crane_hoist
        return loader_crane_hoist.travel(c, room, row, to, load, way, fps, base, side, pickup)
    A = seat_of(c, row)
    first = None
    for phi in turns(c, A[0], to[0], to[1], side):
        B = (phi, math.hypot(to[0], to[1]), to[2], to[3])
        for more, pull in ((0, 0), (0, .15), (0, .3), (.6, 0), (.6, .2), (1.5, .1), (1.5, .35), (0, .45), (0, -.25), (.6, -.5)):
            try:
                line = over(room, A, B, load, base, more, pull)
                f = follow(c, room, line, load, float(row.a[0]), what)
            except No as e:
                first = first or e
                continue
            return rows(c, f, timed(f, way, fps), row), float(line.r.max())
        if load.up == 0.0 and str(first).startswith("Too near"):         # (the empty hook)
            for more in (0, .3, .9):
                line = _outward(c, room, over(room, A, B, load, base, more, 0), load)
                try:
                    if line is not None:
                        f = follow(c, room, line, load, float(row.a[0]), what)
                        return rows(c, f, timed(f, way, fps), row), float(line.r.max())
                except No:
                    continue
    raise first


# ------------------------------------------------------------------------------------------------ unfolding
def _leg_swing(c, heights, side: int, x: float) -> str:
    """What stands where a leg swings along the truck, down or up again; "" = nothing."""
    if c.rails or c.fixed:
        return ""
    y1 = side * c.y_out - c.y_mid
    wide = .13 * c.k + .08                                              # (half its plate, and a little)
    X, Y = np.meshgrid(x + np.linspace(-wide, c.foot + .05, 14), y1 + np.linspace(-wide, wide, 5))     # it swings ahead
    over = heights.at(X, Y) - (c.zc - np.sqrt(np.maximum((c.foot + .05) ** 2 - (X - x) ** 2, 0)) - .02)
    q = np.unravel_index(int(np.argmax(over)), over.shape)
    return heights.name(X[q], Y[q]) if over[q] > 0 else ""


def _feet(c, room, heights) -> np.ndarray:
    """How far each foot goes down to the ground (right, left); a sentence when a leg has no room."""
    out = []
    if c.rails:
        return np.zeros(2)
    long = .74 * c.k + .10 + max(0., c.frame_z - 1.03)                                              # how far a leg's rod comes out
    if heights.own in heights.names:                                    # (its own truck stands between them)
        heights = heights.copy()
        heights.z[heights.who == heights.names.index(heights.own)] = -c.frame_z
    for side, x, word in ((-1, c.front, "right"), (1, 0.0, "left")):
        y0, y1 = side * (c.y_in + .1) - c.y_mid, side * c.y_out - c.y_mid
        ys = np.arange(min(y0, y1), max(y0, y1) + .2, .1)
        X, Y = np.meshgrid(x + np.array([-.12, 0, .12]), ys)
        H = heights.at(X, Y)
        if H.max() > c.zc - .22 * c.k:
            q = int(np.argmax(H))
            raise No(f"No room for the support leg on the {word}: {said(heights.name(X.ravel()[q], Y.ravel()[q]))} stands in its way")
        by = _leg_swing(c, heights, side, x)
        if by:
            raise No(f"No room for the support leg on the {word}: {said(by)} stands where it swings down")
        X, Y = np.meshgrid(x + np.array([-.1, 0, .1]), y1 + np.array([-.1, 0, .1]))
        g = float(heights.at(X, Y).max())
        down = c.zc - g - .045 - c.foot
        if not np.isfinite(g) or down > long:
            raise No(f"No ground under the support leg on the {word}: put the truck where both legs can stand")
        out.append(max(0.0, down))
    return np.array(out)


def _along_joints(points, rate, way, fps) -> np.ndarray:
    """Through the joints' values one after another, a soft bend at each."""
    P = np.asarray(points, float)
    t = [0.0]
    for p, q in zip(P[:-1], P[1:]):
        t.append(t[-1] + max(.05, float(np.max(np.abs(q - p) / rate))) / max(way.speed, .05))
    soft = 1.3 / max(way.speed, .2)
    n = int(math.ceil((t[-1] + soft) * fps)) + 1
    T = np.arange(n) / fps - soft / 2
    fine = np.linspace(-soft / 2, soft / 2, 25)
    w = np.cos(fine / soft * math.pi) ** 2
    w /= w.sum()
    out = np.stack([sum(wi * np.interp(T + d, t, P[:, k]) for wi, d in zip(w, fine)) for k in range(P.shape[1])], 1)
    out[0], out[-1] = P[0], P[-1]
    return out


def unfold(c: M.Crane, room: Room, way: Way, fps: float, legs: M.State) -> M.State:
    """The booms from the road to ready: the main one up with the outer one tucked under it, then the outer one out."""
    st = ready_row(c)
    s0, a0, b0 = float(st.slew[0]), *c.fold
    aR, bR = min(READY[0], steepest(c)), READY[1]
    first = None
    mid = middle_of(c)
    turnings = [s0] + ([mid + math.radians(d) for d in (45, 0, -45, -90)] if c.behind_cab else [mid + math.radians(d) for d in (-135, -45, 90, 180)])
    rate = np.array([SPEED["slew"], math.radians(15), math.radians(25), .4])
    for s1 in turnings:
        points = [(s0, a0, b0, 0.0), (s0, math.radians(50), math.radians(50) + (b0 - a0), 0.0)]
        if abs(s1 - s0) > .01:
            points += [(s0, aR, aR + (b0 - a0) + math.radians(12), 0.0), (s1, aR, aR + (b0 - a0) + math.radians(12), 0.0)]
        points += [(s1, aR, bR, 0.0), (s1, aR, bR, OUT)]                # (the hook hangs before the boom slides out under it)
        J = _along_joints(points, rate, way, fps)
        lane = np.abs(J[:, 0] - s0) < 1e-3                              # not turned yet
        ok = np.where(lane, *(clear(c, room, J[:, 0], J[:, 1], J[:, 2], c.shortest + J[:, 3], over=h) for h in (room.lane, room.bare)))
        # what hangs at the boom's end
        hangs = J[:, 2] > M.FLOP[0]
        p2 = M.N_along(c.p1, J[:, 1], c.S.main)
        u, z = M.N_along(p2, J[:, 2], c.shortest + J[:, 3])
        x, y = u * np.cos(J[:, 0]) + c.off * np.sin(J[:, 0]), u * np.sin(J[:, 0]) - c.off * np.cos(J[:, 0])
        ok &= ~hangs | (z - c.deep - .05 >= np.where(lane, room.lane.at(x, y), room.bare.at(x, y)))
        moved = J[:, 1] > a0 + math.radians(14)                         # (it starts lying on the truck)
        if (ok | ~moved).all():
            n = len(J)
            same = lambda v: np.repeat(np.asarray(v), n, 0)             # noqa: E731
            return M.State(J[:, 0], J[:, 1], J[:, 2], J[:, 3], same(legs.legs), same(legs.down), same(legs.feet), J[:, 0].copy(), np.zeros((n, 3)))
        k = int(np.argmax(moved & ~ok))
        first = first or No(f"No room to unfold: {said(_who(c, room, J[k]))} stands where the boom comes out")
    raise first


def _who(c, room, j) -> str:
    """Whose edge a boom that unfolds hits."""
    best = (0.0, "")
    p2 = M.N_along(c.p1, j[1], c.S.main)
    for o, d, ang, w in ((c.p1, c.S.main, j[1], 0.0), (p2, c.shortest, j[2], c.off)):
        for q in np.linspace(.3, 1, 8):
            u, z = M.N_along(o, ang, d * q)
            x, y = u * math.cos(j[0]) + w * math.sin(j[0]), u * math.sin(j[0]) - w * math.cos(j[0])
            deep = float(room.bare.at(x, y)) - z + c.half + BOOM
            if deep > best[0]:
                best = deep, _name(room.h, x, y, c.wide + BOOM + .1)
    return best[1]


def _name(H: Heights, x, y, r) -> str:
    d = np.arange(-r, r + 1e-6, H.cell)
    X, Y = np.meshgrid(x + d, y + d)
    return H.highest_name(X.ravel(), Y.ravel())


def _legs(c, feet, way, fps) -> M.State:
    """Out, down, onto the ground."""
    k = max(way.speed, .05)
    t = np.array([0, (c.y_out - c.y_in) / .7 + .5, 0, 0], float) / k
    t[2] = t[1] + 1.8 / k
    t[3] = t[2] + (max(feet.max(), .05) / .4 + .4) / k
    T = np.arange(int(math.ceil(t[3] * fps)) + 1) / fps
    part = lambda a, b: ease((T - a) / (b - a))                         # noqa: E731
    st = still(ready_row(c), len(T) / fps, fps)
    st.legs, st.down, st.feet = part(0, t[1]), part(t[1], t[2]), part(t[2], t[3])[:, None] * feet[None]
    return st


def is_folded(c, row) -> bool:
    return float(row.legs[0]) < .5


def setup(c: M.Crane, heights: Heights, way: Way = Way(), fps: float = 25.0) -> Motion:
    feet = _feet(c, None, heights)
    legs = _legs(c, feet, way, fps)
    room = Room(c, heights)
    from . import loader_crane_hoist
    up = (loader_crane_hoist.unfold if c.winch else unfold)(c, room, way, fps, legs.row(-1))
    return Motion(M.State.joined([legs, still(legs.row(-1), .3, fps), up]), marks={"legs": len(legs), "ready": len(legs) + len(up)})


def fold(c: M.Crane, heights: Heights, start: M.State, way: Way = Way(), fps: float = 25.0) -> Motion:
    """Back to how it drives: the hook to where the booms unfolded, and everything the other way round."""
    if is_folded(c, start):
        return Motion(start.row(-1))
    room = Room(c, heights)
    if c.winch:
        from . import loader_crane_hoist
        return loader_crane_hoist.fold(c, room, start.row(-1), way, fps)
    back = unfold(c, room, way, fps, start.row(-1))
    p = seat_of(c, back.row(-1))
    first, _r = go(c, room, start.row(-1), (p[1] * math.cos(p[0]), p[1] * math.sin(p[0]), p[2], back.yaw[-1]), empty(c), way, fps, "the empty hook")
    # the last bit of the main boom's angle: the same place of the hook, folded from there
    f, l = first.row(-1), back.row(-1)
    far = max(abs(wrap(float(l.slew[0] - f.slew[0]))) / SPEED["slew"], *(abs(float(getattr(l, k)[0] - getattr(f, k)[0])) / SPEED[k] for k in ("a", "b", "ext")))
    blend = _blend(f, l, max(1.2, 1.9 * far) / max(way.speed, .2), fps)
    legs = _legs(c, start.feet[-1], way, fps)
    turn = lambda s: M.State(*(getattr(s, k)[::-1].copy() for k in M.FIELDS))                                                       # noqa: E731
    st = M.State.joined([first, blend, turn(back), turn(legs)])
    return Motion(st, marks={"legs": len(first) + len(blend) + len(back)})


def _blend(a: M.State, b: M.State, seconds, fps) -> M.State:
    n = max(2, int(seconds * fps))
    w = ease(np.arange(1, n + 1) / n)
    mix = lambda x, y: x + (y - x) * (w if x.ndim == 1 else w[:, None])                                                              # noqa: E731
    return M.State(*(mix(getattr(a, k), getattr(b, k)) for k in M.FIELDS))


# ------------------------------------------------------------------------------------------------ one thing
def empty(c) -> Load:
    return Load(.16 * c.k + .06, .16 * c.k + .06, c.deep - c.seat + .02, 0.0)


def lift(c: M.Crane, heights: Heights, start: M.State, thing: Thing, to: Place, way: Way = Way(), fps: float = 25.0) -> Motion:
    """Takes the thing to its place. ``heights`` = everything but the thing itself and what moves of the crane."""
    if math.dist((thing.x, thing.y, thing.z), (to.x, to.y, to.z)) < .01 and abs(wrap(to.yaw - thing.yaw)) < .01:
        raise No(f"Already there: '{thing.name}' stands at this place – click another one")
    parts, marks, notes = [], {}, []
    row = start.row(-1)
    _weight(c, thing, to, notes)
    if is_folded(c, row):
        with_it = heights.copy()                                        # (it still stands there while the legs come out)
        with_it.box(thing.x, thing.y, thing.hx, thing.hy, thing.yaw, thing.top, thing.name)
        got = setup(c, with_it, way, fps)
        parts.append(got.st)
        marks["ready"] = len(got)
        row = got.last
    room = Room(c, heights)
    _free_above(room, thing, to)
    return _by_slings(c, room, heights, row, thing, to, way, fps, parts, marks, notes)


def _weight(c, t: Thing, to: Place, notes) -> None:
    far = max(math.hypot(t.x, t.y), math.hypot(to.x, to.y))
    can = float(c.capacity(far))
    most = c.reach
    if far <= most + 1 and t.kg > can:
        guess = " (a guess from its size: type its weight in the step)" if t.guessed else ""
        kg, most = (_t(t.kg), _t(can)) if _t(t.kg) != _t(can) else (f"{math.ceil(t.kg / 10) * 10:,} kg", f"{math.floor(can / 10) * 10:,} kg")
        raise No(f"Too heavy: '{t.name}' weighs about {kg}{guess}; at {far:.1f} m a crane of {c.tonne_m:g} tm lifts about {most} – {CLASS_WORDS}")
    notes.append(f"About {_t(t.kg)} at {far:.1f} m; a crane of {c.tonne_m:g} tm lifts about {_t(can)} there: {CLASS_WORDS}")


def _t(kg: float) -> str:
    return f"{kg / 1000:.1f} t" if kg >= 950 else f"{max(10, round(kg / 10) * 10):.0f} kg"


def _free_above(room: Room, t: Thing, to: Place) -> None:
    """Nothing over the thing, nothing over (or in) its place."""
    box = Load(max(t.hx - .10, .02), max(t.hy - .10, .02), 0, 0)        # (it does stand there, so close to its neighbours as it is)
    here = np.array([[t.x, t.y]]), np.array([t.yaw])
    if room.need(*here, box, False)[0] > t.z + .06:
        raise No(f"Something stands over or in '{t.name}': {said(room.highest(*here, box, False))} – a crane lifts straight up")
    box = Load(t.hx, t.hy, 0, 0)
    there = np.array([[to.x, to.y]]), np.array([to.yaw])
    if room.need(*there, box, False)[0] > to.z + .06:
        raise No(f"No free place there: {said(room.highest(*there, box, False))} is in the way of '{t.name}', which comes down from above")
    c, h = room.c, room.h.copy()
    h.box(to.x, to.y, t.hx, t.hy, to.yaw, to.z + t.high, t.name)
    for side, x, word in ((-1, c.front, "right"), (1, 0.0, "left")):
        if _leg_swing(c, h, side, x) == t.name:
            raise No(f"No free place there: '{t.name}' would stand where the support leg on the {word} folds up again")
    if h.own in h.names:                                                # its own truck: a hand's breadth beside it, its sides are not as straight as the heights say
        h = room.h.copy()
        h.z[h.who != h.names.index(h.own)] = -np.inf
        P = Load(t.hx + .08, t.hy + .08, 0, 0).points(step=.08)
        cs, sn = math.cos(to.yaw), math.sin(to.yaw)
        if h.at(to.x + P[:, 0] * cs - P[:, 1] * sn, to.y + P[:, 0] * sn + P[:, 1] * cs).max() > to.z + .10:
            raise No(f"No free place there: '{t.name}' would touch the truck itself on its way down – a little farther from it")


def _nearest(yaw: float, now: float, step: float) -> float:
    """The same direction (as good every ``step``) with the shortest turn from ``now``."""
    return now + (yaw - now + step / 2) % step - step / 2


def _by_slings(c, room, heights, row, t: Thing, to: Place, way, fps, parts, marks, notes) -> Motion:
    rig = t.slings()
    hover = rig if t.stiff else min(HOVER, rig * .7)
    n0 = sum(map(len, parts))
    hook = _nearest(t.yaw, float(row.yaw[0]), 2 * math.pi if t.stiff else math.pi)
    ground = t.z
    # Reach high enough to tension the slings and clear the bed without
    # another arm stroke once the ring is in the hook.
    pickup = max(t.z + max(OVER, way.height), to.z + OVER) + t.high + rig
    st, _r = go(c, room, row, (t.x, t.y, t.top + hover, hook), empty(c), way, fps, "the empty hook", pickup=pickup)
    parts.append(st)
    row = st.row(-1)
    reach = [n0 + len(st)]                                              # frames: the hook has arrived
    parts.append(still(row, HANDS / max(way.speed, .3), fps))             # the ring goes on
    load = Load(t.hx + t.wide / 2, t.hy, rig + t.high, -rig, -t.wide / 2)
    st = _straight(c, room, row, t.top + rig, load, way, fps, t)
    parts.append(st)
    reach.append(sum(map(len, parts)))                                  # the slings are tight
    row = st.row(-1)
    parts.append(still(row, .5 / max(way.speed, .3), fps))
    turn = wrap(to.yaw - t.yaw)
    base = ground + way.height if way.height > 0 else -np.inf
    B = (to.x, to.y, to.z + t.high + rig, float(row.yaw[0]) + float(turn))
    try:
        st, far = go(c, room, row, B, load, way, fps, f"'{t.name}'", base, way.side)
    except No:
        if way.height <= 0:
            raise
        go(c, room, row, B, load, way, fps, f"'{t.name}'", -np.inf, way.side)      # (it says what is wrong without the height)
        raise No(f"Too high: this crane cannot take '{t.name}' there at least {way.height:g} m high – give it less height") from None
    a = sum(map(len, parts))
    parts.append(st)
    reach += [a, a + len(st)]                                           # it leaves, it stands
    row = st.row(-1)
    parts.append(still(row, .5 / max(way.speed, .3), fps))
    room2 = _with(c, heights, t, to)
    st = _straight(c, room2, row, to.z + t.high + hover, empty(c), way, fps, t)
    parts.append(st)
    reach.append(sum(map(len, parts)))                                  # the slings are slack
    row = st.row(-1)
    parts.append(still(row, 1.5 / max(way.speed, .3), fps))
    st = _straight(c, room2, row, seat_of(c, row)[2] + .9, empty(c), way, fps, t, soft=True)
    parts.append(st)
    marks |= dict(zip(("there", "tight", "leaves", "stands", "slack"), reach))
    all_ = M.State.joined(parts)
    n = len(all_)
    S = M.seats(c, all_)
    ring, held = np.zeros(n), np.zeros(n)
    f = np.arange(n)
    hands = HANDS / max(way.speed, .3) * fps
    there, slack = marks["there"], marks["slack"]
    up = _smooth((f - there - .15 * hands) / (.7 * hands))
    off = _smooth((f - slack - .1 * hands) / (.6 * hands))
    low = hover if t.stiff else 0.0                                     # an eye that stands up waits where it is
    ring = np.where(f < marks["tight"], np.maximum(up * hover, low), rig)
    lifted = (f >= there + .85 * hands) & (f <= slack)
    ring = np.where(lifted & (f < marks["tight"]), np.minimum(S[:, 2] - t.top, rig), ring)
    ring = np.where(f > marks["stands"], np.where(f <= slack, np.clip(S[:, 2] - to.z - t.high, 0, rig), np.maximum(hover * (1 - off), low)), ring)
    held = lifted.astype(float)
    return _done(c, all_, t, to, marks, notes, ring, held, rig, far, way, fps, S, room)


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _with(c, heights, t, to) -> Room:
    h = heights.copy()
    h.box(to.x, to.y, t.hx, t.hy, to.yaw, to.z + t.high, t.name)
    return Room(c, h)


def _straight(c, room, row, z, load, way, fps, t, soft=False) -> M.State:
    """Straight up or down to a height; ``soft``: only as far as it goes."""
    if c.winch:
        from . import loader_crane_hoist
        return loader_crane_hoist.vertical(c, row, z, way, fps, soft)
    A = seat_of(c, row)
    slow = replace(way, speed=way.speed * .75)
    for part in ((1.0, .6, .3, 0.0) if soft else (1.0,)):
        z1 = A[2] + (z - A[2]) * part
        if abs(z1 - A[2]) < .01:
            return still(row, .2, fps)
        n = max(3, int(abs(z1 - A[2]) / .04) + 1)
        line = Line(np.full(n, A[0]), np.full(n, A[1]), np.linspace(A[2], z1, n), np.full(n, A[3]))
        try:
            f = follow(c, room, line, load, float(row.a[0]), f"'{t.name}'")
        except No:
            if not soft:
                raise
            continue
        return rows(c, f, timed(f, slow, fps), row)
    return still(row, .2, fps)


# ................................................................................................ the swing, and where the thing is
def _room_to_swing(room, st, t: Thing, S, rig, on, fps) -> np.ndarray:
    """(n) how much of its swing the thing and the hook keep, so that it goes past what stands close by (0897b: 9 cm of swing went into a truck's side)."""
    i = np.flatnonzero(on)
    long = room.c.seat + rig + t.high
    yaw = t.yaw + st.yaw[i] - st.yaw[i[0]]
    free = np.zeros(len(i))
    for g in (.05, .1, .2, .35, .5):
        need = room.need(S[i, :2], yaw, Load(t.hx + g, t.hy + g, 0, 0), False)
        free = np.where((free >= g - .16) & (need <= S[i, 2] - rig - t.high + .02), g, free)
    share = np.ones(len(st))
    share[i] = np.minimum(1.0, np.maximum(free - .03, 0) / np.maximum(np.linalg.norm(st.lean[i], axis=1) * long, 1e-6))
    steep = np.maximum(room.c.up - st.b, 0)          # … and the hook past the boom's end
    share = np.minimum(share, steep / np.maximum(np.linalg.norm(st.lean, axis=1), 1e-6))
    return 1.0 - _early(1.0 - share, max(1, int(1.1 * fps)))


def _early(x, w: int) -> np.ndarray:
    """Every rise begins ``w`` frames early and every fall ends as late, both soft; never less than ``x``."""
    most = np.max(np.lib.stride_tricks.sliding_window_view(np.pad(x, w, mode="edge"), 2 * w + 1), axis=1)
    return np.convolve(np.pad(most, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid")


def _done(c, st: M.State, t: Thing, to: Place, marks, notes, ring, held, rig, far, way, fps, S, room) -> Motion:
    n = len(st)
    f = np.arange(n)
    tip = M.tips(c, st)
    on = (f >= marks["leaves"]) & (f <= marks["stands"])
    if not c.winch and way.swing in swing.STYLES:
        style = swing.STYLES[way.swing]
        long = np.where((f >= marks["tight"]) & (f <= marks["stands"]), c.seat + rig + t.high * .5, c.seat)
        w = max(1, int(fps * .8))
        long = np.convolve(np.r_[np.full(w, long[0]), long, np.full(w, long[-1])], np.ones(w) / w, "same")[w:-w]
        hold = np.zeros(n)
        touch = [i for i in (marks["leaves"], marks["stands"]) if i < n]
        hold = np.maximum(hold, swing.guided(S, touch))
        hands = (f >= marks["there"] - 1.2 * fps) & (f <= marks["tight"] + 2) | (f >= marks["stands"] - 2) & (f <= marks["slack"] + 2.2 * fps)
        hold = np.maximum(hold, np.convolve(np.r_[np.zeros(w), hands, np.zeros(w)], np.ones(w) / w, "same")[w:-w])
        lie = M.lying(st.b)
        hold = np.maximum(hold, np.clip(lie * 1.5, 0, 1))
        hold = _early(hold, max(1, int(.4 * fps)))                      # a hand that takes hold takes its time, however fast the crane
        u = swing.shown(swing.solve(tip, long, fps, style, np.clip(hold, 0, 1)), style)
        free = 1.0 - np.clip(hold, 0, 1) ** 4                           # by hand means still
        quiet = _still_ends(n, fps) * np.clip(long / 1.2, .35, 1.0)     # a bare hook on its short links would rattle
        st.lean = swing.turn(np.tile([0, 0, -1.0], (n, 1)), u, free * quiet)
        st.lean *= _room_to_swing(room, st, t, S, rig, on, fps)[:, None]
    # the thing: with the hook from when the slings are tight until it stands
    M4 = np.tile(np.eye(4), (n, 1, 1))
    i0, i1 = marks["leaves"], min(marks["stands"], n - 1)
    yaw = np.where(f < i0, 0.0, np.where(f > i1, st.yaw[i1] - st.yaw[i0], st.yaw - st.yaw[i0]))
    base = np.array([S[i0, 0], S[i0, 1], S[i0, 2]])
    R = M._turn(yaw)
    k = np.clip(f, i0, i1)
    # turned about the hook's plumb line and moved with it, leaning about the pin at the boom's end
    A, B, C, D = (np.tile(np.eye(4), (n, 1, 1)) for _ in range(4))
    A[:, :3, 3] = -base
    B[:, :3, 3] = S[k]
    C[:, :3, 3], D[:, :3, 3] = -tip[k], tip[k]
    L = np.tile(np.eye(4), (n, 1, 1))
    L[:, :3, :3] = np.where(on[:, None, None], M.rotations(st.lean), np.eye(3))
    M4 = D @ L @ C @ B @ R @ A
    M4[f < i0] = np.eye(4)
    return Motion(st, M4, ring, held, marks, notes, rig, far)


def _still_ends(n, fps):
    f = np.arange(n) / fps
    return _smooth(f / .8) * _smooth((n - 1) / fps / .8 - f / .8)


def place_after(t: Thing, to: Place) -> Thing:
    return replace(t, x=to.x, y=to.y, z=to.z, yaw=to.yaw)
