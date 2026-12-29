"""How everything on wheels or tracks drives: car, truck, forklift, crane on wheels, tracked machine (task 0846b).

No Blender. The models behind the drive tool's core (``core/drive.py``; ``tasks/0846/CORE-API.md``, "How each kind drives").

- ``Axle`` – where it is, how far its wheels steer, whether it is driven. A two-axle car, a three-axle truck and an eight-axle
  crane are lists of them, not code. ``Chassis`` = the axles + the line the vehicle turns about.
- ``Wheeled`` – the model: on the pedals, steering, crab steering. ``Tracked`` – two tracks, each with its own speed.
- ``wheels(model, track)`` – every wheel's steering angle and how far it has rolled at every frame, from its own way over the
  ground: the inner wheel turns more and rolls less, crabbing they all stand alike. ``track_ways`` – the same for two tracks.
- ``PRESETS`` – the vehicles the list offers. Which sizes come from published data of the class and which are our own choice:
  ``tasks/0846/CORE-API.md``, "How each kind drives" (no make in the app). ``from_rig`` – a vehicle on its wheels (0847) as a model.
  ``facts`` – its turning circle, speeds, steering and braking in words.

**Frame of a vehicle:** x ahead, y left, x = 0 the front axle (as ``tasks/0847/RIG-API.md``). The point that follows the path
(``model.reference``) is the middle of the line it turns about: there it does not slide sideways. ``bend`` = the heading's turn per
metre of way, + = left; the *crab angle* = the way it goes, seen from its nose, + = left.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D, drive_models
from .drive import CALM, Limits, Model, State
from .drive_controls import Axis, Controls

GRAVITY = 9.81
GRIP = 0.7                        # share of its weight a tyre holds sideways: with a steering wheel nothing else stops it
REVERSE_AFTER = 0.35              # s: standing this long with the brake held, it goes the other way
STEEPEST = math.radians(85.0)     # a wheel never steers further than this
CRUISE = 30.0 / 3.6               # m/s where a drawn path has no speed: a yard, not a motorway
EVEN = 1.0                        # m of way over which a crabbing vehicle's turning is read
STANDS = 0.05                     # m/s: below this a wheel's own way does not say how it stands


# =====================================================================================================================
# the axles
# =====================================================================================================================

@dataclass(frozen=True)
class Axle:
    """``x`` = metres ahead of the front axle (behind it: negative), ``track`` = between the middles of its left and right wheels (0:
    one wheel in the middle), ``steer`` = the furthest its inner wheel turns, rad (0: it does not steer), ``r`` = the tyre's radius.
    ``only`` = "L" or "R" when just that wheel of an axle is there (``track`` = 0), ``y`` where it is, + = left."""
    x: float
    track: float
    steer: float = 0.0
    driven: bool = False
    r: float = 0.36
    twin: bool = False
    only: str = ""
    y: float = 0.0


@dataclass(frozen=True)
class Chassis:
    """The axles from front to rear. ``turn_x`` = the line it turns about, when it is not to be worked out."""
    axles: tuple
    turn_x: float | None = None

    def __post_init__(self):
        if not self.axles:
            raise ValueError("A vehicle needs at least one axle.")
        for a in self.axles:
            if not (math.isfinite(a.x + a.track + a.steer + a.r) and a.track >= 0.0 and a.r > 0.0):
                raise ValueError("An axle needs a place, a width and a wheel size.")
            if not 0.0 <= a.steer <= STEEPEST:
                raise ValueError(f"A wheel steers between 0° and {math.degrees(STEEPEST):.0f}°.")

    @property
    def line(self) -> float:
        """x of the line it turns about: the middle of the axles that do not steer; all steer: where the first and the last
        axle reach their end together."""
        if self.turn_x is not None:
            return self.turn_x
        fixed = [a.x for a in self.axles if a.steer <= 0.0]
        if fixed:
            return sum(fixed) / len(fixed)
        a, b = max(self.axles, key=lambda q: q.x), min(self.axles, key=lambda q: q.x)
        p, q = math.tan(a.steer), math.tan(b.steer)
        return (a.x * q + b.x * p) / (p + q)

    @property
    def base(self) -> float:
        """From that line to the steered axle furthest from it (the "wheelbase" of the steering), m; 0 = nothing steers."""
        return max((abs(a.x - self.line) for a in self.axles if a.steer > 0.0), default=0.0)

    @property
    def all_steer(self) -> bool:
        return all(a.steer > 0.0 for a in self.axles)

    def stations(self) -> list:
        """(name, axle, y) of every wheel: "1L", "1R", "2L" … – the names of 0847's joints; "M" = one in the middle, an
        axle with one side's wheel missing keeps the other's name."""
        out = []
        for i, a in enumerate(self.axles):
            if a.only:
                out.append((f"{i + 1}{a.only}", a, a.y))
            elif a.track > 0.0:
                out += [(f"{i + 1}L", a, a.track / 2), (f"{i + 1}R", a, -a.track / 2)]
            else:
                out.append((f"{i + 1}M", a, 0.0))
        return out

    def bends(self, crab: float = 0.0) -> tuple:
        """(least, most) bend that keeps every steered wheel within its end at this crab angle, 1/m."""
        lo, hi = -math.inf, math.inf
        c, s, x0 = math.cos(crab), math.sin(crab), self.line
        for _n, a, y in self.stations():
            if a.steer <= 0.0:
                continue
            t, x = math.tan(a.steer), a.x - x0
            for sign in (1.0, -1.0):                              # sign * (s + k x) <= t (c - k y)
                f, rest = sign * x + t * y, t * c - sign * s
                if abs(f) < 1e-9:
                    continue
                if f > 0.0:
                    hi = min(hi, rest / f)
                else:
                    lo = max(lo, rest / f)
        if hi == math.inf or lo > hi:
            return 0.0, 0.0
        return lo, hi

    @property
    def tightest(self) -> float:
        """The tightest circle its turning point can go round (radius, m; inf = it cannot steer)."""
        k = self.bends()[1]
        return 1.0 / k if k > 1e-9 else math.inf

    def angle(self, x: float, y: float, bend: float, crab: float = 0.0) -> float:
        """How a wheel at (x, y) stands so that it rolls without sliding, rad, + = left."""
        return math.atan2(math.sin(crab) + bend * (x - self.line), math.cos(crab) - bend * y)

    def kerb_circle(self) -> float:
        """The turning circle as data sheets give it (kerb to kerb, m across): what the outermost wheel goes round."""
        k = self.bends()[1]
        if k <= 1e-9:
            return math.inf
        return 2.0 * max(math.hypot(a.x - self.line, 1.0 / k - y) for _n, a, y in self.stations())


# =====================================================================================================================
# on wheels
# =====================================================================================================================

@dataclass(frozen=True)
class Spec:
    """What a preset says. Speeds m/s, m/s²; ``power`` = W per kg at the wheels (it speeds up less when it is fast)."""
    title: str
    chassis: Chassis
    front: float                    # m, body ahead of the front axle
    rear: float                     # m, body behind the last axle
    width: float
    top: float
    back: float                     # top speed in reverse
    acc: float
    dec: float
    a_lat: float                    # the sideways pull it is driven with in a bend
    lock_time: float                # s from straight ahead to the end of the steering
    ratio: float = 16.0             # steering wheel : front wheels
    crab: float = 0.0               # the largest crab angle, rad (every axle has to steer)
    crab_time: float = 2.5          # s to get there
    power: float = math.inf
    tol: float = 0.05
    fifth: float | None = None      # x of the fifth wheel, m from the front axle (None: it has none)
    tow: float | None = None        # x of the towing hook (None: at the body's rear end)


class Wheeled(Model):
    """Anything on wheels. Keys: Up = throttle, Down = brake and, when it stands, backwards; Left / Right steer; Q / E crab."""

    def __init__(self, spec: Spec, kind: str = "car"):
        self.spec, self.kind, self.name, self.chassis, self.tol = spec, kind, spec.title, spec.chassis, spec.tol
        ch = self.chassis
        self.kmax = ch.bends()[1]
        if self.kmax <= 1e-9:
            raise ValueError("A vehicle needs an axle that steers, away from the line it turns about.")
        self.line = ch.line
        self.reference = (self.line, 0.0, 0.0)
        self.rate = self.kmax / spec.lock_time                    # 1/(m s): how fast the bend may change
        last = min(a.x for a in ch.axles)
        self.length = spec.front + spec.rear + max(a.x for a in ch.axles) - last
        self.ends = (spec.front + max(a.x for a in ch.axles) - self.line, self.line - last + spec.rear)
        self.width = spec.width
        self.cruise = min(0.6 * spec.top, CRUISE)
        self.crab_max = spec.crab if ch.all_steer else 0.0
        if self.crab_max and ch.bends(self.crab_max)[1] <= 0.0:
            raise ValueError("The wheels do not turn far enough for that crab angle.")
        self.axes = {"go": Axis("pedal", 3.0, 5.0), "steer": Axis("return", 1.0 / spec.lock_time, 1.0 / spec.lock_time)}
        if self.crab_max:
            self.axes["side"] = Axis("hold", 1.0 / spec.crab_time, 1.0 / spec.crab_time)

    # ---- what it can do

    @staticmethod
    def _drag(u: float) -> float:
        return 0.03 * u + 0.0004 * u * u                          # let go, it rolls out

    def _pull(self, u: float) -> float:
        """The throttle all the way down, less what holds it back, m/s²."""
        return max(min(self.spec.acc, self.spec.power / max(u, 0.1)) - self._drag(u), 0.05 * self.spec.acc)

    def limits(self, u: float = 0.0) -> Limits:
        s, v = self.spec, abs(u)
        return Limits(r_min=1.0 / self.kmax, yaw_max=v * self.kmax, steer_rate=self.rate, acc=self._pull(v), dec=s.dec,
                      u_max=s.top, u_reverse=s.back, v_side=s.top * math.sin(self.crab_max), a_lat=s.a_lat)

    def controls_at(self, u, v, r, bend) -> dict:
        """How far the stick would be over on a planned stretch (arrays): the share of the bend it is driven with at that speed,
        as in ``step``. How the wheels stand is ``wheels``'s to say."""
        most = np.minimum(self.kmax, self.spec.a_lat / np.maximum(np.square(u) + np.square(v), 1e-6))
        return {"steer": np.asarray(bend) / most}

    def steer_angle(self, bend):
        """The one angle that says how far it is steered: a front wheel in the middle (0847's Steer joint), rad."""
        return np.arctan(np.asarray(bend, float) * self.chassis.base)

    def outline(self) -> list:
        """The body's corners round the point that follows the path: (ahead, left) of each, m."""
        a, b, w = self.ends[0], -self.ends[1], self.width / 2
        return [(a, w), (b, w), (b, -w), (a, -w)]

    def hitch(self, semi: bool = False) -> tuple:
        """Where a trailer hangs on it: (ahead, left) of the point that follows the path, m."""
        q = self.spec
        if semi:
            if q.fifth is None:
                raise ValueError(f"{self.name} has no fifth wheel: take a tractor unit for a semi-trailer, or a trailer on a drawbar.")
            return (q.fifth - self.line, 0.0)
        return (-self.ends[1] if q.tow is None else q.tow - self.line, 0.0)

    # ---- driving

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, own={"bend": 0.0, "crab": 0.0, "stood": 0.0, "reverse": u < 0.0})

    def resume(self, state: State, controls: Controls) -> State:
        s = self.start(state.x, state.y, state.heading, state.u)
        s.v, s.r, s.t = state.v, state.r, state.t
        v = math.hypot(s.u, s.v)
        if v > STANDS:
            sign = -1.0 if s.u < 0.0 else 1.0
            crab, bend = math.atan2(sign * s.v, sign * s.u), s.r / (sign * v)
        else:
            crab, bend = D._unit(controls.side) * self.crab_max, D._unit(controls.steer) * self.kmax
        crab = max(-self.crab_max, min(self.crab_max, crab))
        lo, hi = self.chassis.bends(crab)
        s.own.update(crab=crab, bend=max(lo, min(hi, bend)))
        return s

    def step(self, s: State, c: Controls, dt: float, env=CALM) -> State:
        o, q = s.own, self.spec
        back, stood = o["reverse"], o["stood"]
        speed = math.hypot(s.u, s.v)
        go = D._unit(-c.go if back else c.go)                     # on the pedal of the way it goes
        if c.stop:
            a = -q.dec
        elif go >= 0.0:
            most = min(q.acc * (0.6 if back else 1.0), q.power / max(speed, 0.1))
            a = go * most - self._drag(speed)
        else:
            a = go * q.dec - self._drag(speed)
        speed = min(max(speed + a * dt, 0.0), max(q.back if back else q.top, speed - q.dec * dt))
        stood = stood + dt if speed == 0.0 else 0.0
        if stood > REVERSE_AFTER and go < -0.2 and not c.stop:
            back, stood = not back, 0.0
        crab = o["crab"]
        if self.crab_max:
            most = self.crab_max / q.crab_time * dt
            crab += max(-most, min(most, D._unit(c.side) * self.crab_max - crab))
        v2 = max(speed * speed, 1e-6)
        if c.wheel is not None:                                   # a steering wheel: the front wheels stand where it stands
            turn = max(-1.5, min(1.5, c.wheel / q.ratio))
            want = math.tan(turn) / self.chassis.base
            want = max(-GRIP * GRAVITY / v2, min(GRIP * GRAVITY / v2, want))
        else:                                                     # a wish: no harder than it is driven with at this speed
            want = D._unit(c.steer) * min(self.kmax, q.a_lat / v2)
        lo, hi = self.chassis.bends(crab) if crab else (-self.kmax, self.kmax)
        bend = o["bend"]
        most = self.rate * dt
        goal = bend + (want - bend) * (1.0 - math.exp(-dt / 0.08)) if c.analog else want
        bend = max(lo, min(hi, bend + max(-most, min(most, goal - bend))))
        u = -speed if back else speed
        r = u * bend
        h = s.heading + r * dt
        way = s.heading + 0.5 * r * dt + crab
        return State(s.x + u * math.cos(way) * dt, s.y + u * math.sin(way) * dt, h, u * math.cos(crab), u * math.sin(crab), r,
                     s.t + dt, {"bend": bend, "crab": crab, "stood": stood, "reverse": back})


# =====================================================================================================================
# on tracks
# =====================================================================================================================

@dataclass(frozen=True)
class TrackedSpec:
    title: str
    gauge: float                    # m between the middles of the two tracks
    length: float                   # m, a track from end to end
    width: float                    # over the tracks
    shoe: float                     # m, a track's width
    top: float                      # m/s, one track
    acc: float
    spin: float                     # rad/s, the fastest turn on the spot
    tol: float = 0.10


class Tracked(Model):
    """Two tracks. ``go`` is a lever that stays; steering slows the inner track, all the way until it stands (it turns about that
    track); A / D run them against each other: a turn on the spot. No track ever runs faster than ``top``."""

    kind = "tracked"

    def __init__(self, spec: TrackedSpec):
        self.spec, self.name, self.tol, self.length, self.width = spec, spec.title, spec.tol, spec.length, spec.width
        self.gauge = spec.gauge
        self.spin = min(spec.spin, 2.0 * spec.top / spec.gauge)
        self.ends = (spec.length / 2, spec.length / 2)
        self.axes = {"go": Axis("lever"), "steer": Axis("return", 1.0, 1.5), "spin": Axis("hold", 2.0, 3.0)}

    def limits(self, u: float = 0.0) -> Limits:
        s = self.spec
        return Limits(r_min=0.0, yaw_max=self.spin, acc=s.acc, dec=2.0 * s.acc, a_lat=0.5, u_max=s.top, u_reverse=s.top,
                      can_spin=True)

    def bend_speed(self, bend):
        """The fastest it goes round a bend (1/m): the outer track is at its top speed."""
        return self.spec.top / (1.0 + np.abs(bend) * self.gauge / 2.0)

    def controls_at(self, u, v, r, bend) -> dict:
        """The levers that keep it going like this (arrays): what a planned stretch would be driven with."""
        half = np.abs(r) * self.gauge / 2.0
        outer = np.abs(u) + half
        turn = half > np.abs(u) * (1.0 + 1e-9)                    # the inner track runs backwards: that is the turning lever
        go = np.where(turn, u, np.sign(u) * outer) / self.spec.top
        steer = np.where(turn | (outer < 1e-9), 0.0, 2.0 * half / np.maximum(outer, 1e-9)) * np.sign(r) * np.where(u < 0, -1.0, 1.0)
        return {"go": go, "steer": steer, "spin": np.where(turn, r / self.spin, 0.0)}

    outline = Wheeled.outline

    def hitch(self, semi: bool = False) -> tuple:
        if semi:
            raise ValueError(f"{self.name} has no fifth wheel: take a tractor unit for a semi-trailer, or a trailer on a drawbar.")
        return (-self.ends[1], 0.0)

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, own={"left": u, "right": u})

    def resume(self, state: State, controls: Controls) -> State:
        s = self.start(state.x, state.y, state.heading, state.u)
        s.r, s.t = state.r, state.t
        s.own.update(left=state.u - state.r * self.gauge / 2, right=state.u + state.r * self.gauge / 2)
        return s

    def step(self, s: State, c: Controls, dt: float, env=CALM) -> State:
        q = self.spec
        go = 0.0 if c.stop else D._unit(c.go) * q.top
        steer, spin = D._unit(c.steer), 0.0 if c.stop else D._unit(c.spin) * self.spin * self.gauge / 2.0
        goal = [go * (1.0 - max(steer, 0.0)) - spin, go * (1.0 + min(steer, 0.0)) + spin]
        over = max(abs(goal[0]), abs(goal[1])) / q.top
        if over > 1.0:                                            # both slower, so it still goes where it is steered
            goal = [g / over for g in goal]
        new = []
        for now, to in ((s.own["left"], goal[0]), (s.own["right"], goal[1])):
            most = (q.acc if to * now >= 0.0 and abs(to) > abs(now) else 2.0 * q.acc) * dt
            new.append(now + max(-most, min(most, to - now)))
        u, r = 0.5 * (new[0] + new[1]), (new[1] - new[0]) / self.gauge
        h = s.heading + r * dt
        m = s.heading + 0.5 * r * dt
        return State(s.x + u * math.cos(m) * dt, s.y + u * math.sin(m) * dt, h, u, 0.0, r, s.t + dt,
                     {"left": new[0], "right": new[1]})


# =====================================================================================================================
# every wheel along a track
# =====================================================================================================================

@dataclass
class Wheels:
    """One column per wheel, one row per frame. ``steer`` = how it stands against the body (rad, + = left), ``roll`` = how far it has
    rolled (rad, + = forward, from 0 at the first frame), ``way`` = the same in metres. ``bend``, ``crab`` = the vehicle's (rows)."""
    names: list
    at: np.ndarray                  # (w x 2) ahead of the front axle, left
    r: np.ndarray
    steer: np.ndarray
    roll: np.ndarray
    way: np.ndarray
    bend: np.ndarray
    crab: np.ndarray
    notes: list = field(default_factory=list)

    def of(self, name: str) -> tuple:
        """(steering angles, rolling angles) of the wheel "1L" …"""
        i = self.names.index(name)
        return self.steer[:, i], self.roll[:, i]


def _held(val: np.ndarray, moves: np.ndarray, t: np.ndarray) -> np.ndarray:
    """``val`` where it moves; where it stands the wheels are turned over steadily from how they stood to how they will stand."""
    return np.interp(t, t[moves], val[moves]) if moves.any() else np.zeros(len(val))


def _steadied(val: np.ndarray, t: np.ndarray, rate: float) -> np.ndarray:
    """``val`` changing no faster than ``rate`` a second: where it does not, it stays as it is; a sudden change (a smoothed path that
    bends sharply over a hand's width) is spread evenly before and after. The middle of its lower and upper envelope: a step
    alone goes at half that rate."""
    if len(val) < 2 or rate <= 0.0 or (np.abs(np.diff(val)) <= rate * np.diff(t) + 1e-12).all():
        return val
    up, down = val + rate * t, val - rate * t
    low = np.maximum(np.maximum.accumulate(up) - rate * t, np.maximum.accumulate(down[::-1])[::-1] + rate * t)
    high = np.minimum(np.minimum.accumulate(down) + rate * t, np.minimum.accumulate(up[::-1])[::-1] - rate * t)
    return 0.5 * (low + high)


def _way(track, x: float, y: float, line: float) -> tuple:
    """What a point of the vehicle does between the frames: (dx, dy, its heading half-way, the chord -> arc factor)."""
    c, s = np.cos(track.heading), np.sin(track.heading)
    X, Y = track.x + c * (x - line) - s * y, track.y + s * (x - line) + c * y
    half = 0.5 * np.diff(track.heading)
    arc = np.where(np.abs(half) > 1e-6, half / np.where(np.abs(half) > 1e-6, np.sin(half), 1.0), 1.0)
    return np.diff(X), np.diff(Y), track.heading[:-1] + half, arc


def wheels(model, track, driven: bool = False) -> Wheels:
    """Every wheel of ``model`` (a ``Wheeled``, or a trailer's ``Unit``) along a ``Track`` of its own turning point. A wheel's angle is
    the direction its own middle moves in, its rolling the metres it goes that way; so none slides, but for the axles of a
    group that does not steer: those are dragged sideways a little in a bend, as they really are. The axles of a trailer that steers
    stand as ``drive_trailer.behind`` worked them out (``Unit.stands``). No wheel is turned over much
    faster than it can be: a sudden change is spread a little. ``driven``: the way was driven by hand, so it turned as ``track.r`` says."""
    ch = model.chassis
    n, stands = len(track), getattr(model, "stands", None)
    if ch is None:                                                # the load of a turning bogie, a bar: no wheels of its own
        z = np.zeros((n, 0))
        return Wheels([], np.zeros((0, 2)), np.zeros(0), z, z.copy(), z.copy(), np.zeros(n), np.zeros(n))
    if stands is not None and len(stands) != n:
        raise ValueError("How the axles of this trailer stand was worked out for another drive: work out the train again.")
    st, line = ch.stations(), ch.line
    at = np.array([(a.x, y) for _n, a, y in st])
    r = np.array([a.r for _n, a, _y in st])
    names, notes = [q[0] for q in st], []
    if n == 0:
        z = np.zeros((0, len(st)))
        return Wheels(names, at, r, z, z.copy(), z.copy(), np.zeros(0), np.zeros(0))
    speed = np.hypot(track.u, track.v)
    moves = speed > STANDS
    if not moves.any() and speed.max() > 0.0:
        moves = speed > 0.5 * speed.max()
    sign = np.where(track.u < 0.0, -1.0, 1.0)
    safe = np.where(moves, sign * speed, 1.0)
    turn = track.r
    if np.abs(track.v).max() > 1e-3 and n > 2 and stands is None and not driven:                    # crabbing, a planned ``r`` is smoothed over half its length: as it really turns
        way = np.r_[0.0, np.cumsum(np.hypot(np.diff(track.x), np.diff(track.y)))] + 1e-9 * np.arange(n)
        a, b = np.maximum(way - 0.5 * EVEN, 0.0), np.minimum(way + 0.5 * EVEN, way[-1])
        turn = speed * (np.interp(b, way, track.heading) - np.interp(a, way, track.heading)) / np.maximum(b - a, 1e-9)
    bend = _held(np.where(moves, turn / safe, 0.0), moves, track.t)
    crab = _held(np.where(moves, np.arctan2(sign * track.v, sign * track.u), 0.0), moves, track.t)
    if getattr(model, "rate", 0.0) and n > 1:
        notes += _turned_standing(model, track, bend, crab, moves)
        bend = _steadied(bend, track.t, 2.5 * model.rate)
        if model.crab_max:
            crab = _steadied(crab, track.t, 2.5 * model.crab_max / model.spec.crab_time)
    steer, way = np.zeros((n, len(st))), np.zeros((n, len(st)))
    cc, sc = np.cos(crab), np.sin(crab)
    worst = None
    for i, (_name, a, y) in enumerate(st):
        if a.steer > 0.0:
            steer[:, i] = np.arctan2(sc + bend * (a.x - line), cc - bend * y)
            if stands is not None:                                # a trailer that steers: as its rods set it, left and right as they roll
                mid, axle = np.arctan2(sc + bend * (a.x - line), cc), stands[:, int(_name[:-1]) - 1]
                share = np.clip(axle / np.where(np.abs(mid) > 1e-6, mid, 1.0), 0.0, 1.0)
                steer[:, i] = np.clip(axle + share * (steer[:, i] - mid), -a.steer, a.steer)
            k = int(np.argmax(np.abs(steer[:, i])))
            over = abs(steer[k, i]) - a.steer
            if over > max(math.radians(1.0), 0.05 * a.steer) and (worst is None or over > worst[0]):
                worst = (over, abs(steer[k, i]), a.steer, k)
            steer[:, i] = np.clip(steer[:, i], -a.steer, a.steer) # it cannot go further: there it slides
        if n > 1:
            dx, dy, h, arc = _way(track, a.x, y, line)
            h = h + 0.5 * (steer[1:, i] + steer[:-1, i])
            way[1:, i] = np.cumsum((dx * np.cos(h) + dy * np.sin(h)) * arc)
    if worst is not None:
        notes.append(f"At {track.t[worst[3]]:.1f} s a wheel would have to stand at {math.degrees(worst[1]):.0f}°, its end is at "
                     f"{math.degrees(worst[2]):.0f}°: make the bend wider or the crab angle smaller there.")
    return Wheels(names, at, r, steer, way / r, way, bend, crab, notes)


def _turned_standing(model, track, bend, crab, moves) -> list:
    """Stops too short to turn the wheels over: said once, with the waiting time it takes."""
    e = np.diff(np.r_[0, (~moves).astype(np.int8), 0])
    out = []
    for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]):
        if a == 0 or b >= len(moves):
            continue
        need = abs(bend[b] - bend[a - 1]) / model.rate
        if getattr(model, "crab_max", 0.0):
            need = max(need, abs(crab[b] - crab[a - 1]) / (model.crab_max / model.spec.crab_time))
        has = float(track.t[b] - track.t[a - 1])
        if need > has + 0.25:
            out.append((need - has, float(track.t[a]), need))
    if not out:
        return []
    _m, t, need = max(out)
    return [f"At {t:.1f} s it hardly stands, but its wheels have to be turned over: give it a wait of {math.ceil(need * 10) / 10:.1f} s there."]


def track_ways(model, track) -> tuple:
    """(left, right): the metres each track of a ``Tracked`` has run at every frame, + = forward."""
    out = []
    for y in (model.gauge / 2, -model.gauge / 2):
        w = np.zeros(len(track))
        if len(track) > 1:
            dx, dy, h, arc = _way(track, 0.0, y, 0.0)
            w[1:] = np.cumsum((dx * np.cos(h) + dy * np.sin(h)) * arc)
        out.append(w)
    return tuple(out)


# =====================================================================================================================
# the vehicles of the list
# =====================================================================================================================

def _lock(circle: float, base: float, track: float) -> float:
    """The inner wheel's angle on a turning circle as data sheets give it (kerb to kerb, m across): the outer front wheel
    goes round it."""
    return math.atan2(base, math.sqrt((circle / 2.0) ** 2 - base ** 2) - track)


def _axles(xs, steered, lock, track, r, driven=(), rear_track=None, twin=()) -> Chassis:
    """Axles at ``xs``; the numbers (0 = the front one) of those that steer, are driven, have twin tyres."""
    return Chassis(tuple(Axle(x, track if i in steered or rear_track is None else rear_track, lock if i in steered else 0.0,
                              i in driven, r, i in twin) for i, x in enumerate(xs)))


def _two(base, track, circle, r, driven, rear_track=None, twin=()) -> Chassis:
    return _axles((0.0, -base), (0,), _lock(circle, base, track), track, r, driven, rear_track, twin)


_CAR = dict(acc=2.0, dec=3.5, a_lat=3.0, lock_time=1.3, back=2.5, ratio=16.0)
_TRUCK = dict(acc=0.8, dec=2.5, a_lat=1.8, lock_time=2.5, back=2.5, ratio=20.0, tol=0.10, power=9.0, top=23.6, width=2.55)
_CRANE = dict(acc=0.5, dec=2.0, a_lat=1.2, lock_time=4.0, back=2.0, ratio=20.0, tol=0.10, power=6.0)

# the cranes' axles are those of the app's own invented cranes of 40, 100 and 500 t (``lifting_model/classes.py``)
_AT3, _AT5, _AT8 = (0.0, -1.47, -9.37), (0.0, -1.65, -3.30, -10.15, -11.80), \
    (0.0, -1.65, -3.30, -4.95, -11.00, -12.65, -14.30, -15.95)


def _crane(title, xs, r, width, front, rear, road=0) -> Spec:
    """``road`` = 0: on site, every axle steers and it can crab, slowly; else: on the road, only the first ``road`` axles steer."""
    n = len(xs)
    lock = math.radians(38.0)
    ch = _axles(xs, tuple(range(road or n)), lock, width - 0.55, r, driven=tuple(range(1, n)))
    return Spec(title, ch, front, rear, width, **_CRANE, **({"top": 23.6} if road else
                                                            {"top": 5.5, "crab": math.radians(20.0), "crab_time": 4.0}))


PRESETS = {
    "car": (
        Spec("Car", _two(2.85, 1.62, 11.7, 0.36, (0, 1)), 0.95, 1.05, 1.90, top=50.0, power=55.0, **_CAR),
        Spec("Small car", _two(2.55, 1.50, 10.4, 0.31, (0,)), 0.82, 0.70, 1.76, top=47.0, power=40.0, **_CAR),
        Spec("Van", _two(3.50, 1.72, 13.0, 0.35, (1,)), 1.00, 1.45, 2.02, top=40.0, power=25.0,
             **{**_CAR, "acc": 1.6, "a_lat": 2.5}),
    ),
    "truck": (
        Spec("Truck, two axles", _two(4.70, 2.00, 15.9, 0.45, (1,), 1.80, (1,)), 1.32, 2.90, **_TRUCK),
        Spec("Truck, three axles", _axles((0.0, -4.90, -6.27), (0,), _lock(19.1, 5.585, 2.05), 2.05, 0.52, (1, 2), 1.83, (1, 2)),
             1.37, 2.67, **_TRUCK),
        Spec("Truck, four axles", _axles((0.0, -1.95, -5.60, -6.97), (0, 1), math.radians(45.0), 2.05, 0.52, (2, 3), 1.83, (2, 3)),
             1.37, 1.10, **_TRUCK),
        Spec("Tractor unit", _two(3.70, 2.05, 13.8, 0.52, (1,), 1.83, (1,)), 1.40, 0.95, fifth=-3.10, **_TRUCK),
    ),
    "forklift": (
        Spec("Forklift", Chassis((Axle(0.0, 0.97, 0.0, True, 0.35), Axle(-1.60, 0.97, math.radians(80.0), False, 0.27))), 0.46, 0.50,
             1.15, top=5.2, back=5.2, acc=1.0, dec=2.0, a_lat=1.5, lock_time=1.8, ratio=11.0),
    ),
    "crane": (
        _crane("Crane, three axles", _AT3, 0.60, 2.55, 1.66, 2.04),
        _crane("Crane, five axles", _AT5, 0.69, 2.75, 1.80, 2.08),
        _crane("Crane, eight axles", _AT8, 0.69, 3.00, 1.80, 2.62),
        _crane("Crane, three axles (road)", _AT3, 0.60, 2.55, 1.66, 2.04, road=2),
        _crane("Crane, five axles (road)", _AT5, 0.69, 2.75, 1.80, 2.08, road=3),
        _crane("Crane, eight axles (road)", _AT8, 0.69, 3.00, 1.80, 2.62, road=4),
    ),
    "tracked": (
        TrackedSpec("Crawler crane", 4.33, 6.28, 5.13, 0.80, top=0.47, acc=0.15, spin=math.radians(6.0)),
        TrackedSpec("Excavator", 2.38, 4.45, 2.98, 0.60, top=1.5, acc=0.6, spin=math.radians(25.0)),
    ),
}
TITLES = {"car": "Car", "truck": "Truck", "forklift": "Forklift", "crane": "Crane on wheels", "tracked": "On tracks"}


def _register(kind: str) -> None:
    by = {s.title: s for s in PRESETS[kind]}

    def make(preset=""):
        spec = by.get(preset, PRESETS[kind][0])
        return Tracked(spec) if isinstance(spec, TrackedSpec) else Wheeled(spec, kind)
    drive_models.register(kind, make, TITLES[kind], tuple(by))


for _kind in PRESETS:
    _register(_kind)


def facts(model) -> list:
    """What a kind says about itself, for the panel: [(what, how much)], in the user's units."""
    lim = model.limits(0.0)
    out = [("Top speed", D.speed_text(lim.u_max)), ("Backwards", D.speed_text(lim.u_reverse))]
    if isinstance(model, Tracked):
        turn = 2.0 * math.pi / model.spin
        return [("Turning circle", f"on the spot, once round in {turn:.0f} s"), *out]
    out.insert(0, ("Turning circle", f"{D.length_text(model.chassis.kerb_circle())} across, kerb to kerb"))
    out.append(("Steering", f"{model.spec.lock_time:.1f} s from straight ahead to its end"))
    v = min(50.0 / 3.6, lim.u_max)
    out.append(("Braking", f"{D.length_text(v * v / (2.0 * lim.dec))} from {D.speed_text(v)}"))
    if model.crab_max:
        out.append(("Crab steering", f"up to {math.degrees(model.crab_max):.0f}°, {model.spec.crab_time:.1f} s to get there"))
    return out


def from_rig(rig: dict, like: Wheeled) -> Wheeled:
    """A vehicle that was put on its wheels (the text of ``tasks/0847/RIG-API.md``) as a model: its own axles, its largest steering
    angle and tyres; how fast it goes, speeds up and steers as ``like`` – a preset of its class –, or as the text's own ``speeds``
    and ``crab`` say (task 0847b). Its wheels are named as its
    joints ("1L" …). ``ValueError`` in words when it cannot steer."""
    axles, longest = [], float(rig.get("max_steer") or math.radians(35.0))
    for a in rig.get("axles", ()):
        w = {s: a["sides"][s]["wheel"] for s in ("L", "R", "M") if s in a.get("sides", {})}
        if not w:
            raise ValueError("Every axle needs a wheel on both sides, or one in the middle.")
        at = {s: q["at"] for s, q in w.items()}
        only = next(iter(w)) if len(w) == 1 and "M" not in w else ""      # one side's wheel is missing: drive on the other
        axles.append(Axle(sum(p[0] for p in at.values()) / len(at), abs(at["L"][1] - at["R"][1]) if "L" in at and "R" in at else 0.0,
                          longest if a.get("steered") else 0.0, not a.get("steered"), float(next(iter(w.values()))["r"]),
                          bool(next(iter(w.values())).get("twin")), only, float(at[only][1]) if only else 0.0))
    every = bool(axles) and all(a.steer > 0.0 for a in axles)
    ch = Chassis(tuple(axles), sum(a.x for a in axles) / len(axles) if every else None)       # as the rig's own turning line
    q = like.spec
    own = {k: float(v) for k, v in (rig.get("speeds") or {}).items() if k in ("top", "back", "acc", "dec") and float(v) > 0.0}
    if own.get("top", 0.0) and own["top"] > q.top:
        own["power"] = q.power * own["top"] / q.top               # (else it would never get there)
    if rig.get("crab") is not None:
        own["crab"] = abs(float(rig["crab"]))
    q = replace(q, **own)
    return Wheeled(replace(q, title=str(rig.get("name") or q.title), chassis=ch, crab=q.crab if every else 0.0,
                           fifth=_fifth(rig, q, ch)), like.kind)


def _fifth(rig: dict, q: Spec, ch: Chassis) -> float | None:
    """Where the fifth wheel of a vehicle from a rig is: its own coupling; else as far from the line it turns about as the
    preset's is (the preset's place from the front axle would not fit another wheelbase)."""
    own = rig.get("coupling") or {}
    if own.get("kind") == "FIFTH_WHEEL":
        return float(own["at"][0])
    return None if q.fifth is None else ch.line + q.fifth - q.chassis.line
