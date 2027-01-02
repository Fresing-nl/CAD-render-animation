"""Places for vehicles and the ways in: a truck's deck, a row of bays, a ship's deck, a garage, a lift (task 0895a).

No Blender. Data only: ``Slot`` (one vehicle stands there), ``Lane`` (a way in: ramp, deck, painted lane), ``Deck`` (carries places and
stands differently while loading and on the road), ``Block`` (what is in the way), ``Floor`` (where wheels may go), ``Vehicle`` – together a
``Site``. ``core/park_plan.py`` fills it. How to write one: ``tasks/0895/SLOTS-API.md``.

SI and radians; x, y on the ground, z up, heading anticlockwise from +x. ``moved`` puts a site written in its own frame somewhere else.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, fields, replace

import numpy as np

from . import drive_models
from .drive import length_text, wrap

FORMAT = 1
JOINS = 0.3                       # m: a lane's end this near another lane hangs together with it
MARGIN = 0.15                     # m kept from everything on open ground, mirrors included
BOTH = ("forwards", "backwards")


def _num(v, what: str, lo=None) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{what} is not a number.") from None
    if not math.isfinite(f) or (lo is not None and f < lo):
        raise ValueError(f"{what} is not a number that can be used.")
    return f


def _points(pts, n: int, what: str, least: int) -> tuple:
    try:
        out = tuple(tuple(float(v) for v in p) for p in pts)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{what} needs a list of points.") from None
    out = tuple((*p, 0.0) if n == 3 and len(p) == 2 else p[:n] for p in out)
    if len(out) < least or any(len(p) != n or not all(map(math.isfinite, p)) for p in out):
        raise ValueError(f"{what} needs at least {least} points.")
    return out


def _numbers(q, words: dict) -> None:
    """The fields of ``q`` that are numbers: {name: (what it is, at least, may be None)}."""
    for n, (what, lo, none) in words.items():
        v = getattr(q, n)
        if not (none and v is None):
            _num(v, what, lo)


def _ids(v, what: str) -> tuple:
    v = (v,) if isinstance(v, str) else v
    if not isinstance(v, (tuple, list)) or any(not isinstance(q, str) for q in v):
        raise ValueError(f"{what} needs a list of names.")
    return tuple(v)


def _needs(v, what: str) -> dict:
    if not isinstance(v, dict) or any(not isinstance(q, str) for kv in v.items() for q in kv):
        raise ValueError(f"What {what} needs is said as deck and how it stands.")
    return dict(v)


def _flat(outline) -> bool:
    x, y = np.array(outline).T
    return abs(float(x @ np.roll(y, -1) - y @ np.roll(x, -1))) < 2e-4


# =====================================================================================================================
# the words
# =====================================================================================================================

@dataclass(frozen=True)
class At:
    """How a deck stands, from how its things are written down: ``lift`` m up, ``tilt`` rad (+ = the end towards its heading goes
    up, about its hinge), ``ahead`` m along its heading."""
    lift: float = 0.0
    tilt: float = 0.0
    ahead: float = 0.0


AT = ("lift", "tilt", "ahead")


@dataclass(frozen=True)
class Deck:
    id: str
    states: dict = field(default_factory=lambda: {"road": At()})
    hinge: tuple = (0.0, 0.0, 0.0)
    heading: float = 0.0
    now: str = ""                 # how it stands at first ("": as on the road)
    road: str = "road"
    seconds: float = 12.0
    weight: float | None = None
    on: str = ""

    def __post_init__(self):
        st = {}
        what = f"How the deck {self.id} stands"
        if not isinstance(self.states, dict):
            raise ValueError(f"{what} is a list of names, each with how far up, tilted and ahead.")
        for k, v in self.states.items():
            v = tuple(getattr(v, n) for n in AT) if isinstance(v, At) else v
            if isinstance(v, dict) and set(v) <= set(AT):
                v = tuple(v.get(n, 0.0) for n in AT)
            if not isinstance(v, (tuple, list)) or len(v) > 3:
                raise ValueError(f"{what} as {k!r} is said as lift, tilt and ahead.")
            st[str(k)] = At(*(_num(q, what) for q in v))
        object.__setattr__(self, "states", st)
        object.__setattr__(self, "hinge", _points([self.hinge], 3, f"The hinge of the deck {self.id}", 1)[0])
        if self.road not in st:
            raise ValueError(f"The deck {self.id} does not say how it stands on the road ({self.road!r}).")
        if self.now and self.now not in st:
            raise ValueError(f"The deck {self.id} stands in no way called {self.now!r}.")
        _numbers(self, {"seconds": (f"The time the deck {self.id} takes", 0.0, False), "heading": (f"The heading of the deck {self.id}", None, False),
                        "weight": (f"The weight the deck {self.id} may carry", 0.0, True)})


@dataclass(frozen=True)
class Floor:
    id: str
    outline: tuple
    z: float = 0.0
    on: str = ""

    def __post_init__(self):
        object.__setattr__(self, "outline", _points(self.outline, 2, f"The floor {self.id}", 3))
        _num(self.z, f"The height of the floor {self.id}")
        if _flat(self.outline):
            raise ValueError(f"The points of the floor {self.id} lie on one line.")


@dataclass(frozen=True)
class Block:
    """What may not be driven into, from ``z0`` to ``z1``. Low enough to pass under a body (a kerb), only the wheels mind it."""
    id: str
    outline: tuple
    z0: float = 0.0
    z1: float = 2.5
    on: str = ""

    def __post_init__(self):
        object.__setattr__(self, "outline", _points(self.outline, 2, f"The thing {self.id}", 3))
        if _flat(self.outline):
            raise ValueError(f"The points of {self.id} lie on one line.")
        if not _num(self.z1, f"The height of {self.id}") > _num(self.z0, f"The height of {self.id}"):
            raise ValueError(f"The top of {self.id} lies above its underside.")


@dataclass(frozen=True)
class Lane:
    """A way in. ``open`` = painted on a floor: one turns off it anywhere; else it has edges and is left at its ends."""
    id: str
    points: tuple
    width: float = 3.0
    height: float | None = None
    on: str = ""
    needs: dict = field(default_factory=dict)
    one_way: bool = True
    open: bool = False

    def __post_init__(self):
        object.__setattr__(self, "points", _points(self.points, 3, f"The lane {self.id}", 2))
        object.__setattr__(self, "needs", _needs(self.needs, f"the lane {self.id}"))
        _numbers(self, {"width": (f"The width of the lane {self.id}", 0.1, False), "height": (f"The height of the lane {self.id}", 0.1, True)})
        p = np.array(self.points)
        if np.hypot(*np.diff(p[:, :2], axis=0).T).min() < 1e-6:
            raise ValueError(f"Two points of the lane {self.id} lie on each other.")


@dataclass(frozen=True)
class Slot:
    """A place for one vehicle; the words are in ``tasks/0895/SLOTS-API.md``."""
    id: str
    at: tuple
    heading: float = 0.0
    length: float = 5.0
    width: float = 2.5
    height: float | None = None
    weight: float | None = None
    slope: float = 0.0
    enter: tuple = BOTH
    lane: str = ""
    on: str = ""
    needs: dict = field(default_factory=dict)
    after: tuple = ()
    free: tuple = ()
    stand: str = "middle"
    prefer: float = 0.0
    title: str = ""

    def __post_init__(self):
        object.__setattr__(self, "at", _points([self.at], 3, f"The place {self.id}", 1)[0])
        e = _ids(self.enter, f"How the place {self.id} is entered")
        if not e or any(q not in BOTH for q in e):
            raise ValueError(f"The place {self.id} is entered forwards, backwards or both ways.")
        object.__setattr__(self, "enter", e)
        for n in ("after", "free"):
            object.__setattr__(self, n, _ids(getattr(self, n), f"The place {self.id} ({n})"))
        object.__setattr__(self, "needs", _needs(self.needs, f"the place {self.id}"))
        if self.stand not in ("middle", "front", "rear"):
            raise ValueError(f"A vehicle stands in the middle, at the front or at the rear of the place {self.id}.")
        of = f"of the place {self.id}"
        _numbers(self, {"length": (f"The length {of}", 0.1, False), "width": (f"The width {of}", 0.1, False), "height": (f"The height {of}", 0.1, True),
                        "weight": (f"The weight {of}", 0.0, True), "heading": (f"The heading {of}", None, False),
                        "slope": (f"The slope {of}", -1.0, False), "prefer": (f"How much one likes the place {self.id}", None, False)})

    @property
    def name(self) -> str:
        return self.title or self.id


# ---- vehicles --------------------------------------------------------------------------------------------------------

CAR_ROOF = ((0.0, 0.50), (0.24, 0.68), (0.42, 1.0), (0.78, 1.0), (0.93, 0.74), (1.0, 0.66))
VAN_ROOF = ((0.0, 0.42), (0.15, 0.58), (0.30, 1.0), (1.0, 1.0))
BOX_ROOF = ((0.0, 1.0), (1.0, 1.0))
# height, weight, ground clearance, under the nose, under the tail, mirrors (m ahead of the front axle, beyond the body, from, to), roof line
# – our own choice of what is usual in the class, no make (``drive_car.PRESETS`` has length, width, axles)
USUAL = {
    "Car": (1.66, 1900, 0.18, 0.24, 0.30, (-0.60, 0.12, 0.95, 1.25), CAR_ROOF),
    "Small car": (1.47, 1150, 0.14, 0.20, 0.26, (-0.55, 0.12, 0.85, 1.12), CAR_ROOF),
    "Van": (2.55, 2500, 0.18, 0.24, 0.34, (-0.35, 0.22, 1.15, 1.75), VAN_ROOF),
    "car": (1.50, 1500, 0.15, 0.22, 0.28, (-0.55, 0.12, 0.88, 1.15), CAR_ROOF),
    "truck": (3.60, 9000, 0.25, 0.28, 0.50, (0.95, 0.25, 1.90, 2.90), BOX_ROOF),
    "forklift": (2.15, 4000, 0.10, 0.12, 0.20, None, BOX_ROOF),
    "crane": (3.90, 60000, 0.30, 0.40, 0.45, (1.20, 0.20, 1.90, 2.80), BOX_ROOF),
    "tracked": (3.10, 22000, 0.40, 0.45, 0.45, None, BOX_ROOF),
}


@dataclass(frozen=True)
class Vehicle:
    """``model`` = how it drives (``drive_models.make``); ``at`` = where it stands: (x, y, heading) of the **middle of its body**.
    ``clear`` = under its belly, ``nose`` / ``tail`` = under its front and rear end, ``mirrors`` = (m ahead of the front axle, beyond the
    body on each side, from, to height), ``roof`` = (share of its length from the front, share of its height) …"""
    name: str
    model: object
    at: tuple | None = None
    height: float = 1.5
    weight: float = 1500.0
    clear: float = 0.15
    nose: float = 0.22
    tail: float = 0.28
    mirrors: tuple | None = None
    roof: tuple = CAR_ROOF
    title: str = ""

    def __post_init__(self):
        if self.at is not None:
            object.__setattr__(self, "at", _points([self.at], 3, f"Where {self.name} stands", 1)[0])
        for n, lo in (("height", 0.2), ("weight", 0.0), ("clear", 0.02), ("nose", 0.02), ("tail", 0.02)):
            _num(getattr(self, n), f"The {n} of {self.name}", lo)
        try:
            if self.mirrors is not None:
                object.__setattr__(self, "mirrors", tuple(_num(q, "") for q in self.mirrors) or None)
                if self.mirrors and (len(self.mirrors) != 4 or self.mirrors[1] < 0 or self.mirrors[3] <= self.mirrors[2]):
                    raise ValueError
        except (TypeError, ValueError):
            raise ValueError(f"The mirrors of {self.name} are said as ahead of the front axle, beyond the body, from and to which height.") from None
        roof = _points(self.roof, 2, f"The roof line of {self.name}", 1)
        if any(b[0] < a[0] for a, b in zip(roof, roof[1:])):
            raise ValueError(f"The roof line of {self.name} goes from its front to its rear.")
        object.__setattr__(self, "roof", roof)
        m = self.model
        if not hasattr(m, "ends") or not hasattr(m, "width") or m.follows != "exact":
            raise ValueError(f"{self.name} does not drive on wheels or tracks: it cannot be parked.")

    @property
    def length(self) -> float:
        return float(sum(self.model.ends))

    @property
    def width(self) -> float:
        return float(self.model.width)

    @property
    def middle(self) -> float:
        """The body's middle ahead of the point that follows the path."""
        return 0.5 * (self.model.ends[0] - self.model.ends[1])

    @property
    def axles(self) -> tuple:
        """(front, rear, tyre radius): the middles of the axles before and behind the middle of all of them, ahead of the reference point."""
        ch = getattr(self.model, "chassis", None)
        if ch is None:                                            # on tracks: it rests on their ends
            half = 0.4 * self.length
            return half, -half, 0.35
        xs = [a.x - ch.line for a in ch.axles]
        mid = 0.5 * (max(xs) + min(xs))
        f, r = [x for x in xs if x >= mid], [x for x in xs if x < mid]
        return sum(f) / len(f), sum(r) / len(r) if r else min(xs) - 0.1, min(a.r for a in ch.axles)

    @property
    def wheels(self) -> tuple:
        """The rectangle its tyres stand in: (rear, front, half the width) round the reference point."""
        ch = getattr(self.model, "chassis", None)
        if ch is None:
            return -self.length / 2, self.length / 2, self.width / 2
        xs = [a.x - ch.line for a in ch.axles]
        wide = max(a.track / 2 if not a.only else abs(a.y) for a in ch.axles)
        return min(xs) - 0.15, max(xs) + 0.15, min(wide + 0.13, self.width / 2)

    def mirror_box(self) -> tuple | None:
        """(rear, front, half the width, from, to height) round the reference point."""
        if not self.mirrors:
            return None
        x, out, z0, z1 = self.mirrors
        ch = getattr(self.model, "chassis", None)
        x = x - (ch.line if ch is not None else 0.0)
        return x - 0.12, x + 0.12, self.width / 2 + out, z0, z1

    def under(self, x):
        """How high its underside is above the ground, ``x`` ahead of the reference point (on level ground)."""
        a, b = self.model.ends
        f, r, _ = self.axles
        xs, zs = [-b, min(r, 0.0 - 1e-6 + r), f, a], [self.tail, self.clear, self.clear, self.nose]
        return np.interp(x, xs, zs)

    def over(self, x):
        """How high its roof is there."""
        s = [self.model.ends[0] - q[0] * self.length for q in self.roof][::-1]
        return np.interp(x, s, [q[1] * self.height for q in self.roof][::-1])

    def key(self) -> tuple:
        """All that its way depends on (not its name, nor where it stands)."""
        m = self.model
        return (m.kind, m.name, tuple(m.ends), m.width, m.limits(0.0).r_min, self.axles, self.wheels, self.height, self.clear, self.nose,
                self.tail, self.mirrors, tuple(self.roof))


def _first(names) -> str:
    return repr(sorted(names, key=str)[0])


def vehicle(name: str, kind: str = "car", preset: str = "", at=None, **own) -> Vehicle:
    """A vehicle of the list with the height, weight, clearance and mirrors usual for it; ``own`` = words of ``Vehicle`` to change."""
    m = drive_models.make(kind, preset)
    u = USUAL.get(m.name) or USUAL.get(kind)
    if u is None:
        raise ValueError(f"The app does not know how high a {kind} is: use Vehicle with your own numbers.")
    if set(own) - {f.name for f in fields(Vehicle)}:
        raise ValueError(f"A vehicle has no {_first(set(own) - {f.name for f in fields(Vehicle)})}.")
    q = dict(zip(("height", "weight", "clear", "nose", "tail", "mirrors", "roof"), u))
    return Vehicle(name, m, at, **{**q, "title": m.name, **own})


def fits(slot: Slot, v: Vehicle) -> str:
    """"" = it fits; else why not."""
    why = [f"{length_text(a - b)} too {w}" for a, b, w in (
        (v.length, slot.length, "long"), (v.width, slot.width, "wide"),
        (v.height, slot.height if slot.height is not None else math.inf, "high")) if a > b + 1e-6]
    if slot.weight is not None and v.weight > slot.weight + 1e-6:
        why.append(f"{v.weight - slot.weight:,.0f} kg too heavy")
    return " and ".join(why)


# =====================================================================================================================
# the site
# =====================================================================================================================

@dataclass(frozen=True)
class Site:
    name: str = ""
    slots: tuple = ()
    lanes: tuple = ()
    decks: tuple = ()
    blocks: tuple = ()
    floors: tuple = ()
    margin: float = MARGIN
    weight: float | None = None   # the most all vehicles together may weigh

    def __post_init__(self):
        for n, cls in KIND.items():
            v = getattr(self, n)
            v = tuple(v) if hasattr(v, "__iter__") else (None,)
            if any(not isinstance(q, cls) for q in v):
                raise ValueError(f"The {n} of {self.name or 'these places'} are a list of {cls.__name__}s.")
            object.__setattr__(self, n, v)
        _numbers(self, {"margin": ("The distance to keep", 0.0, False), "weight": ("The weight of all together", 0.0, True)})

    # ---- finding things

    def slot(self, i: str) -> Slot:
        return self._one("slots", i, "place")

    def lane(self, i: str) -> Lane:
        return self._one("lanes", i, "lane")

    def deck(self, i: str) -> Deck:
        return self._one("decks", i, "deck")

    def _one(self, what, i, word):
        for q in getattr(self, what):
            if q.id == i:
                return q
        raise ValueError(f"There is no {word} called {i!r} here.")

    def states(self, road: bool = False) -> dict:
        """How its decks stand at first (or on the road)."""
        return {d.id: d.road if road or not d.now else d.now for d in self.decks}

    def needs(self, slot: Slot, lanes=()) -> dict:
        """How decks must stand to get to a place by these lanes."""
        out = {}
        for q in (*lanes, slot):
            out.update(q.needs)
        return out

    # ---- decks that stand differently

    def transform(self, on: str, states: dict):
        """A function (n x 3 points as written down) -> where they are with the decks standing so; None: they stay."""
        chain = []
        while on:
            d = self.deck(on)
            at = d.states.get(states.get(d.id, d.road))
            if at is None:
                raise ValueError(f"The deck {d.id} stands in no way called {states.get(d.id)!r}.")
            chain.append((d, at))
            on = d.on
            if len(chain) > 20:
                raise ValueError(f"The deck {d.id} rides on itself.")
        chain = [(d, a) for d, a in chain if a != At()]
        if not chain:
            return None

        def move(p):
            p = np.array(p, float).reshape(-1, 3)
            for d, a in chain:
                c, s = math.cos(d.heading), math.sin(d.heading)
                hx, hy, hz = d.hinge
                dx, dy, dz = p[:, 0] - hx, p[:, 1] - hy, p[:, 2] - hz
                f, w = c * dx + s * dy, c * dy - s * dx           # along the deck, to its left
                ct, st = math.cos(a.tilt), math.sin(a.tilt)
                f, dz = f * ct - dz * st + a.ahead, f * st + dz * ct + a.lift
                p = np.column_stack([hx + c * f - s * w, hy + s * f + c * w, hz + dz])
            return p
        return move

    def points(self, lane: Lane, states: dict) -> np.ndarray:
        f = self.transform(lane.on, states)
        return np.array(lane.points) if f is None else f(lane.points)

    def place(self, slot, states: dict | None = None) -> tuple:
        """(x, y, z, heading, pitch) of a place with the decks standing so; pitch + = the nose of one that drove in forwards is higher."""
        q = self.slot(slot) if isinstance(slot, str) else slot
        f = self.transform(q.on, self.states() if states is None else states)
        x, y, z = q.at
        if f is None:
            return x, y, z, q.heading, q.slope
        d = 0.5 * q.length * math.cos(q.slope)
        ends = f([(x + s * d * math.cos(q.heading), y + s * d * math.sin(q.heading), z + s * d * math.tan(q.slope)) for s in (-1, 1)])
        m, v = ends.mean(0), ends[1] - ends[0]
        return (*(float(a) for a in m), math.atan2(v[1], v[0]), math.atan2(v[2], math.hypot(v[0], v[1])))

    def stand(self, slot, v: Vehicle, backwards: bool = False, states: dict | None = None) -> tuple:
        """(x, y, z, heading, pitch) of a vehicle's reference point in a place."""
        q = self.slot(slot) if isinstance(slot, str) else slot
        x, y, z, h, p = self.place(q, states)
        room = max(0.5 * (q.length - v.length), 0.0) * {"middle": 0, "front": 1, "rear": -1}[q.stand]
        ahead = room + (v.middle if backwards else -v.middle)
        d = ahead * math.cos(p)
        out = (x + d * math.cos(h), y + d * math.sin(h), z + d * math.tan(p))
        return (*out, wrap(h + math.pi), -p) if backwards else (*out, h, p)

    # ---- somewhere else, together, kept

    def moved(self, x: float = 0.0, y: float = 0.0, heading: float = 0.0, z: float = 0.0) -> "Site":
        """The same, written in its own frame, put down there."""
        c, s = math.cos(heading), math.sin(heading)

        def xy(p):
            return (x + c * p[0] - s * p[1], y + s * p[0] + c * p[1], *(v + z for v in p[2:]))
        return replace(
            self, slots=tuple(replace(q, at=xy(q.at), heading=wrap(q.heading + heading)) for q in self.slots),
            lanes=tuple(replace(q, points=tuple(xy(p) for p in q.points)) for q in self.lanes),
            decks=tuple(replace(q, hinge=xy(q.hinge), heading=wrap(q.heading + heading)) for q in self.decks),
            blocks=tuple(replace(q, outline=tuple(xy(p) for p in q.outline), z0=q.z0 + z, z1=q.z1 + z) for q in self.blocks),
            floors=tuple(replace(q, outline=tuple(xy(p) for p in q.outline), z=q.z + z) for q in self.floors))

    def renamed(self, before: str) -> "Site":
        """Every id with something before it."""
        def n(i):
            return before + i if i else i

        def ks(d):
            return {n(k): v for k, v in d.items()}
        return replace(
            self, slots=tuple(replace(q, id=n(q.id), title=q.name, lane=n(q.lane), on=n(q.on), needs=ks(q.needs), after=tuple(map(n, q.after)),
                                      free=tuple(map(n, q.free))) for q in self.slots),
            lanes=tuple(replace(q, id=n(q.id), on=n(q.on), needs=ks(q.needs)) for q in self.lanes),
            decks=tuple(replace(q, id=n(q.id), on=n(q.on)) for q in self.decks),
            blocks=tuple(replace(q, id=n(q.id), on=n(q.on)) for q in self.blocks),
            floors=tuple(replace(q, id=n(q.id), on=n(q.on)) for q in self.floors))

    def ids(self) -> dict:
        return {n: [q.id for q in getattr(self, n)] for n in PARTS}

    def check(self) -> list:
        """What is wrong with it, in sentences; [] = it can be used."""
        out, ids = [], self.ids()
        for n, word in PARTS.items():
            twice = {i for i in ids[n] if ids[n].count(i) > 1}
            out += [f"Two {word}s are called {i!r}." for i in sorted(twice)]
        decks = set(ids["decks"])
        for n, word in PARTS.items():
            for q in getattr(self, n):
                if q.on and q.on not in decks:
                    out.append(f"The {word} {q.id} rides on a deck {q.on!r} that is not there.")
                for d, s in getattr(q, "needs", {}).items():
                    if d not in decks:
                        out.append(f"The {word} {q.id} needs a deck {d!r} that is not there.")
                    elif s not in self.deck(d).states:
                        out.append(f"The {word} {q.id} needs the deck {d} to stand as {s!r}, and it cannot.")
        for d in self.decks:
            seen, on = {d.id}, d.on
            while on in decks:
                if on in seen:
                    out.append(f"The deck {d.id} rides on itself.")
                    return out
                seen.add(on)
                on = self.deck(on).on
        for q in self.slots:
            if q.lane and q.lane not in ids["lanes"]:
                out.append(f"The place {q.id} is reached by a lane {q.lane!r} that is not there.")
            out += [f"The place {q.id} names a place {o!r} that is not there." for o in (*q.after, *q.free) if o not in ids["slots"]]
        if out:
            return out
        for q in self.slots:
            if not q.lane:
                continue
            ln = self.lane(q.lane)
            need = {**self.states(), **self.needs(q, (ln,))}
            pts, (x, y, z, h, _p) = self.points(ln, need), self.place(q, need)
            s, off, zl, dirn = along(pts, x, y)
            if ln.open:
                continue
            if abs(off) > 0.05 or abs(zl - z) > 0.15:              # (a car across the hump over a truck's wheels: its middle lies up to 0.11 m under the lane)
                out.append(f"The place {q.id} does not lie on the middle of its lane {ln.id}: {length_text(abs(off))} beside it, "
                           f"{length_text(abs(zl - z))} above or below it.")
            elif abs(wrap(dirn - h)) > math.radians(3.0):
                out.append(f"The place {q.id} does not point the way its lane {ln.id} goes.")
        return out

    def to_data(self) -> dict:
        def plain(q):
            d = {f.name: getattr(q, f.name) for f in fields(q)}
            return {k: ({s: [a.lift, a.tilt, a.ahead] for s, a in v.items()} if k == "states" else v) for k, v in d.items()}
        d = {"format": FORMAT, "name": self.name, "margin": self.margin, "weight": self.weight,
             **{n: [plain(q) for q in getattr(self, n)] for n in PARTS}}
        return json.loads(json.dumps(d))


PARTS = {"slots": "place", "lanes": "lane", "decks": "deck", "blocks": "thing", "floors": "floor"}
KIND = {"slots": Slot, "lanes": Lane, "decks": Deck, "blocks": Block, "floors": Floor}


def site_from(data: dict) -> Site:
    """``Site.to_data`` back; words a newer version added are left out."""
    if not isinstance(data, dict) or not isinstance(data.get("format", 1), int):
        raise ValueError("These places cannot be read.")

    def one(cls, q):
        if not isinstance(q, dict):
            raise ValueError("These places cannot be read.")
        known = {f.name for f in fields(cls)}
        try:
            return cls(**{k: v for k, v in q.items() if k in known})
        except (TypeError, AttributeError):
            raise ValueError("A place, lane or deck misses a part of its description.") from None
    if any(not isinstance(data.get(n, ()), (list, tuple)) for n in KIND):
        raise ValueError("These places cannot be read.")
    return Site(name=str(data.get("name", "")), margin=_num(data.get("margin", MARGIN), "The distance to keep", 0.0),
                weight=data.get("weight"), **{n: tuple(one(c, q) for q in data.get(n, ())) for n, c in KIND.items()})


def join(*sites, name: str = "") -> Site:
    """Several sites as one; an id that is there twice gets its site's name before it. The first one's margin counts."""
    if not sites:
        return Site(name)
    used, out = {n: set() for n in PARTS}, []
    for k, s in enumerate(sites):
        ids = s.ids()
        if any(used[n] & set(ids[n]) for n in PARTS):
            before = f"{s.name or f'site {k + 1}'}: "
            n = 1
            while any(used[p] & {before + i for i in ids[p]} for p in PARTS):
                n += 1
                before = f"{s.name or 'site'} {n}: "
            s = s.renamed(before)
            ids = s.ids()
        for n in PARTS:
            used[n] |= set(ids[n])
        out.append(s)
    w = [s.weight for s in out if s.weight is not None]
    return Site(name or out[0].name, margin=out[0].margin, weight=w[0] if len(w) == 1 and len(out) == 1 else None,
                **{n: tuple(q for s in out for q in getattr(s, n)) for n in PARTS})


def along(pts: np.ndarray, x: float, y: float) -> tuple:
    """(metres along, beside: + = left, height there, direction there) of the nearest place on a line of points (x, y, z)."""
    a, d = pts[:-1], np.diff(pts, axis=0)
    n2 = np.maximum(d[:, 0] ** 2 + d[:, 1] ** 2, 1e-12)
    f = np.clip(((x - a[:, 0]) * d[:, 0] + (y - a[:, 1]) * d[:, 1]) / n2, 0.0, 1.0)
    ex, ey = x - a[:, 0] - f * d[:, 0], y - a[:, 1] - f * d[:, 1]
    k = int(np.argmin(ex * ex + ey * ey))
    ln = np.sqrt(n2)
    side = d[k, 0] * ey[k] - d[k, 1] * ex[k]
    return (float(ln[:k].sum() + f[k] * ln[k]), math.copysign(math.hypot(ex[k], ey[k]), side), float(a[k, 2] + f[k] * d[k, 2]),
            math.atan2(d[k, 1], d[k, 0]))


# =====================================================================================================================
# ready-made
# =====================================================================================================================

def post(id: str, x: float, y: float, size: float = 0.2, height: float = 2.5, z: float = 0.0, on: str = "") -> Block:
    h = size / 2
    return Block(id, ((x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)), z, z + height, on)


def _band(points, thick: float) -> list:
    """One rectangle per stretch of a line, lengthened so that they meet at the corners."""
    p, out = [tuple(map(float, q[:2])) for q in points], []
    for k, (a, b) in enumerate(zip(p[:-1], p[1:])):
        d = math.dist(a, b)
        if d < 1e-9:
            continue
        ux, uy, h = (b[0] - a[0]) / d, (b[1] - a[1]) / d, thick / 2
        e0, e1 = h if k else 0.0, h if k < len(p) - 2 else 0.0
        a, b = (a[0] - ux * e0, a[1] - uy * e0), (b[0] + ux * e1, b[1] + uy * e1)
        out.append(((a[0] + uy * h, a[1] - ux * h), (b[0] + uy * h, b[1] - ux * h), (b[0] - uy * h, b[1] + ux * h), (a[0] - uy * h, a[1] + ux * h)))
    return out


def wall(id: str, points, thick: float = 0.2, height: float = 2.5, z: float = 0.0, on: str = "") -> list:
    """A wall along a line: a list of blocks (``blocks=[*wall(...), post(...)]``)."""
    b = _band(points, thick)
    return [Block(id if len(b) == 1 else f"{id} {k + 1}", q, z, z + height, on) for k, q in enumerate(b)]


def kerb(id: str, points, thick: float = 0.15, height: float = 0.12, z: float = 0.0, on: str = "") -> list:
    return wall(id, points, thick, height, z, on)


def yard(length: float, width: float, x: float = 0.0, y: float = 0.0, name: str = "yard", margin: float = MARGIN) -> Site:
    """An open yard round (x, y) whose edge the wheels do not cross."""
    a, b = length / 2, width / 2
    return Site(name, floors=(Floor(name, ((x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b))),), margin=margin)


def bays(prefix: str, start, direction: float, n: int, angle: float = math.pi / 2, length: float = 5.0, width: float = 2.5, z: float = 0.0,
         side: str = "left", **words) -> tuple:
    """``n`` bays side by side beside a lane. ``start`` = (x, y) where the row begins on the lane's edge, ``direction`` = the way one drives past;
    the bays lie on that ``side`` of it, ``angle`` = how far a vehicle turns to drive in forwards (90°, 60° …; 0 = along a kerb, one
    behind the other)."""
    if side not in ("left", "right"):
        raise ValueError("Bays lie on the left or on the right of a lane.")
    c, s = math.cos(direction), math.sin(direction)
    a, turn = abs(float(angle)), 1.0 if side == "left" else -1.0
    out = []
    for k in range(int(n)):
        if a < 1e-6:
            f, w = (k + 0.5) * length, width / 2
        else:                                                     # the nearest corner of each lies on the row's line
            f = (k + 0.5) * width / math.sin(a) + 0.5 * (length + width / math.tan(a)) * math.cos(a)
            w = 0.5 * (length * math.sin(a) + width * abs(math.cos(a)))
        w *= turn
        out.append(Slot(f"{prefix}{k + 1}", (start[0] + c * f - s * w, start[1] + s * f + c * w, z), wrap(direction + turn * a), length, width,
                        **words))
    return tuple(out)


def in_lane(lane: Lane, lengths, gap: float = 0.3, prefix: str = "", width: float | None = None, end: float = 0.2, **words) -> tuple:
    """Places one behind the other in a lane, the first at its far end: ``lengths`` = of each (a number: as many of that length as go in)."""
    p = np.array(lane.points)
    d = np.hypot(*np.diff(p[:, :2], axis=0).T)
    way, s = np.r_[0.0, np.cumsum(d)], float(d.sum()) - end
    if not hasattr(lengths, "__len__"):
        _num(lengths, f"The length of the places in the lane {lane.id}", 0.1)
        lengths = [float(lengths)] * int((s + gap + 1e-9) // (float(lengths) + gap))
    out = []
    for k, n in enumerate(lengths):
        _num(n, f"The length of the places in the lane {lane.id}", 0.1)
        if s - n < -1e-9:
            break
        m = s - 0.5 * n
        q = [float(np.interp(m, way, p[:, c])) for c in range(3)]
        i = min(int(np.searchsorted(way, m, side="right")) - 1, len(d) - 1)
        v = p[i + 1] - p[i]
        words_k = {"on": lane.on, "height": lane.height, **words}
        out.append(Slot(f"{prefix or lane.id + ' '}{k + 1}", q, math.atan2(v[1], v[0]), float(n), lane.width if width is None else width,
                        slope=math.atan2(v[2], d[i]), lane=lane.id, **words_k))
        s -= n + gap
    return tuple(out)
