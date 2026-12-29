"""Vehicle lifts and what stands beside them in a garage (task 0899a; no Blender). How to use and add one: ``tasks/0899/LIFTS-API.md``.

A lift is a small text of choices (``new("two_post", size="5")``). ``lift(sp)`` = everything known about it; **it moves by one number, the height** of what
carries the vehicle: ``nodes(h)`` = the place of every part that moves, ``lines(h)`` = ropes, chains and hoses, ``takes()`` = where it may take a vehicle.
``build(sp, level)`` = its shape at a level (``_kit.LEVELS``: "close", "near", "light").

**A new kind is a file here with a line** ``KIND = Kind(...)``; it is found by itself. Sizes come from real ones: ``tasks/0899/REF-lifts.md``.
"""
from __future__ import annotations

import importlib
import json
import math
import os
import re
from dataclasses import dataclass, field
from numbers import Real

import numpy as np

from . import looks                                                                    # noqa: F401

FORMAT = 1
GROUPS = {"lift": "Lifts", "beside": "Beside them"}


@dataclass(frozen=True)
class Choice:
    """One choice: ``options`` = ((id, label), …), the first is what a new one has."""
    id: str
    label: str
    options: tuple

    def ids(self) -> tuple:
        return tuple(o[0] for o in self.options)


@dataclass(frozen=True)
class Number:
    """One number the user may set; ``None`` as ``new`` = worked out by the lift."""
    id: str
    label: str
    new: object
    low: float
    high: float
    unit: str = "m"


@dataclass(frozen=True)
class Kind:
    id: str
    title: str
    group: str
    sizes: dict                                     # id -> {"label": …, "load": kg, …the lift's own numbers}
    make: type                                      # its ``Lift``
    first: str = ""                                 # the size a new one has
    choices: tuple = ()
    numbers: tuple = ()
    lists: tuple = ()                               # names of lists of places the lift reads (arms, axles)
    colour: str = "RAL 5010"
    refuse: object = None                           # refuse(sp) -> a sentence, "" = goes together


class Lift:
    """What every kind gives. ``low`` – ``high``: the height of what carries the vehicle, above the floor."""
    low, high = 0.0, 1.0
    share = 1.0                                     # how many times ``_kit.LEVELS`` it may have: more than four mobile columns are more machines

    def __init__(self, sp: dict):
        k = get(sp["kind"])
        self.sp = {**{n.id: n.new for n in k.numbers if n.new is not None}, **sp}
        self.n = k.sizes[sp["size"]]
        self.load = self.n["load"]
        self.setup()

    def setup(self):
        pass

    def shapes(self, b):
        """Draw it on a ``_kit.Bench``."""

    def nodes(self, h: float) -> dict:
        """{part that moves: 4x4 place in the lift's own coordinates}."""
        return {}

    def lines(self, h: float) -> list:
        return []

    def takes(self) -> dict:
        """Where it may take a vehicle; {} = nothing (a machine beside it)."""
        return {}

    def holes(self) -> list:
        """Openings the floor needs: (x0, y0, x1, y1, depth)."""
        return []

    def shortest(self, name: str) -> float:
        """How near the two eyes of a cylinder of ``nodes`` come: its barrel is made for that."""
        out = []
        for i in range(13):
            M = self.nodes(self.low + (self.high - self.low) * i / 12)
            out.append(float(np.linalg.norm(M[name + ".rod"][:3, 3] - M[name + ".barrel"][:3, 3])))
        return min(out)

    def clamp(self, h: float) -> float:
        return min(self.high, max(self.low, float(h)))


@dataclass
class Built:
    """A shape at one level: parts in the coordinates of the node they move with."""
    lift: Lift
    level: str
    parts: list = field(default_factory=list)

    def posed(self, h: float) -> list:
        """Every part where it stands at height h, ropes and hoses with it."""
        from ._kit import draw
        h = self.lift.clamp(h)
        M = self.lift.nodes(h)
        out = [p if p.node == "body" else p.moved(M[p.node][:3, :3], M[p.node][:3, 3]) for p in self.parts]
        return out + [draw(q, self.level) for q in self.lift.lines(h) if self.level != "light" or q.r > .02]

    def triangles(self) -> int:
        return sum(len(p.T) for p in self.posed(self.lift.low))


# --------------------------------------------------------------------------------------------- the kinds
_KINDS: dict = {}
_HERE = os.path.dirname(os.path.abspath(__file__))


def found(folder: str = _HERE) -> list:
    """The files that bring a kind, in name order."""
    out = []
    for f in sorted(os.listdir(folder)):
        if f.endswith(".py") and not f.startswith("_"):
            with open(os.path.join(folder, f), encoding="utf-8") as t:
                if re.search(r"^KIND\s*=", t.read(), re.M):
                    out.append(f[:-3])
    return out


def _all() -> dict:
    if not _KINDS:
        got = [importlib.import_module(f"{__name__}.{n}").KIND for n in found()]
        for k in got:
            if k.id in _KINDS or k.group not in GROUPS:
                raise ValueError(f"lift kind '{k.id}' cannot be used")
            _KINDS[k.id] = k
    return _KINDS


def get(kind: str):
    return _all().get(kind)


def kinds(group: str = "") -> list:
    return [k for k in _all().values() if not group or k.group == group]


# --------------------------------------------------------------------------------------------- the text of choices
def new(kind: str, **choices) -> dict:
    k = get(kind)
    if k is None:
        raise ValueError(f"no lift kind '{kind}'")
    sp = {"fmt": FORMAT, "kind": kind, "size": k.first or next(iter(k.sizes)), "colour": k.colour, "wear": "used",
          **{c.id: c.options[0][0] for c in k.choices}}
    return change(sp, **choices) if choices else sp


WEAR = ("new", "used", "worn")


def change(sp: dict, **choices) -> dict:
    """The lift with these choices. What it does not have, or what does not go together, is refused with a sentence."""
    k, out = get(sp["kind"]), {**sp, **choices}
    bad = problems(out)
    if bad:
        raise ValueError(f"{k.title}: {bad[0]}")
    return {a: v for a, v in out.items() if v is not None}


def problems(sp: dict) -> list:
    """What is wrong with a text of choices, in plain words; [] = all right."""
    k = get(sp.get("kind", ""))
    if k is None:
        return [f"This app does not know the lift '{sp.get('kind', '')}'"]
    out = []
    if sp.get("size") not in k.sizes:
        out.append(f"There is no size '{sp.get('size')}'")
    if sp.get("wear", "used") not in WEAR:
        out.append(f"Wear has no '{sp['wear']}'")
    for c in k.choices:
        if sp.get(c.id, c.options[0][0]) not in c.ids():
            out.append(f"{c.label} has no '{sp[c.id]}'")
    for n in k.numbers:
        v = sp.get(n.id)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not n.low - 1e-9 <= v <= n.high + 1e-9):
            out.append(f"{n.label}: {n.low:g} – {n.high:g} {n.unit}".rstrip())
    known = {"fmt", "kind", "size", "colour", "wear", *(c.id for c in k.choices), *(n.id for n in k.numbers), *k.lists}
    out += [f"It has no choice '{n}'" for n in sp if n not in known and sp.get("fmt", FORMAT) == FORMAT]
    if not out and k.refuse:
        why = k.refuse(sp)
        out += [why] if why else []
    return out


def are_numbers(v, count: int) -> bool:
    """A list of exactly so many numbers."""
    return isinstance(v, (list, tuple)) and len(v) == count and all(isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x) for x in v)


def axles_wrong(sp: dict, count: int, who: str) -> str:
    """For a kind's ``refuse``: "" or the sentence why ``axles`` does not go with its posts. Not said = the lift's own places."""
    a = sp.get("axles")
    if a is None or are_numbers(a, count):
        return ""
    got = len(a) if isinstance(a, (list, tuple)) else 0
    return f"{who} {count} {'axle' if count == 1 else 'axles'}, " + (f"not {got}" if got != count else "each a number of metres")


def write(sp: dict) -> str:
    return json.dumps(sp, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def read(text: str):
    """The choices from their text, None when it is none. What is not said is as in a new one; words of a newer app stay in it."""
    try:
        d = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("kind"), str):
        return None
    return {**new(d["kind"]), **d} if get(d["kind"]) else d


def title(sp: dict) -> str:
    """"Two-post lift, 5 t"."""
    k = get(sp["kind"])
    return f"{k.title}, {k.sizes[sp['size']]['label']}"


def lift(sp: dict) -> Lift:
    bad = problems(sp)
    if bad:
        raise ValueError(bad[0])
    return get(sp["kind"]).make(sp)


def build(sp: dict, level: str = "near") -> Built:
    """The shape at a level: a few hundredths to half a second."""
    from ..vehicles import kit
    from ._kit import Bench
    it, b = lift(sp), Bench(level)
    with kit.at_level("light" if level == "light" else "near"):
        it.shapes(b)
    return Built(it, level, b.parts)


def fits(sp: dict, length: float, width: float, height: float, weight: float, points: list | None = None, wheels: list | None = None) -> str:
    """"" = this lift takes such a vehicle; else the sentence why not. Metres, kilograms. ``points`` = its lifting points and ``wheels`` = its wheels'
    middles on the ground, (x, y) with its own middle at 0."""
    it = lift(sp)
    t = it.takes()
    if not t or t["how"] == "point":
        return "It does not lift a whole vehicle"
    if weight > t["load"]:
        return f"It lifts {t['load'] / 1000:g} t; the vehicle weighs {weight / 1000:.3g} t"
    for what, have, most in (("wide", width, t.get("width")), ("long", length, t.get("length")), ("high", height, t.get("height"))):
        if most is not None and have > most + 1e-6:
            return f"The vehicle is {have:.2f} m {what}; there is room for {most:.2f} m"
    if t["how"] == "pads":
        if points is not None and it.aim(points) is None:
            return "Its arms do not reach the vehicle's lifting points"
    if t["how"] == "tracks" and wheels:
        for x, y in wheels:
            if not any(a["y"] - a["width"] / 2 <= y <= a["y"] + a["width"] / 2 and a["x0"] <= x <= a["x1"] for a in t["tracks"]):
                return "Its wheels do not stand on the tracks"
    return ""


def highest(sp: dict, height: float) -> float:
    """How far up (``h``) a vehicle of this height may go: under a bar a tall van stops sooner."""
    it = lift(sp)
    room = it.takes().get("height")
    return it.high if room is None else it.clamp(room - height + .25)                # a body's underside stands some 0.25 m above the road


def places(sp: dict) -> dict:
    """Its places in the words of 0895's planner: ``{"slots", "lanes", "decks", "blocks"}``, see ``_places.py``."""
    from . import _places
    return _places.places(lift(sp), sp)


def turned_points(points, heading: float, at=(0.0, 0.0)) -> list:
    c, s = math.cos(heading), math.sin(heading)
    return [(at[0] + c * x - s * y, at[1] + s * x + c * y) for x, y in np.asarray(points, float)[:, :2]]
