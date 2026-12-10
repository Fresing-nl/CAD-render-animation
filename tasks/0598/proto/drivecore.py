"""Study 0598 – the shared drive / path core as a prototype (no Blender). The interface is ``tasks/0598/DRIVE-API.md``.

One tool for everything that drives: a **motion model** and a **controls map** per kind plug in here; the recorder,
the editable form (path points + speed keys + heading keys off the path), ``fit`` (a recording -> that form),
``plan`` (that form -> a track per frame = the real line) and ``redrive`` (record over a stretch) know no kind.

Kinds in this file (the Vehicles lane's): car / truck (front steer), forklift (rear steer), crane on wheels (crab
steering on the ``side`` axis), tracked (skid steer, spins on the spot). The vessel (the Sea lane's, study 0597) is
0312's three-way model wrapped as a ``Model`` in ``VesselModel`` – only to prove one recorder serves both.

Built on 0306's ``drive.py`` (the car's live model, the reduce-to-few-points fit) and 0312's ``drive.py``.
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field, replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import ride as R                                   # noqa: E402  (spline_c2: the C2 curve of 0306)

V_FLOOR = 0.05                                     # m/s: a planned thing never stands still on its path
REC_HZ = 30.0
SUB = 0.02                                         # s: the longest model step
KNOT = 0.514444


# =====================================================================================================================
# the curve through the points (DRIVE-API 7) – one class hides which kind it is
# =====================================================================================================================

class Curve:
    """A smooth curve through ``points`` (n x 2). ``at`` = a place counted in path points (index + share of the way
    to the next point); ``s`` = metres along. Dense every ``ds``."""

    def __init__(self, points, start_dir=None, end_dir=None, kind: str = "c2", ds: float = 0.05):
        P = np.asarray(points, float)[:, :2]
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]
        P = P[keep]
        self.points = P
        self.kind = kind
        n = len(P)
        gaps = np.linalg.norm(np.diff(P, axis=0), axis=1)
        per = max(8, int(math.ceil(gaps.max() / 0.02))) if n > 1 else 8        # dense points per span
        if kind == "c2":
            dense = R.spline_c2(P, per, start_dir, end_dir)
        elif kind == "catmull":
            from fresing_render.core import camera_path as CP
            P3 = np.column_stack([P, np.zeros(n)])
            a = P3[0] - (P3[1] - P3[0]) if start_dir is None else P3[0] - gaps[0] * np.r_[start_dir[:2], 0.0]
            b = P3[-1] + (P3[-1] - P3[-2]) if end_dir is None else P3[-1] + gaps[-1] * np.r_[end_dir[:2], 0.0]
            E = np.vstack([a, P3, b])
            pcs = [CP._catmull_rom(E[i], E[i + 1], E[i + 2], E[i + 3], per) for i in range(n - 1)]
            dense = np.vstack([pcs[0]] + [q[1:] for q in pcs[1:]])[:, :2]
        else:
            raise ValueError(kind)
        along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
        self.knot_s = along[::per][:n]                 # metres along at every path point
        self.length = float(along[-1])
        m = max(int(self.length / ds), 8)
        self.ss = np.linspace(0.0, self.length, m + 1)
        self.xy = np.column_stack([np.interp(self.ss, along, dense[:, 0]), np.interp(self.ss, along, dense[:, 1])])
        t = np.gradient(self.xy, self.ss, axis=0)
        self.heading = np.unwrap(np.arctan2(t[:, 1], t[:, 0]))
        self.kappa = np.gradient(self.heading, self.ss)

    def at_to_s(self, at):
        at = np.clip(np.asarray(at, float), 0.0, len(self.knot_s) - 1)
        return np.interp(at, np.arange(len(self.knot_s)), self.knot_s)

    def s_to_at(self, s):
        return np.interp(np.asarray(s, float), self.knot_s, np.arange(len(self.knot_s)))

    def point(self, s):
        s = np.asarray(s, float)
        return np.column_stack([np.interp(s, self.ss, self.xy[:, 0]), np.interp(s, self.ss, self.xy[:, 1])])

    def head(self, s):
        return np.interp(np.asarray(s, float), self.ss, self.heading)

    def curv(self, s):
        return np.interp(np.asarray(s, float), self.ss, self.kappa)

    def locate(self, xy, near=None, window: float = 8.0):
        """s of the nearest curve point (searched within ``window`` m of ``near`` when given)."""
        if near is None:
            i0, i1 = 0, len(self.ss)
        else:
            i0 = max(int((near - window) / self.length * (len(self.ss) - 1)), 0)
            i1 = min(int((near + window) / self.length * (len(self.ss) - 1)) + 2, len(self.ss))
        d = np.hypot(self.xy[i0:i1, 0] - xy[0], self.xy[i0:i1, 1] - xy[1])
        k = int(np.argmin(d))
        return float(self.ss[i0 + k]), float(d[k])

    def too_tight(self, r_min: float):
        """Stretches (s0, s1, tightest radius) that turn tighter than ``r_min``."""
        if r_min <= 0:
            return []
        bad = np.abs(self.kappa) > 1.0 / r_min
        out, i, n = [], 0, len(bad)
        while i < n:
            if bad[i]:
                j = i
                while j + 1 < n and bad[j + 1]:
                    j += 1
                if self.ss[j] - self.ss[i] > 0.15:
                    out.append((float(self.ss[i]), float(self.ss[j]), float(1.0 / np.abs(self.kappa[i:j + 1]).max())))
                i = j + 1
            else:
                i += 1
        return out


# =====================================================================================================================
# controls (DRIVE-API 5)
# =====================================================================================================================

@dataclass
class Controls:
    go: float = 0.0
    steer: float = 0.0
    side: float = 0.0
    spin: float = 0.0
    stop: bool = False
    fine: bool = False
    analog: bool = False          # steer comes from a stick (the model filters it lightly instead of rate-limiting)


@dataclass
class Axis:
    behaviour: str                # "pedal" | "lever" | "return" | "hold"
    on: float = 4.0               # 1/s towards the key's side while held
    off: float = 6.0              # 1/s back when let go (pedal, return, hold)
    notch: float = 0.1            # lever: one press
    held: float = 0.4             # lever: per second while held


KEYS = {"go": ("UP", "DOWN"), "steer": ("LEFT", "RIGHT"), "side": ("Q", "E"), "spin": ("A", "D")}


class ControlsMap:
    """What is held -> the four axes, by each axis' behaviour for this kind. Pure: a test plays (t, press / release,
    key) like a person at the keyboard."""

    def __init__(self, axes: dict):
        self.axes = axes
        self.down = set()
        self.value = {a: 0.0 for a in axes}

    def press(self, key: str):
        for a, ax in self.axes.items():
            if ax.behaviour == "lever" and key in KEYS[a]:
                sign = 1.0 if key == KEYS[a][0] else -1.0
                self.value[a] = float(np.clip(round(self.value[a] + sign * ax.notch, 3), -1, 1))
        if key == "SPACE":
            for a, ax in self.axes.items():
                if ax.behaviour == "lever":
                    self.value[a] = 0.0
        self.down.add(key)

    def release(self, key: str):
        self.down.discard(key)

    def tick(self, dt: float, pad=None) -> Controls:
        fine = 0.5 if "SHIFT" in self.down else 1.0
        for a, ax in self.axes.items():
            plus, minus = KEYS[a]
            want = ((plus in self.down) - (minus in self.down))
            v = self.value[a]
            if ax.behaviour == "lever":
                v = float(np.clip(v + want * ax.held * fine * dt, -1, 1))
            else:
                target = want * fine
                rate = ax.on if want else ax.off
                v += float(np.clip(target - v, -rate * dt, rate * dt))
            self.value[a] = v
        c = Controls(stop="SPACE" in self.down, fine="SHIFT" in self.down,
                     **{a: self.value.get(a, 0.0) for a in KEYS})
        if pad is not None:                         # a controller gives the axes directly
            for a in KEYS:
                if a in self.axes and a in pad:
                    setattr(c, a, float(pad[a]))
            c.analog = True
        return c


def play(model, events, seconds: float, start=None, hz_ticks=None, rng=None):
    """A scripted person: events (t, "press" | "release", key) -> the recorder's samples. ``hz_ticks``: irregular
    timer ticks (a list of dt) as Blender gives them; none = even 60 Hz."""
    cm = ControlsMap(model.axes)
    rec = Recorder(model, start=start)
    ev = sorted(events)
    i, t = 0, 0.0
    ticks = hz_ticks if hz_ticks is not None else [1 / 60.0] * int(round(seconds * 60))
    for dt in ticks:
        t += dt
        while i < len(ev) and ev[i][0] <= t:
            (cm.press if ev[i][1] == "press" else cm.release)(ev[i][2])
            i += 1
        rec.tick(cm.tick(dt), dt)
    return rec.array()


# =====================================================================================================================
# the model protocol (DRIVE-API 6) and the Vehicles lane's kinds
# =====================================================================================================================

@dataclass
class State:
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0
    u: float = 0.0
    v: float = 0.0
    r: float = 0.0
    t: float = 0.0
    own: dict = field(default_factory=dict)


@dataclass
class Limits:
    r_min: float = 0.0
    yaw_max: float = 0.0
    steer_rate: float = 0.0       # how fast curvature may change, 1/(m s); 0 = no limit
    acc: float = 1.5
    dec: float = 2.5
    a_lat: float = 2.5            # comfortable sideways pull in a bend, m/s2 (times the surface's grip)
    u_max: float = 10.0
    u_reverse: float = 2.5
    v_side: float = 0.0
    can_spin: bool = False
    can_reverse: bool = True
    can_hold: bool = False


class WheeledModel:
    """A kinematic bicycle on the reference axle's middle (it never slides sideways): car, truck, forklift (the
    steered axle behind the reference), a crane on wheels (``crab``: the ``side`` axis turns every wheel the same way,
    so the machine moves at an angle without turning)."""

    follows = "exact"
    speed_unit = "km/h"

    def __init__(self, veh, kind="car", rear_steer=False, crab_max=0.0, name=None):
        self.veh, self.kind, self.rear_steer, self.crab_max = veh, kind, rear_steer, crab_max
        self.name = name or veh.name
        self.L = veh.wheelbase
        self.reference = (0.0 if rear_steer else -veh.wheelbase, 0.0, 0.0)   # in the vehicle frame (origin: front axle)
        self.axes = {"go": Axis("pedal", on=3.0, off=5.0),
                     "steer": Axis("return", on=1 / 1.3, off=1 / 0.8)}
        if crab_max > 0:
            self.axes["side"] = Axis("hold", on=1.5, off=1.5)
        tr = veh.axles[0].track
        self.steer_mid = math.atan(self.L / (self.L / math.tan(veh.max_steer) + tr / 2))   # the bicycle's full lock

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, own={"steer": 0.0, "reverse": u < 0, "still": 0.0, "crab": 0.0})

    def limits(self, u: float = 0.0) -> Limits:
        v = self.veh
        return Limits(r_min=self.L / math.tan(self.steer_mid), yaw_max=abs(u) * math.tan(self.steer_mid) / self.L,
                      steer_rate=(self.steer_mid / 1.3) / self.L,       # full lock in 1.3 s
                      acc=v.a_acc, dec=v.a_brake, a_lat=v.a_lat, u_max=v.v_max, u_reverse=2.5,
                      v_side=0.0, can_spin=False, can_reverse=True)

    def _lock_at(self, u: float) -> float:
        return self.steer_mid / (1.0 + (abs(u) / 9.0) ** 2)             # less lock at speed (keys)

    def step(self, s: State, c: Controls, dt: float) -> State:
        veh, o = self.veh, dict(s.own)
        thr, brk = max(c.go, 0.0), max(-c.go, 0.0)
        if c.stop:
            thr, brk = (0.0, 1.0) if not o["reverse"] else (1.0, 0.0)
        acc = (-veh.a_acc * 0.6 * brk + veh.a_brake * thr) if o["reverse"] else (veh.a_acc * thr - veh.a_brake * brk)
        u = s.u + (acc - (0.03 * s.u + 0.0004 * s.u * abs(s.u))) * dt
        if (not o["reverse"] and s.u >= 0 > u) or (o["reverse"] and s.u <= 0 < u):
            u = 0.0
        u = float(np.clip(u, -2.5, veh.v_max))
        if abs(u) < 0.05:
            o["still"] += dt
            if o["still"] > 0.35 and not c.stop:
                if not o["reverse"] and brk > 0.5 and thr < 0.1:
                    o["reverse"] = True
                elif o["reverse"] and thr > 0.5 and brk < 0.1:
                    o["reverse"] = False
        else:
            o["still"] = 0.0
        lim = self._lock_at(u)
        if c.analog:
            o["steer"] += (c.steer * lim - o["steer"]) * (1.0 - math.exp(-dt / 0.08))
        else:
            o["steer"] = c.steer * self.steer_mid                         # the map already rate-limits the keys
        o["steer"] = float(np.clip(o["steer"], -lim, lim))
        o["crab"] = c.side * self.crab_max
        r = u * math.tan(o["steer"]) / self.L
        h = s.heading + r * dt
        d = h + o["crab"]                                                 # crab: moves at an angle to its heading
        return State(s.x + u * math.cos(d) * dt, s.y + u * math.sin(d) * dt, h, u, u * math.tan(o["crab"]) * 0.0, r,
                     s.t + dt, o)


class TrackedModel:
    """Skid steer: two tracks. ``go`` is a lever that stays, ``steer`` slows one track, ``spin`` runs them against each
    other (a turn on the spot)."""

    follows = "exact"
    speed_unit = "km/h"
    kind = "tracked"

    def __init__(self, name="Test crawler", gauge=4.2, u_max=0.4, acc=0.15, spin_rate=math.radians(6.0)):
        self.name, self.gauge, self.u_max, self.acc, self.spin_rate = name, gauge, u_max, acc, spin_rate
        self.reference = (0.0, 0.0, 0.0)
        self.axes = {"go": Axis("lever"), "steer": Axis("return", on=1.0, off=1.5), "spin": Axis("hold", on=2, off=3)}

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u, own={})

    def limits(self, u: float = 0.0) -> Limits:
        return Limits(r_min=0.0, yaw_max=self.spin_rate, steer_rate=0.0, acc=self.acc, dec=self.acc * 2, a_lat=0.5,
                      u_max=self.u_max, u_reverse=self.u_max, can_spin=True)

    def step(self, s: State, c: Controls, dt: float) -> State:
        target = 0.0 if c.stop else c.go * self.u_max
        u = s.u + float(np.clip(target - s.u, -2 * self.acc * dt, self.acc * dt if target * s.u >= 0 else 2 * self.acc * dt))
        r_cmd = c.steer * min(self.spin_rate, 2 * abs(u) / self.gauge + 0.0) + c.spin * self.spin_rate
        r = s.r + (r_cmd - s.r) * min(dt / 0.4, 1.0)
        h = s.heading + r * dt
        return State(s.x + u * math.cos(h) * dt, s.y + u * math.sin(h) * dt, h, u, 0.0, r, s.t + dt, {})


class VesselModel:
    """0312's three-way vessel behind the interface (the Sea lane's part; here only to prove one tool serves both)."""

    follows = "piloted"
    speed_unit = "kn"
    kind = "vessel"

    def __init__(self, preset):
        from vessels_0312 import drive as VD
        self.VD, self.p = VD, preset
        self.m = VD.Model.of(preset)
        self.name = preset.name if hasattr(preset, "name") else str(preset)
        self.reference = (0.0, 0.0, 0.0)
        self.axes = {"go": Axis("lever"), "steer": Axis("return", on=2.0, off=1.0)}
        if self.m.v_side > 0:
            self.axes["side"] = Axis("hold", on=2, off=2)
        if self.m.spin > 0:
            self.axes["spin"] = Axis("hold", on=2, off=2)

    def start(self, x, y, heading, u=0.0) -> State:
        return State(x, y, heading, u)

    def limits(self, u: float = 0.0) -> Limits:
        m = self.m
        brake = m.a * m.u_cruise ** 2 * 0.35
        return Limits(r_min=m.r_min, yaw_max=m.yaw_rate_max(u), acc=m.a * m.u_top ** 2 * 0.5, dec=brake,
                      a_lat=1e9, u_max=m.u_top, u_reverse=0.6 * m.u_top, v_side=m.v_side, can_spin=m.spin > 0,
                      can_hold=m.spin > 0)

    def step(self, s: State, c: Controls, dt: float) -> State:
        VD = self.VD
        go = 0.0 if c.stop else c.go
        q = VD.step(self.m, VD.State(s.x, s.y, s.heading, s.u, s.v, s.r, s.t), go, c.steer, c.side, c.spin, dt)
        return State(q.x, q.y, q.psi, q.u, q.v, q.r, q.t, {})

    def pilot(self, s: State, tgt: dict) -> Controls:
        """Line-of-sight steering to the look-ahead point; helm and thrusters share the yaw rate (0312's follower)."""
        m = self.m
        want = math.atan2(tgt["look"][1] - s.y, tgt["look"][0] - s.x)
        err = (want - s.heading + math.pi) % (2 * math.pi) - math.pi
        r_need = 1.6 * err
        helm_rate = abs(s.u) / m.r_min
        helm = float(np.clip(r_need / max(helm_rate, 1e-6), -1, 1)) if helm_rate > 1e-4 else 0.0
        rest = r_need - helm * helm_rate
        spin = float(np.clip(rest / max(m.spin * m._spin_share(s.u), 1e-6), -1, 1)) if m.spin > 0 else 0.0
        u_t = tgt["speed"]
        if abs(err) > math.radians(60) and m.spin <= 0:
            u_t = min(u_t, 0.5 * m.u_cruise)
        lever = float(np.clip((u_t / m.u_top) ** 2 * math.copysign(1, u_t) + 0.8 * (u_t - s.u) / m.u_top, -1, 1))
        return Controls(go=lever, steer=helm, spin=spin)

    look_ahead = property(lambda self: max(1.2 * self.m.length, 15.0))


# =====================================================================================================================
# recorder (DRIVE-API 4, 10)
# =====================================================================================================================

COLS = ("t", "x", "y", "heading", "u", "v", "r", "go", "steer", "side", "spin", "flags")


class Recorder:
    """Takes the timer's ticks (any dt), steps the model in sub-steps of at most 20 ms and writes a sample every
    1/30 s of the MODEL's clock (interpolated between sub-steps), so the samples are even whatever the view does."""

    def __init__(self, model, start: State | None = None, hz: float = REC_HZ):
        self.model = model
        self.s = start or model.start(0.0, 0.0, 0.0)
        self.dt_rec = 1.0 / hz
        self.next_t = self.s.t
        self.rows = []
        self._row(self.s, Controls(), self.s.t)
        self.next_t += self.dt_rec

    def _row(self, s, c, t):
        flags = (1 if s.own.get("reverse") else 0) | (2 if c.stop else 0) | (4 if c.fine else 0)
        self.rows.append((t, s.x, s.y, s.heading, s.u, s.v, s.r, c.go, c.steer, c.side, c.spin, flags))

    def tick(self, c: Controls, dt: float) -> State:
        dt = min(max(dt, 0.0), 0.5)                    # a hitch over 0.5 s is not caught up
        k = max(1, int(math.ceil(dt / SUB)))
        for _ in range(k):
            a = self.s
            b = self.model.step(a, c, dt / k)
            while self.next_t <= b.t + 1e-12:
                f = (self.next_t - a.t) / max(b.t - a.t, 1e-12)
                m = State(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.heading + (b.heading - a.heading) * f,
                          a.u + (b.u - a.u) * f, a.v + (b.v - a.v) * f, a.r + (b.r - a.r) * f, self.next_t, b.own)
                self._row(m, c, self.next_t)
                self.next_t += self.dt_rec
            self.s = b
        return self.s

    def array(self) -> np.ndarray:
        return np.array(self.rows, np.float32).astype(float)


# =====================================================================================================================
# the editable form (DRIVE-API 7)
# =====================================================================================================================

@dataclass
class Piece:
    points: np.ndarray
    start_dir: tuple | None = None
    end_dir: tuple | None = None
    reverse: bool = False
    wait: float = 0.0
    speed_keys: np.ndarray | None = None        # (at, m/s)
    heading_keys: np.ndarray | None = None      # (at, rad off the path's direction)
    samples: np.ndarray | None = None           # the raw recording, kept until the piece is edited
    max_dev: float = 0.0
    mean_dev: float = 0.0
    driven_length: float = 0.0

    def curve(self, kind="c2") -> Curve:
        return Curve(self.points, self.start_dir, self.end_dir, kind=kind)


@dataclass
class Drive:
    kind: str
    preset: str
    pieces: list
    made: str = "drawn"
    curve: str = "c2"
    recording: np.ndarray | None = None         # the whole take, while no piece of it has been edited


def stored_bytes(drive: Drive, with_samples: bool = True) -> int:
    """What a project would store for a drive (float32)."""
    n = 0
    for p in drive.pieces:
        n += p.points.size * 4 + 4 * 4 + 8
        n += 0 if p.speed_keys is None else p.speed_keys.size * 4
        n += 0 if p.heading_keys is None else p.heading_keys.size * 4
        if with_samples and p.samples is not None:
            n += p.samples.shape[0] * len(COLS) * 4
    return n


# =====================================================================================================================
# fit: a recording -> a Drive (DRIVE-API 11)
# =====================================================================================================================

def _smooth(a: np.ndarray, sigma_pts: float) -> np.ndarray:
    if sigma_pts <= 0 or len(a) < 5:
        return a.copy()
    r = int(3 * sigma_pts)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma_pts) ** 2)
    k /= k.sum()
    pad = np.concatenate([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)])
    out = np.stack([np.convolve(pad[:, j], k, mode="valid") for j in range(a.shape[1])], -1)
    out[0], out[-1] = a[0], a[-1]
    return out


def deviation(curve: Curve, pts: np.ndarray) -> np.ndarray:
    """Distance of each point (in order along the drive) from the curve."""
    rx = curve.xy
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    guess = np.round(s / max(s[-1], 1e-9) * (len(rx) - 1)).astype(int)
    w = max(40, int(0.02 * len(rx)))
    idx = np.clip(guess[:, None] + np.arange(-w, w + 1)[None, :], 0, len(rx) - 1)
    return np.linalg.norm(rx[idx] - pts[:, None, :], axis=-1).min(axis=1)


def reduce_path(xy, tol, r_min=0.0, gap=1.0, ends=(None, None), kind="c2", first=25.0, max_points=400):
    """Few points (worst first, per stretch) whose curve stays within ``tol`` of the line ``xy`` and, with ``r_min``,
    never turns tighter than the thing can. Returns (points, deviations)."""
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    keep = [0, len(xy) - 1]
    n0 = max(int(s[-1] / first), 1)
    for k in range(1, n0):
        keep.append(int(np.searchsorted(s, s[-1] * k / n0)))
    keep = sorted(set(keep))
    while True:
        cv = Curve(xy[keep], ends[0], ends[1], kind=kind, ds=max(0.05, s[-1] / 20000))
        dev = deviation(cv, xy)
        tight = [int(np.argmin(np.abs(s - 0.5 * (a + b)))) for a, b, _ in cv.too_tight(r_min)] if r_min > 0 else []
        if (dev.max() <= tol and not tight) or len(keep) >= max_points:
            return xy[keep], dev
        add = []
        for a, b in zip(keep[:-1], keep[1:]):
            ok = np.nonzero((s > s[a] + gap) & (s < s[b] - gap))[0]
            if len(ok):
                k = int(ok[np.argmax(dev[ok])])
                if dev[k] > tol:
                    add.append(k)
                    continue
            near = [t for t in tight if s[a] <= s[t] <= s[b]]
            if near:
                ok = np.nonzero((s > s[a] + gap / 3) & (s < s[b] - gap / 3))[0]
                if len(ok):
                    add.append(int(ok[np.argmin(np.abs(s[ok] - s[near[0]]))]))
        if not add:
            return xy[keep], dev
        keep = sorted(set(keep + add))


def reduce_keys(x: np.ndarray, v: np.ndarray, tol: float) -> np.ndarray:
    """Few (x, value) keys whose straight lines stay within ``tol`` (Douglas–Peucker, no recursion)."""
    keep = {0, len(v) - 1}
    stack = [(0, len(v) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        lin = v[i] + (v[j] - v[i]) * (x[i:j + 1] - x[i]) / max(x[j] - x[i], 1e-12)
        e = np.abs(v[i:j + 1] - lin)
        k = int(np.argmax(e))
        if e[k] > tol:
            keep.add(i + k)
            stack += [(i, i + k), (i + k, j)]
    idx = sorted(keep)
    return np.column_stack([x[idx], v[idx]])


def fit(samples: np.ndarray, model, tol: float | None = None, kind: str = "c2", keep_samples: bool = True):
    """The recorder's samples -> a Drive (pieces of few points + speed keys + heading keys) and a report."""
    lim = model.limits(0.0)
    vessel = model.follows == "piloted"
    length = getattr(getattr(model, "m", None), "length", None)
    if tol is None:
        tol = max(0.5, 0.03 * length) if vessel else (0.05 if model.kind in ("car", "forklift") else 0.10)
    step = 0.10 if not vessel else max(0.10, 0.01 * length)
    v_tol = max(0.02 * lim.u_max, 0.02)                 # 2 % of the top speed
    t, x, y, h = samples[:, 0], samples[:, 1], samples[:, 2], np.unwrap(samples[:, 3])
    u, vv = samples[:, 4], samples[:, 5]
    sp = np.hypot(u, vv)
    sign = np.where(u > 0.05, 1, np.where(u < -0.05, -1, 0))
    if vessel:                                        # a vessel sliding sideways is moving too
        sign = np.where(sp > 0.05, np.where(u < -0.05, -1, 1), 0)
    pieces, report = [], []
    i, n, last_end = 0, len(t), 0.0
    while i < n:
        while i < n and sign[i] == 0:
            i += 1
        if i >= n:
            break
        j = i
        while j < n and (sign[j] == sign[i] or (sign[j] == 0 and j + 1 < n and sign[j + 1] == sign[i])):
            j += 1
        seg = slice(max(i - 1, 0), min(j + 1, n))
        xy = np.column_stack([x[seg], y[seg]])
        s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
        if s[-1] < 0.3:
            i = j
            continue
        m = max(int(s[-1] / step), 2)
        ss = np.linspace(0, s[-1], m + 1)
        rs = np.column_stack([np.interp(ss, s, xy[:, 0]), np.interp(ss, s, xy[:, 1])])
        rs = _smooth(rs, 0.4 / step if not vessel else 2.0)

        def unit(q):
            return tuple(q / max(np.linalg.norm(q), 1e-9))
        k = max(int(0.3 / step), 1)
        ends = (unit(rs[min(k, len(rs) - 1)] - rs[0]), unit(rs[-1] - rs[max(len(rs) - 1 - k, 0)]))
        gap = 1.0 if not vessel else max(1.0, 0.15 * length)
        pts, dev = reduce_path(rs, tol, r_min=0.0 if vessel else lim.r_min, gap=gap, ends=ends, kind=kind,
                               first=25.0 if not vessel else max(25.0, 8 * length))
        cv = Curve(pts, ends[0], ends[1], kind=kind)
        # keys live at "at" (path points); the driven line's share of the way maps onto the curve's length
        s_on = ss / s[-1] * cv.length
        at = cv.s_to_at(s_on)
        vs = _smooth(np.interp(ss, s, sp[seg])[:, None], 0.3 / step)[:, 0]
        vs[0] = sp[seg][0]
        vs[-1] = sp[seg][-1]
        sk = reduce_speed_keys(s_on, vs, v_tol)
        moving = float(t[seg.stop - 1] - t[seg.start])
        for _ in range(3):                             # the piece takes as long as it was driven
            took = float(np.sum(np.diff(s_on) / np.maximum(0.5 * (keys_speed(sk[:, 0], sk[:, 1], s_on)[1:]
                                                                 + keys_speed(sk[:, 0], sk[:, 1], s_on)[:-1]), V_FLOOR)))
            sk[:, 1] *= took / max(moving, 1e-6)
        sk[:, 0] = cv.s_to_at(sk[:, 0])
        hk = None
        if "side" in model.axes or "spin" in model.axes:
            off = np.interp(ss, s, h[seg]) - cv.head(s_on) - (math.pi if sign[i] < 0 else 0.0)
            off = (off + math.pi) % (2 * math.pi) - math.pi
            off = np.where(vs > 0.15, off, 0.0)
            hk = reduce_keys(at, off, math.radians(1.5))
            if len(hk) == 2 and np.abs(hk[:, 1]).max() < math.radians(1.5):
                hk = None
        pieces.append(Piece(points=pts, start_dir=ends[0], end_dir=ends[1], reverse=bool(sign[i] < 0),
                            wait=float(max(t[seg.start] - last_end, 0.0)), speed_keys=sk, heading_keys=hk,
                            samples=samples[seg] if keep_samples else None, max_dev=float(dev.max()),
                            mean_dev=float(dev.mean()), driven_length=float(s[-1])))
        report.append(dict(reverse=bool(sign[i] < 0), driven_m=round(float(s[-1]), 1), points=len(pts),
                           max_dev_mm=round(float(dev.max()) * 1000, 1), mean_dev_mm=round(float(dev.mean()) * 1000, 1),
                           speed_keys=len(sk), heading_keys=0 if hk is None else len(hk),
                           wait_s=round(float(max(t[seg.start] - last_end, 0.0)), 2)))
        last_end = float(t[seg.stop - 1])
        i = j
    return Drive(model.kind, model.name, pieces, made="driven", curve=kind,
                 recording=samples if keep_samples else None), report


# =====================================================================================================================
# plan: a Drive -> a track per frame = the real line (DRIVE-API 8)
# =====================================================================================================================

@dataclass
class Track:
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    heading: np.ndarray
    u: np.ndarray
    v: np.ndarray
    r: np.ndarray
    s: np.ndarray                 # metres along the piece's path
    piece: np.ndarray             # which piece each frame belongs to
    off: np.ndarray               # metres from the path
    steer: np.ndarray             # exact kinds: the bicycle's steer angle (rad); piloted: the helm
    notes: list

    def __len__(self):
        return len(self.t)


def keys_speed(ks: np.ndarray, kv: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Speed between speed keys: v^2 runs straight over the metres (= a steady speeding-up or braking), so a start
    from standstill takes a finite time and a recorded drive keeps its timing."""
    return np.sqrt(np.maximum(np.interp(s, ks, np.asarray(kv, float) ** 2), 0.0))


def reduce_speed_keys(s: np.ndarray, v: np.ndarray, tol: float) -> np.ndarray:
    """Few (s, speed) keys whose ``keys_speed`` stays within ``tol`` of v (worst first, no recursion)."""
    keep = {0, len(v) - 1}
    stack = [(0, len(v) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        e = np.abs(v[i:j + 1] - keys_speed(np.array([s[i], s[j]]), np.array([v[i], v[j]]), s[i:j + 1]))
        k = int(np.argmax(e))
        if e[k] > tol:
            keep.add(i + k)
            stack += [(i, i + k), (i + k, j)]
    idx = sorted(keep)
    return np.column_stack([s[idx], v[idx]])


def speed_profile(cv: Curve, lim: Limits, v_want: np.ndarray, v0=0.0, v1=0.0, grip=None, slope=None,
                  L: float | None = None, ramps: bool = True) -> np.ndarray:
    """The speed at every ``cv.ss``: what is asked, lowered for bends (sideways pull x grip), for curvature changing
    faster than the steering can (``steer_rate``), then forward with ``acc`` and backward with ``dec``."""
    ss, kap = cv.ss, np.abs(cv.kappa)
    a_lat = lim.a_lat * (1.0 if grip is None else grip)
    v = np.minimum(np.minimum(v_want, lim.u_max), np.sqrt(a_lat / np.maximum(kap, 1e-9)))
    if lim.steer_rate > 0:
        dk = np.abs(np.gradient(np.convolve(cv.kappa, np.ones(21) / 21, mode="same"), ss))    # over 1 m
        dk[:21] = dk[21]
        dk[-21:] = dk[-22]
        v = np.minimum(v, lim.steer_rate / np.maximum(dk, 1e-9))
    v = np.maximum(v, 0.3)
    if not ramps:
        return v
    ds = np.diff(ss)
    g = 0.0 if slope is None else 9.81 * slope             # downhill adds, uphill takes
    acc = np.maximum(lim.acc - (g if slope is not None else 0.0), 0.2) * np.ones(len(ss))
    dec = np.maximum(lim.dec + (g if slope is not None else 0.0), 0.2) * np.ones(len(ss))
    v[0] = min(v[0], max(v0, 0.0)) if v0 is not None else v[0]
    for i in range(1, len(v)):
        v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * acc[i] * ds[i - 1]))
    v[-1] = min(v[-1], max(v1, 0.0)) if v1 is not None else v[-1]
    for i in range(len(v) - 2, -1, -1):
        v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * dec[i] * ds[i]))
    return v


def _wanted_speed(piece: Piece, cv: Curve, cruise: float) -> np.ndarray:
    if piece.speed_keys is None or len(piece.speed_keys) == 0:
        return np.full(len(cv.ss), cruise)
    ks = cv.at_to_s(piece.speed_keys[:, 0])
    return keys_speed(ks, piece.speed_keys[:, 1], cv.ss)


def _heading_off(piece: Piece, cv: Curve, s: np.ndarray) -> np.ndarray:
    if piece.heading_keys is None or len(piece.heading_keys) == 0:
        return np.zeros(len(s))
    ks = cv.at_to_s(piece.heading_keys[:, 0])
    return np.interp(s, ks, piece.heading_keys[:, 1])


def plan(drive: Drive, model, fps: float = 25.0, surface=None, cruise: float | None = None,
         as_driven: bool = True) -> Track:
    """The Drive as the thing will really move, one row per frame. ``as_driven``: a recorded piece's speed keys are
    taken as they are (the user drove them); a drawn piece's are limited by the model."""
    lim0 = model.limits(0.0)
    cruise = cruise if cruise is not None else 0.6 * lim0.u_max
    rows = {k: [] for k in ("t", "x", "y", "heading", "u", "v", "r", "s", "piece", "off", "steer")}
    notes, t0 = [], 0.0
    if not drive.pieces and drive.recording is None:
        return Track(notes=["nothing to drive: the take never moved"], **{k: np.zeros(0) for k in rows})
    if as_driven and drive.recording is not None and all(p.samples is not None for p in drive.pieces):
        # a take nobody edited is played by its own clock, row for row: standing still, turning on the spot and the
        # moments between two pieces are all in it (the independent check found the piece-by-piece replay cut every
        # piece to whole frames and lost the standing)
        sm = drive.recording
        tr = sm[:, 0] - sm[0, 0]
        tf = np.arange(int(math.floor(tr[-1] * fps + 1e-6)) + 1) / fps
        col = lambda k: np.interp(tf, tr, np.unwrap(sm[:, k]) if k == 3 else sm[:, k])   # noqa: E731
        xs, ys = col(1), col(2)
        ends = np.array([p.samples[-1, 0] - sm[0, 0] for p in drive.pieces])
        pc = np.minimum(np.searchsorted(ends, tf - 1e-9), max(len(drive.pieces) - 1, 0))
        return Track(t=tf, x=xs, y=ys, heading=col(3), u=col(4), v=col(5), r=col(6),
                     s=np.r_[0.0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))], piece=pc, off=np.zeros(len(tf)),
                     steer=col(8), notes=["played from the recording"])
    for pi, piece in enumerate(drive.pieces):
        cv = piece.curve(drive.curve)
        t0 += piece.wait
        grip = slope = None
        if surface is not None:
            z = surface.height(cv.xy[:, 0], cv.xy[:, 1])
            slope = np.gradient(z, cv.ss)
            if hasattr(surface, "grip"):
                grip = surface.grip(cv.xy[:, 0], cv.xy[:, 1])
        want = _wanted_speed(piece, cv, cruise)
        if as_driven and piece.samples is not None:
            # an unedited recording plays as it was driven – exact for every kind (the model made these samples)
            sm = piece.samples
            n = max(int(math.floor((sm[-1, 0] - sm[0, 0]) * fps)) + 1, 2)
            tf = np.arange(n) / fps
            col = lambda k: np.interp(tf, sm[:, 0] - sm[0, 0], np.unwrap(sm[:, k]) if k == 3 else sm[:, k])   # noqa: E731
            xs, ys = col(1), col(2)
            rows["t"].append(t0 + tf)
            rows["x"].append(xs); rows["y"].append(ys); rows["heading"].append(col(3))
            rows["u"].append(col(4)); rows["v"].append(col(5)); rows["r"].append(col(6))
            rows["s"].append(np.r_[0.0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))])
            rows["piece"].append(np.full(n, pi)); rows["off"].append(np.zeros(n)); rows["steer"].append(col(8))
            t0 += tf[-1]
        elif model.follows == "exact":
            driven = as_driven and drive.made == "driven"
            if driven:
                v = np.maximum(want, V_FLOOR)
            else:
                v = speed_profile(cv, lim0, want, 0.0, 0.0, grip=grip, slope=slope)
                cap = speed_profile(cv, lim0, want, None, None, grip=grip, slope=slope, ramps=False)
                ask = np.minimum(want, lim0.u_max)
                if (cap < ask - 0.3).mean() > 0.02:
                    notes.append(f"piece {pi + 1}: bends slow it on {100 * (cap < ask - 0.3).mean():.0f} % of the way,"
                                 f" down to {3.6 * cap.min():.0f} km/h (asked {3.6 * ask.max():.0f})")
            tight = cv.too_tight(lim0.r_min * 0.98)
            dist = np.sqrt(1 + slope ** 2) if slope is not None else np.ones(len(cv.ss))      # metres on the surface
            tt = np.r_[0.0, np.cumsum(np.diff(cv.ss) * 0.5 * (dist[1:] + dist[:-1]) / (0.5 * (v[1:] + v[:-1])))]
            n = max(int(math.floor(tt[-1] * fps)) + 1, 2)
            tf = np.arange(n) / fps
            sf = np.interp(tf, tt, cv.ss)
            xy = cv.point(sf)
            hd = cv.head(sf)
            uf = np.interp(sf, cv.ss, v)
            kap = cv.curv(sf)
            off = np.zeros(n)
            steer = np.arctan(getattr(model, "L", 1.0) * kap)
            if tight:
                # tighter than full lock somewhere: steer clamped, the thing leaves the path there (the real line)
                xs, ys, hs, off, steer = _clamped(cv, model, sf, uf, tf)
                xy, hd = np.column_stack([xs, ys]), hs
                worst = max(tight, key=lambda q: -q[2])
                notes.append(f"piece {pi + 1}: {len(tight)} stretch(es) bend tighter than the {model.name}'s turning"
                             f" circle (R {lim0.r_min:.1f} m; tightest R {min(q[2] for q in tight):.1f} m at"
                             f" {worst[0]:.0f} m): it runs up to {off.max():.2f} m wide there")
            ho = _heading_off(piece, cv, sf)
            sgn = -1.0 if piece.reverse else 1.0
            rows["t"].append(t0 + tf)
            rows["x"].append(xy[:, 0]); rows["y"].append(xy[:, 1])
            rows["heading"].append(hd + ho + (math.pi if piece.reverse else 0.0))
            rows["u"].append(sgn * uf * np.cos(ho)); rows["v"].append(-sgn * uf * np.sin(ho))
            rows["r"].append(np.gradient(hd + ho, tf))
            rows["s"].append(sf); rows["piece"].append(np.full(n, pi)); rows["off"].append(off)
            rows["steer"].append(steer)
            t0 += tf[-1]
        else:
            tr = _piloted(piece, cv, model, fps, want, notes, pi)
            for k in rows:
                rows[k].append(tr[k] + (t0 if k == "t" else 0.0))
            t0 += tr["t"][-1]
    cat = {k: np.concatenate(v) for k, v in rows.items()}
    cat["heading"] = np.unwrap(cat["heading"])
    return Track(notes=notes, **cat)


def _clamped(cv: Curve, model, sf, uf, tf):
    """A bicycle that tries to follow the curve with its steering clamped to full lock (and rate-limited)."""
    L, full = model.L, model.steer_mid
    rate = full / 1.3
    x, y = cv.xy[0]
    h = cv.heading[0]
    d = 0.0
    s_near = 0.0
    xs, ys, hs, off, st = [], [], [], [], []
    for i in range(len(tf)):
        dt = tf[i] - tf[i - 1] if i else 0.0
        k = max(1, int(math.ceil(dt / 0.01)))
        for _ in range(k if i else 0):
            s_near, e = cv.locate((x, y), near=s_near, window=3.0)
            p = cv.point([s_near])[0]
            hp = float(cv.head([s_near])[0])
            side = -math.sin(hp) * (x - p[0]) + math.cos(hp) * (y - p[1])          # + = left of the path
            he = (h - hp + math.pi) % (2 * math.pi) - math.pi
            look = min(s_near + 0.4 * L, cv.length)
            want = math.atan(L * float(cv.curv([look])[0])) - 0.8 * he - math.atan(0.9 * side / max(L * 0.6, 0.5))
            want = max(-full, min(full, want))
            d += max(-rate * dt / k, min(rate * dt / k, want - d))
            h += uf[i] * math.tan(d) / L * dt / k
            x += uf[i] * math.cos(h) * dt / k
            y += uf[i] * math.sin(h) * dt / k
        s_near, e = cv.locate((x, y), near=s_near, window=3.0)
        xs.append(x); ys.append(y); hs.append(h); off.append(e); st.append(d)
    return np.array(xs), np.array(ys), np.array(hs), np.array(off), np.array(st)


def _piloted(piece: Piece, cv: Curve, model, fps, want, notes, pi):
    """Steer the model along the curve with its own pilot (a vessel): the track is where the model went."""
    lim = model.limits(0.0)
    ss, kap = cv.ss, np.abs(np.convolve(cv.kappa, np.ones(25) / 25, mode="same"))
    u_plan = np.minimum(want, lim.u_max)
    R_ = 1.0 / np.maximum(kap, 1e-9)
    tightm = R_ < lim.r_min
    if tightm.any():
        spin = model.m.spin
        u_ok = spin * 0.6 * R_ / np.maximum(1 - R_ / lim.r_min, 1e-3) if spin > 0 else np.zeros(len(ss))
        u_plan = np.where(tightm, np.minimum(u_plan, np.maximum(u_ok, 0.5 * KNOT)), u_plan)
    ds = np.diff(ss)
    for i in range(len(ss) - 2, -1, -1):
        u_plan[i] = min(u_plan[i], math.sqrt(u_plan[i + 1] ** 2 + 2 * lim.dec * ds[i]))
    for i in range(len(ss) - 1, -1, -1):
        u_plan[i] = min(u_plan[i], math.sqrt(2 * lim.dec * 0.5 * (cv.length - ss[i])) + 0.05)
    if tightm.any():
        notes.append(f"piece {pi + 1}: {100 * tightm.mean():.0f} % of the path bends tighter than R {lim.r_min:.0f} m "
                     f"(the {model.name}'s turning circle at speed): slowed to {u_plan[tightm].min() / KNOT:.1f} kn there"
                     + (" and turned with its thrusters" if lim.can_spin else " – it cannot follow there"))
    s = model.start(cv.xy[0, 0], cv.xy[0, 1], float(cv.heading[0]))
    look = model.look_ahead
    rows = {k: [] for k in ("t", "x", "y", "heading", "u", "v", "r", "s", "piece", "off", "steer")}
    s_near, dt, every, k = 0.0, 1 / 60.0, None, 0
    next_t, c = 0.0, Controls()
    end_zone = max(0.3 * model.m.length, 5.0)
    while s.t < 1800.0:
        s_near, e = cv.locate((s.x, s.y), near=s_near, window=max(4 * look, 60.0))
        if s.t >= next_t - 1e-9:
            for key, val in (("t", s.t), ("x", s.x), ("y", s.y), ("heading", s.heading), ("u", s.u), ("v", s.v),
                             ("r", s.r), ("s", s_near), ("piece", pi), ("off", e), ("steer", c.steer)):
                rows[key].append(val)
            next_t += 1.0 / fps
        if s_near > cv.length - end_zone:
            if abs(s.u) < 0.1 and abs(s.r) < 0.01:
                break
            c = Controls(go=-0.3 if s.u > 0.15 else 0.0)
        else:
            tgt = dict(look=cv.point([min(s_near + look, cv.length)])[0],
                       speed=float(np.interp(s_near, ss, u_plan)))
            c = model.pilot(s, tgt)
        s = model.step(s, c, dt)
    out = {k: np.array(v, float) for k, v in rows.items()}
    notes.append(f"piece {pi + 1}: followed in {s.t:.0f} s; off the path mean {out['off'].mean():.1f} m,"
                 f" max {out['off'].max():.1f} m")
    return out


# =====================================================================================================================
# re-drive a stretch (DRIVE-API 12)
# =====================================================================================================================

def state_at(drive: Drive, model, piece_i: int, at: float, fps: float = 25.0):
    """The state the thing has at ``at`` on a piece when the Drive is played (where a re-drive starts)."""
    piece = drive.pieces[piece_i]
    cv = piece.curve(drive.curve)
    s0 = float(cv.at_to_s(at))
    p = cv.point([s0])[0]
    h = float(cv.head([s0])[0])
    v = float(np.interp(s0, cv.ss, _wanted_speed(piece, cv, 0.6 * model.limits().u_max)))
    st = model.start(p[0], p[1], h + (math.pi if piece.reverse else 0.0), -v if piece.reverse else v)
    if "steer" in st.own:
        st.own["steer"] = math.atan(model.L * float(cv.curv([s0])[0]))
    return st, s0


def redrive(drive: Drive, model, piece_i: int, at: float, samples: np.ndarray, join: float = 0.5,
            join_angle: float = math.radians(20.0), pins: bool = True):
    """Record over a stretch: the piece keeps its path up to ``at``, takes the new drive from there and – when the new
    line comes back to the old path – keeps the old path from there on. Returns (new Drive, info)."""
    old = drive.pieces[piece_i]
    cv = old.curve(drive.curve)
    s0 = float(cv.at_to_s(at))
    new_drive, _rep = fit(samples, model, kind=drive.curve, keep_samples=False)
    npc = new_drive.pieces[0]
    ncv = npc.curve(drive.curve)
    # where does the new line come back to the old path? (after it has left it, or after 5 m)
    back, left = None, False
    for k in range(0, len(ncv.ss), 4):
        s_old, e = cv.locate(ncv.xy[k])
        if s_old <= s0 + 1.0:
            continue
        he = (ncv.heading[k] - float(cv.head([s_old])[0]) + math.pi) % (2 * math.pi) - math.pi
        if e > 2 * join:
            left = True
        elif left and e < join and abs(he) < join_angle and ncv.ss[k] > 5.0:
            back = (float(ncv.ss[k]), s_old)
            break
    i_cut = int(math.floor(at + 1e-9))                      # old points 0 … i_cut stay
    head = old.points[: i_cut + 1]
    cut_pt = cv.point([s0])[0]
    if back is None:
        mid = npc.points[1:]
        tail = np.zeros((0, 2))
        s_new_end = ncv.length
    else:
        a_new = float(ncv.s_to_at(back[0]))
        mid = npc.points[1: int(math.floor(a_new)) + 1]
        j_old = int(math.ceil(float(cv.s_to_at(back[1])) + 1e-9))
        tail = old.points[j_old:]
        s_new_end = back[0]
    if pins:
        # the curve is global (a moved point bends it a few points away): two extra points taken from the OLD curve
        # hold the old path's shape on its side of each joint
        def with_pins(s_knots, s_joint, sign):
            """The old points on one side of a joint (given by their metres) plus two pins from the old curve in
            the first stretch of at least 8 m beside the joint."""
            far = [q for q in s_knots if sign * (q - s_joint) > 8.0]
            s_far = (min(far) if sign > 0 else max(far)) if far else None
            add = [] if s_far is None else [s_joint + (s_far - s_joint) * 0.15, s_joint + (s_far - s_joint) * 0.5]
            return np.array(sorted(set(list(s_knots) + add)))
        s_head = with_pins(cv.knot_s[: i_cut + 1], s0, -1)
        head = cv.point(s_head)
        if back is not None and len(tail):
            tail = cv.point(with_pins(cv.knot_s[j_old:], back[1], +1))
    pts = np.vstack([head, cut_pt[None, :], mid, tail])
    keep = np.r_[True, np.linalg.norm(np.diff(pts, axis=0), axis=1) > 0.25]     # no two points on top of each other
    keep[-1] = True
    pts = pts[keep]
    piece = replace(old, points=pts, end_dir=old.end_dir if back is not None else npc.end_dir, samples=None)
    cv2 = piece.curve(drive.curve)

    def carry(keys_old, keys_new):
        """Old keys before the cut and after the rejoin keep their PLACE (re-located on the new curve); the new
        stretch brings its own."""
        out = []
        if keys_old is not None:
            for a, val in keys_old:
                so = float(cv.at_to_s(a))
                if so < s0 - 1e-6 or (back is not None and so > back[1]):
                    p = cv.point([so])[0]
                    s2, _ = cv2.locate(p)
                    out.append((float(cv2.s_to_at(s2)), val))
        if keys_new is not None:
            for a, val in keys_new:
                sn = float(ncv.at_to_s(a))
                if sn <= s_new_end:
                    s2, _ = cv2.locate(ncv.point([sn])[0])
                    out.append((float(cv2.s_to_at(s2)), val))
        out.sort()
        return np.array(out) if out else None
    piece.speed_keys = carry(old.speed_keys, npc.speed_keys)
    piece.heading_keys = carry(old.heading_keys, npc.heading_keys)
    pieces = list(drive.pieces)
    pieces[piece_i] = piece
    info = dict(rejoined=back is not None, points_before=len(old.points), points_after=len(pts),
                rejoin_at_old_m=None if back is None else round(back[1], 1), cut_at_m=round(s0, 1))
    return replace(drive, pieces=pieces), info


# =====================================================================================================================
# a trailer behind a track (the lane's own follower – shows that 0306's G needs nothing from the core)
# =====================================================================================================================

def trailer(track: Track, hitch_back: float, length: float):
    """A semi-trailer's heading per frame: its axle is pulled by the hitch (``hitch_back`` m behind the reference
    point on the tractor's centre line; ``length`` = hitch to trailer axle). Forward driving only."""
    hx = track.x - hitch_back * np.cos(track.heading)
    hy = track.y - hitch_back * np.sin(track.heading)
    th = np.empty(len(track))
    th[0] = track.heading[0]
    for i in range(1, len(track)):
        k = max(1, int(math.hypot(hx[i] - hx[i - 1], hy[i] - hy[i - 1]) / 0.02))
        a = th[i - 1]
        for q in range(k):
            dx, dy = (hx[i] - hx[i - 1]) / k, (hy[i] - hy[i - 1]) / k
            a += (-math.sin(a) * dx + math.cos(a) * dy) / length
        th[i] = a
    return th
