"""A vessel that sails along a line (task 0839a, study 0597): where she is, how she lies and how fast she goes at any
moment. No Blender. ``tasks/0839/TRACK-API.md`` is the note for those who use it.

    ship = Ship(length=85.0, turn_radius=149.0, top_speed=14 * KNOT)
    trip = sail([Point(0, 0, speed=5.0), Point(600, 100), Point(900, 500, stop=30.0), Point(850, 380, astern=...)], ship)
    tr = trip.track(times)          # Track: t, x, y, psi, u, v, r, ug, vg … one row per time asked for
    trip.notes                      # plain sentences: where she cannot follow, where she needs more room

Metres, seconds, radians, m/s; the sea's own coordinates (x, y), z up; heading ``psi`` = the direction the bow points,
from +x, anticlockwise.

**Her line.** The points' curve is ``core/drive_curve.Curve``. Her **pivot** runs on it: the point she turns about,
3/8 of her length from the bow, which does not slip sideways through the water. So in a turn her middle and her stern
swing out (at 3.5 lengths of turning circle she lies about 4° across her own way). ``x``, ``y`` of a track are her
**middle**; ``px``, ``py`` the pivot. Going astern the same point is kept (a real ship's moves aft).

**Never tighter than she can.** Where the curve asks for a tighter turn than ``turn_radius`` (and her thrusters,
``spin``) allow, she sails a line of her own: the corner rounded off, or run wide and come back to, whichever stays
closer; every turn of it within what she can do. ``Trip.tight`` says where and how far she is off.

**Speed** is over the ground. Between two points with a speed it changes at a steady rate (v² straight over the way, as
DRIVE-API settles); points without one are passed through. She stands still at a ``stop`` for so many seconds. Starting,
slowing for a stop and every other change keep to ``accel`` / ``decel``, so she begins to slow down in time.

**Astern:** a point with ``astern=True`` begins a stretch sailed stern first, to the next point without it. She comes to
a standstill at both ends of it and keeps her heading there.

**A current** (m/s, the way it flows) carries her along: she steers into it so that she stays on her line, the pivot
still not slipping. The angle belongs to the speed she sails there and stays while she slows down or waits (her
thrusters do the rest), so she never swings round at a stop. ``u``, ``v`` are through the water (the wake), ``ug``, ``vg``
over the ground (the waves she meets).

**Before and after the line:** ``begins`` / ``ends`` "standing" (she lies there) or "sailing" (she comes from, goes on,
straight ahead at that speed; a bend the line ends with is taken off over one turning radius). A trip answers for any time, so a film may start in the middle of a turn.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import units_text as ut
from .drive_curve import Curve, PathError, clean

KNOT = 1852.0 / 3600.0
PIVOT = 0.375                    # of the length, from the bow
TURN_LENGTHS = 1.75              # turning radius in ship lengths when the kind says nothing (0839c gives each kind's)
STOP_LENGTHS = 4.0               # stopping way from 10 kn in ship lengths when the kind says nothing
MIN_SPEED = 0.05                 # m/s: slower than this is not sailing (DRIVE-API)
SWING = math.radians(1.0)        # rad/s: turning on the spot where nothing else is known
STEP = 1.0 / 80.0                # of the turning radius: how finely her line is worked out
MAX_ROWS = 150_000
LONGEST, FASTEST = 1000.0, 100.0   # m, m/s: more is a slip of the hand
SLOW = 0.25                      # below twice this share of her speed over the ground the water's part along her way
#                                  no longer turns her further into the current (she would swing round)
TIGHT_MARGIN = 0.995             # she sails at most this share of the tightest turn


def _num(v, what: str) -> float:
    """``v`` as a number, or a sentence: "``what`` is not a number."."""
    try:
        out = float(v)
    except (TypeError, ValueError, OverflowError):
        out = math.nan
    if not math.isfinite(out):
        raise PathError(f"{what} is not a number.")
    return out


def _pair(v, what: str) -> tuple[float, float]:
    try:
        x, y = v
    except (TypeError, ValueError):
        raise PathError(f"{what} is not a number.") from None
    return _num(x, what), _num(y, what)


@dataclass(frozen=True)
class Point:
    """A point of the line. ``speed`` (m/s over the ground) None: whatever its neighbours give. ``stop``: seconds she
    lies still here (0 = comes to a standstill and goes on), None: sails past. ``astern``: from here on stern first."""
    x: float
    y: float
    speed: float | None = None
    stop: float | None = None
    astern: bool = False


@dataclass(frozen=True)
class Ship:
    """What her kind can do. 0 = not known: a usual value for her length (``top_speed`` 0: no limit)."""
    length: float
    turn_radius: float = 0.0     # m: the steady turn at full helm
    top_speed: float = 0.0       # m/s through the water
    spin: float = 0.0            # rad/s on the spot, with thrusters (0 = none)
    accel: float = 0.0           # m/s²
    decel: float = 0.0           # m/s²
    pivot: float = PIVOT         # of the length, from the bow

    def __post_init__(self):
        put = object.__setattr__
        for k in ("length", "turn_radius", "top_speed", "spin", "accel", "decel", "pivot"):
            v = _num(getattr(self, k), f"The ship's {k.replace('_', ' ')}")
            if v < 0.0:
                raise PathError(f"The ship's {k.replace('_', ' ')} is below zero.")
            put(self, k, v)
        if self.length <= 0.0:
            raise PathError("The ship has no length.")
        if self.length > LONGEST:
            raise PathError(f"The ship is longer than {ut.m(LONGEST)}.")
        usual = (10.0 * KNOT) ** 2 / (2.0 * STOP_LENGTHS * self.length)
        put(self, "turn_radius", self.turn_radius or TURN_LENGTHS * self.length)
        put(self, "decel", self.decel or usual)
        put(self, "accel", self.accel or self.decel)
        put(self, "pivot", min(self.pivot, 1.0))

    @property
    def ahead(self) -> float:
        """The pivot's distance ahead of her middle (m)."""
        return (0.5 - self.pivot) * self.length

    def yaw_max(self, through):
        """The fastest she turns (rad/s) at a speed through the water: her helm, and her thrusters, which lose
        strength with speed (study 0597: down to a quarter)."""
        w = np.abs(through)
        cruise = 0.75 * self.top_speed if self.top_speed else 10.0 * KNOT
        return w / self.turn_radius + self.spin * np.maximum(0.25, 1.0 - w / cruise)


@dataclass
class Track:
    """One row per time. ``x``, ``y`` her middle, ``px``, ``py`` her pivot; ``psi`` heading (never jumps by a whole
    turn); ``u`` ahead / ``v`` to port through the water and ``ug`` / ``vg`` over the ground, at her middle; ``r`` turn
    rate; ``s`` metres sailed from the line's start; ``at`` the place in points of the line; ``off`` metres the pivot is
    beside the line."""
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    psi: np.ndarray
    u: np.ndarray
    v: np.ndarray
    r: np.ndarray
    ug: np.ndarray
    vg: np.ndarray
    px: np.ndarray
    py: np.ndarray
    s: np.ndarray
    at: np.ndarray
    off: np.ndarray

    def __len__(self):
        return len(self.t)

    def place(self, ahead: float, port: float = 0.0):
        """(x, y) of the point ``ahead`` / ``port`` metres from her middle (the stern: ``-length / 2``)."""
        c, s = np.cos(self.psi), np.sin(self.psi)
        return self.x + ahead * c - port * s, self.y + ahead * s + port * c

    def through_water(self, ahead: float):
        """(u, v) through the water of the point ``ahead`` metres before her middle."""
        return self.u, self.v + self.r * ahead


@dataclass(frozen=True)
class Tight:
    """A stretch of the line that asks for a tighter turn than she can sail."""
    at0: float                   # where it begins and ends, in points of the line
    at1: float
    radius: float                # m: the tightest turn asked there
    needs: float                 # m: the tightest she can sail there
    off: float                   # m: the farthest she is beside the line round there
    x: float                     # the tightest place
    y: float


def from_places(t, x, y, psi, current=(0.0, 0.0)) -> Track:
    """A track from places and headings alone (a recorded drive): the speeds are worked out from them. Doubled times
    are not allowed; one row stands still."""
    current = _pair(current, "The current")
    try:
        t, x, y, psi = (np.atleast_1d(np.asarray(a, float)).copy() for a in (t, x, y, psi))
    except (TypeError, ValueError):
        raise PathError("The track has a place that is not a number.") from None
    if not (len(t) == len(x) == len(y) == len(psi)) or not len(t):
        raise PathError("The track's times, places and headings do not belong together.")
    if not all(np.isfinite(a).all() for a in (t, x, y, psi)):
        raise PathError("The track has a place that is not a number.")
    if len(t) > 1 and not (np.diff(t) > 0).all():
        raise PathError("The track's times do not go on from row to row.")
    psi = np.unwrap(psi)
    if len(t) > 1:
        edge = 2 if len(t) > 2 else 1
        vx, vy, r = (np.gradient(a, t, edge_order=edge) for a in (x, y, psi))
    else:
        vx = vy = r = np.zeros(1)
    c, s = np.cos(psi), np.sin(psi)
    wx, wy = vx - current[0], vy - current[1]
    way = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    nan = np.full(len(t), math.nan)
    return Track(t, x, y, psi, wx * c + wy * s, wy * c - wx * s, r, vx * c + vy * s, vy * c - vx * s, x.copy(), y.copy(),
                 way, nan, np.zeros(len(t)))


# ---- steering into the current --------------------------------------------------------------------------------------

def _into_current(course, g, cur):
    """(crab angle, speed through the water): how far her way through the water points beside her course over the
    ground, at the speed ``g`` over the ground. Exact while the water's part along her course is at least 2 SLOW g."""
    c, s = np.cos(course), np.sin(course)
    along, left = cur[0] * c + cur[1] * s, cur[1] * c - cur[0] * s
    a = g - along
    f = SLOW * g
    held = np.where(a >= 2 * f, a, f + np.maximum(a, 0.0) ** 2 / np.maximum(4 * f, 1e-12))
    return np.arctan2(-left, held), np.hypot(a, left)


def _can_make(course, cur, top):
    """The fastest over the ground along ``course`` with ``top`` through the water (0 or less: she is carried off)."""
    c, s = np.cos(course), np.sin(course)
    along, left = cur[0] * c + cur[1] * s, cur[1] * c - cur[0] * s
    return along + np.sqrt(np.maximum(top * top - left * left, 0.0)) - np.where(np.abs(left) > top, np.inf, 0.0)


class _Leg:
    """One stretch in one direction: the asked curve, the speeds asked along it, what limits her there."""

    def __init__(self, curve: Curve, at0: int, ats, speeds, ship: Ship, cur, sense: int):
        self.curve, self.at0, self.ship, self.cur, self.sense = curve, at0, ship, cur, sense
        self.key_s = np.atleast_1d(curve.at_to_s(np.asarray(ats, float)))
        self.key_v2 = np.asarray(speeds, float) ** 2
        self.flows = math.hypot(*cur) > 0.0
        self.changes = max(ship.accel, ship.decel) if np.ptp(self.key_v2) > 0.0 else 0.0

    def asked(self, s):
        return np.sqrt(np.interp(s, self.key_s, self.key_v2))

    def speed(self, s, course):
        """The speed over the ground she sails at (before starting and stopping): as asked, within her top speed."""
        g = self.asked(s)
        if self.ship.top_speed:
            most = _can_make(course, self.cur, self.ship.top_speed) if self.flows else self.ship.top_speed
            g = np.minimum(g, most)
        return np.maximum(g, MIN_SPEED)

    def bend_max(self, s, course):
        """The largest curvature over the ground she can sail there."""
        g = self.speed(s, course)
        if not self.flows:
            return TIGHT_MARGIN * self.ship.yaw_max(g) / g
        d = 1e-4
        crab, w = _into_current(course, g, self.cur)
        turn = 1.0 + (_into_current(course + d, g, self.cur)[0] - _into_current(course - d, g, self.cur)[0]) / (2 * d)
        yaw = self.ship.yaw_max(np.maximum(w, 2 * SLOW * g)) / g     # (carried along: her thrusters hold her, ``_slips``)
        if self.changes:                     # a change of speed turns her in a current as well: keep room for it
            left = np.abs(self.cur[1] * np.cos(course) - self.cur[0] * np.sin(course))
            yaw = np.maximum(yaw - left * self.changes / (np.maximum(w, MIN_SPEED) ** 2 * g), 0.3 * yaw)
        return TIGHT_MARGIN * yaw / np.maximum(np.abs(turn), 1e-3)


    def bend_at(self, asked: float, course: float) -> float:
        """``bend_max`` for one place (``asked``: the speed asked there), in plain numbers: ten times as quick."""
        ship, (cx, cy) = self.ship, self.cur
        c, s = math.cos(course), math.sin(course)
        along, left = cx * c + cy * s, cy * c - cx * s
        g = asked
        if ship.top_speed:
            top = ship.top_speed
            g = min(g, along + math.sqrt(max(top * top - left * left, 0.0)) if abs(left) <= top else 0.0)
        g = max(g, MIN_SPEED)
        a, f = g - along, SLOW * g
        if a >= 2 * f:
            held, slope = a, left
        else:                                                # (d along / d course = left, d left / d course = -along)
            held, slope = f + max(a, 0.0) ** 2 / (4 * f), left * max(a, 0.0) / (2 * f)
        # crab = atan2(-left, held); held falls by ``slope`` per radian of course
        turn = 1.0 + (held * along - left * slope) / (held * held + left * left)
        w = math.hypot(a, left)
        helm = max(w, 2 * SLOW * g)
        cruise = 0.75 * ship.top_speed if ship.top_speed else 10.0 * KNOT
        yaw = (helm / ship.turn_radius + ship.spin * max(0.25, 1.0 - helm / cruise)) / g
        if self.changes:
            yaw = max(yaw - abs(left) * self.changes / (max(w, MIN_SPEED) ** 2 * g), 0.3 * yaw)
        return TIGHT_MARGIN * yaw / max(abs(turn), 1e-3)


# ---- the line she really sails ---------------------------------------------------------------------------------------

def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (10.0 + x * (6.0 * x - 15.0))


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _target(leg: _Leg, z0: float, z1: float, bad0: float, bad1: float, w: float, ds: float, R: float):
    """The line she aims at between ``z0`` and ``z1``: the asked curve, its corners rounded over ``w`` metres each way
    round the stretch ``bad0`` … ``bad1``. (s, place, direction, curvature) every ``ds``."""
    n = max(int(math.ceil((z1 - z0) / ds)), 2)
    s = np.linspace(z0, z1, n + 1)
    c = leg.curve
    p = c.point(s)
    if w <= 0.0:
        return s, p, c.heading(s), c.curvature(s)
    step = s[1] - s[0]
    m = max(int(round(w / step)), 1)
    wide = c.point(np.linspace(z0 - m * step, z1 + m * step, n + 1 + 2 * m))
    k = 0.5 + 0.5 * np.cos(math.pi * np.arange(-m, m + 1) / (m + 1))
    k /= k.sum()
    soft = np.column_stack([np.convolve(wide[:, j], k, mode="valid") for j in (0, 1)])
    ramp = 1.5 * R
    b = _smooth((s - (bad0 - w - ramp)) / ramp) * _smooth(((bad1 + w + ramp) - s) / ramp)
    b *= _smooth(s / ramp) * _smooth((c.length - s) / ramp)              # the line's own ends stay where they are
    q = p + b[:, None] * (soft - p)
    d1 = np.gradient(q, step, axis=0, edge_order=2)
    th = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0]))
    return s, q, th, np.gradient(th, step, edge_order=2)


def _follow(leg: _Leg, tgt, start, bad1: float, R: float, ds: float, to_end: bool):
    """Sail after a target line from ``start`` (x, y, course, curvature), never turning tighter than she can: line of
    sight on a point ahead, plus the target's own bend; her helm goes over in a quarter of the turning radius ``R``. The place
    on the target she steers for always moves on (at least a quarter of her own way), so a loop too small for her is left
    behind. Rows (s asked, x, y, course, curvature), whether she came back on it, and whether the target ended first."""
    s, q, th, ka = tgt
    ahead = 1.2 * R
    gain = 4.0 / ahead
    x, y, a, k = start
    i, last, pull, step = 0, len(s) - 1, 0.0, s[1] - s[0]
    fixed = None if leg.flows else leg.bend_max(s, th).tolist()
    asked = leg.asked(s).tolist()
    rows = []
    most = int(3 * (s[-1] - s[0]) / ds + 40 * R / ds)
    qx, qy = q[:, 0], q[:, 1]
    win = max(int(1.5 * R / step), 4)
    for _ in range(most):
        j1 = min(i + win, last) + 1
        dx, dy = qx[i:j1] - x, qy[i:j1] - y
        i += int(np.argmin(dx * dx + dy * dy))
        pull = max(pull, i * step)
        i = min(max(i, int(pull / step)), last)
        pull += 0.25 * ds
        t = float(th[i])
        ct, st = math.cos(t), math.sin(t)
        ex, ey = x - qx[i], y - qy[i]
        along, off = ex * ct + ey * st, ey * ct - ex * st
        turned = _wrap(a - t - ka[i] * along)
        bend = float(ka[i])
        turn = max(-1.0 / R, min(1.0 / R, bend)) if abs(bend) * R > 3.0 else bend
        want = turn * math.cos(turned) / max(1.0 - turn * off, 0.2) - gain * _wrap(turned + math.atan(off / ahead))
        lim = leg.bend_at(asked[i], a) if fixed is None else fixed[i]
        helm = 4.0 * lim * ds / R
        rows.append((float(s[i]) + along * (abs(along) < ds), x, y, a, k))
        goes = max(-lim, min(lim, max(k - helm, min(k + helm, want))))
        if i < last and s[i] > bad1 and abs(off) < 3e-4 * R and abs(turned) < 3e-4 and abs(k - bend) < 0.02 / R:
            return rows, True, False
        d = ds
        if i >= last - 1:
            left = (qx[last] - x) * math.cos(th[last]) + (qy[last] - y) * math.sin(th[last])
            if left <= 1e-6:
                return rows, to_end, True
            d = min(ds, max(left / max(math.cos(a - th[last]), 0.2), 1e-6))
        goes = k + (goes - k) * d / ds
        k1, k2 = 0.75 * k + 0.25 * goes, 0.25 * k + 0.75 * goes          # the bend grows evenly over the step
        for kk in (k1, k2):
            chord = d / 2 * (1.0 - (kk * d / 2) ** 2 / 24.0)
            x += chord * math.cos(a + kk * d / 4)
            y += chord * math.sin(a + kk * d / 4)
            a += kk * d / 2
        k = goes
    return rows, False, True


def _beside(curve: Curve, s, x, y, R: float):
    """How far each place (x, y) is from the curve near its ``s``."""
    dense = np.linspace(0.0, curve.length, max(int(curve.length / (R / 40)), 8) + 1)
    p = curve.point(dense)
    out = np.empty(len(s))
    for k in range(0, len(s), 256):
        a, b = np.searchsorted(dense, (np.min(s[k:k + 256]) - 3 * R, np.max(s[k:k + 256]) + 3 * R))
        q = p[max(a - 1, 0):b + 1]
        d = np.diff(q, axis=0)
        rel = np.stack([x[k:k + 256], y[k:k + 256]], 1)[:, None] - q[None, :-1]
        f = np.clip((rel * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0.0, 1.0)
        out[k:k + 256] = np.sqrt((((rel - f[..., None] * d) ** 2).sum(2)).min(1))
    return out


def _marks(curve: Curve, more=()):
    """The places (s) of the curve's own points, and ``more``: rows of a table, so that a point is met exactly; and the
    middles between them, so that she can sail from one stop to the next."""
    s = np.union1d(curve.at_to_s(np.arange(float(len(curve.points)))), more)
    return np.union1d(s, (s[1:] + s[:-1]) / 2)


def _sailed(leg: _Leg, R: float):
    """The rows (s asked, way sailed, x, y, course, curvature, off) of the leg's real line, and its tight stretches."""
    c = leg.curve
    ds = max(R * STEP, c.length / MAX_ROWS)
    n = max(int(math.ceil(c.length / ds)), 16)
    s = np.union1d(np.linspace(0.0, c.length, n + 1), _marks(c, leg.key_s))
    s = s[np.concatenate([[True], np.diff(s) > 1e-9])]
    s[-1] = c.length
    p, a, k = c.point(s), c.heading(s), c.curvature(s)
    lim = leg.bend_max(s, a)
    tab = c._s                                                   # the curve's own table: no bend between rows is missed
    ta, tk = c._tab_h, np.abs(c._tab_k)
    over = tk > leg.bend_max(tab, ta) * (1.0 + 1e-6)
    way = np.concatenate([[0.0], np.cumsum(np.diff(s))])
    if not over.any():
        return np.column_stack([s, way, p, a, k, np.zeros(len(s))]), []
    e = np.flatnonzero(np.diff(np.concatenate([[0], over.astype(int), [0]])))
    most = leg.bend_max(tab, ta)
    bad = [(float(tab[i]), float(tab[j - 1]), i, j, float(1.0 / most[i:j].min())) for i, j in zip(e[::2], e[1::2])]
    parts, tight = [], []
    done = 0.0                                                   # asked metres worked out so far
    lean = np.zeros(3)                                           # what is left of (x, y, course) where she came back
    lean_s = 0.0

    def plain(s0, s1):
        i, j = np.searchsorted(s, (s0, s1))
        ss = np.unique(np.concatenate([[s0], s[i:j][(s[i:j] > s0) & (s[i:j] < s1)], [s1]]))
        f = 1.0 - _smooth((ss - lean_s) / (4 * R))
        return np.column_stack([ss, c.point(ss) + f[:, None] * lean[None, :2], c.heading(ss) + f * lean[2],
                                c.curvature(ss)])

    b = 0
    while b < len(bad):
        first = b
        z0 = max(bad[b][0] - 3.5 * R, done)
        reach = 12.0
        while True:
            # the circle she can sail round there: in a current far wider than her own
            wide = min(max(q[4] for q in bad[first:b + 1]), 20 * R)
            z1 = min(bad[b][1] + reach * wide, c.length)
            while b + 1 < len(bad) and bad[b + 1][0] - 3.5 * R < z1 + 4 * R:
                b += 1
                wide = min(max(wide, bad[b][4]), 20 * R)
                z1 = min(bad[b][1] + reach * wide, c.length)
            z0 = max(min(z0, bad[first][0] - 3.5 * wide), done)
            to_end = z1 >= c.length
            start = plain(z0, z0)[0]
            most = float(leg.bend_max(z0, start[3]))             # (a leg may begin with a bend she cannot sail)
            start[4] = max(-most, min(most, start[4]))
            best = None
            for own in ((R,) if wide < 1.2 * R else (R, wide)):
                far = (z1 - z0) / own                            # a long wild line is sailed in bigger steps
                fine = max(ds, own * STEP * min(3.0, max(1.0, far / 120.0)))
                for w in ((0.0, 0.25, 0.5, 0.75, 1.0, 1.4, 2.0) if far < 200.0 else (0.0, 0.5, 1.4)):
                    tgt = _target(leg, z0, z1, bad[first][0], bad[b][1], w * own, fine, own)
                    rows, back, ended = _follow(leg, tgt, tuple(start[1:5]), bad[b][1] + (w + 1.5) * own, own, fine,
                                                to_end)
                    rows = np.array(rows)
                    off = _beside(c, rows[:, 0], rows[:, 1], rows[:, 2], own)
                    score = (not back, float(off.max()) + (off[-1] if ended else 0.0))
                    if best is None or score < best[0]:
                        best = (score, rows, off, ended)
            if not best[0][0] or to_end:
                break
            reach *= 1.6
        to_end = best[3] and to_end                              # (back on her line before its end: it goes on)
        rows, off = best[1], best[2]
        some = bad[first:b + 1]                              # each stretch owns the rows nearest to it
        mids = np.array([(p_[1] + q_[0]) / 2 for p_, q_ in zip(some[:-1], some[1:])])
        owner = np.searchsorted(mids, rows[:, 0])
        for own, (lo, hi, i, j, _need) in enumerate(some):
            mine = off[owner == own]
            m = i + int(np.argmax(tk[i:j]))
            q = c.point(tab[m])
            past = float(np.hypot(rows[:, 1] - q[0], rows[:, 2] - q[1]).min()) - fine        # she passes it this far off
            tight.append((lo, hi, float(1.0 / tk[m]), float(1.0 / leg.bend_max(tab[m], ta[m])),
                          max(float(mine.max()) if len(mine) else 0.0, past),
                          float(q[0]), float(q[1])))
        if z0 > done:
            r = plain(done, z0)
            parts.append(np.column_stack([r, np.zeros(len(r))])[:-1])
        if to_end:
            rows[-1, 0] = c.length
            parts.append(np.column_stack([rows, off]))
            done = c.length
        else:
            done = float(rows[-1, 0])
            here = c.point(done)
            turns = c.heading(done)
            lean = np.array([rows[-1, 1] - here[0], rows[-1, 2] - here[1], _wrap(rows[-1, 3] - turns)])
            lean_s = done
            parts.append(np.column_stack([rows, off])[:-1])
        b += 1
        if to_end:
            break
    if done < c.length:
        r = plain(done, c.length)
        parts.append(np.column_stack([r, np.zeros(len(r))]))
    out = np.vstack(parts)
    out[:, 3] = np.unwrap(out[:, 3])
    out[:, 0] = np.maximum.accumulate(out[:, 0])
    # the way sailed: chords, each a little longer by its own bend
    d = np.hypot(np.diff(out[:, 1]), np.diff(out[:, 2]))
    bend = np.abs(np.diff(out[:, 3])) / 2
    d = np.where(bend > 1e-6, d * bend / np.maximum(np.sin(np.minimum(bend, 1.5)), 1e-12), d)
    keep = np.concatenate([[True], d > 1e-9])
    keep[-1] = True
    way = np.concatenate([[0.0], np.cumsum(d)])
    return np.column_stack([out[:, 0], way, out[:, 1:]])[keep], tight


# ---- a trip ----------------------------------------------------------------------------------------------------------

@dataclass
class Trip:
    """A sailed line. ``seconds`` from the start of the line to its end, ``length`` metres sailed, ``t0`` when it
    begins; ``notes`` plain sentences; ``tight`` where she leaves the line. ``track(times)`` for any times."""
    ship: Ship
    current: tuple
    t0: float
    notes: list = field(default_factory=list)
    tight: list = field(default_factory=list)
    curves: list = field(default_factory=list)                # the asked curve(s), one per direction
    _n: dict = field(default_factory=dict)                    # her line's rows

    @property
    def seconds(self) -> float:
        return float(self._n["dep"][-1] - self.t0)

    @property
    def length(self) -> float:
        return float(self._n["q"][-1])

    def time_at(self, at: float) -> tuple[float, float]:
        """(when she comes to, when she leaves) the place ``at`` of the line (0 = the first point)."""
        at, a = _num(at, "The place on the line"), self._n["at"]
        first, last = self._n["places"]                               # a doubled point is where the first of them is
        for lo, hi in zip(first, last):
            if lo < at <= hi:
                at = lo
        i = int(np.clip(np.searchsorted(a, float(at) - 1e-9), 0, len(a) - 1))
        j = int(np.clip(np.searchsorted(a, float(at) + 1e-9, side="right") - 1, 0, len(a) - 1))
        if j >= i:
            return float(self._n["arr"][i]), float(self._n["dep"][j])
        from_ = float(last[np.flatnonzero(first == a[j])[0]]) if a[j] in first else a[j]
        f = min(max((at - from_) / (a[i] - from_), 0.0), 1.0)
        t = float(self._n["dep"][j] + f * (self._n["arr"][i] - self._n["dep"][j]))
        return t, t

    def line(self, middle: bool = False) -> np.ndarray:
        """(n, 2): the line her pivot (or her middle) sails, to draw."""
        n = self._n
        p = np.column_stack([n["x"], n["y"]])
        if middle:
            p = p - self.ship.ahead * np.column_stack([np.cos(n["psi"]), np.sin(n["psi"])])
        return p

    def track(self, times) -> Track:
        """Where she is at every one of ``times`` (s; any times, one or many, also before and after the line)."""
        try:
            t = np.atleast_1d(np.asarray(times, float)).ravel()
        except (TypeError, ValueError):
            t = np.array([math.nan])
        if not np.isfinite(t).all():
            raise PathError("A time of the film is not a number.")
        n, m = self._n, len(self._n["q"])
        arr, dep = n["arr"], n["dep"]
        i = np.searchsorted(dep, t, side="right") - 1                     # the last row she has left
        i0, i1 = np.clip(i, 0, m - 1), np.clip(i + 1, 0, m - 1)
        moving = (i >= 0) & (i < m - 1) & (t < arr[i1])
        dq = np.where(moving, n["q"][i1] - n["q"][i0], 1.0)
        v0, v1 = n["v"][i0], n["v"][i1]
        acc = np.where(moving, (v1 * v1 - v0 * v0) / (2 * dq), 0.0)
        tau = np.where(moving, t - dep[i0], 0.0)
        way = np.clip(v0 * tau + 0.5 * acc * tau * tau, 0.0, dq)
        f = np.where(moving, way / dq, 0.0)
        speed = np.where(moving, np.maximum(v0 + acc * tau, 0.0), 0.0)
        a = np.where(moving, i0, i1)                                      # standing: at the row she came to last
        b = np.where(moving, i1, i1)

        def cubic(y, dy):
            h0, h1 = y[a], y[b]
            m0, m1 = dy[a] * dq, dy[b] * dq
            val = h0 + f * (m0 + f * (3 * (h1 - h0) - 2 * m0 - m1 + f * (2 * (h0 - h1) + m0 + m1)))
            der = (m0 + f * (2 * (3 * (h1 - h0) - 2 * m0 - m1) + f * 3 * (2 * (h0 - h1) + m0 + m1))) / dq
            return np.where(moving, val, h0), np.where(moving, der, 0.0)

        x, _ = cubic(n["x"], np.cos(n["course"]))
        y, _ = cubic(n["y"], np.sin(n["course"]))
        course, _ = cubic(n["course"], n["bend"])
        psi, dpsi = cubic(n["psi"], n["dpsi"])
        r = dpsi * speed
        # a swing at a standstill (only where a current gives her another heading going the other way)
        nxt = np.clip(b + 1, 0, m - 1)
        swing = (~moving) & (i >= 0) & (i < m - 1) & (n["leg"][nxt] != n["leg"][b]) & (dep[b] > arr[b])
        if swing.any():
            T = np.where(swing, dep[b] - arr[b], 1.0)
            g = np.clip((t - arr[b]) / T, 0.0, 1.0)
            d = np.where(swing, n["psi"][nxt] - n["psi"][b], 0.0)
            psi = psi + d * g * g * (3 - 2 * g)
            r = r + d * 6 * g * (1 - g) / T
        s, at, off = (np.where(moving, n[k][a] + f * (n[k][b] - n[k][a]), n[k][a]) for k in ("q", "at", "off"))
        # before and after the line: on at that speed, the bend it ends with taken off over one turning radius
        for out, row, edge, sails in ((i < 0, 0, float(dep[0]), n["comes"]), (t >= dep[-1], m - 1, float(dep[-1]), n["goes"])):
            if out.any():
                v = float(n["v"][row]) if sails else 0.0
                gone = (t[out] - edge) * v
                x[out], y[out], course[out], psi[out], turns = self._beyond(row, gone, v)
                r[out], speed[out] = turns * v, v
                s[out], at[out], off[out] = n["q"][row] + gone, n["at"][row], n["off"][row]
        vx, vy = speed * np.cos(course), speed * np.sin(course)
        c, sn = np.cos(psi), np.sin(psi)
        ahead = self.ship.ahead
        ug, vg = vx * c + vy * sn, vy * c - vx * sn - r * ahead
        fx, fy = self.current
        return Track(t, x - ahead * c, y - ahead * sn, psi, ug - (fx * c + fy * sn), vg - (fy * c - fx * sn), r, ug, vg,
                     x, y, s, at, off)

    def _beyond(self, row: int, gone, v: float):
        """(x, y, course, heading, heading per metre) ``gone`` metres past an end of the line (negative: before it)."""
        n = self._n
        c0, k0, R = float(n["course"][row]), float(n["bend"][row]), self.ship.turn_radius
        sign = -1.0 if row == 0 else 1.0
        q = np.linspace(0.0, R, 129) if k0 and v else np.zeros(1)     # metres from the end
        f = q / R
        c = c0 + sign * k0 * R * (f - f * f + f ** 3 / 3)
        k = k0 * (1.0 - f) ** 2
        mid = c0 + sign * k0 * R * ((f[1:] + f[:-1]) / 2 - ((f[1:] + f[:-1]) / 2) ** 2 + ((f[1:] + f[:-1]) / 2) ** 3 / 3)
        px, py = (np.concatenate([[0.0], np.cumsum(np.diff(q) / 6 * (h(c[:-1]) + 4 * h(mid) + h(c[1:])))])
                  for h in (np.cos, np.sin))                          # (Simpson: exact to a hair over 129 rows)
        d = np.abs(gone)
        inside = np.minimum(d, q[-1])
        i = np.clip(np.searchsorted(q, inside, side="right") - 1, 0, max(len(q) - 2, 0))
        e = min(1, len(q) - 1)
        h = q[i + e] - q[i]
        w = np.where(h > 0, (inside - q[i]) / np.where(h > 0, h, 1.0), 0.0)

        def along(y, dy):                                     # a cubic from row to row, straight on past the last
            m0, m1, rise = dy[i] * h, dy[i + e] * h, y[i + e] - y[i]
            return y[i] + w * (m0 + w * (3 * rise - 2 * m0 - m1 + w * (m0 + m1 - 2 * rise))) + (d - inside) * dy[-1]
        course = np.interp(inside, q, c)
        X = n["x"][row] + sign * along(px, np.cos(c))
        Y = n["y"][row] + sign * along(py, np.sin(c))
        psi0, turn = float(n["psi"][row]), k
        psi = c - c0 + psi0
        if any(self.current) and len(q) > 1:
            crab = _into_current(c, v, self.current)[0]
            psi = psi + crab - crab[0]
            turn = k + sign * np.gradient(crab, q, edge_order=2)
        return X, Y, course, np.interp(inside, q, psi), np.where(d < q[-1], np.interp(inside, q, turn), 0.0)

    def before(self, first: float, seconds: float, step: float = 0.2) -> Track | None:
        """Her way in the ``seconds`` before a film's first frame (for ``vessel_motion.ride``)."""
        k = int(math.ceil(max(min(_num(seconds, "The time before the film"), 86400.0), 0.0) / step))
        return self.track(float(first) - step * np.arange(k, 0, -1)) if k else None


def _between(a: float, b: float) -> str:
    i, j = int(math.floor(a + 1e-6)), int(math.ceil(b - 1e-6))
    n = round((a + b) / 2)
    if abs(a - n) < 0.35 and abs(b - n) < 0.35:
        return f"At point {n + 1}"
    return f"Between points {i + 1} and {max(j, i + 1) + 1}"


def _kn(v: float) -> str:
    return ut.like(v, "sea_speed")


def _no_faster(v2, up, down):
    """v² along the way, lowered so that it never grows faster than ``up`` nor falls faster than ``down`` (2 a x way)."""
    v2 = up + np.minimum.accumulate(v2 - up)
    return -down + np.minimum.accumulate((v2 + down)[::-1])[::-1]


def _evened(q, y, h: float):
    """``y`` over the way ``q`` averaged over ``h`` metres each way, twice (less near the ends; a straight line stays
    as it is). Beside the line the nearest place on it goes on in small jerks; her heading in a current must not."""
    for _ in range(2):
        area = np.concatenate([[0.0], np.cumsum(np.diff(q) * (y[1:] + y[:-1]) / 2)])
        w = np.minimum(h, np.minimum(q, q[-1] - q))

        def upto(x):                                      # the area up to x: exact for straight pieces
            i = np.clip(np.searchsorted(q, x, side="right") - 1, 0, len(q) - 2)
            f = x - q[i]
            return area[i] + f * (y[i] + f * (y[i + 1] - y[i]) / (2 * (q[i + 1] - q[i])))
        y = np.where(w > 1e-9, (upto(q + w) - upto(q - w)) / np.maximum(2 * w, 1e-9), y)
    return y


def _speeds(points, cruise):
    given = [(i, _num(p.speed, f"The speed at point {i + 1}")) for i, p in enumerate(points) if p.speed is not None]
    for i, v in given:
        if not MIN_SPEED <= v <= FASTEST:
            raise PathError(f"The speed at point {i + 1} is not a sailing speed – type a speed, or a stop for standing "
                            f"still.")
    if not given:
        if cruise is None or not MIN_SPEED <= _num(cruise, "Her speed") <= FASTEST:
            raise PathError("The line has no speed: type how fast she sails at one of its points.")
        given = [(0, cruise)]
    return [i for i, _v in given], [float(v) for _i, v in given]


def sail(points, ship: Ship, current=(0.0, 0.0), begins: str = "standing", ends: str = "standing", t0: float = 0.0,
         cruise: float | None = None, start_dir=None, end_dir=None) -> Trip:
    """The trip along ``points`` (``Point``s, or (x, y) pairs with ``cruise`` as the speed). A stop at the first / last
    point makes that end "standing". ``current``: (x, y) m/s, the way it flows (``core.sea.current_vector``). Refuses
    in words (``PathError``) what cannot be sailed; what she does differently is in ``Trip.notes``."""
    if not isinstance(ship, Ship):
        raise PathError("There is no ship to sail.")
    try:
        pts = [p if isinstance(p, Point) else Point(*tuple(p)[:2]) for p in points]
    except TypeError:
        raise PathError("The line has a point that is not a place.") from None
    P, index = clean([(p.x, p.y) for p in pts])
    cur, t0 = _pair(current, "The current"), _num(t0, "The start time")
    for k in (begins, ends):
        if k not in ("standing", "sailing"):
            raise ValueError(f"A trip begins and ends standing or sailing, not {k!r}.")
    for i, p in enumerate(pts):
        if p.stop is not None and _num(p.stop, f"The stop at point {i + 1}") < 0.0:
            raise PathError(f"The stop at point {i + 1} is not a number of seconds.")
    key_i, key_v = _speeds(pts, cruise)
    # a point given twice counts once: the first row of each place, its stop and direction from any of its doubles
    of = [np.flatnonzero(index == j) for j in range(len(P))]
    stop = [max((float(pts[i].stop) for i in k if pts[i].stop is not None), default=None) for k in of]
    back = [bool(pts[k[-1]].astern) for k in of]
    if stop[0] is not None:
        begins = "standing"
    if stop[-1] is not None:
        ends = "standing"
    trip = Trip(ship, cur, float(t0))
    R = ship.turn_radius
    cuts = [0] + [j for j in range(1, len(P) - 1) if back[j] != back[j - 1]] + [len(P) - 1]
    # speeds: v² straight over the way between the points that have one, on the asked line as a whole
    missed = []
    slow = {}                                                     # point -> (the speed she gets to there, why no more)
    rows, legs = [], []
    place, heading = None, None
    n_at = np.array([float(k[0]) for k in of])
    n_leave = np.array([float(k[-1]) for k in of])
    chord = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    v2_at = np.interp(chord, [chord[index[i]] for i in key_i], [v * v for v in key_v]) if len(key_i) > 1 \
        else np.full(len(P), key_v[0] ** 2)
    has = np.zeros(len(P), bool)
    has[[index[i] for i in key_i]] = True
    for k, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
        sense = -1 if back[a] else 1
        Q = P[a:b + 1].copy()
        first_dir = start_dir if k == 0 else None
        g0 = math.sqrt(v2_at[a])
        if k:
            Q[0] = place                                          # from where she really came to a standstill
            if math.hypot(*(Q[1] - Q[0])) <= 1e-3:
                raise PathError(f"She ends up on point {int(n_at[a + 1]) + 1} already: move it further off.")
            want = heading + (math.pi if sense < 0 else 0.0)      # the course that keeps the heading she lies at
            c = want
            for _ in range(200):
                c = c + 0.5 * _wrap(want - c - float(_into_current(c, g0, cur)[0]))
            first_dir = (math.cos(c), math.sin(c))
        curve = Curve(Q, first_dir, end_dir if b == len(P) - 1 else None)
        # the keys of this leg: its two ends and every point with a speed
        inner = [j for j in range(a, b + 1) if j in (a, b) or has[j] or stop[j] is not None]
        ss = curve.at_to_s(np.array([j - a for j in inner], float))
        knots = [chord[j] for j in inner]
        v2 = np.interp(knots, chord, v2_at)
        leg = _Leg(curve, a, [j - a for j in inner], np.sqrt(v2), ship, cur, sense)
        if ship.top_speed and leg.flows:
            tab = np.linspace(0.0, curve.length, 400)
            most = _can_make(curve.heading(tab), cur, ship.top_speed)
            if most.min() < MIN_SPEED:
                at = float(np.interp(curve.s_to_at(tab[int(np.argmin(most))]) + a, np.arange(len(P)), n_at))
                raise PathError(f"{_between(at, at)} the current is stronger than she sails: she cannot stay on the "
                                f"line.")
        body, tight = _sailed(leg, R)
        s, way, x, y, course, bend, off = body.T
        up, down = 2 * ship.accel * way, 2 * ship.decel * way
        even = _evened(way, s, R / 3) if leg.flows and tight else s
        g = np.sqrt(np.maximum(_no_faster(leg.speed(even, course) ** 2, up, down), MIN_SPEED ** 2))
        crab, _w = _into_current(course, g, cur) if leg.flows else (np.zeros(len(s)), g)
        psi = course + crab + (math.pi if sense < 0 else 0.0)
        dpsi = bend + (np.gradient(crab, way, edge_order=1) if leg.flows else 0.0)
        if heading is not None:
            psi = psi + 2 * math.pi * round((heading - psi[0]) / (2 * math.pi))
        # v² with standstills, then no faster up or down than she can
        v2 = g * g
        halt = np.zeros(len(s))
        ks = {j: int(np.argmin(np.abs(s - q))) for j, q in zip(inner, ss)}
        ks[a], ks[b] = 0, len(s) - 1
        if k or begins == "standing":
            v2[0] = 0.0
        end = len(s) - 1
        if b < len(P) - 1 or ends == "standing":
            v2[end] = 0.0
        for j, i in sorted(ks.items()):
            if stop[j] is not None and j not in (a, b):
                near = [q for q in np.flatnonzero(v2 == 0.0) if abs(q - i) < 2]
                i = near[0] if near else i                            # two standstills in one place are one
                v2[i], halt[i] = 0.0, halt[i] + stop[j]
        asked2 = v2.copy()
        v2 = _no_faster(v2, up, down)
        v2 = np.maximum(np.where(asked2 == 0.0, 0.0, v2), 0.0)
        at_leg = curve.s_to_at(s)
        lo = np.floor(at_leg + 1e-9)
        base = np.clip(lo + a, 0, len(P) - 1).astype(int)
        frac = np.clip(at_leg + a - base, 0.0, 1.0)
        nxt = np.minimum(base + 1, len(P) - 1)
        at = np.where(frac <= 1e-9, n_at[base], n_leave[base] + frac * (n_at[nxt] - n_leave[base]))
        near = sorted(ks[j] for j in inner if has[j] or j in (a, b))
        for j, i in ks.items():
            if not has[j]:
                continue
            w = i
            if v2[i] == 0.0:                                          # she stands there: how fast she gets beside it
                m = near.index(i)
                lo_, hi_ = near[max(m - 1, 0)], near[min(m + 1, len(near) - 1)]
                w = lo_ + int(np.argmax(v2[lo_:hi_ + 1]))
            got, limit = math.sqrt(v2[w]), g[w]
            why = "that is all she can" if got > 0.95 * limit else "she needs more room to speed up and slow down"
            if got > slow.get(j, (-1.0, ""))[0]:
                slow[j] = got, why
        for lo_s, hi_s, rad, needs, far, tx, ty in tight:
            a0, a1 = (float(np.interp(curve.s_to_at(q) + a, np.arange(len(P)), n_at)) for q in (lo_s, hi_s))
            trip.tight.append(Tight(a0, a1, rad, needs, far, tx, ty))
        trip.curves.append(curve)
        if off[-1] > 0.5:
            missed.append(f"She ends {ut.m(off[-1])} beside point {int(n_at[b]) + 1}: too little room after the turn before "
                          f"it.")
        rows.append(dict(s=s, q=way, x=x, y=y, course=course, bend=bend, psi=psi, dpsi=dpsi, off=off, v=np.sqrt(v2), sail=g,
                         halt=halt, at=at, leg=np.full(len(s), k)))
        place, heading = np.array((x[-1], y[-1])), float(psi[-1])
        legs.append(leg)
    slow = [(got / math.sqrt(v2_at[j]), j, got, why) for j, (got, why) in sorted(slow.items())]
    slow = [q for q in slow if q[0] < 0.95]
    for _share, j, got, why in slow if len(slow) <= 3 else [min(slow)]:
        more = f" (and slower than asked at {len(slow) - 1} other points)" if len(slow) > 3 else ""
        trip.notes.append(f"At point {int(n_at[j]) + 1} she does {_kn(got)}, not {_kn(math.sqrt(v2_at[j]))}{more}: {why}.")
    # one table: the way and the time go on from leg to leg
    q0, t = 0.0, float(t0)
    for k, d in enumerate(rows):
        d["q"] = d["q"] + q0
        q0 = float(d["q"][-1])
        if k == 0 and stop[0]:
            d["halt"][0] += stop[0]
        if k < len(rows) - 1:
            d["halt"][-1] += stop[cuts[k + 1]] or 0.0
            swing = abs(float(rows[k + 1]["psi"][0] - d["psi"][-1]))
            if swing > 1e-6:
                d["halt"][-1] = max(d["halt"][-1], 1.5 * swing / max(ship.spin, SWING))
        elif stop[-1]:
            d["halt"][-1] += stop[-1]
        v = d["v"]
        dt = 2 * np.diff(d["q"]) / np.maximum(v[1:] + v[:-1], 1e-9)
        spent = np.concatenate([[0.0], np.cumsum(dt)])
        held = np.cumsum(d["halt"])
        d["arr"] = t + spent + held - d["halt"]
        d["dep"] = t + spent + held
        t = float(d["dep"][-1])
    table = {key: np.concatenate([d[key] for d in rows]) for key in rows[0] if key not in ("s", "halt")}
    table["places"] = n_at, n_leave
    table["comes"], table["goes"] = begins == "sailing", ends == "sailing"
    trip._n = table
    merged = []
    for q in trip.tight:                                          # stretches of one corner: one sentence
        if merged and q.at0 - merged[-1].at1 < 0.5 and q.off == merged[-1].off:
            p = merged.pop()
            tightest = p if p.radius <= q.radius else q
            q = Tight(p.at0, q.at1, tightest.radius, tightest.needs, q.off, tightest.x, tightest.y)
        merged.append(q)
    trip.tight = merged
    for q in merged:
        beside = f"she sails up to {ut.m(q.off)} beside the line there" if q.off >= 0.05 else "she just makes it"
        how = f"tighter (radius {ut.m(q.radius)}) than she can ({ut.m(q.needs)})" if q.radius >= 0.05 else \
            f"back on the spot, she needs a radius of {ut.m(q.needs)}"
        trip.notes.append(f"{_between(q.at0, q.at1)} the line turns {how}: {beside}.")
    trip.notes += missed
    if math.hypot(*cur) > 0.0:
        slip = [leg for leg in legs if _slips(leg)]
        if slip:
            trip.notes.append("The current is strong for her speed: part of the way she needs her thrusters to stay on "
                              "the line.")
    return trip


def _slips(leg: _Leg) -> bool:
    s = np.linspace(0.0, leg.curve.length, 200)
    c = leg.curve.heading(s)
    g = leg.speed(s, c)
    return bool((g - (leg.cur[0] * np.cos(c) + leg.cur[1] * np.sin(c)) < 2 * SLOW * g).any())
