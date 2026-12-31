"""The drive tool's core: one way to record, store, edit and follow a path for anything that moves over a surface – a
car, a truck, a crane on wheels, a tracked machine, a ship (task 0846a; ``tasks/0598/DRIVE-API.md``, section 18 first).

No Blender, no wheels, no water. Hand-over note with examples: ``tasks/0846/CORE-API.md``. The pieces:

- ``Model`` – what a kind plugs in: ``step(state, controls, dt, env)``, ``limits(u)``, its axes, its reference point.
  ``follows``: "exact" (stays on the path), "piloted" (is steered along it by its own ``pilot``), "towed" (``towed()``).
- ``Recorder`` – timer ticks -> the model in steps of at most 20 ms -> one sample row per 1/30 s of its own clock.
- ``Drive`` / ``Piece`` – what a project stores: points, speed keys, heading keys, waits; a driven piece also keeps its
  recording until it is edited. ``move_point`` … ``edit`` return a new ``Drive``; ``to_data`` / ``from_data`` store it.
- ``plan`` / ``Planner`` – a ``Drive`` -> a ``Track``: one row per frame, waits included, never a jump. ``Planner`` works in
  steps that can be stopped. A recorded piece is played by its own clock, exactly as driven.
- ``core/drive_fit.py`` – a recording -> a ``Drive``; ``redrive``. ``core/drive_controls.py`` – keys and devices.

SI, radians. World x, y; heading anticlockwise from +x, never jumping by a turn. ``u`` ahead, ``v`` to the left – both at the
reference point –, ``r`` the yaw rate. Only + - * /, sqrt and ``math`` functions, no LAPACK, no random numbers.
"""

from __future__ import annotations

import base64
import math
import time
import zlib
from dataclasses import dataclass, field, replace
from typing import NamedTuple

import numpy as np

from . import path_c2, units
from .drive_controls import Controls, ControlsMap, _unit

REC_HZ = 30.0
SUB = 0.02                        # s: the longest step a model is given
HITCH = 0.5                       # s: a timer tick longer than this is not caught up
SAME_POINT = 1e-3                 # m: two path points closer than this are one
SAME_PLACE, SAME_TURN = 1e-3, math.radians(0.1)     # a piece starts where the last one ended, within this
TIGHT = 1.03                      # the path may bend this much tighter than full lock before the thing runs wide
DRIVEN_TIGHT = 1.12               # a piece that was driven: its few points draw a full-lock bend a little tighter here and there
REVERSE, HOLD, FINE, CANNOT_HOLD = 1, 2, 4, 8       # flags
COLUMNS = ("t", "x", "y", "heading", "u", "v", "r", "go", "steer", "side", "spin", "flags")
EXTRA = ("ap_go", "ap_steer", "ap_side", "ap_spin", "flow_x", "flow_y")     # after them, for a kind that needs them
COL = {c: i for i, c in enumerate(COLUMNS + EXTRA)}
FORMAT = 1                        # of ``to_data``


def wrap(a):
    """An angle (or an array) into -pi … pi."""
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def nearest_turn(a: float, near: float) -> float:
    """``a`` plus the whole turns that bring it nearest to ``near``."""
    return near + wrap(a - near)


def speed_text(v: float, unit: str = "km/h") -> str:
    """A speed as the user reads it: km/h or mph on land, knots at sea (the user's units, ``core/units.py``)."""
    if unit == "kn":
        return units.show(abs(v), "sea_speed")
    imperial = units.current()._units["speed"].key in units.IMPERIAL_KEYS
    return units.show(abs(v), "speed", unit="mph" if imperial else "km_h", mdec=0 if abs(v) > 1.0 else 1)


def length_text(d: float) -> str:
    return units.show(d, "distance", sig=3) if units.current()._units["distance"].key != "ft_in" else units.show(d, "distance")


# =====================================================================================================================
# the model a kind plugs in
# =====================================================================================================================

class Env(NamedTuple):
    """What the world does to the thing at its place: the water's flow and the wind, m/s over the ground."""
    flow: tuple = (0.0, 0.0)
    wind: tuple = (0.0, 0.0)


CALM = Env()


class Surface:
    """What a lane hands to the plan. World metres; arrays in, arrays out. This one is a flat plane without a current:
    a lane's own class changes what it needs."""

    def prepare(self, xy: np.ndarray, margin: float) -> None:
        """A thing will pass along these points: fill what makes ``height`` quick there."""

    def height(self, x, y):
        return np.zeros(np.shape(x))

    def normal(self, x, y):
        n = np.zeros(np.shape(x) + (3,))
        n[..., 2] = 1.0
        return n

    def grip(self, x, y):
        """Share of a dry road's grip, 0 … 1 (what the ground kind there gives)."""
        return np.ones(np.shape(x))

    def flow(self, x: float, y: float, t: float) -> tuple:
        return (0.0, 0.0)

    def wind(self, x: float, y: float, t: float) -> tuple:
        return (0.0, 0.0)


@dataclass
class State:
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0
    u: float = 0.0
    v: float = 0.0
    r: float = 0.0
    t: float = 0.0
    own: dict = field(default_factory=dict)     # the model's own: steering angle, gear, lever … (``step`` returns a new one)


@dataclass
class Limits:
    """What the thing can do at one forward speed."""
    r_min: float = 0.0              # m, the tightest turn (0 = turns on the spot)
    yaw_max: float = math.inf       # rad/s, a turn on the spot included
    steer_rate: float = 0.0         # how fast the curvature may change, 1/(m s); 0 = no limit
    acc: float = 1.0                # m/s²
    dec: float = 2.0
    u_max: float = 5.0              # m/s
    u_reverse: float = 2.0          # its own number, + (18.11)
    v_side: float = 0.0             # m/s sideways; 0 = cannot slide
    can_spin: bool = False
    can_reverse: bool = True
    can_hold: bool = False
    a_lat: float = math.inf         # m/s², comfortable sideways pull in a bend (times the surface's grip)


@dataclass
class Target:
    """What a pilot steers for."""
    s: float                        # m along the path, the nearest point
    nearest: tuple
    ahead: tuple                    # the look-ahead point
    path_heading: float             # the path's direction at the nearest point = the way it travels
    speed: float                    # m/s over the ground there, always +
    heading_off: float = 0.0        # wanted heading off the travel direction (+ = nose to the left)
    flow: tuple = (0.0, 0.0)
    end: bool = False               # the piece's end is reached
    to_end: float = math.inf        # m left in the piece; inf = it runs on into the next one
    astern: bool = False            # travels astern: the heading is the path's direction + half a turn + heading_off
    wind: tuple = (0.0, 0.0)
    bend: float = 0.0               # 1/m, how the path bends (+ = to the left), ``Model.preview`` metres further on


class Model:
    """The base of every kind (one instance = one preset's numbers). A kind sets the names below and writes ``step`` and
    ``limits``; a "piloted" kind also ``pilot`` and ``lookahead``. A class of its own with the same names works too."""

    kind = "thing"
    name = "Thing"
    axes: dict = {}                 # axis -> drive_controls.Axis (or the same as a dict); a missing axis is not offered
    reference = (0.0, 0.0, 0.0)     # the point (x, y) of a state means, in the thing's own frame (ahead, left, up)
    speed_unit = "km/h"             # or "kn"
    follows = "exact"
    length = 4.0                    # m, how long it is
    tol = None                      # m, how close a fitted path keeps to the driven line (None: see ``tolerance``)
    still = 0.01                    # m/s: slower than this and not turning = it stands
    still_yaw = math.radians(0.05)  # rad/s
    brake_share = None              # the planner brakes with this share of ``limits().dec`` (None: 1, piloted 0.5)

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u)

    def step(self, state: State, controls: Controls, dt: float, env: Env = CALM) -> State:
        raise NotImplementedError

    def limits(self, u: float = 0.0) -> Limits:
        return Limits()

    def resume(self, state: State, controls: Controls) -> State:
        """The state put back at a place on a track (a re-drive starts here): fill ``own`` – the steering angle from
        ``state.r`` / ``state.u`` or ``controls.steer``, the gear, the crab angle."""
        s = self.start(state.x, state.y, state.heading, state.u)
        return replace(s, v=state.v, r=state.r, t=state.t)

    def pilot(self, state: State, target: Target) -> Controls:
        raise NotImplementedError

    def lookahead(self) -> float:
        return max(1.2 * self.length, 5.0)

    def preview(self, state: State) -> float:
        """m further on where the pilot wants to know ``Target.bend``: as far as it goes until its turn has come."""
        return 0.0


def _of(model, name):
    """A model's value, or the base's when the class does not say (a kind need not inherit from ``Model``)."""
    return getattr(model, name, getattr(Model, name))


def tolerance(model) -> float:
    if _of(model, "tol"):
        return float(model.tol)
    return max(0.5, 0.03 * _of(model, "length")) if model.follows == "piloted" else 0.05


def resume(model, state: State, controls: Controls | None = None) -> State:
    f = getattr(model, "resume", None)
    c = controls or Controls()
    return f(state, c) if f else Model.resume(model, state, c)


def _can_slide(model) -> bool:
    return "side" in model.axes or "spin" in model.axes


# =====================================================================================================================
# stepping and recording
# =====================================================================================================================

def _step(model, s: State, c: Controls, dt: float, surface: Surface | None) -> State:
    """One step of the model; the flow carries the place along (18.3): the model moves through the water."""
    if surface is None:
        return model.step(s, c, dt, CALM)
    f = surface.flow(s.x, s.y, s.t)
    w = surface.wind(s.x, s.y, s.t)
    b = model.step(s, c, dt, Env(f, w))
    fx, fy = float(f[0]), float(f[1])
    if fx == 0.0 and fy == 0.0:
        return b
    return replace(b, x=b.x + fx * dt, y=b.y + fy * dt)


def _flags(model, s: State, c: Controls) -> int:
    back = s.own.get("reverse", s.u < -0.05)
    return ((REVERSE if back else 0) | (HOLD if s.own.get("hold") else 0) | (FINE if c.fine else 0)
            | (CANNOT_HOLD if s.own.get("cannot_hold") else 0))


def _applied(s: State, c: Controls) -> tuple:
    a = s.own.get("applied")
    return tuple(float(q) for q in a) if a is not None else c.axes()


class Recorder:
    """``tick(controls, dt)`` at every timer tick, whatever its length; ``state`` = where the thing is now. ``array()`` = the
    samples (n x 12, or 18 with ``EXTRA`` for a piloted kind and where there is a current). ``back(5)`` = go back 5 s."""

    def __init__(self, model, start: State | None = None, surface: Surface | None = None, hz: float = REC_HZ):
        self.model, self.surface = model, surface
        self.state = start or model.start(0.0, 0.0, 0.0)
        self.wide = model.follows == "piloted" or surface is not None
        self.dt_rec = 1.0 / number(hz, "The rows a second are a number above 0.", 1.0)
        self._t0 = self.state.t
        self._k = 0                                     # rows written: row k is at t0 + k / hz
        self._rows, self._states = [], []
        ax = model.axes.get("go")
        self._press = ax is not None and (ax["behaviour"] if isinstance(ax, dict) else ax.behaviour) == "lever"
        self._row(self.state, Controls())

    def _row(self, s: State, c: Controls) -> None:
        row = [self._k * self.dt_rec, s.x, s.y, s.heading, s.u, s.v, s.r, *c.axes(), _flags(self.model, s, c)]
        if self.wide:
            f = self.surface.flow(s.x, s.y, s.t) if self.surface is not None else (0.0, 0.0)
            row += [*_applied(s, c), float(f[0]), float(f[1])]
        self._rows.append(row)
        self._states.append(s)
        self._k += 1

    def tick(self, c: Controls, dt: float) -> State:
        dt = min(max(dt, 0.0), HITCH) if dt is not None and math.isfinite(dt) else 0.0
        if not math.isfinite(c.go + c.steer + c.side + c.spin + (c.wheel or 0.0)):      # a broken device: as if let go
            c = replace(c, wheel=None, **{n: v if math.isfinite(v) else 0.0
                                          for n, v in zip(("go", "steer", "side", "spin"), (c.go, c.steer, c.side, c.spin))})
        if dt <= 0.0:
            return self.state
        n = max(1, int(math.ceil(dt / SUB - 1e-9)))
        for j in range(n):
            a = self.state
            if j == 1 and c.stop and self._press:
                c = replace(c, stop=False)              # a press is one press, however long the tick
            b = _step(self.model, a, c, dt / n, self.surface)
            while self._t0 + self._k * self.dt_rec <= b.t + 1e-9:
                t = self._t0 + self._k * self.dt_rec
                f = min(max((t - a.t) / max(b.t - a.t, 1e-12), 0.0), 1.0)
                mix = [p + (q - p) * f for p, q in ((a.x, b.x), (a.y, b.y), (a.heading, b.heading), (a.u, b.u),
                                                    (a.v, b.v), (a.r, b.r))]
                self._row(State(*mix, t, b.own), c)
            self.state = b
        return self.state

    @property
    def seconds(self) -> float:
        return self.state.t - self._t0

    def back(self, seconds: float) -> tuple[State, Controls]:
        """Throws the last seconds away and goes on from there. Returns the state and the controls of that moment (put a
        lever back with ``ControlsMap.set``)."""
        k = int(math.floor(max(self.seconds - max(seconds, 0.0), 0.0) / self.dt_rec + 1e-6))
        k = min(k, len(self._rows) - 1)
        del self._rows[k + 1:], self._states[k + 1:]
        self._k = k + 1
        self.state = self._states[k]
        row = self._rows[k]
        return self.state, Controls(*row[COL["go"]:COL["spin"] + 1])

    @property
    def states(self) -> tuple:
        """The state at every row (a train's take is made from these: ``rail_hand.take``)."""
        return tuple(self._states)

    def array(self) -> np.ndarray:
        """The samples, rounded to what a project stores (``pack``): what is played is what was saved."""
        return packed(np.array(self._rows, float))


def play(model, events, seconds: float, start: State | None = None, surface: Surface | None = None, ticks=None,
         device=None, binding=None, on_tick=None) -> np.ndarray:
    """A scripted person: ``events`` = (t, "press" | "release", key) -> the samples. ``ticks`` = the timer's tick lengths,
    used round and round (None: an even 60 Hz) – for tests, the tour and the PC check."""
    cm = ControlsMap(model.axes, binding)
    rec = Recorder(model, start, surface)
    if start is not None:
        cm.set(dict(zip(("go",), (start.own.get("lever", 0.0),))))
    ev = sorted(events, key=lambda e: e[0])
    ticks = list(ticks) if ticks else [1.0 / 60.0]
    held, i, k, now = set(), 0, 0, 0.0
    while now < seconds - 1e-9:
        dt = min(ticks[k % len(ticks)], seconds - now)
        k += 1
        pressed = []
        while i < len(ev) and ev[i][0] <= now + 1e-9:
            if ev[i][1] == "press":
                held.add(ev[i][2])
                pressed.append(ev[i][2])
            else:
                held.discard(ev[i][2])
            i += 1
        now += max(dt, 0.0)
        c = cm.tick(held, pressed, device, dt)
        rec.tick(c, dt)
        if on_tick is not None:
            on_tick(rec, c)
    return rec.array()


def packed(samples: np.ndarray) -> np.ndarray:
    """The samples as a project keeps them: 32-bit numbers, the places counted from the first row (so a drive far from
    the origin keeps its tenths of a millimetre), the time from 0."""
    a = np.array(samples, float)
    if len(a) == 0:
        return a.reshape(0, a.shape[1] if a.ndim == 2 else len(COLUMNS))
    base = _base(a)
    return (a - base).astype(np.float32).astype(float) + base


def _base(a: np.ndarray) -> np.ndarray:
    b = np.zeros(a.shape[1])
    b[1:3] = np.round(a[0, 1:3], 3)
    return b


# =====================================================================================================================
# the editable form: Piece, Drive
# =====================================================================================================================

def clean_points(points, closed: bool = False, with_map: bool = False):
    """Path points as every curve needs them (18.12): one within 1 mm of the one before it is dropped, one that is not a
    number is refused, fewer than two different points too. ``with_map``: also which kept point each given one became."""
    try:
        P = np.asarray(points, float)
        P = P.reshape(len(P), -1)[:, :2] if len(P) else np.zeros((0, 2))
    except (TypeError, ValueError, OverflowError):
        raise ValueError("A path needs a list of points (x, y).") from None
    if len(P) and P.shape[1] != 2:
        raise ValueError("A path needs a list of points (x, y).")
    bad = ~np.isfinite(P).all(axis=1) if len(P) else np.zeros(0, bool)
    if bad.any():
        raise ValueError(f"Path point {int(np.argmax(bad)) + 1} is not a number – move or delete it.")
    keep, where = [], []
    for i in range(len(P)):
        if keep and math.hypot(P[i, 0] - P[keep[-1], 0], P[i, 1] - P[keep[-1], 1]) <= SAME_POINT:
            where.append(len(keep) - 1)
            continue
        keep.append(i)
        where.append(len(keep) - 1)
    if closed and len(keep) > 1 and math.hypot(*(P[keep[-1]] - P[keep[0]])) <= SAME_POINT:
        last = len(keep) - 1
        keep.pop()
        where = [w if w < last else last for w in where]            # the loop's end
    if len(keep) < 2:
        raise ValueError("A path needs at least two different points.")
    if closed and len(keep) < 3:
        raise ValueError("A loop needs at least three different points.")
    out = P[keep]
    return (out, np.array(where)) if with_map else out


@dataclass
class Piece:
    """One stretch of a drive. ``kind``: "drive" (along ``points``), "wait" (stands for ``seconds``), "spin" (turns on the spot:
    ``heading_keys`` = (seconds, angle from the heading it starts with)), or a kind a lane registered (``register_piece``).
    Keys along a path count in its points: 2.25 = a quarter of the way from the third point to the fourth."""
    points: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))
    kind: str = "drive"
    start_dir: tuple | None = None              # the way the curve leaves its first / reaches its last point
    end_dir: tuple | None = None
    reverse: bool = False
    closed: bool = False
    wait: float = 0.0                           # s, standing before it starts
    speed_keys: np.ndarray | None = None        # (at, m/s)
    heading_keys: np.ndarray | None = None      # (at, rad off the travel direction, + = nose to the left)
    seconds: float = 0.0                        # wait, spin
    hold: bool = True                           # wait, spin: holds its place (False: lies still and drifts)
    samples: np.ndarray | None = None           # the recording, until the piece is edited
    pull: tuple | None = None                   # how hard it was driven: sideways, speeding up, braking (m/s²), steering rate
    extra: dict = field(default_factory=dict)   # a lane's own (plain data), carried along

    @property
    def last(self) -> int:
        """The highest ``at``: the last point, on a loop the first one again."""
        return len(self.points) if self.closed else len(self.points) - 1


@dataclass
class Drive:
    kind: str
    preset: str = ""
    pieces: list = field(default_factory=list)
    made: str = "drawn"                         # or "driven"
    heading: float | None = None                # where it looks at first when the first piece has no path
    extra: dict = field(default_factory=dict)

    @property
    def as_driven(self) -> bool:
        """Nobody edited it: it plays exactly as recorded."""
        return bool(self.pieces) and all(p.samples is not None for p in self.pieces)


def drawn(kind: str, points, preset: str = "", **piece) -> Drive:
    """A path that was clicked -> a ``Drive`` of one piece (refused in words when it is no path)."""
    p = Piece(points=clean_points(points, piece.get("closed", False)), **piece)
    d = Drive(kind, preset, [p])
    check(d)
    return d


def _keys(keys, last: float, what: str, lo=None) -> np.ndarray | None:
    """Sorted, checked keys; two at one place: the later one counts."""
    if keys is None or (hasattr(keys, "__len__") and len(keys) == 0):
        return None
    try:
        k = np.asarray(keys, float).reshape(-1, 2)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"A {what} needs a place and a value.") from None
    if not np.isfinite(k).all():
        raise ValueError(f"A {what} is not a number – type it again or delete it.")
    if (k[:, 0] < -1e-9).any() or (k[:, 0] > last + 1e-9).any():
        raise ValueError(f"A {what} lies beside the path.")
    if lo is not None and (k[:, 1] < lo).any():
        raise ValueError(f"A {what} cannot be below 0 – to drive backwards, make the piece a reverse piece.")
    k = k[np.argsort(k[:, 0], kind="stable")]
    k[:, 0] = np.clip(k[:, 0], 0.0, last)
    return k[np.r_[np.diff(k[:, 0]) > 1e-9, True]]


def number(v, words: str, lo: float | None = None) -> float:
    """``v`` as a number, or a ValueError that says ``words``."""
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(words) from None
    if not math.isfinite(f) or (lo is not None and f < lo):
        raise ValueError(words)
    return f


def _place(xy) -> np.ndarray:
    try:
        q = np.asarray(xy, float)
    except (TypeError, ValueError, OverflowError):
        q = np.zeros(0)
    if q.shape != (2,) and q.shape != (3,) or not np.isfinite(q).all():
        raise ValueError("That place is not a point (x, y).")
    return q[:2]


def piece_of(drive: Drive, i: int) -> Piece:
    if isinstance(i, bool) or not isinstance(i, (int, np.integer)) or not 0 <= i < len(drive.pieces):
        raise ValueError("The drive has no such piece.")
    return drive.pieces[i]


def _point_of(p: Piece, j: int) -> None:
    if isinstance(j, bool) or not isinstance(j, (int, np.integer)) or not 0 <= j < len(p.points):
        raise ValueError("The path has no such point.")


def check(drive: Drive, model=None) -> None:
    """Refuses (ValueError, in words) what cannot be driven; tidies the keys in place."""
    for i, p in enumerate(drive.pieces):
        try:
            _check_piece(p, model)
        except ValueError as e:
            raise ValueError(str(e) if len(drive.pieces) == 1 else f"Piece {i + 1}: {e}") from None


def _check_piece(p: Piece, model=None) -> None:
    if not isinstance(p.kind, str):
        raise ValueError("A piece without a kind cannot be driven.")
    p.wait, p.seconds = (number(v, "A waiting time is a number of seconds, 0 or more.", 0.0) for v in (p.wait, p.seconds))
    p.reverse, p.closed, p.hold = bool(p.reverse), bool(p.closed), bool(p.hold)
    p.extra = p.extra if isinstance(p.extra, dict) else {}
    if p.pull is not None:
        p.pull = tuple(number(v, "How hard this piece was driven is not known.", 0.0) for v in np.ravel(p.pull))
    if p.kind != "drive" or not isinstance(p.points, np.ndarray):
        try:
            p.points = np.asarray(p.points if p.points is not None else np.zeros((0, 2)), float).reshape(-1, 2)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("A path needs a list of points (x, y).") from None
        if not np.isfinite(p.points).all() and p.kind != "drive":
            raise ValueError("The place it stands is not a point (x, y).")
    if p.kind == "drive":
        pts = clean_points(p.points, p.closed)
        for d in (p.start_dir, p.end_dir):
            if d is None:
                continue
            words = "The direction at an end of the path is not a direction."
            q = [number(v, words) for v in (d if isinstance(d, (tuple, list, np.ndarray)) else ())]
            if len(q) != 2 or math.hypot(*q) < 1e-9:
                raise ValueError(words)
        if len(pts) < 2:
            raise ValueError("A path needs at least two different points.")
        w = np.diff(np.vstack([pts, pts[:2]]) if p.closed else pts, axis=0)
        w /= np.hypot(w[:, 0], w[:, 1])[:, None]
        back = (w[1:] * w[:-1]).sum(1) < -math.cos(math.radians(1.0))
        if back.any():
            raise ValueError(f"The path turns straight back at point {(int(np.argmax(back)) + 1) % len(pts) + 1}: end it there and draw "
                             "the way back as the next piece.")
        p.speed_keys = _keys(p.speed_keys, p.last, "speed", 0.0)
        if p.speed_keys is not None:
            k = p.speed_keys
            if (k[(k[:, 0] > 1e-6) & (k[:, 0] < p.last - 1e-6), 1] <= 0.0).any():
                raise ValueError("To stop on the way, split the path there and give the next piece a waiting time.")
        p.heading_keys = _keys(p.heading_keys, p.last, "heading")
        if model is not None and p.heading_keys is not None and not _can_slide(model):
            raise ValueError(f"The {model.name} cannot drive at an angle to its path.")
        if model is not None and p.reverse and not model.limits(0.0).can_reverse:
            raise ValueError(f"The {model.name} cannot drive backwards.")
    elif p.kind == "spin":
        last = p.heading_keys[-1, 0] if p.heading_keys is not None and len(p.heading_keys) else 0.0
        p.heading_keys = _keys(p.heading_keys, max(p.seconds, last), "heading")
        if model is not None and not model.limits(0.0).can_spin:
            raise ValueError(f"The {model.name} cannot turn on the spot.")
    elif p.kind != "wait" and p.kind not in PIECES:
        raise ValueError(f"This app does not know the piece {p.kind!r} – a newer version made it.")


PIECES: dict = {}                               # a lane's own kinds of piece: kind -> plan function (``register_piece``)


def register_piece(kind: str, plan_fn) -> None:
    """A piece a lane adds, such as a boat that pushes on at a turbine (18.9). ``plan_fn(piece, ctx)`` gives rows as
    ``drive_plan.Rows`` (or is a generator that yields now and then and returns them)."""
    if kind in ("drive", "wait", "spin"):
        raise ValueError(f"{kind!r} is the core's own kind of piece")
    PIECES[kind] = plan_fn


# ---- the curve -------------------------------------------------------------------------------------------------------

class Curve:
    """The line through a piece's points (``core/path_c2.py``), by metres along it."""

    def __init__(self, points, start_dir=None, end_dir=None, closed: bool = False, step: float = 0.05):
        P, where = clean_points(points, closed, with_map=True)
        rough = float(np.sqrt((np.diff(P, axis=0) ** 2).sum(1)).sum())
        ln = path_c2.Line(P, max(step, rough / 100000.0), start_dir, end_dir, closed)
        self.closed, self.length = closed, ln.length
        self.xy, self.ss, self.kappa = ln.xy, ln.s, ln.k
        self.grid = ln.s                                          # as it was laid out, before anything was added
        self.dir = np.unwrap(np.arctan2(ln.t[:, 1], ln.t[:, 0]))
        knots = np.r_[ln.knot_s, ln.length] if closed and len(ln.knot_s) == len(P) else ln.knot_s
        self.knot_s = knots[where]
        if closed:
            self.knot_s = np.r_[self.knot_s, ln.length]
        self._at = np.arange(len(self.knot_s), dtype=float)
        turn, ds = np.diff(self.dir), np.maximum(np.diff(self.ss), 1e-9)
        sharp = np.nonzero(np.abs(turn) > 0.15)[0]
        if len(sharp):                                            # a bend smaller than the step: turned bit by bit all the same
            f = np.arange(1, 32) / 32.0
            self.insert((self.ss[sharp, None] + ds[sharp, None] * f).ravel(), (turn[sharp, None] / ds[sharp, None] * np.ones(31)).ravel())

    def insert(self, s, bend=None) -> None:
        """Dense points added at these metres (speed keys: the speed between two of them runs exactly)."""
        s = np.asarray(s, float)
        if bend is not None:
            i = np.searchsorted(self.ss, s)
            xy, d = self.point(s), self.heading(s)
            self.xy, self.dir = np.insert(self.xy, i, xy, axis=0), np.insert(self.dir, i, d)
            self.kappa, self.ss = np.insert(self.kappa, i, bend), np.insert(self.ss, i, s)
            return
        k = np.minimum(np.searchsorted(self.ss, s), len(self.ss) - 1)
        near = np.minimum(np.abs(self.ss[k] - s), np.abs(self.ss[np.maximum(k - 1, 0)] - s))
        s = np.unique(s[(s > 0.0) & (s < self.ss[-1]) & (near > 1e-6)])
        if len(s):
            i = np.searchsorted(self.ss, s)
            xy, d, k = self.point(s), self.heading(s), self.curvature(s)
            self.xy, self.dir = np.insert(self.xy, i, xy, axis=0), np.insert(self.dir, i, d)
            self.kappa, self.ss = np.insert(self.kappa, i, k), np.insert(self.ss, i, s)

    def at_to_s(self, at):
        return np.interp(at, self._at, self.knot_s)

    def s_to_at(self, s):
        return np.interp(s, self.knot_s, self._at)

    def point(self, s):
        s = np.asarray(s, float)
        return np.stack([np.interp(s, self.ss, self.xy[:, 0]), np.interp(s, self.ss, self.xy[:, 1])], -1)

    def heading(self, s):
        return np.interp(s, self.ss, self.dir)

    def curvature(self, s):
        return np.interp(s, self.ss, self.kappa)

    def locate(self, xy, near: float | None = None, window: float = 20.0) -> tuple[float, float]:
        """(m along, distance to the left) of the nearest point of the line, looked for within ``window`` m of ``near``."""
        i0, i1 = 0, len(self.ss)
        if near is not None:
            i0 = max(int(np.searchsorted(self.ss, near - window)) - 1, 0)
            i1 = min(int(np.searchsorted(self.ss, near + window)) + 1, i1)
        a = self.xy[i0:i1 - 1]
        ab = self.xy[i0 + 1:i1] - a
        px, py = float(xy[0]) - a[:, 0], float(xy[1]) - a[:, 1]
        n2 = ab[:, 0] * ab[:, 0] + ab[:, 1] * ab[:, 1]
        f = np.minimum(np.maximum((px * ab[:, 0] + py * ab[:, 1]) / np.where(n2 > 0, n2, 1.0), 0.0), 1.0)
        dx, dy = px - f * ab[:, 0], py - f * ab[:, 1]
        k = int(np.argmin(dx * dx + dy * dy))
        s = float(self.ss[i0 + k] + f[k] * (self.ss[i0 + k + 1] - self.ss[i0 + k]))
        left = ab[k, 0] * dy[k] - ab[k, 1] * dx[k]
        return s, math.copysign(math.hypot(dx[k], dy[k]), left)

    def too_tight(self, r_min: float) -> list:
        """The stretches (from m, to m, tightest radius) that bend tighter than ``r_min``."""
        return _tight(self.ss, self.kappa, r_min)


def _tight(ss, kappa, r_min: float) -> list:
    if r_min <= 0.0:
        return []
    bad = np.abs(kappa) > 1.0 / r_min
    if not bad.any():
        return []
    e = np.diff(np.r_[0, bad.astype(np.int8), 0])
    return [(float(ss[a]), float(ss[b - 1]), float(1.0 / np.abs(kappa[a:b]).max()))
            for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0])]


def curve_step(model) -> float:
    """How fine a kind's path is worked out (m): a hundredth of its turning circle, 2 … 5 cm; a ship 1 % of its length."""
    if model.follows == "piloted":
        return max(0.05, 0.01 * _of(model, "length"))
    r = model.limits(0.0).r_min
    return min(0.05, max(0.02, r / 100.0)) if r > 0 else 0.05


def curve_of(piece: Piece, model=None) -> Curve:
    return Curve(piece.points, piece.start_dir, piece.end_dir, piece.closed, curve_step(model) if model else 0.05)


# ---- editing: every function gives a new Drive; the piece that changes loses its recording ---------------------------

def edit(drive: Drive, i: int, **changes) -> Drive:
    """Piece ``i`` with other values (points, speed_keys, heading_keys, wait …). It follows the smoothed path from now on;
    the other pieces keep their recordings. Another waiting time alone leaves the way it was driven as it is."""
    p = piece_of(drive, i)
    pieces, a = list(drive.pieces), p.samples
    unknown = [k for k in changes if k not in Piece.__dataclass_fields__]
    if unknown:
        raise ValueError(f"A piece of a drive has no {unknown[0]!r}.")
    if a is not None and set(changes) == {"wait"}:
        changes["wait"] = number(changes["wait"], "A waiting time is a number of seconds, 0 or more.", 0.0)
        go = a[a[:, 0] > p.wait + 1e-6].copy()
        at = np.array([np.interp(p.wait, a[:, 0], a[:, c]) for c in range(a.shape[1])])
        go[:, 0] += changes["wait"] - p.wait
        at[0] = changes["wait"]
        first = a[:1].copy()
        a = np.vstack(([first] if changes["wait"] > 0.0 else []) + [at[None, :], go])
    else:
        a = None
    pieces[i] = replace(p, samples=a, **changes)
    out = replace(drive, pieces=pieces)
    check(out)
    return out


def _joined(drive: Drive, i: int, j: int) -> list:
    """The (piece, point) pairs that are one place with point ``j`` of piece ``i``: the end of a piece and the start of the
    next, over the turns and waits between them."""
    here = drive.pieces[i].points[j]
    out = [(i, j)]
    for step, mine in ((1, len(drive.pieces[i].points) - 1), (-1, 0)):
        if j != (0 if drive.pieces[i].closed else mine):          # (a loop ends where it starts)
            continue
        k = i + step
        while 0 <= k < len(drive.pieces):
            q = drive.pieces[k]
            if q.kind == "wait" and len(q.points) == 0:
                k += step
                continue
            if len(q.points) == 0:
                break
            m = 0 if step > 0 or q.closed else len(q.points) - 1
            if math.hypot(*(q.points[m] - here)) > 0.05:
                break
            out.append((k, m))
            if len(q.points) > 1:
                break
            k += step
    return out


def move_point(drive: Drive, i: int, j: int, xy) -> Drive:
    """Point ``j`` of piece ``i`` dragged to ``xy``; the end two pieces share moves for both. Keys keep their points."""
    _point_of(piece_of(drive, i), j)
    to = _place(xy)
    pieces = list(drive.pieces)
    for a, b in _joined(drive, i, j):
        pts = np.array(pieces[a].points, float)
        pts[b] = to
        pieces[a] = replace(pieces[a], points=pts, samples=None)
    out = replace(drive, pieces=pieces)
    check(out)
    return out


def _renumber(keys, f):
    if keys is None:
        return None
    k = np.array(keys, float)
    k[:, 0] = [f(a) for a in k[:, 0]]
    return k


def add_point(drive: Drive, i: int, at: float, xy=None) -> Drive:
    """A new point on the line at ``at`` (or at ``xy``). The keys stay where they are on the ground."""
    p = piece_of(drive, i)
    at = number(at, "That place is not on the path.")
    if p.kind != "drive" or not 0.0 <= at <= p.last:
        raise ValueError("That place is not on the path.")
    j = min(int(math.floor(at)), p.last - 1)
    f = at - j
    if j < 0 or not 1e-6 < f < 1.0 - 1e-6:
        raise ValueError("There is a point here already.")
    if xy is None:
        cv = curve_of(p)
        xy = cv.point(float(cv.at_to_s(at)))
    xy = _place(xy)
    pts = np.insert(np.asarray(p.points, float), j + 1, xy, axis=0)
    if min(math.hypot(*(pts[j] - xy)), math.hypot(*(pts[(j + 2) % len(pts)] - xy))) <= SAME_POINT:
        raise ValueError("There is a point here already.")

    def new(a):
        if a <= j:
            return a
        if a >= j + 1:
            return a + 1.0
        return j + (a - j) / f if a <= at else j + 1.0 + (a - at) / (1.0 - f)
    return edit(drive, i, points=pts, speed_keys=_renumber(p.speed_keys, new), heading_keys=_renumber(p.heading_keys, new))


def delete_point(drive: Drive, i: int, j: int) -> Drive:
    """Point ``j`` of piece ``i`` taken out. The keys beside it stay where they were as well as the new line allows; keys
    beyond a deleted end go with it."""
    p = piece_of(drive, i)
    _point_of(p, j)
    n = len(p.points)
    if n <= (3 if p.closed else 2):
        raise ValueError("A path needs at least two points – delete the whole piece instead." if not p.closed
                         else "A loop needs at least three points.")
    if len(_joined(drive, i, j)) > 1:
        raise ValueError("This point joins two pieces of the drive – drag it instead.")
    cv = curve_of(p)
    pts = np.delete(np.asarray(p.points, float), j, axis=0)
    end = not p.closed and j in (0, n - 1)
    changes = {"points": pts}
    if end:
        changes["start_dir" if j == 0 else "end_dir"] = None

    def new(a):
        if j == 0 and not p.closed:
            return a - 1.0
        if end:
            return a
        lo, hi = j - 1.0, j + 1.0
        if j == 0:                                              # a loop's first point: its neighbours close the gap
            return max(a - 1.0, 0.0)
        if a <= lo:
            return a
        if a >= hi:
            return a - 1.0
        s0, s1, s = (float(q) for q in cv.at_to_s([lo, hi, a]))
        return lo + (s - s0) / max(s1 - s0, 1e-9)
    for name in ("speed_keys", "heading_keys"):
        k = _renumber(getattr(p, name), new)
        if k is not None:
            k = k[(k[:, 0] >= -1e-9) & (k[:, 0] <= len(pts) - (0 if p.closed else 1) + 1e-9)]
        changes[name] = k if k is not None and len(k) else None
    return edit(drive, i, **changes)


# ---- storing ---------------------------------------------------------------------------------------------------------

def to_data(drive: Drive) -> dict:
    """The drive as plain data (what a project stores: the user's work, nothing that can be worked out again)."""
    def arr(a):
        return None if a is None else [[float(v) for v in row] for row in np.asarray(a, float)]

    def rec(a):
        if a is None:
            return None
        base = _base(a)
        raw = (np.asarray(a, float) - base).astype("<f4").tobytes()
        return {"origin": [float(base[1]), float(base[2])], "columns": int(a.shape[1]),
                "z": base64.b64encode(zlib.compress(raw, 6)).decode("ascii")}
    out = []
    for p in drive.pieces:
        q = {"kind": p.kind, "points": arr(p.points)}
        for name in ("start_dir", "end_dir", "pull"):
            v = getattr(p, name)
            if v is not None:
                q[name] = [float(c) for c in v]
        for name in ("speed_keys", "heading_keys"):
            if getattr(p, name) is not None:
                q[name] = arr(getattr(p, name))
        for name, std in (("reverse", False), ("closed", False), ("wait", 0.0), ("seconds", 0.0), ("hold", True)):
            if getattr(p, name) != std:
                q[name] = type(std)(getattr(p, name))
        if p.samples is not None:
            q["samples"] = rec(p.samples)
        if p.extra:
            q["extra"] = p.extra
        out.append(q)
    d = {"format": FORMAT, "kind": drive.kind, "preset": drive.preset, "made": drive.made, "pieces": out}
    if drive.heading is not None:
        d["heading"] = float(drive.heading)
    if drive.extra:
        d["extra"] = drive.extra
    return d


def from_data(data: dict) -> Drive:
    """What ``to_data`` wrote. A recording that cannot be read is left out: the piece then follows its smoothed path. Anything
    else that is damaged is refused in words."""
    damaged = "This drive cannot be read: its data is damaged."
    if not isinstance(data, dict):
        raise ValueError(damaged)
    if number(data.get("format"), damaged, 1.0) > FORMAT:
        raise ValueError("This drive was made with a newer version of the app.")

    def rec(q):
        try:
            a = np.frombuffer(zlib.decompress(base64.b64decode(q["z"])), "<f4").reshape(-1, int(q["columns"])).astype(float)
            if a.shape[1] < len(COLUMNS) or len(a) < 2 or not np.isfinite(a).all():
                return None
            base = np.zeros(a.shape[1])
            base[1:3] = q["origin"]
            return a + base if np.isfinite(base).all() else None
        except (KeyError, TypeError, ValueError, IndexError, OverflowError, zlib.error):
            return None

    def piece(q):
        kw = {n: tuple(float(v) for v in q[n]) for n in ("start_dir", "end_dir", "pull") if q.get(n) is not None}
        kw.update({n: np.array(q[n], float).reshape(-1, 2) for n in ("speed_keys", "heading_keys") if q.get(n)})
        kw.update({n: q[n] for n in ("reverse", "closed", "wait", "seconds", "hold", "extra") if n in q})
        return Piece(points=np.array(q.get("points") or np.zeros((0, 2)), float).reshape(-1, 2), kind=q.get("kind", "drive"),
                     samples=rec(q["samples"]) if q.get("samples") else None, **kw)
    try:
        pieces = [piece(q) for q in (data.get("pieces") or [])]
        texts = [str(data.get(k) or std) for k, std in (("kind", ""), ("preset", ""), ("made", "drawn"))]
    except (AttributeError, KeyError, TypeError, ValueError, IndexError, OverflowError):
        raise ValueError(damaged) from None
    h, extra = data.get("heading"), data.get("extra")
    d = Drive(texts[0], texts[1], pieces, texts[2], None if h is None else number(h, damaged), extra if isinstance(extra, dict) else {})
    check(d)
    return d
