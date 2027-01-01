"""A train: vehicles behind one another, each either way round (task 0905a; no Blender). What to do with it: ``tasks/0905/TRAIN-API.md``.

A train is a plain dict of choices: ``{"fmt": 1, "cars": [{"v": <the vehicle's text as a dict>, "turned": False, "set": 0}, …]}``, the first car
at the front. Cars with the same ``set`` above 0 came as one unit and stay together. ``write`` / ``read`` turn it into the text a project stores.

``Row(t)`` works it out: where every car, bogie and axle is, metres **behind the train's front**; what it weighs, with what a hanging body or a
shared bogie puts on its neighbour; and ``faults()``: what does not go together, in sentences. ``fits(row, Track(…))`` holds it against a track.
Two coupled vehicles stand exactly their lengths over the couplings apart: buffers touch.
"""
from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass, field
from typing import Optional

from . import spec as SP
from . import train_frame as F
from . import words
from .modular import small, values

FORMAT = 1
MOST = 400                              # cars in one train
OVERLAP = .05                           # metres two buffers' heads must still cover each other in a bend; less = they can lock behind one another
STANDING = 5.0                          # kg a tonne that a standing train takes to get going on the level [estimate]
UP, DOWN = .23, .16                      # metres a door's floor may stand above and below the platform's edge (REF-trains.md, gap to the step)
MIXED = ("c20", "c30", "c40", "c45")     # what ``mixed`` changes, how often each colour comes, and whose they are (all invented; "" = no name)
COLOURS = {"rust": 5, "blue": 3, "grey": 3, "brown": 2, "white": 2, "green": 2, "orange": 1.5, "navy": 1.5, "sand": 1}
OWNERS = ("", "", "NOORDERLICHT", "HALMERICK", "DORVENBEEK", "VELTARA", "OSTREMAR", "KESTRAL LINE")
OTHER = {"front": "rear", "rear": "front"}


@dataclass(frozen=True)
class Track:
    """What a train is held against. None = not looked at. Numbers of real tracks: ``tasks/0904/REF-track.md``."""
    gauge: Optional[float] = None       # metres between the rails
    radius: Optional[float] = None      # the tightest bend
    axle: Optional[float] = None        # tonnes an axle may weigh
    platform: Optional[float] = None    # the platform's length
    edge: Optional[float] = None        # its height above the rail
    outline: Optional[tuple] = None     # (width, height) of the room there is, the track in its middle; in a bend a long vehicle takes more of it
    wider: float = 0.0                  # metres more of it on each side in this bend, where one knows it (a real track has some in tight bends)
    grade: Optional[float] = None       # the steepest climb, metres a kilometre
    wire: Optional[bool] = None         # is there a wire above it


@dataclass(frozen=True)
class Say:
    """One sentence, and the cars it is about (their numbers from the front, 0 = the first)."""
    text: str
    cars: tuple = ()


# --------------------------------------------------------------------------------------------- put together
def vehicle(what) -> dict:
    """A vehicle's text from a start's id ("container_60"), or a text itself."""
    if isinstance(what, str):
        s = F.module("start", what)
        if s is None:
            raise ValueError(f"There is no vehicle '{what[:60]}'")
        return SP.read(SP.write(SP.new(s.kind, design="rail_" + s.id)))
    sp = copy.deepcopy(what)
    if not isinstance(sp, dict) or not isinstance(sp.get("kind"), str) or not sp["kind"].startswith("rail_"):
        raise ValueError("Only rail vehicles go into a train")
    if SP.problems(sp):
        raise ValueError(SP.problems(sp)[0])
    return SP.read(SP.write(sp))


def unit(i: str, turned: bool = False, **own) -> list:
    """The cars of a ready row, front to back: ``unit("regional", cars="4")``. ``own`` = the unit's choices."""
    m = F.module("unit", i)
    if m is None:
        raise ValueError(f"There is no train '{str(i)[:60]}'")
    names = {f.id: f for f in m.fields}
    for n, v in own.items():
        if n not in names or not names[n].takes(v):
            raise ValueError(f"{m.label}: {names[n].label + ' ' + repr(v) if n in names else 'it'} is not {'known' if n in names else 'a choice of it: ' + str(n)[:40]}")
    out = []
    for start, choices, back in m.cars(values(m, own, {})):
        s = F.module("start", start)
        out.append({"v": SP.read(SP.write(SP.new(s.kind, design="rail_" + s.id, **choices))), "turned": bool(back), "set": 1})
    return backwards(out) if turned else out


def backwards(cars: list) -> list:
    """The same cars the other way round."""
    return [{**c, "turned": not c["turned"]} for c in reversed(cars)]


def new(*items) -> dict:
    """A train from front to back. An item is a start's id, a vehicle's text, a unit ``("unit", id, {choices})``, a list of cars (from ``unit``),
    or any of them several times: ``("container_60", 12)``."""
    t = {"fmt": FORMAT, "cars": []}
    for it in items:
        t = add(t, it)
    return t


def cars_of(item) -> list:
    if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], int) and not isinstance(item[1], bool):
        if not 1 <= item[1] <= MOST:
            raise ValueError(f"From 1 to {MOST} vehicles")
        return [copy.deepcopy(c) for k in range(item[1]) for c in _numbered(cars_of(item[0]), k)]
    if isinstance(item, tuple) and item[:1] == ("unit",) and len(item) in (2, 3):
        return unit(item[1], **(item[2] if len(item) == 3 else {}))
    if isinstance(item, list):
        return [c for it in item for c in ([copy.deepcopy(it)] if isinstance(it, dict) and "v" in it else cars_of(it))]
    return [{"v": vehicle(item), "turned": False, "set": 0}]


def _numbered(cars: list, k: int) -> list:
    most = max((c["set"] for c in cars), default=0)
    out = []
    for c in cars:
        sp = c["v"]
        f = SP.field_of(sp, "number") if k else None
        if f is not None:
            number = words.counted(_number(sp), k)
            if not f.takes(number):
                raise ValueError(f"{f.label}: {f.why(number)}. Shorten the first number before repeating it")
            sp = {**sp, "number": number}
        out.append({**c, "v": sp, "set": c["set"] + k * most if c["set"] else 0})
    return out


def add(t: dict, item, at: Optional[int] = None, turned: bool = False) -> dict:
    """The train with this in it, ``at`` = before which car (None = at the rear). Within a unit nothing goes."""
    cars, more = list(t["cars"]), cars_of(item)
    at = len(cars) if at is None else at
    if not _whole(at) or not 0 <= at <= len(cars):
        raise ValueError(f"The train has {len(cars)} vehicles")
    _between(cars, at)
    if len(cars) + len(more) > MOST:
        raise ValueError(f"At most {MOST} vehicles in one train")
    top = max((c["set"] for c in cars), default=0)
    more = [{**c, "set": c["set"] + top if c["set"] else 0} for c in (backwards(more) if turned else more)]
    return {**t, "cars": cars[:at] + more + cars[at:]}


def _whole(k) -> bool:
    return isinstance(k, int) and not isinstance(k, bool)


def _between(cars, at) -> None:
    if 0 < at < len(cars) and cars[at]["set"] and cars[at]["set"] == cars[at - 1]["set"]:
        raise ValueError("These cars stay together: take the whole unit, or take it apart first")


def together(t: dict, k: int) -> tuple:
    """(first, behind the last) of the cars that stay together with car ``k``."""
    cars = t["cars"]
    if not _whole(k) or not 0 <= k < len(cars):
        raise ValueError(f"The train has {len(cars)} vehicles")
    a, b, s = k, k + 1, cars[k]["set"]
    while s and a > 0 and cars[a - 1]["set"] == s:
        a -= 1
    while s and b < len(cars) and cars[b]["set"] == s:
        b += 1
    return a, b


def remove(t: dict, k: int) -> dict:
    """The train without car ``k`` – a unit goes whole."""
    a, b = together(t, k)
    return {**t, "cars": t["cars"][:a] + t["cars"][b:]}


def turn(t: dict, k: int) -> dict:
    """Car ``k`` the other way round – a unit turns whole."""
    a, b = together(t, k)
    return {**t, "cars": t["cars"][:a] + backwards(t["cars"][a:b]) + t["cars"][b:]}


def reverse(t: dict) -> dict:
    """The same train seen from its other end."""
    return {**t, "cars": backwards(t["cars"])}


def apart(t: dict, k: int) -> dict:
    """The unit of car ``k`` taken apart: from now on its cars are single ones."""
    a, b = together(t, k)
    return {**t, "cars": [{**c, "set": 0} if a <= i < b else c for i, c in enumerate(t["cars"])]}


def replaced(t: dict, k: int, sp: dict) -> dict:
    """The train with another text for car ``k`` (its own choices changed with ``spec.change``)."""
    together(t, k)
    return {**t, "cars": [{**c, "v": vehicle(sp)} if i == k else c for i, c in enumerate(t["cars"])]}


def mixed(t: dict, seed: int = 0) -> dict:
    """The train with different containers on its wagons, as a real one has them: colour, height, whose they are, which goes first (task 0905c2). What somebody chose himself on a container
    stays. The same seed gives the same train; the length and the weights stay as they are."""
    out = []
    for k, c in enumerate(t["cars"]):
        f = SP.field_of(c["v"], "loads")
        boxes = {o.id: o for o in f.options} if f is not None else {}
        have = [SP.entry(q) for q in SP.value(c["v"], "loads") or ()] if boxes else []
        if not have or not all(i in MIXED for i, _own in have):
            out.append(c)
            continue
        rnd = random.Random(f"{seed}/{k}")
        loads = []
        for i, own in have:
            tall = next(f for f in boxes[i].fields if f.id == "tall")
            loads.append([i, {"tall": rnd.choice(tall.options).id, "colour": rnd.choices(list(COLOURS), list(COLOURS.values()))[0], "mark": rnd.choice(OWNERS), **own}])
        if rnd.random() < .5:
            loads.reverse()
        out.append({**c, "v": SP.read(SP.write({**c["v"], "loads": loads}))})
    return {**t, "cars": out}


def split(t: dict, at: int) -> tuple:
    """Uncoupled before car ``at``: (the front part, the rear part)."""
    if not _whole(at) or not 0 < at < len(t["cars"]):
        raise ValueError("There is nothing to uncouple there")
    _between(t["cars"], at)
    return {**t, "cars": t["cars"][:at]}, {**t, "cars": t["cars"][at:]}


def join(a: dict, b: dict) -> dict:
    """``b`` coupled behind ``a``."""
    return add(a, list(b["cars"]))


# --------------------------------------------------------------------------------------------- the text
def write(t: dict) -> str:
    """The text a project stores: equal cars behind one another are written once, with how many (``up``: each has the next number)."""
    out, bare = [], lambda r: {**{k: v for k, v in r.items() if k not in ("n", "up")}, "v": {k: v for k, v in r["v"].items() if k != "number"}}
    for c in t["cars"]:
        row = {"v": json.loads(SP.write(c["v"]))}
        if c["turned"]:
            row["turned"] = True
        if c["set"]:
            row["set"] = c["set"]
        last = out[-1] if out else None
        n = last.get("n", 1) if last else 0
        if last and "up" not in last and {k: v for k, v in last.items() if k != "n"} == row:
            last["n"] = n + 1
        elif last and row["v"].get("number") and (n == 1 or "up" in last) and bare(last) == bare(row) and row["v"]["number"] == words.counted(_number(last["v"]), n):
            last["n"], last["up"] = n + 1, True
        else:
            out.append(row)
    return json.dumps({**{k: v for k, v in t.items() if k != "cars"}, "fmt": FORMAT, "cars": out}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _number(v: dict) -> str:
    return v.get("number") or words.automatic(v)


def read(text: str) -> Optional[dict]:
    """A train from its text, or None when it is none. A vehicle this app does not know stays in it; ``Row(t).faults()`` names it."""
    try:
        d = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("cars"), list):
        return None
    cars = []
    for c in d["cars"]:
        if not isinstance(c, dict) or not isinstance(c.get("v"), dict):
            return None
        sp = SP.read(json.dumps(c["v"]))
        n, s = c.get("n", 1), c.get("set", 0)
        if sp is None or not all(isinstance(q, int) and not isinstance(q, bool) for q in (n, s)) or not 1 <= n <= MOST or s < 0 or not isinstance(c.get("turned", False), bool):
            return None
        up = c.get("up") is True and SP.field_of(sp, "number") is not None
        cars += [{"v": sp if k == 0 else {**copy.deepcopy(sp), "number": words.counted(_number(sp), k)} if up else copy.deepcopy(sp), "turned": c.get("turned") is True, "set": s} for k in range(n)]
    return {**d, "fmt": FORMAT, "cars": cars} if len(cars) <= MOST else None


# --------------------------------------------------------------------------------------------- worked out
@dataclass
class Car:
    """One vehicle in its place. ``at`` = its own zero (its middle), metres behind the train's front."""
    k: int
    sp: dict
    lay: object
    turned: bool
    set: int
    at: float
    axles: dict = field(default_factory=dict)       # set_1 … -> tonnes on it, with what the neighbours put on it

    @property
    def front(self) -> float:
        return self.at - self.lay.length / 2

    @property
    def rear(self) -> float:
        return self.at + self.lay.length / 2

    def end(self, which: str) -> str:
        """Which of its own ends looks to the train's ``front`` / ``rear``."""
        return OTHER[which] if self.turned else which

    def behind(self, x: float) -> float:
        """A place on it (its own x) as metres behind the train's front."""
        return self.at + (x if self.turned else -x)

    @property
    def name(self) -> str:
        return f"{self.k + 1}, {small(F.start_of(self.sp).label)}"


@dataclass(frozen=True)
class Runs:
    """One bogie, axle or beam of the train, for who drives it: ``at`` = its pivot, ``axles`` = its axles, metres behind the train's front."""
    car: int
    name: str
    kind: str
    at: float
    axles: tuple
    radius: float
    on: str                             # the beam it is under, "" = the body
    shared: Optional[int] = None        # the car whose end stands on it too


class Row:
    def __init__(self, t: dict):
        self.t, self.cars, self._bad = t, [], []
        x = 0.0
        for k, c in enumerate(t["cars"]):
            sp = c["v"]
            d = SP.design_of(sp)
            if d is None or d.frame is not F.FRAME:
                self._bad.append(Say(f"Vehicle {k + 1}: " + (SP.problems(sp) or ["it is no rail vehicle"])[0], (k,)))
                continue
            lay = F.FRAME.layout(sp)
            self._bad += [Say(f"Vehicle {k + 1}: {q.text}", (k,)) for q in lay.clashes]
            self.cars.append(Car(k, sp, lay, c["turned"], c["set"], x + lay.length / 2))
            x += lay.length
        self.length = x
        self._weigh()

    # ---- weight
    def _weigh(self) -> None:
        """What every axle carries: an end that rests puts its share on the neighbour, until nothing changes any more."""
        cars, given = self.cars, [{} for _ in self.cars]
        for _round in range(len(cars) + 1):
            now, got = [{} for _ in cars], []
            for i, c in enumerate(cars):
                axles, push = c.lay.forces(more=given[i])
                got.append(axles)
                for e, t in push.items():
                    j = i - 1 if c.end("front") == e else i + 1
                    if 0 <= j < len(cars) and abs(cars[j].k - c.k) == 1:
                        now[j][cars[j].end("rear" if j < i else "front")] = t
            if now == given:
                break
            given = now
        for c, a in zip(cars, got if cars else ()):
            c.axles = a

    @property
    def mass(self) -> float:
        """Tonnes, with the load."""
        return sum(c.lay.gross for c in self.cars)

    @property
    def tare(self) -> float:
        return sum(c.lay.tare for c in self.cars)

    @property
    def power(self) -> float:
        return sum(c.lay.power for c in self.cars)

    @property
    def pull(self) -> float:
        """kN at the start, all motors together."""
        return sum(c.lay.pull for c in self.cars)

    @property
    def driven(self) -> float:
        """Tonnes on the axles with a motor."""
        return sum(c.axles[n] for c in self.cars for s in c.lay.bogies() for k, n in enumerate(s.sets) if c.lay.motor(s, k))

    @property
    def speed(self) -> float:
        return min((c.lay.speed for c in self.cars), default=0.0)

    @property
    def bend(self) -> float:
        """The smallest radius: each vehicle by itself, and neighbours whose buffers must not lock."""
        return max([c.lay.bend for c in self.cars] + [self.locks(i) for i in range(len(self.joints()))] + [0.0])

    def needed(self, grade: float = 0.0) -> float:
        """kN to get going on a climb of ``grade`` metres a kilometre (an estimate: ``STANDING``)."""
        return self.mass * 9.81 * (STANDING + grade) / 1000

    # ---- places
    def runs(self) -> list:
        """Every beam and bogie, front to back."""
        out = []
        for i, c in enumerate(self.cars):
            for s in c.lay.supports:
                mate = None
                if s.shared:
                    j = i - 1 if c.end("front") == s.shared else i + 1
                    mate = self.cars[j].k if 0 <= j < len(self.cars) and abs(self.cars[j].k - c.k) == 1 else None
                out.append(Runs(c.k, s.name, s.kind, round(c.behind(s.x), 4), tuple(sorted(round(c.behind(s.x + a), 4) for a in s.axles)), c.lay.wheel_r, s.on, mate))
        return sorted(out, key=lambda r: (r.at, r.kind))

    def doors(self) -> list:
        """(metres behind the front, width, the floor's height, car) of every door on one side."""
        return sorted((round(c.behind(x), 3), w, z, c.k) for c in self.cars for x, w, z in c.lay.doors())

    def room(self, radius: float) -> tuple:
        """The widest it gets in this bend from the track's middle line: (to the inside, to the outside), metres."""
        got = [(c.lay.outline()[0] / 2 + a, c.lay.outline()[0] / 2 + b) for c in self.cars for a, b in [c.lay.swing(radius)]]
        return (max(a for a, _b in got), max(b for _a, b in got)) if got else (0.0, 0.0)

    # ---- what does not go together
    def joints(self) -> list:
        """(front car, its end there, rear car, its end there) of every coupling."""
        return [(a, a.end("rear"), b, b.end("front")) for a, b in zip(self.cars, self.cars[1:]) if b.k == a.k + 1]

    def locks(self, i: int) -> float:
        """The radius under which the buffers at coupling i (0 = the first) can lock: their heads slide off each other. 0 = never."""
        a, ea, b, eb = self.joints()[i]
        ma, mb = a.lay.mod[ea], b.lay.mod[eb]
        if not (ma.heads and mb.heads):
            return 0.0
        apart = abs(a.lay.off(ea, 1.0) - b.lay.off(eb, 1.0))
        return apart / ((ma.heads + mb.heads) / 2 - OVERLAP)

    def faults(self) -> list:
        """What is wrong with the train by itself: [Say]."""
        out = list(self._bad)
        if not self.t["cars"]:
            return [Say("There is no vehicle in this train")]
        for a, ea, b, eb in self.joints():
            why = couples(a.lay, ea, b.lay, eb)
            if why:
                out.append(Say(f"Between {a.name} and {b.name}: {why}", (a.k, b.k)))
        for c, e, k in ((self.cars[0], self.cars[0].end("front"), 0), (self.cars[-1], self.cars[-1].end("rear"), len(self.t["cars"]) - 1)) if self.cars else ():
            if c.k == k and c.lay.mod[e].support != "own":
                out.append(Say(f"The train ends at {c.name}: this end is made for a neighbour", (c.k,)))
        for c in self.cars:
            most, less = max(c.axles.values(), default=0.0), min(c.axles.values(), default=0.0)
            if most > c.lay.gear.load + .05 and max(c.lay.axle_t.values(), default=0.0) <= c.lay.gear.load + .05:
                out.append(Say(f"{c.name}: {most:.1f} t on an axle with what its neighbours put on it, it carries at most {c.lay.gear.load:g} t", (c.k,)))
            if less < -.01:
                out.append(Say(f"{c.name}: it would tip over its bogie", (c.k,)))
        return out

    def lamps(self, forward: bool = True) -> list:
        """Which lamps are on, a dict {function: 1.0} for each car: white at the end that goes first, red at the last one."""
        out = [{} for _ in self.t["cars"]]                            # (also for one that this app does not know)
        if self.cars:
            for i, end in ((0, "front"), (-1, "rear")):
                e = self.cars[i].end(end)
                out[self.cars[i].k][F.LAMPS[e, "white" if (end == "front") == forward else "red"]] = 1.0
        return out

    def title(self) -> str:
        n = len(self.cars)
        head = F.start_of(self.cars[0].sp).label if self.cars else "Nothing"
        return f"{head}{f' and {n - 1} more' if n > 1 else ''}, {self.length:.0f} m, {self.mass:.0f} t"


def couples(a, ea: str, b, eb: str) -> str:
    """Why these two ends (layouts and which end of each) do not couple; "" = they do."""
    ma, mb = a.mod[ea], b.mod[eb]
    rests = [m.support == "rests" for m in (ma, mb)]
    takes = [m.support in ("shared", "carries") for m in (ma, mb)]
    if all(rests):
        return "both ends rest on a neighbour, nothing carries them"
    if all(takes):
        return "both ends carry a neighbour, none rests on the other"
    if any(rests) and not any(takes):
        return "one end rests on its neighbour, and that one is not made to carry it"
    if any(takes) and not any(rests):
        return "one end is made to carry its neighbour, and that one stands on its own"
    if a.gauge != b.gauge:
        return f"one is made for {a.gauge * 1000:.0f} mm track, the other for {b.gauge * 1000:.0f} mm"
    if not set(ma.joins) & set(mb.joins):
        both = any({*ma.joins, *mb.joins} <= set(m.joins) for m in F.modules("end"))
        return f"{small(ma.label)} and {small(mb.label)} do not couple" + (": a vehicle with both goes between them" if both else "")
    za, zb = ma.height[2], mb.height[2]
    if abs(za - zb) > min(ma.apart, mb.apart) + 1e-6 and not any(takes):
        return f"the couplings stand {abs(za - zb) * 1000:.0f} mm apart in height, at most {min(ma.apart, mb.apart) * 1000:.0f} mm"
    return ""


def fits(row: Row, track: Track) -> list:
    """What of this train does not suit the track, [Say]: said, never forbidden."""
    out = []
    for c in row.cars:
        lay = c.lay
        if track.gauge is not None and abs(lay.gauge - track.gauge) > .006:
            out.append(Say(f"{c.name}: made for {lay.gauge * 1000:.0f} mm track, this one is {track.gauge * 1000:.0f} mm", (c.k,)))
        if track.radius is not None and lay.bend > track.radius + 1e-6:
            out.append(Say(f"{c.name}: takes a bend of {lay.bend:.0f} m, this one is {track.radius:.0f} m", (c.k,)))
        most = max(c.axles.values(), default=0.0)
        if track.axle is not None and most > track.axle + .05:
            out.append(Say(f"{c.name}: {most:.1f} t on an axle, this track carries {track.axle:g} t", (c.k,)))
        if track.outline is not None:
            w, h = lay.outline(raised=False)
            if w > track.outline[0] + 1e-6:
                out.append(Say(f"{c.name}: {w:.2f} m wide, this track has room for {track.outline[0]:.2f} m", (c.k,)))
            elif track.radius is not None and (width := lay.required_width(track.radius)) > track.outline[0] + 2 * track.wider + 1e-6:
                out.append(Say(f"{c.name}: {w:.2f} m wide, but in this bend of {track.radius:.0f} m it swings out and needs {width:.2f} m, there is room for {track.outline[0] + 2 * track.wider:.2f} m", (c.k,)))
            if h > track.outline[1] + 1e-6:
                out.append(Say(f"{c.name}: {h:.2f} m high, this track has room for {track.outline[1]:.2f} m", (c.k,)))
        if track.wire is False and lay.power > 0 and only_wire(lay):
            out.append(Say(f"{c.name}: it needs a wire, there is none above this track", (c.k,)))
        steps = {z for _x, _w, z in lay.doors()}
        if track.edge is not None and steps and any(z - track.edge > UP or track.edge - z > DOWN for z in steps):
            z = max(steps, key=lambda z: abs(z - track.edge))
            out.append(Say(f"{c.name}: its floor is {abs(z - track.edge) * 100:.0f} cm {'above' if z > track.edge else 'below'} the platform", (c.k,)))
    if track.radius is not None:
        for i, (a, _ea, b, _eb) in enumerate(row.joints()):
            if row.locks(i) > track.radius + 1e-6:
                out.append(Say(f"Between {a.name} and {b.name}: their buffers can lock in this bend of {track.radius:.0f} m, from {row.locks(i):.0f} m on they do not", (a.k, b.k)))
    if track.platform is not None:
        doors = row.doors()
        if doors and doors[-1][0] - doors[0][0] + doors[-1][1] > track.platform:
            out.append(Say(f"The train is {row.length:.0f} m long, the platform {track.platform:.0f} m: not every door stands at it"))
    if track.grade is not None and row.pull > 0 and row.needed(track.grade) > row.pull:
        out.append(Say(f"Too heavy for this climb: {row.needed(track.grade):.0f} kN to get going, it pulls {row.pull:.0f} kN"))
    return out


def only_wire(lay) -> bool:
    """It has a pantograph and nothing on board to drive with (a fuel tank, or a thing that gives ``own_power``)."""
    on = [p.module for p in lay.puts]
    return any(m.power for m in on) and not any(m.id == "fuel_tank" or "own_power" in m.gives for m in on)
