"""A train driven by hand: throttle, brake and the turnouts ahead (task 0905e). No Blender.

    d = Driver(worked, train_text, Place("t1", 400))        # a ``drive.Model``: its Recorder, keys and controllers drive it
    rec = Recorder(d, d.begin())
    rec.tick(controls, dt)                                  # rec.state.x, .y, .heading, .u; d.ahead(rec.state) = the turnout it can still set
    text = take(d, rec)                                     # THE one thing to save
    ride = ride_of(worked, text)                            # a ``rail_drive.Ride``, as from a trip

``go`` + pulls and ``go`` - brakes; held on where it stands, it goes backwards, and then ``go`` + brakes: as with a car. ``steer``: a press to the left or right sets the next turnout
ahead that gives a choice, as the driver sees it; one nearer than its blades need stays as it is. Turnouts it meets from behind set
themselves. It slows down by itself for bends, turnouts and the end of the track: a train cannot be driven off the rails.
"""

from __future__ import annotations

import json
import math

import numpy as np

from . import rail_drive as D
from . import rail_pose as RP
from .drive import Limits, Model, State
from .drive_controls import Axis
from .rail_net import Place

FORMAT = 1
EVERY = 0.2                 # s between the metres kept of a take; between them a curve: under 1 mm beside what was driven
FAR = 1500.0                # m ahead that a turnout is looked for
ENDS = 1.0                  # m it stops before the end of the track
TURN = 0.60                 # s the brake has to be held where it stands before it goes the other way
PRESS, LOOSE = 0.5, 0.2     # of the way: a press to a side, and let go again
VIEW = 300.0                # m of the line laid ready at a time


class Driver(Model):
    """One train on one net. What a state's ``own`` holds: ``s`` the metre of its front on ``line``, ``acc``, ``reverse``, ``stood`` (s), ``held`` (a
    side key is still down), ``sets`` = ((second, metre of the turnout, +1 ahead of its front / -1 behind its rear, turnout, drive,
    position), …) so far."""

    kind = "train"
    name = "Train"
    follows = "exact"

    def __init__(self, worked, train, at: Place, sway: float = 1.0):
        self.worked, self.at, self.sway = worked, at, float(sway)
        self.text = train if isinstance(train, str) else ""
        self.train = D.train_of(train) if isinstance(train, str) else train
        self.length = self.train.length
        self.first = _first(worked, self.train, at)
        self.dec, (self.up, _d, soft) = D.braking(self.train), D.SORTS[self.train.sort]
        self.jerk = max(self.up, self.dec) / soft
        self.top = min(self.train.speed / 3.6 or 1e3, 140.0)
        self.axes = {"go": Axis("pedal", 1.5, 3.0), "steer": Axis("return", 8.0, 8.0)}

    # ---- the drive tool's model
    def limits(self, u: float = 0.0) -> Limits:
        return Limits(r_min=0.0, yaw_max=0.0, acc=self.up, dec=self.dec, u_max=self.top, u_reverse=self.top)

    def begin(self) -> State:
        return self._state(State(own={"s": 0.0, "line": self.first, "acc": 0.0, "reverse": False, "stood": 0.0, "held": False, "sets": (), "t": 0.0}), 0.0, 0.0)

    def start(self, x=0.0, y=0.0, heading=0.0, u=0.0) -> State:
        """It stands where it was put on the track, whatever is asked."""
        return self.begin()

    def resume(self, state: State, controls) -> State:
        return state if "line" in state.own else self.begin()

    def _state(self, s: State, v: float, t: float) -> State:
        o = s.own
        line, m = o["line"], np.array([o["s"]])
        self._ready(line, o["s"], 0.0)
        p, a = line.pos(m)[0], line.ahead(m)[0]
        return State(float(p[0]), float(p[1]), math.atan2(a[1], a[0]), v, 0.0, v * float(line.bend(m)[0]), t, o)

    @staticmethod
    def metre(s: State) -> float:
        """The metre of its front at this state. (A recorder's row lies between two steps; what the model keeps is from the later one.)"""
        return s.own["s"] + s.u * (s.t - s.own["t"])

    def _ready(self, line, s: float, room: float) -> None:
        lo, hi = s - 1.03 * self.length - 12.0, s + 12.0
        g = line._grid
        if g is None or g[0] > lo - room or g[1] < hi + room:
            line.ready(lo - room - VIEW, hi + room + VIEW)

    def step(self, s: State, c, dt: float, env=None) -> State:
        o = dict(s.own, s=self.metre(s), t=s.t)
        go = max(-1.0, min(1.0, c.go)) * (-1.0 if o["reverse"] else 1.0)          # on the lever of the way it goes
        if c.stop:
            go = -1.0
        if s.u == 0.0 and go < -PRESS and not c.stop:
            o["stood"] += dt
            if o["stood"] > TURN:
                o["reverse"], o["stood"], go = not o["reverse"], 0.0, -go
        else:
            o["stood"] = 0.0
        way = -1 if o["reverse"] else 1
        if abs(c.steer) < LOOSE:
            o["held"] = False
        elif abs(c.steer) > PRESS and not o["held"]:
            o["held"] = True
            self._set(o, s, 1 if c.steer > 0 else -1)
        # how fast
        line, m, v = o["line"], o["s"], abs(s.u)
        room = v * v / (2.0 * 0.8 * self.dec) + 20.0
        self._ready(line, m, room)
        most = self._most(line, m, way, room)
        if go > 0.0:
            i = np.array([m, m - self.length])
            climb = way * float(np.subtract(*line.pos(i)[:, 2])) / self.length
            held = min(650.0 * float(np.abs(line.bend(np.linspace(m - self.length, m, 9))).mean()), 25.0)
            want = max(D.pulling(self.train, v, held, climb, go), D.SLOWEST * go if v < 1.0 else -1.0)
        else:
            want = self.dec * go - (0.02 if v > 0.0 else 0.0)
        acc = o["acc"] + max(-self.jerk * dt, min(self.jerk * dt, want - o["acc"]))
        if v == 0.0:
            acc = max(acc, 0.0) if go > 0.0 else 0.0
        new = max(v + acc * dt, 0.0)
        if new > most:                                     # it brakes by itself
            new = max(most, v - 1.5 * self.dec * dt, 0.0)
            acc = min((new - v) / dt, acc)
        gone = 0.5 * (v + new) * dt
        end = self._end(line, way)
        if end is not None:
            gone = min(gone, max(way * (end - self._lead(m, way)) - 0.5 * ENDS, 0.0))
        o |= {"s": m + way * gone, "acc": acc if new > 0.0 else 0.0, "t": s.t + dt}
        return self._state(State(own=o), way * new, s.t + dt)

    # ---- the track ahead
    def _lead(self, s: float, way: int) -> float:
        """The metre of the end that goes first."""
        return s if way > 0 else s - self.length

    def _end(self, line, way: int):
        """The metre where the track ends that way, None = it is not in sight."""
        k = 1 if way > 0 else 0
        return (line.last if way > 0 else line.first) if line.short[k] else None

    def _most(self, line, s: float, way: int, room: float) -> float:
        """The most m/s now, so that it can be slow enough everywhere ahead with ordinary braking."""
        lead = self._lead(s, way)
        x = np.arange(0.0, room + 1.0, 1.0)
        dec = 0.8 * self.dec
        k = lead + way * x
        calm = np.sqrt(np.maximum(D.SIDE - D.G * line.cant(k) * np.sign(line.bend(k)) / 1500.0, 0.2) / np.maximum(np.abs(line.bend(k)), 1e-9))
        under = s - np.linspace(0.0, self.length, int(self.length / 2.0) + 2)
        most = min(self.top, float(line.limit(under).min()), float(np.sqrt(np.minimum(line.limit(k), calm) ** 2 + 2.0 * dec * x).min()))
        cab = self.train.cabs[0 if way > 0 else 1]
        end = self._end(line, way)
        if end is not None:
            most = min(most, math.sqrt(2.0 * dec * max(way * (end - lead) - ENDS, 0.0)))
        return most if cab else min(most, D.PUSHED / 3.6)

    def ahead(self, s: State):
        """The next turnout the driver can still set: (``rail_drive.Fork`` as it is seen going that way, the metre of the line where it lies),
        or None."""
        o, way = s.own, -1 if s.own["reverse"] else 1
        line, at = o["line"], self.metre(s)
        lead = self._lead(at, way)
        self._ready(line, at, 0.0)
        p = line.place(lead) if way > 0 else line.place(lead, False)
        p = p if way > 0 else Place(p.track, p.m, -p.way)
        stand = {**line.stand, **{(n, d): v for _m, n, d, v in line.needs(at - self.length, at)}}
        # what the line itself goes over ahead (perhaps back over where it came from) is how the turnouts stand
        lo, hi = (lead, line.last) if way > 0 else (line.first, lead)
        rows = line.needs(lo, hi)
        for _m, n, d, v in (reversed(rows) if way > 0 else rows):
            stand[n, d] = v
        near = abs(s.u) * 7.0 + 1.0                        # (blades need up to 6 s)
        f = D.fork(self.worked, p, FAR, stand, near)
        return None if f is None else (f, lead + way * f.m)

    def _set(self, o: dict, s: State, side: int) -> None:
        """The turnout ahead one way further to the ``side`` (+1 = left)."""
        got = self.ahead(State(s.x, s.y, s.heading, s.u, t=s.t, own=o))
        if got is None:
            return
        f, at = got
        j = f.now - side
        if 0 <= j < len(f.ways):
            way = -1 if o["reverse"] else 1
            row = tuple((round(s.t, 6), at, way, n, d, v) for n, d, v in f.ways[j][0])
            o["line"], o["sets"] = _switched(o["line"], row, o["s"], self.length), (*o["sets"], row)


def _first(worked, train, at: Place):
    p = D._Planner(worked, D.Trip(at=at), train)
    return p.line


def _switched(line, row: tuple, s: float, length: float):
    """The line after the turnouts of ``row`` were set, for a train whose front is at ``s``: the same up to there, another way behind it."""
    at, way = row[0][1:3]
    stand = {**line.stand, **{(n, d): v for _t, _at, _w, n, d, v in row}}
    at -= 0.01 * way                                       # (a hair before it: from there on the turnout decides)
    lo, hi = (min(line.first, s - 1.03 * length - 12.0), at) if way > 0 else (at, max(line.last, s))
    line.reach(lo, hi)
    lo, hi = max(lo, line.first), min(hi, line.last)
    if not hi - lo > 1e-6:
        raise D._Bad("The tracks of this drive are no longer as they were: drive it again")
    return RP.Line(line.worked, line.cut(lo, hi), lo, stand)


# --------------------------------------------------------------------------------------------------------------------
# a take
# --------------------------------------------------------------------------------------------------------------------

def take(driver: Driver, rec) -> str:
    """What was driven, to save: the metre of the train's front every ``EVERY`` s and the turnouts that were set."""
    st = rec.states
    t = np.array([q.t - st[0].t for q in st])
    n = max(int(math.ceil(t[-1] / EVERY - 1e-6)), 1)
    x = np.interp(np.arange(n + 1) * EVERY, t, [driver.metre(q) for q in st])
    x[-1] += st[-1].u * max(n * EVERY - t[-1], 0.0)        # (it runs on to the end of the last step)
    mm = np.rint(1000.0 * x).astype(int)
    sets = [[[round(a[0] - st[0].t, 3), round(a[1], 6), *a[2:]] for a in row] for row in st[-1].own["sets"]]
    return json.dumps({"fmt": FORMAT, "train": driver.text, "at": [driver.at.track, driver.at.m, driver.at.way], "sway": driver.sway,
                       "mm": [int(mm[0]), *np.diff(mm).tolist()], "sets": sets}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class Driven:
    """A stretch of a take, for ``rail_drive.Stretch``: the metres kept, a curve without overshoot between them."""

    def __init__(self, t, x):
        self.t, self.x = np.asarray(t, float), np.asarray(x, float)
        h, d = np.diff(self.t), np.diff(self.x)
        k = d / h
        m = np.zeros(len(self.x))
        a, b, h0, h1 = k[:-1], k[1:], h[:-1], h[1:]
        both = (a > 0.0) & (b > 0.0)                       # (Fritsch - Butland: never past its neighbours)
        w0, w1 = 2.0 * h1 + h0, h1 + 2.0 * h0
        m[1:-1] = np.where(both, (w0 + w1) / (w0 / np.where(both, a, 1.0) + w1 / np.where(both, b, 1.0)), 0.0)
        self.m = m
        self.seconds, self.metres = float(self.t[-1]), float(self.x[-1])

    def ends(self, first: float, last: float) -> None:
        """m/s at both ends (0: it stands there)."""
        for j, v in ((0, first), (-1, last)):
            self.m[j] = min(max(v, 0.0), 3.0 * (self.x[1] - self.x[0] if j == 0 else self.x[-1] - self.x[-2]) / EVERY)

    def at(self, t):
        t = np.clip(np.asarray(t, float), 0.0, self.seconds)
        i = np.clip(np.searchsorted(self.t, t, "right") - 1, 0, len(self.t) - 2)
        h = self.t[i + 1] - self.t[i]
        u, d = (t - self.t[i]) / h, self.x[i + 1] - self.x[i]
        a, b = self.m[i] * h, self.m[i + 1] * h
        p, q = 3.0 * d - 2.0 * a - b, a + b - 2.0 * d
        return self.x[i] + u * (a + u * (p + u * q)), (a + u * (2.0 * p + 3.0 * u * q)) / h, (2.0 * p + 6.0 * u * q) / (h * h)

    when = D.Run.when


def ride_of(worked, text: str, train: RP.Train | None = None) -> D.Ride:
    """The ride of a take. ``ValueError`` in words when it is none, or its tracks are no longer there."""
    try:
        d = json.loads(text)
        if d["fmt"] > FORMAT:
            raise D._Bad("This drive was made by a newer version of the app")
        at = Place(str(d["at"][0]), float(d["at"][1]), int(d["at"][2]))
        s = np.cumsum(np.array(d["mm"], float)) / 1000.0
        sets = [tuple((float(a[0]), float(a[1]), int(a[2]), str(a[3]), int(a[4]), int(a[5])) for a in row) for row in d["sets"]]
        sway, own = float(d.get("sway", 1.0)), d.get("train", "")
        if len(s) < 2 or not np.isfinite(s).all() or not all(sets) or not 0.0 <= sway <= 5.0 or \
                not all(math.isfinite(a[0]) and math.isfinite(a[1]) and a[2] in (1, -1) and a[:3] == row[0][:3] for row in sets for a in row):
            raise ValueError
    except D._Bad:
        raise
    except (TypeError, ValueError, KeyError, IndexError, OverflowError, RecursionError):
        raise D._Bad("This is no drive of a train") from None
    train = train or D.train_of(own)
    line = _first(worked, train, at)
    n, L = len(s), train.length
    for row in sets:
        if row[0][3] not in worked.nodes:
            raise D._Bad("A turnout that was set in this drive is no longer there: drive it again")
    # cut where a turnout was set and where it changed direction
    cuts = {}
    for row in sets:
        cuts.setdefault(min(max(int(math.ceil(row[0][0] / EVERY - 1e-6)), 0), n - 1), []).append(row)
    way = np.sign(np.diff(s))
    out, i, now = [], 0, {}
    while i < n - 1:
        for row in cuts.pop(i, ()):
            line = _switched(line, row, float(s[i]), L)
        d0, j = way[i], i + 1
        while j < n - 1 and way[j] == d0 and j not in cuts:
            j += 1
        line.reach(float(min(s[i], s[j])) - L, float(max(s[i], s[j])))
        off = max(float(max(s[i], s[j])) - line.last, line.first - float(min(s[i], s[j])) + L * 0.999)
        if off > 0.05:
            raise D._Bad("The tracks of this drive are no longer as they were: drive it again")
        run = None if d0 == 0.0 else Driven(EVERY * np.arange(j - i + 1), np.abs(s[i:j + 1] - s[i]))
        out.append(D.Stretch(EVERY * i, EVERY * j, line, float(s[i]), float(s[j]), run))
        now[id(out[-1])] = (i, j)
        i = j
    for a in out:                                          # the speed where a turnout was set under way
        if a.run is not None:
            i, j = now[id(a)]
            speed = [abs(s[k + 1] - s[k - 1]) / (2.0 * EVERY) if 0 < k < n - 1 and way[k] == way[k - 1] else
                     abs(s[-1] - s[-2]) / EVERY if k == n - 1 else 0.0 for k in (i, j)]
            a.run.ends(*speed)
    return D.Ride(worked, train, out, sway)
