"""From the road onto the track and off again (task 0907a; no Blender). The note: ``tasks/0907/ROADRAIL-API.md``.

A vehicle with rail gear (``core/rail_gear.py``) drives onto a level crossing, shunts until it stands in line with the track, lets its rail axles down
**one at a time** (a safety rule: ``tasks/0907/REF-work.md``, part 1), switches its lamps and drives off along the track; at the end the same
backwards. Nothing new drives here: over the ground it is ``core/park_plan`` (0895a, the way to and fro round what is in the way) with
``drive_car``'s wheels, on the track ``core/rail_drive`` (0905e). This module puts them end to end so that nothing jumps.

``Move`` = the choices, ``to_text`` / ``from_text`` the one thing to save. ``work(worked net, move, model)`` → ``Done``; ``Done.at(times)`` → ``Pose``: any moments, in
any order, each one by itself what the whole film gives. SI, radians; speeds in km/h where the user reads them.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, fields as _fields, replace

import numpy as np

from . import drive_car as C, park_plan as K, park_slots as P, rail_drive as RD, rail_gear as G
from .rail_net import Place

FMT = 1
FINE = 50.0                        # moments a second a drive over the ground is worked out in
STRAIGHT = .004                    # m the track may bend away over the vehicle's length where it gets on (both axles meet the rails)
ROLLS = .5                         # m/s when it feels its way with one axle down


@dataclass(frozen=True)
class Times:
    """Seconds. A real one takes one to two minutes in all (REF-work); a film 15 to 20 s, a cut 6 to 8."""
    front: float = 5.0             # the front axle goes down, or up
    rear: float = 5.0
    lock: float = 1.0              # the front wheels are set straight and held
    between: float = .8            # after each axle, looking
    lights: float = 1.0
    settle: float = .6             # m rolled to and fro after the first axle, so that the other end finds the rails (0: not)


@dataclass(frozen=True)
class Move:
    """``start`` = (x, y, heading) of its zero – the middle of its front axle on the road; ``on`` = where its **nose** stands on the track when it is on
    (as ``rail_drive``: the front of the train) and which way it looks; ``goals`` = the trip along the track; ``leave`` = (x, y, heading) after it came off
    where the last goal is, None: it stays on. ``start`` None: it stands on the track from the beginning."""
    gear: G.Gear
    on: Place
    start: tuple | None = None
    goals: tuple = ()
    leave: tuple | None = None
    nose: float = 2.2              # m from its zero to its front, on the track
    tail: float = -7.0             # … to its rear end
    width: float = 2.55
    mass: float = 15.0
    speed: float = 25.0            # km/h on the track at most
    road: float = 7.0              # km/h on the crossing
    enter: str = "forwards"        # forwards | backwards: how it drives onto the crossing, "" = whichever is shorter
    via: tuple = ()
    times: Times = field(default_factory=Times)

    def train(self) -> str:
        """The vehicle as a train, for ``rail_drive``: its two rail axles."""
        a, b = self.gear.axles()
        d = {"axles": [[round(a, 6), self.gear.front.r, "rail_f"], [round(b, 6), self.gear.rear.r, "rail_r"]], "length": round(self.nose - self.tail, 6),
             "middle": round((self.nose + self.tail) / 2, 6), "mass": self.mass, "speed": self.speed, "gauge": self.gear.gauge, "name": self.gear.name or "The vehicle"}
        return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def back_at(m: Move, wait: float = 0.0) -> RD.Goal:
    """The goal that brings it back to where it got on. (Going back, ``rail_drive`` stops the **rear** end at a goal.)"""
    return RD.Goal(m.on.track, m.on.m - m.on.way * (m.nose - m.tail), wait=wait)


# --------------------------------------------------------------------------------------------- saved
def to_text(m: Move) -> str:
    d = {f.name: getattr(m, f.name) for f in _fields(m)}
    d["gear"], d["times"] = m.gear.to_data(), {f.name: getattr(m.times, f.name) for f in _fields(Times)}
    d["on"] = [m.on.track, m.on.m, m.on.way]
    d["goals"] = [{f.name: getattr(g, f.name) for f in _fields(g)} for g in m.goals]
    return json.dumps({"road_rail": FMT, **d}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def from_text(text: str) -> Move:
    def deep(q):
        return tuple(deep(k) for k in q) if isinstance(q, list) else q

    def known(cls, q):
        return {k: deep(v) for k, v in q.items() if k in cls.__dataclass_fields__}
    try:
        d = json.loads(text)
        if d["road_rail"] > FMT:
            raise ValueError("This way onto the track was made by a newer version of the app.")
        rest = known(Move, {k: v for k, v in d.items() if k not in ("gear", "times", "on", "goals")})
        return Move(gear=G.from_data(d["gear"]), times=Times(**known(Times, d.get("times", {}))), on=Place(*d["on"]),
                    goals=tuple(RD.Goal(**known(RD.Goal, g)) for g in d.get("goals", ())), **rest)
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
        raise ValueError("This is no way onto the track.") from None


# --------------------------------------------------------------------------------------------- where the ground is paved
def crossing(worked, track: str, m: float, wide: float = 14.0, long: float = 60.0, heading: float | None = None, panel: float = 0.0) -> tuple:
    """The outlines of a level crossing: a road ``wide`` across and ``long`` long over the track at ``m``, in the way ``heading`` (None: square to the
    track); ``panel`` = m of the track itself paved to either side of the middle, 3.6 m wide."""
    q = worked.tracks[track].at(m)
    mid, a = np.asarray(q.mid, float).ravel()[:2], np.asarray(q.ahead, float).ravel()[:2]
    along = math.atan2(a[1], a[0])
    h = along + math.pi / 2 if heading is None else heading

    def box(d, half, side):
        c, s = math.cos(d), math.sin(d)
        return tuple((float(mid[0] + c * x - s * y), float(mid[1] + s * x + c * y)) for x, y in ((-half, -side), (half, -side), (half, side), (-half, side)))
    out = [box(h, long / 2, wide / 2)]
    if panel:
        out.append(box(along, panel, 1.8))
    return tuple(out)


def model(gear: G.Gear, kind: str, nose: float, tail: float, width: float, steer: float = math.radians(40.0), like: str = "") -> C.Wheeled:
    """How it drives on the road, for a vehicle without a set-up of its own (one that has: ``drive_car.from_rig``)."""
    from . import drive_models
    q = drive_models.make(kind, like).spec
    t = gear.tyres
    ax = tuple(C.Axle(k.x, 2 * k.y, steer if k.steered else 0.0, not k.steered, k.r, bool(k.inner)) for k in t)
    return C.Wheeled(replace(q, title=gear.name or q.title, chassis=C.Chassis(ax), front=nose - t[0].x, rear=t[-1].x - tail, width=width, fifth=None, tow=None), kind)


# --------------------------------------------------------------------------------------------- the answer
@dataclass
class Pose:
    """One row per moment. ``place`` (n, 4, 4): the vehicle's frame in the world. ``steer`` as 0847's Steer joint, ``rolls`` {"1L": rad} the tyres,
    ``hangs`` (n, axles) m each axle has sunk on its springs. ``front``, ``rear`` = the arms' angles, ``rail_f``, ``rail_r`` = how far the rail wheels
    are turned **against their arm** (rad, + = forwards), ``ram_f``, ``ram_r`` (n, 2) = length and lean. ``part`` = which part of ``Done.parts``."""
    t: np.ndarray
    place: np.ndarray
    steer: np.ndarray
    rolls: dict
    hangs: np.ndarray
    front: np.ndarray
    rear: np.ndarray
    rail_f: np.ndarray
    rail_r: np.ndarray
    part: np.ndarray

    def ram(self, gear: G.Gear) -> tuple:
        return (np.array([gear.front.ram(a) for a in self.front]), np.array([gear.rear.ram(a) for a in self.rear]))


def _smooth(u):
    """0 … 1 with a soft start and end, still at both."""
    u = np.clip(u, 0.0, 1.0)
    return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))


def _matrix(place, axes) -> np.ndarray:
    M = np.tile(np.eye(4), (len(place), 1, 1))
    M[:, :3, :3], M[:, :3, 3] = axes, place
    return M


class _Part:
    """A stretch of time. ``base`` = the rolls when it begins (set when the parts are put end to end)."""
    name = ""
    seconds = 0.0

    def __init__(self):
        self.t0, self.base = 0.0, None


class _Road(_Part):
    """Over the ground, from ``park_plan``'s step."""

    def __init__(self, name, step, mdl, gear, lift):
        super().__init__()
        self.name, self.gear = name, gear
        tr = step.track(FINE)
        w = C.wheels(mdl, tr)
        self.t = np.asarray(tr.t) - tr.t[0]
        self.seconds = float(self.t[-1])
        c, s, line = np.cos(tr.heading), np.sin(tr.heading), mdl.line
        self.x, self.y, self.h = np.asarray(tr.x) - c * line, np.asarray(tr.y) - s * line, np.unwrap(tr.heading)
        self.steer = np.asarray(mdl.steer_angle(w.bend))
        self.roll = {n: w.roll[:, i] for i, n in enumerate(w.names)}
        self.z = lift

    def ends(self, fix=None) -> None:
        """Its last millimetres: ``fix`` = (x, y, heading) at the start and at the end as they have to be; the rest is spread over the way."""
        for k, want in ((0, fix[0]), (-1, fix[1])):
            if want is None:
                continue
            d = (want[0] - self.x[k], want[1] - self.y[k], math.remainder(want[2] - self.h[k], 2 * math.pi))
            if math.hypot(*d[:2]) > .05 or abs(d[2]) > .01:
                raise ValueError("The way over the crossing does not end in line with the track.")
            ds = np.r_[0.0, np.cumsum(np.hypot(np.diff(self.x), np.diff(self.y)))]
            far = (ds if k == 0 else ds[-1] - ds) / min(4.0, max(ds[-1] / 2, .1))
            g = 1.0 - _smooth(far)
            self.x, self.y, self.h = self.x + d[0] * g, self.y + d[1] * g, self.h + d[2] * g

    def at(self, t, out, k) -> None:
        f = lambda q: np.interp(t, self.t, q)                     # noqa: E731
        h = f(self.h)
        c, s, o = np.cos(h), np.sin(h), np.zeros(len(t))
        out.place[k] = _matrix(np.column_stack([f(self.x), f(self.y), o + self.z]), np.stack([np.column_stack([c, s, o]), np.column_stack([-s, c, o]), np.tile((0., 0., 1.), (len(t), 1))], 2))
        out.steer[k] = f(self.steer)
        for n in out.rolls:
            out.rolls[n][k] = self.base["tyre"][n] + f(self.roll[n])
        out.front[k], out.rear[k] = self.gear.up
        out.rail_f[k], out.rail_r[k] = self.base["rail"]


class _Track(_Part):
    """On the crossing, in line with the track: arms go down or up, it rolls a little. ``arms`` = (from, to) angles (front, rear), ``roll`` = m to and fro,
    ``steer`` = (from, to)."""

    def __init__(self, name, seconds, gear, line, arms0, arms1, s0: float, hold: str, roll: float = 0.0, steer=(0.0, 0.0)):
        super().__init__()
        self.name, self.seconds, self.gear, self.line = name, seconds, gear, line
        self.a, self.b, self.s0, self.hold, self.roll, self.steers = arms0, arms1, s0, hold, roll, steer
        self.from_ = self._held(arms0)
        n = 121 if arms0 != arms1 else 2                          # how far each rail wheel has turned against its arm by now
        u = np.linspace(0.0, 1.0, n)
        self.u, self.turn = u, np.zeros((n, 2))
        prev = None
        for i, q in enumerate(u):
            f, r = self.arms(q)
            st = gear.stand(f, r)
            s = self.s(st, f, r)
            now = []
            for e, ang, on in ((gear.front, f, "gear" == st.on[0]), (gear.rear, r, "gear" == st.on[1])):
                now.append((on, s + st.ahead(*e.low(ang)), ang, st.pitch, e))
            if prev is not None:
                for j in (0, 1):
                    self.turn[i, j] = self.turn[i - 1, j]
                    if now[j][0] and prev[j][0]:
                        e = now[j][4]
                        self.turn[i, j] += (now[j][1] - prev[j][1]) / e.r + e.way * (now[j][2] - prev[j][2]) + (now[j][3] - prev[j][3])
            prev = now
        self.s1 = self.s(gear.stand(*arms1), *arms1)

    def arms(self, u) -> tuple:
        k = float(_smooth(np.asarray(u, float)))
        return tuple(p + (q - p) * k for p, q in zip(self.a, self.b))

    def _held(self, arms) -> float:
        """Where the place that is held lies ahead of the zero."""
        st = self.gear.stand(*arms)
        if self.hold == "tyres":
            i = self.gear.driving[-1] if self.gear.driving else len(self.gear.tyres) - 1
            return st.ahead(self.gear.tyres[i].x, 0.0)
        return st.ahead(*self.gear.front.low(arms[0]))

    def s(self, st, f, r) -> float:
        """Metres of its zero along the line."""
        if self.a == self.b:
            return self.s0
        return self.s0 + self.from_ - (st.ahead(self.gear.tyres[self.gear.driving[-1] if self.gear.driving else len(self.gear.tyres) - 1].x, 0.0)
                                       if self.hold == "tyres" else st.ahead(*self.gear.front.low(f)))

    def gone(self, u):
        """Metres rolled forwards by now: there and back again."""
        return self.roll * .5 * (1.0 - np.cos(2 * math.pi * _smooth(u))) if self.roll else np.zeros(len(u))

    def at(self, t, out, k) -> None:
        g = self.gear
        P0, fwd, left, up = self.line
        u = np.clip(t / max(self.seconds, 1e-9), 0.0, 1.0)
        gone = self.gone(u)
        k = np.nonzero(k)[0] if np.asarray(k).dtype == bool else np.asarray(k)
        for i, j in enumerate(k):
            f, r = self.arms(u[i])
            st = g.stand(f, r)
            s = self.s(st, f, r) + gone[i]
            c, q = math.cos(st.pitch), math.sin(st.pitch)
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2] = c * fwd + q * up, left, c * up - q * fwd
            M[:3, 3] = P0 + s * fwd + st.z * up
            out.place[j] = M
            out.front[j], out.rear[j] = f, r
            out.hangs[j] = [g.hangs(a, st) for a in range(len(g.tyres))]
            tyres = self._tyres(st)
            for n in out.rolls:
                a = int(n[:-1]) - 1
                out.rolls[n][j] = self.base["tyre"][n] + (gone[i] / g.tyres[a].r if a in tyres else 0.0)
            for q_, arr, e, w in ((0, out.rail_f, g.front, 0), (1, out.rail_r, g.rear, 1)):
                arr[j] = self.base["rail"][q_] + np.interp(u[i], self.u, self.turn[:, q_]) + (gone[i] / e.r if st.on[w] == "gear" else 0.0)
        out.steer[k] = self.steers[0] + (self.steers[1] - self.steers[0]) * _smooth(u)

    def _tyres(self, st) -> set:
        """The axles whose tyres stand on the ground."""
        return {i for i, t in enumerate(self.gear.tyres) if st.height(t.x, 0.0) < 1e-4}


class _Ride(_Part):
    """Along the track."""

    def __init__(self, ride, move: Move):
        super().__init__()
        self.name, self.ride, self.move, self.gear, self.seconds = "ride", ride, move, move.gear, float(ride.seconds)
        self.arms, st = self.gear.down(), self.gear.on_track()
        self.st = st
        mid = (move.nose + move.tail) / 2
        c, q = math.cos(st.pitch), math.sin(st.pitch)
        self.L = np.array([[c, 0, -q, -mid], [0, 1, 0, 0], [q, 0, c, st.z], [0, 0, 0, 1.0]])

    def zero(self, t: float) -> tuple:
        """(place of the vehicle's zero on the rails, ahead, left, up) – without its pitch and height."""
        p, ax = self.ride.on(np.array([float(t)])).body(0, sway=False)
        p, ax = np.asarray(p)[0], np.asarray(ax)[0]
        return p - ax[:, 0] * (self.move.nose + self.move.tail) / 2, ax[:, 0], ax[:, 1], ax[:, 2]

    def at(self, t, out, k) -> None:
        f, g = self.ride.on(np.asarray(t, float)), self.gear
        p, ax = f.body(0)
        out.place[k] = _matrix(np.asarray(p), np.asarray(ax)) @ self.L
        out.front[k], out.rear[k] = self.arms
        out.hangs[k] = [g.hangs(a, self.st) for a in range(len(g.tyres))]
        roll = f.roll(0)
        way = np.asarray(roll["rail_r"]) * g.rear.r
        out.rail_f[k], out.rail_r[k] = self.base["rail"][0] + roll["rail_f"], self.base["rail"][1] + roll["rail_r"]
        for n in out.rolls:
            a = int(n[:-1]) - 1
            sign = 1.0 if a in g.driving else -1.0 if g.way == "press" else 0.0
            out.rolls[n][k] = self.base["tyre"][n] + sign * way / g.tyres[a].r
        out.steer[k] = 0.0


class Done:
    """The whole way. ``seconds`` · ``parts`` = [(name, from, to)]: road_on, lock_on, front_down, settle, rear_down, lights_on, ride, lights_off, rear_up,
    settle_off, front_up, lock_off, road_off · ``ride`` = ``rail_drive.Ride`` or None · ``notes`` · ``lamps`` = [(second, what)]: "road", "ahead", "back"."""

    def __init__(self, move: Move, parts: list, ride, notes=()):
        self.move, self.gear, self._parts, self.ride, self.notes = move, move.gear, parts, ride, list(notes)
        names = [f"{i + 1}{s}" for i in range(len(move.gear.tyres)) for s in "LR"]
        base, t = {"tyre": {n: 0.0 for n in names}, "rail": (0.0, 0.0)}, 0.0
        self.names = names
        for p in parts:
            p.t0, p.base = t, base
            t += p.seconds
            e = self._one(p, np.array([p.seconds]))
            base = {"tyre": {n: float(e.rolls[n][0]) for n in names}, "rail": (float(e.rail_f[0]), float(e.rail_r[0]))}
        self.seconds = t
        self.parts = [(p.name, p.t0, p.t0 + p.seconds) for p in parts]
        self._t0 = np.array([p.t0 for p in parts])

    def part(self, name: str) -> tuple:
        """(from, to) of a part, s."""
        return next(((a, b) for n, a, b in self.parts if n == name), None)

    def _empty(self, t) -> Pose:
        n = len(t)
        return Pose(t, np.tile(np.eye(4), (n, 1, 1)), np.zeros(n), {k: np.zeros(n) for k in self.names}, np.zeros((n, len(self.gear.tyres))),
                    np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n, int))

    def _one(self, p, t) -> Pose:
        out = self._empty(t)
        p.at(t, out, np.arange(len(t)))
        return out

    def at(self, times) -> Pose:
        t = np.clip(np.atleast_1d(np.asarray(times, float)), 0.0, self.seconds)
        out = self._empty(t)
        which = np.clip(np.searchsorted(self._t0, t, side="right") - 1, 0, len(self._parts) - 1)
        for i in np.unique(which):
            k = np.nonzero(which == i)[0]
            self._parts[i].at(t[k] - self._parts[i].t0, out, k)
            out.part[k] = i
        return out

    @property
    def lamps(self) -> list:
        """When its lamps change: "road", "ahead" (white in front, red behind), "back" (the other way round). The amber beacon is on all along."""
        out = [(0.0, "road" if self.part("road_on") else "ahead")]
        on, ride, off = self.part("lights_on"), self.part("ride"), self.part("lights_off")
        if ride and self.ride is not None:
            t = np.arange(0.0, ride[1] - ride[0], .1)
            way = np.asarray(self.ride.forward(t)) if len(t) else np.array([1.0])
            out.append(((on[0] + on[1]) / 2 if on else ride[0], "ahead" if way[0] > 0 else "back"))
            for i in np.nonzero(np.diff(way))[0]:
                out.append((ride[0] + float(t[i + 1]), "ahead" if way[i + 1] > 0 else "back"))
        if off:
            out.append(((off[0] + off[1]) / 2, "road"))
        return out


def _straight(worked, ride: _Ride, t: float, name: str) -> tuple:
    """The line it stands on at a moment, checked: both rail axles and the way it feels its way lie on a straight piece."""
    P0, f, le, up = ride.zero(t)
    m, q = ride.move, ride.ride.place(t)
    tr = worked.tracks[q.track]
    lo, hi = q.m - q.way * (m.nose - m.tail), q.m + q.way * m.times.settle
    d = np.asarray(tr.at(np.clip(np.linspace(lo, hi, 9), 0.0, tr.length)).mid) - P0
    if max(np.abs(d @ le).max(), np.abs(d @ up).max()) > STRAIGHT:
        raise ValueError(f"The track bends or climbs where {name} is to get {'on' if t == 0 else 'off'}: both its rail axles have to meet the rails. Take a straight, level place.")
    if abs(f[2]) > .002 or abs(le[2]) > .002:
        raise ValueError(f"The track leans where {name} is to get {'on' if t == 0 else 'off'}. Take a straight, level place.")
    return P0, f, le, up


def _pose2(line, s: float) -> tuple:
    P0, f = line[0], line[1]
    return float(P0[0] + s * f[0]), float(P0[1] + s * f[1]), math.atan2(f[1], f[0])


def _down_parts(move: Move, line, forth: bool = True) -> list:
    """From standing on its tyres in line with the track to standing on the rails, ending with its zero at s = 0; for getting off the same is
    turned round by the caller."""
    g, T = move.gear, move.times
    up, down = g.up, g.down()
    hold = "tyres" if g.driving else "front"
    # first how far each step shifts it
    a = _Track("front_down", T.front, g, line, up, (down[0], up[1]), 0.0, "tyres")
    b = _Track("rear_down", T.rear, g, line, (down[0], up[1]), down, 0.0, hold)
    s1 = -b.s1
    s0 = s1 - a.s1
    return [_Track("front_down", T.front, g, line, up, (down[0], up[1]), s0, "tyres"), _Track("rear_down", T.rear, g, line, (down[0], up[1]), down, s1, hold)], s0


def work(worked, move: Move, mdl: C.Wheeled | None = None, floors=(), blocks=(), kind: str = "truck") -> Done:
    """The whole way. ``mdl`` = how it drives (``model`` or ``drive_car.from_rig``, its ends the raised gear's), ``floors`` = outlines its wheels may
    roll on (``crossing``; none = everywhere), ``blocks`` = ``park_slots.Block`` it must not touch. ValueError in words."""
    g, T = move.gear, move.times
    why = g.why_not()
    if why:
        raise ValueError(why)
    name = g.name or "the vehicle"
    if abs(g.gauge - 1.435) > .002:
        raise ValueError(f"The rail gear of {name} is made for a track 1.435 m wide.")
    ride = RD.drive(worked, RD.Trip(train=move.train(), at=move.on, goals=tuple(move.goals), speed=move.speed))
    R = _Ride(ride, move)
    mdl = mdl or model(g, kind, max(move.nose, g.front.at(g.up[0])[0] + g.front.r), min(move.tail, g.rear.at(g.up[1])[0] - g.rear.r), move.width)
    parts = []
    if move.start is not None:
        line = _straight(worked, R, 0.0, name)
        (fd, rd), s0 = _down_parts(move, line)
        want = _pose2(line, s0)
        road = _drive(move, mdl, move.start, want, floors, blocks, line[0][2], into=True, name=name)
        parts += [road, _Track("lock_on", T.lock, g, line, g.up, g.up, s0, "tyres", steer=(float(road.steer[-1]), 0.0)), fd]
        mid = (g.down()[0], g.up[1])
        if T.settle:
            parts.append(_Track("settle", max(3.0, 5.0 * T.settle / ROLLS), g, line, mid, mid, fd.s1, "tyres", roll=T.settle))
        parts += [_still("look", T.between, g, line, mid, fd.s1), rd, _still("lights_on", T.lights, g, line, g.down(), 0.0)]
    parts.append(R)
    if move.leave is not None:
        line = _straight(worked, R, ride.seconds, name)
        (fd, rd), s0 = _down_parts(move, line)
        mid = (g.down()[0], g.up[1])
        parts += [_still("lights_off", T.lights, g, line, g.down(), 0.0), _Track("rear_up", T.rear, g, line, g.down(), mid, 0.0, "tyres" if g.driving else "front"),
                  _still("look_off", T.between, g, line, mid, rd.s0), _Track("front_up", T.front, g, line, mid, g.up, rd.s0, "tyres")]
        road = _drive(move, mdl, move.leave, _pose2(line, s0), floors, blocks, line[0][2], into=False, name=name)
        parts += [_Track("lock_off", T.lock, g, line, g.up, g.up, s0, "tyres", steer=(0.0, float(road.steer[0]))), road]
    return Done(move, [p for p in parts if p.seconds > 1e-9 or p is R], ride, ride.notes)


def _still(name, seconds, g, line, arms, s0) -> _Track:
    return _Track(name, seconds, g, line, arms, arms, s0, "tyres")


def _drive(move: Move, mdl, pose, stands, floors, blocks, z: float, into: bool, name: str) -> _Road:
    """Over the ground from ``pose`` to ``stands`` (into) or back out; both = its zero."""
    half = .5 * (mdl.ends[0] - mdl.ends[1])                       # the body's middle ahead of the point that follows the way

    def middle(p):
        d = mdl.line + half
        return p[0] + math.cos(p[2]) * d, p[1] + math.sin(p[2]) * d, p[2]
    at = middle(stands)
    site = P.Site(name="crossing", slots=[P.Slot("track", (at[0], at[1], 0.0), heading=at[2] if move.enter != "backwards" else at[2] + math.pi, length=sum(mdl.ends) + .6, width=move.width + .5, height=5.0, weight=1e5)],
                  floors=[P.Floor(f"road {i + 1}", tuple(f)) for i, f in enumerate(floors)], blocks=list(blocks))
    v = P.Vehicle(name, mdl, at=middle(pose), height=4.0, weight=move.mass * 1000.0, clear=.16, nose=.30, tail=.30)
    way = move.enter or ""
    wish = K.Wish(slot="track", enter=way, via=tuple(move.via) if into else (), speed=move.road / 3.6)
    plan = K.load(site, [v], {name: wish}) if into else K.unload(K.parked(site, {name: (v, "track", way or "forwards")}), to={name: middle(pose)}, wishes={name: K.Wish(speed=move.road / 3.6)})
    if plan.refused or not plan.steps:
        why = next(iter(plan.refused.values()), "there is no way")
        raise ValueError(f"{name} does not get {'onto' if into else 'off'} the track here: {why}. A wider crossing, or another place to come from, helps.")
    r = _Road("road_on" if into else "road_off", next(s for s in plan.steps if s.kind == "drive"), mdl, move.gear, z)
    r.ends((None, stands) if into else (stands, None))
    return r
