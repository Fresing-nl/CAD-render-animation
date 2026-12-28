"""Trains drive on the tracks: from here to there by themselves, as heavy as they are (task 0905e). No Blender.

    trip = Trip(train=consist.write(t), at=Place("t1", 400), goals=(Goal("t7", 120), Goal("t1", 900, wait=20)))
    ride = drive(worked, trip)                 # ValueError in words when it cannot be done
    film = ride.on(np.arange(0, ride.seconds, 1 / 25))
    film.body(3), film.under(3), film.roll(3)  # where vehicle 3, its bogies and wheels are, per frame

**A trip** is the choices, and all a project saves (``to_text``). **A ride** is what comes of them: the way through the net with every
turnout's position, whether the train goes forward or pushes back, when it is where, when the blades move. How it stands on the
rails is ``rail_pose``'s work; driving by hand is ``rail_hand``'s. The hand-over note is ``tasks/0905/DRIVE-API.md``.

A ride is a row of **stretches**: from standing still to standing still along one line, waits, turntables. The metre of the train's
front runs through all of them without a jump, also where it changes direction, so the wheels do too.

It looks right; it is no running-time calculation: pull, brakes and resistance are usual values (``REF-trains.md``, "Weight and
driving", and estimates marked here).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace

import numpy as np

from . import rail_pose as RP
from .rail_line import wrap
from .rail_net import Place

FORMAT = 1
CLEAR = 3.0                 # m a train runs past a turnout beside its own length before it turns back
MOST = 200                  # goals in one trip
BACK = 8.0                  # s it stands before it goes back the other way: the turnout behind it moves
EARLY = 5.0                 # s before the train comes the blades lie still
G = 9.81

# How each sort is driven [estimates that give REF-trains.md's table: a container train 0.15 m/s² at first and 100 km/h in about 3 min]:
# most m/s² speeding up, m/s² braking (a heavy goods train brakes softer), s over which either comes on
SORTS = {"goods": (0.30, 0.42, 3.0), "coaches": (0.50, 0.60, 2.0), "set": (1.00, 0.85, 1.5), "tram": (1.20, 1.10, 1.0), "own": (0.15, 0.20, 1.5)}
USED = 0.80                 # the share of the pull and the power that is used
TURNS = 1.06                # wheels and motors have to be turned too: so much heavier it seems
PUSHED = 40.0               # km/h with a wagon or a coach without a cab in front
SIDE = 0.65                 # m/s² a bend may push aside
ROOM = (12, 24, 48, 96, 192)   # m kept slow before and after a slow place, by how fast it is
SLOWEST = 0.02              # m/s²: a train too heavy for its climb still moves


class _Bad(ValueError):
    """Refused, in words for the user."""


# --------------------------------------------------------------------------------------------------------------------
# the choices
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Goal:
    """Where it goes next. The end of the train that goes first stops there. ``way`` 0 = from either side. ``wait`` = seconds it stands
    there; ``speed`` km/h at most on the way there (0: as fast as it may); ``through``: it goes on without stopping (to choose a way);
    ``avoid`` = tracks it does not use on the way there."""
    track: str
    m: float
    way: int = 0
    wait: float = 0.0
    speed: float = 0.0
    through: bool = False
    avoid: tuple = ()


@dataclass(frozen=True)
class Trip:
    """``train`` = the text of a ``consist`` train, or of the user's own model ({"axles": [[metres to its front, radius], …], "length":, "mass":,
    "speed":, "name":, "gauge":, "middle":} as JSON); ``at`` = where its front stands and which way it looks; ``wait`` = seconds before it
    leaves; ``sway`` = how much it sways and nods (1 = as usual, 0 = not at all)."""
    train: str = ""
    at: Place = Place("", 0.0)
    goals: tuple = ()
    wait: float = 0.0
    speed: float = 0.0
    sway: float = 1.0


def to_text(trip: Trip) -> str:
    """THE one thing to save."""
    g = [{k: (list(v) if isinstance(v, tuple) else v) for k, v in vars(q).items() if k in ("track", "m") or v != getattr(Goal, k, None)}
         for q in trip.goals]
    d = {"fmt": FORMAT, "train": trip.train, "at": [trip.at.track, trip.at.m, trip.at.way], "goals": g}
    d |= {k: getattr(trip, k) for k in ("wait", "speed", "sway") if getattr(trip, k) != getattr(Trip, k)}
    return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def from_text(text: str) -> Trip:
    try:
        d = json.loads(text)
        if d["fmt"] > FORMAT:
            raise _Bad("This trip was made by a newer version of the app")
        t, m, w = d["at"]
        goals = tuple(Goal(**{**{k: v for k, v in g.items() if k in Goal.__dataclass_fields__}, "avoid": tuple(g.get("avoid", ()))})
                      for g in d.get("goals", ()))
        trip = Trip(d.get("train", ""), Place(t, m, w), goals, d.get("wait", 0.0), d.get("speed", 0.0), d.get("sway", 1.0))
    except _Bad:
        raise
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError):
        raise _Bad("This is no trip of a train") from None
    check(trip)
    return trip


def _num(v, words: str, least: float = 0.0, most: float = 1e9) -> None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not least <= v <= most:       # (NaN is never between them)
        raise _Bad(words)


def _speed(v) -> None:
    _num(v, "A speed is a number of km/h, 0 or more", most=1000.0)
    if 0.0 < v < 0.1:
        raise _Bad("A speed is at least 0.1 km/h, or 0: as fast as it may")


def check(trip: Trip) -> None:
    """Refuses in words what is no trip."""
    if not isinstance(trip.train, str) or not isinstance(trip.at, Place) or not isinstance(trip.at.track, str) or \
            not isinstance(trip.goals, tuple) or not all(isinstance(g, Goal) for g in trip.goals):
        raise _Bad("This is no trip of a train")
    _num(trip.at.m, "The place of the train needs a metre", -1e9)
    if trip.at.way not in (1, -1):
        raise _Bad("A train looks one way or the other along its track")
    _num(trip.wait, "A waiting time is a number of seconds, 0 or more", most=1e6)
    _speed(trip.speed)
    _num(trip.sway, "How much it sways is a number from 0 to 5", most=5.0)
    if len(trip.goals) > MOST:
        raise _Bad(f"At most {MOST} places in one trip")
    for i, g in enumerate(trip.goals):
        if not isinstance(g.track, str) or g.way not in (1, 0, -1) or not isinstance(g.through, bool) or \
                not isinstance(g.avoid, tuple) or not all(isinstance(q, str) for q in g.avoid):
            raise _Bad(f"Place {i + 1} of the trip is no place")
        _num(g.m, f"Place {i + 1} of the trip needs a metre", -1e9)
        _num(g.wait, "A waiting time is a number of seconds, 0 or more", most=1e6)
        _speed(g.speed)
    if trip.goals and trip.goals[-1].through:
        raise _Bad("The last place of a trip is where the train stops")


FLANGE = 0.028              # m a rail wheel's rim reaches below the rail's top: the finder measures over it


def own(spec: dict, length: float, middle: float = 0.0, mass: float = 0.0, speed: float = 0.0, gauge: float = 1.435, flange: float = FLANGE) -> str:
    """The text of the user's own model for a trip, from the wheels 0847a's finder found (``vehicle_find.spec_of``): ``length`` and ``middle`` in the
    spec's own x. The axles are called "axle_1" … in the spec's order."""
    rows = []
    for i, a in enumerate(spec.get("axles", ())):
        w = [q["wheel"] for q in a.get("sides", {}).values() if q.get("wheel")]
        if w:
            rows.append([round(sum(q["at"][0] for q in w) / len(w), 6), round(max(q["r"] for q in w) - flange, 6), f"axle_{i + 1}"])
    if not rows:
        raise _Bad("No wheels were found under this model")
    d = {"axles": rows, "length": length, "middle": middle, "mass": mass, "speed": speed, "gauge": gauge, "name": str(spec.get("name") or "Your model")}
    train_of(text := json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return text


def train_of(text: str) -> RP.Train:
    """The train of a trip, ready to run."""
    try:
        d = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        d = None
    if isinstance(d, dict) and "axles" in d:
        rows = d["axles"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 400 or not all(isinstance(q, (list, tuple)) and len(q) >= 2 for q in rows):
            raise _Bad("A model on rails needs the place and the size of its wheels")
        for q in rows:
            _num(q[0], "The place of a wheel is a number of metres", -1000.0, 1000.0)
            _num(q[1], "The radius of a wheel is a number of metres, from 0.01 to 5", 0.01, 5.0)
        for k, words, least, most in (("length", "The length of a model on rails is a number of metres, at most 1000", 0.0, 1000.0),
                                      ("middle", "The middle of a model on rails is a number of metres", -1000.0, 1000.0),
                                      ("mass", "The weight of a model on rails is a number of tonnes, 0 or more", 0.0, 1e6),
                                      ("gauge", "The gauge of a model on rails is a number of metres, from 0.1 to 100", 0.1, 100.0)):
            if k in d:
                _num(d[k], words, least, most)
        _speed(d.get("speed", 0.0))
        return RP.of_axles(rows, float(d.get("length", 0.0)), float(d.get("mass", 0.0)), float(d.get("gauge", 1.435)),
                           name=str(d.get("name") or "Your model"), speed=float(d.get("speed", 0.0)), middle=float(d.get("middle", 0.0)))
    from .vehicles import consist
    t = consist.read(text) if isinstance(d, dict) else None
    if t is None:
        raise _Bad("This is no train")
    return RP.of_row(consist.Row(t))


# --------------------------------------------------------------------------------------------------------------------
# a stretch in time
# --------------------------------------------------------------------------------------------------------------------

class Run:
    """From standing still to standing still: ``at(t)`` -> (metres gone, m/s, m/s²) at the seconds ``t`` after it began. Every pull and
    brake comes on over ``soft`` seconds: the plain curve's mean over that time, worked out exactly, so it ends where it should."""

    def __init__(self, x, v, soft: float):
        x, v = np.asarray(x, float), np.asarray(v, float)
        dt = 2.0 * np.diff(x) / np.maximum(v[1:] + v[:-1], 1e-9)
        self.t = np.concatenate([[0.0], np.cumsum(dt)])
        self.x, self.v = x, v
        self.a = np.append(np.diff(v) / np.maximum(dt, 1e-12), 0.0)
        area = x[:-1] * dt + v[:-1] * dt ** 2 / 2 + self.a[:-1] * dt ** 3 / 6
        self.area = np.concatenate([[0.0], np.cumsum(area)])
        self.soft = min(soft, 0.5 * float(self.t[-1])) if len(x) > 1 else 0.0
        self.seconds = float(self.t[-1]) + self.soft
        self.metres = float(x[-1])

    def _plain(self, t):
        """(area, metres, speed) of the plain curve; before it 0, after it where it ended."""
        c = np.clip(t, 0.0, self.t[-1])
        i = np.clip(np.searchsorted(self.t, c, "right") - 1, 0, max(len(self.t) - 2, 0))
        u = c - self.t[i]
        a, v, x = self.a[i], self.v[i], self.x[i]
        return (self.area[i] + x * u + v * u * u / 2 + a * u ** 3 / 6 + self.metres * np.maximum(t - self.t[-1], 0.0),
                x + v * u + a * u * u / 2, np.where((t < 0.0) | (t > self.t[-1]), 0.0, v + a * u))

    def at(self, t):
        t = np.asarray(t, float)
        if self.soft <= 0.0:
            _i, x, v = self._plain(t)
            return x, v, np.zeros(np.shape(t))
        (i1, x1, v1), (i0, x0, v0) = self._plain(t), self._plain(t - self.soft)
        x = np.clip((i1 - i0) / self.soft, 0.0, self.metres)
        return np.where(t >= self.seconds, self.metres, x), (x1 - x0) / self.soft, (v1 - v0) / self.soft

    def when(self, x):
        """The seconds at which it has gone ``x`` metres."""
        x = np.asarray(x, float)
        lo, hi = np.zeros(np.shape(x)), np.full(np.shape(x), self.seconds)
        for _ in range(48):
            mid = 0.5 * (lo + hi)
            less = self.at(mid)[0] < x
            lo, hi = np.where(less, mid, lo), np.where(less, hi, mid)
        return hi


def _lowest(q, n: int):
    """The lowest of ``q`` over each window of ``n`` that ends there."""
    out, k = np.asarray(q, float), 1
    while k < n:                                           # doubling: a window of 2k is two of k
        step = min(k, n - k)
        out = np.minimum(out, np.concatenate([np.full(step, np.inf), out[:-step]]) if step < len(out) else np.inf)
        k += step
    return out


def braking(train: RP.Train) -> float:
    """m/s² it brakes with in service."""
    down = SORTS[train.sort][1]
    if train.sort == "goods":
        down = max(down - 3.0e-5 * train.mass - 0.05 * min(train.mass / 1000.0, 1.0), 0.20)
    return down


def pulling(train: RP.Train, v: float, held: float, climb: float, share: float = USED) -> float:
    """m/s² it speeds up with at ``v`` m/s with ``share`` of its pull and power; ``held`` ‰ by a bend, ``climb`` m a metre. Below 0: it slows down.
    Something without a motor of its own goes by itself, as fast as its sort."""
    up = SORTS[train.sort][0]
    if train.pull <= 0.0:
        return 0.6 * up * share / USED if share > 0.0 else -0.02
    force = share * min(train.pull, train.power / v if v > 0.1 and train.power > 0.0 else train.pull)
    kmh = 3.6 * v
    return min((force / train.mass - G * (0.002 + 3e-7 * kmh * kmh + 1e-3 * held + climb)) / TURNS, up)


def _run(train: RP.Train, line: RP.Line, a: float, b: float, most: float, pushed: bool, notes: list, caps=()) -> Run:
    """The front goes from the metre ``a`` to ``b`` of the line, at most ``most`` m/s (0: no limit of its own). ``caps`` = [(from metre, to metre,
    m/s)] for the end that goes first."""
    way, D, L = (1 if b >= a else -1), abs(b - a), train.length
    down, soft = braking(train), SORTS[train.sort][2]
    lo, hi = min(a, b) - L - ROOM[-1] - 2.0, max(a, b) + ROOM[-1] + 2.0
    line.ready(lo, hi)
    g = np.arange(lo, hi + 1.0, 1.0)
    k, cant = np.abs(line.bend(g)), -line.cant(g) * np.sign(line.bend(g)) / 1000.0 / 1.5     # (the outer rail higher helps)
    calm = np.sqrt(np.maximum(SIDE + G * cant, 0.2) / np.maximum(k, 1e-9))
    allowed = np.minimum(line.limit(g), calm)
    top = min(q for q in (train.speed / 3.6, most, PUSHED / 3.6 if pushed else 0.0, 1e3) if q > 0.0)
    allowed = np.minimum(allowed, top)
    n = int(math.ceil(L)) + 1
    # the whole train, and before and after it 10 m and what it goes while a brake comes on
    need, slow = 10.0 + 0.55 * soft * allowed, np.full(len(g), np.inf)
    for least, m in zip((0, *ROOM), ROOM):
        part = np.where((need > least) & (need <= m) if m < ROOM[-1] else need > least, allowed, np.inf)
        slow = np.minimum(slow, _lowest(np.append(part, np.full(m, np.inf)), n + 2 * m)[m:])
    push = np.convolve(np.minimum(650.0 * k, 25.0), np.ones(n) / n)[:len(g)]     # a bend holds it back: so many per mille
    cells = int(min(max(D, 40), 200000)) if D > 0 else 1
    x = np.linspace(0.0, D, cells + 1)
    f = a + way * x
    i = np.clip((f - lo).astype(int), 0, len(g) - 2)
    vmax2 = np.minimum(slow[i], slow[i + 1]) ** 2
    for m0, m1, v in caps:
        lead, spare = f if way > 0 else f - L, 1.0 + 0.55 * soft * v
        vmax2 = np.where((lead > min(m0, m1) - spare) & (lead < max(m0, m1) + spare), np.minimum(vmax2, v * v), vmax2)
    climb = way * (line.pos(f)[:, 2] - line.pos(f - L)[:, 2]) / L
    if train.row is not None and train.pull <= 0.0:
        notes.append("Nothing in this train has a motor: it moves by itself here")
    dx = D / cells
    v2, weak = [0.0], False
    held, climb, vmax2 = push[i].tolist(), climb.tolist(), vmax2.tolist()
    for j in range(cells):
        w = v2[-1]
        acc = pulling(train, math.sqrt(w), held[j], climb[j])
        weak |= acc < SLOWEST and w < 0.25 * vmax2[j]
        acc = max(acc, SLOWEST)
        v2.append(min(w + 2.0 * acc * dx, vmax2[j + 1]))
    v2[-1] = 0.0
    for j in range(cells - 1, -1, -1):
        v2[j] = min(v2[j], v2[j + 1] + 2.0 * down * dx)
    if weak:
        notes.append(f"The train is too heavy for its climb: {train.mass:.0f} t, it pulls {train.pull:.0f} kN")
    return Run(x, np.sqrt(np.maximum(v2, 0.0)), soft)


# --------------------------------------------------------------------------------------------------------------------
# the way
# --------------------------------------------------------------------------------------------------------------------

@dataclass
class Part:
    """The legs of a way up to where the train has to stand still: ``why`` "end" | "turn" (it goes back) | "table" (a turntable or
    traverser: ``table`` = its id, from position, to position)."""
    legs: list
    why: str = "end"
    table: tuple = ()

    @property
    def length(self) -> float:
        return sum(abs(g[2] - g[1]) for g in self.legs)


def _parts(route) -> list:
    out, now = [], []
    stops = {round(m, 6): (tid, p, q) for m, tid, p, q in route.stops}
    turns = {round(m, 6) for m in route.turns}
    for g, end in zip(route.legs, route.starts[1:]):
        now.append(g)
        key = round(float(end), 6)
        if key in stops or key in turns:
            out.append(Part(now, "table" if key in stops else "turn", stops.get(key, ())))
            now = []
    return [*out, Part(now)] if now or not out else out


@dataclass(frozen=True)
class Move:
    """A turntable or traverser takes the train along from ``t0`` to ``t1``: turned by ``angle`` about ``at`` and pushed by ``shift``."""
    t0: float
    t1: float
    id: str
    sets: tuple                                            # its position before, after
    at: tuple
    angle: float
    shift: tuple

    def share(self, t):
        u = np.clip((np.asarray(t, float) - self.t0) / (self.t1 - self.t0), 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)


@dataclass(eq=False)
class Stretch:
    """What the train does from ``t0`` to ``t1`` on one ``line``: its front goes from the metre ``a`` to ``b`` (``run``), or it stands."""
    t0: float
    t1: float
    line: RP.Line
    a: float
    b: float
    run: Run | None = None
    move: Move | None = None

    @property
    def way(self) -> int:
        return 1 if self.b >= self.a else -1

    def at(self, t):
        t = np.asarray(t, float)
        if self.run is None:
            return np.full(np.shape(t), self.a), np.zeros(np.shape(t)), np.zeros(np.shape(t))
        x, v, acc = self.run.at(t - self.t0)
        return self.a + self.way * x, self.way * v, self.way * acc


def _takes(node, angle: float, shift) -> float:
    """The seconds a turntable or traverser needs."""
    return max(8.0, node.time * max(abs(angle) / math.pi, float(np.hypot(*shift[:2])) / 20.0))


class _Planner:
    def __init__(self, worked, trip: Trip, train: RP.Train):
        self.worked, self.trip, self.train = worked, trip, train
        self.stand = {k: v for k, v in worked.stands().items()}
        self.stretches, self.notes, self.t = [], [], 0.0
        self.routes = []                                   # [(number of the goal, its route)]
        T, at = train, trip.at
        if at.track not in worked.tracks:
            raise _Bad(f"There is no track '{at.track}'")
        w = worked.tracks[at.track]
        if not w.closed and not -1e-6 <= at.m <= w.length + 1e-6:
            raise _Bad(f"The track {worked.name(at.track)} ends before the place where the train stands")
        legs, left, _w = worked._run(Place(at.track, at.m, -at.way), T.length * 1.03 + 1.0, self.stand)
        back = sum(abs(g[2] - g[1]) for g in legs)
        self.line = RP.Line(worked, [(t, b, a, -d) for t, a, b, d in reversed(legs)], -back, self.stand)
        self.front = 0.0
        self.rear = self._rear(self.line, self.front)
        if left and self.rear < self.line.first - 1e-6:
            raise _Bad(f"The train is {T.length:.1f} m long, from its front there are {math.floor(10.0 * back) / 10.0:.1f} m of track behind it")
        self.stand |= {(n, d): v for _m, n, d, v in self.line.needs(self.rear, self.front)}    # (what lies under it is set for it)
        self._stay(trip.wait)

    def _rear(self, line, front) -> float:
        return float(RP.Stood(self.train, line, front).rear[0])

    def _front(self, line, rear) -> float:
        """The metre of the front with which the train's rear stands at ``rear``."""
        f = rear + self.train.length
        for _ in range(8):
            off = rear - self._rear(line, f)
            f += off
            if abs(off) < 1e-9:
                break
        return f

    def _stay(self, seconds: float) -> None:
        if seconds > 0.0:
            self.stretches.append(Stretch(self.t, self.t + seconds, self.line, self.front, self.front))
            self.t += seconds

    # ---- one goal, or several with those it only passes
    def go(self, goals: list, n: int) -> None:
        """``goals``: the ones it runs through, and the one where it stops; ``n`` = the number of the first (for the words)."""
        best, why = None, ""
        L = self.front - self.rear
        for g in goals:
            if g.track not in self.worked.tracks:
                raise _Bad(f"Place {n + 1} of the trip: there is no track '{g.track}'")
            if g is goals[0] and any(self.rear + 1e-6 < a < self.front - 1e-6 for a, _b in self.line.over(g.track, g.m, g.m)):
                why = "under"
        for first in (1, -1):
            end = self.line.place(self.front) if first > 0 else self.line.place(self.rear, False)
            here = end if first > 0 else replace(end, way=-end.way)
            routes, cost = [], 0.0
            for g in goals:
                r = self.worked.route(here, Place(g.track, g.m, g.way), turn_back=L + CLEAR, avoid=g.avoid)
                if r is None:
                    if why != "under" and self.worked.route(here, Place(g.track, g.m, g.way), turn_back=1.0, avoid=g.avoid) is not None:
                        why = f": there is one, but the track where it has to turn back is too short for its {L:.0f} m"
                    break
                routes.append(r)
                cost += r.length + 50.0 * (len(r.turns) + len(r.stops))
                here = Place(g.track, r.legs[-1][2], r.legs[-1][3])
            else:
                cost += 0.0 if self.train.cabs[0 if first > 0 else 1] else 100.0
                if best is None or cost < best[0]:
                    best = (cost, first, routes)
        if best is None and why == "under":
            raise _Bad(f"Place {n + 1} of the trip lies under the train, and there is no way round to it")
        if best is None:
            on = {self.line.place(self.front).track, self.line.place(self.rear, False).track}
            table = next((q.id for q in self.worked.nodes.values() if q.shape in TABLES and any(t.startswith(q.id + "/") for t in on)), "")
            if table:
                raise _Bad(f"The train stands on {self.worked.name(table)}: a trip begins on a track beside it")
            where = self.worked.name(goals[-1].track)
            raise _Bad(f"There is no way for this train to place {n + len(goals)} of the trip, on {where}{why}")
        _cost, dirn, routes = best
        self.routes += [(n + i, r) for i, r in enumerate(routes)]
        parts, sets, caps, gone = [], [], [], 0.0
        for g, r in zip(goals, routes):
            if g.speed > 0.0:
                caps.append((gone, gone + r.length, g.speed / 3.6))
            more = _parts(r)
            if parts and parts[-1].why == "end":
                more[0] = Part([*parts.pop().legs, *more[0].legs], more[0].why, more[0].table)
            parts += more
            sets += [(gone + m, *q) for m, *q in r.sets]
            gone += r.length
        prev, done = None, 0.0
        for p in parts:
            mine = [(m - done, *q) for m, *q in sets if done - 1e-6 <= m <= done + p.length + 1e-6]
            slow = [(max(a - done, 0.0), b - done, v) for a, b, v in caps if b > done and a < done + p.length]
            dirn = self._part(p, dirn, prev, slow, mine)
            done += p.length
            prev = p
        self._stay(goals[-1].wait)

    def _part(self, p: Part, dirn: int, prev: Part | None, slow: list, sets: list) -> int:
        """Drives one part of the way; gives which end goes first now (1 = its front)."""
        self.stand |= {(node, drive): pos for _m, node, drive, pos in sets}
        T, L, n = self.train, self.front - self.rear, None
        legs = list(p.legs)                                # as it is driven; ``base`` = the metre where this part begins
        if p.why == "table":
            n = self.worked.nodes[p.table[0]]
            if L > n.row.long + 1e-6:
                raise _Bad(f"The train is {L:.0f} m long, {self.worked.name(n.id)} takes {n.row.long:.0f} m")
            q, _a, b, d = legs[-1]
            far = n.row.long if d > 0 else 0.0             # and on over the rest of the bridge
            if abs(far - b) > 1e-9:
                legs.append((q, b, far, d))
        old, turned = [], False
        if prev is None:
            old, base = self.line.cut(self.rear, self.front), self.front if dirn > 0 else self.rear
        elif prev.why == "turn":                           # from here the other end goes first
            dirn, turned = -dirn, True
            base = self.rear if dirn > 0 else self.front
            if p.length < L - 1e-6:
                raise _Bad("The place where the train has to stop lies under it when it turns back")
            self._stay(BACK)
        else:
            legs, dirn = self._table(legs, prev, dirn)
            base = self._middle
        ahead = sum(abs(g[2] - g[1]) for g in legs)
        if prev is not None and prev.why == "table":
            ahead -= self._behind                          # (the half of the bridge behind the middle is in the legs too)
        if dirn > 0:
            line = RP.Line(self.worked, [*old, *legs], base + ahead - sum(abs(g[2] - g[1]) for g in (*old, *legs)), self.stand)
        else:
            line = RP.Line(self.worked, [*((t, b, a, -d) for t, a, b, d in reversed(legs)), *old], base - ahead, self.stand)
        if turned:
            self._same(line)
        elif prev is not None:
            self._turn_table(prev, line)
        end = base + dirn * p.length                       # where the end that goes first has to get
        more = 0.5 * L if p.why == "table" else 0.0        # (a turntable: its middle)
        to = end + more if dirn > 0 else self._front(line, end - more)
        if abs(to - self.front) > 1e-9:
            run = _run(T, line, self.front, to, self.trip.speed / 3.6, not T.cabs[0 if dirn > 0 else 1], self.notes,
                       [(base + dirn * a, base + dirn * b, v) for a, b, v in slow])
            self.stretches.append(Stretch(self.t, self.t + run.seconds, line, self.front, to, run))
            self.t += run.seconds
        self.line, self.front, self.rear = line, to, self._rear(line, to)
        self._middle = end
        return dirn

    def _same(self, line) -> None:
        """Does the train stand on this line as it stood on the last one? Else a part of it was still on the turnout."""
        s = np.arange(self.rear, self.front, 2.0)
        self.line.ready(self.rear, self.front)
        line.ready(self.rear, self.front)
        if np.abs(self.line.pos(s) - line.pos(s)).max() > 1e-3:
            raise _Bad("The train is not clear of the turnout where it has to turn back: the track behind it is too short")

    def _table(self, legs: list, prev: Part, dirn: int) -> tuple:
        """The way off a turntable, the whole bridge in it, and which end goes first there."""
        n = self.worked.nodes[prev.table[0]]
        q, m, _b, way = legs[0]
        old, w = self.line.at(np.array([self._middle])), self.worked.tracks[q].at(np.array([m]))
        if n.shape != "table" and dirn * float(old[1][0] @ (way * w.ahead[0])) < 0.0:
            dirn = -dirn                                   # a traverser does not turn it: out on the side it came from
        far = n.row.long if way < 0 else 0.0
        self._behind = abs(far - m)
        return ([(q, far, m, way), *legs] if self._behind > 1e-9 else legs), dirn

    def _turn_table(self, prev: Part, line) -> None:
        """The bridge goes round, or across, with the train on it."""
        n = self.worked.nodes[prev.table[0]]
        old, new = (q.at(np.array([self._middle])) for q in (self.line, line))
        angle = wrap(math.atan2(new[1][0, 1], new[1][0, 0]) - math.atan2(old[1][0, 1], old[1][0, 0]))
        shift = new[0][0] - old[0][0]
        seconds = _takes(n, angle, shift)
        mv = Move(self.t, self.t + seconds, n.id, tuple(prev.table[1:]), tuple(float(v) for v in old[0][0]), float(angle),
                  tuple(float(v) for v in shift))
        self.stretches.append(Stretch(mv.t0, mv.t1, self.line, self.front, self.front, None, mv))
        self.t = mv.t1


# --------------------------------------------------------------------------------------------------------------------
# the turnouts
# --------------------------------------------------------------------------------------------------------------------

def _zone(worked, node: str, drive: int) -> np.ndarray:
    """The ends (x, y) of the blades that ``drive`` of a turnout moves."""
    known = worked.__dict__.setdefault("_blade_ends", {})
    if (node, drive) not in known:
        gear, out = worked.gear(node), []
        for b in gear.blades:
            if b.drive == drive:
                out += list(gear.ways[b.way][3].at(np.array([b.tip, b.heel]))[0][:, :2])
        known[node, drive] = np.array(out).reshape(-1, 2)
    return known[node, drive]


TABLES = ("table", "traverser")


def zones(worked, line: RP.Line, lo: float, hi: float, room: float = 1.0) -> list:
    """[(from, to, turnout, drive, position)]: the metres of the line between ``lo`` and ``hi`` with blades under the wheels, and ``room`` metres
    before and after them; a turntable's or traverser's edge."""
    rows = line.needs(lo - 60.0, hi + 60.0)
    if not rows:
        return []
    p, ahead = line.at(np.array([q[0] for q in rows]))[:2]
    out = []
    for (m, node, drive, pos), o, a in zip(rows, p, ahead):
        table = worked.nodes[node].shape in TABLES
        x = np.zeros(1) if table else (_zone(worked, node, drive) - o[:2]) @ a[:2]
        x = np.append(x, 0.0) if not len(x) else x
        spare = -0.01 if table else room                   # (a train as long as the bridge stands on it, not over its edge)
        if m + x.max() + spare > lo and m + x.min() - spare < hi:
            out.append((float(m + x.min()) - spare, float(m + x.max()) + spare, node, drive, pos))
    return out


def bridges(worked, passes: list, moves: list, start: dict) -> list:
    """[(from second, to second, turntable or traverser, position before, after)], also when it goes to fetch the train without it. The
    positions are those of ``Node.ports``; it goes round the short way."""
    out = [(m.t0, m.t1, m.id, *m.sets) for m in moves]
    now = {}
    for a, b, node, _drive, pos in sorted(passes):
        was, free = now.get(node, (start.get((node, 0), 0), 0.0))
        if pos != was and not any(m.id == node and free - 1e-6 <= m.t0 and m.t1 <= a + 1e-6 for m in moves):
            half = np.array([0.5 * worked.nodes[node].row.long])
            u, w = (worked.tracks[f"{node}/{int(q)}"].at(half) for q in (was, pos))
            turn = abs(wrap(math.atan2(w.ahead[0, 1], w.ahead[0, 0]) - math.atan2(u.ahead[0, 1], u.ahead[0, 0])))
            need = _takes(worked.nodes[node], turn, w.mid[0] - u.mid[0])
            end = max(a - EARLY, free + 0.1)
            if end - free >= need or free > 0.0:           # (else it stood so from the beginning)
                out.append((max(end - need, free), end, node, was, pos))
        now[node] = (pos, max(b, free))
    return sorted(out)


def blades(worked, passes: list, start: dict) -> dict:
    """{(turnout, drive): [(second, position), …]}, straight lines between them: each lies right ``EARLY`` s before the train gets there and
    never moves under it. ``passes`` = [(from second, to second, turnout, drive, position)]; ``start`` = how they stand at first."""
    rows, out = {}, {}
    for a, b, node, drive, pos in sorted(passes):
        mine = rows.setdefault((node, drive), [])
        if mine and pos == mine[-1][2]:
            mine[-1][1] = max(mine[-1][1], b)
        else:
            mine.append([a, b, pos])
    for key, mine in rows.items():
        need = max(worked.nodes[key[0]].time, 0.1)
        now, free, keys = float(start.get(key, 0)), 0.0, []
        for a, b, pos in mine:
            if pos != now:
                if a - free < need and a == mine[0][0]:           # no time for it: it stood so from the beginning
                    keys = [(0.0, float(pos))]
                else:
                    end = min(max(a - EARLY, free + need), max(a, free))
                    keys += [*([] if keys else [(0.0, now)]), (max(end - need, free), now), (end, float(pos))]
            now, free = float(pos), b
        out[key] = keys or [(0.0, now)]
    return out


# --------------------------------------------------------------------------------------------------------------------
# the ride
# --------------------------------------------------------------------------------------------------------------------

class Ride:
    """What a trip comes to. ``seconds`` long; ``stretches``; ``notes`` = what the user should know, in words; ``blades`` = {(turnout, drive):
    [(second, position), …]}; ``bridges`` = what turntables and traversers do (``bridges``); ``passes`` = [(from second, to second, turnout, drive,
    position)] in which wheels are on its blades: put those of several trains into ``blades`` for the turnouts they share."""

    def __init__(self, worked, train: RP.Train, stretches: list, sway: float = 1.0, notes=(), start: dict | None = None):
        self.worked, self.train, self.stretches, self.sway = worked, train, stretches, float(sway)
        self.seconds = float(stretches[-1].t1)
        passes = []
        for q, lo, hi in self._swept():
            if q.move is not None:
                continue
            for a, b, *what in zones(worked, q.line, lo, hi):
                passes += [(t0, t1, *what) for t0, t1 in self._covers(q, a, b)]
        start = worked.stands() if start is None else start
        turned = [p for p in passes if worked.nodes[p[2]].shape in TABLES]
        self.passes = [p for p in passes if p not in turned]
        self.blades = blades(worked, self.passes, start)
        self.bridges = bridges(worked, turned, [q.move for q in stretches if q.move is not None], start)
        self.notes = list(dict.fromkeys([*train.notes, *notes, *self._fits()]))
        self._rock, self._bumps = {}, {}

    def _swept(self):
        """(stretch, from, to): the metres of each stretch's line the train comes over."""
        L = self.train.length
        return [(q, min(q.a, q.b) - L, max(q.a, q.b)) for q in self.stretches]

    def _covers(self, q: Stretch, lo: float, hi: float) -> list:
        """[(from second, to second)] in which a part of the train is between the metres ``lo`` and ``hi`` in this stretch."""
        L = self.train.length
        near, far = (lo, hi + L) if q.way > 0 else (hi + L, lo)       # where its front is when it comes, when it has gone
        if q.way * (q.b - near) <= 0.0 or q.way * (far - q.a) <= 0.0:
            return []
        if q.run is None:
            return [(q.t0, q.t1)]
        x = np.array([q.way * (near - q.a), q.way * (far - q.a)])
        t = q.t0 + q.run.when(x)
        return [(float(t[0]) if x[0] > 0.0 else q.t0, float(t[1]) if x[1] < q.run.metres else q.t1)]

    def _fits(self) -> list:
        """What of the train does not suit the tracks it comes over."""
        out, tight, steep, gauge = [], 0.0, 0.0, set()
        for q, lo, hi in self._swept():
            q.line.ready(lo, hi)
            s = np.arange(lo, hi + 1.0, 1.0)
            tight = max(tight, float(np.abs(q.line.bend(s)).max()))
            steep = max(steep, float(np.abs(q.line.ahead(s)[:, 2]).max()))
            gauge |= {self.worked.tracks[t].gauge for t, *_g in q.line.cut(lo, hi)}
        from .vehicles import consist
        row = self.train.row
        if row is None:
            v = self.train.vehicles[0]
            return [f"{v.name}: made for {v.gauge * 1000:.0f} mm track, this one is {g * 1000:.0f} mm" for g in sorted(gauge)
                    if abs(g - v.gauge) > 0.006]
        for g in sorted(gauge):
            out += [s.text for s in consist.fits(row, consist.Track(gauge=g))]
        # (a bend's radius is measured in the middle of the track and rounded: 0.5 m is no fault)
        out += [s.text for s in consist.fits(row, consist.Track(radius=1.0 / tight + 0.5 if tight > 1e-6 else None, grade=1000.0 * steep))]
        return out

    # ---- when it is where
    def _parts(self, t):
        """(stretch, which of ``t``) for the seconds ``t``; before the start and after the end it stands."""
        ends = np.array([q.t1 for q in self.stretches])
        i = np.minimum(np.searchsorted(ends, t, "left"), len(ends) - 1)
        return [(self.stretches[j], np.nonzero(i == j)[0]) for j in np.unique(i)]

    def motion(self, t) -> tuple:
        """(metre of the train's front, m/s, m/s²) at the seconds ``t``; + = the way its front looks."""
        t = np.clip(np.atleast_1d(np.asarray(t, float)), 0.0, self.seconds)
        out = tuple(np.zeros(len(t)) for _ in range(3))
        for q, k in self._parts(t):
            for o, v in zip(out, q.at(t[k])):
                o[k] = v
        return out

    def forward(self, t) -> np.ndarray:
        """1 where its front goes first, -1 where it pushes back; standing: as it leaves, at the end as it came (for the lamps)."""
        rows = [q.way if q.run is not None else 0 for q in self.stretches]
        for r in (range(len(rows) - 2, -1, -1), range(1, len(rows))):
            for i in r:
                rows[i] = rows[i] or rows[i + 1 if r.step < 0 else i - 1]
        t = np.atleast_1d(np.asarray(t, float))
        out = np.ones(len(t), int)
        for q, k in self._parts(t):
            out[k] = rows[self.stretches.index(q)] or 1
        return out

    def over(self, track: str, m0: float, m1: float) -> list:
        """[(from second, to second)] in which the train stands or runs over the track between the metres ``m0`` and ``m1`` – for a
        level crossing or a signal."""
        rows = []
        for q, lo, hi in self._swept():
            q.line.reach(lo, hi)
            if q.move is None:
                rows += [c for a, b in q.line.over(track, m0, m1) for c in self._covers(q, a, b)]
        out = []
        for a, b in sorted(rows):
            if out and a - out[-1][1] < 1e-6:
                out[-1] = (out[-1][0], max(b, out[-1][1]))
            else:
                out.append((a, b))
        return out

    def place(self, t: float) -> Place:
        """Where its front is on the net at the second ``t``."""
        q, _k = self._parts(np.array([min(max(t, 0.0), self.seconds)]))[0]
        return q.line.place(float(q.at(np.array([t]))[0][0]))

    def stand(self, t: float) -> dict:
        """{(turnout, drive): position} at the second ``t``."""
        return {k: float(np.interp(t, [a for a, _p in v], [p for _a, p in v])) for k, v in self.blades.items()}

    def on(self, times) -> "Frames":
        return Frames(self, times)

    # ---- swaying
    def rock(self, k: int, t) -> np.ndarray:
        """How vehicle ``k`` sways at the seconds ``t``, n x 3: its top to the right, its front up (rad), metres up. Worked out ``BLOCK`` rows at a time,
        so that a long wait costs nothing."""
        t = np.asarray(t, float)
        x = np.clip(t, 0.0, self.seconds) * RATE
        i = x.astype(np.int64)
        out = np.zeros((len(t), 3))
        for b in np.unique(i // BLOCK):
            if (k, b) not in self._rock:
                self._rock[k, b] = _rock(self, k, int(b))
            m = np.nonzero(i // BLOCK == b)[0]
            rows, j = self._rock[k, b], i[m] - b * BLOCK
            out[m] = rows[j] + (rows[j + 1] - rows[j]) * (x[m] - i[m])[:, None]
        return out


# --------------------------------------------------------------------------------------------------------------------
# swaying
# --------------------------------------------------------------------------------------------------------------------

RATE = 60.0                 # rows a second
BLOCK = 6000                # rows worked out at a time
# How far a body leans out per m/s² that pushes it aside, of 1 g [as measured on usual coaches: 0.2 – 0.4], and how much of the bumps it feels
SOFT = {"goods": (0.20, 1.0), "coaches": (0.35, 0.8), "set": (0.30, 0.8), "tram": (0.25, 1.0), "own": (0.0, 0.0)}
NOD = 0.04                  # rad per g of braking
ROLLS, NODS = (0.9, 0.22), (1.3, 0.22)      # Hz and how fast it dies out: a body on its springs [usual: 0.7 – 1.5 Hz]
AXIS = 0.6                  # m over the rail: it leans about there
WAVES = tuple((2.0 * math.pi / w * math.cos(h), 2.0 * math.pi / w * math.sin(h), p) for w, h, p in (
    (41.0, 0.3, 0.0), (29.0, 1.9, 1.1), (23.0, 1.1, 4.0), (17.0, 2.7, 2.2), (13.0, 0.7, 5.1), (11.0, 2.3, 3.3)))
LEVEL, ACROSS = 0.0011, 0.0011               # m and rad per wave: how unevenly a usual track lies
DIP, SIDEWAYS, WIDE = 0.010, 0.006, 1.2     # at a joint: m down, rad aside, m to either side of it
RAIL = 25.0                 # m between the joints of an old, bolted track


def _bumps(ride: Ride, q: Stretch) -> tuple:
    """(metres, which side) of every rail joint and turnout on the line of a stretch."""
    rows, lo, hi = [], min(q.a, q.b) - 1.03 * ride.train.length - 5.0, max(q.a, q.b) + 5.0
    for tid, a, b, d in q.line.cut(lo, hi):
        w = ride.worked.tracks[tid]
        if w.type.age == "old":
            m = np.arange(math.ceil(min(a, b) / RAIL) * RAIL, max(a, b), RAIL)
            for s in m:
                rows += [(p, 1.0 if round(s / RAIL) % 2 else -1.0) for p, _q in q.line.over(tid, s, s)]
    for a, b, *_what in zones(ride.worked, q.line, lo, hi, 0.0):     # the blades' tips and their heels; a bridge's edge
        rows += [(a, 1.0), (b, -1.0)]
    rows = sorted(set(rows))
    return np.array([r[0] for r in rows]), np.array([r[1] for r in rows])


def _lasts(hz: float, dies: float) -> int:
    """Rows until a bump has died out."""
    return int(7.0 / (dies * 2.0 * math.pi * hz) * RATE)


def _spring(x, hz: float, dies: float):
    """What a mass on a spring does when its foot goes as ``x`` (a row each 1/RATE s); right from the row ``_lasts`` on."""
    w = 2.0 * math.pi * hz
    wd = w * math.sqrt(1.0 - dies * dies)
    t = np.arange(_lasts(hz, dies)) / RATE
    h = np.exp(-dies * w * t) * np.sin(wd * t)
    h /= h.sum()
    y = x - x[0]
    n = 1 << int(math.ceil(math.log2(len(y) + len(h))))
    return x[0] + np.fft.irfft(np.fft.rfft(y, n) * np.fft.rfft(h, n), n)[:len(y)]


def _rock(ride: Ride, k: int, block: int) -> np.ndarray:
    """The rows of one block, and the first of the next."""
    T, v = ride.train, ride.train.vehicles[k]
    before = max(_lasts(*ROLLS), _lasts(*NODS))            # what came before still swings: so many rows
    out = np.zeros((before + BLOCK + 1, 3))
    lean, feel = SOFT[T.sort]
    if ride.sway <= 0.0 or not (lean or feel):
        return out[before:]
    t = np.clip((block * BLOCK - before + np.arange(len(out))) / RATE, 0.0, ride.seconds)
    s, speed, acc = ride.motion(t)
    u = T.middle(k)
    feet = [u + v.u_of(q) for q in v.on] or [u]
    apart = max(feet[0] - feet[-1], 1.0)
    for q, i in ride._parts(t):
        line, x = q.line, s[i]
        if len(i) and q.run is None:
            x = np.full(len(i), q.a)
        lo, hi = float(x.min()) + feet[-1] - 2.0, float(x.max()) + feet[0] + 2.0
        line.ready(min(lo, float(x.min()) - T.length), max(hi, float(x.max())))
        out[i, 0] = lean * (speed[i] ** 2 * line.bend(x + u) + G * line.cant(x + u) / 1000.0 / 1.5) / G
        out[i, 1] = NOD * acc[i] / G
        at, side = ride._bumps.get(id(q)) or ride._bumps.setdefault(id(q), _bumps(ride, q))
        lift, over = [], []
        for f in feet:
            p = line.pos(x + f)
            waves = [np.sin(a * p[:, 0] + b * p[:, 1] + c) for a, b, c in WAVES]
            h, r = LEVEL * sum(waves), ACROSS * (waves[0] - waves[1] + waves[2] - waves[3] + waves[4] - waves[5])
            if len(at):
                j = np.clip(np.searchsorted(at, x + f), 1, max(len(at) - 1, 1))
                for g in (j - 1, np.minimum(j, len(at) - 1)):
                    c = np.maximum(0.0, 1.0 - np.abs(x + f - at[g]) / WIDE)
                    h, r = h - DIP * c, r + SIDEWAYS * c * side[g]
            lift.append(h)
            over.append(r)
        out[i, 0] += feel * 0.5 * (over[0] + over[-1])
        out[i, 1] += feel * (lift[0] - lift[-1]) / apart
        out[i, 2] = feel * 0.5 * (lift[0] + lift[-1])
    for j, how in enumerate((ROLLS, NODS, NODS)):
        out[:, j] = _spring(out[:, j], *how)
    return ride.sway * out[before:]


# --------------------------------------------------------------------------------------------------------------------
# at moments
# --------------------------------------------------------------------------------------------------------------------

class Frames:
    """The train at the seconds ``t`` (any, in any order). A pose = (places n x 3, axes n x 3 x 3); ``rail_pose.quats`` makes keys of the axes."""

    def __init__(self, ride: Ride, times):
        self.ride = ride
        self.t = np.clip(np.atleast_1d(np.asarray(times, float)), 0.0, ride.seconds)
        if not len(self.t) or not np.isfinite(self.t).all():
            raise ValueError("No moment is asked for")
        self.s, self.v, self.a = ride.motion(self.t)
        self._on = [(q, k, RP.Stood(ride.train, q.line, self.s[k])) for q, k in ride._parts(self.t)]

    def _moved(self, q: Stretch, k, pose):
        """A pose on a turntable that goes round."""
        if q.move is None:
            return pose
        p, R = pose
        u = q.move.share(self.t[k])
        a, at = q.move.angle * u, np.array(q.move.at)
        c, s, o = np.cos(a), np.sin(a), np.zeros(len(a))
        turn = np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, o + 1.0], -1)], 1)
        return at + np.einsum("nij,nj->ni", turn, p - at) + u[:, None] * np.array(q.move.shift), turn @ R

    def _all(self, one):
        """``one(stood)`` -> {name: pose or row} of every stretch, put together."""
        out = {}
        for q, k, st in self._on:
            for name, v in one(st).items():
                v = self._moved(q, k, v) if isinstance(v, tuple) else v
                if name not in out:
                    out[name] = tuple(np.zeros((len(self.t), *x.shape[1:])) for x in v) if isinstance(v, tuple) else np.zeros(len(self.t))
                for o, x in zip(out[name], v) if isinstance(v, tuple) else ((out[name], v),):
                    o[k] = x
        return out

    def body(self, k: int, sway: bool = True) -> tuple:
        """The body of vehicle ``k``: its zero (the middle, on the rails' height) and its own x, y, z."""
        p, R = self._all(lambda st: {"": st.body(k)})[""]
        if not sway or self.ride.sway <= 0.0:
            return p, R
        roll, nod, lift = self.ride.rock(k, self.t).T
        way = self.ride.train.vehicles[k].way
        cr, sr, cn, sn, o = np.cos(way * roll), np.sin(way * roll), np.cos(way * nod), np.sin(way * nod), np.zeros(len(self.t))
        lean = np.stack([np.stack([o + 1.0, o, o], -1), np.stack([o, cr, -sr], -1), np.stack([o, sr, cr], -1)], 1)
        tip = np.stack([np.stack([cn, o, -sn], -1), np.stack([o, o + 1.0, o], -1), np.stack([sn, o, cn], -1)], 1)
        new = R @ lean @ tip
        return p + AXIS * (R[..., 2] - new[..., 2]) + lift[:, None] * R[..., 2], new

    def under(self, k: int) -> dict:
        """{beam, bogie or wheelset: its pose} of vehicle ``k``; a wheelset not rolled."""
        return self._all(lambda st: st.under(k))

    def within(self, k: int) -> dict:
        """The same, seen from the vehicle's body (which sways): what its bogies do in a scene where they hang on it."""
        p, R = self.body(k)
        back = np.swapaxes(R, 1, 2)
        return {n: (np.einsum("nij,nj->ni", back, q - p), back @ A) for n, (q, A) in self.under(k).items()}

    def roll(self, k: int) -> dict:
        """{wheelset: radians it has turned, + = as its vehicle's own front looks}, from the start of the ride's metres; no jumps."""
        return self._all(lambda st: st.roll(k))

    def coupling(self, i: int, sway: bool = True) -> dict:
        """``Stood.coupling`` between the vehicles ``i`` and ``i + 1``, as they sway."""
        return self._on[0][2].coupling(i, (self.body(i, sway), self.body(i + 1, sway)))


def drive(worked, trip: Trip, train: RP.Train | None = None) -> Ride:
    """The ride of a trip; ``ValueError`` in words when it cannot be done."""
    check(trip)
    p = _Planner(worked, trip, train or train_of(trip.train))
    some = []
    for i, g in enumerate(trip.goals):
        some.append(g)
        if not g.through:
            p.go(some, i + 1 - len(some))
            some = []
    if not p.stretches:
        p.stretches.append(Stretch(0.0, 0.0, p.line, p.front, p.front))
    ride = Ride(worked, p.train, p.stretches, trip.sway, p.notes)
    ride.routes = p.routes
    return ride


# --------------------------------------------------------------------------------------------------------------------
# another way
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Fork:
    """A turnout ahead that gives a choice: ``m`` metres away, ``ways`` from left to right = [(what it needs ((turnout, drive, position), …),
    the place just behind it)], ``now`` = the one it stands for."""
    m: float
    node: str
    ways: tuple
    now: int


def fork(worked, place: Place, far: float, stand: dict | None = None, skip: float = 0.0) -> Fork | None:
    """The next turnout within ``far`` metres of ``place`` (looking its way) that gives a choice, more than ``skip`` metres away."""
    stand = worked.stands() if stand is None else stand
    gone, legs = 0.0, worked._run(place, far, stand)[0]
    for i, (tid, a, b, d) in enumerate(legs):
        rows = {}
        for e in worked.exits[(tid, d)]:
            x = d * (e.m - a)
            if e.node and worked.nodes[e.node].shape not in TABLES and -1e-9 <= x <= abs(b - a) + 1e-9 and gone + x > skip - 1e-9:
                rows.setdefault((round(x, 6), e.node), []).append(e)
        for (x, node), es in sorted(rows.items()):
            ways = [(tuple(e.needs), Place(*e.to)) for e in es if e.to is not None]
            straight = next((e.stay for e in es if e.stay is not None and e.to is not None), None)
            if straight is not None:
                ways.append((tuple(straight), Place(tid, float(a + d * x), d)))
            if len(ways) < 2 or i and x < 1e-6 and ways[-1][1].track == tid and straight is None:
                continue
            if straight is not None and worked.nodes[node].shape == "three_way":     # its second pair of blades is a part of the choice
                more = fork(worked, ways[-1][1], worked.nodes[node].row.shift + 1e-6, {**stand, **{(q, k): v for q, k, v in straight}}, 1e-3)
                if more is not None and more.node == node:
                    ways[-1:] = [(tuple(dict.fromkeys((*straight, *needs))), p) for needs, p in more.ways]
            here = worked.tracks[tid].at(np.array([a + d * x]))
            left = []
            for needs, p in ways:
                q = worked._run(p, 30.0, {**stand, **{(n, k): v for n, k, v in needs}})[0][-1]
                w = worked.tracks[q[0]].at(np.array([q[2]]))
                left.append(float((w.mid[0] - here.mid[0]) @ (d * here.left[0])))
            order = np.argsort(-np.array(left), kind="stable")
            ways = tuple(ways[j] for j in order)
            now = next((j for j, (needs, _p) in enumerate(ways) if all(abs(stand.get((n, k), 0) - v) < 0.5 for n, k, v in needs)), 0)
            return Fork(gone + x, node, ways, now)
        gone += abs(b - a)
    return None


def other_way(worked, trip: Trip, node: str, train: RP.Train | None = None) -> Trip:
    """The trip with the other way taken at a turnout on its way, still to the same places: the click on a turnout that lies on the way.
    At a turnout with three ways: the next one to the right, then again from the left. ``ValueError`` in words when there is none."""
    train = train or train_of(trip.train)
    ride = drive(worked, trip, train)
    met = _choices(worked, ride, node)
    if not met:
        if node not in worked.nodes:
            raise _Bad(f"There is no turnout '{node}'")
        if any(q == node for _n, r in ride.routes for _m, q, *_x in r.sets):
            raise _Bad(f"The train comes from behind at {worked.name(node)}: there is only one way on")
        raise _Bad(f"The train does not come through {worked.name(node)}")
    n, f = met[0]
    goals, k, was = list(trip.goals), n, False
    if goals[k].through and _behind(worked, node, goals[k]):                 # it was put there by an earlier click
        del goals[k]
        was = True
    elif k and goals[k - 1].through and _behind(worked, node, goals[k - 1]):
        k -= 1
        del goals[k]
        was = True
    for step in range(1, len(f.ways)):
        needs, p = f.ways[(f.now + step) % len(f.ways)]
        q = _clear(worked, node, p, needs)
        for own in ((False, True) if was else (True,)):    # first without a place on the way: perhaps it was only the last click
            put = [replace(goals[k], track=q.track, m=q.m, way=q.way, wait=0.0, through=True)] if own else []
            new = replace(trip, goals=(*goals[:k], *put, *goals[k:]))
            try:
                got = drive(worked, new, train)
            except ValueError:
                continue
            there = _choices(worked, got, node)
            if there and there[0][1].ways[there[0][1].now][0] == needs and \
                    (not own or sum(len(g.turns) for _i, g in got.routes) <= sum(len(g.turns) for _i, g in ride.routes)):
                return new
    raise _Bad(f"There is no other way on from {worked.name(node)} to where the train goes")


def _choices(worked, ride: Ride, node: str) -> list:
    """[(number of the goal, ``Fork`` with the way it took as ``now``)] for every time the train meets the blades of ``node`` first."""
    out = []
    for n, r in ride.routes:
        gone = 0.0
        for tid, a, b, d in r.legs:
            skip = 0.0
            while (f := fork(worked, Place(tid, a, d), abs(b - a) + 1e-6, None, skip)) is not None and f.m <= abs(b - a) + 1e-6:
                skip = f.m + 1e-3
                if f.node != node:
                    continue
                far = worked.nodes[node].row.shift + 1e-3 if worked.nodes[node].shape == "three_way" else 1e-3
                have = {(q, i, v) for m, q, i, v in r.sets if gone + f.m - 1e-3 <= m <= gone + f.m + far}
                now = [j for j, (needs, _p) in enumerate(f.ways) if set(needs) <= have]
                if now:
                    out.append((n, replace(f, now=now[0])))
                skip += far
            gone += abs(b - a)
    return out


def _clear(worked, node: str, p: Place, needs) -> Place:
    """The place a little behind a turnout's way."""
    n = worked.nodes[node]
    far = max(n.row.front + n.row.blade, 5.0) + 5.0
    legs, left, _w = worked._run(p, far, {**worked.stands(), **{(q, k): v for q, k, v in needs}})
    tid, a, b, d = legs[0]                                 # on the way's own track: the net after it does not matter
    return Place(tid, float(0.5 * (a + b)), d)


def _behind(worked, node: str, g: Goal) -> bool:
    """Was this place put behind that turnout by ``other_way``?"""
    for (tid, d), es in worked.exits.items():
        for e in es:
            if e.node == node:
                for needs, p in ((e.needs, e.to and Place(*e.to)), (e.stay, Place(tid, e.m, d))):
                    if needs is None or p is None:
                        continue
                    q = _clear(worked, node, p, needs)
                    if q.track == g.track and q.way == g.way and abs(q.m - g.m) < 1e-6:
                        return True
    return False
